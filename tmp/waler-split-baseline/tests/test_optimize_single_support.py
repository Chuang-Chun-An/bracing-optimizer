import contextlib
import copy
import io
import unittest
from dataclasses import replace
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.algorithms.cancellation import CancellationSource, SolverCancelled
from bracing_optimizer.application.optimize_single_support import (
    OptimizeSingleSupport, check_single_support_candidate, preflight_single_support,
)
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder, FixedSupportNeighbor
from bracing_optimizer.application.support_candidate_pool import load_support_candidate_pool
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved, ProjectedPredicateResult
from tests.support_comparison_fixtures import declared_unit
from tests.test_single_support_input import model, result_model


class OptimizeSingleSupportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = model({})
        request = SingleSupportInputBuilder().build(data, result_model(data), "S0")
        cls.config = request.target.configs[0]
        with contextlib.redirect_stdout(io.StringIO()):
            cls.pool = support.generate_single_support_candidates(cls.config)
        assert len(cls.pool) >= 5

    def request(self, data=None, results=None, identifier="S0"):
        data = data or model({})
        return SingleSupportInputBuilder().build(data, results or result_model(data), identifier, "Z")

    def execute_pool(self, request, pool):
        with patch("bracing_optimizer.application.optimize_single_support.load_support_candidate_pool",
                   return_value=(copy.deepcopy(pool), {})) as load:
            result = OptimizeSingleSupport({}).execute(request)
        self.assertEqual(load.call_count, len(request.target.configs))
        return result

    def test_display_mapping_does_not_change_candidates_counts_cache_or_ordered_pair_evidence(self):
        data = model({}, {}, {})
        request = self.request(data, result_model(data), "S1")
        original = copy.deepcopy(request)
        before = self.execute_pool(request, self.pool)
        changed = replace(request, neighbor_display_order=tuple(reversed(request.neighbor_display_order)))
        after = self.execute_pool(changed, self.pool)
        self.assertTrue(before.candidates)
        self.assertEqual(before.candidates, after.candidates)
        self.assertEqual(before.counts, after.counts)
        self.assertEqual(before.candidate_cache_updates, after.candidate_cache_updates)
        self.assertEqual(request, original)
        self.assertEqual(request.baseline, changed.baseline)
        self.assertTrue(any(check.comparisons for c in before.candidates for check in c.checks))

    def test_real_pool_matches_original_phase1_and_cache_updates_remain_staged(self):
        request = self.request()
        cache = {("unrelated",): ["preserve"]}
        before = copy.deepcopy(cache)
        with contextlib.redirect_stdout(io.StringIO()):
            result = OptimizeSingleSupport(cache).execute(request)
        expected = sorted(self.pool, key=lambda plan: (plan.score, support.shared_layout_signature(plan)))[:5]
        self.assertEqual([candidate.signature for candidate in result.candidates],
                         [support.shared_layout_signature(plan) for plan in expected])
        self.assertEqual(cache, before)
        self.assertEqual(result.counts.retained_by_member, (("S0", len(self.pool)),))
        self.assertTrue(result.candidate_cache_updates)
        warmed = dict(cache, **{})
        warmed.update(result.candidate_cache_updates)
        before = copy.deepcopy(warmed)
        with patch.object(support, "generate_single_support_candidates", side_effect=AssertionError("cache miss")):
            repeated = OptimizeSingleSupport(warmed).execute(request)
        self.assertEqual(warmed, before)
        self.assertEqual([c.signature for c in result.candidates], [c.signature for c in repeated.candidates])

    def test_initial_calculation_uses_original_pool_without_phase2_or_side_effects(self):
        data = model({})
        results = ProjectResultModel()
        request = SingleSupportInputBuilder().build(data, results, "S0")
        cache = {}
        before = copy.deepcopy(results.__dict__)
        with patch.object(support, "build_global_solution", side_effect=AssertionError("unexpected Phase 2")), \
                contextlib.redirect_stdout(io.StringIO()):
            searched = OptimizeSingleSupport(cache).execute(request)
        expected = sorted(self.pool, key=lambda plan: (plan.score, support.shared_layout_signature(plan)))[:5]
        self.assertEqual([candidate.signature for candidate in searched.candidates],
                         [support.shared_layout_signature(plan) for plan in expected])
        self.assertTrue(all(check.status == "no_neighbor" for candidate in searched.candidates for check in candidate.checks))
        self.assertTrue(all(candidate.minimum_distance is None for candidate in searched.candidates))
        self.assertEqual(results.__dict__, before)
        self.assertEqual(cache, {})

    def test_ordering_deduplicates_full_order_and_accepts_original(self):
        request = self.request()
        pool = copy.deepcopy(self.pool[:7])
        for plan in pool:
            plan.score = 123
        result = self.execute_pool(request, list(reversed(pool)) + pool[:2])
        self.assertEqual(result.counts.retained_count, 9)
        self.assertEqual(result.counts.unique_feasible_count, 7)
        self.assertEqual(len(result.candidates), 5)
        self.assertEqual([c.signature for c in result.candidates],
                         sorted(support.shared_layout_signature(p) for p in pool)[:5])

    def test_exactly_zero_one_three_and_five_options_without_expansion(self):
        for number in (0, 1, 3, 5):
            with self.subTest(number=number):
                result = self.execute_pool(self.request(), self.pool[:number])
                self.assertEqual(len(result.candidates), number)
                if not number:
                    self.assertIn("本輪搜尋未找到", result.message)

    def test_retention_precedes_neighbor_filter_and_does_not_read_candidate_101(self):
        data = model({}, {})
        results = result_model(data)
        first = self.pool[0]
        second = next(p for p in self.pool if abs(p.jack_placements[0].center-first.jack_placements[0].center) >= 500)
        config = support.SupportConfig(**{**vars(self.config), "support_id": "S1"})
        results.result_items["Z"]["result"].plans[1] = support.evaluate_single_support(config, first.pieces)
        request = self.request(data, results)
        result = self.execute_pool(request, [first]*100 + [second])
        self.assertEqual(result.counts.retained_count, 100)
        self.assertEqual(result.counts.spacing_rejected_count, 1)
        self.assertFalse(result.candidates)
        self.assertIn("投影間距", result.message)

    def test_local_targets_and_invalid_fallback_are_not_accepted(self):
        bad = replace(self.pool[0], valid=False, reason="invalid")
        result = self.execute_pool(self.request(), [bad])
        self.assertEqual(result.counts.invalid_candidate_count, 1)
        self.assertFalse(result.candidates)

    def test_shared_intersection_and_anchor_lane_score(self):
        data = model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G", "EndX": 12004})
        request = self.request(data, result_model(data), "S1")
        first = copy.deepcopy(self.pool[:3])
        second = copy.deepcopy(self.pool[:2])
        for plans in (first, second):
            for plan in plans:
                plan.shared_layout_group = "G"
        first[0].score, first[1].score = 1, 100
        second[0].score, second[1].score = 100, 1
        with patch("bracing_optimizer.application.optimize_single_support.load_support_candidate_pool",
                   side_effect=[(first, {}), (second, {})]):
            result = OptimizeSingleSupport({}).execute(request)
        self.assertEqual(result.counts.shared_layout_count, 2)
        self.assertEqual(result.candidates[0].signature, support.shared_layout_signature(second[1]))
        self.assertEqual(result.candidates[0].unit.member_ids, ("S0", "S1"))

    def test_target_preflight_runs_before_cache_but_neighbor_targets_are_not_gates(self):
        data = model({}, {"TargetJackRegions": [99]})
        request = self.request(data, result_model(data))
        self.assertTrue(self.execute_pool(request, self.pool).candidates)
        data.struts[0]["TargetJackRegions"] = [99]
        request = self.request(data, result_model(data))
        with patch("bracing_optimizer.application.optimize_single_support.load_support_candidate_pool") as load:
            with self.assertRaisesRegex(ValueError, "不可達"):
                OptimizeSingleSupport({}).execute(request)
        load.assert_not_called()

    def test_required_preflight_and_cancelled_operation_never_commit_cache(self):
        data = model({"RequiredJoints": [{"position": 4780, "jack_side": "any"},
                                        {"position": None, "jack_side": "any"},
                                        {"position": None, "jack_side": "any"}]})
        request = self.request(data, result_model(data))
        cache = {("original",): ["untouched"]}
        with patch("bracing_optimizer.application.optimize_single_support.load_support_candidate_pool") as load:
            with self.assertRaises(ValueError):
                OptimizeSingleSupport(cache).execute(request)
        load.assert_not_called()
        source = CancellationSource()
        source.cancel()
        with self.assertRaises(SolverCancelled):
            OptimizeSingleSupport(cache).execute(self.request(), cancellation_token=source.token)
        self.assertEqual(cache, {("original",): ["untouched"]})

    def test_direct_direction_preflight_blocks_warm_cache_for_target_and_partner(self):
        from bracing_optimizer.domain.support_required_joints import RequiredJointSetting
        for shared in (False, True):
            with self.subTest(shared=shared):
                row = dict(EndX=21300, ColumnPositions="7700,13600", TargetJackRegions=[2],
                           SharedLayoutGroup="G" if shared else "")
                data = model(row, row) if shared else model(row)
                request = self.request(data, result_model(data))
                configs = list(request.target.configs)
                configs[-1] = replace(configs[-1], required_joints=(
                    RequiredJointSetting(), RequiredJointSetting(), RequiredJointSetting(5000, "inside")))
                request = replace(request, target=replace(request.target, configs=tuple(configs)))
                before = copy.deepcopy(request)
                cache = {"warm": ["preserve"]}
                with patch("bracing_optimizer.application.optimize_single_support.load_support_candidate_pool") as pool:
                    for call in (lambda: preflight_single_support(request),
                                 lambda: OptimizeSingleSupport(cache).execute(request)):
                        with self.assertRaisesRegex(ValueError, configs[-1].support_id + "：斷點 3"):
                            call()
                pool.assert_not_called()
                self.assertEqual(cache, {"warm": ["preserve"]})
                self.assertEqual(request, before)

    def test_numeric_unresolved_is_an_operation_failure_not_zero_options(self):
        request = self.request(model({}, {}))
        unresolved = ProjectionNumericUnresolved(ProjectedPredicateResult(None, None, None, "indeterminate", 320, None))
        cache = {}
        with patch("bracing_optimizer.application.optimize_single_support.load_support_candidate_pool",
                   return_value=(self.pool, {})), patch.object(support, "compare_projected_spacing", side_effect=unresolved):
            with self.assertRaises(ProjectionNumericUnresolved):
                OptimizeSingleSupport(cache).execute(request)
        self.assertEqual(cache, {})


