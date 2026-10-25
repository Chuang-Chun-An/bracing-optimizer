# 驗證報告：flatten-analysis-result-tabs

## 閱讀導航

- **P0 現在必讀**：「驗證摘要」「檢查結果」，確認完成度與是否有未解問題。
- **P1 實作前閱讀**：後續維護前讀「需求與情境對照」「設計一致性」及 [design.md](design.md) D1–D4。
- **P2 需要時再讀**：「測試證據」「畫面檢查」「範圍與限制」；可先跳過完整測試日誌及與本次 UI 導覽無關的 Solver／Domain 文件。

驗證日期：2026-10-24。採用 [proposal.md](proposal.md) 的方案 A，對照 [delta spec](specs/result-history-selection/spec.md) 與 [tasks.md](tasks.md)。

## 驗證摘要

| 面向 | 結果 |
| --- | --- |
| Completeness | 12/12 任務完成；3/3 Requirement、15/15 Scenario 有實作與驗證依據 |
| Correctness | 五頁同層、直接導覽、選用限制、共用驗證、跨頁同步及 Project 切換符合規格 |
| Coherence | 遵循 D1–D4；保留 Application 正式成果及交易責任，無新 persistence contract |

## 檢查結果

- **CRITICAL**：無。
- **WARNING**：無未解項目。
- **SUGGESTION**：無需隨本次完成的額外修改。

實作與相關回歸通過。此節記錄實作驗證時的結果；後續規格同步及封存結果見「封存紀錄」。

## 需求與情境對照

實作入口：

- [main.py](../../../../main.py)：`_create_results_tab` 建立五頁、`_refresh_results_tree` 刷新兩個視角、`_select_results_tab` 直接選總覽、`_sync_results_footer` 共用驗證控制；新建及 hydrate Project 清除查看狀態。
- [result_history_panel.py](../../../../bracing_optimizer/presentation/result_history_panel.py)：固定 `members`／`batches` 視角、共用列表／圖塊／明細、handler 防守、有效列保留及失效列清除。

以下 H 指 [test_result_history_ui.py](../../../../tests/test_result_history_ui.py)，L 指 [test_main_window_layout_smoke.py](../../../../tests/test_main_window_layout_smoke.py)，I 指 [test_interface_presentation.py](../../../../tests/test_interface_presentation.py)。表內名稱為各檔測試方法去除 `test_` 前綴。

| Requirement／Scenario | 測試證據 |
| --- | --- |
| R1／S3 從未計算 | H：`all_members_and_batches_share_one_history_preview_does_not_select`，同時檢查無方案及 RC 不適用 |
| R1／批次已部分被單支取代 | H：`ten_member_batch_reports_nine_used_and_scrolls_without_adoption`，精確檢查 10 支／使用 9 支，查看不採用 |
| R1／計算紀錄查看全區方案不取代人工方案 | H：`batch_plan_controls_preserve_manual_selection_until_explicit_batch_use`，支撐／圍令兩種情境，包含 click、space、停用按鈕與直接 handler |
| R1／首次進入直接看到構件總覽 | L：`analysis_pages_are_direct_siblings_with_default_and_explicit_navigation`，五個直接子頁、順序、預設頁及無第三層 Notebook |
| R1／離開工作區再返回保留分析頁 | L：同上，逐一對五個頁面檢查手動返回 |
| R1／小視窗仍可使用所有分析入口 | L：`all_analysis_tabs_can_be_clicked_and_history_content_fits_supported_sizes`，實際 tab hit region 點擊及內容邊界檢查；另有帶成果畫面檢查 |
| R1／換頁與歷史預覽沒有正式副作用 | H：`full_app_navigation_and_history_preview_preserve_formal_state_and_browsing`，比對 payload、dirty、材料與正式預覽圖形，驗證無採用／完整驗證呼叫 |
| R2／從其他分析頁跳轉至結果 | L：`analysis_pages_are_direct_siblings_with_default_and_explicit_navigation`，從所有分析頁直接返回總覽 |
| R2／兩個歷史頁都能操作驗證 | L：`history_pages_share_verification_controls_and_other_pages_hide_them`；H：`full_app_selection_adoption_manual_confirmation_and_validation_refresh_both_views` 執行真實驗證流程 |
| R2／目前區域與匯出說明不再指向舊入口 | L：檢查五頁目前區域與無工程編輯按鈕；I：`excel_export_action_belongs_to_result_export_tab` 保留原匯出位置及新導覽文字 |
| R3／單支改選後兩頁一致 | H：`full_app_selection_adoption_manual_confirmation_and_validation_refresh_both_views`，兩頁選用、批次數、待驗證與正式範圍一致 |
| R3／整批選用後總覽同步 | H：同上，先改選單支再明確整批選用，確認總覽更新、批外選用保留及未重驗 |
| R3／換頁保留仍存在的查看位置 | H：`full_app_navigation_and_history_preview_preserve_formal_state_and_browsing` 與 `refresh_preserves_valid_browsing_and_clears_removed_rows_and_empty_projects` |
| R3／刪除構件或更換 Project 清除過期查看資料 | H：`full_app_project_load_clear_and_member_deletion_clear_browsing`，同一批 ID 重新載入、刪除與清空均清除過期查看資料 |
| R3／刷新失敗保留已提交配置 | H：`full_app_refresh_failure_keeps_committed_selection_and_sets_projection_guard`，注入批次頁刷新錯誤，確認正式採用保留且進入既有 guard |

