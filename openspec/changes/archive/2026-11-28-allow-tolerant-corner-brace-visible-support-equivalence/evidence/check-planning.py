"""Read-only planning QA; writes reports only inside this change's evidence.

閱讀導航：P0 現在必讀 consistency-review；P1 實作前閱讀 tasks／delta specs；
P2 需要時再讀 protected-before／source-index。此檔不執行 implementation。
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess
from collections import defaultdict

CHANGE = Path(__file__).resolve().parents[1]
ROOT = CHANGE.parents[2]
OUT = CHANGE/'evidence'
NAME = CHANGE.name


def save(name, obj):
    (OUT/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def scan():
    paths = set()
    for area in ('dxf_import', 'bracing_optimizer', 'tests', 'docs', 'openspec', 'assets', 'sample_dxf', 'project_cases'):
        for p in (ROOT/area).rglob('*'):
            if p.is_file() and not any(x in p.parts for x in ('__pycache__', '.pytest_cache', NAME)):
                paths.add(p)
    paths.update(p for p in ROOT.iterdir() if p.is_file())
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


before = json.loads((OUT/'protected-before.json').read_text(encoding='utf-8'))
after = scan()
drift = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
assert not drift, drift
sources = json.loads((OUT/'source-index.json').read_text(encoding='utf-8'))['sources']
assert all(sha(ROOT/s['path']) == s['sha256'] for s in sources)

docs = list(CHANGE.rglob('*.md'))
missing = []
generated_reports = {OUT/name for name in ('planning-checks.json', 'strict-validation.json', 'openspec-status.json')}
for p in docs:
    t = p.read_text(encoding='utf-8')
    assert all(s in t for s in ('閱讀導航', '現在必讀', '實作前閱讀', '需要時再讀')), p
    assert '<!-- FOURTEEN_TABLE -->' not in t
    for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', t):
        if link.startswith(('http:', 'https:', '#')):
            continue
        path = link.split('#')[0].strip('<>')
        target = (p.parent/path).resolve()
        if not target.exists() and target not in generated_reports:
            missing.append((str(p.relative_to(CHANGE)), link))
assert not missing, missing

tasks = (CHANGE/'tasks.md').read_text(encoding='utf-8')
pending = re.findall(r'^- \[ \] (\d+\.\d+) ', tasks, re.M)
assert len(pending) == len(set(pending)) and pending
assert not re.findall(r'^- \[[xX]\]', tasks, re.M)

def blocks(text):
    return {b.splitlines()[0][len('### Requirement: '):]: b
            for b in re.split(r'(?=^### Requirement: )', text, flags=re.M)
            if b.startswith('### Requirement: ')}

specs = []
old_scenarios = 0
for p in sorted((CHANGE/'specs').glob('*/spec.md')):
    t = p.read_text(encoding='utf-8')
    original = blocks((ROOT/'openspec/specs'/p.parent.name/'spec.md').read_text(encoding='utf-8'))
    changed = blocks(t.split('## MODIFIED Requirements\n', 1)[1].split('## ADDED Requirements', 1)[0])
    renames = dict(re.findall(r'- FROM: `### Requirement: (.*?)`\n- TO: `### Requirement: (.*?)`', t))
    for new, b in changed.items():
        old = next((a for a, z in renames.items() if z == new), new)
        assert old in original, (p, old)
        prior = re.findall(r'^#### Scenario: (.*)', original[old], re.M)
        current = re.findall(r'^#### Scenario: (.*)', b, re.M)
        assert all(s in current for s in prior), (p, old, set(prior)-set(current))
        old_scenarios += len(prior)
    specs.append({'capability': p.parent.name, 'modified_requirements': len(changed),
                  'renames': len(renames), 'scenarios': len(re.findall(r'^#### Scenario:', t, re.M))})
assert len(specs) == 4

groups = defaultdict(set)
edges = defaultdict(int)
for row in csv.DictReader((ROOT/'tmp/y05_tiny_overlap_20261123/17-direct-support-alias-edges.csv').open(encoding='utf-8-sig')):
    groups[row['epsilon']].add((row['root'], row['retained_base_index']))
    edges[row['epsilon']] += 1
group_counts = {k: {'direct_alias_edges': edges[k], 'representatives_with_aliases': len(v)} for k, v in groups.items()}
assert group_counts['1e-10'] == {'direct_alias_edges': 3559, 'representatives_with_aliases': 1302}
save('derived-group-counts.json', group_counts)
rows = list(csv.DictReader((OUT/'30-fourteen-correspondences.csv').open(encoding='utf-8-sig')))
assert len(rows) == 42
rows = [r for r in rows if r['epsilon'] == '1e-10']
assert len(rows) == 14 and all(r['accepted_disappearance'] == 'False' for r in rows)
zero_alias_unchanged = sum(r['selected_alias_support_count'] == '0' and r['old_signature'] == r['retained_signatures'] for r in rows)
assert zero_alias_unchanged == 7

status = subprocess.run(['openspec.cmd', 'status', '--change', NAME, '--json'], cwd=ROOT,
                        capture_output=True, text=True, encoding='utf-8', check=True)
state = json.loads(status.stdout)
save('openspec-status.json', state)
assert all(a['status'] == 'done' for a in state['artifacts'])
validation = subprocess.run(['openspec.cmd', 'validate', NAME, '--strict', '--json'], cwd=ROOT,
                            capture_output=True, text=True, encoding='utf-8')
save('strict-validation.json', {'command': f'openspec validate {NAME} --strict --json',
                              'exit_code': validation.returncode, 'stdout': validation.stdout, 'stderr': validation.stderr})
assert validation.returncode == 0, validation.stdout + validation.stderr

def outside_change(text):
    return sorted(x for x in text.splitlines() if f'openspec/changes/{NAME}/' not in x)

git_now = subprocess.run(['git', 'status', '--porcelain=v1', '-uall'], cwd=ROOT,
                         capture_output=True, text=True, encoding='utf-8', check=True).stdout
assert outside_change(git_now) == outside_change((OUT/'git-status-before.txt').read_text(encoding='utf-8'))
assert before == scan()
result = {'planning_only': True, 'production_tests_main_specs_archives_data_unchanged': True,
          'protected_files': len(before), 'protected_drift': drift,
          'protected_manifest_sha256': hashlib.sha256(json.dumps(after, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest(),
          'research_sources_verified': len(sources), 'markdown_files': len(docs), 'missing_file_links': missing,
          'implementation_tasks': len(pending), 'checked_tasks': 0, 'specs': specs,
          'original_scenario_titles_preserved': old_scenarios,
          'total_delta_scenarios': sum(s['scenarios'] for s in specs),
          'existing_fourteen_details': 14, 'unchanged_subjects_without_selected_alias': zero_alias_unchanged,
          'strict_validation_exit_code': validation.returncode,
          'outside_change_git_status_unchanged': True,
          'applied': False, 'archived': False,
          'limitations': 'Planning structure and scope checks only; no production tests, new counterfactual or performance runs executed.'}
save('planning-checks.json', result)
assert all(p.exists() for p in generated_reports)
print(json.dumps(result, ensure_ascii=True))