class SingleSupportPairTests(unittest.TestCase):
    @staticmethod
    def unit(name, centers, members=None):
        members = members or (name,)
        plans = tuple(support.SupportPlan(member, [], [], 0,
            tuple(support.JackPlacement(i, center, i+1) for i, center in enumerate(centers)), 0, True)
            for member in members)
        return declared_unit(support.SupportUnitCandidate(name, members, plans, plans[0].jack_placements))

    def test_certified_threshold_and_all_physical_pairs_without_region_filter(self):
        request = SingleSupportInputBuilder().build(model({}), result_model(model({})), "S0")
        target = self.unit("S0", [1000])
        for gap, valid in ((499.9, False), (500, True), (500.1, True)):
            neighbor = FixedSupportNeighbor("後側", self.unit("N", [1000+gap]), (("Z", "N"),))
            report = check_single_support_candidate(replace(request, neighbors=(neighbor,)), target)
            self.assertEqual(report.checks[0].valid, valid)
            self.assertAlmostEqual(report.minimum_distance, gap)
        target = self.unit("G", [1000, 3000], ("S0", "Partner"))
        neighbor = FixedSupportNeighbor("後側", self.unit("N", [1500, 3500]))
        report = check_single_support_candidate(replace(request, neighbors=(neighbor,)), target)
        self.assertEqual(len(report.checks[0].comparisons), 8)
        self.assertTrue(report.checks[0].valid)

    def test_empty_neighbor_is_not_the_same_as_no_neighbor(self):
        request = SingleSupportInputBuilder().build(model({}), result_model(model({})), "S0")
        target = self.unit("S0", [1000])
        neighbors = (FixedSupportNeighbor("前側", None), FixedSupportNeighbor("後側", self.unit("N", [])))
        report = check_single_support_candidate(replace(request, neighbors=neighbors), target)
        self.assertEqual([c.status for c in report.checks], ["no_neighbor", "no_actual_jack_pairs"])
        self.assertIsNone(report.minimum_distance)
