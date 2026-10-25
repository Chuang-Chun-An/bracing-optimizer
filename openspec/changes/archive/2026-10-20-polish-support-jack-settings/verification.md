# 千斤頂設定介面實作驗證

## 閱讀導航

- **P0 現在必讀（3 項）**：「驗證摘要」、「使用者人工驗收紀錄」、「Scenario 對照」。本報告區別工具測試與使用者回報，不以格式驗證代表功能驗收。
- **P1 實作前閱讀**：[tasks.md](tasks.md) 第 4 組、[design.md](design.md) D1～D4，以及 [delta spec](specs/support-jack-configuration/spec.md) R1～R4 對應 Requirement。
- **P2 需要時再讀**：回歸日誌及本次修改前備份位於 `tmp/polish_support_jack_settings/`；Solver／DXF／輸出實作可先跳過，本次未調整其規則。

## 驗證摘要

日期：2026-10-20（Asia/Taipei）。本次依 `openspec-apply-change` 實作，依 `openspec-verify-change` 核對 Completeness／Correctness／Coherence。

| 面向 | 結果 |
|---|---|
| Completeness | 14/14 tasks 完成；4.1 獨立修正後回歸通過，4.2 依使用者人工驗收確認完成 |
| Correctness | R1～R3 的可觀察行為已由真實 Tk 測試驗證；R4 鍵盤及幾何補助測試通過，實機介面依使用者回報驗收正常，未附截圖 |
| Coherence | D1～D4 對應的正式 row 投影、彈窗草稿、完整提交及局部樣式均保留既有分層與資料契約 |

## 測試與執行環境

- Python 3.12.6、Tcl/Tk 8.6.13，測試桌面回報 1536×864。初始 `tk scaling` 約 1.33465，不能單憑此值宣稱已驗證 Windows 顯示設定。
- 沙箱內 Tcl 初始化失敗；同一既有 `.venv` 在獲准的沙箱外可正常初始化 Tk。正式 GUI 測試均在此環境執行，沒有以 skip 代替 GUI 驗證。
- `tests.test_support_jack_settings_gui` 與 `tests.test_support_plural_workflows`：38 項全部通過，包括 19 項新增 GUI 測試。日誌：[focused-final.log](../../../../tmp/polish_support_jack_settings/focused-final.log)。
- 首輪回歸：150 項，149 通過、1 failure、0 errors、0 skips；舊日誌仍保留：[regression-final.log](../../../../tmp/polish_support_jack_settings/regression-final.log)。範圍為 tasks 4.1 全部模組，另加 `test_main_project_editing`、`test_main_window_layout_smoke`、`test_engineering_edit_transactions`。
- 首輪唯一失敗：`tests.test_engineering_edit_gui.EngineeringEditGuiTests.test_standalone_validation_cancel_keeps_real_detail_and_results` 原第 94 行，期待成果狀態含「不再適用」，實際為「3 支支撐；尚未依高程規則驗證」。以此次修改前 `main.py` 備份在記憶體載入、維持其原始 `__file__`，單獨執行亦失敗，未覆寫目前程式。證據：[baseline-failure.log](../../../../tmp/polish_support_jack_settings/baseline-failure.log)。後續依使用者另案授權，修正違反既有取消契約的測試預期並補強斷言，未修改 production code 或高程顯示語意。
- **最終復驗：164 項全部通過，0 failures／errors／skips**。重跑上述原 150 項，再加入 `test_elevation_rule_evidence` 與 `test_engineering_result_lifecycle`。日誌：[獨立修正後 regression.log](../../../../tmp/fix_engineering_validation_cancel_status/regression.log)。
- OpenSpec：`openspec validate polish-support-jack-settings --strict --no-interactive` 通過，exit code 0；`git diff --check -- main.py docs/WORKFLOW.md` 通過。格式驗證與功能測試、人工驗收分別記錄。

## 既有回歸失敗的獨立修正

