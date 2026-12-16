# 工作清單

## 閱讀導航

- **P0 現在必讀**：各節的第一項與「5. 驗證」。
- **P1 實作前閱讀**：對應的 `design.md` D1–D4。
- **P2 需要時再讀**：findings.md 證據。

## 1. 基準

- [x] 1.1 在 HEAD 匯出乾淨副本，取範例圖辨識快照（Y05 第一層、Y05 第三層、Y1A、第四層、y29），存到 `tmp/fix-review-resume-preservation/baseline/`
- [x] 1.2 記錄 §1.2 五個目標測試目前的失敗輸出

## 2. D1 檢查碼

- [x] 2.1 檢查碼計算可接受「存檔內容視圖」，重開端預設行為不變
- [x] 2.2 `serialize_review_state` 產生存檔後，以存檔視圖重記檢查碼（只限原本已有檢查碼的成果）；存檔輸出不變（以快照確認）
- [x] 2.3 確認暫存階段與重開端驗證的既有檢查碼測試不變
- [x] 2.4 新增測試：辨識後立即暫停重開，成果被沿用；改高程、排除、人工修改或設計設定後，成果被捨棄
- [x] 2.5 新增測試：沿用的成果與同一存檔重新辨識的結果相同（Y1A）
- [x] 2.6 3B 兩個 GUI 測試通過

## 3. D2 來源代碼必須存在

- [x] 3.1 重播存檔採用決策時，拒絕含不存在代碼的來源（design D2）
- [x] 3.2 測試：存檔 row 加上 `FFFF` 時不建立構件並列為待確認（由 4.4 修改後的 loose-line 測試涵蓋，並確認修正前失敗）

## 4. D3 CAD 端點與 D4 測試輸入

- [x] 4.1 `capture_member_manual_override` 依 D3 順序取 CAD 端點
- [x] 4.2 新增或引用測試：斜撐延伸後保存的是使用者端點
- [x] 4.3 split lifecycle、block line suppression（人工工程線）兩個測試通過
- [x] 4.4 依 D4 修改 loose-line 測試的輸入建構，assertion 不變
- [x] 4.5 修改 y29 `test_fourth_asset_without_waler_inserts_keeps_all_existing_results`：角撐以外完全相同；角撐全部以來源權限不完整呈現（proposal In Scope）
- [x] 4.6 跨模型審查（AGENTS §7.4）：涵蓋 D1 檢查碼的保護強度，以及 4.4、4.5 的測試修改；紀錄存在 `tmp/fix-review-resume-preservation/review_N.md`

- [x] 4.7 全套驗證發現：存檔就地更新檢查碼，使已開啟的雙圍令設定視窗基準失效。修正為檢查碼欄位不列入操作證據簽章（`NOT_OPERATION_EVIDENCE`），新增測試；`test_verify_tool` 已知失敗數同步為 2。跨模型審查見 `review_3.md`

## 5. 驗證

- [x] 5.1 focused：本案修改與新增的測試模組，加上檢查碼、人工修改、序列化相關模組
- [x] 5.2 boundary
- [x] 5.3 範例圖快照與基準比較：初次辨識結果完全相同
- [x] 5.4 full `--clean`（`2a73a198`；唯一新失敗經使用者 2026-12-16 決定列為偶發）
- [x] 5.5 從 `docs/KNOWN_FAILING_TESTS.md` §1.2 移除修好的 6 個測試；C 保留並註明另案
- [x] 5.6 寫 `verification.md`，commit
