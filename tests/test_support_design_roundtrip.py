import copy
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from bracing_optimizer.algorithms import support
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import ProjectService, BuildProjectPayloadRequest, ApplyDxfReviewRequest, SaveProjectRequest
from bracing_optimizer.application.result_validation import ensure_validation_fresh
from bracing_optimizer.application.support_design_editing import SupportDesignEditing
from bracing_optimizer.domain.support_design import rename_support_form
from bracing_optimizer.infrastructure.project_persistence import ProjectSerializer, DxfWorkflowStatus, ProjectPersistenceError
from dxf_import.importer import DXFImporter
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.design_zones import ReviewDesignState
from dxf_import.models import DXFImportError, GeometryTolerances
from dxf_import.waler_loose_line_recognition import waler_loose_policy_signature
from dxf_import.source_exclusion import source_file_fingerprint
from tests import test_support_design_regrouping as regroup_fixtures
from tests import test_support_design_result_changes as material_fixtures
from tests import test_support_design_form_ids as form_id_fixtures
from tests.test_support_design_integration import formal_result, design
from tests.test_dxf_review_workflow import create_dxf


def _project_tmp_dir() -> Path:
    """Return the git-ignored project tmp folder, creating it for clean checkouts."""
    path = Path(__file__).resolve().parents[1] / "tmp"
    path.mkdir(exist_ok=True)
    return path


