import ast
import hashlib
import json
import math
from pathlib import Path
import statistics

base=Path(__file__).parent
folder=base/'timer8-product-final'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
reports={(s,i):read(folder/f'{s}-{i}.json') for s in ('before','after') for i in (1,2,3)}
reference=reports['after',1]
archive=folder/'tool-source'
archive.mkdir(exist_ok=True)
for name,h in reference['tool_hashes'].items():
 p=Path('tools')/name
 assert sha(p)==h,p
 (archive/name).write_bytes(p.read_bytes())
summary=dict(paths={},setup={})
manifest=dict(order=['before-1','after-1','after-2','before-2','before-3','after-3'],runs={})
for (side,i),d in reports.items():
 root=Path(d['module_root'])
 for key in ('source_sha256','bounds','canvas','tk','scaling','tool_hashes','product_preparation'):
  assert d[key]==reference[key],key
 for key,h in d['source_hashes'].items():
  p=Path(key) if Path(key).is_absolute() else root/key
  assert sha(p)==h,p
 constants=[]
 for n in ast.walk(ast.parse((root/'dxf_import/preview.py').read_text(encoding='utf-8'))):
  if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='PAN_INTERVAL_MS' for t in n.targets):
   constants.append(ast.literal_eval(n.value))
 assert constants==([16] if side=='before' else [8]),constants
 assert d['formal_state_equal'] and not d['callback_errors']
 manifest['runs'][f'{side}-{i}']=dict(raw_sha256=sha(folder/f'{side}-{i}.json'),timer_ms=constants[0],
  source_hashes=d['source_hashes'],tool_hashes=d['tool_hashes'])
for name in ('sustained','recenter','dense','large_jump','reverse'):
 pairs=[]
 for i in (1,2,3):
  pair={}
  for side in ('before','after'):
   r=next(r for r in reports[side,i]['prepared_probe'] if r['group']==name)
   assert r['release_full']==1
   vals=[s['wall_ms'] for s in (r['samples'][1:] if len(r['samples'])>3 else r['samples'])]
   pair[side]=dict(n=len(vals),median=statistics.median(vals),
    p95_nearest_rank=sorted(vals)[math.ceil(.95*len(vals))-1],max=max(vals),
    raw_ms=[s['wall_ms'] for s in r['samples']],motion_full=r['motion_full'],
    motions=len(r['samples']),first_ms=r['samples'][0]['since_press_ms'],
    press_drain_ms=r['press_drain']['wall_ms'],ready_ms=r['ready']['wall_ms'],
    release_ms=r['release']['wall_ms'],peak_items=r['peak_items'],memory=r['memory'])
  pair['median_reduction_pct']=100*(1-pair['after']['median']/pair['before']['median'])
  pairs.append(pair)
 summary['paths'][name]=pairs
for side in ('before','after'):
 summary['setup'][side]=[reports[side,i]['setup'] for i in (1,2,3)]
for name,d in [('summary.json',summary),('runtime-manifest.json',manifest)]:
 (folder/name).write_text(json.dumps(d,indent=2),encoding='utf-8')
for name,pairs in summary['paths'].items():
 print(name)
 for p in pairs:
  print({s:{k:p[s][k] for k in ('median','p95_nearest_rank','max','motion_full','first_ms','press_drain_ms','ready_ms','release_ms','peak_items')} for s in ('before','after')},'reduction',p['median_reduction_pct'])
print('setup',summary['setup'])
print('peaks MiB',{side:[round(summary['paths']['sustained'][i][side]['memory']['peak_working_set']/2**20,3) for i in (0,1,2)] for side in ('before','after')})
print('Verified six raw/source/timer/tool manifests; exact tool source archived.')
