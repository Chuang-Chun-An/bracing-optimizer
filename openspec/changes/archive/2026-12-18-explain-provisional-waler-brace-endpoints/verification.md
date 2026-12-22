# 驗證紀錄：explain-provisional-waler-brace-endpoints

## 閱讀導航

- **現在必讀**：「結果摘要」「範例圖比較」「已知限制」。
- **需要時再讀**：「Scenario 對應測試」「審查」「修改既有測試」「測試指令與結果」。

## 結果摘要

- 實作 commit：57b1f6f0（含 review_1 修正）。
- D1：`brace_waler_connection.brace_endpoint_blockers` 以辨識端點規則（同高程一次、不分高程一次）找出每端碰到但不能作端點的圍令，標記「高程不同」「接觸面未確定」或兩者；`elevation_blocked_brace_endpoints` 改由它推出，語意不變。
- D2：正式重新連接 `_reconnect_automatic_brace` 的端點數只算接到正式接觸面的端點，因此斜撐只因碰到接觸面未確定的圍令而接不上時，會有自己的 `BRACE_ONE_END_NOT_CONNECTED`／`BRACE_NOT_CONNECTED`。
- D3：`brace_connection_note` 三種格式（只高程、只接觸面、兩者並列，各組以「；」連接）；比對 pattern 擴大並錨定句尾；`connect_components_to_walers` 與 `revalidate_elevation_relations` 沒有高程資料時也加註。
- D4：套用前提醒 `CANDIDATE_ENDPOINT_NOT_NEAR_WALER` 依原因寫「碰到 W，但 W 接觸面未確定，套用後無法連接」或「同時接近 W3、W5，無法唯一決定，套用後無法連接」；其他情況維持距離寫法；代碼不變；Strut 不變。
- D5：`BraceTerminalVerdict.contact_unresolved_terminals`（執行期欄位）；`recognition._brace_message_codes` 以「唯一端數 − 未確定端數」決定斜撐訊息代碼，與重新連接一致。verdict 本身的 status、reason_codes 不變。
- `docs/DOMAIN.md` 斜撐段落補上說明。

## 範例圖比較

快照：`tmp/explain-provisional-waler-brace-endpoints_20261218/snap_after|snap_after2/*.json`；修改前沿用 `tmp/unify-manual-brace-reconnect-rule_20261217/snap_after2/`（4f2fe9b0，之後到 278dba57 只有文件變更）。腳本：`tmp/unify-brace-reconnect-rule_20261217/snap.py`、`run_snaps.sh`。

| 範例圖 | 結果 |
|---|---|
| y29 第一層 | 只有 B28（16A02A）、B29（16A02B）的辨識與重新連接訊息句尾加上「（起點碰到 W15，但高程不同：斜撐 0.000 m、圍令 0.100 m，且 W15 接觸面未確定）」。代碼、嚴重度、連接結果、`can_import`（False）、阻擋數（35）不變。 |
| Y05 第一層、Y05 第三層、Y1A、第四層 | 完全相同 |

review_1 修正後重跑（snap_after2）與 snap_after 完全相同。

Y05 第一層 B5 人工點 W1→W9（`probe_detail_after.out`）：
- 套用前：`B5 終點碰到 W9，但 W9 接觸面未確定，套用後無法連接。`（原為「距圍令內側線 0.0 mm」）
- 套用後：`BRACE_ONE_END_NOT_CONNECTED`「B5 僅一端唯一連接圍令。（終點碰到 W9，但 W9 接觸面未確定）」（原本斜撐沒有訊息）。

## 已知限制

- 一端碰到接觸面未確定的圍令、另一端無關係時，代碼由 ONE_END 改為 NOT（只算正式端點；辨識與重新連接一致）。五張範例圖沒有這種情況。
- 加註時每支有未連接訊息的斜撐重建圍令外框並多執行一到兩次端點判斷（review_1 nit 3）；測試時間無明顯變化。
- 有競爭（AMBIGUOUS_*）或兩端同一圍令時，辨識的斜撐訊息代碼維持原狀，不依接觸面重算。
- 外框由正式資料重建，接觸線在辨識後被調整時退回只量正式線（前案已記錄）。

## Scenario 對應測試

全部在 `tests/test_brace_reconnect_terminals.py`，除非另註。

