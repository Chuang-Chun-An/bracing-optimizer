# 驗證報告：保留具體連接原因與重新連接一致

## 閱讀導航

- **P0 現在必讀**：「結論」與「四份範例圖比對」。
- **P1 需要時再讀**：「Scenario 對照」「全套測試」。
- **可先跳過**：「實作中的設計調整」。

## 結論

- 12/12 tasks 完成。修正提交：`e7430455`。
- 已知失敗清單 §1.1 剩下的 3 個測試通過，已移出清單。
- 四份範例圖的構件與重新連接結果都沒有改變；唯一的差異是 y29 11 支斜撐的訊息改正。
- 全套測試在乾淨取出目錄沒有新的失敗。

## 四份範例圖比對（task 4.1、4.2）

| 範例圖 | 直接匯入 | 改高程重新連接（`reconnect=True`） |
|---|---|---|
| y29第一層 | 11 則 `BRACE_NOT_CONNECTED`「兩端皆未連接」改為 `BRACE_ONE_END_NOT_CONNECTED`「斜撐僅一端唯一連接圍令，整支斜撐維持未解析」；其餘欄位相同 | 連接與訊息相同 |
| Y1A | 完全相同 | 完全相同 |
| Y05 第一層 | 完全相同 | 完全相同 |
| Y05 第三層 | 完全相同 | 完全相同 |

- 這 11 支斜撐，正是角撐新核心上線前（`ef20a1af`）回報「僅一端」的同一批。
- 四份圖都沒有支撐端點因新的重新連接規則而失去連接，所以不需要停下來回報。

證據：`tmp/waler_ambiguity_message_20261214/compare_report.txt`。

## Scenario 對照

| Requirement／Scenario | 測試 |
|---|---|
| 支撐端點離兩支圍令一樣近 | `test_waler_connection_ambiguity_messages.RevalidationKeepsSpecificReasonsTests.test_equal_distance_strut_keeps_ambiguity_without_generic_duplicate`；`test_dxf_input.test_numerically_equal_waler_relations_block_connection` |
| 斜撐只有一端唯一連接 | `test_one_ended_brace_keeps_one_end_reason`；`test_dxf_bim_block_recognition` 兩個 BRACE_ONE_END 測試 |
| 連接結果已改變時不沿用舊原因 | `test_changed_or_unexplained_connections_use_regenerated_messages` |
| 改高程後距離完全相同／差在判定值內 | `ReconnectionMatchesRecognitionTests.test_terminals_within_delta_stay_unconnected_after_reconnect`（(5,5)、(5,8)、(5,30)） |
| 距離差超過判定值仍接較近者 | `test_terminal_beyond_delta_connects_nearest_without_ambiguity`（(5,31)） |
| 手動選取候選點後重新連接 | `test_candidate_point_selection_reconnects_with_recognition_policy` |
| 試算路徑維持原行為 | `test_default_connector_keeps_adopt_nearest_behavior` |

## 實作中的設計調整

- 正式重新連接時，若一支支撐的每個未連接端點都已有歧義 error，就不再產生籠統的「僅一端／兩端皆未連接」。
  - 這樣與辨識當下的訊息組合相同，也符合「不重複表達同一原因」。
  - 已同步更新 `design.md`。

## 全套測試（task 4.3）

- 乾淨取出目錄：315 模組、4634 個測試，7 workers，2703 秒。
- 失敗都在 `docs/KNOWN_FAILING_TESTS.md` 上。
- 另有 1 個 GUI 測試在平行負載下辨識逾時；單獨執行整個模組通過，已列入 §1.3：
  - `test_member_design_preview_gui.test_y1a_real_source_outlines_labels_hits_and_unset_values`
- 跳過 54 個，與前一案相同（§2 的 43 個加上 §3 的 11 個）。

## 已知限制

- 保留下來的辨識當下訊息不含構件編號（例如沒有「B12」前綴）。審查畫面仍以來源 handle 對應構件。
- 只用於試算的連接檢查（設計分區可修復判斷、托梁關係顯示、高程連接評估）仍採舊規則，依決定不在本案範圍。
- 舊存檔中已保存的「採用距離較近的 W1」訊息不改寫。
