"""Test-only namespace projection from existing exact source/provenance maps.

No product evidence is edited. ID lookup precedes physical comparison. Hashes
are table references only: the returned full evidence table is also compared.
"""
from fractions import Fraction
import hashlib
import json
import struct

from dxf_import.corner_brace_visible_support import _exact_interval, _supports_for_lines


def _line(value):return tuple(tuple(float(v) for v in p) for p in value)
def _plain(value):
    if isinstance(value,Fraction):return str(value)
    if isinstance(value,(tuple,list)):return [_plain(v) for v in value]
    if isinstance(value,dict):return {k:_plain(v) for k,v in value.items()}
    return value
def _encoded(value):return json.dumps(_plain(value),ensure_ascii=False,sort_keys=True,separators=(',',':'))
def _ordered(values):return sorted(values,key=_encoded)
def _bits(value):return [[struct.pack('>d',v).hex() for v in p] for p in value]


class _ProofNamespace:
    def __init__(self,provenance,sources,bodies):
        self.data=provenance
        self.root=provenance['root']
        self.raw=provenance['originals']
        self.supports=_supports_for_lines(tuple(_line(r['line']) for r in self.raw))
        self.sources={s['id']:s for s in sources}
        assert len(self.sources)==len(sources),'Source namespace is not unique'
        assert len({r['id'] for r in self.raw})==len(self.raw),'Original fragment IDs are not unique within root'
        self.bodies=bodies
        self.table={}
        self.source_records={}
        expected=_supports_for_lines(tuple(_line(v) for v in provenance['computation_lines']))
        assert tuple(s.geometry_key for s in expected)==tuple(s.geometry_key for s in self.supports),'Raw finite union changed'
        for source in sources:
            assert source['source_handle'] in provenance['root_handles'],'Source belongs to another owner/root'
            self.source(_line(source['line']))

    def intern(self,record):
        record=_plain(record)
        key=hashlib.sha256(_encoded(record).encode()).hexdigest()
        assert key not in self.table or self.table[key]==record
        self.table[key]=record
        return key

    def source(self,value):
        key,lo,hi=_exact_interval(value)
        cache=(key,lo,hi)
        if cache in self.source_records:return self.source_records[cache]
        matches=[s for s in self.supports if s.line_key==key and s.start<=lo<hi<=s.end]
        assert len(matches)==1,'No unique exact supporting line/finite raw coverage'
        support=matches[0]
        atoms=[]
        for atom in support.atoms:
            a,b=max(lo,atom.start),min(hi,atom.end)
            if a<b:
                originals=[]
                for i in atom.raw_indices:
                    r=self.raw[i];rk,ra,rb=_exact_interval(_line(r['line']))
                    assert rk==key and ra<=a<b<=rb,'Short fragment authority enlarged'
                    originals.append(dict(r,endpoint_bits=_bits(_line(r['line']))))
                atoms.append({'interval':(a,b),'original_fragments':originals})
        assert atoms and atoms[0]['interval'][0]==lo and atoms[-1]['interval'][1]==hi
        assert all(a['interval'][1]==b['interval'][0] for a,b in zip(atoms,atoms[1:]))
        record={'root':self.root,'role':'corner_brace','supporting_line':key,'finite_interval':(lo,hi),
            'finite_endpoints':value,'atomic_coverage':atoms}
        ref=self.intern(record)
        self.source_records[cache]=ref
        return ref

    def source_reference(self,value,usage,parent=None):
        # Opaque strings resolve only through this proof's source table. Already
        # projected legacy endpoints resolve via exact raw interval coverage.
        if isinstance(value,str):
            assert value in self.sources,'Unknown source ID; cannot normalize'
            value=_line(self.sources[value]['line'])
        else:value=_line(value)
        reference={'source_ref':self.source(value),'usage':usage}
        if parent and ('line' in parent or 'point' in parent):
            points=_line(parent['line']) if 'line' in parent else (tuple(parent['point']),)*2
            # Graph nodes may use the existing numerical closure representation.
            # Preserve those exact binary64 points separately. Their association
            # comes from the product ID, never proximity/collinearity guessing.
            a,b=(tuple(Fraction(v) for v in p) for p in value)
            delta=tuple(y-x for x,y in zip(a,b));sq=sum(v*v for v in delta)
            parameters=[sum((Fraction(v)-x)*d for v,x,d in zip(p,a,delta))/sq for p in points]
            lo=max(Fraction(0),min(parameters));hi=min(Fraction(1),max(parameters))
            _,start,end=_exact_interval(value)
            low,high=start+lo*(end-start),start+hi*(end-start)
            source=self.table[reference['source_ref']]
            used=[]
            for atom in source['atomic_coverage']:
                x,y=map(Fraction,atom['interval']);left,right=max(x,low),min(y,high)
                if left<right or left==right==low==high:
                    used.append({'interval':(left,right),'original_fragments':atom['original_fragments']})
            reference.update(usage_binary64_points=_bits(points),finite_source_parameter_interval=(lo,hi),
                original_unbounded_parameters=parameters,finite_parameter_intersection_nonempty=lo<=hi,
                atomic_coverage_used=used,projection_note='Exact intersection with finite source parameters of existing ID-associated graph/part points; no endpoint snapping or approximate matching')
        return reference

    def body_reference(self,identifier):
        assert identifier in self.bodies,'Unknown embedded body target'
        rails=[]
        for members in self.bodies[identifier]:
            rails.append(_ordered(self.source_reference(v,'selected_body_support') for v in members))
        return {'body_ref':self.intern({'root':self.root,'role':'corner_brace_body','selected_tracks':_ordered(rails)})}

    def walk(self,value,field='',parent=None):
        if field=='segment_ids':
            # Resolve every element independently, retaining multiplicity. Stable
            # output ordering does not select or pair IDs between namespaces.
            return _ordered(self.source_reference(v,field,parent) for v in value)
        if field=='counter_evidence':
            records=[]
            for message in value:
                code,sep,reference=message.partition(':')
                if code=='independent_body_counter_evidence' and sep:
                    records.append({'reason':code,'target':self.body_reference(reference)})
                elif code=='body_support_outside_polygon' and sep:
                    records.append({'reason':code,'target':self.source_reference(reference,'outside_body_counter_evidence')})
                elif code=='missing_original_segment' and sep:
                    raise AssertionError('Missing original source mapping is product evidence, not namespace equivalence')
                else:records.append({'reason':message})
            return _ordered(records)
        if isinstance(value,dict):return {k:self.walk(v,k,value) for k,v in value.items()}
        if isinstance(value,(tuple,list)):
            result=[self.walk(v) for v in value]
            return _ordered(result) if field in ('members','junctions','outside_support','competitors') else result
        return value

    def validate_computation(self,computation):
        assert computation.geometry.root_key==self.root
        assert tuple(computation.geometry.source_handles)==tuple(self.data['root_handles'])
        pieces={p.id:p for p in computation.pieces}
        inputs=[_line(v) for v in self.data['computation_lines']]
        assert set(pieces)==set(self.sources),'Computation source/piece table mismatch'
        for identifier,piece in pieces.items():
            assert piece.line==_line(self.sources[identifier]['line'])
            key,lo,hi=_exact_interval(piece.line)
            assert piece.coverage and piece.coverage[0].start==lo and piece.coverage[-1].end==hi
            assert all(a.end==b.start for a,b in zip(piece.coverage,piece.coverage[1:]))
            for atom in piece.coverage:
                assert atom.raw_indices
                for index in atom.raw_indices:
                    assert 0<=index<len(inputs),'Missing canonical input row'
                    k,a,b=_exact_interval(inputs[index])
                    assert k==key and a<=atom.start<atom.end<=b,'Piece points to wrong canonical input interval'
                    self.source(inputs[index])  # Transitive actual raw coverage.
        for body in computation.bodies:
            for fragment in body.fragments:
                assert fragment.id in pieces and fragment.line==pieces[fragment.id].line


def _body_members(assessment):
    bodies={}
    for body in assessment.body_support:
        tracks={}
        for member in body.members:
            if member.reason=='selected_track':tracks.setdefault(member.track_id,[]).append(member.line)
        bodies[body.body_signature]=list(tracks.values())
    return bodies


def physical_proof_projection(projection,provenance,*,assessment=None,computation=None):
    if assessment is None:
        sources=provenance['historical_sources']
        bodies=provenance['historical_body_members']
    else:
        assert assessment.group_key==provenance['root']
        sources=[{'id':s.id,'source_handle':s.source_handle,'line':s.line} for s in assessment.sources]
        bodies=_body_members(assessment)
    context=_ProofNamespace(provenance,sources,bodies)
    if computation is not None:context.validate_computation(computation)
    proof=context.walk(projection)
    return _plain({'root':context.root,'role':'corner_brace','scope':provenance['scope_reference'],
        'original_raw_fragments':provenance['originals'],'block_provenance':provenance['block_instances'],
        'proof':proof,'finite_evidence_table':context.table})
