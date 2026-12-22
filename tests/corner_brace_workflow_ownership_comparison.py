"""Test-only exact physical namespace for cross-route ownership comparisons."""
from contextlib import ExitStack
from collections import Counter
from dataclasses import asdict
from fractions import Fraction
import json
import struct
from unittest.mock import patch

from dxf_import.corner_brace_visible_support import _supports_for_lines, _exact_interval
from tests.corner_brace_physical_proof import _ProofNamespace, _body_members, _plain, _ordered


class _PhysicalNamespace(_ProofNamespace):
    def __init__(self, provenance, assessment):
        super().__init__(provenance,
            [asdict(s) for s in assessment.sources], _body_members(assessment))
        self.names = {name.split(':', 1)[-1].lower(): name for name in self.bodies}
        assert len(self.names) == len(self.bodies)
        self.tracks = {}
        for body in assessment.body_support:
            for member in body.members:
                if member.reason == 'selected_track':
                    self.tracks.setdefault(member.track_id, []).append(member.line)

    def interval(self, value, parent=None):
        if isinstance(value, str):
            assert value in self.sources, 'Unknown finite source ID'
            value = self.sources[value]['line']
        value = tuple(tuple(p) for p in value)
        key, lo, hi = _exact_interval(value)
        points = None
        if parent and ('line' in parent or 'point' in parent):
            points = tuple(tuple(p) for p in parent['line']) if 'line' in parent else (tuple(parent['point']),)*2
            a, b = (tuple(Fraction(v) for v in p) for p in value)
            delta = tuple(y-x for x, y in zip(a, b)); sq = sum(v*v for v in delta)
            ts = [sum((Fraction(v)-x)*d for v,x,d in zip(p,a,delta))/sq for p in points]
            left, right = max(Fraction(0), min(ts)), min(Fraction(1), max(ts))
            lo, hi = lo+left*(hi-lo), lo+right*(hi-lo)
        return key, lo, hi, points

    def reference(self, key, lo, hi, usage, points):
        assert lo <= hi, 'Empty finite usage must not be normalized as coverage'
        supports = tuple(s for s in self.supports if s.line_key == key and s.start <= lo <= hi <= s.end)
        assert len(supports) == 1, 'No unique finite raw coverage'
        atoms = []
        if lo == hi:
            originals = [dict(r, endpoint_bits=[[struct.pack('>d', v).hex() for v in p] for p in r['line']])
                for r in self.raw if (lambda q:q[0] == key and q[1] <= lo <= q[2])(_exact_interval(tuple(tuple(p) for p in r['line'])))]
            assert originals
            atoms.append({'interval': (lo, hi), 'original_fragments': originals})
        else:
            for atom in supports[0].atoms:
                a,b=max(lo,atom.start),min(hi,atom.end)
                if a >= b:continue
                originals=[]
                for index in atom.raw_indices:
                    raw=self.raw[index];k,x,y=_exact_interval(tuple(tuple(p) for p in raw['line']))
                    assert k==key and x<=a<b<=y, 'Finite short-source authority enlarged'
                    originals.append(dict(raw, endpoint_bits=[[struct.pack('>d', v).hex() for v in p] for p in raw['line']]))
                atoms.append({'interval': (a,b), 'original_fragments': originals})
            assert atoms and atoms[0]['interval'][0] == lo and atoms[-1]['interval'][1] == hi
            assert all(a['interval'][1] == b['interval'][0] for a,b in zip(atoms,atoms[1:]))
        ref=self.intern({'root':self.root,'role':'corner_brace','supporting_line':key,
            'finite_interval':(lo,hi),'atomic_coverage':atoms})
        result={'source_ref':ref,'usage':usage}
        if points is not None:
            result['usage_binary64_points']=[[struct.pack('>d', v).hex() for v in p] for p in points]
        return result

    def source_reference(self, value, usage, parent=None):
        key,lo,hi,points=self.interval(value,parent)
        return self.reference(key,lo,hi,usage,points)

    def references(self, values, usage, parent=None):
        byline={}
        for value in values:
            key,lo,hi,points=self.interval(value,parent)
            assert lo<=hi, 'Source does not support the claimed finite usage'
            byline.setdefault((key,points),[]).append((lo,hi))
        result=[]
        for (key,points),intervals in byline.items():
            merged=[]
            for lo,hi in sorted(intervals):
                if merged and lo<=merged[-1][1]:merged[-1]=(merged[-1][0],max(hi,merged[-1][1]))
                else:merged.append((lo,hi))
            result.extend(self.reference(key,lo,hi,usage,points) for lo,hi in merged)
        return _ordered(result)

    def reachable_table(self, proof):
        pending=[]
        def refs(value):
            if isinstance(value,dict):
                pending.extend(v for k,v in value.items() if k in ('source_ref','body_ref'))
                for v in value.values():refs(v)
            elif isinstance(value,(tuple,list)):
                for v in value:refs(v)
        refs(proof);result={}
        while pending:
            name=pending.pop()
            if name in result:continue
            result[name]=self.table[name];refs(result[name])
        return result

    def body_reference(self, identifier):
        identifier = identifier if identifier in self.bodies else self.names[identifier]
        rails = []
        for lines in self.bodies[identifier]:
            rails.append(_ordered(self.source_reference(s.line, 'selected_body_support')
                for s in _supports_for_lines(tuple(lines))))
        return {'body_ref': self.intern({'root': self.root, 'role': 'corner_brace_body', 'selected_tracks': _ordered(rails)})}

    def walk(self, value, field='', parent=None):
        if field in ('segment_ids','supporting_segment_ids','outline_segment_ids'):
            return self.references(value,field,parent)
        if field == 'shared_support':
            return [s.line for s in _supports_for_lines(tuple(tuple(tuple(p) for p in line) for line in value))]
        if field == 'junctions':
            bypoint={}
            for row in value:
                key=tuple(struct.pack('>d', v) for v in row['point'])
                bypoint.setdefault(key,[]).append(row)
            return _ordered({'point':rows[0]['point'],
                'rail_segment_id':self.references([r['rail_segment_id'] for r in rows],'rail_segment_id',rows[0]),
                'outline_segment_ids':self.references([i for r in rows for i in r['outline_segment_ids']],'outline_segment_ids',rows[0])}
                for rows in bypoint.values())
        if field == 'members':
            groups={}
            for row in value:
                track=self.walk(row['track_id'],'track_id')
                groups.setdefault((row['reason'],json.dumps(track,sort_keys=True)),[]).append(row)
            result=[]
            for (reason,_),rows in groups.items():
                for support in _supports_for_lines(tuple(tuple(tuple(p) for p in r['line']) for r in rows)):
                    selected=[r['segment_id'] for r in rows if (lambda q:q[0]==support.line_key and q[1]<support.end and support.start<q[2])(_exact_interval(tuple(tuple(p) for p in r['line'])))]
                    result.append({'line':support.line,'track_id':self.walk(rows[0]['track_id'],'track_id'),
                        'segment_id':self.references(selected,'segment_id',{'line':support.line}),'reason':reason})
            return _ordered(result)
        if field == 'original_segments':
            # This is the finite source lookup inventory for one proof. A raw
            # carrier and several computed pieces may cover the same closed
            # interval. Validate every ID first, then compare the exact union;
            # the common raw/atomic table still retains each original segment.
            for source in value:
                assert source['id'] in self.sources
                assert self.sources[source['id']]['line'] == tuple(tuple(p) for p in source['line'])
                self.source_reference(source['id'], 'original_segments')
            return [dict(id=self.source_reference(s.line, 'original_segments'), line=s.line)
                for s in _supports_for_lines(tuple(tuple(tuple(p) for p in source['line']) for source in value))]
        if field in ('proofs', 'components'):
            # These are proof sets ordered by internal body/source IDs, not
            # user-facing diagnostic sequence. Preserve every full record and
            # normalize only after all references resolve to finite evidence.
            return _ordered(self.walk(v) for v in value)
        if field in ('signature', 'body_signature', 'host_signature'):
            return self.body_reference(value)
        if field in ('body_signatures', 'suppressed_body_signatures', 'component_body_signatures'):
            return _ordered(self.body_reference(v) for v in value)
        if field == 'body_representatives':
            return _ordered((self.body_reference(a), self.body_reference(b)) for a, b in value)
        if field == 'decomposition':
            return _ordered((self.body_reference(a), b) for a, b in value)
        if field == 'track_id':
            assert value in self.tracks
            return _ordered(self.source_reference(s.line, 'selected_track')
                for s in _supports_for_lines(tuple(self.tracks[value])))
        if field in ('segment_id', 'rail_segment_id'):
            return self.source_reference(value, field, parent)
        if isinstance(value, dict) and {'id', 'line', 'source_handle'} <= value.keys():
            return {k: self.source_reference(v, 'source_table') if k == 'id' else self.walk(v, k, value)
                for k, v in value.items()}
        return super().walk(value, field, parent)


