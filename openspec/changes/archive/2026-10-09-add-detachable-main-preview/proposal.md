# Proposal：主畫面預覽圖獨立視窗

## 閱讀導航

- **P0｜現在必讀**：本文件的「快速摘要」、「現況與目標」、「In Scope／Out of Scope」；先確認使用者看得到的改變與邊界。
- **P0｜現在必讀**：`specs/main-preview-popout/spec.md` 的「開啟與單一視窗生命週期」及「獨立視窗必須呈現目前預覽」；定義驗收行為。
- **P1｜實作前閱讀**：`design.md` 的「Decision 1：共用場景資料、分離 View state」與「Decision 2：非模態單例視窗」；說明如何避免兩個預覽互相覆寫 Matplotlib 狀態。
- **P1｜實作前閱讀**：`docs/ARCHITECTURE.md` 的「3.1 Presentation」、「6. State Ownership」，以及 `main.py` 的 `_build_preview()`、`update_preview()` 與預覽互動 handlers。
- **P2｜需要時再讀**：`bracing_optimizer/presentation/widgets/preview_toolbar.py` 與 `tests/test_main_window_layout_smoke.py`；調整工具列或補 UI smoke test 時再讀。可先跳過 DXF Review preview、所有 Solver／Domain specs、`docs/DOMAIN.md` 與 `docs/SOLVER.md`，本變更不修改它們。

## 快速摘要

- 主畫面右側預覽受主視窗版面限制，複雜配置不易看清楚。
- 預覽工具列新增「另開視窗」入口，開啟可調整大小的非模態大視窗。
- 獨立視窗顯示與主畫面相同的最新工程配置，並保留全圖、縮放、平移、選取與匯出能力；同步選取只更新高亮，不重設任一視窗的視野。
- 同一時間只存在一個獨立預覽視窗；重複按鈕會叫回既有視窗，關閉後可再次開啟。
- 完整重畫會依最新內容與每個畫布自己的比例各自重新計算全圖範圍，不要求兩個視窗的座標 limits 完全相等；Project／Solver 資料、dirty state、儲存格式、工程規則或計算結果不變。

## 現況與目標

| | Before | After |
|---|---|---|
| 預覽空間 | 預覽固定在主畫面右側，大小受工作區分割限制 | 使用者可另開可縮放的大視窗查看相同配置 |
| 操作入口 | 工具列只有「全圖」與「儲存」 | 工具列增加「另開視窗」 |
| 更新方式 | 主畫面預覽由目前 Project input 與 committed results 重畫 | 主畫面與已開啟的獨立視窗都從同一正式資料更新 |
| 選取與視野 | 單一預覽更新 selection overlay | 兩個預覽同步相同 selection highlight，但不改變各自 viewport、倍率或 navigation history |
| 完整圖面 | 只有一個 canvas 的 home limits | 各 surface 依最新內容與自己的 canvas aspect ratio 計算 home limits |
| 視窗生命週期 | 無獨立預覽 | 單一非模態視窗，可叫回、關閉並再次開啟 |

## 主要流程

```text
主畫面預覽工具列 → 另開視窗
                    ↓
          已開啟？──是──→ 叫回並聚焦既有視窗
             │
             否
             ↓
    建立大型預覽視窗 → 依目前正式資料繪圖 → 使用者獨立查看／操作
             ↓
        關閉只釋放 UI 資源，不修改 Project
```

## 不變事項

- `ProjectDataModel` 與 `ProjectResultModel` 仍是工程輸入與 Solver 結果的唯一正式來源。
- 主畫面既有預覽、選取同步、全圖、平移、滾輪縮放及圖片匯出語意維持不變。
- 不新增 Project persistence 欄位，不影響 dirty state、save/load、DXF、Excel 或 Solver workflow。
- 不修改 Domain rule、Solver scoring、搜尋參數、合法性判斷或材料政策。

## Why

主畫面預覽固定在有限的右側工作區，當工程構件多或需要檢視細節時，使用者必須在較小畫面內頻繁縮放。新增可獨立放大的預覽視窗，可在不改變工程資料與計算流程的前提下提升圖面可讀性。

## What Changes

- 在主畫面 Preview navigation toolbar 新增「另開視窗」按鈕。
- 提供可調整大小、非模態且同時間僅一個實例的主畫面預覽視窗。
- 讓獨立視窗依目前 Project input、committed results、可見狀態與選取狀態顯示最新預覽；主畫面重畫時同步刷新已開啟的獨立視窗。
- 獨立視窗提供與主畫面一致的查看操作；其縮放與平移 viewport 各自保存，selection 同步只更新所有 active surfaces 的高亮，不得重設或改寫任何 surface 的 viewport、home limits、倍率或 navigation history。
- 明確區分刷新語意：保留視野時各 surface 恢復自己的 current viewport；完整重畫時則依最新 rendering content 與各自 canvas aspect ratio 重新計算並套用新的 home limits。
- 第一次開啟 popout 時以 embedded 當下 viewport 作為參考，並依 popout 自己的顯示比例擴展到至少涵蓋 embedded 原本可見範圍，不要求 limits 逐值相同，也不改變 embedded viewport。
- 關閉獨立視窗只清除視窗與互動資源，不變更正式資料、結果、dirty state 或主畫面 viewport。

## In Scope

- 主畫面預覽工具列的開啟入口與狀態。
- 獨立預覽視窗的建立、叫回、關閉、重新開啟與 resize 行為。
- 主畫面及獨立視窗共用正式場景資料後的同步重畫、選取同步與個別 viewport。
- 各 surface 的 home-limit 計算、selection-only overlay 更新、navigation state 保護與 popout 初始視野轉換。
- Presentation 層的生命週期、互動與 UI 測試。

## Out of Scope

- DXF Review 的獨立預覽視窗或其 visibility controls。
- 多個同時存在的主畫面預覽視窗、跨螢幕位置持久化或下次啟動自動還原。
- 新增工程資料、Solver 結果或圖片匯出格式。
- 修改主畫面整體版面、重做 Preview toolbar，或順帶拆分整個 `main.py`。

## Capabilities

### New Capabilities

- `main-preview-popout`：定義主畫面配置預覽如何開啟單一獨立視窗、維持最新內容與選取同步、保有獨立 viewport，並在關閉時維持零資料副作用。

### Modified Capabilities

- 無。

## Architecture、Domain、Solver 與 Workflow 影響

- **Architecture**：不改變既有 layer 或 dependency direction；功能留在 Presentation。實作會在既有大型 Main UI 內抽出足以支援兩個 preview surface 的小型顯示／互動責任，但不進行無關重構。
- **Domain／Solver**：無變更。
- **Workflow truth**：正式 Project／Result lifecycle 不變；新增的只有 Presentation-owned 視窗、viewport 與互動狀態。

## Impact

- 主要受影響程式：`main.py`、`bracing_optimizer/presentation/widgets/preview_toolbar.py`，以及必要時新增的 Presentation-only preview surface helper。
- 主要受影響測試：主視窗 layout smoke、preview interaction／projection tests；需確認單例視窗、同步更新、viewport 隔離與關閉後重開。
- 無新的第三方 dependency、公開 API、檔案格式或 migration。

## 尚未決定事項與重新評估條件

- 本提案不保存獨立視窗位置與大小；若後續明確要求跨 session 還原，需另行定義 persistence owner 與多螢幕失效處理。
- 本提案預設兩個 preview surface 的 viewport 獨立；若產品決策改為同步縮放／平移，需先重寫對應 Requirement 與互動驗收情境，不能在實作時自行改變。
