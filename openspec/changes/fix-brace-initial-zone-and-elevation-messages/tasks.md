# Tasks：斜撐取得初始分區高程，並說明高程造成的未連接

## 實作前閱讀

- 第 1 組前：proposal「現況與目標」；design D1；spec「連接失敗的可靠斜撐仍須加入初始分區」。
- 第 2 組前：design D2；spec「斜撐端點只因高程不能相接時必須說明高程原因」。
- 第 3 組前：design D3。

## 1. 初始化納入未解斜撐

- [x] 1.1 修改 `initialize_design_settings`：`selection_source` 為 `auto` 或 `unresolved` 才可指派。驗證：新增測試，未解斜撐加入 0 mm 區；人工來源斜撐不指派；既有歸屬不變。
- [x] 1.2 focused：`test_waler_candidate_initial_design` 及初始設定相關模組，結束碼 0。

## 2. 高程加註

- [x] 2.1 新增共用判斷函式（design D2），並在辨識路徑與 `connect_components_to_walers` 斜撐分支使用。驗證：合成測試涵蓋兩端高程不同、一端同高程一端不同、不分高程仍無圍令、不分高程仍競爭四種情況；代碼與嚴重度不變。
- [x] 2.2 確認保留訊息（`_retain_specific_connection_reasons`）帶著加註；測試重新驗證（不重新連接）後加註不變。
- [x] 2.3 改高程後相接測試：斜撐改到圍令同高程後重新連接，相接且無加註。
- [x] 2.4 focused：`test_dxf_elevation_relations`、`test_dxf_member_elevations` 與連接訊息相關模組，結束碼 0。若既有 assertion 比對完整訊息文字而需修改，依 AGENTS §7.2 Level 2 處理。

## 3. 路徑一致性與範例圖

- [x] 3.1 找出 y29 辨識與重新連接不一致的斜撐，依 design D3 處理；新增 y29 回歸測試（辨識後與重新連接後每支斜撐的加註相同；連接與代碼除 design D3 記載的 B21 外相同）。
- [x] 3.2 範例圖前後比較：y29 只出現預期差異（斜撐高程 0、少 1 則缺高程錯誤、加註）；Y05 第一層、Y05 第三層、Y1A、第四層連接結果不變，列出任何訊息差異。

## 4. 驗證與文件

- [x] 4.1 boundary 驗證，結束碼 0。
- [ ] 4.2 full --clean 驗證，結束碼 0。
- [ ] 4.3 跨模型審查（Codex，read-only），紀錄 `tmp/fix-brace-initial-zone-and-elevation-messages/review_N.md`。
- [ ] 4.4 `verification.md`。
- [x] 4.5 `docs/DOMAIN.md` 高程與連接段落補上斜撐高程加註；若無對應段落，在 verification.md 註明。
- [ ] 4.6 OpenSpec 實作驗證，無 CRITICAL。
