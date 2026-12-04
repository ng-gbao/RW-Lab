from concurrent.futures import ThreadPoolExecutor
from queue import Queue
from threading import Barrier, Event
from time import perf_counter

import pytest

from algorithms import ALGORITHMS, AdaptiveRWLock, FairFIFO, NoLock, ReaderPreference, WriterPreference
from core.resource import Counter

TIMEOUT = 2


def wait_for_queue(lock, roles):
    deadline = perf_counter() + TIMEOUT
    tick = Event()
    while perf_counter() < deadline:
        if lock.waiting_roles() == roles:
            return
        tick.wait(0.001)
    assert lock.waiting_roles() == roles


@pytest.mark.parametrize("algorithm", ("A03", "A04", "A05", "A06"))
def test_tc01_concurrent_readers(algorithm):
    lock = ALGORITHMS[algorithm][1]()
    together = Barrier(3, timeout=TIMEOUT)

    def read():
        lock.acquire_read()
        try:
            together.wait()
        finally:
            lock.release_read()

    with ThreadPoolExecutor(max_workers=2) as pool:
        first, second = pool.submit(read), pool.submit(read)
        together.wait()
        first.result(TIMEOUT)
        second.result(TIMEOUT)


@pytest.mark.parametrize("algorithm", ("A02", "A03", "A04", "A05", "A06"))
@pytest.mark.parametrize("held,requested", (("write", "write"), ("write", "read"), ("read", "write")))
def test_tc02_tc03_exclusion(algorithm, held, requested):
    lock = ALGORITHMS[algorithm][1]()
    trying, entered = Event(), Event()

    def contender():
        trying.set()
        getattr(lock, f"acquire_{requested}")()
        try:
            entered.set()
        finally:
            getattr(lock, f"release_{requested}")()

    with ThreadPoolExecutor(max_workers=1) as pool:
        getattr(lock, f"acquire_{held}")()
        try:
            task = pool.submit(contender)
            assert trying.wait(TIMEOUT)
            if hasattr(lock, "waiting_roles"):
                wait_for_queue(lock, (requested[0].upper(),))
            assert not entered.wait(0.025)
        finally:
            getattr(lock, f"release_{held}")()
        task.result(TIMEOUT)
        assert entered.is_set()


def test_tc04_no_lock_deterministic_lost_update():
    lock, counter = NoLock(), Counter()
    after_load = Barrier(2, timeout=TIMEOUT)

    def increment():
        lock.acquire_write()
        try:
            counter.write(after_load.wait)
        finally:
            lock.release_write()

    with ThreadPoolExecutor(max_workers=2) as pool:
        operations = [pool.submit(increment) for _ in range(2)]
        for operation in operations:
            operation.result(TIMEOUT)
    assert counter.snapshot() == 1
    assert not counter.valid_final(2)


@pytest.mark.parametrize(
    "factory,held,first,second,expected",
    [
        (ReaderPreference, "R", "W", "R", ("second", "first")),
        (WriterPreference, "R", "W", "R", ("first", "second")),
        (WriterPreference, "W", "R", "W", ("second", "first")),
        (FairFIFO, "R", "W", "R", ("first", "second")),
    ],
)
def test_tc05_tc06_tc07_order(factory, held, first, second, expected):
    lock, grants = factory(), Queue()
    acquire = {"R": lock.acquire_read, "W": lock.acquire_write}
    release = {"R": lock.release_read, "W": lock.release_write}
    def access(role, label):
        acquire[role]()
        try:
            grants.put(label)
        finally:
            release[role]()

    with ThreadPoolExecutor(max_workers=2) as pool:
        acquire[held]()
        try:
            pool.submit(access, first, "first")
            wait_for_queue(lock, (first,))
            pool.submit(access, second, "second")
            if factory is ReaderPreference:
                assert grants.get(timeout=TIMEOUT) == expected[0]
            else:
                wait_for_queue(lock, (first, second))
        finally:
            release[held]()
        remaining = expected[1:] if factory is ReaderPreference else expected
        assert tuple(grants.get(timeout=TIMEOUT) for _ in remaining) == remaining


def test_tc07_fifo_batches_only_consecutive_readers():
    lock = FairFIFO()
    group = Barrier(3, timeout=TIMEOUT)
    writer_entered, last_entered = Event(), Event()

    def read_batch():
        lock.acquire_read()
        try:
            group.wait()
        finally:
            lock.release_read()

    def writer():
        lock.acquire_write()
        try:
            writer_entered.set()
        finally:
            lock.release_write()

    def last_reader():
        lock.acquire_read()
        try:
            assert writer_entered.is_set()
            last_entered.set()
        finally:
            lock.release_read()

    with ThreadPoolExecutor(max_workers=4) as pool:
        lock.acquire_write()
        try:
            first = pool.submit(read_batch)
            wait_for_queue(lock, ("R",))
            second = pool.submit(read_batch)
            wait_for_queue(lock, ("R", "R"))
            write = pool.submit(writer)
            wait_for_queue(lock, ("R", "R", "W"))
            last = pool.submit(last_reader)
            wait_for_queue(lock, ("R", "R", "W", "R"))
        finally:
            lock.release_write()
        assert not writer_entered.is_set()
        group.wait()
        for task in (first, second, write, last):
            task.result(TIMEOUT)
        assert last_entered.is_set()


@pytest.mark.parametrize("age,expected_role", [(0.0, "W"), (0.2, "R")])
def test_tc11_adaptive_backlog_and_aging(monkeypatch, age, expected_role):
    now = [10.0]
    monkeypatch.setattr("algorithms.base.perf_counter", lambda: now[0])
    monkeypatch.setattr("algorithms.adaptive.perf_counter", lambda: now[0])
    lock, grants = AdaptiveRWLock(aging_seconds=0.1), Queue()

    def access(role):
        acquire = lock.acquire_read if role == "R" else lock.acquire_write
        release = lock.release_read if role == "R" else lock.release_write
        acquire()
        try:
            grants.put(role)
        finally:
            release()

    with ThreadPoolExecutor(max_workers=3) as pool:
        lock.acquire_write()
        try:
            tasks = []
            for index, role in enumerate(("R", "W", "W"), start=1):
                tasks.append(pool.submit(access, role))
                wait_for_queue(lock, ("R", "W", "W")[:index])
            now[0] += age
        finally:
            lock.release_write()
        assert grants.get(timeout=TIMEOUT) == expected_role
        for task in tasks:
            task.result(TIMEOUT)
