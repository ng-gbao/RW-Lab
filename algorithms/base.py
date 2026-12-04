"""Common lock interface and targeted queue grants."""
from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass, field
from threading import Event, Lock
from time import perf_counter


class RWLock(ABC):
    @abstractmethod
    def acquire_read(self) -> None: ...

    @abstractmethod
    def release_read(self) -> None: ...

    @abstractmethod
    def acquire_write(self) -> None: ...

    @abstractmethod
    def release_write(self) -> None: ...


@dataclass(eq=False)
class Request:
    role: str
    queued_at: float
    granted: Event = field(default_factory=Event)


class QueuedRWLock(RWLock):
    """Reserve access under one mutex, then wake only the granted threads."""

    def __init__(self):
        self._guard = Lock()
        self._queue: deque[Request] = deque()
        self._readers = 0
        self._writing = False

    def waiting_roles(self) -> tuple[str, ...]:
        with self._guard:
            return tuple(request.role for request in self._queue)

    @abstractmethod
    def _select(self) -> Request | None:
        """Choose a request while holding _guard, or leave the queue waiting."""

    def _dispatch(self) -> None:
        while self._queue and not self._writing:
            request = self._select()
            if request is None or (request.role == "W" and self._readers):
                return
            self._queue.remove(request)
            if request.role == "R":
                self._readers += 1
            else:
                self._writing = True
            request.granted.set()

    def _acquire(self, role: str) -> None:
        with self._guard:
            request = Request(role, perf_counter())
            self._queue.append(request)
            self._dispatch()
        request.granted.wait()

    def acquire_read(self) -> None:
        self._acquire("R")

    def acquire_write(self) -> None:
        self._acquire("W")

    def release_read(self) -> None:
        with self._guard:
            self._readers -= 1
            self._dispatch()

    def release_write(self) -> None:
        with self._guard:
            self._writing = False
            self._dispatch()
