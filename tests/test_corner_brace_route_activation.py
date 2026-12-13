"""Real activation boundary: current Workflow authority, never a public flag."""
from contextlib import ExitStack
from copy import deepcopy
from dataclasses import asdict, replace
import json
import unittest
from unittest.mock import patch

from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_visible_support_geometry import scoped_group
from tests.test_corner_brace_replay_trace import importer_fixture, RAILS
import dxf_import.corner_brace_recognition as core
import dxf_import.recognition as recognition
from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate


T = GeometryTolerances()


def group_context(lines=RAILS, **changes):
    group, contexts = scoped_group(lines, nested=True)
    contexts = (replace(contexts[0], **changes),)
    group.scope_evidence = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
        tuple(p.scope_evidence for p in group.primitives), contexts)
    return group, contexts


def activate_current_facts(operation, group):
    """Complete the deferred root with one finite Waler/Strut relationship."""
    route, = operation.canonical
    body = route.deferred.geometry.bodies[0]
    normal = body.canonical_normal
    direction = body.canonical_direction

    def face(point):
        return tuple(
            (
                point[0] + sign * 1000.0 * normal[0],
                point[1] + sign * 1000.0 * normal[1],
            )
            for sign in (-1, 1)
        )

    roles = {
        'corner_brace': [],
        'waler': [_member_candidate(*face(tuple(
            value - 300.0 * axis
            for value, axis in zip(body.midline[0], direction)
        )), handle='CURRENT_W')],
        'strut': [_member_candidate(*face(tuple(
            value + 300.0 * axis
            for value, axis in zip(body.midline[1], direction)
        )), handle='CURRENT_S')],
    }
    messages = operation.activate_deferred_roots(roles, T)
    return roles['corner_brace'], messages


