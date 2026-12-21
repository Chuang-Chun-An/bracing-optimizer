"""Exact elevation owner handoff, never authority for canonical recognition."""
from dataclasses import asdict, replace
import copy
import unittest

from dxf_import.corner_brace_elevation import _produce_corner_brace_elevation_bindings
from dxf_import.member_elevations import ElevationRecord, MemberElevations, elevation_identity
from dxf_import.models import CornerBrace
from dxf_import.recognition import _corner_brace_physical_target
from tests.corner_brace_operation_provenance import traced_pair


def transition_pair(kind='continuous'):
    saved, current, manual, kwargs = traced_pair(kind)
    def formal(world):
        body = world.corner_brace_body_evidence[0]
        rel = world.corner_brace_relationship_assessments[0]
        m = CornerBrace('CB1', manual.adopted_world_start, manual.adopted_world_end,
            'S-BEAM', body.source_handles, ('LINE',), 'corner_brace', True, 300., 1.,
            body_geometry_evidence=body, relationship_assessment=rel)
        return replace(world, corner_braces=(m,))
    saved, current = formal(saved), formal(current)
    old_body = current.corner_brace_body_evidence[0]
    signature = _corner_brace_physical_target(old_body, scope_identity=kwargs['_current_views'][0].scope_identity).signature
    body = replace(old_body, signature=signature)
    rel = replace(current.corner_brace_relationship_assessments[0], body_signature=signature)
    current = replace(current, corner_brace_body_evidence=(body,), corner_brace_relationship_assessments=(rel,),
        corner_braces=(replace(current.corner_braces[0], body_geometry_evidence=body, relationship_assessment=rel),))
    view = kwargs['_current_views'][0]
    kwargs['_current_views'] = (replace(view, body=body, relationships=(rel,),
        computation=replace(view.computation, bodies=(body,))),)
    record = ElevationRecord(elevation_identity('corner_brace', saved.corner_braces[0]),
        'corner_brace', 'corner_brace:T1', 'primary_support', 1375)
    return saved, current, record, kwargs


