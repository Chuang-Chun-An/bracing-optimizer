"""Checked-context selection is separate from full-zone adjacency."""
import copy
import unittest
from dataclasses import replace

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.single_support_input import (
    SingleSupportInputBuilder, SupportSourceSelectionRequired,
)
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from tests.test_support_common_regions import model


def result_model(data, hidden=(), missing=()):
    zone = SupportInputBuilder().build_geometry_zone(data, "Z")
    plans = [support.evaluate_single_support(config, [
        ("steel", 4000), ("jack", 600), ("steel", 7000),
    ]) for config in zone.configs if config.support_id not in missing]
    results = ProjectResultModel({"Z": {
        "type": "support", "result": support.GlobalSolution(plans, 0, False), "visible": True,
        "support_visibility": {plan.support_id: plan.support_id not in hidden for plan in plans},
    }})
    return results


class SingleSupportInputTests(unittest.TestCase):
    def build(self, data, results, identifier="S0", source="Z"):
        return SingleSupportInputBuilder().build(data, results, identifier, source)

    def test_hidden_unit_is_skipped_and_only_nearest_checked_unit_is_selected(self):
        data = model({}, {}, {}, {})
        results = result_model(data, hidden=("S1",))
        request = self.build(data, results)
        self.assertIsNone(request.neighbors[0].unit)
        self.assertEqual(request.neighbors[1].member_ids, ("S2",))
        self.assertEqual(request.neighbors[1].sources, (("Z", "S2"),))
        self.assertEqual([(p.first_unit_id, p.second_unit_id) for p in request.zone.adjacency_contract.pairs],
                         [("S0", "S1"), ("S1", "S2"), ("S2", "S3")])

    def test_two_sides_and_no_external_checked_units(self):
        data = model({}, {}, {})
        results = result_model(data)
        request = self.build(data, results, "S1")
        self.assertEqual([neighbor.member_ids for neighbor in request.neighbors], [("S0",), ("S2",)])
        results = result_model(data, hidden=("S0", "S1", "S2"))
        self.assertTrue(all(n.unit is None for n in self.build(data, results, "S1").neighbors))

    def test_target_can_be_missing_or_unchecked_and_other_zone_is_excluded(self):
        data = model({}, {}, {"Zoning": "Other"})
        # Only current-zone results form the continuation container.
        scoped = model({}, {})
        results = result_model(scoped, hidden=("S1",), missing=("S0",))
        request = self.build(data, results)
        self.assertEqual(request.target.member_ids, ("S0",))
        self.assertTrue(all(n.unit is None for n in request.neighbors))
        self.assertEqual(len(request.zone.units), 2)

    def test_multiple_containers_require_explicit_selection(self):
        data = model({}, {})
        results = result_model(data)
        results.result_items["Alternative"] = copy.deepcopy(results.result_items["Z"])
        results.result_items["Alternative"]["support_visibility"] = {"S0": False, "S1": False}
        with self.assertRaises(SupportSourceSelectionRequired) as caught:
            SingleSupportInputBuilder().build(data, results, "S0")
        self.assertEqual(caught.exception.result_ids, ("Alternative", "Z"))
        request = self.build(data, results)
        self.assertEqual(request.result_id, "Z")

    def test_nearest_duplicate_checked_sources_block_but_far_duplicates_do_not(self):
        data = model({}, {}, {})
        results = result_model(data)
        extra = copy.deepcopy(results.result_items["Z"])
        extra["support_visibility"] = {"S0": False, "S1": True, "S2": False}
        results.result_items["Other result"] = extra
        with self.assertRaisesRegex(ValueError, "S1.*勾選多個"):
            self.build(data, results)
        extra["support_visibility"] = {"S0": False, "S1": False, "S2": True}
        self.assertEqual(self.build(data, results).neighbors[1].member_ids, ("S1",))

    def test_checkbox_fallback_is_exact_and_query_does_not_choose_a_source(self):
        data = model({}, {})
        results = result_model(data)
        item = results.result_items["Z"]
        item["visible"] = False
        item["support_visibility"] = {"S1": True}
        self.assertFalse(results.support_plan_visible(item, "S0"))
        self.assertTrue(results.support_plan_visible(item, "S1"))
        self.assertEqual(results.visible_support_sources(("S0", "S1"))["S0"], ())
        del item["support_visibility"]
        self.assertFalse(results.support_plan_visible(item, "S1"))
        item["visible"] = True
        self.assertTrue(results.support_plan_visible(item, "S1"))

    def test_shared_target_is_whole_but_neighbor_only_projects_checked_lane(self):
        data = model({}, {"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"})
        results = result_model(data, hidden=("S1",))
        request = self.build(data, results)
        self.assertEqual(request.neighbors[1].unit.unit_id, "G")
        self.assertEqual(request.neighbors[1].member_ids, ("S2",))
        self.assertEqual({f.member_id for f in request.neighbors[1].unit.comparison_facts}, {"S2"})
        target = self.build(data, results, "S1")
        self.assertEqual(target.target.member_ids, ("S1", "S2"))
        self.assertTrue(target.target.require_shared_layout)

    def test_inconsistent_checked_shared_layout_is_rejected(self):
        data = model({}, {"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"})
        results = result_model(data)
        cfg = SupportInputBuilder().build_one(data, "S2")
        results.result_items["Z"]["result"].plans[2] = support.evaluate_single_support(cfg, [
            ("steel", 6000), ("jack", 600), ("steel", 5000),
        ])
        with self.assertRaisesRegex(ValueError, "不一致"):
            self.build(data, results)

    def test_zero_jack_stops_at_nearest_checked_unit_and_bad_facts_are_rejected(self):
        data = model({}, {}, {})
        results = result_model(data)
        cfg = SupportInputBuilder().build_one(data, "S1")
        results.result_items["Z"]["result"].plans[1] = support.evaluate_single_support(cfg, [("steel", 12000)])
        request = self.build(data, results)
        self.assertEqual(request.neighbors[1].member_ids, ("S1",))
        self.assertEqual(request.neighbors[1].unit.comparison_facts, ())
        plan = result_model(data).result_items["Z"]["result"].plans[1]
        plan.jack_placements = (replace(plan.jack_placements[0], center=float("nan")),)
        results.result_items["Z"]["result"].plans[1] = plan
        with self.assertRaisesRegex(ValueError, "不一致"):
            self.build(data, results)

    def test_row_reordering_does_not_change_context_and_no_result_is_rejected(self):
        data = model({}, {}, {})
        results = result_model(data, hidden=("S1",))
        before_data = data.to_case_data()
        before_results = copy.deepcopy(results.result_items)
        first = self.build(data, results)
        data.struts.reverse()
        second = self.build(data, results)
        self.assertEqual(first.baseline, second.baseline)
        self.assertEqual(results.result_items, before_results)
        data.struts.reverse()
        self.assertEqual(data.to_case_data(), before_data)
        with self.assertRaisesRegex(ValueError, "沒有可接續"):
            self.build(data, ProjectResultModel())
        data.struts[0]["Zoning"] = ""
        with self.assertRaisesRegex(ValueError, "先指定"):
            self.build(data, results)
