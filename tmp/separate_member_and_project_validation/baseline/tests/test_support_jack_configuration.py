from tests.elevation_fixtures import same_plane_project
import unittest
import copy
from unittest.mock import patch

from bracing_optimizer.application.project_data import (
    ProjectDataModel,
    TABLE_COLUMNS,
    stage_support_jack_configuration,
)
from bracing_optimizer.application.project_mapper import ProjectDomainMappingError
from bracing_optimizer.application.solver_input_builder import (
    SolverInputBuildError,
    SupportInputBuilder,
)
from bracing_optimizer.domain.support_adjacency import ZONING_DIRECTION_INCONSISTENT
from bracing_optimizer.algorithms import support

from bracing_optimizer.domain.support_jack_configuration import (
    canonical_jack_regions,
)


class JackConfigurationContractTests(unittest.TestCase):
    def test_complete_draft_is_canonicalized_without_losing_multiplicity(self):
        self.assertEqual(canonical_jack_regions(1, [2]), (2,))
        self.assertEqual(canonical_jack_regions(2, [4, 2]), (2, 4))
        self.assertEqual(canonical_jack_regions(2, [2, 2]), (2, 2))

    def test_storage_requires_canonical_order(self):
        with self.assertRaisesRegex(ValueError, "排序"):
            canonical_jack_regions(2, [4, 2], require_canonical=True)
        self.assertEqual(
            canonical_jack_regions(2, [2, 2], require_canonical=True),
            (2, 2),
        )

    def test_count_is_a_supported_true_integer(self):
        for count in (0, 3, True, False, 1.0, "1", None):
            with self.subTest(count=count), self.assertRaises(ValueError):
                canonical_jack_regions(count, [2])

    def test_regions_must_be_complete_true_positive_integers(self):
        for regions in ([], [2], [2, 3, 4], [2, 0], [2, -1], [2, True],
                        [2, 3.0], [2, "3"], "2,3", None):
            with self.subTest(regions=regions), self.assertRaises(ValueError):
                canonical_jack_regions(2, regions)


class JackProjectContractTests(unittest.TestCase):
    def test_rows_have_independent_new_defaults(self):
        model = same_plane_project(struts=[{"StrutID": "S1"}, {"StrutID": "S2"}])
        self.assertNotIn("TargetJackRegion", TABLE_COLUMNS["struts"])
        self.assertEqual(model.struts[0]["JackCount"], 1)
        self.assertEqual(model.struts[0]["TargetJackRegions"], [2])
        model.struts[0]["TargetJackRegions"][0] = 4
        self.assertEqual(model.struts[1]["TargetJackRegions"], [2])

    def test_complete_draft_adopts_count_and_regions_together(self):
        row = same_plane_project(struts=[{"StrutID": "S1"}]).struts[0]
        before = copy.deepcopy(row)
        draft = stage_support_jack_configuration(row, 2, [4, 2])
        self.assertEqual(row, before)
        self.assertEqual((draft["JackCount"], draft["TargetJackRegions"]), (2, [2, 4]))
        with self.assertRaises(ValueError):
            stage_support_jack_configuration(row, 2, [2])
        self.assertEqual(row, before)

    def test_typed_projection_keeps_complete_multiset(self):
        model = same_plane_project(struts=[{
            "StrutID": "S1", "JackCount": 2, "TargetJackRegions": [2, 2],
        }])
        typed = model.to_domain().struts[0]
        self.assertEqual((typed.jack_count, typed.target_jack_regions), (2, (2, 2)))
        self.assertFalse(hasattr(typed, "target_jack_region"))

    def test_noncanonical_row_is_not_repaired_by_mapping(self):
        model = same_plane_project(struts=[{
            "StrutID": "S1", "JackCount": 2, "TargetJackRegions": [4, 2],
        }])
        before = copy.deepcopy(model.to_case_data())
        with self.assertRaises(ProjectDomainMappingError):
            model.to_domain()
        self.assertEqual(model.to_case_data(), before)


