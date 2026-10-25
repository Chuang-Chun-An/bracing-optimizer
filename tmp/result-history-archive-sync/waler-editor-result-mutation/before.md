# waler-editor-result-mutation Specification

## 閱讀導航

- **必讀**：「圍令編輯使用隔離的暫存草稿」、「只有確認才提交圍令修改」、「取消與視窗關閉捨棄圍令草稿」與「圍令編輯基準須辨識禁接點實際數值改變」。
- **條件式閱讀**：「草稿錯誤不得破壞可確認狀態」；實作或測試輸入錯誤與 recalculation failure 時需要細讀。
- **可先跳過**：評分與工程合法性計算維持既有規格；Support 行為另見 `../support-editor-result-mutation/spec.md`。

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

只有使用者按下「確認」時，系統 SHALL 取得 Editor當下的完整 ordered segments，並以目前 committed Waler result重新 staging。只有該次 staging成功、通過 target-scoped stale check且相對目前 committed plan存在實際差異時，系統 MUST一次採用該次 staged outcome、標記 `manual_modified`、更新 calculated time與 persisted result metadata、設定 Project dirty，並刷新 Results Tree與 Preview；沒有差異時 MUST視為 no-op。系統 MUST NOT以先前 successful draft取代無法成功 staging的目前輸入。

#### Scenario: 確認實際變更
- **WHEN** 使用者按下「確認」，且當下完整 ordered segments重新 staging成功、未 stale並與目前 committed plan不同
- **THEN** 系統一次提交該次 staged outcome，將成果標示為已人工修改，更新正式 metadata 與 dirty state，刷新 Results Tree 與 Preview，然後關閉 Editor

#### Scenario: 確認工程 invalid 的可處理 draft
- **WHEN** 使用者按下「確認」，且當下完整 segments重新 staging成功、未 stale但工程合法性為 invalid
- **THEN** 系統仍沿用既有人工編輯行為正式保存該次 staged invalid result，供使用者後續修正

#### Scenario: 修改後改回原 segments 再確認
- **WHEN** 使用者在同一 session修改後又改回目前 committed plan的 ordered segments，當下輸入成功 staging且未 stale，並按下「確認」
- **THEN** 系統將操作視為 no-op，不更新 `manual_modified`、時間、dirty state 或正式畫面

#### Scenario: Editor 開啟後正式結果已改變
- **WHEN** 使用者按下「確認」時，該 result identity已移除或改變，或同一 target的 committed ordered segments／必要 recalculation context已不同於 Editor開啟時的 semantic baseline
- **THEN** 系統拒絕提交舊 draft、保留目前較新的正式結果，並提示使用者重新開啟 Editor

#### Scenario: 無關結果或非語意 metadata 改變
- **WHEN** 其他 Waler result、visibility、calculated time或可由 staging重建的衍生欄位在 Editor開啟後改變，但同一 target的 editable configuration與必要 recalculation context仍與 baseline一致
- **THEN** 系統不得只因這些變動而判定 stale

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
