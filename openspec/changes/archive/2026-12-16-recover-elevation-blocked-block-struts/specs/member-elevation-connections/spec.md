# member-elevation-connections 差異規格

## 閱讀導航

- **P0 現在必讀**：MODIFIED「正式候選與平面判側證據必須分開」的第一、二段（新增圖塊支撐範圍備援與選定圍令的處理）與三個新情境。
- **P1 實作前閱讀**：另兩條 MODIFIED（根因提示、連帶錯誤加註）中刪去的條款；`design.md`「前案提示的收斂」。
- **P2 需要時再讀**：主規格「同高程是必要條件而非連接保證」。本差異不修改它，相接仍須同高程。
- **可先跳過**：MODIFIED Requirement 中未改動的段落與原有情境（原文照錄，只為符合 MODIFIED 必須完整的格式）。

## MODIFIED Requirements

### Requirement: 正式候選與平面判側證據必須分開

正式連接候選、terminal competition 與候選點來源 SHALL 在最近、unique／competing、多解及 XY 合併前篩除不同高程對象。Waler 接觸面另以通過原平面 terminal 幾何資格的 member 建立判側證據；此查詢 SHALL 不分高程，只授權選出該 Waler 來源 envelope 的實體外緣。不同高程的平面 overlap MUST NOT 單獨造成工程 duplicate／significant-overlap／terminal-competition blocker。相同高程的原有 blockers、severity 與幾何條件 SHALL 維持。

BIM Strut contextual finite span（圖塊支撐由兩側圍令決定的範圍）SHALL 先只用與該 Strut 高程相容的 Waler 決定。只有同時符合下列條件時，系統 SHALL 改用全部 Waler 再以原規則決定一次：
- 同高程範圍為 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`；
- 高程篩選確實移除了至少一支 Waler。

改用全部 Waler 能唯一決定範圍時，SHALL 以此範圍建立正式 Strut；仍無法決定或多解時，SHALL 保留同高程範圍原本的結果與訊息。範圍只決定 Strut 的幾何與顯示，MUST NOT 授權連接：正式 From／To 仍只接同高程 Waler。範圍所選的 Waler 若只因高程而不能相接，SHALL 視為未連接（連接類問題），MUST NOT 另報「無法建立交點」之類的幾何錯誤。高程完整且同高程範圍可決定時，結果 SHALL 與本規則前完全相同。

unique evidence 優先、competing evidence 的有限判側權限及 member verdict 不反向撤銷已消費方向證據的單向流程 SHALL 維持。不同高程的 side-only evidence SHALL 只供接觸面選側，MUST NOT 流入正式 terminal competition 或任何關聯／限制；不同 members 中同 XY 的候選點 SHALL 可各自存在。

#### Scenario: 排除其他平面後唯一
- **WHEN** terminal 平面上有兩個合格 Waler，但只有一個與 host 同高程
- **THEN** SHALL 只在同高程集合依原有規則判斷唯一性，不保留另一高程造成的正式連接競爭；另一高程只有通過獨立平面幾何資格才可提供 side-only 判側證據

#### Scenario: 同平面仍兩解
- **WHEN** terminal 有兩個同高程且同樣合格的 Waler
- **THEN** SHALL 維持原 ambiguity，不以組別、材料、ID 或列表順序選一個

#### Scenario: 側向幾何相同但高程不同
- **WHEN** 只有不同高程 member 通過目標圍令的平面 terminal 資格，且依原 unique-first 政策有唯一可靠側向
- **THEN** SHALL 以該證據選接觸側；其高程、用途及來源仍可追溯，正式關係維持未連接

#### Scenario: 其他高程不能搶走既有正式身分
- **WHEN** terminal 已正式指向同高程 W1，另有不同高程 W2 與其平面重疊
- **THEN** W2 SHALL 可依平面資格獨立取得判側證據，但 MUST NOT 改派 W1 的 terminal、延長／移動該 member 或製造 W2 的連接競爭

#### Scenario: 圖塊支撐缺高程仍顯示

- **WHEN** 圖塊支撐 S 缺有效中心高程，兩側圍令有高程，用全部圍令可唯一決定 S 的範圍
- **THEN** S SHALL 成為正式 Strut 並顯示該範圍，兩端未連接；S 的問題 SHALL 只屬連接類，S 可加入設計分區；兩側圍令 SHALL 可用 S 判側

#### Scenario: 圖塊支撐補對高程後相接

- **WHEN** 使用者把 S 指派到與兩側圍令同高程的分區並重新驗證
- **THEN** S SHALL 依同高程範圍正式連接兩側圍令；指派到不同高程時 S SHALL 仍顯示、仍未連接、仍可改指派

#### Scenario: 清除分區高程不使支撐與角撐消失

- **WHEN** Y1A 已辨識的圖塊支撐與角撐，其中一個分區的高程被清除
- **THEN** 支撐與角撐本體 SHALL 仍存在並顯示；所有正式連接（含角撐連接）SHALL 只存在於同高程且有效的構件之間，缺高程者未連接

#### Scenario: 用全部圍令仍決定不了

- **WHEN** 上下層圍令在平面重疊又缺高程，用全部圍令決定 S 的範圍為多解或不完整
- **THEN** SHALL 保留同高程範圍原本的 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`，不建立 S，不以順序或 ID 選一個

