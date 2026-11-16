# waler-editor-result-mutation Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

### Requirement: 只有確認才提交圍令修改

有效雙圍令 Editor SHALL 以兩支共同排列為一份 draft／target baseline；相同 ordered segments／local joints 從各自目前正式對應起端累加，各自使用 own forbidden points／length 及 Gap，tail adjustment 位於兩支對應尾側。確認以各自 context 重驗後原子覆寫兩支原方案，保留 plan／batch identities、選用及歷史數。Main 正式方向或對應端改變 SHALL 使舊 baseline stale，不鏡射舊結果；當前混向須先修正方向，不能以可保存 invalid draft 繞過 group gate。未分組依以下原契約；伙伴 context 或方案對應失配拒絕半組更新。可處理 invalid draft 仍按原政策保存，不宣稱共同合法。

只有確認目前完整 ordered segments 且以目前工程 context staging 成功、通過 target-scoped stale、相對所編輯方案有實際差異時，SHALL 原子覆寫該方案、保留 plan／batch identity、標人工修改、更新原有時間／dirty／保存投影，不新增歷史或批次。原有勾選保持，其他方案不變。人工編輯明確改配置時可沿原尾端 resolver 產生新完整排列；完整結果驗證則不得偷偷改排列。Editor 的當前單支 draft 評估仍保留，正式組合標待驗證且不自動重驗。可 staging 的 invalid draft 仍可確認保存；無差異 no-op、取消、當下解析失敗或 stale 不得提交先前草稿。

#### Scenario: 確認修改歷史方案
- **WHEN** 使用者確認修改未勾選的 W1 方案 2
- **THEN** SHALL 直接覆寫方案 2、保持未勾選與相同方案數，不影響目前選用的方案 3

#### Scenario: 無關成果更新
- **WHEN** 其他 Waler 或非語意 metadata 更新，但所編輯案的配置與必要 context 未變
- **THEN** SHALL 不因此判 stale，提交仍以目前 state 合併保留無關較新成果

#### Scenario: stale 或改回原案
- **WHEN** target baseline 已變，或改回原完整配置
- **THEN** 前者 SHALL 拒絕、後者 SHALL no-op，均不新增版本、不變造時間或 dirty

#### Scenario: 確認實際變更
- **WHEN** 使用者按下「確認」，且當下完整 ordered segments重新 staging成功、未 stale並與目前 committed plan不同
- **THEN** SHALL 覆寫原 plan、保留 batch／選用、不增加歷史，更新人工來源及修改時間，組合待驗證。

#### Scenario: 確認工程 invalid 的可處理 draft
- **WHEN** 使用者按下「確認」，且當下完整 segments重新 staging成功、未 stale但工程合法性為 invalid
- **THEN** SHALL 可確認覆寫原案為目前單支未通過，保留實際排列供修正，不增版本或自選他案。

#### Scenario: 修改後改回原 segments 再確認
- **WHEN** 使用者在同一 session修改後又改回目前 committed plan的 ordered segments，當下輸入成功 staging且未 stale，並按下「確認」
- **THEN** SHALL 完整配置相同即 no-op，不改人工標記、時間、dirty、歷史數或判定。

#### Scenario: Editor 開啟後正式結果已改變
- **WHEN** 使用者按下「確認」時，該 result identity已移除或改變，或同一 target的 committed ordered segments／必要 recalculation context已不同於 Editor開啟時的 semantic baseline
- **THEN** SHALL target／必要 shared 配置或 context baseline 不同則拒絕舊確認，保持較新正式成果。

#### Scenario: 無關結果或非語意 metadata 改變
- **WHEN** 其他 Waler result、visibility、calculated time或可由 staging重建的衍生欄位在 Editor開啟後改變，但同一 target的 editable configuration與必要 recalculation context仍與 baseline一致
- **THEN** SHALL 不只因無關方案／visibility／時間變化判 stale，合併保留無關較新 state。

#### Scenario: 雙圍令限定行為
- **WHEN** 共同材料順序修改且兩支 staging 成功
- **THEN** 確認 SHALL 一次覆寫兩支、Gap 依各自 context；伙伴歷史對應不唯一時明示拒絕，不依時間／相似排列猜配