class CornerBraceElevationTransitionTests(unittest.TestCase):
    def produce(self, saved, current, records, kwargs):
        return _produce_corner_brace_elevation_bindings(current, tuple(records), _saved_result=saved, **kwargs)

    def test_exact_duplicate_reverse_covered_and_75mm_runtime_alias_preserves_value_status_trace(self):
        for kind in ('continuous', 'duplicate', 'reverse', 'covered', 'fragmented'):
            with self.subTest(kind=kind):
                saved, current, record, kwargs = transition_pair(kind)
                before = asdict(record)
                result = self.produce(saved, current, (record,), kwargs)
                owner = elevation_identity('corner_brace', current.corner_braces[0])
                self.assertEqual(owner, dict(result.source_elevation_bindings)[record.identity])
                state = MemberElevations(); state.records[record.identity] = record
                state.reconcile(result, rebuilt=True)
                self.assertEqual(replace(record, identity=owner), state.records[owner])
                self.assertEqual(owner, state.source_bindings[record.identity])
                self.assertEqual(1375, state.reading('corner_brace', 'CB1').value_mm)
                self.assertEqual(1375,result.elevation_context.reading('corner_brace',result.corner_braces[0]).value_mm)
                self.assertEqual(before, asdict(record))

    def test_local_dict_alias_is_not_a_producer_binding_and_never_discards_original_record(self):
        saved, current, record, kwargs = transition_pair()
        owner = elevation_identity('corner_brace', current.corner_braces[0])
        state = MemberElevations(); state.records[record.identity] = record
        state.source_bindings[record.identity] = owner
        state.reconcile(current)
        self.assertEqual(record, state.records[record.identity])
        self.assertNotIn(record.identity, state.source_bindings)
        self.assertTrue(state.reading('corner_brace', 'CB1').requires_review)
        self.assertEqual([asdict(record)], state.to_data()['assignments'])
        state.initialize_fresh_subjects()
        self.assertNotIn(owner, state.records)

    def test_missing_trace_cross_operation_authority_role_root_and_relationship_fail_closed(self):
        saved, current, record, kwargs = transition_pair()
        body = current.corner_braces[0].body_geometry_evidence
        view = kwargs['_current_views'][0]
        rel = current.corner_braces[0].relationship_assessment
        cases = [
            (current, {**kwargs, '_current_views': ()}),
            (current, {**kwargs, '_operation': object()}),
            (current, {**kwargs, '_current_views': (replace(view, body_role='other'),)}),
            (current, {**kwargs, '_current_views': (replace(view, context=replace(view.context, authority='unknown')),)}),
            (replace(current, corner_braces=(replace(current.corner_braces[0],
                body_geometry_evidence=replace(body, group_key='corner_brace:OTHER')),)), kwargs),
            (replace(current, corner_braces=(replace(current.corner_braces[0],
                relationship_assessment=replace(rel, strut_source_handles=('OTHER',))),)), kwargs),
            (replace(current, struts=()), kwargs),
            (replace(current, corner_braces=()), kwargs),
        ]
        for result, proof in cases:
            with self.subTest(proof=proof.keys()):
                produced = self.produce(saved, result, (record,), proof)
                self.assertNotIn(record.identity, dict(produced.source_elevation_bindings))
                state = MemberElevations(); state.records[record.identity] = record
                state.reconcile(produced)
                self.assertEqual(record, state.records[record.identity])
                self.assertTrue(state.missing())
                self.assertEqual([asdict(record)], state.to_data()['assignments'])

    def test_ambiguous_one_to_many_and_many_to_one_never_pop_or_choose_first(self):
        saved, current, record, kwargs = transition_pair()
        two = replace(current, corner_braces=(*current.corner_braces, replace(current.corner_braces[0], id='CB2')))
        self.assertNotIn(record.identity, dict(self.produce(saved, two, (record,), kwargs).source_elevation_bindings))
        old2 = replace(saved.corner_braces[0], id='CB2',
            body_geometry_evidence=replace(saved.corner_braces[0].body_geometry_evidence, signature='second-old'))
        record2 = replace(record, identity=elevation_identity('corner_brace', old2))
        old_view = kwargs['_saved_views'][0]
        view2 = replace(old_view, body=old2.body_geometry_evidence,
            relationships=(replace(old_view.relationships[0], body_signature='second-old'),),
            computation=replace(old_view.computation, bodies=tuple(
                old2.body_geometry_evidence if b is old_view.body else b for b in old_view.computation.bodies)))
        result = self.produce(replace(saved, corner_braces=(*saved.corner_braces, old2)), current,
            (record, record2), {**kwargs, '_saved_views': (old_view, view2)})
        self.assertNotIn(record.identity, dict(result.source_elevation_bindings))
        self.assertNotIn(record2.identity, dict(result.source_elevation_bindings))
        state = MemberElevations(); state.records = {r.identity: r for r in (record, record2)}
        state.reconcile(result)
        self.assertEqual({r.identity: r for r in (record, record2)}, state.records)

    def test_same_identity_collision_preserves_corner_record_but_other_roles_keep_legacy_policy(self):
        saved, _, record, _ = transition_pair()
        state = MemberElevations(); state.records[record.identity] = record
        state.reconcile(replace(saved, corner_braces=(*saved.corner_braces, replace(saved.corner_braces[0], id='CB2'))))
        self.assertEqual(record, state.records[record.identity])
        self.assertTrue(state.reading('corner_brace', 'CB1').requires_review)
        self.assertEqual([asdict(record)], state.to_data()['assignments'])

    def test_unmapped_record_does_not_disable_independent_unique_owner_in_same_root(self):
        saved,current,record,kwargs=transition_pair()
        orphan=replace(record,identity='["corner_brace:T1","missing-body"]',value_mm=999)
        result=self.produce(saved,current,(record,orphan),kwargs)
        state=MemberElevations();state.records={r.identity:r for r in (record,orphan)}
        state.reconcile(result)
        self.assertEqual(1375,state.reading('corner_brace','CB1').value_mm)
        self.assertEqual(orphan,state.records[orphan.identity])
        self.assertTrue(state.missing())

    def test_staged_input_records_and_result_are_not_mutated_or_given_views(self):
        saved, current, record, kwargs = transition_pair()
        before = current.to_debug_dict(), asdict(record)
        produced = self.produce(saved, current, (record,), kwargs)
        self.assertEqual(before, (current.to_debug_dict(), asdict(record)))
        self.assertNotEqual(current.source_elevation_bindings, produced.source_elevation_bindings)
        self.assertEqual(current.to_debug_dict().keys(), produced.to_debug_dict().keys())
        self.assertTrue({'_operation', '_saved_views', '_current_views', 'alias_registry'}.isdisjoint(produced.to_debug_dict()))
