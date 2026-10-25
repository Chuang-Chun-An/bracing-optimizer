from tests.elevation_fixtures import same_plane_project
"""Main validation observes committed drafts and preserves explicit settings."""

import unittest
import copy
from contextlib import ExitStack
from unittest.mock import Mock, patch

from main import SupportInputApp
from bracing_optimizer.application.project_data import ProjectDataModel
from tests.test_project_validation_rules import direction_project
from tests import test_main_project_editing as main_editing_fixture


class MainProjectValidationTests(unittest.TestCase):
    def setUp(self):
        self.app = SupportInputApp.__new__(SupportInputApp)
        self.app.project_data = same_plane_project(walers=[dict(
            WalerID="W1", StartX=0, StartY=0, EndX=10000, EndY=0,
        )])
        self.app._clear_error_tags = Mock()
        self.app._tag_error_row = Mock()
        self.app._field_label = lambda table, field: field
        self.app._table_label = lambda table: table
        for name in ("showerror", "showwarning", "showinfo"):
            patcher = patch(f"main.messagebox.{name}")
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)

    def test_validation_observes_newly_committed_normal_detail(self):
        app = main_editing_fixture.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data = self.app.project_data
        app._clear_error_tags = Mock()
        app._tag_error_row = Mock()
        app._member_draft = app._new_member_draft("walers", 0)
        app._member_draft.values["EndX"] = "12000"
        from bracing_optimizer.application.project_validation import ProjectDataValidator
        observed = []

        def validate(**kwargs):
            validator = ProjectDataValidator(**kwargs)
            original = validator.validate
            def inspect(data):
                observed.append(data.walers[0]["EndX"])
                return original(data)
            validator.validate = inspect
            return validator

        with patch("main.ProjectDataValidator", side_effect=validate):
            self.assertTrue(app.validate_data())
        self.assertEqual(observed, [12000])
        self.assertFalse(app._member_draft_modified())

    def test_cancelled_detail_stops_before_validation_and_preserves_draft(self):
        self.app._member_draft = self.app._new_member_draft("walers", 0)
        self.app._member_draft.values["EndX"] = "12000"
        self.app._ask_member_draft_action = Mock(return_value="stay")
        with patch("main.ProjectDataValidator") as validator:
            self.assertFalse(self.app.validate_data())
        validator.assert_not_called()
        self.app._clear_error_tags.assert_not_called()
        self.assertEqual(self.app._member_draft.values["EndX"], "12000")
        self.assertEqual(self.app.walers[0]["EndX"], 10000)
        self.showinfo.assert_not_called()

    def test_invalid_elevation_draft_stops_validation(self):
        self.app._member_draft = self.app._new_member_draft("walers", 0)
        self.app._member_draft.elevation_text = "invalid"
        self.app._ask_member_draft_action = Mock(return_value="apply")
        with patch("main.ProjectDataValidator") as validator:
            self.assertFalse(self.app.validate_data())
        validator.assert_not_called()
        self.assertEqual(self.app._member_draft.elevation_text, "invalid")

    def test_validation_does_not_apply_jack_or_required_joint_settings(self):
        self.app._commit_strut_jack_settings = Mock()
        self.app._commit_required_joint_settings = Mock()
        self.assertTrue(self.app.validate_data())
        self.app._commit_strut_jack_settings.assert_not_called()
        self.app._commit_required_joint_settings.assert_not_called()

    def test_basic_errors_skip_preparation_report(self):
        self.app.project_data.walers[0]["EndX"] = "invalid"
        with patch("main.ProjectSolverReadiness") as readiness:
            self.assertFalse(self.app.validate_data())
        readiness.assert_not_called()
        self.showerror.assert_called_once()

    def test_preparation_warning_does_not_fail_basic_validation(self):
        self.app.project_data = same_plane_project(struts=[dict(
            StrutID="S1", StartX=0, StartY=0, EndX=10000, EndY=0,
        )])
        self.assertTrue(self.app.validate_data())
        self.showwarning.assert_called_once()
        self.assertIn("【求解準備】", self.showwarning.call_args.args[1])
        self.assertIn("基本資料皆通過", self.showwarning.call_args.args[1])
        self.assertIn("尚未指定分區", self.showwarning.call_args.args[1])
        self.showerror.assert_not_called()

    def test_empty_project_is_not_presented_as_ready_to_solve(self):
        self.app.project_data = same_plane_project()
        self.assertTrue(self.app.validate_data())
        self.showinfo.assert_not_called()
        self.assertIn("尚無", self.showwarning.call_args.args[1])
        self.assertNotIn("第 0 列", self.showwarning.call_args.args[1])

    def test_direction_error_tags_row_once_preserves_state_and_can_be_fixed(self):
        self.app.project_data = direction_project((2, 2), ((2000, "inside"),))
        self.app.support_candidate_cache = {"warm": ["preserve"]}
        self.app._commit_strut_jack_settings = Mock()
        self.app._commit_required_joint_settings = Mock()
        before = copy.deepcopy(self.app.project_data.__dict__)
        for _ in range(2):
            self.assertFalse(self.app.validate_data())
        self.assertEqual(self.app._tag_error_row.call_args.args, ("struts", 0))
        self.assertEqual(self.app._tag_error_row.call_count, 2)
        self.assertIn("目標第 2、2 區皆位於斷點後方", self.showerror.call_args.args[1])
        self.assertEqual(self.app.project_data.__dict__, before)
        self.assertEqual(self.app.support_candidate_cache, {"warm": ["preserve"]})
        self.showinfo.assert_not_called()
        self.showwarning.assert_not_called()
        self.app._commit_strut_jack_settings.assert_not_called()
        self.app._commit_required_joint_settings.assert_not_called()
        self.app.project_data.struts[0]["RequiredJoints"][0]["jack_side"] = "outside"
        self.assertTrue(self.app.validate_data())

    def test_four_solver_entries_reject_same_unrelated_setting_before_snapshot(self):
        bad = direction_project().struts[0]
        other = dict(direction_project(joints=()).struts[0],
                     StrutID="S6", StartY=1000, EndY=1000, Zoning="Other")
        self.app.project_data = same_plane_project(struts=[bad, other])
        self.app.root = Mock()
        self.app.show_result = Mock()
        self.app._ensure_mutation_allowed = Mock()
        self.app._ensure_waler_solver_guard = Mock(return_value=Mock(is_busy=False))
        self.app._ensure_project_results = Mock(return_value=Mock())
        self.app._ensure_solver_operation_registry = Mock()
        before = copy.deepcopy(self.app.project_data.__dict__)
        with ExitStack() as stack:
            dialogs = [stack.enter_context(patch("main." + name)) for name in (
                "WalerSolverDialog", "WalerGlobalSolverDialog", "SupportSolverDialog", "SingleSupportSolverDialog")]
            selection = stack.enter_context(patch("main.SingleSupportSelectionDialog"))
            selection.return_value.open.return_value = "S6（分區 Other）"
            for entry in (self.app._open_waler_solver, self.app._open_waler_global_solver,
                          self.app._open_support_solver, self.app._open_single_support_solver):
                entry()
            for dialog in dialogs:
                dialog.assert_not_called()
        self.app._ensure_solver_operation_registry.assert_not_called()
        self.assertEqual(self.showerror.call_count, 3)
        self.assertIn("S5", self.showerror.call_args.args[1])
        self.assertIn("S5", self.app.show_result.call_args.args[0])
        self.assertIn("5000 mm", self.app.show_result.call_args.args[0])
        self.assertEqual(self.app.project_data.__dict__, before)

    def test_public_builders_enforce_full_project_rule_for_other_selected_member(self):
        from bracing_optimizer.application.solver_input_builder import (
            SupportInputBuilder, WalerInputBuilder, SolverInputBuildError)
        from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
        from bracing_optimizer.application.project_results import ProjectResultModel
        bad = direction_project().struts[0]
        other = dict(direction_project(joints=()).struts[0],
                     StrutID="S6", StartY=1000, EndY=1000, Zoning="Other")
        data = same_plane_project(struts=[bad, other])
        calls = (
            lambda: WalerInputBuilder().build_all(data),
            lambda: SupportInputBuilder().build_all(data),
            lambda: SupportInputBuilder().build_one(data, "S6"),
            lambda: SupportInputBuilder().build_zone(data, "Other"),
            lambda: SingleSupportInputBuilder().build(data, ProjectResultModel(), "S6"),
        )
        for call in calls:
            with self.assertRaisesRegex(SolverInputBuildError, "S5.*5000 mm"):
                call()


if __name__ == "__main__":
    unittest.main()
