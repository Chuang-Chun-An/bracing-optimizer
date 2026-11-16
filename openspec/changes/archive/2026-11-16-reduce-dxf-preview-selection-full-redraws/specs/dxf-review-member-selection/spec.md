# 固定視野構件改選 delta

## 閱讀導航

- **P0 現在必讀**：R1「固定視野的純構件改選應保留既有基礎場景」及適用條件；先跳過量測與工具工程規格。
- **P1 實作前閱讀**：本文件所有 scenarios，包括 MODIFIED 中既有 detail requirement 的條件式 FULL 修訂；[design.md](../../design.md) D1／D2；[局部刷新 delta](../dxf-review-preview-local-refresh/spec.md) R4／R5。
- **P2 需要時再讀**：主規格的清單背景定位／hidden／焦點與 detail 去重 requirement。去重內容正確性仍保留；僅本次限定的 FULL 政策改變，前一 change 的歷史證據可先跳過。

## MODIFIED Requirements

### Requirement: Member selection 不重複刷新相同 detail

一次 member selection 在 engineering state 未再改變時，selected-member detail SHALL 對該結果完成一次必要完整刷新；同輪 Preview render completion MUST NOT 無條件再次執行相同完整刷新。真實 result／member mutation、不同 selection 或其他確實改變 detail 內容的事件 SHALL 仍更新，candidate rows／detail SHALL 保持正確。此為 Presentation Implementation Detail，不改工程規則；render 範圍 SHALL 依「固定視野的純構件改選應保留既有基礎場景」的適用條件決定，不得因明細去重而省略必要圖面更新。

#### Scenario: 滑鼠清單與程式選取

- **WHEN** 由 mouse canvas、list 或 programmatic 路徑改選 member 並排空同輪 render
- **THEN** 明細 SHALL 立即對應該 member 且只做一次必要完整刷新，候選列及最終 detail SHALL 正確
- **AND** 符合固定視野純構件改選條件時 SHALL 局部刷新；其餘需要 refit、focus／資格改變或正式更新的情況 SHALL 保留必要 FULL_SCENE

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

## ADDED Requirements

### Requirement: 固定視野的純構件改選應保留既有基礎場景

R1：已有完整且可顯示的預覽、有效且不需 fit 的 viewport，操作前後皆 idle，正式結果／revision、候選資料、來源幾何、座標系、畫布尺寸／scale、角色／高程／來源顯示、focus 來源／構件與基礎構件資格皆未改變，且沒有 active／待收尾 Pan 或其他待處理的完整更新時，從一個正式構件改選另一個正式構件 SHALL 保留既有來源及工程構件圖元，MUST NOT 完整重建場景。此條件須在實際完成更新時仍成立，不得僅依最初事件名稱判定；改選後讀取另一構件既有候選集合不屬於候選資料重算。

系統 SHALL 更新最新選取高亮、必要關聯提示、所選構件的候選圖層及其命中、正式／待套用端點、暫時線、明細與清單同步；固定角落的縮放資訊亦 SHALL 與相同 viewport 的正常完整重建一致。基礎構件／來源／標籤及其資格不變時，MUST NOT 重建工程構件或全場命中。明細 SHALL 保留既有一次必要完整刷新及真實內容變動仍更新的契約，不新增重複刷新。

此為 Presentation 的效能及互動要求；快取布局是 Implementation Detail，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。系統 MUST NOT 為達成本要求取消清單定位、跨篩選最小聚焦例外，或修改正式工程資料。無法證明適用條件時 SHALL 使用既有完整重建／安全延後流程，不猜測可局部化。

#### Scenario: 固定視野改選 A 到 B

- **WHEN** 使用者從圖面，或程式以不 refit 的方式由 A 改選 B，且 R1 的全部條件成立
- **THEN** 該操作的完整重建次數 SHALL 為 0，來源與工程圖元 ID 及其命中 SHALL 保持
- **AND** B 的高亮、候選點、關聯、明細與端點提示 SHALL 與同一 viewport 的正常完整重建結果一致

#### Scenario: Same-member 與快速改選

- **WHEN** 未改內容而重選同一 member，或同輪依序改選 A、B、C
- **THEN** same-member SHALL 保持既有 no-op；快速改選完成後圖面、候選列與明細 SHALL 對應 C
- **AND** 全程符合 R1 條件時 MUST NOT 重建全場，也不得由晚到 callback 恢復 A／B

#### Scenario: 一般清單選取仍需重新定位

- **WHEN** 滑鼠或鍵盤從主構件清單改選，既有入口要求 refit，或程式明確要求重新定位
- **THEN** 系統 SHALL 保留原定位／完整重建與焦點契約，MUST NOT 為降低 FULL count 忽略 refit
- **AND** 明細 SHALL 維持正確且不重複完整刷新；此情況不適用 R1 的零 FULL 要求

#### Scenario: Focus 或來源顯示發生變更

- **WHEN** 構件改選同時清除原問題 focus、改 focus handles／focus members，或須重新投影最小來源聚焦例外
- **THEN** 系統 SHALL 保留必要完整更新，不把它當成純顯示 selection
- **AND** 已失去資格的來源／命中 SHALL 消失，角色／高程選值與正式資料 SHALL 不變

#### Scenario: Hidden 與尚未建立的 Preview

- **WHEN** list／programmatic selection 發生時 Preview hidden、尚未建立或尺寸無效
- **THEN** 明細及最新定位意圖 SHALL 同步保存，MUST NOT 自動建立／恢復／提升或搶焦點
- **AND** 之後主動開啟並可顯示時 SHALL 正常重建最新狀態，不把 hidden 舊 scene 當成已完成局部更新

#### Scenario: 選取後合併完整更新或更換畫布

- **WHEN** 局部選取待處理時又發生正式 mutation、zoom／resize、明確 full 或 Canvas replacement
- **THEN** 最新必要完整更新 SHALL 優先且包含最新選取，不執行舊 Canvas 的局部工作
- **AND** 完成後 MUST NOT 留下舊圖元 ID、舊候選命中或錯誤明細

#### Scenario: 選取後立即拖曳

- **WHEN** 符合 R1 的局部選取後，尚未經其他完整更新即開始 Pan
- **THEN** 系統 SHALL 遵守 R4 的 base coverage 安全重用契約，保留選取、端點草稿及最新視野；base／guard／資源資格成立且目標 coverage 充分時，press 前不得額外 FULL
- **AND** 有位移 release 仍完成原有一次 final FULL；不能證明安全時沿 R4 fallback，不重播舊 selection、圖元或命中

#### Scenario: 不同候選範圍影響角落縮放資訊

- **WHEN** R1 條件成立，但新選構件的既有候選點或最小選取提示使正常完整重建所計算的內容範圍不同
- **THEN** 系統 SHALL 保持目前 viewport／scale、來源與工程圖元，同時更新必要角落縮放資訊
- **AND** 最終讀值 SHALL 與相同 viewport 的正常完整重建一致，不以保留舊讀值換取零 FULL
