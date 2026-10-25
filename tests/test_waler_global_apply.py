import copy
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from uuid import uuid4
from bracing_optimizer.algorithms import support

from bracing_optimizer.algorithms.waler_global import (
    WalerGlobalDiagnostics,
    WalerGlobalSolution,
    build_global_candidate,
)
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.solver_input_builder import WalerProblemInput
from main import SupportInputApp
from tests.elevation_fixtures import same_plane_project


def make_candidate(waler_id, rank, segments, score=10):
    return build_global_candidate(
        waler_id=waler_id,
        candidate_rank=rank,
        payload={
            "valid": True,
            "segments": segments,
            "joints": [sum(segments[:index]) for index in range(1, len(segments))],
            "pieces": [("steel", length) for length in segments],
            "score": score,
        },
        local_best_score=10,
    )


def make_input(waler_id):
    return WalerProblemInput(
        waler_id=waler_id,
        start_point=(0, 0),
        end_point=(12_000, 0),
        total_length=12_000,
        forbidden_points=(4_000,),
        material_spec="H400x400",
        stock_items=(),
        purchasable_lengths=(5_000, 7_000, 9_000),
    )


class FakeGlobalResult:
    def __init__(self, candidates, missing_record_id=None):
        self.adoption_event_id = str(uuid4())
        self.solution = WalerGlobalSolution(
            selected_candidates=tuple(candidates),
            total_short=sum(item.short_count for item in candidates),
            total_mid=sum(item.mid_count for item in candidates),
            total_long=sum(item.long_count for item in candidates),
            total_out=sum(item.out_count for item in candidates),
            total_out_distance_mm=sum(item.out_distance_mm for item in candidates),
            short_ratio=0.25,
            mid_ratio=0.5,
            long_ratio=0.25,
            ratio_deviation=0.1,
            total_local_regret=sum(item.local_regret for item in candidates),
            changed_waler_count=sum(item.candidate_rank != 1 for item in candidates),
            objective_tuple=(0, 0, 0.1, 0, 0, tuple(item.candidate_rank for item in candidates)),
            valid=True,
        )
        self.diagnostics = WalerGlobalDiagnostics(
            waler_count=len(candidates),
            target_ratio={"short": 0.2, "mid": 0.5, "long": 0.3},
        )
        self.records = {
            item.waler_id: SimpleNamespace(
                waler_input=make_input(item.waler_id),
                result=SimpleNamespace(
                    diagnostics=SimpleNamespace(
                        to_dict=lambda: {"solver_type": "waler"}
                    )
                ),
            )
            for item in candidates
            if item.waler_id != missing_record_id
        }

    def local_result_for(self, waler_id):
        return self.records.get(waler_id)


