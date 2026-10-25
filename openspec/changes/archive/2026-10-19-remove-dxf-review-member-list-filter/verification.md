# 構件清單篩選移除驗證紀錄

## 閱讀導航

- **P0 現在必讀**：「驗證摘要」「測試期間的既有問題與重驗」；先確認完成度及多輪測試的實際結果。
- **P1 實作前閱讀／後續維護**：「情境與證據對照」「測試紀錄」；重驗清單、版面與 Preview 時使用。
- **P2 需要時再讀**：完整測試日誌與基線重現腳本；Solver、材料及來源辨識規格可先跳過，本次未修改其規則。

## 驗證摘要

驗證日期：2026-10-19。範圍為 [proposal.md](proposal.md) 定義的清單篩選移除，對照 [design.md](design.md) D1～D3、[delta spec](specs/dxf-waler-level-groups/spec.md) 及 [tasks.md](tasks.md)。

| 面向 | 結果 |
| --- | --- |
| Completeness | 7/7 tasks 完成；1 個 Requirement、7 個 scenarios 均有實作與測試證據 |
| Correctness | 完整清單、組別資訊、排除分類與選取保留符合需求；實際 Tk 版面與續作已驗證 |
| Coherence | 沿用 D1～D3：移除專用分支、保留共用組別查詢與選取同步，不建立第二份工程資料 |
| OpenSpec | `openspec validate remove-dxf-review-member-list-filter --strict` 通過 |
| 回歸結果 | 完整回歸 324 項中 323 項通過、1 項載入舊測試前提的 error；最新高程 Preview／GUI 31 項重跑全部通過，0 skip |

本次範圍無尚未解決的 CRITICAL／WARNING／SUGGESTION。完整回歸與後續重跑分別記錄，不宣稱同一輪完整回歸全綠。主規格已同步並於 2026-10-19 封存，封存時未重跑產品測試。

## 情境與證據對照

| Delta scenario | 實作與測試證據 | 結果 |
| --- | --- | --- |
| 直接呈現完整構件清單 | `dialog.py::_build_engineering_review` 直接建立樹與捲軸於第 0 列；`_refresh_member_tree` 無組別 predicate。`test_complete_member_tree_fills_frame_without_filter_row` 使用實際 Tk 驗證框架僅有樹與捲軸、無占位列與可用明細 | 通過 |
| 第二層待修來源仍可找到 | `test_complete_tree_keeps_groups_unresolved_sources_and_selection` 以第二層 failed source 驗證來源項目、組別標示與選取；原 unresolved 定位回歸保留 | 通過 |
| 跨組診斷在兩組均可定位 | 保留 `_review_item_groups` 的完整 provenance 與 `_review_group_suffix`。`test_fully_overlapping_groups_preserved_with_engineering_blocker`、原跨組明細測試驗證完整項目與多組標示、messages／blocking 不變 | 通過 |
| 已排除來源保持排除狀態且可查詢 | `test_complete_tree_keeps_excluded_sources_in_their_own_group` 分別測試第一層、第二層及 Strut 排除，確認專屬分類、選取、狀態及來源分類不變 | 通過 |
| 清單刷新保留現有選取 | 完整清單測試逐一選取正式構件、Strut 及待修來源後刷新，確認 key、畫面 selection、列順序／標記及 canonical items／messages 保持 | 通過 |
| 清單篩選不控制預覽或完成資格 | `test_preview_source_member_text_independence_and_complete_tree_does_not_mutate`；實際 Tk 的 `test_all_real_trees_and_formal_state_survive_every_filter_and_idle_flush` 保留全樹、hover、捲動、選取、問題等級、viewport、snapshot／revision、payload 及禁止額外工程提交 assertions | 通過 |
| 續作直接提供完整清單 | 實際 Tk 的 `test_hide_reopen_pause_memory_and_disk_resume_keep_only_session_choice` 驗證 cache／disk Resume 完整清單、原偏好及高程 session 行為；既有第二層 Project round-trip 測試通過 | 通過 |

程式位置：[dialog.py](../../../../dxf_import/dialog.py)。測試位置：[分組測試](../../../../tests/test_dxf_waler_level_groups.py)、[實際 Tk 版面測試](../../../../tests/test_dxf_review_layout.py)、[高程 GUI 測試](../../../../tests/test_dxf_preview_elevation_gui.py)。

## 測試紀錄

