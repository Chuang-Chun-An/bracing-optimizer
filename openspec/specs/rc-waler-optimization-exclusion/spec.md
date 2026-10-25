# RC Waler Optimization Exclusion Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「RC Waler 必須保留為正式工程構件但排除於 Waler 最佳化」、「Single Waler workflow 不得計算 RC Waler」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義 RC 圍令在正式 Project 與 Support 工程關係中持續有效，但不進入鋼圍令材料配置最佳化，並確保材料類型切換不會沿用已失效的 Solver 成果。

## Requirements

### Requirement: RC Waler 必須保留為正式工程構件但排除於 Waler 最佳化
當 Waler 的正式 `material_spec` 經去除前後空白並忽略大小寫後等於 `RC`，系統 MUST 將其視為 RC Waler。RC Waler MUST 保留於 Project 工程資料、幾何、構件連接關係及 Support Solver 所需的 Waler 類型判定，但 MUST NOT 成為 Waler 材料配置最佳化的對象。任何非 RC Waler SHALL 繼續進入既有 validation、材料／庫存檢查與求解流程；系統不得因其不是 RC 就逕行宣告為有效 Steel Waler。

#### Scenario: RC Waler 仍供 Support Solver 使用
- **WHEN** Strut 的任一端連接 material spec 為 RC 的 Waler
- **THEN** Support Solver input MUST 保留該 Waler 的 RC 類型
- **AND** 既有 RC／Steel 接觸面工程規則 MUST 繼續適用

#### Scenario: RC 判定正規化
- **WHEN** Waler 的 `material_spec` 只在大小寫或前後空白上與 `RC` 不同
- **THEN** 系統 MUST 將該 Waler 視為 RC 並排除於 Waler 最佳化

#### Scenario: 非 RC Waler 沿用既有行為
- **WHEN** Waler 的 `material_spec` 不是 RC
- **THEN** 系統 SHALL 依既有 validation、材料、庫存、候選、搜尋、評分與結果採用規則處理該 Waler
- **AND** blank、unknown 或自訂規格 MUST NOT 僅因不是 RC 而被重新分類為 Steel

### Requirement: Single Waler workflow 不得計算 RC Waler
Single Waler workflow MUST 僅允許 eligible non-RC Waler 進入選擇與求解範圍。RC Waler MUST NOT 被送入 Single Waler optimization use case、Solver Dialog 或背景 worker。Eligibility 只代表未被 RC exclusion 排除，不取代既有資料與材料合法性檢查。

#### Scenario: 混合 RC 與 Steel Waler
- **WHEN** Project 同時包含 RC 與 Steel Waler，且使用者啟動 Single Waler Solver
- **THEN** 可供本次 Single Waler 求解選擇的集合 MUST 僅包含 non-RC Waler
- **AND** non-RC Waler 的既有 validation 與求解流程保持不變

#### Scenario: Project 沒有可最佳化的 Steel Waler
- **WHEN** Project 僅有 RC Waler，且使用者啟動 Single Waler Solver
- **THEN** 系統 MUST 告知沒有可進行材料配置的 non-RC Waler
- **AND** MUST NOT 開啟 Solver Dialog 或啟動 worker
- **AND** 既有 Project results 與 operation state MUST 保持不變

### Requirement: Global Waler workflow 必須排除 RC Waler

Global Waler SHALL 在前置材料檢查、local candidates 與 global selection 前排除 RC；無 eligible non-RC 時告知並不開 worker。成功採用 SHALL 只對本次 non-RC 新增方案與勾選，不清除任何 RC 構件歷史；RC 的舊鋼方案可保留但目前適用性由結果驗證回報，不重新送入 Waler 搜尋。新方案不覆寫人工歷史，故不作破壞性覆蓋確認。提交前失敗全保留，UI 失敗不撤銷新批次。

#### Scenario: Steel 與 RC 混合
- **WHEN** 全域成功計算 eligible Steel，Project 另有 RC 及其舊鋼歷史
- **THEN** SHALL 新增及勾選 Steel 新案，RC 歷史／勾選保留，驗證回報 RC 配置適用性，不執行 RC local search

