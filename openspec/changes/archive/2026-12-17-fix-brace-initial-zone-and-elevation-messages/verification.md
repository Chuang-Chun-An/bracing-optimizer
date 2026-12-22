# 驗證紀錄：fix-brace-initial-zone-and-elevation-messages

## 閱讀導航

- **現在必讀**：「結果摘要」「範例圖比較」「已知限制」。
- **需要時再讀**：「Scenario 對應測試」「審查」「測試指令與結果」。

## 結果摘要

- 實作 commit：f5c99552（主體）、31972e09（review_1 修正）；2deff6cd（full 驗證發現的偶發清單計數，非本案程式）。
- 連接失敗（`selection_source == "unresolved"`）的可靠斜撐，依初始高程加入初始分區；人工來源斜撐、其他角色的 unresolved 構件不由初始化指派；既有歸屬不變。`INITIAL_DESIGN_POLICY` 升為 4，舊的辨識快取會重建（已保存設定不受影響）。
- 斜撐端點只因高程不同（或缺值）而不能相接時，該斜撐自己的未連接訊息句尾加註，例如「（起點碰到 W17、終點碰到 W14，但高程不同：斜撐 0.000 m、圍令 0.100 m）」。代碼、嚴重度、來源、member id 與連接結果都不變。
- 加註由同一函式在 `connect_components_to_walers` 結尾與 `revalidate_elevation_relations` 保留辨識理由後產生，所以辨識後與重新連接後的加註相同；重複重新檢查不會重複加註，且固定在缺高程說明之前。

## 範例圖比較

快照在 `tmp/fix-brace-initial-zone-and-elevation-messages/snap_before|snap_after/*.json`（before＝6442f167 乾淨匯出），腳本為同資料夾 `snap.py`、`run_snaps.sh`。快照含訊息、構件連接、分區歸屬，以及每支斜撐辨識後與重新連接後的比較。

| 範例圖 | 結果 |
|---|---|
| y29 第一層 | 32 支斜撐加入 0 mm 分區（之前 0）；`ELEVATION_MISSING_ROOT_CAUSE` 1 → 0；阻擋錯誤 36 → 35；斜撐未連接訊息 32 則代碼不變，其中 23 則加註高程原因；構件連接、角撐、支撐不變；辨識與重新連接的斜撐差異 26 → 1（B21，見已知限制） |
| Y05 第一層、Y05 第三層、Y1A、第四層 | 快照完全相同（沒有圍令或其他構件被新指派分區） |

y29 仍無法匯入；剩下的阻擋錯誤包含 32 支斜撐不能相接（兩層圍令高程不同），屬使用者需在設計分區調整高程的情況。

## 已知限制

- y29 B21（handle 16A016）：辨識判「一端接上」（沿軸線在終點往回 257 mm 穿過 W6 外側面），重新連接判「兩端皆未接上」（終點距 W6 中心線 320 mm，超過 250 mm，延伸只往外）。兩者都沒有把 B21 接起來，只有代碼不同；兩邊加註相同。使用者 2026-12-17 決定另開新案統一斜撐重新連接規則（認為兩邊規則應一致；工程流程：斜撐 0 m 時終點接 W6，改到與 W13 同高程後接 W13）。y29 回歸測試以 `Y29_KNOWN_RULE_DIFFERENCE` 記載，新案完成後應改寫該斷言。

## Scenario 對應測試

| Scenario | 測試 |
|---|---|
| 未解斜撐加入 0 mm 初始區 | `test_dxf_initial_design_settings.InitialTwoGroupPlanningTests.test_connection_failed_brace_joins_zero_zone_but_manual_brace_does_not`；`test_brace_elevation_blocked_notes.Y29BraceElevationTests.test_unresolved_braces_join_the_zero_zone` |
| 人工斜撐不由初始化指派 | 同上（cad_manual、manual_candidate_points；並補 unresolved 圍令／支撐不指派） |
| 既有設定不被覆蓋 | 同上（既有歸屬 DZ-USER 不變；非本次新來源不指派） |
| 兩端只因高程不能相接 | `ElevationNoteTests.test_both_ends_blocked_only_by_elevation`、`test_different_waler_levels_are_listed_per_waler`、`test_missing_elevation_reads_as_unset` |
| 一端同高程相接，另一端高程不同 | `ElevationNoteTests.test_one_end_same_elevation_other_end_blocked` |
| 不分高程仍無法唯一 | `ElevationNoteTests.test_no_note_without_unique_geometry`、`test_same_elevation_competition_is_not_an_elevation_reason`、`test_colliding_brace_handles_get_no_note` |
| 改到正確高程後相接 | `RevalidationNoteTests.test_moving_brace_to_the_waler_elevation_connects_without_note` |
| 辨識與重新連接一致 | `RevalidationNoteTests.test_revalidation_without_reconnect_keeps_the_same_note`、`test_brace_without_elevation_keeps_one_note_before_missing_suffix`；`Y29BraceElevationTests.test_recognition_and_reconnection_give_the_same_elevation_notes` |

