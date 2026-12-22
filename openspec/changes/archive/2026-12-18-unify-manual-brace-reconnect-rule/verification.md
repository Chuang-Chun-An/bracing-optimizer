# 驗證紀錄：unify-manual-brace-reconnect-rule

## 閱讀導航

- **現在必讀**：「結果摘要」「範例圖比較」「已知限制」。
- **需要時再讀**：「Scenario 對應測試」「審查」「測試指令與結果」。

## 結果摘要

- 實作 commit：5f8031b3（主要實作）、4f2fe9b0（review_1 兩項修正）。
- 所有斜撐（`auto`、`unresolved`、`cad_manual`、`manual_candidate_points`，以及之後正式重新連接時的 `waler_contact_adjustment`）的正式重新連接（`connect_components_to_walers`，`atomic_brace_connections=True`、沒有 committed pair）一律走上一案的 `_reconnect_automatic_brace`，即辨識的同一套端點判斷。依使用者三個決定：人工端點也可沿軸線延伸（<= 600 mm）、正式端點取軸線與接觸線交點、接觸面未確定（provisional）的圍令不可作端點。
- 人工來源連接失敗時 `selection_source` 維持人工；其他來源失敗時為 `unresolved`（與上一案相同）。
- 非 atomic 呼叫者仍用舊 `resolve_brace_waler_connection`，行為不變；`candidate_points` 中已不可能執行的舊 atomic 失敗區塊移除。
- 高程加註（`elevation_blocked_brace_endpoints`）與高程待補試算（`_brace_probe`）移除人工分支，全部用同一判斷；`_uniquely_connected`、`AUTOMATIC_BRACE_SOURCES`、`is_automatic_brace` 已無呼叫者而移除。
- 高程加註另外排除接觸面未確定的圍令（review_1 發現 2；這類圍令在任何高程都不能作端點，高程不是唯一原因）。
- 套用前提醒（`validate_candidate_point_pair`）：斜撐端點依同一規則可唯一接上正式接觸面時不提醒；不能接上時一律提醒，包含距離 <= 250 mm 但圍令接觸面未確定或有競爭的情況（review_1 發現 1）。支撐（Strut）維持原本 250 mm 門檻。訊息格式不變。
- `docs/DOMAIN.md` 對應段落改為所有斜撐統一。

## 範例圖比較

快照：`tmp/unify-manual-brace-reconnect-rule_20261217/snap_before|snap_after|snap_after2/*.json`（before＝d957293f 乾淨匯出 `head_root/`，封存時已刪除，可用 `git archive d957293f` 重建；after＝5f8031b3，after2＝4f2fe9b0），腳本沿用 `tmp/unify-brace-reconnect-rule_20261217/snap.py`、`run_snaps.sh`。

| 範例圖 | 5f8031b3 | 4f2fe9b0 |
|---|---|---|
| y29 第一層 | 完全相同 | 只有 B28（16A02A）、B29（16A02B）的加註消失：原為「（起點碰到 W15，但高程不同：斜撐 0.000 m、圍令 0.100 m）」。W15 是 y29 唯一接觸面未確定的圍令。代碼、嚴重度、連接結果不變，辨識與重新連接仍一致。依 proposal 暫停條件回報，使用者 2026-12-17 決定採用。 |
| Y05 第一層、Y05 第三層、Y1A、第四層 | 完全相同 | 完全相同 |

推薦候選點對完整套用（`probe_apply.py`，對每支斜撐的推薦點對執行 `apply_candidate_point_selection`）：Y05 第一層 26 支、Y1A 16 支全部連上；y29 32 支沒有推薦點對。before、after、after2 三者結果完全相同（`apply_before|apply_after|apply_after2/*.json`）。

規劃時的函式層級比較（`probe_manual.py`、`probe_manual.out`、`probe_manual2.out`）：偏離圍令的點對在新規則下接得更多，端點最多差約 190 mm；Y05 第一層 B5、B6 人工點到 W9（接觸面未確定）時由可接變為不可接，符合使用者決定 3。

## 已知限制

- 套用前提醒的訊息仍寫「距圍令內側線 X mm，套用後可能無法連接」。距離 <= 250 mm 但因圍令接觸面未確定或競爭而接不上時，訊息只顯示距離，不說明真正原因（訊息格式依 spec 不變）。
- 斜撐碰到接觸面未確定的圍令時，斜撐自己的訊息不說明這個原因，與辨識相同；原因由圍令接觸面的訊息呈現（上一案已記錄）。
- 外框由正式資料重建，接觸線在辨識後被調整時退回只量正式線（上一案已記錄）。

## Scenario 對應測試

全部在 `tests/test_brace_reconnect_terminals.py`，除非另註。

