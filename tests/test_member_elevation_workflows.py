"""Elevation workflow boundaries: UI commands, atomic adoption and disk round trips."""

import copy
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock
from types import SimpleNamespace

from bracing_optimizer.application.member_elevations import empty_member_elevations
from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.project_service import ApplyDxfReviewRequest, BuildProjectPayloadRequest, ProjectService
from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfWorkflowStatus, ProjectPersistenceError
from dxf_import.dialog import DXFImportDialog
from dxf_import.models import Beam, Brace, Column, CornerBrace, Strut
from tests.test_dxf_member_elevations import result, waler, workflow
from tests.test_project_state_transactions import ProjectStateTransactionFixture


class Variable:
    def __init__(self, value=""):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class MainElevationWorkflowTests(ProjectStateTransactionFixture):
    def test_main_rename_delete_reuse_and_reorder_track_metadata_by_id(self):
        from tests.test_main_project_editing import MainProjectEditingTests
        app = MainProjectEditingTests().make_app()
        app._refresh_tree = Mock()
        app.project_data.member_elevations["walers"]["W1"] = -3500
        changed, _, error = app._commit_project_field_edit("walers", 0, "WalerID", "W9")
        self.assertTrue(changed, error)
        self.assertEqual(app.project_data.member_elevations["walers"], {"W9": -3500})
        app.walers = [*app.walers, {"WalerID": "W2"}]
        changed, _, error = app._commit_project_field_edit("walers", 0, "WalerID", "W2")
        self.assertFalse(changed)
        self.assertTrue(error)
        self.assertEqual(app.project_data.member_elevations["walers"], {"W9": -3500})
        app.walers = list(reversed(app.walers))
        self.assertEqual(app.project_data.member_elevations["walers"], {"W9": -3500})
        app.current_table = "walers"
        app.treeviews["walers"].selected = ("walers_1",)
        app._confirm_engineering_impact = Mock(return_value=True)
        app.delete_row()
        self.assertEqual(app.project_data.member_elevations["walers"], {})
        app.walers = [*app.walers, {"WalerID": "W9"}]
        self.assertNotIn("W9", app.project_data.member_elevations["walers"])

    def test_cad_update_keeps_height_and_new_row_starts_at_zero(self):
        from tests.test_cad_builder_integration import CADBuilderIntegrationTests
        fixture = CADBuilderIntegrationTests()
        fixture.setUp()
        self.addCleanup(fixture.tearDown)
        walers, strut = fixture.project_geometry()
        app = fixture.main_app_for_cad_import(walers=walers)
        app.struts = [strut]
        app.project_data.member_elevations["struts"]["S5"] = -3500
        staged, _, _, _ = app._stage_cad_event(fixture.update_event(start=(200, 0), end=(200, 1000)))
        self.assertEqual(staged.runtime_state.project_data.member_elevations["struts"], {"S5": -3500})
        self.assertEqual(app.struts[0]["StartX"], 100)
        added, _, _, _ = app._stage_cad_event({"event_id": "new-waler", "type": "waler", "operation": "add",
            "coordinate_space": "WCS", "data": {"StartX": 0, "StartY": 2000, "EndX": 2000, "EndY": 2000}})
        self.assertEqual(added.runtime_state.project_data.member_elevations["struts"], {"S5": -3500})
        self.assertEqual(added.runtime_state.project_data.member_elevations["walers"], {"W3": 0})

    def test_height_only_edit_preserves_results_caches_xy_binding_and_blank_is_noop(self):
        app = self.build_app()
        app.project_data.replace_table("struts", [{"StrutID": "S1"}])
        app.project_data.replace_table("braces", [{"BraceID": "B1"}])
        original_rows = app.project_data.to_case_data()
        results, memory, cache, binding = app._project_results, app.solver_memory, app.support_candidate_cache, app.dxf_last_import_debug
        for table, identifier in (("walers", "W1"), ("struts", "S1"), ("braces", "B1")):
            self.assertTrue(app._commit_member_center_elevation(table, 0, "-3.501", expected_id=identifier))
            self.assertEqual(app.project_data.member_elevations[table][identifier], -3501)
        self.assertEqual(app.project_data.to_case_data(), original_rows)
        self.assertTrue(app.project_dirty)
        self.assertEqual(next(iter(app._project_results.plan_records.values())).pieces, (("steel", 1000),))
        self.assertEqual(app._project_results.current_validation["combination"]["state"], "pending")
        self.assertEqual(app.solver_memory, {})
        self.assertEqual(app.support_candidate_cache, {})
        self.assertIs(app.dxf_last_import_debug, binding)
        app.project_dirty = False
        data = app.project_data
        for text in ("", "  ", "-3.5010"):
            self.assertFalse(app._commit_member_center_elevation("walers", 0, text))
            self.assertFalse(app.project_dirty)
            self.assertIs(app.project_data, data)

    def test_stale_selection_invalid_value_and_mutation_guard_preserve_old_state(self):
        app = self.build_app()
        before = app.project_data
        for expected_id, text in (("W9", "-3"), ("W1", "NaN"), ("W1", "1.0001")):
            with self.subTest(expected_id=expected_id, text=text), self.assertRaises(ValueError):
                app._commit_member_center_elevation("walers", 0, text, expected_id=expected_id)
            self.assertIs(app.project_data, before)
            self.assertFalse(app.project_dirty)
        app.projection_stale = True
        with self.assertRaises(RuntimeError):
            app._commit_member_center_elevation("walers", 0, "-3")
        self.assertIs(app.project_data, before)

    def test_projection_failure_keeps_complete_new_height_and_locks_mutations(self):
        app = self.build_app()
        old = app.project_data
        app._load_member_elevation = Mock(side_effect=RuntimeError("projection failed"))
        with self.assertRaisesRegex(RuntimeError, "projection failed"):
            app._commit_member_center_elevation("walers", 0, "-3.5")
        self.assertIsNot(app.project_data, old)
        self.assertEqual(app.project_data.member_elevations["walers"], {"W1": -3500})
        self.assertTrue(app.project_dirty)
        self.assertTrue(app.projection_stale)

    def test_save_commits_active_height_editor_and_rejects_invalid_draft(self):
        app = self.build_app()
        app.member_elevation_vars = {"walers": Variable("-3.5")}
        app.member_elevation_status_vars = {"walers": Variable()}
        app.member_elevation_contexts = {"walers": (0, "W1")}
        app._field_label = lambda _table, field: field
        app.geometry_detail_status_vars = {"walers": Variable()}
        app._reload_member_draft_display = Mock()
        app._ask_member_draft_action = Mock(return_value="apply")
        app._member_draft = app._new_member_draft("walers", 0)
        self.assertTrue(app._complete_active_edit_before_save())
        self.assertEqual(app.project_data.member_elevations["walers"], {"W1": -3500})
        app.member_elevation_vars["walers"].set("1.0001")
        data = app.project_data
        self.assertFalse(app._complete_active_edit_before_save())
        self.assertIs(app.project_data, data)
        self.assertEqual(app.member_elevation_vars["walers"].get(), "1.0001")
        self.assertTrue(app.geometry_detail_status_vars["walers"].get())

    def test_solver_result_adoptions_keep_formal_height_metadata(self):
        app = self.build_app()
        app.project_data.replace_table('material_specs', [
            {'Usage':'圍令','Spec':'H350'}, {'Usage':'支撐','Spec':'H350'}])
        app._commit_member_center_elevation("walers", 0, "-3.5")
        expected = copy.deepcopy(app.project_data.member_elevations)
        app._store_waler_result({"waler_id": "W1", "top_results": [{"segments": [1000]}],
                                "required_length": 1000, "material_spec": "H350"})
        self.assertEqual(app.project_data.member_elevations, expected)
        # No empty producer may create a batch or alter elevation metadata.
        before = app._project_results.to_payload([])
        self.assertFalse(app._store_result_item("Z1", "support", Mock(plans=[], total_score=0, valid=True)))
        self.assertEqual(app._project_results.to_payload([]), before)
        self.assertEqual(app.project_data.member_elevations, expected)

    def test_material_and_global_and_manual_result_adoptions_preserve_metadata(self):
        from bracing_optimizer.application.material_spec_editing import MaterialSpecEditing, MaterialSpecEditRequest, MaterialSpecEditOperation
        from tests.test_waler_global_apply import WalerGlobalApplyTests, FakeGlobalResult, make_candidate
        app = WalerGlobalApplyTests().make_app()
        app.project_data.replace_table("walers", [{"WalerID": "W1", "material_spec": "H400x400",
            'StartX':0, 'StartY':0, 'EndX':12000, 'EndY':0}])
        app.project_data.replace_table('material_specs', [{'Usage':'圍令','Spec':'H400x400'}])
        app.project_data.member_elevations["walers"]["W1"] = -3500
        app._mark_results_updated = Mock()
        self.assertTrue(app._apply_waler_global_result(FakeGlobalResult((make_candidate("W1", 1, [5000, 7000]),))).committed)
        expected = copy.deepcopy(app.project_data.member_elevations)
        key = app._project_results.selected_plan_ids[("waler", "W1")]
        item = app.result_items[key]
        app._adopt_waler_plan_edit(item, SimpleNamespace(changed=False, result=item["result"]), key, refresh=False)
        self.assertEqual(app.project_data.member_elevations, expected)
        editing = MaterialSpecEditing(ProjectService().plan_input_change)
        app.project_data.replace_table("material_specs", [{"Usage": "支撐", "Spec": "UNUSED"}])
        index = next(i for i, row in enumerate(app.project_data.material_specs) if row["Spec"] == "UNUSED")
        staged = editing.stage(app.project_data, app._project_results, MaterialSpecEditRequest(
            operation=MaterialSpecEditOperation.EDIT, row_index=index, expected_usage="支撐", expected_spec="UNUSED",
            field_name="Spec", proposed_value="NEW-SPEC"))
        self.assertIsNotNone(staged.project_data, staged)
        self.assertEqual(staged.project_data.member_elevations, expected)

    def test_invalid_hydrate_preserves_current_metadata_dirty_and_results(self):
        app = self.build_app()
        app._commit_member_center_elevation("walers", 0, "-3.5")
        before = app._current_runtime_outcome()
        app._load_default_inventory = Mock(return_value=[])
        payload = ProjectService().build_project_payload(BuildProjectPayloadRequest("bad", app.project_data,
            ProjectResultModel(), DxfWorkflowStatus.NONE, None, None))
        payload["member_elevations"]["walers"]["BAD"] = 7
        with self.assertRaisesRegex((ValueError, ProjectPersistenceError), "BAD"):
            app._apply_project_payload(payload)
        self.assertIs(app.project_data, before.project_data)
        self.assertIs(app._project_results, before.project_results)
        self.assertEqual(app.project_dirty, before.project_dirty)
        self.assertEqual(app.project_data.member_elevations["walers"], {"W1": -3500})


