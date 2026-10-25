"""Apply the reviewed six-capability archive merge and verify retained content."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / 'openspec/changes/enforce-same-elevation-connections'
BACKUP = Path(__file__).parent / 'archive-sync-before'
CAPABILITIES = (
    'dxf-waler-level-groups', 'member-center-elevations',
    'member-elevation-connections', 'member-elevation-persistence',
    'paused-dxf-review-source-relink', 'project-schema-compatibility',
)
ARCHIVE = '../../changes/archive/2026-10-19-enforce-same-elevation-connections'


def requirements(text):
    matches = list(re.finditer(r'^### Requirement: (.+)$', text, re.M))
    return {m[1]: text[m.start():matches[i + 1].start() if i + 1 < len(matches) else len(text)].strip()
            for i, m in enumerate(matches)}


def scenarios(block):
    matches = list(re.finditer(r'^#### Scenario: (.+)$', block, re.M))
    return {m[1]: block[m.start():matches[i + 1].start() if i + 1 < len(matches) else len(block)].strip()
            for i, m in enumerate(matches)}


def operations(text):
    matches = list(re.finditer(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements\s*$', text, re.M))
    return {m[1]: requirements(text[m.end():matches[i + 1].start() if i + 1 < len(matches) else len(text)])
            for i, m in enumerate(matches)}


def adapt(block):
    return (block.replace('本 change 連接 spec', '`member-elevation-connections` spec')
            .replace('本 change 高程工程事實簽章', '高程工程事實簽章')
            .replace('本 change design D1', f'[封存設計 D1]({ARCHIVE}/design.md)')
            .replace('封存 add-member-center-elevations/design.md D5 W3',
                     '[高程輸入封存設計 D5 W3](../../changes/archive/2026-10-18-add-member-center-elevations/design.md)'))


def merge_scenarios(old, new):
    old_s, new_s = scenarios(old), scenarios(new)
    extras = [block for name, block in old_s.items() if name not in new_s]
    return new + (('\n\n' + '\n\n'.join(extras)) if extras else '')


def update_navigation(name, text):
    if name == 'member-center-elevations':
        text = text.replace('「既有工程判定」', '「高程工程用途須重驗關係與相關成果」')
        text = text.replace('不新增連接 Hard Constraint 或 Solver Preference。',
                            '同高程必要條件為 Engineering Hard Constraint，詳見 `../member-elevation-connections/spec.md`；不新增 Solver Preference。')
    elif name == 'member-elevation-persistence':
        text = text.replace('「高程變更不影響確認」', '「高程工程事實須納入確認簽章」、「整合來源須明確綁定唯一高程 owner」')
        text = text.replace('不引入工程連接規則。', '同高程工程必要條件見 `../member-elevation-connections/spec.md`。')
    elif name == 'dxf-waler-level-groups':
        text = text.replace('特別確認完全平面重疊仍可能被既有 blocker 阻擋正式匯入。',
                            '不同高程的平面重疊分別保留；同高程仍須通過原幾何及工程檢核。')
        text = text.replace('中心高程、同高程連接、Jack、Solver 搜尋及主畫面分組；本 capability 不建立上述新規則。',
                            'Jack、Solver 搜尋及主畫面分組；同高程必要條件見 `../member-elevation-connections/spec.md`，組別本身不代表高程。')
    elif name == 'paused-dxf-review-source-relink':
        text = text.replace('來源恢復與保存契約，不改辨識／連接演算法。',
                            '來源恢復與保存契約；原始來源幾何備援只證明身分，不豁免高程及既有連接規則。')
    elif name == 'project-schema-compatibility':
        text = text.replace('- **P1 高程資料實作前閱讀**：',
                            '- **P1 高程關聯及成果證據實作前閱讀**：「選用高程關聯來源須驗證且不得猜測」「成果高程規則證據缺省代表未驗證」。\n- **P1 高程資料實作前閱讀**：')
    elif name == 'member-elevation-connections':
        text = text.replace('[design.md](../../design.md)', f'[封存設計]({ARCHIVE}/design.md)')
        text = text.replace('本 change 的四個既有 capability deltas',
                            '相關高程輸入／保存、來源恢復、圍令分組及 schema 主規格')
    return text


def main():
    result = []
    for name in CAPABILITIES:
        delta = (CHANGE / 'specs' / name / 'spec.md').read_text(encoding='utf-8')
        target = ROOT / 'openspec/specs' / name / 'spec.md'
        old = target.read_text(encoding='utf-8') if target.exists() else ''
        backup = BACKUP / name / 'spec.md'
        if not backup.exists():
            backup.parent.mkdir(parents=True, exist_ok=True)
            backup.write_text(old, encoding='utf-8')
        ops = operations(delta)
        blocks = requirements(old)
        untouched = set(blocks) - set().union(*(set(v) for v in ops.values()))
        if old:
            header = old[:old.index('### Requirement:')].strip()
        else:
            assert not ops.get('MODIFIED') and not ops.get('RENAMED')
            header = delta[:delta.index('## ADDED Requirements')].strip()
            header += '\n\n## Requirements'
        for title in ops.get('REMOVED', {}):
            blocks.pop(title, None)
        for operation in ('MODIFIED', 'ADDED'):
            for title, block in ops.get(operation, {}).items():
                if operation == 'MODIFIED':
                    assert title in blocks, (name, title)
                new = adapt(block)
                blocks[title] = merge_scenarios(blocks[title], new) if title in blocks else new
        updated = update_navigation(name, header + '\n\n' + '\n\n'.join(blocks.values()) + '\n')
        assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', updated, re.M)
        for title in untouched:
            assert requirements(updated)[title] == requirements(old)[title], (name, title)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(updated, encoding='utf-8')
        current = requirements(target.read_text(encoding='utf-8'))
        for title in ops.get('REMOVED', {}):
            assert title not in current
        for op in ('ADDED', 'MODIFIED'):
            for title, block in ops.get(op, {}).items():
                assert adapt(block) in current[title], (name, title)
                for scenario in scenarios(requirements(old).get(title, '')):
                    assert scenario in scenarios(current[title]), (name, title, scenario)
        result.append({'capability': name, 'new_main': not bool(old),
                       'operations': {k: len(v) for k, v in ops.items()},
                       'untouched_requirements_preserved': len(untouched), 'comparison': 'matched'})
    (Path(__file__).parent / 'archive-sync-verification.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