class JackSolverInputTests(unittest.TestCase):
    @staticmethod
    def model(*, reverse_second=False, reverse_all=False, shared=False):
        rows = []
        for index in range(2):
            reverse = reverse_all or (reverse_second and index == 1)
            rows.append({
                "StrutID": f"S{index + 1}", "Zoning": "Z1",
                "StartX": 10000 if reverse else 0, "StartY": index * 1000,
                "EndX": 0 if reverse else 10000, "EndY": index * 1000,
                "FromWaler": "W1" if shared else f"W{index * 2 + 1}",
                "ToWaler": "W2" if shared else f"W{index * 2 + 2}",
                "SharedLayoutGroup": "G1" if shared else "",
                "JackCount": 2, "TargetJackRegions": [2, 4],
                "ColumnPositions": "2000,4000,6000",
            })
        walers=[]
        for index,row in enumerate(rows[:1] if shared else rows):
            for field,x in (('FromWaler',row['StartX']),('ToWaler',row['EndX'])):
                walers.append({'WalerID':row[field],'StartX':x,'EndX':x,
                    'StartY':-300 if shared else index*1000-300,
                    'EndY':1300 if shared else index*1000+300})
        return same_plane_project(struts=rows,walers=walers)

    def test_mixed_direction_rejects_with_stable_identity_and_original_facts(self):
        model = self.model(reverse_second=True)
        before = copy.deepcopy(model.to_case_data())
        for reorder in (False, True):
            if reorder:
                model.struts.reverse()
            with self.assertRaises(SolverInputBuildError) as caught:
                SupportInputBuilder().build_zone(model, "Z1")
            issue = caught.exception.geometry_issues[0]
            self.assertEqual(issue.code, ZONING_DIRECTION_INCONSISTENT)
            self.assertEqual(issue.member_ids, ("S1", "S2"))
            self.assertEqual(issue.member_directions, (("S1", 1.0, 0.0), ("S2", -1.0, 0.0)))
            self.assertEqual(issue.member_waler_pairs, (("S1", "W1", "W2"), ("S2", "W3", "W4")))
            diagnostic = caught.exception.to_diagnostics()
            self.assertFalse(diagnostic["phase2_executed"])
            self.assertIn("統一", str(caught.exception))
        model.struts.reverse()
        self.assertEqual(model.to_case_data(), before)

    def test_both_signed_orientations_and_different_waler_ids_are_accepted(self):
        for reverse in (False, True):
            model = self.model(reverse_all=reverse)
            result = SupportInputBuilder().build_zone(model, "Z1")
            self.assertEqual(len(result.units), 2)
            self.assertTrue(all(config.jack_count == 2 for config in result.configs))
            self.assertTrue(all(config.target_jack_regions == (2, 4) for config in result.configs))

    def test_shared_internal_spacing_exemption_does_not_skip_orientation(self):
        model = self.model(reverse_second=True, shared=True)
        with self.assertRaises(SolverInputBuildError):
            SupportInputBuilder().build_zone(model,'Z1')
        with self.assertRaises(SolverInputBuildError) as caught:
            SupportInputBuilder()._build_zone(model, "Z1")
        self.assertEqual(caught.exception.geometry_issues[0].code, ZONING_DIRECTION_INCONSISTENT)

    def test_different_zonings_and_single_units_are_not_compared(self):
        model = self.model(reverse_second=True)
        model.struts[1]["Zoning"] = "Z2"
        for zoning in ("Z1", "Z2"):
            self.assertEqual(len(SupportInputBuilder().build_zone(model, zoning).units), 1)

    def test_ordinary_mixed_counts_and_targets_are_preserved(self):
        model = self.model()
        model.struts[1].update(JackCount=1, TargetJackRegions=[3])
        configs = SupportInputBuilder().build_geometry_zone(model, "Z1").configs
        self.assertEqual([(item.jack_count, item.target_jack_regions) for item in configs],
                         [(2, (2, 4)), (1, (3,))])
        self.assertEqual(SupportInputBuilder().build_zone(model,"Z1").configs, configs)

    def test_shared_configuration_equality_includes_multiplicity(self):
        for second in ((1, [2]), (2, [2, 2])):
            model = self.model(shared=True)
            model.struts[1].update(JackCount=second[0], TargetJackRegions=second[1])
            with self.assertRaisesRegex(SolverInputBuildError, "必須完全相同"):
                SupportInputBuilder().build_zone(model, "Z1")

    def test_unreachable_target_is_not_a_manual_builder_filter(self):
        model = self.model()
        for row in model.struts:
            row["ColumnPositions"] = ""
        # No columns means only actual region 1. Building input must still
        # work for manual editing; only the automatic use case filters targets.
        self.assertEqual(SupportInputBuilder().build_one(model, "S1").target_jack_regions, (2, 4))
        self.assertEqual(len(SupportInputBuilder().build_geometry_zone(model, "Z1").configs), 2)
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone, OptimizeSupportZoneRequest
        from bracing_optimizer.domain.material_rules import MaterialRatioTargets
        zone=SupportInputBuilder().build_zone(model,"Z1")
        cache={'saved':[]}
        with patch.object(support,'generate_single_support_candidates') as generate, \
             patch.object(support,'build_support_candidate_cache_key') as cache_key:
            outcome=OptimizeSupportZone(cache).execute(OptimizeSupportZoneRequest(
                zone,MaterialRatioTargets.normalized(38,40,22),0))
        self.assertIsNone(outcome.solution)
        self.assertEqual(outcome.diagnostics.validation_issues[0]['code'],'SUPPORT_TARGET_REGION_UNREACHABLE')
        self.assertFalse(outcome.diagnostics.phase2_executed)
        self.assertEqual(cache,{'saved':[]})
        generate.assert_not_called()
        cache_key.assert_not_called()
        from bracing_optimizer.application.plan_editing import SupportPlanEditing
        from tests.support_comparison_fixtures import make_declared_solution
        pieces=[('steel',4000),('jack',600),('steel',4000),('jack',600),('steel',4000)]
        plans=[support.evaluate_single_support(cfg,pieces) for cfg in zone.configs]
        solution=make_declared_solution(plans)
        manual=SupportPlanEditing(model,SupportInputBuilder()).stage_edit(solution,'S1',
            [('steel',5000),*pieces[1:]])
        self.assertTrue(manual.changed)
        self.assertEqual(manual.solution.search_diagnostics['support_comparison_semantics'],'projected-spacing-v1')
        self.assertEqual(len(manual.neighbor_checks[0]['comparisons']),4)


