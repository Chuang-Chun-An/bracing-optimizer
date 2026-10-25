# main-project-validation 變更規格

## 閱讀導航

- **P0 現在必讀**：下方 Requirement 的整筆套用與草稿邊界。
- **P1 實作前閱讀**：全部對應情境；[design.md](../../design.md) D1～D5；engineering-member-draft-editing 全部 Requirements。
- **P2 需要時再讀**：主規格同名區段。可先跳過 Solver、DXF Review、匯出與另一案的錯誤顏色。
- **規則分類**：Workflow／Implementation Detail；工程數值與求解政策不變。

## MODIFIED Requirements

### Requirement: 驗證前完成一般編輯

獨立「驗證資料」與求解前驗證 SHALL 先處理單筆完整工程草稿，含一般 cell／detail、高程、Jack及RequiredJoints。未套用修改 SHALL 提供套用後繼續、放棄修改後繼續、留在編輯三種語意；成功整筆套用或明確放棄後才驗證目前正式資料。非法、取消、stale 或仍在提交中的編輯 SHALL 停止本次驗證，不顯示舊值驗證成功、不建立 Solver snapshot，也不破壞已保存成果。所有草稿 MUST NOT 因驗證／求解入口自動分開提交；留在編輯 MUST 停止本次驗證。

#### Scenario: 驗證讀取剛提交的欄位

- **WHEN** 使用者修改整筆工程草稿後按驗證，明確選套用後繼續且修改成功採用
- **THEN** SHALL 對修改後的正式資料驗證，並保留既有輸入修改生命週期

#### Scenario: 取消修改不繼續驗證

- **WHEN** 使用者在驗證觸發的套用確認中取消，或選套用後繼續但高程草稿無效
- **THEN** SHALL 停止，不顯示驗證成功，不建立準備報告或 Solver operation

#### Scenario: 明確放棄或保留草稿
- **WHEN** 使用者按驗證後選放棄修改後繼續或留在編輯
- **THEN** 放棄 SHALL 清除整筆草稿後驗證正式資料；留在編輯 SHALL 保留全部輸入並停止驗證，兩者均不自動採用Jack或斷點

