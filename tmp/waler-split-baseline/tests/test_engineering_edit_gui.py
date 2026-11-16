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

    def test_cancelled_detail_keeps_draft_without_result_clear_confirmation(self):
        app = self.app
        app._load_strut_detail(0)
        app.strut_detail_vars['ColumnPositions'].set('4000,7000')
        app._active_engineering_detail = ('struts', 'ColumnPositions')
        app._ask_member_draft_action.return_value = 'cancel'
        before = copy.deepcopy(app._project_results.to_payload([]))
        app.validate_data = Mock()
        with patch('main.messagebox.askyesno') as confirm:
            app._open_support_solver()
            self.root.update()
        confirm.assert_not_called()
        app.validate_data.assert_not_called()
        self.assertEqual(app.struts[0]['ColumnPositions'], '3000,7000')
        self.assertEqual(app.strut_detail_vars['ColumnPositions'].get(), '4000,7000')
        self.assertEqual(before, app._project_results.to_payload([]))
        self.assertFalse(app.project_dirty)

    def test_hidden_manual_history_survives_and_pending_banner_refreshes(self):
        from bracing_optimizer.application.result_lifecycle import set_origins
        app = self.app
        app._project_results = results(app.project_data)
        set_origins(app.result_items['Z1'], ['S1'], 'manual', scope='Z1')
        app._refresh_results_tree()
        before, selected = app._project_results.plan_records, app._project_results.selected_plan_ids
        registry = app._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SUPPORT)
        execution = registry.start_execution(handle)
        with patch('main.messagebox.askyesno') as confirm:
            changed, _, error = app._commit_project_field_edit('struts', 0, 'ColumnPositions', '4000,7000')
        self.root.update()
        self.assertTrue(changed, error)
        confirm.assert_not_called()
        self.assertEqual(app._project_results.plan_records, before)
        self.assertEqual(app._project_results.selected_plan_ids, selected)
        self.assertTrue(execution.cancellation_token.is_cancelled)
        self.assertFalse(app.projection_stale)
        self.assertTrue(app.project_dirty)
        self.assertIn('待驗證', app.result_validation_var.get())
        self.assertEqual(app.history_panel.members.item('member:support:S1', 'values')[-1], '未完成')
        self.assertEqual(app.history_panel.members.item('member:support:S2', 'values')[-1], '待驗證')
        self.assertIn('待驗證', app.material_assessment_var.get())

    def test_standalone_validation_cancel_keeps_real_detail_and_history(self):
        app = self.app
        app._load_strut_detail(0)
        app.solver_memory = {'kept': ['waler']}
        app.support_candidate_cache = {'kept': ['support']}
        memory, cache = app.solver_memory, app.support_candidate_cache
        app.strut_detail_vars['ColumnPositions'].set('4000,7000')
        app._active_engineering_detail = ('struts', 'ColumnPositions')
        app._ask_member_draft_action.return_value = 'cancel'
        before = copy.deepcopy(app._project_results.to_payload([]))
        with patch('main.messagebox.askyesno') as confirm, patch('main.ProjectDataValidator') as validator, patch('main.messagebox.showinfo') as info:
            self.assertFalse(app.validate_data())
            self.root.update()
        confirm.assert_not_called()
        validator.assert_not_called()
        info.assert_not_called()
        self.assertEqual(app.struts[0]['ColumnPositions'], '3000,7000')
        self.assertEqual(before, app._project_results.to_payload([]))
        self.assertIs(app.solver_memory, memory)
        self.assertIs(app.support_candidate_cache, cache)
        self.assertFalse(app.project_dirty)

    def test_shared_member_input_keeps_both_lanes_and_other_history(self):
        app = self.app
        for row in app.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        app._project_results = results(app.project_data)
        app._refresh_results_tree()
        before, selected = app._project_results.plan_records, app._project_results.selected_plan_ids
        with patch('main.messagebox.askyesno') as confirm:
            changed, _, error = app._commit_project_field_edit('struts', 0, 'ColumnPositions', '4000,7000')
        self.root.update()
        self.assertTrue(changed, error)
        confirm.assert_not_called()
        self.assertEqual(app._project_results.plan_records, before)
        self.assertEqual(app._project_results.selected_plan_ids, selected)
        self.assertFalse(app.projection_stale)
        self.assertIn('待驗證', app.result_validation_var.get())

    def test_no_effect_cell_edits_and_pure_rename_never_confirm_or_clear_cache(self):
        app = self.app
        app.solver_memory = {'kept': object()}
        memory = app.solver_memory
        ids = set(app._project_results.plan_records)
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
        self.assertEqual(set(app._project_results.plan_records), ids)
        self.assertEqual(app.struts[0]['FromWaler'], 'W1A')
        refs = {record.member for record in app._project_results.plan_records.values()}
        self.assertIn(('waler', 'W1A'), refs)
        self.assertIn(('support', 'S1A'), refs)
        self.assertNotIn(('support', 'S1'), refs)

    def test_large_confirmation_has_scrollable_full_summary_and_cancel(self):
        dialog = EngineeringImpactDialog(self.root, '\n'.join(f'plan {i}' for i in range(300)))
        text = next(widget for widget in dialog.window.winfo_children() if isinstance(widget, tk.Frame))
        self.assertIn('plan 299', text.winfo_children()[1].get('1.0', 'end'))
        self.root.after(20, dialog.window.destroy)
        self.assertFalse(dialog.open())


if __name__ == '__main__':
    unittest.main()
