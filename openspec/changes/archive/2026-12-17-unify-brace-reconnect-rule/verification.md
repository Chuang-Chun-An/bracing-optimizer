# 驗證紀錄：unify-brace-reconnect-rule

## 閱讀導航

- **現在必讀**：「結果摘要」「範例圖比較」「已知限制」。
- **需要時再讀**：「Scenario 對應測試」「審查」「測試指令與結果」。

## 結果摘要

- 實作 commit：69d5c451（含 review_1 修正）。
- 自動來源斜撐（`selection_source` 為 `auto`、`unresolved`）的正式重新連接（`connect_components_to_walers`，`atomic_brace_connections=True`、沒有 committed pair）改用辨識的同一套端點判斷：`waler_contact_face.build_member_terminal_evidence` → `build_brace_terminal_verdicts_from_contact_lines`。新模組 `dxf_import/brace_reconnect_terminals.py` 只負責由正式圍令重建外框，以及把結果對回斜撐自己的起終點與圍令 ID；規則本身沒有複製。
- 外框重建：雙圍令用記錄的實體面；一般圍令取正式接觸線，再往中心線側平移寬度，且接觸線必須確實是「中心線 ± 寬度／2」其中一面（容差 1 mm）；其他情況（人工修補、無中心線、寬度不明、接觸線被移動）只量正式線。只有正式（formal）接觸面可以作為斜撐端點，與辨識相同。
- 訊息代碼、文字、member_ids 與現行 atomic 分支相同；兩端都相接但交不到接觸線時，沿用辨識的 `WALER_CONTACT_FINALIZE_FAILED`。
- 高程加註（`elevation_blocked_brace_endpoints`）與高程待補試算（`elevation_connection_assessment._brace_probe`）對自動來源斜撐也改用同一判斷；試算的「超過延伸上限」只放寬 `maximum_brace_axis_extension_mm`，同一判斷可以表達。
- 人工端點斜撐（`cad_manual`、`manual_candidate_points`）與非 atomic 呼叫者維持 `resolve_brace_waler_connection`。

## 範例圖比較

快照在 `tmp/unify-brace-reconnect-rule_20261217/snap_before|snap_after/*.json`（before＝78c26687 乾淨匯出，after＝工作目錄＝69d5c451），腳本為同資料夾 `snap.py`、`run_snaps.sh`，比對內容含辨識訊息、構件連接、分區，以及重新連接後的斜撐與訊息。

| 範例圖 | 結果 |
|---|---|
| y29 第一層 | 只有 B21（16A016）改變。重新連接後代碼由 `BRACE_NOT_CONNECTED` 變為 `BRACE_ONE_END_NOT_CONNECTED`；辨識與重新連接的加註都改為「（起點碰到 W9，但高程不同：斜撐 0.000 m、圍令 0.100 m）」（之前還寫了「終點碰到 W13」；在 0 m 時終點位於同高程 W6 的本體內，已經相接）。辨識與重新連接的斜撐差異 1 → 0。 |
| Y05 第一層、Y05 第三層、Y1A、第四層 | 快照完全相同 |

task 1.2 的逐支比對（`probe_module.py`／`probe_module.out`）：y29 共 32 支，原因代碼逐支與辨識相同；Y05 第一層 26 支、Y1A 16 支的兩端圍令相同，端點差 ≤ 1 mm。

## 已知限制

- 人工端點斜撐仍只量到正式接觸線（proposal Out of Scope）；如要統一，另開新案。
- 外框由正式資料重建，不重讀 DXF。接觸線在辨識後被調整（例如採用背填或寬度審查）時，會退回只量正式線，此時可能和辨識當下不同。這個退回方式與 `double_waler_contact_refresh` 的既有作法相同。
- 一支斜撐碰到 provisional 接觸面時維持未解析，但沒有自己的未連接訊息。這與辨識相同：辨識同樣不為 `WALER_CONTACT_FACE_UNRESOLVED` 產生斜撐訊息，該問題由圍令接觸面的訊息呈現。

## Scenario 對應測試

