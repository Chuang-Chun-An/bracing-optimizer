"""Read raw probe outputs and emit attribution summaries only under tmp."""
from pathlib import Path
import hashlib
import json
import math
import statistics as st

OUT=Path(__file__).parent
ROOT=OUT.parents[1]
KINDS=('candidate_canvas','candidate_tree','swap','restore','cancel','candidate_mouse')
def distribution(values):
    values=sorted(values)
    return dict(n=len(values),median=st.median(values),p95=values[math.ceil(.95*len(values))-1],min=values[0],max=values[-1])
data={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in OUT.glob('*-low-*.json')}
data.update({p.stem:json.loads(p.read_text(encoding='utf-8')) for p in OUT.glob('*-pointer-*.json')})
summary={}
for kind in KINDS:
    item={}
    for v in ('before','after'):
        rows=[r for label,d in data.items() if label.startswith(v+'-') for r in d['samples'] if r['kind']==kind]
        if rows:
            item[v]={key:distribution([r[key] for r in rows]) for key in ('total_ms','handler_ms','drain_ms','flush_ms','residual_ms','validation_ms','preparation_ms')}
            item[v]['rounds']={label:distribution([r['total_ms'] for r in d['samples'] if r['kind']==kind]) for label,d in data.items() if label.startswith(v+'-') and any(r['kind']==kind for r in d['samples'])}
            item[v]['full_counts']=sorted({r['full'] for r in rows})
    pairs=[]; comparisons=[]
    for i in (1,2,3):
        mode='pointer' if kind=='candidate_mouse' else 'low'
        b=data.get('before-'+mode+'-'+str(i)); a=data.get('after-'+mode+'-'+str(i))
        if not b or not a:continue
        br=[r for r in b['samples'] if r['kind']==kind]; ar=[r for r in a['samples'] if r['kind']==kind]
        for rb,ra in zip(br,ar):
            pairs.append(ra['total_ms']-rb['total_ms'])
            state_keys=('mode','selected_component_id','selected_candidate_point_id','selected_start_point_id','selected_end_point_id',
                        'pending_start_point_id','pending_end_point_id','pending_selection_source','hovered_candidate_point_id','preview_candidate_point_id')
            comparisons.append(dict(round=i,index=rb['index'],
                initial_state=all(rb['initial']['state'].get(k)==ra['initial']['state'].get(k) for k in state_keys),
                final_state=all(rb['final']['state'].get(k)==ra['final']['state'].get(k) for k in state_keys),
                initial_rows=rb['initial']['rows']==ra['initial']['rows'],
                final_rows=rb['final']['rows']==ra['final']['rows'],
                initial_detail=rb['initial']['detail']==ra['initial']['detail'],
                final_detail=rb['final']['detail']==ra['final']['detail'],
                initial_status=rb['initial']['status']==ra['initial']['status'],
                final_status=rb['final']['status']==ra['final']['status'],
                initial_tree_selection=rb['initial']['tree']==ra['initial']['tree'],
                final_tree_selection=rb['final']['tree']==ra['final']['tree'],
                before_generation_stable=rb['initial']['generation']==rb['final']['generation'],
                after_generation_stable=ra['initial']['generation']==ra['final']['generation'],
                viewport=all(rb['initial'][k]==ra['initial'][k] for k in ('bounds','scale','transform','displayable','mapped'))))
    if pairs:
        item['paired_delta_after_minus_before']=distribution(pairs)
        item['after_faster_fraction']=sum(d<0 for d in pairs)/len(pairs)
        item['comparability']=comparisons
    summary[kind]=item
profiles={}
for v in ('before','after'):
    p=OUT/(v+'-profile-final.json')
    if not p.exists():continue
    d=json.loads(p.read_text(encoding='utf-8'))
    profiles[v]={}
    for kind in KINDS:
        rows=[r for r in d['samples'] if r['kind']==kind]
        if not rows:continue
        labels=sorted({key for r in rows for key in r['stats']})
        profiles[v][kind]={'representative':min(rows,key=lambda r:abs(r['total_ms']-st.median(x['total_ms'] for x in rows))),
            'stages':{label:{key:st.median(r['stats'].get(label,{}).get(key,0) for r in rows) for key in ('count','inclusive_ms','exclusive_ms')} for label in labels}}
ablation={}
p=OUT/'after-ablation-final.json'
if p.exists():
    d=json.loads(p.read_text(encoding='utf-8'))
    for kind in KINDS:
        ablation[kind]={}
        for name in ('none','none_pre','none_post','resource','registration','guard','ui','overlay','zorder'):
            rows=[r for r in d['samples'] if r['kind']==kind and r['ablation']==name]
            if rows:ablation[kind][name]={**{key:distribution([r[key] for r in rows]) for key in ('total_ms','flush_ms','residual_ms')},
                'raw_total':[r['total_ms'] for r in rows], 'reference_before_repair':[r['reference_before_repair'] for r in rows],
                'reference_final':all(r['reference_final'] for r in rows)}
        paired={}
        for name in ('resource','registration','guard','ui','overlay','zorder'):
            observations=[]
            for i in range(3):
                rs={r['ablation']:r for r in d['samples'] if r['kind']==kind and r['index']==i}
                if not all(k in rs for k in ('none_pre','none_post',name)):continue
                observations.append(dict(index=i,control_before=rs['none_pre']['total_ms'],control_after=rs['none_post']['total_ms'],
                    ablated=rs[name]['total_ms'],delta=rs[name]['total_ms']-(rs['none_pre']['total_ms']+rs['none_post']['total_ms'])/2,
                    flush_delta=rs[name]['flush_ms']-(rs['none_pre']['flush_ms']+rs['none_post']['flush_ms'])/2))
            if observations:paired[name]=observations
        ablation[kind]['paired']=paired
protected=json.loads((OUT/'protected-before.json').read_text(encoding='utf-8'))
changes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() if (ROOT/p).exists() else None for p,h in protected.items() if not (ROOT/p).exists() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h}
current=set()
for folder in ('dxf_import','bracing_optimizer','tests','docs','openspec'):
    current.update(str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
new=sorted(current-set(protected))
all_rows=[r for d in data.values() for r in d['samples']]
result=dict(low=summary,profiles=profiles,ablation=ablation,protected=dict(files=len(protected),changed=changes,new=new),
    low_checks=dict(samples=len(all_rows),errors={k:d['errors'] for k,d in data.items() if d['errors']},
                   all_changed=all(r['changed'] for r in all_rows),all_reference=all(r['reference_final'] for r in all_rows),
                   all_formal_equal=all(r['formal_equal'] for r in all_rows)),
    seed_hashes={k:d.get('recognized_input_hash') for k,d in data.items()})
(OUT/'analysis.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
for kind,d in summary.items():
    print(kind,{v:{k:round(x,1) if isinstance(x,float) else x for k,x in d[v]['total_ms'].items()} for v in ('before','after') if v in d})
print('checks',result['low_checks'],'protected',result['protected'])
