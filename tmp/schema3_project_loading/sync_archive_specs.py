"""Apply reviewed schema 3 deltas while preserving unrelated requirements."""
from pathlib import Path
import difflib
import json
import re
import sys

root = Path.cwd()
change = root / 'openspec/changes/support-schema3-project-loading'
destination = root / 'tmp/schema3_project_loading/archive_baseline'
capabilities = ('project-input-row-schema', 'project-schema-compatibility')

def requirements(text):
    return {m.group(1).strip(): m.group(0).strip() for m in re.finditer(
        r'^### Requirement: ([^\n]+)\n.*?(?=^### Requirement: |^## |\Z)', text, re.M | re.S)}

def scenarios(text):
    return {m.group(1).strip(): m.group(0).strip() for m in re.finditer(
        r'^#### Scenario: ([^\n]+)\n.*?(?=^#### Scenario: |\Z)', text, re.M | re.S)}

for capability in capabilities:
    main = root / 'openspec/specs' / capability / 'spec.md'
    delta = (change / 'specs' / capability / 'spec.md').read_text(encoding='utf-8')
    original = main.read_text(encoding='utf-8')
    main_blocks = requirements(original)
    updated = original
    changes = []
    for operation in ('MODIFIED', 'ADDED'):
        section = re.search(r'^## ' + operation + r' Requirements\s*\n(.*?)(?=^## |\Z)', delta, re.M | re.S)
        if not section:
            continue
        for name, block in requirements(section.group(1)).items():
            previous = main_blocks.get(name)
            assert operation != 'MODIFIED' or previous is not None, name
            if previous is not None:
                # Scenarios absent from the delta remain authoritative.
                preserved = [value for key, value in scenarios(previous).items() if key not in scenarios(block)]
                if preserved:
                    block += '\n\n' + '\n\n'.join(preserved)
                updated = updated.replace(previous, block, 1)
            else:
                updated = updated.rstrip() + '\n\n' + block + '\n'
            changes.append({'operation': operation, 'requirement': name,
                            'scenarios': len(scenarios(block))})
    new_blocks = requirements(updated)
    touched = {item['requirement'] for item in changes}
    assert all(new_blocks[name] == value for name, value in main_blocks.items() if name not in touched)
    assert '## MODIFIED Requirements' not in updated and '## ADDED Requirements' not in updated
    if '--verify' in sys.argv:
        assert new_blocks == main_blocks, capability + ': unsynced delta'
        baseline = requirements((destination / (capability + '.md')).read_text(encoding='utf-8'))
        assert all(new_blocks[name] == value for name, value in baseline.items() if name not in touched)
        for name in touched & baseline.keys():
            assert set(scenarios(baseline[name])) <= set(scenarios(new_blocks[name]))
    print(json.dumps({'capability': capability, 'changes': changes,
                     'unrelated_preserved': len(set(main_blocks) - touched)}, ensure_ascii=False))
    print(''.join(difflib.unified_diff(original.splitlines(True), updated.splitlines(True),
                                    fromfile=capability + '/before', tofile=capability + '/after')))
    if '--write' in sys.argv:
        destination.mkdir(parents=True, exist_ok=True)
        backup = destination / (capability + '.md')
        if not backup.exists():
            backup.write_bytes(main.read_bytes())
        main.write_text(updated, encoding='utf-8')
