import json
import pickle
from collections import Counter
from pathlib import Path
from dataclasses import replace
from dxf_import.geometry import _line_segment_intersection_point
from dxf_import.corner_brace_recognition import assess_corner_brace_relationship
from dxf_import.models import GeometryTolerances

root=Path('tmp/y05_third_corner_diagnosis')
r=pickle.loads((root/'result.pkl').read_bytes())
rows=json.loads((root/'measurements.json').read_text(encoding='utf-8'))
by_sig={b.signature:b for b in r.corner_brace_body_evidence}
walers={m.id:m for m in r.walers};struts={m.id:m for m in r.struts}
out=[]
for row in rows:
    b=by_sig[row['assessment']['body_signature']]
    w=walers[row['waler']];s=struts[row['strut']]
    y={'W9':7972.0,'W10':-23072.0}[w.id]
    wline=((w.start[0],y),(w.end[0],y))
    wp=_line_segment_intersection_point(b.midline,wline,2)
    sp=_line_segment_intersection_point(b.midline,(s.start,s.end),2)
    a=assess_corner_brace_relationship(b,waler_source_handles=w.source_handles,strut_source_handles=s.source_handles,waler_intersection=wp,strut_intersection=sp,occluding_lines=(wline,(s.start,s.end)),tolerances=GeometryTolerances())
    out.append({'root':row['root'],'waler':w.id,'hard_valid':a.hard_valid,'extensions':a.per_end_extensions_mm,'coverage':a.per_rail_union_coverage,'reasons':a.rejection_reasons})
print('OFFLINE_FACE_PROBE',len(out),'VALID',sum(a['hard_valid'] for a in out))
print('EXTENSIONS',Counter(tuple(round(v,3) for v in a['extensions']) for a in out))
print('COVERAGE',Counter(tuple(round(v,4) for v in a['coverage']) for a in out))
print('REASONS',Counter(v for a in out for v in a['reasons']))
(root/'contact_face_probe.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf-8')
