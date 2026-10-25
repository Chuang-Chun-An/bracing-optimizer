# Spec Delta

## 閱讀導航

- **必讀**：「Support Editor no-op 不得修改正式 Project result state」與「Support 人工修改只在確認後提交」；定義確認、取消與正式成果邊界。
- **條件式閱讀**：「No-op 判定必須涵蓋 shared-layout group」；只有實作或測試雙路／共用配置同步時需要細讀。
- **可先跳過**：主規格中未出現在本 delta 的工程檢核細節仍維持不變；圍令行為另見 `../waler-editor-result-mutation/spec.md`。

## MODIFIED Requirements

### Requirement: Support Editor no-op 不得修改正式 Project result state

當確認當下的完整 ordered piece layout 可依既有規則成功 staging、通過 stale check，且經既有正規化後與目前 committed Support result 中所有受影響構件的 layout 相同時，系統 SHALL 將確認操作視為 no-op。No-op、取消與視窗關閉 MUST 保留目前 committed Support solution、result metadata、`last_calculated_time`、persisted result projection、Project dirty flag 與 dirty reason，且 MUST NOT 觸發正式 Results Tree／Preview mutation refresh。

#### Scenario: 開啟 Editor 後直接關閉
- **WHEN** 使用者開啟 Support Editor，未修改任何 piece，並以「取消」按鈕或視窗關閉動作離開
- **THEN** committed Support solution、result metadata、calculated time 與 Project dirty state 全部維持開啟前的值

#### Scenario: 開啟 Editor 後保持原值
- **WHEN** Editor 初始化目前 piece layout 及狀態摘要，但 session draft 經正規化後仍與 committed result 相同
- **THEN** 系統可更新 Editor 內的唯讀顯示，但不得採用新的 staged solution、更新正式結果時間或觸發正式結果畫面 refresh

#### Scenario: 修改後取消
- **WHEN** 使用者已在 Editor 內形成一個或多個暫存方案，之後按「取消」或關閉視窗
- **THEN** 系統丟棄 Editor draft，Editor本身不得修改目前 committed Support result、calculated time、persisted result projection、dirty state、Results Tree或 Preview，也不得回滾期間由其他正式流程提交的較新 state

#### Scenario: 欄位確認為相同值
- **WHEN** 使用者確認當下的完整輸入成功 staging，且正規化 layout 與目前 committed result 相同
- **THEN** 系統將該操作視為 no-op，不採用新的 solution、不更新時間或 dirty，也不刷新正式結果畫面

#### Scenario: Project 原本已經 dirty
- **WHEN** Support Editor 被取消或確認結果為 no-op，而 Project 在開啟 Editor 前已是 dirty
- **THEN** 系統保留既有 dirty flag 與 dirty reason，不得清除或改寫成 Support result change

### Requirement: No-op 判定必須涵蓋 shared-layout group

當被編輯的 Support 屬於 shared-layout group 時，該 group 依目前正式 Domain／Application contract SHALL 代表雙路支撐且恰好包含兩支 Support。系統 MUST 以該次確認會同步影響的這兩支 members之目前 committed ordered piece layout判定是否有實際變更。只有兩支 member均已具有相同的正規化 layout時才是 no-op；任一 member不同時 SHALL 視為待確認的實際修改，但確認前 MUST NOT 更新任何 member的正式結果。本 requirement不建立任意多支 Support group的新契約。

#### Scenario: Shared group 全部已是相同 layout
- **WHEN** 使用者確認的正規化 piece layout 與 shared-layout group 內每一支受影響 Support 的 committed layout 相同
- **THEN** 系統回報 no-op，且不採用、不更新時間或 dirty

#### Scenario: Shared group 仍有 member 不同
- **WHEN** 目標 Support 的 layout 相同，但 shared-layout group 內至少一支會被同步的 Support 仍與確認的 layout 不同
- **THEN** 系統在確認時將操作視為實際修改，並沿用既有 shared-layout group 同步範圍一次採用 staged solution

## ADDED Requirements

### Requirement: Support 人工修改只在確認後提交

Support Editor SHALL 將新增、刪除、移動、類型與長度修改保存在 Editor session draft，並以既有 Application 規則重算 draft 的方案、工程檢查與全域分析。只有使用者按下「確認」，且確認當下的完整輸入重新 staging成功、通過 target-scoped stale check並相對目前 committed result有實際差異時，系統 MUST 將該次 staged outcome一次採用為正式結果。最近一次 successful draft MAY 保留供 Editor顯示與繼續修正，但 MUST NOT在目前完整輸入無法解析或 staging失敗時作為 fallback提交來源。確認前正式 `ProjectResultModel` 及其所有 projection MUST 保持不變。

#### Scenario: 修改時只更新 Editor draft
- **WHEN** 使用者在 Support Editor 新增、刪除、移動 piece，或修改 piece 類型／長度
- **THEN** Editor 更新表格、狀態與摘要，但正式 result、calculated time、persisted projection、dirty state、Results Tree 與主 Preview 均不變

#### Scenario: 確認有效或工程 invalid 的目前輸入
- **WHEN** 使用者按下「確認」，且當下完整輸入可依既有規則重新 staging、未 stale並相對目前 committed result有實際差異
- **THEN** 系統一次採用該次 staged Support solution、更新 calculated time 與 persisted result metadata、設定 Project dirty，並刷新 Results Tree 與 Preview；工程檢查為 invalid 的 staged result 仍依既有行為正式保留供後續修正

#### Scenario: 暫存修改後改回開啟時的 layout
- **WHEN** 使用者在同一 Editor session先修改 layout、之後改回目前 committed layout，當下輸入成功 staging且未 stale，再按下「確認」
- **THEN** 系統將確認視為 no-op，關閉 Editor 且不修改正式成果

#### Scenario: 某次輸入無法 staging
- **WHEN** 某次 piece 輸入無法正規化或 staging 發生驗證錯誤
- **THEN** 系統顯示錯誤、不修改正式成果，且 MUST NOT 以該失敗輸入取代最近一次成功建立的 Editor draft

#### Scenario: 目前完整輸入無效時按確認
- **WHEN** Editor 保有一份先前 successful draft，但使用者按下「確認」時的目前完整輸入無法解析、無法通過既有輸入限制或 staging失敗
- **THEN** 系統拒絕確認、保持 Editor開啟、不修改任何正式成果，且不得改為提交先前 successful draft

#### Scenario: Editor 開啟後正式結果已改變
- **WHEN** 使用者按下「確認」時，target Support，或 target所屬雙路 shared-layout group中任一會被同步的 member，其 identity、group membership或正規化 ordered piece layout已不同於 Editor開啟時的 baseline
- **THEN** 系統拒絕提交舊 draft、保留目前較新的正式結果，並提示使用者重新開啟 Editor

#### Scenario: 無關 Support 在 Editor 開啟後改變
- **WHEN** 同一 Zoning中不屬於此次 target或雙路 shared-layout group的其他 Support在 Editor開啟後改變，但此次會被同步的 members仍與 baseline一致
- **THEN** 系統不得只因無關 Support改變而判定 stale；確認成功時 MUST以目前 committed solution重新 staging，使無關 Support的較新結果保持不變

## REMOVED Requirements

### Requirement: 實際 Support 修改維持 immediate commit 行為

**Reason**: 每次表格操作立即改寫正式成果，無法讓使用者安全試排後取消，與本次確認後提交的產品需求衝突。

**Migration**: 既有重算、工程 invalid result 可保存、metadata／dirty／畫面刷新行為移至「Support 人工修改只在確認後提交」，並以「確認」作為唯一 commit boundary。