class SupportDesignRoundtripTests(unittest.TestCase):
    def payload(self, data, results, state=None):
        return ProjectService().build_project_payload(BuildProjectPayloadRequest(
            "往返專案", data, results, DxfWorkflowStatus.NONE, state, None))

    def test_material_invalid_all_versions_restore_as_pending_without_evaluator(self):
        from tests.test_result_history_legacy_fixtures import legacy_project
        payload = legacy_project("material_issues")
        before = copy.deepcopy(payload)
        with patch.object(support, "evaluate_single_support", side_effect=AssertionError("loader evaluated")), \
             patch.object(support, "validate_support_layout", side_effect=AssertionError("loader revalidated")):
            ProjectSerializer.validate_for_load(payload)
            loaded = ProjectService().hydrate_project(payload)
            saved = self.payload(loaded.project_data, loaded.project_results)
            ProjectSerializer.validate_for_load(saved)
            reopened = ProjectService().hydrate_project(saved)
        self.assertEqual(payload, before)
        self.assertEqual(saved["schema_version"], 6)
        self.assertEqual(reopened.project_results.to_payload([]), loaded.project_results.to_payload([]))
        self.assertEqual(loaded.project_results.last_calculated_time, "original-time")
        self.assertTrue(all(v["state"] == "pending" for v in loaded.project_results.current_validation["plans"].values()))
        self.assertEqual(len(loaded.project_results.plan_records), 6)
        self.assertEqual(saved["support_design_settings"], payload["support_design_settings"])

    def test_cross_zone_shared_sources_and_independent_candidates_survive_roundtrip(self):
        from tests.test_result_history_legacy_fixtures import legacy_project
        payload = legacy_project("shared_split")
        ProjectSerializer.validate_for_load(payload)
        with patch.object(support, "evaluate_single_support", side_effect=AssertionError("loader evaluated")):
            loaded = ProjectService().hydrate_project(payload)
            saved = self.payload(loaded.project_data, loaded.project_results)
            reopened = ProjectService().hydrate_project(saved)
        model = loaded.project_results
        self.assertEqual(len(model.batches), 2)
        self.assertEqual(len(model.plan_records), 6)
        self.assertEqual(reopened.project_results.to_payload([]), model.to_payload([]))
        self.assertNotIn("retained_design_source", str(saved["result"]))
        for batch in model.batches.values():
            self.assertCountEqual([model.plan_records[key].member_id for key in batch.plan_ids], ["S1", "S2", "S3"])
            self.assertEqual(batch.source, "legacy-import")
        damaged = copy.deepcopy(payload)
        del damaged["result"]["best_solution"]["result_items"][0]["retained_design_source"]
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate_for_load(damaged)

    def test_custom_form_ids_and_review_original_zone_ids_are_independent_after_reopen(self):
        fixture = material_fixtures.SupportDesignMaterialChangesTests()
        fixture.setUp()
        current = fixture.data
        current.support_design_settings = design("甲")
        result = formal_result()
        state = {**result.to_debug_dict(), "support_design_settings":
            ReviewDesignState(rename_support_form(design("乙", "B區"), "T01", "ST-B"), (("strut:A", "Z01"),)).to_data()}
        adopted = ProjectService().stage_dxf_review_apply(ApplyDxfReviewRequest(
            current, DxfWorkflowStatus.REVIEW, "append", result, state))
        payload = self.payload(adopted.project_data, adopted.project_results, adopted.dxf_import_state)
        ProjectSerializer.validate_for_load(payload)
        loaded = ProjectService().hydrate_project(payload)
        rebuilt = self.payload(loaded.project_data, loaded.project_results, loaded.dxf_import_state)
        self.assertEqual(rebuilt["support_design_settings"], payload["support_design_settings"])
        self.assertEqual(rebuilt["dxf_import_state"]["support_design_settings"], state["support_design_settings"])
        self.assertEqual([form.id for form in loaded.project_data.support_design_settings.forms], ["T01", "ST-B"])
        self.assertNotEqual(loaded.project_data.support_design_settings.zones[-1].id, "Z01")

    def test_renamed_form_proof_survives_real_save_save_as_and_open(self):
        helper = form_id_fixtures.FormIdHistoryTests()
        for state in ("passed", "failed", "incomplete", "pending"):
            with self.subTest(state=state), tempfile.TemporaryDirectory(dir=_project_tmp_dir()) as directory:
                fixture, _validator = helper.make(state)
                prepared = SupportDesignEditing().prepare(fixture.data, fixture.results, helper.request(fixture))
                payload = self.payload(prepared.project_data, prepared.project_results)
                before = copy.deepcopy(prepared.project_results.current_validation)
                first, second = Path(directory) / "one.json", Path(directory) / "two.json"
                service = ProjectService()
                with patch.object(support, "evaluate_single_support", side_effect=AssertionError("load searched")), \
                     patch.object(support, "validate_support_layout", side_effect=AssertionError("load evaluated")):
                    saved = service.save_project(SaveProjectRequest(first, payload, None, None, None, None, False))
                    again = service.save_project(SaveProjectRequest(second, saved.payload, first, None, None, None, False))
                    loaded = service.load_project(second)
                    data, results = loaded.hydrated_project.project_data, loaded.hydrated_project.project_results
                    self.assertTrue(ensure_validation_fresh(data, results))
                self.assertEqual(again.payload["schema_version"], 6)
                self.assertEqual(data.support_design_settings.forms[0].id, "ST-A")
                self.assertEqual(data.support_design_settings.forms[0].name, fixture.settings.forms[0].name)
                self.assertEqual(results.current_validation, before)
                self.assertEqual(results.plan_records, prepared.project_results.plan_records)
                self.assertEqual(results.batches, prepared.project_results.batches)
                self.assertEqual(results.selected_plan_ids, prepared.project_results.selected_plan_ids)

    def test_schema4_catalog_with_historical_remapped_ids_remains_readable(self):
        # Use a frozen old-format payload, never today's append producer.
        from tests.test_result_history_legacy_fixtures import legacy_project
        payload = legacy_project("material_issues")
        catalog = payload["support_design_settings"]
        old_id = catalog["forms"][0]["id"]
        catalog["forms"][0]["id"] = "T01"
        for zone in catalog["zones"]:
            if zone["form_id"] == old_id:
                zone["form_id"] = "T01"
        catalog["forms"].append({"id": "T02", "name": "舊附加型式", "material_spec": ""})
        catalog["zones"].append({"id": "Z02", "name": "舊附加區", "form_id": "T02"})
        before = copy.deepcopy(payload)
        ProjectSerializer.validate_for_load(payload)
        loaded = ProjectService().hydrate_project(payload)
        saved = self.payload(loaded.project_data, loaded.project_results)
        self.assertEqual(payload, before)
        self.assertEqual(saved["schema_version"], 6)
        self.assertEqual(saved["support_design_settings"], catalog)
        self.assertEqual([form.id for form in loaded.project_data.support_design_settings.forms], ["T01", "T02"])

    def test_review_pause_resume_preserves_unconfirmed_assignment_and_legacy_rejects_block(self):
        with tempfile.TemporaryDirectory(dir=_project_tmp_dir()) as directory:
            source = create_dxf(Path(directory) / "review.dxf")
            importer = DXFImporter(source).read()
            result = replace(formal_result(), source_path=str(source), source_fingerprint=source_file_fingerprint(source),
                             waler_loose_geometry_policy=waler_loose_policy_signature(),
                             waler_loose_geometry_tolerances=GeometryTolerances())
            workflow = DXFReviewWorkflow(importer, source, initial_world_result=result, support_design_enabled=True)
            workflow.set_support_design_settings(rename_support_form(design(), "T01", "ST-Review"), {"strut:A": "Z01"},
                expected_revision=workflow.revision, source_fingerprint=result.source_fingerprint)
            state = workflow.serialize_review_state()
            self.assertFalse(workflow.review_confirmations)
            resumed = DXFReviewWorkflow(importer, source, initial_state=state, initial_world_result=workflow.world_result,
                                         resume_review=True, support_design_enabled=True)
            self.assertEqual(resumed.support_design_state, workflow.support_design_state)
            self.assertEqual(resumed.support_design_state.settings.forms[0].id, "ST-Review")
            self.assertEqual(resumed.support_design_entries()[0].zone_id, "Z01")
            self.assertFalse(resumed.review_confirmations)
            self.assertNotIn("width_comparison", resumed.serialize_review_state()["support_design_settings"])
            with self.assertRaisesRegex(ValueError, "legacy"):
                DXFReviewWorkflow(importer, source, initial_state=state)
            with self.assertRaises(DXFImportError):
                DXFReviewWorkflow(importer, source, initial_state={**state, "source_fingerprint": "OTHER"},
                                  support_design_enabled=True)

    def test_compatible_recovery_rebinds_catalog_with_existing_proven_matching(self):
        from tests.test_dxf_review_recovery import ReviewRecoveryPlannerTests
        fixture = ReviewRecoveryPlannerTests()
        state, candidate = fixture.compatible_fixture()
        source = state["converted"]["struts"][0]["source_handles"][0]
        from dxf_import.source_exclusion import canonical_source_identity
        key = canonical_source_identity("strut", (source,))
        state["support_design_settings"] = ReviewDesignState(design(), ((key, "Z01"),)).to_data()
        result = fixture.planner(candidate, {}).plan("candidate.dxf", "NEW", state, "BASE")
        self.assertIsNotNone(result.plan, result.detail_lines)
        recovered = result.plan.stage.copy_recovered_state()["support_design_settings"]
        self.assertEqual(recovered["forms"], state["support_design_settings"]["forms"])
        matched = next(match for match in result.plan.member_matches if match.role == "strut")
        target = canonical_source_identity("strut", matched.candidate_handles)
        self.assertEqual(recovered["assignments"], {target: "Z01"})


if __name__ == "__main__":
    unittest.main()
