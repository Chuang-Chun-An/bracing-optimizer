"""Unconnected finite terminal/ownership adapter, using portable geometry only."""
from dataclasses import FrozenInstanceError, replace
import unittest
from unittest.mock import patch
import dataclasses
import gzip
import json
from pathlib import Path

from dxf_import.corner_brace_recognition import (
    _build_canonical_geometry, _canonical_finite_ownership,
)
from dxf_import.corner_brace_visible_support import _supports_for_lines, _partition_selected_supports
from dxf_import.corner_brace_end_plate_geometry import build_finite_source_graph, point_on_segment
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _corner_brace_finite_core_from_group
from tests.test_corner_brace_visible_support_geometry import scoped_group

T=GeometryTolerances()
RAILS=(((0.,0.),(1500.,0.)),((0.,300.),(1500.,300.)))
RECT=(*RAILS,((0.,0.),(0.,300.)),((1500.,0.),(1500.,300.)))

def _legacy_ownership_projection(assessment):
    """Physical engineering proof, independent of operation-local ID spelling.

    Root-track projections are covered by the separate exact pair ledger. Here
    all source coverage, anchored contours, continuation, competitors, failed
    subsidiary tests and indexed decomposition remain present.
    """
    sources={s.id:s.line for s in assessment.sources}
    tracks={}
    for body in assessment.body_support:
        for member in body.members:
            if member.reason=='selected_track':
                tracks.setdefault(member.track_id,set()).add(member.line)
    def ordered(values):return sorted(values,key=lambda v:json.dumps(v,sort_keys=True))
    def signature(v):return v.split(':',1)[1].lower()
    def line(v):return [list(p) for p in v]
    def walk(v,field=''):
        if field in ('signature','body_signature','host_signature'):
            return signature(v)
        if field in ('segment_id','rail_segment_id'):
            return line(sources[v])
        if field=='track_id':
            return ordered(line(s) for s in tracks[v])
        if field in ('supporting_segment_ids','outline_segment_ids'):
            return ordered(line(sources[i]) for i in v)
        if field=='body_signatures' or field=='suppressed_body_signatures':
            return sorted(signature(i) for i in v)
        if field=='body_representatives':return sorted([signature(a),signature(b)] for a,b in v)
        if field=='decomposition':return sorted([signature(a),b] for a,b in v)
        if field=='sources':return ordered({'line':line(s.line),'source_handle':s.source_handle} for s in v)
        if field=='retained_bodies':
            return ordered({'signature':signature(b.signature),'midline':line(b.midline),'width':b.rail_separation_mm,
                'direction':list(b.canonical_direction),'normal':list(b.canonical_normal),
                'selected_physical_supports':ordered(ordered(line(f.line) for f in t.fragments) for t in b.rail_tracks)} for b in v)
        if dataclasses.is_dataclass(v):return {f.name:walk(getattr(v,f.name),f.name) for f in dataclasses.fields(v)}
        if isinstance(v,tuple):
            rows=[walk(x) for x in v]
            return ordered(rows) if field in ('members','junctions','outside_support','competitors') else rows
        return v
    return walk(assessment)

def ownership_projection(assessment,provenance=None,*,computation=None):
    projection=_legacy_ownership_projection(assessment)
    if provenance is None:return projection
    from tests.corner_brace_physical_proof import physical_proof_projection
    return physical_proof_projection(projection,provenance,assessment=assessment,computation=computation)

def ownership_expected_projection(expected,provenance):
    from tests.corner_brace_physical_proof import physical_proof_projection
    return physical_proof_projection(expected,provenance)

