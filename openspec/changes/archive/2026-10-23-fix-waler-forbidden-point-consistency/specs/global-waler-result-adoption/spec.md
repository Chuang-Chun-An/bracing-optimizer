# 全域圍令來源數值採用 Delta

## 閱讀導航

- **P0 現在必讀（1 項）**：「全域來源不得因合法禁接點數值表示拒絕採用」。
- **P1 實作前閱讀**：[評估 delta](../waler-plan-evaluation/spec.md)「禁接點數值不得在流程間遺失精度」與 [design D1／D5](../../design.md)。
- **P2 需要時再讀**：主 spec「全域結果提交必須具備原子性」「新全域選擇來源須使用明確版本與可轉移引用」。可先跳過材料組合 objective 與無關成果失效案例。

## ADDED Requirements

### Requirement: 全域來源不得因合法禁接點數值表示拒絕採用

對已符合既有合法候選、operation eligibility、adoption guard 與原子採用條件的 Global Waler 結果，系統 SHALL 接受有限整數及浮點禁接點形成的 version 1 來源紀錄；MUST NOT 只因 `3500.0` 不是 int 拒絕採用。來源紀錄與單支結果 context SHALL 保留實際禁接點數值，不補造、取整或重跑 Solver；同 selection 的 provenance 副本 SHALL 仍一致。其他來源格式、版本、UUID、參與者與整數欄位檢查 SHALL 維持。

#### Scenario: 正式 builder 的整數距離浮點表示
- **WHEN** 正式 builder 從 station 4000、兩側角撐 500 產生 `[3500.0, 4000, 4500.0]`，且全域結果符合其餘採用條件
- **THEN** staging 與採用 SHALL 成功，結果 context 與 provenance SHALL 保留相同數值

#### Scenario: 真正小數的合法全域結果
- **WHEN** 合法全域結果的某圍令禁接點包含 4500.25，其他採用條件成立
- **THEN** 系統 SHALL 採用並保留 4500.25，不轉成 4500 或從目前 Project 重建歷史來源

#### Scenario: 非法來源仍在正式提交前拒絕
- **WHEN** 任一選定圍令的禁接點含非有限數值、bool、字串或 null，或同 selection 的來源副本不一致
- **THEN** 系統 SHALL 整次拒絕採用，不留部分更新；正式成果、計算時間、dirty 與 cache SHALL 保留原狀
- **AND** 錯誤 SHALL 可辨識圍令與禁接點欄位，不以材料不足誤述
