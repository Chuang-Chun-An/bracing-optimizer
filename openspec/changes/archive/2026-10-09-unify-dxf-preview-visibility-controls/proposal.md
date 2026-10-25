# Proposal

## 閱讀導航

- **P0／現在必讀**：本文件「快速摘要」、「現況與目標」、「In Scope／Out of Scope」；確認本次只重整 DXF Review 預覽的顯示控制。
- **P0／現在必讀**：[`specs/dxf-review-layer-visibility/spec.md`](specs/dxf-review-layer-visibility/spec.md) 的「各構件角色可獨立顯示或隱藏」與「顯示切換不得改變 Review 真相」；確認使用者可見行為與無副作用邊界。
- **P1／實作前閱讀**：[`design.md`](design.md) 的「Decision 1：以角色可見性作為單一 UI truth」與「Decision 2：來源外框與工程構件共用角色篩選」；確認顯示層、聚焦例外與舊設定相容方式。
- **P1／實作前閱讀**：[`openspec/specs/dxf-review-preview-error-selection/spec.md`](../../specs/dxf-review-preview-error-selection/spec.md) 的「圖面可選取未解析錯誤來源」；修改可見來源或 hit index 時必讀。
- **P2／需要時再讀**：`docs/ARCHITECTURE.md` 的「3.1 Presentation」、「3.6 DXF Subsystem」與「6. State Ownership」；只有調整責任或狀態 owner 時再讀。Solver、材料、DXF recognition、Project persistence 與成果匯出 specs 可先跳過。

## 快速摘要

- 現在的預覽顯示控制以「原始外框／輔助線」切分，無法個別關閉圍令、支撐、斜撐等工程構件，連續壁也沒有清楚的獨立控制。
- 本 change 新增一致的「顯示項目」控制，涵蓋圍令、支撐、斜撐、中間柱、托梁、角撐、連續壁與輔助線，各角色均可獨立開關。
- 角色開關同時約束該角色的工程構件與可選的原始來源外框；既有「原始外框」概念保留為來源疊加的總開關。
- 角色開關只是在既有 render eligibility 之後追加的 Presentation filter；不得重新解釋或繞過 source exclusion、ignore、formal／provisional、manual repair、diagnostic drawing、確認狀態或其他既有顯示資格。
- candidate／temporary overlay 只在既有互動或修補工具的有效操作情境中保留必要提示；它們不得讓同角色其他基礎內容重新顯示，也不得改變角色開關或正式 Review truth。
- 隱藏只影響 Preview 呈現與命中範圍，不改變辨識、檢核、選取真相、完成條件、Project 資料或 Solver。
- 顯示偏好沿用 DXF Import 的本機 UI state，並依既有 Review 完成／暫停／取消 lifecycle 保存；舊設定缺少新角色時安全預設為顯示，不新增 Project schema。

## 現況與目標

「角色」是 DXF Review 對圖面內容的分類，例如圍令 `waler`、支撐 `strut` 或連續壁 `continuous_wall`。

| 面向 | Before | After |
| --- | --- | --- |
| 顯示控制 | 只有原始來源外框與輔助線的粗粒度切換 | 八種非忽略角色都有一致且獨立的顯示開關 |
| 工程構件 | 圍令、支撐、斜撐、中間柱、托梁、角撐全部一起顯示 | 可依角色關閉不需要檢視的工程構件 |
| 連續壁 | 混在原始來源外框內，無法清楚獨立控制 | 以「連續壁」角色獨立顯示或隱藏 |
| 來源外框 | 一個總開關控制大部分來源 | 保留總開關，並再與角色可見性共同決定是否顯示 |
| 資料影響 | 顯示偏好屬 UI state | 維持 UI-only；切換不造成 Review 或 Project dirty |

## 主要流程

```text
開啟 DXF 圖面預覽
  → 讀取本機顯示偏好（缺值則顯示）
  → 使用者在「顯示項目」切換一個角色
  → 先沿用既有 render eligibility，再套用角色可見性
  → 同步更新該角色的工程構件、來源外框與可命中範圍
  → 僅保留既有 selection／focus／active tool contract 必要的 overlay
  → 保留目前 viewport 與 Review 正式資料
```

## 不變事項

- 不修改 DXF layer classification、recognition、工程關聯、validation 或 Review 完成條件。
- 不修改任何 Solver scoring、候選數、搜尋流程、材料規則或工程限制。
- 不修改 Project row、Project JSON、paused Review schema、DXF 成果匯出或 Excel 匯出。
- 既有選取、來源聚焦與 error／critical source hit-index 規則仍以「畫面實際可見」為準；必要的聚焦例外不因角色開關失效，但只能顯示既有規格已允許聚焦且原本具備 render eligibility 的來源。
- 既有 candidate point 可繼續作為 candidate hit target；candidate／temporary overlay 不得被加入正式 member 或 error-source hit index，也不得產生新的命中語意。
- 「忽略」角色仍不進入 Preview，也不新增顯示選項。

