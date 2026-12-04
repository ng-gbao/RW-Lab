from .adaptive import AdaptiveRWLock
from .fair_fifo import FairFIFO
from .mutex_only import MutexOnly
from .no_lock import NoLock
from .reader_priority import ReaderPreference
from .writer_priority import WriterPreference

ALGORITHMS = {
    "A01": ("No Lock", NoLock),
    "A02": ("Mutex Only", MutexOnly),
    "A03": ("Reader Preference", ReaderPreference),
    "A04": ("Writer Preference", WriterPreference),
    "A05": ("Fair FIFO", FairFIFO),
    "A06": ("Adaptive RWLock", AdaptiveRWLock),
}