（`ElevationNoteTests`、`RevalidationNoteTests`、`Y29BraceElevationTests` 在 `tests/test_brace_elevation_blocked_notes.py`。）

## 審查

- 第 1 輪（`tmp/fix-brace-initial-zone-and-elevation-messages/review_1.md`）：3 個 WARNING、1 個 SUGGESTION 成立並修正（重複加註、handle 碰撞誤配、unresolved 資格只限斜撐、保留訊息 metadata 完整比對）。新增的 3 個測試在 f5c99552 程式上失敗、在 31972e09 通過。Codex 所稱 full「中斷」不成立（當時執行中）。
- 第 3 輪（`review_3.md`）：偶發清單計數 12 → 13 的 assertion 修改，確認不屬放寬。
- 第 2 輪（`review_2.md`）：0 個發現。Codex 以舊程式注入確認 3 個新測試會失敗；確認 regex 只會移除本功能的加註，其他 `connect_components_to_walers` 呼叫者不會遺失缺高程說明。

## 既有測試修改

本案功能只新增測試（`tests/test_brace_elevation_blocked_notes.py`、`tests/test_dxf_initial_design_settings.py` 內新增案例），未修改既有 assertion。另 `tests/test_verify_tool.py` 偶發清單計數 12 → 13（2deff6cd），屬同步使用者已決定的清單，經 Codex `review_3.md` 確認不屬放寬。

## 測試指令與結果

- focused（初始化）：`test_dxf_initial_design_settings test_waler_candidate_initial_design` → 51 passed，結束碼 0。
- focused（連接訊息相關 16 模組，含 y29 慢測）：review_1 修正後 456 passed、2 skipped，結束碼 0（`focused3.log`）。
- boundary：27/27，結束碼 0。
- full --clean 第 1 次（31972e09，`full2.log`）：4685 passed、54 skipped；新失敗 1：`test_verify_tool.KnownListTests.test_real_list_is_readable`（13 != 12）。原因是 46015739 依使用者 2026-12-17 決定新增 1 筆偶發，未同步計數；以 2deff6cd 改為 13（Codex `review_3.md` 確認清單 13 筆、有決定紀錄、非放寬）。另 4 個已登記偶發 GUI 測試重跑通過。
- full --clean 第 2 次（2deff6cd，`full3.log`）：4689 passed、54 skipped、已知失敗 1；新失敗 1：`test_dxf_recognition_progress_gui...test_worker_queue_stage_elapsed_and_action_guards`（已登記偶發，工具單獨重跑仍失敗，結束碼 1）。判定與本案無關：失敗在測試第 100 行等待經過時間顯示「00:02」，此時被測辨識仍被測試的 `release` 擋住，本案修改的初始化與連接程式尚未執行；測試把開始時間減 2 秒後等字串恰為 00:02，機器忙碌時可能直接跳到 00:03 而逾時（當時另一專案的測試同時在執行）。單獨重複 6 次：2 次失敗、4 次通過；以驗證工具單獨執行該模組：5/5，結束碼 0。改動前（6442f167）單獨 6 次皆通過，僅供參考。
- `openspec validate fix-brace-initial-zone-and-elevation-messages`：valid。

## OpenSpec 實作驗證

- 完整性：tasks 全部勾選；兩個 ADDED Requirement 都有實作（`initial_design_settings.py` 依角色的 `_INITIALIZABLE_SELECTION_SOURCES`；`brace_waler_connection.elevation_blocked_brace_endpoints`、`candidate_points.annotate_brace_elevation_blocks`、`elevation_relations` 保留理由後重建加註）。
- 正確性：每個 Scenario 對應上表測試；y29 與其他四張範例圖比較符合預期。
- 一致性：design D2 已補「實作調整」說明加註位置（不改 `recognition.py`）；D3 記載 B21 實測結果與使用者決定。無 CRITICAL。Codex 第 2 輪同樣以 openspec-verify-change 流程審查，`openspec validate --strict` valid。
- 例外說明：task 4.2 要求 full 結束碼 0；第 2 次 full 唯一新失敗為已登記偶發 GUI 測試（見上），以驗證工具單獨執行該模組結束碼 0。

## 暫存資料

- 保留於 `tmp/fix-brace-initial-zone-and-elevation-messages/`：review_1–3（含原始輸出）、focused3／full2／full3 紀錄、`snap.py`、`run_snaps.sh`、`snap_before|snap_after/`、B21 探測（`probe_b21*.py`，新案調查引用）。
- 其餘中間輸出（focused1／2、full1、probe_msgs、y29 快取 pkl、驗證工具 logs／results 等 667 檔）壓縮至 `C:\archive\2026-12-17-fix-brace-initial-zone-and-elevation-messages_tmp.zip`（已驗證可讀後刪除原檔）；`clean_*` 程式碼匯出可由 git 重建，已刪除。
