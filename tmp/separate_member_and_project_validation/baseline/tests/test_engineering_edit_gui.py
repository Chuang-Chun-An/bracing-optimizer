"""Real Tk acceptance for engineering drafts, confirmation, and projections."""

import copy
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from main import SupportInputApp
from bracing_optimizer.application.elevation_rule_evidence import UNVERIFIED_ELEVATION_LABEL
from bracing_optimizer.application.result_lifecycle import assessment_view
from bracing_optimizer.application.solver_operation_registry import SolverKind
from bracing_optimizer.presentation.dialogs.engineering_impact_dialog import EngineeringImpactDialog
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_result_changes import results


class EngineeringEditGuiTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f'Tk display unavailable: {exc}')
        self.addCleanup(self.root.destroy)
        self.addCleanup(self._cancel_pending_callbacks)
        self.root.geometry('1024x768')
        self.app = SupportInputApp(self.root)
        self.app._ask_member_draft_action = Mock(return_value="apply")
        self.app.project_data = project()
        self.app._project_results = results(self.app.project_data)
        self.app.project_dirty = False
        for table in ('walers', 'struts', 'braces'):
            self.app._refresh_tree(table)
        self.app._refresh_results_tree()
        self.app._update_material_summary()
        self.root.update()

    def _cancel_pending_callbacks(self):
        for identifier in self.root.tk.call('after', 'info'):
            self.root.after_cancel(identifier)

    def test_cancelled_detail_keeps_draft_and_focusout_does_not_prompt_twice(self):
        app = self.app
        app._load_strut_detail(0)
        app.strut_detail_vars['ColumnPositions'].set('4000,7000')
        app._active_engineering_detail = ('struts', 'ColumnPositions')
        before = copy.deepcopy(app._project_results.to_payload([]))
        app.validate_data = Mock()
        with patch('main.messagebox.askyesno', return_value=False) as confirm:
            app._open_support_solver()
            self.root.update()
            app.strut_detail_widgets['ColumnPositions'].event_generate('<FocusOut>')
            self.root.update()
        self.assertEqual(confirm.call_count, 1)
        app.validate_data.assert_not_called()
        self.assertEqual(app.struts[0]['ColumnPositions'], '3000,7000')
        self.assertEqual(app.strut_detail_vars['ColumnPositions'].get(), '4000,7000')
        self.assertEqual(before, app._project_results.to_payload([]))
        self.assertFalse(app.project_dirty)

    def test_partial_hidden_manual_and_running_runtime_commit_refreshes_ui(self):
        from bracing_optimizer.application.result_lifecycle import set_origins
        app = self.app
        set_origins(app.result_items['Z1'], ['S1'], 'manual', scope='Z1')
        registry = app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SUPPORT)
        execution = registry.start_execution(handle)
        with patch('main.messagebox.askyesno', return_value=True) as confirm:
            changed, _, error = app._commit_project_field_edit('struts', 0, 'ColumnPositions', '4000,7000')
        self.root.update()
        self.assertTrue(changed, error)
        self.assertIn('人工修改', confirm.call_args.args[1])
        self.assertIn('隱藏', confirm.call_args.args[1])
        self.assertEqual([p.support_id for p in app.result_items['Z1']['result'].plans], ['S2', 'S3'])
        self.assertTrue(execution.cancellation_token.is_cancelled)
        self.assertFalse(app.projection_stale)
        self.assertTrue(app.project_dirty)
        state = assessment_view(app.result_items['Z1'])
        self.assertEqual(state.missing_ids, ('S1',))
        self.assertFalse(state.engineering_applicable)
        self.assertFalse(state.optimization_applicable)
        tree_info = app._get_result_tree_info('Z1', app.result_items['Z1'])
        description = app.results_tree.item(tree_info['group_iid'], 'values')[-1]
        self.assertIn(UNVERIFIED_ELEVATION_LABEL, description)
        self.assertIn('缺少 S1 成果', description)
        self.assertIn('不再適用', description)
        self.assertIn('最佳化判定已失效', description)

    def test_standalone_validation_cancel_keeps_real_detail_and_results(self):
        app = self.app
        app._load_strut_detail(0)
        app.solver_memory = {'kept': ['waler']}
        app.support_candidate_cache = {'kept': ['support']}
        memory, cache = app.solver_memory, app.support_candidate_cache
        before_caches = copy.deepcopy((memory, cache))
        tree_info = app._get_result_tree_info('Z1', app.result_items['Z1'])
        before_tree_values = app.results_tree.item(tree_info['group_iid'], 'values')
        before_assessment = assessment_view(app.result_items['Z1'])
        self.assertTrue(before_assessment.engineering_applicable)
        self.assertTrue(before_assessment.optimization_applicable)
        self.assertIn(UNVERIFIED_ELEVATION_LABEL, before_tree_values[-1])
        app.strut_detail_vars['ColumnPositions'].set('4000,7000')
        app._active_engineering_detail = ('struts', 'ColumnPositions')
        before = copy.deepcopy(app._project_results.to_payload([]))
        with patch('main.messagebox.askyesno', return_value=False) as confirm, \
                patch('main.ProjectDataValidator') as validator, \
                patch('main.messagebox.showinfo') as info:
            self.assertFalse(app.validate_data())
            self.root.update()
        self.assertEqual(confirm.call_count, 1)
        validator.assert_not_called()
        info.assert_not_called()
        self.assertEqual(app.struts[0]['ColumnPositions'], '3000,7000')
        self.assertEqual(app.strut_detail_vars['ColumnPositions'].get(), '4000,7000')
        self.assertEqual(before, app._project_results.to_payload([]))
        self.assertFalse(app.project_dirty)
        self.assertIs(app.solver_memory, memory)
        self.assertIs(app.support_candidate_cache, cache)
        self.assertEqual((app.solver_memory, app.support_candidate_cache), before_caches)
        self.assertEqual(assessment_view(app.result_items['Z1']), before_assessment)
        after_tree_values = app.results_tree.item(tree_info['group_iid'], 'values')
        self.assertEqual(after_tree_values, before_tree_values)
        # Cancelled edits cannot invalidate an unchanged legacy result or upgrade
        # its missing elevation evidence; both statuses remain independent.
        self.assertIn(UNVERIFIED_ELEVATION_LABEL, after_tree_values[-1])
        self.assertNotIn('不再適用', after_tree_values[-1])

    def test_shared_member_input_clears_both_lanes_and_keeps_other_layout(self):
        app = self.app
        for row in app.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        app._project_results = results(app.project_data)
        with patch('main.messagebox.askyesno', return_value=True) as confirm:
            changed, _, error = app._commit_project_field_edit('struts', 0, 'ColumnPositions', '4000,7000')
        self.root.update()
        self.assertTrue(changed, error)
        self.assertEqual([p.support_id for p in app.result_items['Z1']['result'].plans], ['S3'])
        self.assertIn('S1', confirm.call_args.args[1])
        self.assertIn('S2', confirm.call_args.args[1])
        self.assertFalse(app.projection_stale)

    def test_no_effect_cell_edits_and_pure_rename_never_confirm_or_clear_cache(self):
        app = self.app
        app.solver_memory = {'kept': object()}
        memory = app.solver_memory
        with patch('main.messagebox.askyesno') as confirm:
            for table, field, value in (('walers', 'Remark', 'note'), ('walers', 'WalerID', 'W1A'), ('struts', 'StrutID', 'S1A')):
                if table == "struts":
                    app._load_strut_detail(0)
                else:
                    app._load_geometry_detail(table, 0)
                tree = app.treeviews[table]
                entry = tk.Entry(tree)
                entry.insert(0, value)
                app.editing_entry = entry
                app.editing_context = (tree, f'{table}_0', field, entry)
                self.assertTrue(app._complete_active_edit_before_save())
                self.root.update()
        confirm.assert_not_called()
        self.assertIs(memory, app.solver_memory)
        self.assertIn('W1A-方案1', app.result_items)
        self.assertEqual(app.struts[0]['FromWaler'], 'W1A')
        self.assertEqual(app.result_items['Z1']['result'].plans[0].support_id, 'S1A')

    def test_large_confirmation_has_scrollable_full_summary_and_cancel(self):
        dialog = EngineeringImpactDialog(self.root, '\n'.join(f'plan {i}' for i in range(300)))
        text = next(widget for widget in dialog.window.winfo_children() if isinstance(widget, tk.Frame))
        self.assertIn('plan 299', text.winfo_children()[1].get('1.0', 'end'))
        self.root.after(20, dialog.window.destroy)
        self.assertFalse(dialog.open())


if __name__ == '__main__':
    unittest.main()
