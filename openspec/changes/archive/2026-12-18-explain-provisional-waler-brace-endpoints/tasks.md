# Tasks

## 實作前閱讀

- 全部 group：`proposal.md`「快速摘要」「現況與目標」「暫停條件」。
- Group 1：`design.md` D1、D3；member-elevation ADDED「斜撐端點因高程或接觸面未確定不能相接時必須說明原因」。
- Group 2：`design.md` D2；brace-axis ADDED「斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明」。
- Group 3：`design.md` D5；同上 ADDED 的 scenario「辨識與重新連接一致」。
- Group 4：`design.md` D4；brace-axis MODIFIED「Review 與人工端點操作必須沿用同一連接語意」的套用前提醒 scenario。
- Group 5：`proposal.md`「暫停條件」；`AGENTS.md` §7.4、§8。

## 1. 端點阻擋原因與加註

- [x] 1.1 `brace_waler_connection`：新增 `brace_endpoint_blockers`（D1）；`elevation_blocked_brace_endpoints` 改為由它推出，語意不變。驗證：合成測試涵蓋只高程不同、只接觸面未確定（同高程）、兩者皆是、不分高程仍競爭四種情況；既有 `test_brace_reconnect_terminals`、`test_brace_elevation_blocked_notes` 通過。
- [x] 1.2 `candidate_points`：`brace_connection_note` 產生 D3 三種格式；比對 pattern 擴大，重複加註仍得到相同文字。驗證：文字逐字符合 spec scenario 的測試，以及重複執行兩次結果相同的測試。

## 2. 正式重新連接

- [x] 2.1 `_reconnect_automatic_brace`：端點數只算接到正式接觸面的端點（D2）。驗證：Y05 B5 型合成測試（一端正式、一端接觸面未確定）得到 `BRACE_ONE_END_NOT_CONNECTED`；兩端都未確定得到 `BRACE_NOT_CONNECTED`；人工來源保留；兩端正式而交點失敗仍為 `WALER_CONTACT_FINALIZE_FAILED`。
- [x] 2.2 `connect_components_to_walers` 與 `revalidate_elevation_relations`：有無 `elevation_context` 都加註（D3）。驗證：沒有高程資料的合成測試出現「（終點碰到 W9，但 W9 接觸面未確定）」；有高程資料的既有加註測試不變。

## 3. 辨識

- [x] 3.1 `waler_contact_face.BraceTerminalVerdict` 加 `contact_unresolved_terminals`；`recognition._apply_terminal_resolutions` 補發 NOT／ONE_END（D5）。驗證：辨識與正式重新連接對同一支斜撐（一端接觸面未確定）產生相同代碼與加註的測試；y29 `test_recognition_and_reconnection_give_the_same_elevation_notes` 依新加註更新預期（B28、B29 改為兩個原因並列；修改既有 assertion，於 5.3 Level 2 審查）。

## 4. 套用前提醒

- [x] 4.1 `validation`：`_brace_endpoints_connectable` 回傳每端狀態，提醒文字依原因區分（D4）。驗證：`PendingPairWarningTests` 新增接觸面未確定、競爭兩種文字的測試；距離格式的既有測試不變；上一案 `test_warning_for_a_provisional_contact_face_within_250_mm` 依新文字更新預期（修改既有 assertion，5.3 審查）。

## 5. 驗證與文件

- [x] 5.1 focused：`test_brace_reconnect_terminals`、`test_brace_elevation_blocked_notes`、`test_dxf_review_items`、`test_dxf_review_workflow`、`test_dxf_elevation_relations`、`test_dxf_elevation_pending_connections`、`test_dxf_member_elevations`、`test_dxf_source_exclusion`、`test_dxf_review_recovery`、`test_waler_connection_ambiguity_messages`、`test_dxf_brace_waler_extension`、`test_dxf_waler_contact_face_recognition`、`test_dxf_review_design_zones`，結束碼 0。驗證：`python -m tools.verify --tier focused …`；另新增一個測試確認接觸面未確定的斜撐在設計分區的可指派狀態不變。
- [x] 5.2 範例圖前後快照（沿用 `tmp/unify-brace-reconnect-rule_20261217/snap.py`）：只有 y29 B28、B29 加註改為兩個原因並列，`can_import` 不變，其他四張完全相同；Y05 第一層 B5、B6 點 W9 的 probe（`probe_detail.py`）顯示新提醒文字與新斜撐錯誤。任何其他差異依 proposal 暫停。
- [x] 5.3 跨模型審查（Codex，read-only），含所有修改既有 assertion 的判定；紀錄 `tmp/explain-provisional-waler-brace-endpoints/review_N.md`。
- [x] 5.4 boundary 與 full --clean，結束碼 0。
- [x] 5.5 `docs/DOMAIN.md` 斜撐訊息段落補上接觸面未確定的說明；`verification.md` 與 `openspec validate --strict`。
