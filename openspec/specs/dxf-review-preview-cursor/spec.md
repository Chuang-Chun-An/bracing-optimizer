# dxf-review-preview-cursor Specification

## 閱讀導航

- **P0 現在必讀**：「Preview cursor 使用單一 ownership」；確認 cursor 繼承與相同要求 no-op。
- **P1 實作前閱讀**：該 requirement 的 hover、pan、tool、leave、Canvas replacement 與 hide／reopen scenarios。
- **P2 需要時再讀**：dxf-review-preview-pan 的中斷規則、dxf-review-member-selection 的清單焦點規則；Solver 與其他效能研究可先跳過。

## Purpose

定義 DXF Review Preview 的游標顯示與繼承契約，讓使用者在移動滑鼠、操作候選點、平移或更換畫布後持續獲得既有提示，並避免未改變的互動反覆觸發原生游標設定而造成多餘的圖面更新。

## Requirements

### Requirement: Preview cursor 使用單一 ownership

Preview cursor SHALL 維持既有使用者可見語意，並由單一明確 owner 提供。正式 Preview Canvas SHALL 維持繼承 parent 的 cursor 狀態，MUST NOT 因 hover 或一般互動取得破壞繼承的獨立 cursor。相同 cursor request SHALL 不產生不必要的 native cursor update。此規則屬 Presentation Implementation Detail，不改任何 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 狀態不變的空白與構件 hover

- **WHEN** 使用者在空白或一般 member 上重複 hover 且命中語意未改變
- **THEN** SHALL 維持既有 crosshair，Canvas cursor SHALL 保持繼承，且 MUST NOT 反覆執行相同 native cursor 設定

#### Scenario: 候選點端點與唯一錯誤來源

- **WHEN** hover 命中候選點、可操作端點或唯一 unresolved/error source
- **THEN** SHALL 顯示既有 hand2；離開這些命中後 SHALL 依既有語意恢復 crosshair，且 Canvas SHALL 持續繼承

#### Scenario: hover 後開始及結束平移

- **WHEN** hover 後按下平移鍵、拖曳並 release，或沿既有 lifecycle 中斷
- **THEN** active pan SHALL 顯示 fleur，hover MUST NOT 覆蓋 active pan cursor；release／中斷 SHALL 恢復既有 crosshair

#### Scenario: 工具模式與離開畫布

- **WHEN** 使用者進入既有工具模式，或觸發 leave
- **THEN** SHALL 保留既有命中、工具與 leave 語意，且 MUST NOT 為游標新增 timer 或使用者設定

#### Scenario: 畫布更換及再次顯示

- **WHEN** Preview Canvas replacement 或 hide／reopen 完成
- **THEN** 新畫布 SHALL 繼承其目前 owner，後續游標轉換 SHALL 正確作用於新 owner，舊 owner 狀態 MUST NOT 妨礙更新
