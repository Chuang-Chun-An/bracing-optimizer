"""Summarize preserved product pairs without modifying any raw measurement."""
import ast
import hashlib
import json
import math
from pathlib import Path
import statistics

base = Path(__file__).parent
folder = base/'m2-product-final'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
def stats(values):
    ordered = sorted(values)
    return dict(n=len(values), median=statistics.median(values),
                p95_nearest_rank=ordered[math.ceil(.95*len(values))-1], max=max(values))

reports = {(side, i): read(folder/f'{side}-{i}.json') for side in ('before','after') for i in range(1,4)}
reference = reports['after',1]
manifest = dict(order=['before-1','after-1','after-2','before-2','before-3','after-3'],
    note='Raw prepared_limits is obsolete generic experiment metadata. All rows margin=null: product_only=True, no prototype patch. Actual product constants verified below. Raw files are preserved.', runs={})
for (side,i), d in reports.items():
    root = Path(d['module_root'])
    constants = {}
    tree = ast.parse((root/'dxf_import/dialog.py').read_text(encoding='utf-8-sig'))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.startswith('PREVIEW_PAN_PREPARE_'):
                    constants[target.id] = ast.literal_eval(node.value)
    for p,h in d['source_hashes'].items():
        path = Path(p) if Path(p).is_absolute() else root/p
        assert sha(path) == h, path
    for key in ('source_sha256','bounds','canvas','tk','scaling','tool_hashes'):
        assert d[key] == reference[key], key
    assert d['formal_state_equal'] and not d['callback_errors']
    assert all(r['margin'] is None and r['release_full']==1 for r in d['prepared_probe'])
    manifest['runs'][f'{side}-{i}'] = dict(raw_sha256=sha(folder/f'{side}-{i}.json'),
        product_constants=constants, source_hashes=d['source_hashes'], tool_hashes=d['tool_hashes'])

# Reconstruct the exact benchmark revision used by these six raw files.
archive = folder/'tool-source'
archive.mkdir(exist_ok=True)
for name,h in reference['tool_hashes'].items():
    archived = archive/name
    source = archived.read_bytes() if archived.exists() else (Path('tools')/name).read_bytes()
    if name == 'benchmark_dxf_preview_pan.py' and hashlib.sha256(source).hexdigest() != h:
        new = b"""                if args.product_pan_probe:
                    report['product_preparation'] = dict(
                        margin=getattr(dialog, 'PREVIEW_PAN_PREPARE_MARGIN', 0.),
                        max_items=getattr(dialog, 'PREVIEW_PAN_PREPARE_MAX_ITEMS', None),
                        max_ratio=getattr(dialog, 'PREVIEW_PAN_PREPARE_MAX_RATIO', None))
                else:
                    report['prepared_limits'] = dict(margins=[0., .1, .25], items=5000,
                                                    normal_item_factor=4, extra_working_set_mib=32)"""
        old = b"""                report['prepared_limits'] = dict(margins=[0., .1, .25], items=5000,
                                                normal_item_factor=4, extra_working_set_mib=32)"""
        source = source.replace(b'\r\n', b'\n').replace(new, old)
    assert hashlib.sha256(source).hexdigest() == h, name
    (archive/name).write_bytes(source)
manifest['tool_archive_verified'] = True

summary = dict(paths={}, setup={}, native_calls={})
for group in ('sustained','recenter','dense','large_jump','reverse'):
    paired=[]
    for i in range(1,4):
        pair={}
        for side in ('before','after'):
            r = next(r for r in reports[side,i]['prepared_probe'] if r['group']==group)
            values=[s['wall_ms'] for s in (r['samples'][1:] if len(r['samples'])>3 else r['samples'])]
            pair[side]=dict(stats=stats(values), raw_ms=[s['wall_ms'] for s in r['samples']],
                motion_full=r['motion_full'], motion_count=len(r['samples']), ready=r['ready']['wall_ms'],
                first_since_press=r['samples'][0]['since_press_ms'], first_motion=r['samples'][0]['wall_ms'],
                press_drain=r['press_drain']['wall_ms'], release=r['release']['wall_ms'],
                release_full=r['release_full'], peak_items=r['peak_items'], memory=r['memory'])
        pair['median_reduction_pct']=(1-pair['after']['stats']['median']/pair['before']['stats']['median'])*100
        paired.append(pair)
    summary['paths'][group]=paired
for side in ('before','after'):
    summary['setup'][side]=[dict(reports[side,i]['setup'],ready_memory=reports[side,i]['ready_memory']) for i in range(1,4)]
    native=read(base/f'm2-native-calls-{side}.json')
    summary['native_calls'][side]=[dict(group=r['group'],counts=r['native_calls'],full=r['full_rebuilds'],release_full=r['release_full_rebuilds']) for r in native['groups']]
for name,d in [('summary.json',summary),('runtime-manifest.json',manifest)]:
    (folder/name).write_text(json.dumps(d,indent=2),encoding='utf-8')
print('Verified six source manifests, shared measurement tool hashes and archived exact tool source.')
for group,pairs in summary['paths'].items():
    print(group)
    for p in pairs:
        print('  ',*[s+': '+str({k:p[s][k] for k in ('stats','motion_full','ready','first_since_press','press_drain','release','peak_items','memory')}) for s in ('before','after')])
print('setup',summary['setup'])
print('native',summary['native_calls'])
