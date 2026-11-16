# 選取明細刷新 delta

## 閱讀導航

- P0 現在必讀：R2「Member selection 不重複刷新相同 detail」。
- P1 實作前閱讀：design.md D2 與 caller 表；本文件 mutation、coalescing、hidden scenarios。
- P2 需要時再讀：主規格的焦點、背景定位條件；Solver 與局部 renderer 優化可先跳過。

## ADDED Requirements

### Requirement: Member selection 不重複刷新相同 detail

一次 member selection 在 engineering state 未再改變時，selected-member detail SHALL 對該結果完成一次必要完整刷新；同輪 Preview render completion MUST NOT 無條件再次執行相同完整刷新。真實 result／member mutation、不同 selection 或其他確實改變 detail 內容的事件 SHALL 仍更新，candidate rows／detail SHALL 保持正確。此為 Presentation Implementation Detail，不改工程規則或現有 render 範圍。

#### Scenario: 滑鼠清單與程式選取

- **WHEN** 由 mouse canvas、list 或 programmatic 路徑改選 member 並排空同輪 render
- **THEN** 明細 SHALL 立即對應該 member 且只做一次必要完整刷新，候選列及最終 detail SHALL 正確
- **AND** selection 既有 FULL_SCENE 觸發 SHALL 保留

#### Scenario: 重選與快速改選

- **WHEN** 重選同一 member 且內容未變，或在 flush 前依序選取 A、B、C
- **THEN** 同一 member 重選 SHALL 維持既有 no-op；快速改選的最終明細 SHALL 為 C，同輪 flush MUST NOT 再完整刷新 C 的相同內容

#### Scenario: Preview hidden 或尚未建立

- **WHEN** list／programmatic selection 發生時 Preview 隱藏或尚未建立
- **THEN** 明細 SHALL 仍同步更新，既有焦點及不自動開啟 Preview 的契約 SHALL 保留，同輪 render MUST NOT 重複完整刷新

#### Scenario: 真實 mutation 仍更新

- **WHEN** selection 後正式 result／member 或來源排除草稿改變，或其他既有路徑要求尚未同步完成的 member detail
- **THEN** 新的內容 SHALL 仍刷新，MUST NOT 因前次 selection 已更新而保留舊 detail

#### Scenario: 合併候選與工具事件

- **WHEN** selection 同輪又有 candidate selection、hover 或 tool 變更
- **THEN** 候選列、pending endpoint 與候選 detail SHALL 對應最新狀態；只可略過已同步且內容未變的完整 member detail
