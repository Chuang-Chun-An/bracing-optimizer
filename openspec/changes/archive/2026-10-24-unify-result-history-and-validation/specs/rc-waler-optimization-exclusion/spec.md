# RC 資格與保留歷史

## 閱讀導航

- **P0 現在必讀**：本頁兩項修改；它們取代 RC 歷史清除，不改搜尋排除。
- **P1 實作前閱讀**：design D3、D4 與 result-validation 的目前資格；tasks 第 3、4 組。
- **P2 需要時再讀**：主規格 RC 正規化及 Application 防線保持，可先跳過其他搜尋細節。

## MODIFIED Requirements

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

