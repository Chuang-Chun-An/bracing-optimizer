# single-waler-candidate-selection Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「候選視窗沿用單支支撐的操作」、「只有明確套用才新增一個正式方案」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義單支圍令計算後與單支支撐一致的候選列表、圖塊預覽、明確套用與取消語意，讓使用者先比較最多五個方案，再只把選定的一案加入正式歷史，避免計算完成就自動保存所有候選。

## Requirements

### Requirement: 候選視窗沿用單支支撐的操作

單支圍令 SHALL 使用與現有單支支撐一致的「候選列表、下方單一選中方案圖塊、檢核明細、開始計算／套用選中方案／取消關閉」排列與互動。最多顯示五個現有排序候選，有候選時預選第一列，點列更新圖塊與明細；欄位 SHALL 顯示圍令適用的分數、Gap 與材料順序，明細包含接點、尾端調整塊及問題。不得改成五案全部入庫後再到結果頁挑選。候選不足五個 SHALL 如實顯示，不補重複方案。

#### Scenario: 點選第二個候選
- **WHEN** 計算得到五個圍令候選，使用者點第二列
- **THEN** 下方圖塊及明細 SHALL 顯示第二案，套用按鈕指向同一案，正式勾選不變

#### Scenario: 沒有候選
- **WHEN** 計算未產生方案
- **THEN** SHALL 顯示原有診斷、停用套用，不建立空批次或歷史

### Requirement: 只有明確套用才新增一個正式方案

使用者按「套用選中方案」且通過採用守衛後，系統 SHALL 只保存所選一案，新增一次計算批次並直接勾選，保留同構件舊案，接著啟動統一結果驗證。其餘候選只存在 session。成功套用後 SHALL 關閉視窗，不重複提交同一採用事件。

#### Scenario: 五案選一
- **WHEN** 使用者套用候選 3
- **THEN** 該圍令 SHALL 只新增一個保存方案，來源可辨識候選 3，原方案保留且取消勾選

### Requirement: 預覽與未採用操作不得改正式成果

計算、讀取相同條件記憶、切換候選、取消及關閉 SHALL 不提交方案、批次、勾選、計算時間、dirty 或正式採用 metadata。取消 SHALL 不回滾期間其他合法新 state。背景執行中仍沿既有禁止關閉及合作式取消規則。

#### Scenario: 從記憶查看後取消
- **WHEN** 使用者載入相同條件候選並查看圖塊後取消
- **THEN** 正式方案數、勾選、批次、時間及 dirty SHALL 保持不變

### Requirement: 候選採用須使用仍有效的輸入

候選套用 SHALL 同時通過既有 operation／mutation guard 及目前有效工程 context 比較；不得把歷史方案可保留誤解成過時候選可自動提交。工程／材料條件改變、執行失效或未完成 CAD ACK 阻擋採用時 SHALL 保留目前正式成果並提示原因，不改用另一個候選。

#### Scenario: 計算完成後輸入已變
- **WHEN** 所選候選的有效長度或小數禁接點已不同於計算快照
- **THEN** SHALL 拒絕舊候選套用且不新增批次、方案或正式 cache
