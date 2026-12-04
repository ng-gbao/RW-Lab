import tkinter as tk
from tkinter import ttk

from .benchmark_view import BenchmarkView
from .log_view import LogView
from .simulation_view import SimulationView


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RW-Lab | Readers–Writers")
        self.geometry("1140x760")
        self.minsize(1010, 630)
        self._closing = False
        self._style()

        header = ttk.Frame(self, padding=(18, 12, 18, 9))
        header.pack(fill="x")
        ttk.Label(header, text="RW-Lab", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="Mô phỏng đồng bộ hóa Readers–Writers", style="Muted.TLabel").pack(side="left", padx=16)
        self.tabs = ttk.Notebook(self, padding=(12, 0, 12, 12))
        self.tabs.pack(fill="both", expand=True)
        self.log_view = LogView(self.tabs)
        self.simulation_view = SimulationView(self.tabs, self.log_view, lambda: self.benchmark_view.running)
        self.benchmark_view = BenchmarkView(self.tabs, lambda: self.simulation_view.running)
        self.tabs.add(self.simulation_view, text="Live Simulation")
        self.tabs.add(self.benchmark_view, text="Benchmark")
        self.tabs.add(self.log_view, text="Event Log")
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(75, self._tick)

    def _style(self):
        background, panel, text, muted = "#0c1420", "#111a28", "#e2ebf4", "#a4bad0"
        self.configure(background=background)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=background, foreground=text, font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"), foreground="#8fe4d4")
        style.configure("Muted.TLabel", foreground=muted)
        style.configure("Panel.TFrame", background=panel)
        style.configure("Panel.TLabel", background=panel)
        style.configure("Warning.TLabel", background=panel, foreground="#ffbc84")
        style.configure("TLabelframe", bordercolor="#304459")
        style.configure("TNotebook", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(17, 8), background=panel, bordercolor=background)
        style.map("TNotebook.Tab", background=[("selected", "#23465b")])
        style.configure("Treeview", fieldbackground=panel, background=panel, rowheight=25, borderwidth=0)
        style.configure("Treeview.Heading", background="#223448", foreground=text, padding=5, relief="flat")
        style.map("Treeview", background=[("selected", "#244d62")])
        style.configure("TEntry", fieldbackground="#172638", insertcolor=text, bordercolor="#304459")
        style.configure("TCombobox", fieldbackground="#172638", arrowcolor=text, bordercolor="#304459")
        style.map("TCombobox", fieldbackground=[("readonly", "#172638")], foreground=[("readonly", text)])
        self.option_add("*TCombobox*Listbox.background", "#172638")
        self.option_add("*TCombobox*Listbox.foreground", text)
        style.configure("TButton", background="#223448", bordercolor="#304459", padding=(11, 5))
        style.map("TButton", background=[("active", "#2a5469")], foreground=[("disabled", "#70859b")])
        style.configure("Accent.TButton", background="#296c70", font=("Segoe UI", 10, "bold"))
        style.configure("Horizontal.TProgressbar", background="#55c8b7", troughcolor=panel)
        for orientation in ("Vertical", "Horizontal"):
            style.configure(f"{orientation}.TScrollbar", background="#294057", troughcolor=panel, arrowcolor=text)

    def _tick(self):
        self.simulation_view.refresh()
        self.benchmark_view.refresh(closing=self._closing)
        if self._closing and not self.simulation_view.running and not self.benchmark_view.running:
            self.destroy()
        else:
            self.after(75, self._tick)

    def close(self):
        self._closing = True
        self.simulation_view.stop()
        self.benchmark_view.stop()
        self.withdraw()
