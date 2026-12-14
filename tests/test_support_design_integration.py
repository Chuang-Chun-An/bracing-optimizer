import copy
import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from bracing_optimizer.application.project_checks import check_project
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService, SaveProjectRequest,
)
from bracing_optimizer.application.project_solver_readiness import CalculationOperation
from bracing_optimizer.application.solver_input_builder import SupportInputBuilder, SolverInputBuildError
from bracing_optimizer.application.support_design_settings import source_width_for_strut
from bracing_optimizer.domain.support_design import SupportDesignSettings, SupportForm, DesignZone, rename_support_form
from bracing_optimizer.infrastructure.project_persistence import DxfWorkflowStatus, ProjectSerializer, ProjectPersistenceError
from dxf_import.design_zones import ReviewDesignState, review_design_from_data, rebind_review_design
from dxf_import.models import DXFImportResult, Strut, Waler
from tests.test_engineering_input_change_impact import project


def _project_tmp_dir() -> Path:
    """Return the git-ignored project tmp folder, creating it for clean checkouts."""
    path = Path(__file__).resolve().parents[1] / "tmp"
    path.mkdir(exist_ok=True)
    return path


def design(spec="", name="Z1"):
    return SupportDesignSettings((SupportForm("T01", "型式", spec),), (DesignZone("Z01", name, "T01"),))


def formal_result():
    walers = tuple(Waler(identifier, (0., y), (10000., y), "W", (handle,), ("LINE",),
                        "auto", True, 350., 1.)
                   for identifier, y, handle in (("W1", 0., "10"), ("W2", 10000., "20")))
    strut = Strut("S1", (1000., 0.), (1000., 10000.), "S", ("A",), ("LINE",),
                  "auto", True, 350., "W1", "W2", 1., material_spec="自動材料", material_spec_source="auto_width")
    return DXFImportResult("source.dxf", ("W", "S"), {}, (), walers, (strut,), (), (), (), {},
                           source_fingerprint="FP", layer_classification={"W": "waler", "S": "strut"})


class SupportDesignReadinessTests(unittest.TestCase):
    def setUp(self):
        self.data = project()
        self.data.support_design_settings = design()

    def test_selected_blank_material_matches_legacy_configs_and_does_not_change_jacks(self):
        legacy = copy.deepcopy(self.data)
        legacy.support_design_settings = None
        builder = SupportInputBuilder()
        self.assertEqual(builder.build_zone(self.data, "Z1"), builder.build_zone(legacy, "Z1"))
        self.assertTrue(check_project(self.data).can_execute(CalculationOperation.SUPPORT_ZONE, "Z1"))

    def test_unselected_form_is_scoped_preparation_issue_and_builder_blocks(self):
        self.data.support_design_settings = SupportDesignSettings(zones=(DesignZone("Z01", "Z1"),))
        report = check_project(self.data)
        self.assertTrue(report.basic_valid)
        self.assertTrue(any("型式" in issue.message for issue in report.blockers(CalculationOperation.SUPPORT_ZONE, "Z1")))
        self.assertTrue(report.can_execute(CalculationOperation.SINGLE_WALER, "W1"))
        with self.assertRaises(SolverInputBuildError):
            SupportInputBuilder().build_one(self.data, "S1")

    def test_other_zone_missing_form_does_not_block_ready_zone_or_waler(self):
        self.data.support_design_settings = replace(design(), zones=(*design().zones, DesignZone("Z02", "B區")))
        self.data.struts[2]["Zoning"] = "B區"
        report = check_project(self.data)
        self.assertTrue(report.can_execute(CalculationOperation.SUPPORT_ZONE, "Z1"))
        self.assertFalse(report.can_execute(CalculationOperation.SUPPORT_ZONE, "B區"))
        self.assertEqual(len(SupportInputBuilder().build_zone(self.data, "Z1").configs), 2)

    def test_legacy_does_not_require_catalog_or_form(self):
        self.data.support_design_settings = None
        self.assertTrue(check_project(self.data).can_execute(CalculationOperation.SUPPORT_ZONE, "Z1"))

    def test_unzoned_and_shared_cross_zone_are_diagnosed_without_automatic_repair(self):
        self.data.struts[0]["Zoning"] = ""
        self.assertFalse(check_project(self.data).can_execute(CalculationOperation.SINGLE_SUPPORT, "S1"))
        self.data.support_design_settings = replace(design(), zones=(*design().zones, DesignZone("Z02", "B區", "T01")))
        self.data.struts[0]["Zoning"] = "B區"
        for row in self.data.struts[:2]:
            row["SharedLayoutGroup"] = "G1"
        before = copy.deepcopy(self.data.struts)
        report = check_project(self.data)
        self.assertFalse(report.basic_valid)
        self.assertTrue(any("相同分區" in issue.message and "G1" in issue.message for issue in report.basic.errors))
        self.assertEqual(self.data.struts, before)


