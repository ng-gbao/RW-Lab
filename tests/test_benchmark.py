from threading import Event

import pytest

from benchmark.metrics import aggregate
from benchmark.runner import run_benchmark
from benchmark.scenarios import SCENARIOS
from core.simulation import workload


@pytest.mark.parametrize("scenario,role", [("EXP06", "R"), ("EXP07", "W")])
def test_staggered_load_and_replay(scenario, role):
    make = SCENARIOS[scenario].config
    first = make("A03", 0.4, 42, "Counter")
    second = make("A05", 0.4, 42, "Counter")
    plan = workload(first)
    assert plan == workload(second)
    phase_offsets = [offsets[0] for name, offsets in plan.items() if name.startswith(role)]
    assert len(set(phase_offsets)) == 20
    assert phase_offsets[1] - phase_offsets[0] < first.read_seconds


def test_benchmark_accounting_and_aggregation():
    trials = run_benchmark(("A02", "A05"), ("EXP01",), 0.2, 2, 42, "Data Store")
    assert len(trials) == 4
    assert {row["seed"] for row in trials} == {42, 43}
    assert [row["algorithm"] for row in trials] == ["A02", "A05", "A05", "A02"]
    for row in trials:
        assert row["errors"] == row["integrity"] == row["overlaps"] == 0
        assert row["final_version"] == row["write_committed"]
        for role in ("read", "write"):
            assert row[f"{role}_planned"] == sum(row[f"{role}_{part}"]
                for part in ("not_issued", "completed", "unfinished", "pending"))
    summary = aggregate(trials)
    assert len(summary) == 2
    assert all(row["repeats"] == 2 and row["read_per_s_sd"] >= 0 for row in summary)


def test_benchmark_pre_cancel():
    cancel = Event()
    cancel.set()
    assert run_benchmark(("A02",), ("EXP01",), 0.2, 2, 42, "Counter", cancel=cancel) == []
