"""Static/provenance checks; never opens a Tk window."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

project = Path(__file__).resolve().parents[2]
base = project/'tmp/dxf_preview_pan_investigation'
change = project/'openspec/changes/optimize-dxf-preview-pan'
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
expected = {
    'dxf_import/dialog.py': '37e4c996fa53d71396dedf56e0ac0456f9198f4245f155e7fcc22d6efa01e61e',
    'dxf_import/preview.py': 'c27dccd261224189be6a340f060e72f4d534f6e8040056ddca31107711e4c6b1',
    'dxf_import/preview_pan.py': 'b4d010c2875861f3ed09bf4484c3e02344992a8e6473aaa8129a9595161ca44b',
}
for name, sha in expected.items():
    assert digest(project/name) == sha, name

tool_names = ('probe_dxf_preview_image_cache.py', 'dxf_preview_image_cache_experiment.py',
    'probe_dxf_preview_image_fixtures.py', 'probe_dxf_preview_image_resources.py',
    'benchmark_dxf_preview_image_cache.py')
for name in tool_names:
    ast.parse((project/'tools'/name).read_text(encoding='utf-8'))

links = 0
for name in ('proposal.md', 'design.md', 'tasks.md', 'performance-report.md',
             'verification-report.md', 'image-cache-prototype-report.md',
             'specs/dxf-review-preview-pan/spec.md'):
    path = change/name
    for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
        if '://' in link or link.startswith('#'):
            continue
        target = (path.parent/link.split('#')[0]).resolve()
        assert target.exists(), (name, link)
        links += 1

tasks = (change/'tasks.md').read_text(encoding='utf-8')
complete = len(re.findall(r'^- \[x\]', tasks, re.M))
pending = len(re.findall(r'^- \[ \]', tasks, re.M))
assert (complete, pending) == (35, 7), (complete, pending)
failed = json.loads((base/'image-cache-v3-fixtures/fixtures.json').read_text())
prototype = project/'tools/dxf_preview_image_cache_experiment.py'
assert failed['disposition'] == 'fixture_rejected'
assert failed['experiment_sha256'] == digest(prototype)
assert digest(base/'image-cache-v3-fixtures/experiment-source.py') == digest(prototype)
last = failed['rows'][-1]
assert last['configuration'] == 'role-hidden'
row = last['result']['rows'][-1]
assert row['name'] == 'fractional-ready' and row['different_pixels'] == 329482
assert row['hits_equal'] and row['hit_counts'] == [0, 2, 0]

denial = subprocess.run([sys.executable, '-B', '-X', 'utf8',
    str(project/'tools/benchmark_dxf_preview_image_cache.py'), '--image-cache',
    '--gate-report', str(base/'image-cache-v2-equality/pixel-gate.json'),
    '--fixture-report', str(base/'image-cache-v3-fixtures/fixtures.json')],
    cwd=project, capture_output=True, text=True, encoding='utf-8')
assert denial.returncode != 0 and 'gates must pass' in denial.stderr

report = dict(product_unchanged=expected, syntax_checked=list(tool_names),
    local_links_checked=links, tasks=dict(complete=complete, pending=pending),
    rejected_prototype_sha256=digest(prototype), failed_frame=row,
    image_timing_correctly_refused=True, timing_denial=denial.stderr.strip(),
    current_tool_hashes={name: digest(project/'tools'/name) for name in tool_names})
(base/'image-cache-final-verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('PASS: unchanged product, five tool syntaxes,', links, 'links, 35/42 tasks, failed SHA, timing refusal')