H 亦驗證真實新採用、人工 staging／確認後覆寫原方案、不增加批次，以及兩頁重新取得已替換的成果 model。既有 actions、delivery、engineering edit、preview、Project transaction 與 Waler adoption 回歸補充原有流程證據。

## 設計一致性

- **D1**：同一 `ResultHistoryPanel` 類別建立兩個固定視角；沒有內部 Notebook，`history_panel.members`／`results_tree` 仍是總覽參照。
- **D2**：兩頁指向同一正式歷史，只有 widget 選取狀態各自保存。正式投影在原刷新入口更新，頁面不建立第二份可修改成果。錯誤仍經既有 projection guard。
- **D3**：Notebook 外只有一組驗證與範圍資訊；總覽／紀錄共用，其他三頁隱藏。手動驗證沿實作前已存在的 `_validate_current_results` 草稿守衛後排程；design 只校正該既有入口名稱，無改驗證行為。
- **D4**：使用真實 Tk 元件、真實主視窗及座標點擊，保留原選用防守 assertions；補測材料／預覽及狀態副作用。

## 測試證據

以下日誌位於工作區 `tmp/flatten-analysis-result-tabs/`：

| 檢查 | 結果 | 證據 |
| --- | --- | --- |
| 擴大回歸：任務指定七個模組，另加 Project transaction 與 Waler adoption | 130 項通過，0 failure／error／skip | [regression.log](../../../../tmp/flatten-analysis-result-tabs/regression.log) |
| 最終任務指定七模組回歸 | 105 項通過，0 failure／error／skip；無背景 Tcl 錯誤 | [final-regression.log](../../../../tmp/flatten-analysis-result-tabs/final-regression.log) |
| 最終結果歷史元件（包含新增的十支批次案例） | 13 項通過，0 failure／error／skip | [final-history-ui.log](../../../../tmp/flatten-analysis-result-tabs/final-history-ui.log) |
| Presentation 與 Application／Domain 邊界 | 14 項通過 | [boundaries.log](../../../../tmp/flatten-analysis-result-tabs/boundaries.log) |
| OpenSpec | `openspec validate flatten-analysis-result-tabs --strict` 通過 | CLI 輸出：`Change 'flatten-analysis-result-tabs' is valid` |
| 差異檢查 | scoped `git diff --check` 通過；對照修改前副本確認無無關變更 | `tmp/flatten-analysis-result-tabs/before/` |

上述測試有重複執行，不能相加當成獨立案例數。GUI 在可啟動 Tcl/Tk 的一般本機執行環境測試，沒有以 sandbox 下的初始化失敗或 skip 當作通過。第一輪整合發現舊 layout smoke fixture 殘留計時回呼，已統一使用取消回呼後關閉視窗的清理方式，最終回歸確認不再出現背景錯誤。

## 畫面檢查

以測試成果、指定測試視窗 handle 擷取並查看：

- [900×600 構件總覽](../../../../tmp/flatten-analysis-result-tabs/900x600-members.png)
- [900×600 計算紀錄](../../../../tmp/flatten-analysis-result-tabs/900x600-batches.png)
- [1024×768 計算紀錄](../../../../tmp/flatten-analysis-result-tabs/1024x768-batches.png)

五個標籤同層可見；列表保留雙向捲動、圖塊、問題明細、編輯與驗證控制。900×600 下原 pack 排列會把明細擠出畫面，已在結果元件內改以可縮放的列分配空間；帶成果狀態下兩頁明細均仍可見。最大化的五頁點擊與內容可見性由 L 測試涵蓋。

## 範圍與限制

本次修改限 `main.py`、結果歷史 Presentation 元件、三個對應測試檔、README／Workflow 的結果導覽，以及本 change 文件。未變更 Application 選用交易、Domain、Solver、Infrastructure 或 schema；不新增套件。工作區原有其他修改保留，未建立 commit。

驗證針對本 change 的相關模組與工程邊界，未執行整個 repository 測試或發行包驗證。沒有本次功能的已知未解問題；跨啟動記住頁籤、其他工作區與右側預覽重設計均不屬本次範圍。

## 封存紀錄

2026-10-24 完成封存至 `openspec/changes/archive/2026-10-24-flatten-analysis-result-tabs/`。

- [主規格](../../../specs/result-history-selection/spec.md) 已同步：修改 1 項需求、新增 2 項需求，其他 6 項需求及既有情境保留；逐一比對全部 delta 需求均一致。
- `openspec validate --specs --strict`：59 份主規格通過、0 失敗。
- 四份規劃文件及 12/12 任務完成，採用本報告既有實作驗證與測試證據，封存階段未重跑 GUI 測試。
- `.openspec.yaml` 隨目錄保留；封存造成的外部相對連結已修正並驗證。
- 專案 updater 已更新 [開發歷程](../../../../docs/DEVELOPMENT_HISTORY.md)，回傳 `updated`；未建立 commit。