class SupportDesignPersistenceTests(unittest.TestCase):
    def setUp(self):
        self.service = ProjectService()

    def payload(self, data, state=None):
        return self.service.build_project_payload(BuildProjectPayloadRequest(
            "專案", data, ProjectResultModel(), DxfWorkflowStatus.NONE, state, None))

    def test_empty_v1_and_legacy_roundtrip_keep_distinct_modes(self):
        for data, is_new in ((ProjectDataModel.new_project(), True), (ProjectDataModel(), False)):
            with self.subTest(is_new=is_new):
                payload = self.payload(data)
                self.assertEqual("support_design_settings" in payload, is_new)
                ProjectSerializer.validate(payload)
                loaded = self.service.hydrate_project(json.loads(json.dumps(payload)))
                self.assertEqual(loaded.project_data.support_design_settings, data.support_design_settings)
                self.assertEqual("support_design_settings" in self.payload(loaded.project_data), is_new)

    def test_save_save_as_open_preserve_catalog_and_historical_review_independently(self):
        data = project()
        data.support_design_settings = design()
        state = {"support_design_settings": ReviewDesignState(design(name="歷史區"), (("strut:A", "Z01"),)).to_data()}
        payload = self.payload(data, state)
        with tempfile.TemporaryDirectory(dir=_project_tmp_dir()) as directory:
            first, second = Path(directory) / "one.json", Path(directory) / "two.json"
            saved = self.service.save_project(SaveProjectRequest(first, payload, None, None, state, None, False))
            again = self.service.save_project(SaveProjectRequest(second, saved.payload, first, None, state, None, False))
            loaded = self.service.load_project(second)
            self.assertEqual(loaded.hydrated_project.project_data.support_design_settings, data.support_design_settings)
            self.assertEqual(loaded.payload["dxf_import_state"], state)
            self.assertEqual(again.payload["schema_version"], 6)

    def test_invalid_present_blocks_and_wrong_projection_never_fall_back_to_legacy(self):
        payload = self.payload(ProjectDataModel.new_project())
        for value in (None, {}, {"format_version": 2, "forms": [], "zones": []}):
            with self.subTest(value=value), self.assertRaises(ProjectPersistenceError) as caught:
                ProjectSerializer.validate({**payload, "support_design_settings": value})
            self.assertEqual(caught.exception.stage, "設計分區與型式驗證失敗")
        data = project()
        data.support_design_settings = design()
        payload = self.payload(data)
        payload["input_data"]["struts"][0]["material_spec"] = "錯誤材料"
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate(payload)

    def test_review_structure_and_legacy_contradiction_rejected_before_write(self):
        state = {"support_design_settings": ReviewDesignState(design(), (("strut:A", "Z01"),)).to_data()}
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate(self.payload(ProjectDataModel(), state))
        state["support_design_settings"]["assignments"]["strut:A"] = "UNKNOWN"
        with self.assertRaises(ProjectPersistenceError):
            ProjectSerializer.validate(self.payload(ProjectDataModel.new_project(), state))


