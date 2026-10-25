# 實作驗證紀錄

## 閱讀導航

- **P0 現在必讀**：「目前狀態」「驗證結果」「限制」，判斷哪些項目已實測、哪些仍在執行。
- **P1 實作前閱讀**：「需求與情境對應」「設計一致性」「範圍檢查」；規範入口為 [proposal.md](proposal.md)、[design.md](design.md) 與兩份 delta spec。
- **P2 需要時再讀**：表內原始測試紀錄與 `tmp/simplify_single_member_solver_dialogs/` 的幾何／程式位置證據；可以先跳過其他 change 及既有 DXF 辨識歷史。

## 目前狀態

2026-10-24：實作與驗證完成，任務 15/15。全量 `unittest discover -s tests -v` 執行 2,840 項，2,839 項通過、1 項因既有外部 DXF fixture 缺少而 skip，0 failure／0 error，耗時 3494.996 秒。新增 GUI 與 Y1A 案例均實際執行，沒有 skip。未同步 main specs 或封存。

| 面向 | 最終判定 |
| --- | --- |
| 完整性 | 15/15 任務完成；七條需求有實作，24 個情境均有程式及測試對應 |
| 正確性 | focused、整合、工程回歸及全量測試通過；一項既有 fixture 缺少不涉及本次顯示功能 |
| 一致性 | D1–D5 符合；無工程規則、配對順序、搜尋、分數或保存格式變更 |
| CRITICAL | 無 |
| WARNING | Windows 系統 DPI 的人工視覺驗收未完成，詳「限制」；任務 2.4 允許明確記錄環境限制 |

## 驗證結果

| 檢查 | 實際結果 | 證據 |
| --- | --- | --- |
| 紀錄／狀態與 close／operation gate | 39 項全通過，無 skip | [group1.log](../../../../tmp/simplify_single_member_solver_dialogs/group1.log) |
| 圍令版面／拆解、既有歷史 UI 與 presentation | 70 項全通過，無 skip | [group2.log](../../../../tmp/simplify_single_member_solver_dialogs/group2.log) |
| 支撐 input／候選／GUI／Y1A 首輪 | 50 項；新改名測試的四個角度 subtests 因 fixture 未同步高程而錯誤，其餘通過 | [group3.log](../../../../tmp/simplify_single_member_solver_dialogs/group3.log) |
| 修正 fixture 後 input／候選重跑 | 32 項全通過，保留原高程 gate；沒有修改產品碼來放寬驗證 | [group3_recheck.log](../../../../tmp/simplify_single_member_solver_dialogs/group3_recheck.log) |
| 跨視窗採用／取消／失效／close 整合 | 74 項全通過 | [integration.log](../../../../tmp/simplify_single_member_solver_dialogs/integration.log) |
| geometry／Phase2／input／Support／Waler／boundary 回歸 | 76 項全通過 | [regression.log](../../../../tmp/simplify_single_member_solver_dialogs/regression.log) |
| 全量 discover | 2,840 項：2,839 通過、1 skipped、0 failures／errors；3494.996 秒 | [full_suite.log](../../../../tmp/simplify_single_member_solver_dialogs/full_suite.log)、[摘要](../../../../tmp/simplify_single_member_solver_dialogs/full_summary.json) |
| Tk 100%／125% 等效 point scaling 與邊界 | 900×650 及 1000×780 均檢查；最小視窗展開條件時明細仍可見，高度分別 57／41 px，套用可操作 | [visual.json](../../../../tmp/simplify_single_member_solver_dialogs/visual.json)、[probe](../../../../tmp/simplify_single_member_solver_dialogs/visual_probe.py) |
| 規格格式與 whitespace | `openspec validate simplify-single-member-solver-dialogs --strict` 通過；限定檔案 `git diff --check` 無錯誤；文件連結及閱讀導航通過 | 最終 CLI／artifact checks |

測試程序使用既有 Python 3.12 與 `tmp/add_support_design_zones_and_forms/tk_runtime/` 內的 Tcl／Tk 8.6.13 腳本，相對 `TCL_LIBRARY`／`TK_LIBRARY` 僅設於子程序，沒有修改系統環境或安裝依賴。原未指定路徑時 GUI 被 skip；表列通過數字均使用正確路徑重跑實際 Tk，不把 skip 當 GUI 驗收。

## 需求與情境對應

兩份 delta 共七條 Requirements、24 個 Scenarios。以下分組覆蓋全部情境；精確條文見 [圍令](specs/single-waler-candidate-selection/spec.md) 與 [支撐](specs/single-support-reoptimization/spec.md)。

