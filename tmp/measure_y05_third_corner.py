import json
import math
import pickle
from collections import Counter
from dataclasses import asdict
from pathlib import Path
import ezdxf
from dxf_import.geometry import _line_segment_intersection_point, _dot
from dxf_import.corner_brace_recognition import assess_corner_brace_relationship
from dxf_import.models import GeometryTolerances
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH

root=Path('tmp/y05_third_corner_diagnosis')
r=pickle.loads((root/'result.pkl').read_bytes())
d=ezdxf.readfile(Y05_THIRD_FLOOR_DXF_PATH)
tol=GeometryTolerances()
actual={e.dxf.handle for e in d.modelspace() if e.dxftype()=='INSERT' and e.dxf.layer=='S-BEAM' and e.dxf.name.startswith('角撐')}
ambiguous={h for m in r.messages if m.code=='CORNER_BRACE_BODY_UNRESOLVED' and 'multiple_body' in m.message for h in m.source_handles}
records=[]
for h in sorted(actual-ambiguous):
    bodies=[b for b in r.corner_brace_body_evidence if h in b.source_handles and abs(b.rail_separation_mm-300)<.01 and abs(b.canonical_direction[0])>.5 and abs(b.canonical_direction[1])>.5]
    for b in bodies:
        lo=min(a for t in b.rail_tracks for a,z in t.merged_intervals)
        hi=max(z for t in b.rail_tracks for a,z in t.merged_intervals)
        def nearest(members):
            choices=[]
            for m in members:
                p=_line_segment_intersection_point(b.midline,(m.start,m.end),tol.endpoint_tolerance_mm)
                if p is None:continue
                s=_dot(p,b.canonical_direction)
                extension=max(lo-s,s-hi,0)
                choices.append((extension,m.id,m,p))
            return min(choices,key=lambda x:x[:2]) if choices else None
        w=nearest(r.walers);s=nearest(r.struts)
        if w is None or s is None:continue
        a=assess_corner_brace_relationship(b,waler_source_handles=w[2].source_handles,strut_source_handles=s[2].source_handles,waler_intersection=w[3],strut_intersection=s[3],occluding_lines=((w[2].start,w[2].end),(s[2].start,s[2].end)),tolerances=tol)
        records.append({'root':h,'waler':w[1],'strut':s[1],'assessment':asdict(a)})
print('ACTUAL_ROOTS',len(actual),'AMBIGUOUS_ROOTS',len(actual&ambiguous),'MEASURED_REMAINING',len(records))
print('EXTENSIONS',Counter(tuple(round(v,3) for v in q['assessment']['per_end_extensions_mm']) for q in records))
print('REJECTIONS',Counter(reason for q in records for reason in q['assessment']['rejection_reasons']))
print('COVERAGE',Counter(tuple(round(v,4) for v in q['assessment']['per_rail_union_coverage']) for q in records))
print('EXAMPLES',json.dumps(records[:2],ensure_ascii=False,indent=2))
(root/'measurements.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
