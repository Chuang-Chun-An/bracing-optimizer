# Proposal

## 閱讀導航

- **P0／現在必讀**：本文件的「快速摘要」、「現況與目標」、「主要流程」、「In Scope／Out of Scope」。
- **P0／現在必讀**：`specs/support-editor-result-mutation/spec.md` 的「人工修改採確認後提交」Requirement。
- **P0／現在必讀**：`specs/waler-editor-result-mutation/spec.md` 的全部 Requirements；這是本次新增的圍令編輯契約。
- **P1／實作前閱讀**：`design.md` 的「Decisions」與 `tasks.md`；以及主規格 `openspec/specs/support-editor-result-mutation/spec.md` 的 no-op、shared-layout group 行為。
- **P2／需要時再讀**：`docs/ARCHITECTURE.md` 的 Presentation／Application、State Ownership；`docs/WORKFLOW.md` 的「Manual Result Editing」與 dirty／commit summary。可先跳過 DXF、Solver 搜尋、匯出及其他 OpenSpec specs，因為本次不改那些流程。

## 快速摘要

- 現在支撐與圍令編輯器會在每次操作後立刻改寫正式成果，關閉視窗也不會還原。
- 改為在編輯器內維護「暫存草稿」：草稿可持續重算並顯示檢核摘要，但尚未成為 Project 正式成果。
- 新增「確認」按鈕；只有確認當下的完整輸入可成功 staging，且通過 stale check 時，才一次採用該次 staged outcome，更新 calculated time、dirty state、Results Tree 與 Preview。
- 原「關閉」改為「取消」；按取消或視窗右上角關閉都丟棄草稿，Editor 不產生任何正式 mutation；若期間沒有其他正式流程變更結果，成果即維持開啟前內容。
- 不改 Solver、工程合法性、評分、shared-layout group、資料格式或持久化 schema。

## 現況與目標

「暫存草稿」是編輯器工作階段內、尚未寫入 `ProjectResultModel` 的候選方案。

| 面向 | Before：目前行為 | After：目標行為 |
| --- | --- | --- |
| 新增、刪除、移動或修改構件 | 每次操作立即採用為正式成果 | 只更新暫存草稿與編輯器內摘要 |
| Results Tree／主 Preview | 每次操作立即刷新成修改後方案 | 確認前維持原正式成果；確認後才刷新 |
| 關閉按鈕 | 顯示「關閉」，只關視窗，不 rollback | 改為「取消」，丟棄草稿且不產生或回滾任何正式 mutation；沒有外部變更時原成果自然不變 |
| 視窗右上角關閉 | 與「關閉」相同，已修改內容仍保留 | 與「取消」相同，不提交草稿 |
| 確認 | 無此操作 | 重新驗證並 staging 當下完整輸入；失敗時留在 Editor 且不得改提交通過較早驗證的草稿，成功但無實際差異時視為 no-op |

## 主要流程

```text
開啟支撐／圍令編輯器
  → 以目前 committed result 建立 session draft
  → 使用者修改，Application 依既有規則重算 draft
  → 編輯器顯示 draft 狀態，正式成果保持不變
  → 確認：重新 staging 當下完整輸入
      → 輸入或 staging 失敗：保留 Editor 與錯誤訊息，不提交任何 draft
      → 成功且未 stale：no-op 關閉，或一次採用 staged outcome 並刷新正式畫面
    或
  → 取消／關閉視窗：丟棄 draft，正式成果保持不變
```

## 不變事項

- Support 與 Waler 的工程檢核、評分、庫存檢查及可接受 invalid 結果的既有規則不變。
- Support shared-layout group 的同步影響範圍與 no-op 判定不變；依目前正式 Domain／Application contract，這是雙路支撐中恰好兩支成員的共用 layout，只把 commit 時點延後到確認。
- `ProjectResultModel` 仍是正式 Solver result 的唯一 owner；Editor draft 不持久化、不匯出。
- Solver 計算、候選數、Beam Width、Random Seed、搜尋階段與 scoring 全部不變。

