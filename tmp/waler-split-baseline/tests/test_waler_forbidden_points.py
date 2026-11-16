"""Numeric-contract regressions using real builder/evaluator/adoption paths."""
from __future__ import annotations

import copy
from dataclasses import replace
import json
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.algorithms import wales
from bracing_optimizer.application.optimize_waler import (
    OptimizeWaler, OptimizeWalerRequest, OptimizeWalerResult,
)
from bracing_optimizer.application.optimize_waler_global import (
    OptimizeWalerGlobal, OptimizeWalerGlobalRequest,
)
from bracing_optimizer.application.member_result_rename import rename_result_items
from bracing_optimizer.application.plan_editing import WalerPlanEditing
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_lifecycle import validate_lifecycles
from bracing_optimizer.application.solver_operation_registry import SolverKind, SolverOperationRegistry
from bracing_optimizer.application.waler_solver_guard import WalerSolverBusyGuard
from main import SupportInputApp
from bracing_optimizer.application.solver_input_builder import (
    WalerInputBuilder, validate_waler_forbidden_points,
)
from bracing_optimizer.domain.material_rules import MaterialRatioTargets
from bracing_optimizer.infrastructure.project_persistence import ProjectPersistenceError, ProjectSerializer
from tests.elevation_fixtures import same_plane_project
from tests import test_solver_dialog_operation_gate as operation_gate_tests
from tests import test_waler_global_persistence as global_persistence_tests


INVALID_POINTS = (True, False, "5700.4", None, float("nan"), float("inf"), -float("inf"))


def project_with_offset(after=500, before=500):
    return same_plane_project(
        walers=[
            {"WalerID": identifier, "StartX": 0, "StartY": y,
             "EndX": 12000, "EndY": y, "material_spec": ""}
            for identifier, y in (("W1", 0), ("W2", 8000))
        ],
        struts=[{
            "StrutID": "S1", "StartX": 4000, "StartY": 0,
            "EndX": 4000, "EndY": 8000, "FromWaler": "W1",
            "ToWaler": "W2", "Zoning": "Z1", "material_spec": "",
            "FromBraceToWalerStartLen": before,
            "FromBraceToWalerEndLen": after,
        }],
    )


def request_for(project, waler_id="W1"):
    return OptimizeWalerRequest(
        WalerInputBuilder.build_all(project)[waler_id],
        MaterialRatioTargets.normalized(20, 50, 30),
    )


def result_context(request):
    return {
        "waler_id": request.input.waler_id, "required_length": request.input.total_length,
        "material_spec": request.input.material_spec,
        "forbidden_points": list(request.input.forbidden_points),
        "selected_plan": {"segments": [6000, 6000]},
    }


def global_result_for(project):
    """Stub only local search; use the real evaluator and exact global selection."""
    class FixedPlanSearch:
        def execute(self, request, **_kwargs):
            optimizer = OptimizeWaler()
            config = optimizer._build_config(request)
            plan = wales.evaluate_individual(
                [int(point == 5000) for point in config.candidate_joint_points],
                config, list(request.input.stock_items),
            )
            return OptimizeWalerResult(
                (plan,), None, config, optimizer.search_policy.cache_token,
            )

    return OptimizeWalerGlobal(FixedPlanSearch).execute(OptimizeWalerGlobalRequest(
        tuple(WalerInputBuilder.build_all(project).values()),
        MaterialRatioTargets.normalized(20, 50, 30),
    ))


def legacy_global_model(result):
    """Exercise the supported schema 4 contract, independently of new writes."""
    canonical = ProjectResultModel().stage_waler_global_result(result).project_results
    provenance = next(iter(canonical.batches.values())).provenance["global_selection"]
    items = {}
    for view in canonical.result_items.values():
        item = copy.deepcopy(view)
        identifier = item["result"]["waler_id"]
        rank = item["result"]["selected_plan"]["global_candidate_rank"]
        item["lifecycle"]["global_selection_provenance"] = copy.deepcopy(provenance)
        items[f"{identifier}-方案{rank}"] = item
    return ProjectResultModel(items, canonical.last_calculated_time)


