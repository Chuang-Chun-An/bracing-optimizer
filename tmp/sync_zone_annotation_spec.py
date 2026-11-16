from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[1]
change = root / 'openspec/changes/add-design-zone-preview-annotations'
delta = change / 'specs/design-zone-preview-annotations/spec.md'
target = root / 'openspec/specs/design-zone-preview-annotations/spec.md'
source = delta.read_text(encoding='utf-8')
assert not target.exists(), 'Refuse to overwrite an existing main spec'
assert re.findall(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$', source, re.M) == ['ADDED']
assert source.count('### Requirement: ') == 7
assert source.count('#### Scenario: ') == 30
merged = source.replace('## ADDED Requirements', '## Requirements', 1).replace(
    '(../../design.md)', '(../../changes/archive/2026-11-07-add-design-zone-preview-annotations/design.md)')
assert merged.split('### Requirement: ', 1)[1] == source.split('### Requirement: ', 1)[1]
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(merged, encoding='utf-8')
assert target.read_text(encoding='utf-8') == merged
print(json.dumps(dict(main_spec=str(target), requirements=7, scenarios=30, body_matches=True)))
