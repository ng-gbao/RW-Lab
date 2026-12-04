import gc
from pathlib import Path
from threading import Event, enumerate as enumerate_threads
from time import perf_counter
import tkinter as tk

from gui.app import App


def until(app, condition, timeout=6):
    deadline = perf_counter() + timeout
    tick = Event()
    while perf_counter() < deadline:
        app.update()
        if condition():
            return
        tick.wait(0.01)
    assert condition()


def test_windows_tk_end_to_end(monkeypatch):
    try:
        exercise_tk(monkeypatch)
    finally:
        # Tk/Matplotlib form cycles. Collect them on their owning thread before
        # subsequent tests start worker threads that might otherwise trigger GC.
        gc.collect()


def exercise_tk(monkeypatch):
    app = App()
    callback_errors = []
    app.report_callback_exception = lambda *error: callback_errors.append(error)
    csv_path = Path("results/_smoke/gui-summary.csv")
    png_path = csv_path.with_suffix(".png")
    app.update()
    try:
        assert len(app.tabs.tabs()) == 3
        live = app.simulation_view
        live.inputs["algorithm"].set("A01 · No Lock")
        live.inputs["readers"].set("0")
        live.inputs["writers"].set("5")
        live.inputs["interval"].set("5")
        live.inputs["write"].set("100")
        live.inputs["duration"].set("2")
        live.start_button.invoke()
        until(app, lambda: "Chồng lấn" in live.warnings.get())
        live.stop_button.invoke()
        until(app, lambda: live.reset_button.instate(["!disabled"]) and not live.running)
        assert len(live.tree.get_children()) == 5
        assert all(live.tree.set(row, "state") == "STOPPED" for row in live.tree.get_children())

        log = app.log_view
        app.tabs.select(log)
        log.role.set("Writer")
        log.issues_only.set(True)
        log.refresh()
        assert any(log.tree.set(row, "type") == "RACE" for row in log.tree.get_children())
        assert all(log.tree.set(row, "thread").startswith("W-") for row in log.tree.get_children())
        app.tabs.select(live)
        live.reset_button.invoke()
        assert not live.tree.get_children() and not log.history

        bench = app.benchmark_view
        app.tabs.select(bench)
        bench.inputs["algorithm"].set("A05 · Fair FIFO")
        bench.inputs["duration"].set("0.2")
        bench.inputs["repeats"].set("2")
        bench.run_button.invoke()
        until(app, lambda: bench.canvas is not None)
        assert len(bench.tree.get_children()) == 1
        assert bench.progress["value"] == 2
        canvas = bench.canvas
        bench.chart_mode.set("Chờ tối đa")
        bench.draw()
        assert bench.canvas is canvas
        assert canvas.figure.axes[0].get_ylabel() == "Chờ tối đa (ms)"
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        files = iter((csv_path, png_path))
        monkeypatch.setattr("gui.benchmark_view.filedialog.asksaveasfilename", lambda **_: str(next(files)))
        bench.csv_button.invoke()
        bench.png_button.invoke()
        assert "A05" in csv_path.read_text(encoding="utf-8-sig")
        assert png_path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

        bench.inputs["algorithm"].set("Tất cả")
        bench.inputs["duration"].set("0.15")
        bench.inputs["repeats"].set("1")
        bench.run_button.invoke()
        until(app, lambda: not bench.running and len(bench.rows) == 6)
        assert bench.canvas is canvas
        assert len(bench.tree.get_children()) == 6

        bench.inputs["duration"].set("5")
        bench.run_button.invoke()
        assert bench.running
        app.close()
        until(app, lambda: not app.winfo_exists())
    except tk.TclError:
        # Tcl's destroy invalidates winfo commands. Only accept it after clean close.
        assert app._closing and not app.benchmark_view.running and not app.simulation_view.running
    finally:
        if not app._closing:
            app.close()
            try:
                until(app, lambda: not app.winfo_exists())
            except tk.TclError:
                pass
        for path in (csv_path, png_path):
            path.unlink(missing_ok=True)
    assert not callback_errors
    assert not any(thread.name.startswith("RW-") for thread in enumerate_threads())