class WalerForbiddenPointInputTests(unittest.TestCase):
    def test_public_builder_preserves_float_values_and_project(self):
        for offset, expected in ((500, (3500.0, 4000, 4500.0)),
                                 (500.25, (3500.0, 4000, 4500.25))):
            with self.subTest(offset=offset):
                project = project_with_offset(offset)
                before = copy.deepcopy((project.to_case_data(), project.member_elevations))
                points = request_for(project).input.forbidden_points
                self.assertEqual(points, expected)
                self.assertEqual(tuple(map(type, points)), (float, int, float))
                self.assertEqual((project.to_case_data(), project.member_elevations), before)

    def test_finite_values_preserve_order_multiplicity_precision_and_range(self):
        values = [12000.25, -500.25, 5700, 5700.0, 2**60 + 1, 5700.4]
        result = validate_waler_forbidden_points(values)
        self.assertEqual(result, tuple(values))
        self.assertEqual(tuple(map(type, result)), tuple(map(type, values)))
        self.assertEqual(result[2], result[3])
        project = project_with_offset(after=9000.25, before=4500.25)
        self.assertEqual(request_for(project).input.forbidden_points, (-500.25, 4000, 13000.25))

    def test_invalid_point_is_rejected_before_search_without_input_effects(self):
        request = request_for(project_with_offset())
        for invalid in INVALID_POINTS:
            with self.subTest(invalid=repr(invalid)):
                with self.assertRaisesRegex(ValueError, r"W1 forbidden_points\[1\]"):
                    validate_waler_forbidden_points([4000, invalid], waler_id="W1")
                bad = replace(request, input=replace(request.input, forbidden_points=(invalid,)))
                with patch("bracing_optimizer.application.optimize_waler.wales.evolve") as search:
                    with self.assertRaisesRegex(ValueError, "forbidden_points"):
                        OptimizeWaler().execute(bad)
                search.assert_not_called()
                self.assertEqual(request.input.forbidden_points, (3500.0, 4000, 4500.0))


class WalerForbiddenPointEvaluationTests(unittest.TestCase):
    def test_automatic_validate_recalculate_share_exact_boundary_and_facts(self):
        for point, valid in ((5699.6, True), (5700, True), (5700.0, True),
                             (5700.4, False), (6299.6, False), (6300, True), (6300.4, True)):
            with self.subTest(point=point):
                project = project_with_offset(point - 4000)
                request = request_for(project)
                editor = WalerPlanEditing(project)
                context = result_context(request)
                evaluate = wales.evaluate_waler_plan
                evaluations = []

                def capture(*args, **kwargs):
                    evaluation = evaluate(*args, **kwargs)
                    evaluations.append(evaluation)
                    return evaluation

                with patch.object(wales, "evaluate_waler_plan", side_effect=capture):
                    automatic = wales.evaluate_waler_plan(
                        [6000, 6000], [6000], OptimizeWaler()._build_config(request),
                        list(request.input.stock_items),
                    )
                    validation = editor.validate(
                        waler_id="W1", segments=[6000, 6000], joints=[6000], result=context,
                    )
                    manual = editor.recalculate(
                        {}, [6000, 6000], waler_id="W1", result_context=context,
                    )
                self.assertEqual(len(evaluations), 3)
                self.assertEqual(automatic.valid, valid)
                self.assertEqual(validation["valid"], valid)
                self.assertEqual(manual["valid"], valid)
                # Whole core objects include allocation, metrics, and exact score.
                self.assertEqual(evaluations, [automatic] * 3)
                if not valid:
                    self.assertEqual([issue.code for issue in automatic.issues], [wales.ISSUE_JOINT_CLEARANCE])
                    self.assertEqual(automatic.issues[0].fact("forbidden_point"), point)
                    self.assertIsNone(automatic.assignments)
                    self.assertIsNone(automatic.local_score)

    def test_integer_and_integral_float_plans_keep_exact_core_results(self):
        request = request_for(project_with_offset(1700))
        optimizer = OptimizeWaler()
        integer = replace(request, input=replace(request.input, forbidden_points=(3500, 4000, 5700)))
        original = wales.evaluate_waler_plan(
            [6000, 6000], [6000], optimizer._build_config(integer), list(integer.input.stock_items),
        )
        floating = wales.evaluate_waler_plan(
            [6000, 6000], [6000], optimizer._build_config(request), list(request.input.stock_items),
        )
        self.assertTrue(original.valid)
        self.assertEqual(original, floating)

    def test_invalid_manual_points_never_change_committed_context(self):
        project = project_with_offset()
        editor = WalerPlanEditing(project)
        for point in INVALID_POINTS:
            with self.subTest(point=repr(point)):
                context = result_context(request_for(project))
                context["forbidden_points"] = [point]
                plan = context["selected_plan"]
                for operation in (
                    lambda: editor.validate(waler_id="W1", segments=[6000, 6000], joints=[6000], result=context),
                    lambda: editor.recalculate(plan, [5000, 7000], waler_id="W1", result_context=context),
                ):
                    with self.assertRaisesRegex(ValueError, "W1 forbidden_points"):
                        operation()
                    self.assertIs(context["forbidden_points"][0], point)
                    self.assertEqual(plan, {"segments": [6000, 6000]})


