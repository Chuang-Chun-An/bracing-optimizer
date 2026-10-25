"""Scrollable confirmation for a large, already-computed engineering impact."""

import tkinter as tk
from tkinter import scrolledtext, ttk


class EngineeringImpactDialog:
    def __init__(self, parent, message: str):
        self.accepted = False
        self.previous_grab = parent.grab_current()
        self.window = tk.Toplevel(parent)
        self.window.title("確認工程修改影響")
        self.window.transient(parent)
        self.window.geometry("760x580")
        self.window.minsize(480, 320)
        body = scrolledtext.ScrolledText(self.window, wrap="word", padx=12, pady=12)
        body.pack(fill="both", expand=True, padx=10, pady=10)
        body.insert("1.0", message)
        body.configure(state="disabled")
        footer = ttk.Frame(self.window)
        footer.pack(fill="x", padx=12, pady=(0, 12))
        ttk.Button(footer, text="確認修改", command=self._accept).pack(side="right", padx=6)
        cancel = ttk.Button(footer, text="取消", command=self.window.destroy)
        cancel.pack(side="right", padx=6)
        self.window.protocol("WM_DELETE_WINDOW", self.window.destroy)
        self.window.bind("<Escape>", lambda _event: self.window.destroy())
        self.window.grab_set()
        cancel.focus_set()

    def _accept(self):
        self.accepted = True
        self.window.destroy()

    def open(self) -> bool:
        try:
            self.window.wait_window()
            return self.accepted
        finally:
            if self.previous_grab is not None and self.previous_grab.winfo_exists():
                self.previous_grab.grab_set()
