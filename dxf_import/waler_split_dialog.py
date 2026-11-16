"""One distance field; Tk widgets are injected by the existing DXF dialog."""

from __future__ import annotations

from typing import Any

from .models import DXFImportError


class WalerSplitDialog:
    def __init__(self, dialog: Any, member_id: str, baseline: Any) -> None:
        self.dialog, self.member_id, self.baseline = dialog, member_id, baseline
        tk, ttk = dialog.tk, dialog.ttk
        self.window = tk.Toplevel(dialog.window)
        self.window.title("切割圍令")
        self.window.transient(dialog.window)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _event: self.close())
        body = ttk.Frame(self.window, padding=14)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        start = baseline.parent_line[0]
        ttk.Label(body, text=f"{member_id}　起點 ({start[0]:g}, {start[1]:g})　長度 {baseline.length_mm:g} mm",
                  wraplength=460).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        ttk.Label(body, text="距起點距離（mm）").grid(row=1, column=0, sticky="w", padx=(0, 12))
        self.distance = tk.StringVar()
        self.entry = ttk.Entry(body, textvariable=self.distance, width=20)
        self.entry.grid(row=1, column=1, sticky="ew")
        self.status = tk.StringVar()
        ttk.Label(body, textvariable=self.status, foreground="#b71c1c", wraplength=460, justify="left").grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=8)
        footer = ttk.Frame(body)
        footer.grid(row=3, column=0, columnspan=2, sticky="e")
        ttk.Button(footer, text="取消", command=self.close).pack(side="right", padx=(8, 0))
        self.apply_button = ttk.Button(footer, text="切割", command=self.apply)
        self.apply_button.pack(side="right")
        self.window.bind("<Return>", lambda _event: self.apply())
        self.entry.focus_set()

    def close(self) -> None:
        self.window.destroy()
        self.dialog.waler_split_editor = None

    def apply(self) -> None:
        if not self.window.winfo_exists():
            return
        try:
            workflow = self.dialog.review_workflow
            plan = workflow.plan_waler_split(self.member_id, self.distance.get(), expected_baseline=self.baseline)
            mutation = workflow.commit_waler_split(plan)
        except (DXFImportError, ValueError) as exc:
            self.status.set(str(exc))
            self.entry.focus_set()
            return
        subject = plan.post.child_subjects[0]
        self.close()
        self.dialog._finish_waler_split_mutation(mutation, subject=subject)