class WalerForbiddenPointAdoptionTests(unittest.TestCase):
    def make_app(self, project):
        # Existing persistence fixture supplies isolated temporary folders and UI sinks.
        fixture = global_persistence_tests.WalerGlobalPersistenceTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        app = fixture.make_app()
        app.project_data = project
        return app

    def test_builder_global_selection_adoption_save_reopen_preserve_sources(self):
        for offset in (500, 500.25):
            with self.subTest(offset=offset):
                project = project_with_offset(offset)
                result = global_result_for(project)
                self.assertTrue(result.solution.valid)
                app = self.make_app(project)
                outcome = app._apply_waler_global_result(result)
                self.assertTrue(outcome.committed, outcome.error)
                self.assertTrue(outcome.refreshed)
                original = json.loads(json.dumps(app._project_results.to_payload([])))
                self.assertEqual(len(app._project_results.plan_records), 2)
                self.assertEqual(len(app._project_results.batches), 1)
                source = next(iter(app._project_results.batches.values())).provenance["global_selection"]
                facts = source["input_signature"]["waler_facts"]["W1"]
                self.assertEqual(facts["forbidden_points"], [3500.0, 4000, 4000 + offset])
                self.assertEqual(tuple(map(type, facts["forbidden_points"])), (float, int, float))
                with patch.object(OptimizeWaler, "execute", side_effect=AssertionError("unexpected solver")):
                    with patch.object(wales, "evaluate_waler_plan", side_effect=AssertionError("unexpected re-evaluation")):
                        path = app.save_project_case("fractional-global")
                        self.assertTrue(path.is_file())
                        reopened = self.make_app(project)
                        reopened.project_cases_dir = app.project_cases_dir
                        reopened.load_project_case("fractional-global", silent=True)
                        self.assertEqual(reopened._project_results.to_payload([]), original)
                        self.assertFalse(reopened.project_dirty)

    def test_invalid_producer_adoption_preserves_all_committed_state(self):
        project = project_with_offset()
        result = global_result_for(project)
        app = self.make_app(project)
        self.assertTrue(app._apply_waler_global_result(result).committed)
        app.solver_memory = {"keep": {"results": [1]}}
        app.support_candidate_cache = {"keep": [2]}
        before = operation_gate_tests.SolverDialogOperationGateTests._formal_state(app)
        for invalid in INVALID_POINTS:
            with self.subTest(invalid=repr(invalid)):
                first, *rest = result.local_results
                bad = replace(result, local_results=(replace(
                    first, waler_input=replace(first.waler_input, forbidden_points=(invalid,)),
                ), *rest))
                with patch("main.LOGGER.exception"):
                    outcome = app._apply_waler_global_result(bad)
                self.assertFalse(outcome.committed)
                self.assertIn("W1 forbidden_points[0]", outcome.error)
                self.assertEqual(operation_gate_tests.SolverDialogOperationGateTests._formal_state(app), before)

    def test_serializer_keeps_integer_legacy_missing_source_and_saved_verdict(self):
        project = project_with_offset(500.25)
        result = global_result_for(project)
        model = legacy_global_model(result)
        payload = {
            "schema_version": 4, "project_information": {"project_name": "numeric-test"},
            "input_data": project.to_case_data(), "dxf_import_state": None, "dxf_asset": None,
            "result": json.loads(json.dumps(model.to_payload([]))),
        }
        # Loading is structural: an explicitly saved historical verdict stays as saved.
        payload["result"]["best_solution"]["result_items"][0]["result"]["selected_plan"]["valid"] = False
        for mode in ("fractional", "integers", "missing-source"):
            with self.subTest(mode=mode):
                current = copy.deepcopy(payload)
                for item in current["result"]["best_solution"]["result_items"]:
                    if mode == "missing-source":
                        item["lifecycle"].pop("global_selection_provenance")
                    elif mode == "integers":
                        for fact in item["lifecycle"]["global_selection_provenance"]["input_signature"]["waler_facts"].values():
                            fact["forbidden_points"] = [3500, 4000, 4500]
                with patch.object(wales, "evaluate_waler_plan", side_effect=AssertionError("unexpected evaluation")):
                    with patch.object(OptimizeWaler, "execute", side_effect=AssertionError("unexpected solver")):
                        ProjectSerializer.validate(current)
                        reopened = json.loads(json.dumps(current))
                        ProjectSerializer.validate_for_load(reopened)
                self.assertEqual(reopened, current)
                self.assertFalse(reopened["result"]["best_solution"]["result_items"][0]["result"]["selected_plan"]["valid"])

    def test_serializer_rejects_bad_values_and_does_not_relax_other_fields(self):
        project = project_with_offset(500.25)
        result = global_result_for(project)
        model = legacy_global_model(result)
        payload = {"schema_version": 4, "input_data": project.to_case_data(),
                   "dxf_import_state": None, "dxf_asset": None, "result": model.to_payload([])}
        for invalid in INVALID_POINTS:
            with self.subTest(invalid=repr(invalid)):
                broken = copy.deepcopy(payload)
                for item in broken["result"]["best_solution"]["result_items"]:
                    facts = item["lifecycle"]["global_selection_provenance"]["input_signature"]["waler_facts"]
                    facts["W1"]["forbidden_points"][0] = invalid
                with self.assertRaisesRegex(ProjectPersistenceError, "W1 forbidden_points|JSON"):
                    ProjectSerializer.validate_for_load(broken)
        for field, value in (("total_length", 12000.0), ("purchasable_lengths", [6000.0])):
            with self.subTest(field=field):
                broken = copy.deepcopy(payload)
                for item in broken["result"]["best_solution"]["result_items"]:
                    item["lifecycle"]["global_selection_provenance"]["input_signature"]["waler_facts"]["W1"][field] = value
                with self.assertRaises(ProjectPersistenceError):
                    ProjectSerializer.validate_for_load(broken)
        inconsistent = copy.deepcopy(payload)
        items = inconsistent["result"]["best_solution"]["result_items"]
        items[0]["lifecycle"]["global_selection_provenance"]["input_signature"]["waler_facts"]["W1"]["forbidden_points"][0] += .25
        with self.assertRaisesRegex(ProjectPersistenceError, "副本不一致"):
            ProjectSerializer.validate_for_load(inconsistent)
        for field in ("schema_version", "source_version", "JackCount"):
            with self.subTest(integer_field=field):
                broken = copy.deepcopy(payload)
                if field == "schema_version":
                    broken[field] = 4.0
                elif field == "JackCount":
                    broken["input_data"]["struts"][0][field] = 1.0
                else:
                    for item in broken["result"]["best_solution"]["result_items"]:
                        item["lifecycle"]["global_selection_provenance"]["version"] = 1.0
                with self.assertRaises(ProjectPersistenceError):
                    ProjectSerializer.validate_for_load(broken)

    def test_failed_real_open_keeps_current_project_result_cache_path_and_dirty(self):
        project = project_with_offset(500.25)
        app = self.make_app(project)
        self.assertTrue(app._apply_waler_global_result(global_result_for(project)).committed)
        path = app.save_project_case("bad-forbidden-source")
        saved = json.loads(path.read_text(encoding="utf-8"))
        app.solver_memory = {"keep": {"results": [1]}}
        app.support_candidate_cache = {"keep": [2]}
        app.project_dirty = True
        before = operation_gate_tests.SolverDialogOperationGateTests._formal_state(app)
        before_path = app.current_project_path
        before_input = copy.deepcopy(app.project_data.to_case_data())
        for invalid in INVALID_POINTS:
            with self.subTest(invalid=repr(invalid)):
                broken = copy.deepcopy(saved)
                for batch in broken["result"]["batches"].values():
                    batch["provenance"]["global_selection"]["input_signature"]["waler_facts"]["W1"]["forbidden_points"][0] = invalid
                # This is an isolated temporary test project, never a user file.
                path.write_text(json.dumps(broken), encoding="utf-8")
                with self.assertRaisesRegex(ProjectPersistenceError, "W1 forbidden_points|JSON"):
                    app.load_project_case("bad-forbidden-source", silent=True)
                self.assertEqual(operation_gate_tests.SolverDialogOperationGateTests._formal_state(app), before)
                self.assertEqual(app.current_project_path, before_path)
                self.assertEqual(app.project_data.to_case_data(), before_input)

    def test_rename_transfers_all_source_copies_without_changing_numeric_facts(self):
        project = project_with_offset(500.25)
        model = legacy_global_model(global_result_for(project))
        original = copy.deepcopy(model.result_items)
        renamed = rename_result_items(model.result_items, "walers", "W1", "W1A")
        for item in renamed.values():
            source = item["lifecycle"]["global_selection_provenance"]
            old_source = next(iter(original.values()))["lifecycle"]["global_selection_provenance"]
            self.assertEqual(source["selection_id"], old_source["selection_id"])
            self.assertEqual(source["participant_ids"], ["W1A", "W2"])
            self.assertEqual(source["input_signature"]["waler_facts"]["W1A"],
                             old_source["input_signature"]["waler_facts"]["W1"])
        data = project.to_case_data()
        data["walers"][0]["WalerID"] = "W1A"
        validate_lifecycles(data, ProjectResultModel(result_items=renamed).to_payload([]))
        self.assertEqual(model.result_items, original)


