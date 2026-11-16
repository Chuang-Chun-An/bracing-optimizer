from copy import deepcopy
import unittest

from bracing_optimizer.application.engineering_draft import parse_engineering_draft
from bracing_optimizer.application.engineering_facts import waler_layout_facts, UnknownFacts
from bracing_optimizer.application.engineering_input_editing import EngineeringInputEditing, EngineeringEditRequest
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_data import TABLE_COLUMNS, build_input_row
from bracing_optimizer.application.project_mapper import ProjectRowMapper
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.application.solver_input_builder import SolverInputBuildError, WalerInputBuilder
from bracing_optimizer.application.waler_group_contract import build_waler_group_contract
from tests.elevation_fixtures import same_plane_project


def paired_project(length_difference=0., shift=0.):
    return same_plane_project(walers=[
        {"WalerID": "W1", "SharedLayoutGroup": "G1", "StartX": 0., "StartY": 0.,
         "EndX": 20000., "EndY": 0., "material_spec": "H400"},
        {"WalerID": "W2", "SharedLayoutGroup": "G1", "StartX": shift, "StartY": 414.,
         "EndX": 20000. + shift + length_difference, "EndY": 414., "material_spec": "H400"},
    ])


class DoubleWalerGroupTests(unittest.TestCase):
    def codes(self, data):
        return {issue.code for issue in build_waler_group_contract(data).issues}

    def test_formal_field_defaults_mapper_and_role_namespace(self):
        self.assertIn("SharedLayoutGroup", TABLE_COLUMNS["walers"])
        self.assertEqual(build_input_row("walers", {}, [])["SharedLayoutGroup"], "")
        data = paired_project()
        self.assertEqual(ProjectRowMapper.waler(data.walers[0]).shared_layout_group, "G1")
        data.replace_table("struts", [{"StrutID": "S1", "SharedLayoutGroup": "G1"}])
        self.assertFalse(build_waler_group_contract(data).issues)

    def test_exactly_two_and_unique_owners_required(self):
        data = paired_project()
        data.walers[1]["SharedLayoutGroup"] = ""
        self.assertIn("WALER_GROUP_MEMBERS", self.codes(data))
        data.walers.append(deepcopy(data.walers[0]))
        self.assertIn("WALER_GROUP_MEMBERS", self.codes(data))

    def test_raw_length_difference_includes_five_but_not_five_point_zero_zero_one(self):
        self.assertFalse(build_waler_group_contract(paired_project(5.)).issues)
        self.assertIn("WALER_GROUP_LENGTH", self.codes(paired_project(5.001)))
        with self.assertRaises(SolverInputBuildError):
            WalerInputBuilder.build_all(paired_project(5.001))

    def test_local_origins_do_not_require_world_start_or_joint_plane_equality(self):
        data = paired_project(shift=900000.)
        self.assertFalse(build_waler_group_contract(data).issues)
        inputs = WalerInputBuilder.build_all(data)
        self.assertEqual(inputs["W2"].start_point, (900000., 414.))

    def test_one_main_axis_reversed_is_rejected_without_rewriting_input(self):
        data = paired_project()
        row = data.walers[1]
        row["StartX"], row["EndX"] = row["EndX"], row["StartX"]
        before = deepcopy(data.to_case_data())
        self.assertIn("WALER_GROUP_DIRECTION", self.codes(data))
        report = ProjectDataValidator().validate(data)
        self.assertEqual({issue.row_index for issue in report.errors if issue.field == "SharedLayoutGroup"}, {1, 2})
        with self.assertRaises(SolverInputBuildError):
            WalerInputBuilder.build_all(data)
        self.assertEqual(data.to_case_data(), before)

    def test_both_reversed_are_valid_and_order_permutation_does_not_choose_new_direction(self):
        data = paired_project()
        for row in data.walers:
            row["StartX"], row["EndX"] = row["EndX"], row["StartX"]
        first = build_waler_group_contract(data).groups[0]
        data.walers.reverse()
        second = build_waler_group_contract(data).groups[0]
        self.assertEqual(first.signature, second.signature)
        self.assertEqual(first.members[0].axis.start.x, 20000.)

    def test_no_connections_allowed_and_canonical_candidate_source_uses_shorter_nominal_length(self):
        data = paired_project(5.)
        group = build_waler_group_contract(data).groups[0]
        self.assertEqual(group.candidate_source_id, "W1")
        self.assertTrue(all(not facts.has_connections for facts in group.connections))

    def add_strut(self, data, target):
        y = 0. if target == "W1" else 414.
        data.struts.append(build_input_row("struts", {
            "StrutID": f"S{len(data.struts)+1}", "FromWaler": target,
            "StartX": 5000., "StartY": y, "EndX": 5000., "EndY": -10000.,
        }, data.struts))
        data.member_elevations["struts"][data.struts[-1]["StrutID"]] = 0

    def test_only_zero_or_one_member_may_have_connections(self):
        for target in ("W1", "W2"):
            data = paired_project()
            self.add_strut(data, target)
            contract = build_waler_group_contract(data)
            self.assertFalse(contract.issues)
            self.assertEqual(contract.groups[0].candidate_source_id, target)
        self.add_strut(data, "W1")
        self.assertIn("WALER_GROUP_BOTH_CONNECTED", self.codes(data))
        self.assertEqual(len(data.struts), 2)

    def test_known_invalid_relation_blocks_group_instead_of_becoming_empty(self):
        data = paired_project()
        self.add_strut(data, "W1")
        data.struts[0]["StartY"] = 1111.
        self.assertIn("WALER_GROUP_PENDING_CONNECTION", self.codes(data))

    def test_mixed_strut_and_brace_connections_on_opposite_lanes_are_rejected(self):
        data = paired_project()
        self.add_strut(data, "W1")
        data.replace_table("braces", [{"BraceID": "B1", "FromWaler": "W2", "StartX": 6000.,
                                     "StartY": 414., "EndX": 7000., "EndY": 2000.}])
        data.member_elevations["braces"]["B1"] = 0
        self.assertIn("WALER_GROUP_BOTH_CONNECTED", self.codes(data))

    def test_effective_spec_and_elevation_compared_at_group_validation(self):
        data = paired_project()
        data.walers[1]["material_spec"] = "H350"
        self.assertIn("WALER_GROUP_MATERIAL", self.codes(data))
        data.walers[0]["material_spec"] = data.walers[1]["material_spec"] = ""
        self.assertFalse(build_waler_group_contract(data).issues)
        data.member_elevations["walers"]["W2"] = 1
        self.assertIn("WALER_GROUP_ELEVATION", self.codes(data))

    def test_intrinsic_draft_accepts_temporary_group_mismatch(self):
        data = paired_project()
        parsed = parse_engineering_draft(data, "walers", data.walers[0],
                                         {"material_spec": "H350", "SharedLayoutGroup": "other"}, "0")
        self.assertTrue(parsed.valid, parsed.errors)
        self.assertEqual(data.walers[1]["SharedLayoutGroup"], "G1")

    def test_group_facts_include_partner_axis_connections_and_fractional_points(self):
        data = paired_project()
        before = waler_layout_facts(data, "W1")
        self.assertNotIsInstance(before, UnknownFacts)
        data.walers[1]["StartX"] += 1.
        data.walers[1]["EndX"] += 1.
        self.assertNotEqual(waler_layout_facts(data, "W1"), before)
        data.walers[1]["StartX"], data.walers[1]["EndX"] = data.walers[1]["EndX"], data.walers[1]["StartX"]
        self.assertIsInstance(waler_layout_facts(data, "W1"), UnknownFacts)

    def test_formal_reverse_or_temporary_mismatch_preserves_both_histories_and_selection(self):
        data = paired_project()
        results = ProjectResultModel({f"{identifier}-方案1": {"type": "waler", "visible": True,
            "result": {"waler_id": identifier, "global_selected": True, "selected_plan": {
                "pieces": [("steel", 10000), ("steel", 10000)], "score": 0., "valid": True}}}
            for identifier in ("W1", "W2")})
        results.enable_history()
        self.assertEqual(len(results.selected_plan_ids), 2)
        for changes in ({"StartX": 20000., "EndX": 0.}, {"SharedLayoutGroup": ""},
                        {"material_spec": "H350"}):
            with self.subTest(changes=changes):
                prepared = EngineeringInputEditing().prepare(data, results, EngineeringEditRequest(
                    "walers", 0, deepcopy(data.walers[0]), {**data.walers[0], **changes}))
                self.assertEqual(prepared.project_results.plan_records, results.plan_records)
                self.assertEqual(prepared.project_results.selected_plan_ids, results.selected_plan_ids)
                self.assertEqual(prepared.plan.project_data.walers[1], data.walers[1])
                self.assertTrue(all(verdict["state"] == "pending"
                                    for verdict in prepared.project_results.current_validation["plans"].values()))


if __name__ == "__main__":
    unittest.main()
