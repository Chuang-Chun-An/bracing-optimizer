# 構件中心高程操作修訂

## 閱讀導航

- **P0 現在必讀（2 項）**：「四組高程視窗每次都由使用者自行勾選」「個別修改只影響選定構件且入口符合階段」。分別定義批次視窗移除來源區塊，以及個別欄位固定目標。
- **P1 實作前閱讀**：[proposal.md](../../proposal.md)「主要流程」；[design.md](../../design.md) D1、D2；連接 delta「來源整合須保留高程隔離並取消來源拆分入口」。
- **P2 需要時再讀**：主規格的「中心高程數值」「無變更與失敗」「完成匯入」及保存規格只在相關回歸時選讀；Main 成果失效、Solver 與材料可先跳過。
- **分類**：本次修改為 Product／Workflow 操作契約；既有精度、工程高程條件與保存契約維持，不新增 Engineering Hard Constraint、Solver Preference 或搜尋 Heuristic。

## MODIFIED Requirements

### Requirement: 四組高程視窗每次都由使用者自行勾選

DXF Review SHALL 在圖層、座標、雙路支撐同一設定區提供「高程」按鈕。視窗 SHALL 恰有「第一層圍令／支撐／角撐」、「第二層圍令」、「斜撐」、「托梁」四列，各有選取框及中心高程輸入。系統 MUST NOT 提供全案共用欄位或在圖層設定中另設高程。

每次開啟四列 SHALL 一律未勾選，MUST NOT 依首次／再次、未設定或既有例外自動勾選。已成功套用的組值 SHALL 可顯示於輸入欄位，從未套用者留白。沒有目前可設定構件的組 SHALL 停用且不要求輸入；不是以是否顯示在 Preview 決定可用性。未形成工程構件的來源 MUST NOT 為高程輸入而被造假成構件。

視窗 MUST NOT 提供「整合前來源的個別高程」區塊、來源選取清單、來源高程輸入或「套用此來源」操作，亦 MUST NOT 以停用控制項或空白占位保留該區塊。四組批次操作與套用／取消 SHALL 維持原有行為，不因存在來源清冊而增加可編輯對象。

#### Scenario: 初次與再次開啟相同

- **WHEN** 使用者首次開啟、關閉後重開或從磁碟續作再開高程視窗
- **THEN** 四列 SHALL 都不勾選，且不因首次／再次、未設定或既有例外自動勾選

#### Scenario: 只使用一組圍令

- **WHEN** 沒有第二層圍令構件
- **THEN** 第二層列 SHALL 停用，其他適用組可由使用者自行選取

#### Scenario: 有整合來源仍只提供四組批次設定

- **WHEN** Review 含已整合的外框／中心線來源，使用者開啟高程視窗
- **THEN** 視窗 SHALL 只提供四組批次高程及原套用／取消操作，不顯示來源區塊、來源操作或其占位
- **AND** 開啟／取消視窗 SHALL 保留構件數、來源綁定、實際高程、確認與 dirty state

### Requirement: 個別修改只影響選定構件且入口符合階段

Review 的構件工程資料 SHALL 對 Waler（含兩組）、Strut、Brace、CornerBrace、Beam 提供「中心高程（m）」個別欄位。個別成功修改 SHALL 只更新當前唯一選定構件，不回寫歷史組值或同組其他構件；之後明確批次覆蓋仍 SHALL 蓋掉該例外。

Review 個別欄位 SHALL 固定對應目前清單中唯一選定的適用構件，MUST NOT 提供切換至整合前來源或其他來源候選的操作。使用者個別高程命令 MUST NOT 接受僅存在於來源清冊、而非目前構件的目標；收到這類目標 SHALL 拒絕並提示重新選取目前構件，在解析空白或同值為 no-op 前先確認目標資格。拒絕 SHALL 保留高程、構件及來源綁定、revision、dirty、確認與結果，不得分離或重建來源。正式構件的來源綁定 SHALL 仍指向同一筆實際高程，不得因 UI 移除而產生獨立來源值。

缺少可用 replay key 的 Review member SHALL 允許當次 session 設定，UI SHALL 明示「此構件沒有可重建的來源身分，高程僅本次有效；續作後須重新設定」。暫停續作或重新辨識重建後 SHALL 顯示未設定／requires_review 並提示重設，不能從清單 key、顯示 ID 或組歷史帶回。已有 key 但發生 identity 碰撞者 MUST NOT 以此 session 例外繞過；SHALL 先修正來源，相關高程不採用、不保存。

完成匯入後，Main SHALL 僅在既有圍令、支撐、斜撐工程資訊提供同名個別欄位，MUST NOT 新增批次高程入口、托梁／角撐工程編輯畫面。手動／CAD Project 同樣 SHALL 可在這三類欄位輸入高程，不要求 DXF state 存在。畫面顯示及選取 MUST NOT 自行修改資料。

#### Scenario: Review 個別角撐與托梁

- **WHEN** 使用者在 Review 個別修改一支角撐或一個 Beam
- **THEN** 只有該實體構件 SHALL 取得新高程，支撐、第一層圍令及同 root 的其他 Beam SHALL 保持原值

#### Scenario: 完成後只編輯正式三類

- **WHEN** 使用者完成匯入或開啟既有 Project
- **THEN** 圍令、支撐、斜撐工程資訊 SHALL 可個別編輯高程，托梁／角撐不新增完成後修改入口

#### Scenario: 無 replay key 構件顯示當次有效限制

- **WHEN** Review 清單存在無可用來源 replay key 的適用 member，使用者批次或個別設定高程
- **THEN** UI SHALL 明示只在當次 session 有效及續作需重設；續作後 SHALL 顯示未設定／requires_review
- **AND** 當次明確設定可滿足該構件高程 gate，但 MUST NOT 豁免其他完成條件或身分碰撞

#### Scenario: 個別欄位固定修改整合後構件

- **WHEN** 使用者選取由外框及中心線整合的 B5，於工程資料將中心高程設為 `-3.500 m`
- **THEN** 工程資料 SHALL 不提供來源切換；B5 及其已綁定來源 SHALL 共用新高程，其他構件及歷史組值保持不變
- **AND** 系統 SHALL 沿原高程修改契約重驗關係與確認，不新增外框或中心線構件

#### Scenario: 來源識別碼不能繞過構件編輯邊界

- **WHEN** 個別高程命令收到僅存在來源清冊的來源目標，輸入可能為新值、原值或空白
- **THEN** 系統 SHALL 拒絕並提示重新選取目前構件，保留正式狀態，不執行來源分離或辨識重建

#### Scenario: 重新選取與無效草稿不串改目標

- **WHEN** 使用者編輯構件後，目標已因重新辨識或選取而失效，再提交舊草稿
- **THEN** 系統 SHALL 依既有目標／revision 檢查拒絕，不改寫另一構件或同位置來源；有效目前構件的空白及同值提交 SHALL 繼續遵守既有 no-op 契約
