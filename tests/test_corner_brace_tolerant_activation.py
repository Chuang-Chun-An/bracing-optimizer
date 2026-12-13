"""Live typed tolerant activation, raw authority and transactional boundaries."""
from dataclasses import replace
from copy import deepcopy
from fractions import Fraction as F
import unittest
import json
from unittest.mock import patch

from dxf_import.corner_brace_activation import (
    _CornerBraceRecognitionOperation, _CornerBraceCanonicalFailure,
)
from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import _assess_corner_brace_scope
from dxf_import.corner_brace_tolerant_support import (
    _TolerantSupportBundle, _tolerant_bundle_valid,
)
from dxf_import.corner_brace_visible_support import _SupportBundle
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_body_provenance_valid
from tests.test_corner_brace_tolerant_gate1 import styled_group
from tests.test_corner_brace_tolerant_support import sources
import dxf_import.corner_brace_recognition as core
import dxf_import.recognition as recognition


def prepare(group, contexts):
    group.scope_evidence = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
        tuple(p.scope_evidence for p in group.primitives), contexts)
    return group, contexts


def activate(operation, candidates, tolerances):
    """Finish the existing late gate after current finite hosts are available."""
    from tests.test_dxf_corner_brace_occluded_recognition import _member_candidate
    right = max(point[0] for route in operation.canonical for raw in route.bundle.raw
                for point in raw.line) + 200.
    roles = {'corner_brace': candidates,
        'waler': [_member_candidate((-200., -1000.), (-200., 1300.), handle='W')],
        'strut': [_member_candidate((right, -1000.), (right, 1300.), handle='S')]}
    messages = operation.activate_deferred_roots(roles, tolerances)
    return roles['corner_brace'], messages


