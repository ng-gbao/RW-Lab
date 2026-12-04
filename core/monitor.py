"""Track metadata under a short mutex, outside every resource operation."""
from dataclasses import dataclass, replace
from queue import Full, Queue
from threading import Lock
from time import perf_counter


@dataclass(frozen=True)
class LogEvent:
    elapsed: float
    thread: str
    role: str
    kind: str
    message: str


@dataclass
class ThreadState:
    role: str
    state: str = "IDLE"
    requested: float = 0.0
    alerted: bool = False
    last_wait: float = 0.0


@dataclass
class RoleStats:
    issued: int = 0
    started: int = 0
    completed: int = 0
    committed: int = 0
    pending: int = 0
    wait_sum: float = 0.0
    max_wait: float = 0.0
    alerts: int = 0


@dataclass
class Snapshot:
    elapsed: float
    active: dict[str, int]
    waiting: dict[str, int]
    stats: dict[str, RoleStats]
    threads: dict[str, ThreadState]
    max_readers: int
    integrity: int
    overlaps: int
    errors: int
    dropped_logs: int
    last_issue: str


class Monitor:
    def __init__(self, roles: dict[str, str], alert_after: float, events: Queue | None):
        self._guard = Lock()
        self._events = events
        self._alert_after = alert_after
        self._start = None
        self._cutoff = float("inf")
        self._threads = {name: ThreadState(role) for name, role in roles.items()}
        self._stats = {role: RoleStats() for role in ("R", "W")}
        self._active = {"R": 0, "W": 0}
        self._waiting = {"R": 0, "W": 0}
        self._max_readers = self._integrity = self._overlaps = self._errors = self._dropped = 0
        self._last_issue = ""

    def open(self, start: float, duration: float) -> None:
        with self._guard:
            self._start = start
            self._cutoff = min(self._cutoff, start + duration)

    def close_window(self) -> None:
        with self._guard:
            self._cutoff = min(self._cutoff, perf_counter())

    def _log(self, name: str, kind: str, message: str = "") -> None:
        if self._events is None:
            return
        now = perf_counter()
        elapsed = max(0.0, now - (self._start if self._start is not None else now))
        role = self._threads[name].role if name in self._threads else "-"
        try:
            self._events.put_nowait(LogEvent(elapsed, name, role, kind, message))
        except Full:
            self._dropped += 1

    def state(self, name: str, state: str) -> None:
        with self._guard:
            self._threads[name].state = state
            self._log(name, state)

    def request(self, name: str) -> bool:
        with self._guard:
            now = perf_counter()
            if now >= self._cutoff:
                return False
            thread = self._threads[name]
            thread.state, thread.requested, thread.alerted = "REQUESTING", now, False
            self._stats[thread.role].issued += 1
            self._log(name, "REQUESTING")
            thread.state = "WAITING"
            self._waiting[thread.role] += 1
            self._log(name, "WAITING")
            return True

    def _check_wait(self, name: str, thread: ThreadState, wait: float) -> None:
        if wait >= self._alert_after and not thread.alerted:
            thread.alerted = True
            self._stats[thread.role].alerts += 1
            self._log(name, "STARVATION_ALERT", f"Chờ {wait * 1000:.1f} ms, vượt ngưỡng")

    def enter(self, name: str) -> bool:
        with self._guard:
            now = perf_counter()
            thread = self._threads[name]
            role = thread.role
            stats = self._stats[role]
            wait = min(now, self._cutoff) - thread.requested
            thread.last_wait = wait
            stats.max_wait = max(stats.max_wait, wait)
            self._check_wait(name, thread, wait)
            self._waiting[role] -= 1
            if now >= self._cutoff:
                stats.pending += 1
                thread.state = "STOPPED"
                return False
            stats.started += 1
            stats.wait_sum += wait
            self._active[role] += 1
            self._max_readers = max(self._max_readers, self._active["R"])
            thread.state = "READING" if role == "R" else "WRITING"
            self._log(name, thread.state, f"Chờ {wait * 1000:.2f} ms")
            if self._active["W"] > 1 or (self._active["W"] and self._active["R"]):
                self._overlaps += 1
                self._last_issue = "Phát hiện Reader–Writer hoặc Writer–Writer truy cập chồng lấn"
                self._log(name, "RACE", self._last_issue)
            return True

    def leave(self, name: str, completed: bool, valid: bool) -> None:
        with self._guard:
            now = perf_counter()
            role = self._threads[name].role
            self._active[role] -= 1
            if self._active[role] < 0:
                self._errors += 1
                self._last_issue = f"Bộ đếm active âm cho {role}"
                self._log(name, "ERROR", self._last_issue)
            if completed:
                self._stats[role].committed += 1
                if now < self._cutoff:
                    self._stats[role].completed += 1
                self._threads[name].state = "COMPLETED"
                self._log(name, "COMPLETED")
            if not valid:
                self._record_integrity(name, "Reader quan sát dữ liệu thay đổi hoặc không nhất quán")

    def failed(self, name: str, error: Exception) -> None:
        with self._guard:
            thread = self._threads.get(name)
            if thread is not None and thread.state == "WAITING":
                self._waiting[thread.role] -= 1
                self._stats[thread.role].pending += 1
            self._errors += 1
            self._last_issue = f"{type(error).__name__}: {error}"
            self._log(name, "ERROR", self._last_issue)

    def _record_integrity(self, name: str, message: str) -> None:
        self._integrity += 1
        self._last_issue = message
        self._log(name, "INTEGRITY", message)

    def validate_final(self, resource) -> None:
        with self._guard:
            writes = self._stats["W"].committed
            if not resource.valid_final(writes):
                self._record_integrity("-", f"Kỳ vọng {writes} lần ghi, giá trị cuối {resource.snapshot()}")

    def snapshot(self, include_threads: bool = True) -> Snapshot:
        with self._guard:
            now = min(perf_counter(), self._cutoff)
            states = {}
            if include_threads:
                for name, thread in self._threads.items():
                    wait = thread.last_wait
                    if thread.state == "WAITING":
                        wait = now - thread.requested
                        self._check_wait(name, thread, wait)
                    states[name] = replace(thread, last_wait=wait)
            elapsed = max(0.0, now - self._start) if self._start is not None else 0.0
            return Snapshot(elapsed, self._active.copy(), self._waiting.copy(),
                            {role: replace(stats) for role, stats in self._stats.items()},
                            states, self._max_readers, self._integrity, self._overlaps,
                            self._errors, self._dropped, self._last_issue)