class ReviewElevationPresentationTests(unittest.TestCase):
    def test_every_open_is_unchecked_history_is_only_display_and_absent_groups_disabled(self):
        session = workflow(result(walers=(waler(),)))
        session.set_elevation_groups({"primary_support": "-3.5"})
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = session
        first = dialog._elevation_settings_draft()
        self.assertEqual(first["primary_support"]["text"], "-3.500")
        self.assertTrue(first["primary_support"]["enabled"])
        self.assertFalse(first["secondary_waler"]["enabled"])
        self.assertTrue(all(not row["selected"] for row in first.values()))
        first["primary_support"]["selected"] = True
        self.assertTrue(all(not row["selected"] for row in dialog._elevation_settings_draft().values()))
        self.assertEqual(session.elevation("waler", "W1").value_mm, -3500)

    def test_all_individual_values_enable_height_gate_without_any_batch_history(self):
        session = workflow(result(walers=(waler(), waler("W2", "H2", "SECOND")),
            layer_classification={"WALER": "waler", "SECOND": "waler_secondary"}))
        session.coordinate_valid = True
        self.assertTrue(session.completion_status().can_import)
        self.assertTrue(all(session.elevation(s.role, s.member_id).value_mm == 0
                            for s in session.member_elevations.subjects))
        for subject in session.member_elevations.subjects:
            session.set_member_elevation(subject.role, subject.member_id, "0")
        self.assertTrue(session.completion_status().can_import)
        self.assertTrue(all(value is None for value in session.snapshot.elevation_group_values_mm.values()))
        self.assertFalse(session.completion_status().missing_elevations)

    def test_column_has_no_elevation_field_and_new_member_shows_zero(self):
        column = Column("C1", (0., 0.), (1., 1.), "C", ("HC",), ("LINE",), "line", False, 0., 1.)
        session = workflow(result(walers=(waler(),), columns=(column,)))
        dialog = DXFImportDialog.__new__(DXFImportDialog)
        dialog.review_workflow = session
        dialog.result = session.result
        self.assertIn(("中心高程（m）", "0.000"), dialog._engineering_data_rows(session.result.walers[0]))
        self.assertFalse(any(label == "中心高程（m）" for label, value in dialog._engineering_data_rows(column)))


