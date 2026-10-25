# Paused Review 高程恢復增補

## 閱讀導航

- **P0 現在必讀**：「高程決策必須區分相同內容與內容變更恢復」。
- **P1 實作前閱讀**：主規格的 Exact Match 保留、recovery categories／atomic commit；`../../design.md` D4。
- **P2 需要時再讀**：角撐修補與人工圍令正式化的主規格；本次不改其 authority，Solver 可先跳過。
- **分類**：來源恢復與資料契約，不重新定義 recognition／connection algorithm。

## ADDED Requirements

### Requirement: 高程決策必須區分相同內容與內容變更恢復

Paused Review 的 Exact Match Relink SHALL 原樣保留高程組歷史、實際 assignments 與未設定狀態，不重跑辨識或要求第二次確認；恢復 live Review 後仍 SHALL 驗證相同角色、唯一實體來源及 Waler 組別。

上述保留僅適用可持久化 assignments；無 replay key 的 session 高程與 identity 碰撞值 MUST NOT 因 relink／cache／snapshot 帶回。恢復 live Review 時 SHALL 沿用本 change persistence spec 的無 key 重設及通用碰撞保護。純高程變更 SHALL 不改 confirmation signature／確認，第一層 legacy signature 與第二層 waler_groups discriminator SHALL 保留；其他 facts 仍按既有流程重驗。

Changed-content compatible recovery MUST NOT 將舊實際高程直接套到候選，即使關鍵構件的既有 geometry matching 成功。可定位 subject 及組輸入歷史 SHALL 列為 requires_review，已失去 subject 的 assignments SHALL 列為 disabled；歷史值可供重新輸入／明確勾選套用，但在此之前 MUST NOT 成為候選構件有效高程。每筆 summary entry SHALL 恰屬一個 category；不得更動既有 critical-member 配對演算法或繞過使用者接受。

系統 SHALL 沿用 `review_state_version: 2` 與 schema 4，以選用高程 extension 延續資料，不持久化 recovery plan／summary 作為新工程 truth。取消、stale 或 failure SHALL 保留原高程與其餘完整狀態。

#### Scenario: Exact Match 搬移來源

- **WHEN** 候選內容相同僅路徑不同
- **THEN** 系統 SHALL 只更新來源參照，完整保留高程且不新增高程 requires_review

#### Scenario: Changed-content 有唯一關鍵構件配對

- **WHEN** 候選內容不同且既有 critical-member matching 全部成功
- **THEN** 候選配對 SHALL 維持，但舊實際高程 MUST NOT 自動套用；相應 subject SHALL 列為 requires_review

#### Scenario: Subject 已不存在

- **WHEN** 舊角撐／托梁或其他高程 assignment 在候選中已無可定位 subject
- **THEN** 該 assignment SHALL 列為 disabled，保留原記錄及停用原因，且不得按鄰近位置或顯示 ID 套到別支構件
- **AND** 完全沒有目前構件可對應的停用記錄 MUST NOT 單獨阻擋高程完成 gate；目前替代或新構件缺值及其他既有 gates 仍 SHALL 正常阻擋

#### Scenario: Exact Match 不恢復不應保存的高程

- **WHEN** 使用者恢復相同內容來源，但目前 Review member 沒有 replay key 或有 identity 碰撞
- **THEN** 系統 MUST NOT 從 cache／debug snapshot／歷史組值補回 session 或碰撞高程，SHALL 按 persistence spec 提示重設或檢查來源並執行完成 gate

#### Scenario: 使用者拒絕或 stale recovery

- **WHEN** 使用者拒絕 recovery，或接受前 fingerprint／paused state 已改變
- **THEN** 原高程、Project、DXF state、dirty 與 cache SHALL 保持原狀，候選值不得部分提交
