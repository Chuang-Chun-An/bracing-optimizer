"""Real source operations and late Workflow gates for Body selection."""
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import asdict, replace
import json
import math
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_body_disposition import (
    corner_brace_blocking_admissions,
    project_corner_brace_body_dispositions,
)
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.importer import (
    DXFImportError,
    DXFImporter,
    _collect_corner_brace_admission_evidence,
    _collect_corner_brace_body_dispositions,
)
from dxf_import.models import DXFImportResult, GeometryTolerances, SourceManualOverride
from dxf_import.recognition import _refine_corner_brace_axis_intersections
import dxf_import.recognition as recognition
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.test_corner_brace_visible_support_geometry import scoped_group
from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate


TOLERANCES = GeometryTolerances()
ROLES = {"W": "waler", "S": "strut", "S-BEAM": "corner_brace"}


def _body_lines(*, second_short=24.0, plate=True, one_sided=False):
    """One main body, competing endpoint support and a genuine finite plate."""
    lines = (
        ((0.0, 0.0), (1600.0, 0.0)),
        ((0.0, 300.0), (300.0 if one_sided else 1600.0, 300.0)),
        ((0.0, 0.0), (0.0, 300.0)),
        ((1600.0, 0.0), (1600.0, 300.0)),
        ((-12.0, -25.0), (0.0, -25.0)),
        ((0.0, -25.0), (0.0, 0.0)),
        ((1600.0, 25.0), (1600.0 + second_short, 25.0)),
        ((1600.0, 0.0), (1600.0, 25.0)),
    )
    if plate:
        lines += (
            ((-350.0, -25.0), (0.0, -25.0)),
            ((0.0, -25.0), (0.0, 325.0)),
            ((0.0, 325.0), (-350.0, 325.0)),
            ((-350.0, 325.0), (-350.0, -25.0)),
        )
    return lines


@contextmanager
def _activated(lines=None, *, context_changes=None, members=True,
               waler_lines=None, strut_lines=None):
    group, contexts = scoped_group(lines or _body_lines())
    if context_changes:
        contexts = (replace(contexts[0], **context_changes),)
    group.scope_evidence = _assess_corner_brace_scope(
        group.key, tuple(sorted(group.handles)),
        tuple(primitive.scope_evidence for primitive in group.primitives), contexts,
    )
    with _CornerBraceReplayOperation(source_fingerprint="F" * 64) as owner:
        with _CornerBraceRecognitionOperation(owner, contexts) as operation:
            candidates, initial_messages = operation.candidates(group, TOLERANCES)
            waler_lines = waler_lines or (((-200.0, -1000.0), (-200.0, 1300.0)),)
            strut_lines = strut_lines or (((1800.0, -1000.0), (1800.0, 1300.0)),)
            roles = {
                "corner_brace": candidates,
                "waler": [_member_candidate(*line, handle=f"W{index}")
                          for index, line in enumerate(waler_lines)] if members else [],
                "strut": [_member_candidate(*line, handle=f"S{index}")
                          for index, line in enumerate(strut_lines)] if members else [],
            }
            messages = list(initial_messages)
            messages.extend(operation.activate_deferred_roots(roles, TOLERANCES))
            yield operation, roles, messages, group


def _runtime_result(roles, messages):
    candidates = (*roles.get("corner_brace", ()), *roles.get("corner_brace_evidence", ()))
    bodies = tuple(dict.fromkeys(
        candidate.corner_brace_body_evidence for candidate in candidates
        if candidate.corner_brace_body_evidence is not None
    ))
    return DXFImportResult(
        "unused.dxf", (), {}, (), (), (), (), (), tuple(messages), {},
        corner_brace_body_evidence=bodies,
        _corner_brace_admission_evidence=_collect_corner_brace_admission_evidence(candidates),
        _corner_brace_body_dispositions=_collect_corner_brace_body_dispositions(candidates),
    )


