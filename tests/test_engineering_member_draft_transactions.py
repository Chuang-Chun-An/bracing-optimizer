"""Member drafts reuse the committed engineering transaction and its baseline."""

import copy
import unittest
from unittest.mock import Mock, patch

from tests import test_main_project_editing as fixture
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_result_changes import results


class MemberDraftTransactionTests(unittest.TestCase):
    def setUp(self):
        self.app = fixture.MainProjectEditingTests().make_app(with_dxf=False)
        self.app.project_data = project()
        self.app._project_results = results(self.app.project_data)
        self.app._project_results.enable_history()
        self.app._project_results.refresh_history_projection(self.app.project_data)
        self.app.project_dirty = False
        self.app.project_dirty_reason = ""
        self.app.solver_memory = {"kept": 1}
        self.app.support_candidate_cache = {"kept": 2}
        self.app._reload_member_draft_display = Mock()
        self.app._refresh_tree = Mock()
        self.app._refresh_projection_guard_ui = Mock()
        self.app._confirm_engineering_impact = Mock(return_value=True)
        self.app._member_draft = self.app._new_member_draft("struts", 0)

    def snapshot(self):
        a = self.app
        return copy.deepcopy((a.project_data.__dict__, a._project_results.to_payload([]),
                              a.solver_memory, a.support_candidate_cache, a.project_dirty))

    def test_s5_manual_reversal_preserves_stations_side_and_other_members(self):
        """Minimal Y05-equivalent W6→W5 case, with two input orders."""
        for order in (("FromWaler", "ToWaler", "StartY", "EndY"),
                      ("EndY", "StartY", "ToWaler", "FromWaler")):
            with self.subTest(order=order):
                a = self.app
                a.project_data = project()
                from bracing_optimizer.application.project_results import ProjectResultModel
                a._project_results = ProjectResultModel()
                a.struts[0].update(StrutID="S5", FromWaler="W6", ToWaler="W5")
                a.struts[0]["RequiredJoints"][0] = {"position": 4500, "jack_side": "inside"}
                others = copy.deepcopy((a.struts[1:], a.walers, a.braces))
                a._member_draft = a._new_member_draft("struts", 0)
                original = copy.deepcopy(a.struts[0])
                final = dict(FromWaler="W5", ToWaler="W6", StartY=10000, EndY=0)
                for field in order:
                    a._member_draft.values[field] = final[field]
                    self.assertEqual(a.struts[0], original)
                self.assertTrue(a._apply_engineering_draft())
                self.assertEqual(a.struts[0]["RequiredJoints"][0], original["RequiredJoints"][0])
                for field in ("ColumnPositions", "BeamPositions", "TargetJackRegions"):
                    self.assertEqual(a.struts[0][field], original[field])
                self.assertEqual((a.struts[1:], a.walers, a.braces), others)

    def test_row_elevation_jack_and_joints_share_one_confirmation(self):
        a = self.app
        d = a._member_draft
        d.values.update(EndY="11000", JackCount=2, TargetJackRegions=[1, 2])
        d.values["RequiredJoints"][0] = {"position": "4500", "jack_side": "any"}
        d.elevation_text = "-3.500"
        self.assertTrue(a._apply_engineering_draft())
        a._confirm_engineering_impact.assert_not_called()
        self.assertEqual(a.struts[0]["EndY"], 11000)
        self.assertEqual(a.struts[0]["JackCount"], 2)
        self.assertEqual(a.project_data.member_elevations["struts"]["S1"], -3500)
        self.assertEqual(a.struts[0]["RequiredJoints"][0]["position"], 4500)
        self.assertEqual((a.solver_memory, a.support_candidate_cache), ({}, {}))

    def test_cancel_and_noop_preserve_all_official_state(self):
        a = self.app
        before = self.snapshot()
        a._member_draft.values["StartX"] = "1000.0"
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(self.snapshot(), before)
        a._confirm_engineering_impact.assert_not_called()
        a._member_draft.values["ColumnPositions"] = "4000,7000"
        a._ask_member_draft_action = Mock(return_value="cancel")
        self.assertFalse(a._resolve_pending_engineering_draft())
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(a._member_draft.values["ColumnPositions"], "4000,7000")

    def test_starting_baseline_rejects_changed_row_and_even_blank_elevation_draft(self):
        a = self.app
        a._member_draft.values["EndY"] = "12000"
        a.struts[0]["EndY"] = 11000
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a.struts[0]["EndY"], 11000)
        a._member_draft = a._new_member_draft("struts", 0)
        a._member_draft.values["EndY"] = "12000"
        a._member_draft.elevation_text = ""
        a.project_data.member_elevations["struts"]["S1"] = 700
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a.project_data.member_elevations["struts"]["S1"], 700)
        a._confirm_engineering_impact.assert_not_called()

    def test_traced_source_baseline_is_checked_before_confirmation(self):
        a = self.app
        a._member_draft.values["EndY"] = "12000"
        before = self.snapshot()
        with patch("main.member_source_facts", return_value=("changed",)):
            self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(before, self.snapshot())
        a._confirm_engineering_impact.assert_not_called()

    def test_deleted_reused_or_moved_row_rejects_stale_whole_draft(self):
        for change in ("deleted", "reused", "moved"):
            with self.subTest(change=change):
                a = self.app
                a.project_data = project()
                a._member_draft = a._new_member_draft("struts", 0)
                a._member_draft.values["EndY"] = "12000"
                if change == "deleted":
                    a.struts.clear()
                elif change == "reused":
                    a.struts[0] = copy.deepcopy(a.struts[1])
                else:
                    a.struts[:] = list(reversed(a.struts))
                before = self.snapshot()
                self.assertFalse(a._apply_engineering_draft())
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(a._member_draft.values["EndY"], "12000")
                a._confirm_engineering_impact.assert_not_called()

    def test_same_row_change_during_confirmation_rejects_without_overwrite(self):
        a = self.app
        a._member_draft.values["EndY"] = "12000"
        a.struts[0]["EndY"] = 11000
        before = self.snapshot()
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(a._member_draft.values["EndY"], "12000")
        a._confirm_engineering_impact.assert_not_called()

    def test_current_visibility_is_rebased_and_new_affected_layout_reconfirms(self):
        a = self.app
        a._member_draft.values["ColumnPositions"] = "4000,7000"
        model = a._project_results
        key = next(key for key, record in model.plan_records.items() if record.member == ("support", "S1"))
        model.overwrite_plan(key, [("steel", 4000), ("jack", 600)])
        model.select_plan("support", "S2", None)
        records, selected = model.plan_records, model.selected_plan_ids
        self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(a._project_results.plan_records, records)
        self.assertEqual(a._project_results.selected_plan_ids, selected)
        a._confirm_engineering_impact.assert_not_called()

    def test_waler_rename_and_geometry_commit_references_atomically(self):
        a = self.app
        a.project_data.replace_table("braces", [dict(BraceID="B1", FromWaler="W1", ToWaler="W2",
                                                   StartX=5000, StartY=0, EndX=6000, EndY=10000)])
        a.project_data.member_elevations["braces"]["B1"] = 0
        a._member_draft = a._new_member_draft("walers", 0)
        a._member_draft.values.update(WalerID="W1A", EndX="11000")
        before = self.snapshot()
        a._ask_member_draft_action = Mock(return_value="cancel")
        self.assertFalse(a._resolve_pending_engineering_draft())
        self.assertEqual(self.snapshot(), before)
        self.assertTrue(a._apply_engineering_draft())
        a._confirm_engineering_impact.assert_not_called()
        self.assertEqual((a.walers[0]["WalerID"], a.walers[0]["EndX"]), ("W1A", 11000))
        self.assertTrue(all(row["FromWaler"] == "W1A" for row in a.struts + a.braces))
        self.assertNotIn("W1", a.project_data.member_elevations["walers"])
        self.assertIn("W1A", a.project_data.member_elevations["walers"])

    def test_projection_failure_keeps_whole_new_state(self):
        a = self.app
        a._member_draft.values["ColumnPositions"] = "4000,7000"
        a._refresh_results_tree = Mock(side_effect=RuntimeError("widget gone"))
        with self.assertLogs("main", level="ERROR"):
            self.assertTrue(a._apply_engineering_draft())
        self.assertEqual(a.struts[0]["ColumnPositions"], "4000,7000")
        self.assertTrue(a.projection_stale)
        self.assertTrue(a.project_dirty)

    def test_member_detail_projection_failure_does_not_undo_committed_transaction(self):
        a = self.app
        a._member_draft.values["EndY"] = "12000"
        a._reload_member_draft_display.side_effect = RuntimeError("detail widget gone")
        self.assertFalse(a._apply_engineering_draft())
        self.assertEqual(a.struts[0]["EndY"], 12000)
        self.assertTrue(a.projection_stale)
        self.assertTrue(a.project_dirty)
        self.assertFalse(a._member_draft_modified())


if __name__ == "__main__":
    unittest.main()
