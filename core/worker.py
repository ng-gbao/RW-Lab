from threading import Event
from time import perf_counter

from algorithms.base import RWLock
from .monitor import Monitor


def run_worker(name: str, role: str, lock: RWLock, resource, monitor: Monitor,
               offsets: tuple[float, ...], service: float, ready: Event,
               stop: Event, start_time) -> None:
    acquire = lock.acquire_read if role == "R" else lock.acquire_write
    release = lock.release_read if role == "R" else lock.release_write

    def pause() -> None:
        stop.wait(service)

    ready.wait()
    start = start_time()
    try:
        for offset in offsets:
            delay = max(0.0, start + offset - perf_counter())
            if stop.wait(delay) or not monitor.request(name):
                break
            # Acquire may block until drain. Keep the release paired with the grant.
            acquire()
            try:
                if not monitor.enter(name):
                    break
                completed, valid = False, True
                try:
                    if role == "R":
                        valid = resource.read(pause)
                    else:
                        resource.write(pause)
                    completed = True
                finally:
                    monitor.leave(name, completed, valid)
            finally:
                release()
            monitor.state(name, "IDLE")
    except Exception as error:
        monitor.failed(name, error)
        stop.set()
    finally:
        monitor.state(name, "STOPPED")
