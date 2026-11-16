"""Real Tk session, toolbar, runtime invalidation and explicit adoption checks."""
import contextlib
import copy
import gc
import io
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from main import SupportInputApp
from bracing_optimizer.application.optimize_single_support import OptimizeSingleSupport
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.solver_operation_registry import SolverKind, SnapshotState
from bracing_optimizer.presentation.dialogs.single_support_solver_dialog import (
    SingleSupportSolverDialog, SingleSupportSelectionDialog,
)
from tests.test_single_support_input import model, result_model, y1a_geometry


class SingleSupportDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = model({}, {}, {})
        cls.results = result_model(cls.data, hidden=("S1",))
        cls.results.enable_history()
        cls.request = SingleSupportInputBuilder().build(cls.data, cls.results, "S0")
        with contextlib.redirect_stdout(io.StringIO()):
            cls.search = OptimizeSingleSupport({}).execute(cls.request)

    def setUp(self):
        # Tk objects from previous cases must be finalized on this UI thread,
        # before a subsequent worker can trigger Python's cyclic collector.
        gc.collect()
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.root.geometry("1024x768")
        self.app = SupportInputApp(self.root)
        self.app.project_data = copy.deepcopy(self.data)
        self.app._project_results = copy.deepcopy(self.results)
        self.app.project_dirty = False
        self.app._schedule_result_validation = Mock()
        self.app.support_candidate_cache = {}
        self.app.solver_memory = {"kept": 1}
        self.app._refresh_tree("struts")
        self.app._refresh_results_tree()
        self.root.update()
        self.addCleanup(self.cleanup)

    def cleanup(self):
        for child in list(self.root.winfo_children()):
            if isinstance(child, tk.Toplevel):
                child.destroy()
        for identifier in self.root.tk.call("after", "info"):
            self.root.after_cancel(identifier)
        self.root.destroy()
        self.app = None
        self.root = None
        gc.collect()

    def dialog(self, *, real_worker=False):
        registry = self.app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SINGLE_SUPPORT)
        optimizer = (OptimizeSingleSupport(copy.deepcopy(self.search.candidate_cache_updates))
                     if real_worker else Mock(execute=Mock(return_value=copy.deepcopy(self.search))))
        return SingleSupportSolverDialog(
            self.root, self.request, optimizer, self.app._apply_single_support_result,
            operation_registry=registry, snapshot_handle=handle,
            adoption_guard=self.app._ensure_mutation_allowed,
        )

    def finish(self, dialog):
        dialog._run_solver()
        deadline = time.monotonic() + 60
        while dialog._calculation_running and time.monotonic() < deadline:
            self.root.update()
            time.sleep(.01)
        self.root.update()
        self.assertFalse(dialog._calculation_running)
        self.assertIsNotNone(dialog.search_result, dialog.summary_var.get())

    def test_y1a_header_and_each_candidate_use_left_to_right_sides_without_changing_evidence(self):
        data = y1a_geometry()
        results = result_model(data)
        results.enable_history()
        self.app.project_data = data
        self.app._project_results = results
        before = copy.deepcopy(results.to_payload([]))
        for target, expected in (("S1", ("前側：無鄰支／不適用", "後側：S2")),
                                 ("S2", ("前側：S1", "後側：S3"))):
            with self.subTest(target=target):
                self.request = SingleSupportInputBuilder().build(data, results, target)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.search = OptimizeSingleSupport({}).execute(self.request)
                self.assertGreaterEqual(len(self.search.candidates), 2)
                evidence = copy.deepcopy(self.search.candidates)
                dialog = self.dialog()
                self.finish(dialog)
                header = dialog.neighbor_label.cget("text")
                for text in expected:
                    self.assertIn(text, header)
                self.assertLess(header.index("前側"), header.index("後側"))
                for index in (0, 1):
                    dialog.candidate_tree.selection_set(str(index))
                    dialog.dialog.geometry("900x650")
                    self.root.update()
                    dialog._show_candidate()
                    detail = dialog.details.get("1.0", "end")
                    self.assertLess(detail.index("前側"), detail.index("後側"))
                    for text in expected:
                        # Details use a space before the member instead of the header colon.
                        self.assertIn(text.split("：")[0] + " " +
                                      (text.split("：")[1] if "S" in text.split("：")[1] else ""), detail)
                self.assertEqual(dialog.search_result.candidates, evidence)
                self.assertEqual(results.to_payload([]), before)
                dialog._close()

    def test_real_worker_preview_and_apply_updates_once(self):
        dialog = self.dialog(real_worker=True)
        before = copy.deepcopy(self.app._project_results.to_payload([]))
        with patch.object(self.app, "update_preview", wraps=self.app.update_preview) as preview:
            self.finish(dialog)
            self.assertEqual(len(dialog.candidate_tree.get_children()), 5)
            for index in (1, 3, 0):
                dialog.candidate_tree.selection_set(str(index))
                dialog._show_candidate()
            self.assertEqual(self.app._project_results.to_payload([]), before)
            self.assertFalse(self.app.project_dirty)
            self.assertFalse(self.app.support_candidate_cache)
            preview.assert_not_called()
            self.assertIn("來源=", dialog.details.get("1.0", "end"))
            self.assertIn("配對：", dialog.details.get("1.0", "end"))
            self.assertIn("鋼材", dialog.candidate_tree.item("0", "values")[-1])
            dialog._apply()
            self.assertEqual(preview.call_count, 1)
        self.assertTrue(self.app.project_dirty)
        for key, record in self.results.plan_records.items():
            self.assertEqual(self.app._project_results.plan_records[key], record)
        chosen = self.app._project_results.selected_plan_ids[("support", "S0")]
        self.assertEqual(self.app._project_results.plan_records[chosen].origin, "automatic")
        self.assertEqual(len(self.app._project_results.plan_records), len(self.results.plan_records) + 1)
        self.app._schedule_result_validation.assert_called_once()
        self.assertFalse(dialog.dialog.winfo_exists())

    def test_cancel_discards_draft_and_preserves_all_formal_state(self):
        dialog = self.dialog()
        before = copy.deepcopy(self.app._current_runtime_outcome())
        self.finish(dialog)
        dialog._close()
        self.assertEqual(self.app._project_results.__dict__, before.project_results.__dict__)
        self.assertFalse(self.app.project_dirty)
        self.assertFalse(self.app.support_candidate_cache)

    def test_stale_after_completion_rejects_apply_and_cache(self):
        dialog = self.dialog()
        self.finish(dialog)
        registry = self.app._ensure_solver_operation_registry()
        registry.invalidate_open_and_running("engineering_input_change")
        self.root.update()
        self.assertIsNone(dialog.search_result)
        dialog._apply()
        self.assertFalse(self.app.project_dirty)
        self.assertFalse(self.app.support_candidate_cache)
        self.assertIn("工程資訊已修改", dialog.summary_var.get())
        dialog._close()

    def test_stale_running_ignores_late_progress_completion_and_blocks_close(self):
        dialog = self.dialog()
        registry = self.app._ensure_solver_operation_registry()
        execution = registry.start_execution(dialog.snapshot_handle)
        dialog._calculation_running = True
        with patch("bracing_optimizer.presentation.dialogs.single_support_solver_dialog.messagebox.showinfo") as info:
            dialog._close()
            info.assert_called_once()
        registry.invalidate_open_and_running("engineering_input_change")
        self.assertTrue(execution.cancellation_token.is_cancelled)
        message = dialog.summary_var.get()
        dialog._progress(execution, "late progress")
        self.assertEqual(dialog.summary_var.get(), message)
        dialog._finish_worker(execution, self.search, None)
        self.assertIsNone(dialog.search_result)
        self.assertFalse(self.app.project_dirty)
        dialog._close()

    def test_cad_and_projection_guards_block_run_and_apply(self):
        for flag, value in (("cad_ack_unresolved_event_id", "pending"), ("projection_stale", True)):
            dialog = self.dialog()
            setattr(self.app, flag, value)
            dialog._run_solver()
            self.assertFalse(dialog._calculation_running)
            self.assertIsNone(dialog.search_result)
            setattr(self.app, flag, None if flag.startswith("cad") else False)
            self.finish(dialog)
            setattr(self.app, flag, value)
            dialog._apply()
            self.assertFalse(self.app.project_dirty)
            self.assertIn("未套用", dialog.summary_var.get())
            setattr(self.app, flag, None if flag.startswith("cad") else False)
            dialog._close()

    def test_projection_failure_keeps_complete_commit_and_sets_guard(self):
        dialog = self.dialog()
        self.finish(dialog)
        with patch.object(self.app, "_refresh_results_tree", side_effect=RuntimeError("injected")), \
                patch("bracing_optimizer.presentation.dialogs.single_support_solver_dialog.messagebox.showwarning") as warning:
            dialog._apply()
        warning.assert_called_once()
        self.assertTrue(self.app.project_dirty)
        self.assertTrue(self.app.projection_stale)
        self.assertEqual(self.app._project_results.plan_records[self.app._project_results.selected_plan_ids[("support", "S0")]].pieces, tuple(self.search.candidates[0].plan.pieces))
        self.assertTrue(self.app._project_results.persisted_payload)

    def test_toolbar_only_in_engineering_struts(self):
        app = self.app
        button = app.context_toolbar_buttons["single_support_solver"]
        for top in app.notebook.tabs():
            app.notebook.select(top)
            for child in app.engineering_notebook.tabs():
                app.engineering_notebook.select(child)
                app._update_context_toolbar()
                self.root.update()
                expected = (app.notebook.tab(top, "text") == "工程配置" and
                            app.engineering_notebook.tab(child, "text") == "支撐")
                self.assertEqual(bool(button.winfo_manager()), expected)
                if expected:
                    self.assertEqual(
                        app.context_toolbar.pack_slaves()[-2:],
                        [button, app.context_toolbar_buttons["support_solver"]],
                    )
                elif (app.notebook.tab(top, "text") == "工程配置" and
                      app.engineering_notebook.tab(child, "text") == "圍令"):
                    self.assertEqual(
                        app.context_toolbar.pack_slaves()[-2:],
                        [app.context_toolbar_buttons["waler_solver"],
                         app.context_toolbar_buttons["waler_global_solver"]],
                    )
        for name, label in (
            ("single_support_solver", "單支支撐配置"),
            ("support_solver", "分區支撐配置"),
            ("waler_solver", "單支圍令配置"),
            ("waler_global_solver", "全部圍令配置"),
        ):
            self.assertEqual(app.context_toolbar_buttons[name].cget("text"), label)

    def test_container_picker_starts_empty_and_cancel_creates_no_worker(self):
        selection = SingleSupportSelectionDialog(self.root, ["Z", "Other"], title="選擇替換成果容器")
        self.assertEqual(selection.selection.get(), "")
        selection._accept()
        self.assertTrue(selection.dialog.winfo_exists())
        selection.dialog.destroy()
        with patch("main.SingleSupportSelectionDialog.open", return_value=None), \
                patch("main.SingleSupportSolverDialog") as solver:
            self.app._open_single_support_solver()
        solver.assert_not_called()
        self.assertFalse(self.app._ensure_solver_operation_registry().has_current_snapshots())

    def test_entry_needs_no_container_choice_and_rejects_legacy_neighbor_conflict(self):
        app = self.app
        layouts = [{"member_kind": record.member_kind, "member_id": record.member_id, "pieces": record.pieces}
                   for record in app._project_results.plan_records.values()]
        app._project_results.adopt_batch(layouts, source="zone-support", event_id="alternative")
        captured = []
        def open_only(dialog):
            captured.append(dialog.request.source_result_id)
            dialog._close()
        label = "S0（分區 Z）"
        with patch("main.SingleSupportSelectionDialog.open", return_value=label) as choose, patch("main.SingleSupportSolverDialog.open", open_only):
            app._open_single_support_solver()
        self.assertEqual(captured, [None])
        choose.assert_called_once()
        legacy = result_model(app.project_data, hidden=("S0", "S1"))
        legacy.result_items["Alternative"] = copy.deepcopy(legacy.result_items["Z"])
        app._project_results = legacy
        with patch("main.SingleSupportSelectionDialog.open", return_value=label), patch("main.SingleSupportSolverDialog") as worker, patch("main.messagebox.showwarning") as warning:
            app._open_single_support_solver()
        worker.assert_not_called()
        self.assertIn("S2", str(warning.call_args))
        self.assertIn("保留一個", str(warning.call_args))
        self.assertFalse(app._ensure_solver_operation_registry().has_current_snapshots())

    def test_shared_unit_preview_and_adoption_preserve_each_lane_visibility(self):
        app = self.app
        app.project_data = model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"}, {})
        app._project_results = result_model(app.project_data, hidden=("S1",))
        app._project_results.enable_history()
        old = app._project_results.plan_records
        request = SingleSupportInputBuilder().build(app.project_data, app._project_results, "S1")
        registry = app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SINGLE_SUPPORT)
        dialog = SingleSupportSolverDialog(self.root, request,
            OptimizeSingleSupport(copy.deepcopy(self.search.candidate_cache_updates)),
            app._apply_single_support_result, operation_registry=registry, snapshot_handle=handle,
            adoption_guard=app._ensure_mutation_allowed)
        self.finish(dialog)
        detail = dialog.details.get("1.0", "end")
        self.assertIn("S0：", detail)
        self.assertIn("S1：", detail)
        dialog._apply()
        current_model = app._project_results
        first, second = (current_model.plan_records[current_model.selected_plan_ids[("support", identifier)]] for identifier in ("S0", "S1"))
        self.assertEqual(first.pieces, second.pieces)
        self.assertEqual(first.batch_id, second.batch_id)
        self.assertEqual((first.origin, second.origin), ("automatic", "automatic"))
        self.assertEqual(len(current_model.plan_records), len(old) + 2)
        self.assertTrue(all(current_model.plan_records[key] == record for key, record in old.items()))

    def test_history_adoption_adds_new_batch_without_touching_alternatives(self):
        app = self.app
        old = app._project_results.plan_records
        request = SingleSupportInputBuilder().build(app.project_data, app._project_results, "S0")
        registry = app._ensure_solver_operation_registry()
        dialog = SingleSupportSolverDialog(self.root, request,
            OptimizeSingleSupport(copy.deepcopy(self.search.candidate_cache_updates)), app._apply_single_support_result,
            operation_registry=registry, snapshot_handle=registry.register_snapshot(SolverKind.SINGLE_SUPPORT),
            adoption_guard=app._ensure_mutation_allowed)
        self.finish(dialog)
        dialog._apply()
        self.assertTrue(all(app._project_results.plan_records[key] == record for key, record in old.items()))
        self.assertEqual(len(app._project_results.plan_records), len(old) + 1)
        chosen = app._project_results.plan_records[app._project_results.selected_plan_ids[("support", "S0")]]
        self.assertNotIn(chosen.plan_id, old)
        self.assertEqual(chosen.origin, "automatic")
        self.assertFalse(dialog.dialog.winfo_exists())

    def test_zero_candidates_and_error_do_not_offer_apply(self):
        from dataclasses import replace
        dialog = self.dialog()
        for result, error in ((replace(self.search, candidates=()), None), (None, ValueError("numeric unresolved"))):
            execution = dialog.operation_registry.start_execution(dialog.snapshot_handle)
            dialog._calculation_running = True
            dialog._finish_worker(execution, result, error)
            self.assertEqual(str(dialog.apply_button.cget("state")), "disabled")
            self.assertFalse(self.app.project_dirty)
        dialog._close()

    def test_initial_run_preview_cancel_and_apply_only_commits_on_apply(self):
        from tests.test_initial_single_support import initial_search
        for apply in (False, True):
            app = self.app
            app._project_results = type(self.results)()
            app.project_dirty = False
            app.support_candidate_cache = {}
            request = SingleSupportInputBuilder().build(app.project_data, app._project_results, "S0")
            searched = initial_search(app.project_data, app._project_results)
            registry = app._ensure_solver_operation_registry()
            handle = registry.register_snapshot(SolverKind.SINGLE_SUPPORT)
            dialog = SingleSupportSolverDialog(
                self.root, request, Mock(execute=Mock(return_value=searched)),
                app._apply_single_support_result, operation_registry=registry,
                snapshot_handle=handle, adoption_guard=app._ensure_calculation_allowed,
            )
            self.assertIn("首次計算", dialog.dialog.title())
            self.assertEqual(dialog.run_button.cget("text"), "開始計算")
            before = copy.deepcopy(app._project_results.__dict__)
            self.finish(dialog)
            for index in range(len(searched.candidates)):
                dialog.candidate_tree.selection_set(str(index))
                dialog._show_candidate()
            self.assertEqual(before, app._project_results.__dict__)
            self.assertFalse(app.project_dirty)
            self.assertFalse(app.support_candidate_cache)
            if apply:
                dialog._apply()
                self.assertIn(("support", "S0"), {record.member for record in app._project_results.plan_records.values()})
                self.assertTrue(app.project_dirty)
                self.assertTrue(app.support_candidate_cache)
                self.assertEqual(len(app._project_results.plan_records), 1)
            else:
                dialog._close()
                self.assertEqual(before, app._project_results.__dict__)

    def test_initial_zero_error_cancel_and_stale_completion_leave_no_formal_result(self):
        from dataclasses import replace
        from bracing_optimizer.algorithms.cancellation import SolverCancelled
        from tests.test_initial_single_support import initial_search
        app = self.app
        app._project_results = type(self.results)()
        searched = initial_search(app.project_data, app._project_results)
        before = copy.deepcopy(app._project_results.__dict__)
        for result, error, stale in ((replace(searched, candidates=()), None, False),
                                     (None, ValueError("injected"), False),
                                     (None, SolverCancelled(), False),
                                     (searched, None, True)):
            registry = app._ensure_solver_operation_registry()
            handle = registry.register_snapshot(SolverKind.SINGLE_SUPPORT)
            dialog = SingleSupportSolverDialog(
                self.root, searched.input, Mock(), app._apply_single_support_result,
                operation_registry=registry, snapshot_handle=handle,
                adoption_guard=app._ensure_calculation_allowed,
            )
            execution = registry.start_execution(handle)
            dialog._calculation_running = True
            if stale:
                dialog._on_snapshot_stale("cad_update")
            dialog._finish_worker(execution, result, error)
            self.assertEqual(str(dialog.apply_button.cget("state")), "disabled")
            dialog._apply()
            dialog._close()
            self.assertEqual(before, app._project_results.__dict__)
            self.assertFalse(app.project_dirty)
            self.assertFalse(app.support_candidate_cache)

    def test_existing_group_entry_then_partial_reoptimization_save_open_and_exports(self):
        import json
        import tempfile
        from pathlib import Path
        from bracing_optimizer.algorithms import support
        from bracing_optimizer.application.project_results import ProjectResultModel
        from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer
        from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter
        from bracing_optimizer.infrastructure.dxf_result_export import (
            export_results_to_dxf, DXFExportMode, ExportCoordinateSystem,
        )
        app = self.app
        app._project_results = ProjectResultModel()

        def group_open(dialog):
            dialog._run_solver()
            deadline = time.monotonic() + 300
            while dialog._calculation_running and time.monotonic() < deadline:
                self.root.update()
                time.sleep(.01)
            self.assertFalse(dialog._calculation_running)
            self.assertIsNotNone(dialog.solution)
            self.assertTrue(dialog.solution.valid)
            dialog._on_close()

        with patch("main.ZoningSelectionDialog.open", return_value="Z"), \
                patch("main.SupportSolverDialog.open", group_open), \
                patch("main.messagebox.showinfo"), patch("main.messagebox.showwarning"), \
                patch("main.messagebox.showerror") as error_box:
            app._open_support_solver()
        error_box.assert_not_called()
        old = app._project_results.plan_records
        old_selection = app._project_results.selected_plan_ids
        old_handle = app._ensure_solver_operation_registry().register_snapshot(SolverKind.SINGLE_SUPPORT)
        with patch("main.messagebox.askyesno", return_value=True):
            changed, _, error = app._commit_project_field_edit("struts", 0, "ColumnPositions", "6000")
        self.assertTrue(changed, error)
        self.assertEqual(app._project_results.plan_records, old)
        self.assertEqual(app._project_results.selected_plan_ids, old_selection)
        self.assertEqual(app._ensure_solver_operation_registry().status(old_handle).state, SnapshotState.STALE)
        self.assertFalse(app.support_candidate_cache)
        self.assertFalse(app.solver_memory)

        def single_open(dialog):
            self.finish(dialog)
            for index in range(len(dialog.search_result.candidates)):
                dialog.candidate_tree.selection_set(str(index))
                dialog._show_candidate()
            dialog.candidate_tree.selection_set("0")
            dialog._apply()
            self.assertFalse(dialog.dialog.winfo_exists())

        label = f"{app.struts[0]['StrutID']}（分區 Z）"
        with patch("main.SingleSupportSelectionDialog.open", return_value=label), \
                patch("main.SingleSupportSolverDialog.open", single_open):
            app._open_single_support_solver()
        self.assertEqual(len(app._project_results.plan_records), len(old) + 1)
        self.assertTrue(all(app._project_results.plan_records[key] == record for key, record in old.items()))
        self.assertEqual(app._project_results.current_validation["combination"]["state"], "pending")
        result_payload = app._project_results.persisted_payload
        project_payload = {"schema_version": 5, "project_information": {"project_name": "single-test"},
                           "input_data": app.project_data.to_case_data(), "dxf_import_state": None,
                           "dxf_asset": None, "result": result_payload}
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            with patch.object(support, "evaluate_support_unit_pair", side_effect=AssertionError("read checked")), \
                    patch.object(support, "generate_single_support_candidates", side_effect=AssertionError("read solved")):
                path = directory / "project.json"
                path.write_text(json.dumps(project_payload), encoding="utf-8")
                reopened = json.loads(path.read_text(encoding="utf-8"))
                ProjectSerializer.validate_for_load(reopened)
                loaded = ProjectResultModel.from_payload(reopened["result"])
                self.assertEqual(loaded.to_payload([]), result_payload)
                loaded.refresh_history_projection(app.project_data)
                app._project_results = loaded
                ExcelResultExporter().export(directory / "materials.xlsx",
                    loaded.collect_visible_material_details(), app._build_material_summary_payload(),
                    project_name="single-test")
                export_results_to_dxf(directory / "layout.dxf", app._visible_dxf_export_plans(),
                    app.walers, app.struts, app.braces, ExportCoordinateSystem("world"),
                    export_mode=DXFExportMode.RESULT_ONLY)
                self.assertTrue((directory / "materials.xlsx").is_file())
                self.assertTrue((directory / "layout.dxf").is_file())
