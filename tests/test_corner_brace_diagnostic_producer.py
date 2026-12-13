"""Stage F producer contracts. No formal canonical route, tmp or pickle input."""
from copy import deepcopy
from dataclasses import FrozenInstanceError, asdict, replace
import json
import unittest

from dxf_import.corner_brace_diagnostics import (
    _corner_brace_consolidation_event, _isolate_canonical_corner_candidates,
    _physical_body_order, _unresolved_body,
)
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import (
    _Candidate, _GeometryGroup, _Primitive, _corner_brace_candidates_from_group,
    _deduplicate_candidates, _refine_corner_brace_axis_intersections,
)
from tests.corner_brace_operation_provenance import traced_world

T = GeometryTolerances()


def unresolved():
    lines = (((0., 0.), (1500., 0.)), ((0., 300.), (1500., 300.)),
             ((0., 330.), (1500., 330.)))
    group = _GeometryGroup('corner_brace:SYN', 'corner_brace', 'S-BEAM',
        [_Primitive(list(line), False, 'LINE', 'SYN') for line in lines],
        {'SYN'}, {'LINE'}, [], 'SYN', 'INSERT')
    candidates, messages = _corner_brace_candidates_from_group(group, T)
    assert len(candidates) > 1 and all(_unresolved_body(c) for c in candidates)
    assert [m.code for m in messages] == ['CORNER_BRACE_BODY_UNRESOLVED']
    return tuple(candidates), tuple(messages)


def candidate_for_view(view):
    b = view.body
    return _Candidate(b.midline[0], b.midline[1], 'corner_brace_body_tracks', True,
        b.rail_separation_mm, .95, 'S-BEAM', set(b.source_handles), {'LINE'}, [],
        {b.group_key}, [], corner_brace_group_key=b.group_key,
        corner_brace_body_evidence=b, corner_brace_end_plate_ownership=view.computation.assessment,
        selected_rail_lines=tuple(t.supporting_line for t in b.rail_tracks))


def formal_components():
    corners = []
    for handle in ('FIRST', 'SECOND'):
        group = _GeometryGroup('corner_brace:' + handle, 'corner_brace', 'S-BEAM',
            [_Primitive([(0., y), (1500., y)], False, 'LINE', handle) for y in (0., 300.)],
            {handle}, {'LINE'}, [], handle, 'INSERT')
        candidates, messages = _corner_brace_candidates_from_group(group, T)
        assert not messages and len(candidates) == 1
        corners.extend(candidates)
    def axis(x, handle):
        return _Candidate((x, -500.), (x, 500.), 'existing_centerline', True, 350., 1.,
            'engineering', {handle}, {'LINE'}, [], {handle}, [])
    roles = dict(corner_brace=corners, waler=[axis(0., 'W')], strut=[axis(1500., 'S')])
    assert not _refine_corner_brace_axis_intersections(roles, T)
    assert len(roles['corner_brace']) == 2
    assert all(len(c.corner_brace_relationship_assessments) == 1
        and c.corner_brace_relationship_assessments[0].hard_valid for c in roles['corner_brace'])
    return tuple(roles['corner_brace'])


