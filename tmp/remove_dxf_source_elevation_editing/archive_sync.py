"""Merge only the selected source-elevation change and verify preserved blocks."""
from pathlib import Path
import re
import shutil

ROOT = Path.cwd().resolve()
CHANGE = ROOT / 'openspec/changes/remove-dxf-source-elevation-editing'
BACKUP = ROOT / 'tmp/remove_dxf_source_elevation_editing/archive-sync-before'
CAPABILITIES = ('member-center-elevations', 'member-elevation-connections')
OLD = '不同高程的來源與構件必須在合併前隔離'
NEW = '來源整合須保留高程隔離並取消來源拆分入口'


def blocks(text):
    return {match.group(1): match.group(0).rstrip() for match in re.finditer(
        r'^### Requirement: ([^\n]+)\n.*?(?=^### Requirement: |^## |\Z)', text, re.M | re.S)}


def operations(delta):
    result = {}
    for match in re.finditer(r'^## (ADDED|MODIFIED|REMOVED) Requirements\n(.*?)(?=^## |\Z)', delta, re.M | re.S):
        result[match.group(1)] = blocks(match.group(2))
    return result


def verify():
    for capability in CAPABILITIES:
        delta = (CHANGE / 'specs' / capability / 'spec.md').read_text(encoding='utf-8')
        main = (ROOT / 'openspec/specs' / capability / 'spec.md').read_text(encoding='utf-8')
        expected, current = operations(delta), blocks(main)
        for operation in ('ADDED', 'MODIFIED'):
            for name, block in expected.get(operation, {}).items():
                assert current[name] == block, (capability, name)
        for name in expected.get('REMOVED', {}):
            assert name not in current, (capability, name)
        assert main.count('## Requirements\n') == 1
        assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', main, re.M)
        print(capability, 'all delta operations already synced')


if __name__ == '__main__':
    import sys
    if '--verify' in sys.argv:
        verify()
        raise SystemExit()
    prepared = []
    for capability in CAPABILITIES:
        path = ROOT / 'openspec/specs' / capability / 'spec.md'
        delta = (CHANGE / 'specs' / capability / 'spec.md').read_text(encoding='utf-8')
        original = path.read_text(encoding='utf-8')
        existing, ops = blocks(original), operations(delta)
        updated = original
        touched = set()
        for name, block in ops.get('MODIFIED', {}).items():
            assert name in existing
            # Full deltas include every existing scenario, so no unrelated scenario is lost.
            old_scenarios = set(re.findall(r'^#### Scenario: (.+)$', existing[name], re.M))
            new_scenarios = set(re.findall(r'^#### Scenario: (.+)$', block, re.M))
            assert old_scenarios <= new_scenarios, (capability, name)
            updated = updated.replace(existing[name], block, 1)
            touched.add(name)
        for name in ops.get('REMOVED', {}):
            assert name in existing
            updated = updated.replace(existing[name] + '\n\n', '', 1)
            touched.add(name)
        for name, block in ops.get('ADDED', {}).items():
            assert name not in blocks(updated)
            # Keep the replacement in the old requirement's position.
            next_heading = '### Requirement: 候選與方向證據只能使用同高程構件'
            assert next_heading in updated
            updated = updated.replace(next_heading, block + '\n\n' + next_heading, 1)
        if capability == 'member-elevation-connections':
            updated = updated.replace('「' + OLD + '」', '「' + NEW + '」')
        final_blocks = blocks(updated)
        for name in existing.keys() - touched:
            assert existing[name] == final_blocks[name], (capability, 'unrelated requirement changed', name)
        prepared.append((path, original, updated))
    for path, original, updated in prepared:
        backup = BACKUP / path.parent.name / 'spec.md'
        backup.parent.mkdir(parents=True, exist_ok=True)
        if not backup.exists():
            shutil.copyfile(path, backup)
        path.write_text(updated, encoding='utf-8')
    verify()
