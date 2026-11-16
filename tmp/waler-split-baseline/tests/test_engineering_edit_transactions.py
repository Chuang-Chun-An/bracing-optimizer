import copy
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_operation_registry import SolverKind, CompletionDisposition
from tests import test_main_project_editing as main_editing_fixture
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_result_changes import results


class EngineeringEditTransactionsTests(unittest.TestCase):
    def setUp(self):
        self.app = main_editing_fixture.MainProjectEditingTests().make_app(with_dxf=False)
        self.app.project_data = project()
        self.app._project_results = results(self.app.project_data)
        self.app._project_results.enable_history()
        self.app._project_results.refresh_history_projection(self.app.project_data)
        self.app.project_dirty = False
        self.app.project_dirty_reason = ''
        self.app.solver_memory = {'waler': {'old': 1}}
        self.app.support_candidate_cache = {'support': [1]}
        self.app._refresh_tree = Mock()
        self.app._refresh_results_tree = Mock()
        self.app._update_material_summary = Mock()
        self.app._refresh_projection_guard_ui = Mock()
        confirm = patch('main.messagebox.askyesno', return_value=True)
        self.confirm = confirm.start()
        self.addCleanup(confirm.stop)

    def snapshot(self):
        return copy.deepcopy((self.app.project_data.__dict__, self.app._project_results.to_payload([]),
                              self.app.solver_memory, self.app.support_candidate_cache,
                              self.app.project_dirty, self.app.project_dirty_reason,
                              getattr(self.app, 'dxf_last_import_debug', None)))

    def edit(self, field='ColumnPositions', value='4000,7000', table='struts'):
        return self.app._commit_project_field_edit(table, 0, field, value)

    def test_cancel_preserves_all_committed_state_and_does_not_cancel_worker(self):
        registry = self.app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SUPPORT)
        execution = registry.start_execution(handle)
        self.app._member_draft = self.app._new_member_draft('struts', 0)
        self.app._member_draft.values['ColumnPositions'] = '4000,7000'
        self.app._ask_member_draft_action = Mock(return_value='cancel')
        before = self.snapshot()
        self.assertFalse(self.app._complete_engineering_edits_before_solver())
        self.assertEqual(before, self.snapshot())
        self.assertTrue(registry.can_adopt(handle, execution.identity))
        self.assertFalse(execution.cancellation_token.is_cancelled)

    def test_accept_commits_partial_results_and_cancels_every_snapshot_after_commit(self):
        registry = self.app._ensure_solver_operation_registry()
        handles = [registry.register_snapshot(kind) for kind in SolverKind]
        executions = [registry.start_execution(handle) for handle in handles]
        observed = []
        registry.set_stale_listener(handles[0], lambda _reason: observed.append(self.app.struts[0]['ColumnPositions']))
        changed, _, error = self.edit()
        self.assertTrue(changed)
        self.assertFalse(error)
        self.assertEqual(observed, ['4000,7000'])
        self.assertEqual(self.app.solver_memory, {})
        self.assertEqual(self.app.support_candidate_cache, {})
        self.assertEqual({r.member_id for r in self.app._project_results.plan_records.values() if r.member_kind == 'support'}, {'S1', 'S2', 'S3'})
        self.assertEqual(self.app._project_results.current_validation['combination']['state'], 'pending')
        for handle, execution in zip(handles, executions):
            self.assertTrue(execution.cancellation_token.is_cancelled)
            self.assertEqual(registry.complete_execution(handle, execution.identity), CompletionDisposition.STALE)
        self.confirm.assert_not_called()

    def test_listener_failure_keeps_committed_state_and_notifies_remaining_handles(self):
        registry = self.app._ensure_solver_operation_registry()
        first = registry.register_snapshot(SolverKind.SUPPORT)
        second = registry.register_snapshot(SolverKind.GLOBAL_WALER)
        execution = registry.start_execution(second)
        registry.set_stale_listener(first, Mock(side_effect=RuntimeError('widget gone')))
        notified = Mock()
        registry.set_stale_listener(second, notified)
        changed, _, error = self.edit()
        self.assertTrue(changed)
        self.assertFalse(error)
        self.assertTrue(self.app.projection_stale)
        notified.assert_called_once()
        self.assertTrue(execution.cancellation_token.is_cancelled)
        self.assertIn('S1', {r.member_id for r in self.app._project_results.plan_records.values()})

    def test_manual_history_is_retained_without_confirmation(self):
        key = next(key for key, record in self.app._project_results.plan_records.items() if record.member == ('support', 'S1'))
        self.app._project_results.overwrite_plan(key, [('steel', 4000), ('jack', 600)])
        before = self.app._project_results.plan_records
        self.assertTrue(self.edit()[0])
        self.assertEqual(self.app._project_results.plan_records, before)
        self.confirm.assert_not_called()

    def test_unselected_history_remains_unselected_without_confirmation(self):
        model = self.app._project_results
        model.select_plan('support', 'S2', None)
        selected = model.selected_plan_ids
        self.assertTrue(self.edit()[0])
        self.assertEqual(self.app._project_results.selected_plan_ids, selected)
        self.confirm.assert_not_called()

    def test_stale_target_rejects_original_draft(self):
        baseline = copy.deepcopy(self.app.struts[0])
        self.app.struts[0]['EndY'] = 12000
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.app._commit_engineering_row('struts', 0, {**baseline, 'ColumnPositions': '4000,7000'},
                                            expected_row=baseline, expected_elevation_mm=0)
        self.assertEqual(before, self.snapshot())
        self.confirm.assert_not_called()

    def test_staging_failure_never_crosses_registry_barrier(self):
        registry = self.app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SUPPORT)
        execution = registry.start_execution(handle)
        before = self.snapshot()
        with patch.object(ProjectResultModel, 'to_payload', side_effect=ValueError('serialization failed')):
            changed, _, error = self.edit()
        self.assertFalse(changed)
        self.assertIn('serialization failed', error)
        self.assertEqual(before, self.snapshot())
        self.assertTrue(registry.can_adopt(handle, execution.identity))
        self.confirm.assert_not_called()

    def test_remark_does_not_confirm_cancel_or_clear_cache(self):
        registry = self.app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.GLOBAL_WALER)
        execution = registry.start_execution(handle)
        memory, candidates = self.app.solver_memory, self.app.support_candidate_cache
        self.assertTrue(self.edit('Remark', 'note', 'walers')[0])
        self.assertIs(self.app.solver_memory, memory)
        self.assertIs(self.app.support_candidate_cache, candidates)
        self.assertTrue(registry.can_adopt(handle, execution.identity))
        self.confirm.assert_not_called()

    def test_pure_rename_preserves_cache_and_does_not_show_confirmation(self):
        memory, candidates = self.app.solver_memory, self.app.support_candidate_cache
        self.assertTrue(self.edit('WalerID', 'W1A', 'walers')[0])
        self.assertIs(self.app.solver_memory, memory)
        self.assertIs(self.app.support_candidate_cache, candidates)
        self.assertIn(('waler', 'W1A'), {r.member for r in self.app._project_results.plan_records.values()})
        self.assertEqual(self.app.struts[0]['FromWaler'], 'W1A')
        self.confirm.assert_not_called()

    def test_late_no_effect_rename_is_rejected_while_snapshot_is_open(self):
        registry = self.app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SUPPORT)
        before = self.snapshot()
        changed, _, error = self.edit('StrutID', 'S1A')
        self.assertFalse(changed)
        self.assertTrue(error)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(registry.status(handle).state.value, 'open')
        self.confirm.assert_not_called()

    def test_no_results_input_change_preserves_cache_and_needs_no_confirmation(self):
        self.app._project_results = ProjectResultModel()
        memory, candidates = self.app.solver_memory, self.app.support_candidate_cache
        self.assertTrue(self.edit('EndY', '11000')[0])
        self.assertIs(self.app.solver_memory, memory)
        self.assertIs(self.app.support_candidate_cache, candidates)
        self.confirm.assert_not_called()

    def test_noop_and_invalid_input_have_no_side_effects(self):
        before = self.snapshot()
        self.assertFalse(self.edit('EndY', '10000')[0])
        self.assertFalse(self.edit('EndY', 'invalid')[0])
        self.assertEqual(before, self.snapshot())
        self.confirm.assert_not_called()

    def test_combined_rename_and_engineering_edit_retains_all_ids_without_confirmation(self):
        before = self.app._project_results.plan_records
        row = {**self.app.struts[0], 'StrutID': 'S1A', 'ColumnPositions': '4000,7000'}
        self.assertTrue(self.app._commit_engineering_row('struts', 0, row))
        after = self.app._project_results.plan_records
        self.assertEqual(set(before), set(after))
        for key in before:
            self.assertEqual(before[key].pieces, after[key].pieces)
        self.assertNotIn(('support', 'S1'), {record.member for record in after.values()})
        self.confirm.assert_not_called()

    def test_duplicate_automatic_focusout_commits_once_without_confirmation(self):
        for _ in range(3):
            self.app._commit_project_field_edit('struts', 0, 'ColumnPositions', '4000,7000', automatic=True)
        self.confirm.assert_not_called()
        self.assertEqual(self.app.struts[0]['ColumnPositions'], '4000,7000')
        self.assertTrue(self.app.project_dirty)
        before = self.snapshot()
        self.assertFalse(self.app._commit_project_field_edit('struts', 0, 'ColumnPositions', '4000,7000')[0])
        self.assertEqual(before, self.snapshot())

    def test_all_solver_entries_finish_detail_draft_before_validation(self):
        for name in ('_open_support_solver', '_open_waler_solver', '_open_waler_global_solver'):
            with self.subTest(entry=name):
                self.app.struts[0]['ColumnPositions'] = '3000,7000'
                self.app._project_results = results(self.app.project_data)
                self.app._member_draft = self.app._new_member_draft('struts', 0)
                self.app._member_draft.values['ColumnPositions'] = '4000,7000'
                observed = []
                self.app._check_calculation_basics = lambda: observed.append(self.app.struts[0]['ColumnPositions']) or False
                with patch.object(self.app, '_ensure_solver_input_builders') as build:
                    getattr(self.app, name)()
                self.assertEqual(observed, ['4000,7000'])
                self.assertFalse(self.app._member_draft_modified())
                self.assertFalse(self.app._ensure_solver_operation_registry().has_current_snapshots())
                build.assert_not_called()

    def test_cancelled_detail_preflight_never_validates_builds_or_registers(self):
        self.app._member_draft = self.app._new_member_draft('struts', 0)
        self.app._member_draft.values['ColumnPositions'] = '4000,7000'
        self.app._ask_member_draft_action = Mock(return_value='cancel')
        self.app.validate_data = Mock()
        before = self.snapshot()
        with patch.object(self.app, '_ensure_solver_input_builders') as build:
            self.app._open_support_solver()
        build.assert_not_called()
        self.app.validate_data.assert_not_called()
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.app._member_draft.values['ColumnPositions'], '4000,7000')
        self.assertTrue(self.app._member_draft_modified())
        self.assertFalse(self.app._ensure_solver_operation_registry().has_current_snapshots())

    def test_dxf_formal_binding_renames_but_original_source_text_does_not(self):
        self.app.dxf_last_import_debug = {'converted': {'struts': [{'project_id': 'S1', 'id': 'original-S1'}]}}
        self.assertTrue(self.edit('StrutID', 'S1A')[0])
        binding = self.app.dxf_last_import_debug['converted']['struts'][0]
        self.assertEqual(binding['project_id'], 'S1A')
        self.assertEqual(binding['id'], 'original-S1')

    def test_result_target_reference_conflict_rejects_rename_atomically(self):
        self.app._project_results = results(self.app.project_data)
        self.app.result_items['Z1']['support_visibility']['S1A'] = True
        before = self.snapshot()
        changed, _, error = self.edit('StrutID', 'S1A')
        self.assertFalse(changed)
        self.assertTrue(error)
        self.assertEqual(before, self.snapshot())
        self.confirm.assert_not_called()

    def test_barrier_preparation_failure_does_not_revoke_snapshot_or_commit(self):
        registry = self.app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SUPPORT)
        execution = registry.start_execution(handle)
        before = self.snapshot()
        with patch('bracing_optimizer.application.solver_operation_registry.SolverInvalidationBatch',
                   side_effect=ValueError('cannot prepare barrier')):
            changed, _, error = self.edit()
        self.assertFalse(changed)
        self.assertIn('cannot prepare barrier', error)
        self.assertEqual(before, self.snapshot())
        self.assertTrue(registry.can_adopt(handle, execution.identity))
        self.assertFalse(execution.cancellation_token.is_cancelled)

    def test_engineering_stale_completion_of_all_three_dialogs_cannot_adopt_any_state(self):
        from bracing_optimizer.presentation.dialogs.support_solver_dialog import SupportSolverDialog
        from bracing_optimizer.presentation.dialogs.waler_solver_dialog import WalerSolverDialog
        from bracing_optimizer.presentation.dialogs.waler_global_solver_dialog import WalerGlobalSolverDialog
        registry = self.app._ensure_solver_operation_registry()
        kinds = (SolverKind.SUPPORT, SolverKind.SINGLE_WALER, SolverKind.GLOBAL_WALER)
        handles = [registry.register_snapshot(kind) for kind in kinds]
        executions = [registry.start_execution(handle) for handle in handles]
        self.assertTrue(self.edit()[0])
        before = self.snapshot()
        dialogs = []
        for cls, handle in zip((SupportSolverDialog, WalerSolverDialog, WalerGlobalSolverDialog), handles):
            dialog = cls.__new__(cls)
            dialog.operation_registry = registry
            dialog.snapshot_handle = handle
            dialog.adoption_guard = self.app._ensure_mutation_allowed
            dialog._snapshot_stale = True
            dialog._snapshot_stale_reason = 'engineering_input_change'
            dialog._calculation_running = True
            dialog.run_button = Mock()
            dialog.summary_var = Mock()
            dialogs.append(dialog)
        support_dialog, single, global_dialog = dialogs
        support_dialog.callback = Mock(side_effect=AssertionError('stale support adopted'))
        support_dialog.optimize_support_zone = Mock()
        support_dialog._display_solution = Mock()
        support_dialog._display_diagnostics_only = Mock()
        support_dialog._finish_worker(object(), object(), None, execution=executions[0],
                                      operation_result=SimpleNamespace(candidate_cache_updates={'late': True}))
        single._display_results = Mock()
        single._save_solver_memory = Mock()
        single._finish_worker([{}], object(), None, config=object(), execution=executions[1])
        global_dialog._closed = False
        global_dialog.dialog = SimpleNamespace(winfo_exists=lambda: True)
        global_dialog._display_result = Mock()
        global_dialog._adopt_current_result = Mock()
        global_dialog._display_error = Mock()
        global_dialog._finish_worker(object(), None, execution=executions[2])
        self.assertEqual(before, self.snapshot())
        support_dialog.callback.assert_not_called()
        support_dialog.optimize_support_zone.adopt_candidate_cache_updates.assert_not_called()
        single._save_solver_memory.assert_not_called()
        single._display_results.assert_not_called()
        global_dialog._adopt_current_result.assert_not_called()
        for dialog in dialogs:
            self.assertIn('工程資訊已修改', str(dialog.summary_var.set.call_args))


if __name__ == '__main__':
    unittest.main()
