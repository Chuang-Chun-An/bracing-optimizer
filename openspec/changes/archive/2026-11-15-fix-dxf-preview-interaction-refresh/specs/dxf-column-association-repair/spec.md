# 柱修補提示 lifecycle delta

## 閱讀導航

- P0 現在必讀：R3「Repair overlay 必須與目前工具狀態一致」。
- P1 實作前閱讀：design.md D3；本文件 current draft、clear、hidden scenarios。
- P2 需要時再讀：主規格的採用／撤銷與 stale-plan validation；工程候選資格與 Solver spec 可先跳過。

## ADDED Requirements

### Requirement: Repair overlay 必須與目前工具狀態一致

Column repair tool 仍 active、current draft／plan 有有效 overlay 且 Preview 可顯示時，FULL_SCENE、Canvas replacement 或合法 Preview rebuild 完成後 SHALL 顯示與目前工具及使用者選項一致的 overlay。清除 SHALL 同步移除 Canvas native items、PreviewScene 對應 registration／reverse indexes 與 runtime item references，且 SHALL 可安全重複呼叫。此為 Presentation Implementation Detail；rebuild／clear MUST NOT 改變工具草稿、提交或取消修補、改正式 geometry、dirty、selection、Review state 或建立新工程 identity。

#### Scenario: 修改選項後完整重建

- **WHEN** 使用者啟動修補、把選項從初始值改為另一支或兩支，接著發生 FULL_SCENE
- **THEN** SHALL 恢復目前草稿所選的提示，MUST NOT 從初始／default plan 覆蓋當前選項
- **AND** 原 plan 與正式 Review state SHALL 保持不變

#### Scenario: 清除同步刪除索引

- **WHEN** overlay 重畫、清除或原 native items 已被刪除後再次 clear
- **THEN** 該 overlay 的 native IDs、scene registration／reverse indexes 與 runtime references SHALL 全部移除，MUST NOT 刪除無關工具的 overlay

#### Scenario: 更換畫布

- **WHEN** 工具仍 active 且更換 Preview Canvas
- **THEN** 舊畫布 references SHALL 清除，可顯示的新畫布 SHALL 依目前選項重建提示，且 MUST NOT 使用已刪除的舊 ID

#### Scenario: 隱藏再次開啟及銷毀

- **WHEN** Preview hide／unmap、reopen 或 destroy
- **THEN** hide／destroy SHALL 清除 runtime 圖面及索引，hidden Preview MUST NOT 建立 overlay
- **AND** reopen 可顯示時若工具仍 active SHALL 恢復目前選項；已關閉工具 MUST NOT 因重繪復活

#### Scenario: 採用取消與撤銷

- **WHEN** 使用者取消、關閉工具、成功採用或撤銷修補
- **THEN** overlay 與 references SHALL 清除；只有原 Workflow 明確採用／撤銷入口可改正式資料，單純重建 MUST NOT 觸發這些入口
