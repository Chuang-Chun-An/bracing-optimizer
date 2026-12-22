"""Compare the fixed dirty-workspace manifest, permitting this change only."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from capture_baseline import manifest, write_json

HERE = Path(__file__).resolve().parent
before = json.loads((HERE / 'before/source-asset-reference-manifest.json').read_text(
    encoding='utf-8'))['files']
after = manifest()
allowed = {
    'dxf_import/corner_brace_activation.py', 'dxf_import/corner_brace_recognition.py',
    'dxf_import/recognition.py', 'dxf_import/models.py', 'dxf_import/importer.py',
    'dxf_import/validation.py', 'dxf_import/review_workflow.py',
    'dxf_import/corner_brace_body_selection.py', 'dxf_import/corner_brace_body_ranking.py',
    'dxf_import/corner_brace_body_disposition.py',
    'tests/test_corner_brace_body_group_selection.py',
    'tests/test_corner_brace_body_ranking.py', 'tests/test_corner_brace_active_body_view.py',
    'tests/test_corner_brace_body_disposition.py',
    'tests/test_corner_brace_body_selection_activation.py',
    'tests/test_corner_brace_source_audit.py',
    'tests/test_corner_brace_canonical_diagnostics.py',
    'tests/test_corner_brace_replay_trace.py',
    'tests/corner_brace_body_selection_expected.py',
    'docs/ARCHITECTURE.md', 'docs/DOMAIN.md', 'docs/WORKFLOW.md',
}
added = sorted(set(after) - set(before))
missing = sorted(set(before) - set(after))
changed = sorted(name for name in before.keys() & after.keys() if before[name] != after[name])
unexpected = sorted((set(added) | set(changed) | set(missing)) - allowed)
immutable = tuple(name for name in before if name.startswith((
    'assets/', 'tests/fixtures/', 'openspec/specs/', 'openspec/changes/archive/')))
result = {
    'fixed_before_file_count': len(before), 'after_file_count': len(after),
    'added': added, 'changed': changed, 'missing': missing,
    'unexpected_changes': unexpected,
    'immutable_file_count': len(immutable),
    'immutable_changes': [name for name in immutable if before[name] != after.get(name)],
    'source_hashes': {name: {'before': before.get(name), 'after': after.get(name)}
                      for name in sorted(set(added) | set(changed) | set(missing))},
}
result['passed'] = not unexpected and not missing and not result['immutable_changes']
write_json(HERE / 'implementation-integrity-summary.json', result)
print(json.dumps({key: value for key, value in result.items() if key != 'source_hashes'}))
raise SystemExit(0 if result['passed'] else 1)
