# single-waler-candidate-selection Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

### Requirement: 只有明確套用才新增一個正式方案

有效雙圍令一案 SHALL 為兩支共同候選，任一入口顯示兩支；一次採用事件／批次原子新增並選用兩份實體結果。共同 ordered layout SHALL 從各支目前正式對應起端累加，以各支 own forbidden points／length 評估，tail 在對應尾側、Gap 可不同。Main 正式方向或對應端改變 SHALL 使舊候選 stale，混向依組合 gate 提示修正，不鏡射舊候選或正式 row。未分組者仍依以下單支語意；任何伙伴 stale／staging 失敗不得提交半組，其餘候選仍只在 session。

使用者按「套用選中方案」且通過採用守衛後，系統 SHALL 只保存所選一案，新增一次計算批次並直接勾選，保留同構件舊案，接著啟動統一結果驗證。其餘候選只存在 session。成功套用後 SHALL 關閉視窗，不重複提交同一採用事件。

#### Scenario: 五案選一
- **WHEN** 使用者套用候選 3
- **THEN** 該圍令 SHALL 只新增一個保存方案，來源可辨識候選 3，原方案保留且取消勾選

#### Scenario: 雙圍令限定行為
- **WHEN** 使用者由任一組員套用共同候選 3
- **THEN** 系統 SHALL 同次新增並選用兩份結果，批次只增一次，舊案保留
