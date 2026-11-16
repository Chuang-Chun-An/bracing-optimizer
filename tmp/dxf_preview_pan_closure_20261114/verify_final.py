"""Evidence-based final OpenSpec implementation verification, no test waivers."""
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
OLD = ROOT/'tmp/dxf_preview_pan_closure_20261113'
CHANGE = ROOT/'openspec/changes/optimize-dxf-preview-pan'

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

mapping_tree = ast.parse((OLD/'verify_implementation.py').read_text(encoding='utf-8'))
mapping = next(ast.literal_eval(node.value) for node in mapping_tree.body
               if isinstance(node, ast.Assign) and any(
                   isinstance(target, ast.Name) and target.id == 'MAPPING' for target in node.targets))
spec = (CHANGE/'specs/dxf-review-preview-pan/spec.md').read_text(encoding='utf-8')
scenarios = re.findall(r'^#### Scenario: (.+)$',spec,re.M)
assert set(scenarios) == set(mapping)
definitions = {}
for path in (ROOT/'tests').glob('test_dxf_preview_pan*.py'):
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'):
            definitions[node.name] = f'{path.relative_to(ROOT)}:{node.lineno}'
coverage = {scenario: [definitions[item] if item.startswith('test_')
                       else str(OLD.relative_to(ROOT)/item) for item in mapping[scenario]]
            for scenario in scenarios}
critical, warnings = [], []
tasks = (CHANGE/'tasks.md').read_text(encoding='utf-8')
checks = re.findall(r'^- \[([ xX])\] (.+)$',tasks,re.M)
critical += [f'Incomplete product task: {description}' for state,description in checks if state.lower() != 'x']
for identity in ('11.2','11.3','14.1','14.2','14.3','14.4','14.5'):
    assert not re.search(r'^- \[[xX]\] '+re.escape(identity)+r'\s',tasks,re.M)
    assert re.search(r'^- \*\*'+re.escape(identity)+r' — (Rejected|Deferred)',tasks,re.M)

results = {}
for label,path in [('focused',OLD/'focused-native.json'),
                   ('final',OUT/'final-foreground.json'),('boundaries',OUT/'boundaries.json')]:
    data=read(path)
    results[label]={'path':str(path.relative_to(ROOT)),'run':data['run'],
                    'failures':len(data['failures']),'errors':len(data['errors']),'skipped':len(data['skipped'])}
    if data['skipped']:
        critical.append(f'Required tests skipped: {label}')
    for test,trace in data['failures']+data['errors']:
        if 'test_diagnostic_code_inventory_has_one_explicit_description_source' in test:
            warnings.append('Existing WALER_CONTACT_GEOMETRY_POLICY diagnostic inventory mismatch remains; not modified.')
        elif label == 'boundaries' and 'U+FEFF' in trace:
            warnings.append('Existing tmp/y1a_waler_diagnosis/probe_review.py BOM prevents one AST scan; not modified.')
        else:
            critical.append(f'Current unresolved failure: {test}')
    for module,digest in data.get('test_hashes',{}).items():
        assert hashlib.sha256((ROOT/'tests'/f'{module}.py').read_bytes()).hexdigest()==digest
assert results['final']['run']==429 and results['boundaries']['run']==16 and results['focused']['run']==58

observations=[json.loads(line) for line in (OUT/'foreground-observations.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(observations)==32
pairs=[]
for before,after in zip(observations[::2],observations[1::2]):
    assert (before['case'],before['state'],before['action'])==(after['case'],after['state'],after['action'])
    pairs.append({'case':before['case'],'state':before['state'],'action':before['action'],
                  'before':before['foreground'],'after':after['foreground'],
                  'same':before['foreground']['hwnd']==after['foreground']['hwnd']})
    assert before['foreground']['hwnd'] and after['foreground']['hwnd']
    if not pairs[-1]['same']:
        critical.append(f"Foreground changed: {before['state']}/{before['action']}")
(OUT/'foreground-pairs.json').write_text(json.dumps(pairs,ensure_ascii=False,indent=2),encoding='utf-8')
assert any(row['state']=='not-created' and row['action']=='keyboard' for row in pairs)
warnings.append('2026-11-13 foreground failure retained. Latest full suite passes the same assertions and 16/16 observed before/after pairs; historical root cause remains unknown, not claimed fixed.')
warnings.append('Two historical timed-thread-dump processes terminated abnormally; logs retained. No cause is inferred from disabling that diagnostic.')

manual=read(OLD/'manual-ux.json')
assert manual['accepted'] and manual['all_requested_scenarios_checked']
assert manual['date']=='2026-11-14' and manual['does_not_waive_regression_failure']
benchmark=read(OLD/'product-summary.json')
assert len(benchmark['runs'])==3
reference=read(OLD/'product-1.json')
for name,digest in reference['source_hashes'].items():
    assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest
assert manual['source_hashes']==reference['source_hashes']
for run in benchmark['runs']:
    raw_path=OLD/f"product-{run['run']}.json"
    assert hashlib.sha256(raw_path.read_bytes()).hexdigest()==run['raw_sha256']
    data=read(raw_path)
    assert data['formal_state_equal'] and not data['callback_errors']
    assert all(row['release_full']==1 for row in data['prepared_probe'])
equality=read(OLD/'product-equality.json')
assert equality['formal_state_equal'] and not equality['callback_errors']
assert sum(len(row['samples']) for row in equality['prepared_probe'])==72
assert all(row['verify_each'] for row in equality['prepared_probe'])
warnings.append('33/50 ms and original 75% initial engineering target not met. Latest benchmark 231.900–305.515 ms is retained separately from accepted manual UX; cross-day difference and old ready +24% remain unexplained.')

before=read(OUT/'before.json')
changed=[name for name,digest in before.items() if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest]
product_changes=[name for name in changed if name.startswith(('dxf_import','bracing_optimizer','tests','tools'))]
assert not product_changes,product_changes
report={'date':'2026-11-14','requirements':len(re.findall(r'^### Requirement:',spec,re.M)),
        'scenarios':coverage,'task_count':len(checks),'completed_tasks':sum(state.lower()=='x' for state,_ in checks),
        'suite_results':results,'manual_accepted':True,'foreground_pairs':len(pairs),
        'critical':critical,'warnings':warnings,'changed_existing_files_this_turn':changed,
        'production_and_tests_unchanged':True,'archived':False,
        'note':'Current test results supersede no historical failure; every original failure remains in its raw log.'}
(OUT/'implementation-verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({key:report[key] for key in ('requirements','task_count','completed_tasks','suite_results','critical')},ensure_ascii=False))