class CanonicalRootRouteTests(unittest.TestCase):
    def test_actual_nonfinite_degenerate_inputs_are_named_unresolved_before_any_core_call(self):
        from math import inf, nan
        for line in (((0.,0.),(0.,0.)),((inf,0.),(1.,0.)),((nan,0.),(1.,0.)),((0.,0.),(1e-12,0.))):
            with self.subTest(line=line):
                group, contexts = group_context()
                group.primitives[0].points = list(line)
                with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner, \
                     _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                     patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('core forbidden')) as build, \
                     patch.object(recognition, '_corner_brace_candidates_from_group',
                                  side_effect=AssertionError('retired recognizer forbidden')) as retired:
                    _candidates, messages = operation.candidates(group, T)
                    route = operation._roots[group.key]
                    self.assertEqual(0, build.call_count)
                    self.assertEqual(0, retired.call_count)
                    self.assertEqual('unresolved', route.route)
                    self.assertEqual(0, route.canonical_calls)
                    self.assertEqual(('unsupported_finite_input',), route.reasons)
                    self.assertEqual(['CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED'],
                                     [message.code for message in messages])

    def test_proved_root_calls_real_core_once_and_retains_complete_bundle_trace(self):
        group, contexts = group_context()
        captured = []
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner:
            with _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                    patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
                    patch.object(core, '_canonical_finite_ownership', wraps=core._canonical_finite_ownership) as own:
                candidates, _ = operation.candidates(group, T)
                self.assertEqual((1, 0), (build.call_count, own.call_count))
                route, = operation.canonical
                captured.append(route)
                self.assertEqual('canonical', route.route)
                self.assertIs(owner.token, route.operation)
                self.assertEqual(group.scope_evidence, route.bundle.proof)
                self.assertEqual(1, route.canonical_calls)
                self.assertFalse(route.views)
                self.assertEqual(len(group.primitives), len(route.bundle.raw))
                self.assertFalse(candidates)
                candidates, _ = activate_current_facts(operation, group)
                self.assertEqual(1, own.call_count)
                route, = operation.canonical
                self.assertTrue(route.views)
                self.assertTrue(candidates)
            self.assertEqual({}, operation._roots)
            self.assertIsNone(operation.owner)
        self.assertFalse(owner.active)

    def test_protected_unknown_and_incomplete_contexts_use_core_or_named_unresolved(self):
        cases = (
            ({'authority': 'protected', 'target_owners': ('manual',)}, 'canonical',
             ('CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED',)),
            ({'authority': 'unknown'}, 'canonical',
             ('CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED',)),
            ({'activity': 'excluded'}, 'canonical', ()),
            ({'elevation_status': 'unknown'}, 'canonical', ()),
            ({'complete': False}, 'canonical',
             ('CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED',)),
            ({'issues': ('partition_nonunique',)}, 'unresolved',
             ('CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED',)),
            ({'activity': 'unknown'}, 'canonical',
             ('CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED',)),
        )
        for change, expected_route, expected_messages in cases:
            with self.subTest(change=change):
                group, contexts = group_context(**change)
                with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner, \
                     _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                     patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
                     patch.object(recognition, '_corner_brace_candidates_from_group',
                                  side_effect=AssertionError('retired recognizer forbidden')) as retired:
                    candidates, messages = operation.candidates(group, T)
                    route = operation._roots[group.key]
                    self.assertEqual(expected_route, route.route)
                    self.assertEqual(1 if expected_route == 'canonical' else 0,
                                     route.canonical_calls)
                    self.assertEqual(1 if expected_route == 'canonical' else 0,
                                     build.call_count)
                    self.assertEqual(0, retired.call_count)
                    self.assertEqual((), tuple(candidates))
                    self.assertEqual(expected_messages, tuple(message.code for message in messages))
                    if expected_route == 'canonical':
                        self.assertEqual((), route.reasons)
                        self.assertEqual(change.get('authority', route.context.authority),
                                         route.context.authority)
                        self.assertEqual(change.get('activity', route.context.activity),
                                         route.context.activity)
                        self.assertEqual(change.get('elevation_status', route.context.elevation_status),
                                         route.context.elevation_status)
                    else:
                        self.assertEqual(('partition_nonunique',), route.reasons)

    def test_no_current_owner_missing_context_other_root_and_stale_token_cannot_activate(self):
        group, contexts = group_context()
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner:
            pass
        for supplied_owner, supplied_context in ((None, contexts), (owner, contexts)):
            with _CornerBraceRecognitionOperation(supplied_owner, supplied_context) as operation, \
                 patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('core forbidden')) as build, \
                 patch.object(recognition, '_corner_brace_candidates_from_group',
                              side_effect=AssertionError('retired recognizer forbidden')) as retired:
                _candidates, messages = operation.candidates(group, T)
                self.assertEqual(0, build.call_count)
                self.assertEqual(0, retired.call_count)
                route = operation._roots[group.key]
                self.assertEqual('unresolved', route.route)
                self.assertEqual(('missing_operation_context',), route.reasons)
                self.assertEqual(['CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED'],
                                 [message.code for message in messages])
                self.assertFalse(operation.canonical)
        for supplied_context in (None,
                (replace(contexts[0], root_key='corner_brace:FOREIGN'),)):
            group, _contexts = group_context()
            group.scope_evidence = _assess_corner_brace_scope(
                group.key, tuple(sorted(group.handles)),
                tuple(p.scope_evidence for p in group.primitives), supplied_context,
            )
            with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as current, \
                 _CornerBraceRecognitionOperation(current, supplied_context) as operation, \
                 patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('core forbidden')) as build, \
                 patch.object(recognition, '_corner_brace_candidates_from_group',
                              side_effect=AssertionError('retired recognizer forbidden')) as retired:
                _candidates, messages = operation.candidates(group, T)
                route = operation._roots[group.key]
                self.assertEqual('unresolved', route.route)
                self.assertIn('missing_operation_context', route.reasons)
                self.assertEqual(0, route.canonical_calls)
                self.assertEqual(0, build.call_count)
                self.assertEqual(0, retired.call_count)
                self.assertEqual(['CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED'],
                                 [message.code for message in messages])
                self.assertFalse(operation.canonical)

    def test_unsupported_degenerate_or_incomplete_mapping_never_enters_core(self):
        group, contexts = group_context()
        for reason in ('unsupported_finite_input', 'source_mapping_incomplete'):
            with self.subTest(reason=reason), _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner, \
                 _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                 patch.object(recognition, '_corner_brace_geometry_support_from_group', return_value=(None, (reason,))), \
                 patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('core forbidden')) as build, \
                 patch.object(recognition, '_corner_brace_candidates_from_group',
                              side_effect=AssertionError('retired recognizer forbidden')) as retired:
                _candidates, messages = operation.candidates(group, T)
                self.assertEqual(0, build.call_count)
                self.assertEqual(0, retired.call_count)
                route = operation._roots[group.key]
                self.assertEqual('unresolved', route.route)
                self.assertEqual((reason,), route.reasons)
                self.assertEqual(['CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED'],
                                 [message.code for message in messages])

    def test_core_exception_is_not_retried_as_legacy_and_operation_is_discarded(self):
        group, contexts = group_context()
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner:
            with self.assertRaisesRegex(RuntimeError, 'core failure'):
                with _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                     patch.object(core, '_build_canonical_geometry', side_effect=RuntimeError('core failure')), \
                     patch.object(recognition, '_corner_brace_candidates_from_group',
                                  side_effect=AssertionError('retired recognizer forbidden')) as retired:
                    operation.candidates(group, T)
            self.assertEqual(0, retired.call_count)
            self.assertEqual({}, operation._roots)

    def test_selected_measurement_handles_staged_copy_and_restores_root_evidence_on_failure(self):
        group, contexts = group_context()
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner, \
             _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation.candidates(group, T)
            candidates, _ = activate_current_facts(operation, group)
            candidate = deepcopy(candidates[0])
            body = candidate.corner_brace_body_evidence
            before = asdict(operation.canonical[0].computation.geometry)
            with self.assertRaisesRegex(RuntimeError, 'assessment failure'):
                with operation.measurement_views((candidate,), T):
                    self.assertIsNot(body, candidate.corner_brace_body_evidence)
                    self.assertEqual(body.canonical_normal, candidate.corner_brace_body_evidence.rail_tracks[1].canonical_normal)
                    raise RuntimeError('assessment failure')
            self.assertIs(body, candidate.corner_brace_body_evidence)
            self.assertEqual(before, asdict(operation.canonical[0].computation.geometry))

    def test_physical_consumer_signature_reconstructs_target_without_core_mutation_or_new_fields(self):
        group, contexts = group_context()
        with _CornerBraceReplayOperation(source_fingerprint='F' * 64) as owner, \
             _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation.candidates(group, T)
            candidates, _ = activate_current_facts(operation, group)
            original = operation.canonical[0].computation.bodies[0]
            candidate = candidates[0]
            operation.project_candidates({'corner_brace': [candidate], 'corner_brace_evidence': [candidate]}, [])
            signature = candidate.corner_brace_body_evidence.signature
            self.assertTrue(signature.startswith('BODY-PHYSICAL-V1:'))
            payload = json.loads(signature[len('BODY-PHYSICAL-V1:'):])
            self.assertEqual(group.key, payload[1])
            self.assertEqual(original.signature, operation.canonical[0].computation.bodies[0].signature)
            self.assertNotIn('operation', signature)


