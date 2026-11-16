"""Two views of the same canonical member history, without implicit selection."""
import tkinter as tk
from tkinter import ttk, scrolledtext
from typing import Literal
from bracing_optimizer.application.result_status import status_rows, status_text, verdict_reason, STATE_LABELS

from bracing_optimizer.application.result_status import BATCH_SOURCE_LABELS as SOURCE_LABELS
from bracing_optimizer.application.result_status import batch_source_label


class ResultHistoryPanel(ttk.Frame):
    def __init__(self, parent, app, *, view: Literal["members", "batches"] = "members") -> None:
        if view not in ("members", "batches"):
            raise ValueError(f"Unknown result history view: {view}")
        super().__init__(parent)
        self.app = app
        self.view = view
        self.columnconfigure(0, weight=1)
        for row, minimum, weight in ((0, 65, 2), (3, 65, 2), (6, 35, 1)):
            self.rowconfigure(row, minsize=minimum, weight=weight)
        if view == "members":
            self.members = self._tree(self, ("kind", "id", "zone", "count", "selected", "source", "state"),
                                  ("類型", "編號", "目前分區", "方案數", "勾選方案", "來源", "單支狀態"), height=7)
            self.members.bind("<<TreeviewSelect>>", self._show_member)
            self.source_tree = self.members
        else:
            self.batches = self._tree(self, ("sequence", "source", "time", "count", "selected"),
                                  ("批次", "計算入口", "原時間", "現存構件數", "目前使用數"), height=7)
            self.batches.bind("<<TreeviewSelect>>", self._show_batch)
            self.source_tree = self.batches
            self.use_batch_button = ttk.Button(self, text="選用此批方案", command=self._use_batch)
            self.use_batch_button.grid(row=1, column=0, sticky="e", pady=4)
        self.selection_hint = ttk.Label(self)
        self.selection_hint.grid(row=2, column=0, sticky="ew", pady=4)
        self.plans = self._tree(self, ("selected", "sequence", "origin", "time", "state", "reason"),
                               ("勾選", "方案／批次", "來源", "人工修改時間", "單支狀態", "原因"), row=3, height=5)
        self.plans.bind("<<TreeviewSelect>>", self._preview)
        self.plans.bind("<ButtonRelease-1>", self._click)
        self.plans.bind("<space>", lambda _event: self._toggle())
        self.plans.bind("<Double-1>", self._edit)
        buttons = ttk.Frame(self)
        buttons.grid(row=4, column=0, sticky="ew")
        self.toggle_button = ttk.Button(buttons, text="勾選／取消所選方案", command=self._toggle)
        self.toggle_button.pack(side="left")
        self.edit_button = ttk.Button(buttons, text="編輯所選方案", command=self._edit)
        self.edit_button.pack(side="left", padx=6)
        self.canvas = tk.Canvas(self, height=75, background="white")
        self.canvas.grid(row=5, column=0, sticky="ew", pady=5)
        self.canvas.bind("<Configure>", self._preview)
        self.details = scrolledtext.ScrolledText(self, height=4, state="disabled", wrap="word")
        self.details.frame.grid(row=6, column=0, sticky="nsew")
        self.bind("<Configure>", self._resize_hint)
        self._member_refs = {}
        self._configure_view()

    def _configure_view(self):
        batch_view = self.view == "batches"
        self.toggle_button.state(["disabled"] if batch_view else ["!disabled"])
        self.plans.heading("selected", text="目前選用" if batch_view else "勾選")
        self.selection_hint.configure(text=(
            "計算紀錄僅供預覽；按「選用此批方案」才套用，套用後請按結果驗證。雙擊歷史方案可人工修改。"
            if batch_view else
            "選取列只預覽；勾選後，請按結果驗證。雙擊歷史方案可人工修改。"))

    @staticmethod
    def _tree(parent, columns, labels, *, row=0, **kwargs):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, sticky="nsew")
        tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse", **kwargs)
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(frame, command=tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        horizontal = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        horizontal.grid(row=1, column=0, sticky="ew")
        tree.configure(yscrollcommand=scroll.set, xscrollcommand=horizontal.set)
        widths = {"kind": 70, "id": 85, "zone": 85, "count": 60,
                  "selected": 90, "source": 100, "state": 110, "reason": 360}
        for column, label in zip(columns, labels):
            tree.heading(column, text=label)
            tree.column(column, width=widths.get(column, 130), minwidth=45 if column == "count" else 65)
        return tree

    def _resize_hint(self, event):
        self.selection_hint.configure(wraplength=max(100, event.width - 8))

    def reset_view(self) -> None:
        """Clear temporary browsing state when changing projects."""
        self.source_tree.selection_remove(*self.source_tree.selection())
        self._show_plans(())

    def refresh(self) -> None:
        data, results = self.app._ensure_project_data(), self.app._ensure_project_results()
        history = results.enable_history()
        self.history = history
        old_source = self.source_tree.selection()
        self.source_tree.delete(*self.source_tree.get_children())
        if self.view == "members":
            self._refresh_members(data, results)
        else:
            for key, batch in sorted(history.batches.items(), key=lambda item: item[1].sequence):
                used = sum(key in history.selected_plan_ids.values() for key in batch.plan_ids)
                self.batches.insert("", "end", iid=key, values=(batch.sequence, batch_source_label(batch), batch.calculated_at or "未知",
                                                                   len(batch.plan_ids), used))
        if old_source and self.source_tree.exists(old_source[0]):
            self.source_tree.selection_set(old_source)
        if self.view == "batches":
            self._show_batch()
        else:
            self._show_member()

    def _refresh_members(self, data, results):
        history = self.history
        self._member_refs = {}
        zones = {("support", str(row["StrutID"])): row.get("Zoning", "") for row in data.struts}
        zones.update({("waler", str(row["WalerID"])): row.get("Zoning", "") for row in data.walers})
        for row in status_rows(data, results):
            ref = (row.member_kind, row.member_id)
            key = f"member:{row.member_kind}:{row.member_id}"
            self._member_refs[key] = ref
            records = [r for r in history.plan_records.values() if r.member == ref]
            chosen = history.plan_records.get(row.plan_id)
            batch = history.batches.get(chosen.batch_id) if chosen else None
            self.members.insert("", "end", iid=key, values=("支撐" if row.member_kind == "support" else "圍令",
                row.member_id, zones.get(ref, ""), len(records), f"批次 {batch.sequence}" if batch else "待解多選" if ref in history.legacy_selection_conflicts else "未完成",
                (("人工修改／" if chosen.origin == "manual" else "") + batch_source_label(batch)) if chosen else "", STATE_LABELS[row.state]))

    def _show_plans(self, ids):
        old_plan = self.plans.selection()
        self.plans.delete(*self.plans.get_children())
        current = self.history.current_validation["plans"] if hasattr(self, "history") else {}
        for key in ids:
            record = self.history.plan_records[key]
            batch = self.history.batches[record.batch_id]
            verdict = current[key]
            self.plans.insert("", "end", iid=key, values=("☑" if key in self.history.selected_plan_ids.values() else "☐",
                f"{record.member_id}／批次 {batch.sequence}", ("人工修改／" if record.origin == "manual" else "") + batch_source_label(batch),
                record.calculation.get("manual_modified_at", ""), status_text(verdict), verdict_reason(verdict)))
        self.canvas.delete("all")
        self._details("")
        if old_plan and self.plans.exists(old_plan[0]):
            self.plans.selection_set(old_plan)
            self._preview()

    def _show_member(self, _event=None):
        if self.view != "members" or not hasattr(self, "history"):
            return
        selection = self.members.selection()
        ref = self._member_refs.get(selection[0]) if selection else None
        self._show_plans([key for key, record in self.history.plan_records.items() if record.member == ref])
        if ref in self.history.legacy_selection_conflicts:
            self._details("舊檔有多個勾選方案；所有歷史均已保留，請明確勾選其中一案。")

    def _show_batch(self, _event=None):
        if self.view != "batches" or not hasattr(self, "history"):
            return
        selection = self.batches.selection()
        batch = self.history.batches.get(selection[0]) if selection else None
        self._show_plans(batch.plan_ids if batch else ())

    def _preview(self, _event=None):
        selection = self.plans.selection()
        if not selection:
            return
        record = self.history.plan_records[selection[0]]
        self.canvas.delete("all")
        scale = max(self.canvas.winfo_width() - 40, 1) / sum(length for _, length in record.pieces)
        position = 20
        for kind, length in record.pieces:
            end = position + length * scale
            self.canvas.create_rectangle(position, 20, end, 45, fill={"steel": "#607d8b", "shim": "#9b6dcc", "jack": "#f3a638"}[kind])
            self.canvas.create_text((position + end) / 2, 65, text=f"{length:g}")
            position = end
        verdict = self.history.current_validation["plans"][record.plan_id]
        self._details(f"{record.member_id}：{status_text(verdict)}\n{verdict_reason(verdict)}\n" +
                      "\n".join(str(issue.get("message", issue)) for issue in verdict.get("issues", [])))

    def _details(self, text):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("end", text)
        self.details.configure(state="disabled")

    def _click(self, event):
        if self.plans.identify_column(event.x) == "#1" and self.plans.identify_region(event.x, event.y) == "cell":
            row = self.plans.identify_row(event.y)
            if row:
                self.plans.selection_set(row)
                self._toggle()

    def _toggle(self):
        if self.view == "batches":
            return "break"
        selection = self.plans.selection()
        if selection:
            self.app._select_history_plan(selection[0])
        return "break"

    def _use_batch(self):
        if self.view != "batches":
            return
        selection = self.batches.selection()
        if selection:
            self.app._select_history_batch(selection[0])

    def _edit(self, _event=None):
        selection = self.plans.selection()
        if selection:
            record = self.history.plan_records[selection[0]]
            if record.member_kind == "support":
                self.app._open_support_plan_editor(record.batch_id, record.member_id)
            else:
                self.app._open_waler_plan_editor(record.plan_id)
        return "break"