| Scenario | 測試 |
|---|---|
| 端點落在圍令本體內但離接觸線超過直接相接容差 | `ResolveAutomaticBraceTests.test_end_inside_the_waler_body_connects_like_recognition`、`ReconnectMappingTests.test_end_inside_the_waler_body_reconnects`；y29 `Y29BraceElevationTests.test_recognition_and_reconnection_give_the_same_elevation_notes`（B21 在 0 m 時為「僅一端」） |
| 改到另一層高程後接到該層圍令 | `Y29BraceElevationTests.test_b21_moved_to_the_w13_elevation_connects_on_w13` |
| 一般端點結果不變 | `ReconnectMappingTests.test_axis_extension_keeps_the_info_message`、`test_unconnected_codes_and_texts`、`ResolveAutomaticBraceTests.test_reversed_brace_keeps_its_own_endpoint_names`；範例圖比較（四張完全相同） |
| 重疊圍令競爭仍維持未解析 | `ResolveAutomaticBraceTests.test_overlapping_walers_stay_ambiguous`、`ReconnectMappingTests.test_direct_competition_is_an_error_without_an_unconnected_message`、`RecognitionBoundaryTests.test_competing_split_children_keep_their_own_ids` |
| 人工端點斜撐不受影響 | `ReconnectMappingTests.test_manual_braces_and_non_atomic_callers_keep_the_current_rule`、`SharedRuleTests.test_elevation_probe_finds_the_unique_other_elevation`（人工部分） |
| 兩端只因高程不能相接／一端同高程相接，另一端高程不同／不分高程仍無法唯一 | `test_brace_elevation_blocked_notes.ElevationNoteTests`（全數通過，未修改）；`SharedRuleTests.test_note_names_the_end_inside_the_other_elevation_body` |
| 改到正確高程後相接 | `RevalidationNoteTests.test_moving_brace_to_the_waler_elevation_connects_without_note`、`Y29BraceElevationTests.test_b21_moved_to_the_w13_elevation_connects_on_w13` |
| 辨識與重新連接一致 | `Y29BraceElevationTests.test_recognition_and_reconnection_give_the_same_elevation_notes`（改為 32 支完全相同） |

其他：外框重建 `FormalWalerEnvelopeTests`（y29 W6 兩面 312230／312630、反側、四種不可重建、雙圍令）；provisional 接觸面 `RecognitionBoundaryTests.test_provisional_contact_face_keeps_the_brace_unresolved`（重新連接與試算）；試算超過延伸上限 `SharedRuleTests.test_elevation_probe_reports_over_distance`。新測試除註明者外都在 `tests/test_brace_reconnect_terminals.py`。

## 審查

- 第 1 輪（`tmp/unify-brace-reconnect-rule/review_1.md`，Codex read-only）：
  - provisional 接觸面被當成正式端點（CRITICAL）：成立，已修正並補測試。
  - split／雙圍令競爭 ID 對錯（WARNING）：成立，已修正並補測試。
  - 12 模組 focused 結束碼為 1：事實成立。原因是該輪執行中修改了 y29 測試；修正後重跑結束碼 0。
  - Codex 同意 y29 assertion 修改屬收緊，不是放寬（AGENTS §7.2 Level 2）。

## 測試指令與結果

| 範圍 | 指令 | 結果 |
|---|---|---|
| focused（12 模組，review 修正後） | `python -m tools.verify --tier focused --change unify-brace-reconnect-rule --workers 2 test_brace_reconnect_terminals test_brace_elevation_blocked_notes test_double_waler_contacts test_dxf_brace_waler_extension test_dxf_elevation_pending_connections test_dxf_elevation_relations test_dxf_initial_design_settings test_dxf_review_workflow test_dxf_waler_contact_face_recognition test_recover_elevation_blocked_struts test_waler_connection_ambiguity_messages test_waler_pair_permissions` | 結束碼 0；290 passed、18 skipped（`focused3.log`） |
| boundary | `python -m tools.verify --tier boundary --change unify-brace-reconnect-rule --workers 6` | 結束碼 0；27/27（`boundary.log`） |
| full --clean | `python -m tools.verify --tier full --clean --change unify-brace-reconnect-rule --workers 6` | 結束碼 0；在 HEAD 69d5c451 乾淨匯出執行；4766 個測試：4710 passed、54 skipped、2 failure（1 個已登記的已知失敗；1 個已登記偶發 `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_background_callbacks_respect_other_and_subsequently_changed_focus`，重跑通過）；新失敗 0、新跳過 0（`full1.log`） |

紀錄檔在 `tmp/unify-brace-reconnect-rule_20261217/`。

## 暫存資料封存

- 報告類與本文件引用的檔案保留在 `tmp/unify-brace-reconnect-rule_20261217/`（findings、probe、snap 腳本與快照、focused3／boundary／full1 紀錄）與 `tmp/unify-brace-reconnect-rule/`（review_1）。
- 其餘紀錄（早期 focused log、y29 測試 log、驗證工具 logs／results 等 662 檔）壓縮於 `C:\archive\2026-12-17-unify-brace-reconnect-rule_tmp.zip`，已驗證可完整讀取後刪除原檔。