class WorkflowActivationTransactionTests(unittest.TestCase):
    def test_union_failure_before_first_core_call_preserves_live_same_role_state(self):
        session, _, roles = importer_fixture()
        session.layer_roles = dict(roles)
        with patch('dxf_import.corner_brace_visible_support._union_supports', side_effect=RuntimeError('union failure')), \
             patch.object(core, '_build_canonical_geometry', side_effect=AssertionError('core not reached')) as build, \
             patch.object(session, '_rebuild_derived_state', side_effect=AssertionError('live clear forbidden')) as rebuild:
            with self.assertRaisesRegex(RuntimeError, 'union failure'):
                session.recognize(roles)
        self.assertEqual(0, build.call_count)
        self.assertEqual(0, rebuild.call_count)
        self.assertEqual(0, session.revision)
        self.assertIsNone(session.world_result)

    def test_same_roles_canonical_failure_does_not_run_legacy_clear_or_increment_revision(self):
        session, _, roles = importer_fixture()
        session.layer_roles = dict(roles)
        before = session.revision
        with patch.object(session, '_rebuild_derived_state', side_effect=AssertionError('live clear forbidden')) as rebuild, \
             patch.object(core, '_build_canonical_geometry', side_effect=RuntimeError('same-role canonical failure')):
            with self.assertRaisesRegex(RuntimeError, 'same-role canonical failure'):
                session.recognize(roles)
        self.assertEqual(before, session.revision)
        self.assertEqual(0, rebuild.call_count)

    def test_successful_first_root_is_not_adopted_when_second_root_fails(self):
        from dxf_import.corner_brace_block_body_templates import _CornerBraceTemplateMiss
        session, root, roles = importer_fixture()
        document = session.importer.document
        document.modelspace().add_blockref(root.dxf.name, (3000., 0.), dxfattribs={'layer': 'S-BEAM'})
        session.layer_roles = dict(roles)
        original = core._build_canonical_geometry
        roots = []
        def build(key, *args, **kwargs):
            roots.append(key)
            if len(roots) == 2:
                raise RuntimeError('second root failure')
            return original(key, *args, **kwargs)
        # Preserve this complete-route fault probe. Qualified collection reuse
        # intentionally skips the second builder and has its own adapter fault
        # transaction test in test_corner_brace_independent_template_activation.
        with patch('dxf_import.corner_brace_block_body_templates._make_block_body_collection',
                   side_effect=_CornerBraceTemplateMiss('test_complete_route_transaction_control')), \
             patch.object(core, '_build_canonical_geometry', build), \
             patch.object(session, '_rebuild_derived_state', side_effect=AssertionError('partial adoption forbidden')) as rebuild:
            with self.assertRaisesRegex(RuntimeError, 'second root failure'):
                session.recognize(roles)
        self.assertEqual(2, len(roots))
        self.assertIsNone(session.world_result)
        self.assertEqual(0, session.revision)
        self.assertEqual(0, rebuild.call_count)

    def test_late_replay_failure_is_atomic_after_the_core_has_succeeded(self):
        session, _, roles = importer_fixture()
        session.layer_roles = dict(roles)
        with patch('dxf_import.review_workflow.replay_manual_overrides', side_effect=RuntimeError('late replay failure')), \
             patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
             patch.object(session, '_rebuild_derived_state', side_effect=AssertionError('live clear forbidden')) as rebuild:
            with self.assertRaisesRegex(RuntimeError, 'late replay failure'):
                session.recognize(roles)
        self.assertEqual(1, build.call_count)
        self.assertIsNone(session.world_result)
        self.assertEqual(0, session.revision)
        self.assertEqual(0, rebuild.call_count)

    def test_excluded_root_has_explicit_zero_call_route_and_restore_uses_a_new_owner(self):
        from dxf_import.models import ExcludedSource
        session, root, roles = importer_fixture()
        captured = []
        original = _CornerBraceRecognitionOperation.record
        def record(operation, route):
            captured.append(route)
            return original(operation, route)
        with patch.object(_CornerBraceRecognitionOperation, 'record', record), \
             patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
             patch.object(recognition, '_corner_brace_candidates_from_group',
                          side_effect=AssertionError('retired recognizer forbidden')) as retired:
            session._recognize_staged((ExcludedSource('corner_brace', (root.dxf.handle,)),), layer_roles=roles)
            excluded, = captured
            self.assertEqual('legacy', excluded.route)
            self.assertIn('excluded_source_owner', excluded.reasons)
            self.assertEqual(0, build.call_count)
            self.assertEqual(0, retired.call_count)
            captured.clear()
            session._recognize_staged((), layer_roles=roles)
            self.assertTrue(captured)
            self.assertIsNot(excluded.operation, captured[-1].operation)

    def test_real_workflow_activates_proved_root_but_direct_importer_trace_only_does_not(self):
        session, root, roles = importer_fixture()
        captured = []
        record = _CornerBraceRecognitionOperation.record
        def observe(operation, route):
            captured.append(route)
            return record(operation, route)
        with patch.object(_CornerBraceRecognitionOperation, 'record', observe), \
             patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build:
            session.recognize(roles)
        self.assertEqual(1, build.call_count)
        self.assertEqual('canonical', captured[-1].route)
        self.assertTrue(session.world_result.corner_brace_body_evidence)
        debug = session.world_result.to_debug_dict()
        self.assertFalse(any(name in debug for name in ('route', 'bundle', 'operation', 'views')))

    def test_core_failure_preserves_live_session_state_and_never_adopts(self):
        session, _, roles = importer_fixture()
        original = deepcopy(session.__dict__)
        with ExitStack() as stack:
            build = stack.enter_context(patch.object(core, '_build_canonical_geometry', side_effect=RuntimeError('injected canonical failure')))
            adopts = [stack.enter_context(patch.object(session, method, side_effect=AssertionError('live adoption forbidden')))
                for method in ('apply_candidate_change', 'commit_corner_brace_repair', 'commit_source_exclusion_plan', '_adopt_source_exclusion_plan')]
            with self.assertRaisesRegex(RuntimeError, 'injected canonical failure'):
                session.recognize(roles)
            self.assertEqual(1, build.call_count)
            self.assertEqual([0]*4, [m.call_count for m in adopts])
        for name in ('world_result', 'result', 'revision', 'review_confirmations', 'excluded_sources'):
            if name in original:
                self.assertEqual(original[name], session.__dict__[name], name)


