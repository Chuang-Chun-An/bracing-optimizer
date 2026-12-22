## 閱讀導航

- **必讀**：ADDED「斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明」。
- **條件式閱讀**：MODIFIED「Review 與人工端點操作必須沿用同一連接語意」——只改第二段最後的套用前提醒文字，以及 scenario「套用前提醒與正式結果一致」的 AND 句，並新增兩個 scenario；其餘文字不變。改 `validate_candidate_point_pair` 時讀。
- **可先跳過**：本 capability 的端點規則（外框量測、延伸、交點）、Y05 軸延伸、Y29 重疊、pending、Waler 多解等其他 Requirement，本案不改。
- **分類**：診斷呈現；連接規則、容差、阻擋條件皆不變。不是 Solver Preference。

## ADDED Requirements

### Requirement: 斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明

初次辨識與正式重新連接中，Brace 依同高程 Waler 判定時，若某端點唯一碰到一支接觸面未正式確定（`contact_face_state` 不是 `formal`）的 Waler，該端點 MUST NOT 成為正式端點，整支 Brace 維持未連接（既有硬性規則，不變）。此時 Brace SHALL 有自己的未連接訊息：以「接到接觸面已正式確定 Waler 的端點數」決定代碼，0 端為 `BRACE_NOT_CONNECTED`、1 端為 `BRACE_ONE_END_NOT_CONNECTED`，嚴重度 error，文字沿用同代碼既有文字（辨識與重新連接各自的既有句型）。訊息句尾 SHALL 加註碰到的端點、Waler 顯示 ID 與「接觸面未確定」原因，格式與 `member-elevation-connections`「斜撐端點只因高程不能相接時必須說明高程原因」的加註相同（該 Requirement 由本 change 改名為「斜撐端點因高程或接觸面未確定不能相接時必須說明原因」）。

本條只新增說明，MUST NOT 改變連接結果、哪支 Waler 被判為端點、容差，也 MUST NOT 改變能否完成匯入：接觸面未確定的 Waler 本身已有 blocking 問題。兩端都接到正式接觸面但交點失敗時，仍沿用 `WALER_CONTACT_FINALIZE_FAILED`；有競爭或兩端同一 Waler 時，沿用既有代碼。沒有高程資料時本條同樣適用。初次辨識與正式重新連接對同一 Brace SHALL 產生相同代碼與相同加註。

此為 DXF Recognition 診斷呈現（Implementation of Engineering Hard Constraint「接觸面未確定時不得形成正式 Brace」的說明），不是 Solver Preference。

#### Scenario: 人工點選一端碰到接觸面未確定的圍令

- **WHEN** 使用者把 Y05 第一層 B5 的端點選在 W1 交點與 W9 交點並套用，W1 接觸面已確定、W9 未確定，兩者與 B5 同高程
- **THEN** B5 SHALL 維持未連接，人工來源保留
- **AND** SHALL 產生 error `BRACE_ONE_END_NOT_CONNECTED`「B5 僅一端唯一連接圍令。（終點碰到 W9，但 W9 接觸面未確定）」

#### Scenario: 兩端都碰到接觸面未確定的圍令

- **WHEN** Brace 兩端分別唯一碰到同高程、接觸面皆未確定的 W9、W10
- **THEN** SHALL 產生 error `BRACE_NOT_CONNECTED`，句尾加註「（起點碰到 W9、終點碰到 W10，但接觸面未確定）」等同時列出兩端的說明

#### Scenario: 辨識與重新連接一致

- **WHEN** 同一支 Brace 在相同 active sources 與高程下，初次辨識時一端碰到接觸面未確定的 Waler，之後執行正式重新連接
- **THEN** 兩次 SHALL 產生相同代碼與相同加註

#### Scenario: 不改變能否匯入

- **WHEN** 範例圖或 Review 中出現本條新增的 Brace 訊息
- **THEN** 該 DXF Review 能否完成匯入 SHALL 與本條實施前相同

## MODIFIED Requirements

### Requirement: Review 與人工端點操作必須沿用同一連接語意

距離不超過 600 mm 的 direct／extension candidates SHALL 顯示為可追溯 evidence，保留 Brace 與 Waler source provenance；只有屬於兩端皆唯一且連至不同 Waler 的完整 resolution，才可顯示或選取為正式 endpoints。當任一端 ambiguous 時，Candidate Points MUST NOT 預選、建議或採用任一競爭 Waler 的交點，也不得以 source-supported endpoint 將該 Brace 表示成 formal member。超過 600 mm 的交點 MUST NOT 顯示成可採用的自動延伸候選。