class SupportDesignImportTests(unittest.TestCase):
    def setUp(self):
        self.service = ProjectService()
        self.result = formal_result()
        self.current = ProjectDataModel(support_design_settings=SupportDesignSettings(), material_specs=[{"Usage": "支撐", "Spec": spec} for spec in ("甲", "乙")])
        self.current.support_design_settings = design("甲", "A區")
        self.incoming = rename_support_form(design("乙", "B區"), "T01", "ST-B")
        self.state = {**self.result.to_debug_dict(), "support_design_settings":
            ReviewDesignState(self.incoming, (("strut:A", "Z01"),)).to_data()}

    def stage(self, mode="append", current=None, state=None):
        return self.service.stage_dxf_review_apply(ApplyDxfReviewRequest(
            self.current if current is None else current, DxfWorkflowStatus.REVIEW, mode,
            self.result, self.state if state is None else state))

    def test_real_dxf_port_append_keeps_independent_ids_and_source_width(self):
        self.current.struts = ProjectDataModel(struts=[{"StrutID": "S1", "Zoning": "A區", "material_spec": "甲"}]).struts
        before, state = copy.deepcopy(self.current), copy.deepcopy(self.state)
        outcome = self.stage()
        settings = outcome.project_data.support_design_settings
        self.assertEqual([(form.id, form.material_spec) for form in settings.forms], [("T01", "甲"), ("ST-B", "乙")])
        self.assertEqual([(row["Zoning"], row["material_spec"]) for row in outcome.project_data.struts], [("A區", "甲"), ("B區", "乙")])
        new_id = outcome.project_data.struts[-1]["StrutID"]
        self.assertNotEqual(new_id, "S1")
        self.assertEqual(source_width_for_strut(outcome.dxf_import_state, new_id), 350.)
        self.assertEqual(self.current.__dict__, before.__dict__)
        self.assertEqual(self.state, state)

    def test_id_allocation_reserves_other_incoming_ids_and_duplicate_form_names(self):
        settings = replace(self.incoming,
            forms=(*self.incoming.forms, SupportForm("T02", "型式", "乙")),
            zones=(*self.incoming.zones, DesignZone("Z02", "C區", "T02")))
        self.state["support_design_settings"] = ReviewDesignState(settings, (("strut:A", "Z01"),)).to_data()
        outcome = self.stage()
        adopted = outcome.project_data.support_design_settings
        self.assertEqual([form.id for form in adopted.forms], ["T01", "ST-B", "T02"])
        self.assertEqual([zone.id for zone in adopted.zones], ["Z01", "Z03", "Z02"])
        self.assertEqual(adopted.zones[1].form_id, "ST-B")

    def test_colliding_form_ids_reject_same_and_different_material_before_adoption(self):
        for spec in ("甲", "乙"):
            with self.subTest(material=spec):
                incoming = design(spec, "B區")
                state = copy.deepcopy(self.state)
                state["support_design_settings"] = ReviewDesignState(incoming, (("strut:A", "Z01"),)).to_data()
                before = copy.deepcopy((self.current.__dict__, state))
                with self.assertRaisesRegex(ValueError, "識別碼衝突：T01.*修改識別碼"):
                    self.stage(state=state)
                self.assertEqual((self.current.__dict__, state), before)
                self.assertEqual(self.stage("replace", state=state).project_data.support_design_settings, incoming)

    def test_every_form_conflict_is_reported_and_corrected_ids_survive_retry(self):
        self.current.support_design_settings = replace(self.current.support_design_settings,
            forms=(*self.current.support_design_settings.forms, SupportForm("ST-B", "同名", "乙")))
        incoming = replace(self.incoming, forms=(SupportForm("T01", "同名", "甲"), *self.incoming.forms))
        state = copy.deepcopy(self.state)
        state["support_design_settings"] = ReviewDesignState(incoming, (("strut:A", "Z01"),)).to_data()
        before = copy.deepcopy(self.current.__dict__)
        with self.assertRaisesRegex(ValueError, "T01、ST-B"):
            self.stage(state=state)
        self.assertEqual(self.current.__dict__, before)
        incoming = rename_support_form(rename_support_form(incoming, "T01", "自訂-A"), "ST-B", "自訂-B")
        state["support_design_settings"] = ReviewDesignState(incoming, (("strut:A", "Z01"),)).to_data()
        adopted = self.stage(state=state).project_data.support_design_settings
        self.assertEqual([form.id for form in adopted.forms], ["T01", "ST-B", "自訂-A", "自訂-B"])
        self.assertEqual(adopted.zones[-1].form_id, "自訂-B")

    def test_collision_never_touches_staged_rows_or_allocates_zone_ids(self):
        from bracing_optimizer.application.support_design_import import stage_design_import
        rows = [{"StrutID": "new-S1", "Zoning": "unchanged", "material_spec": "original"}]
        before = copy.deepcopy(rows)
        with patch("bracing_optimizer.application.support_design_import._allocate_ids",
                   side_effect=AssertionError("allocated before rejecting form IDs")):
            with self.assertRaisesRegex(ValueError, "識別碼衝突"):
                stage_design_import(self.current.support_design_settings, design("甲", "B區"),
                                    {"S1": "Z01"}, {"S1": "new-S1"}, rows, append=True)
        self.assertEqual(rows, before)

    def test_conflict_failure_retry_and_replace_do_not_partially_adopt(self):
        self.state["support_design_settings"]["zones"][0]["name"] = " a區 "
        before = copy.deepcopy(self.current.__dict__)
        with self.assertRaisesRegex(ValueError, "衝突"):
            self.stage()
        self.assertEqual(self.current.__dict__, before)
        self.state["support_design_settings"]["zones"][0]["name"] = "B區"
        self.assertEqual(len(self.stage().project_data.support_design_settings.forms), 2)
        replaced = self.stage("replace")
        self.assertEqual(replaced.project_data.support_design_settings, self.incoming)
        self.assertEqual(replaced.project_data.material_specs, self.current.material_specs)
        self.assertFalse(replaced.project_results.result_items)

    def test_unassigned_imports_blank_and_pending_or_wrong_source_stops_handoff(self):
        state = copy.deepcopy(self.state)
        state["support_design_settings"]["assignments"] = {}
        self.assertEqual(self.stage(state=state).project_data.struts[0]["material_spec"], "")
        for source in ("strut:MISSING", "strut:pending:A"):
            state["support_design_settings"]["assignments"] = {source: "Z01"}
            with self.assertRaisesRegex(ValueError, "待處理"):
                self.stage(state=state)
        state = {**self.state, "source_fingerprint": "STALE"}
        with self.assertRaisesRegex(ValueError, "來源已變更"):
            self.stage(state=state)

    def test_stale_formal_mapping_does_not_adopt_or_consume_ids_and_retry_rebuilds_it(self):
        original = DXFImportResult.to_project_rows_with_mapping
        def stale(result, existing_rows=None):
            rows, mapping = original(result, existing_rows)
            mapping["strut"]["S1"] = "MISSING"
            return rows, mapping
        before = copy.deepcopy(self.current.__dict__)
        with patch.object(DXFImportResult, "to_project_rows_with_mapping", new=stale):
            with self.assertRaisesRegex(ValueError, "mapping"):
                self.stage()
        self.assertEqual(self.current.__dict__, before)
        first, second = self.stage(), self.stage()
        self.assertEqual(first.project_data.to_case_data(), second.project_data.to_case_data())
        self.assertEqual(first.project_data.support_design_settings, second.project_data.support_design_settings)

    def test_legacy_import_preserves_original_material_without_catalog(self):
        legacy = ProjectDataModel(material_specs=self.current.material_specs)
        state = {key: value for key, value in self.state.items() if key != "support_design_settings"}
        outcome = self.stage(current=legacy, state=state)
        self.assertIsNone(outcome.project_data.support_design_settings)
        self.assertEqual(outcome.project_data.struts[0]["material_spec"], "自動材料")
        with self.assertRaisesRegex(ValueError, "legacy"):
            self.stage(current=legacy)

    def test_source_width_never_uses_display_id_or_unreliable_metadata(self):
        state = {"converted": {"struts": [{"id": "S1", "source_handles": ["A"], "source_width": 350.}]}}
        self.assertIsNone(source_width_for_strut(state, "S1"))
        state["converted"]["struts"][0]["project_id"] = "S1"
        self.assertEqual(source_width_for_strut(state, "S1"), 350.)
        for value in (None, 0., -1., float("nan"), True):
            state["converted"]["struts"][0]["source_width"] = value
            self.assertIsNone(source_width_for_strut(state, "S1"))

    def test_recovery_only_uses_explicit_unique_source_mapping_and_keeps_pending(self):
        state = ReviewDesignState(self.incoming, (("strut:A", "Z01"), ("strut:B", "Z01")))
        rebound = rebind_review_design(state, {"strut:A": "strut:C"})
        self.assertEqual(dict(rebound.assignments), {"strut:C": "Z01", "strut:pending:B": "Z01"})
        self.assertEqual(review_design_from_data(rebound.to_data()), rebound)
        mixed = rebind_review_design(state, {"strut:A": "strut:C", "strut:B": "strut:C"})
        self.assertTrue(all(key.startswith("strut:pending:") for key, _ in mixed.assignments))


