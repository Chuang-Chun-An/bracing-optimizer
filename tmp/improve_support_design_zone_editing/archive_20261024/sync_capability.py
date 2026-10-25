"""Merge the reviewed prerequisite capability and current delta, preserving newer history policy."""
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
MAIN = ROOT / 'openspec/specs/support-design-zone-settings/spec.md'
ORIGINAL = ROOT / 'openspec/changes/add-support-design-zones-and-forms/specs/support-design-zone-settings/spec.md'
DELTA = ROOT / 'openspec/changes/improve-support-design-zone-editing/specs/support-design-zone-settings/spec.md'
PATTERN = re.compile(r'^### Requirement: ([^\n]+)\n.*?(?=^### Requirement: |^## (?:ADDED|MODIFIED|REMOVED|RENAMED) Requirements|\Z)', re.M | re.S)

def requirements(text):
    matches = list(PATTERN.finditer(text))
    blocks = {match.group(1).strip(): match.group(0).strip() for match in matches}
    assert len(blocks) == len(matches), 'Duplicate requirement titles'
    return blocks

def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)

phase = sys.argv[1]
current = MAIN.read_text(encoding='utf-8')
if phase == 'prerequisite':
    assert current == (OUT / 'main_spec_before.md').read_text(encoding='utf-8'), 'Concurrent main-spec edit'
    preserved = requirements(current)
    assert len(preserved) == 3
    incoming = requirements(ORIGINAL.read_text(encoding='utf-8'))
    assert len(incoming) == 11
    additions = {name: block for name, block in incoming.items() if name not in preserved}
    lists = additions['支撐歸屬必須在同頁左右清單編輯']
    lists = replace_once(lists, 'Main 入口確定及接受必要成果確認前 Project 不變', 'Main 入口確定前 Project 不變')
    lists = replace_once(lists, '驗證依 main-project-validation delta 提示修正', '驗證依主專案驗證規格提示修正')
    lists = replace_once(lists, '使用者從 Main 入口把 T01 改乙並接受實際成果影響', '使用者從 Main 入口把 T01 改乙並確定')
    lists = replace_once(lists, 'SHALL 透過 Project 設定交易同步全部受影響成果材料、保留排列並更新材料問題及統計，沿成果確認／snapshot／cache 政策',
                         'SHALL 透過 Project 設定交易更新目前材料投影及統計、保留全部方案與勾選並標待驗證，不立即更新材料合法性問題，沿既有 snapshot／cache 政策')
    lists = replace_once(lists, '保留各原方案排列並撤銷相依整區判定', '保留全部方案、批次、排列與勾選並標待驗證')
    additions['支撐歸屬必須在同頁左右清單編輯'] = lists
    sources = additions['主畫面與其他輸入入口必須使用相同材料來源']
    sources = replace_once(sources, 'support_design_editing 的 Project 交易', '同一 Project 設定交易')
    sources = replace_once(sources, '沿既有整筆草稿三選守衛、材料同步／改派、成果確認及 snapshot／cache 政策',
                           '沿既有整筆草稿三選守衛、統一保留／pending 及 snapshot／cache 政策')
    sources = replace_once(sources, '沿原材料變更清除、確認與 cache 政策，不套 v1 resolver 投影／唯讀／材料保留例外',
                           '不套 v1 resolver 投影／唯讀模式；正式材料或分區實質變更與 v1 相同，保留全部方案與勾選並標 pending，不立即重驗材料或拆容器，沿既有 cache 政策')
    sources = replace_once(sources, '但其幾何成果 effects 不因材料保留例外而豁免',
                           '但實質幾何變更仍沿統一保留／pending 流程，不適用純識別碼改號例外')
    sources = replace_once(sources, '幾何造成的其他成果 effects 仍沿既有政策，不套用材料保留例外掩蓋幾何變更',
                           '實質幾何修改仍保留全部方案與勾選並標 pending，不藉材料來源投影沿用過期判定')
    additions['主畫面與其他輸入入口必須使用相同材料來源'] = sources
    header = current.split('## Requirements')[0]
    stale = '目前本 capability 尚未同步至主規格，故依實際基線使用 ADDED；精確標題及原 scenarios 源自已實作 `add-support-design-zones-and-forms`，不代表本次重做設定管理。已有主規格的其他衝突使用對應 MODIFIED，完整清單見 design D8 R1。'
    header = replace_once(header, stale, '')
    merged = dict(preserved)
    merged.update(additions)
    assert len(merged) == 11
    result = header.rstrip() + '\n\n## Requirements\n\n' + '\n\n'.join(merged.values()) + '\n'
    assert all(requirements(result)[name] == block for name, block in preserved.items())
    (OUT / 'prerequisite_synced.md').write_text(result, encoding='utf-8')
    MAIN.write_text(result, encoding='utf-8')
    print('Prerequisite: 8 missing requirements added; all 3 newer main requirements preserved exactly; 2 added blocks reconciled to their current pending policy.')
elif phase == 'change':
    assert current == (OUT / 'prerequisite_synced.md').read_text(encoding='utf-8'), 'Concurrent main-spec edit'
    merged = requirements(current)
    delta = requirements(DELTA.read_text(encoding='utf-8'))
    assert len(delta) == 5
    assert sum(name in merged for name in delta) == 3
    merged.update(delta)
    header = current.split('## Requirements')[0]
    nav_start = header.index('## 閱讀導航')
    purpose_start = header.index('## Purpose')
    nav = '''## 閱讀導航

- **P0 現在必讀（3 項）**：「型式識別碼必須可由使用者設定並同步引用」「左右清單搬移後必須接續來源清單操作」「材料變更必須同步既有成果」。先確認編號、連續操作及成果驗證政策。
- **P1 實作前／條件式閱讀**：匯入讀「Review 設定必須隨正式匯入交接」「首次匯入必須依附加或取代交接清冊」；入口、資格與相容性讀「支撐歸屬必須在同頁左右清單編輯」「只有正式且無阻擋錯誤的支撐能加入分區」「專案模式必須以設定區塊明確分流」；引用、刪除及材料來源讀其餘對應條款。成果保存與驗證另見[成果格式](../project-schema-compatibility/spec.md)與[結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀／可先跳過**：寬度比較細節、[本次驗證](../../changes/improve-support-design-zone-editing/verification.md)及[成果歷史設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md)。未涉及寬度、保存或驗證時可先跳過相關細節。
- **規則分類**：入口、型式識別、清冊交接與寬差提示為產品／Review 契約；寬差不新增工程合法性門檻。本規格不修改 Solver Preference、Temporary Solver Heuristic 或既有工程限制。

'''
    header = header[:nav_start] + nav + header[purpose_start:]
    result = header.rstrip() + '\n\n## Requirements\n\n' + '\n\n'.join(merged.values()) + '\n'
    assert len(requirements(result)) == 13
    assert all(requirements(result)[name] == block for name, block in delta.items())
    original_main = requirements((OUT / 'main_spec_before.md').read_text(encoding='utf-8'))
    assert all(requirements(result)[name] == block for name, block in original_main.items())
    assert not re.search(r'^## (?:ADDED|MODIFIED|REMOVED|RENAMED) Requirements', result, re.M)
    MAIN.write_text(result, encoding='utf-8')
    (OUT / 'final_synced.md').write_text(result, encoding='utf-8')
    print('Current change: 2 requirements added, 3 modified; all 5 delta blocks match exactly; 13 requirements total, with all 3 prior main blocks unchanged.')
else:
    raise ValueError(phase)
