from .base import QueuedRWLock, Request


class FairFIFO(QueuedRWLock):
    def _select(self) -> Request:
        return self._queue[0]
