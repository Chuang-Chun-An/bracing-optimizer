"""Apply the reviewed zone-waler delta blocks and verify unrelated content."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANGE = ROOT / 'openspec/changes/add-zone-waler-optimization'
if not CHANGE.exists():
    CHANGE = ROOT / 'openspec/changes/archive/2026-11-07-add-zone-waler-optimization'
CAPABILITIES = (
    'global-waler-result-adoption',
    'main-project-validation',
    'zone-waler-optimization',
)


def blocks(text):
    return {
        match.group(1): match.group(0).strip()
        for match in re.finditer(
            r'^### Requirement: ([^\n]+)\n.*?(?=^### Requirement: |\Z)',
            text, re.M | re.S,
        )
    }


def scenarios(text):
    return set(re.findall(r'^#### Scenario: (.+)$', text, re.M))


def merge(capability, delta, original):
    updates = blocks(delta)
    if original is None:
        assert capability == 'zone-waler-optimization'
        assert '## MODIFIED Requirements' not in delta
        purpose = re.search(r'^## Purpose\n(.*?)\n## ADDED Requirements', delta, re.M | re.S).group(1).strip()
        navigation = '''# 圍令分區求解規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「批次入口必須依設定模式分流」「求解範圍必須由圍令自身歸屬決定」「分區求解只改變組合範圍」。
- **P1 實作前閱讀**：「本區輸入必須保留完整工程關係」「採用前必須確認本次範圍仍相同」及[結果採用](../global-waler-result-adoption/spec.md)、[準備檢查](../main-project-validation/spec.md)「新模式圍令批次準備必須限定所選分區」。
- **P2 需要時再讀**：保存與來源顯示讀「計算來源必須區分分區與全案」；實作取捨見[封存設計 D1～D6](../../changes/archive/2026-11-07-add-zone-waler-optimization/design.md)。可先跳過 DXF 辨識與未變更的 GA 細節。

## Purpose

'''
        return navigation + purpose + '\n\n## Requirements\n\n' + '\n\n'.join(updates.values()) + '\n'
    result = original
    existing = blocks(original)
    for name, replacement in updates.items():
        if name in existing:
            assert scenarios(existing[name]) <= scenarios(replacement), name
            result = result.replace(existing[name], replacement, 1)
        else:
            assert '## ADDED Requirements' in delta, name
            result = result.rstrip() + '\n\n' + replacement + '\n'
    if capability == 'main-project-validation':
        result = result.replace(
            '- **P1 實作前閱讀**：',
            '- **P1 實作前閱讀**：圍令批次另讀「新模式圍令批次準備必須限定所選分區」及[分區求解規格](../zone-waler-optimization/spec.md)；',
            1,
        )
    else:
        result = result.replace(
            '- **P1 實作前閱讀**：',
            '- **P1 實作前閱讀**：新設定模式另讀[分區求解規格](../zone-waler-optimization/spec.md)；',
            1,
        )
    merged = blocks(result)
    for name, block in existing.items():
        if name not in updates:
            assert merged[name] == block, name
    return result


def verify(capability, delta, original, current):
    updates = blocks(delta)
    actual = blocks(current)
    assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', current, re.M)
    for name, block in updates.items():
        assert actual[name] == block, name
    if original:
        for name, block in blocks(original).items():
            if name not in updates:
                assert actual[name] == block, name
            else:
                assert scenarios(block) <= scenarios(actual[name]), name
    assert current.count('## Requirements') == 1
    print(json.dumps({'capability': capability, 'delta_requirements': len(updates), 'delta_scenarios': sum(len(scenarios(block)) for block in updates.values()), 'sync': 'verified'}, ensure_ascii=False))


if __name__ == '__main__':
    import sys
    backup = ROOT / 'tmp/zone-waler-specs-before.json'
    if '--verify' in sys.argv:
        originals = json.loads(backup.read_text(encoding='utf-8'))
    else:
        assert not backup.exists(), 'Do not overwrite the pre-merge snapshot'
        originals = {}
        for capability in CAPABILITIES:
            path = ROOT / 'openspec/specs' / capability / 'spec.md'
            originals[capability] = path.read_text(encoding='utf-8') if path.exists() else None
        backup.write_text(json.dumps(originals, ensure_ascii=False), encoding='utf-8')
        for capability in CAPABILITIES:
            delta = (CHANGE / 'specs' / capability / 'spec.md').read_text(encoding='utf-8')
            updated = merge(capability, delta, originals[capability])
            target = ROOT / 'openspec/specs' / capability / 'spec.md'
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(updated, encoding='utf-8')
    for capability in CAPABILITIES:
        delta = (CHANGE / 'specs' / capability / 'spec.md').read_text(encoding='utf-8')
        current = (ROOT / 'openspec/specs' / capability / 'spec.md').read_text(encoding='utf-8')
        verify(capability, delta, originals[capability], current)
