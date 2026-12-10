# Spec Delta

## 閱讀導航

- **必讀**：「圍令工程資料必須保留唯讀圖面寬度」；定義 DXF Review 一般資料區的顯示責任。
- **必讀**：「圍令幾何修改控制必須與工程資料分離」；定義可編輯尺寸只由修改工具承載。
- **條件式閱讀**：需要顯示設計型式差異時，閱讀 `support-design-zone-settings` delta 的「辨識寬度與設計寬度必須分開呈現」。
- **可先跳過**：診斷 formatter、問題 ownership、斜撐／角撐寬度與雙圍令群組顯示 requirements；本 change 不修改其內容。

## ADDED Requirements

### Requirement: 圍令工程資料必須保留唯讀圖面寬度

當使用者在 DXF Review 選取正式 Waler 時，右側「工程資料」區 SHALL 顯示唯讀「圖面寬度（mm）」。若目前 Waler 具有有限且大於 `0` 的可靠來源寬度，系統 MUST 顯示該既有值；若寬度缺失、非有限、`<= 0` 或來源狀態不是可靠唯一值，系統 SHALL 顯示「—」，MUST NOT 顯示 `0`、猜測材料寬度或從鄰近 Waler 繼承。

若目前設計分區與型式可解析出圍令設計寬度，工程資料 SHALL 依 `support-design-zone-settings` 的共同比較規則另列設計寬度及比較結果。圖面寬度與設計寬度 MUST 保持分開呈現，顯示不得回寫來源 member、設計設定或 Project row。

#### Scenario: 顯示可靠圍令圖面寬度
- **WHEN** 使用者選取來源寬度為 `350.0 mm` 且來源狀態可靠唯一的正式 Waler
- **THEN** 工程資料 SHALL 顯示唯讀「圖面寬度（mm）：350.000」

#### Scenario: 未知圍令圖面寬度不補造
- **WHEN** 正式 Waler 的來源寬度缺失、非有限、`<= 0` 或具有多解
- **THEN** 工程資料 SHALL 顯示「圖面寬度（mm）：—」
- **AND** MUST NOT 從採用寬度、設計材料、鄰近圍令或預設值補造圖面寬度

#### Scenario: 選取其他構件維持既有資料
- **WHEN** 使用者選取非 Waler 構件
- **THEN** 本 Requirement SHALL NOT 新增圍令圖面寬度列或改變該構件既有工程資料

### Requirement: 圍令幾何修改控制必須與工程資料分離

DXF Review 的一般「工程資料」區 SHALL 只呈現圍令資料與比較結果，MUST NOT 放置背填厚度／圍令寬度的採用值輸入、預覽影響或套用控制。這些會改變正式幾何的控制 MUST 只由「修改工具」中的圍令接觸位置調整提供。

工程資料刷新、切換選取與顯示寬度比較 MUST NOT 修改 Waler contact decision、正式幾何、confirmation、revision、dirty state 或 Project。修改工具的 draft、preview 與 apply lifecycle SHALL 依 `dxf-waler-contact-adjustment` capability；工程資料不得保存第二份草稿或尺寸 truth。

#### Scenario: 查看工程資料不建立修補草稿
- **WHEN** 使用者選取正式 Waler、查看工程資料並切換到其他構件，未開啟修改工具
- **THEN** 系統 SHALL 只更新唯讀顯示
- **AND** MUST NOT 建立、重設或提交背填／寬度 decision

#### Scenario: 可編輯尺寸只在修改工具出現
- **WHEN** 使用者需要修改圍令背填厚度或採用寬度
- **THEN** 系統 SHALL 從修改工具開啟專用調整介面
- **AND** 工程資料區 SHALL 繼續保持唯讀且不重複顯示可編輯控制