class JackLayoutEvaluationTests(unittest.TestCase):
    @staticmethod
    def config(pieces, *, count=2, piles=(), from_type="Steel", to_type="Steel"):
        return support.SupportConfig(
            "S1", sum(length for _, length in pieces) + 80, list(piles), [],
            jack_count=count, target_jack_regions=(1,) * count,
            steel_lengths=[1000, 4000, 5000, 6000, 7000],
            from_waler_type=from_type, to_waler_type=to_type,
        )

    def test_complete_positions_clone_and_legality(self):
        pieces = [("steel", 4000), ("jack", 600), ("steel", 7000), ("jack", 600), ("steel", 4000)]
        config = self.config(pieces, piles=(8000,))
        plan = support.evaluate_single_support(config, pieces)
        self.assertTrue(plan.valid, plan.reason)
        self.assertEqual(plan.jack_placements, (
            support.JackPlacement(1, 4300.0, 1), support.JackPlacement(3, 11900.0, 2),
        ))
        self.assertEqual(support.clone_plan_with_support_id(plan, "S2").jack_placements, plan.jack_placements)
        self.assertEqual(plan.breakdown["invalid_penalty"], 0)

    def test_jack_and_shim_only_separation_is_invalid(self):
        for middle in ([], [("shim", 100)], [("steel", 3500)]):
            pieces = [("steel", 4000), ("jack", 600), *middle, ("jack", 600), ("steel", 4000)]
            validation = support.validate_support_layout(self.config(pieces), pieces)
            self.assertIn("invalid_jack_separation", [issue.code for issue in validation.issues])
            if middle == [("steel", 3500)]:
                self.assertEqual([issue.code for issue in validation.issues],
                                 ["invalid_jack_separation", "invalid_steel_length"])

    def test_second_jack_boundaries_are_checked(self):
        pieces = [("steel", 4000), ("jack", 600), ("steel", 7000), ("jack", 600), ("steel", 4000)]
        validation = support.validate_support_layout(self.config(pieces, piles=(11600,)), pieces)
        statuses = dict(validation.check_statuses)
        self.assertEqual(statuses["jack_separation"], "pass")
        self.assertEqual(statuses["forbidden_joint"], "fail")
        self.assertFalse(validation.valid)

    def test_single_shim_next_to_second_jack_is_valid(self):
        pieces = [("steel", 4000), ("jack", 600), ("steel", 7000), ("shim", 100), ("jack", 600), ("steel", 4000)]
        plan = support.evaluate_single_support(self.config(pieces), pieces)
        self.assertTrue(plan.valid, plan.reason)
        self.assertEqual(plan.jack_placements[1].center, 12000)

    def test_complete_issues_survive_count_reason_gate(self):
        pieces = [("steel", 100)]
        config = self.config(pieces)
        config.total_length = 10000
        validation = support.validate_support_layout(config, pieces)
        self.assertEqual([issue.code for issue in validation.issues],
                         ["invalid_jack_count", "invalid_gap", "invalid_steel_length"])
        self.assertEqual([issue.code for issue in validation.reason_issues], ["invalid_jack_count"])
        self.assertEqual(validation.jack_placements, ())
        self.assertIn("jack_separation", validation.not_evaluable_checks)

    def test_multiple_shims_report_all_safe_issues_but_only_count_reason(self):
        pieces = [("steel", 4000), ("jack", 700), ("shim", 145), ("steel", 5000), ("shim", 145)]
        config = self.config(pieces, count=1)
        validation = support.validate_support_layout(config, pieces)
        self.assertEqual(validation.reason_issues[0].code, "invalid_jack_length")
        self.assertIn("invalid_shim_count", [issue.code for issue in validation.issues])
        self.assertEqual(dict(validation.check_statuses)["shim_placement"], "not_evaluable")
        self.assertEqual([issue.facts["piece_index"] for issue in validation.issues
                          if issue.code == "invalid_shim_length"], [2, 4])

    def test_actual_zero_has_no_edge_penalty_and_remains_invalid(self):
        pieces = [("steel", 5000), ("steel", 5000)]
        for count in (1, 2):
            plan = support.evaluate_single_support(self.config(pieces, count=count), pieces)
            self.assertFalse(plan.valid)
            self.assertEqual(plan.jack_placements, ())
            self.assertEqual(plan.breakdown["jack_edge_penalty"], 0)
            self.assertGreater(plan.breakdown["invalid_penalty"], 0)
            facts = support.validate_support_layout(self.config(pieces, count=count), pieces)
            self.assertEqual(dict(facts.check_statuses)["jack_size"], "not_applicable")
            self.assertEqual(dict(facts.check_statuses)["shim_size"], "not_applicable")

    def test_actual_extra_jacks_are_all_counted_for_edge_preference(self):
        pieces = [("steel", 1000), ("jack", 600), ("steel", 5000), ("jack", 600), ("steel", 1000)]
        for count in (1, 2):
            plan = support.evaluate_single_support(self.config(pieces, count=count), pieces)
            self.assertEqual(plan.breakdown["jack_edge_penalty"], 10000)
            self.assertEqual(len(plan.jack_placements), 2)
        self.assertFalse(support.evaluate_single_support(self.config(pieces, count=1), pieces).valid)

    def test_second_jack_only_edge_penalty_and_equal_boundary(self):
        pieces = [("steel", 4000), ("jack", 600), ("steel", 5000), ("jack", 600), ("steel", 1000)]
        plan = support.evaluate_single_support(self.config(pieces), pieces)
        self.assertEqual(plan.breakdown["jack_edge_penalty"], 5000)
        pieces = [("steel", 2200), ("jack", 600), ("steel", 2200)]
        plan = support.evaluate_single_support(self.config(pieces, count=1), pieces)
        self.assertEqual(plan.jack_placements[0].center, 2500)
        self.assertEqual(plan.breakdown["jack_edge_penalty"], 0)

    def test_unparseable_pieces_are_rejected_not_engineering_issues(self):
        config = support.SupportConfig("S1", 10000, [], [])
        for pieces in ([('steel', 0)], [('jack', -600)], [('unknown', 1000)], [('steel', float('nan'))]):
            with self.assertRaises(ValueError):
                support.validate_support_layout(config, pieces)