## Why

目前人工編輯器把每次互動直接提交成正式成果，使用者即使只是試排或按關閉離開，也可能在不明確知情下改掉 Solver 答案。需要加入清楚的確認／取消 transaction boundary，讓試改可安全捨棄。

## What Changes

- Support 與 Waler 編輯器改為 session-local draft，不在每次表格操作後修改正式 result state。
- 兩個編輯器新增「確認」，用來重新 staging 並一次提交確認當下的完整輸入；最近一次 successful draft 只供 Editor 顯示與繼續修正，不得在目前輸入失敗時作為 fallback 提交來源。
- 原「關閉」改為「取消」；取消與視窗關閉共用 discard semantics。
- 確認前只更新 Editor 內的 table、status 與 summary；正式 Results Tree、Preview、calculated time、persisted projection 與 dirty state 均保持不變。
- 確認實際變更後，沿用既有 adoption 副作用；確認 no-op 不產生 mutation。
- 工程上 invalid、但格式可處理的 draft 仍可依既有行為在確認後正式保存，供後續修正。
- 若 Editor 開啟後，同一 target 或 Support 雙路共用 layout 中會被同步的成員已被其他流程修改或移除，確認不得覆蓋較新的成果，並提示重新開啟 Editor；無關結果或非語意 metadata 變更不得造成 stale 誤判。

## In Scope

- 支撐配置編輯器的 draft、確認、取消與視窗關閉行為。
- 圍令方案編輯器的 draft、確認、取消與視窗關閉行為。
- 正式成果採用時點、目前輸入失敗時的拒絕確認、no-op、stale、dirty、calculated time、Results Tree 與 Preview 刷新。
- 相關 Presentation／Application boundary 測試與 `docs/WORKFLOW.md` 長期流程說明（實作驗證完成後更新）。

## Out of Scope

- Solver 搜尋、評分、工程限制、材料比例、候選生成或最佳化效能。
- 重新設計結果資料格式、Project persistence schema、匯出格式或 DXF 流程。
- 新增 undo／redo、多 Editor session 的協作或合併機制、跨 session 保留草稿；現行 UI 仍可能同時存在多個 Editor，本 change 只以 target-scoped stale rejection 防止舊 session 覆蓋較新成果。
- 與本功能無關的 Main UI 重構或通用 Dialog framework 抽取。

## Capabilities

### New Capabilities

- `waler-editor-result-mutation`: 定義圍令人工編輯的暫存草稿、確認提交、取消捨棄與正式結果副作用。

### Modified Capabilities

- `support-editor-result-mutation`: 將實際 Support 修改由 immediate commit 改為確認後 commit，並補足取消／視窗關閉的 rollback 語意。

## Impact

- **主要受影響程式**：`main.py` 的 `_open_support_plan_editor()`、`_open_waler_plan_editor()` 與既有 adoption helpers。
- **沿用 Application 能力**：`bracing_optimizer/application/plan_editing.py` 的 `SupportPlanEditing`、`WalerPlanEditing` 仍負責重算與驗證；不把工程規則搬進 UI。
- **主要測試**：`tests/test_interface_presentation.py`、`tests/test_plan_editing.py`，並視正式 result transaction 影響補充 `tests/test_project_navigation_guard.py` 或 `tests/test_project_results.py`。
- **相容性**：沒有對外 API、dependency 或 persistence schema 變更；既有已儲存專案可直接使用。
- **長期 truth**：預期只改變 `docs/WORKFLOW.md` 的 manual editing／commit／dirty 語意；不改 Architecture、Domain 或 Solver truth。

## 尚未決定事項與重新評估條件

- 目前提案決定確認前不替換主 Preview，僅在 Editor 內呈現 draft 摘要，以避免正式 projection 與 draft 混用。若實作時確認使用者必須在主幾何 Preview 上檢視草稿，需先重新評估並補充獨立的 draft preview contract，不得用暫時改寫正式 result 再 rollback 的方式達成。