#### Scenario: 混合 RC 與 Steel Waler 的全域求解
- **WHEN** Project 同時包含 RC 與 Steel Waler，且使用者啟動 Global Waler Solver
- **THEN** SHALL 只搜 non-RC，新增 Steel 批次並勾選，RC 舊方案及原選用保留，下一次統一驗證報適用性。

#### Scenario: 人工成果覆蓋確認只涵蓋 Steel Waler
- **WHEN** RC Waler 與 Steel Waler 都存在人工修改成果
- **THEN** SHALL 不再作破壞性覆蓋確認，因新案只新增；Steel／RC 人工歷史都保留，RC 不被描述成重新求解。

#### Scenario: Project 全部為 RC Waler
- **WHEN** Project 沒有任何可最佳化的 Steel Waler，且使用者啟動 Global Waler Solver
- **THEN** SHALL 告知無 eligible non-RC，不開 Dialog／worker，歷史與勾選完全不變。

#### Scenario: Global 求解失敗不得清除 historical RC result
- **WHEN** Global Waler Solver 發生 exception、沒有 valid solution、staging 失敗或 commit 失敗
- **THEN** SHALL 所有 solver／staging／commit 失敗保留 RC 與其他原歷史／選用，不留半批。

#### Scenario: Global commit 後 UI refresh 失敗
- **WHEN** valid Global result 已成功 commit 並已清除 historical RC results，但後續 UI refresh 失敗
- **THEN** SHALL 保留完整新 non-RC 批次／勾選與原 RC 歷史，啟用 projection guard。

### Requirement: Application use case 必須防止 RC 進入 Waler 演算法
即使呼叫端未先過濾，Application 層的 Single 與 Global Waler optimization contract 仍 MUST 在任何 Waler 演算法、搜尋或候選生成開始前排除或拒絕 RC input。此防線 MUST NOT 修改 Waler Solver 演算法本身。

#### Scenario: 直接呼叫 Single use case 傳入 RC
- **WHEN** Application caller 直接以 RC Waler input 呼叫 Single Waler optimization
- **THEN** use case MUST 在演算法開始前拒絕該 request
- **AND** MUST NOT 產生或提交 Waler result

#### Scenario: 直接呼叫 Global use case 傳入混合集合
- **WHEN** Application caller 直接以 RC 與 Steel Waler inputs 呼叫 Global Waler optimization
- **THEN** use case MUST 只將 non-RC inputs 送入 local optimization 與 global selection
- **AND** selected result scope MUST 只包含 non-RC Waler

### Requirement: Waler 材料切換必須使既有 Solver state 失效

Waler 材料有效改變後 SHALL 保留已有 Waler／Support 方案及勾選，把當前驗證標待更新，並依正式 lifecycle 作廢舊 Solver snapshots／cache。取消、無效及 no-op 不變。Steel→RC 後不得新算鋼配置；RC→Steel 可用既有搜尋入口或由使用者明確驗證舊案，不能直接恢復舊綠燈，不自動重算／換案。

#### Scenario: Steel 改 RC 再改回
- **WHEN** 使用者改為 RC 後再改回 Steel
- **THEN** 舊方案 SHALL 仍在，狀態為待驗證，只有新驗證才可確認目前合法；不要求一定重新搜尋

#### Scenario: Steel Waler 改成 RC
- **WHEN** 使用者成功將已有配置結果的 Steel Waler 改為 RC
- **THEN** SHALL 保留原鋼配置與 Support 歷史／選用、標待驗證，runtime 沿既有作廢規則，不新算 RC。

#### Scenario: RC Waler 改回 Steel
- **WHEN** 使用者成功將 RC Waler 改為 Steel material spec
- **THEN** SHALL 恢復搜尋資格但不自動恢復舊綠燈或改勾選；可明確驗證舊排列或另算新案。

#### Scenario: 材料編輯未成立
- **WHEN** Waler material edit 被取消、未通過驗證或正規化後沒有實際變更
- **THEN** SHALL 取消／格式無效／no-op 均保留歷史、驗證、cache、operation 資格及原 dirty。
