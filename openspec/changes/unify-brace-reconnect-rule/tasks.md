# Tasks：unify-brace-reconnect-rule

## 實作前閱讀

- 第 1 組前：proposal「快速摘要」「In／Out Scope」；design D1、D2；`specs/brace-axis-waler-extension/spec.md` ADDED Requirement。
- 第 2 組前：design D3；主規格 `brace-axis-waler-extension`「Brace 直接端點連接必須優先於軸向延伸」（競爭判定與訊息）。
- 第 3 組前：design D4；`specs/member-elevation-connections/spec.md` MODIFIED Requirement。
- 第 4 組前：proposal「尚未決定／會觸發重新評估的條件」。

## 1. 由正式圍令重建外框

- [x] 1.1 新增由正式 Waler 重建 `WalerEnvelopeFacts` 的函式（design D2：雙圍令用實體面；一般圍令中心線 ± 寬度／2；不可重建者用正式線）。驗證：單元測試涵蓋三種圍令；y29 W6 重建外框兩面為 y≈312230／312630。
- [x] 1.2 以重建外框與 `build_member_terminal_evidence` 重跑 y29 辨識後的 32 支斜撐，與辨識當下的 terminal evidence 逐支比對相同（含 B21 終點→W6）。不同即依 proposal 暫停回報。

## 2. 重新連接改用辨識規則

- [x] 2.1 `connect_components_to_walers` 斜撐分支：沒有 committed pair 且 `selection_source ∈ {auto, unresolved}` 時改走 design D1（terminal evidence → `build_brace_terminal_verdicts_from_contact_lines`）；人工端點斜撐維持 `resolve_brace_waler_connection`。驗證：合成測試——端點在圍令本體內、離遠側面 < 250 mm 但離接觸線 > 250 mm 時相接；一般端點結果不變；反向斜撐 start／end 正確。
- [x] 2.2 結果與訊息對應（design D3）：from/to、formal 端點、unresolved 清除、`BRACE_NOT_CONNECTED`／`BRACE_ONE_END_NOT_CONNECTED`／`BRACE_SAME_WALER_CONNECTION`／`AMBIGUOUS_*`／`BRACE_AXIS_EXTENDED_TO_WALER` 文字與 member_ids 與現行相同。驗證：合成測試涵蓋兩端唯一、一端、同圍令、重疊圍令競爭、軸向延伸；人工端點斜撐結果與 change 前相同。
- [x] 2.3 focused：`test_dxf_brace_waler_extension`、`test_waler_connection_ambiguity_messages`、`test_dxf_elevation_relations`、`test_brace_elevation_blocked_notes` 及斜撐連接相關模組，結束碼 0。若既有 assertion 需修改，依 AGENTS §7.2 Level 2 處理。

## 3. 加註與高程待補試算共用規則

- [x] 3.1 `elevation_blocked_brace_endpoints` 自動來源斜撐改用同一判斷（design D4）。驗證：y29 B21 在 0 m 時加註「起點碰到 W9」，辨識與重新連接相同；上一案加註測試全數通過。
- [x] 3.2 `elevation_connection_assessment._brace_probe` 自動來源斜撐改用同一判斷；若延伸上限放寬的試算無法以同一判斷表達，保留現行並在 verification 記錄原因。驗證：`test_dxf_elevation_pending_connections`、`test_recover_elevation_blocked_struts` 通過。

## 4. 範例圖、回歸與文件

- [x] 4.1 y29 回歸測試：移除 `Y29_KNOWN_RULE_DIFFERENCE`，改為 32 支斜撐辨識與重新連接的結果、代碼、加註完全相同；新增 B21 改到 100 mm 後接 W9／W13 的測試。此為修改既有 assertion，依 Level 2 請 Codex 審查（收緊，非放寬）。
- [x] 4.2 範例圖前後比較（沿用 `tmp/fix-brace-initial-zone-and-elevation-messages/snap.py` 方式）：y29 只有 B21 重新連接後代碼由「兩端皆未」變為「僅一端」與其加註；Y05 第一層、Y05 第三層、Y1A、第四層完全相同。
- [x] 4.3 boundary 驗證，結束碼 0。
- [x] 4.4 full --clean 驗證，結束碼 0（已登記偶發依工具判定）。
- [x] 4.5 跨模型審查（Codex，read-only），紀錄 `tmp/unify-brace-reconnect-rule/review_N.md`。
- [x] 4.6 `docs/DOMAIN.md`：上一案寫的「已知限制：辨識與重新連接的斜撐端點規則不同」改為已統一（人工端點斜撐除外）。
- [x] 4.7 `verification.md` 與 OpenSpec 實作驗證，無 CRITICAL。
