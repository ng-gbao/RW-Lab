from dataclasses import dataclass

from core.simulation import Config


@dataclass(frozen=True)
class Scenario:
    name: str
    readers: int
    writers: int
    interval: float
    favored_role: str = ""

    def config(self, algorithm: str, duration: float, seed: int, mode: str) -> Config:
        return Config(algorithm=algorithm, readers=self.readers, writers=self.writers,
                      read_seconds=0.018, write_seconds=0.022, interval=self.interval,
                      duration=duration, seed=seed, mode=mode, alert_after=0.250,
                      favored_role=self.favored_role)


SCENARIOS = {
    "EXP01": Scenario("Basic", 3, 2, 0.085),
    "EXP02": Scenario("Balanced", 10, 10, 0.050),
    "EXP03": Scenario("Read-heavy", 20, 2, 0.050),
    "EXP04": Scenario("Write-heavy", 2, 20, 0.050),
    "EXP05": Scenario("High Contention", 30, 30, 0.030),
    "EXP06": Scenario("Writer Starvation", 20, 1, 0.050, "R"),
    "EXP07": Scenario("Reader Starvation", 1, 20, 0.050, "W"),
    "EXP08": Scenario("Stress Test", 50, 50, 0.020),
}