class ElevationDiskWorkflowTests(unittest.TestCase):
    def test_exact_relink_preserves_all_values_and_stale_state_cannot_commit(self):
        from tests.test_project_service import create_dxf, paused_review_state
        from bracing_optimizer.application.project_service import PausedReviewRelinkRequest
        import shutil
        with tempfile.TemporaryDirectory() as folder:
            source = create_dxf(Path(folder) / "source.dxf")
            candidate = Path(folder) / "candidate.dxf"
            shutil.copy2(source, candidate)
            state = paused_review_state(source)
            session = workflow(result(walers=(waler(),)))
            session.set_elevation_groups({"primary_support": "-3.5"})
            state["center_elevations"] = session.serialize_review_state()["center_elevations"]
            service = ProjectService()
            evaluation = service.evaluate_paused_review_relink(PausedReviewRelinkRequest(
                candidate, state, DxfWorkflowStatus.REVIEW))
            self.assertIsNotNone(evaluation.plan)
            committed = service.commit_paused_review_relink(evaluation.plan, current_saved_state=state,
                current_workflow_status=DxfWorkflowStatus.REVIEW)
            self.assertTrue(committed.accepted)
            self.assertEqual(committed.relinked_state["center_elevations"], state["center_elevations"])
            changed = copy.deepcopy(state)
            changed["center_elevations"]["assignments"][0]["value_mm"] = -3700
            rejected = service.commit_paused_review_relink(evaluation.plan, current_saved_state=changed,
                current_workflow_status=DxfWorkflowStatus.REVIEW)
            self.assertFalse(rejected.accepted)
            self.assertIsNone(rejected.relinked_state)
            self.assertEqual(changed["center_elevations"]["assignments"][0]["value_mm"], -3700)

    def test_four_groups_pause_disk_resume_append_main_edit_save_as_load(self):
        common = dict(start=(0., 0.), end=(1000., 0.), source_entity_types=("LINE",),
                      recognition_method="line", centerline_computed=False, source_width=0., confidence=1.)
        brace = Brace(id="B1", source_layer="B", source_handles=("HB",), from_waler="W1", to_waler="W2", **common)
        beam = Beam(id="BM1", source_layer="BM", source_handles=("HBM",), **common)
        corner = CornerBrace(id="CB1", source_layer="CB", source_handles=("HCB",), **common)
        current = result(walers=(waler(), waler("W2", "H2", "SECOND")), braces=(brace,), beams=(beam,),
            corner_braces=(corner,), layer_classification={"WALER": "waler", "SECOND": "waler_secondary"})
        session = workflow(current)
        session.set_elevation_groups({"primary_support": "-3", "secondary_waler": "-4", "brace": "-5", "beam": "-6"})
        session.set_member_elevation("waler", "W1", "-3.1")
        session.set_member_elevation("beam", "BM1", "-6.1")
        session.set_elevation_groups({"brace": "-5.5"})
        service = ProjectService()
        with tempfile.TemporaryDirectory() as folder:
            paused = service.build_project_payload(BuildProjectPayloadRequest("paused", ProjectDataModel(),
                ProjectResultModel(), DxfWorkflowStatus.REVIEW, session.serialize_review_state(), None))
            path = Path(folder) / "paused.json"
            DxfAssetManager().save_project(path, paused, active_source=None, existing_asset=None)
            saved_state = service.load_project(path).hydrated_project.dxf_import_state
            # Force the disk path: no initial_world_result/cache is supplied.
            from dxf_import.review_workflow import DXFReviewWorkflow
            resumed = DXFReviewWorkflow(session.importer, "probe.dxf", initial_state=saved_state, resume_review=True)
            resumed.recognize(current.layer_classification)
            self.assertEqual(resumed.elevation("waler", "W1").value_mm, -3100)
            self.assertEqual(resumed.elevation("beam", "BM1").value_mm, -6100)
            self.assertEqual(resumed.elevation("brace", "B1").value_mm, -5500)
            self.assertFalse(resumed.missing_elevations())
            old = ProjectDataModel(walers=[{"WalerID": "W1"}])
            old.member_elevations["walers"]["W1"] = -1000
            applied = service.stage_dxf_review_apply(ApplyDxfReviewRequest(old, DxfWorkflowStatus.REVIEW,
                "append", resumed.result, resumed.serialize_review_state()))
            app = ProjectStateTransactionFixture().build_app()
            app.project_data = applied.project_data
            app._commit_member_center_elevation("walers", 1, "-3.2")
            completed = service.build_project_payload(BuildProjectPayloadRequest("completed", app.project_data,
                ProjectResultModel(), DxfWorkflowStatus.COMPLETED, applied.dxf_import_state, None))
            save_as = Path(folder) / "another" / "project.json"
            DxfAssetManager().save_project(save_as, completed, active_source=None, existing_asset=None)
            loaded = service.load_project(save_as).hydrated_project
            self.assertEqual(loaded.project_data.member_elevations["walers"], {"W1": -1000, "W2": -3200, "W3": -4000})
            self.assertEqual(loaded.project_data.member_elevations["braces"], {"B1": -5500})
            records = loaded.dxf_import_state["center_elevations"]["assignments"]
            self.assertEqual({r["identity"]: r["value_mm"] for r in records if r["role"] in {"beam", "corner_brace"}},
                             {"beam:HBM": -6100, "corner_brace:HCB": -3000})

    def test_invalid_reference_preserves_project_backup_managed_asset_and_memory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name, content in (("project.json", b"old project"), ("project.json.bak", b"backup"), ("source.dxf", b"DXF")):
                (root / name).write_bytes(content)
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            data = ProjectDataModel(walers=[{"WalerID": "W1"}])
            saved = ProjectService().build_project_payload(BuildProjectPayloadRequest("test", data,
                ProjectResultModel(), DxfWorkflowStatus.NONE, None, None))
            saved["member_elevations"] = {**empty_member_elevations(), "walers": {"BAD": -3500}}
            for target in (root / "project.json", root / "save-as" / "project.json"):
                with self.assertRaisesRegex(ProjectPersistenceError, "BAD"):
                    DxfAssetManager().save_project(target, saved, active_source=None, existing_asset=None)
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, before)
            self.assertEqual(saved["member_elevations"]["walers"], {"BAD": -3500})
