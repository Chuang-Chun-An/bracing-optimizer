# Tasks：角撐辨識熱點改寫加速

## 閱讀導航

- **P0 現在必讀**：第 1、5 節（基準與驗收）。
- **P1 實作前閱讀**：第 2–4 節，對照 `design.md` W1–W4。
- **P2 需要時再讀**：`design.md`「調查紀錄」。
- **可先跳過**：無。

## 1. 基準

- [ ] 1.1 記錄改寫前的 commit。以該 commit 建 worktree，產生 `assets/sample_dxf/` 全部 5 份範例圖的完整辨識輸出快照（第四層只讀取）。比對腳本放在 `tmp/y05_init_speedup_20261214/`。
- [ ] 1.2 執行角撐相關測試模組，記錄改寫前的通過與失敗清單。

## 2. 差異測試

- [ ] 2.1 新增 `tests/test_corner_brace_hot_path_equivalence.py`。
  - 複製 W1–W4 四個函式改寫前的參考寫法。
  - 加入合成輸入：重疊、反向重複、遠離、精度邊界、margin 邊界、平行與垂直線、端點相接。
  - 加入竄改情境。
  - 加入固定種子的隨機案例（數千組），混合重疊、相接、邊界 ± 微小值、極遠、極短與大座標。
- [ ] 2.2 在改寫前的程式上執行，確認參考寫法與現行寫法相同；作為後續的對照基準。

## 3. 改寫 W1–W3

- [ ] 3.1 W1：`_audit_tolerant_support` 預先計算每條支撐的範圍 ± EPS，`possible` 改查表；判斷式不變。
- [ ] 3.2 W2：`_immutable_scope_value` 加入純量 frozenset 與確切型別的欄位名稱表；子類別走原路徑。
- [ ] 3.3 W3：`_check_immutable.check` 先判斷純量與 None；`fields(record)` 改用確切型別的欄位名稱表。
- [ ] 3.4 執行差異測試與 `test_corner_brace_support_audit` 等相關模組。

## 4. 改寫 W4

- [ ] 4.1 新增具名常數 `_JUNCTION_PREFILTER_MARGIN_MM = 1.0`。`build_finite_source_graph` 的兩兩交點與節點切分加入範圍框預篩。
- [ ] 4.2 執行差異測試、`test_corner_brace_junction_reuse`、`test_dxf_corner_brace_end_plate_ownership` 等端板相關模組。

## 5. 驗收

- [ ] 5.1 5 份範例圖完整比對，改寫後輸出與 1.1 快照逐項相同。
- [ ] 5.2 計時：5 份範例圖都量，改前、改後各 3 次，在新程序中 ABABAB 交替，取中位數。結果寫入本節。通過條件：Y05 第三層加速，任何一份都不慢超過 5%。
- [ ] 5.2a 檢查改寫程式沒有依圖名、圖塊名、構件數或座標範圍分支；新常數有推導依據的註解。
- [ ] 5.3 角撐相關模組平行執行（6–7 workers），失敗清單與 1.2 相同。
- [ ] 5.4 在乾淨 worktree 執行全套測試，只允許已知失敗與已登錄的 GUI flaky。
- [ ] 5.5 若加速低於 5%，依 proposal 的重新評估條件回報使用者，不擴大範圍。
