"""Real Tk candidate and history navigation do not implicitly adopt or validate."""
import copy
import gc
import tkinter as tk
from tkinter import ttk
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
from main import SupportInputApp


# Uses the real Windows keyboard focus: tools.verify never runs two such modules at once.
VERIFY_REQUIRES_FOREGROUND = True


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

    def history_views(self, app):
        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True)
        members = ResultHistoryPanel(notebook, app, view="members")
        batches = ResultHistoryPanel(notebook, app, view="batches")
        notebook.add(members, text="構件總覽")
        notebook.add(batches, text="計算紀錄")
        return notebook, members, batches

    def full_app(self):
        app = SupportInputApp(self.root)
        app.project_data = same_plane_project(walers=[
            dict(WalerID=identifier, StartX=0, StartY=y, EndX=10000, EndY=y, material_spec="H350")
            for identifier, y in (("W1", 0), ("W2", 10000))])
        app._project_results = ProjectResultModel()
        batch = app._project_results.adopt_batch([
            dict(member_kind="waler", member_id=identifier, pieces=[("steel", 5000), ("steel", 5000)])
            for identifier in ("W1", "W2")], source="global-waler", event_id="global")
        first = app._project_results.selected_plan_ids[("waler", "W1")]
        app._project_results.adopt_batch([dict(member_kind="waler", member_id="W1",
            pieces=[("steel", 4000), ("steel", 6000)])], source="single-waler", event_id="single")
        second = app._project_results.selected_plan_ids[("waler", "W1")]
        app._refresh_tree("walers")
        app._refresh_results_tree()
        app.update_preview()
        app.project_dirty = False
        app._select_results_tab()
        app.history_panel.members.selection_set("member:waler:W1")
        app.batch_history_panel.batches.selection_set(batch)
        self.root.update()
        return app, batch, first, second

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
        notebook, panel, batches = self.history_views(app)
        before = results.to_payload([])
        panel.refresh()
        batches.refresh()
        self.root.update()
        self.assertEqual(len(panel.members.get_children()), 4)
        self.assertEqual(panel.members.item("member:support:S3", "values")[3], "0")
        self.assertEqual(panel.members.item("member:waler:RC1", "values")[-1], "不適用")
        self.assertFalse(hasattr(panel, "notebook"))
        self.assertFalse(hasattr(batches, "notebook"))
        self.assertEqual(len(panel.members["columns"]), 7)
        self.assertEqual(len(batches.batches["columns"]), 5)
        panel.members.selection_set("member:support:S1")
        panel._show_member()
        key = next(iter(results.plan_records))
        panel.plans.selection_set(key)
        panel._preview()
        self.assertTrue(panel.canvas.find_all())
        notebook.select(batches)
        batches.batches.selection_set(batch)
        batches._show_batch()
        self.assertEqual(results.to_payload([]), before)
        app._select_history_plan.assert_not_called()
        app._select_history_batch.assert_not_called()
        batches._use_batch()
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
                    members.refresh()
                    panel.refresh()

                def select_batch(batch_id):
                    results.select_batch(batch_id)
                    members.refresh()
                    panel.refresh()

                app = SimpleNamespace(_ensure_project_data=lambda: data, _ensure_project_results=lambda: results,
                    _select_history_plan=Mock(side_effect=select_plan),
                    _select_history_batch=Mock(side_effect=select_batch),
                    _open_support_plan_editor=Mock(), _open_waler_plan_editor=Mock())
                notebook, members, panel = self.history_views(app)
                members.refresh()
                panel.refresh()
                self.root.update()
                members.members.selection_set(f"member:{kind}:{member_id}")
                self.root.update()
                notebook.select(panel)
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

                panel._edit()
                if kind == "support":
                    app._open_support_plan_editor.assert_called_once_with(batch, member_id)
                else:
                    app._open_waler_plan_editor.assert_called_once_with(automatic)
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

                notebook.select(members)
                self.root.update()
                self.assertFalse(members.toggle_button.instate(["disabled"]))
                members.plans.selection_set(manual)
                members._edit()
                if kind == "support":
                    self.assertEqual(app._open_support_plan_editor.call_count, 2)
                else:
                    self.assertEqual(app._open_waler_plan_editor.call_count, 2)
                members.toggle_button.invoke()
                self.root.update()
                self.assertEqual(results.selected_plan_ids[(kind, member_id)], manual)
                self.assertEqual(panel.batches.item(batch, "values")[-1], "0")
                members.plans.selection_set(manual)
                members._toggle()
                self.assertNotIn((kind, member_id), results.selected_plan_ids)
                notebook.destroy()

    def test_ten_member_batch_reports_nine_used_and_scrolls_without_adoption(self):
        self.root.geometry("900x450")
        data = same_plane_project(struts=[{"StrutID": f"S{index}", "Zoning": "A"} for index in range(10)])
        results = ProjectResultModel()
        batch = results.adopt_batch([dict(member_kind="support", member_id=f"S{index}",
            pieces=[("steel", 5000)]) for index in range(10)], source="zone-support", event_id="ten")
        results.adopt_batch([dict(member_kind="support", member_id="S0", pieces=[("steel", 4500)])],
                            source="single-support", event_id="replacement")
        app = SimpleNamespace(_ensure_project_data=lambda: data, _ensure_project_results=lambda: results,
                              _select_history_batch=Mock(), _select_history_plan=Mock())
        notebook, members, batches = self.history_views(app)
        members.refresh()
        batches.refresh()
        before = copy.deepcopy(results.to_payload([]))
        notebook.select(batches)
        batches.batches.selection_set(batch)
        self.root.update()
        self.assertEqual(batches.batches.item(batch, "values")[-2:], ("10", "9"))
        self.assertEqual(len(batches.plans.get_children()), 10)
        batches.plans.yview_moveto(1.0)
        self.root.update()
        self.assertGreater(batches.plans.yview()[0], 0)
        self.assertEqual(results.to_payload([]), before)
        app._select_history_batch.assert_not_called()
        app._select_history_plan.assert_not_called()

    def test_refresh_preserves_valid_browsing_and_clears_removed_rows_and_empty_projects(self):
        data = same_plane_project(struts=[{"StrutID": "S1", "Zoning": "A"}])
        results = ProjectResultModel()
        batch = results.adopt_batch([{"member_kind": "support", "member_id": "S1",
            "pieces": [("steel", 5000)]}], source="single-support", event_id="one")
        app = SimpleNamespace(_ensure_project_data=lambda: data, _ensure_project_results=lambda: results)
        notebook, members, batches = self.history_views(app)
        key = results.selected_plan_ids[("support", "S1")]
        for panel, source_id in ((members, "member:support:S1"), (batches, batch)):
            panel.refresh()
            panel.source_tree.selection_set(source_id)
            self.root.update()
            panel.plans.selection_set(key)
            self.root.update()
            panel.refresh()
            self.root.update()
            self.assertEqual(panel.source_tree.selection(), (source_id,))
            self.assertEqual(panel.plans.selection(), (key,))
            self.assertTrue(panel.canvas.find_all())

        # A new result model must replace the reference used by both views.
        results = ProjectResultModel.from_payload(results.to_payload([]))
        for panel in (members, batches):
            panel.refresh()
            self.assertIs(panel.history, results.enable_history())
        data = same_plane_project()
        results = ProjectResultModel()
        for panel in (members, batches):
            panel.refresh()
        self.root.update()
        for panel in (members, batches):
            self.assertFalse(panel.source_tree.selection())
            self.assertFalse(panel.plans.get_children())
            self.assertFalse(panel.canvas.find_all())
            self.assertEqual(panel.details.get("1.0", "end").strip(), "")

    def test_full_app_selection_adoption_manual_confirmation_and_validation_refresh_both_views(self):
        from bracing_optimizer.application.plan_editing import WalerPlanEditing
        app, batch, first, second = self.full_app()
        members, batches = app.history_panel, app.batch_history_panel
        outside = app._project_results.selected_plan_ids[("waler", "W2")]
        with patch.object(app, "_schedule_result_validation") as schedule:
            members.plans.selection_set(first)
            members.toggle_button.invoke()
            self.root.update()
            self.assertEqual(batches.batches.item(batch, "values")[-1], "2")
            self.assertEqual(batches.plans.item(first, "values")[0], "☑")
            self.assertIn("待驗證", app.result_validation_var.get())
            schedule.assert_not_called()

            members.plans.selection_set(second)
            members.toggle_button.invoke()
            self.root.update()
            self.assertEqual(batches.batches.item(batch, "values")[-1], "1")
            app.analysis_notebook.select(app.batch_results_tab)
            batches._use_batch()
            self.root.update()
            self.assertEqual(app._project_results.selected_plan_ids[("waler", "W1")], first)
            self.assertEqual(app._project_results.selected_plan_ids[("waler", "W2")], outside)
            self.assertEqual(members.plans.item(first, "values")[0], "☑")
            schedule.assert_not_called()

            # Use the existing successful adoption entry, without running a search.
            self.assertTrue(app._store_waler_result(dict(waler_id="W1", selected_plan={
                "segments": [6000, 4000], "pieces": [("steel", 6000), ("steel", 4000)],
                "score": 1, "valid": True})))
            self.root.update()
            schedule.assert_called_once()
            current = app._project_results.selected_plan_ids[("waler", "W1")]
            self.assertEqual(len(batches.batches.get_children()), 3)
            self.assertEqual(members.plans.item(current, "values")[0], "☑")
            self.assertEqual(batches.batches.item(batch, "values")[-1], "1")

        # Confirm an edit through the existing staging and adoption callbacks.
        count = len(app._project_results.plan_records)
        item = app.result_items[current]
        staged = WalerPlanEditing(app.project_data).stage_edit(item["result"], [5000, 5000])
        self.assertTrue(app._adopt_waler_plan_edit(item, staged, current))
        self.root.update()
        self.assertEqual(len(app._project_results.plan_records), count)
        self.assertIn("人工修改", members.plans.item(current, "values")[2])
        current_batch = app._project_results.plan_records[current].batch_id
        batches.batches.selection_set(current_batch)
        self.root.update()
        self.assertIn("人工修改", batches.plans.item(current, "values")[2])
        self.assertEqual(app._visible_result_scope()[0], {"waler": 2, "support": 0})

        # Execute the real validation flow on the UI thread for deterministic Tk scheduling.
        with patch("main.threading.Thread", side_effect=lambda **kw: SimpleNamespace(start=kw["target"])):
            app._validate_current_results()
            self.root.update()
        self.assertIs(members.history, app._project_results.enable_history())
        self.assertIs(batches.history, members.history)
        self.assertEqual(members.plans.item(current, "values")[-2:],
                         batches.plans.item(current, "values")[-2:])
        self.assertNotIn("驗證中", app.result_validation_var.get())

    def test_popout_keeps_validation_in_results_and_details_after_selection_and_engineering_edit(self):
        app, _batch, first, _second = self.full_app()
        with patch.object(app, "_schedule_result_validation") as schedule, \
             patch("bracing_optimizer.application.result_validation.ValidateProjectResults.evaluate",
                   side_effect=AssertionError("preview evaluated")):
            app._open_preview_popout()
            self.root.update()
            app._select_history_plan(first)
            self.assertIn("待驗證", app.result_validation_var.get())
            changed = dict(app.walers[0], EndX=11000)
            self.assertTrue(app._commit_engineering_row("walers", 0, changed))
            self.root.update()
            self.assertIn("待驗證", app.result_validation_var.get())
            self.assertIn("輸入條件已變更", app.result_validation_var.get())
            for tab in (app.member_results_tab, app.batch_results_tab):
                app.analysis_notebook.select(tab)
                self.root.update()
                self.assertTrue(app.results_footer.winfo_viewable())
            app.analysis_notebook.select(app.material_results_tab)
            self.root.update()
            self.assertFalse(app.results_footer.winfo_ismapped())
            schedule.assert_not_called()
            self.assertFalse(any("驗證" in text.get_text() or "目前組合" in text.get_text()
                                 for text in app._preview_popout_surface.ax.texts))

        app.analysis_notebook.select(app.member_results_tab)
        with patch("main.threading.Thread", side_effect=lambda **kw: SimpleNamespace(start=kw["target"])):
            app._validate_current_results()
            self.root.update()
        self.assertIn("不合法", app.result_validation_var.get())
        combo = app._project_results.current_validation["combination"]
        self.assertIn(combo["reason"], app.result_validation_var.get())
        app._show_current_validation_details()
        self.root.update()
        dialog = next(widget for widget in self.root.winfo_children()
                      if isinstance(widget, tk.Toplevel) and widget.title() == "目前結果驗證明細")
        widgets = list(dialog.winfo_children())
        detail_texts = []
        while widgets:
            widget = widgets.pop()
            if isinstance(widget, tk.Text):
                detail_texts.append(widget.get("1.0", "end"))
            widgets.extend(widget.winfo_children())
        self.assertTrue(any(combo["reason"] in text and "W1" in text for text in detail_texts))
        self.assertFalse(any("驗證" in text.get_text() or "目前組合" in text.get_text()
                             for text in app._preview_popout_surface.ax.texts))

    def test_full_app_navigation_and_history_preview_preserve_formal_state_and_browsing(self):
        app, batch, first, second = self.full_app()
        members, batches = app.history_panel, app.batch_history_panel
        members.plans.selection_set(second)
        batches.plans.selection_set(first)
        self.root.update()
        before = copy.deepcopy(app._project_results.to_payload([]))
        material = app._build_material_summary_payload()
        def preview_drawing():
            return ([line.get_xydata().tolist() for line in app.ax.lines],
                    [patch.get_path().vertices.tolist() for patch in app.ax.patches],
                    [text.get_text() for text in app.ax.texts])

        preview = preview_drawing()
        with patch.object(app, "_schedule_result_validation") as validate, \
             patch.object(app, "_store_waler_result") as adopt:
            for tab in app.analysis_notebook.tabs():
                app.analysis_notebook.select(tab)
                self.root.update()
            for tab, panel, key in ((app.member_results_tab, members, second),
                                    (app.batch_results_tab, batches, first)):
                app.analysis_notebook.select(tab)
                self.root.update()
                self.assertEqual(panel.plans.selection(), (key,))
                panel._preview()
                self.assertTrue(panel.canvas.find_all())
            validate.assert_not_called()
            adopt.assert_not_called()
        self.assertEqual(app._project_results.to_payload([]), before)
        self.assertEqual(app._build_material_summary_payload(), material)
        self.assertEqual(preview_drawing(), preview)
        self.assertFalse(app.project_dirty)

    def test_full_app_project_load_clear_and_member_deletion_clear_browsing(self):
        app, batch, first, second = self.full_app()
        members, batches = app.history_panel, app.batch_history_panel
        members.plans.selection_set(second)
        batches.plans.selection_set(first)
        self.root.update()
        payload = app._build_project_payload()
        app._apply_project_payload(payload)
        self.root.update()
        for panel in (members, batches):
            self.assertFalse(panel.source_tree.selection())
            self.assertFalse(panel.plans.get_children())
            self.assertFalse(panel.canvas.find_all())
        members.members.selection_set("member:waler:W1")
        batches.batches.selection_set(batch)
        self.root.update()
        members.plans.selection_set(second)
        batches.plans.selection_set(first)
        self.root.update()
        app.project_data.walers[:] = [row for row in app.project_data.walers if row["WalerID"] != "W1"]
        app._project_results.delete_member_history("waler", "W1")
        app._refresh_results_tree()
        self.root.update()
        for panel in (members, batches):
            self.assertFalse(panel.plans.selection())
            self.assertFalse(panel.canvas.find_all())
            self.assertEqual(panel.details.get("1.0", "end").strip(), "")
        app._reset_to_new_project()
        self.root.update()
        for panel in (members, batches):
            self.assertFalse(panel.source_tree.get_children())
            self.assertFalse(panel.plans.get_children())

    def test_full_app_refresh_failure_keeps_committed_selection_and_sets_projection_guard(self):
        app, batch, first, second = self.full_app()
        with patch.object(app.batch_history_panel, "refresh", side_effect=RuntimeError("batch refresh failed")):
            with self.assertRaisesRegex(RuntimeError, "batch refresh failed"):
                app._select_history_plan(first)
        self.assertEqual(app._project_results.selected_plan_ids[("waler", "W1")], first)
        self.assertTrue(app.project_dirty)
        self.assertTrue(app.projection_stale)
        self.assertIn("batch refresh failed", app.projection_error)


if __name__ == "__main__":
    unittest.main()
