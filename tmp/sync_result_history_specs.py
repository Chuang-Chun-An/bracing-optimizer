"""Apply the reviewed requirement-level archive merge, preserving other contracts."""
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / 'tmp' / 'result-history-archive-sync'
CHANGE = 'unify-result-history-and-validation'
ARCHIVE = f'2026-10-24-{CHANGE}'
status = json.loads(subprocess.run(
    ['openspec.cmd', 'status', '--change', CHANGE, '--json'],
    cwd=ROOT, capture_output=True, encoding='utf8', check=True,
).stdout)
assert Path(status['planningHome']['root']).resolve() == ROOT
paths = [Path(p) for p in status['artifactPaths']['specs']['existingOutputPaths']]


def requirements(text):
    matches = list(re.finditer(r'^### Requirement: (.+)$', text, re.M))
    result = {}
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = re.split(r'^## ', text[match.start():end], maxsplit=1, flags=re.M)[0].strip()
        assert match[1] not in result
        result[match[1]] = block
    return result


def purpose(text):
    match = re.search(r'^## Purpose\s*\n(.*?)(?=^## |\Z)', text, re.M | re.S)
    assert match
    return match[1].strip()


scope_notes = {
    'project-schema-compatibility': (
        '格式適用範圍：現行 Project 版本與新成果格式依「以版本上限與現行結構共同判斷是否可載入」'
        '及「歷史格式須保存唯一方案批次與選用」。下列既有條款中 schema 4、lifecycle 來源副本與高程證據的'
        '描述保留為舊檔讀取／適配契約，不限制新格式寫回 schema 5；「不新增 migration」指不猜補舊 row 或'
        '提供通用舊結構升級工具，不排除本次明定的成果適配。新格式的最新狀態及證明依'
        '「選用成果狀態可保存且不重驗載入」，Review、input rows 與高程區塊版本仍不變。'
    ),
    'global-waler-result-adoption': (
        '來源保存範圍：下列既有 version 1 provenance 的 UUID、數值、可轉移引用與缺省規則繼續適用。'
        '逐 Waler lifecycle 位置及 retained copies 一致性描述用於 schema 4 舊來源的讀取／適配；'
        '新格式依 [成果歷史](../result-history-selection/spec.md) 與 '
        '[成果格式](../project-schema-compatibility/spec.md) 保存唯一方案／批次，'
        '同一批次的來源不再複製成每支可獨立寫入的真相。'
    ),
    'support-editor-result-mutation': (
        '時間與來源適用範圍：人工確認依「Support 人工修改只在確認後提交」及 '
        '[成果歷史](../result-history-selection/spec.md) 覆寫原方案，更新實際人工修改的來源與時間；'
        '既有「計算時間」同步描述不代表新增求解批次或虛構另一次計算時間，原求解時間仍依成果格式保存。'
    ),
}

prepared = []
totals = {'ADDED': 0, 'MODIFIED': 0, 'REMOVED': 0}
for delta_path in paths:
    relative = delta_path.relative_to(Path(status['changeRoot']) / 'specs')
    cap = relative.parent.as_posix()
    main_path = ROOT / 'openspec' / 'specs' / relative
    delta = delta_path.read_text(encoding='utf8')
    old = main_path.read_text(encoding='utf8') if main_path.exists() else None
    old_blocks = requirements(old) if old else {}
    merged = dict(old_blocks)
    actions = []
    for op in re.finditer(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements\s*\n(.*?)(?=^## |\Z)', delta, re.M | re.S):
        kind = op[1]
        assert kind != 'RENAMED'
        for title, block in requirements(op[2]).items():
            if kind == 'REMOVED':
                assert title in merged
                del merged[title]
            else:
                if kind == 'MODIFIED':
                    assert title in merged
                    previous = set(re.findall(r'^#### Scenario: (.+)$', merged[title], re.M))
                    current = set(re.findall(r'^#### Scenario: (.+)$', block, re.M))
                    assert previous <= current, (cap, title, previous - current)
                else:
                    assert title not in merged
                merged[title] = block
            totals[kind] += 1
            actions.append((kind, title, block))
    assert merged
    if old is None:
        assert all(kind == 'ADDED' for kind, _, _ in actions)
    heading = old.splitlines()[0] if old else f'# {cap} Specification'
    intro = '、'.join(f'「{title}」' for title in list(merged)[:2])
    nav = (
        '## 閱讀導航\n\n'
        f'- **P0 現在必讀**：本檔 Purpose 與 {intro}，確認此功能的主要行為。\n'
        '- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；'
        '成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 '
        '[結果驗證](../result-validation/spec.md)。\n'
        f'- **P2 需要時再讀**：[封存設計](../../changes/archive/{ARCHIVE}/design.md) 與 '
        f'[驗證紀錄](../../changes/archive/{ARCHIVE}/verification.md)；可先跳過與本次修改無關的情境。\n'
    )
    if cap in scope_notes:
        nav += '\n' + scope_notes[cap] + '\n'
    output = f'{heading}\n\n{nav}\n## Purpose\n\n{purpose(old or delta)}\n\n## Requirements\n\n'
    output += '\n\n'.join(merged.values()) + '\n'
    actual = requirements(output)
    for kind, title, block in actions:
        assert title not in actual if kind == 'REMOVED' else actual[title] == block
    touched = {title for _, title, _ in actions}
    assert all(actual[title] == block for title, block in old_blocks.items() if title not in touched)
    assert purpose(output) == purpose(old or delta)
    assert len(re.findall(r'^## Requirements$', output, re.M)) == 1
    assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', output, re.M)
    prepared.append((cap, main_path, old, output, actions))

assert len(prepared) == 15 and totals == {'ADDED': 31, 'MODIFIED': 40, 'REMOVED': 1}
BACKUP.mkdir(parents=True, exist_ok=True)
manifest = []
for cap, main_path, old, output, actions in prepared:
    backup = BACKUP / cap / 'before.md'
    assert not backup.exists(), 'Do not replace the pre-sync backup'
    backup.parent.mkdir(parents=True, exist_ok=True)
    if old is not None:
        backup.write_text(old, encoding='utf8')
    main_path.parent.mkdir(parents=True, exist_ok=True)
    main_path.write_text(output, encoding='utf8')
    manifest.append({'capability': cap, 'new': old is None, 'actions': [(k,t) for k,t,_ in actions]})
(BACKUP / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf8')
print(json.dumps({'capabilities': len(prepared), 'new_specs': sum(old is None for _,_,old,_,_ in prepared), 'operations': totals, 'preserved_untargeted_blocks': True, 'preserved_existing_purposes': True}, ensure_ascii=False))
