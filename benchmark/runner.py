from argparse import ArgumentParser
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
from threading import Event

from algorithms import ALGORITHMS
from core.simulation import Simulation
from .metrics import aggregate, comparison_figure, measure, save_csv
from .scenarios import SCENARIOS


def run_benchmark(algorithms, scenarios, duration: float, repeats: int, seed: int,
                  mode: str, *, cancel: Event | None = None, progress=None) -> list[dict]:
    algorithms, scenarios = tuple(algorithms), tuple(scenarios)
    if not algorithms or not scenarios or not 1 <= repeats <= 30:
        raise ValueError("Chọn thuật toán, kịch bản và số lần lặp từ 1 đến 30")
    rows = []
    total = len(algorithms) * len(scenarios) * repeats
    for scenario in scenarios:
        for repeat in range(repeats):
            # Rotate execution order so the same algorithm is not always first.
            offset = repeat % len(algorithms)
            for algorithm in algorithms[offset:] + algorithms[:offset]:
                if cancel is not None and cancel.is_set():
                    return rows
                config = SCENARIOS[scenario].config(algorithm, duration, seed + repeat, mode)
                sim = Simulation(config, log=False)
                sim.start()
                try:
                    if cancel is None:
                        sim.wait()
                    else:
                        while not sim.wait(0.05):
                            if cancel.is_set():
                                return rows
                finally:
                    sim.stop()
                    sim.wait()
                row = measure(sim)
                if row["errors"]:
                    raise RuntimeError(f"{scenario}/{algorithm}: {sim.monitor.snapshot().last_issue}")
                row = {"mode": mode, "scenario": scenario, "algorithm": algorithm,
                       "repeat": repeat + 1, "seed": config.seed, **row}
                rows.append(row)
                if progress is not None:
                    progress(len(rows), total, row)
    return rows


def environment() -> dict:
    cpu = platform.processor()
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                cpu = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        except OSError:
            pass
    return {"python": platform.python_version(), "implementation": platform.python_implementation(),
            "os": platform.platform(), "cpu": cpu, "logical_cpus": os.cpu_count()}


def export_results(destination: Path, rows: list[dict], metadata: dict) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    summary = aggregate(rows)
    save_csv(destination / "trials.csv", rows)
    save_csv(destination / "summary.csv", summary)
    comparison_figure(summary).savefig(destination / "throughput.png", dpi=150)
    comparison_figure(summary, metric="wait").savefig(destination / "waiting.png", dpi=150)
    (destination / "environment.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = ArgumentParser(description="Run RW-Lab benchmarks without Tkinter")
    parser.add_argument("--algorithms", nargs="+", choices=ALGORITHMS, default=list(ALGORITHMS))
    parser.add_argument("--scenarios", nargs="+", choices=SCENARIOS, default=list(SCENARIOS))
    parser.add_argument("--duration", type=float, default=1.5)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--mode", choices=("Counter", "Data Store"), default="Data Store")
    parser.add_argument("--output", type=Path, default=Path("results/datastore"))
    options = parser.parse_args()

    def show(done, total, row):
        print(f"{done}/{total} {row['scenario']} {row['algorithm']} run {row['repeat']}", flush=True)

    started = datetime.now(timezone.utc).isoformat()
    rows = run_benchmark(options.algorithms, options.scenarios, options.duration, options.repeats,
                         options.seed, options.mode, progress=show)
    metadata = {**environment(), "started_utc": started, "duration": options.duration,
                "repeats": options.repeats, "seed": options.seed, "mode": options.mode,
                "algorithms": options.algorithms, "scenarios": options.scenarios}
    export_results(options.output, rows, metadata)
    print(options.output.resolve())


if __name__ == "__main__":
    main()