## Why

DXF Review 圖面在構件多、來源線密集時容易互相遮蔽；現有控制無法讓使用者只保留正在檢查的角色，且連續壁、輔助線與工程構件的控制方式不一致。統一角色可見性可降低圖面雜訊，並讓使用者在不改變任何工程資料的前提下聚焦檢查目標。

## What Changes

- 在 DXF 圖面預覽提供一致的「顯示項目」控制區。
- 提供圍令、支撐、斜撐、中間柱、托梁、角撐、連續壁與輔助線八個獨立開關；預設全部顯示。
- 保留原始來源外框的疊加總開關，並使其與各角色開關有明確、可測試的組合規則。
- 讓角色切換同步更新畫面與依賴實際可見幾何的 hit index，同時保留 viewport、selection 與 focus semantics。
- 明定 candidate／temporary overlay 的例外範圍、既有命中行為及取消／完成／切換工具後的清除時機。
- 將角色顯示偏好保存於既有 DXF Import 本機 UI state；舊狀態或未知欄位採 backward-compatible fallback。

## In Scope

- DXF Review 的 Preview toolbar／顯示控制布局與繁體中文標籤。
- DXF source geometry、source text、正式工程 member 與 selection／focus／candidate／temporary overlay 的可見性投影。
- 顯示切換後的 incremental render、error source hit index 失效與重建。
- 本機 UI preference 的讀取、既有 Review lifecycle 保存與舊設定相容。
- Preview 既有 `640×480` 最小尺寸、`1100×800` 預設尺寸及有效工作區內的視窗還原行為。
- 相關 Presentation 單元測試、互動測試與既有 DXF Review regression tests。

## Out of Scope

- 主畫面的 Solver 結果可見性、Excel／DXF 成果匯出篩選或材料統計。
- 依單一構件 ID、DXF 原始 layer name 或任意群組建立額外篩選器。
- 修改構件辨識結果、來源排除、人工修補、確認狀態或完成條件。
- 將顯示偏好寫入 Project／paused Review persistence，或新增 schema migration。
- 顏色、線型、構件命名與 Preview rendering architecture 的全面重構。

## Capabilities

### New Capabilities

- `dxf-review-layer-visibility`: 定義 DXF Review 預覽依角色顯示／隱藏、來源外框組合、聚焦例外、UI-only state 與偏好相容行為。

### Modified Capabilities

- 無。既有 `dxf-review-preview-error-selection` 已以「實際繪製可見性」定義命中規則，本 change 只提供新的可見性輸入，未改變其 requirement。

## Architecture／Domain／Solver／Workflow 影響

- **Architecture**：沿用既有 DXF Presentation owner；`dialog.py`／`preview.py` 持有 UI-only 可見性，不新增跨 layer dependency。
- **Domain**：不變；角色可見性不是 Engineering Hard Constraint。
- **Solver**：不變；不影響輸入、合法性、搜尋或結果。
- **Workflow truth**：正式 DXF Review lifecycle 不變；只新增可保存於本機的 Presentation preference，不成為 Project 或 Review truth。

## Impact

- 主要受影響程式：`dxf_import/dialog.py`、`dxf_import/preview.py`。
- 主要受影響測試：`tests/test_dxf_input.py`、`tests/test_dxf_review_items.py`、`tests/test_dxf_source_exclusion.py`，以及新增或最接近顯示控制的 Presentation 測試。
- 不新增第三方 dependency、公開 API、Project schema 或 migration。
- 工作樹目前在 `tests/test_dxf_input.py` 有其他未提交修改；實作時必須保留並避免覆蓋。

## 尚未決定與重新評估條件

- 控制區採橫向 checkbox、可展開面板或選單屬純 Implementation Choice；實作時不得提高 Preview 既有 `640×480` 最小尺寸，並須維持 `1100×800` 預設／已保存 geometry 依有效工作區還原的行為。`1024×768` 不是本 change 額外宣告的 Preview contract。
- 若實作發現正式 member 與 source geometry 無法用既有 `role`／member type 穩定對應，應停止並修正 design；不得以名稱猜測或建立第二份工程分類。
- 若隱藏角色會破壞既有 selection／focus 或 error source 定位 contract，必須優先保留既有 spec，並回到本 change 調整顯示組合規則。