| Scenario | 測試 |
|---|---|
| 人工點選一端碰到接觸面未確定的圍令 | `ProvisionalContactFaceExplanationTests.test_one_provisional_end_reconnects_as_one_end_with_a_note`；Y05 probe |
| 兩端都碰到接觸面未確定的圍令 | `ProvisionalContactFaceExplanationTests.test_two_provisional_ends_reconnect_as_not_connected` |
| 辨識與重新連接一致 | `ProvisionalContactFaceExplanationTests.test_recognition_gives_the_same_code_as_reconnection`（三種組合）；`tests/test_brace_elevation_blocked_notes.py` y29 `test_recognition_and_reconnection_give_the_same_elevation_notes` |
| 不改變能否匯入 | 範例圖快照 `can_import`、阻擋數；`test_design_zone_eligibility_is_unchanged_by_the_new_message` |
| 套用前提醒說明接觸面未確定 | `PendingPairWarningTests.test_warning_for_the_y05_b5_pick`、`test_warning_kept_for_a_provisional_contact_face`、`test_warning_for_a_provisional_contact_face_within_250_mm` |
| 套用前提醒說明競爭 | `PendingPairWarningTests.test_warning_names_competing_walers` |
| 套用前提醒與正式結果一致 | `PendingPairWarningTests.test_no_warning_when_the_rule_connects_beyond_250_mm`、`test_warning_kept_when_the_rule_cannot_connect` |
| 高程不同且接觸面未確定時兩個原因都寫 | `SharedRuleTests.test_elevation_and_contact_face_notes_for_a_provisional_contact_face`；y29 測試逐字檢查 2 則 |
| 沒有高程資料也加註 | `ProvisionalContactFaceExplanationTests.test_retained_messages_are_annotated_without_elevation_data`、`test_one_provisional_end_reconnects_as_one_end_with_a_note`（無高程） |
| 端點阻擋原因四種情況 | `ProvisionalContactFaceExplanationTests.test_endpoint_blockers_cover_the_four_cases` |
| 加註 idempotent | `ProvisionalContactFaceExplanationTests.test_note_is_idempotent`；既有 `tests/test_brace_elevation_blocked_notes.py` 缺高程後綴測試 |
| 其他既有高程加註 scenario | `SharedRuleTests` 其他測試與 `tests/test_brace_elevation_blocked_notes.py`（不變，通過） |

## 審查

- review_1（Codex）：important 1（一端未確定、一端無關係時辨識與重連代碼不同）成立並修正；nit 2（pattern 錨定句尾）採納；nit 3（重複計算）列為已知限制。
- review_2（Codex）：只審修正，無發現。
- 紀錄：`tmp/explain-provisional-waler-brace-endpoints/review_1.md`、`review_2.md`。

## 修改既有測試（Level 2，經 review_1 判定未放寬）

- `SharedRuleTests.test_no_elevation_note_for_a_provisional_contact_face` → `test_elevation_and_contact_face_notes_for_a_provisional_contact_face`：仍完整相等，預期改為兩個原因並列。
- `PendingPairWarningTests.test_warning_kept_for_a_provisional_contact_face`、`test_warning_for_a_provisional_contact_face_within_250_mm`：仍完整相等，文字改為接觸面未確定。
- y29 `test_recognition_and_reconnection_give_the_same_elevation_notes`：加註數 21→23，另加逐字檢查恰好 2 則。
- `tests/corner_brace_diagnostic_comparison.py`：`_OWNERS` 登記 `annotate_brace_elevation_blocks → ("brace",)`（加註以 `replace` 產生新訊息，記錄器需要產生者主體）；其他檢查不變。

## 測試指令與結果

| 範圍 | 指令 | 結果 |
|---|---|---|
| focused（13 模組） | `python -m tools.verify --tier focused --change explain-provisional-waler-brace-endpoints --workers 4 …` | 第一次 exit 1（`test_dxf_source_exclusion` Y29 lifecycle：記錄器不認得加註產生者）；修正後 exit 0，446 passed、19 skipped；review_1 修正後再跑 exit 0 |
| boundary | `--tier boundary` | exit 0，27 tests |
| full --clean（57b1f6f0） | `--tier full --clean --workers 6` | exit 1：4787 tests，passed 4723、skipped 54；7 個已登記偶發重跑通過、已知失敗 1；新失敗 2，皆單獨重跑通過（疑似新偶發 GUI 焦點測試，見下） |

`openspec validate explain-provisional-waler-brace-endpoints --strict`：valid。

### full 中的兩個新失敗

- `test_dxf_preview_elevation_gui.ElevationPreviewGuiTests.test_active_pick_candidates_temporary_line_and_escape_keep_original_contract`：Esc 後 `selection_state.mode` 仍為 `pick_start`（按鍵事件未送達）。
- `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_late_renders_consume_latest_formal_and_source_selection`：`focus_get()` 是另一個 Toplevel 而非 Treeview。
- 兩者在全套平行執行時失敗、工具單獨重跑通過；之後兩個測試類別一起單獨執行 3 次皆 21/21 通過。本案未修改 GUI 程式。使用者 2026-12-18 決定列為偶發，已加入 `docs/KNOWN_FAILING_TESTS.md`。

## 暫存檔封存

封存時保留 `tmp/explain-provisional-waler-brace-endpoints/review_1.md`、`review_2.md`，以及 `tmp/explain-provisional-waler-brace-endpoints_20261218/` 的 `findings.md`、`probe_detail_after.out`、`probe_impact.out`、`snap_after/`、`snap_after2/`。其餘 677 個檔案（verify 紀錄與結果、Codex 原始輸出與 diff、probe 腳本與輸出）已壓縮到 `C:\archive\2026-12-18-explain-provisional-waler-brace-endpoints_tmp.zip`（testzip 通過），原檔已刪除。修改前快照仍在 `tmp/unify-manual-brace-reconnect-rule_20261217/snap_after2/`（前案封存保留）。
