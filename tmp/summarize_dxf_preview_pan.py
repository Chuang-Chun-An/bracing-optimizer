import json
import math
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parent / 'dxf_preview_pan_paired'
reports = {v:[json.loads((root/f'{v}-{i}.json').read_text(encoding='utf-8'))
              for i in range(1,4)] for v in ('baseline','m1')}

def distribution(values):
    values=sorted(values)
    return dict(n=len(values),median=round(median(values),3),
                p95=round(values[math.ceil(.95*len(values))-1],3),max=round(max(values),3))

def latency(sample):
    return sample['handler']['wall_ms']+sample['event_drain_ms']

output={'pairs':[],'groups':{},'first_and_release':{},'phases':{},'resources':{}}
for data in reports.values():
    assert all(d['formal_state_equal'] and not d['callback_errors'] for d in data)
    assert len({d['source_sha256'] for d in data})==1
    assert len({json.dumps(d['source_hashes'],sort_keys=True) for d in data})==1
    assert len({json.dumps(d['display_state'],sort_keys=True) for d in data})==1
assert reports['baseline'][0]['display_state']==reports['m1'][0]['display_state']
output['display_state']=reports['m1'][0]['display_state']
for i in range(3):
    pair={}
    for version in reports:
        g=reports[version][i]['groups'][0]
        assert len(g['samples'])==21
        pair[version]=distribution([latency(s) for s in g['samples'][1:]])
    pair['median_reduction_percent']=round(100*(1-pair['m1']['median']/pair['baseline']['median']),2)
    output['pairs'].append(pair)
for group in ('sustained','recenter','dense_crossing','large_jump'):
    output['groups'][group]={}
    for version,data in reports.items():
        groups=[next(g for g in d['groups'] if g['group']==group) for d in data]
        samples=[s for g in groups for s in (g['samples'][1:] if group=='sustained' else g['samples'])]
        output['groups'][group][version]=dict(
            latency=distribution([latency(s) for s in samples]),
            cpu=distribution([s['handler']['cpu_ms']+s['event_drain_cpu_ms'] for s in samples]),
            handler=distribution([s['handler']['wall_ms'] for s in samples]),
            motion_full=sum(s['full_rebuilds'] for g in groups for s in g['samples']),
            release_full=sum(g['release_full_rebuilds'] for g in groups),
            pan_updates=sum(s['pan_updates'] for s in samples),
            raw_motion_ms=[[round(latency(s),3) for s in g['samples']] for g in groups]
        )
for version,data in reports.items():
    groups=[d['groups'][0] for d in data]
    output['first_and_release'][version]=dict(
        press_ms=[round(g['press']['wall_ms'],3) for g in groups],
        press_drain_ms=[round(g['press_drain']['wall_ms'],3) for g in groups],
        first_motion_ms=[round(latency(g['samples'][0]),3) for g in groups],
        release_ms=[round(g['release']['wall_ms'],3) for g in groups],
        ready_ms=[round(d['setup']['cached_dialog_to_ready_ms'],3) for d in data],
        read_and_recognize_ms=[round(d['setup']['read_and_recognize_ms'],3) for d in data]
    )
    output['resources'][version]=dict(
        ready_working_set_mib=[round(d['ready_memory']['working_set']/1024**2,2) for d in data],
        peak_working_set_mib=[round(max(g['memory']['peak_working_set'] for g in d['groups'])/1024**2,2) for d in data],
        peak_items=[max(g['peak_items'] for g in d['groups']) for d in data]
    )
    samples=[s for g in groups for s in g['samples'][1:]]
    output['phases'][version]={name:distribution([s['phases_ms'].get(name,0) for s in samples])
        for name in ('pan_coverage','pan_move','pan_hits','pan_axis','pan')}
output['fact_capture']=[d['fact_capture_probe'] for d in reports['m1']]
path=root/'summary.json'
path.write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in output.items() if k!='groups'},ensure_ascii=False,indent=2))
print('GROUPS',json.dumps({group:{v:{k:g[k] for k in ('latency','motion_full','release_full','pan_updates')}
                               for v,g in versions.items()} for group,versions in output['groups'].items()},indent=2))
