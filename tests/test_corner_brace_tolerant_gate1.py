"""Gate 1: candidate proof never enables recognition or reassigns manual data."""
from dataclasses import FrozenInstanceError, replace
from fractions import Fraction as F
from itertools import permutations
import gc
import unittest
from unittest.mock import patch
import weakref

from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
from dxf_import.corner_brace_scope import (
    _assess_corner_brace_scope, _produce_tolerant_corner_brace_scope,
)
from dxf_import.corner_brace_recognition import _build_canonical_geometry
from dxf_import.models import GeometryTolerances
from tests.test_corner_brace_tolerant_support import projection, sources

EPS=F('1e-10')

def styled_group(*, unabsorbed=False):
    lines=(((0.,0.),(600.,0.)),((100.,5e-11),(500.,5e-11)),
           ((0.,300.),(600.,300.)))
    group,contexts,_=sources(lines)
    primitive=group.primitives[1 if not unabsorbed else 2]
    style=dict(primitive.scope_evidence.style)
    style.update(linetype='ARBITRARY_RESOLVED_STYLE',pattern='(4.0, 2.0)')
    primitive.scope_evidence=replace(primitive.scope_evidence,style=tuple(sorted(style.items())))
    return group,contexts

class CandidateScopeTests(unittest.TestCase):
    def produce(self, group, contexts, owner):
        return _produce_tolerant_corner_brace_scope(group,contexts,owner=owner,epsilon_mm=EPS)

    def test_resolved_style_absorbed_by_geometry_but_original_decision_not_rewritten(self):
        group,contexts=styled_group()
        old=_assess_corner_brace_scope(group.key,tuple(sorted(group.handles)),
                                      tuple(p.scope_evidence for p in group.primitives),contexts)
        self.assertFalse(old.proved)
        with _CornerBraceReplayOperation(source_fingerprint='fixture-F') as owner:
            proof,p,reasons=self.produce(group,contexts,owner)
            self.assertEqual((),reasons)
            self.assertEqual(old,proof.original)
            self.assertEqual(contexts[0],proof.context)
            self.assertTrue(proof.valid_for(owner))
            self.assertFalse(hasattr(proof,'proved'))
            self.assertEqual(2,len(proof.groups))
            self.assertEqual(1,len(proof.common_styles))
            self.assertEqual(3,sum(len(indices) for _,indices in proof.groups))
            self.assertEqual(1,len(_build_canonical_geometry(group.key,tuple(group.handles),p.supports,GeometryTolerances()).bodies))
        self.assertFalse(proof.valid_for(owner))

    def test_unabsorbed_style_on_independent_support_keeps_full_root(self):
        group,contexts=styled_group(unabsorbed=True)
        with _CornerBraceReplayOperation(source_fingerprint='fixture-F') as owner:
            proof,p,reasons=self.produce(group,contexts,owner)
        self.assertIsNotNone(proof)
        self.assertIsNotNone(p)
        self.assertEqual((), reasons)
        self.assertEqual((), proof.common_styles)
        self.assertEqual(2, len(p.supports))
        self.assertEqual(3, sum(len(indices) for _, indices in proof.groups))

    def test_multiple_resolved_styles_need_no_linetype_name_priority(self):
        group,contexts=styled_group()
        for primitive in group.primitives:
            style=dict(primitive.scope_evidence.style)
            if style['pattern']=='()':style['linetype']='A_DIFFERENT_RESOLVED_NAME'
            primitive.scope_evidence=replace(primitive.scope_evidence,style=tuple(sorted(style.items())))
        with _CornerBraceReplayOperation(source_fingerprint='fixture-F') as owner:
            proof,p,reasons=self.produce(group,contexts,owner)
            self.assertEqual((),reasons)
            self.assertEqual('A_DIFFERENT_RESOLVED_NAME',dict(proof.common_styles[0])['linetype'])

    def test_known_protection_preserves_geometry_but_unknown_scope_cannot_supply_proof(self):
        group,contexts=styled_group();context=contexts[0]
        known = [replace(context,authority='protected',protected_references=(('manual',group.key),)),
                 replace(context,activity='excluded')]
        cases=[replace(context,activity='pending'),
               replace(context,authority='unknown'),replace(context,target_owners=(group.key,)),
               replace(context,elevation_status='pending'),replace(context,elevation_owner=None)]
        with _CornerBraceReplayOperation(source_fingerprint='fixture-F') as owner:
            for current in known:
                proof,p,reasons=self.produce(group,(current,),owner)
                self.assertEqual((), reasons)
                self.assertIsNotNone(p)
                self.assertEqual(current, proof.context)
                self.assertFalse(proof.original.proved)
                self.assertTrue(proof.original.adoption_reasons)
            for context in cases:
                with self.subTest(context=context):
                    proof,p,reasons=self.produce(group,(context,),owner)
                    self.assertIsNone(proof);self.assertIsNone(p);self.assertTrue(reasons)

    def test_wrong_root_missing_handles_or_invalid_tiny_edges_fail_before_filtering(self):
        for kind in ('root','handles','tiny','zero'):
            group,contexts=styled_group()
            if kind=='root':group.key='corner_brace:OTHER'
            elif kind=='handles':group.handles.add('UNMAPPED')
            else:group.primitives[0].points=[(0.,0.),(0. if kind=='zero' else 5e-10,0.)]
            with self.subTest(kind=kind),_CornerBraceReplayOperation(source_fingerprint='F') as owner:
                proof,p,reasons=self.produce(group,contexts,owner)
                self.assertIsNone(proof);self.assertIsNone(p);self.assertTrue(reasons)

    def test_owner_token_fingerprint_and_immutability(self):
        group,contexts=styled_group()
        first=_CornerBraceReplayOperation(source_fingerprint='F')
        proof,_,reasons=self.produce(group,contexts,first)
        self.assertIsNone(proof)
        with first:
            proof,p,reasons=self.produce(group,contexts,first)
            self.assertEqual((),reasons)
            with _CornerBraceReplayOperation(source_fingerprint='F') as other:
                self.assertFalse(proof.valid_for(other))
            self.assertFalse(replace(proof,source_fingerprint='OTHER').valid_for(first))
            with self.assertRaises(FrozenInstanceError):proof.common_styles=()
            with self.assertRaises(TypeError):replace(proof,groups=[])
        self.assertFalse(proof.valid_for(first))
        reference=weakref.ref(proof);del proof;gc.collect();self.assertIsNone(reference())

    def test_new_producer_is_not_called_by_existing_formal_builder(self):
        from dxf_import.recognition import _corner_brace_visible_support_from_group
        group,contexts=styled_group()
        with patch('dxf_import.corner_brace_scope._produce_tolerant_corner_brace_scope',side_effect=AssertionError('activation')) as producer:
            bundle,reasons=_corner_brace_visible_support_from_group(group,contexts)
        producer.assert_not_called();self.assertIsNone(bundle);self.assertTrue(reasons)

    def test_failures_propagate_and_original_source_facts_survive(self):
        group,contexts=styled_group()
        before=tuple((tuple(p.points),p.scope_evidence) for p in group.primitives)
        owner=_CornerBraceReplayOperation(source_fingerprint='F')
        with self.assertRaisesRegex(RuntimeError,'injected'),owner:
            with patch('dxf_import.corner_brace_visible_support._union_supports',side_effect=RuntimeError('injected')):
                self.produce(group,contexts,owner)
        self.assertFalse(owner.active)
        self.assertEqual(before,tuple((tuple(p.points),p.scope_evidence) for p in group.primitives))

