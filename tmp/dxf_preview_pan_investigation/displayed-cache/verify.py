"""Verify the D10 negative exit and evidence; no Tk or product changes."""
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
assert summary['comparisons'] == 960 and summary['painted_comparisons'] == 720
assert summary['no_drain_controls'] == 240
assert summary['aggregate']['gdi_dwm/world_after_drain/wrong'] == 35
assert summary['aggregate']['none/world_after_drain/wrong'] == 51
assert summary['stale_composite_on_world'] == 86 and summary['stale_world_on_restored'] == 70
assert [row['clipped_count'] for row in summary['y1a']] == [0, 53, 26]
assert [row['world_items'] for row in summary['y1a']] == [1435, 351, 49]
assert len(summary['fixtures']) == 13
assert all(row['native_restore'] and row['hits_restore'] and row['exception_restore'] for row in summary['fixtures'])
for row in summary['raw_manifest']:
    assert digest(base/row['path']) == row['sha256']
for name, value in summary['sources'].items():
    assert digest(project/name) == value, name
archive = {}
for path in (base/'final-source').glob('*.py'):
    folder = 'tests' if path.name.startswith('test_') else 'tools'
    assert digest(path) == digest(project/folder/path.name)
    ast.parse(path.read_text(encoding='utf-8'))
    archive[path.name] = digest(path)
assert len(archive) == 8
ast.parse((project/'tools/investigate_dxf_displayed_cache.py').read_text(encoding='utf-8'))
old = json.loads((base.parent/'image-cache-v3-fixtures/fixtures.json').read_text())
assert old['disposition'] == 'fixture_rejected'
assert digest(project/'tools/dxf_preview_image_cache_experiment.py') == old['experiment_sha256']
tasks = (change/'tasks.md').read_text(encoding='utf-8')
done, pending = (len(re.findall(pattern, tasks, re.M)) for pattern in (r'^- \[x\]', r'^- \[ \]'))
assert (done, pending) == (42, 7), (done, pending)
for number in range(1, 5):
    assert f'- [x] 13.{number} ' in tasks
assert '- [ ] 11.2 ' in tasks and '- [ ] 11.3 ' in tasks
links = 0
for path in change.rglob('*.md'):
    for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', path.read_text(encoding='utf-8')):
        if '://' in link or link.startswith('#'):
            continue
        assert (path.parent/link.split('#')[0]).resolve().exists(), (path, link)
        links += 1
denial = subprocess.run([sys.executable, '-B', '-X', 'utf8',
    str(project/'tools/benchmark_dxf_preview_image_cache.py'), '--image-cache',
    '--gate-report', str(base.parent/'image-cache-v2-equality/pixel-gate.json'),
    '--fixture-report', str(base/'fixtures-final/diagnosis.json')],
    cwd=project, capture_output=True, encoding='utf-8')
assert denial.returncode != 0 and 'gates must pass' in denial.stderr
report = dict(scope='D10 complete; current displayed-Canvas capture candidate rejected',
    tasks=dict(complete=done, total=done+pending), archive=archive,
    local_links_checked=links, raw_manifest=summary['raw_manifest'],
    product_unchanged={name: value for name, value in summary['sources'].items() if name.startswith('dxf_import/')},
    failed_prototype_unchanged=old['experiment_sha256'],
    diagnostic_report_cannot_enable_image_timing=True, timing_denial=denial.stderr.strip())
(base/'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print('PASS: 960 independent comparisons, source/archive/SHA, normal and exception restores,', links,
      'links, 42/49 tasks, diagnostic timing refusal; product unchanged')
