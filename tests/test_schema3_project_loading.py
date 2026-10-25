"""Versioned schema 3 loading against original files and serializer outputs."""
import copy
import hashlib
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from bracing_optimizer.application.project_service import (
    ProjectService, BuildProjectPayloadRequest, SaveProjectRequest,
)
from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer
from bracing_optimizer.infrastructure.project_persistence import ProjectPersistenceError
from bracing_optimizer.application.schema3_project_adapter import adapt_schema3_project
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.result_history import ResultHistory


FIXTURES = Path(__file__).parent / "fixtures" / "schema3_projects"


def fixture(name="results"):
    path = FIXTURES / f"{name}.json"
    raw = path.read_bytes() if path.exists() else gzip.decompress(path.with_suffix(".json.gz").read_bytes())
    return json.loads(raw)


class Schema3OriginalFixtureTests(unittest.TestCase):
    def test_original_project_bytes_and_contract(self):
        manifest = fixture("manifest")
        for filename, source in manifest["original_files"].items():
            raw = gzip.decompress((FIXTURES / filename).read_bytes())
            self.assertEqual(hashlib.sha256(raw).hexdigest(), source["sha256"])
            data = json.loads(raw)
            self.assertEqual(data["schema_version"], 3)
            self.assertNotIn("JackCount", data["input_data"]["struts"][0])

    def test_original_projects_validate_without_rebuilding(self):
        for name in ("y05", "y29"):
            with self.subTest(project=name):
                payload = fixture(name)
                before = copy.deepcopy(payload)
                self.assertIsNone(ProjectSerializer.validate_for_load(payload))
                self.assertEqual(payload, before)

    def test_results_fixture_loads_every_layout(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "project.json"
            raw = (FIXTURES / "results.json").read_bytes()
            path.write_bytes(raw)
            loaded = ProjectService().load_project(path)
            history = loaded.hydrated_project.project_results.enable_history()
            self.assertEqual(len(history.plan_records), 10)
            self.assertEqual(path.read_bytes(), raw)


class Schema3InputTests(unittest.TestCase):
    def no_results(self):
        payload = fixture()
        payload["result"] = None
        return payload

    def test_preserves_old_values_and_does_not_share_slots(self):
        original = self.no_results()
        before = copy.deepcopy(original)
        prepared = ProjectSerializer.prepare_for_load(original)
        self.assertEqual(original, before)
        row = prepared["input_data"]["struts"][0]
        self.assertEqual((row["JackCount"], row["TargetJackRegions"]), (1, [4]))
        self.assertEqual(row["Zoning"], "original-zone")
        self.assertEqual(row["RequiredJoints"], [{"position": None, "jack_side": "any"}]*3)
        row["RequiredJoints"][0]["position"] = 4500
        self.assertIsNone(row["RequiredJoints"][1]["position"])
        self.assertIsNone(prepared["input_data"]["struts"][1]["RequiredJoints"][0]["position"])

    def test_invalid_targets_and_original_missing_or_extra_fields_reject(self):
        for value in (True, "2", 2.0, None, 0, -1):
            with self.subTest(value=value):
                payload = self.no_results()
                payload["input_data"]["struts"][0]["TargetJackRegion"] = value
                with self.assertRaisesRegex(ProjectPersistenceError, "TargetJackRegion"):
                    ProjectSerializer.prepare_for_load(payload)
        for mode in ("missing", "extra", "mixed"):
            payload = self.no_results()
            row = payload["input_data"]["struts"][0]
            if mode == "missing":
                row.pop("BeamPositions")
            else:
                row["Unexpected" if mode == "extra" else "JackCount"] = 1
            with self.subTest(mode=mode), self.assertRaisesRegex(ProjectPersistenceError, "struts"):
                ProjectSerializer.prepare_for_load(payload)

    def test_current_rows_with_old_label_keep_all_fields(self):
        payload = self.no_results()
        payload["input_data"] = ProjectDataModel(walers=[{
            "WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 20000, "EndY": 0
        }], struts=[{"StrutID": "S1", "StartX": 0, "StartY": 0, "EndX": 20000, "EndY": 0,
                    "JackCount": 2, "TargetJackRegions": [2, 2], "RequiredJoints": [
                        {"position": 4500, "jack_side": "outside"},
                        {"position": None, "jack_side": "any"},
                        {"position": None, "jack_side": "any"}]}]).to_case_data()
        self.assertEqual(ProjectSerializer.prepare_for_load(payload)["input_data"], payload["input_data"])
        payload["input_data"]["struts"][0].pop("RequiredJoints")
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.prepare_for_load(payload)


class Schema3ResultTests(unittest.TestCase):
    def history(self, name="results", payload=None):
        prepared = ProjectSerializer.prepare_for_load(fixture(name) if payload is None else payload)
        return prepared, ResultHistory.from_data(prepared["result"])

    def test_preserves_layouts_scores_origins_time_and_pending(self):
        payload = fixture()
        before = copy.deepcopy(payload)
        prepared, history = self.history(payload=payload)
        self.assertEqual(payload, before)
        self.assertEqual(prepared["schema_version"], 5)
        self.assertEqual(len(history.plan_records), 10)
        support_entry = next(entry for entry in payload["result"]["best_solution"]["result_items"]
                             if entry["type"] == "support")
        expected = {plan["support_id"]: plan for plan in support_entry["result"]["plans"]}
        for record in history.plan_records.values():
            if record.member_kind == "support":
                self.assertEqual([list(piece) for piece in record.pieces], expected[record.member_id]["pieces"])
                self.assertEqual(record.calculation["score"], 12.5)
                self.assertEqual(record.origin, "unknown")
        selected = history.plan_records[history.selected_plan_ids[("waler", "W1")]]
        self.assertEqual(selected.origin, "manual")
        self.assertEqual(selected.pieces[-1], ("shim", 400))
        self.assertEqual(selected.calculation["waler_plan"]["score"], 4.5)
        self.assertNotIn(("support", "S3"), history.selected_plan_ids)
        self.assertEqual(prepared["result"]["last_calculated_time"], "2026-09-28T09:00:00")
        self.assertTrue(all(batch.calculated_at is None for batch in history.batches.values()))
        self.assertTrue(all(verdict["state"] == "pending" for verdict in history.current_validation["plans"].values()))
        self.assertEqual(history.current_validation["combination"]["state"], "pending")
        self.assertNotIn("member_elevations", prepared)
        self.assertNotIn("support_design_settings", prepared)

    def test_multiple_visible_plans_keep_conflict(self):
        _, history = self.history("conflicts")
        self.assertEqual(len(history.plan_records), 10)
        self.assertNotIn(("waler", "W1"), history.selected_plan_ids)
        conflicts = history.to_data()["legacy_selection_conflicts"]
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(len(conflicts[0]["plan_ids"]), 2)

    def test_bad_scalar_joints_unknown_owner_or_duplicate_id_reject(self):
        for mode in ("center", "region", "joints", "owner", "duplicate", "nan", "hidden_bad_piece"):
            payload = fixture()
            entries = payload["result"]["best_solution"]["result_items"]
            plan = next(entry for entry in entries if entry["type"] == "support")["result"]["plans"][0]
            if mode == "center":
                plan["jack_center"] += 100
            elif mode == "region":
                plan["jack_region_id"] += 1
            elif mode == "joints":
                plan["joints"][0] += 1
            elif mode == "owner":
                plan["support_id"] = "UNKNOWN"
            elif mode == "duplicate":
                entries.append(copy.deepcopy(entries[0]))
            elif mode == "nan":
                plan["breakdown"]["unused"] = float("nan")
            else:
                next(entry for entry in entries if entry["type"] == "waler" and not entry["visible"])["result"]["selected_plan"]["pieces"][0][1] = "3000"
            with self.subTest(mode=mode), self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.prepare_for_load(payload)

    def test_snapshot_does_not_need_to_match_current_inputs(self):
        payload = fixture()
        payload["input_data"]["struts"][0]["ColumnPositions"] = "3500,7500"
        _, history = self.history(payload=payload)
        self.assertEqual(len(history.plan_records), 10)

    def test_empty_null_partial_and_waler_only(self):
        for mode in ("missing", "null", "empty", "waler", "partial"):
            payload = fixture()
            if mode == "missing":
                payload.pop("result")
            elif mode == "null":
                payload["result"] = None
            elif mode == "empty":
                payload["result"] = {"best_solution": {}}
            elif mode == "waler":
                payload["result"]["best_solution"]["result_items"] = payload["result"]["best_solution"]["result_items"][1:]
            else:
                payload["result"]["best_solution"]["result_items"] = payload["result"]["best_solution"]["result_items"][:1]
            with self.subTest(mode=mode):
                prepared = ProjectSerializer.prepare_for_load(payload)
                self.assertEqual(prepared["schema_version"], 5)

    def test_current_history_keeps_identity_and_proof(self):
        from bracing_optimizer.application.result_validation import validation_proof
        prepared, history = self.history()
        validation = prepared["result"]["current_validation"]
        validation["proof"] = validation_proof(ProjectDataModel.from_case_data(prepared["input_data"]), history)
        prepared["schema_version"] = 3
        restored = ProjectSerializer.prepare_for_load(prepared)
        self.assertEqual(restored["result"], prepared["result"])

    def test_original_scalar_geometry_at_pile_boundaries(self):
        for center, region in ((2999, 1), (3000, 2), (3001, 2), (7000, 3)):
            payload = fixture()
            original = next(entry for entry in payload["result"]["best_solution"]["result_items"]
                            if entry["type"] == "support")["result"]["plans"][0]
            original["pieces"] = [["steel", center-300], ["jack", 600], ["steel", 9600-center]]
            original["joints"] = [center-300, center+300]
            original["jack_center"] = center
            original["jack_region_id"] = region
            with self.subTest(center=center):
                _, history = self.history(payload=payload)
                self.assertEqual(len(history.plan_records), 10)

    def test_newer_schema4_cohorts_with_old_label_remain_supported(self):
        for filename in ("schema4_material_issues.json", "schema4_shared_split.json"):
            payload = json.loads((FIXTURES.parent / "result_history" / filename).read_text(encoding="utf-8"))
            payload["schema_version"] = 3
            with self.subTest(filename=filename):
                prepared = ProjectSerializer.prepare_for_load(payload)
                self.assertEqual(prepared["schema_version"], 5)
                self.assertEqual(len(prepared["result"]["plan_records"]), 6)

    def test_preparation_never_evaluates_or_searches(self):
        with patch("bracing_optimizer.algorithms.support.evaluate_single_support", side_effect=AssertionError("evaluate")), \
             patch("bracing_optimizer.algorithms.support.generate_single_support_candidates", side_effect=AssertionError("search")), \
             patch("bracing_optimizer.algorithms.wales.evaluate_waler_plan", side_effect=AssertionError("evaluate")):
            self.history()

    def test_only_explicit_integer_three_enables_migration(self):
        for version in (True, 3.0, "3", None, 0, -1, 1, 2, 4, 5, 6):
            with self.subTest(version=version):
                payload = fixture()
                payload["result"] = None
                payload["schema_version"] = version
                with self.assertRaises(ProjectPersistenceError):
                    ProjectSerializer.prepare_for_load(payload)
        payload.pop("schema_version")
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.prepare_for_load(payload)


class Schema3ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "project.json"
        self.service = ProjectService()

    def load(self, name="results", payload=None):
        self.path.write_text(json.dumps(fixture(name) if payload is None else payload,
                                        ensure_ascii=False), encoding="utf-8")
        return self.service.load_project(self.path)

    def build_payload(self, loaded):
        hydrated = loaded.hydrated_project
        return self.service.build_project_payload(BuildProjectPayloadRequest(
            project_name="schema3 fixture", project_data=hydrated.project_data,
            project_results=hydrated.project_results, workflow_status=hydrated.workflow_status,
            dxf_import_state=hydrated.dxf_import_state, dxf_asset=hydrated.dxf_asset,
        ))

    def save(self, loaded, destination=None):
        return self.service.save_project(SaveProjectRequest(
            project_path=destination or self.path, payload=self.build_payload(loaded),
            current_project_path=self.path, existing_asset=loaded.payload.get("dxf_asset"),
            import_state=loaded.payload.get("dxf_import_state"),
            current_dxf_report=loaded.dxf_status_report, has_solver_result=True,
        ))

    def test_hydration_uses_same_prepared_input_and_keeps_missing_metadata(self):
        loaded = self.load()
        data = loaded.hydrated_project.project_data
        self.assertEqual(data.to_case_data(), loaded.payload["input_data"])
        self.assertIsNone(data.support_design_settings)
        self.assertTrue(all(not data.member_elevations[table] for table in ("walers", "struts", "braces")))
        self.assertEqual(loaded.payload["project_information"], fixture()["project_information"])
        self.assertEqual(data.struts[0]["FromBraceToWalerStartLen"], 500)
        self.assertTrue(self.service._payload_has_solver_result(loaded.payload))
        self.assertFalse((self.path.parent / "project.json.bak").exists())

    def test_original_dxf_projects_keep_information_and_source_snapshot(self):
        for name in ("y05", "y29"):
            payload = fixture(name)
            # The archived absolute DXF paths belong to the original machine;
            # keep this fixture test isolated from those user-owned sources.
            with self.subTest(name=name), patch.object(self.service.dxf_asset_manager, "inspect") as inspect:
                loaded = self.load(payload=payload)
                self.assertEqual(loaded.payload["project_information"], payload["project_information"])
                self.assertEqual(loaded.hydrated_project.dxf_import_state, payload["dxf_import_state"])
                self.assertEqual(loaded.hydrated_project.dxf_asset, payload["dxf_asset"])
                self.assertEqual(inspect.call_args.args[1:3],
                                 (payload["dxf_asset"], payload["dxf_import_state"]))

    def test_invalid_data_and_hydration_failure_precede_dxf_inspection(self):
        payload = fixture()
        next(entry for entry in payload["result"]["best_solution"]["result_items"]
             if entry["type"] == "support")["result"]["plans"][0]["jack_center"] += 100
        with patch.object(self.service.dxf_asset_manager, "inspect") as inspect:
            with self.assertRaises(ProjectPersistenceError):
                self.load(payload=payload)
            inspect.assert_not_called()
        loaded = self.load()
        before = self.path.read_bytes()
        state = copy.deepcopy(loaded.hydrated_project.project_results.to_payload([]))
        with patch.object(self.service, "hydrate_project", side_effect=ValueError("staged failure")), \
             patch.object(self.service.dxf_asset_manager, "inspect") as inspect:
            with self.assertRaisesRegex(ValueError, "staged failure"):
                self.service.load_project(self.path)
            inspect.assert_not_called()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(loaded.hydrated_project.project_results.to_payload([]), state)

    def test_invalid_optional_metadata_is_not_discarded(self):
        for key in ("member_elevations", "support_design_settings", "engineering_constraint_sources"):
            payload = fixture()
            payload[key] = {"format_version": 999}
            with self.subTest(key=key), self.assertRaises(ProjectPersistenceError):
                self.load(payload=payload)

    def test_missing_elevations_block_new_calculation_but_keep_layouts(self):
        from bracing_optimizer.application.elevation_validation import elevation_issues
        loaded = self.load()
        results = loaded.hydrated_project.project_results
        before = results.to_payload([])
        self.assertTrue(elevation_issues(loaded.hydrated_project.project_data))
        self.assertEqual(results.to_payload([]), before)

    def test_main_adoption_is_clean_and_clears_caches(self):
        import tests.test_project_state_transactions as state_fixtures
        app = state_fixtures.ProjectStateTransactionFixture().build_app()
        loaded = self.load()
        app._adopt_hydrated_project(loaded.hydrated_project, dxf_status_report=loaded.dxf_status_report)
        self.assertIs(app.project_data, loaded.hydrated_project.project_data)
        self.assertEqual(len(app._project_results.enable_history().plan_records), 10)
        self.assertFalse(app.project_dirty)
        self.assertEqual(app.solver_memory, {})
        self.assertEqual(app.support_candidate_cache, {})

    def test_save_and_save_as_preserve_history_conflicts_time_and_original(self):
        for name in ("results", "conflicts"):
            with self.subTest(name=name):
                loaded = self.load(name)
                original = self.path.read_bytes()
                history = loaded.hydrated_project.project_results.to_payload([])
                target = self.path.parent / f"{name}-new.json"
                self.save(loaded, target)
                self.assertEqual(self.path.read_bytes(), original)
                restored = self.service.load_project(target)
                self.assertEqual(restored.payload["schema_version"], 5)
                self.assertEqual(restored.hydrated_project.project_results.to_payload([]), history)
                self.assertNotIn("support_design_settings", restored.payload)
                self.assertNotIn("member_elevations", restored.payload)
                self.save(loaded)
                self.assertEqual(self.path.with_name("project.json.bak").read_bytes(), original)

    def test_save_failure_preserves_original_and_models(self):
        loaded = self.load()
        original = self.path.read_bytes()
        before = loaded.hydrated_project.project_results.to_payload([])

        def fail(stage):
            if stage == "json_written_to_temp":
                raise OSError("injected schema3 save failure")

        self.service.dxf_asset_manager.failure_hook = fail
        with self.assertRaises(ProjectPersistenceError):
            self.save(loaded)
        self.assertEqual(self.path.read_bytes(), original)
        self.assertEqual(loaded.hydrated_project.project_results.to_payload([]), before)

    def test_load_save_and_material_details_never_evaluate(self):
        with patch("bracing_optimizer.algorithms.support.evaluate_single_support", side_effect=AssertionError("evaluate")), \
             patch("bracing_optimizer.algorithms.support.generate_single_support_candidates", side_effect=AssertionError("search")), \
             patch("bracing_optimizer.algorithms.wales.evaluate_waler_plan", side_effect=AssertionError("evaluate")):
            loaded = self.load()
            results = loaded.hydrated_project.project_results
            details = results.collect_visible_material_details()
            self.assertTrue(details)
            self.assertEqual(sum(detail.quantity for detail in details if detail.member_id == "W1"), 3)
            self.save(loaded)

    def test_excel_dxf_and_preview_preserve_selected_pending_layouts(self):
        import ezdxf
        from openpyxl import load_workbook
        from bracing_optimizer.application.result_status import status_rows
        from bracing_optimizer.application.result_validation import ValidateProjectResults
        from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter
        from bracing_optimizer.infrastructure.dxf_result_export import (
            export_results_to_dxf, MemberExportPlan, ExportPiece, ExportCoordinateSystem,
            DXFExportMode, RESULT_VALIDATION_STATUS_LAYER,
        )
        loaded = self.load()
        hydrated = loaded.hydrated_project
        data, results = hydrated.project_data, hydrated.project_results
        before = results.to_payload([])
        before_rows = data.to_case_data()
        rows = status_rows(data, results)
        combo = results.current_validation["combination"]
        selected = [results.plan_records[key] for key in results.selected_plan_ids.values()]
        plans = [MemberExportPlan(record.member_id, "strut" if record.member_kind == "support" else "waler",
                 tuple(ExportPiece(kind, length) for kind, length in record.pieces),
                 gap=100, valid=False, validation_state="pending") for record in selected]
        with patch.object(ValidateProjectResults, "evaluate", side_effect=AssertionError("evaluation")), \
             patch("bracing_optimizer.algorithms.support.evaluate_single_support", side_effect=AssertionError("evaluate")), \
             patch("bracing_optimizer.algorithms.wales.evaluate_waler_plan", side_effect=AssertionError("evaluate")):
            for _ in range(2):
                results.refresh_history_projection(data)
            excel = self.path.parent / "result.xlsx"
            ExcelResultExporter().export(excel, results.collect_visible_material_details(), [],
                                         project_name="schema3", status_rows=rows, combination=combo)
            workbook = load_workbook(excel)
            self.assertIn("待驗證", str(list(workbook["成果狀態"].values)))
            workbook.close()
            dxf = self.path.parent / "result.dxf"
            export_results_to_dxf(dxf, plans, data.walers, data.struts, data.braces,
                                  ExportCoordinateSystem("world"), export_mode=DXFExportMode.RESULT_ONLY,
                                  status_rows=rows, combination=combo)
            document = ezdxf.readfile(dxf)
            self.assertTrue(any(entity.dxf.layer == RESULT_VALIDATION_STATUS_LAYER
                                for entity in document.modelspace()))
        self.assertEqual(results.to_payload([]), before)
        self.assertEqual(data.to_case_data(), before_rows)

    def test_schema3_save_dxf_replacement_failure_rolls_back_both_files(self):
        import ezdxf
        from bracing_optimizer.infrastructure.project_persistence import DxfStatus
        loaded = self.load()
        payload = self.build_payload(loaded)
        manager = self.service.dxf_asset_manager
        source = self.path.parent / "original.dxf"
        document = ezdxf.new()
        document.modelspace().add_line((0, 0), (1000, 0))
        document.saveas(source)
        first = manager.save_project(self.path, payload,
            active_source=manager.verified_source(source, DxfStatus.RUNTIME_READY), existing_asset=None)
        old_json = self.path.read_bytes()
        managed = self.path.parent / "source" / "source.dxf"
        old_dxf = managed.read_bytes()
        replacement = self.path.parent / "replacement.dxf"
        document.modelspace().add_line((0, 1), (1000, 1))
        document.saveas(replacement)

        def fail(stage):
            if stage == "dxf_replaced":
                raise OSError("schema3 rollback checkpoint")

        manager.failure_hook = fail
        with self.assertRaises(ProjectPersistenceError):
            manager.save_project(self.path, payload,
                active_source=manager.verified_source(replacement, DxfStatus.RUNTIME_READY),
                existing_asset=first.dxf_asset)
        self.assertEqual(self.path.read_bytes(), old_json)
        self.assertEqual(managed.read_bytes(), old_dxf)


if __name__ == "__main__":
    unittest.main()
