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
from tests.test_single_support_input import model, result_model


class SingleSupportDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = model({}, {}, {})
        cls.results = result_model(cls.data, hidden=("S1",))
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
        self.assertEqual(self.app.result_items["Z"]["result"].plans[1], self.results.result_items["Z"]["result"].plans[1])
        self.assertEqual(self.app.result_items["Z"]["lifecycle"]["support_plan_origins"]["S0"], "automatic")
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
        self.assertEqual(self.app.result_items["Z"]["result"].plans[0].pieces, self.search.candidates[0].plan.pieces)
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

    def test_entry_requires_container_choice_and_rejects_duplicate_checked_neighbor(self):
        extra = copy.deepcopy(self.app.result_items["Z"])
        extra["support_visibility"] = {"S0": False, "S1": False, "S2": False}
        self.app.result_items["Alternative"] = extra
        label = "S0（分區 Z）"
        captured = []
        def open_only(dialog):
            captured.append(dialog.request.result_id)
            dialog._close()
        with patch("main.SingleSupportSelectionDialog.open", side_effect=[label, "Alternative"]), \
                patch("main.SingleSupportSolverDialog.open", open_only):
            self.app._open_single_support_solver()
        self.assertEqual(captured, ["Alternative"])
        extra["support_visibility"]["S2"] = True
        with patch("main.SingleSupportSelectionDialog.open", side_effect=[label, "Z"]), \
                patch("main.SingleSupportSolverDialog") as worker, patch.object(self.app, "show_result") as message, \
                patch("main.messagebox.showwarning") as warning:
            self.app._open_single_support_solver()
        worker.assert_not_called()
        self.assertIn("S2", message.call_args.args[0])
        self.assertIn("保留一個", message.call_args.args[0])
        warning.assert_called_once_with("無法開始單支支撐配置", message.call_args.args[0], parent=self.root)
        self.assertFalse(self.app._ensure_solver_operation_registry().has_current_snapshots())

    def test_shared_unit_preview_and_adoption_preserve_each_lane_visibility(self):
        app = self.app
        app.project_data = model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"}, {})
        app._project_results = result_model(app.project_data, hidden=("S1",))
        request = SingleSupportInputBuilder().build(app.project_data, app._project_results, "S1", "Z")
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
        item = app.result_items["Z"]
        self.assertFalse(item["support_visibility"]["S1"])
        self.assertTrue(item["support_visibility"]["S0"])
        self.assertEqual(item["result"].plans[0].pieces, item["result"].plans[1].pieces)
        self.assertEqual(item["lifecycle"]["support_plan_origins"]["S0"], "automatic")
        self.assertEqual(item["lifecycle"]["support_plan_origins"]["S1"], "automatic")

    def test_named_alternative_container_apply_uses_existing_result_group_identity(self):
        app = self.app
        identifier = "Z-方案2"
        extra = copy.deepcopy(app.result_items["Z"])
        extra["support_visibility"] = {"S0": False, "S1": False, "S2": False}
        app.result_items[identifier] = extra
        before = copy.deepcopy(app.result_items["Z"])
        request = SingleSupportInputBuilder().build(app.project_data, app._project_results, "S0", identifier)
        registry = app._ensure_solver_operation_registry()
        dialog = SingleSupportSolverDialog(self.root, request,
            OptimizeSingleSupport(copy.deepcopy(self.search.candidate_cache_updates)),
            app._apply_single_support_result, operation_registry=registry,
            snapshot_handle=registry.register_snapshot(SolverKind.SINGLE_SUPPORT),
            adoption_guard=app._ensure_mutation_allowed)
        self.finish(dialog)
        with patch.object(app, "_refresh_results_tree", wraps=app._refresh_results_tree) as refresh:
            dialog._apply()
        expected = app._get_result_tree_info(identifier, app.result_items[identifier])["group_iid"]
        self.assertEqual(refresh.call_args.kwargs["selected_id"], expected)
        self.assertTrue(app.results_tree.exists(expected))
        self.assertEqual(app.result_items["Z"], before)
        self.assertFalse(app.result_items[identifier]["support_visibility"]["S0"])
        self.assertEqual(app.result_items[identifier]["lifecycle"]["support_plan_origins"]["S0"], "automatic")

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
        old = copy.deepcopy(app.result_items["Z"]["result"].plans)
        old_handle = app._ensure_solver_operation_registry().register_snapshot(SolverKind.SINGLE_SUPPORT)
        with patch("main.messagebox.askyesno", return_value=True):
            changed, _, error = app._commit_project_field_edit("struts", 0, "ColumnPositions", "6000")
        self.assertTrue(changed, error)
        self.assertEqual([p.support_id for p in app.result_items["Z"]["result"].plans], ["S1", "S2"])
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
        item = app.result_items["Z"]
        current = {p.support_id: p for p in item["result"].plans}
        self.assertEqual(current["S1"].pieces, old[1].pieces)
        self.assertEqual(current["S2"].pieces, old[2].pieces)
        self.assertEqual(item["lifecycle"]["engineering_assessment"], "preserved")
        self.assertEqual(item["lifecycle"]["optimization_assessment"], "invalidated")
        result_payload = app._project_results.persisted_payload
        project_payload = {"schema_version": 4, "project_information": {"project_name": "single-test"},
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
                self.assertEqual(loaded.to_payload(result_payload["material_summary"]), result_payload)
                app._project_results = loaded
                ExcelResultExporter().export(directory / "materials.xlsx",
                    loaded.collect_visible_material_details(), result_payload["material_summary"],
                    project_name="single-test")
                export_results_to_dxf(directory / "layout.dxf", app._visible_dxf_export_plans(),
                    app.walers, app.struts, app.braces, ExportCoordinateSystem("world"),
                    export_mode=DXFExportMode.RESULT_ONLY)
                self.assertTrue((directory / "materials.xlsx").is_file())
                self.assertTrue((directory / "layout.dxf").is_file())
