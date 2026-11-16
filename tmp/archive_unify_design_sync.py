"""Stage and adopt the reviewed seven-capability merge without touching Git."""

from pathlib import Path
import hashlib
import json
import os
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CHANGE = ROOT / 'openspec/changes/unify-design-zones-forms-and-elevations'
ARCHIVE = ROOT / 'openspec/changes/archive/2026-11-07-unify-design-zones-forms-and-elevations'
STAGE = ROOT / 'tmp/unify-design-archive-sync'
CAPABILITIES = (
    'auxiliary-design-members', 'main-project-validation', 'member-center-elevations',
    'member-elevation-connections', 'member-elevation-persistence',
    'project-schema-compatibility', 'support-design-zone-settings',
)
REQ = re.compile(r'^### Requirement: ([^\n]+)\n(.*?)(?=^### Requirement:|^## |\Z)', re.M | re.S)
NAV = re.compile(r'^## 閱讀導航\n.*?(?=^## |\Z)', re.M | re.S)


def blocks(text):
    found = list(REQ.finditer(text))
    assert len({m[1] for m in found}) == len(found), 'Duplicate requirement'
    return {m[1]: m for m in found}


def section(text, title):
    match = re.search(r'^## ' + re.escape(title) + r'\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    return match[1].strip() if match else ''


def operations(text):
    result = []
    for m in REQ.finditer(text):
        headings = re.findall(r'^## ([^\n]+)', text[:m.start()], re.M)
        operation = headings[-1].split()[0]
        assert operation in {'ADDED', 'MODIFIED', 'REMOVED'}, operation
        result.append((operation, m[1], m[0].strip()))
    return result


def navigation(delta, delta_path, main_path):
    match = NAV.search(delta)
    assert match
    nav = match[0].strip()
    def link(m):
        href = m[1]
        if ':' in href or href.startswith('#'):
            return m[0]
        file, separator, fragment = href.partition('#')
        resolved = (delta_path.parent / file).resolve()
        if resolved.is_relative_to((CHANGE / 'specs').resolve()):
            resolved = ROOT / 'openspec/specs' / resolved.relative_to((CHANGE / 'specs').resolve())
        elif resolved.is_relative_to(CHANGE.resolve()):
            resolved = ARCHIVE / resolved.relative_to(CHANGE.resolve())
        relative = Path(os.path.relpath(resolved, main_path.parent)).as_posix()
        return '](' + relative + (separator + fragment if separator else '') + ')'
    nav = re.sub(r'\]\(([^)]+)\)', link, nav)
    nav = nav.replace('刪除的四組 requirements、', '')
    nav = nav.replace('（本案修改其適用模式）', '')
    nav = nav.replace('原 capability', '本檔')
    if main_path.parent.name == 'member-center-elevations':
        nav += '\n- **歷史說明**：Purpose 的四組及個別例外描述保留歷史背景；現行入口與編輯權限以本檔各模式條款為準。'
    return nav


def stage():
    STAGE.mkdir(exist_ok=True)
    manifest = []
    for cap in CAPABILITIES:
        delta_path = CHANGE / 'specs' / cap / 'spec.md'
        main_path = ROOT / 'openspec/specs' / cap / 'spec.md'
        delta = delta_path.read_text(encoding='utf-8')
        previous_bytes = main_path.read_bytes() if main_path.exists() else None
        previous = main_path.read_text(encoding='utf-8') if previous_bytes is not None else ''
        old = blocks(previous)
        ops = operations(delta)
        edits, added = [], []
        for operation, name, body in ops:
            if operation == 'REMOVED':
                if name in old:
                    edits.append((old[name].start(), old[name].end(), ''))
                continue
            if operation == 'MODIFIED':
                assert name in old, (cap, 'Missing modified requirement', name)
            if name in old:
                old_scenarios = re.findall(r'^#### Scenario: ([^\n]+)', old[name][0], re.M)
                new_scenarios = re.findall(r'^#### Scenario: ([^\n]+)', body, re.M)
                assert set(old_scenarios) <= set(new_scenarios), (cap, name, 'Unreviewed scenario removal')
                edits.append((old[name].start(), old[name].end(), body + '\n\n'))
            else:
                assert operation == 'ADDED'
                added.append(body)
        if previous:
            merged = previous
            for start, end, replacement in sorted(edits, reverse=True):
                merged = merged[:start] + replacement + merged[end:]
            merged = re.sub(r'^# [^\n]+', delta.splitlines()[0], merged, count=1)
            merged = NAV.sub(lambda _m: navigation(delta, delta_path, main_path) + '\n\n', merged, count=1)
            merged = merged.rstrip() + ('\n\n' + '\n\n'.join(added) if added else '') + '\n'
            assert section(merged, 'Purpose') == section(previous, 'Purpose')
        else:
            assert all(op == 'ADDED' for op, _name, _body in ops)
            purpose = section(delta, 'Purpose')
            assert purpose
            merged = (delta.splitlines()[0] + '\n\n' + navigation(delta, delta_path, main_path) +
                      '\n\n## Purpose\n\n' + purpose + '\n\n## Requirements\n\n' + '\n\n'.join(added) + '\n')
        assert merged.count('\n## Requirements\n') == 1
        assert not re.search(r'^## (?:ADDED|MODIFIED|REMOVED|RENAMED) Requirements', merged, re.M)
        current = blocks(merged)
        for name, match in old.items():
            if name not in {name for _op, name, _body in ops}:
                assert current[name][0].strip() == match[0].strip(), (cap, 'Unrelated requirement changed', name)
        for op, name, body in ops:
            assert (name not in current) if op == 'REMOVED' else current[name][0].strip() == body
        destination = STAGE / 'after' / cap / 'spec.md'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(merged, encoding='utf-8')
        if previous_bytes is not None:
            backup = STAGE / 'before' / cap / 'spec.md'
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_bytes(previous_bytes)
        manifest.append({'capability': cap, 'before_sha256': hashlib.sha256(previous_bytes).hexdigest() if previous_bytes is not None else None,
                         'operations': {kind: sum(op == kind for op, _name, _body in ops) for kind in ('ADDED', 'MODIFIED', 'REMOVED')},
                         'preserved_requirements': len(old) - sum(name in old for _op, name, _body in ops)})
    (STAGE / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


def adopt():
    manifest = json.loads((STAGE / 'manifest.json').read_text(encoding='utf-8'))
    for item in manifest:
        path = ROOT / 'openspec/specs' / item['capability'] / 'spec.md'
        actual = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        assert actual == item['before_sha256'], ('Main spec changed since staging', item['capability'])
    for item in manifest:
        path = ROOT / 'openspec/specs' / item['capability'] / 'spec.md'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((STAGE / 'after' / item['capability'] / 'spec.md').read_bytes())
    print('Adopted seven reviewed spec files; all prior baselines matched.')


if __name__ == '__main__':
    if sys.argv[1:] == ['--adopt']:
        adopt()
    else:
        stage()