| Scenario | 測試 |
|---|---|
| 端點落在圍令本體內但離接觸線超過直接相接容差 | `ResolveAutomaticBraceTests.test_end_inside_the_waler_body_connects_like_recognition`、`ReconnectMappingTests.test_end_inside_the_waler_body_reconnects`、`ManualBraceReconnectTests`（人工來源三種同結果：`ReconnectMappingTests.test_manual_braces_use_the_same_rule_but_non_atomic_callers_keep_the_legacy_one`） |
| 改到另一層高程後接到該層圍令 | `tests/test_brace_elevation_blocked_notes.py` `Y29BraceElevationTests.test_b21_moved_to_the_w13_elevation_connects_on_w13` |
| 一般端點結果不變 | `ManualSelectionFlowTests.test_points_on_the_contact_lines_connect_as_before`；推薦點對 probe；範例圖比較 |
| 重疊圍令競爭仍維持未解析 | `ResolveAutomaticBraceTests.test_overlapping_walers_stay_ambiguous`、`ReconnectMappingTests.test_direct_competition_is_an_error_without_an_unconnected_message` |
| 人工點選位置離圍令 250 至 600 mm | `ManualBraceReconnectTests.test_manual_points_250_to_600_mm_away_extend_along_the_axis`、`ManualSelectionFlowTests.test_points_short_of_the_walers_extend_along_the_axis` |
| 人工點選位置不在接觸線上 | `ManualBraceReconnectTests.test_formal_end_is_the_axis_intersection_not_the_perpendicular_projection` |
| 人工點選接到接觸面未確定的圍令 | `ManualBraceReconnectTests.test_provisional_contact_face_keeps_a_manual_brace_unconnected`、`RecognitionBoundaryTests.test_provisional_contact_face_keeps_the_brace_unresolved` |
| 人工端點重播優先 | `ManualSelectionFlowTests`（`apply_candidate_point_selection`）；既有 `test_dxf_source_exclusion`、`test_dxf_review_recovery`（focused 通過） |
| 套用前提醒與正式結果一致 | `PendingPairWarningTests` 四個測試（含 `test_warning_for_a_provisional_contact_face_within_250_mm`） |
| 人工端點斜撐的高程加註 | `SharedRuleTests.test_manual_brace_note_uses_the_same_rule`、`test_elevation_probe_finds_the_unique_other_elevation` |
| 接觸面未確定的圍令不加註高程 | `SharedRuleTests.test_no_elevation_note_for_a_provisional_contact_face`；y29 `test_recognition_and_reconnection_give_the_same_elevation_notes`（加註 21 支） |
| 辨識與重新連接一致 | y29 `test_recognition_and_reconnection_give_the_same_elevation_notes` |
| 圍令接觸調整平移後的斜撐 | `ManualBraceReconnectTests.test_failed_contact_adjustment_brace_becomes_unresolved`；既有 `test_dxf_waler_contact_adjustment`（focused 通過） |

## 修改既有測試 assertion（Level 2）

- `ReconnectMappingTests.test_manual_braces_and_non_atomic_callers_keep_the_current_rule` → `test_manual_braces_use_the_same_rule_but_non_atomic_callers_keep_the_legacy_one`：人工三種來源改預期 W9/W6、交點 (3000,5800)/(3000,200)、來源保留；非 atomic 仍精確預期 `("W9", "")`。
- `SharedRuleTests.test_elevation_probe_finds_the_unique_other_elevation`：人工部分 `assertNotEqual` → `assertEqual("unique_complete")`。
- `tests/test_brace_elevation_blocked_notes.py`：y29 加註數 23 → 21（B28、B29，見範例圖比較）。
- 三項皆為精確值，只反映使用者決定，沒有放寬；Codex review_1 對前兩項判定成立，第三項由使用者決定。

## 審查

`tmp/unify-manual-brace-reconnect-rule/review_1.md`（Codex gpt-5.6-sol，read-only）。兩項 important 皆成立並修正、各補一個修正前失敗、修正後通過的測試。呼叫路徑、非 atomic 行為、assertion 修改判定無問題。

## 測試指令與結果

| 階段 | 指令 | 結果 |
|---|---|---|
| focused1（5f8031b3 前工作目錄） | `python -m tools.verify --tier focused --change unify-manual-brace-reconnect-rule --workers 6`＋14 模組（見 tasks 4.1） | exit 0；passed 438、skipped 3、total 441 |
| boundary | `--tier boundary` | exit 0；27/27 |
| full --clean（5f8031b3） | `--tier full --clean --workers 6` | exit 0；total 4776、新失敗 0；已知失敗 1；已登記偶發重跑通過 2（`test_displayable_preview_matrix`、`test_y1a_first_recognition_displays_candidates_and_picks_endpoints`） |
| focused2（review 修正後） | 同 focused1 | exit 1：y29 加註數 23 → 21，暫停回報使用者 |
| focused3（assertion 依決定更新後） | 同 focused1 | exit 0；passed 440、skipped 3、total 443 |
| boundary2（4f2fe9b0） | `--tier boundary` | exit 0 |
| full --clean（4f2fe9b0） | `--tier full --clean --workers 6` | exit 0；total 4778、新失敗 0；已知失敗 1；已登記偶發重跑通過 4（`test_dxf_review_layout` 三個焦點 GUI 測試與 `test_y1a_first_recognition_displays_candidates_and_picks_endpoints`，皆已列於 `docs/KNOWN_FAILING_TESTS.md`） |
| OpenSpec | `openspec validate unify-manual-brace-reconnect-rule --strict` | valid |

紀錄檔在 `tmp/unify-manual-brace-reconnect-rule_20261217/`（focused1–3、boundary、boundary2、full1、full2 `.log`）。

## 暫存檔封存

- 保留於 `tmp/unify-manual-brace-reconnect-rule_20261217/`：findings、probe 腳本與輸出、`snap_*`、`apply_*` 快照、focused／boundary／full 紀錄；`tmp/unify-manual-brace-reconnect-rule/`：review_1 三份紀錄與 `verify_last.*`。
- `tools.verify` 原始 `logs/`、`results/`（656 個檔）壓縮至 `C:\archive\2026-12-18-unify-manual-brace-reconnect-rule_tmp.zip`，檔數核對一致後刪除原檔。
