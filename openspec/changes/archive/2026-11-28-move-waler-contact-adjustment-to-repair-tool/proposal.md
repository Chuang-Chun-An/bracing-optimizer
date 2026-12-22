# Proposal：將圍令接觸位置調整改為 DXF 修改工具

## 閱讀導航

| 優先度 | 現在要回答的問題 | 文件／段落 | 閱讀目的 |
| --- | --- | --- | --- |
| P0 現在必讀 | 使用者操作會怎麼改？ | 本文件「快速摘要」「現況與目標」「主要流程」 | 確認入口、欄位與提醒行為 |
| P0 現在必讀 | 原本的幾何安全規則是否保留？ | [dxf-waler-contact-adjustment](../../specs/dxf-waler-contact-adjustment/spec.md)「無唯一合法剛體解時 SHALL 原子失敗」 | 確認預覽、套用與失敗仍是同一交易 |
| P0 現在必讀 | 寬度差異如何提醒？ | [support-design-zone-settings](../../specs/support-design-zone-settings/spec.md)「辨識寬度與設計寬度必須分開呈現」 | 確認沿用 `> 1 mm` 黃色、非阻擋政策 |
| P1 實作前閱讀 | UI 與資料責任如何安排？ | [design.md](design.md) D1～D5 | 理解工程資料、修改工具與比較 helper 的分工 |
| P2 需要時再讀 | 舊調整如何恢復？ | [dxf-waler-contact-adjustment](../../specs/dxf-waler-contact-adjustment/spec.md) 的 baseline／replay scenarios | 修改 Pause／Resume 或 recovery 時才需要 |

本次可先跳過 Solver 搜尋、材料評分、DXF 圍令自動辨識、斜撐連接候選與成果匯出 specs；這些行為不變。

## 快速摘要

- DXF Review 的一般工程資料只保留圍令的唯讀圖面寬度，不再直接放置可改變正式幾何的背填／寬度輸入欄位。
- 「修改工具」新增圍令接觸位置調整入口，保留背填厚度與圍令寬度各自的圖面值／採用值，以及既有的預覽後套用流程。
- 以圖面寬度為共同基準，分別比較採用寬度與設計型式寬度；未取整差異 `> 1 mm` 顯示黃色提醒，`<= 1 mm` 不提醒。
- 提醒不阻擋預覽、套用、人工確認、完成匯入或計算，也不自動同步幾何、採用值或材料規格。
- 既有幾何重算、Brace 剛體平移、原子失敗與已保存調整 replay 行為維持不變。

## 現況與目標

「圖面寬度」是 DXF 來源辨識出的可靠實體寬度；「採用寬度」只用於人工修補接觸線位置；「設計型式寬度」則由分區所選材料規格的平面寬度解析而來。三者用途不同，不應互相覆寫。

| | Before | After |
| --- | --- | --- |
| 一般工程資料 | 圍令接觸位置調整欄位直接出現在工程資料區，可在查看資料時修改正式幾何 | 只顯示唯讀圖面寬度與必要的設計寬度比較 |
| 修改入口 | 背填／寬度編輯與一般資料混在同一區 | 從「修改工具」明確開啟圍令接觸位置調整 |
| 修補內容 | 四個圖面值／採用值、預覽與套用已存在 | 原欄位與流程完整保留，只改入口與呈現位置 |
| 圖面與採用寬度 | 可不同，但沒有專用差異提醒 | 差異 `> 1 mm` 顯示黃色、非阻擋提醒 |
| 圖面與設計型式寬度 | 支撐已有提醒，圍令沒有同等呈現 | 圍令沿用相同門檻與非阻擋語意 |
| 資料關係 | 採用寬度與材料規格可各自變更 | 繼續獨立保存；提醒只揭露差異，不自動同步 |

## 主要流程

```text
選取正式圍令
  --> 工程資料顯示唯讀圖面寬度
  --> 比較圖面寬度與設計型式寬度
  --> 需要修補時開啟「修改工具」
  --> 顯示背填／圍令寬度的圖面值與採用值
  --> 比較圖面寬度與採用寬度，並一併呈現設計型式差異
  --> 預覽幾何影響
  --> 通過既有工程檢核後原子套用
```