Source exclusion／restore、recognition rebuild、manual endpoint replay、confirmation invalidation、Pause／Resume 與 completed import MUST 沿用既有 Review lifecycle。使用者明確採用的人工端點重播後，系統 SHALL 以目前 active sources 及與辨識相同的端點規則（見「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」，含外框量測與軸向延伸）重新推導 Waler identity，不得保存或沿用舊 Waler identity。只有重新推導後仍能唯一驗證兩端 Waler identities 且兩端不同，才可形成 formal Brace；只選取幾何點 MUST NOT 解除兩支重疊 Waler 的 identity ambiguity。套用 Brace 候選點前的「端點可能無法連接」提醒（`CANDIDATE_ENDPOINT_NOT_NEAR_WALER`）SHALL 依同一規則判斷：該端點在同高程 Waler 中可唯一接上時 MUST NOT 出現；提醒只是 warning，不阻擋套用，代碼不變。提醒文字 SHALL 依該端點接不上的原因區分：端點唯一碰到的同高程 Waler 接觸面未正式確定時，寫「{Brace} {端點}碰到 {Waler}，但 {Waler} 接觸面未確定，套用後無法連接。」；端點同時接近兩支以上同高程 Waler 而無法唯一決定時，寫「{Brace} {端點}同時接近 {Waler 清單}，無法唯一決定，套用後無法連接。」；其他情況（例如離所有同高程 Waler 都太遠）維持「{Brace} {端點}距圍令內側線 {距離} mm，套用後可能無法連接。」。Strut 的提醒不變。

#### Scenario: 延伸交點可在 Review 追溯

- **WHEN** Brace 兩端各自由 600 mm 內的 direct 或軸向延伸唯一連接不同 Waler
- **THEN** Review SHALL 顯示兩端交點與各自特定有限 Waler 的 provenance
- **AND** 正式 Brace SHALL 與該完整 resolution 一致

#### Scenario: Ambiguous 端點候選不得被預選

- **WHEN** Brace 一端的最近合法位置對應兩支以上無法區分的 Waler
- **THEN** Review MAY 顯示各競爭交點作為 evidence，但 MUST NOT 將任一點標成建議或已採用的正式 endpoint
- **AND** Candidate Point 操作 MUST NOT 將該 unresolved Brace 升級為 formal Brace

#### Scenario: 超距離交點不成為自動候選

- **WHEN** Brace outward ray 與有限 Waler 的交點距離超過 600 mm
- **THEN** Review MUST NOT 將該交點列為可採用的自動軸向延伸候選

#### Scenario: 排除或復原來源會重建結果

- **WHEN** 使用者排除或復原參與 Brace terminal resolution 的 Waler source
- **THEN** 系統 SHALL 從目前 active sources 重新建立兩端 evidence 與完整性判定
- **AND** MUST NOT 保存指向已不存在來源的 stale formal connection

#### Scenario: 排除競爭 Waler 後變成唯一

- **WHEN** ambiguous 端原有 W18 與 W19 兩支競爭 Waler，使用者排除 W18 後只剩 W19 為唯一合法關係，且另一端也唯一連接不同 Waler
- **THEN** rebuild SHALL 允許建立完整 formal Brace 並採用 W19 的 resolved endpoint
- **AND** 復原 W18 後 SHALL 重新回到 unresolved 並取消該次 staged formal connection

#### Scenario: 人工端點重播優先

- **WHEN** 使用者已在既有 Review workflow 明確選擇 Brace endpoint，之後發生 recognition rebuild
- **THEN** 系統 SHALL 沿用既有 manual override replay order
- **AND** SHALL 以重播後的幾何端點、目前 active sources 與辨識相同的端點規則重新推導兩端 Waler identities，而非沿用舊 identity
- **AND** 只有重新推導的兩端 Waler identities 仍唯一且不同時才可恢復 formal Brace
- **AND** 人工幾何點 MUST NOT 靜默指定重疊 Waler 中的 winner

#### Scenario: 套用前提醒與正式結果一致

- **WHEN** 使用者選取的 Brace 候選點離 Waler 接觸線 > 250 mm，但依辨識規則（外框量測或 <= 600 mm 軸向延伸）可唯一接上同高程 Waler
- **THEN** 套用前 MUST NOT 對該端點產生 `CANDIDATE_ENDPOINT_NOT_NEAR_WALER`
- **AND** 依同一規則無法唯一接上、且原因不是接觸面未確定或競爭時，SHALL 照舊產生距離格式的 warning

#### Scenario: 套用前提醒說明接觸面未確定

- **WHEN** 使用者為 Brace 選取的終點唯一碰到同高程 Waler W9，但 W9 接觸面未正式確定（例如 Y05 第一層 B5 點選 W1 交點→W9 交點）
- **THEN** 套用前 SHALL 產生 warning `CANDIDATE_ENDPOINT_NOT_NEAR_WALER`「B5 終點碰到 W9，但 W9 接觸面未確定，套用後無法連接。」
- **AND** MUST NOT 寫成「距圍令內側線 0.0 mm」

#### Scenario: 套用前提醒說明競爭

- **WHEN** 使用者為 Brace 選取的終點同時接近同高程 W3、W5，無法唯一決定
- **THEN** 套用前 SHALL 產生 warning `CANDIDATE_ENDPOINT_NOT_NEAR_WALER`「{Brace} 終點同時接近 W3、W5，無法唯一決定，套用後無法連接。」

#### Scenario: Production import 必須提供 member-level verdict

- **WHEN** 正式 DXF import 流程將 Brace terminal／contact-face 結果交給 connection finalization
- **THEN** 每支 Brace SHALL 具有 authoritative member-level verdict，明確表示完整 resolved pair 或 unresolved
- **AND** unresolved Brace MUST NOT 因缺少 committed pair 而進入 legacy nearest-Waler fallback
- **AND** legacy fallback MAY 僅供未使用正式 staged recognition contract 的既有獨立呼叫者維持相容
