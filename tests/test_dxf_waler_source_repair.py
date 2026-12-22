from __future__ import annotations

from dataclasses import asdict, replace
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from dxf_import.elevation_context import ElevationContext
from dxf_import.double_waler_models import DoubleWalerMember, DoubleWalerState
from dxf_import.member_elevations import ElevationRecord
from dxf_import.models import (
    DXFImportResult, ExcludedSource, GeometryTolerances, SourceGeometry,
    SourceManualOverride, Strut, ValidationMessage, Waler,
)
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.waler_engineering_line_repair import formalize_waler_source_engineering_line
from dxf_import.source_exclusion import (
    capture_manual_overrides, manual_overrides_from_review_state,
    manual_override_to_mapping, replay_manual_overrides,
)
from dxf_import.waler_identity import WalerSubjectKey
from dxf_import.waler_pair_models import WalerPairDefinition, WalerSourceReference
from dxf_import.waler_source_repair import (
    WalerSourceTarget, allocate_waler_member_id, build_waler_source_target,
    resolve_waler_source_baseline, resolve_waler_source_occupancy,
    stage_waler_from_baseline,
)
from dxf_import.waler_split_state import (
    WalerNodeInput, WalerRootEvidence, WalerSplitOperation, WalerSplitState,
)


ROOT = "waler:A"


def waler(identifier="W2", **changes):
    values = dict(id=identifier, start=(0.0, 0.0), end=(1000.0, 0.0),
                  source_layer="WALER", source_handles=("A",),
                  source_entity_types=("LINE",), recognition_method="test",
                  centerline_computed=False, source_width=0.0, confidence=1.0,
                  contact_face_state="provisional")
    values.update(changes)
    return Waler(**values)


def result(**changes):
    values = dict(
        source_path="drawing.dxf", layer_names=("WALER",),
        selected_layers={"waler": ("WALER",)}, layer_info=(), walers=(),
        struts=(), braces=(), entity_debug=(), source_entity_counts={},
        messages=(ValidationMessage("error", "WALER_LOOSE_UNPAIRED_SOURCE",
                                    "unresolved", "waler", ("A",)),),
        source_geometry=(SourceGeometry("waler", "A", ((0.0, 0.0), (1000.0, 0.0)),
                                        False, "WALER", "LINE"),),
        source_fingerprint="FACE",
        elevation_context=ElevationContext(records=(ElevationRecord(
            ROOT, "waler", ROOT, "primary_support", 1200),)),
    )
    values.update(changes)
    return DXFImportResult(**values)


def split_state():
    children = (WalerSubjectKey.fresh(ROOT), WalerSubjectKey.fresh(ROOT))
    operation = WalerSplitOperation(str(uuid4()), "FACE", ROOT, ROOT,
        (children[0].node_id, children[1].node_id), 500.0, ROOT, ROOT)
    return WalerSplitState(
        operations=(operation,),
        roots=(WalerRootEvidence(ROOT, "FACE", (0, 0), (1000, 0), "WALER"),),
        node_inputs=(WalerNodeInput(ROOT, (0, 0), (1000, 0)),
                     WalerNodeInput(children[0].identity, (0, 0), (500, 0)),
                     WalerNodeInput(children[1].identity, (500, 0), (1000, 0))))


def double_waler_state():
    assembly = "a" * 64
    line = ((0.0, 0.0), (1000.0, 0.0))
    faces = (((0.0, -50.0), (1000.0, -50.0)),
             ((0.0, 50.0), (1000.0, 50.0)))
    return DoubleWalerState(tuple(
        DoubleWalerMember(assembly, ("A",), slot, line, faces, "waler")
        for slot in (0, 1)
    ))