class LegacyWarningProducerTests(unittest.TestCase):
    def test_proved_unresolved_consolidation_keeps_legacy_pool_mutation_but_emits_no_formal_warning(self):
        values, body_messages = unresolved()
        before_bodies = tuple(c.corner_brace_body_evidence for c in values)
        events = []
        kept, messages = _deduplicate_candidates(deepcopy(values), 'corner_brace', T, _corner_events=events)
        self.assertLess(len(kept), len(values))  # Legacy consolidation remains.
        self.assertEqual([], messages)
        self.assertTrue(events)
        self.assertTrue(all(not e.user_warning for e in events))
        self.assertTrue(all(e.kind == 'unresolved_candidate_consolidation' for e in events))
        self.assertEqual(max(c.source_width for c in values), max(c.source_width for c in kept))
        self.assertTrue(all('DUPLICATED_COMPONENT' in c.warnings for c in kept))
        self.assertEqual(before_bodies, tuple(c.corner_brace_body_evidence for c in values))
        self.assertEqual('CORNER_BRACE_BODY_UNRESOLVED', body_messages[0].code)
        self.assertEqual(('SYN',), body_messages[0].source_handles)

    def test_missing_or_contradictory_structured_proof_retains_original_warning(self):
        values, _ = unresolved()
        a, b = values[:2]
        cases = (replace(b, corner_brace_end_plate_ownership=None),
                 replace(b, corner_brace_group_key='corner_brace:OTHER'),
                 replace(b, corner_brace_body_resolution='unique'),
                 replace(b, handles={'OTHER'}),
                 replace(b, corner_brace_body_evidence=replace(b.corner_brace_body_evidence,
                     fragments=(replace(b.corner_brace_body_evidence.fragments[0], id='missing'),))))
        for other in cases:
            with self.subTest(other=other.corner_brace_group_key):
                events = []
                _, messages = _deduplicate_candidates(deepcopy((a, other)), 'corner_brace', T, _corner_events=events)
                self.assertEqual(['DUPLICATED_COMPONENT'], [m.code for m in messages])
                self.assertTrue(events[0].user_warning)
                self.assertEqual('not_proved_to_be_unresolved_candidate_consolidation', events[0].reason)

    def test_unique_adoptable_components_and_other_roles_keep_existing_duplicate_semantics(self):
        a, b = formal_components()
        for role in ('corner_brace', 'strut', 'waler', 'brace', 'column', 'beam'):
            with self.subTest(role=role):
                events = []
                kept, messages = _deduplicate_candidates(deepcopy((a, b)), role, T, _corner_events=events)
                self.assertEqual(1, len(kept))
                self.assertEqual(['DUPLICATED_COMPONENT'], [m.code for m in messages])
                self.assertEqual(role, messages[0].role)
                self.assertEqual(('FIRST', 'SECOND'), messages[0].source_handles)
                if role == 'corner_brace':
                    self.assertEqual('formal_engineering_duplicate', events[0].kind)

    def test_different_sources_are_not_classified_by_axis_or_code(self):
        values, _ = unresolved()
        event = _corner_brace_consolidation_event(values[0], replace(values[1], corner_brace_group_key='different'))
        self.assertTrue(event.user_warning)

    def test_events_are_immutable_bounded_and_observing_does_not_change_pool(self):
        values, _ = unresolved()
        events = []
        with_events = _deduplicate_candidates(deepcopy(values), 'corner_brace', T, _corner_events=events)
        without_events = _deduplicate_candidates(deepcopy(values), 'corner_brace', T)
        self.assertEqual(with_events, without_events)
        with self.assertRaises(FrozenInstanceError):
            events[0].user_warning = True
        detail = json.loads(events[0].detail())
        self.assertEqual({'roots', 'source_handles', 'body_signatures', 'kind', 'reason', 'user_warning'}, set(detail))
        self.assertEqual(['corner_brace:SYN'], detail['roots'])
        events.clear()
        self.assertEqual(with_events, without_events)


