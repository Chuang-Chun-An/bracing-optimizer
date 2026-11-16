"""Verify evidence and scope for the completed D9 investigation, not adoption."""
import ast
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

base = Path(__file__).parent
project = base.parents[2]
change = project/'openspec/changes/optimize-dxf-preview-pan'
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
summary = json.loads((base/'summary.json').read_text())
assert summary['primary_captures'] == 1440 and summary['different_before_after'] == 0
assert summary['stale_initial_frames'] == 240
assert summary['fixture_diagnostics']['fixture-postflush']['observed'] == 'fixture_rejected'
black = summary['fixture_diagnostics']['fixture-postflush']['black_cache_captures']
assert len(black) == 1 and black[0]['background'] == 'white' and black[0]['clone_items'] == 6
assert black[0]['before_sha256'] == black[0]['after_sha256']
assert summary['fixture_diagnostics']['fixture-warm-postflush']['observed'] == 'fixture_pass'
assert summary['fixture_diagnostics']['fixture-warm-postflush']['frames'] == 208
for name, sha in summary['product_hashes'].items():
    assert digest(project/name) == sha
old = json.loads((base.parent/'image-cache-v3-fixtures/fixtures.json').read_text())
assert digest(project/'tools/dxf_preview_image_cache_experiment.py') == old['experiment_sha256']
assert old['disposition'] == 'fixture_rejected'

tools = ('investigate_dxf_preview_capture.py', 'trace_dxf_preview_capture_fixture.py', 'check_dxf_capture_rejection.py')
for name in tools:
    ast.parse((project/'tools'/name).read_text(encoding='utf-8'))
links = 0
for path in change.rglob('*.md'):
    for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
        if '://' in link or link.startswith('#'):
            continue
        assert (path.parent/link.split('#')[0]).resolve().exists(), (path, link)
        links += 1
tasks = (change/'tasks.md').read_text(encoding='utf-8')
done = len(re.findall(r'^- \[x\]', tasks, re.M))
pending = len(re.findall(r'^- \[ \]', tasks, re.M))
assert (done, pending) == (38, 7), (done, pending)
denial = subprocess.run([sys.executable, '-B', '-X', 'utf8',
    str(project/'tools/benchmark_dxf_preview_image_cache.py'), '--image-cache',
    '--gate-report', str(base.parent/'image-cache-v2-equality/pixel-gate.json'),
    '--fixture-report', str(base/'fixture-warm-postflush/fixtures.json')],
    cwd=project, capture_output=True, encoding='utf-8')
assert denial.returncode != 0 and 'gates must pass' in denial.stderr

report = dict(scope='D9 diagnosis complete; current capture route still rejected',
    tasks=dict(complete=done, total=done+pending), product_unchanged=summary['product_hashes'],
    failed_prototype_unchanged=digest(project/'tools/dxf_preview_image_cache_experiment.py'),
    syntax_checked=list(tools), local_links_checked=links,
    diagnostic_report_cannot_enable_image_timing=True, timing_denial=denial.stderr.strip(),
    tool_hashes={name: digest(project/'tools'/name) for name in tools},
    raw_manifest=summary['manifest'])
(base/'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('PASS: D9 evidence, original failure and product SHA, three tool syntaxes,', links,
      'links, 38/45 tasks, diagnostic timing refusal')