def _workflow(*, parallel=False, include_strut=True, extra_unknown=False):
    document = ezdxf.new("R2010")
    for layer in ROLES:
        document.layers.add(layer, color=3, lineweight=50)
    cosine = math.sqrt(0.5)

    def point(value):
        if parallel:
            return value
        return (200.0 + cosine * (value[0] + value[1]),
                200.0 + cosine * (-value[0] + value[1]))

    block = document.blocks.new("BODY_WITH_ENDPOINT_DETAILS")
    for first, second in _body_lines():
        block.add_line(point(first), point(second), dxfattribs={"layer": "0"})
    roots = [document.modelspace().add_blockref(
        block.name, (0.0, 0.0), dxfattribs={"layer": "S-BEAM"},
    )]
    if extra_unknown:
        other = document.blocks.new("INDEPENDENT_WITHOUT_CURRENT_RELATIONSHIP")
        for first, second in (
            ((0.0, 0.0), (1600.0, 0.0)), ((0.0, 300.0), (1600.0, 300.0)),
            ((0.0, 0.0), (0.0, 300.0)), ((1600.0, 0.0), (1600.0, 300.0)),
        ):
            other.add_line(first, second, dxfattribs={"layer": "0"})
        roots.append(document.modelspace().add_blockref(
            other.name, (6000.0, 6000.0), dxfattribs={"layer": "S-BEAM"},
        ))
    if parallel:
        waler = ((-250.0, -1000.0), (-150.0, -1000.0),
                 (-150.0, 1300.0), (-250.0, 1300.0))
        strut = ((1750.0, -1000.0), (1850.0, -1000.0),
                 (1850.0, 1300.0), (1750.0, 1300.0))
    else:
        waler = ((-50.0, -2000.0), (50.0, -2000.0),
                 (50.0, 1200.0), (-50.0, 1200.0))
        strut = ((0.0, -1250.0), (3000.0, -1250.0),
                 (3000.0, -1150.0), (0.0, -1150.0))
    document.modelspace().add_lwpolyline(waler, close=True, dxfattribs={"layer": "W"})
    if include_strut:
        document.modelspace().add_lwpolyline(strut, close=True, dxfattribs={"layer": "S"})
    importer = DXFImporter("unused.dxf")
    importer._document = document
    importer._source_fingerprint = "F" * 64
    return DXFReviewWorkflow(importer, importer.file_path), tuple(roots)


