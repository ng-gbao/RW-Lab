from bisect import bisect_left
from dataclasses import dataclass
from math import isfinite
from queue import Queue
from random import Random
from threading import Event, Thread
from time import perf_counter

from algorithms import ALGORITHMS
from .monitor import Monitor
from .resource import Counter, DataStore
from .worker import run_worker


@dataclass(frozen=True)
class Config:
    algorithm: str = "A05"
    readers: int = 3
    writers: int = 2
    read_seconds: float = 0.060
    write_seconds: float = 0.085
    interval: float = 0.110
    duration: float = 10.0
    seed: int = 42
    mode: str = "Counter"
    alert_after: float = 0.250
    favored_role: str = ""

    def __post_init__(self):
        if self.algorithm not in ALGORITHMS or self.mode not in ("Counter", "Data Store"):
            raise ValueError("Thuật toán hoặc loại tài nguyên không hợp lệ")
        if not (0 <= self.readers <= 100 and 0 <= self.writers <= 100 and self.readers + self.writers):
            raise ValueError("Cần 1–200 thread, tối đa 100 mỗi vai trò")
        times = self.read_seconds, self.write_seconds, self.interval, self.duration, self.alert_after
        if not all(isfinite(value) and value > 0 for value in times):
            raise ValueError("Các giá trị thời gian phải hữu hạn và dương")
        if self.duration > 3600 or self.interval < 0.001:
            raise ValueError("Thời lượng tối đa 3600 s và chu kỳ tối thiểu 1 ms")
        if self.duration / self.interval * (self.readers + self.writers) > 2_000_000:
            raise ValueError("Lịch yêu cầu quá lớn, hãy giảm thời lượng hoặc tăng chu kỳ")
        if self.favored_role not in ("", "R", "W"):
            raise ValueError("Vai trò tạo tải không hợp lệ")


def workload(config: Config) -> dict[str, tuple[float, ...]]:
    plans = {}
    for role, count in (("R", config.readers), ("W", config.writers)):
        for index in range(count):
            random = Random(f"{config.seed}:{role}:{index}")
            if config.favored_role == role:
                # Stagger arrivals; favored sources keep issuing on a fixed period.
                offset = config.interval * index / count
            elif config.favored_role:
                offset = config.interval * 0.75
            else:
                offset = random.uniform(0, config.interval)
            offsets = []
            while offset < config.duration:
                offsets.append(offset)
                offset += config.interval if config.favored_role else config.interval * random.uniform(0.7, 1.3)
            plans[f"{role}-{index + 1:02}"] = tuple(offsets)
    return plans


class Simulation:
    """One run owns one resource, one lock and all of its non-daemon threads."""

    def __init__(self, config: Config, *, log: bool = True, resource=None):
        self.config = config
        self.events = Queue(maxsize=4096) if log else None
        self.resource = resource if resource is not None else (Counter() if config.mode == "Counter" else DataStore())
        self._lock = ALGORITHMS[config.algorithm][1]()
        self._plan = workload(config)
        self.monitor = Monitor({name: name[0] for name in self._plan}, config.alert_after, self.events)
        self._stop = Event()
        self._ready = Event()
        self._start_time = 0.0
        self._supervisor = None
        self._workers: list[Thread] = []

    @property
    def running(self) -> bool:
        return self._supervisor is not None and self._supervisor.is_alive()

    def start(self) -> None:
        if self._supervisor is not None:
            raise RuntimeError("Mỗi Simulation chỉ được chạy một lần")
        supervisor = Thread(target=self._run, name="RW-Supervisor", daemon=False)
        supervisor.start()
        self._supervisor = supervisor

    def stop(self) -> None:
        self.monitor.close_window()
        self._stop.set()

    def wait(self, timeout: float | None = None) -> bool:
        if self._supervisor is not None:
            self._supervisor.join(timeout)
        return not self.running

    def planned(self, elapsed: float) -> dict[str, int]:
        counts = {"R": 0, "W": 0}
        for name, offsets in self._plan.items():
            counts[name[0]] += bisect_left(offsets, elapsed)
        return counts

    def _run(self) -> None:
        try:
            for name, offsets in self._plan.items():
                role = name[0]
                service = self.config.read_seconds if role == "R" else self.config.write_seconds
                thread = Thread(
                    name=name, target=run_worker, daemon=False,
                    args=(name, role, self._lock, self.resource, self.monitor,
                          offsets, service, self._ready, self._stop, lambda: self._start_time),
                )
                thread.start()
                self._workers.append(thread)
            self._start_time = perf_counter()
            self.monitor.open(self._start_time, self.config.duration)
            self._ready.set()
            self._stop.wait(max(0.0, self._start_time + self.config.duration - perf_counter()))
        except Exception as error:
            self.monitor.failed("-", error)
        finally:
            self.stop()
            self._ready.set()
            for thread in self._workers:
                thread.join()
            self.monitor.validate_final(self.resource)