class SupportDesignCadBoundaryTests(unittest.TestCase):
    def test_new_cad_support_stays_unassigned_and_geometry_update_keeps_existing_design(self):
        from tests.test_cad_builder_integration import CADBuilderIntegrationTests
        fixture = CADBuilderIntegrationTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        walers, strut = fixture.project_geometry()
        strut["SharedLayoutGroup"] = ""
        app = fixture.main_app_for_cad_import(walers=walers)
        app.struts = [strut]
        app.project_data.material_specs.append({"Usage": "支撐", "Spec": "H400x400"})
        app.project_data.support_design_settings = design("H400x400", "Z9")
        event = {"event_id": "new-v1", "type": "strut", "operation": "add", "coordinate_space": "WCS",
                 "data": {"StartX": 200, "StartY": 0, "EndX": 200, "EndY": 1000,
                          "Zoning": "外部自由輸入", "material_spec": "H400x400"}}
        staged, _, _, _ = app._stage_cad_event(event)
        added = staged.runtime_state.project_data.struts[-1]
        self.assertEqual((added["Zoning"], added["material_spec"]), ("", ""))
        self.assertEqual(app.struts[0]["Zoning"], "Z9")
        update, _, _, _ = app._stage_cad_event(fixture.update_event(start=(200, 0), end=(200, 1000)))
        row = update.runtime_state.project_data.struts[0]
        self.assertEqual((row["Zoning"], row["material_spec"]), ("Z9", "H400x400"))


if __name__ == "__main__":
    unittest.main()
