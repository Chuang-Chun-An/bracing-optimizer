"""Fixed-layout legality and complete current-zone ordering across entry points."""

import copy
import math
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_validation import ValidateProjectResults
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved, ProjectedPredicateResult
from tests.elevation_fixtures import same_plane_project
from tests.test_support_common_regions import model


FIRST = [("steel", 4000), ("jack", 600), ("shim", 300), ("steel", 7000)]
SECOND = [("steel", 4500), ("jack", 600), ("shim", 300), ("steel", 6500)]


def records(data, layouts):
    result = ProjectResultModel()
    result.adopt_batch([{"member_kind": "support", "member_id": f"S{index}", "pieces": pieces}
                        for index, pieces in layouts.items()], source="zone-support", event_id="first")
    return result


class CurrentResultEngineeringTests(unittest.TestCase):
    def test_waler_x_translation_rechecks_connection_with_existing_tolerance(self):
        data = same_plane_project(walers=[{
            "WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 0, "EndY": 12000,
        }], struts=[{
            "StrutID": "S1", "StartX": 0, "StartY": 5000,
            "EndX": 10000, "EndY": 5000, "FromWaler": "W1",
        }])
        results = ProjectResultModel()
        results.adopt_batch([{
            "member_kind": "waler", "member_id": "W1",
            "pieces": [("steel", 6000), ("steel", 6000)],
        }], source="single-waler", event_id="first")
        before = results.plan_records
        for x, expected in ((0, "passed"), (50, "passed"), (50.1, "not_evaluable")):
            with self.subTest(x=x):
                data.walers[0].update(StartX=x, EndX=x)
                ValidateProjectResults().run(data, results)
                verdict = next(iter(results.current_validation["plans"].values()))
                self.assertEqual(verdict["state"], expected, verdict)
                if expected == "not_evaluable":
                    self.assertIn("S1", verdict["reason"])
                    self.assertIn("W1", verdict["reason"])
                self.assertEqual(results.plan_records, before)

    def test_support_uses_current_material_and_does_not_apply_search_targets_as_hard(self):
        data = model({"TargetJackRegions": [1]})
        results = records(data, {0: FIRST})
        original = results.plan_records
        ValidateProjectResults().run(data, results)
        verdict = next(iter(results.current_validation["plans"].values()))
        self.assertEqual(verdict["state"], "passed", verdict)
        data.inventory = [{"Usage": "支撐", "Spec": "new", "Length": 6000, "Qty": 100}]
        data.material_specs.append({"Usage": "支撐", "Spec": "new"})
        data.struts[0]["material_spec"] = "new"
        ValidateProjectResults().run(data, results)
        verdict = next(iter(results.current_validation["plans"].values()))
        self.assertEqual(verdict["state"], "failed")
        self.assertIn("invalid_steel_length", {issue["code"] for issue in verdict["issues"]})
        self.assertEqual(results.plan_records, original)

    def test_unrelated_incomplete_member_does_not_hide_evaluable_waler(self):
        data = same_plane_project(walers=[{"WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 12200, "EndY": 0}],
                                  braces=[{"BraceID": "BAD"}])
        data.member_elevations["braces"].pop("BAD")
        results = ProjectResultModel()
        results.adopt_batch([{"member_kind": "waler", "member_id": "W1", "pieces": [("steel", 6000), ("steel", 6000), ("shim", 100)]}],
                            source="single-waler", event_id="first")
        ValidateProjectResults().run(data, results)
        verdict = next(iter(results.current_validation["plans"].values()))
        self.assertEqual(verdict["state"], "passed", verdict)
        self.assertTrue(any(issue["table"] == "braces" for issue in results.current_validation["combination"]["input_issues"]))
        with self.assertRaises(ValueError):
            SupportInputBuilder().build_all(data)

    def test_waler_fixed_tail_is_not_repaired_and_old_score_is_not_changed(self):
        data = same_plane_project(walers=[{"WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 12400, "EndY": 0}])
        results = ProjectResultModel()
        results.adopt_batch([{"member_kind": "waler", "member_id": "W1", "pieces": [("steel", 6000), ("steel", 6000), ("shim", 100)],
                             "calculation": {"score": 12345}}], source="single-waler", event_id="first")
        before = results.plan_records
        ValidateProjectResults().run(data, results)
        verdict = next(iter(results.current_validation["plans"].values()))
        self.assertIn("invalid_actual_gap", {issue["code"] for issue in verdict["issues"]})
        self.assertEqual(verdict["gap"], 300)
        self.assertEqual(results.plan_records, before)

    def test_waler_decimal_forbidden_point_and_clearance_equality(self):
        for station, expected in ((5700, "passed"), (5700.4, "failed")):
            with self.subTest(station=station):
                data = same_plane_project(walers=[{"WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 12000, "EndY": 0}],
                    struts=[{"StrutID": "S1", "StartX": 5000, "StartY": 0, "EndX": 5000, "EndY": 10000,
                             "FromWaler": "W1", "FromBraceToWalerEndLen": station - 5000}])
                results = ProjectResultModel()
                results.adopt_batch([{"member_kind": "waler", "member_id": "W1", "pieces": [("steel", 6000), ("steel", 6000)]}],
                                    source="single-waler", event_id="first")
                ValidateProjectResults().run(data, results)
                verdict = next(iter(results.current_validation["plans"].values()))
                self.assertEqual(verdict["state"], expected, verdict)

    def test_required_connection_unknown_never_publishes_waler_passed(self):
        data = same_plane_project(walers=[{"WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 12000, "EndY": 0}],
            struts=[{"StrutID": "S1", "StartX": 6000, "StartY": 0, "EndX": 6000, "EndY": 10000, "FromWaler": "W1"}])
        data.member_elevations["struts"].pop("S1")
        results = ProjectResultModel()
        results.adopt_batch([{"member_kind": "waler", "member_id": "W1", "pieces": [("steel", 6000), ("steel", 6000)]}],
                            source="single-waler", event_id="first")
        ValidateProjectResults().run(data, results)
        self.assertEqual(next(iter(results.current_validation["plans"].values()))["state"], "not_evaluable")

    def test_single_complete_unit_has_no_minimum_and_deleted_middle_is_reordered(self):
        data = model({})
        results = records(data, {0: FIRST})
        ValidateProjectResults().run(data, results)
        scope = results.current_validation["combination"]["scopes"][0]
        self.assertEqual(scope["state"], "passed")
        self.assertIsNone(scope["minimum_mm"])
        self.assertEqual(scope["boundaries"][0]["status"], "no_neighbor")
        data = model({}, {}, {})
        results = records(data, {0: FIRST, 2: SECOND})
        data.struts.pop(1)
        data.member_elevations["struts"].pop("S1")
        results.delete_member_history("support", "S1")
        ValidateProjectResults().run(data, results)
        scope = results.current_validation["combination"]["scopes"][0]
        self.assertEqual(scope["state"], "passed", scope)
        self.assertEqual([(b["first_unit_id"], b["second_unit_id"]) for b in scope["boundaries"]], [("S0", "S2")])

    def test_geometry_uncertainty_does_not_fabricate_zero_or_green(self):
        for change in ({"StartX": 12000, "EndX": 0}, {"StartY": 0.5, "EndY": 0.5},
                       {"EndX": math.sqrt(12000**2 - 3000**2), "EndY": 4000}):
            with self.subTest(change=change):
                data = model({}, change)
                results = records(data, {0: FIRST, 1: SECOND})
                ValidateProjectResults().run(data, results)
                scope = results.current_validation["combination"]["scopes"][0]
                self.assertEqual(scope["state"], "not_evaluable", scope)
                self.assertIsNone(scope["minimum_mm"])

    def test_different_zones_are_not_compared(self):
        data = model({}, {"Zoning": "other"})
        results = records(data, {0: FIRST, 1: FIRST})
        ValidateProjectResults().run(data, results)
        combo = results.current_validation["combination"]
        self.assertEqual(combo["state"], "passed", combo)
        self.assertTrue(all(scope["boundaries"][0]["status"] == "no_neighbor" for scope in combo["scopes"]))

    def test_unresolved_numeric_predicate_is_not_zero_distance_or_proven_invalid(self):
        data = model({}, {})
        results = records(data, {0: FIRST, 1: SECOND})
        unresolved = ProjectionNumericUnresolved(ProjectedPredicateResult(None, None, None, "indeterminate", 320, None))
        with patch.object(support, "evaluate_support_unit_pair", side_effect=unresolved):
            ValidateProjectResults().run(data, results)
        scope = results.current_validation["combination"]["scopes"][0]
        self.assertEqual(scope["state"], "not_evaluable")
        self.assertIsNone(scope["minimum_mm"])
        self.assertFalse(scope["issues"])

    def test_hidden_middle_history_is_not_used_to_complete_combination(self):
        data = model({}, {}, {})
        results = records(data, {0: FIRST, 1: FIRST, 2: SECOND})
        results.select_plan("support", "S1", None)
        ValidateProjectResults().run(data, results)
        combo = results.current_validation["combination"]
        self.assertEqual(combo["state"], "incomplete")
        self.assertEqual(len(results.current_validation["plans"]), 3)
        self.assertTrue(all(not boundary["comparisons"] for boundary in combo["scopes"][0]["boundaries"]))

    def test_unresolved_boundary_does_not_hide_later_known_spacing_failure(self):
        data = model({}, {}, {})
        results = records(data, {0: FIRST, 1: FIRST, 2: FIRST})
        evaluate = support.evaluate_support_unit_pair
        unresolved = ProjectionNumericUnresolved(ProjectedPredicateResult(None, None, None, "indeterminate", 320, None))
        def assess(first, second):
            if first.unit_id == "S0":
                raise unresolved
            return evaluate(first, second)
        with patch.object(support, "evaluate_support_unit_pair", side_effect=assess):
            ValidateProjectResults().run(data, results)
        combo = results.current_validation["combination"]
        scope = combo["scopes"][0]
        self.assertEqual(combo["state"], "failed")
        self.assertTrue(scope["not_evaluable_reasons"])
        self.assertIsNone(scope["minimum_mm"])
        self.assertEqual(len(scope["boundaries"]), 2)
        self.assertEqual(scope["boundaries"][0]["status"], "not_evaluable")
        self.assertEqual(scope["boundaries"][0]["comparisons"], [])
        self.assertTrue(scope["boundaries"][1]["comparisons"])
        self.assertEqual({issue["code"] for issue in combo["issues"]}, {"jack_spacing"})
        self.assertEqual({issue["facts"]["first_member_id"] for issue in combo["issues"]}, {"S1"})

    def test_world_projection_500_equality_and_499_9_across_different_local_regions(self):
        for shift, expected in ((0, "passed"), (-0.1, "failed")):
            with self.subTest(shift=shift):
                data = model({}, {"StartX": shift, "EndX": 12000 + shift, "ColumnPositions": "9000", "TargetJackRegions": [2]})
                results = records(data, {0: FIRST, 1: SECOND})
                ValidateProjectResults().run(data, results)
                scope = results.current_validation["combination"]["scopes"][0]
                self.assertEqual(scope["state"], expected, scope)
                self.assertAlmostEqual(scope["boundaries"][0]["comparisons"][0]["distance"], 500 + shift)

    def test_missing_middle_is_incomplete_and_never_bridges_a_c(self):
        data = model({}, {}, {})
        results = records(data, {0: FIRST, 2: FIRST})
        ValidateProjectResults().run(data, results)
        combo = results.current_validation["combination"]
        self.assertEqual(combo["state"], "incomplete", combo)
        scope = combo["scopes"][0]
        self.assertEqual(scope["missing_members"], ["S1"])
        self.assertEqual(len(scope["boundaries"]), 2)
        self.assertTrue(all(boundary["status"] == "incomplete" and not boundary["comparisons"] for boundary in scope["boundaries"]))
        self.assertIsNone(scope["minimum_mm"])

    def test_missing_and_known_spacing_failure_are_both_retained(self):
        data = model({}, {}, {}, {})
        results = records(data, {0: FIRST, 2: FIRST, 3: FIRST})
        ValidateProjectResults().run(data, results)
        combo = results.current_validation["combination"]
        self.assertEqual(combo["state"], "failed")
        self.assertEqual(combo["missing_members"], [{"member_kind": "support", "member_id": "S1"}])
        self.assertIn("jack_spacing", {issue["code"] for issue in combo["issues"]})
        self.assertIsNone(combo["scopes"][0]["minimum_mm"])

    def test_shared_external_comparison_covers_every_physical_jack_pair(self):
        data = model({"SharedLayoutGroup": "G", "JackCount": 2, "TargetJackRegions": [1, 1]},
                     {"SharedLayoutGroup": "G", "JackCount": 2, "TargetJackRegions": [1, 1]},
                     {"JackCount": 2, "TargetJackRegions": [1, 1]})
        pieces = [("steel", 3500), ("jack", 600), ("steel", 3500), ("jack", 600), ("shim", 300), ("steel", 3500)]
        results = records(data, {0: pieces, 1: pieces, 2: pieces})
        ValidateProjectResults().run(data, results)
        boundary = results.current_validation["combination"]["scopes"][0]["boundaries"][0]
        self.assertEqual(len(boundary["comparisons"]), 8)
        self.assertEqual({pair["first_member_id"] for pair in boundary["comparisons"]}, {"S0", "S1"})
        self.assertTrue(all(pair["second_member_id"] == "S2" for pair in boundary["comparisons"]))

    def test_unexpected_evaluator_error_does_not_publish_partial_green(self):
        data = model({}, {})
        results = records(data, {0: FIRST, 1: SECOND})
        before = copy.deepcopy(results)
        with patch.object(support, "evaluate_single_support", side_effect=TypeError("software error")):
            with self.assertRaises(TypeError):
                ValidateProjectResults().run(data, results)
        self.assertEqual(results, before)


if __name__ == "__main__":
    unittest.main()