class CanonicalCandidateIsolationTests(unittest.TestCase):
    def test_diagnostic_producer_policy_revision_invalidates_existing_private_cache(self):
        from unittest.mock import patch
        from tests.test_corner_brace_stage_E_state import CornerBraceCacheGuardTests
        import dxf_import.corner_brace_diagnostics as producer
        session, world = CornerBraceCacheGuardTests().fixture()
        guarded = replace(world, _corner_brace_review_guard=session._corner_brace_cache_guard(world))
        self.assertIs(guarded, session._valid_initial_world_result(guarded))
        with patch.object(producer, '_CORNER_BRACE_DIAGNOSTIC_POLICY', ('legacy-emission',)):
            self.assertIsNone(session._valid_initial_world_result(guarded))
        self.assertEqual(world.to_debug_dict(), guarded.to_debug_dict())

    def test_non_equivalent_near_axes_keep_all_bodies_widths_boundaries_ownership_and_order(self):
        values, body_messages = unresolved()
        before = tuple(asdict(c) for c in values)
        events = []
        kept, messages = _isolate_canonical_corner_candidates(values, T,
            scope_identity=('explicit-unit-scope',), _events=events)
        self.assertEqual(len(values), len(kept))
        self.assertEqual(set(c.corner_brace_body_evidence.signature for c in values),
                         set(c.corner_brace_body_evidence.signature for c in kept))
        self.assertEqual(before, tuple(asdict(c) for c in values))
        self.assertEqual([], messages)
        self.assertTrue(events)
        reverse, _ = _isolate_canonical_corner_candidates(tuple(reversed(values)), T,
            scope_identity=('explicit-unit-scope',))
        self.assertEqual(kept, reverse)
        self.assertEqual('CORNER_BRACE_BODY_UNRESOLVED', body_messages[0].code)

    def test_equivalent_raw_proofs_only_merge_with_complete_same_operation_bundle(self):
        for kind in ('continuous', 'duplicate', 'reverse', 'covered', 'fragmented', 'reordered'):
            with self.subTest(kind=kind):
                _, view = traced_world(kind, operation=object())
                c = candidate_for_view(view)
                raw_before = asdict(view.bundle)
                events = []
                kept, messages = _isolate_canonical_corner_candidates((c, replace(c)), T,
                    scope_identity=view.scope_identity, provenance_views=(view,),
                    _operation=view.operation, _events=events)
                self.assertEqual(1, len(kept))
                self.assertEqual([], messages)
                self.assertEqual(raw_before, asdict(view.bundle))
                self.assertEqual('equivalent_physical_proof', events[-1].kind)
                self.assertFalse(events[-1].user_warning)

    def test_equal_geometry_is_not_enough_to_drop_missing_proof_or_authority(self):
        _, view = traced_world(operation=object())
        c = candidate_for_view(view)
        for views in ((), (replace(view, context=replace(view.context, authority='unknown')),)):
            kept, _ = _isolate_canonical_corner_candidates((c, deepcopy(c)), T,
                scope_identity=view.scope_identity, provenance_views=views, _operation=view.operation)
            self.assertEqual(2, len(kept))

    def test_merge_requires_current_operation_and_complete_candidate_metadata(self):
        _, view = traced_world(operation=object())
        c = candidate_for_view(view)
        for operation in (None, object()):
            kept, _ = _isolate_canonical_corner_candidates((c, replace(c)), T,
                scope_identity=view.scope_identity, provenance_views=(view,), _operation=operation)
            self.assertEqual(2, len(kept))
        for changed in (replace(c, handles={'T1', 'OTHER'}), replace(c, layer='OTHER'),
                replace(c, boundary_lines=(((0., 0.), (1., 1.)),)),
                replace(c, source_keys={'additional-source-evidence'})):
            kept, _ = _isolate_canonical_corner_candidates((c, changed), T,
                scope_identity=view.scope_identity, provenance_views=(view,), _operation=view.operation)
            self.assertEqual(2, len(kept))

    def test_physical_subject_order_is_invariant_across_fragment_expressions(self):
        keys = []
        for kind in ('continuous', 'duplicate', 'reverse', 'covered', 'fragmented', 'reordered'):
            _, view = traced_world(kind, operation=object())
            keys.append(_physical_body_order(view.body))
        self.assertTrue(all(key == keys[0] for key in keys))

    def test_importer_debug_projection_is_bounded_and_does_not_control_engineering(self):
        from unittest.mock import patch
        import ezdxf
        from dxf_import.importer import DXFImporter
        from dxf_import.corner_brace_diagnostics import _CornerBraceConsolidationEvent
        document = ezdxf.new('R2010')
        document.layers.add('S-BEAM')
        document.layers.add('W')
        document.layers.add('S')
        document.modelspace().add_lwpolyline([(-175., -500.), (175., -500.),
            (175., 500.), (-175., 500.)], close=True, dxfattribs={'layer': 'W'})
        document.modelspace().add_line((1500., -500.), (1500., 500.), dxfattribs={'layer': 'S'})
        block = document.blocks.new('CORNER')
        for y in (0., 300., 330.):
            block.add_line((0., y), (1500., y))
        document.modelspace().add_blockref('CORNER', (0., 0.), dxfattribs={'layer': 'S-BEAM'})
        importer = DXFImporter('fixture.dxf')
        importer._document = document
        importer._source_fingerprint = 'F' * 64
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        observer_event = _CornerBraceConsolidationEvent(
            ('corner_brace:observer',), 'S-BEAM', ('OBSERVER',), ('BODY',),
            'canonical_candidate_consolidation_observation', 'observer_only', False)
        deduplicate = _CornerBraceRecognitionOperation.deduplicate
        observed = []

        def with_observer_event(operation, *args, **kwargs):
            kept, messages = deduplicate(operation, *args, **kwargs)
            events = kwargs.get('_events')
            if events is not None:
                events.append(observer_event)
                observed.append(observer_event)
            return kept, messages

        guards = ('dxf_import.recognition._corner_brace_candidates_from_group',
            'dxf_import.corner_brace_recognition.build_corner_brace_body_hypotheses',
            'dxf_import.corner_brace_recognition._terminal_plates')
        from contextlib import ExitStack
        with ExitStack() as stack:
            spies = [stack.enter_context(patch(name,
                side_effect=AssertionError('retired corner-brace recognizer called'))) for name in guards]
            stack.enter_context(patch.object(_CornerBraceRecognitionOperation,
                'deduplicate', new=with_observer_event))
            mapping = {'S-BEAM': 'corner_brace', 'W': 'waler', 'S': 'strut'}
            first = importer.convert(layer_roles=mapping)
            with patch.object(_CornerBraceConsolidationEvent, 'detail', return_value='observer-only'):
                second = importer.convert(layer_roles=mapping)
        first_observations = tuple(d for d in first.entity_debug
            if d.status == 'candidate_consolidation')
        second_observations = tuple(d for d in second.entity_debug
            if d.status == 'candidate_consolidation')
        self.assertGreater(len(observed), 0)
        self.assertEqual(len(first_observations), len(second_observations))
        self.assertGreater(len(first_observations), 0)
        self.assertTrue(all(d.detail != 'observer-only' for d in first_observations))
        self.assertTrue(all(d.detail == 'observer-only' for d in second_observations))
        for field in ('corner_braces', 'corner_brace_body_evidence', 'corner_brace_relationship_assessments',
                      'source_geometry', 'messages'):
            self.assertEqual(getattr(first, field), getattr(second, field))
        self.assertEqual([0, 0, 0], [spy.call_count for spy in spies])
        self.assertNotIn('_CornerBraceConsolidationEvent', json.dumps(first.to_debug_dict()))
        self.assertNotIn('_corner_events', first.to_debug_dict())

    def test_equivalent_isolation_never_calls_repair_or_changes_existing_manual_state(self):
        from unittest.mock import patch
        values, _ = unresolved()
        with patch('dxf_import.corner_brace_repair.apply_corner_brace_repair', side_effect=AssertionError('automatic repair')) as apply:
            _isolate_canonical_corner_candidates(values, T, scope_identity=('scope',))
        self.assertEqual(0, apply.call_count)

    def test_same_axis_different_finite_support_is_not_equivalent(self):
        values, _ = unresolved()
        kept, _ = _isolate_canonical_corner_candidates(values, T, scope_identity=('scope',))
        self.assertEqual(len(values), len(kept))
        self.assertGreater(len({_physical_body_order(c.corner_brace_body_evidence) for c in kept}), 1)
