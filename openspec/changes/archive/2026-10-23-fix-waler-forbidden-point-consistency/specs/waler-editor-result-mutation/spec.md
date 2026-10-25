# 圍令 Editor 基準數值精度 Delta

## 閱讀導航

- **P0 現在必讀（1 項）**：「圍令編輯基準須辨識禁接點實際數值改變」。
- **P1 實作前閱讀**：[design D3](../../design.md)；主 spec「確認採用圍令草稿並更新正式狀態」的 stale／no-op scenarios。
- **P2 需要時再讀**：主 spec 的取消、視窗關閉與錯誤草稿保護；本次可先跳過 Support Editor 與 UI layout。

## ADDED Requirements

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
