# Tasks：unify-manual-brace-reconnect-rule

## 實作前閱讀

- 第 1 組前：proposal「快速摘要」「現況與目標」「In／Out Scope」；design D1、D2；`specs/brace-axis-waler-extension/spec.md` ADDED「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」。
- 第 2 組前：design D3；同檔 MODIFIED「Review 與人工端點操作必須沿用同一連接語意」scenario「套用前提醒與正式結果一致」。
- 第 3 組前：design D4；`specs/member-elevation-connections/spec.md` MODIFIED Requirement。
- 第 4 組前：proposal「尚未決定／會觸發重新評估的條件」；design「Risks / Trade-offs」第一點。

## 1. 正式重新連接對所有斜撐使用辨識規則

- [ ] 1.1 `candidate_points.connect_components_to_walers`：atomic 且沒有 committed pair 時，所有斜撐走 `_reconnect_automatic_brace`；`_reconnect_automatic_brace` 失敗時保留 `cad_manual`、`manual_candidate_points`，其他設 `unresolved`（design D1）。更新 `brace_reconnect_terminals` 與 helper 的 docstring（不改名）。驗證：合成測試——人工斜撐端點在圍令本體內接上；離圍令 250～600 mm 以軸向延伸接上並有 `BRACE_AXIS_EXTENDED_TO_WALER`；端點不在接觸線上時取軸線交點而非垂直投影；接觸面未確定時整支未連接且保留人工來源；`waler_contact_adjustment` 斜撐失敗時設 `unresolved`。
- [ ] 1.2 以 `apply_candidate_point_selection` 走完整人工選點流程的測試：推薦候選點對結果與改前相同（端點差 <= 1 mm）；偏離圍令的點對依新規則。驗證：新增測試通過；上一案 `tests/test_brace_reconnect_terminals.py` 中「人工斜撐維持舊規則」的測試依新決定改寫（修改既有 assertion，於 4.4 一併 Level 2 審查）。

## 2. 套用前提醒

- [ ] 2.1 `validation.validate_candidate_point_pair` 對 Brace 改用同一判斷決定 `CANDIDATE_ENDPOINT_NOT_NEAR_WALER`（design D3）；訊息格式與距離數字不變；支撐不變。驗證：合成測試——離接觸線 > 250 mm 但可外框或延伸接上時不提醒；接不上或只接到接觸面未確定的圍令時照舊提醒；`tests/test_dxf_review_items.py` 既有支撐測試通過。

## 3. 加註與高程待補試算

- [ ] 3.1 `brace_waler_connection.elevation_blocked_brace_endpoints`、`elevation_connection_assessment._brace_probe` 移除人工分支，所有斜撐用同一判斷（design D4）。驗證：人工斜撐高程加註與試算的合成測試；上一案 `SharedRuleTests` 中人工斜撐的 assertion 依新決定改寫（Level 2，見 4.4）。

## 4. 回歸、範例圖與文件

- [ ] 4.1 focused：`test_brace_reconnect_terminals`、`test_brace_elevation_blocked_notes`、`test_dxf_brace_waler_extension`、`test_dxf_review_workflow`、`test_dxf_review_items`、`test_dxf_source_engineering_line_repair`、`test_dxf_source_engineering_line_intent`、`test_dxf_waler_contact_adjustment`、`test_dxf_source_exclusion`、`test_dxf_review_recovery`、`test_dxf_elevation_pending_connections`、`test_dxf_elevation_relations`、`test_waler_connection_ambiguity_messages`、`test_dxf_member_elevations`，結束碼 0。失敗逐一判定是否屬使用者三個決定涵蓋的差異；不是者依 proposal 暫停回報。
- [ ] 4.2 範例圖前後比較（沿用 `tmp/unify-brace-reconnect-rule_20261217/snap.py`）：五張圖匯入與重新連接完全相同（範例圖沒有人工斜撐）。另以 probe 對 Y05 第一層、Y1A 的推薦候選點對走 `apply_candidate_point_selection`，結果與改前相同。
- [ ] 4.3 boundary 與 full --clean 驗證，結束碼 0。
- [ ] 4.4 跨模型審查（Codex，read-only），含所有修改既有 assertion 的判定（只能反映使用者三個決定）；紀錄 `tmp/unify-manual-brace-reconnect-rule/review_N.md`。
- [ ] 4.5 `docs/DOMAIN.md`：「人工端點斜撐仍只量到正式接觸線」改為所有斜撐統一（含人工點選延伸、軸線交點、接觸面未確定不可作端點）。
- [ ] 4.6 `verification.md` 與 OpenSpec 實作驗證，無 CRITICAL。
