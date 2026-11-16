from tests.elevation_fixtures import same_plane_project
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from tests.support_comparison_fixtures import make_declared_solution, build_declared_solution
from bracing_optimizer.algorithms import support
from bracing_optimizer.application.plan_editing import SupportPlanEditing
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, SolverInputBuildError
from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer, ProjectPersistenceError
from bracing_optimizer.presentation.support_facts import format_jack_placements, format_support_issue_details
from main import SupportInputApp


PIECES = [("steel", 4000), ("jack", 600), ("steel", 7000), ("jack", 600), ("steel", 4000)]


def project(*, shared=False, reversed_second=False):
    return same_plane_project(struts=[{
        "StrutID": f"S{index + 1}", "Zoning": "Z1", "material_spec": "H350",
        "FromWaler": "", "ToWaler": "",
        "StartX": 16280 if index and reversed_second else 0, "StartY": index * 1000,
        "EndX": 0 if index and reversed_second else 16280, "EndY": index * 1000,
        "JackCount": 2, "TargetJackRegions": [1, 2], "ColumnPositions": "8000",
        "SharedLayoutGroup": "G" if shared else "",
    } for index in range(2)], inventory=[
        {"Spec": "H350", "Usage": "支撐", "Length": length, "Qty": 99}
        for length in (4000, 7000)
    ])


def payload(*, shared=False, reversed_second=False, pieces=PIECES):
    model = project(shared=shared, reversed_second=reversed_second)
    configs = SupportInputBuilder().build_all(model)
    plans = [support.evaluate_single_support(config, pieces) for config in configs]
    solution = make_declared_solution(plans)
    results = ProjectResultModel({"Z1": {"type": "support", "result": solution, "visible": False,
                                        "support_visibility": {"S1": True, "S2": False}}})
    return {"schema_version": 4, "input_data": model.to_case_data(),
            "dxf_asset": None, "result": results.to_payload([])}


