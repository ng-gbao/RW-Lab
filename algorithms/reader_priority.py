from .base import QueuedRWLock, Request


class ReaderPreference(QueuedRWLock):
    def _select(self) -> Request:
        return next((request for request in self._queue if request.role == "R"), self._queue[0])