class FiniteConsumerWitnessTests(unittest.TestCase):
    def test_full_carrier_query_preserves_separated_raw_authority(self):
        p=projection((((0.,0.),(1000.,0.)),((0.,5e-11),(400.,5e-11)),((600.,5e-11),(1000.,5e-11))))
        index,=p.representative_indices;s=p.exact_supports[index]
        full=p.trace_interval(index,s.start,s.end)
        byraw={w.raw_index:w for w in full}
        self.assertEqual((F(0),F(2,5)),byraw[1].query_overlap)
        self.assertEqual((F(3,5),F(1)),byraw[2].query_overlap)
        middle=p.trace_interval(index,F(450),F(550))
        self.assertEqual([0],[w.raw_index for w in middle])
        self.assertEqual((F(0),F(1)),byraw[0].original_parameters)

    def test_reverse_raw_parameters_and_endpoints_do_not_expand(self):
        p=projection((((0.,0.),(1000.,0.)),((600.,5e-11),(200.,5e-11))))
        index,=p.representative_indices
        witnesses=p.trace_interval(index,F(0),F(1000))
        w=next(w for w in witnesses if w.raw_index==1)
        self.assertEqual((F(3,5),F(1,5)),w.original_parameters)
        self.assertEqual((F(1,5),F(3,5)),w.query_overlap)
        self.assertEqual(((600.,5e-11),(200.,5e-11)),p.raw[1].line)
        with self.assertRaises(FrozenInstanceError):w.raw_index=3


