"""Summarize one-off audit evidence; writes only beside this script."""
from pathlib import Path
import json,collections,statistics,hashlib,re
OUT=Path(__file__).parent;ROOT=OUT.parents[1]
r=json.loads((OUT/'raw.json').read_text(encoding='utf-8'))
s=json.loads((OUT/'supplement.json').read_text(encoding='utf-8'))
def groups(samples):
    g=collections.defaultdict(list)
    for x in samples:
        if not x['name'].startswith('diagnostic'):g[x['name']].append(x)
    return {k:{'n':len(v),'median_total_ms':statistics.median(x['total_ms'] for x in v),
               'min_total_ms':min(x['total_ms'] for x in v),'max_total_ms':max(x['total_ms'] for x in v),
               'full_count':sum(x['full'] for x in v)} for k,v in g.items()}
result={'primary':groups(r['samples']),'supplement':groups(s['samples']),
        'formal_equal':[r['formal_state_equal'],s['formal_state_equal']],
        'primary_file_hashes_unchanged':r['files_unchanged'],'callback_errors':r['errors']+s['errors'],
        'product_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
          [ROOT/'dxf_import/dialog.py',ROOT/'dxf_import/preview.py',ROOT/'dxf_import/preview_pan.py',ROOT/'bracing_optimizer/presentation/cad_view_interaction.py']},
        'test_results':{}}
for name in ('focused.log','review.log'):
    p=OUT/name
    if p.exists():
        content=p.read_text(encoding='utf-16' if p.read_bytes().startswith(b'\xff\xfe') else 'utf-8-sig')
        result['test_results'][name]={'summary':re.findall(r'Ran \d+ tests in [\d.]+s|FAILED \([^\n]+\)|^OK$',content,re.M),
                                    'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
(OUT/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result['test_results'],ensure_ascii=False))