class WorkflowOwnershipComparison:
    """Borrow actual frozen producer evidence in a test, never as authority."""
    def __init__(self):
        self.proofs = {}
        self.views = {}
        self.stack = ExitStack()

    def __enter__(self):
        from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation
        import dxf_import.importer as importer
        collect = _CornerBraceReplayOperation.collect
        summarize = importer.ownership_debug_summary
        def collected(operation, group, contexts):
            result = collect(operation, group, contexts)
            view = operation.snapshot()[-1]
            assert view.operation is operation.token and operation.active
            self.views[group.key] = view
            return result
        def summary(assessment):
            result = summarize(assessment)
            view = self.views[assessment.group_key]
            self.proofs[result] = assessment, view
            return result
        self.stack.enter_context(patch.object(_CornerBraceReplayOperation, 'collect', collected))
        self.stack.enter_context(patch.object(importer, 'ownership_debug_summary', summary))
        return self

    def __exit__(self, *args):
        return self.stack.__exit__(*args)

    def context(self, workflow, record):
        assessment, view = self.proofs[record.detail]
        from dxf_import.corner_brace_elevation import _source_bits
        assert assessment.group_key == view.root_key
        assert assessment.source_handles == view.source_handles
        assert Counter((r.source_handle, tuple(tuple(struct.pack('>d', v) for v in p) for p in r.line))
            for r in view.raw) == _source_bits(tuple(asdict(s) for s in workflow.world_result.source_geometry), view.source_handles)
        # All original IDs, bits, order and leaf/Block/transform evidence stay
        # in the common table; operation IDs never define a physical subject.
        raw = view.raw
        originals = [dict(id=r.id, handle=r.source_handle, line=r.line,
            entity_type=r.entity_type, primitive_index=r.order[0], segment_index=r.order[1]) for r in raw]
        provenance = dict(root=view.root_key, root_handles=view.source_handles, originals=originals,
            computation_lines=[r.line for r in raw], scope_reference=tuple(asdict(r.leaf) for r in raw),
            block_instances=tuple(asdict(r.leaf) for r in raw))
        assert view.source_fingerprint == workflow.world_result.source_fingerprint
        return _PhysicalNamespace(provenance, assessment), provenance

    def summary(self, workflow, record):
        context, provenance = self.context(workflow, record)
        result = context.walk(json.loads(record.detail))
        result['physical_finite_evidence_table'] = context.reachable_table(result)
        result['original_raw_and_block_provenance'] = provenance
        return _plain(result)

    def bodies(self, workflow, record):
        context, provenance = self.context(workflow, record)
        bodies = workflow.world_result.corner_brace_body_evidence
        admissions = {item.body_signature: item
            for item in workflow.world_result._corner_brace_admission_evidence}
        assert len(admissions) == len(workflow.world_result._corner_brace_admission_evidence), 'Duplicate Body admission'
        assert len({body.signature for body in bodies}) == len(bodies), 'Duplicate Body candidate'
        assert set(admissions) == {body.signature for body in bodies}, 'Body/admission inventory mismatch'
        # Ownership sees only its actual participants. Keep the other candidate
        # bodies in a separate finite namespace; never discard their geometry or
        # admission facts merely because they stopped before Ownership.
        ownership_bodies = dict(context.bodies)
        body_names = {}
        participants = []
        for body in bodies:
            assert body.group_key == context.root
            admission = admissions[body.signature]
            assert admission.group_key == body.group_key
            assert admission.source_handles == body.source_handles
            tracks = tuple(tuple(s.line for s in _supports_for_lines(tuple(f.line for f in t.fragments))) for t in body.rail_tracks)
            matches = tuple(name for name, rails in ownership_bodies.items()
                if tuple(sorted(tuple(s.line for s in _supports_for_lines(tuple(lines))) for lines in rails)) == tuple(sorted(tracks)))
            assert len(matches) <= 1, 'Non-unique Ownership Body coverage'
            if matches:
                assert admission.admitted, 'Rejected Body entered Ownership'
                body_names[body.signature] = matches[0]
                participants.append(matches[0])
            else:
                assert body.signature not in context.bodies, 'Body identity has conflicting finite coverage'
                context.bodies[body.signature] = tracks
                body_names[body.signature] = body.signature
        assert Counter(participants) == Counter(tuple(ownership_bodies)), 'Ownership participant inventory mismatch'
        # Resolve consumer signatures from the actual selected finite supports,
        # not from a hash, display ID or another root's geometry.
        result = []
        admission_result = []
        for body in bodies:
            payload = asdict(body)
            payload['signature'] = body_names[body.signature]
            # Legacy stores the finite carrier, whereas the canonical adapter
            # stores its finite contact cut. Compare that same terminal use;
            # complete carrier continuation was already compared in summary.
            from dxf_import.corner_brace_recognition import _canonical_terminal_cuts, CornerBraceSourceSegment
            cuts = []
            for terminal in body.terminal_plate_evidence:
                context.source_reference(terminal, 'terminal_carrier')
                key, lo, hi = _exact_interval(terminal)
                carriers = tuple(CornerBraceSourceSegment(
                    context.source_reference(s.line, 'terminal_carrier')['source_ref'],
                    body.source_handles[0], s.line)
                    for s in context.supports if s.line_key == key and s.start <= lo < hi <= s.end)
                assert carriers, 'Terminal carrier has no actual finite source'
                contacts = _canonical_terminal_cuts(body, carriers, workflow.importer.tolerances)
                assert contacts, 'Terminal carrier lacks two actual finite rail contacts'
                for contact in contacts:
                    cut_key, cut_lo, cut_hi = _exact_interval(contact.cut)
                    assert key == cut_key and lo <= cut_lo < cut_hi <= hi, \
                        'Stored terminal finite extent does not cover both actual rail contacts'
                cuts.extend(c.cut for c in contacts)
            payload['terminal_plate_evidence'] = tuple(sorted(set(cuts)))
            # Track IDs in consumer copies are resolved through their selected
            # finite members, preserving every geometry/measurement field.
            track_names = {}
            for track in body.rail_tracks:
                physical = tuple(s.line for s in _supports_for_lines(tuple(f.line for f in track.fragments)))
                track_names[track.id] = _ordered(context.source_reference(line, 'selected_track') for line in physical)
            def project(v, field='', parent=None):
                if field in ('selected_track_ids', 'supporting_line_ids', 'selected_support_ids'):
                    return [track_names[i] for i in v]
                if field == 'body_signature':
                    return context.body_reference(body_names[v])
                if field == 'id' and parent and 'fragments' in parent:
                    return track_names[v]
                if field == 'id' and parent and 'line' in parent:
                    return context.source_reference(v, 'body_fragment', parent)
                if isinstance(v, dict):return {k: project(x, k, v) for k, x in v.items()}
                if isinstance(v, (tuple, list)):return [project(x) for x in v]
                return context.walk(v, field, parent)
            result.append(project(payload))
            admission_result.append(project(asdict(admissions[body.signature])))
        proof = dict(bodies=result, admissions=admission_result,
            ownership_participants=_ordered(context.body_reference(name) for name in participants))
        return _plain({**proof, 'originals': provenance,
            'physical_finite_evidence_table': context.reachable_table(proof)})
