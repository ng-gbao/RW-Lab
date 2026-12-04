from time import perf_counter

from .base import QueuedRWLock, Request


class AdaptiveRWLock(QueuedRWLock):
    def __init__(self, aging_seconds: float = 0.080):
        super().__init__()
        if aging_seconds < 0:
            raise ValueError("aging_seconds must be non-negative")
        self.aging_seconds = aging_seconds

    def _select(self) -> Request:
        oldest = self._queue[0]
        if perf_counter() - oldest.queued_at >= self.aging_seconds:
            return oldest
        readers = sum(request.role == "R" for request in self._queue)
        writers = len(self._queue) - readers
        if readers == writers:
            return oldest
        preferred = "R" if readers > writers else "W"
        return next(request for request in self._queue if request.role == preferred)
