"""Real Tk acceptance of member errors, cancellation and scoped report text."""
import copy
import unittest
from unittest.mock import Mock, patch

from tests import test_engineering_member_draft_gui as draft_gui


class ValidationLevelsGuiTests(unittest.TestCase):
    def setUp(self):
        self.fixture = draft_gui.EngineeringMemberDraftGuiTests()
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        self.addCleanup(self.fixture.tearDown)
        self.app, self.root = self.fixture.app, self.fixture.root

    def test_complete_draft_rejects_overrun_and_accepts_joint_geometry_correction(self):
        a = self.app
        original = copy.deepcopy(a.struts[0])
        a.strut_detail_vars['EndY'].set('8000')
        a.strut_detail_vars['ColumnPositions'].set('9000')
        self.root.update()
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a.struts[0], original)
        self.assertIn('9000', a.strut_detail_status_var.get())
        a.strut_detail_vars['ColumnPositions'].set('7000')
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(a.struts[0]['EndY'], 8000)
        self.assertEqual(a.struts[0]['ColumnPositions'], '7000')

    def test_old_invalid_form_can_cancel_switch_and_finish_save_without_guard_loop(self):
        a = self.app
        a.struts[0]['ColumnPositions'] = '12000'
        a._member_draft = a._new_member_draft('struts', 0)
        self.fixture.select('struts', 0)
        self.assertFalse(a._member_draft_modified())
        self.assertTrue(a._complete_active_edit_before_save())
        a.strut_detail_vars['Zoning'].set('changed')
        self.assertFalse(a._apply_engineering_draft())
        self.assertTrue(a._member_draft_modified())
        a._cancel_engineering_draft()
        self.root.update()
        self.assertFalse(a._member_draft_modified())
        self.assertTrue(a._complete_active_edit_before_save())
        self.fixture.select('struts', 1)
        self.assertEqual(a._member_draft.identifier, 'S2')
        self.fixture.action.assert_not_called()
        with patch('main.messagebox.showerror') as error:
            self.assertFalse(a.validate_data())
        self.assertIn('12000', error.call_args.args[1])

    def test_report_marks_affected_operation_and_only_blocks_support(self):
        a = self.app
        a.struts[0]['TargetJackRegions'] = [99]
        a._member_draft = a._new_member_draft('struts', 0)
        self.fixture.select('struts', 0)
        before = copy.deepcopy(a.project_data.__dict__)
        with patch('main.messagebox.showwarning') as warning:
            self.assertTrue(a.validate_data())
        text = warning.call_args.args[1]
        self.assertIn('S1', text)
        self.assertIn('99', text)
        self.assertIn('影響 支撐自動計算', text)
        self.assertIn('不代表全部計算可執行', text)
        a._has_modified_waler_results = Mock(return_value=False)
        with patch('main.WalerSelectionDialog') as selection, patch('main.WalerSolverDialog') as dialog:
            selection.return_value.open.return_value = 'W1'
            a._open_waler_solver()
            dialog.assert_called_once()
        with patch('main.ZoningSelectionDialog') as selection, patch('main.SupportSolverDialog') as dialog:
            selection.return_value.open.return_value = 'Z1'
            a._open_support_solver()
            dialog.assert_not_called()
        self.assertEqual(a.project_data.__dict__, before)
        self.assertFalse(a._ensure_solver_operation_registry().has_current_snapshots())
