"""Trace observation never grants canonical recognition or persistent state."""
from dataclasses import FrozenInstanceError, fields, is_dataclass, replace
from contextlib import ExitStack
import gc
import json
import struct
import weakref
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.corner_brace_replay_trace import (
    _CornerBraceReplayOperation, _CornerBraceReplayTrace,
    _corner_brace_replay_trace_valid,
)
from dxf_import.corner_brace_visible_support import _SupportBundle, _make_support_bundle
from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter
from dxf_import.member_elevations import ElevationRecord, MemberElevations
from dxf_import.models import DXFImportResult, ExcludedSource, SourceManualOverride
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_visible_support_geometry import scoped_group


RAILS = (((-0., 0.), (600., 0.)), ((0., 300.), (600., 300.)))


def importer_fixture():
    document = ezdxf.new("R2010")
    for name in ("W", "S", "S-BEAM"):
        document.layers.add(name, color=3, lineweight=50)
    leaf = document.blocks.new("REPLAY_TRACE")
    for a, b in RAILS:
        leaf.add_line(a, b, dxfattribs={"layer": "0"})
    root = document.modelspace().add_blockref("REPLAY_TRACE", (0, 0), dxfattribs={"layer": "S-BEAM"})
    importer = DXFImporter("unused.dxf")
    importer._document = document
    importer._source_fingerprint = "F" * 64
    workflow = DXFReviewWorkflow(importer, importer.file_path)
    return workflow, root, {"W": "waler", "S": "strut", "S-BEAM": "corner_brace"}


