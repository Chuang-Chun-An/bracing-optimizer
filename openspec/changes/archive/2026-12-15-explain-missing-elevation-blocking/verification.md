# Verification：缺高程時在問題清單說明根本原因

## 閱讀導航

- **P0 現在必讀**：「結論」「已知限制」。
- **P1 需要時讀**：「Requirement 對照」「Y05 第三層缺高程情境」「全套驗收」。
- **P2 可先跳過**：原始資料已壓縮到 `C:\archive\2026-12-15-explain-missing-elevation-blocking_tmp.zip`（見「原始資料」）。

## 結論

- 缺高程時，問題清單第一則變成 `ELEVATION_MISSING_ROOT_CAUSE`，列出缺高程的構件與設定位置。
- 根因提示不改變能不能匯入（使用者 2026-12-15 決定）：原本已不能匯入時為 critical，否則為 warning。
- 能確定與缺高程有關的連帶錯誤，原文後加註「（與缺中心高程有關：請先設定高程後重新辨識。）」。代碼、嚴重度、數量、handles 都不變，沒有隱藏任何錯誤。
- 高程齊全時：Y05 兩層與 Y1A 的完整輸出與改前逐位元相同。y29 本來就有 32 支斜撐缺高程，只多出預期的根因提示與加註（見快照段落）。
- 辨識、連接、判側、高程規則都沒有改。
- 新測試 16 項通過；focused 13 個模組新失敗 0；全套驗收結果見「全套驗收」。
- Codex 審查 1 輪（`tmp/explain-missing-elevation-blocking/review_1.md`）：4 項既有測試修改判定成立、未放寬；指出 1 個排序漏洞，已修正。

## 實作中的調整（已同步到 proposal／design／spec）

1. **根因提示不綁定構件**：一開始帶了構件 handles，結果被當成每個構件自己的審查問題，使構件在設計分區畫面變成「不可指派」，等於改了規則。改為 handles 與 member_ids 留空；有測試 `test_root_cause_is_not_bound_to_members` 防止回退。
2. **消失的圖塊支撐不採計初始化暫存值**：新圖的初始值只交給設計分區清單中的構件；消失的圖塊支撐不在清單中，初始化後就沒有高程。因此「只缺圍令」時，消失的支撐也列為缺高程，根因提示與缺高程清單才一致。
3. **沒有清冊項目的圖塊支撐**：Y05 第三層的圖塊支撐需要圍令才能決定整體範圍，來源清冊裡沒有它們。改由加註過的範圍錯誤帶出 handles，顯示為「支撐來源 <handle>」；缺高程清單在 Review 的 `missing_elevations()` 補上，不改 `MemberElevations` 主體。
4. **審查流程的第二個呼叫點**：Y05 只缺圍令時，雙圍令子構件的 4 則判側錯誤原本沒有加註。原因是這些訊息在重新驗證之後才由圍令生命週期重新產生。改為在 `_rebuild_derived_state` 結尾再呼叫一次（冪等）；改後 10 則都加註。
5. **根因提示不改變能否匯入**：第一次全套驗收發現，一律 critical 會讓原本可匯入的情況變成不能匯入，並遮住既有的托梁來源保護（`test_dxf_session_only_import`）。使用者決定「不擋，維持現在的提醒」：以「不計根因提示時的 `can_import`」決定 critical／warning。

## Requirement 對照

| 條款 | 證據 |
|---|---|
| 根因提示排第一、恰好一則 | `test_root_cause_is_first_critical_and_top_of_problem_list`、`test_root_cause_is_critical_when_a_non_message_blocker_prevents_import`；Y05 三種情況 first message／first problem record 都是根因提示 |
| 不改變能否匯入 | `test_root_cause_never_changes_whether_import_is_allowed`；`test_dxf_session_only_import` 全部通過 |
| 列出構件、原因、截斷 | `test_root_cause_lists_only_members_whose_own_elevation_is_missing`、`test_root_cause_truncates_after_ten_members`；Y05 全缺時「等 93 個」 |
| 缺高程清單包含消失的圖塊支撐 | `test_missing_list_includes_vanished_block_strut_with_missing_own_value`、`test_block_strut_without_catalogue_entry_is_still_listed`；Y05 只缺支撐 0 → 21 筆 |
| 高程齊全時不變 | `test_complete_elevations_add_no_root_cause_or_annotation`；4 份範例圖快照相同（下表） |
| 補齊後消失 | `MissingElevationFillTests.test_messages_disappear_once_values_are_present`（經設計分區設定的真實路徑） |
| 冪等 | `test_explaining_twice_is_idempotent` |
| 加註不改代碼／嚴重度／數量 | `test_only_one_message_added_and_codes_severities_unchanged`、`test_span_and_contact_errors_are_annotated_without_changing_identity`；Y05 三種情況錯誤代碼計數與改前完全相同 |
| 無法確定的不加註 | `test_unprovable_messages_keep_original_text`；Y05 的 `COLUMN_NOT_ASSOCIATED`、角撐錯誤都未加註 |
| A3 構件自身缺高程 | `test_own_member_errors_are_annotated_and_root_cause_lists_them`（LINE 支撐的 `STRUT_NOT_CONNECTED`） |
| 不改辨識結果 | `test_recognition_results_are_unchanged_by_diagnostics`；快照相同 |
| 不新增保存欄位 | 只改訊息文字；沒有新增模型或序列化欄位 |

### 範例圖快照（高程齊全）

改前：HEAD `d621d512`。改後：最終程式（含第二個呼叫點）再跑一次。

