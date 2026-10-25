# unsaved-changes-navigation-guard 變更規格

## 閱讀導航

- **P0 現在必讀**：下方Requirement的工程草稿守衛與既有操作的順序。
- **P1 實作前閱讀**：全部情境；[design.md](../../design.md) D5；engineering-member-draft-editing的離開處理。
- **P2 需要時再讀**：主規格同名Requirement；Solver／DXF／錯誤顏色可跳過。
- **規則分類**：Workflow／Implementation Detail，不改資料格式或工程規則。

## MODIFIED Requirements

### Requirement: Clean Project 必須直接執行 navigation
New／Open SHALL 先處理未套用工程草稿；Open仍先固定有效目標，取消目標選擇不得修改草稿。草稿處理後目前 Project 不為 dirty 時，系統 SHALL 直接執行使用者要求的New或Open，不得再顯示未儲存變更提示；草稿守衛選留在編輯、套用失敗或取消確認 SHALL 停止，不因原正式Project為clean而繞過。草稿套用後若Project變dirty，SHALL 接續既有Save／Discard／Cancel守衛。

#### Scenario: Clean Project 執行 New
- **WHEN** 已處理工程草稿且目前 Project 不為 dirty，且使用者執行 New
- **THEN** 系統不顯示未儲存變更提示
- **AND** 系統直接建立新 Project

#### Scenario: Clean Project 執行 Open
- **WHEN** 已處理工程草稿且目前 Project 不為 dirty，且使用者已選定有效的 Open 目標
- **THEN** 系統不顯示未儲存變更提示
- **AND** 系統直接開始載入選定 Project

#### Scenario: 正式資料clean但有工程草稿
- **WHEN** 原Project為clean但工程草稿有修改，使用者對有效New／Open選留在編輯
- **THEN** SHALL 保留草稿及目前Project並停止導航，不進入reset或load