### Requirement: 缺高程必須在問題清單以根因提示說明

只要目前辨識結果中有 Waler、Strut、Brace、CornerBrace 或 Beam 缺少有效中心高程，結果訊息 SHALL 包含恰好一則代碼為 `ELEVATION_MISSING_ROOT_CAUSE` 的訊息，並排在所有既有訊息之前。其 severity SHALL 依「不計此根因提示時」結果能否匯入決定：原本已不能匯入（含錯誤訊息、待處理人工修改、雙圍令關係等阻擋）時為 `critical`，否則為 `warning`；根因提示 MUST NOT 改變結果能否匯入。缺少有效中心高程包含：
- 未設定；
- requires_review；
- 來源無法唯一對應。

該訊息 SHALL 列出缺高程構件的數量、構件代號與原因。缺高程的範圍為目前辨識結果中的正式構件。訊息 SHALL 說明可能連帶影響連接與角撐辨識，並指出設定方式。

所有缺值都補齊後，該訊息 SHALL 消失。直接匯入、審查辨識，以及修改高程後的重新驗證，對相同輸入 SHALL 產生相同的訊息。

此提示 MUST NOT 改變任何辨識、連接、判側或高程規則，也 MUST NOT 新增保存欄位。根因提示 MUST NOT 帶構件的來源 handles 或 member_ids，以免成為個別構件的審查問題，改變設計分區的可指派性。

#### Scenario: 只缺支撐高程

- **WHEN** Y05 第三層的圍令有高程，圖塊支撐的來源沒有高程
- **THEN** 問題清單第一則 SHALL 為 `ELEVATION_MISSING_ROOT_CAUSE`，並列出這 21 支支撐（現在是正式 Strut）
- **AND** 缺高程清單 SHALL 包含這 21 支支撐

#### Scenario: 只缺高程時不改變能否匯入

- **WHEN** 結果除了缺高程之外沒有任何 `error` 或 `critical` 訊息
- **THEN** 根因提示的 severity SHALL 為 `warning`，結果仍可匯入，匯入時沿用原有的缺高程提醒

#### Scenario: 高程齊全

- **WHEN** 所有構件都有有效中心高程
- **THEN** 結果 MUST NOT 包含 `ELEVATION_MISSING_ROOT_CAUSE`，其餘訊息與本案前完全相同

#### Scenario: 補齊後消失

- **WHEN** 使用者為缺高程構件設定高程並重新驗證
- **THEN** 根因提示與所有加註 SHALL 消失，不殘留在保存狀態

### Requirement: 與缺高程有關的連帶錯誤必須加註且不得隱藏

系統 SHALL 只在能由目前事實確定與缺高程有關時，於既有錯誤的文字後附加固定說明。可加註的情況限於構件自身缺有效中心高程而造成的該構件錯誤（`design.md` 前案 A3）。

加註 MUST NOT 改變訊息的代碼、嚴重度、role、來源 handles、member_ids 或數量。系統 MUST NOT 隱藏、合併或降級任何既有錯誤。無法確定的錯誤 SHALL 維持原文。加註 MUST NOT 改變正式判側、接觸面、From／To 或任何辨識結果。

#### Scenario: 圖塊支撐因缺高程無法決定範圍

- **WHEN** 圖塊支撐 S 缺有效中心高程，只因同高程篩選而找不到圍令範圍，不篩高程時可以決定範圍
- **THEN** S SHALL 依「正式候選與平面判側證據必須分開」的範圍備援成為正式 Strut，不再產生 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`；S 因缺高程而產生的 `STRUT_NOT_CONNECTED` SHALL 加註，代碼與嚴重度不變

#### Scenario: 圍令判側失敗與缺高程有關

- **WHEN** 圍令自身缺有效中心高程，且出現 `WALER_CONTACT_FACE_UNRESOLVED`
- **THEN** 該錯誤 SHALL 加註，圍令的接觸面狀態不因加註改變

#### Scenario: 無法確定的錯誤不加註

- **WHEN** 中間柱未關聯，或角撐自身有高程但辨識失敗
- **THEN** 該錯誤 SHALL 維持原文，不加註