| 檢查 | 結果與日誌 |
| --- | --- |
| 修改前 focused baseline | 68 項通過；[baseline_focused.log](../../../../tmp/remove_dxf_review_member_list_filter/baseline_focused.log) |
| 修改後分組＋Review items | 69 項通過；[focused.log](../../../../tmp/remove_dxf_review_member_list_filter/focused.log) |
| 初輪實際 Tk GUI＋版面 | 76 項中 74 項通過、2 項當時既有 errors、0 skip；版面模組 67 項均通過；[gui_layout_unsandboxed.log](../../../../tmp/remove_dxf_review_member_list_filter/gui_layout_unsandboxed.log)。這兩項高程情境在後續完整回歸及最新 GUI 重跑已通過 |
| 修改前 GUI 備份重現 | 只執行出錯的 2 項，均在同一來源高程命令拋出同一例外；[baseline_gui.log](../../../../tmp/remove_dxf_review_member_list_filter/baseline_gui.log)、[重現腳本](../../../../tmp/remove_dxf_review_member_list_filter/check_baseline_gui.py) |
| Final regression | 324 項：323 通過、1 error、0 skip，耗時 717.260 秒；唯一 error 是執行期間已更新的高程測試前提，詳見下節；[regression.log](../../../../tmp/remove_dxf_review_member_list_filter/regression.log) |
| 最新高程 Preview＋GUI 重跑 | 31 項全數通過、0 error／failure／skip，耗時 73.937 秒；涵蓋完整回歸唯一出錯情境的新版測試及全部實際 GUI 測試；[preview_final.log](../../../../tmp/remove_dxf_review_member_list_filter/preview_final.log) |
| 靜態檢查 | `git diff --check` 無 whitespace errors；`rg` 搜尋 `dxf_import/` 與 `tests/` 未找到清單篩選常數、變數或方法的殘留引用 |

沙箱內 Tk 無法初始化 Tcl；將程式庫暫存於 workspace 重試仍失敗。其後已使用沙箱外執行完成實際 Tk 測試，未以 skip 取代視窗驗證。原高程 GUI 測試的 fixture import 改為 `from tests import ...`，以支援 tasks 指定的 package 形式 unittest 命令；其餘外部測試 fixture 使用 `PYTHONPATH=tests`。

## 測試期間的既有問題與重驗

### 初輪兩項來源高程 GUI 錯誤：後續重驗已通過

- `test_source_split_rebuilds_canvas_without_old_items_or_list_refresh`
- `test_batch_reintegration_exclusion_cancel_and_failed_edit_refresh_only_adopted_data`

兩者都呼叫 `DXFReviewWorkflow.set_member_elevation` 編輯整合前來源，現行 workflow 會拒絕並回報「請重新選取目前唯一的適用構件，不能編輯整合前來源高程。」。以本次修改前的 `dialog.py` 及 GUI 測試備份，在相同 workflow 上亦重現同一錯誤，故不是移除清單篩選引入的回歸。

工作區後續的來源高程測試更新已改用目前正式構件與既有保存資料情境；新版 `test_member_edit_rebuilds_canvas_without_old_items_or_list_refresh` 及批次整合／排除測試均在完整回歸與最新 31 項重跑通過。本 change 保留這些並行修改，未放寬工程契約或降低其 Assertions。

### 完整回歸的一項舊高程測試 error：新版情境重跑已通過

完整回歸載入的 `test_real_canonical_edit_and_source_split_use_resolved_workflow_values` 仍呼叫被拒絕的整合前來源高程編輯命令，因此同樣拋出上述例外。其檔案 `tests/test_dxf_preview_elevation_filter.py` 於 20:06:30 更新，晚於本輪程序 19:58:53 的啟動時間；錯誤 trace 的舊方法名稱亦與磁碟上新版不同。

最新版本為 `test_real_canonical_edit_and_legacy_separation_use_resolved_workflow_values`，透過原有 legacy 保存資料 fixture 驗證來源分離。本 change 未修改該測試檔；完整回歸後重新載入最新版本，執行全部高程 Preview 與 GUI 共 31 項，全部通過。產品程式 `dialog.py` 與 `review_workflow.py` 在完整回歸啟動前已完成修改，故針對後續更新的測試模組重跑，沒有重複執行耗時的 Y29 圖檔測試。

## Scope review

本次產品程式 patch 限於清單控制、兩處投影條件與過時註解，另修改對應三份測試及 `docs/WORKFLOW.md` 的操作說明。保留既有工作區與並行修改，不以整份工作區 Git diff 當作本 change 的修改清單。未更動工程規則、Solver、Project／Review schema、Preview 控制或問題等級篩選。實作階段未同步主規格或改寫已封存 change；封存階段僅同步本 change 的對應主規格並更新開發歷程。

## 封存結果

- Schema：`spec-driven`；4/4 artifacts 與 7/7 tasks 完成。
- 主規格：`dxf-waler-level-groups` 的 1 項 Requirement、7 個 scenarios 已與 delta 一致，其餘 8 項 Requirements 保持不變。
- 驗證：`openspec validate --specs` 為 53 passed／0 failed；change strict validation 通過。
- 開發歷程：專案 updater 回傳 `updated`，已寫入 [DEVELOPMENT_HISTORY.md](../../../../docs/DEVELOPMENT_HISTORY.md)。
- 封存位置：`openspec/changes/archive/2026-10-19-remove-dxf-review-member-list-filter/`。