class ActivationDiagnosticProjectionTests(unittest.TestCase):
    def test_namespace_projection_retains_explicit_original_producer_and_full_new_text(self):
        from types import SimpleNamespace
        from tests.corner_brace_diagnostic_comparison import DiagnosticRecorder
        import dxf_import.recognition as rec
        group, contexts = group_context()
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner, \
             _CornerBraceRecognitionOperation(owner, contexts) as operation, DiagnosticRecorder() as recorder:
            operation.candidates(group, T)
            candidates, messages = activate_current_facts(operation, group)
            roles = {'corner_brace': candidates, 'waler': [], 'strut': []}
            with operation.measurement_views(candidates, T):
                messages += rec._refine_corner_brace_axis_intersections(roles, T)
            before = recorder.capture(SimpleNamespace(messages=messages))
            projected = operation.project_candidates(roles, messages)
            after = recorder.capture(SimpleNamespace(messages=projected))
            self.assertEqual([f.identity for f in before], [f.identity for f in after])
            self.assertTrue(all(f.message is m for f, m in zip(after, projected)))
            self.assertIn('BODY-PHYSICAL-V1:', projected[0].message)

    def test_projection_cannot_invent_a_missing_original_producer_subject(self):
        from types import SimpleNamespace
        from tests.corner_brace_diagnostic_comparison import DiagnosticRecorder
        from dxf_import.models import ValidationMessage
        group, contexts = group_context()
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner, \
             _CornerBraceRecognitionOperation(owner, contexts) as operation, DiagnosticRecorder() as recorder:
            operation.candidates(group, T)
            candidates, _ = activate_current_facts(operation, group)
            body = candidates[0].corner_brace_body_evidence
            unknown = ValidationMessage('error', 'UNOBSERVED', 'body_signature='+body.signature,
                'corner_brace', tuple(sorted(group.handles)))
            projected = operation.project_candidates({'corner_brace': candidates}, [unknown])
            with self.assertRaisesRegex(AssertionError, 'structured producer subject'):
                recorder.capture(SimpleNamespace(messages=projected))
