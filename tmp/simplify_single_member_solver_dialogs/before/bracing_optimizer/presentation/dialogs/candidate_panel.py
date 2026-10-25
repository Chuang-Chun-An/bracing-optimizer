"""Shared single-member candidate list, selected layout and details."""
import tkinter as tk
from tkinter import scrolledtext, ttk


def build_candidate_panel(owner, parent, columns):
    owner.candidate_tree = ttk.Treeview(
        parent, columns=tuple(name for name, _, _ in columns),
        show="headings", height=5, selectmode="browse",
    )
    for name, label, width in columns:
        owner.candidate_tree.heading(name, text=label)
        owner.candidate_tree.column(name, width=width, stretch=name == "pieces")
    owner.candidate_tree.pack(fill="x")
    owner.candidate_tree.bind("<<TreeviewSelect>>", owner._show_candidate)
    owner.preview = tk.Canvas(parent, height=145, background="white", highlightthickness=1)
    owner.preview.pack(fill="x", pady=8)
    owner.preview.bind("<Configure>", owner._show_candidate)
    owner.details = scrolledtext.ScrolledText(parent, height=10, state="disabled", wrap="word")
    owner.details.pack(fill="both", expand=True)


def build_candidate_buttons(owner, parent, run, apply, close, *, run_label="開始計算"):
    buttons = ttk.Frame(parent)
    buttons.pack(fill="x", pady=(10, 0))
    owner.run_button = ttk.Button(buttons, text=run_label, command=run)
    owner.run_button.pack(side="left")
    owner.apply_button = ttk.Button(buttons, text="套用選中方案", command=apply, state="disabled")
    owner.apply_button.pack(side="right")
    ttk.Button(buttons, text="取消／關閉", command=close).pack(side="right", padx=8)
