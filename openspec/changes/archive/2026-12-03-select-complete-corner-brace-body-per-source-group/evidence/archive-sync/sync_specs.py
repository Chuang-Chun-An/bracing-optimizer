"""Apply only the reviewed, status-selected B2 spec blocks; preserve other content."""
from collections import Counter
from pathlib import Path
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
STATUS = json.loads((HERE / 'status-before.json').read_text(encoding='utf-8'))
ROOT = Path(STATUS['planningHome']['root']).resolve()
CHANGE = Path(STATUS['changeRoot']).resolve()
SPECS = ROOT / 'openspec/specs'
INPUTS = json.loads((HERE / 'specs-instructions.json').read_text(encoding='utf-8'))
assert INPUTS['artifactId'] == 'specs'
assert INPUTS['existingOutputPaths'] == STATUS['artifactPaths']['specs']['existingOutputPaths']

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None

def requirements(text):
    return {m.group(0).splitlines()[0]: m.group(0).strip()
            for m in re.finditer(r'^### Requirement:.*?(?=^### Requirement:|\Z)', text, re.M | re.S)}

def scenarios(text):
    return Counter(re.findall(r'^#### Scenario:.*', text, re.M))

plan = []
for selected in STATUS['artifactPaths']['specs']['existingOutputPaths']:
    delta = Path(selected)
    relative = delta.relative_to(CHANGE / 'specs')
    main = SPECS / relative
    assert main.resolve().is_relative_to(SPECS.resolve())
    source = delta.read_text(encoding='utf-8')
    operation_headers = re.findall(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements\s*$', source, re.M)
    assert operation_headers in [['ADDED'], ['MODIFIED']], operation_headers
    original = main.read_text(encoding='utf-8') if main.exists() else ''
    before = requirements(original)
    updates = requirements(source)
    assert len(updates) == source.count('### Requirement:')
    operation = operation_headers[0]
    if operation == 'ADDED':
        assert not original, 'New capability must not overwrite an existing spec'
        purpose = re.search(r'^## Purpose\s*\n(.*?)(?=^## |\Z)', source, re.M | re.S).group(1).strip()
        nav = (
            '## 閱讀導航\n\n'
            '- **P0 現在必讀**：G1 分組邊界、G2 完整度、G3 全來源 Ownership。\n'
            '- **P1 實作前閱讀／條件式閱讀**：診斷與保存相容性讀 G4／G5；端板檢查讀[端板歸屬規格](../dxf-corner-brace-end-plate-ownership/spec.md)。\n'
            '- **P2 需要時再讀／可先跳過**：[完整候選與准入](../dxf-corner-brace-occluded-rail-recognition/spec.md)、[有限支持核心](../dxf-corner-brace-canonical-finite-support-core/spec.md)及[可見支持與診斷](../dxf-corner-brace-visible-finite-support/spec.md)；未變更的 25 mm 與 tolerant 演算法可先跳過。\n\n'
        )
        result = '# dxf-corner-brace-body-group-selection Specification\n\n' + nav + '## Purpose\n\n' + purpose + '\n\n## Requirements\n\n' + '\n\n'.join(updates.values()) + '\n'
    else:
        assert original
        for title, block in updates.items():
            assert title in before, title
            assert not (scenarios(before[title]) - scenarios(block)), title
        result = re.sub(r'^### Requirement:.*?(?=^### Requirement:|\Z)',
                        lambda m: updates[m.group(0).splitlines()[0]] + '\n\n'
                        if m.group(0).splitlines()[0] in updates else m.group(0),
                        original, flags=re.M | re.S)
        nav_note = '- **本體選擇／條件式閱讀（P1）**：本規格引用 G1–G4 時，另讀[來源內分組與完整本體選擇](../dxf-corner-brace-body-group-selection/spec.md)；未證明範圍保留原流程與原阻擋。\n\n'
        assert '## 閱讀導航' in result
        result = result.replace('## Purpose', nav_note + '## Purpose', 1)
    after = requirements(result)
    assert all(after[k] == v for k, v in updates.items())
    assert all(after[k] == v for k, v in before.items() if k not in updates)
    assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', result, re.M)
    assert result.count('## Requirements') == 1
    plan.append({'main': str(main), 'relative': str(relative), 'original': original,
                 'result': result, 'before_sha256': digest(main), 'operation': operation,
                 'requirements': len(updates), 'scenarios': sum(scenarios(v).total() for v in updates.values()),
                 'unaffected_requirements_preserved': len(before) - len(updates) if before else 0})

# Prepare every spec and complete all preconditions before any main-spec write.
for item in plan:
    if item['before_sha256'] is not None:
        backup = HERE / 'before-specs' / item['relative']
        backup.parent.mkdir(parents=True, exist_ok=True)
        if backup.exists():
            assert hashlib.sha256(backup.read_bytes()).hexdigest() == item['before_sha256']
        else:
            backup.write_bytes(Path(item['main']).read_bytes())
for item in plan:
    main = Path(item['main'])
    assert digest(main) == item['before_sha256']
    main.parent.mkdir(parents=True, exist_ok=True)
    main.write_text(item['result'], encoding='utf-8')
    item['after_sha256'] = digest(main)
    del item['original'], item['result']
(HERE / 'sync-summary.json').write_text(json.dumps({'capabilities': plan, 'requirement_blocks_exact': True, 'old_scenarios_preserved': True, 'unaffected_requirements_preserved': True}, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(plan, ensure_ascii=False, indent=2))
