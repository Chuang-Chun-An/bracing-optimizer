"""Scoped, checked main-spec merge for the already reviewed archive deltas."""
from pathlib import Path
import argparse
import hashlib
import json
import re

TASK_ROOT = Path(__file__).resolve().parent.parent
STATUS = json.loads((TASK_ROOT / 'tmp/double-waler-archive-status.json').read_text(encoding='utf-8-sig'))
RULES = json.loads((TASK_ROOT / 'tmp/double-waler-specs-instructions.json').read_text(encoding='utf-8-sig'))
ROOT = Path(STATUS['planningHome']['root']).resolve()
assert ROOT == TASK_ROOT.resolve()
assert RULES['artifactId'] == 'specs' and RULES['changeName'] == STATUS['changeName']
assert set(RULES['existingOutputPaths']) == set(STATUS['artifactPaths']['specs']['existingOutputPaths'])
REQ = re.compile(r'^### Requirement: ([^\n]+)\n.*?(?=^### Requirement: |^## |\Z)', re.M | re.S)
SCENARIO = re.compile(r'^#### Scenario: ([^\n]+)', re.M)
BACKUP = ROOT / 'tmp/double-waler-archive-main-before.json'


def blocks(text):
    result = {m.group(1).strip(): m for m in REQ.finditer(text)}
    assert len(result) == len(list(REQ.finditer(text))), 'Duplicate requirement heading'
    return result


def build_plan():
    result = []
    for path in STATUS['artifactPaths']['specs']['existingOutputPaths']:
        delta_path = Path(path).resolve()
        relative = delta_path.relative_to(Path(STATUS['changeRoot']).resolve() / 'specs')
        target = ROOT / 'openspec/specs' / relative
        assert target.resolve().is_relative_to(ROOT / 'openspec/specs')
        delta = delta_path.read_text(encoding='utf-8')
        operations = re.findall(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', delta, re.M)
        assert len(operations) == 1 and operations[0] in ('ADDED', 'MODIFIED'), path
        delta_blocks = blocks(delta)
        before = target.read_text(encoding='utf-8') if target.exists() else None
        old_blocks = blocks(before) if before is not None else {}
        if before is None:
            assert operations == ['ADDED']
            purpose = re.search(r'^## Purpose\n(.*?)(?=^## |\Z)', delta, re.M | re.S).group(1).strip()
            assert len(purpose) >= 50
            nav = re.search(r'^## 閱讀導航\n(.*?)(?=^## |\Z)', delta, re.M | re.S).group(1).strip()
            nav = nav.replace('本 change Project deltas', '[Project 格式主規格](../project-schema-compatibility/spec.md)')
            nav = nav.replace('本 change 接觸面／散線／拓撲 deltas', '[接觸面](../dxf-waler-contact-face-recognition/spec.md)、[散線](../dxf-waler-loose-line-recognition/spec.md)及[拓撲](../dxf-waler-source-topology-recovery/spec.md)主規格')
            nav = nav.replace('Main 共用配置規格', '[共用配置主規格](../double-waler-shared-layout/spec.md)')
            after = (f'# {relative.parent.as_posix()} Specification\n\n## 閱讀導航\n\n{nav}\n\n'
                     f'## Purpose\n\n{purpose}\n\n## Requirements\n\n'
                     + '\n\n'.join(m.group(0).strip() for m in delta_blocks.values()) + '\n')
        else:
            edits = []
            added = []
            for name, incoming in delta_blocks.items():
                if name not in old_blocks:
                    assert operations == ['ADDED'], (path, name)
                    added.append(incoming.group(0).strip())
                    continue
                original = old_blocks[name]
                assert set(SCENARIO.findall(original.group(0))) <= set(SCENARIO.findall(incoming.group(0))), (path, name, 'scenario loss')
                edits.append((original.start(), original.end(), incoming.group(0).rstrip() + '\n\n'))
            after = before
            for start, end, value in sorted(edits, reverse=True):
                after = after[:start] + value + after[end:]
            if added:
                after = after.rstrip() + '\n\n' + '\n\n'.join(added) + '\n'
            if operations == ['MODIFIED'] and '雙圍令分支另讀' not in after:
                reference = ('dxf-double-waler-recognition' if relative.parts[0] in (
                    'dxf-waler-contact-face-recognition', 'dxf-waler-loose-line-recognition',
                    'dxf-waler-source-topology-recovery') else 'double-waler-shared-layout')
                lines = after.splitlines(keepends=True)
                for index, line in enumerate(lines):
                    if line.startswith('- **P1 '):
                        lines[index] = line.rstrip('\n') + f' 雙圍令分支另讀[雙圍令主規格](../{reference}/spec.md)。\n'
                        break
                else:
                    raise AssertionError(f'Missing reading navigation: {target}')
                after = ''.join(lines)
        after = after.rstrip() + '\n'
        merged = blocks(after)
        assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', after, re.M)
        assert after.count('## Requirements\n') == 1
        for name, incoming in delta_blocks.items():
            assert merged[name].group(0).strip() == incoming.group(0).strip(), (target, name)
        for name, original in old_blocks.items():
            if name not in delta_blocks:
                assert merged[name].group(0).strip() == original.group(0).strip(), (target, name, 'unrelated requirement changed')
        if before is not None:
            p = lambda t: re.search(r'^## Purpose\n(.*?)(?=^## |\Z)', t, re.M | re.S).group(1).strip()
            assert p(before) == p(after), 'Existing Purpose changed'
        result.append((target, before, after, len(delta_blocks)))
    return result


parser = argparse.ArgumentParser()
parser.add_argument('--write', action='store_true')
parser.add_argument('--resume', action='store_true')
args = parser.parse_args()
plan = build_plan()
if args.write:
    if args.resume:
        assert BACKUP.exists(), 'Original pre-sync evidence must exist'
    else:
        assert not BACKUP.exists(), 'Do not overwrite the pre-sync evidence'
        BACKUP.write_text(json.dumps({str(p.relative_to(ROOT)): before for p, before, _, _ in plan},
                                    ensure_ascii=False, indent=2), encoding='utf-8')
    for target, before, after, _ in plan:
        assert (target.read_text(encoding='utf-8') if target.exists() else None) == before, 'Main spec changed concurrently'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(after, encoding='utf-8')
for target, before, after, count in plan:
    status = 'already-synced' if before == after else 'new' if before is None else 'modified'
    print(f'{target.parent.name}: {status}; {count} delta requirements')
if args.write:
    assert all(before == after for _, before, after, _ in build_plan()), 'Merge is not idempotent'
    print('All 11 capabilities verified; merge is idempotent; unrelated requirements and existing Purposes retained.')
