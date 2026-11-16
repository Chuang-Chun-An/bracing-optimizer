"""Source grouping regression: recognition, model IDs, replay and projections."""
from __future__ import annotations

import copy
import json
from dataclasses import replace
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import ezdxf

from dxf_import.dialog import DXFImportDialog
from dxf_import.importer import DXFImporter
from dxf_import.layer_roles import display_key, engineering_role, waler_groups
from dxf_import.material_recognition import set_member_material_spec
from dxf_import.models import DXFImportError, ExcludedSource, ManualDoubleSupportPair, SourceText
from dxf_import.review_confirmation import review_confirmation_signature
from dxf_import.review_recovery_planner import ReviewRecoveryPlanner
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.validation import build_problem_records, build_review_items


SPECS = ({"Usage": "圍令", "Spec": "H350x350"},
         {"Usage": "支撐", "Spec": "H400x400"})


def rectangle(y: float, width: float = 350) -> tuple[tuple[float, float], ...]:
    return ((0, y), (10000, y), (10000, y + width), (0, y + width))


def add_hatch(ms, layer, points):
    hatch = ms.add_hatch(dxfattribs={"layer": layer})
    hatch.paths.add_polyline_path(points, is_closed=True)
    return hatch


def write_fixture(path: Path, *, overlap=False, failed=False, extra=False, order=("A", "B", "F", "S")):
    doc = ezdxf.new("R2018")
    for layer in order:
        doc.layers.add(layer)
    ms = doc.modelspace()
    handles = {}
    handles["A"] = add_hatch(ms, "A", rectangle(-350)).dxf.handle
    handles["B"] = add_hatch(ms, "B", rectangle(-350 if overlap else 10000)).dxf.handle
    ms.add_lwpolyline(((4800, 0), (5200, 0), (5200, 10000), (4800, 10000)), close=True,
                     dxfattribs={"layer": "S"})
    if failed:
        points = ((0, 20000), (10000, 20000), (10000, 24000),
                  (9650, 24000), (9650, 20350), (0, 20350))
        handles["F"] = add_hatch(ms, "F", points).dxf.handle
    if extra:
        handles["F"] = ms.add_lwpolyline(rectangle(20000), close=True, dxfattribs={"layer": "F"}).dxf.handle
    doc.saveas(path)
    return handles


class WalerLevelGroupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "groups.dxf"
        self.roles = {"A": "waler", "B": "waler_secondary", "F": "waler", "S": "strut"}

    def convert(self, **fixture):
        self.handles = write_fixture(self.path, **fixture)
        return DXFImporter(self.path).convert(layer_roles=self.roles, material_specs=SPECS)

    def workflow(self, **kwargs):
        return DXFReviewWorkflow(DXFImporter(self.path), file_path=self.path,
                                 material_specs=SPECS, **kwargs)

    def tree_dialog(self, result):
        from tests.test_dxf_review_items import _ReviewTree

        dialog = object.__new__(DXFImportDialog)
        dialog.result = result
        dialog.review_items = build_review_items(result, build_problem_records(result))
        dialog.member_tree = _ReviewTree()
        dialog.member_by_tree_iid = {}
        dialog.review_item_by_tree_iid = {}
        dialog.selected_review_item_key = ""
        dialog.member_tree_selection = SimpleNamespace(
            select=Mock(side_effect=dialog.member_tree.selection_set),
        )
        dialog.review_workflow = SimpleNamespace(is_review_item_confirmed=lambda _item: False)
        return dialog

    def test_usage_projection_and_legacy_boundary(self):
        self.assertEqual(engineering_role("waler_secondary"), "waler")
        with self.assertRaises(ValueError):
            engineering_role("waler_tertiary")
        self.assertEqual(waler_groups(self.roles, ("A", "B")), {1, 2})
        self.assertEqual(waler_groups({}, ("A",), legacy_waler=True), {1})
        self.assertEqual(waler_groups({}, ("A",)), set())
        for usage in ("ignore", "strut", "unknown"):
            self.assertEqual(waler_groups({"A": usage}, ("A",), legacy_waler=True), set())
        self.assertEqual(display_key("waler", "B", self.roles), "waler_secondary")

    def test_valid_groups_share_material_rules_and_union_connection(self):
        result = self.convert()
        self.assertTrue(result.can_import)
        self.assertEqual([(m.id, m.source_layer) for m in result.walers], [("W1", "A"), ("W2", "B")])
        self.assertTrue(all(m.material_spec == "RC" for m in result.walers))
        self.assertEqual((result.struts[0].from_waler, result.struts[0].to_waler), ("W1", "W2"))
        self.assertEqual(set(result.selected_layers["waler"]), {"A", "B", "F"})
        rows = result.to_project_rows(existing_rows={"walers": [{"WalerID": "W1"}, {"WalerID": "W3"}]})
        self.assertEqual([r["WalerID"] for r in rows["walers"]], ["W2", "W4"])
        self.assertEqual((rows["struts"][0]["FromWaler"], rows["struts"][0]["ToWaler"]), ("W2", "W4"))
        self.assertTrue(all(r["Zoning"] == "" for r in rows["struts"]))

    def test_only_second_group_starts_at_one_and_no_waler_usage_is_rejected(self):
        self.convert()
        self.roles.update(A="waler_secondary", F="waler_secondary")
        second = DXFImporter(self.path).convert(layer_roles=self.roles)
        self.assertEqual([m.id for m in second.walers], ["W1", "W2"])
        self.assertTrue(all(waler_groups(second.layer_classification, (m.source_layer,)) == {2} for m in second.walers))
        self.roles.update(A="ignore", B="ignore", F="ignore")
        with self.assertRaisesRegex(DXFImportError, "第一層或第二層"):
            DXFImporter(self.path).convert(layer_roles=self.roles)

    def test_source_only_failure_does_not_reserve_id_but_provisional_model_does(self):
        result = self.convert(failed=True)
        self.assertEqual([(m.id, m.source_layer) for m in result.walers], [("W1", "A"), ("W2", "B")])
        items = build_review_items(result, build_problem_records(result))
        failed = next(i for i in items if self.handles["F"] in i.source_handles)
        self.assertEqual(failed.status, "unresolved")
        self.assertIsNone(failed.member_id)
        self.assertFalse(result.can_import)
        result = self.convert(extra=True)
        self.assertEqual([(m.id, m.source_layer) for m in result.walers], [("W1", "F"), ("W2", "A"), ("W3", "B")])
        self.assertNotEqual(result.walers[0].contact_face_state, "formal")
        # First group may have only failed sources; the first second-group model is W1.
        result = self.convert(failed=True)
        self.roles["A"] = "ignore"
        result = DXFImporter(self.path).convert(layer_roles=self.roles)
        self.assertEqual([(m.id, m.source_layer) for m in result.walers], [("W1", "B")])

    def test_layer_interleaving_does_not_change_group_order_and_first_only_baseline(self):
        first = self.convert(order=("B", "F", "A", "S"))
        ids = [(m.id, m.source_layer, m.start, m.end) for m in first.walers]
        second = self.convert(order=("A", "F", "B", "S"))
        self.assertEqual(ids, [(m.id, m.source_layer, m.start, m.end) for m in second.walers])
        self.roles["B"] = "waler"
        all_first = DXFImporter(self.path).convert(layer_roles=self.roles, material_specs=SPECS)
        self.assertEqual(first.to_project_rows(), all_first.to_project_rows())

    def test_fully_overlapping_groups_preserved_with_engineering_blocker(self):
        result = self.convert(overlap=True)
        self.assertEqual(len(result.walers), 2)
        self.assertEqual({m.source_handles for m in result.walers}, {(self.handles["A"],), (self.handles["B"],)})
        self.assertFalse(result.can_import)
        self.assertTrue(any(m.code == "WALER_OVERLAP_COMPETITION" and m.severity == "error" for m in result.messages))
        with self.assertRaises(DXFImportError):
            result.to_project_rows()
        self.assertFalse(any(m.code == "DUPLICATED_COMPONENT" for m in result.messages))
        dialog = self.tree_dialog(result)
        items = dialog.review_items
        messages = result.messages
        dialog._refresh_member_tree()
        self.assertEqual(set(dialog.review_item_by_tree_iid.values()), {i.key for i in items})
        self.assertIs(result.messages, messages)
        self.assertFalse(result.can_import)
        self.assertTrue(any(dialog._review_item_groups(i) == {1, 2} for i in items if i.role == "waler"))
        self.assertIn("涉及多組", dialog._review_group_suffix(next(i for i in items if i.role == "waler")))

    def test_cross_group_hatch_does_not_absorb_outline_and_same_group_suppresses_evidence(self):
        doc = ezdxf.new()
        for layer in ("A", "B", "S"):
            doc.layers.add(layer)
        ms = doc.modelspace()
        points = rectangle(0)
        first = [ms.add_line(a, b, dxfattribs={"layer": "A"}).dxf.handle
                 for a, b in zip(points, points[1:] + points[:1])]
        hatch = add_hatch(ms, "B", points)
        evidence = ms.add_lwpolyline(points, close=True, dxfattribs={"layer": "B"})
        doc.saveas(self.path)
        roles = {"A": "waler", "B": "waler_secondary", "S": "strut"}
        result = DXFImporter(self.path).convert(layer_roles=roles)
        self.assertEqual(len(result.walers), 2)
        self.assertEqual(set(result.walers[0].source_handles), set(first))
        self.assertEqual(result.walers[1].source_handles, (hatch.dxf.handle,))
        self.assertEqual(result.walers[1].material_spec, "RC")
        self.assertTrue(any(d.handle == evidence.dxf.handle and d.status == "boundary_evidence" for d in result.entity_debug))
        self.assertFalse(result.can_import)
        roles["B"] = "waler"
        same = DXFImporter(self.path).convert(layer_roles=roles)
        self.assertEqual(len(same.walers), 1)
        self.assertTrue(set(first).issubset(same.walers[0].source_handles))

    def test_state_roundtrip_disk_cache_and_reject_wrong_usage_cache(self):
        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        state = json.loads(json.dumps(workflow.serialize_review_state()))
        self.assertEqual(state["review_state_version"], 2)
        self.assertEqual(state["layer_classification"]["B"], "waler_secondary")
        cached = self.workflow(initial_state=state, initial_world_result=workflow.world_result, resume_review=True)
        self.assertIs(cached.world_result, workflow.world_result)
        disk = self.workflow(initial_state=state, resume_review=True)
        disk.recognize(disk.layer_roles)
        self.assertEqual(disk.serialize_review_state()["layer_classification"], state["layer_classification"])
        wrong = replace(workflow.world_result, layer_classification={**state["layer_classification"], "B": "waler"})
        self.assertIsNone(self.workflow(initial_state=state, initial_world_result=wrong, resume_review=True).world_result)
        assignments_only = copy.deepcopy(state)
        assignments_only.pop("layer_classification")
        loaded_assignments = self.workflow(initial_state=assignments_only, resume_review=True)
        self.assertEqual(loaded_assignments.layer_roles["B"], "waler_secondary")
        self.assertEqual(ReviewRecoveryPlanner._saved_layer_roles(assignments_only)["B"], "waler_secondary")
        loaded_assignments.recognize(loaded_assignments.layer_roles)
        self.assertEqual(loaded_assignments.serialize_review_state()["layer_classification"]["B"], "waler_secondary")
        foreign = replace(workflow.world_result, source_fingerprint="FOREIGN")
        fresh = self.workflow(initial_world_result=foreign)
        self.assertIsNone(fresh.world_result)
        self.assertEqual(fresh.layer_roles, {})
        legacy = copy.deepcopy(state)
        legacy["layer_classification"]["B"] = "waler"
        loaded = self.workflow(initial_state=legacy, resume_review=True)
        loaded.recognize(loaded.layer_roles)
        self.assertEqual(loaded.serialize_review_state()["layer_classification"]["B"], "waler")

    def test_cached_metadata_replaces_only_changed_double_support_fields(self):
        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        pair = ManualDoubleSupportPair(("FA",), ("FB",))
        cases = (
            ("manual_double_support_pairs", (pair,), workflow.manual_double_support_data.definitions),
            ("manual_double_support_errors", ("stale metadata",), workflow.manual_double_support_data.errors),
            ("double_support_auto_decisions", ((pair.identity, False),), tuple(sorted(workflow.double_support_decisions.items()))),
        )
        for field, stale_value, expected in cases:
            with self.subTest(field=field):
                stale = replace(workflow.world_result, **{field: stale_value})
                workflow.world_result = stale
                workflow._rebuild_derived_state(rebuild_associations=False)
                updated = workflow.world_result
                self.assertIsNot(updated, stale)
                self.assertEqual(getattr(updated, field), expected)
                workflow._rebuild_derived_state(rebuild_associations=False)
                self.assertIs(workflow.world_result, updated)
                workflow._rebuild_derived_state()
                self.assertIs(workflow.world_result, updated)

    def test_association_refresh_preserves_noncomparing_cache_metadata(self):
        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        previous = workflow.world_result
        tolerances = replace(
            workflow.importer.tolerances,
            endpoint_tolerance_mm=workflow.importer.tolerances.endpoint_tolerance_mm + 1.0,
        )
        associated = replace(previous, waler_loose_geometry_tolerances=tolerances)
        self.assertEqual(associated, previous)  # This field has compare=False.
        with patch("dxf_import.review_workflow.rebuild_component_associations", return_value=associated):
            workflow._rebuild_derived_state()
        self.assertIs(workflow.world_result, associated)
        self.assertIs(workflow.world_result.waler_loose_geometry_tolerances, tolerances)

    def test_unknown_token_cannot_mutate_committed_workflow(self):
        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        before = workflow.snapshot
        with self.assertRaises(DXFImportError):
            workflow.recognize({**self.roles, "B": "waler_typo"})
        self.assertIs(workflow.world_result, before.world_result)
        self.assertEqual(workflow.layer_roles, self.roles)

        self.assertEqual(workflow.revision, before.revision)
        self.assertEqual(DXFImportDialog._initial_layer_use("B", {"B": "waler_secondary"}), "圍令（第二層）")
        self.assertEqual(DXFImportDialog._initial_layer_use("B", {"B": "illegal"}), "illegal")
        with self.assertRaises(DXFImportError):
            workflow.serialize_review_state(layer_roles={**self.roles, "B": "waler"})
        with patch.object(workflow.importer, "convert", side_effect=DXFImportError("failed")):
            with self.assertRaises(DXFImportError):
                workflow.recognize({**self.roles, "B": "waler"})
        self.assertIs(workflow.world_result, before.world_result)
        self.assertEqual(workflow.layer_roles, self.roles)

    def test_group_change_invalidates_confirmation_without_changing_legacy_payload(self):
        result = self.convert()
        item = next(i for i in build_review_items(result, build_problem_records(result)) if i.member_id == "W2")
        signature = review_confirmation_signature(result, item)
        first = replace(result, layer_classification={**result.layer_classification, "B": "waler"})
        legacy = replace(result, layer_classification={})
        self.assertNotEqual(signature, review_confirmation_signature(first, item))
        self.assertEqual(review_confirmation_signature(first, item), review_confirmation_signature(legacy, item))
        workflow = self.workflow()
        workflow.recognize(self.roles)
        # Exercise the workflow's existing source-keyed confirmation API.
        item = next(i for i in workflow.review_items if i.member_id == "W2")
        workflow.confirm(item)
        workflow.recognize({**self.roles, "B": "waler"})
        self.assertFalse(workflow.review_confirmations)

    def test_second_group_material_override_and_exclusion_restore_keep_classification(self):
        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        workflow.world_result = set_member_material_spec(workflow.world_result, "W2", "H350x350")
        workflow.recognize(self.roles)
        self.assertEqual(workflow.world_result.walers[1].material_spec, "H350x350")
        self.assertEqual(workflow.world_result.walers[1].material_spec_source, "manual")
        state = workflow.serialize_review_state()
        restored = self.workflow(initial_state=state, resume_review=True)
        restored.recognize(restored.layer_roles)
        self.assertEqual(restored.world_result.walers[1].material_spec, "H350x350")
        excluded = DXFImporter(self.path).convert(layer_roles=self.roles,
                       excluded_sources=(ExcludedSource("waler", (self.handles["B"],)),))
        self.assertEqual(excluded.layer_classification["B"], "waler_secondary")
        self.assertEqual(len(excluded.walers), 1)
        self.assertEqual(DXFImporter(self.path).convert(layer_roles=excluded.layer_classification).walers[1].source_layer, "B")

    def test_preview_source_member_text_independence_and_complete_tree_does_not_mutate(self):
        result = self.convert(failed=True)
        dialog = self.tree_dialog(result)
        visibility = DXFImportDialog._sanitize_role_visibility({"waler": False})
        self.assertTrue(visibility["waler_secondary"])
        self.assertFalse(dialog._member_is_base_visible(result.walers[0], visibility))
        self.assertTrue(dialog._member_is_base_visible(result.walers[1], visibility))
        raw = DXFImportDialog._visible_preview_source_geometry(result, show_source=True, role_visibility=visibility)
        self.assertEqual({g.source_layer for g in raw}, {"B", "S"})
        focused = DXFImportDialog._visible_preview_source_geometry(result, show_source=False, role_visibility=visibility,
                           focus_handles=(self.handles["F"],))
        self.assertTrue(any(g.source_handle == self.handles["F"] for g in focused))
        dialog._refresh_member_tree()
        self.assertEqual(set(dialog.review_item_by_tree_iid.values()), {i.key for i in dialog.review_items})
        self.assertTrue(any(i.member_id is None for i in dialog.review_items))
        self.assertEqual(result.layer_classification["B"], "waler_secondary")
        self.assertFalse(result.can_import)

    def test_renumber_replays_by_source_and_rebuilds_connection_references(self):
        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        workflow.world_result = set_member_material_spec(workflow.world_result, "W2", "H350x350")
        item = next(i for i in workflow.review_items if i.member_id == "W2")
        self.assertTrue(workflow.confirm(item))
        self.convert(extra=True)
        workflow.importer = DXFImporter(self.path).read()
        workflow.recognize(self.roles)
        by_layer = {m.source_layer: m for m in workflow.world_result.walers}
        self.assertEqual(by_layer["B"].id, "W3")
        self.assertEqual(by_layer["B"].material_spec, "H350x350")
        self.assertEqual(by_layer["A"].material_spec, "RC")
        strut = workflow.world_result.struts[0]
        self.assertEqual((strut.from_waler, strut.to_waler), (by_layer["A"].id, by_layer["B"].id))
        self.assertFalse(workflow.review_confirmations)

    def test_changed_fingerprint_recovery_preserves_second_group_in_isolated_stage(self):
        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        state = workflow.serialize_review_state()
        original = copy.deepcopy(state)
        doc = ezdxf.readfile(self.path)
        doc.layers.add("UNUSED")
        doc.saveas(self.path)
        planner = ReviewRecoveryPlanner(geometry_tolerance_mm=1, ambiguity_tolerance_mm=1)
        result = planner.plan(self.path, DXFImporter(self.path).source_fingerprint, state, "base", material_specs=SPECS)
        self.assertIsNotNone(result.plan)
        self.assertEqual(result.plan.stage.recovered_state["layer_classification"]["B"], "waler_secondary")
        self.assertEqual(result.plan.stage.world_result.layer_classification["B"], "waler_secondary")
        self.assertEqual(state, original)  # planning/rejection has no live adoption
        self.assertEqual(workflow.layer_roles, self.roles)

        recovered = result.plan.stage.copy_recovered_state()
        # Planar side evidence retains the same faces even while heights need
        # review, so unchanged geometry qualifies through the normal matcher.
        self.assertTrue(result.plan.member_matches)
        self.assertEqual({match.match_kind for match in result.plan.member_matches}, {'shared_handle'})
        self.assertTrue(all(match.geometry_error_mm <= 1 for match in result.plan.member_matches))
        self.assertTrue(recovered['center_elevations']['assignments'])
        self.assertTrue(all(record['status'] in {'requires_review','disabled'}
                            for record in recovered['center_elevations']['assignments']))
        stage = result.plan.stage.world_result
        for role,members in (('waler',stage.walers),('strut',stage.struts)):
            for member in members:
                self.assertFalse(stage.elevation_context.reading(role,member).is_set)
        self.assertTrue(all(not member.from_waler and not member.to_waler for member in stage.struts))
        self.assertEqual(stage.corner_brace_connections,())
        self.assertEqual(recovered['review_confirmations'],{})

    def test_project_save_reopen_roundtrip_and_no_state_does_not_fabricate_group(self):
        from bracing_optimizer.application.project_data import ProjectDataModel
        from bracing_optimizer.infrastructure.project_persistence import DxfAssetManager, DxfStatus, ProjectSerializer
        from tests.test_project_persistence import payload

        self.convert()
        workflow = self.workflow()
        workflow.recognize(self.roles)
        workflow.set_coordinate_origin((0, 0))
        # This round-trip checks group persistence with the elevation gate satisfied.
        for subject in workflow.member_elevations.subjects:
            workflow.set_member_elevation(subject.role, subject.member_id, "0")
        for item in workflow.unconfirmed_formal_review_items():
            self.assertTrue(workflow.confirm(item))
        self.assertTrue(workflow.completion_status().can_import)
        self.assertEqual(workflow.completion_status().unconfirmed_count, 0)
        project_payload = payload(workflow.serialize_review_state())
        project_payload["input_data"] = ProjectDataModel.from_case_data(workflow.result.to_project_rows()).to_case_data()
        manager = DxfAssetManager()
        target = Path(self.temp.name) / "project" / "project.json"
        manager.save_project(target, project_payload,
            active_source=manager.verified_source(self.path, DxfStatus.RUNTIME_READY), existing_asset=None)
        saved = json.loads(target.read_text(encoding="utf8"))
        ProjectSerializer.validate_for_load(saved)
        self.assertEqual(saved["schema_version"], 6)
        self.assertEqual(saved["dxf_import_state"]["review_state_version"], 2)
        self.assertEqual([row["WalerID"] for row in saved["input_data"]["walers"]], ["W1", "W2"])
        self.assertEqual(saved["input_data"]["struts"][0]["ToWaler"], "W2")
        state = saved["dxf_import_state"]
        self.assertEqual(state["layer_classification"]["B"], "waler_secondary")
        reopened = self.workflow(initial_state=state, resume_review=True)
        reopened.recognize(reopened.layer_roles)
        self.assertEqual(reopened.serialize_review_state()["layer_classification"]["B"], "waler_secondary")
        target = Path(self.temp.name) / "manual" / "project.json"
        manager.save_project(target, payload(), active_source=None, existing_asset=None)
        saved = json.loads(target.read_text(encoding="utf8"))
        self.assertIsNone(saved["dxf_import_state"])

    def test_secondary_hatch_width_and_failed_boundary_suppression_keep_old_gates(self):
        doc = ezdxf.new()
        for layer in ("B", "S"):
            doc.layers.add(layer)
        ms = doc.modelspace()
        wide = add_hatch(ms, "B", rectangle(0, 800))
        bad_points = ((0, 2000), (10000, 2000), (10000, 6000),
                      (9650, 6000), (9650, 2350), (0, 2350))
        failed = add_hatch(ms, "B", bad_points)
        evidence = ms.add_lwpolyline(bad_points, close=True, dxfattribs={"layer": "B"})
        doc.saveas(self.path)
        result = DXFImporter(self.path).convert(layer_roles={"B": "waler_secondary", "S": "strut"}, material_specs=SPECS)
        self.assertEqual(result.walers[0].source_handles, (wide.dxf.handle,))
        self.assertEqual(result.walers[0].material_spec, "RC")
        self.assertEqual(result.walers[0].source_width, 800)
        items = build_review_items(result, build_problem_records(result))
        self.assertTrue(any(i.status == "unresolved" and i.source_handles == (failed.dxf.handle,) for i in items))
        self.assertFalse(any(evidence.dxf.handle in i.source_handles for i in items))

    def test_regroup_changes_source_projection_signature_and_text_display(self):
        result = self.convert()
        first = replace(result, layer_classification={**result.layer_classification, "B": "waler"})
        self.assertNotEqual(DXFImportDialog._dialog_source_geometry_signature(first),
                            DXFImportDialog._dialog_source_geometry_signature(result))
        text = SourceText(role="waler", source_handle="TEXT", source_layer="B", source_entity_type="TEXT",
                          text="second", position=(0, 10000), height=20)
        self.assertEqual(DXFImportDialog._visible_preview_source_texts((text,), show_source=True,
            layer_classification=result.layer_classification, role_visibility={"waler": False}), (text,))
        self.assertEqual(DXFImportDialog._visible_preview_source_texts((text,), show_source=True,
            layer_classification=result.layer_classification, role_visibility={"waler_secondary": False}), ())

    def test_complete_tree_keeps_groups_unresolved_sources_and_selection(self):
        self.roles["F"] = "waler_secondary"
        result = self.convert(failed=True)
        dialog = self.tree_dialog(result)
        dialog.review_workflow.is_review_item_confirmed = lambda item: item.member_id == "W1"
        original_items = dialog.review_items
        original_messages = result.messages
        dialog._refresh_member_tree()
        self.assertEqual(set(dialog.review_item_by_tree_iid.values()), {i.key for i in original_items})
        rows = copy.deepcopy(dialog.member_tree.rows)
        self.assertEqual([iid for iid, row in rows.items() if row["parent"] == ""],
                         ["group_waler", "group_strut"])
        self.assertIn("圍令（3）", rows["group_waler"]["text"])
        self.assertTrue(any(i.member_id is None and dialog._review_item_groups(i) == {2}
                            for i in original_items))
        for item in original_items:
            with self.subTest(item=item.key):
                iid = next(iid for iid, key in dialog.review_item_by_tree_iid.items() if key == item.key)
                if item.role == "waler":
                    self.assertIn("第一層" if item.member_id == "W1" else "第二層", rows[iid]["text"])
                if item.member_id == "W1":
                    self.assertIn("✓", rows[iid]["text"])
                self.assertEqual(rows[iid]["tags"],
                                 (item.highest_severity,) if item.highest_severity != "success" else ())
                dialog.selected_review_item_key = item.key
                dialog._refresh_member_tree()
                dialog.member_tree_selection.select.assert_called_with(iid)
                self.assertEqual(dialog.member_tree.selection(), (iid,))
                self.assertEqual(dialog.selected_review_item_key, item.key)
                self.assertEqual(dialog.member_tree.rows, rows)
                self.assertIs(dialog.review_items, original_items)
                self.assertIs(result.messages, original_messages)
        self.assertFalse(dialog.result.can_import)

    def test_complete_tree_keeps_excluded_sources_in_their_own_group(self):
        original = self.convert()
        sources = (
            ExcludedSource("waler", (self.handles["A"],)),
            ExcludedSource("waler", (self.handles["B"],)),
            ExcludedSource("strut", original.struts[0].source_handles),
        )
        for source in sources:
            with self.subTest(source=source):
                result = DXFImporter(self.path).convert(
                    layer_roles=self.roles, material_specs=SPECS, excluded_sources=(source,),
                )
                dialog = self.tree_dialog(result)
                excluded = next(i for i in dialog.review_items if i.status == "excluded")
                dialog.selected_review_item_key = excluded.key
                dialog._refresh_member_tree()
                self.assertEqual(set(dialog.review_item_by_tree_iid.values()),
                                 {i.key for i in dialog.review_items})
                iid = dialog.member_tree.selection()[0]
                self.assertEqual(dialog.review_item_by_tree_iid[iid], excluded.key)
                self.assertEqual(dialog.member_tree.rows[iid]["parent"], "group_excluded")
                self.assertEqual(dialog.member_tree.rows[iid]["tags"], ("excluded",))
                self.assertIn("已排除來源（1）", dialog.member_tree.rows["group_excluded"]["text"])
                self.assertEqual(result.excluded_sources, (source,))
                self.assertEqual(result.layer_classification, original.layer_classification)

    def test_overlap_panel_explains_successful_grouping_without_changing_diagnostics(self):
        from tests.test_dxf_preview_visibility import _Variable
        result = self.convert(overlap=True)
        dialog = object.__new__(DXFImportDialog)
        dialog.result = result
        items = build_review_items(result, build_problem_records(result))
        item = next(i for i in items if i.role == "waler")
        before = result.messages
        dialog.recognition_info_vars = {"warnings": _Variable(""), "role": _Variable("")}
        dialog.review_workflow = SimpleNamespace(is_review_item_confirmed=lambda _item: False)
        dialog._update_recognition_data_panel(item, result.walers[0])
        explanation = dialog.recognition_info_vars["warnings"].get()
        self.assertIn("來源分組已保留", explanation)
        self.assertIn("連接另須符合同高程與既有幾何規則", explanation)
        self.assertIn("涉及多組", dialog.recognition_info_vars["role"].get())
        self.assertIs(result.messages, before)
        self.assertFalse(result.can_import)


if __name__ == "__main__":
    unittest.main()
