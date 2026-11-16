import pickle
from collections import Counter
from pathlib import Path
import ezdxf
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from dxf_import.geometry import _line_segment_intersection_point, _dot
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH

root=Path('tmp/y05_third_corner_diagnosis')
r=pickle.loads((root/'result.pkl').read_bytes())
d=ezdxf.readfile(Y05_THIRD_FLOOR_DXF_PATH)
print('SOURCE',Counter((s.source_layer,s.source_entity_type) for s in r.source_geometry if s.role=='corner_brace'))
by_layer={}
for m in r.messages:
    if m.role=='corner_brace':
        layer=tuple(sorted({d.entitydb[h].dxf.layer for h in m.source_handles if h in d.entitydb}))
        by_layer[(layer,m.code,'multiple' if 'multiple_body' in m.message else 'zero' if 'zero_body' in m.message else 'relation')]=by_layer.get((layer,m.code,'multiple' if 'multiple_body' in m.message else 'zero' if 'zero_body' in m.message else 'relation'),0)+1
print('FAILURES',by_layer)
for m in r.messages:
    if m.code in ('WALER_ENVELOPE_UNRESOLVED','WALER_ENVELOPE_AMBIGUOUS','AMBIGUOUS_INNER_LINE','WALER_CONTACT_FACE_UNRESOLVED'):
        print('UPSTREAM',m.code,m.source_handles,m.message[:220])
print('BODIES_BY_ROOT',Counter(b.source_handles for b in r.corner_brace_body_evidence))
for h in ('15A5','178D','181D','16FA','20DF','14CB'):
    e=d.entitydb.get(h)
    if e is None: continue
    print('ENTITY',h,e.dxftype(),e.dxf.layer, e.dxf.name if e.dxftype()=='INSERT' else '')
    bs=[b for b in r.corner_brace_body_evidence if h in b.source_handles]
    print('BODY_SHAPES',[(round(b.rail_separation_mm,2),tuple(round(x,2) for x in b.canonical_direction),tuple(round(sum(z-a for a,z in t.merged_intervals),2) for t in b.rail_tracks)) for b in bs])
print('MEMBERS',[(n,[(m.id,m.source_handles,tuple(round(v,1) for v in m.start),tuple(round(v,1) for v in m.end),getattr(m,'contact_face_status','')) for m in getattr(r,n)]) for n in ('walers','struts')])
for layer in ('角撐','S-BEAM'):
    fig,ax=plt.subplots(figsize=(15,6))
    for s in r.source_geometry:
        if s.role=='corner_brace' and s.source_layer != layer:continue
        if s.role not in ('corner_brace','waler','strut'):continue
        pts=(*s.points,s.points[0]) if s.closed else s.points
        ax.plot([p[0] for p in pts],[p[1] for p in pts],color={'corner_brace':'red','waler':'black','strut':'lightgray'}[s.role],lw=.45)
    for m in r.walers: ax.plot([m.start[0],m.end[0]],[m.start[1],m.end[1]],color='blue',lw=1)
    ax.set_aspect('equal');ax.set_title(layer if layer=='S-BEAM' else 'Dedicated corner layer')
    fig.savefig(root/('s_beam.png' if layer=='S-BEAM' else 'corner.png'),dpi=140,bbox_inches='tight');plt.close(fig)
