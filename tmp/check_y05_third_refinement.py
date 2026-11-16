import json
import pickle
from collections import Counter
from pathlib import Path
from dxf_import.models import GeometryTolerances
from dxf_import.recognition import _Candidate, _refine_corner_brace_axis_intersections

root=Path('tmp/y05_third_corner_diagnosis')
r=pickle.loads((root/'result.pkl').read_bytes())
roots={row['root'] for row in json.loads((root/'measurements.json').read_text(encoding='utf-8'))}
def candidate(start,end,handles,**kw):
    return _Candidate(start=start,end=end,recognition_method='diagnostic',centerline_computed=True,
        source_width=0,confidence=1,layer='',handles=set(handles),entity_types=set(),block_instances=[],
        source_keys=set(),warnings=[],**kw)
roles={'waler':[],'strut':[],'corner_brace':[]}
for name,items in [('waler',r.walers),('strut',r.struts)]:
    for m in items:
        start,end=m.start,m.end
        if name=='waler' and m.id in ('W9','W10'):
            y={'W9':7972.0,'W10':-23072.0}[m.id]
            start,end=(start[0],y),(end[0],y)
        roles[name].append(candidate(start,end,m.source_handles))
for b in r.corner_brace_body_evidence:
    if not roots.intersection(b.source_handles):continue
    lines=[]
    for g in r.source_geometry:
        if g.role=='corner_brace' and g.source_handle in b.source_handles:
            points=(*g.points,g.points[0]) if g.closed else g.points
            lines.extend(zip(points,points[1:]))
    roles['corner_brace'].append(candidate(*b.midline,b.source_handles,
        corner_brace_body_evidence=b,corner_brace_body_resolution='unique',
        corner_brace_occluding_lines=tuple(lines),
        selected_rail_lines=tuple(t.supporting_line for t in b.rail_tracks)))
initial=len(roles['corner_brace'])
messages=_refine_corner_brace_axis_intersections(roles,GeometryTolerances())
report={'input_bodies':initial,'retained_bodies':len(roles['corner_brace']),
    'retained_per_root':dict(Counter(h for c in roles['corner_brace'] for h in c.handles)),
    'errors':dict(Counter(m.code for m in messages)),
    'error_counts_per_root':dict(Counter(h for m in messages for h in m.source_handles)),
    'multiple_relationship_error_count':sum('multiple_hard_valid_relationships' in m.message for m in messages)}
print(json.dumps(report,ensure_ascii=False,indent=2))
(root/'refinement_probe.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