| Requirement | 實作證據 | 情境及測試證據 |
| --- | --- | --- |
| 圍令候選視窗沿用單支支撐的操作 | `WalerSolverDialog.__init__`、`_show_candidate`、`_apply` | 選第二案／無候選／精簡版面／最小尺寸：`test_result_history_ui` 既有選案與小尺寸案例；`test_single_waler_dialog.test_compact_layout_has_one_details_area_and_no_nested_summary_frames`；縮放 probe |
| 計算狀態與重要問題直接可見 | `_set_status`、`_run_solver`、`_finish_worker`、`_show_progress_if_current` | 前置長度／料長／請求失敗、未找到／不能證明無解、搜尋未穩定、stale 後晚到進度：`test_preflight_errors_are_visible_without_opening_log`、`test_no_candidates_limits_and_stale_status_remain_visible`；operation gate／close suite |
| 執行紀錄按需開啟且保留同輪內容 | `_append_message`、`_reset_log`、`_show_log`、`_close_log`、worker 的 UI queue | 延後開啟、重開、非底部捲動、計算中關閉、記憶載入、worker／traceback 主執行緒投影、父關閉：`test_single_waler_dialog` 前八個 log／status 案例；generation 測試確認舊輪輸出丟棄 |
| 先呈現工程摘要再展開評分拆解 | `format_waler_score_breakdown(include_breakdown=...)`、圍令 Checkbutton 與 `_show_candidate` | 預設收合／展開、展開後換案與保留問題：`test_breakdown_toggle_and_candidate_change_keep_selected_plan_consistent`；`WalerBreakdownFormattingTests` 驗證完整輸出相容與缺分數不造零 |
| 鄰支前後側由左至右顯示 | `support_neighbor_display_order`、`SingleSupportInput.neighbor_display_order` | Y1A S1／S2、斜向、水平及 ±ε 邊界、row reorder／改 ID／全組端點反轉：`test_single_support_input` 新增四個案例；`test_initial_single_support_y1a.test_reviewed_y1a_display_order_is_left_to_right_but_solver_order_is_preserved` |
| 顯示不得改鄰接與計算結果 | Builder 原 neighbors／baseline 保留，optimizer 不讀新欄位 | 未勾中間支撐、shared 單 lane、零 Jack、固定候選池完整證據：`test_display_keeps_checked_selection_for_shared_hidden_and_zero_jack_neighbors`、`test_display_mapping_does_not_change_candidates_counts_cache_or_ordered_pair_evidence`；工程／Phase2 regression |
| 摘要與明細使用同一映射 | `_display_sides` 同時用於 header 與 candidate checks | Y1A header／明細同側、兩候選與 resize、改勾／工程 stale：`test_y1a_header_and_each_candidate_use_left_to_right_sides_without_changing_evidence`、既有 GUI stale／adoption 語意變動測試 |

### Y1A 證據

輕量 fixture 及實際正式 DXF 匯入分別驗證。正式 DXF 測試在記憶體指定十五支同區、明確建立／勾選固定布局，沒有修改原檔或假裝讀取使用者即時畫面。S1／S2 中點為 `(341788,-714196)`／`(351288,-714196)`；原 row direction `(-1,0)`、內部 units 仍 `S15…S1`。顯示映射後 S1 前無後 S2，S2 前 S1 後 S3。測試前後來源 SHA-256 一致。

## 設計一致性

- D1：雙層摘要框與常駐 log 已移除；候選面板共用元件未改，單支支撐原版面保留。展開輸入條件使用有界捲動區，符合小尺寸下仍能操作的要求，已將技術選擇補入 design D1。
- D2：本輪 buffer 為唯一 log 來源，附屬檢視不另持有可修改 state；worker 經既有 bridge、附屬視窗無額外 grab／poller，重開保留資料。
- D3：共用 formatter 只增加預設為完整輸出的旗標，未改公式；Dialog 只顯示既有候選與問題。
- D4：Application 只新增 session 顯示 metadata；原 relation、neighbors tuple、baseline、pair first／second 及工程排序不變。
- D5：原 registry、busy lease、採用 callback、memory／cache 與 schema 不變；從未把紀錄或顯示方向保存至 Project。

## 範圍檢查

產品變更限於 `waler_solver_dialog.py`、`result_formatters.py`、`single_support_input.py`、`single_support_solver_dialog.py` 及 Workflow 的三段顯示說明。`candidate_panel.py` 不需要修改。測試新增單支圍令案例，擴充支撐 input／GUI／候選／Y1A，舊 close 測試只補齊必要的狀態變數替身，未降低 assertion。

工作區本來已有大量與其他功能相關的未提交修改；本次以 `tmp/simplify_single_member_solver_dialogs/before/` 的限定快照核對產品差異，未 reset、commit、覆蓋其他 change 或修改 Domain／Algorithms／Infrastructure。Workflow 已存在的分析頁籤更新保留；本次只增加單支視窗說明。

## 限制

- 螢幕擷取 `PIL.ImageGrab.grab()` 在此環境回傳 `screen grab failed`；另嘗試只擷取測試自建視窗的 `PrintWindow`，雖產出 PNG，實際目視內容為黑底且只有局部捲軸，屬無效擷取。`visual.json` 中已標明此限制，image 路徑不能當成可用的畫面驗收證據。
- 縮放驗證是實際 Tk 視窗採相當於 100%／125% 的 point scaling 與座標／可見性檢查，沒有切換 Windows 系統 DPI，不能宣稱已完成 OS 縮放的人工視覺驗收。建議於 Windows 桌面實際確認兩種 DPI 的字體及留白；任務 2.4 明確允許記錄此環境限制。
- probe 的多 interpreter 生命週期可見原共用 bridge 的已銷毀 `_poll_ui_queue` Tcl 訊息；本次附屬紀錄未新增 poller。focused／整合測試通過；未為消除此既有訊息擴大重構共用 bridge。
- 全量唯一 skip 為 `test_dxf_saveas_minimal_repro.DXFSaveasMinimalReproTests.test_compare_source_saveas_dimension_block_and_full_export`，原因是舊的外部來源 DXF fixture 不在工作區；不是 GUI 初始化失敗，也未藉 skip 避開本次行為測試。

## 最終結論

無缺漏實作或測試失敗。七條需求及 24 個情境已對照，Domain／Algorithms 未為顯示方向而修改。可審閱／進入後續封存流程；保留 Windows 系統 DPI 人工視覺確認這一項環境限制。本次只完成 apply，不自行同步規格或封存。