class PluralPersistenceTests(unittest.TestCase):
    def test_global_verdict_is_not_coerced_or_filled_by_loading(self):
        for mutation in (
            lambda solution: solution.update(valid="False"),
            lambda solution: solution.update(total_score=True),
            lambda solution: solution.pop("total_score"),
            lambda solution: solution.pop("min_jack_distance"),
        ):
            data = payload()
            solution = data["result"]["best_solution"]["result_items"][0]["result"]
            mutation(solution)
            with self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(data)

    def test_issue_codes_priority_facts_and_not_evaluable_structure(self):
        for mutation in (
            lambda p: p["validation_issues"][0].update(code="unknown"),
            lambda p: p["validation_issues"][0].update(facts={}),
            lambda p: p["validation_issues"][0]["facts"].update(actual_count=True),
            lambda p: p["validation_issues"][0]["facts"].update(extra=[float("inf")]),
            lambda p: p["validation_issues"].reverse(),
            lambda p: p["validation_issues"].append(p["validation_issues"][0]),
            lambda p: p.update(not_evaluable_checks=["unknown"]),
            lambda p: p.update(not_evaluable_checks=["jack_separation", "jack_separation"]),
            lambda p: p.update(not_evaluable_checks=["jack_separation", "shim_placement"]),
        ):
            data = payload(pieces=[("steel", 100)])
            plan = data["result"]["best_solution"]["result_items"][0]["result"]["plans"][0]
            mutation(plan)
            with self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(data)

    def test_shared_partial_members_are_not_partially_loaded(self):
        data = payload(shared=True)
        data["result"]["best_solution"]["result_items"][0]["result"]["plans"].pop()
        with self.assertRaisesRegex(ProjectPersistenceError, "members"):
            ProjectSerializer.validate_for_load(data)

    def test_save_reopen_material_excel_and_four_dxf_symbols(self):
        import ezdxf
        from openpyxl import load_workbook
        from bracing_optimizer.application.project_service import ProjectService
        from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager
        from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter, DETAIL_HEADERS
        from bracing_optimizer.infrastructure.dxf_result_export import (
            export_results_to_dxf, DXFExportMode, MemberExportPlan, ExportPiece,
            ExportCoordinateSystem, JACK_BLOCK_NAME,
        )

        data = payload(shared=True)
        item = data["result"]["best_solution"]["result_items"][0]
        item.update(visible=True, support_visibility={"S1": True, "S2": True})
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary)
            destination = folder / "project.json"
            DxfAssetManager().save_project(destination, data, active_source=None, existing_asset=None)
            loaded = ProjectService().load_project(destination)
            results = loaded.hydrated_project.project_results
            self.assertEqual(len(results.plan_records), 2)
            self.assertEqual(loaded.payload["schema_version"], 6)
            self.assertTrue(all(record.pieces == tuple(PIECES) for record in results.plan_records.values()))
            self.assertTrue(all(verdict["state"] == "pending" for verdict in results.current_validation["plans"].values()))
            details = results.collect_visible_material_details()
            self.assertEqual(sum(row.quantity for row in details if row.material_type == "jack"), 4)
            workbook_path = folder / "materials.xlsx"
            ExcelResultExporter().export(workbook_path, details, [], project_name="Dual")
            workbook = load_workbook(workbook_path)
            try:
                sheet = workbook.worksheets[0]
                self.assertEqual(tuple(sheet.cell(4, i).value for i in range(1, len(DETAIL_HEADERS)+1)), DETAIL_HEADERS)
                self.assertEqual(sum(sheet.cell(i, 10).value for i in range(5, 5 + len(details))
                                     if sheet.cell(i, 7).value == "千斤頂"), 4)
            finally:
                workbook.close()
            plans = tuple(MemberExportPlan(
                plan.support_id, "strut", tuple(ExportPiece(kind, length) for kind, length in plan.pieces),
                gap=plan.gap, result_id="Z1", valid=plan.valid,
            ) for item in results.result_items.values() for plan in item["result"].plans)
            output = folder / "result.dxf"
            report = export_results_to_dxf(output, plans, [], loaded.hydrated_project.project_data.struts, [],
                                          ExportCoordinateSystem("world"), export_mode=DXFExportMode.RESULT_ONLY)
            self.assertEqual(report.jack_count, 4)
            inserts = [entity for entity in ezdxf.readfile(output).modelspace().query("INSERT")
                       if entity.dxf.name == JACK_BLOCK_NAME]
            self.assertEqual(len(inserts), 4)
            self.assertEqual(sorted((round(entity.dxf.insert.x), round(entity.dxf.insert.y)) for entity in inserts),
                             [(4000, 0), (4000, 1000), (11600, 0), (11600, 1000)])

    def test_roundtrip_preserves_every_saved_fact_and_verdict(self):
        for shared in (False, True):
            for pieces in (PIECES, [("steel", 5000)],
                           [("steel", 4000), ("jack", 700), ("shim", 145), ("steel", 4000)],
                           PIECES + [("jack", 650)]):
                data = payload(shared=shared, pieces=pieces)
                ProjectSerializer.validate_for_load(data)
                stored = copy.deepcopy(data["result"])
                restored = ProjectResultModel.from_payload(json.loads(json.dumps(stored)))
                self.assertEqual(restored.to_payload([]), stored)
                self.assertFalse(restored.result_items["Z1"]["visible"])
                self.assertEqual(restored.result_items["Z1"]["support_visibility"], {"S1": True, "S2": False})

    def test_version_labels_do_not_repair_old_structure(self):
        for label in (None, 1, 2, 3, 4):
            data = payload()
            if label is None:
                data.pop("schema_version")
            else:
                data["schema_version"] = label
            ProjectSerializer.validate_for_load(data)
            plan = data["result"]["best_solution"]["result_items"][0]["result"]["plans"][0]
            plan.pop("jack_placements")
            plan.update(jack_center=4300, jack_region_id=1)
            with self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(data)

    def test_saved_scores_and_mixed_orientation_are_not_recalculated_on_open(self):
        data = payload(reversed_second=True)
        solution = data["result"]["best_solution"]["result_items"][0]["result"]
        solution.update(valid=False, reason="已確認歷史結果", total_score=12345, min_jack_distance=None)
        ProjectSerializer.validate_for_load(data)
        restored = ProjectResultModel.from_payload(data["result"])
        self.assertEqual(restored.result_items["Z1"]["result"].total_score, 12345)
        self.assertEqual(restored.result_items["Z1"]["result"].reason, "已確認歷史結果")
        with self.assertRaises(SolverInputBuildError):
            SupportInputBuilder().build_zone(project(reversed_second=True), "Z1")

    def test_all_projection_corruption_is_rejected(self):
        mutations = [
            lambda p: p["jack_placements"].pop(),
            lambda p: p["jack_placements"].append(p["jack_placements"][0]),
            lambda p: p["jack_placements"].reverse(),
            lambda p: p["jack_placements"][0].update(piece_index=True),
            lambda p: p["jack_placements"][0].update(piece_index=0),
            lambda p: p["jack_placements"][0].update(piece_index=50),
            lambda p: p["jack_placements"][1].update(center=p["jack_placements"][0]["center"]),
            lambda p: p["jack_placements"][0].update(center=True),
            lambda p: p["jack_placements"][0].update(center=float("nan")),
            lambda p: p["jack_placements"][0].update(center=float("inf")),
            lambda p: p["jack_placements"][0].update(center=10 ** 400),
            lambda p: p["jack_placements"][0].update(center=4300.000000002),
            lambda p: p["jack_placements"][0].update(region_id=2),
            lambda p: p["jack_placements"][0].update(region_id=True),
            lambda p: p.update(pile_centers=[9000]),
            lambda p: p.update(support_id="missing"),
            lambda p: p.update(shared_layout_group="wrong"),
        ]
        for mutation in mutations:
            data = payload()
            plan = data["result"]["best_solution"]["result_items"][0]["result"]["plans"][0]
            mutation(plan)
            with self.subTest(mutation=mutation), self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(data)

    def test_finite_absolute_tolerance_and_input_expected_count_mismatch(self):
        data = payload()
        plan = data["result"]["best_solution"]["result_items"][0]["result"]["plans"][0]
        plan["jack_placements"][0]["center"] += 0.5e-9
        data["input_data"]["struts"][0].update(JackCount=1, TargetJackRegions=[1])
        ProjectSerializer.validate_for_load(data)

    def test_absolute_tolerance_equality_is_inclusive_even_for_invalid_size(self):
        data = payload(pieces=[("jack", 2e-9)])
        plan = data["result"]["best_solution"]["result_items"][0]["result"]["plans"][0]
        self.assertEqual(plan["jack_placements"][0]["center"], support.SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM)
        plan["jack_placements"][0]["center"] = 0
        ProjectSerializer.validate_for_load(data)

    def test_shared_effective_piles_use_existing_dedup_policy(self):
        model = project(shared=True)
        model.struts[0]["ColumnPositions"] = "8000.1,8000.7"
        model.struts[1]["ColumnPositions"] = "8002.1"
        configs = SupportInputBuilder().build_all(model)
        self.assertEqual(configs[0].pile_centers, [8000, 8002])
        plans = [support.evaluate_single_support(config, PIECES) for config in configs]
        results = ProjectResultModel({"Z": {"type": "support", "visible": True,
                                           "result": make_declared_solution(plans)}})
        ProjectSerializer.validate_for_load({"schema_version": 4, "dxf_asset": None,
                                            "input_data": model.to_case_data(), "result": results.to_payload([])})