class ReplayTraceProjectionTests(unittest.TestCase):
    def trace(self, operation, **changes):
        group, contexts = scoped_group(RAILS, nested=True)
        contexts = (replace(contexts[0], **changes),)
        operation.collect(group, contexts)
        return operation.snapshot()[-1]

    def test_auto_only_trace_and_bundle_have_different_types_and_permissions(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            view = self.trace(operation)
            self.assertIsInstance(view, _CornerBraceReplayTrace)
            self.assertNotIsInstance(view, _SupportBundle)
            self.assertTrue(_corner_brace_replay_trace_valid(view, operation=operation))
            bundle, reasons = _make_support_bundle(view.root_key, view.source_handles, view.raw, (view.context,))
            self.assertIsInstance(bundle, _SupportBundle)
            self.assertEqual((), reasons)
            self.assertFalse(any(f.name in {"eligibility", "route", "body", "ownership", "builder"} for f in fields(view)))

    def test_manual_pending_and_excluded_trace_preserve_actual_authority(self):
        for kind in ("manual", "pending", "excluded"):
            with self.subTest(kind=kind), _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
                view = self.trace(operation, authority="protected",
                    activity="excluded" if kind == "excluded" else "active",
                    protected_references=((kind, "original target owner"),))
                self.assertTrue(_corner_brace_replay_trace_valid(view, operation=operation), view.issues)
                self.assertEqual("protected", view.context.authority)
                self.assertEqual(((kind, "original target owner"),), view.context.protected_references)
                self.assertFalse(view.decision.proved)
                self.assertIn("protected_authority", view.decision.reasons)
                bundle, reasons = _make_support_bundle(view.root_key, view.source_handles, view.raw, (view.context,))
                self.assertIsInstance(bundle, _SupportBundle)
                self.assertEqual((), reasons)
                self.assertTrue(bundle.proof.geometry_proved)
                self.assertFalse(bundle.proof.proved)
                self.assertIn("protected_authority", bundle.proof.adoption_reasons)
                self.assertEqual(view.raw, bundle.raw)
                self.assertEqual(view.decision, bundle.proof)
                if kind == "excluded":
                    self.assertIn("excluded_source_owner", view.decision.reasons)

    def test_unknown_authority_is_observed_but_never_validated(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            view = self.trace(operation, authority="unknown")
            self.assertEqual("unknown", view.context.authority)
            self.assertIn("authority_unknown", view.decision.reasons)
            self.assertFalse(_corner_brace_replay_trace_valid(view, operation=operation))

    def test_raw_atoms_preserve_binary64_leaf_transform_and_actual_finite_coverage(self):
        lines = (RAILS[0], tuple(reversed(RAILS[0])), ((100., 0.), (200., 0.)))
        group, contexts = scoped_group(lines, nested=True)
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            operation.collect(group, contexts)
            view, = operation.snapshot()
            self.assertTrue(_corner_brace_replay_trace_valid(view, operation=operation))
            self.assertEqual(3, len(view.raw))
            self.assertEqual({"reverse_duplicate", "covered"}, {k for s in view.intervals for _, _, k in s.relations})
            for raw, source in zip(view.raw, view.sources):
                self.assertEqual(raw.id, source.id)
                self.assertEqual(3, len(raw.leaf.instance_path))
                self.assertEqual(16, len(raw.leaf.transform))
                self.assertTrue(raw.binary64)
            covered_index = 2
            atoms = [a for s in view.intervals for a in s.atoms if covered_index in a.raw_indices]
            self.assertEqual(1, len(atoms))
            self.assertLess(atoms[0].end - atoms[0].start, view.intervals[0].end - view.intervals[0].start)

    def test_stale_cross_operation_and_reentry_are_rejected(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as first:
            view = self.trace(first)
            with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as second:
                self.assertFalse(_corner_brace_replay_trace_valid(view, operation=second))
        self.assertFalse(_corner_brace_replay_trace_valid(view, operation=first))
        self.assertEqual([], first._views)
        with self.assertRaises(RuntimeError):
            first.__enter__()

    def test_wrong_root_source_set_leaf_authority_and_atomic_gap_are_rejected(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            view = self.trace(operation)
            span = view.intervals[0]
            bad = (
                replace(view, root_key="corner_brace:OTHER"),
                replace(view, source_handles=("OTHER",)),
                replace(view, raw=(replace(view.raw[0], leaf=None), *view.raw[1:])),
                replace(view, intervals=(replace(span, atoms=()), *view.intervals[1:])),
                replace(view, context=replace(view.context, activity_owner=None)),
                replace(view, context=replace(view.context, authority="protected", protected_references=())),
                replace(view, context=replace(view.context, proofs=(*view.context.proofs, ("authority", "different")))),
                replace(view, raw=(replace(view.raw[0], leaf=replace(view.raw[0].leaf, instance_path=())), *view.raw[1:])),
            )
            for value in bad:
                with self.subTest(value=value):
                    self.assertFalse(_corner_brace_replay_trace_valid(value, operation=operation))

    def test_trace_is_frozen_and_cannot_be_used_as_bundle_raw_input(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            view = self.trace(operation)
            with self.assertRaises(FrozenInstanceError):
                view.root_key = "other"
            with self.assertRaises(TypeError):
                _make_support_bundle(view.root_key, view.source_handles, view, (view.context,))
            with self.assertRaises(TypeError):
                replace(view, intervals=list(view.intervals))
            with self.assertRaises(TypeError):
                replace(view.intervals[0], atoms=list(view.intervals[0].atoms))

    def test_collector_and_views_are_not_retained_after_operation(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            view = self.trace(operation)
            owner_ref, view_ref = weakref.ref(operation), weakref.ref(view)
        del operation, view
        gc.collect()
        self.assertIsNone(owner_ref())
        self.assertIsNone(view_ref())


class ReplayTraceHandoffTests(unittest.TestCase):
    def test_direct_and_owned_operation_convert_are_exact_equal_without_old_recognizer(self):
        # F 6.1: the direct entry uses the standalone adapter and the same core;
        # an explicitly owned operation must give the identical result.
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        workflow, root, roles = importer_fixture()
        importer = workflow.importer
        context = workflow._corner_brace_scope_context(roles, ElevationContext(fresh=True), (), ())
        with patch("dxf_import.recognition._corner_brace_candidates_from_group",
                   side_effect=AssertionError("old recognizer")) as legacy:
            before = importer.convert(layer_roles=roles)
            with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
                with _CornerBraceRecognitionOperation(operation, context) as routes:
                    after = importer.convert(layer_roles=roles, _corner_brace_scope_context=routes.contexts,
                                             _corner_brace_trace_sink=operation, _corner_brace_routes=routes)
                view, = operation.snapshot()
                self.assertTrue(_corner_brace_replay_trace_valid(view, operation=operation), view.issues)
        self.assertTrue(after.corner_brace_body_evidence)
        # Unified-core fragments use core ids; each must still be exactly one
        # traced source line of the same handle (no new or moved geometry).
        traced = {(source.id.partition(":")[0], source.line) for source in view.sources}
        for body in after.corner_brace_body_evidence:
            for fragment in body.fragments:
                self.assertIn((fragment.source_handle, fragment.line), traced)
        self.assertEqual(before, after)
        self.assertEqual(before.to_debug_dict(), after.to_debug_dict())
        self.assertEqual(json.dumps(before.to_debug_dict(), sort_keys=True),
                         json.dumps(after.to_debug_dict(), sort_keys=True))
        def source_bits(result):
            return tuple(struct.pack(">d", value) for source in result.source_geometry
                         for point in source.points for value in point)
        self.assertEqual(source_bits(before), source_bits(after))
        self.assertEqual(0, legacy.call_count)
        self.assertFalse(any("trace" in f.name or "bundle" in f.name or "token" in f.name for f in fields(after)))

    def test_excluded_source_is_observed_before_filtering_but_not_revived(self):
        workflow, root, roles = importer_fixture()
        handle = root.dxf.handle
        excluded = ExcludedSource("corner_brace", (handle,))
        context = workflow._corner_brace_scope_context(roles, ElevationContext(fresh=True), (excluded,), ())
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation, \
                _CornerBraceRecognitionOperation(operation, context) as routes:
            result = workflow.importer.convert(layer_roles=roles, excluded_sources=(excluded,),
                _corner_brace_scope_context=routes.contexts, _corner_brace_trace_sink=operation,
                _corner_brace_routes=routes)
            view, = operation.snapshot()
            self.assertEqual("excluded", view.context.activity)
            self.assertEqual("protected", view.context.authority)
            self.assertTrue(view.raw)
            self.assertEqual((), result.corner_braces)
            self.assertEqual((), result.corner_brace_body_evidence)
            self.assertFalse(view.decision.proved)

    def test_importer_exception_discards_collected_trace_and_reraises(self):
        workflow, _, roles = importer_fixture()
        contexts = workflow._corner_brace_scope_context(roles, ElevationContext(fresh=True), (), ())
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            # F 6.1: inject into the unified core; the old recognizer is unreachable.
            with patch("dxf_import.corner_brace_recognition._build_canonical_geometry",
                       side_effect=RuntimeError("injected failure")):
                with self.assertRaisesRegex(RuntimeError, "injected failure"):
                    with _CornerBraceRecognitionOperation(operation, contexts) as routes:
                        workflow.importer.convert(layer_roles=roles, _corner_brace_scope_context=routes.contexts,
                                                  _corner_brace_trace_sink=operation, _corner_brace_routes=routes)
            self.assertFalse(operation.active)
            self.assertEqual([], operation._views)
            with self.assertRaises(RuntimeError):
                operation.snapshot()

    def test_real_staged_owner_gets_trace_then_discards_it_without_replay_handoff(self):
        workflow, root, roles = importer_fixture()
        captured = []
        original = _CornerBraceReplayOperation.snapshot
        def snapshot(owner):
            views = original(owner)
            captured.append((owner, views))
            return views
        before_state = dict(workflow.__dict__)
        with patch.object(_CornerBraceReplayOperation, "snapshot", snapshot), patch(
                "dxf_import.recognition._corner_brace_finite_core_from_group", side_effect=AssertionError("canonical called")) as core:
            result, report = workflow._recognize_staged((), layer_roles=roles)
        self.assertEqual(1, len(captured))
        owner, views = captured[0]
        self.assertEqual("corner_brace:" + root.dxf.handle, views[0].root_key)
        self.assertFalse(owner.active)
        self.assertEqual([], owner._views)
        self.assertFalse(_corner_brace_replay_trace_valid(views[0], operation=owner))
        self.assertEqual(before_state, workflow.__dict__)
        self.assertEqual(0, core.call_count)
        self.assertFalse(any(value is owner or value is views for value in result.__dict__.values()))

    def test_staged_failure_discards_trace_and_does_not_change_live_state(self):
        workflow, _, roles = importer_fixture()
        owners = []
        original = _CornerBraceReplayOperation.snapshot
        def snapshot(owner):
            owners.append(owner)
            return original(owner)
        before = dict(workflow.__dict__)
        with patch.object(_CornerBraceReplayOperation, "snapshot", snapshot), patch(
                "dxf_import.review_workflow.replay_manual_overrides", side_effect=RuntimeError("staged failure")):
            with self.assertRaisesRegex(RuntimeError, "staged failure"):
                workflow._recognize_staged((), layer_roles=roles)
        self.assertEqual(before, workflow.__dict__)
        self.assertFalse(owners[0].active)
        self.assertEqual([], owners[0]._views)

    def test_real_manual_and_pending_staged_calls_receive_protected_trace_without_old_recognizer(self):
        for kind in ("manual", "pending"):
            with self.subTest(kind=kind):
                workflow, root, roles = importer_fixture()
                override = SourceManualOverride("corner_brace", (root.dxf.handle,),
                    geometry_selection_source="manual", geometry_coordinate_space="world",
                    world_start=(0., 150.), world_end=(600., 150.))
                state = MemberElevations()
                identity = "corner_brace:" + root.dxf.handle
                state.records[identity] = ElevationRecord(identity, "corner_brace", identity,
                                                          "primary_support", 1375)
                if kind == "pending":
                    workflow.world_result = replace(workflow.importer.convert(layer_roles=roles),
                                                    pending_manual_overrides=(override,))
                observed = []
                original = _CornerBraceReplayOperation.snapshot
                def snapshot(owner):
                    views = original(owner)
                    for view in views:
                        observed.append((view, _corner_brace_replay_trace_valid(view, operation=owner)))
                    return views
                with ExitStack() as stack:
                    stack.enter_context(patch.object(_CornerBraceReplayOperation, "snapshot", snapshot))
                    # F 6.1 / D1: protected sources compute geometry with the unified
                    # core; adoption stays protected. The old recognizer never runs.
                    spies = [stack.enter_context(patch(path, side_effect=AssertionError("old recognizer")))
                             for path in ("dxf_import.recognition._corner_brace_candidates_from_group",
                                          "dxf_import.recognition.build_corner_brace_body_hypotheses",
                                          "dxf_import.corner_brace_recognition._terminal_plates")]
                    workflow._recognize_staged((), (override,), layer_roles=roles, elevation_state=state)
                    self.assertEqual([0, 0, 0], [spy.call_count for spy in spies])
                view, valid = observed[0]
                self.assertTrue(valid, view.issues)
                self.assertEqual("protected", view.context.authority)
                self.assertFalse(view.decision.proved)
                bundle, reasons = _make_support_bundle(view.root_key, view.source_handles, view.raw, (view.context,))
                self.assertIsInstance(bundle, _SupportBundle)
                self.assertEqual((), reasons)
                self.assertTrue(bundle.proof.geometry_proved)
                self.assertFalse(bundle.proof.proved)
                self.assertIn("protected_authority", bundle.proof.adoption_reasons)
                self.assertEqual(view.raw, bundle.raw)

    def test_pending_context_missing_elevation_owner_is_incomplete_not_promoted(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            group, contexts = scoped_group(RAILS)
            operation.collect(group, (replace(contexts[0], elevation_owner=None, elevation_status="unknown",
                authority="protected", protected_references=(("pending", "original"),)),))
            view, = operation.snapshot()
            self.assertIn("elevation_owner_unproved", view.issues)
            self.assertFalse(_corner_brace_replay_trace_valid(view, operation=operation))
            self.assertEqual("protected", view.context.authority)

    def test_importer_rejects_wrong_fingerprint_and_closed_owner(self):
        workflow, _, roles = importer_fixture()
        with _CornerBraceReplayOperation(source_fingerprint="OTHER") as other:
            with self.assertRaises(ValueError):
                workflow.importer.convert(layer_roles=roles, _corner_brace_trace_sink=other)
        with self.assertRaises(ValueError):
            workflow.importer.convert(layer_roles=roles, _corner_brace_trace_sink=other)

    def test_result_only_has_no_projection_entry_and_rejects_trace_field(self):
        self.assertNotIn("trace", {f.name for f in fields(DXFImportResult)})
        workflow, _, roles = importer_fixture()
        result = workflow.importer.convert(layer_roles=roles)
        with self.assertRaises(TypeError):
            replace(result, _corner_brace_trace=object())
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            with self.assertRaises(AttributeError):
                operation.collect(result, ())
            self.assertEqual((), operation.snapshot())


class ReplayTraceConsumerTests(unittest.TestCase):
    @staticmethod
    def complete_two_targets(result):
        body, = result.corner_brace_body_evidence
        clone = replace(body, signature="another-complete-target")
        relationships = tuple(replace(a, body_signature=clone.signature)
                              for a in result.corner_brace_relationship_assessments
                              if a.body_signature == body.signature)
        return replace(result, corner_brace_body_evidence=(body, clone),
                       corner_brace_relationship_assessments=(*result.corner_brace_relationship_assessments, *relationships))

    def replay_fixture(self, operation, *, secondary=False, collect=True):
        from dxf_import.corner_brace_recognition import build_corner_brace_body_hypotheses, assess_corner_brace_relationship
        from dxf_import.corner_brace_repair import plan_corner_brace_repair, apply_corner_brace_repair
        from dxf_import.models import SourceGeometry, ValidationMessage, GeometryTolerances
        from dxf_import.recognition import _corner_brace_source_rows
        from dxf_import.source_exclusion import capture_manual_overrides
        from dxf_import.validation import build_problem_records, build_review_items
        from tests.test_dxf_corner_brace_repair import _result

        # Two real finite relationships make selection an explicit manual act.
        # Use the unchanged legacy producer and actual relationship predicate;
        # this fixture never builds canonical geometry or invents hard_valid.
        lines = (((-150., 850.), (850., -150.)), ((150., 1150.), (1150., 150.)))
        if secondary:
            lines = tuple(tuple((x, y + 3000.) for x, y in line) for line in lines)
            # A real extra covered leaf also gives this second source a distinct
            # producer root/leaf table. It is not a synthetic ID alias.
            lines = (*lines, ((-140., 3840.), (-130., 3830.)))
        group, contexts = scoped_group(lines)
        sources = tuple(row[0] for row in _corner_brace_source_rows(group))
        bodies = build_corner_brace_body_hypotheses(group.key, tuple(sorted(group.handles)), sources, GeometryTolerances())
        self.assertEqual(1, len(bodies))
        body, = bodies
        base, _ = _result(target_kind="unresolved", include_primary=False)
        waler = base.walers[0]
        duplicate = replace(waler, id="W3", source_handles=("W-W3",))
        strut = base.struts[1 if secondary else 0]
        start, end = ((0., 4000.), (1000., 3000.)) if secondary else ((0., 1000.), (1000., 0.))
        assessments = tuple(assess_corner_brace_relationship(body,
            waler_source_handles=w.source_handles, strut_source_handles=strut.source_handles,
            waler_intersection=start, strut_intersection=end,
            occluding_lines=(), tolerances=GeometryTolerances()) for w in (waler, duplicate))
        self.assertTrue(all(a.hard_valid for a in assessments))
        current = replace(base, source_fingerprint="F" * 64, walers=(*base.walers, duplicate),
            corner_brace_body_evidence=(body,), corner_brace_relationship_assessments=assessments,
            source_geometry=tuple(SourceGeometry("corner_brace", s.source_handle, s.line, False,
                group.layer, "LINE") for s in sources),
            messages=(ValidationMessage("error", "CORNER_BRACE_RELATIONSHIP_UNRESOLVED",
                "Two finite relationships require explicit selection", "corner_brace", tuple(sorted(group.handles))),))
        items = build_review_items(current, build_problem_records(current))
        targets = tuple(i for i in items if i.role == "corner_brace")
        self.assertEqual(1, len(targets))
        target, = targets
        plan = plan_corner_brace_repair(current, target, base_revision=0, review_items=items)
        if secondary:
            plan = replace(plan, preferred_display_id="CB2")
        candidates = tuple(c for c in plan.candidates if c.target_waler_id == waler.id)
        self.assertEqual(1, len(candidates))
        candidate, = candidates
        saved, _ = apply_corner_brace_repair(current, target, plan, candidate.id, explicit_adoption=True)
        overrides = tuple(o for o in capture_manual_overrides(saved) if o.corner_brace_repair is not None)
        self.assertEqual(1, len(overrides))
        override, = overrides
        if secondary:
            # Report label collision without conflicting adopted member IDs.
            override = replace(override, display_id="CB1")
        context = replace(contexts[0], authority="protected",
            protected_references=(("manual_or_pending", override.subject_identity),),
            target_owners=(override.subject_identity,))
        if collect:
            operation.collect(group, (context,))
        return saved, current, override, group, context

    def test_complete_protected_one_to_one_replay_retains_original_record_and_exact_line(self):
        from dataclasses import asdict
        from dxf_import.source_exclusion import replay_manual_overrides
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, override, _, _ = self.replay_fixture(operation)
            views = operation.snapshot()
            before = asdict(override)
            replayed, report = replay_manual_overrides(current, (override,), _saved_result=saved,
                _saved_views=views, _current_views=views, _operation=operation)
            self.assertEqual((), report.needs_review)
            self.assertTrue(report.preserved)
            member, = replayed.corner_braces
            self.assertIs(override.corner_brace_repair, member.repair_provenance)
            self.assertEqual((override.corner_brace_repair.adopted_world_start,
                              override.corner_brace_repair.adopted_world_end), (member.world_start, member.world_end))
            self.assertEqual(before, asdict(override))
            self.assertFalse(views[0].decision.proved)

    def test_missing_ambiguous_unmapped_boundaries_coverage_and_stale_views_never_apply(self):
        from dataclasses import asdict
        from dxf_import.source_exclusion import replay_manual_overrides
        from dxf_import.corner_brace_scope import _assess_corner_brace_scope
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, override, _, _ = self.replay_fixture(operation)
            view, = operation.snapshot()
            body, = current.corner_brace_body_evidence
            common = dict(_saved_result=saved, _saved_views=(view,), _current_views=(view,), _operation=operation)
            other_context = replace(view.context, target_owners=("different authority owner",),
                                    protected_references=(("manual_or_pending", "different authority owner"),))
            other_decision = _assess_corner_brace_scope(view.root_key, view.source_handles,
                tuple(raw.leaf for raw in view.raw), (other_context,))
            other_view = replace(view, context=other_context, decision=other_decision)
            self.assertTrue(_corner_brace_replay_trace_valid(other_view, operation=operation))
            cases = (
                ("missing", current, override, {"_current_views": ()}),
                ("unmapped", current, replace(override, corner_brace_repair=replace(override.corner_brace_repair,
                    body_signature="unmapped")), {}),
                ("saved=1 current=2 (current target collision)", self.complete_two_targets(current), override, {}),
                ("saved=2 current=1 (symmetric saved collision)", current, override,
                    {"_saved_result": self.complete_two_targets(saved)}),
                ("root", replace(current, corner_brace_body_evidence=(replace(body, group_key="corner_brace:OTHER"),)), override, {}),
                ("authority", current, override, {"_saved_views": (other_view,)}),
                ("waler", current, replace(override, corner_brace_repair=replace(override.corner_brace_repair,
                    target_waler_identity="waler:OTHER")), {}),
                ("strut", current, replace(override, corner_brace_repair=replace(override.corner_brace_repair,
                    target_strut_identity="strut:OTHER")), {}),
                ("trace gap", current, override, {"_current_views": (replace(view, intervals=()),)}),
                ("leaf", current, override, {"_current_views": (replace(view,
                    raw=(replace(view.raw[0], leaf=None), *view.raw[1:])),)}),
                ("fingerprint", replace(current, source_fingerprint="OTHER"), override, {}),
                ("source set", current, override, {"_current_views": (replace(view, source_handles=("OTHER",)),)}),
            )
            for name, result, record, changes in cases:
                with (self.subTest(name=name), patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply,
                        patch.object(DXFReviewWorkflow, "commit_corner_brace_repair") as commit,
                        patch.object(DXFReviewWorkflow, "_adopt_source_exclusion_plan") as adopt):
                    before = asdict(record)
                    replayed, report = replay_manual_overrides(result, (record,), **{**common, **changes})
                    self.assertTrue(report.needs_review)
                    self.assertEqual((record,), replayed.pending_manual_overrides)
                    self.assertIs(record, replayed.pending_manual_overrides[0])
                    self.assertFalse(replayed.can_import)
                    self.assertEqual([0, 0, 0], [apply.call_count, commit.call_count, adopt.call_count])
                    self.assertEqual(before, asdict(record))
            with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as other_operation:
                replayed, report = replay_manual_overrides(current, (override,), **{**common, "_operation": other_operation})
                self.assertTrue(report.needs_review)
                self.assertEqual((override,), replayed.pending_manual_overrides)
        replayed, report = replay_manual_overrides(current, (override,), **common)
        self.assertTrue(report.needs_review)
        self.assertEqual((override,), replayed.pending_manual_overrides)

    def test_wrong_subject_reassignment_retains_pending_and_same_subject_clears_only_it(self):
        from dxf_import.source_exclusion import resolve_pending_manual_input
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            _, current, override, _, _ = self.replay_fixture(operation)
            other = replace(override, corner_brace_repair=replace(override.corner_brace_repair,
                subject_key=replace(override.corner_brace_repair.subject_key, base_geometry_key="different target")))
            pending = replace(current, pending_manual_overrides=(override, other))
            wrong = resolve_pending_manual_input(pending, "corner_brace", override.source_handles,
                corner_subject=replace(override.corner_brace_repair.subject_key, base_geometry_key="wrong subject"))
            self.assertEqual((override, other), wrong.pending_manual_overrides)
            resolved = resolve_pending_manual_input(pending, "corner_brace", override.source_handles,
                corner_subject=override.corner_brace_repair.subject_key)
            self.assertEqual((other,), resolved.pending_manual_overrides)

    def test_unmapped_subject_does_not_prevent_other_unique_manual_replay(self):
        from dxf_import.source_exclusion import replay_manual_overrides
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, override, _, _ = self.replay_fixture(operation)
            other = replace(override, source_handles=("ABSENT",), corner_brace_repair=replace(override.corner_brace_repair,
                subject_key=replace(override.corner_brace_repair.subject_key, source_handles=("ABSENT",))))
            views = operation.snapshot()
            result, report = replay_manual_overrides(current, (other, override), _saved_result=saved,
                _saved_views=views, _current_views=views, _operation=operation)
            self.assertEqual((other,), result.pending_manual_overrides)
            self.assertEqual(1, len(result.corner_braces))
            self.assertIs(override.corner_brace_repair, result.corner_braces[0].repair_provenance)
            self.assertTrue(report.preserved)
            self.assertTrue(report.needs_review)

    def test_each_of_two_complete_current_targets_independently_passes_then_combination_is_ambiguous(self):
        from dxf_import.corner_brace_repair import _resolve_saved_corner_brace_body, plan_corner_brace_repair
        from dxf_import.corner_brace_replay_trace import _corner_brace_replay_body_trace_valid
        from dxf_import.validation import build_problem_records, build_review_items
        from dxf_import.source_exclusion import replay_manual_overrides
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, override, _, _ = self.replay_fixture(operation)
            views = operation.snapshot()
            current = self.complete_two_targets(current)
            self.assertEqual(1, len(saved.corner_brace_body_evidence))
            self.assertEqual(2, len(current.corner_brace_body_evidence))
            kwargs = dict(_saved_views=views, _current_views=views, _operation=operation)
            for body in current.corner_brace_body_evidence:
                self.assertTrue(_corner_brace_replay_body_trace_valid(views[0], body, operation=operation))
                relationships = tuple(a for a in current.corner_brace_relationship_assessments if a.body_signature == body.signature)
                self.assertEqual(2, len(relationships))
                self.assertTrue(all(a.hard_valid for a in relationships))
                singleton = replace(current, corner_brace_body_evidence=(body,), corner_brace_relationship_assessments=relationships)
                self.assertEqual(body.signature, _resolve_saved_corner_brace_body(saved, singleton, override.corner_brace_repair, **kwargs))
                items = build_review_items(singleton, build_problem_records(singleton))
                target, = tuple(i for i in items if i.role == "corner_brace")
                plan = plan_corner_brace_repair(singleton, target, base_revision=0, review_items=items)
                candidates = tuple(c for c in plan.candidates if c.body_signature == body.signature and c.target_waler_id == "W1")
                self.assertEqual(1, len(candidates))
                candidate, = candidates
                self.assertEqual((override.corner_brace_repair.adopted_world_start, override.corner_brace_repair.adopted_world_end),
                                 (candidate.world_start, candidate.world_end))
            self.assertIsNone(_resolve_saved_corner_brace_body(saved, current, override.corner_brace_repair, **kwargs))
            with (patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply,
                  patch.object(DXFReviewWorkflow, "commit_corner_brace_repair") as commit,
                  patch.object(DXFReviewWorkflow, "_adopt_source_exclusion_plan") as adopt):
                result, report = replay_manual_overrides(current, (override,), _saved_result=saved, **kwargs)
                self.assertTrue(report.needs_review)
                self.assertEqual((override,), result.pending_manual_overrides)
                self.assertEqual([0, 0, 0], [apply.call_count, adopt.call_count, commit.call_count])

    def test_symmetric_two_saved_targets_each_pass_alone_but_combination_is_rejected(self):
        from dxf_import.corner_brace_repair import _resolve_saved_corner_brace_body
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, override, _, _ = self.replay_fixture(operation)
            saved = self.complete_two_targets(saved)
            views = operation.snapshot()
            kwargs = dict(_saved_views=views, _current_views=views, _operation=operation)
            for body in saved.corner_brace_body_evidence:
                relationships = tuple(a for a in saved.corner_brace_relationship_assessments if a.body_signature == body.signature)
                singleton = replace(saved, corner_brace_body_evidence=(body,), corner_brace_relationship_assessments=relationships)
                selected = replace(override.corner_brace_repair, body_signature=body.signature)
                self.assertEqual(current.corner_brace_body_evidence[0].signature,
                    _resolve_saved_corner_brace_body(singleton, current, selected, **kwargs))
            self.assertIsNone(_resolve_saved_corner_brace_body(saved, current, override.corner_brace_repair, **kwargs))


class ReplaySubjectIsolationTests(ReplayTraceConsumerTests):
    @staticmethod
    def merge(first, second):
        return replace(first, source_geometry=(*first.source_geometry, *second.source_geometry),
            corner_brace_body_evidence=(*first.corner_brace_body_evidence, *second.corner_brace_body_evidence),
            corner_brace_relationship_assessments=(*first.corner_brace_relationship_assessments, *second.corner_brace_relationship_assessments),
            corner_braces=(*first.corner_braces, *second.corner_braces), messages=(*first.messages, *second.messages))

    def batch(self, operation):
        saved_a, current_a, a, group_a, context_a = self.replay_fixture(operation)
        saved_b, current_b, b, group_b, context_b = self.replay_fixture(operation, secondary=True)
        self.assertNotEqual(a.subject_identity, b.subject_identity)
        self.assertEqual(a.display_id, b.display_id)
        return (self.merge(saved_a, saved_b), self.merge(current_a, current_b), a, b,
                (saved_a, current_a, group_a, context_a), (saved_b, current_b, group_b, context_b))

    def run_replay(self, current, overrides, *, saved, operation, views=None):
        import dxf_import.source_exclusion as module
        observed = []
        original = module._corner_replay_needs_review
        def observe(record, dispositions):
            observed[:] = dispositions
            return original(record, dispositions)
        views = operation.snapshot() if views is None else views
        with patch.object(module, "_corner_replay_needs_review", observe):
            result, report = module.replay_manual_overrides(current, overrides, _saved_result=saved,
                _saved_views=views, _current_views=views, _operation=operation)
        return result, report, tuple(observed)

    def test_same_label_two_roots_both_success_have_independent_replayed_dispositions(self):
        from dxf_import.corner_brace_repair import apply_corner_brace_repair
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, a, b, _, _ = self.batch(operation)
            with patch("dxf_import.corner_brace_repair.apply_corner_brace_repair", wraps=apply_corner_brace_repair) as apply:
                result, report, dispositions = self.run_replay(current, (a, b), saved=saved, operation=operation)
                self.assertEqual(2, apply.call_count)
            self.assertEqual((), result.pending_manual_overrides)
            self.assertEqual((), report.needs_review)
            self.assertEqual(("replayed", "replayed"), tuple(d.status for d in dispositions))
            self.assertEqual((a, b), tuple(d.input for d in dispositions))
            self.assertEqual({a.subject_identity, b.subject_identity}, {
                "corner_brace:" + "|".join(c.source_handles) for c in result.corner_braces})
            for record in (a, b):
                member, = tuple(c for c in result.corner_braces if c.source_handles == record.source_handles)
                self.assertIs(record.corner_brace_repair, member.repair_provenance)

    def test_selected_fragment_membership_keeps_multiplicity_without_reordering_raw_trace(self):
        from dxf_import.corner_brace_replay_trace import _corner_brace_replay_body_trace_valid
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            _, current, _, _, _ = self.replay_fixture(operation, secondary=True)
            view, = operation.snapshot()
            body, = current.corner_brace_body_evidence
            raw_order = tuple((r.id, r.order, r.binary64) for r in view.raw)
            self.assertNotEqual(body.fragments, tuple(f for t in body.rail_tracks for f in t.fragments))
            self.assertTrue(_corner_brace_replay_body_trace_valid(view, body, operation=operation))
            self.assertFalse(_corner_brace_replay_body_trace_valid(view, replace(body, fragments=body.fragments[:-1]), operation=operation))
            self.assertFalse(_corner_brace_replay_body_trace_valid(view, replace(body, fragments=(*body.fragments, body.fragments[0])), operation=operation))
            self.assertEqual(raw_order, tuple((r.id, r.order, r.binary64) for r in view.raw))

    def test_same_label_two_failures_different_reasons_keep_both_original_inputs(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, a, b, _, _ = self.batch(operation)
            bad_a = replace(a, corner_brace_repair=replace(a.corner_brace_repair, body_signature="missing body"))
            bad_b = replace(b, corner_brace_repair=replace(b.corner_brace_repair,
                subject_key=replace(b.corner_brace_repair.subject_key, base_geometry_key="not this subject")))
            with (patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply,
                  patch.object(DXFReviewWorkflow, "commit_corner_brace_repair") as commit,
                  patch.object(DXFReviewWorkflow, "_adopt_source_exclusion_plan") as adopt):
                result, report, dispositions = self.run_replay(current, (bad_a, bad_b), saved=saved, operation=operation)
                self.assertEqual([0, 0, 0], [apply.call_count, adopt.call_count, commit.call_count])
            self.assertEqual((bad_a, bad_b), result.pending_manual_overrides)
            self.assertEqual(1, len(report.needs_review))  # Existing display-text dedup is unchanged.
            self.assertEqual({"physical_target_not_unique_or_unproved", "repair_subject_not_unique"}, {d.reason for d in dispositions})

    def test_same_root_different_corner_subject_keys_do_not_share_pending_membership(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, a, _, _ = self.replay_fixture(operation)
            b = replace(a, corner_brace_repair=replace(a.corner_brace_repair, body_signature="missing body",
                subject_key=replace(a.corner_brace_repair.subject_key, base_geometry_key="another input")))
            result, report, dispositions = self.run_replay(current, (b, a), saved=saved, operation=operation)
            self.assertEqual((b,), result.pending_manual_overrides)
            self.assertEqual(("requires_review", "replayed"), tuple(d.status for d in dispositions))
            self.assertIs(a.corner_brace_repair, result.corner_braces[0].repair_provenance)

    def test_label_rename_does_not_change_pending_or_successful_physical_target(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, a, b, _, _ = self.batch(operation)
            bad = replace(b, corner_brace_repair=replace(b.corner_brace_repair, body_signature="missing body"))
            first, _, first_status = self.run_replay(current, (a, bad), saved=saved, operation=operation)
            renamed = replace(a, display_id="completely renamed UI label")
            second, _, second_status = self.run_replay(current, (renamed, bad), saved=saved, operation=operation)
            self.assertEqual(first.pending_manual_overrides, second.pending_manual_overrides)
            self.assertEqual(first.corner_braces, second.corner_braces)
            self.assertEqual(tuple(d.status for d in first_status), tuple(d.status for d in second_status))

    def test_ambiguous_subject_does_not_block_independent_unique_subject(self):
        from dxf_import.corner_brace_repair import apply_corner_brace_repair
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, _, a, b, first, second = self.batch(operation)
            current = self.merge(self.complete_two_targets(first[1]), second[1])
            with patch("dxf_import.corner_brace_repair.apply_corner_brace_repair", wraps=apply_corner_brace_repair) as apply:
                result, report, dispositions = self.run_replay(current, (a, b), saved=saved, operation=operation)
                self.assertEqual(1, apply.call_count)
                self.assertEqual(b.source_handles, apply.call_args.args[1].source_handles)
            self.assertEqual((a,), result.pending_manual_overrides)
            self.assertEqual(("requires_review", "replayed"), tuple(d.status for d in dispositions))
            self.assertFalse(result.can_import)
            self.assertEqual(1, len(result.corner_braces))
            self.assertIs(b.corner_brace_repair, result.corner_braces[0].repair_provenance)

    def test_cross_operation_and_expired_tokens_reject_each_input_without_label_fallback(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as original:
            saved, current, a, b, _, _ = self.batch(original)
            views = original.snapshot()
            with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as other:
                with patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply:
                    result, _, dispositions = self.run_replay(current, (a, b), saved=saved, operation=other, views=views)
                    self.assertEqual(0, apply.call_count)
                self.assertEqual((a, b), result.pending_manual_overrides)
                self.assertTrue(all(d.status == "requires_review" for d in dispositions))
        with patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply:
            result, _, _ = self.run_replay(current, (a, b), saved=saved, operation=original, views=views)
            self.assertEqual(0, apply.call_count)
            self.assertEqual((a, b), result.pending_manual_overrides)

    def test_dispositions_are_immutable_call_local_and_absent_from_outputs(self):
        from dxf_import.corner_brace_body_disposition import _CornerBraceBodyDisposition
        from dxf_import.source_exclusion import _CornerBraceReplayDisposition

        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as operation:
            saved, current, a, _, _ = self.replay_fixture(operation)
            result, report, dispositions = self.run_replay(current, (a,), saved=saved, operation=operation)
            with self.assertRaises(FrozenInstanceError):
                dispositions[0].status = "different"
            # G4 retains a different, inert Body decision ledger. Replay input
            # membership remains call-local, irrespective of field names.
            self.assertEqual({"_corner_brace_body_dispositions"},
                             {f.name for f in fields(result) if "disposition" in f.name})
            descriptor = next(f for f in fields(result) if f.name == "_corner_brace_body_dispositions")
            self.assertEqual((), descriptor.default)
            self.assertFalse(descriptor.compare)
            self.assertFalse(descriptor.repr)
            self.assertTrue(all(isinstance(row, _CornerBraceBodyDisposition)
                                for row in result._corner_brace_body_dispositions))
            self.assertFalse(any("disposition" in f.name for f in fields(report)))
            self.assertFalse(any(value is dispositions for value in result.__dict__.values()))
            pending = [result, report]
            visited = set()
            while pending:
                value = pending.pop()
                if id(value) in visited:
                    continue
                visited.add(id(value))
                self.assertNotIsInstance(value, _CornerBraceReplayDisposition)
                self.assertIsNot(value, dispositions)
                if is_dataclass(value) and not isinstance(value, type):
                    pending.extend(getattr(value, f.name) for f in fields(value))
                elif isinstance(value, dict):
                    pending.extend(value.keys())
                    pending.extend(value.values())
                elif isinstance(value, (tuple, list, set, frozenset)):
                    pending.extend(value)
            workflow, _, _ = importer_fixture()
            workflow.result = workflow.world_result = result
            for output in (result.to_debug_dict(), workflow.serialize_review_state()):
                text = json.dumps(output, sort_keys=True)
                for private_name in ("_CornerBraceReplayDisposition", "_CornerBraceBodyDisposition",
                                     "_corner_brace_body_dispositions", "source_audit", "selected_source_ids"):
                    self.assertNotIn(private_name, text)

    def test_active_exclude_restore_uses_new_trace_and_preserves_original_payload(self):
        from dataclasses import asdict
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as original:
            saved, _, override, _, _ = self.replay_fixture(original)
            old_views = original.snapshot()
            old_token = original.token
        before = asdict(override)
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as excluded_operation:
            _, fresh, fresh_override, group, context = self.replay_fixture(excluded_operation, collect=False)
            self.assertEqual(override, fresh_override)
            excluded_operation.collect(group, (replace(context, activity="excluded"),))
            source = ExcludedSource("corner_brace", override.source_handles, manual_override=override)
            excluded = replace(fresh, corner_braces=(), corner_brace_body_evidence=(),
                corner_brace_relationship_assessments=(), excluded_sources=(source,))
            with patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply:
                excluded, report, status = self.run_replay(excluded, (override,), saved=saved, operation=excluded_operation)
                self.assertEqual(0, apply.call_count)
            self.assertTrue(report.disabled)
            self.assertEqual("excluded", status[0].status)
            self.assertEqual((), excluded.corner_braces)
            self.assertEqual((), excluded.pending_manual_overrides)
            self.assertIs(override, excluded.excluded_sources[0].manual_override)
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as restore_operation:
            _, fresh, _, _, _ = self.replay_fixture(restore_operation)
            self.assertIsNot(old_token, restore_operation.token)
            restored, report, _ = self.run_replay(fresh, (override,), saved=saved, operation=restore_operation)
            self.assertEqual((), report.needs_review)
            self.assertIs(override.corner_brace_repair, restored.corner_braces[0].repair_provenance)
            self.assertEqual(before, asdict(override))
            # Old-operation evidence is rejected, never reused on restore.
            unproved, report, _ = self.run_replay(fresh, (override,), saved=saved, operation=restore_operation, views=old_views)
            self.assertTrue(report.needs_review)
            self.assertEqual((override,), unproved.pending_manual_overrides)

    def test_pending_exclude_restore_never_becomes_active_even_with_full_mapping(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as first:
            saved, current, override, _, _ = self.replay_fixture(first)
            pending_saved = replace(saved, pending_manual_overrides=(override,))
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as exclusion:
            _, fresh, _, group, context = self.replay_fixture(exclusion, collect=False)
            exclusion.collect(group, (replace(context, activity="excluded"),))
            source = ExcludedSource("corner_brace", override.source_handles, manual_override=override)
            excluded = replace(fresh, excluded_sources=(source,), corner_braces=(),
                corner_brace_body_evidence=(), corner_brace_relationship_assessments=())
            excluded, _, _ = self.run_replay(excluded, (override,), saved=pending_saved, operation=exclusion)
            self.assertEqual((override,), excluded.pending_manual_overrides)
            self.assertIs(override, excluded.excluded_sources[0].manual_override)
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as restoration:
            _, fresh, _, _, _ = self.replay_fixture(restoration)
            # Stronger than the real excluded result: even supplying its old
            # complete body must not wash the pending intent into active state.
            complete_excluded = replace(saved, excluded_sources=excluded.excluded_sources,
                                         pending_manual_overrides=(override,))
            with (patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply,
                  patch.object(DXFReviewWorkflow, "commit_corner_brace_repair") as commit,
                  patch.object(DXFReviewWorkflow, "_adopt_source_exclusion_plan") as adopt):
                result, report, status = self.run_replay(fresh, (override,), saved=complete_excluded, operation=restoration)
                self.assertEqual([0, 0, 0], [apply.call_count, adopt.call_count, commit.call_count])
            self.assertEqual((override,), result.pending_manual_overrides)
            self.assertEqual("pending_restore_requires_review", status[0].reason)
            self.assertTrue(report.needs_review)
            self.assertEqual((), result.corner_braces)

    def test_restore_missing_saved_body_or_current_mapping_preserves_record_requires_review(self):
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as original:
            saved, _, override, _, _ = self.replay_fixture(original)
        source = ExcludedSource("corner_brace", override.source_handles, manual_override=override)
        excluded = replace(saved, corner_braces=(), corner_brace_body_evidence=(),
            corner_brace_relationship_assessments=(), excluded_sources=(source,))
        with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as restoration:
            _, fresh, _, _, _ = self.replay_fixture(restoration)
            for prior, views in ((excluded, restoration.snapshot()), (saved, ())):
                with (self.subTest(saved_body=bool(prior.corner_brace_body_evidence), current_trace=bool(views)),
                      patch("dxf_import.corner_brace_repair.apply_corner_brace_repair") as apply,
                      patch.object(DXFReviewWorkflow, "commit_corner_brace_repair") as commit,
                      patch.object(DXFReviewWorkflow, "_adopt_source_exclusion_plan") as adopt):
                    result, report, _ = self.run_replay(fresh, (override,), saved=prior, operation=restoration, views=views)
                    self.assertEqual([0, 0, 0], [apply.call_count, adopt.call_count, commit.call_count])
                    self.assertTrue(report.needs_review)
                    self.assertEqual((override,), result.pending_manual_overrides)
                    self.assertIs(override, result.pending_manual_overrides[0])
                    self.assertFalse(result.can_import)


if __name__ == "__main__":
    unittest.main()
