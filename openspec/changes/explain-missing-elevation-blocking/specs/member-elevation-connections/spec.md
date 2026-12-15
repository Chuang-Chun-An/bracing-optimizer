# member-elevation-connections 差異規格

## 閱讀導航

- **P0 現在必讀**：兩個 ADDED Requirement 的本文。
- **P1 實作前閱讀**：各情境；`design.md` A1–A3。
- **P2 需要時再讀**：主規格「同高程是必要條件而非連接保證」「正式候選與平面判側證據必須分開」。本差異不修改它們。
- **可先跳過**：主規格其他 Requirement。

## ADDED Requirements

### Requirement: 缺高程必須在問題清單以根因提示說明

只要目前辨識結果中有 Waler、Strut、Brace、CornerBrace 或 Beam 缺少有效中心高程，結果訊息 SHALL 包含恰好一則代碼為 `ELEVATION_MISSING_ROOT_CAUSE` 的訊息，並排在所有既有訊息之前。其 severity SHALL 依「不計此根因提示時」結果能否匯入決定：原本已不能匯入（含錯誤訊息、待處理人工修改、雙圍令關係等阻擋）時為 `critical`，否則為 `warning`；根因提示 MUST NOT 改變結果能否匯入。缺少有效中心高程包含：
- 未設定；
- requires_review；
- 來源無法唯一對應。

該訊息 SHALL 列出缺高程構件的數量、構件代號與原因。缺高程的範圍包含正式構件，以及來源清冊中「因缺高程而無法以同高程圍令決定範圍、且自身缺有效高程」的圖塊支撐；後者以初始化結束後仍保留的值判斷，不採計初始化暫存值。訊息 SHALL 說明可能連帶影響支撐範圍、圍令判側與角撐辨識，並指出設定方式。

缺高程清單（Review 的 `missing_elevations`）SHALL 包含上述圖塊支撐。

所有缺值都補齊後，該訊息 SHALL 消失。直接匯入、審查辨識，以及修改高程後的重新驗證，對相同輸入 SHALL 產生相同的訊息。

此提示 MUST NOT 改變任何辨識、連接、判側或高程規則，也 MUST NOT 新增保存欄位。根因提示 MUST NOT 帶構件的來源 handles 或 member_ids，以免成為個別構件的審查問題，改變設計分區的可指派性。

#### Scenario: 只缺支撐高程

- **WHEN** Y05 第三層的圍令有高程，圖塊支撐的來源沒有高程
- **THEN** 問題清單第一則 SHALL 為 `ELEVATION_MISSING_ROOT_CAUSE`，並列出這 21 支支撐
- **AND** 缺高程清單 SHALL 包含這 21 支支撐，不再顯示 0 筆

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

系統 SHALL 只在能由目前事實確定與缺高程有關時，於既有錯誤的文字後附加固定說明。可加註的情況限於 `design.md` A1–A3：
- 圖塊支撐範圍失敗；
- 圍令判側失敗；
- 構件自身缺高程造成的錯誤。

加註 MUST NOT 改變訊息的代碼、嚴重度、role、來源 handles、member_ids 或數量。系統 MUST NOT 隱藏、合併或降級任何既有錯誤。無法確定的錯誤 SHALL 維持原文。

判斷「把缺高程構件當成只供判側的證據就能判出側別」時，只能使用既有平面判側計算。結果 MUST NOT 改變正式判側、接觸面、From／To 或任何辨識結果。

#### Scenario: 圖塊支撐因缺高程無法決定範圍

- **WHEN** 圖塊支撐只因同高程篩選而找不到圍令範圍，不篩高程時可以決定範圍
- **THEN** 該支撐的 `BIM_BLOCK_WALER_SPAN_INCOMPLETE` SHALL 加註，代碼與嚴重度不變

#### Scenario: 圍令判側失敗與缺高程有關

- **WHEN** 圍令的 `WALER_CONTACT_FACE_UNRESOLVED` 出現，而把因缺高程消失的支撐當成只供判側的證據時，該圍令可以唯一判出側別
- **THEN** 該錯誤 SHALL 加註，圍令的接觸面狀態仍維持 provisional

#### Scenario: 無法確定的錯誤不加註

- **WHEN** 中間柱未關聯，或角撐自身有高程但辨識失敗
- **THEN** 該錯誤 SHALL 維持原文，不加註
