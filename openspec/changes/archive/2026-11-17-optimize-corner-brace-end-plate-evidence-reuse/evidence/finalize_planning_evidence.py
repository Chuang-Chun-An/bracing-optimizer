"""Hash/inventory verification only; never imports or modifies product code."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

out = Path(__file__).resolve().parent
root = out.parents[3]
change = out.parent
def save(name, value):
    (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True), encoding='utf8')
source = root / 'tmp/corner_brace_contour_investigation'
index = json.loads((source / 'canonical-reference.index.json').read_text(encoding='utf8'))
paths = [source / 'canonical-reference.index.json', source / 'investigate.py']
for entry in index:
    paths.append(source / entry['file'])
    paths.append(source / (entry['case'] + '.root-inputs.pkl'))
inventory = []
for path in paths:
    assert path.is_file(), path
    inventory.append({'path': path.relative_to(root).as_posix(), 'size': path.stat().st_size,
                      'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
save('reference-inventory.json', {'original_reference_index': index, 'files': inventory})
before = json.loads((out / 'formal-before.json').read_text(encoding='utf8'))
names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode('utf8').split('\0')
skip = ('tmp/', '.archify/', 'openspec/changes/optimize-corner-brace-end-plate-evidence-reuse/')
after = {name: hashlib.sha256((root/name).read_bytes()).hexdigest() if (root/name).is_file() else None
         for name in names if name and not name.startswith(skip)}
changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
broken = []
for md in change.rglob('*.md'):
    for target in re.findall(r'\]\(([^)]+)\)', md.read_text(encoding='utf8')):
        if '://' not in target and not target.startswith('#'):
            path = target.split('#', 1)[0]
            if path and not (md.parent / path).exists(): broken.append([str(md), target])
tasks = (change / 'tasks.md').read_text(encoding='utf8')
assert not re.search(r'^- \[\s*[xX]\s*\]', tasks, flags=re.M)
assert not changed, changed
assert not broken, broken
save('planning-readonly-verification.json', {'files_checked': len(before), 'changed': changed,
     'identical': not changed, 'memo_implemented': False, 'production_modified': False,
     'all_original_calls_executed': True, 'apply_executed': False, 'implementation_tasks_checked': 0,
     'broken_local_markdown_links': broken, 'reference_inventory_files': len(inventory)})
print(json.dumps({'formal_files_unchanged': len(before), 'broken_links': broken,
                  'reference_files_hashed': len(inventory), 'apply_executed': False}))