| 範例圖 | 輸出 sha256（前 16 碼） | 結果 |
|---|---|---|
| Y05 第一層 | 12ba01ca4804cc81 | 相同 |
| Y05 第三層 | 1e154e93aefaf0e2 | 相同 |
| Y1A | 201a9983c80c2c7f | 相同 |
| y29 | 90ce5e4a7e07b771 → 5983f258bd9f6c21 | 只差預期內容（見下） |

- y29 並不是「高程齊全」：初始化後有 32 支斜撐（B1–B32）仍缺中心高程。改前就已列在缺高程清單中，而且不能匯入。
  - 改前沒有提示，是因為第一個呼叫點執行時，還看得到初始化暫存值；最終結果由第二個呼叫點（`_rebuild_derived_state`）產生。
- 去除下列內容後，與改前逐位元相同（`tmp/missing_elevation_side_20261215/` 內以腳本比對）：
  - 1 則根因提示（結果與保存狀態各 1 處）；
  - 斜撐「兩端皆未連接圍令」錯誤的加註（A3，斜撐自身缺高程）；
  - 摘要的 critical 計數 0 → 1。
- 這些斜撐在設計分區畫面可以指派，照提示即可補齊。

## Y05 第三層缺高程情境

| 情況 | 缺高程清單（改前→改後） | 根因提示 | 加註 | 錯誤代碼計數 |
|---|---|---|---|---|
| 只缺支撐 | 0 → 21（支撐 21） | 有，列 21 支支撐 | 範圍錯誤 21 | 與改前相同 |
| 只缺圍令 | 10 → 31（圍令 10、支撐 21） | 有，列 31 個 | 範圍錯誤 21、判側錯誤 10 | 與改前相同 |
| 全缺 | 72 → 93（托梁 62、圍令 10、支撐 21） | 有，前 10 個＋「等 93 個」 | 範圍 21、判側 10、`AMBIGUOUS_CENTERLINE` 22（托梁自身缺高程，A3） | 與改前相同 |

- 只缺支撐時判側錯誤沒有加註：這些支撐沒有清冊項目、沒有軸線，無法提供 A2 判側證據。

## 已知限制（未在本案處理，需要使用者決定是否另開新案）

- Y1A 實例：清除所有高程、存檔重開、把可指派構件全部指派後，15 支圖塊支撐仍回不來（改前即如此，只是缺高程清單原本是空的）。

- 圖塊支撐因缺高程消失時，設計分區畫面不會列出它；圍令若因此判不出側別，也被判為不可指派。所以在這種情況下，照提示去設計分區畫面無法補上高程。這是既有的可指派規則，本案依「只改提示，不改規則」沒有修改。
- 測試以合成圖確認：BIM 圖塊支撐全缺時，圍令與支撐都不在可指派清單中；LINE 支撐的情境則可以經設計分區補齊。

## 修改既有測試的期望（Level 2，經 Codex 審查）

| 測試 | 原因 | 修改 |
|---|---|---|
| `test_dxf_review_workflow...test_incomplete_third_member_rolls_back_every_committed_field` | 測試自建的 S3 沒有高程紀錄，其錯誤依 A3 加註 | 期望改為加註後的完整訊息，仍精確比對 |
| `test_dxf_unassigned_source_deduplication...test_legacy_source_pairs_survive_unset_pause_assignment_clear_and_resume` | Y1A 清除高程重開後，15 支圖塊支撐消失且不在設計分區清單（改前即如此）；spec 要求列入缺高程清單 | `assertFalse(missing)` 改為精確斷言缺高程清單恰好是這 15 支、正式支撐為空 |
| `test_verify_tool.KnownListTests.test_real_list_is_readable` | 前一案（d0ba4912）經使用者核准新增第 10 個偶發項目，計數未同步 | 9 → 10 |

## 全套驗收

- 第 1 次（HEAD `6cdd0bcf`）：新失敗 5，處理見上表、第 5 項調整與模組邊界修正（新測試改用 owner module 匯入）。
- 第 2 次（HEAD `b6d80d40`，`python -m tools.verify --tier full --clean --change explain-missing-elevation-blocking --workers 6`）：**通過**，結束碼 0。
  - 318 個模組、4687 項：passed 4624、skipped 54；新失敗 0、新跳過 0、模組錯誤 0。
  - 已知失敗 8（`docs/KNOWN_FAILING_TESTS.md`）；偶發重跑通過 1：`test_dxf_recognition_progress_gui.RecognitionDialogTests.test_worker_queue_stage_elapsed_and_action_guards`（已列 §1.3）。


## 原始資料

- 封存時（2026-12-15）已壓縮到 `C:\archive\2026-12-15-explain-missing-elevation-blocking_tmp.zip`（738 個檔案，CRC 與大小已逐一驗證），原檔已刪除，不在 repository 內：
  - `tmp/missing_elevation_side_20261215/`：探針腳本與輸出（`probe_y05.py`／`probe_y05_after.py`、`after*_*.txt`、`debug_*.py`）、快照（`snap_base/`、`snap_after/`～`snap_after4/`）、focused 與全套輸出；
  - `tmp/explain-missing-elevation-blocking/`：`verify_last.*`、`results/`、`logs/`、`review_1_diff.patch`。
- 保留在 `tmp/explain-missing-elevation-blocking/`：`review_1.md`、`review_1_request.md`（Codex 審查紀錄與需求）。
- 重跑腳本前，要先把壓縮檔解到 repository 根目錄。
- 中途停止的第一次全套驗收留下的 HEAD 乾淨複本 `clean_a07e978e/` 屬可由 commit 重建的執行副本，未壓縮直接刪除。
