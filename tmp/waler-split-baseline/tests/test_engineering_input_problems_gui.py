"""Real Tk integration of locations, themed markers and report freshness."""
import copy
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from tests import test_engineering_member_draft_gui as draft_gui
from bracing_optimizer.application.project_checks import ProjectCheckReport
from bracing_optimizer.application.project_validation import ValidationIssue, ProjectValidationReport
from bracing_optimizer.application.project_solver_readiness import ScopedReadinessIssue, CalculationOperation as Op
from bracing_optimizer.application.input_issue_locations import InputIssueLocation


class EngineeringInputProblemsGuiTests(unittest.TestCase):
    def setUp(self):
        self.fixture = draft_gui.EngineeringMemberDraftGuiTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        self.a, self.root = self.fixture.app, self.fixture.root

    def text(self, table='struts'):
        return self.a._engineering_problem_views[table][1].get('1.0', 'end')

    def marked(self, field):
        widget = self.a.strut_detail_widgets[field]
        return self.a._input_problem_severities.get(widget)

    def test_draft_multiple_locations_read_only_and_partial_clear(self):
        a = self.a
        a.strut_detail_vars['StartX'].set('abc')
        a.required_joint_vars[1][0].set('bad')
        before = self.fixture.snapshot()
        self.assertFalse(a._apply_engineering_draft())
        self.root.update()
        self.assertEqual(self.marked('StartX'), 'error')
        self.assertEqual(a._input_problem_severities.get(a.required_joint_widgets[1][0]), 'error')
        self.assertNotIn(a.required_joint_widgets[0][0], a._input_problem_severities)
        self.assertIn('草稿問題', self.text())
        self.assertEqual(self.fixture.snapshot(), before)
        a.strut_detail_vars['StartX'].set('1000')
        a.strut_detail_widgets['StartX'].event_generate('<FocusOut>')
        self.root.update()
        self.assertIsNone(self.marked('StartX'))
        self.assertIn(a.required_joint_widgets[1][0], a._input_problem_severities)
        self.assertEqual(self.fixture.snapshot(), before)

    def test_cancel_clears_markers_restores_style_without_mutation(self):
        a = self.a
        widget = a.strut_detail_widgets['StartX']
        style = widget.cget('style')
        before = self.fixture.snapshot()
        a.strut_detail_vars['StartX'].set('bad')
        self.assertFalse(a._apply_engineering_draft())
        self.root.update()
        self.assertTrue(a._input_problem_markers)
        self.assertTrue(all(marker.strip.winfo_ismapped() for marker in a._input_problem_markers))
        a._cancel_engineering_draft()
        self.root.update()
        self.assertFalse(a._input_problem_markers)
        self.assertEqual(widget.cget('style'), style)
        self.assertEqual(self.fixture.snapshot(), before)

    def test_formal_other_row_and_external_fix_do_not_leave_stale_red(self):
        a = self.a
        a.struts[1]['StartX'] = 'bad'
        with patch('main.messagebox.showerror'):
            self.assertFalse(a.validate_data())
        self.assertIsNone(self.marked('StartX'))
        self.assertIn('engineering_error', a.treeviews['struts'].item('struts_1', 'tags'))
        self.fixture.select('struts', 1)
        self.assertEqual(self.marked('StartX'), 'error')
        self.assertIn('已套用資料問題', self.text())
        a.struts[1]['StartX'] = 2000
        self.fixture.select('struts', 1)
        a._render_engineering_problems()
        self.assertIsNone(self.marked('StartX'))
        self.assertNotIn('engineering_error', a.treeviews['struts'].item('struts_1', 'tags'))

    def test_error_priority_keeps_all_reasons_and_unrelated_row_tags(self):
        a = self.a
        tree = a.treeviews['struts']
        tree.item('struts_0', tags=('custom',))
        issue = ValidationIssue('error', 'struts', 1, 'first', 'FromWaler')
        warning = ValidationIssue('warning', 'struts', 1, 'second', 'FromWaler')
        before = self.fixture.snapshot()
        a._publish_project_problems(ProjectCheckReport(ProjectValidationReport((issue,), (warning,)), (), (), ()))
        widget = a.strut_detail_widgets['FromWaler']
        self.assertEqual(a._input_problem_severities[widget], 'error')
        self.assertEqual(str(widget.cget('state')), 'readonly')
        self.assertIn('first', self.text())
        self.assertIn('second', self.text())
        a._clear_error_tags()
        self.assertEqual(tree.item('struts_0', 'tags'), ('custom',))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_readiness_keeps_operation_scope_and_local_target_marker(self):
        a = self.a
        a.struts[0]['TargetJackRegions'] = [99]
        self.fixture.select('struts', 0)
        before = self.fixture.snapshot()
        checked = a._current_project_check()
        self.assertTrue(checked.can_execute(Op.SINGLE_WALER, 'W1'))
        self.assertFalse(checked.can_execute(Op.SUPPORT_ZONE, 'Z1'))
        self.assertNotIn('Zoning', [name for name in a.strut_detail_widgets if self.marked(name)])
        self.assertEqual(a._input_problem_severities[a.strut_jack_settings_button], 'readiness')
        self.assertEqual(a._input_problem_severities[a.strut_jack_summary_label], 'readiness')
        self.assertIn('影響 支撐自動計算', self.text())
        self.assertEqual(self.fixture.snapshot(), before)

    def test_formal_relation_is_pending_when_draft_changes_without_global_check(self):
        a = self.a
        issue = ValidationIssue('error', 'struts', 1, 'relation', 'FromWaler',
                                (InputIssueLocation('FromWaler', 'struts', 1),))
        a._publish_project_problems(ProjectCheckReport(ProjectValidationReport((issue,)), (), (), ()))
        a.strut_detail_vars['FromWaler'].set('W3')
        with patch('bracing_optimizer.presentation.input_problems.check_project', side_effect=AssertionError('global draft check')):
            a.strut_detail_widgets['FromWaler'].event_generate('<<ComboboxSelected>>')
            self.root.update()
        self.assertIsNone(self.marked('FromWaler'))
        self.assertIn('尚待正式檢查', self.text())
        self.assertEqual(a.struts[0]['FromWaler'], 'W1')
        a._cancel_engineering_draft()
        self.assertEqual(self.marked('FromWaler'), 'error')

    def test_unknown_location_uses_text_without_marking_unrelated_fields(self):
        a = self.a
        issue = ValidationIssue('error', 'struts', 1, 'unknown')
        a._publish_project_problems(ProjectCheckReport(ProjectValidationReport((issue,)), (), (), ()))
        self.assertIn('unknown', self.text())
        self.assertFalse(a._input_problem_markers)

    def test_late_idle_cannot_paint_old_draft_onto_new_row(self):
        a = self.a
        a.strut_detail_vars['StartX'].set('bad')
        a._apply_engineering_draft()
        a._queue_engineering_problem_refresh()
        a._cancel_engineering_draft()
        self.fixture.select('struts', 1)
        self.root.update()
        self.assertFalse(a._input_problem_markers)
        self.assertNotIn('草稿問題', self.text())

    def test_old_invalid_data_is_not_pending_and_noop_does_not_clear_formal_issue(self):
        a = self.a
        a.struts[0]['ColumnPositions'] = '12000'
        self.fixture.select('struts', 0)
        a._current_project_check()
        before = self.fixture.snapshot()
        self.assertFalse(a._member_draft_modified())
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(self.marked('ColumnPositions'), 'error')
        self.assertNotIn('未套用', a.treeviews['struts'].set('struts_0', 'No'))
        self.assertEqual(self.fixture.snapshot(), before)

    def test_direction_slot_and_jack_child_show_inherited_problem_then_local_error(self):
        a = self.a
        a.struts[0]['RequiredJoints'][2] = {'position': 2000, 'jack_side': 'inside'}
        self.fixture.select('struts', 0)
        a._current_project_check()
        self.assertIn(a.required_joint_widgets[2][0], a._input_problem_severities)
        self.assertNotIn(a.required_joint_widgets[0][0], a._input_problem_severities)
        before = self.fixture.snapshot()
        dialog = self.fixture.open_jack()
        entries = [w for w in self.fixture.descendants(dialog) if isinstance(w, ttk.Entry)]
        first = entries[0]
        self.assertIn('EngineeringInput.error', first.cget('style'))
        first.delete(0, 'end')
        first.insert(0, 'bad')
        self.fixture.button(dialog, '完成設定').invoke()
        self.root.update()
        self.assertIn('EngineeringInput.error', first.cget('style'))
        first.delete(0, 'end')
        first.insert(0, '1')
        first.event_generate('<FocusOut>')
        self.root.update()
        self.assertNotIn('EngineeringInput.error', first.cget('style'))
        self.fixture.button(dialog, '取消').invoke()
        self.assertEqual(self.fixture.snapshot(), before)

    def test_zero_length_marks_four_coordinates(self):
        a = self.a
        a.strut_detail_vars['EndY'].set('0')
        self.assertFalse(a._apply_engineering_draft())
        for name in ('StartX', 'StartY', 'EndX', 'EndY'):
            self.assertEqual(self.marked(name), 'error')
        self.assertIn('長度必須大於 0', self.text())

    def test_waler_and_brace_details_share_marker_contract(self):
        a = self.a
        a.project_data.replace_table('braces', [dict(BraceID='B1', StartX=1000, StartY=0,
                                                     EndX=2000, EndY=10000, FromWaler='W1', ToWaler='W2')])
        a.project_data.member_elevations['braces']['B1'] = 0
        a._refresh_tree('braces')
        for table in ('walers', 'braces'):
            self.fixture.select(table, 0)
            a.geometry_detail_vars[table]['EndX'].set('bad')
            self.assertFalse(a._apply_engineering_draft())
            self.assertIn(a.geometry_detail_widgets[table]['EndX'], a._input_problem_severities)
            self.assertIn('草稿問題', self.text(table))
            a._cancel_engineering_draft()

    def test_reused_row_does_not_inherit_deleted_members_markers(self):
        a = self.a
        a.struts[0]['ColumnPositions'] = '12000'
        self.fixture.select('struts', 0)
        a._current_project_check()
        self.assertEqual(self.marked('ColumnPositions'), 'error')
        a.struts.pop(0)
        a.project_data.member_elevations['struts'].pop('S1')
        a._refresh_tree('struts')
        self.root.update()
        self.assertEqual(a._member_draft.identifier, 'S2')
        self.assertIsNone(self.marked('ColumnPositions'))
        self.assertNotIn('engineering_error', a.treeviews['struts'].item('struts_0', 'tags'))

    def test_fixing_draft_does_not_clear_other_members_formal_problem(self):
        a = self.a
        a.struts[2]['ColumnPositions'] = '12000'
        a._current_project_check()
        a.strut_detail_vars['StartX'].set('bad')
        a._apply_engineering_draft()
        a.strut_detail_vars['StartX'].set('1000')
        a.strut_detail_widgets['StartX'].event_generate('<FocusOut>')
        self.root.update()
        self.assertIn('engineering_error', a.treeviews['struts'].item('struts_2', 'tags'))
        self.assertIsNone(self.marked('StartX'))

    def test_hiding_second_target_clears_its_local_error(self):
        a = self.a
        dialog = self.fixture.open_jack()
        quantity = [w for w in self.fixture.descendants(dialog) if isinstance(w, ttk.Radiobutton)]
        quantity[1].invoke()
        self.fixture.button(dialog, '完成設定').invoke()
        entries = [w for w in self.fixture.descendants(dialog) if isinstance(w, ttk.Entry)]
        self.assertIn('EngineeringInput.error', entries[1].cget('style'))
        quantity[0].invoke()
        self.root.update()
        self.assertNotIn('EngineeringInput.error', entries[1].cget('style'))
        self.assertFalse(entries[1].winfo_ismapped())
        self.fixture.button(dialog, '取消').invoke()

    def test_external_change_with_open_child_withdraws_stale_markers(self):
        a = self.a
        a.struts[0]['TargetJackRegions'] = [99]
        self.fixture.select('struts', 0)
        a._current_project_check()
        dialog = self.fixture.open_jack()
        entry = next(w for w in self.fixture.descendants(dialog) if isinstance(w, ttk.Entry))
        self.assertIn('EngineeringInput.readiness', entry.cget('style'))
        a.struts[0]['ColumnPositions'] = '4000,7000'
        before = self.fixture.snapshot()
        a._render_engineering_problems()
        self.root.update()
        self.assertNotIn('EngineeringInput.', entry.cget('style'))
        self.assertIn('資料已變更', '\n'.join(w.getvar(w.cget('textvariable'))
            for w in self.fixture.descendants(dialog) if isinstance(w, ttk.Label) and w.cget('textvariable')))
        self.fixture.button(dialog, '取消').invoke()
        self.assertEqual(self.fixture.snapshot(), before)

    def test_successful_child_completion_is_not_reported_as_stale(self):
        a = self.a
        dialog = self.fixture.open_jack()
        entry = next(w for w in self.fixture.descendants(dialog) if isinstance(w, ttk.Entry))
        label = next(w for w in self.fixture.descendants(dialog)
                     if isinstance(w, ttk.Label) and w.cget('textvariable'))
        variable_name = str(label.cget('textvariable'))
        variable = tk.StringVar(self.root, name=variable_name)
        seen = []
        variable.trace_add('write', lambda *_: seen.append(variable.get()))
        entry.delete(0, 'end')
        entry.insert(0, '1')
        self.fixture.button(dialog, '完成設定').invoke()
        self.root.update()
        self.assertFalse(dialog.winfo_exists())
        self.assertFalse(any('資料已變更' in text for text in seen))
        self.assertEqual(a._member_draft.values['TargetJackRegions'], [1])
        self.assertEqual(a.struts[0]['TargetJackRegions'], [2])


if __name__ == '__main__':
    unittest.main()