class PluralApplicationTests(unittest.TestCase):
    def test_loaded_noop_neighbor_analysis_still_checks_orientation(self):
        model = project(reversed_second=True)
        builder = SupportInputBuilder()
        plans = [support.evaluate_single_support(config, PIECES) for config in builder.build_all(model)]
        solution = support.GlobalSolution(plans, 123, False)
        before = copy.deepcopy(ProjectResultModel.serialize_support_plan(plans[0]))
        with self.assertRaises(SolverInputBuildError):
            SupportPlanEditing(model, builder).stage_edit(solution, "S1", PIECES)
        self.assertEqual(ProjectResultModel.serialize_support_plan(plans[0]), before)
        self.assertEqual(solution.total_score, 123)

    def test_unreachable_automatic_target_stops_before_cache_and_generation(self):
        from unittest.mock import patch
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone, OptimizeSupportZoneRequest
        from bracing_optimizer.domain.material_rules import MaterialRatioTargets
        model = project()
        model.struts[0]["TargetJackRegions"] = [1, 4]
        before = copy.deepcopy(model.to_case_data())
        cache = {"old": "preserved"}
        with patch.object(support, "generate_single_support_candidates") as generate, \
             patch.object(support,"build_support_candidate_cache_key") as cache_key:
            zone = SupportInputBuilder().build_zone(model,"Z1")
            outcome = OptimizeSupportZone(cache).execute(OptimizeSupportZoneRequest(
                zone, MaterialRatioTargets.normalized(38,40,22), 0))
        generate.assert_not_called()
        cache_key.assert_not_called()
        self.assertIsNone(outcome.solution)
        self.assertFalse(outcome.diagnostics.phase2_executed)
        self.assertEqual(outcome.diagnostics.validation_issues[0]['code'], 'SUPPORT_TARGET_REGION_UNREACHABLE')
        self.assertEqual(outcome.diagnostics.validation_issues[0]['targets'][0]['region_id'],4)
        self.assertEqual(cache, {"old": "preserved"})
        self.assertEqual(model.to_case_data(), before)

    def test_small_dual_search_counts_and_complete_cache_identity(self):
        config = support.SupportConfig("D", 16280, [], [], jack_count=2,
                                       target_jack_regions=(1, 1), steel_lengths=[4000, 7000])
        diagnostics = {}
        plans = support.generate_single_support_candidates(config, diagnostics_out=diagnostics)
        benchmark = diagnostics["diagnostics"]["candidate_benchmark"]
        self.assertEqual([row["ordinal"] for row in benchmark["after_topn"]["jack_marginal_coverage"]], [1, 2])
        self.assertEqual(benchmark["after_topn"]["jack_marginal_coverage"][1]["centers"], [8900, 11900])
        self.assertEqual((benchmark["raw_layout_count"], benchmark["valid_layout_count"],
                          benchmark["candidate_count_before_topn"], benchmark["candidate_count_after_topn"]),
                         (18, 3, 3, 3))
        self.assertTrue(all(sum(length for _, length in plan.pieces) + plan.gap == config.total_length
                            and sum(length for kind, length in plan.pieces if kind == "jack") == 1200 for plan in plans))
        options = {"max_length_combinations": 2000, "beam_width": 200, "max_layouts_per_combo": 20}
        key = support.build_support_candidate_cache_key(config, **options)
        config.target_jack_regions = (1, 2)
        self.assertNotEqual(key, support.build_support_candidate_cache_key(config, **options))
        config.jack_count, config.target_jack_regions = 1, (1,)
        self.assertNotEqual(key, support.build_support_candidate_cache_key(config, **options))
        duplicate = support.SupportConfig("D", 16280, [2500], [], jack_count=2,
                                          target_jack_regions=(2, 2), steel_lengths=[4000, 7000])
        selected = support.generate_single_support_candidates(duplicate)
        self.assertTrue(selected)
        self.assertTrue(all(tuple(p.region_id for p in plan.jack_placements) == (2, 2) for plan in selected))
        duplicate.target_jack_regions = (2, 4)
        mismatch = {}
        self.assertEqual(support.generate_single_support_candidates(duplicate, diagnostics_out=mismatch), [])
        rows = mismatch["diagnostics"]["per_combo_layout_diagnostics"][0]["target_region_mismatches_by_slot"]
        self.assertEqual(rows[0]["actual_region_counts"], {})
        self.assertTrue(rows[1]["actual_region_counts"])
        self.assertEqual(rows[1]["target_region"], 4)

    def test_real_shared_dual_fresh_and_cache_hit_match(self):
        from bracing_optimizer.application.optimize_support_zone import OptimizeSupportZone, OptimizeSupportZoneRequest
        from bracing_optimizer.domain.material_rules import MaterialRatioTargets
        model = project(shared=True)
        for row in model.struts:
            row.update(ColumnPositions="", TargetJackRegions=[1, 1])
        cache = {}
        use_case = OptimizeSupportZone(cache)
        request = OptimizeSupportZoneRequest(SupportInputBuilder().build_zone(model, "Z1"),
                                              MaterialRatioTargets(38, 40, 22), 10000)
        fresh = use_case.execute(request)
        self.assertIsNotNone(fresh.solution)
        use_case.adopt_candidate_cache_updates(fresh)
        hit = use_case.execute(request)
        self.assertEqual(hit.candidate_cache_updates, {})
        self.assertEqual([ProjectResultModel.serialize_support_plan(p) for p in fresh.solution.plans],
                         [ProjectResultModel.serialize_support_plan(p) for p in hit.solution.plans])
        self.assertTrue(all(len(plan.jack_placements) == 2 for plan in hit.solution.plans))

    def test_atomic_settings_invalid_and_noop_do_not_mutate(self):
        from tests import test_main_project_editing as fixtures
        app = fixtures.MainProjectEditingTests().make_app(with_dxf=False)
        app.project_data = project()
        app._project_results = ProjectResultModel()
        app._ensure_mutation_allowed = Mock()
        app._handle_input_data_changed = Mock()
        before = copy.deepcopy(app.struts)
        with self.assertRaises(ValueError):
            app._commit_strut_jack_settings(0, 2, [2])
        self.assertEqual(app.struts, before)
        app._handle_input_data_changed.assert_not_called()
        self.assertFalse(app._commit_strut_jack_settings(0, 2, [2, 1]))
        app._handle_input_data_changed.assert_not_called()
        self.assertTrue(app._commit_strut_jack_settings(0, 2, [2, 2]))
        app._handle_input_data_changed.assert_not_called()
        self.assertEqual(app._last_engineering_edit_status, "draft")
        self.assertEqual(app.struts, before)
        self.assertEqual(app._member_draft.values["TargetJackRegions"], [2, 2])
        self.assertTrue(app._apply_engineering_draft())
        self.assertTrue(app.project_dirty)
        self.assertEqual(app.struts[0]["TargetJackRegions"], [2, 2])

    def test_manual_target_mismatch_and_second_jack_only_edit(self):
        model = project()
        model.struts[0]["TargetJackRegions"] = [2, 4]
        builder = SupportInputBuilder()
        config = builder.build_one(model, "S1")
        first = support.evaluate_single_support(config, PIECES)
        self.assertTrue(first.valid, first.reason)
        self.assertFalse(support.plan_matches_jack_targets(config, first))
        solution = make_declared_solution([first, support.evaluate_single_support(builder.build_one(model, "S2"), PIECES)])
        editing = SupportPlanEditing(model, builder)
        changed = PIECES[:3] + [("shim", 100)] + PIECES[3:]
        staged = editing.stage_edit(solution, "S1", changed)
        self.assertTrue(staged.changed)
        self.assertEqual(staged.plan.jack_placements[0], first.jack_placements[0])
        self.assertNotEqual(staged.plan.jack_placements[1].center, first.jack_placements[1].center)
        self.assertEqual(solution.plans[0].pieces, PIECES)
        self.assertEqual(staged.neighbor_checks, ())
        self.assertFalse(staged.complete_assessment)

    def test_full_placement_and_issue_display(self):
        config = SupportInputBuilder().build_one(project(), "S1")
        plan = support.evaluate_single_support(config, PIECES)
        text = format_jack_placements(plan)
        self.assertIn("Jack 2", text)
        self.assertIn("11900", text)
        self.assertIn("piece_index=3", text)
        invalid = support.evaluate_single_support(config, [("steel", 100)])
        self.assertTrue(any("invalid_jack_count" in line for line in format_support_issue_details(invalid)))

    def test_shared_second_center_mismatch_checks_full_sequence(self):
        configs = SupportInputBuilder().build_all(project(shared=True))
        plans = [support.evaluate_single_support(config, PIECES) for config in configs]
        placement = plans[1].jack_placements[1]
        plans[1].jack_placements = (plans[1].jack_placements[0], support.JackPlacement(
            placement.piece_index, placement.center + 1, placement.region_id))
        with self.assertRaises(support.SupportUnitAssemblyError):
            support.assemble_support_unit_candidates("G", {plan.support_id: [plan] for plan in plans}, require_shared_layout=True)


if __name__ == "__main__":
    unittest.main()
