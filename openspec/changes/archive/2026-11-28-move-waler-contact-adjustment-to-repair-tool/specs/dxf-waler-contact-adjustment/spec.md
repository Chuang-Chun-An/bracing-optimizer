# Spec Delta

## 閱讀導航

- **必讀**：「圍令接觸位置調整必須由修改工具明確進入」；定義入口、四個尺寸欄位與取消語意。
- **必讀**：「修改工具必須提醒圖面寬度與採用寬度差異」；定義 `> 1 mm` 邊界及非阻擋行為。
- **條件式閱讀**：修改 preview／apply transaction、Pause／Resume 或 recovery 時，仍須閱讀主規格的「斜撐 SHALL 使用兩端最終圍令與同一 baseline 聯立重算」及「無唯一合法剛體解時 SHALL 原子失敗」。
- **可先跳過**：Brace rigid translation、平行 Waler minimum-norm 解及 downstream projection 的既有 scenarios；本 change 不修改其工程結果。

## ADDED Requirements

### Requirement: 圍令接觸位置調整必須由修改工具明確進入

DXF Review SHALL 只在使用者選取目前正式且具有接觸位置檢核資料的 Waler 時，於「修改工具」提供「圍令接觸位置調整」入口。一般「工程資料」區 MUST NOT 直接提供可編輯的背填厚度、圍令寬度、預覽或套用控制。

修改工具 SHALL 顯示背填厚度及圍令寬度各自的「圖面值」與「採用值」，並保留「預覽影響」後才可「套用」的既有流程。開啟工具時 SHALL 讀取目前正式 Review state；既有已採用 decision MUST 顯示其目前值，不得因入口搬移而重設為來源初值。關閉、取消或只切換選取而未套用 MUST 保持 Waler、連接構件、confirmation、revision 與 Review state 不變。

此 Requirement 只改變 Presentation 入口；位移公式、合法性、preview purity、原子套用、replay 與 downstream geometry MUST 繼續依本 capability 的既有 Requirements。

#### Scenario: 從修改工具開啟正式圍令調整
- **WHEN** 使用者在 DXF Review 選取具有接觸位置檢核資料的正式 Waler 並開啟「圍令接觸位置調整」
- **THEN** 工具 SHALL 顯示背填厚度與圍令寬度的圖面值／採用值，以及預覽與套用操作
- **AND** 一般工程資料 SHALL 不出現這些可編輯控制

#### Scenario: 不合格選取不提供修改入口
- **WHEN** 目前選取不是正式 Waler、缺少接觸位置檢核資料，或選取已被清除
- **THEN** 系統 SHALL 隱藏或停用圍令接觸位置調整入口並顯示可理解原因
- **AND** MUST NOT 建立空白 decision、猜測尺寸或修改目前 Review state

#### Scenario: 既有採用值在新入口恢復
- **WHEN** 同來源 Review 已保存並安全 replay 非預設的背填／寬度採用值，使用者重新開啟該 Waler 的修改工具
- **THEN** 工具 SHALL 顯示 replay 後的目前圖面值與採用值
- **AND** MUST NOT 因 UI 入口搬移而再次套用位移、回復來源初值或產生新的 revision

#### Scenario: 關閉工具不套用
- **WHEN** 使用者開啟工具、修改草稿或完成預覽後關閉或取消，未執行套用
- **THEN** 正式 Waler、Strut、Brace、CornerBrace、derived state、confirmation 與尺寸 decision SHALL 保持開啟前狀態

#### Scenario: 工具固定綁定開啟時的圍令
- **WHEN** 使用者為 W1 開啟調整工具後，在主 Review 畫面改選 W2
- **THEN** 已開啟工具 SHALL 繼續明示並固定綁定 W1，MUST NOT 靜默改為 W2
- **AND** 預覽或套用時 SHALL 重新確認 W1 仍是目前可安全調整的同一正式 target；無法確認時拒絕並保持 live state 不變

### Requirement: 修改工具必須提醒圖面寬度與採用寬度差異

當圖面寬度與採用寬度都是有限正數時，修改工具 SHALL 使用未四捨五入數值的絕對差比較兩者。差異 `> 1 mm` SHALL 顯示黃色提醒，並同時列出圖面寬度、採用寬度及差異；差異 `<= 1 mm` MUST NOT 顯示不一致提醒。顯示格式不得改變實際比較邊界。

任一值缺失、非有限或 `<= 0` 時，工具 SHALL 顯示「無法比較」或對應的既有輸入錯誤，MUST NOT 補零、從材料規格推定圖面值或把設計型式寬度當成採用值。此提醒是 Presentation 核對資訊，不是 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

提醒 MUST NOT 阻擋預覽、套用、人工確認、完成匯入或計算，也 MUST NOT 自動修改採用寬度、材料規格、圖面寬度或正式幾何。套用仍只由使用者明確觸發，並通過既有 adjustment engineering validation。

#### Scenario: 採用寬度差異大於一毫米
- **WHEN** 圖面寬度為 `350.0 mm`，採用寬度為 `400.0 mm`
- **THEN** 修改工具 SHALL 顯示黃色提醒，列出差異 `50.0 mm`
- **AND** 使用者仍可預覽並在既有工程檢核通過後套用

#### Scenario: 一毫米邊界不提醒
- **WHEN** 圖面寬度為 `349.0 mm`、採用寬度為 `350.0 mm`，之後圖面寬度改為 `348.9 mm`
- **THEN** 前者差異 `= 1.0 mm` MUST NOT 顯示不一致提醒
- **AND** 後者差異 `= 1.1 mm` SHALL 顯示黃色提醒

#### Scenario: 未知圖面寬度無法比較
- **WHEN** 正式 Waler 沒有可靠圖面寬度，但修改工具仍可呈現其他既有接觸檢核資訊
- **THEN** 寬度比較 SHALL 顯示無法比較
- **AND** 系統 MUST NOT 從採用值、材料規格、鄰近 Waler 或預設值補造圖面寬度

#### Scenario: 提醒不會同步材料或幾何
- **WHEN** 圖面寬度、採用寬度與設計材料寬度不同，使用者只查看提醒而未套用
- **THEN** 三個值及正式幾何 SHALL 保持不變
- **AND** 系統 MUST NOT 自動改選材料、改寫採用值或移動接觸線
