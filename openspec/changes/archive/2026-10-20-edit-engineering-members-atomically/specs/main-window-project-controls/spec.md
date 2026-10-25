# main-window-project-controls 變更規格

## 閱讀導航

- **P0 現在必讀**：下方Requirement的工程草稿守衛與既有操作的順序。
- **P1 實作前閱讀**：全部情境；[design.md](../../design.md) D5；engineering-member-draft-editing的離開處理。
- **P2 需要時再讀**：主規格同名Requirement；Solver／DXF／錯誤顏色可跳過。
- **規則分類**：Workflow／Implementation Detail，不改資料格式或工程規則。

## MODIFIED Requirements

### Requirement: File 選單與快捷鍵必須使用相同命令

「檔案」選單 SHALL依序提供「新建專案」、「開啟專案…」、「儲存專案」、「另存新專案…」與「結束」，並以 separator 區分 navigation、save 與 exit。系統 SHALL提供 `Ctrl+N`、`Ctrl+O`、`Ctrl+S`及`Ctrl+Shift+S`，分別對應 New、Open、Save及Save As。

選單命令與快捷鍵 MUST呼叫同一個既有操作入口，且 MUST遵守相同的 navigation guard、save outcome、mutation guard、error handling與transaction semantics；不得為快捷鍵建立第二套流程。

這些快捷鍵 SHALL只在目前focus widget屬於主視窗root時生效。當DXF Review、Solver或其他child `Toplevel`取得focus時，快捷鍵 MUST NOT觸發主視窗New、Open、Save或Save As。實作 MUST NOT使用`bind_all`或其他process-global binding；主視窗表格的inline editor仍屬主視窗focus範圍。

Save與Save As在進入既有save workflow前 SHALL共用active-editor completion gate。工程inline尚未結束時 SHALL 先將輸入帶回同一構件草稿，不逐欄提交；存在未套用工程草稿時 SHALL 明確提供套用後繼續、放棄修改後繼續、留在編輯。選套用須完整驗證及原子採用成功或no-op才繼續，明確放棄則以正式值繼續，留在編輯則停止；不依賴FocusOut隱式提交。材料／庫存等非工程inline仍 SHALL 沿既有解析、驗證與提交規則收尾。選單及快捷鍵 SHALL 共用同一草稿守衛。

#### Scenario: 選單與快捷鍵執行相同 New

- **WHEN** 使用者分別執行「檔案 → 新建專案」與`Ctrl+N`
- **THEN** 兩個入口 SHALL進入相同的New command及既有未儲存變更guard
- **AND** 在相同狀態與決策下 MUST產生相同結果

#### Scenario: 選單與快捷鍵執行相同 Open

- **WHEN** 使用者分別執行「檔案 → 開啟專案…」與`Ctrl+O`
- **THEN** 兩個入口 SHALL開啟相同的Project單選視窗
- **AND** MUST NOT繞過有效目標選擇或既有未儲存變更guard

#### Scenario: 選單與快捷鍵執行相同 Save

- **WHEN** 使用者分別由選單或快捷鍵執行Save或Save As
- **THEN** 系統 SHALL呼叫相同的既有Save或Save As workflow
- **AND** 儲存成功、取消與失敗 MUST維持既有明確outcome及dirty semantics

#### Scenario: 合法的未確認值必須納入 Save

- **WHEN** 主視窗表格inline editor含有尚未確認但合法的新值，使用者執行選單Save、選單Save As、`Ctrl+S`或`Ctrl+Shift+S`；工程草稿另明確選擇套用後繼續
- **THEN** 工程欄位 SHALL 先帶回整筆草稿並沿完整套用規則採用及關閉editor；非工程欄位仍依原cell-edit規則提交
- **AND** 只有完成提交後才可建立save payload或進入Save As命名流程
- **AND** 本次成功儲存的payload MUST包含剛提交的新值

#### Scenario: 不合法的未確認值必須取消 Save

- **WHEN** 選擇套用後繼續但完整工程草稿非法，或非工程inline pending值未通過既有cell-edit validation
- **THEN** 系統 SHALL顯示既有輸入錯誤提示並取消本次Save或Save As
- **AND** persistence及Save As命名流程 MUST NOT被呼叫
- **AND** 既有Project檔案、model與進入completion gate前的dirty state MUST維持不變
- **AND** 工程草稿或非工程editor SHALL 保留pending文字供使用者修正

#### Scenario: Edit 成功但後續 Save 未完成

- **WHEN** active edit已成功提交，但後續Save失敗，或使用者取消Save As
- **THEN** 已提交的新值 SHALL保留在model且Project SHALL維持dirty
- **AND** 系統 SHALL沿用既有save failure或cancel outcome，不得回滾已完成的cell edit

#### Scenario: 選單與快捷鍵的 active-editor 結果一致

- **WHEN** 相同active editor狀態分別由選單Save／Save As及`Ctrl+S`／`Ctrl+Shift+S`觸發
- **THEN** completion gate、validation提示、editor lifecycle、model／payload、persistence呼叫與dirty結果 MUST完全一致
- **AND** menu與shortcut MUST NOT各自實作不同的edit completion流程

#### Scenario: 子視窗取得焦點時不觸發主視窗快捷鍵

- **WHEN** DXF Review、Solver或其他child `Toplevel`已開啟且目前focus位於該子視窗
- **THEN** `Ctrl+N`、`Ctrl+O`、`Ctrl+S`與`Ctrl+Shift+S` MUST NOT觸發任何主視窗Project命令
- **AND** 子視窗既有按鍵行為 SHALL不被主視窗binding攔截

#### Scenario: 主視窗取得焦點時快捷鍵可用

- **WHEN** 目前focus widget的top-level為主視窗root，包括主視窗表格inline editor
- **THEN** 對應快捷鍵 SHALL依目前command state呼叫與File選單相同的handler
- **AND** 實作 MUST NOT依賴`bind_all`

#### Scenario: 儲存前明確放棄或留在編輯
- **WHEN** 工程草稿存在，使用者在Save／Save As守衛選擇放棄修改後繼續或留在編輯
- **THEN** 放棄 SHALL 清除整筆草稿並以正式資料進入儲存；留在編輯 SHALL 停止，不呼叫persistence或Save As命名，兩者均不自動提交子設定

