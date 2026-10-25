import copy
from pathlib import Path
import tempfile
import unittest

from bracing_optimizer.application.member_elevations import (
    empty_member_elevations, stage_member_elevation_edit,
)
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService,
)
from bracing_optimizer.infrastructure.project_persistence import (
    DxfAssetManager, DxfWorkflowStatus, ProjectPersistenceError, ProjectSerializer,
)
from tests.test_dxf_member_elevations import result, waler, workflow
from dxf_import.models import Beam


def project():
    return ProjectDataModel(walers=[dict(WalerID="W1", StartX=0, StartY=0, EndX=1000, EndY=0)])


def payload(data):
    return ProjectService().build_project_payload(BuildProjectPayloadRequest(
        "test", data, ProjectResultModel(), DxfWorkflowStatus.NONE, None, None,
    ))


class ProjectElevationTests(unittest.TestCase):
    def test_explicit_new_rows_default_to_zero_without_filling_loaded_rows(self):
        data = ProjectDataModel.from_case_data(project().to_case_data())
        self.assertEqual(data.member_elevations["walers"], {})
        new = {"WalerID": "W2"}
        data.walers.append(new)
        data.initialize_new_member_elevation("walers", new)
        self.assertEqual(data.member_elevations["walers"], {"W2": 0})
        # Generic replacement of persisted rows must not become creation.
        data.replace_table("walers", data.walers)
        self.assertNotIn("W1", data.member_elevations["walers"])
        data.replace_table("walers", [data.walers[0]])
        replacement = {"WalerID": "W2"}
        data.walers.append(replacement)
        data.initialize_new_member_elevation("walers", replacement)
        self.assertEqual(data.member_elevations["walers"]["W2"], 0)

    def test_main_unidentified_new_row_keeps_creation_through_staging(self):
        data = project()
        blank = {"WalerID": ""}
        data.walers.append(blank)
        data.initialize_new_member_elevation("walers", blank)
        staged = copy.deepcopy(data)
        staged.replace_row("walers", 1, {"WalerID": "W2"})
        self.assertEqual(staged.member_elevations["walers"], {"W2": 0})
        self.assertEqual(data.member_elevations["walers"], {})
        # A missing ID in an old loaded row does not assert new creation.
        legacy = ProjectDataModel(walers=[{"WalerID": ""}])
        legacy.replace_row("walers", 0, {"WalerID": "W9"})
        self.assertEqual(legacy.member_elevations["walers"], {})
    def test_individual_edit_stages_full_aggregate_and_rows_do_not_change(self):
        original = project()
        original.runtime_cache = {"sentinel": [1]}
        staged, changed = stage_member_elevation_edit(original, "walers", "W1", "-3.500")
        self.assertTrue(changed)
        self.assertEqual(staged.to_case_data(), original.to_case_data())
        self.assertEqual(staged.member_elevations["walers"], {"W1": -3500})
        self.assertEqual(original.member_elevations["walers"], {})
        self.assertEqual(staged.runtime_cache, original.runtime_cache)
        self.assertIsNot(staged.runtime_cache, original.runtime_cache)
        for text in ("", "-3.5000"):
            unchanged, changed = stage_member_elevation_edit(staged, "walers", "W1", text)
            self.assertFalse(changed)
            self.assertIs(unchanged, staged)

    def test_payload_hydrate_optional_block_and_strict_invalid_metadata(self):
        data, _ = stage_member_elevation_edit(project(), "walers", "W1", "0")
        saved = payload(data)
        self.assertEqual(saved["member_elevations"]["walers"], {"W1": 0})
        ProjectSerializer.validate_for_load(saved)
        hydrated = ProjectService().hydrate_project(saved)
        self.assertEqual(hydrated.project_data.member_elevations, data.member_elevations)
        self.assertNotIn("member_elevations", payload(project()))
        for invalid in (None, {}, {**empty_member_elevations(), "format_version": 2},
                        {**empty_member_elevations(), "walers": {"MISSING": 0}},
                        {**empty_member_elevations(), "walers": {"W1": True}},
                        {**empty_member_elevations(), "walers": {"W1": 3.5}}):
            bad = copy.deepcopy(saved)
            bad["member_elevations"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ProjectPersistenceError):
                ProjectSerializer.validate_for_load(bad)

    def test_explicit_rename_delete_reuse_and_reorder(self):
        data, _ = stage_member_elevation_edit(project(), "walers", "W1", "-3.5")
        data.replace_row("walers", 0, {**data.walers[0], "WalerID": "W9"})
        self.assertEqual(data.member_elevations["walers"], {"W9": -3500})
        data.replace_table("walers", [])
        data.replace_table("walers", project().walers)
        self.assertEqual(data.member_elevations["walers"], {})
        data.member_elevations["walers"]["BAD"] = 7
        with self.assertRaisesRegex(ValueError, "BAD"):
            payload(data)
        self.assertEqual(data.member_elevations["walers"]["BAD"], 7)

    def test_invalid_references_refuse_save_before_files_or_directories(self):
        saved = payload(project())
        saved["member_elevations"] = {**empty_member_elevations(), "walers": {"MISSING": -3500}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "new" / "project.json"
            with self.assertRaisesRegex(ProjectPersistenceError, "MISSING"):
                DxfAssetManager().save_project(path, saved, active_source=None, existing_asset=None)
            self.assertFalse(path.parent.exists())
            self.assertEqual(saved["member_elevations"]["walers"], {"MISSING": -3500})

    def test_append_uses_same_conversion_mapping_and_replace_retires_formal_values(self):
        old, _ = stage_member_elevation_edit(project(), "walers", "W1", "-3")
        session = workflow(result(walers=(waler(),)))
        session.set_member_elevation("waler", "W1", "-4")
        for mode in ("append", "replace"):
            adopted = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
                old, DxfWorkflowStatus.REVIEW, mode, session.result, session.serialize_review_state(),
            ))
            values = adopted.project_data.member_elevations["walers"]
            self.assertEqual(values, {"W1": -3000, "W2": -4000} if mode == "append" else {"W1": -4000})
        self.assertEqual(old.member_elevations["walers"], {"W1": -3000})

    def test_completed_auxiliary_values_survive_save_as_load(self):
        beam = Beam("BM1", (0., 0.), (1000., 0.), "B", ("HB",), ("LINE",), "line", False, 0., 1.)
        session = workflow(result(beams=(beam,)))
        session.set_member_elevation("beam", "BM1", "-4")
        state = session.serialize_review_state()
        adopted = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
            project(), DxfWorkflowStatus.REVIEW, "append", session.result, state))
        saved = ProjectService().build_project_payload(BuildProjectPayloadRequest(
            "test", adopted.project_data, ProjectResultModel(), DxfWorkflowStatus.COMPLETED,
            adopted.dxf_import_state, None))
        with tempfile.TemporaryDirectory() as folder:
            first = Path(folder) / "first.json"
            second = Path(folder) / "save-as" / "project.json"
            for path in (first, second):
                DxfAssetManager().save_project(path, saved, active_source=None, existing_asset=None)
                loaded = ProjectService().load_project(path)
                record, = loaded.hydrated_project.dxf_import_state["center_elevations"]["assignments"]
                self.assertEqual((record["identity"], record["value_mm"]), ("beam:HB", -4000))
                self.assertEqual(loaded.hydrated_project.workflow_status, DxfWorkflowStatus.COMPLETED)
