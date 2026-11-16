# waler-editor-result-mutation Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「圍令編輯使用隔離的暫存草稿」、「只有確認才提交圍令修改」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。 雙圍令分支另讀[雙圍令主規格](../double-waler-shared-layout/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義圍令人工方案編輯的暫存、確認與取消契約，使使用者能先試排並查看檢核結果，只有明確確認才改寫正式 Project result。

## Requirements

### Requirement: 圍令編輯使用隔離的暫存草稿

Waler Editor SHALL 以開啟時的 committed Waler result 建立 session draft。新增、刪除、移動或更換料長 MUST 只重算並更新該 draft 的 segments、joints、合法性、庫存訊息與 score；確認前 MUST NOT 修改正式 result、`manual_modified`、`last_calculated_time`、persisted result projection、Project dirty state、Results Tree 或主 Preview。

#### Scenario: 在 Editor 中試排圍令
- **WHEN** 使用者新增、刪除、移動鋼材或更換料長
- **THEN** Editor 表格、狀態與摘要顯示最新成功重算的 draft，但主畫面與正式成果維持開啟 Editor 前的內容

#### Scenario: 開啟後沒有修改
- **WHEN** 使用者只開啟 Waler Editor 並查看目前方案
- **THEN** 系統不修改任何正式 result state 或 dirty metadata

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

### Requirement: 取消與視窗關閉捨棄圍令草稿

Waler Editor SHALL 提供「取消」操作取代原「關閉」，且視窗右上角關閉 MUST 使用相同 discard semantics。Discard MUST丟棄整個 session draft，且 Editor本身 MUST NOT修改目前 committed Waler result或 Project state，也 MUST NOT回滾 Editor開啟期間由其他正式流程提交的較新 state。若期間沒有其他正式 mutation，結果即維持 Editor開啟前內容。

#### Scenario: 修改後按取消
- **WHEN** 使用者已產生與原方案不同的 draft，之後按下「取消」
- **THEN** Editor關閉，Editor本身不修改目前 result、`manual_modified`、calculated time、persisted projection、dirty state、Results Tree或 Preview，且不回滾期間由其他正式流程提交的較新 state

#### Scenario: 修改後關閉視窗
- **WHEN** 使用者已產生與原方案不同的 draft，之後按視窗右上角關閉
- **THEN** 系統執行與「取消」相同的 discard 行為，不提交 draft

#### Scenario: Project 原本已經 dirty
- **WHEN** Waler Editor 被取消，而 Project 在開啟 Editor 前已是 dirty
- **THEN** 系統保留既有 dirty flag 與 dirty reason，不得清除或改寫成 Waler result change

### Requirement: 草稿錯誤不得破壞可確認狀態

當某次輸入無法解析、無法通過既有輸入限制或重算失敗時，系統 MUST拒絕該次 draft更新並顯示錯誤，且 MUST NOT修改正式成果或覆蓋最近一次成功重算的 draft。最近一次 successful draft只可供 Editor顯示摘要與繼續修正，MUST NOT成為確認目前無效輸入時的 fallback提交來源。

#### Scenario: 輸入不存在於可用庫存的料長
- **WHEN** 使用者輸入不符合既有可用庫存料長限制的值
- **THEN** 系統拒絕該次輸入，正式成果與最近一次成功 draft 均保持不變

#### Scenario: 目前完整輸入無效時按確認
- **WHEN** Editor保有一份先前 successful draft，但使用者按下「確認」時的目前完整 segments無法解析、無法通過既有輸入限制或 staging失敗
- **THEN** 系統拒絕確認、保持 Editor開啟、不修改任何正式成果，且不得改為提交先前 successful draft

#### Scenario: 重算發生錯誤後取消
- **WHEN** 某次 draft 重算失敗，之後使用者按下「取消」
- **THEN** 系統丟棄 session draft，Editor本身不修改或回滾目前任何正式 state

### Requirement: 圍令編輯基準須辨識禁接點實際數值改變

Waler Editor 判斷同一 target 的必要 recalculation context 是否與開啟時一致時，SHALL 比較禁接點的實際數值，MUST NOT 因 round、int 或顯示格式化忽略小數差異。5700 與 5700.0 SHALL 視為同值。此比較 SHALL 沿用既有 target identity、segments、其他 context、模態及 stale 保護；MUST NOT 為證明小數差異而允許原本被阻擋的並行工程修改，也不得因無關 visibility／時間變更而新增 stale。

#### Scenario: 禁接點小數變更使舊基準失配
- **WHEN** 開啟 Editor 時 target 的禁接點為 `[3500.0, 4000, 5700.0]`，確認邊界看到同 target 的禁接點已變成 `[3500.0, 4000, 5700.4]`
- **THEN** 基準比較 SHALL 不相符，提交 SHALL 拒絕舊草稿並要求重新開啟 Editor
- **AND** SHALL 保留較新正式成果、visibility、時間與 dirty，不以舊草稿覆寫

#### Scenario: 只有等值數字表示差異
- **WHEN** 同 target 的禁接點只有 5700 與 5700.0 的表示差異，其他必要條件完全相同
- **THEN** 基準 SHALL 相符，不新增 stale；確認仍須符合既有 staging／adoption 條件

#### Scenario: 既有 no-op 與無關變更維持
- **WHEN** 其他成果、visibility、計算時間或可重建衍生欄位改變，但 target 的 segments 與完整必要 context 未變
- **THEN** 系統 SHALL 沿既有條件允許確認或 no-op，不只因無關 metadata 變更拒絕
