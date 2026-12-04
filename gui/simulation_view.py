from queue import Empty
from tkinter import StringVar, messagebox, ttk

from algorithms import ALGORITHMS
from core.simulation import Config, Simulation
from .widgets import table

ALGORITHM_LABELS = {f"{key} · {name}": key for key, (name, _) in ALGORITHMS.items()}


class SimulationView(ttk.Frame):
    def __init__(self, parent, log_view, benchmark_running):
        super().__init__(parent, padding=16)
        self.log_view = log_view
        self.benchmark_running = benchmark_running
        self.simulation = None
        self.stopping = False
        self.status = StringVar(value="Sẵn sàng")
        self.activity = StringVar(value="Active R 0 / W 0     Waiting R 0 / W 0")
        self.resource = StringVar(value="Tài nguyên  0")
        self.operations = StringVar(value="Hoàn thành trong cửa sổ  R 0 / W 0")
        self.warnings = StringVar()
        self.inputs = {}

        settings = ttk.LabelFrame(self, text="Cấu hình mô phỏng", padding=12)
        settings.pack(fill="x", pady=(0, 12))
        fields = (
            ("algorithm", "Thuật toán", tuple(ALGORITHM_LABELS)[4], tuple(ALGORITHM_LABELS)),
            ("mode", "Tài nguyên", "Counter", ("Counter", "Data Store")),
            ("readers", "Reader", "3", ()), ("writers", "Writer", "2", ()),
            ("seed", "Seed", "42", ()), ("read", "Đọc (ms)", "60", ()),
            ("write", "Ghi (ms)", "85", ()), ("interval", "Chu kỳ / thread (ms)", "110", ()),
            ("duration", "Thời lượng (s)", "10", ()), ("alert", "Ngưỡng chờ (ms)", "250", ()),
        )
        for index, (key, label, default, options) in enumerate(fields):
            row, column = divmod(index, 5)
            settings.columnconfigure(column, weight=1)
            ttk.Label(settings, text=label).grid(row=row * 2, column=column, sticky="w", padx=4)
            value = self.inputs[key] = StringVar(value=default)
            widget = (ttk.Combobox(settings, textvariable=value, values=options, state="readonly", width=25)
                      if options else ttk.Entry(settings, textvariable=value, width=12))
            widget.grid(row=row * 2 + 1, column=column, sticky="ew", padx=4, pady=(3, 7))

        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(0, 10))
        self.start_button = ttk.Button(controls, text="Start", command=self.start, style="Accent.TButton")
        self.stop_button = ttk.Button(controls, text="Stop", command=self.stop, state="disabled")
        self.reset_button = ttk.Button(controls, text="Reset", command=self.reset)
        for button in (self.start_button, self.stop_button, self.reset_button):
            button.pack(side="left", padx=(0, 8))
        ttk.Label(controls, textvariable=self.status).pack(side="right")
        summary = ttk.Frame(self, style="Panel.TFrame", padding=10)
        summary.pack(fill="x", pady=(0, 10))
        ttk.Label(summary, textvariable=self.activity, style="Panel.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(summary, textvariable=self.resource, style="Panel.TLabel").grid(row=0, column=1, sticky="w", padx=24)
        ttk.Label(summary, textvariable=self.operations, style="Panel.TLabel").grid(row=1, column=0, sticky="w")
        ttk.Label(summary, textvariable=self.warnings, style="Warning.TLabel", wraplength=900).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(3, 0))
        frame, self.tree = table(self, {
            "thread": ("Thread ID", 115, "w", False),
            "role": ("Vai trò", 110, "w", False),
            "state": ("Trạng thái", 155, "w", True),
            "wait": ("Chờ (ms)", 125, "e", False),
        })
        frame.pack(fill="both", expand=True)
        self.tree.tag_configure("waiting", foreground="#f2ba76")
        self.tree.tag_configure("active", foreground="#82dccd")

    @property
    def running(self):
        return self.simulation is not None and self.simulation.running

    def start(self):
        if self.running or self.benchmark_running():
            return
        values = {key: var.get() for key, var in self.inputs.items()}
        try:
            config = Config(algorithm=ALGORITHM_LABELS[values["algorithm"]],
                            readers=int(values["readers"]), writers=int(values["writers"]),
                            read_seconds=float(values["read"]) / 1000,
                            write_seconds=float(values["write"]) / 1000,
                            interval=float(values["interval"]) / 1000, duration=float(values["duration"]),
                            seed=int(values["seed"]), mode=values["mode"], alert_after=float(values["alert"]) / 1000)
            simulation = Simulation(config)
            simulation.start()
        except (ValueError, KeyError, RuntimeError) as error:
            messagebox.showerror("Cấu hình mô phỏng", str(error), parent=self)
            return
        self.reset()
        self.simulation = simulation
        self.refresh()

    def stop(self):
        if self.running:
            self.stopping = True
            self.simulation.stop()

    def reset(self):
        if self.running:
            return
        self.simulation = None
        self.stopping = False
        self.tree.delete(*self.tree.get_children())
        self.log_view.clear()
        self.status.set("Sẵn sàng")
        self.activity.set("Active R 0 / W 0     Waiting R 0 / W 0")
        self.resource.set("Tài nguyên  0")
        self.operations.set("Hoàn thành trong cửa sổ  R 0 / W 0")
        self.warnings.set("")

    def refresh(self):
        running = self.running
        self.start_button.configure(state="disabled" if running or self.benchmark_running() else "normal")
        self.stop_button.configure(state="normal" if running and not self.stopping else "disabled")
        self.reset_button.configure(state="disabled" if running else "normal")
        if self.simulation is None:
            return
        sim = self.simulation
        snapshot = sim.monitor.snapshot()
        status = "Đang dừng" if running and self.stopping else "Đang chạy" if running else "Đã kết thúc"
        self.status.set(f"{status} · {snapshot.elapsed:.2f} s")
        active, waiting = snapshot.active, snapshot.waiting
        lock = "No Lock" if sim.config.algorithm == "A01" else (
            "Đang ghi" if active["W"] else "Đang đọc" if active["R"] else "Rảnh")
        self.activity.set(f"{lock}   |   Active R {active['R']} / W {active['W']}   |   Waiting R {waiting['R']} / W {waiting['W']}")
        data = sim.resource.snapshot()
        label = f"version {data[0]} · balance {data[1]} · checksum {data[2]}" if isinstance(data, tuple) else str(data)
        self.resource.set(f"Tài nguyên  {label}")
        reads, writes = snapshot.stats["R"], snapshot.stats["W"]
        self.operations.set(f"Hoàn thành trong cửa sổ  R {reads.completed} / W {writes.completed}")
        flags = (("Chồng lấn", snapshot.overlaps), ("Lỗi dữ liệu", snapshot.integrity),
                 ("Vượt ngưỡng chờ", reads.alerts + writes.alerts), ("Lỗi worker", snapshot.errors),
                 ("Log bị bỏ", snapshot.dropped_logs))
        self.warnings.set("   |   ".join(f"{title} {count}" for title, count in flags if count))
        for name, thread in snapshot.threads.items():
            wait = f"{1000 * thread.last_wait:.1f}" if thread.state != "IDLE" else "—"
            values = (name, "Reader" if thread.role == "R" else "Writer", thread.state, wait)
            tag = {"WAITING": "waiting", "READING": "active", "WRITING": "active"}.get(thread.state)
            if self.tree.exists(name):
                self.tree.item(name, values=values, tags=(tag,) if tag else ())
            else:
                self.tree.insert("", "end", iid=name, values=values, tags=(tag,) if tag else ())
        events = []
        try:
            for _ in range(500):
                events.append(sim.events.get_nowait())
        except Empty:
            pass
        self.log_view.append(events)
