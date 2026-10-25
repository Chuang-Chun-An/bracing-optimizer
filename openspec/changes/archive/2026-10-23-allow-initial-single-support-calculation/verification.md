# 首次單支計算實作驗證

## 閱讀導航

- **P0 現在必讀（3 項）**：「驗證摘要」「測試結果」「Y1A 驗收」。
- **P1 實作前閱讀**：維護本功能時對照「需求與情境對照」、[design.md](design.md) D1～D4 與 [delta spec](specs/single-support-reoptimization/spec.md)。
- **P2 需要時再讀**：「範圍與限制」及完整回歸命令；可先跳過與本次無關的 DXF 辨識／Waler 規格。

## 驗證摘要

驗證日期：2026-10-23。Change：`allow-initial-single-support-calculation`，schema：`spec-driven`。

| 面向 | 結果 |
|---|---|
| Completeness | 17/17 tasks 完成；5 條 delta requirement 均有實作及測試依據 |
| Correctness | 31 個 delta scenario 已對照下表；首次、既有來源、雙路、失敗交易、保存與輸出符合規格 |
| Coherence | D1～D4 皆沿原 Application／Presentation 責任與 staged 採用邊界實現；未新增保存模式或工程規則 |

本 change 無未解決 CRITICAL 或實作／規格偏離 WARNING。主規格的 requirement delta 依既有流程留待同步／封存；本次已按 task 6.1 更新其 Purpose 及 `docs/WORKFLOW.md`，未自行封存。

## 測試結果

