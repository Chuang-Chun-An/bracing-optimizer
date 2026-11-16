"""Read-only exhaustive comparison of body and relationship alternatives."""
import json
import pickle
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from dxf_import.corner_brace_recognition import (
    CornerBraceSourceSegment, build_corner_brace_body_hypotheses,
    select_corner_brace_body_outcome, assess_corner_brace_relationship,
)
from dxf_import.geometry import _line_segment_intersection_point, _dot
from dxf_import.importer import DXFImporter
from dxf_import.models import GeometryTolerances
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH

root=Path('tmp/y05_third_corner_diagnosis')
r=pickle.loads((root/'result.pkl').read_bytes())
rows=json.loads((root/'measurements.json').read_text(encoding='utf-8'))
roots={row['root'] for row in rows}
tol=GeometryTolerances()
importer=DXFImporter(Y05_THIRD_FLOOR_DXF_PATH).read()
entities={e.dxf.handle:e for e in importer.entities_on_layer('S-BEAM')}

def relationships(body, corrected):
    observed=[v for t in body.rail_tracks for f in t.fragments for v in f.interval]
    lo=min(observed)-tol.maximum_corner_brace_axis_extension_mm
    hi=max(observed)+tol.maximum_corner_brace_axis_extension_mm
    wc=[];sc=[]
    for name,members,out in [('waler',r.walers,wc),('strut',r.struts,sc)]:
        for m in members:
            line=(m.start,m.end)
            if corrected and name=='waler' and m.id in ('W9','W10'):
                y={'W9':7972.0,'W10':-23072.0}[m.id]
                line=((m.start[0],y),(m.end[0],y))
            p=_line_segment_intersection_point(body.midline,line,tol.endpoint_tolerance_mm)
            if p is not None and lo<=_dot(p,body.canonical_direction)<=hi:
                out.append((m,p,line))
    valid=[];invalid=[]
    for w,wp,wl in wc:
        for s,sp,sl in sc:
            if sum((a-b)**2 for a,b in zip(wp,sp))<=tol.beam_crossing_duplicate_tolerance_mm**2:
                continue
            a=assess_corner_brace_relationship(
                body,waler_source_handles=w.source_handles,strut_source_handles=s.source_handles,
                waler_intersection=wp,strut_intersection=sp,
                occluding_lines=(wl,sl,*tuple(
                    (g.points[k],g.points[k+1]) for g in r.source_geometry
                    if g.role=='corner_brace' and g.source_handle in body.source_handles
                    for k in range(len(g.points)-1)
                )),tolerances=tol)
            item={'body':body.signature,'width':body.rail_separation_mm,'waler':w.id,'strut':s.id,
                  'coverage':a.per_rail_union_coverage,'reasons':a.rejection_reasons}
            (valid if a.hard_valid else invalid).append(item)
    return {'waler_contacts':[v[0].id for v in wc], 'strut_contacts':[v[0].id for v in sc],
            'valid':valid,'invalid':invalid}

records=[]
for h in sorted(roots):
    group=importer._geometry_groups('corner_brace','S-BEAM',[entities[h]],[],[])[0]
    sources=[]
    for pi,p in enumerate(group.primitives):
        for si,line in enumerate(p.segments()):
            if sum((a-b)**2 for a,b in zip(*line))>1e-18:
                sources.append(CornerBraceSourceSegment(f'{p.source_handle}:{pi}:{si}',p.source_handle,line))
    bodies=build_corner_brace_body_hypotheses(group.key,tuple(sorted(group.handles)),sources,tol)
    selected,ambiguous=select_corner_brace_body_outcome(bodies)
    records.append({'root':h,'raw_body_count':len(bodies),'selected_body_count':len(selected),'body_ambiguous':ambiguous,
       'original':[relationships(b,False) for b in bodies],
       'corrected':[relationships(b,True) for b in bodies],
       'selected_signatures':[b.signature for b in selected],
       'bodies':[{'signature':b.signature,'width':b.rail_separation_mm,'direction':b.canonical_direction,
                  'lengths':[sum(z-a for a,z in t.merged_intervals) for t in b.rail_tracks]} for b in bodies]})

print('ROOTS',len(records))
print('BODY_COUNTS',Counter((v['raw_body_count'],v['selected_body_count'],v['body_ambiguous']) for v in records))
for case in ('original','corrected'):
    print(case,'VALID_BODY_RELATIONSHIP_COUNTS',Counter(sum(len(x['valid']) for x in v[case]) for v in records))
    print(case,'VALID_BODY_COUNTS',Counter(sum(bool(x['valid']) for x in v[case]) for v in records))
print('EXAMPLE',json.dumps(records[0],ensure_ascii=False,indent=2))
(root/'uniqueness_probe.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