class PluralCandidateAndPairTests(unittest.TestCase):
    def unit(self, name, centers, regions):
        from tests.support_comparison_fixtures import declared_unit
        return declared_unit(support.SupportUnitCandidate(name, (name,), (), tuple(
            support.JackPlacement(index * 2, center, region)
            for index, (center, region) in enumerate(zip(centers, regions)))))

    def test_cartesian_all_regions_and_boundaries(self):
        first = self.unit("A", (4300, 11900), (1, 2))
        for distance in (499, 500, 501):
            other = self.unit("B", (4300 + distance, 15000), (1, 3))
            result = support.evaluate_support_unit_pair(first, other)
            self.assertEqual(result.distance, distance)
            self.assertEqual(result.valid, distance >= 500)
            self.assertEqual(len(result.comparisons), 4)
            self.assertEqual(result.region_penalty, 0)
        result = support.evaluate_support_unit_pair(first, self.unit("B", (4400, 12000), (3, 4)))
        self.assertFalse(result.valid)
        self.assertEqual(result.distance, 100)
        self.assertEqual(result.status, "applicable_comparisons")
        self.assertEqual(len(result.comparisons), 4)

    def test_second_to_first_is_included_not_ordinal_zip(self):
        first = self.unit("A", (4300, 11900), (1, 1))
        other = self.unit("B", (12000, 15000), (1, 1))
        result = support.evaluate_support_unit_pair(first, other)
        self.assertEqual(len(result.comparisons), 4)
        self.assertEqual(result.distance, 100)
        self.assertFalse(result.valid)

    def test_dual_layout_oracle_and_any_jack_shim(self):
        from itertools import combinations
        steel = [("steel", 4000), ("steel", 7000), ("steel", 4000)]
        config = JackLayoutEvaluationTests.config(steel)
        for shim in (0, 100):
            oracle = set()
            for first, second in combinations(range(len(steel) + 1), 2):
                pieces = []
                for boundary in range(len(steel) + 1):
                    if boundary in (first, second):
                        pieces.append(("jack", 600))
                    if boundary < len(steel):
                        pieces.append(steel[boundary])
                if not shim:
                    oracle.add(tuple(pieces))
                else:
                    for index, piece in enumerate(pieces):
                        if piece[0] == "jack":
                            for insertion in (index, index + 1):
                                oracle.add(tuple(pieces[:insertion] + [("shim", shim)] + pieces[insertion:]))
            actual = support.generate_waler_rule_layouts(config, steel, shim)
            self.assertEqual(set(map(tuple, actual)), oracle)
            self.assertEqual(len(actual), len(oracle))

    def test_complete_target_multiset_and_second_bucket(self):
        pieces = [("steel", 4000), ("jack", 600), ("steel", 7000), ("jack", 600), ("steel", 4000)]
        config = JackLayoutEvaluationTests.config(pieces, piles=(8000,))
        plan = support.evaluate_single_support(config, pieces)
        config.target_jack_regions = (1, 2)
        self.assertTrue(support.plan_matches_jack_targets(config, plan))
        config.target_jack_regions = (1, 1)
        self.assertFalse(support.plan_matches_jack_targets(config, plan))
        clone = support.clone_plan_with_support_id(plan, "S2")
        clone.jack_placements = (plan.jack_placements[0], support.JackPlacement(3, 12500, 2))
        self.assertNotEqual(support.placement_bucket_key(plan), support.placement_bucket_key(clone))
        from bracing_optimizer.algorithms.solver_search import support_plan_signature
        clone.support_id = plan.support_id
        self.assertNotEqual(support_plan_signature(plan), support_plan_signature(clone))

    def test_none_summary_has_no_flattened_fallback(self):
        plan = support.evaluate_single_support(support.SupportConfig("S", 10080, [], []),
                                               [("steel", 5000), ("steel", 5000)])
        result = support.make_global_solution([plan])
        self.assertIsNone(result.min_jack_distance)
        support.print_global_summary(result)


if __name__ == "__main__":
    unittest.main()
