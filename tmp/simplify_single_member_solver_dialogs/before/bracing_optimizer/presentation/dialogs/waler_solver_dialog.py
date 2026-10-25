"""Tkinter dialog for the Waler optimization use case."""

from __future__ import annotations
from bracing_optimizer.presentation.solver_stale_message import solver_stale_message

import copy
import logging
import threading
from uuid import uuid4
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from bracing_optimizer.algorithms import solver_search, wales
from bracing_optimizer.algorithms.cancellation import SolverCancelled
from bracing_optimizer.application.optimize_waler import OptimizeWalerRequest
from bracing_optimizer.application.solver_input_builder import WalerProblemInput
from bracing_optimizer.application.waler_solver_guard import WalerSolverBusyGuard
from bracing_optimizer.application.solver_operation_registry import (
    CompletionDisposition, SnapshotState,
    SolverExecution,
    SolverOperationRegistry,
    SolverOperationUnavailable,
    SolverSnapshotHandle,
)
from bracing_optimizer.domain.material_rules import MaterialRatioTargets

from .solver_dialog_base import (
    SolverDialogThreadBridge,
    TextRedirector,
    _text_is_at_bottom,
)
from ..result_formatters import format_waler_score_breakdown
from .candidate_panel import build_candidate_panel, build_candidate_buttons
from window_layout import configure_responsive_dialog


LOGGER = logging.getLogger(__name__)
WALER_SOLVER_BUSY_MESSAGE = "目前已有圍令計算正在執行，請等待完成後再試。"
WALER_SOLVER_CLOSE_BUSY_MESSAGE = (
    "圍令最佳化仍在計算中，請等待計算完成後再關閉。"
)
WALER_SOLVER_STOPPING_MESSAGE = "前一次計算正在停止，請稍後再試"
CAD_STALE_OPEN_MESSAGE = "CAD 已更新；請關閉後重新開啟 Solver"
CAD_STALE_RUNNING_MESSAGE = "CAD 更新，計算已停止；請關閉後重新開啟 Solver"
ADOPTION_BLOCKED_MESSAGE = "計算完成，但CAD ACK尚未完成，結果未採用"


