"""Apply the reviewed, two-capability merge and verify preservation."""
from pathlib import Path
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / 'openspec/changes/separate-member-and-project-validation'
if '--archived' in sys.argv:
    CHANGE = ROOT / 'openspec/changes/archive/2026-10-20-separate-member-and-project-validation'
BACKUP = Path(__file__).parent / 'archive-baseline'
CAPABILITIES = ('engineering-member-draft-editing', 'main-project-validation')


def blocks(text):
    matches = list(re.finditer(r'^### Requirement: (.+)$', text, re.M))
    result = {}
    for match in matches:
        end_match = re.search(r'^#{2,3} ', text[match.end():], re.M)
        end = match.end() + end_match.start() if end_match else len(text)
        name = match.group(1).strip()
        assert name not in result, name
        result[name] = (match.start(), end, text[match.start():end].strip())
    return result


def delta_blocks(text):
    output = {}
    for name, (start, end, block) in blocks(text).items():
        sections = list(re.finditer(r'^## (ADDED|MODIFIED) Requirements$', text[:start], re.M))
        assert sections, name
        output[name] = (sections[-1].group(1), block)
    return output


def read(path):
    return path.read_bytes().decode('utf-8').replace('\r\n', '\n')


def verify(capability, original, current, delta):
    old = blocks(original)
    new = blocks(current)
    updates = delta_blocks(delta)
    assert len(new) == len(old) + sum(op == 'ADDED' and name not in old for name, (op, _) in updates.items())
    for name, (op, block) in updates.items():
        assert name in new and new[name][2] == block, (capability, name)
        if op == 'MODIFIED':
            assert name in old
            prior_scenarios = set(re.findall(r'^#### Scenario: (.+)$', old[name][2], re.M))
            updated_scenarios = set(re.findall(r'^#### Scenario: (.+)$', block, re.M))
            assert prior_scenarios <= updated_scenarios, (capability, name, prior_scenarios - updated_scenarios)
    for name, (_, _, block) in old.items():
        if name not in updates:
            assert new[name][2] == block, (capability, 'unrelated requirement changed', name)
    purpose = r'(?ms)^## Purpose\n(.*?)^## Requirements'
    assert re.search(purpose, current).group(1) == re.search(purpose, original).group(1)
    assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', current, re.M)
    print(json.dumps({'capability': capability, 'delta_requirements': len(updates),
                      'delta_scenarios': sum(block.count('#### Scenario:') for _, block in updates.values()),
                      'unrelated_requirements_preserved': len(old.keys() - updates.keys())}))


if '--apply' in sys.argv:
    assert CHANGE.is_dir()
    assert not BACKUP.exists(), 'Archive baseline already exists; inspect before retrying.'
    BACKUP.mkdir()
    protected = {}
    for directory in ('bracing_optimizer', 'tests', 'assets/project_cases', 'openspec/specs',
                      'openspec/changes/highlight-engineering-input-errors'):
        for path in (ROOT / directory).rglob('*'):
            if path.is_file() and path.suffix in ('.py', '.md', '.json', '.yaml'):
                if path in [ROOT / f'openspec/specs/{cap}/spec.md' for cap in CAPABILITIES]:
                    continue
                protected[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    protected['main.py'] = hashlib.sha256((ROOT / 'main.py').read_bytes()).hexdigest()
    (BACKUP / 'protected.json').write_text(json.dumps(protected, indent=2), encoding='utf-8')
    pending = []
    for capability in CAPABILITIES:
        path = ROOT / f'openspec/specs/{capability}/spec.md'
        original_bytes = path.read_bytes()
        (BACKUP / f'{capability}.md').write_bytes(original_bytes)
        original = read(path)
        delta = read(CHANGE / f'specs/{capability}/spec.md')
        current = original
        for name, (op, block) in delta_blocks(delta).items():
            existing = blocks(current)
            if name in existing:
                start, end, _ = existing[name]
                current = current[:start] + block + ('\n\n' if current[end:] else '\n') + current[end:]
            else:
                assert op == 'ADDED', name
                current = current.rstrip() + '\n\n' + block + '\n'
        verify(capability, original, current, delta)
        newline = '\r\n' if b'\r\n' in original_bytes else '\n'
        pending.append((path, current.replace('\n', newline).encode('utf-8')))
    for path, content in pending:
        path.write_bytes(content)
    print('SYNC_WRITTEN')
elif '--verify' in sys.argv:
    for capability in CAPABILITIES:
        verify(capability, read(BACKUP / f'{capability}.md'),
               read(ROOT / f'openspec/specs/{capability}/spec.md'),
               read(CHANGE / f'specs/{capability}/spec.md'))
    protected = json.loads((BACKUP / 'protected.json').read_text(encoding='utf-8'))
    changed = [name for name, digest in protected.items()
               if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
    print('PROTECTED_FILES', len(protected), 'CHANGED', changed)
    assert not changed
else:
    raise SystemExit('Use --apply or --verify')
