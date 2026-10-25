# 內容變更復原與原始來源幾何證明

## 閱讀導航

- **P0 現在必讀**：「高程決策必須區分相同內容與內容變更恢復」，重點為來源配對不等於工程資格。
- **P1 實作前閱讀**：../../design.md「D2 補充」；../member-elevation-connections/spec.md「既有關係與預先計算結果也必須重驗」。
- **P2 需要時再讀**：主 capability 既有 relink transaction、summary、stale／rollback；本次不修改其接受／取消流程。
- **分類**：Workflow／資料契約；不變更幾何容差或工程同高程必要條件。

## MODIFIED Requirements

### Requirement: 高程決策必須區分相同內容與內容變更恢復

Paused Review 的 Exact Match Relink SHALL 原樣保留可持久化高程組歷史、實際 assignments 與未設定狀態，不重跑辨識或要求第二次確認；恢復 live Review 後仍 SHALL 驗證相同角色、唯一實體來源及 Waler 組別。無 replay key 的 session 高程與 identity 碰撞值 MUST NOT 因 relink／cache／snapshot 帶回；無 key 重設及碰撞保護 SHALL 維持。確認 SHALL 依本 change 高程工程事實簽章重驗，保留原有其他 facts 與第二層 discriminator，不升級舊確認。

Changed-content compatible recovery MUST NOT 將舊實際高程直接套到候選，即使關鍵構件的配對成功。可定位 subject 及組輸入歷史 SHALL 列為 requires_review，已失去 subject 的 assignments SHALL 列為 disabled；歷史值可供重新輸入／明確勾選套用，但在此之前 MUST NOT 成為候選構件有效高程或恢復正式連接。每筆 summary entry SHALL 恰屬一個 category。

關鍵構件配對 SHALL 維持既有 WCS 工程線路徑、幾何／ambiguity 容差、角色分離、候選不重用與使用者接受。正式線因高程待確認而無法匹配時，SHALL 允許完整原始來源幾何備援：相同完整 normalized handles 集合、來源圖層及有效用途組別，全部同角色 source geometry 一對一通過既有幾何容差，無缺段、額外段或非法幾何；多解仍 SHALL 拒絕。此證明只恢復來源配對，MUST NOT 補零、啟用舊高程／綁定、升級確認或使人工指定關係繞過重驗。

系統 SHALL 沿用 review_state_version 2、schema 4 及既有選用高程 extension，不新增原始來源幾何的持久化格式，不持久化 recovery plan／summary 作為新工程 truth。取消、stale 或 failure SHALL 保留原高程、Project、Review、dirty、cache 與其餘完整狀態。

#### Scenario: Exact Match 搬移來源
- **WHEN** 候選內容相同僅路徑不同
- **THEN** SHALL 只更新來源參照，完整保留可持久化高程且不新增高程 requires_review

#### Scenario: Changed-content 有唯一關鍵構件配對
- **WHEN** 候選內容不同且正式線或完整原始來源幾何配對全部成功
- **THEN** SHALL 保留來源對應，但舊高程須明確重設，關係效果不得因配對成功而恢復

#### Scenario: Subject 已不存在
- **WHEN** 舊 assignment 在候選中無可定位 subject
- **THEN** SHALL 列為 disabled 並保留原因，不依鄰近位置／顯示 ID 搬值；停用歷史本身不阻擋完成，目前構件缺值與其他 gates 仍適用

#### Scenario: Exact Match 不恢復不應保存的高程
- **WHEN** 相同內容 Review member 沒有 replay key 或有 identity 碰撞
- **THEN** SHALL 維持原重設／碰撞 gate，不從 cache 或歷史補值

#### Scenario: 使用者拒絕或 stale recovery
- **WHEN** 使用者拒絕或接受前來源／paused state 已改變
- **THEN** SHALL 保留原完整狀態，候選值不得部分提交