class WalerForbiddenPointCacheTests(unittest.TestCase):
    def test_keys_preserve_fractional_difference_and_isolate_old_namespace(self):
        optimizer = OptimizeWaler()
        original = request_for(project_with_offset(1700))
        fractional = request_for(project_with_offset(1700.4))
        integer = replace(original, input=replace(original.input, forbidden_points=(3500, 4000, 5700)))
        self.assertEqual(optimizer.build_cache_key(integer), optimizer.build_cache_key(original))
        self.assertNotEqual(optimizer.build_cache_key(original), optimizer.build_cache_key(fractional))
        key = optimizer.build_cache_key(original)
        old_key = ("waler_tail_adjustment_v2", *key[1:])
        self.assertNotIn(key, {old_key: "old cached result"})
        for invalid in INVALID_POINTS:
            with self.subTest(invalid=repr(invalid)):
                memory = {key: "preserved"}
                bad = replace(original, input=replace(original.input, forbidden_points=(invalid,)))
                with self.assertRaisesRegex(ValueError, "W1 forbidden_points"):
                    optimizer.build_cache_key(bad)
                self.assertEqual(memory, {key: "preserved"})

    def test_real_dialog_memory_lookup_only_prompts_for_same_numeric_context(self):
        original = request_for(project_with_offset(1700))
        for offset, expected_prompt in ((1700, True), (1700.4, False)):
            with self.subTest(offset=offset):
                registry = SolverOperationRegistry()
                handle = registry.register_snapshot(SolverKind.SINGLE_WALER)
                guard = WalerSolverBusyGuard()
                dialog = operation_gate_tests.SolverDialogOperationGateTests._make_single_busy_dialog(
                    registry, handle, guard,
                )
                optimizer = OptimizeWaler()
                dialog.optimize_waler = optimizer
                dialog.waler_input = request_for(project_with_offset(offset)).input
                dialog.length = 12000
                dialog.purchasable_lengths = dialog.waler_input.purchasable_lengths
                dialog.solver_key = optimizer.build_cache_key(original)
                dialog.cfg = optimizer._build_config(original)
                dialog._save_solver_memory([{"valid": True, "segments": [6000, 6000], "score": 1}])
                before = copy.deepcopy(dialog.solver_memory)
                dialog._ask_use_memory_result = Mock(return_value=True)
                dialog._display_results = Mock()
                # On a miss, leave the existing busy guard in charge; no worker is run.
                with patch.object(guard, "try_acquire", return_value=None):
                    with patch("bracing_optimizer.presentation.dialogs.waler_solver_dialog.messagebox.showwarning"):
                        dialog._run_solver()
                self.assertEqual(dialog._ask_use_memory_result.called, expected_prompt)
                self.assertEqual(dialog._display_results.called, expected_prompt)
                self.assertEqual(dialog.solver_memory, before)


