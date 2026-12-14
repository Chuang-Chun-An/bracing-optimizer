# Tasks：保留具體連接原因與重新連接一致

## 閱讀導航

- **P0 現在必讀**：本節「目前狀態」與第 1 節。
- **P1 實作前閱讀**：`design.md`「訊息保留規則」「重新連接規則」；delta spec 兩個 Requirement。
- **P2 需要時再讀**：第 4 節比對方式。
- **可先跳過**：第 5 節收尾。

**目前狀態**：12/12。全部完成，見 [verification.md](verification.md)。

## 1. 基線

- [x] 1.1 存下四份範例圖的兩種基線，放在 `tmp/waler_ambiguity_message_20261214/baseline/`：
  - 直接匯入結果；
  - 再跑 `revalidate_elevation_relations(reconnect=True)` 後的結果（支撐／斜撐連接與連接訊息）。

## 2. 訊息保留

- [x] 2.1 新增測試：
  - 支撐等距、斜撐一端：重新驗證後保留具體原因，沒有重複的籠統訊息；
  - 連接被撤回的構件：改用新訊息；
  - 斜撐無圍令：仍為 `BRACE_NOT_CONNECTED`。
- [x] 2.2 實作 `elevation_relations.revalidate_elevation_relations` 的訊息保留（design「訊息保留規則」）。
- [x] 2.3 跑三個已知失敗測試與 `test_dxf_elevation_relations`。
  - 驗收：通過。

## 3. 重新連接一致

- [x] 3.1 新增測試：
  - (5,5)、(5,8)、(5,30)：初次與 `reconnect=True` 都不接、皆為 error；
  - (5,31)：接較近者、無歧義訊息；
  - 預設參數時，`connect_components_to_walers` 行為不變。
- [x] 3.2 實作 `ambiguous_strut_terminals` 參數。在 `revalidate_elevation_relations(reconnect=True)` 與 `apply_candidate_point_selection` 啟用。
- [x] 3.3 新增 `apply_candidate_point_selection` 路徑的測試。
- [x] 3.4 改正 `waler_contact_face.py` 初次辨識「採用距離較近者」的文字。檢查引用此文字的測試；舊存檔顯示用的測試不改。

## 4. 回歸

- [x] 4.1 四份範例圖直接匯入比對：構件逐欄相同，列出所有連接訊息的變化。
- [x] 4.2 四份範例圖重新連接比對：列出連接改變的支撐端點。
  - 若有改變，先停下回報使用者，不自行接受。
- [x] 4.3 相關模組（`test_dxf_elevation*`、`test_dxf_review*`、`test_dxf_input`、`test_dxf_bim_block_recognition`、`test_double_waler*`、`test_dxf_waler_contact_face_recognition`、`test_dxf_brace_waler_extension`、`test_waler_pair_permissions`、`test_dxf_manual_double_support`、`test_dxf_source_exclusion`、`test_dxf_waler_engineering_line_repair`）平行執行；然後在乾淨目錄跑全套。
  - 驗收：沒有不在已知清單上的新失敗。

## 5. 收尾

- [x] 5.1 更新 `docs/KNOWN_FAILING_TESTS.md`：移除 §1.1 的 3 個測試並註明提交；寫 `verification.md`。
