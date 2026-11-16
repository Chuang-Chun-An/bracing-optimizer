from copy import deepcopy
from dataclasses import replace
import json
from types import SimpleNamespace
import unittest

from bracing_optimizer.application.optimize_waler import OptimizeWaler, GLOBAL_FINAL_POPULATION
from bracing_optimizer.application.optimize_waler_pair import (
    build_waler_pair_input, OptimizeWalerPair, OptimizeWalerPairRequest,
)
from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from tests.test_double_waler_groups import paired_project


def request(*, difference=0., length=20000., shift=0.):
    data = paired_project(difference, shift)
    for row in data.walers:
        row["material_spec"] = ""
        row["EndX"] += length - 20000.
    return OptimizeWalerPairRequest(build_waler_pair_input(data, "W1"), MaterialRatioTargets.normalized(20, 50, 30))


class OptimizeWalerPairTests(unittest.TestCase):
    def test_either_member_opens_same_snapshot_and_own_world_origin_is_retained(self):
        data = paired_project(5., shift=12345.)
        self.assertEqual(build_waler_pair_input(data, "W1"), build_waler_pair_input(data, "W2"))
        context = build_waler_pair_input(data, "W1")
        self.assertEqual(context.inputs[1].start_point, (12345., 414.))

    def test_same_order_joints_and_tail_with_own_gap_includes_five_mm_difference(self):
        req = request(difference=5., shift=111.)
        candidate = OptimizeWalerPair().evaluate_order(req, (6000, 8000, 6000))
        self.assertIsNotNone(candidate)
        a, b = candidate.plans
        self.assertEqual(a["segments"], b["segments"])
        self.assertEqual(a["joints"], [6000, 14000])
        self.assertEqual(a["joints"], b["joints"])
        self.assertEqual((a["tail_adjustment"], b["tail_adjustment"]), (0, 0))
        self.assertEqual((a["gap"], b["gap"]), (0, 5))
        self.assertEqual(candidate.link["member_ids"], ["W1", "W2"])

    def test_crossing_tail_resolver_boundary_is_rejected_even_if_both_individually_legal(self):
        req = request(length=20150., difference=5.)
        self.assertIsNone(OptimizeWalerPair().evaluate_order(req, (6000, 8000, 6000)))

    def test_canonical_tail_remains_after_ordered_steel_on_both_own_axes(self):
        req = request(length=20200., difference=5.)
        candidate = OptimizeWalerPair().evaluate_order(req, (6000, 8000, 6000))
        self.assertIsNotNone(candidate)
        a, b = candidate.plans
        self.assertEqual((a["pieces"][-1], b["pieces"][-1]), (["shim", 100], ["shim", 100]))
        self.assertEqual((a["gap"], b["gap"]), (100, 105))

    def test_fractional_forbidden_point_is_independent_and_not_unioned_or_mutated(self):
        req = request()
        inputs = json.loads(req.input.inputs_json)
        inputs[0]["forbidden_points"] = [5700.4]
        req = replace(req, input=replace(req.input, inputs_json=json.dumps(inputs)))
        before = deepcopy(req.input.inputs)
        self.assertIsNone(OptimizeWalerPair().evaluate_order(req, (6000, 8000, 6000)))
        self.assertEqual(req.input.inputs, before)
        self.assertEqual(req.input.inputs[1].forbidden_points, ())
        inputs[0]["forbidden_points"] = [5700.]
        req = replace(req, input=replace(req.input, inputs_json=json.dumps(inputs)))
        self.assertIsNotNone(OptimizeWalerPair().evaluate_order(req, (6000, 8000, 6000)))

    def test_full_retained_population_is_filtered_before_single_top_five(self):
        req = request()
        inputs = json.loads(req.input.inputs_json)
        inputs[0]["forbidden_points"] = [5700.4]
        req = replace(req, input=replace(req.input, candidate_source_id="W2", inputs_json=json.dumps(inputs)))
        orders = [(6000, value, 14000-value) for value in (5000, 5500, 6000, 6500, 7000)] + [(8000, 8000, 4000)]
        observed = []

        class RetainedOptimizer(OptimizeWaler):
            def execute(self, request, **kwargs):
                observed.append(kwargs["retention_profile"])
                return SimpleNamespace(solutions=tuple({"segments": order, "valid": True} for order in orders),
                                       config=self._build_config(request))

        result = OptimizeWalerPair(RetainedOptimizer).execute(req)
        self.assertEqual(observed, [GLOBAL_FINAL_POPULATION])
        self.assertEqual(len(result.candidates), 1)
        self.assertEqual(result.candidates[0].plans[0]["segments"], [8000, 8000, 4000])

    def test_input_and_candidate_decoded_views_cannot_mutate_snapshot(self):
        req = request()
        view = req.input.inputs
        view[0].stock_items[0]["qty"] = 0
        self.assertEqual(req.input.inputs[0].stock_items[0]["qty"], 99)
        candidate = OptimizeWalerPair().evaluate_order(req, (6000, 8000, 6000))
        signature = candidate.candidate_id
        candidate.plans[0]["segments"].reverse()
        self.assertEqual(candidate.candidate_id, signature)

    def test_cache_key_includes_both_current_formal_directions_and_own_fractional_stations(self):
        req = request()
        optimizer = OptimizeWalerPair()
        first = optimizer.build_cache_key(req)
        inputs = json.loads(req.input.inputs_json)
        inputs[1]["forbidden_points"] = [5700.4]
        changed = replace(req, input=replace(req.input, inputs_json=json.dumps(inputs)))
        self.assertNotEqual(first, optimizer.build_cache_key(changed))
        inputs[1]["start_point"], inputs[1]["end_point"] = inputs[1]["end_point"], inputs[1]["start_point"]
        changed = replace(req, input=replace(req.input, inputs_json=json.dumps(inputs)))
        self.assertNotEqual(first, optimizer.build_cache_key(changed))


if __name__ == "__main__":
    unittest.main()
