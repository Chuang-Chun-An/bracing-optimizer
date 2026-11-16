"""Explicit validation must resolve edits before snapshotting current inputs."""

import copy
import unittest
from unittest.mock import Mock, patch

from main import SupportInputApp
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_validation import ValidateProjectResults
from tests.elevation_fixtures import same_plane_project
from tests import test_main_project_editing as editing_fixtures


class ResultValidationEntryTests(unittest.TestCase):
    def make_app(self):
        app = editing_fixtures.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data = same_plane_project(walers=[{
            "WalerID": "W1", "StartX": 0, "StartY": 0,
            "EndX": 12000, "EndY": 0, "material_spec": "H400",
        }], inventory=[{
            "Usage": "圍令", "Spec": "H400", "Length": 6000, "Qty": 10,
        }])
        app._project_results = ProjectResultModel()
        app._project_results.adopt_batch([{
            "member_kind": "waler", "member_id": "W1",
            "pieces": [("steel", 6000), ("steel", 6000)],
        }], source="single-waler", event_id="original")
        ValidateProjectResults().run(app.project_data, app._project_results)
        app._member_draft = app._new_member_draft("walers", 0)
        app._member_draft.values["EndX"] = "13000"
        app._schedule_result_validation = Mock(side_effect=lambda:
            ValidateProjectResults().run(app.project_data, app._project_results))
        return app

    def test_applied_x_edit_is_used_and_old_layout_fails_without_replacement(self):
        app = self.make_app()
        before = (app._project_results.plan_records, app._project_results.batches,
                  app._project_results.selected_plan_ids, app._project_results.last_calculated_time)
        app._validate_current_results()
        app._schedule_result_validation.assert_called_once_with()
        self.assertEqual(app.walers[0]["EndX"], 13000)
        verdict = next(iter(app._project_results.current_validation["plans"].values()))
        self.assertEqual(verdict["state"], "failed", verdict)
        self.assertEqual(verdict["gap"], 1000)
        self.assertEqual(before, (app._project_results.plan_records, app._project_results.batches,
                                 app._project_results.selected_plan_ids, app._project_results.last_calculated_time))

    def test_cancel_invalid_or_pending_edit_does_not_validate_old_input(self):
        for condition in ("stay", "invalid", "pending"):
            with self.subTest(condition=condition):
                app = self.make_app()
                if condition == "stay":
                    app._ask_member_draft_action.return_value = "stay"
                elif condition == "invalid":
                    app._member_draft.values["EndX"] = "invalid"
                else:
                    app._pending_engineering_edit = True
                before = copy.deepcopy((app.project_data.__dict__, app._project_results))
                with patch("main.messagebox.showerror"):
                    app._validate_current_results()
                app._schedule_result_validation.assert_not_called()
                self.assertEqual(before, (app.project_data.__dict__, app._project_results))
                self.assertTrue(app._member_draft_modified())

    def test_no_draft_uses_same_validation_scheduler(self):
        app = self.make_app()
        app._member_draft = None
        app._validate_current_results()
        app._schedule_result_validation.assert_called_once_with()
        self.assertEqual(next(iter(app._project_results.current_validation["plans"].values()))["state"], "passed")

    def test_active_table_cell_is_committed_before_snapshot(self):
        app = self.make_app()
        app._member_draft = None
        editor = editing_fixtures.FakeEditor("13000")
        app.editing_entry = editor
        app.editing_context = (app.treeviews["walers"], "walers_0", "EndX", editor)
        app._validate_current_results()
        self.assertEqual(app.walers[0]["EndX"], 13000)
        app._schedule_result_validation.assert_called_once_with()
        self.assertEqual(next(iter(app._project_results.current_validation["plans"].values()))["state"], "failed")

    def test_discarding_draft_validates_unchanged_committed_input(self):
        app = self.make_app()
        app._ask_member_draft_action.return_value = "discard"
        app._validate_current_results()
        app._schedule_result_validation.assert_called_once_with()
        self.assertEqual(app.walers[0]["EndX"], 12000)
        self.assertFalse(app._member_draft_modified())
        self.assertEqual(next(iter(app._project_results.current_validation["plans"].values()))["state"], "passed")

    def test_automatic_validation_does_not_resolve_unrelated_user_draft(self):
        app = self.make_app()
        app._complete_engineering_edits_before_solver = Mock(side_effect=AssertionError("automatic draft resolution"))
        app._ensure_mutation_allowed = Mock()
        app.show_result = Mock()
        with patch("main.threading.Thread") as thread:
            SupportInputApp._schedule_result_validation(app)
        thread.return_value.start.assert_called_once_with()
        self.assertEqual(app.walers[0]["EndX"], 12000)
        self.assertTrue(app._member_draft_modified())


if __name__ == "__main__":
    unittest.main()
