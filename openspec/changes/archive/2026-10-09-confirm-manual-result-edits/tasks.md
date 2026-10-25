# Tasks

## 實作前閱讀

- **Task Group 1 前**：讀 `design.md` Decision 1、Decision 4，以及 `specs/waler-editor-result-mutation/spec.md` 的「只有確認才提交圍令修改」與「草稿錯誤不得破壞可確認狀態」。
- **Task Group 2 前**：讀 `design.md` Decision 1～3、Decision 5，以及 `specs/support-editor-result-mutation/spec.md` 的全部 Requirements；雙路 shared-layout group、current-invalid Confirm與 target-scoped stale測試不可省略。
- **Task Group 3 前**：讀 `design.md` Decision 1～5，以及 `specs/waler-editor-result-mutation/spec.md` 的全部 Requirements，特別確認 successful draft不是 Confirm fallback。
- **Task Group 4 前**：回讀 `proposal.md` 的 In Scope／Out of Scope、`design.md` 的 Architecture Alignment／Risks，確認沒有改到 Solver、Domain、persistence schema 或 draft preview scope。

## 1. 建立圍令 Application staging boundary

- [x] 1.1 在 `bracing_optimizer/application/plan_editing.py` 新增 typed Waler staged outcome 與 `stage_edit()`，以 deep copy 建立 `selected_plan`、`ratio_targets`、`manual_modified` 及 legacy-key cleanup，並以 `tests/test_plan_editing.py` 驗證來源 result 不變、changed result 正確且工程 invalid staged result可被回傳。
- [x] 1.2 實作 ordered segments 的 no-op 判定，確保相同 segments 不因衍生欄位重算而回報變更；以 `tests/test_plan_editing.py` 驗證既有 `manual_modified` true／false、相同值及修改後改回原值情境。
- [x] 1.3 在 Application提供 Waler capability-specific semantic baseline／comparison helper，只涵蓋 result identity、ordered segments及既有 `recalculate()`會使用的必要 target context；測試 target in-place／reference replacement可偵測，其他 Waler、visibility、calculated time與可重建衍生欄位不誤判 stale。
- [x] 1.4 保留既有 `WalerPlanEditing.recalculate()`、合法性、庫存與 score 語意，補上格式／重算失敗不修改來源 result 的測試；執行 `\.venv\Scripts\python.exe -m unittest tests.test_plan_editing -v` 驗證 Task Group 1。

## 2. 將 Support Editor 改為確認後提交

- [x] 2.1 在 `SupportPlanEditing`提供 capability-specific baseline／comparison helper，baseline只涵蓋 target Support，或正式雙路 shared-layout group中恰好兩支會被同步的 member identities、group identity與正規化 ordered pieces；測試 target／partner變更可偵測、無關 Support與非語意 metadata不誤判 stale。
- [x] 2.2 在 `main.py::_open_support_plan_editor()` 建立 committed semantic baseline token、current input validity與 session-local latest successful draft，讓新增、刪除、移動、類型／長度修改只呼叫既有 `SupportPlanEditing.stage_edit()` 並更新 Editor內 summary；以 `tests/test_interface_presentation.py`驗證互動期間正式 result、time、dirty、Results Tree與 Preview不變。
- [x] 2.3 新增「確認」handler：先完成或驗證目前 cell edit並取得當下完整 rows，以目前 committed solution重新 staging；解析／輸入限制／staging失敗時保持 Editor開啟、adoption零呼叫且不得 fallback到 successful draft，成功後再做 target／雙路兩支 stale check與獨立 no-op判定，changed時只採用一次。測試涵蓋工程 invalid result可確認、target或 partner stale拒絕、無關 Support變更仍可提交且保持其較新結果、單次 calculated time／dirty／refresh。
- [x] 2.4 將原「關閉」改為「取消」，並讓 `WM_DELETE_WINDOW`共用 discard handler；測試涵蓋修改後取消、右上角關閉、原本已 dirty、外部較新 committed state不被回滾、暫存後改回原 layout、錯誤後取消與 successful draft只供顯示，執行 `\.venv\Scripts\python.exe -m unittest tests.test_interface_presentation tests.test_plan_editing -v`。

## 3. 將 Waler Editor 改為確認後提交

- [x] 3.1 在 `main.py::_open_waler_plan_editor()` 使用 Application staged outcome維護 semantic baseline token、current input validity與 latest successful draft，讓 table、status、legality、庫存與 score summary從 draft讀取；以 `tests/test_interface_presentation.py`驗證修改期間正式 Waler result與主 Preview不變。
- [x] 3.2 新增「確認」handler與單次 Waler adoption helper：完成或驗證目前 cell edit並取得當下完整 segments，以目前 committed result重新 staging；解析／輸入限制／staging失敗時保持 Editor開啟、adoption零呼叫且不得 fallback到 successful draft，成功後再做 target semantic stale check與獨立 no-op判定，changed才替換正式 result並更新 `manual_modified`／time／dirty／Tree／Preview。測試涵蓋有效、工程 invalid、no-op、改回目前 committed segments、target／context stale、無關 result或 metadata不誤判及重複確認防護。
- [x] 3.3 將原「關閉」改為「取消」，並讓 `WM_DELETE_WINDOW`共用 discard handler；測試修改後取消、右上角關閉、原本已 dirty、外部較新 committed state不被回滾、輸入／重算錯誤不覆蓋 successful draft且錯誤後取消零 mutation，執行 `\.venv\Scripts\python.exe -m unittest tests.test_interface_presentation tests.test_plan_editing tests.test_project_navigation_guard -v`。

## 4. 整合、文件與驗證

- [x] 4.1 補強 `tests/test_project_results.py` 或 `tests/test_project_navigation_guard.py` 的正式成果 transaction regression，驗證確認前 persistence projection／export-readable committed state不變、確認後只更新一次且取消完全無 mutation；加入非 modal期間由第二 Editor、Solver replacement、Project切換或 input invalidation造成 target移除／替換時安全拒絕舊 session的測試，並執行受影響的 Project result tests。
- [x] 4.2 實作驗證完成後更新 `docs/WORKFLOW.md` 的 Manual Result Editing、committed result lifecycle、dirty behavior及 commit／rollback summary，把 immediate commit改為 confirm／discard truth；用 `rg -n "immediate commit|Manual edit|Support editor|Waler editor|Close" docs/WORKFLOW.md` 檢查不再殘留衝突敘述。
- [x] 4.3 執行 final regression：`\.venv\Scripts\python.exe -m unittest discover -s tests -v`，不得刪除測試、降低 assertion或忽略失敗；若有非本 change造成的既有失敗，記錄完整測試名稱與證據。
- [x] 4.4 執行 `openspec validate confirm-manual-result-edits --strict` 與 OpenSpec implementation verification，逐項對照兩份 delta specs、`design.md` 及本 tasks checklist，確認所有行為已實作且未超出 `proposal.md` scope。
