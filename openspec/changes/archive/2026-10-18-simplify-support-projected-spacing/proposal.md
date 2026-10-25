# 簡化支撐分區與相鄰 Jack 投影間距

## 閱讀導航

- **P0 現在必讀（3 項）**：本頁「快速摘要」「現況與目標」「不變事項」，可先跳過技術欄位及歷史 scenarios。
- **P1 實作前閱讀**：`design.md` D1～D4；`specs/support-adjacency/spec.md` 的幾何／spacing／minimum；`specs/support-jack-configuration/spec.md` 的局部目標。
- **P2 需要時再讀**：保存或匯出讀 `design.md` D5 與 `specs/support-common-regions/spec.md` 的來源／typed view；必要接點讀 D4。前置設計僅需追溯時讀 `../archive/2026-10-17-revise-support-zoning-common-regions/design.md`，不用重讀整份封存 change。

## 快速摘要

- 各支支撐在自己的局部目標區域求解，取消「局部區域必須唯一對應共同區域」與同組共同目標一致的要求。
- 相鄰支撐的全部實際 Jack 都比較投影間距，區域編號不再決定是否比較；門檻仍為 **≥500 mm**，正好500接受。
- 同組支撐可長短不同、兩端錯開、沒有重疊；保留有效軸線、5°、From→To同向、幾何相鄰排序及雙路內部規則。
- 保留既有局部搜尋、必要接點及材料評分；新比較使用獨立來源識別，舊成果不會在讀取／存檔時被改判。

## 現況與目標

「Zoning」是使用者指定的一組支撐；「局部區域」由每支自己的中間柱切分；「投影位置」是 Jack 現場中心在共同支撐方向上的座標。共同方向只提供量距基準，不再需要共同柱列／共同區域。

| 項目 | 現況（已封存規則） | 本 change 目標 |
|---|---|---|
| 自動目標 | local→common須唯一、同組multiset受嚴格限制 | 每支符合自己的local targets即可 |
| 同組幾何 | 全組必須有正長共同重疊 | 不要求重疊，端點接觸或分離亦可 |
| 相鄰比較 | 只比較同共同區域的Jack | 全部跨unit實際Jack配對都比較 |
| Y1A S13／S14各選局部2 | S13跨共同區域而在Phase1前被拒絕 | 可進局部搜尋，再依全部Jack投影間距選全域方案；不保證其他工程條件一定有解 |
| 結果來源 | `common-regions-v1` | 新評估為`projected-spacing-v1`，舊來源保留 |

## 主要流程

1. 使用者依設計圖指定Zoning、每支Jack數量與局部目標。
2. 驗證保留的群組幾何，建立共同方向及相鄰units，跳過共同重疊與柱列／目標對應流程。
3. 沿既有必要接點預檢、local cache及Phase1，在每支自己的區域產生候選。
4. 相鄰units的全部physical Jack中心，投影至共同方向，逐pair檢查≥500 mm；同源計算minimum、全域判定及diagnostics。
5. 完整成功的自動或changed人工重算，才提交新結果與新來源識別。

## 不變事項

普通支撐仍各自求材料排列；雙路`SharedLayoutGroup`仍共用ordered pieces及全部local centers，視為一個unit、對外逐lane比較、內部不互查一般500 mm，材料計兩份。局部柱位／區域公式、JackCount 1／2、重複目標、RequiredJoints的局部整數位置／側別與失敗保護、Phase1評分／容量／cache identity及人工draft／confirm／cancel／stale／no-op保持。

## Why

目前共同柱列映射會排除Y1A這種柱列斜接、各支局部第2區都有效的配置。使用者已確認真正需要協調的是相鄰Jack沿共同方向的間距，不需要區域相同或支撐具有重疊區段。

## What Changes

- **BREAKING（比較語意）**：取消同共同區域篩選，跨區Jack也須滿足500 mm；同一局部布局的新全域valid／minimum／選中方案可能與舊結果不同。
- 取消整組重疊gate、共同柱列matching／boundary對齊、strict common targets及候選後common target filter。局部target本身仍須存在且候選符合。
- 自動、人工、Phase2、minimum及顯示共用無區域篩選的physical pair集合；空pair只可能源自沒有鄰居或某側沒有實際Jack，不因區域不同。
- 新producer使用`projected-spacing-v1`及可區分的新evidence版本；保留`common-regions-v1`的保存規則與來源標示、legacy／unknown及U1顯示／匯出政策。

## In Scope

群組投影與比較contract、builder／wrapper、全部比較旁路、對應diagnostics／typed來源／UI／Excel／DXF文字、local baseline與Y1A驗收、實作完成後的長期文件更新。

## Out of Scope

本輪只建立規劃artifacts，不改production／tests／主規格／前置archive，不apply／sync／archive。未來apply也不修改Project schema、release assets、DXF構件辨識／分組政策、Waler Solver、支撐5°／同向／排序tie、雙路辨識／local共用規則、RequiredJoints或搜尋調參。不自動替使用者拆組／改區，不補Jack或放寬500 mm。

## Capabilities

### New Capabilities

無；沿用既有capability邊界，不新增相似名稱。

### Modified Capabilities

- `support-adjacency`：移除共同重疊要求，全部相鄰physical pairs使用同一投影間距／minimum／diagnostics。
- `support-common-regions`：退役共同區域對應功能，保留投影基準／numeric policy／資料分離，補新舊來源與evidence版本相容。既有capability路徑暫保留，避免無關的整體搬移。
- `support-jack-configuration`：自動只符合各支局部targets，跨unit比較不看區域；輸出呈現全部實際pairs。

## Impact

Domain的`support_common_regions.py`／`support_projection_numeric.py`、Application的builder／OptimizeSupportZone／SupportPlanEditing／support_comparison／ProjectResultModel、Algorithms的support pair／summary／snapshots，以及Main／SupportDialog／Excel／DXF consumers。沿用既有架構與資料owner，改變Domain與Solver的跨支撐規則、Workflow的來源分類；apply驗證後更新README及相關docs，現在不改長期truth。

## 已確認決策與重評條件

使用者已確認取消共同區域對應、取消共同重疊、依現場Jack中心正交至共同方向量距，≥500含等號，其餘既有工程規則保留。Marker字串及evidence版本是相容性implementation choice，見D5；沒有待決工程／產品問題。若發現需改schema、RequiredJoints或保留的雙路／方向規則，須另外回報，不擴大本scope。