class WalerForbiddenPointBaselineTests(unittest.TestCase):
    def test_baseline_distinguishes_fractional_change_and_ignores_equal_representation(self):
        project = project_with_offset(1700)
        editor = WalerPlanEditing(project)
        context = result_context(request_for(project))
        baseline = editor.semantic_baseline("W1-方案1", context)
        for point, matches in ((5700, True), (5700.0, True), (5700.4, False)):
            with self.subTest(point=point):
                current = copy.deepcopy(context)
                current["forbidden_points"][-1] = point
                current["calculated_time"] = "later"
                current["selected_plan"]["score"] = 123
                self.assertEqual(editor.semantic_baseline_matches("W1-方案1", current, baseline), matches)

    def test_main_confirmation_boundary_rejects_old_draft_and_preserves_new_state(self):
        # Supply the state at the confirmation boundary; do not loosen any UI guard.
        project = project_with_offset(1700)
        context = result_context(request_for(project))
        baseline = WalerPlanEditing(project).semantic_baseline("W1-方案1", context)
        current = copy.deepcopy(context)
        current["forbidden_points"][-1] = 5700.4
        app = SupportInputApp.__new__(SupportInputApp)
        app.project_data = project
        app.result_items = {"W1-方案1": {"type": "waler", "result": current, "visible": False}}
        app.project_dirty = True
        app.last_calculated_time = "newer"
        before = copy.deepcopy(app.result_items)
        with self.assertRaisesRegex(ValueError, "重新開啟編輯器"):
            app._stage_waler_plan_confirmation("W1-方案1", baseline, [5000, 7000])
        self.assertEqual(app.result_items, before)
        self.assertTrue(app.project_dirty)
        self.assertEqual(app.last_calculated_time, "newer")

    def test_main_noop_ignores_unrelated_metadata_and_invalid_baseline_never_matches(self):
        project = project_with_offset(1700)
        context = result_context(request_for(project))
        editor = WalerPlanEditing(project)
        baseline = editor.semantic_baseline("W1-方案1", context)
        app = SupportInputApp.__new__(SupportInputApp)
        app.project_data = project
        app.result_items = {
            "W1-方案1": {"type": "waler", "result": context, "visible": False},
            "unrelated": {"type": "waler", "visible": True},
        }
        app.last_calculated_time = "later"
        _, staged = app._stage_waler_plan_confirmation("W1-方案1", baseline, [6000, 6000])
        self.assertFalse(staged.changed)
        for invalid in INVALID_POINTS:
            with self.subTest(invalid=repr(invalid)):
                changed = copy.deepcopy(context)
                changed["forbidden_points"] = [invalid]
                self.assertFalse(editor.semantic_baseline_matches("W1-方案1", changed, baseline))


if __name__ == "__main__":
    unittest.main()
