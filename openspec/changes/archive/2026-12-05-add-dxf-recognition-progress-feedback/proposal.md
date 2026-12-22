# Proposal

## 閱讀導航

- **P0 現在必讀**：本文件的「快速摘要」、「現況與目標」、「主要流程」與「不變事項」；先確認本 change 只增加執行中回饋，不改 DXF 辨識結果。
- **P0 現在必讀**：`specs/dxf-recognition-progress-feedback/spec.md` 的「辨識期間必須回報固定十個粗階段」與「完成或失敗必須結束執行中狀態」；這兩項是使用者可見驗收基準。
- **P1 實作前閱讀**：`design.md` 的 Decision 1～4，以及 `docs/ARCHITECTURE.md` §7.1「DXF Import and Review」；確認背景工作、UI thread bridge 與 workflow transaction 的責任界線。
- **P1 實作前閱讀**：`dxf_import/dialog.py` 的 `_convert_preview()`／`_perform_conversion()`、`dxf_import/review_workflow.py` 的 `recognize()`，以及 `tests/test_dxf_review_workflow.py` 的 conversion tests。
- **P2 需要時再讀**：角撐或其他角色內部辨識 spec；只有實作時發現進度觀測點會改變演算法流程才需回頭檢查。Solver、材料、Project persistence 與完成後工程資料顯示可先跳過。

## 快速摘要

- 現況只有左下角「DXF 正在辨識」，辨識耗時較長時無法得知目前進行到哪個工作。
- 本 change 增加固定 10 個粗階段，顯示目前階段位置、工作名稱、適用時的圖層名稱及已耗時。
- `n/10` 只表示流程位置，不宣稱實際時間百分比；畫面使用不定進度提示，不預估剩餘時間。
- 辨識工作改由不阻塞 Tk UI 的背景執行方式完成，UI 只消費安全傳回的進度與結果事件。
- DXF 辨識規則、執行順序、結果、Review transaction、保存格式與 Solver 行為全部維持不變。

## 現況與目標

| | Before | After |
| --- | --- | --- |
| 執行中資訊 | 只顯示「DXF 正在辨識，請稍候……」 | 顯示 `辨識中（n/10）｜階段名稱`，適用時附目前圖層與已耗時 |
| UI 回應 | 辨識在 Tk 主執行緒同步執行，耗時期間無法持續刷新 | 辨識期間 UI 可持續更新進度與 elapsed time |
| 進度語意 | 無 | 固定粗階段位置；不等同完成百分比或剩餘時間估算 |
| 辨識成果 | 依現有 workflow 產生與採用 | 完全沿用現有 workflow transaction 與成果 |

## 主要流程

```text
使用者開始辨識
  -> UI 進入執行中狀態
  -> 背景工作依序回報 10 個粗階段
  -> UI 顯示階段／圖層／已耗時及不定進度提示
  -> 背景工作回傳成功或錯誤
  -> UI 主執行緒沿用既有成功刷新或錯誤處理
```

## 不變事項

- 不改 DXF entity 讀取、候選生成、角色處理順序、工程關聯、驗證或 Review 判定。
- 不新增 candidate cap、timeout、取消辨識或略過慢速角撐流程。
- 不以圖層數或階段數宣稱時間百分比，也不提供剩餘時間估算。
- 不改 `DXFReviewWorkflow` 的成功採用、失敗保留、revision 或 canonical `world_result` ownership。
- 不改 Project／Review persistence schema、Domain、Solver 或匯入完成後的工程資料呈現。

## Why

DXF 圖層辨識依圖面複雜度可能從數秒延長到數分鐘；目前單一「辨識中」訊息無法讓使用者判斷流程正在處理哪個部分，且同步執行會使畫面看似停住。新增誠實的粗階段回饋可降低等待期間的不確定感，同時避免用不可靠的百分比誤導使用者。

## What Changes

- 新增 10 個固定、可理解的辨識粗階段：準備來源與圖層、辨識圍令、辨識支撐、辨識斜撐、辨識角撐、辨識中間柱、辨識托梁、建立工程關聯、驗證辨識結果、建立檢核畫面。
- DXF Review 左下方狀態區在執行期間顯示目前 `n/10` 階段、階段名稱、適用時的圖層名稱及已耗時。
- 使用不定進度提示；`n/10` 明確代表流程位置，不代表已花費或剩餘時間比例。
- 讓辨識工作不阻塞 Tk 主執行緒，並以 thread-safe 事件將進度、成功與失敗交回 UI。
- 成功與失敗後回到既有 Review 狀態刷新、按鈕守衛及錯誤呈現。

### In Scope

- 首次辨識、圖層用途變更後重新辨識，以及由既有 Dialog 入口啟動的同一完整辨識流程。
- 粗階段進度 contract、背景執行生命週期、過時事件防護及 Presentation 測試。
- 驗證背景執行前後的辨識成果與既有同步 workflow 等價。

### Out of Scope

- 精確百分比、預估剩餘時間、依歷史資料估時或每個來源圖元的細粒度進度。
- 取消、暫停或中斷辨識，以及因此衍生的 rollback／partial result contract。
- 角撐或其他辨識演算法的效能優化、排序、規則或候選集合變更。
- Solver、CAD、Project persistence、DXF 檔案格式或 Review 完成後資料面板的改版。

## Capabilities

### New Capabilities

- `dxf-recognition-progress-feedback`: 定義 DXF Review 完整辨識期間的 10 階段可見回饋、非時間百分比語意、UI 持續回應及成功／失敗收尾行為。

### Modified Capabilities

- 無。

## Impact

- **Presentation**：`dxf_import/dialog.py` 的辨識啟動、執行中狀態、Tk 主執行緒事件輪詢、成功與錯誤收尾。
- **DXF workflow／infrastructure boundary**：`dxf_import/review_workflow.py` 與 `dxf_import/importer.py` 增加只讀進度回報 contract／觀測點；不得將 Tkinter 或顯示文字帶入辨識核心。
- **Tests**：擴充 DXF Review GUI／workflow focused tests，驗證階段順序、圖層顯示、主執行緒安全、過時事件防護、成功／失敗收尾及結果等價。
- **Dependencies／persistence**：不新增外部 dependency，不修改任何 persistence schema。
- **Architecture／Domain／Solver／Workflow truth**：沿用現有 Architecture 與 `DXFReviewWorkflow` transaction；不改 Domain 或 Solver truth。若實作證明背景執行需要改變正式 transaction ownership 或允許並行 mutation，必須停止並重新評估本 proposal，而不是自行擴大 scope。

## 尚未決定事項與重新評估條件

- 進度元件可沿用左下狀態列加上小型 `ttk.Progressbar`，或在同一 footer 內使用等價的緊湊配置；這是純 Presentation choice，不得改變上述文字資訊與語意。
- 若目前 ezdxf document 或 workflow 中存在不可安全跨執行緒使用的物件，Design 所列背景邊界需改成安全的單一 worker ownership 或其他不阻塞 UI 的等價方案；不得以重新讓 Tk 主執行緒長時間同步執行作為完成方案。
