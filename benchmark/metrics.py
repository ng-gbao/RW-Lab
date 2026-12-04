from collections import defaultdict
from collections.abc import Iterable
import csv
import os
from pathlib import Path
from statistics import mean, stdev

from algorithms import ALGORITHMS
from core.simulation import Simulation
from .scenarios import SCENARIOS

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".mplconfig"))

PRIMARY = {
    "read_per_s": "Đọc/s",
    "write_per_s": "Ghi/s",
    "avg_read_wait_ms": "Chờ R TB (ms)",
    "avg_write_wait_ms": "Chờ W TB (ms)",
    "max_wait_ms": "Chờ max (ms)",
    "max_readers": "R đồng thời",
    "alerts": "Vượt ngưỡng",
    "integrity": "Lỗi dữ liệu",
}


def measure(sim: Simulation) -> dict:
    snapshot = sim.monitor.snapshot(include_threads=False)
    planned = sim.planned(snapshot.elapsed)
    config = sim.config
    row = {
        "seconds": snapshot.elapsed,
        "readers": config.readers,
        "writers": config.writers,
        "read_ms": config.read_seconds * 1000,
        "write_ms": config.write_seconds * 1000,
        "interval_ms": config.interval * 1000,
        "threshold_ms": config.alert_after * 1000,
        "favored_role": config.favored_role,
        "max_readers": snapshot.max_readers,
        "integrity": snapshot.integrity,
        "overlaps": snapshot.overlaps,
        "errors": snapshot.errors,
    }
    final = sim.resource.snapshot()
    row["final_version"] = final if isinstance(final, int) else final[0]
    for role, label in (("R", "read"), ("W", "write")):
        stats = snapshot.stats[role]
        row[f"{label}_per_s"] = stats.completed / snapshot.elapsed if snapshot.elapsed else 0.0
        row[f"avg_{label}_wait_ms"] = stats.wait_sum * 1000 / stats.started if stats.started else None
        row[f"max_{label}_wait_ms"] = stats.max_wait * 1000
        row[f"{label}_alerts"] = stats.alerts
        row[f"{label}_planned"] = planned[role]
        row[f"{label}_issued"] = stats.issued
        row[f"{label}_completed"] = stats.completed
        row[f"{label}_committed"] = stats.committed
        row[f"{label}_pending"] = stats.pending
        row[f"{label}_unfinished"] = stats.started - stats.completed
        row[f"{label}_not_issued"] = planned[role] - stats.issued
    row["max_wait_ms"] = max(row["max_read_wait_ms"], row["max_write_wait_ms"])
    row["alerts"] = row["read_alerts"] + row["write_alerts"]
    return row


def aggregate(rows: Iterable[dict]) -> list[dict]:
    groups = defaultdict(list)
    for row in rows:
        groups[row["mode"], row["scenario"], row["algorithm"]].append(row)
    output = []
    for (mode, scenario, algorithm), group in sorted(groups.items()):
        result = {"mode": mode, "scenario": scenario, "algorithm": algorithm, "repeats": len(group)}
        averages = (*PRIMARY, "read_alerts", "write_alerts", "read_pending", "write_pending",
                    "read_unfinished", "write_unfinished", "read_not_issued", "write_not_issued",
                    "overlaps", "errors")
        maxima = {"max_wait_ms", "max_readers", "max_read_wait_ms", "max_write_wait_ms"}
        for key in dict.fromkeys((*averages, "max_read_wait_ms", "max_write_wait_ms")):
            samples = [row[key] for row in group if row[key] is not None]
            result[key] = (max(samples) if key in maxima else mean(samples)) if samples else None
        for key in ("read_per_s", "write_per_s"):
            result[f"{key}_sd"] = stdev(row[key] for row in group) if len(group) > 1 else None
        output.append(result)
    return output


def save_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def comparison_figure(rows: list[dict], metric: str = "throughput", dark: bool = False):
    from matplotlib.figure import Figure
    from matplotlib.ticker import MaxNLocator

    groups = defaultdict(list)
    for row in rows:
        groups[row["mode"], row["scenario"]].append(row)
    columns = min(len(groups), 2)
    height = (len(groups) + columns - 1) // columns
    paper, ink, grid = ("#111a28", "#dce8f6", "#314358") if dark else ("#ffffff", "#17283b", "#dde6ee")
    figure = Figure(figsize=(6.2 * columns, 2.75 * height + 0.45), facecolor=paper,
                    layout="constrained")
    axes = figure.subplots(height, columns, squeeze=False).flatten()
    if metric == "wait":
        keys, labels, unit = ("max_read_wait_ms", "max_write_wait_ms"), ("Reader", "Writer"), "Chờ tối đa (ms)"
        title = "Thời gian chờ theo vai trò"
    else:
        keys, labels, unit = ("read_per_s", "write_per_s"), ("Reader", "Writer"), "Thao tác / giây"
        title = "Throughput theo thuật toán"
    figure.suptitle(title, fontsize=14, color=ink, fontweight="bold")
    for axis, ((mode, scenario), group) in zip(axes, groups.items()):
        axis.set_facecolor(paper)
        axis.set_title(f"{scenario} · {SCENARIOS[scenario].name} · {mode}", color=ink, loc="left", fontsize=10)
        positions = list(range(len(group)))
        for index, (key, label, color) in enumerate(zip(keys, labels, ("#2c9bca", "#df8c46"))):
            axis.bar([p + (index - 0.5) * 0.36 for p in positions], [row[key] for row in group],
                     width=0.34, color=color, label=label, zorder=2)
        axis.set_xticks(positions, [row["algorithm"] for row in group], color=ink)
        axis.set_ylabel(unit, color=ink, fontsize=9)
        axis.tick_params(colors=ink, length=0, labelsize=8)
        axis.yaxis.set_major_locator(MaxNLocator(nbins=4))
        axis.grid(axis="y", color=grid, linewidth=0.6)
        for spine in axis.spines.values():
            spine.set_visible(False)
        legend = axis.legend(frameon=False, fontsize=8, loc="upper right")
        for label in legend.get_texts():
            label.set_color(ink)
    for axis in axes[len(groups):]:
        axis.set_visible(False)
    return figure
