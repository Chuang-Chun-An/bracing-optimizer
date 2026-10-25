"""Session-only support alternatives with explicit atomic adoption."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from bracing_optimizer.algorithms.cancellation import SolverCancelled
from bracing_optimizer.application.solver_operation_registry import (
    CompletionDisposition, SnapshotState, SolverOperationUnavailable,
)
from bracing_optimizer.presentation.solver_stale_message import solver_stale_message
from .solver_dialog_base import SolverDialogThreadBridge
from window_layout import configure_responsive_dialog


PIECE_LABELS = {"steel": "鋼材", "jack": "Jack", "shim": "調整塊"}


def _piece_text(pieces):
    return " → ".join(f"{PIECE_LABELS[kind]} {length:g}" for kind, length in pieces)


class SingleSupportSelectionDialog:
    """An empty initial value makes every choice explicit, including containers."""
    def __init__(self, parent, choices, *, title="選擇單支支撐", prompt="請選擇要重算的支撐："):
        self.selected = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        self.dialog.geometry("460x170")
        ttk.Label(self.dialog, text=prompt, wraplength=420).pack(padx=16, pady=12, anchor="w")
        self.selection = tk.StringVar(self.dialog)
        ttk.Combobox(self.dialog, values=list(choices), textvariable=self.selection,
                     state="readonly").pack(fill="x", padx=16)
        buttons = ttk.Frame(self.dialog)
        buttons.pack(pady=16)
        ttk.Button(buttons, text="確定", command=self._accept).pack(side="left", padx=8)
        ttk.Button(buttons, text="取消", command=self.dialog.destroy).pack(side="left", padx=8)
        self.dialog.bind("<Escape>", lambda _event: self.dialog.destroy())

    def _accept(self):
        if self.selection.get():
            self.selected = self.selection.get()
            self.dialog.destroy()

    def open(self):
        self.dialog.wait_window()
        return self.selected


class SingleSupportSolverDialog(SolverDialogThreadBridge):
    def __init__(self, parent, request, optimizer, callback, *, operation_registry,
                 snapshot_handle, adoption_guard):
        self.request = request
        self.optimizer = optimizer
        self.callback = callback
        self.operation_registry = operation_registry
        self.snapshot_handle = snapshot_handle
        self.adoption_guard = adoption_guard
        self.search_result = None
        self._calculation_running = False
        self._snapshot_stale = False
        self._execution = None
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"單支支撐重算 — {request.support_id}")
        self.dialog.transient(parent)
        configure_responsive_dialog(self.dialog, parent, preferred_width=1000,
                                    preferred_height=780, minimum_width=760, minimum_height=580)
        self.dialog.grab_set()
        frame = ttk.Frame(self.dialog, padding=12)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"分區：{request.zoning}　替換容器：{request.result_id}　"
                  f"更新：{'、'.join(request.target.member_ids)}").pack(anchor="w")
        scope = "；".join(f"{n.relation}：" +
                         ("、".join(f"{member}（{source}）" for source, member in n.sources)
                          if n.unit else "無鄰支／不適用") for n in request.neighbors)
        ttk.Label(frame, text=scope, wraplength=940).pack(anchor="w", pady=6)
        ttk.Label(frame, text="局部已勾鄰支檢核；不是整組最佳化。切換預覽不會修改正式成果。"
                  "局部明細僅於本視窗顯示。", wraplength=940).pack(anchor="w")
        self.summary_var = tk.StringVar(self.dialog, "每支沿原流程保留最多 100 個候選，再篩選鄰支投影間距。")
        ttk.Label(frame, textvariable=self.summary_var, wraplength=940).pack(anchor="w", pady=8)
        self.candidate_tree = ttk.Treeview(frame, columns=("score", "gap", "minimum", "pieces"),
                                          show="headings", height=5, selectmode="browse")
        for name, text, width in (("score", "目標單支分數", 110), ("gap", "目標 Gap (mm)", 110),
                                  ("minimum", "局部最小間距 (mm)", 150), ("pieces", "材料順序", 520)):
            self.candidate_tree.heading(name, text=text)
            self.candidate_tree.column(name, width=width, stretch=name == "pieces")
        self.candidate_tree.pack(fill="x")
        self.candidate_tree.bind("<<TreeviewSelect>>", self._show_candidate)
        self.preview = tk.Canvas(frame, height=145, background="white", highlightthickness=1)
        self.preview.pack(fill="x", pady=8)
        self.preview.bind("<Configure>", self._show_candidate)
        self.details = scrolledtext.ScrolledText(frame, height=10, state="disabled", wrap="word")
        self.details.pack(fill="both", expand=True)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(10, 0))
        self.run_button = ttk.Button(buttons, text="開始重算", command=self._run_solver)
        self.run_button.pack(side="left")
        self.apply_button = ttk.Button(buttons, text="套用選中方案", command=self._apply, state="disabled")
        self.apply_button.pack(side="right")
        ttk.Button(buttons, text="取消／關閉", command=self._close).pack(side="right", padx=8)
        self.dialog.protocol("WM_DELETE_WINDOW", self._close)
        self.dialog.bind("<Escape>", lambda _event: self._close())
        self._initialize_ui_bridge()
        self.operation_registry.set_stale_listener(snapshot_handle, self._on_snapshot_stale)

    def _run_solver(self):
        if self._calculation_running or self._snapshot_stale:
            return
        try:
            self.adoption_guard()
            execution = self.operation_registry.start_execution(self.snapshot_handle)
        except (ValueError, RuntimeError, SolverOperationUnavailable) as exc:
            self.summary_var.set(str(exc))
            return
        self._execution = execution
        self.search_result = None
        self.candidate_tree.delete(*self.candidate_tree.get_children())
        self.preview.delete("all")
        self._set_details("")
        self.apply_button.configure(state="disabled")
        self.run_button.configure(state="disabled")
        self._calculation_running = True
        try:
            threading.Thread(target=self._worker, args=(execution,), daemon=True).start()
        except Exception as exc:
            self.operation_registry.abort_execution(self.snapshot_handle, execution.identity)
            self._calculation_running = False
            self.run_button.configure(state="normal")
            self.summary_var.set(f"無法啟動背景計算：{exc}")

    def _worker(self, execution):
        result, error = None, None
        try:
            result = self.optimizer.execute(
                self.request, cancellation_token=execution.cancellation_token,
                on_progress=lambda message: self._post_ui(
                    lambda value=message: self._progress(execution, value)), logger=lambda *args: None,
            )
        except Exception as exc:
            error = exc
        self._post_ui(lambda: self._finish_worker(execution, result, error))

    def _progress(self, execution, message):
        if self.operation_registry.can_adopt(self.snapshot_handle, execution.identity):
            self.summary_var.set(message)

    def _finish_worker(self, execution, result, error):
        disposition = self.operation_registry.complete_execution(self.snapshot_handle, execution.identity)
        if disposition is CompletionDisposition.IGNORED:
            return
        self._calculation_running = False
        if disposition is CompletionDisposition.STALE or self._snapshot_stale:
            self.summary_var.set(solver_stale_message(self._stale_reason, running=False, finished=True))
            return
        self.run_button.configure(state="normal")
        if error is not None:
            self.summary_var.set("計算已取消，正式成果未變更。" if isinstance(error, SolverCancelled)
                                 else f"評估未完成，正式成果未變更：{error}")
            return
        self.search_result = result
        counts = result.counts
        unit_label = "共同排列" if self.request.target.require_shared_layout else "自身合法排列"
        self.summary_var.set(result.message + "\n" +
                             "；".join(f"{member} 保留 {count}" for member, count in counts.retained_by_member) +
                             f"；{unit_label} {counts.shared_layout_count}；自身條件淘汰 {counts.invalid_candidate_count}"
                             f"；間距淘汰 {counts.spacing_rejected_count}；唯一合法 {counts.unique_feasible_count}"
                             f"；輸出 {counts.returned_count}")
        for index, candidate in enumerate(result.candidates):
            self.candidate_tree.insert("", "end", iid=str(index), values=(
                f"{candidate.plan.score:.3f}", f"{candidate.plan.gap:.3f}",
                "不適用" if candidate.minimum_distance is None else f"{candidate.minimum_distance:.3f}",
                _piece_text(candidate.plan.pieces),
            ))
        if result.candidates:
            self.candidate_tree.selection_set("0")
            self._show_candidate()

    def _set_details(self, text):
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("end", text)
        self.details.configure(state="disabled")

    def _show_candidate(self, _event=None):
        selection = self.candidate_tree.selection()
        if self.search_result is None or not selection:
            return
        candidate = self.search_result.candidates[int(selection[0])]
        lines = ["目標自身工程條件通過；下列為本輪局部已勾鄰支檢核，完整分區於套用後另行評估。"]
        self.preview.delete("all")
        width = max(self.preview.winfo_width(), 720)
        for lane, plan in enumerate(candidate.unit.plans):
            y = 30 + lane * 65
            total = max(sum(length for _, length in plan.pieces), 1)
            scale = (width - 130) / total
            self.preview.create_text(6, y + 10, text=plan.support_id, anchor="w")
            position = 0
            for kind, length in plan.pieces:
                x1, x2 = 75 + position * scale, 75 + (position + length) * scale
                self.preview.create_rectangle(x1, y, x2, y + 20, fill={
                    "steel": "#607d8b", "jack": "#f3a638", "shim": "#9b6dcc"}[kind])
                position += length
            jacks = "；".join(f"材料位置 #{j.piece_index + 1}：中心 {j.center:g} mm，局部區域 {j.region_id}"
                              for j in plan.jack_placements) or "無"
            lines.append(f"{plan.support_id}：分數={plan.score:.3f}，Gap={plan.gap:.3f} mm，"
                         f"材料={_piece_text(plan.pieces)}，接點={plan.joints} mm；Jack：{jacks}")
            for placement in plan.jack_placements:
                self.preview.create_text(75 + placement.center * scale, y + 33,
                                         text=f"J {placement.center:g}", fill="#875100")
        for check in candidate.checks:
            status = {"no_neighbor": "不適用（無已勾鄰支）",
                      "no_actual_jack_pairs": "不適用（無實際 Jack 配對）",
                      "applicable_comparisons": "全部配對通過" if check.valid else "有配對未通過"}[check.status]
            sources = "、".join(f"{member}（成果 {source}）" for source, member in check.sources) or "無"
            lines.append(f"{check.relation} {'、'.join(check.member_ids)}：{status}；"
                         f"來源={sources}；最小間距=" +
                         ("不適用" if check.distance is None else f"{check.distance:g} mm"))
            for pair in check.comparisons:
                lines.append(f"配對：{pair.first_member_id} 材料位置 #{pair.first_piece_index + 1} ↔ "
                             f"{pair.second_member_id} 材料位置 #{pair.second_piece_index + 1}："
                             f"投影間距 {pair.distance:g} mm（{'通過' if pair.valid else '未通過'}）")
        self._set_details("\n".join(lines))
        self.apply_button.configure(state="disabled" if self._snapshot_stale else "normal")

    def _apply(self):
        status = self.operation_registry.status(self.snapshot_handle)
        if (self._calculation_running or self._snapshot_stale or status is None or
                status.state is not SnapshotState.OPEN or self.search_result is None):
            return
        selection = self.candidate_tree.selection()
        if not selection:
            return
        try:
            self.adoption_guard()
            feedback = self.callback(self.search_result, int(selection[0]), self.snapshot_handle)
        except Exception as exc:
            self.summary_var.set(f"未套用：{exc}")
            return
        if feedback:
            messagebox.showwarning("已套用，畫面待更新", feedback, parent=self.dialog)
        self._close()

    def _on_snapshot_stale(self, reason):
        self._stale_reason = reason
        self._snapshot_stale = True
        self.search_result = None
        self.candidate_tree.delete(*self.candidate_tree.get_children())
        self.preview.delete("all")
        self._set_details("")
        self.run_button.configure(state="disabled")
        self.apply_button.configure(state="disabled")
        self.summary_var.set(solver_stale_message(reason, running=self._calculation_running))

    def _close(self):
        if self._calculation_running:
            messagebox.showinfo("計算中", "支撐仍在計算中，請等待計算完成後再關閉。", parent=self.dialog)
            return
        self.search_result = None
        self.operation_registry.set_stale_listener(self.snapshot_handle, None)
        self.operation_registry.close_snapshot(self.snapshot_handle)
        self._close_ui_bridge()
        self.dialog.destroy()

    def open(self):
        self.dialog.wait_window()
