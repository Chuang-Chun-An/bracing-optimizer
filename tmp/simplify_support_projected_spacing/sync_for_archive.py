"""Apply the reviewed three deltas; preserve unrelated main requirements."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[2]
CHANGE = ROOT / 'openspec/changes/simplify-support-projected-spacing'
BEFORE = Path(__file__).resolve().parent / 'archive_before'
REQUIREMENT = re.compile(r'^### Requirement: ([^\r\n]+)\n(.*?)(?=^### Requirement: |\Z)', re.M | re.S)
SECTION = re.compile(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements\n(.*?)(?=^## (?:ADDED|MODIFIED|REMOVED|RENAMED) Requirements|\Z)', re.M | re.S)

NAV = {
 'support-adjacency': '''## 閱讀導航

- **P0 現在必讀（3 項）**：「DXF 新匯入支撐必須保留未分組」、「群組幾何不得要求支撐縱向重疊」及「相鄰 Jack 必須不分區域比較投影間距」。
- **P1 實作前閱讀**：同向、SharedLayoutGroup physical lane facts、Phase2、人工、minimum 及 diagnostics；投影數值、局部資料與成果來源讀 `../support-common-regions/spec.md`。
- **P2 需要時再讀**：Main edits、failure preservation 及 unrelated behavior；Jack／必要接點讀 `../support-jack-configuration/spec.md` 與 `../support-required-joints/spec.md`。Waler 及 DXF member recognition 可先跳過。
- **規則分類**：有效軸線、5°、同向、橫向排序與全 physical pair spacing >=500 mm 是 Engineering Hard Constraints；普通支撐不要求共同重疊，shared 內部 5 mm 與局部 invariants 保留。自動 local targets 是搜尋條件，人工豁免；來源 marker、local／projection 分離與 None 是資料契約，不調整 Phase1 評分或 RequiredJoints station。

''',
 'support-common-regions': '''## 閱讀導航

- **P0 現在必讀（3 項）**：「共同位置必須由現場幾何投影」、「投影間距數值判定必須保留工程門檻」及「局部工程資料必須與投影比較資料分離」。
- **P1 實作前閱讀**：雙路逐實體 Jack、必要接點、完整提交、來源識別與 typed projection；全部相鄰 pairs 讀 `../support-adjacency/spec.md`，各支自動目標讀 `../support-jack-configuration/spec.md`。
- **P2 需要時再讀**：raw 保存、人工豁免及 U1 顯示／匯出；必要接點完整契約讀 `../support-required-joints/spec.md`。DXF recognition 及 Waler 可先跳過。Capability 路徑沿用歷史名稱，新評估不建立共同區域。
- **規則分類**：spacing >=500 mm、保留的 shared local invariants 與 RequiredJoints 是 Engineering Hard Constraints；自動 local targets 是搜尋條件、人工豁免。數值認證、版本化保存證據、typed view 與來源標示是 Implementation Detail／資料契約，不能降低工程門檻或自動重判歷史成果。

''',
 'support-jack-configuration': '''## 閱讀導航

- **P0 現在必讀（3 項）**：「支撐必須有明確的千斤頂數量及目標區域」、「兩支千斤頂之間至少隔一段合法鋼材」及「自動配置只依各支局部目標而跨支撐比較不分區域」。
- **P1 實作前閱讀**：「完整成果必須保留每支千斤頂的位置」、「候選及快取必須涵蓋全部千斤頂」及「多千斤頂評分必須延用既有構件計算」。
- **P2 需要時再讀**：「人工編輯與輸出必須呈現全部千斤頂」及「目標區域 multiset 不建立永久 Jack identity」；相鄰 spacing／方向讀 `../support-adjacency/spec.md`，成果來源讀 `../support-common-regions/spec.md`，存檔讀 `../project-input-row-schema/spec.md` 與 `../project-schema-compatibility/spec.md`。Waler／DXF recognition 可先跳過。
- **規則分類**：實際數量、尺寸、Steel separation 及既有禁區是 Engineering Hard Constraints；自動 local target 符合性是自動搜尋條件、人工豁免，Jack-edge 是 Solver Preference。有限候選／diversity 是 Search Heuristics，不保證完備；canonical multiset、完整 placements 與 persistence projection 是 Implementation Detail／資料契約。

''',
}

def blocks(text):
    matches = list(REQUIREMENT.finditer(text))
    assert len({m.group(1) for m in matches}) == len(matches), 'duplicate requirements'
    return {m.group(1): m.group(0).rstrip() for m in matches}

def operations(text):
    result = {m.group(1): blocks(m.group(2)) for m in SECTION.finditer(text)}
    assert not result.get('RENAMED'), 'no rename approved'
    return result

def merge(capability):
    path = ROOT / f'openspec/specs/{capability}/spec.md'
    raw = path.read_bytes()
    original = path.read_text(encoding='utf-8')
    assert raw == (BEFORE / path.relative_to(ROOT)).read_bytes(), 'main changed after assessment'
    delta = (CHANGE / f'specs/{capability}/spec.md').read_text(encoding='utf-8')
    ops = operations(delta)
    existing = blocks(original)
    retained = dict(existing)
    for name, block in ops.get('MODIFIED', {}).items():
        assert name in retained, ('missing MODIFIED', name)
        old_scenarios = set(re.findall(r'^#### Scenario: ([^\r\n]+)', retained[name], re.M))
        new_scenarios = set(re.findall(r'^#### Scenario: ([^\r\n]+)', block, re.M))
        assert old_scenarios <= new_scenarios, ('missing scenario', name)
        retained[name] = block
    for name in ops.get('REMOVED', {}):
        assert name in retained, ('missing REMOVED', name)
        del retained[name]
    for name, block in ops.get('ADDED', {}).items():
        assert name not in retained, ('unexpected existing ADDED', name)
        retained[name] = block
    prefix = original[:REQUIREMENT.search(original).start()]
    prefix = re.sub(r'^## 閱讀導航\n.*?(?=^## Purpose\n)', NAV[capability], prefix, flags=re.M | re.S)
    # Purpose belongs to the existing main spec, not the delta merge.
    result = prefix + '\n\n'.join(retained.values()) + '\n'
    assert not re.search(r'^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements', result, re.M)
    assert blocks(result) == retained
    for name in set(existing) - set(ops.get('MODIFIED', {})) - set(ops.get('REMOVED', {})):
        assert retained[name] == existing[name], ('unrelated requirement changed', name)
    for section in ('ADDED', 'MODIFIED'):
        assert all(retained[name] == block for name, block in ops.get(section, {}).items())
    assert not (set(ops.get('REMOVED', {})) & set(retained))
    # Prepare every file before writing any main spec.
    return path, result, raw, {
        'capability': capability,
        'added': len(ops.get('ADDED', {})),
        'modified': len(ops.get('MODIFIED', {})),
        'removed': len(ops.get('REMOVED', {})),
        'unchanged': len(existing) - len(ops.get('MODIFIED', {})) - len(ops.get('REMOVED', {})),
        'final_requirements': len(retained),
        'unmentioned_scenarios_preserved': True,
        'purpose_preserved': True,
    }

prepared = [merge(capability) for capability in NAV]
for path, content, raw, report in prepared:
    newline = '\r\n' if b'\r\n' in raw else '\n'
    path.write_bytes(content.replace('\n', newline).encode('utf-8'))
reports = [item[3] for item in prepared]
(BEFORE.parent / 'archive_sync_result.json').write_text(json.dumps(reports, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(reports, ensure_ascii=False, indent=2))