2026-10-20 使用者另案授權釐清並修正既有測試失敗。根因是取消工程修改的測試，錯誤期待完整保留的成果被標記為「不再適用」。`engineering-input-change-impact` 的取消契約要求狀態不變；`member-elevation-connections` 的歷史成果契約要求無證據的舊成果保留「尚未依高程規則驗證」，兩者互不取代。

獨立修正僅調整 `tests/test_engineering_edit_gui.py`：取消案例明確比較前後成果樹文字、assessment、兩類 cache 參照與內容；接受修改案例補強缺失 IDs、工程／最佳化失效及高程未驗證提示須同時可見。保留原有正式 row、草稿、完整成果 payload、dirty、確認次數及驗證未執行的斷言；未改 production code、工程規則或資料格式。

獨立證據位於 `tmp/fix_engineering_validation_cancel_status/`：`before.log` 保存修正前失敗，`focused.log` 記錄 6 項 GUI 測試修正後全數通過，`regression.log` 記錄 164 項復驗全部通過。`production-baseline.json` 的雜湊比對確認本次獨立修正未變動 `main.py`、`result_lifecycle.py` 或 `elevation_rule_evidence.py`；[verification.json](../../../../tmp/fix_engineering_validation_cancel_status/verification.json) 保存此獨立修正的 Analyze／Spec／Plan／Verify 證據。

## Scenario 對照

測試名稱以下省略共同前綴 `tests.test_support_jack_settings_gui.SupportJackSettingsGuiTests.test_`。

| Requirement／Scenario | 實作與行為證據 |
|---|---|
| R1 單支與雙支摘要 | `main.py::_update_strut_jack_summary`；`summary_preserves_all_targets_and_multiplicity` |
| R1 切換或清除選取 | `_load_strut_detail`／`_set_strut_detail_enabled`；`selection_loads_own_summary_and_clears_stale_values` |
| R1 從表格開啟 | 保留 `_begin_cell_edit` 入口；`summary_and_both_table_fields_open_same_settings` |
| R2 開啟單支與雙支設定 | `_open_strut_jack_settings` 的正式值載入與整列可見性；`dialog_loads_only_required_rows_without_empty_error_space` |
| R2 增加第二支仍需填寫 | 首次第二草稿留空；`second_target_is_required_without_guessing` |
| R2 同一彈窗往返切換數量 | `quantity_switch_keeps_draft_and_never_commits_on_focusout`、`single_apply_drops_hidden_value_and_reopen_has_empty_second_draft` |
| R3 重複與反序目標 | 既有 Application 正規化；`duplicate_and_reversed_targets_update_summary_and_table`、`canonical_noop_closes_without_confirmation_or_state_changes` |
| R3 非法輸入可修正 | 表單內文案轉換，規則仍由既有 Application／Domain 驗證；`invalid_first_or_second_target_preserves_all_committed_state` |
| R3 取消成果影響確認 | 沿 `_commit_engineering_row`；`cancel_confirmation_preserves_draft_then_noop_closes` |
| R3 草稿過期或支撐消失 | 套用前檢查原 index／baseline；`changed_replaced_or_missing_row_rejects_stale_draft` |
| R3 取消或關閉設定 | 共用放棄草稿路徑；`cancel_escape_and_window_close_discard_only_draft` |
| R4 鍵盤完成設定 | `entry_enter_applies_once_and_keyboard_cancel_never_applies`、`keyboard_can_choose_quantity_and_tab_only_visits_visible_controls`，涵蓋 Tab、方向鍵、空白鍵、Enter 與 Esc |
| R4 縮放與長訊息 | `long_identity_and_errors_fit_at_supplemental_tk_font_scales` 驗證 Tk 96／144 DPI 等效字型尺度下長編號、長錯誤、欄寬及 footer 邊界；此項僅為補助。實際介面依 2026-10-20 使用者人工回報驗收正常，未附截圖 |

