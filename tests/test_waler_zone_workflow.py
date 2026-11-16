"""Mode selection and the complete Main -> Dialog -> atomic adoption boundary."""
import copy
import gc
import time
import tkinter as tk
import unittest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock, patch

from main import SupportInputApp
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_operation_registry import SolverOperationRegistry, SolverKind
from bracing_optimizer.application.waler_solver_guard import WalerSolverBusyGuard
from bracing_optimizer.application.waler_solve_scope import resolve_waler_scope
from bracing_optimizer.application.member_design_projection import apply_design_projection
from bracing_optimizer.domain.member_design import MemberForm, ZoneForms, MemberDesignSettings
from bracing_optimizer.presentation.dialogs.single_support_solver_dialog import SingleSupportSelectionDialog
from bracing_optimizer.presentation.dialogs.waler_global_solver_dialog import (
    WalerGlobalSolverDialog, format_waler_global_result_summary,
)
from bracing_optimizer.application.result_status import batch_source_label
from tests.test_waler_zone_scope import two_zone_project, solve_zone
from tests import test_waler_global_apply as apply_tests
from tests import test_waler_global_reliability as reliability_tests


def app_for_zone():
    app = apply_tests.WalerGlobalApplyTests().make_app()
    app.project_data = two_zone_project()
    app._project_results = ProjectResultModel()
    app.root = Mock()
    app._complete_engineering_edits_before_solver = Mock(return_value=True)
    app._ensure_calculation_allowed = Mock()
    app.make_waler_global_optimizer = Mock()
    from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, WalerInputBuilder
    app.support_input_builder, app.waler_input_builder = SupportInputBuilder(), WalerInputBuilder()
    return app


