"""Checked-context selection is separate from full-zone adjacency."""
import copy
import math
import unittest
from dataclasses import replace

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.single_support_input import (
    SingleSupportInputBuilder, SupportSourceSelectionRequired, support_neighbor_display_order,
)
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder
from tests.test_support_common_regions import model
from bracing_optimizer.domain.support_adjacency import NUMERIC_EPSILON


def y1a_geometry():
    """Explicit same-zone geometry, independent of any saved or live Project selection."""
    return model(*(dict(StrutID=f"S{i+1}", StartX=x, EndX=x,
                        StartY=-724846, EndY=-703546)
                   for i, x in enumerate((341788, 351288, 357288))))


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

    def test_display_direction_covers_axes_slopes_and_inclusive_zero_tolerance(self):
        normal, reverse = ("前側", "後側"), ("後側", "前側")
        for direction, expected in (
            ((1, 0), normal), ((-1, 0), reverse), ((0, 1), normal), ((0, -1), reverse),
            ((.6, .8), normal), ((.6, -.8), normal), ((-.6, .8), reverse), ((-.6, -.8), reverse),
            ((NUMERIC_EPSILON, -1), reverse), ((-NUMERIC_EPSILON, 1), normal),
            ((NUMERIC_EPSILON * 1.01, -1), normal), ((-NUMERIC_EPSILON * 1.01, 1), reverse),
            ((NUMERIC_EPSILON * .99, -1), reverse), ((-NUMERIC_EPSILON * .99, 1), normal),
        ):
            with self.subTest(direction=direction):
                self.assertEqual(support_neighbor_display_order(direction), expected)

    def test_y1a_display_order_keeps_original_neighbors_baseline_and_geometry(self):
        data = y1a_geometry()
        results = result_model(data)
        before = copy.deepcopy((data.to_case_data(), results.__dict__))
        request = self.build(data, results, "S1")
        self.assertEqual(request.neighbor_display_order, ("後側", "前側"))
        self.assertEqual([unit.unit_id for unit in request.zone.units], ["S3", "S2", "S1"])
        self.assertEqual([n.member_ids for n in request.neighbors], [("S2",), ()])
        self.assertEqual(request.baseline, replace(request, neighbor_display_order=("前側", "後側")).baseline)
        self.assertEqual((data.to_case_data(), results.__dict__), before)
        middle = self.build(data, results, "S2")
        self.assertEqual([n.member_ids for n in middle.neighbors], [("S3",), ("S1",)])
        self.assertEqual(middle.neighbor_display_order, ("後側", "前側"))

    def test_display_keeps_checked_selection_for_shared_hidden_and_zero_jack_neighbors(self):
        data = y1a_geometry()
        results = result_model(data, hidden=("S2",))
        request = self.build(data, results, "S1")
        self.assertEqual(request.neighbors[0].member_ids, ("S3",))
        data.struts[1]["SharedLayoutGroup"] = data.struts[2]["SharedLayoutGroup"] = "G"
        request = self.build(data, result_model(data, hidden=("S2",)), "S1")
        self.assertEqual(request.neighbors[0].member_ids, ("S3",))
        self.assertEqual({f.member_id for f in request.neighbors[0].unit.comparison_facts}, {"S3"})
        data = y1a_geometry()
        results = result_model(data)
        cfg = SupportInputBuilder().build_one(data, "S2")
        results.result_items["Z"]["result"].plans[1] = support.evaluate_single_support(cfg, [("steel", 10000)])
        request = self.build(data, results, "S1")
        self.assertEqual(request.neighbors[0].member_ids, ("S2",))
        self.assertEqual(request.neighbors[0].unit.comparison_facts, ())

    def test_display_direction_is_geometry_based_with_offsets_reorder_renaming_and_reversal(self):
        for angle in (0, 30, -30, 90):
            with self.subTest(angle=angle):
                a = math.radians(angle)
                dx, dy = math.cos(a), math.sin(a)
                rows = []
                for i in range(3):
                    # Longitudinal offsets must not be replaced by an X-only sort.
                    offset = (2-i) * 20000
                    x, y = -dy*i*2000 + dx*offset, dx*i*2000 + dy*offset
                    rows.append(dict(StartX=x, StartY=y, EndX=x+dx*12000, EndY=y+dy*12000))
                data = model(*rows)
                first = self.build(data, result_model(data), "S1")
                data.struts.reverse()
                reordered = self.build(data, result_model(data), "S1")
                self.assertEqual(first.neighbors, reordered.neighbors)
                self.assertEqual(first.neighbor_display_order, reordered.neighbor_display_order)
                self.assertEqual(first.baseline, reordered.baseline)
                for row in data.struts:
                    row["StartX"], row["EndX"] = row["EndX"], row["StartX"]
                    row["StartY"], row["EndY"] = row["EndY"], row["StartY"]
                reversed_request = self.build(data, result_model(data), "S1")
                self.assertEqual(first.neighbor_display_order, reversed_request.neighbor_display_order)
                self.assertEqual([n.member_ids for n in first.neighbors],
                                 [n.member_ids for n in reversed_request.neighbors])
                renamed_data = model(*(dict(row, StrutID={"S0": "ZZ", "S1": "MM", "S2": "AA"}[row["StrutID"]])
                                       for row in data.struts))
                renamed = self.build(renamed_data, result_model(renamed_data), "MM")
                self.assertEqual(first.neighbor_display_order, renamed.neighbor_display_order)
                self.assertEqual([n.member_ids for n in renamed.neighbors], [("ZZ",), ("AA",)])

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

    def test_row_reordering_does_not_change_context_and_unzoned_is_rejected(self):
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
        data.struts[0]["Zoning"] = ""
        with self.assertRaisesRegex(ValueError, "先指定"):
            self.build(data, results)

    def test_initial_request_is_read_only_for_ordinary_and_shared_units(self):
        for data in (model({}, {}, {}), model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"})):
            results = ProjectResultModel()
            before = copy.deepcopy((data.to_case_data(), results.__dict__))
            request = SingleSupportInputBuilder().build(data, results, "S0")
            self.assertTrue(request.is_initial)
            self.assertIsNone(request.source_result_id)
            self.assertEqual(request.result_id, "Z")
            self.assertEqual(len(request.target.member_ids), 2 if len(data.struts) == 2 else 1)
            self.assertTrue(all(neighbor.unit is None for neighbor in request.neighbors))
            self.assertEqual(before, (data.to_case_data(), results.__dict__))

    def test_initial_identity_avoids_unrelated_results_and_existing_source_is_required(self):
        data = model({})
        results = ProjectResultModel({"Z": {"type": "other", "result": {"note": "keep"}}})
        before = copy.deepcopy(results.__dict__)
        request = SingleSupportInputBuilder().build(data, results, "S0")
        self.assertNotEqual(request.result_id, "Z")
        self.assertEqual(request.baseline, SingleSupportInputBuilder().build(data, results, "S0").baseline)
        self.assertEqual(results.__dict__, before)
        with self.assertRaisesRegex(ValueError, "已移除"):
            SingleSupportInputBuilder().build(data, results, "S0", "missing")
        saved = result_model(data, hidden=("S0",))
        self.assertEqual(SingleSupportInputBuilder().build(data, saved, "S0").source_result_id, "Z")

    def test_malformed_related_result_is_not_treated_as_initial(self):
        data = model({})
        for result in (None, support.GlobalSolution([], 0, False)):
            results = ProjectResultModel({"old": {"type": "support", "result": result,
                                                  "lifecycle": {"scope_key": "Z"}}})
            with self.assertRaisesRegex(ValueError, "無法解析"):
                SingleSupportInputBuilder().build(data, results, "S0")

    def test_other_zone_results_do_not_prevent_initial_calculation(self):
        data = model({}, {"Zoning": "Other"})
        results = result_model(data)
        results.result_items["Z"]["result"].plans = [results.result_items["Z"]["result"].plans[0]]
        request = SingleSupportInputBuilder().build(data, results, "S1")
        self.assertTrue(request.is_initial)
        self.assertEqual(request.zoning, "Other")