def _encoded(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'))

def _assert_projection_subset(test,expected,actual,label):
    expected_rows={_encoded(value) for value in expected}
    actual_rows={_encoded(value) for value in actual}
    test.assertTrue(expected_rows<=actual_rows,label)

def _assert_b1_ownership_superset(test,expected,actual,root):
    """Preserve every old proof while admitting B1-only body competitors."""

    for field in ('root','role','scope','original_raw_fragments','block_provenance'):
        test.assertEqual(expected[field],actual[field],(root,field))
    test.assertTrue(
        set(expected['finite_evidence_table'])<=set(actual['finite_evidence_table']),
        (root,'finite_evidence_table'),
    )
    for key,value in expected['finite_evidence_table'].items():
        test.assertEqual(value,actual['finite_evidence_table'][key],(root,key))

    before=expected['proof'];after=actual['proof']
    for field in (
        'group_key','source_handles','sources','contour_count',
        'coordinate_ambiguity','suppressed_body_signatures',
    ):
        test.assertEqual(before[field],after[field],(root,field))
    for field in ('outlines','body_representatives','retained_bodies'):
        _assert_projection_subset(test,before[field],after[field],(root,field))

    after_support={row['body_signature']:row for row in after['body_support']}
    test.assertTrue(
        {row['body_signature'] for row in before['body_support']}<=set(after_support),
        (root,'body_support identities'),
    )
    for old in before['body_support']:
        new=after_support[old['body_signature']]
        test.assertEqual(old['members'],new['members'],(root,old['body_signature'],'members'))
        test.assertEqual(
            old['missing_segment_ids'],new['missing_segment_ids'],
            (root,old['body_signature'],'missing_segment_ids'),
        )
        _assert_projection_subset(
            test,old['competitors'],new['competitors'],
            (root,old['body_signature'],'competitors'),
        )

    for old in before['subsidiary_assessments']:
        matches=[
            new for new in after['subsidiary_assessments']
            if new['body_signature']==old['body_signature']
            and new['supporting_segment_ids']==old['supporting_segment_ids']
        ]
        test.assertTrue(matches,(root,'subsidiary',old['body_signature']))
        test.assertTrue(
            any(
                {_encoded(value) for value in old['counter_evidence']}
                <= {_encoded(value) for value in new['counter_evidence']}
                for new in matches
            ),
            (root,'subsidiary counter evidence',old['body_signature']),
        )

    unmatched=list(after['components'])
    for old in before['components']:
        candidates=[
            new for new in unmatched
            if old['status']==new['status']
            and old['reasons']==new['reasons']
            and old['decomposition']==new['decomposition']
            and set(old['body_signatures'])<=set(new['body_signatures'])
        ]
        test.assertTrue(candidates,(root,'component',old['body_signatures']))
        unmatched.remove(candidates[0])

def core(lines):
    supports=_supports_for_lines(lines)
    geometry=_build_canonical_geometry('corner_brace:SYN',('SYN',),supports,T)
    return _canonical_finite_ownership(geometry,supports,T)

def selected_part(body,lo,hi,suffix):
    tracks=[]
    for track in body.rail_tracks:
        fragments=tuple(replace(f,id=f.id+suffix,line=((lo,f.line[0][1]),(hi,f.line[1][1])),interval=(lo,hi)) for f in track.fragments)
        tracks.append(replace(track,id=track.id+suffix,fragments=fragments,
            supporting_line=((lo,track.supporting_line[0][1]),(hi,track.supporting_line[1][1])),merged_intervals=((lo,hi),)))
    return replace(body,signature=body.signature+suffix,rail_tracks=tuple(tracks),
        fragments=tuple(f for t in tracks for f in t.fragments),selected_track_ids=tuple(t.id for t in tracks),
        supporting_line_ids=tuple(t.id for t in tracks),midline=((lo,150.),(hi,150.)),
        merged_source_intervals=(((lo,hi),),((lo,hi),)))

class FiniteTerminalAdapterTests(unittest.TestCase):
    def test_two_finite_contacts_define_cuts_without_truncating_carriers(self):
        lines=(*RAILS,((0.,-100.),(0.,400.)),((1500.,-100.),(1500.,400.)))
        result=core(lines)
        self.assertEqual(1,len(result.bodies))
        self.assertEqual((((0.,0.),(0.,300.)),((1500.,0.),(1500.,300.))),result.bodies[0].terminal_plate_evidence)
        self.assertTrue(set(lines).issubset({s.line for s in result.sources}))
        for _,cuts in result.terminal_cuts:
            for cut in cuts:
                self.assertTrue(all(point_on_segment(p,cut.carrier) for p in cut.cut))

    def test_covered_endpoints_are_trace_only_not_graph_nodes_or_extra_plates(self):
        lines=(*RAILS,((0.,-100.),(0.,400.)),((1500.,0.),(1500.,300.)))
        a=core(lines);b=core((*lines,((0.,75.),(0.,225.)),((0.,0.),(0.,300.))))
        self.assertEqual(a.sources,b.sources)
        self.assertEqual(a.bodies,b.bodies)
        graph=build_finite_source_graph(b.sources)
        self.assertNotIn((0.,75.),graph.nodes)
        self.assertNotIn((0.,225.),graph.nodes)
        self.assertIn((0.,0.),graph.nodes)
        self.assertIn((0.,300.),graph.nodes)

    def test_one_contact_and_infinite_extension_do_not_create_terminal(self):
        for extra in ((((0.,0.),(0.,100.)),),(((-10.,0.),(-10.,300.)),),
                      (((0.,0.),(0.,100.)),((0.,200.),(0.,300.))),()):
            result=core((*RAILS,*extra))
            self.assertEqual(1,len(result.bodies))
            self.assertEqual((),result.bodies[0].terminal_plate_evidence)

    def test_visible_T_is_independent_of_fragment_endpoint_and_covered_short(self):
        support=(((0.,0.),(600.,0.)),((300.,0.),(300.,100.)))
        variants=(support,(*support,((200.,0.),(400.,0.))),
            (((0.,0.),(300.,0.)),((300.,0.),(600.,0.)),support[1]))
        graphs=[build_finite_source_graph(core(lines).sources) for lines in variants]
        self.assertTrue(all(g==graphs[0] for g in graphs))
        self.assertIn((300.,0.),graphs[0].nodes)

    def test_disjoint_selected_intervals_do_not_conflict_by_carrier_id(self):
        supports=_supports_for_lines(RAILS)
        geometry=_build_canonical_geometry('corner_brace:SYN',('SYN',),supports,T)
        base,=geometry.bodies
        geometry=replace(geometry,bodies=(selected_part(base,0.,400.,'a'),selected_part(base,600.,1500.,'b')))
        result=_canonical_finite_ownership(geometry,supports,T)
        a,b=result.bodies
        self.assertTrue({f.id for f in a.fragments}.isdisjoint({f.id for f in b.fragments}))
        self.assertEqual(2,len(result.selected_bodies))
        self.assertFalse(result.ambiguous)
        self.assertTrue(any(s.line==((400.,0.),(600.,0.)) for s in result.sources))

    def test_different_ids_with_true_shared_finite_support_keep_counter_evidence(self):
        supports=_supports_for_lines(RAILS)
        geometry=_build_canonical_geometry('corner_brace:SYN',('SYN',),supports,T)
        base,=geometry.bodies
        geometry=replace(geometry,bodies=(selected_part(base,0.,900.,'a'),selected_part(base,600.,1500.,'b')))
        result=_canonical_finite_ownership(geometry,supports,T)
        a,b=result.bodies
        self.assertTrue({f.id for f in a.fragments}&{f.id for f in b.fragments})
        self.assertTrue(any(s.competitors for s in result.assessment.body_support))

    def test_trace_selected_and_outline_ids_resolve_and_scope_is_not_inferred(self):
        group,contexts=scoped_group((*RECT,((0.,75.),(0.,225.))))
        payload,reasons=_corner_brace_finite_core_from_group(group,contexts,T)
        self.assertEqual((),reasons)
        bundle,result=payload
        byid={s.id:s for s in result.sources}
        for body in result.bodies:
            for f in body.fragments:
                self.assertEqual(f.line,byid[f.id].line)
        for outline in result.assessment.outlines:
            self.assertTrue(all(i in byid for edge in outline.contour.edge_support for i in edge.segment_ids))
        for piece in result.pieces:
            for atom in piece.coverage:
                self.assertTrue(atom.raw_indices)
                self.assertTrue(all(i<len(bundle.raw) for i in atom.raw_indices))
        missing,reasons=_corner_brace_finite_core_from_group(group,None,T)
        self.assertIsNone(missing)
        self.assertTrue(reasons)
        with self.assertRaises(FrozenInstanceError):
            result.sources=()

    def test_missing_source_mapping_and_unexpected_resolver_errors_propagate(self):
        supports=_supports_for_lines(RAILS)
        with self.assertRaises(AssertionError):
            _partition_selected_supports(supports,(((2000.,0.),(2500.,0.)),))
        with patch('dxf_import.corner_brace_end_plate_ownership.classify_corner_brace_end_plates',side_effect=RuntimeError('probe')):
            with self.assertRaisesRegex(RuntimeError,'probe'):
                core(RECT)


class PortableOwnershipOracleTests(unittest.TestCase):
    def test_all_149_complete_physical_ownership_proofs_and_special_roots(self):
        fixtures=Path(__file__).parent/'fixtures/corner_brace_visible_support'
        with gzip.open(fixtures/'roots.json.gz','rt',encoding='utf8') as f:roots=json.load(f)
        with gzip.open(fixtures/'ownership-projection-v1.json.gz','rt',encoding='utf8') as f:expected=json.load(f)['roots']
        with gzip.open(fixtures/'proof-provenance-v1.json.gz','rt',encoding='utf8') as f:provenance=json.load(f)['roots']
        self.assertEqual(149,len(roots))
        self.assertEqual(67,sum(r['actual_scope_proved'] for r in roots))
        self.assertEqual(82,sum(not r['actual_scope_proved'] for r in roots))
        delta_roots=[]
        for r in roots:
            supports=_supports_for_lines(tuple(tuple(tuple(p) for p in line) for line in r['canonical_lines']))
            geometry=_build_canonical_geometry(r['root'],tuple(r['handles']),supports,T)
            result=_canonical_finite_ownership(geometry,supports,T)
            before=ownership_expected_projection(expected[r['root']],provenance[r['root']])
            after=ownership_projection(result.assessment,provenance[r['root']],computation=result)
            if before!=after:
                delta_roots.append(r['root'])
                _assert_b1_ownership_superset(self,before,after,r['root'])
            if r['root'] in ('corner_brace:178D','corner_brace:18AF','corner_brace:19D4'):
                count={'corner_brace:178D':43,'corner_brace:18AF':29,'corner_brace:19D4':25}[r['root']]
                self.assertEqual(count,len(result.bodies))
                self.assertEqual(count,len(result.assessment.retained_bodies))
                self.assertTrue(all(c.status=='unproved' for c in result.assessment.components))
                self.assertTrue(result.ambiguous)
                self.assertEqual((),result.selected_bodies)
        self.assertEqual([
            'corner_brace:15A5','corner_brace:178D','corner_brace:181D',
            'corner_brace:18AD','corner_brace:18AF','corner_brace:18B1',
            'corner_brace:1941','corner_brace:19D1','corner_brace:19D3',
            'corner_brace:19D5','corner_brace:19D6','corner_brace:19D7',
        ],delta_roots)

if __name__=='__main__':unittest.main()
