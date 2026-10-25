import contextlib
import copy
import io
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.optimize_single_support import OptimizeSingleSupport
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.single_support_input import SingleSupportInputBuilder
from bracing_optimizer.application.single_support_adoption import stage_single_support_adoption
from bracing_optimizer.application.result_validation import ValidateProjectResults
from tests.test_single_support_input import model, result_model


class SingleSupportAdoptionTests(unittest.TestCase):
    def search(self, data, results, identifier="S0"):
        results.enable_history()
        request = SingleSupportInputBuilder().build(data, results, identifier)
        with contextlib.redirect_stdout(io.StringIO()):
            return OptimizeSingleSupport({}).execute(request)

    @staticmethod
    def saved(results, identifier):
        return [record for record in results.plan_records.values() if record.member == ("support", identifier)]

    def test_atomic_adoption_preserves_unrelated_and_checks_new_target_without_copying_old_evidence(self):
        data = model({}, {})
        results = result_model(data, hidden=("S0",))
        search = self.search(data, results)
        original = copy.deepcopy(results)
        row = {**data.struts[0], "StrutID": "OTHER", "Zoning": "Other", "StartY": 10000, "EndY": 10000}
        data.struts.append(row)
        data.member_elevations["struts"]["OTHER"] = 0
        other_batch = results.adopt_batch([{"member_kind": "support", "member_id": "OTHER", "pieces": [("steel", 6000), ("jack", 600), ("steel", 5000)]}],
                                         source="single-support", event_id="unrelated")
        before = copy.deepcopy(results)
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertTrue(adopted.changed)
        self.assertEqual(results, before)
        current = adopted.project_results
        self.assertEqual(len(self.saved(current, "S0")), 2)
        self.assertIn(("support", "S0"), current.selected_plan_ids)
        self.assertEqual(current.selected_plan_ids[("support", "S1")], original.selected_plan_ids[("support", "S1")])
        self.assertEqual(current.batches[other_batch], before.batches[other_batch])
        self.assertEqual(current.selected_plan_ids[("support", "OTHER")], before.selected_plan_ids[("support", "OTHER")])
        self.assertEqual(current.current_validation["combination"]["state"], "pending")
        self.assertNotIn("single_support_reoptimization", str(current.persisted_payload))
        self.assertTrue(current.last_calculated_time)

    def test_same_layout_from_new_calculation_adds_history_and_repeated_event_is_noop(self):
        data = model({})
        results = result_model(data)
        first = self.search(data, results)
        old_id = results.selected_plan_ids[("support", "S0")]
        results.overwrite_plan(old_id, first.candidates[0].plan.pieces)
        search = self.search(data, results)
        before = copy.deepcopy(results)
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertTrue(adopted.changed)
        self.assertEqual(results, before)
        self.assertEqual(len(self.saved(adopted.project_results, "S0")), 2)
        self.assertNotEqual(adopted.project_results.selected_plan_ids[("support", "S0")], old_id)
        repeated = stage_single_support_adoption(data, adopted.project_results, search, 0)
        self.assertFalse(repeated.changed)
        self.assertIs(repeated.project_results, adopted.project_results)

    def test_missing_target_is_added_checked_and_other_missing_members_stay_missing(self):
        data = model({}, {}, {})
        results = result_model(data, missing=("S0", "S2"))
        adopted = stage_single_support_adoption(data, results, self.search(data, results), 0)
        current = adopted.project_results
        self.assertEqual({record.member_id for record in current.plan_records.values()}, {"S0", "S1"})
        self.assertIn(("support", "S0"), current.selected_plan_ids)
        self.assertNotIn(("support", "S2"), current.selected_plan_ids)
        self.assertEqual(current.current_validation["combination"]["state"], "pending")
        ValidateProjectResults().run(data, current)
        self.assertIn({"member_kind": "support", "member_id": "S2"}, current.current_validation["combination"]["missing_members"])

    def test_filling_last_missing_waits_for_unified_validation_instead_of_container_recalculation(self):
        data = model({}, {})
        results = result_model(data, missing=("S0",))
        search = self.search(data, results)
        with patch("bracing_optimizer.application.plan_editing.SupportPlanEditing.recalculate_global_solution", side_effect=AssertionError("old global recalculation")):
            adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertEqual(adopted.project_results.current_validation["combination"]["state"], "pending")
        self.assertEqual(len(adopted.project_results.selected_plan_ids), 2)
        ValidateProjectResults().run(data, adopted.project_results)
        self.assertFalse(adopted.project_results.current_validation["combination"]["missing_members"])
        self.assertNotEqual(adopted.project_results.current_validation["combination"]["state"], "pending")

    def test_missing_target_in_hidden_container_is_checked_without_unhiding_others(self):
        from collections import Counter
        data = model({}, {})
        results = result_model(data, missing=("S0",))
        results.result_items["Z"]["visible"] = False
        del results.result_items["Z"]["support_visibility"]
        search = self.search(data, results)
        before = copy.deepcopy(results)
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertIn(("support", "S0"), adopted.project_results.selected_plan_ids)
        self.assertNotIn(("support", "S1"), adopted.project_results.selected_plan_ids)
        expected = Counter(("支撐", "", length) for kind, length in search.candidates[0].plan.pieces if kind == "steel")
        self.assertEqual(adopted.project_results.collect_visible_material_usage(), expected)
        self.assertEqual(results, before)

    def test_shared_target_both_new_lanes_are_checked_and_neighbor_is_preserved(self):
        data = model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"}, {})
        results = result_model(data, hidden=("S1",))
        search = self.search(data, results)
        neighbor = results.selected_plan_ids[("support", "S2")]
        adopted = stage_single_support_adoption(data, results, search, 0)
        current = adopted.project_results
        self.assertEqual(adopted.changed_member_ids, ("S0", "S1"))
        ids = [current.selected_plan_ids[("support", identifier)] for identifier in ("S0", "S1")]
        self.assertEqual(current.plan_records[ids[0]].pieces, current.plan_records[ids[1]].pieces)
        self.assertTrue(all(current.plan_records[key].batch_id == adopted.batch_id for key in ids))
        self.assertEqual(current.selected_plan_ids[("support", "S2")], neighbor)
        self.assertEqual(current.plan_records[neighbor], results.plan_records[neighbor])
        self.assertEqual(len(current.plan_records), 5)

    def test_both_missing_shared_members_are_added_in_one_staged_batch(self):
        data = model({"SharedLayoutGroup": "G"}, {"SharedLayoutGroup": "G"}, {})
        results = result_model(data, missing=("S0", "S1"))
        adopted = stage_single_support_adoption(data, results, self.search(data, results), 0)
        current = adopted.project_results
        self.assertEqual(adopted.changed_member_ids, ("S0", "S1"))
        self.assertEqual(len(current.batches[adopted.batch_id].plan_ids), 2)
        self.assertEqual({record.member_id for record in current.plan_records.values()}, {"S0", "S1", "S2"})
        self.assertEqual(len(current.selected_plan_ids), 3)
        self.assertEqual({record.member_id for record in results.plan_records.values()}, {"S2"})

    def test_main_duplicate_event_keeps_owner_time_dirty_cache_and_skips_projection(self):
        from main import SupportInputApp
        from bracing_optimizer.application.solver_operation_registry import SolverKind
        data = model({})
        results = result_model(data)
        search = self.search(data, results)
        results = stage_single_support_adoption(data, results, search, 0).project_results
        app = SupportInputApp.__new__(SupportInputApp)
        app.project_data, app._project_results = data, results
        app.project_dirty = False
        app.support_candidate_cache = {"untouched": 1}
        app._project_result_adoption, app._schedule_result_validation = Mock(), Mock()
        handle = app._ensure_solver_operation_registry().register_snapshot(SolverKind.SINGLE_SUPPORT)
        before, cache = copy.deepcopy(results), app.support_candidate_cache
        app._apply_single_support_result(search, 0, handle)
        self.assertIs(app._project_results, results)
        self.assertEqual(results, before)
        self.assertIs(app.support_candidate_cache, cache)
        self.assertFalse(app.project_dirty)
        app._project_result_adoption.assert_not_called()
        app._schedule_result_validation.assert_not_called()

    def test_semantic_changes_reject_and_original_is_unchanged(self):
        for mutation in (lambda d, r: d.struts[0].update(EndX=12001),
                         lambda d, r: d.struts[1].update(EndY=1001),
                         lambda d, r: r.select_plan("support", "S1", None),
                         lambda d, r: r.overwrite_plan(r.selected_plan_ids[("support", "S0")], [("steel", 7000), ("jack", 600), ("steel", 4000)]),
                         lambda d, r: r.delete_member_history("support", "S0")):
            data, results = model({}, {}), None
            results = result_model(data)
            search = self.search(data, results)
            mutation(data, results)
            before = copy.deepcopy(results)
            with self.assertRaises(ValueError):
                stage_single_support_adoption(data, results, search, 0)
            self.assertEqual(results, before)

    def test_neighbor_current_validation_metadata_is_preserved_when_layout_is_unchanged(self):
        from bracing_optimizer.application.result_lifecycle import set_origins
        data = model({}, {})
        results = result_model(data)
        set_origins(results.result_items["Z"], ["S1"], "manual", scope="Z")
        search = self.search(data, results)
        neighbor = results.selected_plan_ids[("support", "S1")]
        ValidateProjectResults().run(data, results)
        verdict = results.current_validation["plans"][neighbor]
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertEqual(adopted.project_results.plan_records[neighbor], results.plan_records[neighbor])
        self.assertEqual(adopted.project_results.plan_records[neighbor].origin, "manual")
        self.assertEqual(adopted.project_results.current_validation["plans"][neighbor], verdict)

    def test_precommit_summary_and_serialization_failures_preserve_original(self):
        data = model({})
        results = result_model(data)
        search = self.search(data, results)
        before = copy.deepcopy(results)
        for method in ("build_material_summary", "to_payload"):
            with patch("bracing_optimizer.application.project_results.ProjectResultModel." + method, side_effect=RuntimeError("injected")):
                with self.assertRaisesRegex(RuntimeError, "injected"):
                    stage_single_support_adoption(data, results, search, 0)
            self.assertEqual(results, before)

    def test_unchecked_history_added_during_first_search_does_not_replace_current_context(self):
        data = model({})
        results = ProjectResultModel()
        search = self.search(data, results)
        results.adopt_batch([{"member_kind": "support", "member_id": "S0", "pieces": search.candidates[0].plan.pieces}],
                            source="single-support", event_id="other-unchecked")
        results.select_plan("support", "S0", None)
        before = copy.deepcopy(results)
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertEqual(results, before)
        self.assertEqual(len(adopted.project_results.plan_records), 2)
        self.assertTrue(adopted.changed)

    def test_hidden_intermediate_history_is_retained_but_not_compared_as_selected(self):
        data = model({}, {}, {})
        results = result_model(data, hidden=("S1",))
        search = self.search(data, results)
        hidden = self.saved(results, "S1")[0]
        adopted = stage_single_support_adoption(data, results, search, 0)
        self.assertTrue(all(check.valid for check in search.candidates[0].checks))
        self.assertEqual(adopted.project_results.plan_records[hidden.plan_id], hidden)
        self.assertNotIn(("support", "S1"), adopted.project_results.selected_plan_ids)
        ValidateProjectResults().run(data, adopted.project_results)
        combo = adopted.project_results.current_validation["combination"]
        self.assertIn({"member_kind": "support", "member_id": "S1"}, combo["missing_members"])
        self.assertIsNone(combo["scopes"][0]["minimum_mm"])
        self.assertTrue(all(not boundary["comparisons"] for boundary in combo["scopes"][0]["boundaries"]))

    def test_save_open_preserves_every_adopted_layout_without_evaluating_or_saving_session(self):
        data = model({})
        results = result_model(data)
        adopted = stage_single_support_adoption(data, results, self.search(data, results), 0)
        payload = adopted.project_results.persisted_payload
        with patch.object(support, "evaluate_single_support", side_effect=AssertionError("read evaluated")), \
             patch.object(support, "evaluate_support_unit_pair", side_effect=AssertionError("read checked")), \
             patch.object(support, "generate_single_support_candidates", side_effect=AssertionError("read solved")):
            reopened = ProjectResultModel.from_payload(payload)
            self.assertEqual(reopened.to_payload([]), payload)
        def keys(value):
            if isinstance(value, dict):
                return set(value).union(*(keys(item) for item in value.values()))
            if isinstance(value, list):
                return set().union(*(keys(item) for item in value))
            return set()
        saved_keys = keys(payload)
        for key in ("single_support_reoptimization", "retained_by_member", "spacing_rejected_count", "candidate_cache_updates", "neighbors", "checks"):
            self.assertNotIn(key, saved_keys)
        self.assertEqual(len(reopened.plan_records), 2)
        self.assertEqual(reopened.selected_plan_ids, adopted.project_results.selected_plan_ids)
