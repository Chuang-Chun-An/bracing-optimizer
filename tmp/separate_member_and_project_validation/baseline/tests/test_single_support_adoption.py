import contextlib
import copy
import io
import unittest
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.optimize_single_support import OptimizeSingleSupport
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.single_support_adoption import stage_single_support_adoption
from bracing_optimizer.application.result_lifecycle import assessment_view, validate_lifecycles
from tests.test_single_support_input import model, result_model


class SingleSupportAdoptionTests(unittest.TestCase):
    def search(self, data, results, identifier="S0"):
        request = SingleSupportInputBuilder().build(data, results, identifier, "Z")
        with contextlib.redirect_stdout(io.StringIO()):
            return OptimizeSingleSupport({}).execute(request)

    def test_atomic_adoption_preserves_unrelated_and_visibility_and_saves_only_full_evidence(self):
        data = model({}, {})
        results = result_model(data, hidden=("S0",))
        search = self.search(data, results)
        before = copy.deepcopy(results.__dict__)
        results.result_items["unrelated"] = {"type": "other", "visible": False, "result": {"note": "new"}}
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertTrue(adopted.changed)
        self.assertEqual(results.result_items["Z"], before["result_items"]["Z"])
        self.assertEqual(adopted.project_results.result_items["unrelated"], results.result_items["unrelated"])
        item = adopted.project_results.result_items["Z"]
        self.assertFalse(item["support_visibility"]["S0"])
        self.assertEqual(item["result"].plans[1], results.result_items["Z"]["result"].plans[1])
        view = assessment_view(item)
        self.assertTrue(view.engineering_applicable)
        self.assertFalse(view.optimization_applicable)
        self.assertEqual(dict(view.origins), {"S0": "automatic", "S1": "unknown"})
        self.assertNotIn("single_support_reoptimization", str(adopted.project_results.persisted_payload))
        self.assertTrue(adopted.project_results.last_calculated_time)

    def test_same_layout_is_canonical_noop_including_cache_time_and_metadata(self):
        data = model({})
        results = result_model(data)
        search = self.search(data, results)
        results.result_items["Z"]["result"].plans[0] = copy.deepcopy(search.candidates[0].plan)
        search = self.search(data, results)
        before = copy.deepcopy(results.__dict__)
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertFalse(adopted.changed)
        self.assertIs(adopted.project_results, results)
        self.assertEqual(results.__dict__, before)

    def test_missing_target_is_added_checked_and_partial_stays_unavailable(self):
        data = model({}, {}, {})
        results = result_model(data, missing=("S0", "S2"))
        search = self.search(data, results)
        adopted = stage_single_support_adoption(data, results, search, 0)
        item = adopted.project_results.result_items["Z"]
        self.assertTrue(item["support_visibility"]["S0"])
        self.assertEqual({p.support_id for p in item["result"].plans}, {"S0", "S1"})
        self.assertFalse(assessment_view(item).engineering_applicable)
        self.assertEqual(item["lifecycle"]["current_member_ids"], ["S0", "S1", "S2"])

    def test_filling_last_missing_recalculates_complete_geometry(self):
        data = model({}, {})
        results = result_model(data, missing=("S0",))
        adopted = stage_single_support_adoption(data, results, self.search(data, results), 0)
        self.assertTrue(assessment_view(adopted.project_results.result_items["Z"]).engineering_applicable)

    def test_missing_target_in_hidden_container_becomes_checked_without_unhiding_others(self):
        from collections import Counter
        data = model({}, {})
        results = result_model(data, missing=("S0",))
        results.result_items["Z"]["visible"] = False
        del results.result_items["Z"]["support_visibility"]
        before = copy.deepcopy(results.__dict__)
        search = self.search(data, results)
        adopted = stage_single_support_adoption(data, results, search, 0)
        item = adopted.project_results.result_items["Z"]
        self.assertTrue(item["visible"])
        self.assertTrue(item["support_visibility"]["S0"])
        self.assertFalse(item["support_visibility"]["S1"])
        expected = Counter(("支撐", "", length) for kind, length in search.candidates[0].plan.pieces if kind == "steel")
        self.assertEqual(adopted.project_results.collect_visible_material_usage(), expected)
        self.assertEqual(results.__dict__, before)

    def test_shared_target_both_replaced_but_neighbor_is_preserved(self):
        data = model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"}, {})
        results = result_model(data, hidden=("S1",))
        adopted = stage_single_support_adoption(data, results, self.search(data, results), 0)
        item = adopted.project_results.result_items["Z"]
        self.assertEqual(adopted.changed_member_ids, ("S0", "S1"))
        self.assertEqual(item["result"].plans[0].pieces, item["result"].plans[1].pieces)
        self.assertFalse(item["support_visibility"]["S1"])
        self.assertEqual(item["result"].plans[2], results.result_items["Z"]["result"].plans[2])

    def test_both_missing_shared_members_are_added_in_one_staged_outcome(self):
        data = model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"}, {})
        results = result_model(data, missing=("S0", "S1"))
        adopted = stage_single_support_adoption(data, results, self.search(data, results), 0)
        item = adopted.project_results.result_items["Z"]
        self.assertEqual(adopted.changed_member_ids, ("S0", "S1"))
        self.assertTrue(item["support_visibility"]["S0"])
        self.assertTrue(item["support_visibility"]["S1"])
        self.assertEqual({p.support_id for p in item["result"].plans}, {"S0", "S1", "S2"})
        self.assertTrue(assessment_view(item).engineering_applicable)
        self.assertEqual([p.support_id for p in results.result_items["Z"]["result"].plans], ["S2"])

    def test_main_noop_keeps_owner_time_dirty_cache_and_skips_projection(self):
        from dataclasses import replace
        from main import SupportInputApp
        from bracing_optimizer.application.solver_operation_registry import SolverKind
        from unittest.mock import Mock
        data = model({})
        results = result_model(data)
        search = self.search(data, results)
        results.result_items["Z"]["result"].plans[0] = copy.deepcopy(search.candidates[0].plan)
        search = replace(search, input=SingleSupportInputBuilder().build(data, results, "S0", "Z"))
        app = SupportInputApp.__new__(SupportInputApp)
        app.project_data = data
        app._project_results = results
        app.project_dirty = False
        app.support_candidate_cache = {"untouched": 1}
        app._project_result_adoption = Mock()
        handle = app._ensure_solver_operation_registry().register_snapshot(SolverKind.SINGLE_SUPPORT)
        before = copy.deepcopy(results.__dict__)
        cache = app.support_candidate_cache
        app._apply_single_support_result(search, 0, handle)
        self.assertIs(app._project_results, results)
        self.assertEqual(results.__dict__, before)
        self.assertIs(app.support_candidate_cache, cache)
        self.assertFalse(app.project_dirty)
        app._project_result_adoption.assert_not_called()

    def test_semantic_changes_reject_and_original_is_unchanged(self):
        for mutation in (lambda d, r: d.struts[0].update(EndX=12001),
                         lambda d, r: d.struts[1].update(EndY=1001),
                         lambda d, r: r.result_items["Z"]["support_visibility"].update(S1=False),
                         lambda d, r: r.result_items["Z"]["result"].plans[0].pieces.reverse(),
                         lambda d, r: r.result_items.pop("Z")):
            data = model({}, {})
            results = result_model(data)
            search = self.search(data, results)
            mutation(data, results)
            before = copy.deepcopy(results.__dict__)
            with self.assertRaises(ValueError):
                stage_single_support_adoption(data, results, search, 0)
            self.assertEqual(results.__dict__, before)

    def test_neighbor_derived_metadata_is_rebased_when_physical_layout_is_unchanged(self):
        data = model({}, {})
        results = result_model(data)
        search = self.search(data, results)
        neighbor = results.result_items["Z"]["result"].plans[1]
        neighbor.score += 42
        neighbor.selection_reason = "new derived description"
        from bracing_optimizer.application.result_lifecycle import set_origins
        set_origins(results.result_items["Z"], ["S1"], "manual", scope="Z")
        adopted = stage_single_support_adoption(data, results, search, 0)
        item = adopted.project_results.result_items["Z"]
        self.assertEqual(item["result"].plans[1], neighbor)
        self.assertEqual(item["lifecycle"]["support_plan_origins"]["S1"], "manual")

    def test_precommit_summary_and_serialization_failures_preserve_original(self):
        data = model({})
        results = result_model(data)
        search = self.search(data, results)
        before = copy.deepcopy(results.__dict__)
        for method in ("build_material_summary", "to_payload"):
            with patch("bracing_optimizer.application.project_results.ProjectResultModel." + method,
                       side_effect=RuntimeError("injected")):
                with self.assertRaisesRegex(RuntimeError, "injected"):
                    stage_single_support_adoption(data, results, search, 0)
            self.assertEqual(results.__dict__, before)

    def test_hidden_intermediate_full_violation_does_not_reject_local_pass(self):
        data = model({}, {}, {})
        results = result_model(data, hidden=("S1",))
        search = self.search(data, results)
        pieces = list(search.candidates[0].plan.pieces)
        steel = [i for i, (kind, _) in enumerate(pieces) if kind == "steel"]
        first, last = steel[0], steel[-1]
        pieces[first] = ("steel", pieces[first][1] - 100)
        pieces[last] = ("steel", pieces[last][1] + 100)
        config = next(c for c in search.input.zone.configs if c.support_id == "S1")
        results.result_items["Z"]["result"].plans[1] = support.evaluate_single_support(config, pieces)
        search = self.search(data, results)
        adopted = stage_single_support_adoption(data, results, search, 0)
        full = adopted.project_results.result_items["Z"]["result"]
        self.assertTrue(all(check.valid for check in search.candidates[0].checks))
        self.assertFalse(full.valid)
        self.assertEqual(full.min_jack_distance, 100)
        self.assertEqual(full.plans[1], results.result_items["Z"]["result"].plans[1])

    def test_save_open_preserves_only_adopted_layout_without_evaluating(self):
        from bracing_optimizer.application.project_results import ProjectResultModel
        data = model({})
        results = result_model(data)
        adopted = stage_single_support_adoption(data, results, self.search(data, results), 0)
        payload = adopted.project_results.persisted_payload
        validate_lifecycles(data.to_case_data(), payload)
        with patch.object(support, "evaluate_single_support", side_effect=AssertionError("read evaluated")), \
                patch.object(support, "evaluate_support_unit_pair", side_effect=AssertionError("read checked")), \
                patch.object(support, "generate_single_support_candidates", side_effect=AssertionError("read solved")):
            reopened = ProjectResultModel.from_payload(payload)
            self.assertEqual(reopened.to_payload(payload["material_summary"]), payload)
        def keys(value):
            if isinstance(value, dict):
                return set(value).union(*(keys(item) for item in value.values()))
            if isinstance(value, list):
                return set().union(*(keys(item) for item in value))
            return set()
        saved_keys = keys(payload)
        for key in ("single_support_reoptimization", "retained_by_member", "spacing_rejected_count",
                    "candidate_cache_updates", "neighbors", "checks"):
            self.assertNotIn(key, saved_keys)
        self.assertEqual(len(reopened.result_items["Z"]["result"].plans), 1)
