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

    def test_planning_is_isolated_and_length_does_not_clear_unrelated_layouts(self):
        original = copy.deepcopy(self.data.__dict__)
        plan = self.editor.plan(self.data, request(self.data, EndY=11000))
        self.assertEqual(self.data.__dict__, original)
        self.assertEqual(plan.affected_supports, ("S1",))
        self.assertIn("Z1", plan.engineering_zones)
        self.assertNotIn("W3", plan.affected_walers)

    def test_noop_and_remark_have_no_layout_effects(self):
        noop = self.editor.plan(self.data, request(self.data))
        self.assertFalse(noop.changed)
        plan = self.editor.plan(self.data, request(self.data, "walers", Remark="note"))
        self.assertTrue(plan.changed)
        self.assertFalse(plan.affected_walers or plan.affected_supports)

    def test_equal_effective_stations_preserve_layout(self):
        plan = self.editor.plan(self.data, request(self.data, ColumnPositions="3000.1,7000.1"))
        self.assertEqual(plan.affected_supports, ())

    def test_offsets_only_change_waler_projection(self):
        for field in ("FromBraceToWalerStartLen", "FromBraceToWalerEndLen",
                      "ToBraceToWalerStartLen", "ToBraceToWalerEndLen"):
            with self.subTest(field=field):
                plan = self.editor.plan(self.data, request(self.data, **{field: 400}))
                self.assertEqual(plan.affected_supports, ())
                self.assertEqual(plan.affected_walers, ("W1",) if field.startswith("From") else ("W2",))

    def test_targets_change_search_only(self):
        plan = self.editor.plan(self.data, request(self.data, TargetJackRegions=[1]))
        self.assertEqual(plan.affected_supports, ())
        self.assertEqual(plan.engineering_zones, ())
        self.assertEqual(plan.optimization_zones, ("Z1",))

    def test_rigid_shift_keeps_layout_and_invalidates_zone_assessment(self):
        plan = self.editor.plan(self.data, request(self.data, StartX=1100, EndX=1100))
        self.assertEqual(plan.affected_supports, ())
        self.assertEqual(plan.affected_walers, ("W1", "W2"))
        self.assertEqual(plan.engineering_zones, ("Z1",))

    def test_unrelated_invalid_geometry_and_group_do_not_block_comparison(self):
        self.data.struts.append({**self.data.struts[0], "StrutID": "BAD", "EndY": "bad",
                                 "SharedLayoutGroup": "broken", "Zoning": "Z9"})
        self.data.walers.append({**self.data.walers[0], "WalerID": "BAD-W", "EndX": "bad"})
        plan = self.editor.plan(self.data, request(self.data, ColumnPositions="4000,7000"))
        self.assertEqual(plan.affected_supports, ("S1",))
        self.assertEqual(plan.affected_walers, ())

    def test_shared_layout_contract_clears_whole_pair_only(self):
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        plan = self.editor.plan(self.data, request(self.data, ColumnPositions="3500,7000"))
        self.assertEqual(plan.affected_supports, ("S1", "S2"))

    def test_shared_target_mismatch_invalidates_whole_unit_contract(self):
        for row in self.data.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        plan = self.editor.plan(self.data, request(self.data, TargetJackRegions=[1]))
        self.assertEqual(plan.affected_supports, ('S1', 'S2'))
        self.assertEqual(plan.engineering_zones, ('Z1',))
        self.assertEqual(plan.optimization_zones, ('Z1',))

    def test_shared_own_length_or_beam_fact_clears_both_lanes(self):
        for row in self.data.struts[:2]:
            row['SharedLayoutGroup'] = 'G1'
        for changes in ({'EndY': 11000}, {'BeamPositions': '5000'}):
            with self.subTest(change=changes):
                plan = self.editor.plan(self.data, request(self.data, **changes))
                self.assertEqual(plan.affected_supports, ('S1', 'S2'))

    def test_waler_projection_ignores_connected_support_fields_it_never_reads(self):
        self.data.struts[0]['ColumnPositions'] = 'invalid'
        self.data.struts[0]['RequiredJoints'] = 'invalid'
        plan = self.editor.plan(self.data, request(self.data, 'walers', EndX=10000.1))
        self.assertEqual(plan.affected_walers, ())
        self.assertEqual(plan.affected_supports, ())

    def test_rename_aligns_waler_connections_and_elevations_before_comparison(self):
        self.data.member_elevations["walers"]["W1"] = 1234
        plan = self.editor.plan(self.data, request(self.data, "walers", WalerID="W1A"))
        self.assertFalse(plan.affected_walers or plan.affected_supports or plan.engineering_zones)
        self.assertEqual(plan.project_data.struts[0]["FromWaler"], "W1A")
        self.assertEqual(plan.project_data.member_elevations["walers"], {"W1A": 1234, 'W2': 0, 'W3': 0})
        self.assertEqual(len(plan.reference_updates), 3)
        self.assertEqual(self.data.struts[0]["FromWaler"], "W1")

    def test_connection_checks_old_and_new_walers_and_withdraws_invalid_support_relationship(self):
        plan = self.editor.plan(self.data, request(self.data, FromWaler="W3"))
        self.assertEqual(plan.affected_supports, ('S1',))
        self.assertEqual(plan.affected_walers, ("W1",))  # new endpoint is outside W3

    def test_rc_end_type_change_affects_connected_supports(self):
        plan = self.editor.plan(self.data, request(self.data, "walers", material_spec="RC"))
        self.assertEqual(plan.affected_supports, ("S1", "S2", "S3"))

    def test_stale_row_and_duplicate_rename_are_rejected_without_mutation(self):
        change = request(self.data, EndY=11000)
        self.data.struts[0]["Zoning"] = "Z2"
        with self.assertRaises(StaleEngineeringEdit):
            self.editor.plan(self.data, change)
        with self.assertRaises(ValueError):
            self.editor.plan(self.data, request(self.data, StrutID="S2"))


if __name__ == "__main__":
    unittest.main()
