# 工作清單

## 閱讀導航

- **P0 現在必讀**：各節第一項與「5. 驗證」。
- **P1 實作前閱讀**：`design.md` D1–D4。
- **P2 需要時再讀**：findings.md C 節。

## 1. 基準

- [x] 1.1 在 HEAD 取範例圖辨識快照（Y05 第一層、Y05 第三層、Y1A、第四層、y29），存到 `tmp/relax-double-waler-pair-corner-brace-blocking/baseline/`
- [x] 1.2 記錄目標測試 `test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` 目前的失敗輸出

## 2. 程式

- [x] 2.1 D1：配對評估入口略過 pending 角撐 trace
- [x] 2.2 D2：contact refresh 不把角撐修補列為待確認連接
- [x] 2.3 D4：匯入資格只看角撐自身錯誤，與有沒有雙圍令無關（新增測試）

## 3. 測試

- [x] 3.1 依 D3 改寫 `test_waler_pair_relationship_errors.py`，逐測試記錄於 `test_changes.md`
- [x] 3.2 新增 spec scenario 對應測試：未知目標角撐、候選含無連接側、修好後成為正式連接
- [x] 3.3 目標測試通過；從 KNOWN_FAILING_TESTS §1.2 移除
- [x] 3.4 跨模型審查（AGENTS §7.4），紀錄在 `tmp/relax-double-waler-pair-corner-brace-blocking/review_N.md`

## 4. 文件

- [x] 4.1 檢查 `docs/DOMAIN.md` 是否提到雙圍令與角撐的關係，有則更新

## 5. 驗證

- [x] 5.1 改後快照與基準比較；差異只限雙圍令與角撐的紅字或配對狀態，並逐項說明
- [x] 5.2 focused：雙圍令、角撐、審查呈現相關模組
- [x] 5.3 boundary
- [x] 5.4 full --clean（`9ab6b7ce`；新失敗經使用者 2026-12-16 決定列為偶發）
- [x] 5.5 撰寫 `verification.md` 並 commit
