"""Complete own-member edits remain independent of shared solver gates."""

import copy
import unittest

from bracing_optimizer.application.engineering_draft import parse_engineering_draft
from bracing_optimizer.application.engineering_input_editing import EngineeringEditRequest, EngineeringInputEditing
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, SolverInputBuildError
from tests.test_engineering_input_change_impact import project
from tests.test_engineering_result_changes import results


class EngineeringMemberDraftTests(unittest.TestCase):
    def setUp(self):
        self.data = project()
        self.old = copy.deepcopy(self.data.struts[0])
        self.before = copy.deepcopy(self.data.__dict__)

    def parse(self, **changes):
        return parse_engineering_draft(self.data, "struts", self.old, {**self.old, **changes}, "0")

    def test_final_endpoints_are_compared_to_each_other(self):
        parsed = self.parse(FromWaler="W2", ToWaler="W1", StartY=10000, EndY=0)
        self.assertTrue(parsed.valid, parsed.errors)
        self.assertEqual(parsed.row["FromWaler"], "W2")
        self.assertEqual(self.data.__dict__, self.before)

    def test_joints_use_new_length_and_never_submit_a_partial_row(self):
        slots = [{"position": "7000", "jack_side": "outside"},
                 {"position": "", "jack_side": "any"}, {"position": "", "jack_side": "any"}]
        self.assertTrue(self.parse(EndY=8000, RequiredJoints=slots).valid)
        slots[0]["position"] = "9000"
        parsed = self.parse(EndY=8000, RequiredJoints=slots)
        self.assertFalse(parsed.valid)
        self.assertEqual(self.data.__dict__, self.before)

    def test_bad_geometry_does_not_manufacture_a_joint_range(self):
        slots = copy.deepcopy(self.old["RequiredJoints"])
        slots[0] = {"position": 20000, "jack_side": "any"}
        parsed = self.parse(StartX="abc", RequiredJoints=slots)
        self.assertEqual(len(parsed.errors), 1, parsed.errors)
        slots[0]["position"] = "abc"
        self.assertEqual(len(self.parse(StartX="abc", RequiredJoints=slots).errors), 2)

    def test_unchanged_incomplete_fields_can_be_filled_gradually(self):
        data = ProjectDataModel(struts=[{"StrutID": "S1"}])
        old = data.struts[0]
        parsed = parse_engineering_draft(data, "struts", old, {**old, "StartX": "12"}, "")
        self.assertTrue(parsed.valid, parsed.errors)
        self.assertEqual(parsed.row["StartX"], 12)
        self.assertEqual(parsed.row["EndY"], "")
        self.assertIsNone(parsed.elevation_mm)

    def test_local_errors_are_reported_together_and_no_solver_gate_is_added(self):
        self.assertEqual(len(self.parse(StartX="nan", StrutID="S2").errors), 2)
        self.assertTrue(self.parse(Zoning="another", TargetJackRegions=[99]).valid)
        self.assertEqual(self.parse(ColumnPositions="100， 250.5").row["ColumnPositions"], "100, 250.5")
        self.assertFalse(parse_engineering_draft(self.data, "struts", self.old, self.old, "0.0001").valid)

    def test_double_supports_can_be_edited_one_lane_at_a_time(self):
        for change_kind in ("detach", "jack"):
            with self.subTest(change=change_kind):
                data = project()
                for row in data.struts[:2]:
                    row.update(SharedLayoutGroup="G1", ColumnPositions="2000,4000,6000")
                self.assertTrue(ProjectDataValidator().validate(data).valid)
                model = results(data)
                partner = copy.deepcopy(data.struts[1])
                for index in (0, 1):
                    old = copy.deepcopy(data.struts[index])
                    changes = {"SharedLayoutGroup": ""} if change_kind == "detach" else {"JackCount": 2, "TargetJackRegions": [2, 4]}
                    parsed = parse_engineering_draft(data, "struts", old, {**old, **changes}, "0")
                    self.assertTrue(parsed.valid, parsed.errors)
                    prepared = EngineeringInputEditing().prepare(
                        data, model, EngineeringEditRequest("struts", index, old, parsed.row))
                    if index == 0:
                        self.assertTrue(prepared.plan.engineering_changed)
                        self.assertFalse(prepared.removed_plans)
                        self.assertEqual(prepared.plan.project_data.struts[1], partner)
                        self.assertEqual({r.member_id for r in prepared.project_results.plan_records.values() if r.member_kind == "support"}, {"S1", "S2", "S3"})
                    data, model = prepared.plan.project_data, prepared.project_results
                    report = ProjectDataValidator().validate(data)
                    self.assertEqual(report.valid, index == 1)
                    if index == 0:
                        with self.assertRaises(SolverInputBuildError):
                            SupportInputBuilder().build_zone(data, "Z1")
                    else:
                        SupportInputBuilder().build_zone(data, "Z1")

    def test_own_columns_and_joints_need_not_equal_partner(self):
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        old = copy.deepcopy(self.data.struts[0])
        partner = copy.deepcopy(self.data.struts[1])
        slots = copy.deepcopy(old["RequiredJoints"])
        slots[0] = {"position": 4500, "jack_side": "any"}
        parsed = parse_engineering_draft(self.data, "struts", old,
                                        {**old, "ColumnPositions": "3500,7000", "RequiredJoints": slots}, "0")
        self.assertTrue(parsed.valid, parsed.errors)
        prepared = EngineeringInputEditing().prepare(
            self.data, ProjectResultModel(), EngineeringEditRequest("struts", 0, old, parsed.row))
        self.assertEqual(prepared.plan.project_data.struts[1], partner)


if __name__ == "__main__":
    unittest.main()