class WalerZoneWorkflowTests(unittest.TestCase):
    def test_cancel_allocates_no_snapshot_or_worker(self):
        app = app_for_zone()
        before = copy.deepcopy(app.project_data.__dict__)
        app._ensure_solver_operation_registry = Mock()
        with patch('main.SingleSupportSelectionDialog', return_value=SimpleNamespace(open=Mock(return_value=None))), patch('main.WalerGlobalSolverDialog') as dialog:
            app._open_waler_global_solver()
        app._ensure_solver_operation_registry.assert_not_called()
        dialog.assert_not_called()
        self.assertEqual(app.project_data.__dict__, before)

    def test_empty_then_cancel_and_no_zone_create_no_worker(self):
        app = app_for_zone()
        label = resolve_waler_scope(app.project_data, 'A').label
        with patch('main.SingleSupportSelectionDialog', return_value=SimpleNamespace(open=Mock(side_effect=[label, None]))), patch('main.WalerGlobalSolverDialog') as dialog:
            app._open_waler_global_solver()
        dialog.assert_not_called()
        self.assertIn('沒有圍令', app.show_result.call_args.args[0])

    def test_all_rc_zone_returns_to_picker_without_snapshot(self):
        app = app_for_zone()
        apply_design_projection(app.project_data, replace(app.project_data.support_design_settings,
            forms=tuple(replace(form, material_spec='RC') if form.role == 'waler' else form
                        for form in app.project_data.support_design_settings.forms)))
        label = resolve_waler_scope(app.project_data, 'W').label
        app._ensure_solver_operation_registry = Mock()
        with patch('main.SingleSupportSelectionDialog', return_value=SimpleNamespace(open=Mock(side_effect=[label, None]))), \
                patch('main.WalerGlobalSolverDialog') as dialog:
            app._open_waler_global_solver()
        app._ensure_solver_operation_registry.assert_not_called()
        dialog.assert_not_called()
        self.assertIn('non-RC', app.show_result.call_args.args[0])

    def test_no_v2_zones_does_not_open_picker_or_worker(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        app = app_for_zone()
        app.project_data = ProjectDataModel(support_design_settings=MemberDesignSettings())
        app._ensure_solver_operation_registry = Mock()
        with patch('main.SingleSupportSelectionDialog') as picker, patch('main.WalerGlobalSolverDialog') as dialog:
            app._open_waler_global_solver()
        picker.assert_not_called()
        dialog.assert_not_called()
        app._ensure_solver_operation_registry.assert_not_called()
        self.assertIn('建立分區', app.show_result.call_args.args[0])

    def test_chosen_zone_passes_exact_inputs_and_guard_to_dialog(self):
        app = app_for_zone()
        scope = resolve_waler_scope(app.project_data, 'W')
        captured = {}

        def open_dialog(*args, **kwargs):
            captured.update(kwargs)
            self.assertEqual(tuple(item.waler_id for item in args[1]), ('W1',))
            kwargs['adoption_guard']()
            return Mock()

        with patch('main.SingleSupportSelectionDialog', return_value=SimpleNamespace(open=Mock(return_value=scope.label))), patch('main.WalerGlobalSolverDialog', side_effect=open_dialog):
            app._open_waler_global_solver()
        self.assertEqual(captured['solve_scope'], scope)
        self.assertFalse(app._ensure_solver_operation_registry().has_current_snapshots())
        app.project_data.walers[0]['EndY'] += 100
        with self.assertRaisesRegex(ValueError, '變更'):
            captured['adoption_guard']()

    def test_main_commit_only_adds_zone_and_refresh_failure_preserves_adoption(self):
        app = app_for_zone()
        result, _ = solve_zone(app.project_data)
        app.update_preview.side_effect = RuntimeError('projection failure')
        app._mark_projection_stale = Mock()
        with self.assertLogs('main', level='ERROR'):
            outcome = app._apply_waler_global_result(result)
        self.assertTrue(outcome.committed)
        self.assertFalse(outcome.refreshed)
        self.assertEqual(set(app._project_results.selected_plan_ids), {('waler', 'W1')})
        app._schedule_result_validation.assert_called_once()
        self.assertEqual(batch_source_label(next(iter(app._project_results.batches.values()))), '分區圍令／W')
        self.assertTrue(app._apply_waler_global_result(result).committed)
        app._schedule_result_validation.assert_called_once()

    def test_dialog_adoption_and_error_labels_are_scoped(self):
        app = app_for_zone()
        result, _ = solve_zone(app.project_data)
        dialog = reliability_tests.WalerGlobalReliabilityTests.make_completion_dialog(
            Mock(return_value=SimpleNamespace(committed=True, refreshed=True)))
        dialog.solve_scope = result.solve_scope
        text = format_waler_global_result_summary(result.solution, result.diagnostics, result.solve_scope)
        self.assertIn('分區 W（1 支）', text)
        self.assertNotIn('全場', text)
        self.assertTrue(dialog._display_result(result))
        dialog._adopt_current_result()
        self.assertIn('分區結果已採用', dialog.summary_var.get())
        dialog._display_error(ValueError('test'))
        self.assertIn('分區 W', dialog.summary_var.get())


class WalerZoneNativeGuiTests(unittest.TestCase):
    def setUp(self):
        gc.collect()
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.addCleanup(self.cleanup)

    def cleanup(self):
        # Flush Matplotlib's canvas-owned idle callbacks before cancelling
        # root timers; cancelling them through another widget leaves stale
        # Tcl command bookkeeping on the canvas during destroy.
        self.root.update()
        for child in self.root.winfo_children():
            if isinstance(child, tk.Toplevel):
                child.destroy()
        for timer in self.root.tk.call('after', 'info'):
            self.root.after_cancel(timer)
        self.root.destroy()
        gc.collect()

    def test_real_single_zone_picker_starts_empty_and_dialog_shows_scope(self):
        data = two_zone_project()
        scope = resolve_waler_scope(data, 'W')
        picker = SingleSupportSelectionDialog(self.root, [scope.label], title='選擇圍令分區', prompt='單選')
        self.assertEqual(picker.selection.get(), '')
        picker.selection.set(scope.label)
        picker._accept()
        self.assertEqual(picker.selected, scope.label)
        registry = SolverOperationRegistry()
        handle = registry.register_snapshot(SolverKind.GLOBAL_WALER)
        result, _ = solve_zone(data)
        dialog = WalerGlobalSolverDialog(self.root, result.request_inputs, Mock(), Mock(),
            WalerSolverBusyGuard(), registry, handle, Mock(), solve_scope=scope)
        self.root.update()
        self.assertIn('分區 W', dialog.dialog.title())
        self.assertIn('分區 W', dialog.run_button.cget('text'))
        self.assertEqual((dialog.short_ratio_var.get(), dialog.mid_ratio_var.get(), dialog.long_ratio_var.get()), ('20', '50', '30'))
        dialog._on_close()
        registry.close_snapshot(handle)

    def test_main_toolbar_switches_with_formal_mode(self):
        self.app = app = SupportInputApp(self.root)
        self.root.update()
        app.project_data = two_zone_project()
        app._update_context_toolbar()
        button = app.context_toolbar_buttons['waler_global_solver']
        self.assertEqual(button.cget('text'), '分區圍令配置')
        from tests.elevation_fixtures import same_plane_project
        app.project_data = same_plane_project()
        app._update_context_toolbar()
        self.assertEqual(button.cget('text'), '全部圍令配置')
        from bracing_optimizer.application.design_conversion import build_project_conversion
        from bracing_optimizer.application.support_design_editing import SupportDesignEditRequest
        app._project_results = ProjectResultModel()
        draft = build_project_conversion(app.project_data, app._project_results)
        self.assertTrue(app._commit_support_design_edit(SupportDesignEditRequest(
            draft.baseline, draft.settings, conversion=draft)))
        # The successful conversion refreshes the button without a tab change.
        self.assertEqual(button.cget('text'), '分區圍令配置')

    def test_native_zone_worker_completion_adopts_once_and_closes(self):
        self.app = app = SupportInputApp(self.root)
        app.project_data = two_zone_project()
        app._project_results = ProjectResultModel()
        app.project_dirty = False
        app._schedule_result_validation = Mock()
        result, _ = solve_zone(app.project_data)
        app.make_waler_global_optimizer = Mock(return_value=Mock(execute=Mock(return_value=result)))
        self.root.update()

        def run_dialog(dialog):
            dialog.run_button.invoke()
            deadline = time.monotonic() + 10
            while dialog._calculation_running and time.monotonic() < deadline:
                self.root.update()
                time.sleep(.01)
            self.assertFalse(dialog._calculation_running)
            self.assertIn('分區結果已採用', dialog.summary_var.get())
            self.assertEqual(set(app._project_results.selected_plan_ids), {('waler', 'W1')})
            dialog._on_close()

        with patch('main.SingleSupportSelectionDialog.open', return_value=result.solve_scope.label), \
                patch.object(WalerGlobalSolverDialog, 'open', run_dialog):
            app._open_waler_global_solver()
        app._schedule_result_validation.assert_called_once()
        self.assertTrue(app.project_dirty)
        self.assertFalse(app._ensure_solver_operation_registry().has_current_snapshots())


if __name__ == '__main__':
    unittest.main()
