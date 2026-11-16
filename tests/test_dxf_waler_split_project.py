from __future__ import annotations

import copy
from dataclasses import replace
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService, SaveProjectRequest,
)
from bracing_optimizer.application.solver_input_builder import WalerInputBuilder
from bracing_optimizer.application.optimize_waler import partition_waler_optimization_inputs
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectPersistenceError
from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.models import DXFImportError
from tests.test_dxf_waler_split import split_result
from tests.test_dxf_review_confirmation import _result as basic_result
from tests.test_dxf_member_elevations import workflow
from tests.elevation_fixtures import same_plane_project
from tests.waler_split_fixtures import open_split_workflow, write_split_dxf


class WalerSplitProjectTests(unittest.TestCase):
    def test_handoff_uses_current_configured_component_minimum_and_rejects_stale_config(self):
        session = workflow(split_result())
        session.importer.tolerances = replace(session.importer.tolerances, minimum_component_length_mm=50)
        plan = session.plan_waler_split("W1", 50)
        session.importer.tolerances = replace(session.importer.tolerances, minimum_component_length_mm=100)
        with self.assertRaises(DXFImportError):
            session.commit_waler_split(plan)
        session.importer.tolerances = replace(session.importer.tolerances, minimum_component_length_mm=50)
        session.commit_waler_split(session.plan_waler_split("W1", 50))
        rows = session.result.to_project_rows()["walers"]
        self.assertEqual(rows[0]["EndX"] - rows[0]["StartX"], 50)

    def test_normalized_project_cut_rejects_fractional_clearance_loss_without_rounding_points(self):
        drawing = split_result()
        target = replace(drawing.walers[0], start=(0., 0.), end=(12000., 16000.),
                         world_start=(0., 0.), world_end=(12000., 16000.))
        other = replace(target, id="W2", source_handles=("HW2",), start=(8000., -6000.), end=(20000., 10000.),
                        world_start=(8000., -6000.), world_end=(20000., 10000.))
        strut = replace(basic_result().struts[0], start=(3000., 4000.), end=(11000., -2000.),
                        world_start=(3000., 4000.), world_end=(11000., -2000.), to_waler="W2",
                        from_brace_to_waler_end_len=2700.4)
        session = workflow(replace(drawing, walers=(target, other), struts=(strut,)))
        session.commit_waler_split(session.plan_waler_split("W1", 8000.4))
        self.assertTrue(session.world_result.can_import)
        # P=(4800.24,6400.32) becomes (4800,6400), logical length 8000;
        # forbidden point 7700.4 stays fractional: 299.6 mm must reject.
        with self.assertRaises(DXFImportError):
            session.result.to_project_rows()

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.folder = Path(self.directory.name)
        self.source = self.folder / "source.dxf"
        write_split_dxf(self.source)
        self.session = open_split_workflow(self.source)
        self.session.commit_waler_split(self.session.plan_waler_split("W1", 4000))
        self.service = ProjectService()

    def payload(self, data, results, state, status):
        return self.service.build_project_payload(BuildProjectPayloadRequest("切割測試", data, results, status, state, None))

    def test_replace_append_mapping_leaf_elevations_refs_binding_and_existing_rc_eligibility(self):
        first, second = self.session.world_result.walers[:2]
        self.session.set_material_spec(first.id, "RC")
        state = self.session.serialize_review_state()
        for mode in ("replace", "append"):
            current = same_plane_project(walers=[{"WalerID": "W1", "StartX": 20000, "StartY": 0,
                "EndX": 20000, "EndY": 5000}]) if mode == "append" else same_plane_project()
            staged = self.service.stage_dxf_review_apply(ApplyDxfReviewRequest(current,
                DxfWorkflowStatus.REVIEW, mode, self.session.result, state))
            rows = staged.imported_rows["walers"]
            self.assertEqual(len(rows), 3)
            self.assertEqual([abs(row["EndY"]-row["StartY"]) for row in rows], [4000, 3000, 7000])
            bindings = staged.dxf_import_state["converted"]["walers"]
            mapped = {record["id"]: record["project_id"] for record in bindings}
            self.assertEqual({row["WalerID"] for row in rows}, set(mapped.values()))
            self.assertNotEqual(mapped[first.id], mapped[second.id])
            if mode == "append":
                self.assertNotIn("W1", mapped.values())
            for row in rows:
                self.assertEqual(staged.project_data.member_elevations["walers"][row["WalerID"]], 0)
                self.assertFalse({"split_subject", "waler_splits"}.intersection(row))
            for row in staged.imported_rows["struts"]:
                self.assertEqual(row["FromWaler"], mapped[first.id])
            inputs = WalerInputBuilder.build_all(staged.project_data)
            self.assertEqual(inputs[mapped[first.id]].forbidden_points, (2000., 3000.))
            self.assertEqual(inputs[mapped[second.id]].forbidden_points, ())
            eligible, excluded = partition_waler_optimization_inputs(tuple(inputs.values()))
            self.assertEqual([item.waler_id for item in excluded], [mapped[first.id]])
            self.assertIn(mapped[second.id], {item.waler_id for item in eligible})

    def test_paused_save_open_save_as_validates_refs_before_any_file_effect(self):
        state = self.session.serialize_review_state()
        payload = self.payload(ProjectDataModel(), ProjectResultModel(), state, DxfWorkflowStatus.REVIEW)
        first, second = self.folder / "one.json", self.folder / "two.json"
        saved = self.service.save_project(SaveProjectRequest(first, payload, None, None, state, None, False))
        saved_as = self.service.save_project(SaveProjectRequest(second, saved.payload, first, saved.dxf_asset,
            state, saved.dxf_status_report, False))
        loaded = self.service.load_project(second)
        self.assertEqual(loaded.hydrated_project.dxf_import_state["waler_splits"], state["waler_splits"])
        self.assertEqual(loaded.payload["schema_version"], 6)
        resumed = DXFReviewWorkflow(DXFImporter(self.source).read(), self.source,
            initial_state=loaded.hydrated_project.dxf_import_state, resume_review=True)
        resumed.recognize(self.session.layer_roles)
        self.assertEqual(resumed.waler_splits, self.session.waler_splits)
        before_files = {str(path.relative_to(self.folder)): path.read_bytes() for path in self.folder.rglob("*") if path.is_file()}
        bad = copy.deepcopy(saved_as.payload)
        bad["dxf_import_state"]["waler_splits"]["operations"][0]["parent_elevation_ref"] = "missing"
        with self.assertRaises(ProjectPersistenceError):
            self.service.save_project(SaveProjectRequest(second, bad, second, saved_as.dxf_asset,
                bad["dxf_import_state"], saved_as.dxf_status_report, False))
        self.assertEqual({str(path.relative_to(self.folder)): path.read_bytes() for path in self.folder.rglob("*") if path.is_file()}, before_files)

    def test_completed_open_and_save_do_not_recognize_replay_or_solve(self):
        staged = self.service.stage_dxf_review_apply(ApplyDxfReviewRequest(ProjectDataModel(), DxfWorkflowStatus.REVIEW,
            "replace", self.session.result, self.session.serialize_review_state()))
        payload = self.payload(staged.project_data, staged.project_results, staged.dxf_import_state, DxfWorkflowStatus.COMPLETED)
        path = self.folder / "completed.json"
        with patch.object(DXFImporter, "convert", side_effect=AssertionError("recognition during save/open")), \
             patch("dxf_import.waler_split_replay.replay_waler_splits", side_effect=AssertionError("replay during save/open")), \
             patch("bracing_optimizer.algorithms.wales.evolve", side_effect=AssertionError("solver during save/open")):
            saved = self.service.save_project(SaveProjectRequest(path, payload, None, None, staged.dxf_import_state, None, False))
            loaded = self.service.load_project(path)
            rebuilt = self.payload(loaded.hydrated_project.project_data, loaded.hydrated_project.project_results,
                loaded.hydrated_project.dxf_import_state, DxfWorkflowStatus.COMPLETED)
        self.assertEqual(rebuilt["input_data"]["walers"], payload["input_data"]["walers"])
        self.assertEqual(rebuilt["dxf_import_state"]["waler_splits"], payload["dxf_import_state"]["waler_splits"])


if __name__ == "__main__":
    unittest.main()