class WalerGlobalApplyTests(unittest.TestCase):
    def make_app(self):
        app = SupportInputApp.__new__(SupportInputApp)
        app.project_data = same_plane_project(walers=[
            {"WalerID": identifier, "StartX": 0, "StartY": y, "EndX": 12000, "EndY": y, "material_spec": "H400x400"}
            for identifier, y in (("W1", 0), ("W2", 1000))], struts=[
                {"StrutID": "S1", "Zoning": "Z1", "StartX": 2000, "StartY": 0, "EndX": 2000, "EndY": 10000}])
        plan = support.evaluate_single_support(support.SupportConfig("S1", 10000, [], [], 1, (1,)),
            [("steel", 4000), ("jack", 600), ("shim", 300), ("steel", 5000)])
        app._project_results = ProjectResultModel({
            "W1-方案1": {"type": "waler", "visible": True, "result": {
                "waler_id": "W1", "manual_modified": True, "selected_plan": {"segments": [5000]}}},
            "Z1": {"type": "support", "visible": True, "result": support.GlobalSolution([plan], 0, True)},
        })
        app.project_dirty, app.project_dirty_reason = False, ""
        app._refresh_results_tree = Mock()
        app._select_results_tab = Mock()
        app.update_preview = Mock()
        app.show_result = Mock()
        app._project_result_adoption = Mock()
        app._schedule_result_validation = Mock()
        return app

    @staticmethod
    def add_historical_rc_result(app):
        app.project_data.replace_table("walers", [
            {"WalerID": identifier, "StartX": 0, "StartY": y, "EndX": 12000, "EndY": y, "material_spec": material}
            for identifier, y, material in (("W1", 0, "H400x400"), ("W2", 1000, "RC"), ("W3", 2000, "H400x400"))])
        for row in app.project_data.walers:
            app.project_data.member_elevations["walers"][row["WalerID"]] = 0
        app.result_items["W2-方案4"] = {"type": "waler", "visible": True, "result": {
            "waler_id": "W2", "selected_plan": {"segments": [6000, 6000]}, "material_spec": "H400x400"}}

    @staticmethod
    def saved(model, kind="waler", identifier=None):
        return [record for record in model.plan_records.values()
                if record.member_kind == kind and (identifier is None or record.member_id == identifier)]

    def test_apply_adds_selected_walers_once_and_preserves_support(self):
        app = self.make_app()
        result = FakeGlobalResult((make_candidate("W1", 1, [5000, 7000]), make_candidate("W2", 2, [5000, 7000], score=12)))
        outcome = app._apply_waler_global_result(result)
        self.assertTrue(outcome.committed)
        self.assertTrue(outcome.refreshed)
        model = app._project_results
        self.assertEqual(len(self.saved(model)), 3)
        self.assertEqual(len(self.saved(model, "support", "S1")), 1)
        self.assertEqual(len(self.saved(model, identifier="W1")), 2)
        self.assertEqual(sum(record.origin == "manual" for record in self.saved(model, identifier="W1")), 1)
        self.assertEqual(model.plan_records[model.selected_plan_ids[("waler", "W2")]].calculation["option_index"], 2)
        self.assertTrue(app.project_dirty)
        app._schedule_result_validation.assert_called_once()
        app._apply_waler_global_result(result)
        self.assertEqual(len(app._project_results.plan_records), 4)
        app._schedule_result_validation.assert_called_once()

    def test_project_result_model_stages_global_apply_without_mutating_source(self):
        model = self.make_app()._project_results
        before = copy.deepcopy(model)
        staged = model.stage_waler_global_result(FakeGlobalResult((make_candidate("W1", 2, [5000, 7000], score=12),)))
        self.assertEqual(model, before)
        self.assertEqual(len(self.saved(staged.project_results, identifier="W1")), 2)
        self.assertEqual(len(self.saved(staged.project_results, "support", "S1")), 1)
        self.assertEqual(staged.selected_candidates[0].candidate_rank, 2)

    def test_global_apply_preserves_rc_history_selection_and_manual_plans(self):
        app = self.make_app()
        self.add_historical_rc_result(app)
        result = FakeGlobalResult((make_candidate("W1", 1, [5000, 7000]), make_candidate("W3", 2, [7000, 5000], score=12)))
        outcome = app._apply_waler_global_result(result)
        self.assertTrue(outcome.committed)
        model = app._project_results
        self.assertEqual({record.member_id for record in self.saved(model)}, {"W1", "W2", "W3"})
        self.assertEqual(len(self.saved(model, identifier="W2")), 1)
        self.assertIn(("waler", "W2"), model.selected_plan_ids)
        self.assertEqual(len(self.saved(model, "support", "S1")), 1)

    def test_project_result_model_stages_single_batch_without_mutating_source(self):
        model = self.make_app()._project_results
        model.result_items["W1-方案1"]["result"]["global_selected"] = True
        before = copy.deepcopy(model)
        staged = model.stage_single_waler_result({"waler_id": "W1", "top_results": [{"segments": [6000, 6000]}], "required_length": 12000}, ())
        self.assertEqual(model, before)
        self.assertEqual(len(self.saved(staged.project_results, identifier="W1")), 2)
        self.assertTrue(staged.preserved_global_result)
        chosen = staged.project_results.plan_records[staged.project_results.selected_plan_ids[("waler", "W1")]]
        self.assertEqual(chosen.pieces, (("steel", 6000), ("steel", 6000)))

    def test_missing_staged_record_leaves_existing_results_unchanged(self):
        app = self.make_app()
        self.add_historical_rc_result(app)
        before = copy.deepcopy(app._project_results)
        with self.assertLogs("main", level="ERROR"):
            outcome = app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 1, [5000, 7000]),), missing_record_id="W1"))
        self.assertEqual(app._project_results, before)
        self.assertFalse(outcome.committed)
        self.assertFalse(outcome.refreshed)
        app._schedule_result_validation.assert_not_called()

    def test_failed_staging_before_plain_commit_keeps_results_time_dirty_and_projection(self):
        app = self.make_app()
        self.add_historical_rc_result(app)
        app.project_result, app.last_calculated_time = {"old": True}, "before"
        before = copy.deepcopy(app._project_results)
        app._stage_result_model_outcome = Mock(side_effect=RuntimeError("staging failed"))
        with self.assertLogs("main", level="ERROR"):
            outcome = app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 1, [5000, 7000]),)))
        self.assertEqual(app._project_results, before)
        self.assertEqual(app.project_result, {"old": True})
        self.assertEqual(app.last_calculated_time, "before")
        self.assertFalse(app.project_dirty)
        self.assertFalse(outcome.committed)
        app._refresh_results_tree.assert_not_called()
        app._schedule_result_validation.assert_not_called()

    def test_result_tree_refresh_failure_keeps_committed_global_and_rc_history(self):
        app = self.make_app()
        self.add_historical_rc_result(app)
        app._refresh_results_tree.side_effect = RuntimeError("tree refresh failed")
        with self.assertLogs("main", level="ERROR"):
            outcome = app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 2, [5000, 7000], score=12),)))
        self.assertTrue(outcome.committed)
        self.assertFalse(outcome.refreshed)
        self.assertEqual(len(self.saved(app._project_results, identifier="W1")), 2)
        self.assertEqual(len(self.saved(app._project_results, identifier="W2")), 1)
        payload = app._project_results.to_payload([])
        self.assertEqual(ProjectResultModel.from_payload(payload).plan_records, app._project_results.plan_records)
        app._schedule_result_validation.assert_called_once()

    def test_preview_refresh_failure_keeps_committed_global_results(self):
        app = self.make_app()
        app.update_preview.side_effect = RuntimeError("preview refresh failed")
        with self.assertLogs("main", level="ERROR"):
            outcome = app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 1, [5000, 7000]),)))
        self.assertTrue(outcome.committed)
        self.assertFalse(outcome.refreshed)
        app._refresh_results_tree.assert_called_once()
        app._select_results_tab.assert_called_once()
        self.assertEqual(len(self.saved(app._project_results, identifier="W1")), 2)

    def test_legacy_identity_is_exact_and_unrelated_w10_and_support_are_preserved(self):
        app = self.make_app()
        app.project_data.replace_table("walers", [*app.walers,
            {**app.walers[0], "WalerID": "W10", "StartY": 2000, "EndY": 2000}])
        app.project_data.member_elevations["walers"]["W10"] = 0
        app.result_items["W10-方案1"] = {"type": "waler", "visible": True, "result": {"selected_plan": {"segments": [9000]}}}
        before_pieces = copy.deepcopy(app.result_items["Z1"]["result"].plans[0].pieces)
        outcome = app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 2, [5000, 7000], score=12), make_candidate("W2", 1, [7000, 5000]))))
        self.assertTrue(outcome.committed)
        self.assertEqual(len(self.saved(app._project_results, identifier="W1")), 2)
        self.assertEqual(len(self.saved(app._project_results, identifier="W2")), 1)
        self.assertEqual(len(self.saved(app._project_results, identifier="W10")), 1)
        self.assertEqual(self.saved(app._project_results, "support", "S1")[0].pieces, tuple(before_pieces))

    def test_single_solver_preserves_old_global_and_adds_only_explicit_candidate(self):
        app = self.make_app()
        app.result_items["W1-方案1"]["result"]["global_selected"] = True
        candidates = [{"segments": [5000 + index, 7000 - index]} for index in range(5)]
        self.assertTrue(app._store_waler_result({"waler_id": "W1", "top_results": candidates, "selected_candidate_index": 2, "required_length": 12000}))
        model = app._project_results
        self.assertEqual(len(self.saved(model, identifier="W1")), 2)
        chosen = model.plan_records[model.selected_plan_ids[("waler", "W1")]]
        self.assertEqual(chosen.pieces, (("steel", 5002), ("steel", 6998)))
        self.assertEqual(chosen.calculation["candidate_rank"], 3)
        self.assertEqual(chosen.origin, "automatic")
        self.assertEqual(sum(item["visible"] for item in model.result_items.values() if item["type"] == "waler"), 1)
        app._schedule_result_validation.assert_called_once()

    def test_repeated_single_solver_keeps_every_adopted_batch_and_duplicate_event_is_noop(self):
        app = self.make_app()
        first = {"waler_id": "W1", "selected_plan": {"segments": [5000, 7000]}, "adoption_event_id": "first"}
        second = {"waler_id": "W1", "selected_plan": {"segments": [4000, 8000]}, "adoption_event_id": "second"}
        self.assertTrue(app._store_waler_result(first))
        self.assertTrue(app._store_waler_result(second))
        self.assertEqual(len(self.saved(app._project_results, identifier="W1")), 3)
        before = copy.deepcopy(app._project_results)
        self.assertTrue(app._store_waler_result(second))
        self.assertEqual(app._project_results, before)
        self.assertEqual(app._schedule_result_validation.call_count, 2)

    def test_single_solver_without_prior_results_creates_one_selected_plan(self):
        app = self.make_app()
        app.result_items = {}
        self.assertTrue(app._store_waler_result({"waler_id": "W1", "top_results": [{"segments": [5000, 7000]}], "required_length": 12000}))
        self.assertEqual(len(app._project_results.plan_records), 1)
        self.assertEqual(len(app._project_results.batches), 1)
        self.assertIn(("waler", "W1"), app._project_results.selected_plan_ids)
        before = copy.deepcopy(app._project_results)
        self.assertFalse(app._store_waler_result({"waler_id": "W1", "top_results": [{"segments": [5000, 7000]}, {"segments": [6000, 6000]}]}))
        self.assertEqual(app._project_results, before)

    def test_single_then_rank_six_global_and_rerun_keep_history_and_export_current_selection(self):
        app = self.make_app()
        app.result_items = {}
        app._store_waler_result({"waler_id": "W1", "selected_plan": {"segments": [5000, 7000]}})
        first = app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 6, [7000, 5000], score=16),)))
        self.assertTrue(first.committed)
        selected = app._project_results.selected_plan_ids[("waler", "W1")]
        item = app.result_items[selected]
        self.assertEqual(item["result"]["selected_plan"]["global_candidate_rank"], 6)
        self.assertEqual(item["result"]["option_index"], 6)
        export_plans = [plan for plan in app._visible_dxf_export_plans() if plan.member_id == "W1"]
        self.assertEqual(len(export_plans), 1)
        self.assertEqual(tuple(piece.length for piece in export_plans[0].pieces), (7000.0, 5000.0))
        second = app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 7, [9000, 3000], score=17),)))
        self.assertTrue(second.committed)
        self.assertEqual(len(self.saved(app._project_results, identifier="W1")), 3)
        self.assertIn(selected, app._project_results.plan_records)
        current = app._project_results.selected_plan_ids[("waler", "W1")]
        self.assertNotEqual(selected, current)
        self.assertEqual(app._project_results.plan_records[current].calculation["option_index"], 7)


if __name__ == "__main__":
    unittest.main()
