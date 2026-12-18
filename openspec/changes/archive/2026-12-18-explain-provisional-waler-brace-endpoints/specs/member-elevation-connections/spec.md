## 閱讀導航

- **必讀**：ADDED「斜撐端點因高程或接觸面未確定不能相接時必須說明原因」（取代 REMOVED 的「斜撐端點只因高程不能相接時必須說明高程原因」，其餘文字搬移不變）第二段「MUST NOT 加註高程原因」之後的兩句（接觸面未確定時兩個原因並列），與 scenario「高程不同且接觸面未確定時兩個原因都寫」（取代上一案的「接觸面未確定的圍令不加註高程」）。
- **條件式閱讀**：`brace-axis-waler-extension` 本 change 的 ADDED「斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明」（同高程情況）。
- **可先跳過**：本 Requirement 其他 scenario 文字不變；其他 Requirement 不變。
- **分類**：訊息呈現；不改高程篩選規則與連接結果，不是 Solver Preference。

## ADDED Requirements

### Requirement: 斜撐端點因高程或接觸面未確定不能相接時必須說明原因

Brace 正式連接 SHALL 照舊先篩除不同高程或缺高程的 Waler，再依原規則判斷唯一性、競爭與整支原子連接；本條 MUST NOT 改變任何連接結果、訊息代碼、嚴重度或阻擋條件。

對每個未相接的 Brace 端點，系統 SHALL 另以全部 Waler、相同幾何規則與容差判斷該端點；若此時該端點會**唯一**接到某支 Waler，且該 Waler 是因高程（不同或任一方缺有效高程）被篩除，系統 SHALL 在該 Brace 的連接訊息中加註：端點名稱、該 Waler 顯示 ID，以及雙方高程（缺值顯示「未設定」）。不分高程時仍無圍令、仍有多支競爭，或該 Waler 與 Brace 同高程時，MUST NOT 加註高程原因。該 Waler 的接觸面未正式確定（`contact_face_state` 不是 `formal`，任何高程都不能作為端點）時，高程不是唯一原因：加註 SHALL 同時寫出高程不同與接觸面未確定，格式「（{端點}碰到 {Waler}，但高程不同：斜撐 {高程}、圍令 {高程}，且 {Waler} 接觸面未確定）」。同高程而只因接觸面未確定接不上的端點，依 `brace-axis-waler-extension`「斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明」加註「（{端點}碰到 {Waler}，但 {Waler} 接觸面未確定）」。此處「相同幾何規則」指所有 Brace（含人工端點 Brace）使用與初次辨識相同的圍令外框端點規則（見 `brace-axis-waler-extension`「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」）。

初次辨識與正式重新連接在相同高程狀態下，對同一 Brace SHALL 得到相同的連接結果、相同的訊息代碼與相同的高程加註。

#### Scenario: 兩端只因高程不能相接
- **WHEN** 0 mm 的 Brace 兩端在不分高程時各唯一接到 100 mm 的 W3、W5
- **THEN** Brace SHALL 維持兩端未連接，訊息代碼與嚴重度不變
- **AND** 訊息 SHALL 說明起點碰到 W3、終點碰到 W5，但高程不同（斜撐 0.000 m、圍令 0.100 m）

#### Scenario: 一端同高程相接，另一端高程不同
- **WHEN** Brace 起點唯一接到同高程 W1，終點只在不分高程時唯一接到不同高程 W5
- **THEN** 依原子規則整支未連接，代碼仍為 `BRACE_ONE_END_NOT_CONNECTED`
- **AND** 訊息 SHALL 加註終點碰到 W5 但高程不同

#### Scenario: 不分高程仍無法唯一
- **WHEN** 某端點不分高程時沒有 Waler，或有兩支以上競爭
- **THEN** 系統 MUST NOT 加註高程原因，訊息與現行相同

#### Scenario: 改到正確高程後相接
- **WHEN** 使用者把上述 Brace 改到 100 mm 分區並重新連接
- **THEN** Brace SHALL 依原規則相接 W3、W5，不再有高程加註

#### Scenario: 辨識與重新連接一致
- **WHEN** y29第一層辨識完成後，在高程未改變的情況下執行正式重新連接
- **THEN** 每支 Brace 的連接結果、訊息代碼與高程加註 SHALL 與辨識當下相同，包含 B21（兩者皆為終點接 W6、起點因高程未接，代碼 `BRACE_ONE_END_NOT_CONNECTED`）

#### Scenario: 人工端點斜撐的高程加註
- **WHEN** 使用者人工選取的 Brace 終點只在不分高程時、依辨識規則（含外框量測或 <= 600 mm 軸向延伸）唯一接到不同高程的 Waler
- **THEN** Brace 的未連接訊息 SHALL 加註終點碰到該 Waler 但高程不同
- **AND** 該 Brace 的高程待補試算 SHALL 以同一規則判斷

#### Scenario: 高程不同且接觸面未確定時兩個原因都寫
- **WHEN** Brace 起點只在不分高程時唯一碰到不同高程的 Waler，且該 Waler 的接觸面未正式確定（如 y29第一層 B28、B29 起點碰到 W15：斜撐 0.000 m、W15 0.100 m）
- **THEN** 訊息代碼與嚴重度不變
- **AND** 加註 SHALL 為「（起點碰到 W15，但高程不同：斜撐 0.000 m、圍令 0.100 m，且 W15 接觸面未確定）」
- **AND** 辨識與正式重新連接 SHALL 產生相同加註

## REMOVED Requirements

### Requirement: 斜撐端點只因高程不能相接時必須說明高程原因

**Reason**：其中「接觸面未確定的圍令不加註高程」改為兩個原因並列（使用者 2026-12-18 決定）；scenario 名稱與內容需改變，因此以新名稱「斜撐端點因高程或接觸面未確定不能相接時必須說明原因」取代。

**Migration**：其餘規則與 scenario 原文搬到新 Requirement，不變；只有該 scenario 改為「高程不同且接觸面未確定時兩個原因都寫」。
