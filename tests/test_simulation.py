from queue import Queue
from threading import Event

import pytest

from core.monitor import Monitor
from core.resource import Counter, DataStore
from core.simulation import Config, Simulation


def test_tc08_alert_counts_once_for_unserved_request(monkeypatch):
    now = [10.0]
    monkeypatch.setattr("core.monitor.perf_counter", lambda: now[0])
    events = Queue()
    monitor = Monitor({"W-01": "W"}, 0.2, events)
    monitor.open(10.0, 0.5)
    assert monitor.request("W-01")
    now[0] = 10.25
    assert monitor.snapshot().stats["W"].alerts == 1
    now[0] = 11.0
    assert not monitor.enter("W-01")
    stats = monitor.snapshot().stats["W"]
    assert (stats.alerts, stats.pending, stats.started, stats.max_wait) == (1, 1, 0, 0.5)


def test_tc09_worker_exception_releases_lock():
    called = Event()

    class BrokenCounter(Counter):
        def write(self, pause):
            called.set()
            raise ValueError("intentional test failure")

    sim = Simulation(Config(algorithm="A05", readers=0, writers=4, interval=0.002),
                     resource=BrokenCounter())
    sim.start()
    assert called.wait(2)
    assert sim.wait(2)
    snapshot = sim.monitor.snapshot()
    assert snapshot.active == snapshot.waiting == {"R": 0, "W": 0}
    assert snapshot.errors >= 1
    assert all(thread.state == "STOPPED" for thread in snapshot.threads.values())


@pytest.mark.parametrize("early_stop", (False, True))
def test_tc10_graceful_shutdown(early_stop):
    writing = Event()

    class ObservableCounter(Counter):
        def write(self, pause):
            writing.set()
            super().write(pause)

    config = Config(algorithm="A04", readers=6, writers=4, write_seconds=5,
                    interval=0.002, duration=2.0 if early_stop else 0.14)
    sim = Simulation(config, resource=ObservableCounter())
    sim.start()
    try:
        assert writing.wait(2)
        if early_stop:
            sim.stop()
        assert sim.wait(2)
    finally:
        sim.stop()
        assert sim.wait(2)
    state = sim.monitor.snapshot()
    assert state.active == state.waiting == {"R": 0, "W": 0}
    assert state.stats["W"].committed == sim.resource.snapshot()
    assert state.integrity == state.overlaps == state.errors == 0
    assert all(thread.state == "STOPPED" for thread in state.threads.values())


@pytest.mark.parametrize("algorithm", ("A02", "A03", "A04", "A05", "A06"))
def test_tc12_stress_integrity(algorithm):
    sim = Simulation(Config(algorithm=algorithm, readers=50, writers=50, mode="Data Store",
                            read_seconds=0.003, write_seconds=0.003, interval=0.008, duration=0.24),
                     log=False)
    sim.start()
    assert sim.wait(4)
    state = sim.monitor.snapshot()
    assert state.integrity == state.overlaps == state.errors == 0
    assert state.active == state.waiting == {"R": 0, "W": 0}
    for stats in state.stats.values():
        assert stats.issued == stats.started + stats.pending
        assert stats.completed <= stats.committed <= stats.started


def test_data_store_detects_torn_snapshot():
    store = DataStore()
    in_write, resume = Event(), Event()

    def pause():
        in_write.set()
        assert resume.wait(2)

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=1) as pool:
        write = pool.submit(store.write, pause)
        try:
            assert in_write.wait(2)
            assert not store.read(lambda: None)
        finally:
            resume.set()
        write.result(2)
    assert store.valid_final(1)


def test_counter_reads_and_detects_interleaved_write():
    counter = Counter()
    assert counter.read(lambda: None)
    assert not counter.read(lambda: counter.write(lambda: None))
    assert counter.valid_final(1)
