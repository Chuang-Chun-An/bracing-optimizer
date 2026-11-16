import collections,json,math,statistics
from pathlib import Path
folder=Path('tmp/dxf_preview_pan_investigation/reliability-final')
result={'pairs':[],'setup':{},'validation':{}}
all_tools=[]
version_hashes=collections.defaultdict(list)
def stats(v):
    s=sorted(v)
    return {'n':len(s),'median':round(statistics.median(s),3),'p95':round(s[math.ceil(.95*len(s))-1],3),'max':round(max(s),3)}
for i in range(1,4):
    pair={}
    for version in ('baseline','m1'):
        name=f'{version}-{i}'
        d=json.loads((folder/(name+'.json')).read_text(encoding='utf-8'))
        assert d['formal_state_equal'] and not d['callback_errors']
        all_tools.append(d['tool_hashes'])
        version_hashes[version].append(d['source_hashes'])
        pair[version]={}
        for row in d['measurement_probe']:
            assert row['final_scene_equal'] and row['final_hits_equal']
            assert row['motion_full']==(0 if version=='m1' else 21)
            assert row['release_full']==int(version=='m1')
            v=[s['input_to_applied_ms'] for s in row['samples'][1:]]
            pair[version][row['method']]=dict(stats=stats(v),first_ms=round(row['first_ms'],3),press_ms=round(row['press']['wall_ms'],3),press_drain_ms=round(row['press_drain']['wall_ms'],3),release_ms=round(row['release']['wall_ms'],3),full=row['motion_full'],pan=row['samples'][-1]['pan_total'])
        totals=collections.defaultdict(float)
        for row in d['setup_trace']:totals[row['name']]+=row['exclusive_ns']/1e6
        result['setup'][name]=dict(total=d['setup']['cached_dialog_to_ready_ms'],exclusive_ms={k:round(v,3) for k,v in sorted(totals.items(),key=lambda kv:-kv[1])},accounted_ms=sum(totals.values()))
    pair['minimal_reduction_percent']=round(100*(1-pair['m1']['minimal']['stats']['median']/pair['baseline']['minimal']['stats']['median']),2)
    result['pairs'].append(pair)
assert all(t==all_tools[0] for t in all_tools),'tool hashes varied'
assert all(all(t==rows[0] for t in rows) for rows in version_hashes.values()),'product hashes varied'
result['validation']=dict(tool_hashes_equal=True,product_hashes_equal_per_version=True,formal_state_equal=True,callback_errors=[])
(folder/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
for i,pair in enumerate(result['pairs'],1):
    print('pair',i,'minimal reduction',pair['minimal_reduction_percent'])
    for version in ('baseline','m1'):print(version,pair[version])
for k,v in result['setup'].items():print('setup',k,round(v['total'],3),v['exclusive_ms'])