class AutomaticVersusManualContractTests(unittest.TestCase):
    def test_gate1_failure_at_each_private_stage_preserves_live_workflow_and_expires_owner(self):
        from contextlib import ExitStack
        from tests.test_corner_brace_replay_trace import importer_fixture
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
        import dxf_import.corner_brace_recognition as core
        original=_CornerBraceRecognitionOperation.candidates
        for failure in ('normalizer','core','terminal','ownership','consumer'):
            session,_,roles=importer_fixture();before=dict(session.__dict__);owners=[]
            def observe(operation,group,tolerances,**kwargs):
                normal=original(operation,group,tolerances,**kwargs)
                owners.append(operation.owner)
                with ExitStack() as stack:
                    target={
                        'normalizer':'dxf_import.corner_brace_visible_support._project_tolerant_supports',
                        'core':'dxf_import.corner_brace_recognition._build_canonical_geometry',
                        'terminal':'dxf_import.corner_brace_recognition._canonical_terminal_cuts',
                        'ownership':'dxf_import.corner_brace_end_plate_ownership.classify_corner_brace_end_plates',
                        'consumer':'dxf_import.corner_brace_visible_support._TolerantSupportProjection.trace_interval',
                    }[failure]
                    stack.enter_context(patch(target,side_effect=RuntimeError('gate1-'+failure)))
                    proof,p,reasons=_produce_tolerant_corner_brace_scope(
                        group,operation.contexts,owner=operation.owner,epsilon_mm=EPS)
                    self.assertEqual((),reasons)
                    geometry=core._build_canonical_geometry(group.key,tuple(sorted(group.handles)),p.supports,tolerances)
                    core._canonical_finite_ownership(geometry,p.supports,tolerances)
                    for i in p.representative_indices:
                        s=p.exact_supports[i];p.trace_interval(i,s.start,s.end)
                return normal
            with self.subTest(stage=failure),patch.object(_CornerBraceRecognitionOperation,'candidates',observe):
                with self.assertRaisesRegex(RuntimeError,'gate1-'+failure):
                    session._recognize_staged((),layer_roles=roles)
            self.assertEqual(before,session.__dict__)
            self.assertTrue(owners)
            self.assertTrue(all(not owner.active and not owner._views for owner in owners))

    def test_disappeared_automatic_body_does_not_delete_its_manual_reference(self):
        from dataclasses import asdict
        from tests.test_corner_brace_replay_trace import ReplayTraceConsumerTests
        from dxf_import.source_exclusion import replay_manual_overrides
        fixture=ReplayTraceConsumerTests()
        with _CornerBraceReplayOperation(source_fingerprint='F'*64) as owner:
            saved,current,override,group,context=fixture.replay_fixture(owner)
            before=asdict(override)
            proof,p,reasons=_produce_tolerant_corner_brace_scope(
                group,(context,),owner=owner,epsilon_mm=EPS)
            self.assertEqual((), reasons)
            self.assertIsNotNone(p)
            self.assertEqual(context, proof.context)
            self.assertFalse(proof.original.proved)
            self.assertIn('protected_authority',proof.original.adoption_reasons)
            changed=replace(current,corner_brace_body_evidence=(),
                            corner_brace_relationship_assessments=())
            with patch('dxf_import.corner_brace_repair.apply_corner_brace_repair') as apply:
                replayed,report=replay_manual_overrides(changed,(override,),
                    _saved_result=saved,_saved_views=owner.snapshot(),
                    _current_views=owner.snapshot(),_operation=owner)
            apply.assert_not_called()
            self.assertTrue(report.needs_review)
            self.assertEqual((override,),replayed.pending_manual_overrides)
            self.assertIs(override,replayed.pending_manual_overrides[0])
            self.assertEqual(before,asdict(replayed.pending_manual_overrides[0]))
            self.assertFalse(replayed.can_import)

    def test_disappeared_elevation_target_keeps_value_status_and_blocks_completion(self):
        from tests.test_corner_brace_elevation_transition import transition_pair
        from dxf_import.corner_brace_elevation import _produce_corner_brace_elevation_bindings
        from dxf_import.member_elevations import MemberElevations
        saved,current,record,kwargs=transition_pair()
        changed=replace(current,corner_braces=(),corner_brace_body_evidence=(),
                        corner_brace_relationship_assessments=())
        result=_produce_corner_brace_elevation_bindings(changed,(record,),
                                                       _saved_result=saved,**kwargs)
        state=MemberElevations();state.records[record.identity]=record
        state.reconcile(result)
        self.assertEqual(record,state.records[record.identity])
        self.assertEqual(1375,state.records[record.identity].value_mm)
        self.assertTrue(state.missing())
        self.assertNotIn(record.identity,dict(result.source_elevation_bindings))

    def test_invalid_or_nonretained_queries_reject_instead_of_nearest_match(self):
        p=projection((((0.,0.),(1000.,0.)),((200.,5e-11),(600.,5e-11))))
        index,=p.representative_indices
        for start,end in ((F(-1),F(100)),(F(1),F(1001)),(F(1),F(1)),(1.,100.)):
            with self.subTest(start=start,end=end),self.assertRaises(ValueError):p.trace_interval(index,start,end)
        alias=next(a.support_index for a in p.direct_aliases if a.support_index!=a.representative_index)
        with self.assertRaises(ValueError):p.trace_interval(alias,F(0),F(1))

if __name__=='__main__':unittest.main()