class WalerSourceRepairTests(unittest.TestCase):
    def test_target_normalizes_and_validates_identity(self):
        occupancy = resolve_waler_source_occupancy(result(), ("a",))
        target = WalerSourceTarget("WALER", ("a",), base_revision=3,
            source_fingerprint="face", occupancy_signature=occupancy.signature)
        self.assertTrue(target.is_source_create)
        self.assertEqual(target.root_identity, ROOT)
        for role, handles in (("strut", ("A",)), ("waler", ())):
            with self.subTest(role=role, handles=handles), self.assertRaises(ValueError):
                WalerSourceTarget(role, handles, base_revision=0,
                    source_fingerprint="FACE", occupancy_signature="x")

    def test_occupancy_blocks_every_durable_subject_class(self):
        child = WalerSubjectKey.fresh(ROOT)
        requires_review_pair = WalerPairDefinition(
            WalerSourceReference(("A",), "waler"),
            WalerSourceReference(("B",), "waler"),
        )
        cases = (
            ({"walers": (waler(),)}, "visible_member"),
            ({"waler_splits": split_state()}, "split_operation"),
            ({"walers": (waler(split_subject=child),)}, "split_member"),
            ({"pending_manual_overrides": (SourceManualOverride(
                "waler", ("A",), geometry_selection_source="cad_manual"),)}, "manual_subject"),
            ({"excluded_sources": (ExcludedSource("waler", ("A",)),)}, "excluded_source"),
            ({"double_waler_state": double_waler_state()}, "double_waler_state"),
            ({"waler_pairs_requires_review": (requires_review_pair,)}, "double_waler_intent"),
        )
        for change, kind in cases:
            with self.subTest(kind=kind):
                occupancy = resolve_waler_source_occupancy(result(**change), ("A",))
                self.assertFalse(occupancy.eligible_for_source_create)
                self.assertIn(kind, {item.kind for item in occupancy.occupants})

        split_kinds = {
            item.kind for item in resolve_waler_source_occupancy(
                result(waler_splits=split_state()), ("A",),
            ).occupants
        }
        self.assertTrue({"split_root", "split_operation", "split_node"} <= split_kinds)

    def test_catalogue_and_exact_elevation_are_supporting_not_occupancy(self):
        occupancy = resolve_waler_source_occupancy(
            result(source_member_catalogue=((
                "waler", waler("T", split_subject=WalerSubjectKey.fresh(ROOT)),
            ),)), ("A",))
        self.assertTrue(occupancy.eligible_for_source_create)
        self.assertIn("qualified_source_catalogue", occupancy.supporting_facts)
        self.assertTrue(any(item.startswith("elevation:waler:A")
                            for item in occupancy.supporting_facts))

    def test_signature_detects_subject_race(self):
        before = resolve_waler_source_occupancy(result(), ("A",))
        after = resolve_waler_source_occupancy(result(walers=(waler(),)), ("A",))
        target = build_waler_source_target(result(), ("A",), base_revision=4)
        self.assertNotEqual(before.signature, after.signature)
        self.assertEqual(target.occupancy_signature, before.signature)

    def test_loose_line_baseline_and_factory_keep_unknown_facts(self):
        current = result()
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        staged, member = stage_waler_from_baseline(current, baseline)
        self.assertEqual((member.id, member.source_width_state, member.material_spec),
                         ("W1", "unknown", ""))
        self.assertEqual((member.contact_face_state, member.engineering_line_authority),
                         ("provisional", "automatic"))
        self.assertEqual(staged.walers, (member,))
        self.assertEqual(current.walers, ())

    def test_source_create_reuses_formalization_and_replaces_source_error(self):
        current = result()
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        staged = formalize_waler_source_engineering_line(
            current, baseline, (0.0, 100.0), (1000.0, 100.0))
        self.assertEqual(len(staged.walers), 1)
        self.assertEqual((staged.walers[0].contact_face_state,
                          staged.walers[0].engineering_line_authority),
                         ("formal", "manual_repair"))
        self.assertFalse(any(message.code.startswith("WALER_LOOSE_")
                             for message in staged.messages))

    def test_source_create_discovers_previously_unconnected_strut(self):
        other = waler("W9", source_handles=("B",), start=(0.0, 1000.0),
                      end=(1000.0, 1000.0), contact_face_state="formal")
        strut = Strut(
            id="S1", start=(500.0, 0.0), end=(500.0, 1000.0),
            source_layer="STRUT", source_handles=("S",), source_entity_types=("LINE",),
            recognition_method="test", centerline_computed=False, source_width=0.0,
            from_waler="", to_waler="", confidence=1.0,
        )
        context = ElevationContext(records=(
            ElevationRecord(ROOT, "waler", ROOT, "primary_support", 1200),
            ElevationRecord("waler:B", "waler", "waler:B", "primary_support", 1200),
            ElevationRecord("strut:S", "strut", "strut:S", "primary_support", 1200),
        ))
        current = result(walers=(other,), struts=(strut,), elevation_context=context)
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        staged = formalize_waler_source_engineering_line(
            current, baseline, (0.0, 0.0), (1000.0, 0.0))
        rebuilt = staged.struts[0]
        self.assertEqual({rebuilt.from_waler, rebuilt.to_waler}, {"W1", "W9"})
        self.assertTrue(rebuilt.terminal_topology_authoritative)

    def test_current_blocker_commits_but_integrity_race_rejects(self):
        far = Strut(
            id="S1", start=(5000.0, 0.0), end=(5000.0, 1000.0),
            source_layer="STRUT", source_handles=("S",), source_entity_types=("LINE",),
            recognition_method="test", centerline_computed=False, source_width=0.0,
            from_waler="", to_waler="", confidence=1.0,
        )
        blocker = ValidationMessage(
            "error", "STRUT_NOT_CONNECTED", "current blocker", "strut", ("S",))
        context = ElevationContext(records=(
            ElevationRecord(ROOT, "waler", ROOT, "primary_support", 1200),
            ElevationRecord("strut:S", "strut", "strut:S", "primary_support", 1200),
        ))
        current = result(struts=(far,), messages=(*result().messages, blocker),
                         elevation_context=context)
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        staged = formalize_waler_source_engineering_line(
            current, baseline, (0.0, 100.0), (1000.0, 100.0))
        self.assertFalse(staged.can_import)
        self.assertIn("STRUT_NOT_CONNECTED", {message.code for message in staged.messages})

    def test_source_created_decision_round_trips_and_replays_same_factory(self):
        current = result()
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        created = formalize_waler_source_engineering_line(
            current, baseline, (0.0, 100.0), (1000.0, 100.0))
        overrides = capture_manual_overrides(created)
        parsed = manual_overrides_from_review_state(
            {"manual_overrides": [manual_override_to_mapping(item) for item in overrides]})
        replayed, report = replay_manual_overrides(current, parsed)
        self.assertEqual(
            parsed,
            tuple(replace(item, source_engineering_line_adopted=True) for item in overrides),
        )
        self.assertEqual(len(replayed.walers), 1)
        restored = replayed.walers[0]
        self.assertEqual(restored.source_handles, created.walers[0].source_handles)
        self.assertEqual(restored.source_width_state, created.walers[0].source_width_state)
        self.assertEqual(restored.material_spec, created.walers[0].material_spec)
        self.assertEqual(restored.engineering_line_authority, "manual_repair")
        self.assertEqual(report.preserved, ("W1 人工正式工程線",))

    def test_replay_failure_keeps_candidate_state_atomic(self):
        current = result()
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        created = formalize_waler_source_engineering_line(
            current, baseline, (0.0, 100.0), (1000.0, 100.0))
        override = capture_manual_overrides(created)[0]
        unavailable = result(elevation_context=ElevationContext())
        replayed, report = replay_manual_overrides(unavailable, (override,))
        self.assertEqual(len(replayed.walers), 1)
        self.assertEqual(replayed.walers[0].engineering_line_authority, "manual_repair")
        self.assertIn(
            "ELEVATION_RELATION_REQUIRES_REVIEW",
            {message.code for message in replayed.messages},
        )
        self.assertEqual(report.preserved, ("W1 人工正式工程線",))

    def test_workflow_source_plan_is_side_effect_free_and_commit_is_guarded(self):
        initial = result(source_member_catalogue=(("waler", waler("T")),))
        importer = SimpleNamespace(source_fingerprint="FACE",
                                   tolerances=GeometryTolerances(),
                                   layer_names=("WALER",))
        workflow = DXFReviewWorkflow(importer, "drawing.dxf", initial_world_result=initial)
        target = build_waler_source_target(
            workflow.world_result, ("A",), base_revision=workflow.revision)
        plan = workflow.plan_waler_source_engineering_line_repair(
            target, (0.0, 100.0), (1000.0, 100.0), request_adoption_id="REQ:EVENT")
        self.assertEqual(workflow.world_result.walers, ())
        self.assertEqual(plan.member_id, "W1")
        with self.assertRaisesRegex(Exception, "request"):
            workflow.commit_waler_source_engineering_line_repair(
                plan, request_adoption_id="OTHER")
        self.assertEqual(workflow.world_result.walers, ())
        workflow.commit_waler_source_engineering_line_repair(
            plan, request_adoption_id="REQ:EVENT")
        self.assertEqual(workflow.revision, 1)
        self.assertEqual(len(workflow.world_result.walers), 1)
        self.assertEqual(workflow.world_result.walers[0].engineering_line_authority,
                         "manual_repair")

    def test_workflow_rejects_plan_when_split_occupancy_appears(self):
        initial = result(source_member_catalogue=(("waler", waler("T")),))
        importer = SimpleNamespace(source_fingerprint="FACE",
                                   tolerances=GeometryTolerances(),
                                   layer_names=("WALER",))
        workflow = DXFReviewWorkflow(importer, "drawing.dxf", initial_world_result=initial)
        target = build_waler_source_target(
            workflow.world_result, ("A",), base_revision=workflow.revision)
        plan = workflow.plan_waler_source_engineering_line_repair(
            target, (0.0, 100.0), (1000.0, 100.0), request_adoption_id="REQ")
        appeared = split_state()
        workflow.world_result = replace(workflow.world_result, waler_splits=appeared)
        workflow.waler_splits = appeared
        with self.assertRaisesRegex(Exception, "occupancy"):
            workflow.commit_waler_source_engineering_line_repair(
                plan, request_adoption_id="REQ")
        self.assertEqual(workflow.world_result.walers, ())

    def test_commit_late_failure_rolls_back_every_live_field(self):
        initial = result(source_member_catalogue=(("waler", waler("T")),))
        importer = SimpleNamespace(
            source_fingerprint="FACE",
            tolerances=GeometryTolerances(),
            layer_names=("WALER",),
        )
        workflow = DXFReviewWorkflow(importer, "drawing.dxf", initial_world_result=initial)
        target = build_waler_source_target(
            workflow.world_result, ("A",), base_revision=workflow.revision,
        )
        plan = workflow.plan_waler_source_engineering_line_repair(
            target, (0.0, 100.0), (1000.0, 100.0), request_adoption_id="ADOPT",
        )
        before = workflow.__dict__.copy()

        with patch.object(
            workflow, "_mutation_result", side_effect=RuntimeError("late failure"),
        ):
            with self.assertRaisesRegex(RuntimeError, "late failure"):
                workflow.commit_waler_source_engineering_line_repair(
                    plan, request_adoption_id="ADOPT",
                )

        self.assertEqual(workflow.__dict__, before)

    def test_full_workflow_save_hydrate_replay_chain(self):
        base = result(source_member_catalogue=(("waler", waler("T")),))

        class Importer:
            source_fingerprint = "FACE"
            tolerances = GeometryTolerances()
            layer_names = ("WALER",)

            def convert(self, **kwargs):
                return replace(
                    base,
                    elevation_context=kwargs["elevation_context"],
                    layer_classification=dict(kwargs["layer_roles"]),
                    excluded_sources=tuple(kwargs["excluded_sources"]),
                )

        importer = Importer()
        first = DXFReviewWorkflow(importer, "drawing.dxf", initial_world_result=base)
        target = build_waler_source_target(
            first.world_result, ("A",), base_revision=first.revision)
        plan = first.plan_waler_source_engineering_line_repair(
            target, (0.0, 100.0), (1000.0, 100.0),
            request_adoption_id="SESSION:REQUEST:1:EVENT")
        first.commit_waler_source_engineering_line_repair(
            plan, request_adoption_id="SESSION:REQUEST:1:EVENT")
        state = first.serialize_review_state()
        encoded = json.dumps(state, ensure_ascii=False)
        self.assertEqual(state["review_state_version"], 2)
        self.assertNotIn("SESSION:REQUEST:1:EVENT", encoded)
        self.assertNotIn("session_nonce", encoded)
        self.assertNotIn("request_id", encoded)
        self.assertNotIn("generation", encoded)

        restored = DXFReviewWorkflow(
            importer, "drawing.dxf", initial_state=state, resume_review=True)
        restored.recognize(restored.layer_roles)
        self.assertEqual(len(restored.world_result.walers), 1)
        member = restored.world_result.walers[0]
        self.assertEqual(member.source_handles, ("A",))
        self.assertEqual((member.world_start, member.world_end),
                         ((0.0, 100.0), (1000.0, 100.0)))
        self.assertEqual(member.engineering_line_authority, "manual_repair")
        self.assertEqual(restored.last_manual_replay_report.needs_review, ())

    def test_incomplete_source_kinds_and_elevation_are_rejected(self):
        geometries = (
            SourceGeometry("waler", "A", ((0, 0), (1000, 0)), False, "WALER", "LWPOLYLINE"),
            SourceGeometry("waler", "A", ((0, 0), (1000, 0)), False, "", "LINE"),
            SourceGeometry("waler", "A", ((0, 0), (1000, 0), (1000, 1)), False, "WALER", "LINE"),
        )
        for geometry in geometries:
            with self.subTest(geometry=geometry):
                self.assertFalse(resolve_waler_source_baseline(
                    result(source_geometry=(geometry,)), ("A",)).eligible)
        self.assertFalse(resolve_waler_source_baseline(
            result(elevation_context=ElevationContext(fresh=True)), ("A",)).eligible)
        self.assertFalse(resolve_waler_source_baseline(result(elevation_context=ElevationContext(
            records=(ElevationRecord(ROOT, "waler", ROOT, "primary_support", 1200,
                                     "requires_review", "moved"),))), ("A",)).eligible)

    def test_allocator_is_staged_and_split_member_target_is_preserved(self):
        current = result(walers=(waler("W1", source_handles=("B",)),
                                 waler("W3", source_handles=("C",))))
        self.assertEqual(allocate_waler_member_id(current), "W2")
        baseline = resolve_waler_source_baseline(current, ("A",)).require()
        with self.assertRaises(Exception):
            stage_waler_from_baseline(current, replace(baseline, root_identity="waler:OTHER"))
        self.assertEqual(allocate_waler_member_id(current), "W2")
        child = WalerSubjectKey.fresh(ROOT)
        target = WalerSourceTarget("waler", ("A",), member_id="W7", split_subject=child,
            base_revision=1, source_fingerprint="FACE", occupancy_signature="sig")
        self.assertEqual(target.split_subject, child)
        self.assertFalse(target.is_source_create)


if __name__ == "__main__":
    unittest.main()
