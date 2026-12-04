from threading import Lock

from .base import RWLock


class MutexOnly(RWLock):
    def __init__(self):
        self._mutex = Lock()

    def acquire_read(self) -> None:
        self._mutex.acquire()

    def release_read(self) -> None:
        self._mutex.release()

    acquire_write = acquire_read
    release_write = release_read