class TolerantActivationTests(unittest.TestCase):
    def test_resolved_styles_activate_once_with_original_decision_and_all_raw_witnesses(self):
        group, contexts = prepare(*styled_group())
        old = group.scope_evidence
        raw = tuple((tuple(p.points), p.scope_evidence) for p in group.primitives)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner:
            with _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                    patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
                    patch.object(recognition, '_corner_brace_candidates_from_group',
                                 side_effect=AssertionError('retired recognizer forbidden')) as retired:
                candidates, messages = operation.candidates(group, GeometryTolerances())
                candidates, late_messages = activate(operation, candidates, GeometryTolerances())
                messages.extend(late_messages)
                route, = operation.canonical
                self.assertEqual(1, build.call_count)
                self.assertEqual(1, route.canonical_calls)
                self.assertIsInstance(route.bundle, _TolerantSupportBundle)
                self.assertNotIn('_CornerBraceOperationScope', route.bundle.scope_key)
                self.assertNotIn('proofs=', route.bundle.scope_key)
                self.assertNotIn('protected_references=', route.bundle.scope_key)
                self.assertEqual(old, route.proof.original)
                self.assertFalse(old.proved)
                self.assertTrue(route.proof.valid_for(owner))
                self.assertEqual(3, len(route.bundle.raw))
                self.assertEqual(2, len(route.bundle.supports))
                self.assertEqual(1, len(candidates))
                view, = route.views
                self.assertTrue(_corner_brace_body_provenance_valid(view))
                witnesses = view.finite_source_witnesses(((0., 0.), (600., 0.)))
                self.assertEqual({r.id for r, _ in witnesses}, {r.id for r in route.bundle.raw[:2]})
                self.assertEqual(2, len(witnesses))
                operation.deduplicate(candidates, GeometryTolerances())
                operation.project_candidates({'corner_brace': candidates}, messages)
                self.assertTrue(candidates[0].corner_brace_body_evidence.signature.startswith('BODY-PHYSICAL-V1'))
            self.assertEqual({}, operation._roots)
        self.assertFalse(route.proof.valid_for(owner))
        retired.assert_not_called()
        self.assertIs(old, group.scope_evidence)
        self.assertEqual(raw, tuple((tuple(p.points), p.scope_evidence) for p in group.primitives))

    def test_originally_proved_root_also_normalizes_near_duplicates(self):
        group, contexts, _ = sources((((0., 0.), (600., 0.)), ((10., 5e-11), (590., 5e-11)),
                                      ((0., 300.), (600., 300.))))
        prepare(group, contexts)
        self.assertTrue(group.scope_evidence.proved)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation.candidates(group, GeometryTolerances())
            route, = operation.canonical
            self.assertIsInstance(route.bundle, _TolerantSupportBundle)
            self.assertEqual(2, len(route.bundle.supports))

    def test_unabsorbed_style_and_protected_contexts_use_the_unified_core(self):
        group, contexts = styled_group(unabsorbed=True)
        cases = [(group, contexts, _TolerantSupportBundle, ())]
        for changes, bundle_type, message_codes in (
                ({'authority': 'protected',
                  'protected_references': (('manual', group.key),)},
                 _TolerantSupportBundle, ()),
                ({'activity': 'pending'}, _SupportBundle,
                 ('CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED',)),
                ({'activity': 'excluded'}, _TolerantSupportBundle, ()),
                ({'authority': 'unknown'}, _SupportBundle,
                 ('CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED',)),
                ({'elevation_status': 'pending'}, _SupportBundle, ()),
                ({'target_owners': (group.key,)}, _SupportBundle, ())):
            g, c = styled_group()
            cases.append((g, (replace(c[0], **changes),), bundle_type, message_codes))
        for group, contexts, bundle_type, message_codes in cases:
            prepare(group, contexts)
            with self.subTest(context=contexts), _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                    _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                    patch.object(core, '_build_canonical_geometry', wraps=core._build_canonical_geometry) as build, \
                    patch.object(recognition, '_corner_brace_candidates_from_group',
                                 side_effect=AssertionError('retired recognizer forbidden')) as retired:
                candidates, messages = operation.candidates(group, GeometryTolerances())
                route = operation._roots[group.key]
                self.assertEqual('canonical', route.route)
                self.assertEqual(1, route.canonical_calls)
                self.assertEqual((), route.reasons)
                self.assertEqual((), tuple(candidates))
                self.assertEqual(message_codes, tuple(message.code for message in messages))
                self.assertIsInstance(route.bundle, bundle_type)
                build.assert_called_once()
                retired.assert_not_called()

    def test_tampered_projection_context_token_or_fingerprint_cannot_supply_provenance(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation.candidates(group, GeometryTolerances())
            activate(operation, [], GeometryTolerances())
            route, = operation.canonical
            bundle = route.bundle
            p = bundle.projection
            self.assertFalse(_tolerant_bundle_valid(replace(bundle, projection=replace(p, raw_projections=p.raw_projections[:-1]))))
            self.assertFalse(_tolerant_bundle_valid(replace(bundle, proof=replace(bundle.proof, groups=()))))
            view, = route.views
            for invalid in (replace(view, operation=object()), replace(view, source_fingerprint='OTHER'),
                            replace(view, context=replace(view.context, activity='pending'))):
                self.assertFalse(_corner_brace_body_provenance_valid(invalid))

    def test_existing_long_carrier_does_not_authorize_short_sources_across_their_gap(self):
        group, contexts, _ = sources((((0., 0.), (1000., 0.)), ((0., 5e-11), (400., 5e-11)),
            ((1000., 5e-11), (600., 5e-11)), ((0., 300.), (1000., 300.))))
        prepare(group, contexts)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation.candidates(group, GeometryTolerances())
            activate(operation, [], GeometryTolerances())
            route, = operation.canonical
            view, = route.views
            middle = view.finite_source_witnesses(((450., 0.), (550., 0.)))
            self.assertEqual([route.bundle.raw[0]], [r for r, _ in middle])
            full = view.finite_source_witnesses(((0., 0.), (1000., 0.)))
            reverse = next(w for r, w in full if r is route.bundle.raw[2])
            self.assertEqual((F(1), F(3, 5)), reverse.original_parameters)
            self.assertEqual((F(3, 5), F(1)), reverse.query_overlap)

    def test_unexpected_producer_failure_aborts_without_legacy_retry(self):
        group, contexts = prepare(*styled_group())
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                patch.object(recognition, '_corner_brace_candidates_from_group',
                             side_effect=AssertionError('retired recognizer forbidden')) as retired:
            # Patch the actual producer used by scope preparation. The old
            # validator-only alias is intentionally no longer called by the
            # audited operation path; faulting it would not fault a producer.
            with patch('dxf_import.corner_brace_visible_support._project_tolerant_supports',
                       side_effect=RuntimeError('normalizer failure')) as producer:
                with self.assertRaisesRegex(_CornerBraceCanonicalFailure, 'normalizer failure'):
                    operation.candidates(group, GeometryTolerances())
                producer.assert_called_once()
        retired.assert_not_called()
        self.assertFalse(owner.active)

    def test_actual_workflow_tolerant_failure_at_each_stage_is_atomic_and_expires_owner(self):
        from tests.test_corner_brace_replay_trace import importer_fixture
        original = _CornerBraceRecognitionOperation.candidates
        targets = (
            'dxf_import.corner_brace_tolerant_support._tolerant_support_bundle_from_group',
            'dxf_import.corner_brace_recognition._build_canonical_geometry',
            'dxf_import.corner_brace_recognition._canonical_terminal_cuts',
            'dxf_import.corner_brace_end_plate_ownership.classify_corner_brace_end_plates',
            'dxf_import.corner_brace_tolerant_support._TolerantSupportBundle.trace_line',
            'dxf_import.review_workflow.replay_manual_overrides',
        )
        for target in targets:
            session, root, roles = importer_fixture()
            document = session.importer.document
            document.linetypes.new('NEAR_DRAW', dxfattribs={'pattern': [6., 4., -2.]})
            document.blocks[root.dxf.name].add_line((10., 5e-11), (590., 5e-11),
                dxfattribs={'layer': '0', 'linetype': 'NEAR_DRAW'})
            document.modelspace().add_lwpolyline(((-250., -1000.), (-150., -1000.),
                (-150., 1300.), (-250., 1300.)), close=True, dxfattribs={'layer': 'W'})
            document.modelspace().add_lwpolyline(((750., -1000.), (850., -1000.),
                (850., 1300.), (750., 1300.)), close=True, dxfattribs={'layer': 'S'})
            session.layer_roles = dict(roles)
            before = deepcopy(session.serialize_review_state()); live = dict(session.__dict__); owners = []
            def observed(operation, *args, **kwargs):
                owners.append(operation.owner)
                return original(operation, *args, **kwargs)
            with self.subTest(stage=target), patch.object(_CornerBraceRecognitionOperation, 'candidates', observed), \
                    patch(target, side_effect=RuntimeError('tolerant staged failure')):
                with self.assertRaisesRegex(_CornerBraceCanonicalFailure, 'tolerant staged failure'):
                    session.recognize(roles)
            self.assertTrue(owners)
            self.assertTrue(all(not o.active and not o._views for o in owners))
            self.assertEqual(before, session.serialize_review_state())
            self.assertEqual(live, session.__dict__)

    def test_registered_terminal_cut_trace_does_not_search_for_a_near_carrier(self):
        group, contexts, _ = sources((((0., 0.), (1000., 0.)), ((0., 5e-11), (400., 5e-11)),
                                      ((0., 300.), (1000., 300.)), ((0., 0.), (0., 300.))))
        prepare(group, contexts)
        with _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                _CornerBraceRecognitionOperation(owner, contexts) as operation:
            operation.candidates(group, GeometryTolerances())
            activate(operation, [], GeometryTolerances())
            route, = operation.canonical
            view, = route.views
            cuts = dict(route.computation.terminal_cuts)[view.body.signature]
            self.assertTrue(cuts)
            for cut in cuts:
                witnesses = view.terminal_source_witnesses(cut)
                self.assertTrue(witnesses)
                self.assertFalse(view.terminal_source_witnesses(replace(cut, carrier_id='UNREGISTERED')))
            # An explicit carrier can project binary64 arithmetic on that
            # carrier; this does not mutate raw geometry or grant extra length.
            refs = route.bundle.trace_carrier_cut(((0., 0.), (1000., 0.)),
                                                 ((450., 1e-12), (550., 1e-12)))
            self.assertEqual([0], [w.raw_index for w in refs])

    def test_zero_body_still_requires_complete_original_source_provenance(self):
        group, contexts, _ = sources((((0., 0.), (600., 0.)), ((10., 5e-11), (590., 5e-11))))
        prepare(group, contexts)
        with self.assertRaisesRegex(_CornerBraceCanonicalFailure, 'Zero-body'), \
                _CornerBraceReplayOperation(source_fingerprint='F') as owner, \
                _CornerBraceRecognitionOperation(owner, contexts) as operation, \
                patch('dxf_import.recognition._corner_brace_root_provenance_valid', return_value=False) as check, \
                patch.object(recognition, '_corner_brace_candidates_from_group',
                             side_effect=AssertionError('retired recognizer forbidden')) as retired:
            operation.candidates(group, GeometryTolerances())
            activate(operation, [], GeometryTolerances())
        check.assert_called_once(); retired.assert_not_called()
        self.assertFalse(owner.active)

    def test_actual_workflow_serializers_do_not_embed_private_scope_record_representations(self):
        from tests.test_corner_brace_replay_trace import importer_fixture
        session, root, roles = importer_fixture()
        document = session.importer.document
        document.linetypes.new('NEAR_DRAW', dxfattribs={'pattern': [6., 4., -2.]})
        document.blocks[root.dxf.name].add_line((10., 5e-11), (590., 5e-11),
            dxfattribs={'layer': '0', 'linetype': 'NEAR_DRAW'})
        session.recognize(roles)
        for payload in (session.serialize_review_state(), session.world_result.to_debug_dict()):
            encoded = json.dumps(payload)
            for private in ('_CornerBraceOperationScope', '_CornerBraceTolerantScopeProof',
                            '_TolerantSupportProjection', 'raw_projections', 'direct_aliases', 'protected_references'):
                self.assertNotIn(private, encoded)


if __name__ == '__main__':
    unittest.main()
