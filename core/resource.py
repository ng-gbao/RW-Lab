"""Resource operations deliberately expose interleaving to the selected lock."""
from collections.abc import Callable


class Counter:
    def __init__(self):
        self.value = 0

    def read(self, pause: Callable[[], None]) -> bool:
        previous = self.value
        pause()
        return previous == self.value

    def write(self, pause: Callable[[], None]) -> None:
        previous = self.value
        pause()
        self.value = previous + 1

    def snapshot(self) -> int:
        return self.value

    def valid_final(self, writes: int) -> bool:
        return self.value == writes


class DataStore:
    def __init__(self):
        self.version = self.balance = self.checksum = 0

    @staticmethod
    def consistent(snapshot: tuple[int, int, int]) -> bool:
        version, balance, checksum = snapshot
        return balance == version * 10 and checksum == version * 17

    def read(self, pause: Callable[[], None]) -> bool:
        version = self.version
        pause()
        balance, checksum = self.balance, self.checksum
        return version == self.version and self.consistent((version, balance, checksum))

    def write(self, pause: Callable[[], None]) -> None:
        version = self.version + 1
        self.balance = 10 * version
        pause()
        self.checksum = 17 * version
        self.version = version

    def snapshot(self) -> tuple[int, int, int]:
        return self.version, self.balance, self.checksum

    def valid_final(self, writes: int) -> bool:
        data = self.snapshot()
        return data[0] == writes and self.consistent(data)
