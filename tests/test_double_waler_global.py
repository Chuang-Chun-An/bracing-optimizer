from itertools import product
from copy import deepcopy
from unittest.mock import patch
import unittest

from bracing_optimizer.algorithms.waler_global import (
    SharedWalerCandidateOptions, project_ratio_values, solve_global_waler_candidates,
)
from bracing_optimizer.application.optimize_waler_global import OptimizeWalerGlobal, OptimizeWalerGlobalRequest
from bracing_optimizer.application.optimize_waler_pair import build_waler_pair_input
from bracing_optimizer.application.project_results import ProjectResultModel
from tests.test_waler_global import candidate, TARGETS
from tests.test_double_waler_groups import paired_project


class DoubleWalerGlobalTests(unittest.TestCase):
    def test_indivisible_options_match_physical_brute_force_objective_with_interleaved_order(self):
        for order in (("A", "B", "C"), ("A", "C", "B"), ("C", "B", "A")):
            options = tuple((candidate("A", rank, lengths), candidate("B", rank, lengths))
                            for rank, lengths in enumerate(([5000, 5000, 10000], [6000, 6000, 8000],
                                                            [4000, 8000, 8000]), start=1))
            singles = tuple(candidate("C", rank, lengths) for rank, lengths in enumerate(
                ([5000, 7000, 8000], [10000, 10000]), start=1))
            groups = {"A": tuple(option[0] for option in options), "B": tuple(option[1] for option in options),
                      "C": singles}

            def objective(selected):
                by_id = {item.waler_id: item for item in selected}
                counts = tuple(sum(item.state_delta[index] for item in selected) for index in range(4))
                return (counts[3], sum(item.out_distance_mm for item in selected),
                        project_ratio_values(*counts[:3], TARGETS)[3],
                        round(sum(item.local_regret for item in selected), 9),
                        sum(item.candidate_rank != 1 for item in selected),
                        tuple(by_id[identifier].candidate_rank for identifier in order))

            expected = min(objective((*option, single)) for option, single in product(options, singles))
            solution, diagnostics = solve_global_waler_candidates(groups, TARGETS, waler_order=order,
                shared_options=(SharedWalerCandidateOptions(("A", "B"), options),))
            self.assertEqual(solution.objective_tuple, expected)
            selected = {item.waler_id: item for item in solution.selected_candidates}
            self.assertEqual(selected["A"].segments, selected["B"].segments)
            self.assertEqual(sum((solution.total_short, solution.total_mid, solution.total_long, solution.total_out)),
                             sum(len(item.segments) for item in solution.selected_candidates))
            self.assertEqual(diagnostics.waler_count, 3)
            self.assertFalse(diagnostics.shared_inventory_optimized)

    def test_missing_half_or_different_order_cannot_be_an_atomic_option(self):
        a, b = candidate("A", 1, [6000, 6000]), candidate("B", 1, [6000, 6000])
        for options in (((a,),), ((a, candidate("B", 1, [4000, 8000])),)):
            with self.assertRaises(ValueError):
                solve_global_waler_candidates({"A": (a,), "B": (b,)}, TARGETS,
                    shared_options=(SharedWalerCandidateOptions(("A", "B"), options),))

    def test_shared_material_counts_are_two_physical_copies_without_extra_multiplier(self):
        a, b = candidate("A", 1, [6000, 6000, 8000]), candidate("B", 1, [6000, 6000, 8000])
        result, _ = solve_global_waler_candidates({"A": (a,), "B": (b,)}, TARGETS,
            shared_options=(SharedWalerCandidateOptions(("A", "B"), ((a, b),)),))
        self.assertEqual((result.total_mid, len(result.selected_candidates)), (6, 2))

    def test_application_uses_one_shared_search_and_generates_two_local_records(self):
        data = paired_project()
        for row in data.walers:
            row["material_spec"] = ""
        pair = build_waler_pair_input(data, "W2")
        raw = [{"segments": [6000, 6000, 8000], "joints": [6000, 12000], "valid": True,
                "score": 1., "gap": 0, "tail_adjustment": 0}]

        def evolve(cfg, stock, *, seed, diagnostics_out, **kwargs):
            diagnostics_out.update(best_score_history=[1.] * 10, valid_candidate_count=3, unique_valid_solution_count=3)
            self.assertTrue(kwargs["retain_all_final_results"])
            return raw

        with patch("bracing_optimizer.application.optimize_waler.wales.evolve", side_effect=evolve) as search:
            result = OptimizeWalerGlobal().execute(OptimizeWalerGlobalRequest(pair.inputs, TARGETS, (pair,)))
        self.assertTrue(result.solution.valid, result.solution.reason)
        self.assertEqual(search.call_count, 1)
        self.assertEqual(len(result.local_results), 2)
        self.assertEqual(result.solution.total_mid, 6)
        first, second = result.solution.selected_candidates
        self.assertEqual(first.payload["shared_layout_candidate"], second.payload["shared_layout_candidate"])
        source = ProjectResultModel()
        staged = source.stage_waler_global_result(result, project_data=data)
        self.assertEqual((len(staged.project_results.plan_records), len(staged.project_results.batches)), (2, 1))
        replayed = staged.project_results.stage_waler_global_result(result, project_data=data)
        self.assertFalse(replayed.changed)
        stale = deepcopy(data)
        stale.walers[1]["StartX"] += 1.
        stale.walers[1]["EndX"] += 1.
        before = deepcopy(source.__dict__)
        with self.assertRaises(ValueError):
            source.stage_waler_global_result(result, project_data=stale)
        self.assertEqual(source.__dict__, before)

    def test_grouped_inputs_without_complete_pair_context_cannot_solve_independently(self):
        pair = build_waler_pair_input(paired_project(), "W1")
        with self.assertRaisesRegex(ValueError, "完整雙圍令"):
            OptimizeWalerGlobal().execute(OptimizeWalerGlobalRequest(pair.inputs, TARGETS))


if __name__ == "__main__":
    unittest.main()
