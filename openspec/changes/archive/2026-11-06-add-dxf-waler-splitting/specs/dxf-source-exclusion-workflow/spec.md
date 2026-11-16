# 切割圍令的來源排除契約

## 閱讀導航

- **P0 現在必讀（1 項）**：「切割子圍令必須以原來源整組排除與還原」。
- **P1 實作前閱讀**：[design.md](../../design.md) D1、D6～D7；主 spec「逐筆入口與 source-atomic assembly 必須維持相容」。
- **P2 需要時再讀**：主 spec 的 canonical staging、pending guard 與 UI projection。可先跳過 CornerBrace replay 效能最佳化細節。

## ADDED Requirements

### Requirement: 切割子圍令必須以原來源整組排除與還原

對具有可驗證父子血緣的切割 Waler，選取任一子段執行待排除 SHALL 明確表示「排除原來源及其全部切割段」，並將其正規化為一筆真實原來源 exclusion；逐段標記同源 siblings SHALL 去重。這是本功能新增的 source-atomic Waler assembly，MUST NOT 當作無法分離的 shared-handle 衝突拒絕；沒有合法切割紀錄的同 handle 多構件 MUST 維持原衝突保護，不能只憑 handles 相同承認血緣。

標記本身 SHALL 不重辨識、不改正式切割集合。既有「重新辨識並套用」成功提交時，原來源及所有現存子段 SHALL 一起退出正式集合，其切割意圖及自有設定保留但不產生工程／共享效果。來源還原 SHALL 在同 fingerprint 下重新驗證、依序重播原來源人工決策及切割，恢復正確子段身分及設定，不復活原整支作第二份正式構件。Replay 無法完整通過時 SHALL 保留待處理紀錄及原因，不能靜默遺失切割。

所有操作仍 SHALL 遵守單筆明確選取、pending／正式 state 分離、恰好一次 full recognition 的 staging 與原子 commit；其他來源不得自動加入。切割或取消 MUST 受到既有非空 pending mutation guard 保護。

#### Scenario: 標記任一子段會排除全部同源段

- **WHEN** A1／A2／A3 由同一合法原來源切割而來，使用者只標記 A2
- **THEN** SHALL 顯示原來源整組排除語意，只加入一筆原來源 pending；成功套用後三段均退出正式集合

#### Scenario: 同源 siblings 標記去重

- **WHEN** 使用者先後標記 A1、A2，其血緣證明對應同一原來源
- **THEN** SHALL 只有一筆 pending decision，不能產生子段假 handles 或兩筆正式 exclusions

#### Scenario: 相同 handles 沒有血緣證明

- **WHEN** 兩個構件只有相同 handles 而沒有可驗證切割父子紀錄
- **THEN** MUST 依原 shared-handle 安全檢查拒絕，不能自動把它們當切割 assembly

#### Scenario: 還原重播但不重新合併

- **WHEN** 使用者還原已排除且有三段切割紀錄的原來源
- **THEN** SHALL 重播相同子段身分、設定與紀錄順序，不只恢復一支整長圍令，也不讓父段與子段同時有效

#### Scenario: 排除期間取消切割不還原來源

- **WHEN** 原來源已排除，使用者依 LIFO 取消其最後一筆切割意圖
- **THEN** SHALL 只移除該紀錄及其子資料，來源繼續排除，不建立新的 active 父段
