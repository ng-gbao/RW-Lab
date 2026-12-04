from collections import deque
from tkinter import BooleanVar, StringVar, ttk

from .widgets import table

ISSUES = {"STARVATION_ALERT", "RACE", "INTEGRITY", "ERROR"}


class LogView(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=16)
        self.history = deque(maxlen=1500)
        self.serial = 0
        self.role = StringVar(value="Tất cả")
        self.issues_only = BooleanVar()
        controls = ttk.Frame(self)
        controls.pack(fill="x", pady=(0, 10))
        ttk.Label(controls, text="Vai trò").pack(side="left", padx=(0, 8))
        roles = ttk.Combobox(controls, textvariable=self.role, width=13, state="readonly",
                            values=("Tất cả", "Reader", "Writer"))
        roles.pack(side="left")
        roles.bind("<<ComboboxSelected>>", lambda _: self.refresh())
        ttk.Checkbutton(controls, text="Chỉ cảnh báo và lỗi", variable=self.issues_only,
                        command=self.refresh).pack(side="left", padx=15)
        frame, self.tree = table(self, {
            "time": ("Thời điểm (s)", 110, "e", False),
            "thread": ("Thread ID", 100, "w", False),
            "type": ("Sự kiện", 160, "w", False),
            "content": ("Nội dung", 520, "w", True),
        })
        frame.pack(fill="both", expand=True)
        self.tree.tag_configure("issue", foreground="#ffbc84")

    def append(self, events):
        follow_tail = self.tree.yview()[1] >= 0.99
        for event in events:
            if len(self.history) == self.history.maxlen:
                oldest, _ = self.history[0]
                if self.tree.exists(oldest):
                    self.tree.delete(oldest)
            self.serial += 1
            key = str(self.serial)
            self.history.append((key, event))
            self._insert(key, event)
        if follow_tail and events:
            self.tree.yview_moveto(1)

    def _insert(self, key, event):
        role = self.role.get()
        issue = event.kind in ISSUES
        if role != "Tất cả" and role[0] != event.role:
            return
        if self.issues_only.get() and not issue:
            return
        self.tree.insert("", "end", iid=key, tags=("issue",) if issue else (),
                         values=(f"{event.elapsed:.3f}", event.thread, event.kind, event.message))

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for key, event in self.history:
            self._insert(key, event)

    def clear(self):
        self.history.clear()
        self.refresh()
