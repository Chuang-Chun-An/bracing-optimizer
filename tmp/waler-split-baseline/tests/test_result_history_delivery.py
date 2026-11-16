"""Saved histories and actual output preserve current status without evaluating."""
import copy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

import ezdxf
from openpyxl import load_workbook
from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.result_status import status_rows
from bracing_optimizer.application.result_validation import ValidateProjectResults
from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer, ProjectPersistenceError, DxfWorkflowStatus
from bracing_optimizer.infrastructure.excel_result_export import ExcelResultExporter
from bracing_optimizer.infrastructure.dxf_result_export import (
    export_results_to_dxf, MemberExportPlan, ExportPiece, ExportCoordinateSystem,
    DXFExportMode, RESULT_VALIDATION_STATUS_LAYER, WARNING_INVALID_RESULT_LAYER)
from tests.test_result_history_legacy_fixtures import legacy_project
from tests.elevation_fixtures import same_plane_project


class ResultHistoryDeliveryTests(unittest.TestCase):
    def test_current_failed_without_reason_is_explicit_and_available_issues_are_complete(self):
        data = same_plane_project(walers=[{"WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 3000, "EndY": 0}])
        results = ProjectResultModel()
        batch = results.adopt_batch([{"member_kind": "waler", "member_id": "W1", "pieces": [("steel", 3000)]}],
                                   source="single-waler", event_id="one")
        key = results.batches[batch].plan_ids[0]
        current = results.current_validation
        current["plans"][key] = {"state": "failed", "issues": [], "reason": ""}
        results.enable_history().replace_validation(current)
        with patch.object(ValidateProjectResults, "evaluate", side_effect=AssertionError("display evaluated")):
            self.assertEqual(status_rows(data, results)[0].reason, "未提供不合法原因")
            self.assertEqual(results.collect_visible_export_legality()[0].reasons, ("未提供不合法原因",))
            current["plans"][key]["issues"] = [{"code": "known", "message": "第二個已知問題", "facts": {}}]
            current["plans"][key]["reason"] = "第一個已知問題"
            results.enable_history().replace_validation(current)
            reason = results.collect_visible_export_legality()[0].reasons[0]
            self.assertEqual(reason, "第一個已知問題；第二個已知問題")
            self.assertEqual(status_rows(data, results)[0].reason, reason)

    def test_legacy_conflicts_remain_explicit_through_save_and_user_resolves_one(self):
        source = legacy_project("material_issues")
        for item in source["result"]["best_solution"]["result_items"]:
            item["visible"] = True
            item["support_visibility"] = {plan["support_id"]: True for plan in item["result"]["plans"]}
        ProjectSerializer.validate_for_load(source)
        service = ProjectService()
        hydrated = service.hydrate_project(source)
        results = hydrated.project_results
        self.assertEqual(len(results.enable_history().legacy_selection_conflicts), 3)
        self.assertFalse(results.selected_plan_ids)
        self.assertTrue(all("多個" in row.reason for row in status_rows(hydrated.project_data, results) if row.member_kind == "support"))
        key = next(key for key, record in results.plan_records.items() if record.member == ("support", "S1"))
        results.select_plan("support", "S1", key)
        saved = service.build_project_payload(BuildProjectPayloadRequest(
            "conflicts", hydrated.project_data, results, DxfWorkflowStatus.NONE, None, None))
        ProjectSerializer.validate_for_load(saved)
        restored = service.hydrate_project(saved).project_results
        self.assertEqual(restored.selected_plan_ids, {("support", "S1"): key})
        self.assertEqual(len(restored.enable_history().legacy_selection_conflicts), 2)
        self.assertEqual(len(restored.plan_records), 6)

    def test_frozen_legacy_retained_source_corruption_is_rejected_before_migration(self):
        for defect in ("bool-version", "missing-set", "missing-lane", "jack-facts", "pieces"):
            broken = legacy_project("shared_split")
            items = broken["result"]["best_solution"]["result_items"]
            item = items[0]
            if defect == "bool-version":
                item["retained_design_source"]["format_version"] = True
            elif defect == "missing-set":
                item["retained_design_source"]["set_id"] = ""
            elif defect == "missing-lane":
                items.pop(0)
            elif defect == "jack-facts":
                item["result"]["plans"][0]["jack_placements"][0]["center"] += 1
            else:
                item["result"]["plans"][0]["pieces"][0][0] = "unknown"
            with self.subTest(defect=defect), self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(broken)

    def test_schema4_sources_import_once_then_schema5_without_retained_field(self):
        service = ProjectService()
        for name in ("shared_split", "material_issues"):
            with self.subTest(name=name):
                source = legacy_project(name)
                original = copy.deepcopy(source)
                with patch("bracing_optimizer.algorithms.support.evaluate_single_support", side_effect=AssertionError("load evaluated")):
                    hydrated = service.hydrate_project(source)
                    payload = service.build_project_payload(BuildProjectPayloadRequest(
                        "test", hydrated.project_data, hydrated.project_results,
                        DxfWorkflowStatus.REVIEW if source.get("dxf_workflow_status") == "REVIEW" else DxfWorkflowStatus.COMPLETED,
                        source.get("dxf_import_state"), source.get("dxf_asset")))
                    ProjectSerializer.validate_for_load(payload)
                    reopened = service.hydrate_project(payload)
                self.assertEqual(source, original)
                self.assertEqual(payload["schema_version"], 5)
                self.assertNotIn("retained_design_source", str(payload["result"]))
                self.assertEqual(payload["support_design_settings"], source["support_design_settings"])
                self.assertEqual(len(reopened.project_results.plan_records), 6)
                self.assertEqual(len(reopened.project_results.batches), 2)
                self.assertEqual(reopened.project_results.plan_records, hydrated.project_results.plan_records)
                self.assertEqual(reopened.project_results.selected_plan_ids, hydrated.project_results.selected_plan_ids)
                self.assertTrue(all(v["state"] == "pending" for v in reopened.project_results.current_validation["plans"].values()))

    def test_normalized_schema_rejects_unknown_owner_and_duplicate_selection(self):
        service = ProjectService()
        hydrated = service.hydrate_project(legacy_project("material_issues"))
        payload = service.build_project_payload(BuildProjectPayloadRequest(
            "test", hydrated.project_data, hydrated.project_results, DxfWorkflowStatus.COMPLETED, None, None))
        for defect in ("owner", "selection", "nan", "version"):
            broken = copy.deepcopy(payload)
            result = broken["result"]
            key = next(iter(result["plan_records"]))
            if defect == "owner":
                result["plan_records"][key]["member_id"] = "MISSING"
            elif defect == "selection":
                result["selected_plan_ids"].append(copy.deepcopy(result["selected_plan_ids"][0]))
            elif defect == "nan":
                result["plan_records"][key]["pieces"][0][1] = float("nan")
            else:
                result["format_version"] = True
            with self.subTest(defect=defect), self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(broken)

    def test_excel_and_dxf_pending_and_missing_status_without_evaluation(self):
        data = same_plane_project(walers=[
            {"WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 3000, "EndY": 0},
            {"WalerID": "W2", "StartX": 0, "StartY": 5000, "EndX": 3000, "EndY": 5000}])
        results = ProjectResultModel()
        results.adopt_batch([{"member_kind": "waler", "member_id": "W1", "pieces": [("steel", 4000)]}],
                            source="single-waler", event_id="one")
        results.refresh_history_projection(data)
        before = results.to_payload([])
        rows = status_rows(data, results)
        combo = results.current_validation["combination"]
        legality = results.collect_visible_export_legality()[0]
        self.assertEqual(legality.validation_state, "pending")
        with tempfile.TemporaryDirectory() as directory, patch.object(ValidateProjectResults, "evaluate", side_effect=AssertionError("export evaluated")):
            excel = Path(directory) / "result.xlsx"
            ExcelResultExporter().export(excel, results.collect_visible_material_details(), [],
                                         project_name="test", status_rows=rows, combination=combo)
            workbook = load_workbook(excel)
            self.assertEqual(workbook["材料明細"].cell(5, 11).value, "待驗證")
            self.assertEqual(workbook["成果狀態"].cell(4, 2).value, "W2")
            self.assertEqual(workbook["成果狀態"].cell(4, 4).value, "未完成")
            workbook.close()
            dxf = Path(directory) / "result.dxf"
            export_results_to_dxf(dxf, [MemberExportPlan("W1", "waler", (ExportPiece("steel", 4000),),
                gap=-1000, valid=False, validation_state="pending")], data.walers, [], [], ExportCoordinateSystem("world"),
                export_mode=DXFExportMode.RESULT_ONLY, status_rows=rows, combination=combo)
            doc = ezdxf.readfile(dxf)
            self.assertNotIn(WARNING_INVALID_RESULT_LAYER, doc.layers)
            texts = [entity.plain_text() for entity in doc.modelspace() if entity.dxf.layer == RESULT_VALIDATION_STATUS_LAYER]
            self.assertTrue(any("W2" in text and "未完成" in text for text in texts))
            self.assertTrue(any("待驗證" in text for text in texts))
            dimensions = list(doc.modelspace().query("DIMENSION"))
            self.assertTrue(any(abs(entity.dxf.defpoint3.x - entity.dxf.defpoint2.x) == 4000 for entity in dimensions))
        self.assertEqual(results.to_payload([]), before)


if __name__ == "__main__":
    unittest.main()