class LateBodySelectionActivationTests(unittest.TestCase):
    def test_finite_success_is_provisional_until_actual_workflow_connection(self):
        session, _roots = _workflow()
        finite_snapshots = []
        original = _CornerBraceRecognitionOperation.finalize_body_dispositions

        def observe(operation, roles):
            messages = original(operation, roles)
            rows = tuple(candidate.corner_brace_body_disposition
                for route in operation.admission_routes
                for candidate in (*roles.get("corner_brace", ()), *route.stopped_candidates)
                if candidate.corner_brace_body_disposition is not None)
            finite_snapshots.append((rows, tuple(messages)))
            return messages

        with patch.object(_CornerBraceRecognitionOperation, "finalize_body_dispositions", observe):
            session.recognize(ROLES)
        result = session.world_result
        self.assertEqual(1, len(result.corner_braces))
        self.assertEqual(1, len(result.corner_brace_connections))
        self.assertTrue(finite_snapshots)
        for rows, messages in finite_snapshots:
            self.assertTrue(rows)
            self.assertTrue(all(row.blocking for row in rows))
            self.assertTrue(all(not row.status.startswith("successful") for row in rows))
            self.assertEqual((), messages)
        rows = result._corner_brace_body_dispositions
        self.assertGreater(len(rows), 2)
        self.assertEqual(1, sum(row.status == "successful_unit_winner" for row in rows))
        self.assertTrue(all(not row.blocking for row in rows))
        stopped = tuple(row for row in rows if not row.admission.admitted)
        self.assertTrue(stopped)
        self.assertTrue(all(row.status == "successful_unit_loser" for row in stopped))
        self.assertTrue(all(row.original_diagnostic is not None for row in stopped))
        self.assertEqual((), corner_brace_blocking_admissions(result))
        self.assertFalse(any(message.code == "CORNER_BRACE_ADMISSION_STOPPED"
                             for message in result.messages))
        self.assertEqual(len(result.corner_brace_body_evidence), len(rows))

    def test_actual_late_connection_failure_keeps_original_stops_blocking(self):
        session, _roots = _workflow(parallel=True)
        session.recognize(ROLES)
        result = session.world_result
        self.assertEqual(1, len(result.corner_braces))
        self.assertEqual(0, len(result.corner_brace_connections))
        self.assertTrue(any(message.code == "CORNER_BRACE_CONNECTION_INVALID"
                            for message in result.messages))
        rows = result._corner_brace_body_dispositions
        self.assertTrue(rows)
        self.assertTrue(all(row.blocking and row.status == "unresolved" for row in rows))
        stops = tuple(row.original_diagnostic for row in rows if not row.admission.admitted)
        self.assertTrue(stops)
        for message in stops:
            self.assertIn(message, result.messages)
        self.assertEqual(tuple(row.admission for row in rows if not row.admission.admitted),
                         corner_brace_blocking_admissions(result))

    def test_current_relationship_failure_does_not_try_the_ranked_runner_up(self):
        with _activated() as (operation, roles, messages, _group):
            route, = operation.canonical
            self.assertTrue(route.body_ranking.ready)
            self.assertEqual(2, sum(admission.admitted for admission in route.admissions))
            selected, = roles["corner_brace"]
            selected_signature = selected.corner_brace_body_evidence.signature
            self.assertEqual(route.body_ranking.proposed_signatures, (selected_signature,))
            roles["strut"] = [_member_candidate(
                (1800.0, -1000.0), (1800.0, 1300.0), handle="REPLACED_STRUT",
            )]
            with operation.measurement_views((selected,), TOLERANCES):
                messages.extend(_refine_corner_brace_axis_intersections(roles, TOLERANCES))
            messages.extend(operation.finalize_body_dispositions(roles))
            self.assertEqual([], roles["corner_brace"])
            self.assertTrue(any(message.code == "CORNER_BRACE_RELATIONSHIP_UNRESOLVED"
                                for message in messages))
            self.assertEqual((selected_signature,), route.body_ranking.proposed_signatures)
            messages = operation.project_candidates(roles, messages)
            result = operation.finalize_result_body_dispositions(_runtime_result(roles, messages))
            self.assertTrue(corner_brace_blocking_admissions(result))
            self.assertTrue(all(row.blocking for row in result._corner_brace_body_dispositions))
            self.assertTrue(any(message.code == "CORNER_BRACE_ADMISSION_STOPPED"
                                for message in result.messages))

    def test_other_root_failure_is_not_hidden_by_a_successful_root(self):
        session, roots = _workflow(extra_unknown=True)
        session.recognize(ROLES)
        result = session.world_result
        first, second = ("corner_brace:" + root.dxf.handle for root in roots)
        successful = tuple(row for row in result._corner_brace_body_dispositions
                           if row.root_key == first)
        unknown = tuple(row for row in result._corner_brace_body_dispositions
                        if row.root_key == second)
        self.assertTrue(successful)
        self.assertTrue(unknown)
        self.assertTrue(all(not row.blocking for row in successful))
        self.assertTrue(all(row.blocking for row in unknown))
        success_stops = tuple(row for row in successful if not row.admission.admitted)
        unknown_stops = tuple(row for row in unknown if not row.admission.admitted)
        self.assertTrue(success_stops)
        self.assertTrue(unknown_stops)
        self.assertEqual({"CORNER_BRACE_ADMISSION_STOPPED"},
                         {row.original_diagnostic.code for row in (*success_stops, *unknown_stops)})
        blocking = corner_brace_blocking_admissions(result)
        self.assertTrue(all(row.admission not in blocking for row in success_stops))
        self.assertTrue(all(row.admission in blocking for row in unknown_stops))
        self.assertTrue(any(message.code == "CORNER_BRACE_BODY_UNRESOLVED"
                            and tuple(message.source_handles) == (roots[1].dxf.handle,)
                            for message in result.messages))

    def test_no_admitted_body_preserves_original_route_and_completion_blocker(self):
        session, _roots = _workflow(include_strut=False)
        session.recognize(ROLES)
        result = session.world_result
        self.assertEqual((), result.corner_braces)
        self.assertTrue(result._corner_brace_admission_evidence)
        self.assertTrue(all(not item.admitted for item in result._corner_brace_admission_evidence))
        self.assertTrue(all(row.blocking for row in result._corner_brace_body_dispositions))
        self.assertEqual(result._corner_brace_admission_evidence,
                         corner_brace_blocking_admissions(result))
        self.assertTrue(any(message.code == "CORNER_BRACE_BODY_UNRESOLVED"
                            for message in result.messages))

    def test_actual_double_tie_keeps_ambiguity_and_never_finalizes_a_winner(self):
        with _activated(_body_lines(second_short=12.0, plate=False)) as (
            operation, roles, messages, _group,
        ):
            route, = operation.canonical
            self.assertTrue(route.unit_plan.proved)
            self.assertTrue(route.body_ranking.usable)
            self.assertFalse(route.body_ranking.ready)
            self.assertEqual((), route.body_ranking.proposed_signatures)
            with operation.measurement_views(tuple(roles["corner_brace"]), TOLERANCES):
                messages.extend(_refine_corner_brace_axis_intersections(roles, TOLERANCES))
            operation.finalize_body_dispositions(roles)
            self.assertEqual([], roles["corner_brace"])
            messages = operation.project_candidates(roles, messages)
            result = operation.finalize_result_body_dispositions(_runtime_result(roles, messages))
            self.assertTrue(all(row.blocking for row in result._corner_brace_body_dispositions))
            self.assertTrue(any(message.code == "CORNER_BRACE_BODY_UNRESOLVED"
                                for message in result.messages))

    def test_protected_excluded_and_unknown_elevation_preserve_adoption_facts_in_core(self):
        for changes, authority_message, independent_source_models in (
            ({"authority": "protected", "target_owners": ("manual target",)}, True, False),
            ({"activity": "excluded"}, False, True),
            ({"elevation_status": "unknown"}, False, True),
            ({"authority": "unknown"}, True, False),
        ):
            with self.subTest(changes=changes), \
                 patch.object(recognition, '_corner_brace_candidates_from_group',
                              side_effect=AssertionError('retired recognizer forbidden')) as retired, \
                 _activated(context_changes=changes) as (
                operation, _roles, _messages, group,
            ):
                route = operation._roots[group.key]
                self.assertEqual("canonical", route.route)
                self.assertEqual(1, route.canonical_calls)
                self.assertTrue(route.unit_plan.proved)
                self.assertTrue(route.body_ranking.ready)
                self.assertEqual((), route.reasons)
                self.assertEqual(changes.get("authority", route.context.authority),
                                 route.context.authority)
                self.assertEqual(changes.get("activity", route.context.activity),
                                 route.context.activity)
                self.assertEqual(changes.get("elevation_status", route.context.elevation_status),
                                 route.context.elevation_status)
                self.assertEqual(authority_message, any(
                    message.code == "CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED"
                    for message in _messages
                ))
                self.assertEqual(independent_source_models,
                    operation.independent_source_models(
                        _roles["corner_brace"], next(iter(group.handles))))
                retired.assert_not_called()

    def test_real_shared_plate_ownership_remains_blocking_after_finite_gates(self):
        from tests.test_corner_brace_active_body_view import _shared_plate_fixture

        _geometry, bundle, _admissions = _shared_plate_fixture()
        lines = tuple(fragment.line for fragment in bundle.raw)
        walers = (((-3000.0, -2000.0), (-1500.0, -2000.0)),
                  ((1500.0, -2000.0), (3000.0, -2000.0)))
        struts = (((-1000.0, 0.0), (1000.0, 0.0)),)
        with _activated(lines, waler_lines=walers, strut_lines=struts) as (
            operation, roles, messages, _group,
        ):
            route, = operation.canonical
            self.assertEqual(2, sum(item.admitted for item in route.admissions))
            self.assertTrue(route.ownership_blocked)
            self.assertTrue(any("same_plate_multiple_hosts" in component.reasons
                                for component in route.computation.assessment.components))
            with operation.measurement_views(tuple(roles["corner_brace"]), TOLERANCES):
                messages.extend(_refine_corner_brace_axis_intersections(roles, TOLERANCES))
            operation.finalize_body_dispositions(roles)
            messages = operation.project_candidates(roles, messages)
            result = operation.finalize_result_body_dispositions(_runtime_result(roles, messages))
            self.assertEqual([], roles["corner_brace"])
            self.assertTrue(all(row.blocking for row in result._corner_brace_body_dispositions))
            self.assertTrue(any(message.code == "CORNER_BRACE_BODY_UNRESOLVED"
                                for message in result.messages))


