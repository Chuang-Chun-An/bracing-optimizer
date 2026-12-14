# Tasks：角撐成對圖塊的來源檢查

## 閱讀導航

- **P0 現在必讀**：本節「目前狀態」與第 1、2 節。
- **P1 實作前閱讀**：`design.md`「判定規則」；delta spec 的三個新 Scenario。
- **P2 需要時再讀**：第 4 節的比對方式；`tmp/corner_brace_pair_insert_20261214/` 的探測腳本。
- **可先跳過**：第 5 節（收尾），做到時再讀。

**目前狀態**：9/13。實作與四圖比對完成（`tmp/corner_brace_pair_insert_20261214/compare_report.txt`）；剩 4.2、4.3 回歸與收尾。

## 1. 基線

- [x] 1.1 在目前 HEAD 存下四份範例圖的匯入結果快照（design「驗證方式」列的欄位），放在 `tmp/corner_brace_pair_insert_20261214/baseline/`。
  - 驗收：y29 有 35 個 `MULTIPLE_MODELS_FROM_ONE_SOURCE`；其他三份為 0。

## 2. 測試先行

- [x] 2.1 新增合成測試：中間有 4 條未通過准入的水平線的成對圖塊。
  - 驗收：修正前報此錯誤；兩支角撐唯一。
- [x] 2.2 新增合成測試：兩支角撐互相碰到（沿用 `test_corner_brace_pair_uses_original_axis_member_intersections` 的幾何）。
  - 驗收：修正前報此錯誤。
- [x] 2.3 新增反例測試：
  - 多一個未對應候選的 admitted 本體；
  - 兩候選對同一本體；
  - 兩本體共用原來源線；
  - Ownership 阻擋。
  - 驗收：修正前、後都報此錯誤。
- [x] 2.4 新增 y29 `JIB40-2`（`16A269`）測試：不報此錯誤，且兩支角撐的位置、長度與連接和基線相同。
- [x] 2.5 `tests/test_dxf_input.py` 的 `test_corner_brace_pair_uses_original_axis_member_intersections`：只把辨識方式標籤預期值改為 `corner_brace_visible_body_length`（使用者 2026-12-14 同意），其他 assertion 不動。

## 3. 實作

- [x] 3.1 在 `dxf_import/corner_brace_activation.py` 的 `independent_source_models` 加入「完整來源共同處理」分支（design「判定規則」第 2 步），原已證明單位路徑與模板分支不變。
- [x] 3.2 跑第 2 節的測試，以及 `test_corner_brace_source_models`、`test_corner_brace_independent_template_activation`、`test_double_waler_sources`、`test_dxf_review_items`。
  - 驗收：全部通過。

## 4. 回歸

- [x] 4.1 四份範例圖與基線逐欄比對。
  - 驗收：只有 y29 少 35 個 `MULTIPLE_MODELS_FROM_ONE_SOURCE`，其餘完全相等。
  - 不符時停下來回報，不調整判定規則去配合。
- [ ] 4.2 角撐相關測試模組（`tests/test_*corner_brace*.py`、`test_dxf_input`、`test_dxf_bim_block_recognition`）平行執行（6–7 workers）。
  - 驗收：只剩 `docs/KNOWN_FAILING_TESTS.md` 列出的失敗。
- [ ] 4.3 乾淨取出目錄跑全套平行測試。
  - 驗收：沒有不在已知清單上的新失敗。

## 5. 收尾

- [ ] 5.1 更新 `docs/KNOWN_FAILING_TESTS.md`：
  - 移除 `test_corner_brace_pair_uses_original_axis_member_intersections`，註明解決的提交。
  - 把 §1.1 剩下的 3 個測試改標為下一案「圍令判斷不明確時的提示文字」負責。
- [ ] 5.2 寫 `verification.md`：對照 spec 三個新 Scenario 與 4.1 的比對結果。