- 分組 focused tests：輸入／搜尋 27 項；採用 16 項；首次／輸入／operation gate 36 項，各輪通過。
- GUI 專項 15 項通過。沙箱內 Tcl 初始化失敗，依授權在沙箱外跑原測試命令後可正常建立 Tk 視窗，沒有跳過 GUI 或修改系統 Tcl 安裝。
- 下列最終 scoped regression：**200 項、172.748 秒，OK，沒有 failure／error／skip**。包含首次與既有單支、GUI、結果生命週期、保存、架構邊界、Excel／DXF 匯出與 operation gate。
- 另外將 Y1A 保存案例加強為包含原 DXF workflow 狀態、驗證過的來源與 `source/source.dxf` 管理副本後，單獨再跑該案例：**1 項、36.129 秒，OK**。
- `openspec validate allow-initial-single-support-calculation --strict` 通過。此結果只驗證 artifact 結構，功能證據來自上述測試。

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_single_support_input tests.test_optimize_single_support tests.test_single_support_adoption tests.test_initial_single_support tests.test_initial_single_support_y1a tests.test_validation_operation_entries tests.test_single_support_dialog tests.test_project_results tests.test_engineering_result_lifecycle tests.test_project_persistence tests.test_application_domain_boundaries tests.test_excel_result_export tests.test_dxf_result_export tests.test_solver_dialog_operation_gate -q
.\.venv\Scripts\python.exe -m unittest tests.test_initial_single_support_y1a.InitialSingleSupportY1ATests -q
openspec validate allow-initial-single-support-calculation --strict
```

輸出中的 `RuntimeError: injected` 是既有 projection 故障注入案例預期的日誌；整組結果仍為 OK。Y1A 既有 ezdxf FIELD 複製警告未變更，不代表本次 Solver 或交易失敗；本次 DXF 匯出測試另有 audit 無 errors 的 assertion。

## 需求與情境對照

實作位置：`single_support_input.py:88` 建立來源／缺席快照及可用 ID；`project_results.py:121` 辨識且驗證相關成果；`single_support_adoption.py:27` 重驗並準備首次或既有成果；`result_lifecycle.py:21` 提供共用狀態投影。Main 及單支 Dialog 僅負責入口、提交與顯示。

下表測試均在 `tests/`。簡寫：Input=`test_single_support_input.py`；Adoption=`test_single_support_adoption.py`；Initial=`test_initial_single_support.py`；GUI=`test_single_support_dialog.py`；Entry=`test_validation_operation_entries.py`；Y1A=`test_initial_single_support_y1a.py`。

| # | delta Scenario | 測試／實作依據 |
|---|---|---|
| 1 | 工程配置支撐有並列的兩個入口 | GUI `test_toolbar_only_in_engineering_struts` |
| 2 | 入口隨工程配置支撐介面切換 | GUI 同上，逐頁檢查按鈕顯示 |
| 3 | 同一分區有多個成果容器 | Input `test_multiple_containers_require_explicit_selection`；GUI `test_container_picker_starts_empty_and_cancel_creates_no_worker` |
| 4 | 修改後目標缺少成果 | Input `test_target_can_be_missing_or_unchecked_and_other_zone_is_excluded`；Adoption `test_missing_target_is_added_checked_and_partial_stays_unavailable` |
| 5 | 目標未勾選 | Input 同上；Adoption `test_atomic_adoption_preserves_unrelated_and_visibility_and_saves_only_full_evidence` |
| 6 | 選到雙路其中一支 | Input `test_shared_target_is_whole_but_neighbor_only_projects_checked_lane`；Initial 普通／雙路採用案例 |
| 7 | 沒有可接續的分區成果 | Input `test_initial_request_is_read_only_for_ordinary_and_shared_units`；Entry `test_single_support_without_results_opens_initial_session_and_preserves_state` |
| 8 | DXF 匯入後首次單支計算 | Y1A 完整案例；`test_optimize_single_support.py` 首次原候選／不呼叫 Phase 2 案例 |
| 9 | 其他分區已有成果 | Input `test_other_zone_results_do_not_prevent_initial_calculation`；Initial 無關變動保留案例 |
| 10 | 單支計算準備尚未就緒 | Entry 未分區、基本錯誤、目標自動條件及操作準備案例；builder／原 preflight 保留 |
| 11 | 鄰支改勾另一方案 | Adoption `test_semantic_changes_reject_and_original_is_unchanged`；baseline 比較正式勾選及布局 |
| 12 | 中間支撐重新勾選 | Input hidden 中間單位略過案例；Adoption 勾選變動拒絕案例；baseline 含全部分區已勾來源 |
| 13 | 無關分區更新 | Initial `test_first_snapshot_preserves_unrelated_changes_and_original_available_destination`；Adoption 保留無關 state 案例 |
| 14 | 無關分區的工程修改觸發全量失效 | 原 registry／Main 採用資格未變；GUI stale 與 CAD guard 案例；`test_solver_dialog_operation_gate.py` stale completion 回歸 |
| 15 | 首次候選尚未採用時同區出現成果 | Initial `test_first_snapshot_rejects_new_sources_identity_collisions_and_input_changes`，含隱藏及不同 key 來源 |
| 16 | 預計新增的成果識別被占用 | Initial 同上；builder 保留已選 ID、占用時拒絕 |
| 17 | 單支替換 | Adoption atomic adoption／原方案替換案例 |
| 18 | 補回缺少的雙路 | Adoption `test_both_missing_shared_members_are_added_in_one_staged_outcome` |
| 19 | 選回原方案 | Adoption canonical no-op 與 Main no-op 案例 |
| 20 | 採用前或畫面更新失敗 | Initial staging failure／Main projection failure 案例；GUI `test_projection_failure_keeps_complete_commit_and_sets_guard` |
| 21 | 首次套用只建立所選單位 | Initial `test_first_ordinary_and_shared_partial_adoption_preserve_formal_state` |
| 22 | 首次套用雙路 | Initial 同上；雙路兩支均可見、automatic、按實體計材料 |
| 23 | 首次計算取消或未產生候選 | GUI `test_initial_run_preview_cancel_and_apply_only_commits_on_apply`、`test_initial_zero_error_cancel_and_stale_completion_leave_no_formal_result` |
| 24 | 從首次成果接續第二支 | Initial `test_incremental_adoption_reuses_container_and_preserves_existing_plans`；Y1A S1→保存重開→S2 |
| 25 | 跳過未勾支撐的局部通過 | Adoption `test_hidden_intermediate_full_violation_does_not_reject_local_pass` |
| 26 | 仍缺少其他支撐 | Initial 普通／雙路 partial 與 placeholder 顯示案例 |
| 27 | 分區只有一個完整單位 | Initial `test_first_complete_ordinary_or_shared_unit_has_engineering_but_no_global_search` |
| 28 | 逐支補齊仍不代表分區最佳化 | Initial incremental adoption，確認舊布局保留、完整工程可用但最佳化不適用 |
| 29 | 首次部分成果保存並重開 | Initial persistence round trip；Y1A 含管理 DXF 副本的保存重開 |
| 30 | 首次成果匯出 | Initial `test_first_partial_exports_only_adopted_visible_layouts_without_solving`；既有 export suites |
| 31 | 首次完整單位保存並重開 | Initial `test_partial_and_complete_first_results_round_trip_without_solving_and_remain_reusable` 普通／雙路子案例 |

## 設計對齊

- **D1**：`source_result_id=None` 只存在 immutable session；`result_id` 是預計 Apply 目標，未預建正式空成果。明確指定已移除來源不轉成首次。
- **D2**：Apply 在目前 results 副本建立 item，再共用布局驗證、來源、摘要、時間與保存路徑；partial 的 evaluated IDs 為空，complete 才跑完整工程摘要，不跑 Phase 2。
- **D3**：Apply 固定重用原預計 ID，比較包含來源模式的 baseline；同區新來源或 ID 占用拒絕，無關較新成果保留。既有 registry／模態／CAD guard 未放寬。
- **D4**：新模式與成果範圍由既有事實衍生，沒有 persisted 首次旗標或局部 report。Waler 的原失效文字保持原語意，Support 用中性最佳化不適用文字。

## Y1A 驗收

使用 repository 的 `Y1A擋土支撐簡化版.dxf` 與既有 Y1A layer mapping。測試把正式工程高程設定為 -3500 mm，確認可確認的 Review 構件並接受既有非阻擋提醒；completion 的 can_import 為 True、blocking errors 為 0、沒有缺失高程。

正式匯入得到 15 支 W3→W2 的同向支撐。依隔離測試的明確設計決定，手動將這 15 支設為 Z1；全案基本與準備驗證均通過。這個設定沒有加入自動分區程式。

從 Main 單支入口取得 S1 首次 request，真實單支 Solver 生成候選，Run 階段無正式成果或時間。Apply 後只有 S1，仍列缺少其他 14 支；以原 DXF 來源的 verified capability 保存 project.json 及管理副本 `source/source.dxf`，重開仍是 COMPLETED DXF workflow。再計算並套用 S2，沿同一 Z1 容器加入，S1 完全保留。整段以 mock 禁止 `build_global_solution`，並在保存／重開時禁止求解與局部 pair evaluator；原 DXF 的 SHA-256 前後一致。

## 範圍與限制

程式變更限於單支輸入／採用、成果來源查詢、必要的 lifecycle／Main／Dialog 投影與對應測試文件。已對照本次 apply 前保存的相關檔案快照，沒有改 Solver scoring、seed、候選數、beam、工程限制、schema、DXF 辨識或分區搜尋，也未加入布局鎖定。

本次沒有跑整個 repository 的所有 tests，也未重新打包執行檔。之前觀察到的 `test_dxf_initial_zoning` 舊測試替身問題未在本 change 修復；它不在本次 200 項 scoped regression 中，不把它當通過或已解決。正式來源及使用者專案未被修改，驗收只在隔離狀態與暫存目錄寫入資料。

## 封存補記

2026-10-23 依使用者要求完成封存。4 條 MODIFIED 與 1 條 ADDED requirement 已同步至 [主規格](../../../specs/single-support-reoptimization/spec.md)，6 條未涉及的既有 requirement 保持，逐條比較確認已無待套用差異。`openspec validate --specs` 為 55 passed／0 failed，change 嚴格驗證通過，17/17 tasks 完成。封存後已修正相對連結，專案 development-history updater 回傳 `updated`。此次封存未修改程式或重跑功能測試；上方保留的是 apply 階段的測試證據。