class BodySelectionWorkflowCompatibilityTests(unittest.TestCase):
    def assert_protected_resume(self, before, state, resumed, expected_completion):
        after = resumed.world_result
        self.assertEqual(state, resumed.initial_state)
        self.assertEqual(before.source_geometry, after.source_geometry)
        self.assertEqual(before.source_fingerprint, after.source_fingerprint)
        for name in (
            "corner_brace_body_evidence",
            "corner_braces",
            "corner_brace_connections",
            "_corner_brace_admission_evidence",
            "_corner_brace_body_dispositions",
            "messages",
        ):
            self.assertEqual(getattr(before, name), getattr(after, name), name)
        self.assertTrue(after.corner_braces)
        self.assertTrue(after._corner_brace_body_dispositions)
        items = tuple(item for item in resumed.review_items if item.role == "corner_brace")
        self.assertTrue(items)
        self.assertTrue(all(item.status == "recognized" for item in items))
        self.assertEqual(expected_completion, resumed.completion_status())
        current = resumed.serialize_review_state()
        for name in ("manual_overrides", "review_confirmations", "center_elevations",
                     "elevation_independent_subjects", "excluded_sources"):
            self.assertEqual(state.get(name), current.get(name), name)
        # Runtime dispositions are rebuilt, while the saved payload remains
        # byte-for-byte free of those private records and retains its formal.
        self.assertEqual(1, len(resumed.initial_state["converted"]["corner_braces"]))
        self.assertEqual(
            json.loads(json.dumps(state["converted"]["corner_braces"])),
            json.loads(json.dumps(current["converted"]["corner_braces"])),
        )
        saved_body = before.corner_braces[0].body_geometry_evidence
        self.assertTrue(any(
            body.midline == saved_body.midline
            and body.rail_separation_mm == saved_body.rail_separation_mm
            and tuple(track.supporting_line for track in body.rail_tracks)
                == tuple(track.supporting_line for track in saved_body.rail_tracks)
            for body in after.corner_brace_body_evidence
        ))

    def test_current_context_policy_guard_can_reuse_the_same_result(self):
        session, _roots = _workflow()
        session.layer_roles = dict(ROLES)
        # Keep the caller context fixed: adoption may reconcile elevations,
        # which correctly invalidates the earlier context's private digest.
        result, _report = session.recognize_staged((), layer_roles=ROLES)
        self.assertIs(result, session._valid_initial_world_result(result))
        self.assertEqual(session._corner_brace_cache_guard(result),
                         result._corner_brace_review_guard)
        self.assertTrue(result._corner_brace_body_dispositions)

    def test_old_policy_guard_is_rejected_and_protected_rebuild_preserves_saved_truth(self):
        import dxf_import.corner_brace_activation as activation

        session, _roots = _workflow()
        session.recognize(ROLES)
        result = session.world_result
        policy = activation._CORNER_BRACE_RECOGNITION_POLICY
        self.assertIn("source-unit-visible-completeness-v1", policy)
        with patch.object(activation, "_CORNER_BRACE_RECOGNITION_POLICY", policy[:-1]):
            old_guard = session._corner_brace_cache_guard(result)
        self.assertNotEqual(old_guard, result._corner_brace_review_guard)
        self.assertIsNone(session._valid_initial_world_result(
            replace(result, _corner_brace_review_guard=old_guard),
        ))
        before = deepcopy(result)
        state = session.serialize_review_state()
        resumed = DXFReviewWorkflow(
            session.importer, session.file_path, initial_state=state,
            initial_world_result=replace(result, _corner_brace_review_guard=old_guard),
            resume_review=True,
        )
        self.assertIsNone(resumed.world_result)
        with patch.object(recognition, '_corner_brace_candidates_from_group',
                          side_effect=AssertionError('retired recognizer forbidden')) as retired:
            resumed.recognize(ROLES)
        retired.assert_not_called()
        self.assert_protected_resume(before, state, resumed, session.completion_status())
        self.assertEqual(resumed._corner_brace_cache_guard(resumed.world_result),
                         resumed.world_result._corner_brace_review_guard)

    def test_paused_result_is_reused_by_resume_of_the_same_saved_state(self):
        session, _roots = _workflow()
        session.recognize(ROLES)
        state = json.loads(json.dumps(session.serialize_review_state()))
        cached = session.world_result
        resumed = DXFReviewWorkflow(
            session.importer, session.file_path, initial_state=deepcopy(state),
            initial_world_result=cached, resume_review=True,
        )
        self.assertIs(resumed.world_result, cached)
        # The reused result equals a fresh recognition of the same saved state.
        fresh = DXFReviewWorkflow(
            session.importer, session.file_path, initial_state=deepcopy(state), resume_review=True,
        )
        fresh.recognize(ROLES)
        for name in ("walers", "struts", "corner_braces", "corner_brace_connections",
                     "corner_brace_body_evidence", "messages", "source_elevation_bindings"):
            self.assertEqual(getattr(cached, name), getattr(fresh.world_result, name), name)

    def test_paused_result_is_dropped_when_saved_context_changes(self):
        session, _roots = _workflow()
        session.recognize(ROLES)
        state = json.loads(json.dumps(session.serialize_review_state()))
        cached = session.world_result
        mutations = {
            "elevation": lambda st: st["center_elevations"]["group_values_mm"].__setitem__("brace", 100),
            "independent": lambda st: st["elevation_independent_subjects"]["subjects"].append("strut:99"),
            "manual": lambda st: st["manual_overrides"].append({
                "role": "strut", "source_handles": ["44"],
                "has_material_spec": True, "material_spec": "H300",
            }),
        }
        for label, mutate in mutations.items():
            with self.subTest(label=label):
                changed = deepcopy(state)
                mutate(changed)
                resumed = DXFReviewWorkflow(
                    session.importer, session.file_path, initial_state=changed,
                    initial_world_result=cached, resume_review=True,
                )
                self.assertIsNone(resumed.world_result)

    def test_paused_result_is_dropped_when_only_design_assignments_change(self):
        base, _roots = _workflow()
        options = dict(support_design_enabled=True, support_design_version=1)
        first = DXFReviewWorkflow(base.importer, base.file_path, **options)
        first.recognize(ROLES)
        zoned = json.loads(json.dumps(first.serialize_review_state()))
        zoned["support_design_settings"]["zones"] = [{"id": "Z1", "name": "Z1", "form_id": None}]
        session = DXFReviewWorkflow(base.importer, base.file_path, initial_state=zoned,
                                    resume_review=True, **options)
        session.recognize(ROLES)
        state = json.loads(json.dumps(session.serialize_review_state()))
        cached = session.world_result

        def resume(saved):
            return DXFReviewWorkflow(base.importer, base.file_path, initial_state=saved,
                                     initial_world_result=cached, resume_review=True, **options)

        self.assertIs(resume(deepcopy(state)).world_result, cached)
        changed = deepcopy(state)
        changed["support_design_settings"]["assignments"] = {"strut:44": "Z1"}
        self.assertIsNone(resume(changed).world_result)

    def test_serialization_keeps_the_live_result_object(self):
        session, _roots = _workflow()
        session.recognize(ROLES)
        live = session.world_result
        session.serialize_review_state()
        self.assertIs(session.world_result, live)

    def test_serialization_does_not_invalidate_an_open_settings_baseline(self):
        from dxf_import.pair_settings_transaction import settings_baseline
        session, _roots = _workflow()
        session.recognize(ROLES)
        self.assertTrue(session.world_result._corner_brace_review_guard)
        before = settings_baseline(session)
        guard = session.world_result._corner_brace_review_guard
        session.serialize_review_state()
        # Saving between opening and committing a settings dialog must not
        # read as a changed review state, even when the cache token refreshes.
        self.assertNotEqual(session.world_result._corner_brace_review_guard, guard)
        self.assertEqual(settings_baseline(session), before)

    def test_disk_style_resume_rebuilds_runtime_facts_without_serializing_disposition(self):
        session, _roots = _workflow()
        session.recognize(ROLES)
        before = session.world_result
        state = json.loads(json.dumps(session.serialize_review_state()))
        serialized = json.dumps(state)
        self.assertNotIn("_corner_brace_body_dispositions", serialized)
        self.assertNotIn("successful_unit_loser", serialized)
        self.assertNotIn("_corner_brace_review_guard", serialized)
        debug = project_corner_brace_body_dispositions(before)
        self.assertEqual(len(before._corner_brace_body_dispositions), len(debug))
        self.assertTrue(any(row["original_diagnostic"] is not None for row in debug))
        resumed = DXFReviewWorkflow(
            session.importer, session.file_path, initial_state=state, resume_review=True,
        )
        self.assertIsNone(resumed.world_result)
        with patch.object(recognition, '_corner_brace_candidates_from_group',
                          side_effect=AssertionError('retired recognizer forbidden')) as retired:
            resumed.recognize(ROLES)
        retired.assert_not_called()
        self.assert_protected_resume(before, state, resumed, session.completion_status())
        self.assertEqual(before._corner_brace_body_dispositions,
                         resumed.world_result._corner_brace_body_dispositions)
        self.assertEqual(project_corner_brace_body_dispositions(before),
                         project_corner_brace_body_dispositions(resumed.world_result))

    def test_changed_fingerprint_requires_recovery_without_guessing_saved_manual_target(self):
        from dxf_import.review_recovery import CriticalMemberMatch, rebind_manual_overrides

        session, _roots = _workflow()
        session.recognize(ROLES)
        state = json.loads(json.dumps(session.serialize_review_state()))
        saved = deepcopy(state)
        session.importer._source_fingerprint = "E" * 64
        with self.assertRaises(DXFImportError):
            DXFReviewWorkflow(session.importer, session.file_path,
                              initial_state=state, resume_review=True)
        self.assertEqual(saved, state)
        waler = session.world_result.walers[0]
        manual = SourceManualOverride(
            role="waler", source_handles=waler.source_handles, display_id=waler.id,
            geometry_selection_source="cad_manual", world_start=waler.world_start or waler.start,
            world_end=waler.world_end or waler.end, waler_engineering_line_formalized=True,
        )
        original = asdict(manual)
        exact = CriticalMemberMatch(
            "waler", waler.id, waler.id, 0, 0, "source_identity", 0.0,
            waler.source_handles, waler.source_handles,
        )
        recovered = rebind_manual_overrides((manual,), (exact,))
        self.assertEqual((), recovered.rebound)
        self.assertTrue(recovered.requires_review_labels)
        self.assertEqual((), recovered.disabled_labels)
        self.assertEqual(original, asdict(manual))

    def test_late_workflow_failure_cannot_adopt_a_successful_disposition(self):
        # Y05 C2: the one Body disposition decision is made before the first
        # pair assessment.  A later pair-lifecycle failure must still discard
        # that private decision: nothing is published or adopted.
        session, _roots = _workflow()
        finalize = _CornerBraceRecognitionOperation.finalize_result_body_dispositions
        decided = []
        def observed(operation, result):
            finalized = finalize(operation, result)
            decided.append(tuple(d.status for d in finalized._corner_brace_body_dispositions))
            return finalized
        with patch("dxf_import.waler_pair_lifecycle.project_waler_lifecycle",
                   side_effect=RuntimeError("late lifecycle failure")), patch.object(
            _CornerBraceRecognitionOperation, "finalize_result_body_dispositions", observed):
            with self.assertRaisesRegex(RuntimeError, "late lifecycle failure"):
                session.recognize(ROLES)
        self.assertEqual(1, len(decided))
        self.assertIn("successful_unit_winner", decided[0])
        self.assertIsNone(session.world_result)
        self.assertEqual(0, session.revision)
        # The discarded decision is never reused; a retry decides afresh.
        session.recognize(ROLES)
        self.assertEqual(1, session.revision)
        self.assertIn("successful_unit_winner", tuple(
            d.status for d in session.world_result._corner_brace_body_dispositions))


if __name__ == "__main__":
    unittest.main()