另以 `accept_count_change_confirms_once_and_keeps_unrelated_results` 驗證數量變更接受後只清受影響支撐布局，保留其他成果；`target_only_change_keeps_layouts_and_invalidates_search_conclusion` 驗證普通支撐僅改搜尋目標時保留布局及工程判定。兩者皆沿既有成果影響確認；本次沒有新建失效規則。

## 使用者人工驗收紀錄

2026-10-20，使用者對前述 Windows 100%／150% 手動檢視要求明確回覆：「1.已經沒問題了」。本輪依此人工確認完成 tasks 4.2，證據來源為使用者回覆，並非原生工具截圖。

- 已嘗試使用 `computer-use` skill 的 `@oai/sky` 原生介面，`list_windows` 及重新選取用的 `list_apps` 均回報：`Computer Use native pipe is unavailable: failed to connect native pipe: 系統找不到指定的檔案。 (os error 2)`。
- Agent 因原生連線失敗，未自行操作 Windows 顯示縮放，也未拍攝實際視窗；使用者未附截圖。**截圖路徑：無（使用者人工確認）。**
- 人工確認涵蓋使用者對前述驗收要求的整體回報；Windows 設定、實機環境細節及各畫面未由 Agent 獨立讀取或逐張確認。
- 不把 Tk 字型尺度測試當成實機驗收，不虛構圖片或本機視覺檢查；使用者人工確認與自動化證據分開記錄。

## 修改範圍與設計一致性

- Production：僅 `main.py` 的支撐摘要／入口、彈窗、套用後表格刷新及 Jack no-op UI 狀態；沒有修改 `_commit_engineering_row`、Application、Domain 或 Algorithms。
- Tests：本 change 新增 `tests/test_support_jack_settings_gui.py`。後續使用者另案授權的 `tests/test_engineering_edit_gui.py` 預期修正及補強，獨立記錄於上述修正案證據目錄，未改變千斤頂 production scope。
- 文件：`docs/WORKFLOW.md` §6 補充摘要入口及明確套用；本 change 的 tasks 勾選及本報告。未同步主規格、未 archive、未執行 Git state-changing operation。
- 本次前工作樹已有其他修改，未回復或覆寫；`tmp/polish_support_jack_settings/before/` 保存此次修改前的 `main.py`、`WORKFLOW.md`、`tasks.md`，`main.diff` 保存相對該版本的局部差異。
- D1：摘要直接讀正式 row，保留全部目標及重複次數，與 Zoning 分開。
- D2：第二欄僅切換可見性，同次保留草稿，重開不保留已捨棄第二值，不新增幾何範圍 gate。
- D3：既有完整驗證、影響確認及原子採用保持；補正前次取消狀態不能阻止本次 no-op 關閉，成功後重新讀正式 row。
- D4：局部 named ttk style、自然欄位尺寸與按需錯誤，未切換全域主題。實機視覺結果依使用者確認，證據方式限制如上，無其他已知 spec／design 分歧。

## 最終評估

實作與規格的程式核對已完成，14/14 tasks 完成。4.1 經獨立修正後 164 項復驗全部通過；4.2 依使用者人工確認完成，未附截圖的證據限制已如實記錄。沒有剩餘 CRITICAL 項目，未自動同步主規格或 archive。

## 封存紀錄（2026-10-20）

- 依使用者封存要求，已同步 `support-jack-configuration` 的 4 項新增 Requirement／13 個 Scenario，原有 8 項 Requirement 及其 Scenario 完整保留；主規格嚴格驗證 53/53 通過，change 嚴格驗證通過。
- 已移至 `openspec/changes/archive/2026-10-20-polish-support-jack-settings/`，保留 `.openspec.yaml` 並修正搬移後對主規格及回歸日誌的相對連結。
- 專案 `tools.development_history` updater 回報 `updated`，已更新 `docs/DEVELOPMENT_HISTORY.md`。
- 前述「未同步／未 archive」為實作階段紀錄，本段記錄後續封存結果。此次封存未重跑 production tests，採用已記錄的 164 項相關回歸通過及使用者人工驗收證據。
