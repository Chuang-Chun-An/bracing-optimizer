"""Capture focused metadata-delta checks separately from the running full suite."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys


home = Path(__file__).resolve().parent
modules = (
    'tests.test_corner_brace_source_audit',
    'tests.test_corner_brace_body_disposition',
    'tests.test_corner_brace_body_selection_activation',
    'tests.test_corner_brace_body_group_selection',
    'tests.test_corner_brace_body_ranking',
    'tests.test_corner_brace_active_body_view',
)
log = home / 'g4-runtime-source-audit-focused.txt'
if log.exists():
    transport_log = log.with_name('g4-runtime-source-audit-focused-powershell-transport.txt')
    if not transport_log.exists():
        log.rename(transport_log)
command = [sys.executable, '-m', 'unittest', *modules, '-v']
with log.open('w', encoding='utf8') as stream:
    stream.write('Command: ' + ' '.join(command) + '\n\n')
    stream.flush()
    completed = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT, check=False)
text = log.read_text(encoding='utf8')
assert completed.returncode == 0, text[-2000:]
assert 'Ran 70 tests' in text and text.rstrip().endswith('OK')
backup = home / 'tmp/pre-g4-audit-delta'
rows = {}
for relative in ('dxf_import/corner_brace_body_disposition.py',
                 'dxf_import/corner_brace_activation.py', 'tests/test_corner_brace_source_audit.py'):
    value = Path(relative).read_bytes()
    old = backup / relative
    before = old.read_bytes() if old.exists() else None
    rows[relative] = {
        'before_sha256': hashlib.sha256(before).hexdigest() if before is not None else None,
        'before_bytes': len(before) if before is not None else None,
        'after_sha256': hashlib.sha256(value).hexdigest(), 'after_bytes': len(value),
    }
summary = {
    'delta': 'G4 inert runtime provenance metadata only',
    'command': command, 'returncode': completed.returncode,
    'focused_tests': 70, 'passed': 70, 'failed': 0, 'errors': 0, 'skipped': 0,
    'production_and_test_hashes': rows,
    'full_suite_snapshot_reference': 'implementation-integrity-summary.json (pre-G4 source hashes)',
    'original_copies_and_hashes': 'tmp/pre-g4-audit-delta/manifest.json',
    'actual_18B0_probe': 'g4-runtime-source-audit-18b0.json',
    'no_geometry_selection_or_authority_rule_changes': True,
    'no_full_suite_or_four_asset_formal_capture_rerun_claim_for_this_delta': True,
    'performance_conclusion': 'inconclusive',
}
(home / 'g4-runtime-source-audit-summary.json').write_text(
    json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps(summary, ensure_ascii=False, indent=2))
