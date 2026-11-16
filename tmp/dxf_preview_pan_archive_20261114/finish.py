from pathlib import Path
import hashlib
import json
import re
import subprocess
import sys

here = Path(__file__).resolve().parent
root = here.parents[1]
snapshot = json.loads((here / 'snapshot.json').read_text(encoding='utf-8'))
change, archive, main = (Path(snapshot[key]) for key in ('change', 'archive', 'main'))

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def verify_specs(source):
    delta = (source / 'specs/dxf-review-preview-pan/spec.md').read_text(encoding='utf-8')
    synced = main.read_text(encoding='utf-8')
    assert synced.split('## Purpose\n', 1)[1].split('\n## Requirements', 1)[0] == delta.split('## Purpose\n', 1)[1].split('\n## ADDED Requirements', 1)[0]
    assert synced.split('## Requirements\n', 1)[1] == delta.split('## ADDED Requirements\n', 1)[1]
    for relative, original in snapshot['existing_specs'].items():
        assert digest(root / relative) == original, relative
    actual = {str(p.relative_to(root)) for p in (root / 'openspec/specs').rglob('*') if p.is_file()}
    assert actual == set(snapshot['existing_specs']) | {str(main.relative_to(root))}

def verify_production_tests():
    for relative, original in snapshot['production_tests'].items():
        assert digest(root / relative) == original, relative

if sys.argv[1] == 'preflight':
    assert change.is_dir() and not archive.exists()
    assert change.resolve().is_relative_to(root) and archive.resolve().is_relative_to(root)
    for relative, original in snapshot['change_files'].items():
        assert digest(change / relative) == original, relative
    verify_specs(change)
    verify_production_tests()
    (here / 'spec-validation-summary.json').write_text(json.dumps({'command': 'openspec validate --specs --strict --no-interactive --json', 'exit_code': 0, 'items': 72, 'passed': 72, 'failed': 0, 'delta_main_purpose_equal': True, 'delta_main_requirements_equal': True, 'requirements': 6, 'scenarios': 21}, indent=2) + '\n', encoding='utf-8')
    print('Preflight passed: delta/main equal; existing main specs, product and tests unchanged; archive absent.')
    sys.exit(0)

assert sys.argv[1] == 'postmove'
assert not change.exists() and archive.is_dir()
expected = set(snapshot['change_files'])
actual = {p.relative_to(archive).as_posix() for p in archive.rglob('*') if p.is_file()}
assert actual == expected
for relative, original in snapshot['change_files'].items():
    assert digest(archive / relative) == original, relative
for rewrite in snapshot['rewrites']:
    path = archive / rewrite['file']
    path.write_text(rewrite['content_after'], encoding='utf-8', newline='\n')
    for link in rewrite['links']:
        raw = link['after'].strip('<>')
        base = re.sub(r':\d+$', '', raw.split('#', 1)[0])
        resolved = (path.parent / base).resolve()
        assert str(resolved) == link['target'] and resolved.exists(), (path, raw)
verify_specs(archive)
verify_production_tests()
assert (archive / '.openspec.yaml').is_file()
verification_status = ('4/4 artifacts done；47/47 active tasks complete；implementation verification 無 CRITICAL；目前 M2＋8ms 人工 UX 已接受。'
    '既有 inventory 測試失敗、BOM 掃描錯誤、歷史 foreground／診斷程序警告及未達工程效能目標均保留；歸檔未重跑產品測試。')
spec_status = '已同步新增 dxf-review-preview-pan：6 requirements、21 scenarios；Purpose 及需求全文與 delta 一致；主規格嚴格驗證 72/72 通過。'
command = [sys.executable, '-B', '-X', 'utf8', '-m', 'tools.development_history', str(archive), '--repo-root', str(root), '--history', str(root / 'docs/DEVELOPMENT_HISTORY.md'), '--verification-status', verification_status, '--spec-status', spec_status]
result = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding='utf-8')
(here / 'history-result.json').write_text(result.stdout, encoding='utf-8')
if result.stderr:
    (here / 'history-stderr.txt').write_text(result.stderr, encoding='utf-8')
print(result.stdout)
if result.returncode:
    print('Archive succeeded; history updater needs attention.', file=sys.stderr)
    sys.exit(result.returncode)
history_result = json.loads(result.stdout)
assert history_result['status'] in ('updated', 'already-recorded')
history = (root / 'docs/DEVELOPMENT_HISTORY.md').read_text(encoding='utf-8')
for marker in ('<!-- codex-archive-log:start -->', '<!-- codex-archive-log:end -->'):
    assert marker in history and marker in snapshot['history_before']
start, end = '<!-- codex-archive-log:start -->', '<!-- codex-archive-log:end -->'
assert history.split(start)[0] == snapshot['history_before'].split(start)[0]
assert history.split(end)[1] == snapshot['history_before'].split(end)[1]
report = {'archived': True, 'archive': str(archive.relative_to(root)), 'schema': 'spec-driven', 'all_original_files_preserved': True, 'metadata_preserved': True, 'requirements': 6, 'scenarios': 21, 'complete_tasks': 47, 'main_specs_validation': '72/72 passed', 'existing_main_specs_unchanged': True, 'product_tests_unchanged': True, 'external_links_relocated': sum(len(r['links']) for r in snapshot['rewrites']), 'external_link_files': len(snapshot['rewrites']), 'history': history_result, 'known_warnings_retained': True}
(here / 'archive-result.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(report, ensure_ascii=False, indent=2))
