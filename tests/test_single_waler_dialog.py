"""Single Waler status and optional logs retain the original operation boundaries."""
import gc
import threading
import tkinter as tk
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bracing_optimizer.algorithms.cancellation import SolverCancelled
from bracing_optimizer.application.solver_input_builder import WalerProblemInput
from bracing_optimizer.application.solver_operation_registry import SolverKind, SolverOperationRegistry
from bracing_optimizer.application.waler_solver_guard import WalerSolverBusyGuard
from bracing_optimizer.presentation.dialogs.waler_solver_dialog import WalerSolverDialog
from bracing_optimizer.presentation.result_formatters import format_waler_score_breakdown


class SingleWalerDialogTests(unittest.TestCase):
    def setUp(self):
        gc.collect()
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.geometry("1000x900")
        if hasattr(self, "ui_scale"):
            self.root.tk.call("tk", "scaling", 96 / 72 * self.ui_scale)
        self.addCleanup(self.cleanup)
        self.registry = SolverOperationRegistry()
        self.handle = self.registry.register_snapshot(SolverKind.SINGLE_WALER)
        self.callback = Mock(return_value=True)
        self.optimizer = Mock()
        self.optimizer.build_cache_key.return_value = "key"
        self.dialog = WalerSolverDialog(
            self.root,
            WalerProblemInput("W1", (0, 0), (12100, 0), 12100, (), "H350", (), (4000, 6000)),
            {}, self.callback, self.optimizer, WalerSolverBusyGuard(),
            self.registry, self.handle, Mock(),
        )
        self.root.update()

    def cleanup(self):
        if hasattr(self, "dialog") and self.dialog.dialog.winfo_exists():
            self.dialog._calculation_running = False
            self.dialog._on_close()
        self.root.destroy()
        gc.collect()

    @staticmethod
    def candidates():
        return [dict(score=20, gap=100, segments=[6000, 6000], joints=[6000],
                     tail_adjustment=0, pieces=[("steel", 6000), ("steel", 6000)], valid=True)]

    def test_log_collects_before_open_reopens_and_only_one_view_exists(self):
        dialog = self.dialog
        dialog._append_message("開始\n")
        self.assertIsNone(dialog._log_window)
        dialog._show_log()
        window = dialog._log_window
        self.assertEqual(dialog._log_text.get("1.0", "end-1c"), "開始\n")
        self.assertEqual(str(dialog._log_text.cget("state")), "disabled")
        self.assertIs(self.root.grab_current(), dialog.dialog)
        dialog._show_log()
        self.assertIs(dialog._log_window, window)
        dialog._calculation_running = True
        dialog._close_log()
        self.assertFalse(window.winfo_exists())
        dialog._append_message("關閉期間的新內容\n")
        dialog._show_log()
        self.assertEqual(dialog._log_text.get("1.0", "end-1c"), "開始\n關閉期間的新內容\n")
        self.assertTrue(dialog._calculation_running)
        self.callback.assert_not_called()
        dialog._calculation_running = False

    def test_reset_discards_previous_round_and_late_queued_log(self):
        dialog = self.dialog
        dialog._append_message("第一輪\n")
        generation = dialog._log_generation
        dialog._show_log()
        dialog._reset_log()
        dialog._append_log_if_current("過時輸出\n", generation)
        dialog._append_message("第二輪\n")
        self.assertEqual(dialog._log_messages, ["第二輪\n"])
        self.assertEqual(dialog._log_text.get("1.0", "end-1c"), "第二輪\n")

    def test_view_follows_bottom_but_preserves_reading_earlier_output(self):
        dialog = self.dialog
        dialog._append_message("".join(f"line {i}\n" for i in range(200)))
        dialog._show_log()
        self.root.update()
        dialog._append_message("bottom\n")
        self.root.update()
        self.assertAlmostEqual(dialog._log_text.yview()[1], 1.0, places=3)
        dialog._log_text.yview_moveto(0)
        self.root.update()
        dialog._append_message("next\n")
        self.root.update()
        self.assertAlmostEqual(dialog._log_text.yview()[0], 0.0, places=3)

    def test_worker_messages_and_traceback_are_queued_without_tk_calls(self):
        dialog = self.dialog
        worker_ids = []

        def execute(_request, **kwargs):
            worker_ids.append(threading.get_ident())
            kwargs["logger"]("worker", "message")
            raise RuntimeError("specific failure")

        self.optimizer.execute.side_effect = execute
        lease = Mock()
        dialog._calculation_running = True
        thread = threading.Thread(target=dialog._solver_thread, args=(object(), lease))
        thread.start()
        thread.join(timeout=5)
        self.assertFalse(thread.is_alive())
        self.assertNotEqual(worker_ids, [threading.get_ident()])
        self.assertEqual(dialog._log_messages, [])
        dialog._poll_ui_queue()
        self.assertIn("worker message", "".join(dialog._log_messages))
        self.assertIn("Traceback", "".join(dialog._log_messages))
        self.assertIn("specific failure", dialog.summary_var.get())
        self.assertFalse(dialog._calculation_running)
        self.callback.assert_not_called()
        lease.release.assert_called_once()

    def test_preflight_errors_are_visible_without_opening_log(self):
        dialog = self.dialog
        for length, lengths, expected in ((0, (6000,), "長度無效"), (12100, (), "沒有可購買長度")):
            with self.subTest(expected=expected):
                dialog.length, dialog.purchasable_lengths = length, lengths
                dialog._run_solver()
                self.assertIn(expected, dialog.summary_var.get())
                self.assertIn(expected, "".join(dialog._log_messages))
                self.assertIsNone(dialog._log_window)
        dialog.length, dialog.purchasable_lengths = 12100, (6000,)
        with patch("bracing_optimizer.presentation.dialogs.waler_solver_dialog.OptimizeWalerRequest",
                   side_effect=ValueError("request failure")):
            dialog._run_solver()
        self.assertIn("request failure", dialog.summary_var.get())
        self.optimizer.execute.assert_not_called()

    def test_memory_load_records_source_without_starting_solver_or_adopting(self):
        dialog = self.dialog
        dialog.solver_key = "key"
        dialog._save_solver_memory(self.candidates())
        dialog._append_message("先前紀錄\n")
        with patch.object(dialog, "_ask_use_memory_result", return_value=True):
            dialog._run_solver()
        self.assertIn("相同條件結果", dialog.summary_var.get())
        self.assertIn("相同條件結果", "".join(dialog._log_messages))
        self.assertNotIn("先前紀錄", "".join(dialog._log_messages))
        self.assertFalse(dialog._calculation_running)
        self.assertEqual(len(dialog.candidate_tree.get_children()), 1)
        self.optimizer.execute.assert_not_called()
        self.callback.assert_not_called()

    def test_no_candidates_limits_and_stale_status_remain_visible(self):
        dialog = self.dialog
        diagnostics = SimpleNamespace(
            legal_solution_found=False, infeasibility_proven=False,
            main_issue_message="主要限制資料", search_was_escalated=True,
            result_is_stable=False, search_limit_reached=True,
        )
        dialog._display_results([], diagnostics=diagnostics)
        self.assertIn("主要限制資料", dialog.summary_var.get())
        self.assertIn("不能據此證明", dialog.summary_var.get())
        self.assertEqual(str(dialog.apply_button.cget("state")), "disabled")
        diagnostics.legal_solution_found = True
        dialog._display_results(self.candidates(), diagnostics=diagnostics)
        self.assertIn("尚未完全穩定", dialog.summary_var.get())
        dialog._on_snapshot_stale("engineering_update")
        before = dialog.summary_var.get()
        dialog._show_progress_if_current(None, "late progress")
        self.assertEqual(dialog.summary_var.get(), before)
        self.assertEqual(str(dialog.apply_button.cget("state")), "disabled")

    def test_cancel_and_parent_close_clear_only_session_log(self):
        dialog = self.dialog
        dialog._calculation_running = True
        dialog._finish_worker(None, None, SolverCancelled())
        self.assertIn("取消", dialog.summary_var.get())
        dialog._show_log()
        child = dialog._log_window
        dialog._on_close()
        self.assertFalse(child.winfo_exists())
        self.assertEqual(dialog._log_messages, [])
        self.assertTrue(dialog._closed)
        self.callback.assert_not_called()

    def test_compact_layout_has_one_details_area_and_no_nested_summary_frames(self):
        dialog = self.dialog
        dialog.dialog.geometry("900x650")
        dialog._display_results(self.candidates())
        self.root.update()

        def descendants(widget):
            for child in widget.winfo_children():
                yield child
                yield from descendants(child)

        widgets = list(descendants(dialog.dialog))
        self.assertEqual([w for w in widgets if isinstance(w, tk.Text)], [dialog.details])
        titles = [str(w.cget("text")) for w in widgets if "text" in w.keys()]
        self.assertNotIn("求解執行資訊", titles)
        self.assertNotIn("一般摘要", titles)
        self.assertTrue(dialog.log_button.winfo_viewable())
        self.assertGreater(dialog.details.winfo_height(), 30)
        self.assertTrue(dialog.apply_button.winfo_viewable())
        self.assertLessEqual(dialog.apply_button.winfo_rooty() + dialog.apply_button.winfo_height(),
                             dialog.dialog.winfo_rooty() + dialog.dialog.winfo_height())
        input_button = next(w for w in widgets if "text" in w.keys()
                            and str(w.cget("text")) == "顯示輸入條件")
        input_button.invoke()
        self.root.update()
        self.assertEqual(input_button.cget("text"), "收合輸入條件")
        self.assertTrue(dialog.apply_button.winfo_viewable())
        self.assertTrue(dialog.details.winfo_viewable())
        self.assertGreater(dialog.details.winfo_height(), 30)
        self.assertLess(dialog.details.winfo_rooty(), dialog.apply_button.winfo_rooty())
        input_button.invoke()
        self.root.update()
        self.assertGreater(dialog.details.winfo_height(), 30)

    def test_breakdown_toggle_and_candidate_change_keep_selected_plan_consistent(self):
        dialog = self.dialog
        plans = self.candidates() + [dict(score=30, gap=100, segments=[4000, 8000], joints=[4000],
                                        pieces=[("steel", 4000), ("steel", 8000)], errors=["問題說明"])]
        dialog._display_results(plans)
        self.assertFalse(dialog.show_score_breakdown.get())
        self.assertNotIn("評分拆解", dialog.details.get("1.0", "end"))
        self.assertIn("接點：[6000]", dialog.details.get("1.0", "end"))
        dialog.breakdown_button.invoke()
        self.assertIn("評分拆解", dialog.details.get("1.0", "end"))
        dialog.candidate_tree.selection_set("1")
        dialog._show_candidate()
        text = dialog.details.get("1.0", "end")
        self.assertTrue(dialog.show_score_breakdown.get())
        self.assertIn("方案 2", text)
        self.assertIn("總分：30", text)
        self.assertIn("鋼材 4000 → 鋼材 8000", text)
        self.assertIn("問題說明", text)
        self.assertNotIn("接點：[6000]", text)
        dialog.breakdown_button.invoke()
        self.assertNotIn("評分拆解", dialog.details.get("1.0", "end"))
        self.assertIn("問題說明", dialog.details.get("1.0", "end"))
        self.optimizer.execute.assert_not_called()
        self.callback.assert_not_called()

    def test_long_error_status_wraps_without_truncating_reason(self):
        dialog = self.dialog
        dialog.dialog.geometry("900x650")
        message = "錯誤：" + "工程條件詳細說明；" * 30
        dialog._set_status(message)
        self.root.update()
        self.assertEqual(dialog.summary_var.get(), message)
        self.assertGreater(dialog.status_label.winfo_height(), 20)
        self.assertEqual(dialog.status_label.winfo_height(), dialog.status_label.winfo_reqheight())
        self.assertLess(dialog.status_label.cget("wraplength"), dialog.dialog.winfo_width())


class WalerBreakdownFormattingTests(unittest.TestCase):
    def test_optional_breakdown_keeps_original_full_output_and_engineering_summary(self):
        plan = dict(score=53333.333, required_length=22200, steel_length=22000,
                    tail_adjustment=100, gap=100, segments=[5500, 8000, 8500], joints=[5500, 13500])
        full = format_waler_score_breakdown(plan)
        self.assertEqual(full, format_waler_score_breakdown(plan, include_breakdown=True))
        compact = format_waler_score_breakdown(plan, include_breakdown=False)
        self.assertIn("總分驗算", full)
        self.assertNotIn("評分拆解", compact)
        for expected in ("需求長度：22200", "標準鋼材總長：22000", "尾端調整塊：100",
                         "現場處理餘量：100", "允許 0～150", "總分：53333.33"):
            self.assertIn(expected, compact)
            self.assertIn(expected, full)

    def test_missing_score_remains_unavailable_in_both_views(self):
        for expanded in (False, True):
            text = format_waler_score_breakdown(dict(score=None, segments=[]), include_breakdown=expanded)
            self.assertIn("總分：無法計算", text)
            self.assertNotIn("總分：0", text)
            self.assertNotIn("評分拆解", text)
