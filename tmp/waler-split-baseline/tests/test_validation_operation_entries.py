"""Automatic entries consume the same scoped report before taking snapshots."""
import copy
import unittest
from contextlib import ExitStack
from unittest.mock import Mock, patch

from main import SupportInputApp
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_operation_registry import SolverOperationRegistry
from tests.test_engineering_input_change_impact import project


class ValidationOperationEntryTests(unittest.TestCase):
    def setUp(self):
        warning_patch = patch('main.messagebox.showwarning')
        self.warning = warning_patch.start()
        self.addCleanup(warning_patch.stop)
        self.app = SupportInputApp.__new__(SupportInputApp)
        a = self.app
        a.root = Mock()
        a.project_data = project()
        a._project_results = ProjectResultModel()
        a._complete_engineering_edits_before_solver = Mock(return_value=True)
        a._ensure_mutation_allowed = Mock()
        a._ensure_waler_solver_guard = Mock(return_value=Mock(is_busy=False))
        a._has_modified_waler_results = Mock(return_value=False)
        a._clear_error_tags = Mock()
        a._tag_error_row = Mock()
        a._field_label = lambda table, field: field
        a._table_label = lambda table: table
        a.show_result = Mock()
        a.solver_memory = {'kept': 1}
        a.support_candidate_cache = {'kept': 2}
        a.make_waler_optimizer = Mock()
        a.make_waler_global_optimizer = Mock()
        a.make_support_optimizer = Mock()
        from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, WalerInputBuilder
        a.support_input_builder = SupportInputBuilder()
        a.waler_input_builder = WalerInputBuilder()
        self.registry = SolverOperationRegistry()
        a._ensure_solver_operation_registry = Mock(return_value=self.registry)

    def invoke(self, entry, *, waler='W1', zoning='Z1', support='S1（分區 Z1）', selection=None):
        with ExitStack() as stack:
            stack.enter_context(patch('main.messagebox.showerror'))
            stack.enter_context(patch('main.messagebox.askyesno', return_value=True))
            chosen = {}
            for name, value in [('WalerSelectionDialog', waler), ('ZoningSelectionDialog', zoning),
                                ('SingleSupportSelectionDialog', support)]:
                chosen[name] = stack.enter_context(patch('main.' + name))
                chosen[name].return_value.open.return_value = value
            if selection:
                chosen[selection[0]].return_value.open.side_effect = selection[1]
            dialogs = {name: stack.enter_context(patch('main.' + name)) for name in (
                'WalerSolverDialog', 'WalerGlobalSolverDialog', 'SupportSolverDialog', 'SingleSupportSolverDialog')}
            register = stack.enter_context(patch.object(self.registry, 'register_snapshot',
                                                        wraps=self.registry.register_snapshot))
            getattr(self.app, entry)()
        self.assertFalse(self.registry.has_current_snapshots())
        return dialogs, register

    def test_support_target_problem_allows_both_waler_entries_without_mutating_state(self):
        a = self.app
        a.struts[0]['TargetJackRegions'] = [99]
        before = copy.deepcopy((a.project_data.__dict__, a._project_results.__dict__,
                                a.solver_memory, a.support_candidate_cache))
        for entry, dialog in [('_open_waler_solver', 'WalerSolverDialog'),
                              ('_open_waler_global_solver', 'WalerGlobalSolverDialog')]:
            calls, register = self.invoke(entry)
            calls[dialog].assert_called_once()
            register.assert_called_once()
        self.assertEqual(before, (a.project_data.__dict__, a._project_results.__dict__,
                                  a.solver_memory, a.support_candidate_cache))

    def test_missing_waler_lengths_block_only_selected_or_global(self):
        self.app.walers[1]['material_spec'] = 'H350x350'
        calls, register = self.invoke('_open_waler_solver', waler='W1')
        calls['WalerSolverDialog'].assert_called_once()
        for entry, target in [('_open_waler_solver', 'W2'), ('_open_waler_global_solver', 'W1')]:
            calls, register = self.invoke(entry, waler=target)
            register.assert_not_called()
            self.assertTrue(all(not call.called for call in calls.values()))
        calls, _ = self.invoke('_open_support_solver')
        calls['SupportSolverDialog'].assert_called_once()

    def test_other_zone_preparation_does_not_block_selected_zone(self):
        self.app.struts[0]['Zoning'] = 'Other'
        self.app.struts[0]['TargetJackRegions'] = [99]
        calls, _ = self.invoke('_open_support_solver')
        calls['SupportSolverDialog'].assert_called_once()
        calls, register = self.invoke('_open_support_solver', zoning='Other')
        register.assert_not_called()
        calls['SupportSolverDialog'].assert_not_called()

    def test_fixed_neighbor_target_does_not_block_single_support(self):
        from tests.test_single_support_input import model, result_model
        data = model({}, {}, {})
        self.app.project_data = data
        self.app._project_results = result_model(data)
        data.struts[1]['TargetJackRegions'] = [99]
        calls, register = self.invoke('_open_single_support_solver', support='S0（分區 Z）')
        calls['SingleSupportSolverDialog'].assert_called_once()
        register.assert_called_once()
        calls, register = self.invoke('_open_single_support_solver', support='S1（分區 Z）')
        register.assert_not_called()
        calls['SingleSupportSolverDialog'].assert_not_called()

    def test_single_support_without_results_opens_initial_session_and_preserves_state(self):
        from tests.test_single_support_input import model
        self.app.project_data = model({}, {}, {})
        results = self.app._project_results
        def formal_results():
            return (dict(results.result_items), dict(results.plan_records),
                    dict(results.batches), dict(results.selected_plan_ids),
                    results.last_calculated_time, results.persisted_payload)
        before = copy.deepcopy((self.app.project_data.__dict__, formal_results(),
                                self.app.solver_memory, self.app.support_candidate_cache))
        calls, register = self.invoke('_open_single_support_solver', support='S0（分區 Z）')
        register.assert_called_once()
        calls['SingleSupportSolverDialog'].assert_called_once()
        self.assertTrue(calls['SingleSupportSolverDialog'].call_args.args[1].is_initial)
        self.warning.assert_not_called()
        self.app.show_result.assert_not_called()
        self.assertIs(results, self.app._project_results)
        self.assertEqual(before, (self.app.project_data.__dict__, formal_results(),
                                  self.app.solver_memory, self.app.support_candidate_cache))

    def test_single_support_without_zoning_shows_preparation_reason(self):
        self.app.struts[0]['Zoning'] = ''
        calls, register = self.invoke('_open_single_support_solver', support='S1（分區 未分區）')
        register.assert_not_called()
        calls['SingleSupportSolverDialog'].assert_not_called()
        self.warning.assert_called_once()
        self.assertIn('尚未指定分區', self.warning.call_args.args[1])
        self.assertEqual(self.warning.call_args.kwargs['parent'], self.app.root)
        self.app.show_result.assert_called_once_with(self.warning.call_args.args[1])

    def test_basic_errors_block_all_four_entries_without_snapshot(self):
        self.app.struts[0]['FromWaler'] = 'missing'
        for entry in ('_open_waler_solver', '_open_waler_global_solver',
                      '_open_support_solver', '_open_single_support_solver'):
            with self.subTest(entry=entry):
                calls, register = self.invoke(entry)
                register.assert_not_called()
                self.assertTrue(all(not call.called for call in calls.values()))

    def test_target_selection_cancel_creates_no_snapshot(self):
        for entry in ('_open_waler_solver', '_open_support_solver', '_open_single_support_solver'):
            calls, register = self.invoke(entry, waler=None, zoning=None, support=None)
            register.assert_not_called()
            self.assertTrue(all(not call.called for call in calls.values()))

    def test_modal_mutation_is_rechecked_before_snapshot(self):
        def select_waler():
            self.app.walers[0]['material_spec'] = 'H350x350'
            return 'W1'
        calls, register = self.invoke('_open_waler_solver', selection=('WalerSelectionDialog', select_waler))
        register.assert_not_called()
        calls['WalerSolverDialog'].assert_not_called()
        self.app.walers[0]['material_spec'] = ''

        def select_zone():
            self.app.struts[0]['TargetJackRegions'] = [99]
            return 'Z1'
        calls, register = self.invoke('_open_support_solver', selection=('ZoningSelectionDialog', select_zone))
        register.assert_not_called()
        calls['SupportSolverDialog'].assert_not_called()
        self.app.struts[0]['TargetJackRegions'] = [2]
        calls, register = self.invoke('_open_support_solver')
        calls['SupportSolverDialog'].assert_called_once()
        register.assert_called_once()

    def test_valid_input_change_during_waler_selection_requires_reopen(self):
        def select():
            self.app.walers[0]['EndX'] = 11000
            return 'W1'
        calls, register = self.invoke('_open_waler_solver', selection=('WalerSelectionDialog', select))
        register.assert_not_called()
        calls['WalerSolverDialog'].assert_not_called()
        self.assertIn('變更', self.app.show_result.call_args.args[0])
