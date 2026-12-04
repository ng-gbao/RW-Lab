from pathlib import Path
from queue import Empty, Queue
from threading import Event, Thread
from tkinter import StringVar, filedialog, messagebox, ttk

from algorithms import ALGORITHMS
from benchmark.metrics import PRIMARY, aggregate, comparison_figure, save_csv
from benchmark.runner import run_benchmark
from benchmark.scenarios import SCENARIOS
from .widgets import table

SCENARIO_LABELS = {f"{key} · {scenario.name}": key for key, scenario in SCENARIOS.items()}


class BenchmarkView(ttk.Frame):
    def __init__(self, parent, simulation_running):
        super().__init__(parent, padding=16)
        self.simulation_running = simulation_running
        self.thread = None
        self.cancel = Event()
        self.messages = Queue()
        self.raw = []
        self.rows = []
        self.canvas = None
        self.status = StringVar(value="Sẵn sàng")
        self.inputs = {}

        settings = ttk.LabelFrame(self, text="Cấu hình benchmark", padding=10)
        settings.pack(fill="x", pady=(0, 10))
        fields = (
            ("algorithm", "Thuật toán", "Tất cả",
             ("Tất cả", *(f"{key} · {name}" for key, (name, _) in ALGORITHMS.items()))),
            ("scenario", "Kịch bản", next(iter(SCENARIO_LABELS)), tuple(SCENARIO_LABELS)),
            ("mode", "Tài nguyên", "Data Store", ("Counter", "Data Store")),
            ("duration", "Giây / lần", "1.5", ()),
            ("repeats", "Số lần lặp", "3", ()), ("seed", "Seed", "42", ()),
        )
        for column, (key, label, default, options) in enumerate(fields):
            settings.columnconfigure(column, weight=1)
            ttk.Label(settings, text=label).grid(row=0, column=column, sticky="w", padx=3)
            value = self.inputs[key] = StringVar(value=default)
            widget = (ttk.Combobox(settings, textvariable=value, values=options, state="readonly", width=25)
                      if options else ttk.Entry(settings, textvariable=value, width=9))
            widget.grid(row=1, column=column, sticky="ew", padx=3, pady=(3, 0))

        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(0, 8))
        self.run_button = ttk.Button(controls, text="Chạy benchmark", command=self.start, style="Accent.TButton")
        self.stop_button = ttk.Button(controls, text="Dừng", command=self.stop, state="disabled")
        self.csv_button = ttk.Button(controls, text="Xuất CSV", command=self.export_csv, state="disabled")
        self.png_button = ttk.Button(controls, text="Xuất PNG", command=self.export_png, state="disabled")
        for button in (self.run_button, self.stop_button, self.csv_button, self.png_button):
            button.pack(side="left", padx=(0, 8))
        ttk.Label(controls, textvariable=self.status).pack(side="right")
        self.progress = ttk.Progressbar(self, mode="determinate")
        self.progress.pack(fill="x", pady=(0, 10))

        panes = ttk.Panedwindow(self, orient="vertical")
        panes.pack(fill="both", expand=True)
        columns = {"algorithm": ("Thuật toán", 155, "w", True)}
        columns.update({key: (label, 99, "e", True) for key, label in PRIMARY.items()})
        frame, self.tree = table(panes, columns, height=6)
        panes.add(frame, weight=1)
        self.chart = ttk.Frame(panes, style="Panel.TFrame", padding=8)
        panes.add(self.chart, weight=2)
        self.chart_mode = StringVar(value="Throughput")
        modes = ttk.Combobox(self.chart, values=("Throughput", "Chờ tối đa"), state="readonly",
                             textvariable=self.chart_mode, width=15)
        modes.pack(anchor="e")
        modes.bind("<<ComboboxSelected>>", lambda _: self.draw())

    @property
    def running(self):
        return self.thread is not None

    def start(self):
        if self.running or self.simulation_running():
            return
        values = {key: var.get() for key, var in self.inputs.items()}
        try:
            duration, repeats, seed = float(values["duration"]), int(values["repeats"]), int(values["seed"])
            algorithms = tuple(ALGORITHMS) if values["algorithm"] == "Tất cả" else (values["algorithm"].split()[0],)
            scenario = SCENARIO_LABELS[values["scenario"]]
            SCENARIOS[scenario].config(algorithms[0], duration, seed, values["mode"])
            if not 1 <= repeats <= 30:
                raise ValueError("Số lần lặp phải từ 1 đến 30")
        except (ValueError, KeyError) as error:
            messagebox.showerror("Cấu hình benchmark", str(error), parent=self)
            return

        def run():
            try:
                rows = run_benchmark(algorithms, (scenario,), duration, repeats, seed, values["mode"],
                                     cancel=self.cancel, progress=lambda n, total, row:
                                     self.messages.put(("progress", (n, total, row["algorithm"]))))
                self.messages.put(("done", rows))
            except Exception as error:
                self.messages.put(("error", str(error)))

        self.raw, self.rows = [], []
        self.tree.delete(*self.tree.get_children())
        self.draw()
        self.cancel.clear()
        self.progress.configure(value=0, maximum=len(algorithms) * repeats)
        self.status.set("Đang đo…")
        self.thread = Thread(target=run, name="RW-Benchmark", daemon=False)
        self.thread.start()
        self.refresh()

    def stop(self):
        if self.running:
            self.cancel.set()

    def refresh(self, closing=False):
        try:
            while True:
                kind, value = self.messages.get_nowait()
                if kind == "progress":
                    completed, total, algorithm = value
                    self.progress.configure(value=completed)
                    self.status.set(f"{completed}/{total} · {algorithm}")
                    continue
                self.thread.join()
                self.thread = None
                if kind == "done":
                    self.raw = value
                    self.rows = aggregate(value)
                    prefix = "Đã dừng" if self.cancel.is_set() else "Hoàn thành"
                    self.status.set(f"{prefix} · {len(value)} lượt")
                    if not closing:
                        self.show_results()
                else:
                    self.status.set("Benchmark gặp lỗi")
                    if not closing:
                        messagebox.showerror("Benchmark", value, parent=self)
        except Empty:
            pass
        self.run_button.configure(state="disabled" if self.running or self.simulation_running() else "normal")
        self.stop_button.configure(state="normal" if self.running and not self.cancel.is_set() else "disabled")
        self.csv_button.configure(state="normal" if self.rows else "disabled")
        self.png_button.configure(state="normal" if self.rows else "disabled")

    def show_results(self):
        for row in self.rows:
            algorithm = row["algorithm"]
            numbers = ["—" if row[key] is None else f"{row[key]:.2f}" for key in PRIMARY]
            self.tree.insert("", "end", values=(f"{algorithm} · {ALGORITHMS[algorithm][0]}", *numbers))
        self.draw()

    def figure(self, dark=False):
        metric = "wait" if self.chart_mode.get() == "Chờ tối đa" else "throughput"
        return comparison_figure(self.rows, metric=metric, dark=dark)

    def draw(self):
        if not self.rows:
            if self.canvas is not None:
                self.canvas.get_tk_widget().pack_forget()
            return
        figure = self.figure(dark=True)
        if self.canvas is None:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            self.canvas = FigureCanvasTkAgg(figure, master=self.chart)
        else:
            figure.set_size_inches(self.canvas.figure.get_size_inches())
            self.canvas.figure = figure
            figure.set_canvas(self.canvas)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, pady=(5, 0))
        self.canvas.draw_idle()

    def export_csv(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".csv", initialfile="summary.csv",
                                            filetypes=[("CSV", "*.csv")])
        if path:
            try:
                save_csv(Path(path), self.rows)
            except OSError as error:
                messagebox.showerror("Xuất CSV", str(error), parent=self)

    def export_png(self):
        path = filedialog.asksaveasfilename(parent=self, defaultextension=".png", initialfile="benchmark.png",
                                            filetypes=[("PNG", "*.png")])
        if path:
            try:
                self.figure().savefig(path, dpi=150)
            except OSError as error:
                messagebox.showerror("Xuất PNG", str(error), parent=self)