class WalerSolverDialog(SolverDialogThreadBridge):
    def __init__(
        self,
        parent,
        waler_input: WalerProblemInput,
        solver_memory,
        callback,
        optimize_waler,
        waler_solver_guard: WalerSolverBusyGuard,
        operation_registry: SolverOperationRegistry,
        snapshot_handle: SolverSnapshotHandle,
        adoption_guard,
    ):
        self.callback = callback
        self.waler_input = waler_input
        self.waler_id = waler_input.waler_id
        self.start_point = waler_input.start_point
        self.end_point = waler_input.end_point
        self.length = int(round(waler_input.total_length))
        self.forbidden_points = waler_input.forbidden_points
        self.stock_items = waler_input.stock_items
        self.purchasable_lengths = waler_input.purchasable_lengths
        self.solver_memory = solver_memory
        self.optimize_waler = optimize_waler
        self.waler_solver_guard = waler_solver_guard
        self.operation_registry = operation_registry
        self.snapshot_handle = snapshot_handle
        self.adoption_guard = adoption_guard
        self.min_piece_length = 1000
        self.max_piece_length = 10000
        self.joint_clearance = 300
        self.candidate_joint_step = 500
        self.cfg = None
        self.material_ratio_targets = MaterialRatioTargets.normalized(20, 50, 30)
        self.current_results = None
        self.solver_key = None
        self._calculation_running = False
        self._snapshot_stale = False

        waler_id = self.waler_id
        start_point = self.start_point
        end_point = self.end_point
        forbidden_points = self.forbidden_points
        purchasable_lengths = self.purchasable_lengths
        rounded_length = self.length
        preview_steel_length, preview_shortfall = (
            wales.resolve_waler_steel_target(
                rounded_length,
                steel_step=self.candidate_joint_step,
            )
        )
        preview_tail = wales.resolve_waler_tail(
            rounded_length,
            steel_length=preview_steel_length,
            steel_step=self.candidate_joint_step,
        )
        candidate_joint_count = len(wales.generate_candidate_joint_points(
            preview_steel_length,
            self.min_piece_length,
            self.candidate_joint_step,
        ))

        def format_number(value):
            if value is None:
                return "無資料"
            number = float(value)
            if number.is_integer():
                return f"{int(number):,}"
            return f"{number:,.2f}"

        def format_point(point):
            if not point or len(point) != 2:
                return "無資料"
            return f"({format_number(point[0])}, {format_number(point[1])})"

        forbidden_text = ", ".join(format_number(point) for point in forbidden_points) or "無"
        purchasable_text = ", ".join(format_number(item) for item in purchasable_lengths) or "無"
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(f"圍令配置 - {waler_id}")
        configure_responsive_dialog(self.dialog, parent, preferred_width=1000, preferred_height=900, minimum_width=760, minimum_height=650)
        self.dialog.grab_set()

        frame = ttk.Frame(self.dialog)
        frame.pack(fill="both", expand=True, padx=12, pady=12)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(1, weight=1)

        header_frame = ttk.Frame(frame)
        header_frame.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        header_frame.columnconfigure(0, weight=1)
        ttk.Label(header_frame, text=f"圍令 {waler_id}　長度 {rounded_length:,} mm　材料 {waler_input.material_spec}").grid(
            row=0, column=0, sticky="w")
        info_frame = ttk.LabelFrame(header_frame, text="固定資訊與設定")
        info_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        def toggle_inputs():
            if info_frame.winfo_manager():
                info_frame.grid_remove()
                input_button.configure(text="顯示輸入條件")
            else:
                info_frame.grid()
                input_button.configure(text="收合輸入條件")
        input_button = ttk.Button(header_frame, text="顯示輸入條件", command=toggle_inputs)
        input_button.grid(row=0, column=1, sticky="e")
        info_frame.columnconfigure(1, weight=1)
        info_frame.columnconfigure(3, weight=1)

        info_items = [
            ("圍令編號", waler_id, "總長度", f"{format_number(rounded_length)} mm"),
            (
                "標準鋼材總長",
                f"{format_number(preview_steel_length)} mm",
                "鋼材短差",
                f"{format_number(preview_shortfall)} mm",
            ),
            (
                "尾端調整塊",
                (
                    "無合法組合"
                    if preview_tail is None
                    else f"{format_number(preview_tail.tail_adjustment)} mm"
                ),
                f"Gap（允許 0～{wales.WALER_MAX_GAP} mm）",
                (
                    "無合法組合"
                    if preview_tail is None
                    else f"{format_number(preview_tail.gap)} mm"
                ),
            ),
            ("起點座標", format_point(start_point), "終點座標", format_point(end_point)),
            ("禁止點數量", str(len(forbidden_points)), "候選接頭點數", str(candidate_joint_count)),
            ("接頭安全距離", f"{format_number(self.joint_clearance)} mm", "最小段長", f"{format_number(self.min_piece_length)} mm"),
            ("最大段長", f"{format_number(self.max_piece_length)} mm", "", ""),
        ]
        for row_index, (left_label, left_value, right_label, right_value) in enumerate(info_items):
            ttk.Label(info_frame, text=f"{left_label}：").grid(row=row_index, column=0, sticky="ne", padx=(8, 4), pady=2)
            ttk.Label(info_frame, text=left_value).grid(row=row_index, column=1, sticky="nw", padx=(0, 12), pady=2)
            if right_label:
                ttk.Label(info_frame, text=f"{right_label}：").grid(row=row_index, column=2, sticky="ne", padx=(8, 4), pady=2)
                ttk.Label(info_frame, text=right_value).grid(row=row_index, column=3, sticky="nw", padx=(0, 8), pady=2)

        detail_items = [
            ("禁止點列表", forbidden_text),
            ("可購買材料長度", purchasable_text),
        ]
        detail_start_row = len(info_items)
        for offset, (label, value) in enumerate(detail_items):
            row_index = detail_start_row + offset
            ttk.Label(info_frame, text=f"{label}：").grid(row=row_index, column=0, sticky="ne", padx=(8, 4), pady=2)
            ttk.Label(
                info_frame,
                text=value,
                justify="left",
                wraplength=720,
            ).grid(row=row_index, column=1, columnspan=3, sticky="nw", padx=(0, 8), pady=2)

        solver_settings_row = detail_start_row + len(detail_items)
        ratio_frame = ttk.LabelFrame(info_frame, text="短／中／長段比例設定")
        ratio_frame.grid(
            row=solver_settings_row,
            column=0,
            columnspan=4,
            sticky="ew",
            padx=8,
            pady=(6, 4),
        )

        ttk.Label(ratio_frame, text="短段").grid(row=0, column=0, sticky="e", padx=(8, 4), pady=4)
        self.short_ratio_var = tk.StringVar(value="20")
        ttk.Entry(ratio_frame, textvariable=self.short_ratio_var, width=8).grid(row=0, column=1, sticky="w", padx=(0, 12), pady=4)

        ttk.Label(ratio_frame, text="中段").grid(row=0, column=2, sticky="e", padx=(8, 4), pady=4)
        self.mid_ratio_var = tk.StringVar(value="50")
        ttk.Entry(ratio_frame, textvariable=self.mid_ratio_var, width=8).grid(row=0, column=3, sticky="w", padx=(0, 12), pady=4)

        ttk.Label(ratio_frame, text="長段").grid(row=0, column=4, sticky="e", padx=(8, 4), pady=4)
        self.long_ratio_var = tk.StringVar(value="30")
        ttk.Entry(ratio_frame, textvariable=self.long_ratio_var, width=8).grid(row=0, column=5, sticky="w", padx=(0, 8), pady=4)

        ttk.Label(
            info_frame,
            text=(
                "搜尋策略：系統自動調整。系統會依合法方案、候選完整度與搜尋穩定度，"
                "自動調整計算強度；不會自行放寬工程條件。"
            ),
            foreground="#4b5563",
            wraplength=800,
            justify="left",
        ).grid(
            row=solver_settings_row + 1,
            column=0,
            columnspan=4,
            sticky="ew",
            padx=8,
            pady=(2, 7),
        )

        log_frame = ttk.LabelFrame(frame, text="求解執行資訊")
        log_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        log_frame.rowconfigure(2, weight=1)
        log_frame.columnconfigure(0, weight=1)

        self.summary_var = tk.StringVar(value="尚未開始計算。")
        summary_frame = ttk.LabelFrame(log_frame, text="一般摘要")
        summary_frame.grid(row=0, column=0, sticky="ew", padx=4, pady=(4, 2))
        summary_frame.columnconfigure(0, weight=1)
        ttk.Label(
            summary_frame,
            textvariable=self.summary_var,
            justify="left",
            wraplength=830,
            padding=(8, 6),
        ).grid(row=0, column=0, sticky="ew")
        candidate_frame = ttk.Frame(log_frame)
        candidate_frame.grid(row=1, column=0, sticky="nsew")
        log_frame.rowconfigure(1, weight=1)
        build_candidate_panel(self, candidate_frame, (
            ("score", "分數", 120), ("gap", "Gap (mm)", 120), ("pieces", "材料順序", 650)))
        self.result_text = scrolledtext.ScrolledText(log_frame, height=3, wrap="word", state="disabled")
        self.result_text.grid(row=2, column=0, sticky="ew")
        self.text_writer = TextRedirector(self.result_text)
        button_frame = ttk.Frame(frame)
        button_frame.grid(row=2, column=0, sticky="ew")
        build_candidate_buttons(self, button_frame, self._run_solver, self._apply, self._on_close)
        self.dialog.bind("<Escape>", lambda _event: self._on_close())
        info_frame.grid_remove()
        self.dialog.protocol("WM_DELETE_WINDOW", self._on_close)
        self._initialize_ui_bridge()
        self.operation_registry.set_stale_listener(
            self.snapshot_handle,
            self._on_snapshot_stale,
        )

    def _append_message(self, text):
        follow_new_output = _text_is_at_bottom(self.result_text)
        self.result_text.configure(state="normal")
        self.result_text.insert("end", text)
        if follow_new_output:
            self.result_text.see("end")
        self.result_text.configure(state="disabled")

    @staticmethod
    def _format_solver_number(value):
        number = float(value)
        return str(int(number)) if number.is_integer() else f"{number:g}"

    def _ask_use_memory_result(self, solver_key):
        (
            _solver_schema,
            _policy_id,
            _policy_version,
            waler_id,
            total_length,
            forbidden_points,
            short_ratio,
            mid_ratio,
            long_ratio,
            purchasable_lengths,
        ) = solver_key
        forbidden_text = ", ".join(str(point) for point in forbidden_points) or "無"
        ratio_text = " / ".join(
            self._format_solver_number(ratio)
            for ratio in (short_ratio, mid_ratio, long_ratio)
        )
        purchasable_text = ", ".join(str(length) for length in purchasable_lengths)

        choice = {"use_memory": False}
        prompt = tk.Toplevel(self.dialog)
        prompt.title("圍令配置本次記憶")
        prompt.transient(self.dialog)
        prompt.resizable(False, False)

        content = ttk.Frame(prompt, padding=16)
        content.pack(fill="both", expand=True)
        ttk.Label(
            content,
            text="本次執行期間已計算過相同條件，是否直接使用？",
            justify="left",
        ).pack(anchor="w", pady=(0, 12))
        ttk.Separator(content).pack(fill="x", pady=(0, 10))
        ttk.Label(
            content,
            text=(
                f"圍令：{waler_id}\n"
                f"總長：{total_length}\n"
                f"禁止點：{forbidden_text}\n"
                f"比例：{ratio_text}\n"
                f"材料長度：{purchasable_text}"
            ),
            justify="left",
        ).pack(anchor="w", pady=(0, 10))
        ttk.Separator(content).pack(fill="x", pady=(0, 12))

        button_frame = ttk.Frame(content)
        button_frame.pack(fill="x")

        def close_prompt(use_memory):
            choice["use_memory"] = use_memory
            prompt.destroy()

        ttk.Button(
            button_frame,
            text="直接使用",
            command=lambda: close_prompt(True),
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            button_frame,
            text="重新計算",
            command=lambda: close_prompt(False),
        ).pack(side="left")

        prompt.protocol("WM_DELETE_WINDOW", lambda: close_prompt(False))
        prompt.grab_set()
        self.dialog.wait_window(prompt)
        if self.dialog.winfo_exists():
            self.dialog.grab_set()
        return choice["use_memory"]

    def _save_solver_memory(self, results, diagnostics=None):
        if self.solver_key is None:
            return

        best_score = min(
            (item["score"] for item in results),
            default=None,
        )
        self.solver_memory[self.solver_key] = {
            "input_context": copy.deepcopy(getattr(self, "waler_input", None)),
            "results": copy.deepcopy(results),
            "best_score": best_score,
            "config": copy.deepcopy(self.cfg),
            "search_diagnostics": (
                diagnostics.to_dict()
                if isinstance(diagnostics, solver_search.SolverDiagnostics)
                else copy.deepcopy(diagnostics)
            ),
        }

    def _restore_solver_memory(self, memory_entry):
        return (
            copy.deepcopy(memory_entry["results"]),
            solver_search.SolverDiagnostics.from_dict(
                copy.deepcopy(memory_entry.get("search_diagnostics"))
            ),
            copy.deepcopy(memory_entry.get("config")),
        )

    def _run_solver(self):
        if self._calculation_running or getattr(self, "_snapshot_stale", False):
            return
        self._clear_candidates()
        try:
            self.adoption_guard()
        except (ValueError, RuntimeError) as exc:
            self.summary_var.set(f'目前資料無法計算：{exc}')
            return
        try:
            short_ratio = float(self.short_ratio_var.get())
            mid_ratio = float(self.mid_ratio_var.get())
            long_ratio = float(self.long_ratio_var.get())
        except ValueError:
            messagebox.showerror("輸入錯誤", "段長比例必須為數字")
            return

        try:
            material_ratio_targets = MaterialRatioTargets.normalized(
                short_ratio,
                mid_ratio,
                long_ratio,
            )
        except ValueError as exc:
            messagebox.showerror("輸入錯誤", str(exc), parent=self.dialog)
            return
        self.material_ratio_targets = material_ratio_targets

        try:
            length = self.length
            if length <= 0:
                self._append_message("錯誤：這個圍令長度無效，請檢查圍令座標。\n")
                return

            purchasable_lengths = sorted({
                int(round(item))
                for item in self.purchasable_lengths
                if item is not None
            })
            if not purchasable_lengths:
                self._append_message("錯誤：庫存表中沒有可購買長度。\n")
                return

            request = OptimizeWalerRequest(
                input=self.waler_input,
                material_ratio_targets=material_ratio_targets,
            )
        except Exception as exc:
            self._append_message(f"錯誤：無法建立求解請求：{exc}\n")
            return

        solver_key = self.optimize_waler.build_cache_key(request)
        self.solver_key = solver_key
        memory_entry = self.solver_memory.get(solver_key)
        if memory_entry is not None and memory_entry.get("input_context") != getattr(self, "waler_input", None):
            memory_entry = None

        execution = None
        if hasattr(self, "operation_registry"):
            try:
                execution = self.operation_registry.start_execution(
                    self.snapshot_handle
                )
            except SolverOperationUnavailable:
                self._on_snapshot_stale("cad_update")
                return

        if memory_entry is not None and self._ask_use_memory_result(solver_key):
            self.result_text.configure(state="normal")
            self.result_text.delete("1.0", "end")
            self.result_text.configure(state="disabled")
            (
                restored_results,
                restored_diagnostics,
                self.cfg,
            ) = self._restore_solver_memory(memory_entry)
            self.current_results = None
            self._append_message("已直接載入本次執行期間的相同條件結果。\n")
            disposition = CompletionDisposition.ADOPTABLE
            if execution is not None:
                disposition = self.operation_registry.complete_execution(
                    self.snapshot_handle,
                    execution.identity,
                )
            if disposition is CompletionDisposition.STALE or getattr(
                self,
                "_snapshot_stale",
                False,
            ):
                self._on_snapshot_stale("cad_update")
                return
            if disposition is CompletionDisposition.IGNORED:
                return
            if execution is not None:
                try:
                    self.adoption_guard()
                except (ValueError, RuntimeError):
                    self.summary_var.set(ADOPTION_BLOCKED_MESSAGE)
                    return
            try:
                self._display_results(
                    restored_results,
                    diagnostics=restored_diagnostics,
                )
            except Exception:
                LOGGER.exception("Single Waler memory result adoption failed")
                self.summary_var.set(
                    "計算結果處理發生錯誤；請查看詳細執行訊息。"
                )
            return

        if getattr(self, "_snapshot_stale", False):
            if execution is not None:
                self.operation_registry.complete_execution(
                    self.snapshot_handle,
                    execution.identity,
                )
            self._on_snapshot_stale("cad_update")
            return

        lease = self.waler_solver_guard.try_acquire("single")
        if lease is None:
            if execution is not None:
                self.operation_registry.abort_execution(
                    self.snapshot_handle,
                    execution.identity,
                )
            LOGGER.warning("Single Waler blocked by busy guard")
            busy_message = (
                WALER_SOLVER_STOPPING_MESSAGE
                if hasattr(self, "operation_registry")
                and self.operation_registry.has_stale_running_waler()
                else WALER_SOLVER_BUSY_MESSAGE
            )
            messagebox.showwarning(
                "圍令計算中",
                busy_message,
                parent=self.dialog,
            )
            return

        LOGGER.info("Single Waler Solver start: %s", self.waler_id)
        try:
            self.result_text.configure(state="normal")
            self.result_text.delete("1.0", "end")
            self.result_text.configure(state="disabled")
            self.current_results = None
            self.summary_var.set(
                "正在建立配置候選並檢查工程合法性……"
                "系統會自動判斷是否需要加強搜尋。"
            )
            self._append_message("開始計算。系統將自動調整搜尋強度。\n")
            self.run_button.configure(state="disabled")

            thread = threading.Thread(
                target=self._solver_thread,
                args=(request, lease, execution),
                daemon=True,
            )
            self._calculation_running = True
            thread.start()
        except Exception:
            lease.release()
            if execution is not None:
                self.operation_registry.abort_execution(
                    self.snapshot_handle,
                    execution.identity,
                )
            self._calculation_running = False
            self.run_button.configure(
                state=(
                    "disabled"
                    if getattr(self, "_snapshot_stale", False)
                    else "normal"
                )
            )
            LOGGER.exception("Single Waler Solver thread start failed")
            messagebox.showerror(
                "圍令計算失敗",
                "無法啟動圍令計算背景工作。",
                parent=self.dialog,
            )


    def _solver_thread(
        self,
        request,
        lease,
        execution: SolverExecution | None = None,
    ):
        def gui_logger(*args):
            message = " ".join(str(arg) for arg in args)
            if not message.endswith("\n"):
                message += "\n"
            self.text_writer.write(message)

        results = None
        diagnostics = None
        config = None
        worker_error = None
        try:
            result = self.optimize_waler.execute(
                request,
                logger=gui_logger,
                on_progress=lambda progress: self._post_ui(
                    lambda message=progress.message: self._show_progress_if_current(
                        execution,
                        message,
                    )
                ),
                cancellation_token=(
                    execution.cancellation_token
                    if execution is not None
                    else None
                ),
            )
            config = result.config
            results = list(result.solutions)
            diagnostics = result.diagnostics
        except SolverCancelled as exc:
            worker_error = exc
        except Exception as exc:
            import traceback

            worker_error = exc
            msg = traceback.format_exc()
            self.text_writer.write(msg)
        finally:
            lease.release()
            LOGGER.info("Single Waler Solver finish: %s", self.waler_id)
            self._post_ui(
                lambda results=results,
                diagnostics=diagnostics,
                error=worker_error,
                config=config,
                execution=execution: self._finish_worker(
                    results,
                    diagnostics,
                    error,
                    config=config,
                    execution=execution,
                )
            )

    def _show_progress_if_current(self, execution, message):
        if execution is None or self.operation_registry.can_adopt(
            self.snapshot_handle,
            execution.identity,
        ):
            self.summary_var.set(message)

    def _finish_worker(
        self,
        results,
        diagnostics,
        error,
        *,
        config=None,
        execution: SolverExecution | None = None,
    ):
        disposition = CompletionDisposition.ADOPTABLE
        if execution is not None:
            disposition = self.operation_registry.complete_execution(
                self.snapshot_handle,
                execution.identity,
            )
        if disposition is CompletionDisposition.IGNORED:
            return
        try:
            if disposition is CompletionDisposition.STALE or getattr(
                self,
                "_snapshot_stale",
                False,
            ):
                self._snapshot_stale = True
                self.summary_var.set(solver_stale_message(getattr(self, "_snapshot_stale_reason", "cad_update"), running=False, finished=True))
            elif isinstance(error, SolverCancelled):
                self.summary_var.set("計算已取消。")
            elif error is not None:
                self.summary_var.set(
                    "計算發生錯誤；這不代表工程條件無解，請查看詳細執行訊息。"
                )
            elif results is not None:
                if execution is not None:
                    try:
                        self.adoption_guard()
                    except (ValueError, RuntimeError):
                        self.summary_var.set(ADOPTION_BLOCKED_MESSAGE)
                        return
                if config is not None:
                    self.cfg = config
                self._display_results(results, diagnostics=diagnostics)
                if execution is not None:
                    self._save_solver_memory(results, diagnostics)
            else:
                self.summary_var.set("計算發生錯誤；Solver 未回傳結果。")
        except Exception:
            LOGGER.exception("Single Waler result UI callback failed")
            self.summary_var.set(
                "計算結果處理發生錯誤；請查看詳細執行訊息。"
            )
        finally:
            self._calculation_running = False
            self.run_button.configure(
                state=(
                    "disabled"
                    if getattr(self, "_snapshot_stale", False)
                    else "normal"
                )
            )

    def _on_snapshot_stale(self, _reason):
        self._snapshot_stale_reason = getattr(self, "_snapshot_stale_reason", None) or _reason
        self._snapshot_stale = True
        self._clear_candidates()
        self.run_button.configure(state="disabled")
        self.summary_var.set(
            solver_stale_message(self._snapshot_stale_reason, running=self._calculation_running)
        )

    def _waler_ratio_targets(self):
        return self.material_ratio_targets.as_dict()

    def _waler_segment_counts(self, item):
        segment_counts = {"short": 0, "mid": 0, "long": 0}
        if self.cfg is None:
            return None

        for segment in item.get("segments", []) or []:
            category = wales.classify_length(segment, self.cfg)
            if category in segment_counts:
                segment_counts[category] += 1
        return segment_counts

    def _with_waler_display_metadata(self, item):
        enriched = dict(item)
        enriched["ratio_targets"] = self._waler_ratio_targets()
        segment_counts = self._waler_segment_counts(item)
        if segment_counts is not None:
            enriched["segment_counts"] = segment_counts
        return enriched

    @staticmethod
    def _format_waler_engineer_summary(diagnostics):
        if diagnostics is None:
            return "搜尋狀態：舊版結果，無診斷資料。"
        lines = []
        if diagnostics.legal_solution_found:
            lines.append("計算完成｜✓ 已找到合法方案")
            if diagnostics.search_was_escalated:
                lines.append("ℹ 初始搜尋尚未穩定，系統已自動增加計算強度。")
            if diagnostics.result_is_stable:
                lines.append("✓ 加強後結果已穩定。")
            elif diagnostics.search_limit_reached:
                lines.append("⚠ 已使用最大搜尋強度，結果尚未完全穩定，可比較其他合法方案。")
        else:
            lines.append("目前搜尋未找到合法方案。")
            if diagnostics.infeasibility_proven:
                lines.append("工程條件下無可行解。")
            else:
                lines.append("系統已使用最大搜尋強度，但不能據此證明工程條件一定無解。")
        if diagnostics.main_issue_message:
            lines.append(f"主要限制：{diagnostics.main_issue_message}")
        return "\n".join(lines)

    def _display_results(self, results, previous_results=None, diagnostics=None):
        self._clear_candidates()
        diagnostics = diagnostics or None
        self.summary_var.set(self._format_waler_engineer_summary(diagnostics))
        if not results:
            self._append_message("找不到可顯示的方案。\n")
            return

        display_results = [
            self._with_waler_display_metadata(item)
            for item in list(results or [])[:5]
        ]

        self._append_message("\n=== 前 5 名方案 ===\n")
        for idx, item in enumerate(display_results, start=1):
            self._append_message(self._format_plan_summary(idx, item))

        self.current_results = display_results
        self._candidate_payload = {
            "waler_id": self.waler_id,
            "top_results": display_results,
            "ratio_targets": self._waler_ratio_targets(),
            "required_length": int(round(self.length)),
            "forbidden_points": list(self.forbidden_points),
            "joint_clearance": self.joint_clearance,
            "min_piece_length": self.min_piece_length,
            "max_piece_length": self.max_piece_length,
            "max_gap": wales.WALER_MAX_GAP,
            "search_diagnostics": (
                diagnostics.to_dict()
                if isinstance(diagnostics, solver_search.SolverDiagnostics)
                else copy.deepcopy(diagnostics)
            ),
        }
        self._adoption_event_id = uuid4().hex
        if hasattr(self, "candidate_tree"):
            self.candidate_tree.delete(*self.candidate_tree.get_children())
            for index, item in enumerate(display_results):
                pieces = item.get("pieces") or [("steel", length) for length in item["segments"]]
                self.candidate_tree.insert("", "end", iid=str(index), values=(
                    f"{item.get('score', 0):.3f}", item.get("gap", "—"),
                    " → ".join(f"{'鋼材' if kind == 'steel' else '調整塊'} {length:g}" for kind, length in pieces)))
            self.candidate_tree.selection_set("0")
            self._show_candidate()
        self._append_message("\n請比較候選，按「套用選中方案」加入一案。\n")

    def _clear_candidates(self):
        self.current_results = None
        self._candidate_payload = None
        if hasattr(self, "candidate_tree"):
            self.candidate_tree.delete(*self.candidate_tree.get_children())
            self.preview.delete("all")
            self.details.configure(state="normal")
            self.details.delete("1.0", "end")
            self.details.configure(state="disabled")
            self.apply_button.configure(state="disabled")

    def _show_candidate(self, _event=None):
        selection = self.candidate_tree.selection()
        if not self.current_results or not selection:
            return
        index = int(selection[0])
        item = self.current_results[index]
        pieces = list(item.get("pieces") or [("steel", length) for length in item["segments"]])
        if not item.get("pieces") and item.get("tail_adjustment"):
            pieces.append(("shim", item["tail_adjustment"]))
        self.preview.delete("all")
        width = max(self.preview.winfo_width(), 720)
        scale = (width - 100) / max(sum(length for _, length in pieces), 1)
        position = 0
        for kind, length in pieces:
            x1, x2 = 45 + position * scale, 45 + (position + length) * scale
            self.preview.create_rectangle(x1, 35, x2, 65, fill={"steel": "#607d8b", "shim": "#9b6dcc"}[kind])
            self.preview.create_text((x1 + x2) / 2, 85, text=f"{length:g}")
            position += length
        for joint in item.get("joints", []):
            x = 45 + joint * scale
            self.preview.create_line(x, 25, x, 70, fill="#b83b32")
        self.details.configure(state="normal")
        self.details.delete("1.0", "end")
        self.details.insert("end", self._format_plan_summary(index + 1, item) +
                            f"接點：{item.get('joints', [])} mm\n尾端調整塊：{item.get('tail_adjustment', 0)} mm\n" +
                            "\n".join(str(value) for value in item.get("errors", [])))
        self.details.configure(state="disabled")
        self.apply_button.configure(state="disabled" if self._snapshot_stale else "normal")

    def _apply(self):
        status = self.operation_registry.status(self.snapshot_handle)
        if (self._calculation_running or self._snapshot_stale or not self.current_results
                or status is None or status.state is not SnapshotState.OPEN):
            return
        selection = self.candidate_tree.selection()
        if not selection:
            return
        try:
            self.adoption_guard()
            index = int(selection[0])
            payload = copy.deepcopy(self._candidate_payload)
            payload.update(selected_plan=copy.deepcopy(self.current_results[index]),
                           candidate_rank=index + 1, adoption_event_id=self._adoption_event_id)
            payload.pop("top_results", None)
            feedback = self.callback(payload)
        except Exception as exc:
            self.summary_var.set(f"未套用：{exc}")
            return
        if feedback is False:
            self.summary_var.set("未套用，請確認目前輸入及候選條件。")
            return
        if isinstance(feedback, str) and feedback:
            messagebox.showwarning("已套用，畫面待更新", feedback, parent=self.dialog)
        self._on_close()

    def _format_plan_summary(self, index, item):
        return (
            format_waler_score_breakdown(
                item,
                option_index=index,
                ratio_targets=item.get("ratio_targets"),
                segment_counts=item.get("segment_counts"),
            )
            + "\n\n"
        )

    def _on_close(self):
        if self._calculation_running:
            LOGGER.warning("Single Waler dialog close blocked while calculating")
            messagebox.showwarning(
                "圍令計算中",
                WALER_SOLVER_CLOSE_BUSY_MESSAGE,
                parent=self.dialog,
            )
            return
        if hasattr(self, "operation_registry"):
            self.operation_registry.set_stale_listener(
                self.snapshot_handle,
                None,
            )
            self.operation_registry.close_snapshot(self.snapshot_handle)
        self._close_ui_bridge()
        self._clear_candidates()
        self.dialog.destroy()

    def open(self):
        self.dialog.wait_window()
        return self.current_results
