"""Real Tk candidate and history navigation do not implicitly adopt or validate."""
import copy
import gc
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_input_builder import WalerProblemInput
from bracing_optimizer.application.solver_operation_registry import SolverOperationRegistry, SolverKind
from bracing_optimizer.application.waler_solver_guard import WalerSolverBusyGuard
from bracing_optimizer.presentation.dialogs.waler_solver_dialog import WalerSolverDialog
from bracing_optimizer.presentation.result_history_panel import ResultHistoryPanel
from tests.elevation_fixtures import same_plane_project


class ResultHistoryUITests(unittest.TestCase):
    def setUp(self):
        gc.collect()
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.geometry("1000x900")
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for identifier in self.root.tk.call("after", "info"):
            self.root.after_cancel(identifier)
        self.root.destroy()
        gc.collect()

    def dialog(self):
        registry = SolverOperationRegistry()
        handle = registry.register_snapshot(SolverKind.SINGLE_WALER)
        callback = Mock(return_value=True)
        dialog = WalerSolverDialog(self.root, WalerProblemInput("W1", (0, 0), (12100, 0), 12100,
            (5700.4,), "H400", (), (4000, 6000)), {}, callback, Mock(), WalerSolverBusyGuard(),
            registry, handle, Mock())
        return dialog, callback

    def candidates(self):
        return [dict(score=20 - index, gap=100, segments=segments, joints=joints, tail_adjustment=0,
                     pieces=[("steel", value) for value in segments], valid=True)
                for index, (segments, joints) in enumerate((([6000, 6000], [6000]), ([4000, 4000, 4000], [4000, 8000])))]

    def test_candidates_preview_only_and_apply_exactly_one_then_close(self):
        dialog, callback = self.dialog()
        source = self.candidates()
        original = copy.deepcopy(source)
        dialog._display_results(source)
        self.root.update()
        callback.assert_not_called()
        self.assertEqual(dialog.candidate_tree.selection(), ("0",))
        self.assertEqual(len(dialog.candidate_tree.get_children()), 2)
        self.assertTrue(dialog.preview.find_all())
        dialog.candidate_tree.selection_set("1")
        dialog._show_candidate()
        self.assertIn("4000", dialog.details.get("1.0", "end"))
        callback.assert_not_called()
        with patch("bracing_optimizer.presentation.dialogs.waler_solver_dialog.messagebox.showwarning") as warning:
            dialog._apply()
        warning.assert_not_called()
        callback.assert_called_once()
        payload = callback.call_args.args[0]
        self.assertEqual(payload["selected_plan"]["segments"], [4000, 4000, 4000])
        self.assertEqual(payload["candidate_rank"], 2)
        self.assertEqual(payload["forbidden_points"], [5700.4])
        self.assertNotIn("top_results", payload)
        self.assertFalse(dialog.dialog.winfo_exists())
        self.assertEqual(source, original)

    def test_memory_keeps_full_input_context_without_adopting(self):
        from dataclasses import replace
        dialog, callback = self.dialog()
        dialog.solver_key = "key"
        dialog._save_solver_memory(self.candidates())
        saved = dialog.solver_memory["key"]
        self.assertEqual(saved["input_context"], dialog.waler_input)
        changed = replace(dialog.waler_input, stock_items=({"id": "stock", "length": 6000, "qty": 1},))
        self.assertNotEqual(saved["input_context"], changed)
        callback.assert_not_called()
        dialog._on_close()

    def test_compact_window_keeps_preview_details_and_apply_visible(self):
        dialog, callback = self.dialog()
        dialog.dialog.geometry("900x650")
        dialog._display_results(self.candidates())
        self.root.update()
        self.assertGreater(dialog.preview.winfo_height(), 40)
        self.assertGreater(dialog.details.winfo_height(), 30)
        self.assertTrue(dialog.apply_button.winfo_viewable())
        bottom = dialog.apply_button.winfo_rooty() + dialog.apply_button.winfo_height()
        self.assertLessEqual(bottom, dialog.dialog.winfo_rooty() + dialog.dialog.winfo_height())
        callback.assert_not_called()
        dialog._on_close()

    def test_only_first_five_are_displayed(self):
        dialog, callback = self.dialog()
        dialog._display_results(self.candidates() * 4)
        self.assertEqual(len(dialog.candidate_tree.get_children()), 5)
        callback.assert_not_called()
        dialog._on_close()

    def test_empty_stale_cancel_and_rejected_apply_never_commit(self):
        dialog, callback = self.dialog()
        dialog._display_results(self.candidates())
        callback.return_value = False
        dialog._apply()
        self.assertTrue(dialog.dialog.winfo_exists())
        dialog._display_results([])
        self.assertFalse(dialog.candidate_tree.get_children())
        self.assertEqual(str(dialog.apply_button["state"]), "disabled")
        dialog._display_results(self.candidates())
        dialog._on_snapshot_stale("input_change")
        dialog._apply()
        self.assertEqual(callback.call_count, 1)
        dialog._on_close()

    def test_all_members_and_batches_share_one_history_preview_does_not_select(self):
        data = same_plane_project(walers=[{"WalerID": "W1"}, {"WalerID": "RC1", "material_spec": "RC"}],
                                  struts=[{"StrutID": "S1", "Zoning": "A"}, {"StrutID": "S3", "Zoning": "A"}])
        results = ProjectResultModel()
        batch = results.adopt_batch([{"member_kind": "support", "member_id": "S1", "pieces": [("steel", 5000)]}],
                                    source="single-support", event_id="one")
        app = SimpleNamespace(_ensure_project_data=lambda: data, _ensure_project_results=lambda: results,
            _select_history_plan=Mock(), _select_history_batch=Mock(), _open_support_plan_editor=Mock(), _open_waler_plan_editor=Mock())
        panel = ResultHistoryPanel(self.root, app)
        panel.pack(fill="both", expand=True)
        before = results.to_payload([])
        panel.refresh()
        self.root.update()
        self.assertEqual(len(panel.members.get_children()), 4)
        self.assertEqual(panel.members.item("member:support:S3", "values")[3], "0")
        self.assertEqual(panel.members.item("member:waler:RC1", "values")[-1], "不適用")
        panel.members.selection_set("member:support:S1")
        panel._show_member()
        key = next(iter(results.plan_records))
        panel.plans.selection_set(key)
        panel._preview()
        self.assertTrue(panel.canvas.find_all())
        panel.batches.selection_set(batch)
        panel._show_batch()
        self.assertEqual(results.to_payload([]), before)
        app._select_history_plan.assert_not_called()
        app._select_history_batch.assert_not_called()
        panel._use_batch()
        app._select_history_batch.assert_called_once_with(batch)

    def test_batch_plan_controls_preserve_manual_selection_until_explicit_batch_use(self):
        for kind, member_id, source in (("support", "S1", "zone-support"), ("waler", "W1", "global-waler")):
            with self.subTest(kind=kind):
                data = same_plane_project(walers=[{"WalerID": "W1"}], struts=[{"StrutID": "S1", "Zoning": "A"}])
                results = ProjectResultModel()
                batch = results.adopt_batch([{"member_kind": kind, "member_id": member_id,
                    "pieces": [("steel", 5000)]}], source=source, event_id="batch")
                automatic = results.selected_plan_ids[(kind, member_id)]
                results.adopt_batch([{"member_kind": kind, "member_id": member_id,
                    "pieces": [("steel", 4500)]}], source=f"single-{kind}", event_id="single")
                manual = results.selected_plan_ids[(kind, member_id)]
                results.overwrite_plan(manual, [("steel", 4000)])

                def select_plan(plan_id):
                    record = results.plan_records[plan_id]
                    chosen = results.selected_plan_ids.get(record.member)
                    results.select_plan(*record.member, None if chosen == plan_id else plan_id)
                    panel.refresh()

                def select_batch(batch_id):
                    results.select_batch(batch_id)
                    panel.refresh()

                app = SimpleNamespace(_ensure_project_data=lambda: data, _ensure_project_results=lambda: results,
                    _select_history_plan=Mock(side_effect=select_plan),
                    _select_history_batch=Mock(side_effect=select_batch))
                panel = ResultHistoryPanel(self.root, app)
                panel.pack(fill="both", expand=True)
                panel.refresh()
                self.root.update()
                panel.members.selection_set(f"member:{kind}:{member_id}")
                self.root.update()
                panel.notebook.select(1)
                panel.batches.selection_set(batch)
                self.root.update()
                panel.plans.selection_set(automatic)
                self.root.update()
                before = copy.deepcopy(results.to_payload([]))
                x, y, width, height = panel.plans.bbox(automatic, "selected")
                panel.plans.event_generate("<ButtonPress-1>", x=x + width // 2, y=y + height // 2)
                panel.plans.event_generate("<ButtonRelease-1>", x=x + width // 2, y=y + height // 2)
                panel.plans.focus_force()
                panel.plans.event_generate("<KeyPress-space>")
                panel.plans.event_generate("<KeyRelease-space>")
                panel._toggle()
                self.root.update()
                self.assertEqual(results.to_payload([]), before)
                app._select_history_plan.assert_not_called()
                app._select_history_batch.assert_not_called()
                self.assertTrue(panel.canvas.find_all())
                self.assertEqual(panel.plans.item(automatic, "values")[0], "☐")

                panel.toggle_button.invoke()
                self.assertEqual(results.to_payload([]), before)
                self.assertTrue(panel.toggle_button.instate(["disabled"]))
                self.assertEqual(panel.plans.heading("selected", "text"), "目前選用")
                panel.refresh()
                self.root.update()
                self.assertTrue(panel.toggle_button.instate(["disabled"]))
                self.assertEqual(results.to_payload([]), before)

                panel._use_batch()
                self.root.update()
                app._select_history_batch.assert_called_once_with(batch)
                self.assertEqual(results.selected_plan_ids[(kind, member_id)], automatic)
                self.assertEqual(panel.batches.item(batch, "values")[-1], "1")
                self.assertEqual(panel.plans.item(automatic, "values")[0], "☑")

                panel.notebook.select(0)
                self.root.update()
                self.assertFalse(panel.toggle_button.instate(["disabled"]))
                panel.plans.selection_set(manual)
                panel.toggle_button.invoke()
                self.root.update()
                self.assertEqual(results.selected_plan_ids[(kind, member_id)], manual)
                self.assertEqual(panel.batches.item(batch, "values")[-1], "0")
                panel.plans.selection_set(manual)
                panel._toggle()
                self.assertNotIn((kind, member_id), results.selected_plan_ids)
                panel.destroy()


if __name__ == "__main__":
    unittest.main()
