"""Recover the exact pre-delta bytes from the narrowly applied patch only.

The backup request arrived immediately after the two production edits. Each
reconstructed original is checked against the independently frozen suite hash.
This script never writes production files.
"""
import hashlib
import json
from pathlib import Path


evidence = Path(__file__).resolve().parents[1]
workspace = evidence.parents[3]
target = evidence / 'tmp/pre-g4-audit-delta'
fixed = json.loads((evidence / 'implementation-integrity-summary.json').read_text(encoding='utf8'))
rows = {}
for relative in ('dxf_import/corner_brace_body_disposition.py', 'dxf_import/corner_brace_activation.py'):
    value = (workspace / relative).read_text(encoding='utf8')
    if relative.endswith('body_disposition.py'):
        value = value.replace('    from .corner_brace_body_selection import _CornerBraceBodyUnitPlan\n', '')
        value = value.replace('    from .corner_brace_recognition import _CanonicalGeometry\n', '')
        start = value.index('@dataclass(frozen=True)\nclass _CornerBraceRawSourceReference:')
        end = value.index('@dataclass(frozen=True)\nclass _CornerBraceBodyDisposition:')
        value = value[:start] + value[end:]
        value = value.replace('    selected_source_ids: tuple[tuple[str, ...], ...] = ()\n'
                              '    source_audit: _CornerBraceRootSourceAudit | None = None\n', '')
        value = value.replace('        object.__setattr__(self, "selected_source_ids", tuple(\n'
                              '            tuple(side) for side in self.selected_source_ids))\n', '')
        value = value.replace('            "selected_source_ids": [list(side) for side in item.selected_source_ids],\n'
                              '            "source_audit": asdict(item.source_audit) if item.source_audit is not None else None,\n', '')
    else:
        value = value.replace('    def _attach_body_dispositions(candidates, plan, ranking, geometry, bundle):\n'
                              '        from .corner_brace_body_disposition import (\n'
                              '            _CornerBraceBodyDisposition, _corner_brace_root_source_audit,\n'
                              '        )\n',
                              '    def _attach_body_dispositions(candidates, plan, ranking):\n'
                              '        from .corner_brace_body_disposition import _CornerBraceBodyDisposition\n')
        value = value.replace('        source_audit = _corner_brace_root_source_audit(geometry, bundle, plan)\n', '')
        value = value.replace('                selected_source_ids=tuple(tuple(fragment.id for fragment in track.fragments)\n'
                              '                                          for track in body.rail_tracks),\n'
                              '                source_audit=source_audit,\n', '')
        value = value.replace('                    deferred.geometry, deferred.input_bundle,\n', '')
    original = value.encode('utf8')
    expected = fixed['source_hashes'][relative]['after']
    observed = {'bytes': len(original), 'sha256': hashlib.sha256(original).hexdigest()}
    assert observed == expected, (relative, observed, expected)
    destination = target / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(original)
    rows[relative] = {**observed, 'matches_fixed_full_suite_snapshot': True,
                      'backup_method': 'exact inverse of metadata-only patch; original independent suite hash matched'}
new_test = 'tests/test_corner_brace_source_audit.py'
assert not (workspace / new_test).exists()
rows[new_test] = {'existed_before_delta': False}
(target / 'manifest.json').write_text(json.dumps(rows, indent=2), encoding='utf8')
print(json.dumps(rows, indent=2))
