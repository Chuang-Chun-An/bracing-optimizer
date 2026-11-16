from tests.elevation_fixtures import same_plane_project
import copy
import unittest

from bracing_optimizer.application.engineering_input_editing import (
    EngineeringEditRequest, EngineeringInputEditing, StaleEngineeringEdit,
)
from bracing_optimizer.application.project_data import ProjectDataModel


def project():
    return same_plane_project(
        walers=[dict(WalerID=identifier, StartX=0, EndX=10000, StartY=y, EndY=y)
                for identifier, y in (("W1", 0), ("W2", 10000), ("W3", 20000))],
        struts=[dict(StrutID=identifier, StartX=x, EndX=x, StartY=0, EndY=10000,
                     FromWaler="W1", ToWaler="W2", Zoning="Z1",
                     ColumnPositions="3000,7000")
                for identifier, x in (("S1", 1000), ("S2", 2000), ("S3", 3000))],
    )


def request(data, table="struts", index=0, **changes):
    row = copy.deepcopy(data.rows(table)[index])
    return EngineeringEditRequest(table, index, row, {**row, **changes})


class EngineeringImpactTests(unittest.TestCase):
    def setUp(self):
        self.data = project()
        self.editor = EngineeringInputEditing()

    def test_planning_is_isolated_and_length_is_substantive(self):
        original = copy.deepcopy(self.data.__dict__)
        plan = self.editor.plan(self.data, request(self.data, EndY=11000))
        self.assertEqual(self.data.__dict__, original)
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[0]["EndY"], 11000)

    def test_noop_and_remark_are_not_substantive(self):
        noop = self.editor.plan(self.data, request(self.data))
        self.assertFalse(noop.changed)
        self.assertFalse(noop.engineering_changed)
        remark = self.editor.plan(self.data, request(self.data, "walers", Remark="note"))
        self.assertTrue(remark.changed)
        self.assertFalse(remark.engineering_changed)

    def test_station_edit_keeps_precision_and_is_substantive_even_if_solver_rounds_equally(self):
        plan = self.editor.plan(self.data, request(self.data, ColumnPositions="3000.1,7000.1"))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[0]["ColumnPositions"], "3000.1,7000.1")

    def test_every_endpoint_offset_is_substantive(self):
        for field in ("FromBraceToWalerStartLen", "FromBraceToWalerEndLen", "ToBraceToWalerStartLen", "ToBraceToWalerEndLen"):
            with self.subTest(field=field):
                plan = self.editor.plan(self.data, request(self.data, **{field: 400}))
                self.assertTrue(plan.engineering_changed)
                self.assertEqual(plan.project_data.struts[0][field], 400)

    def test_search_target_change_is_substantive_but_does_not_change_partner(self):
        plan = self.editor.plan(self.data, request(self.data, TargetJackRegions=[1]))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[1:], self.data.struts[1:])

    def test_rigid_shift_is_substantive_without_rewriting_layout_inputs(self):
        plan = self.editor.plan(self.data, request(self.data, StartX=1100, EndX=1100))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[0]["ColumnPositions"], self.data.struts[0]["ColumnPositions"])

    def test_unrelated_invalid_geometry_and_group_do_not_block_input_transaction(self):
        self.data.struts.append({**self.data.struts[0], "StrutID": "BAD", "EndY": "bad", "SharedLayoutGroup": "broken", "Zoning": "Z9"})
        self.data.walers.append({**self.data.walers[0], "WalerID": "BAD-W", "EndX": "bad"})
        plan = self.editor.plan(self.data, request(self.data, ColumnPositions="4000,7000"))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[-1], self.data.struts[-1])

    def test_shared_own_fact_change_does_not_change_partner_input(self):
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        plan = self.editor.plan(self.data, request(self.data, ColumnPositions="3500,7000"))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[1], self.data.struts[1])

    def test_shared_target_mismatch_can_be_retained_for_later_validation(self):
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        plan = self.editor.plan(self.data, request(self.data, TargetJackRegions=[1]))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[1]["TargetJackRegions"], self.data.struts[1]["TargetJackRegions"])

    def test_shared_own_length_and_beam_edits_are_substantive_without_partner_repair(self):
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        for change in ({"EndY": 11000}, {"BeamPositions": "5000"}):
            plan = self.editor.plan(self.data, request(self.data, **change))
            self.assertTrue(plan.engineering_changed)
            self.assertEqual(plan.project_data.struts[1], self.data.struts[1])

    def test_waler_edit_does_not_require_parsing_unrelated_support_configuration(self):
        self.data.struts[0]["ColumnPositions"] = "invalid"
        self.data.struts[0]["RequiredJoints"] = "invalid"
        plan = self.editor.plan(self.data, request(self.data, "walers", EndX=10000.1))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[0], self.data.struts[0])

    def test_rename_aligns_connections_and_elevations_without_invalidating(self):
        self.data.member_elevations["walers"]["W1"] = 1234
        plan = self.editor.plan(self.data, request(self.data, "walers", WalerID="W1A"))
        self.assertFalse(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[0]["FromWaler"], "W1A")
        self.assertEqual(plan.project_data.member_elevations["walers"], {"W1A": 1234, "W2": 0, "W3": 0})
        self.assertEqual(len(plan.reference_updates), 3)
        self.assertEqual(self.data.struts[0]["FromWaler"], "W1")

    def test_changed_connection_is_not_silently_repaired(self):
        plan = self.editor.plan(self.data, request(self.data, FromWaler="W3"))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts[0]["FromWaler"], "W3")
        self.assertEqual(plan.project_data.struts[1:], self.data.struts[1:])

    def test_rc_end_type_change_is_substantive_and_keeps_other_inputs(self):
        plan = self.editor.plan(self.data, request(self.data, "walers", material_spec="RC"))
        self.assertTrue(plan.engineering_changed)
        self.assertEqual(plan.project_data.struts, self.data.struts)

    def test_stale_row_and_duplicate_rename_reject_without_mutation(self):
        change = request(self.data, EndY=11000)
        self.data.struts[0]["Zoning"] = "Z2"
        before = copy.deepcopy(self.data.__dict__)
        with self.assertRaises(StaleEngineeringEdit):
            self.editor.plan(self.data, change)
        with self.assertRaises(ValueError):
            self.editor.plan(self.data, request(self.data, StrutID="S2"))
        self.assertEqual(self.data.__dict__, before)


if __name__ == "__main__":
    unittest.main()