## 不變事項

- 接觸線位移仍由背填與寬度的圖面值／採用值差額計算。
- Strut、Brace、CornerBrace 與 downstream geometry 仍使用既有重算及原子提交規則。
- 圖面寬度、採用寬度與設計型式材料仍是三個不同語意的資料；提醒不建立新的資料真相。
- 材料規格仍決定 Solver 可用料長、結果材料來源與材料統計；採用寬度不改材料。
- 不修改 Solver scoring、Candidate Count、Beam Width、Random Seed、搜尋階段、Jack 約束或材料比例政策。
- 不新增 Project schema、Review state version、匯出欄位或 persistence migration。

## Why

目前 DXF Review 把會改變正式幾何的圍令背填／寬度欄位放在一般工程資料旁，容易讓資料檢視與人工修補的責任混淆；同時，採用寬度或設計型式寬度與圖面寬度不一致時，使用者缺少清楚且一致的核對提醒。

## What Changes

### In Scope

- 一般工程資料保留圍令唯讀圖面寬度，移除該區的可編輯背填／寬度面板。
- 將既有圍令接觸位置調整放入 DXF Review「修改工具」，保留背填厚度與圍令寬度的圖面值／採用值、預覽影響及套用。
- 在工程資料顯示「圖面寬度 vs. 設計型式寬度」比較。
- 在修改工具顯示「圖面寬度 vs. 採用寬度」及可用時的設計型式寬度比較。
- 兩組比較均使用未取整絕對差，`> 1 mm` 黃色提醒，`<= 1 mm` 不提醒；未知或不可解析值顯示無法比較。
- 補齊入口可用性、提醒邊界、兩項同時不符、未知值、非阻擋行為及舊調整 replay 測試。

### Out of Scope

- 自動把採用寬度改成設計型式寬度，或把材料規格改成採用寬度對應規格。
- 把寬度差異升級為 blocking diagnostic、Engineering Hard Constraint 或 Solver 條件。
- 修改圖面寬度辨識、材料自動辨認、接觸面 recognition 或 Waler／Brace 幾何演算法。
- 修改 Main 的材料設定流程、Solver、材料統計、DXF／Excel 輸出或 Project schema。
- 重構其他修改工具或清理無關 UI 程式。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-waler-contact-adjustment`：將背填／寬度編輯定位為 DXF Review 修改工具，保留四個尺寸欄位、預覽與原子套用，並新增圖面寬度對採用寬度的非阻擋提醒。
- `support-design-zone-settings`：將既有圖面寬度與設計型式寬度的 `> 1 mm` 黃色提醒由支撐擴充至圍令，維持獨立資料與非阻擋語意。
- `dxf-review-engineering-data-presentation`：正式圍令的一般工程資料顯示唯讀圖面寬度與設計寬度比較，幾何調整入口改由修改工具提供。

## Impact

- **Presentation**：`dxf_import/dialog.py` 的工程資料區、修改工具入口、圍令接觸位置視窗／面板與提醒文字。
- **Domain helper**：`bracing_optimizer/domain/section_width.py` 的寬度解析與比較需要能供 Waler 與 Strut 共用，仍保持 pure function。
- **DXF workflow**：沿用 `DXFReviewWorkflow.preview_waler_contact_adjustment()`／`apply_waler_contact_adjustment()` 及既有 `WalerContactReviewState`；不改 transaction boundary。
- **Tests**：更新 DXF Review GUI、寬度比較與 Waler adjustment focused tests，再執行相關 Review regression。
- **Architecture／Domain／Solver**：沿用既有 layer responsibility；Domain 的三種寬度語意與 Workflow 的 UI 入口描述在實作完成後需更新，Solver truth 不變。
- **Compatibility**：既有保存的 Waler 尺寸 decision 仍依原欄位 replay；入口搬移不得清除、重算或默默改寫既有採用值。

## 尚未決定事項與重新評估條件

沒有尚未決定的產品行為。實作若發現既有修改工具只能承載一次性對話、無法在不複製 state 的情況下提供目前四欄與 preview overlay，應回報具體 UI lifecycle 衝突並調整呈現容器；不得為方便新增第二份尺寸 state 或改變既有 apply contract。
