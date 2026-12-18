# Brace Axis Waler Extension Specification

## Purpose

定義 DXF Review 中已具有可靠直線工程軸的 Brace，如何在原端點未直接連接圍令時，沿各端向外軸線延伸至唯一有限 Waler 交點，同時在無解或多解時維持安全且可診斷的失敗。

## 閱讀導航

- **必讀**：「Brace 直接端點連接必須優先於軸向延伸」與「延伸結果必須一致更新正式 Brace 連接」；兩者定義每端唯一性及整支 Brace 的原子式正式提交。
- **必讀**：「Terminal evidence 必須單向支援 Waler contact-face 判定」；定義唯一端 evidence 可參與接觸側判定、ambiguous 端不得參與，以及 member verdict 不得形成循環依賴。
- **必讀**：「延伸失敗不得改變可靠 recognition 軸或提交不完整 Project」；定義 unresolved 與 blocking 行為。
- **條件式閱讀**：「Review 與人工端點操作必須沿用同一連接語意」；修改 Candidate Points、manual replay、exclusion／restore 或 Review 顯示時必讀。
- **條件式閱讀**：「斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明」；修改斜撐未連接訊息、加註或套用前提醒時必讀。
- **條件式閱讀**：「Y29 重疊 Waler 端點必須維持未解析」；處理 Y29 fixture 或 duplicate-Waler regression 時必讀。
- **可先跳過**：主規格中的 Y05 軸向延伸距離案例及其他 member role 規格；本 delta 不改 250 mm／600 mm 邊界，也不改 Strut 或 CornerBrace。

## Requirements

### Requirement: Brace 直接端點連接必須優先於軸向延伸

系統 SHALL 先沿用既有 endpoint-to-Waler direct connection：當 Brace 端點位於既有 `connection_tolerance_mm` 內時，只有該端最近合法位置可唯一識別一支有限 Waler segment，才可形成 direct terminal resolution。只有找不到任何合法 direct 候選的 Brace 端點，才可進入軸向延伸判定；若最近合法位置有兩支以上無法依既有 ambiguity boundary 區分的 Waler，該端 MUST 保持 ambiguous，MUST NOT 改走軸向延伸或以 Waler ID、DXF handle、entity order、candidate order、浮點微差選出一支。此能力 MUST NOT 套用至 Strut、CornerBrace 或其他 member role。

此 Requirement 是 DXF Recognition Hard Constraint，不是 Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 端點已可直接連接

- **WHEN** Brace 端點在既有 connection tolerance 內可唯一連接有限 Waler segment
- **THEN** 系統 SHALL 使用既有 direct connection 結果
- **AND** MUST NOT 以軸向延伸改選其他 Waler

#### Scenario: 只有未連接端進入延伸

- **WHEN** Brace 一端已唯一直接連接 Waler，另一端沒有任何合法 direct 候選
- **THEN** 系統 SHALL 保留已連接端的 resolution evidence
- **AND** SHALL 僅對沒有 direct 候選的端執行軸向延伸判定

#### Scenario: Direct 最近位置有多支 Waler

- **WHEN** Brace 端點在 direct connection tolerance 內的最近合法位置同時對應兩支以上無法區分的有限 Waler
- **THEN** 該端 MUST 標示為 ambiguous 並產生 blocking problem
- **AND** MUST NOT 以軸向延伸、候選點或任一非幾何順序打破歧義

#### Scenario: Strut 行為不變

- **WHEN** Strut 端點超出既有 Waler connection tolerance
- **THEN** 本 capability MUST NOT 沿 Strut 軸向自動延伸端點
- **AND** Strut SHALL 維持既有 connection validation behavior

### Requirement: Brace 延伸只能使用向外軸線與有限 Waler 真實交點

對具有唯一、非零長度直線工程軸的 Brace candidate，系統 SHALL 從每個未連接端點沿遠離另一端的 outward ray 搜尋 Waler。合法候選 MUST 是 outward ray 與 Waler 有限線段的實際交點；系統 MUST NOT 使用 Waler 無限延長線、反向交點、側向最近點、改變 Brace 角度或跨不同 Brace source 拼接幾何。

既有 endpoint `connection_tolerance_mm = 250 mm` 只控制 direct connection，不得同時作為軸向延伸距離。Brace 自動軸向延伸 MUST 使用獨立且具名的最大距離 600 mm：extension distance `<= 600 mm` 的真實交點可成為合法候選，`> 600 mm` 的交點 MUST 被拒絕。此 600 mm 是 Brace recognition 的保守安全邊界，不得改變 Strut、CornerBrace 或其他 role 的連接 tolerance。

#### Scenario: Y05 型來源端點停在圍令前

- **WHEN** 可靠 Brace 軸的 source-supported endpoint 距離有限 Waler 超過既有 250 mm direct connection tolerance，但 extension distance `<= 600 mm`，且 outward ray 與該 Waler segment 有真實交點
- **THEN** 系統 SHALL 將該交點納入合法延伸候選
- **AND** MUST NOT 只因間距超過 direct connection tolerance 而拒絕

#### Scenario: 軸向交點恰好位於 600 mm

- **WHEN** 未連接 Brace 端點的 outward ray 在 extension distance `= 600 mm` 處唯一命中有限 Waler segment
- **THEN** 該交點 SHALL 是合法軸向延伸候選

#### Scenario: 軸向交點超過 600 mm

- **WHEN** 未連接 Brace 端點的 outward ray 只在 extension distance `> 600 mm` 處命中有限 Waler segment
- **THEN** 該交點 MUST NOT 成為合法軸向延伸候選
- **AND** 系統 SHALL 保留 source-supported endpoint

#### Scenario: 只與 Waler 無限延長線相交

- **WHEN** Brace outward ray 與某 Waler 的無限直線相交，但交點落在 Waler finite segment 之外
- **THEN** 該 Waler MUST NOT 成為延伸候選

#### Scenario: Waler 位於端點內側方向

- **WHEN** Waler 交點位於 Brace 端點朝向另一端的 inward direction
- **THEN** 系統 MUST NOT 反向縮短或穿過 Brace 來建立該端連接

### Requirement: 每個延伸端必須取得唯一最近的有限 Waler

系統 SHALL 先排除 extension distance `> 600 mm` 的交點，再依 Brace outward ray 上的非負 extension distance 排序合法有限 Waler intersections，並以最先遇到的位置作為 connection boundary。若最近合法位置只有一支可識別 Waler，系統 SHALL 選用該 Waler；位於其後的合法 Waler 不得覆寫最先交點。若最近合法位置有兩支以上 Waler 且依既有 Waler connection ambiguity tolerance 無法唯一區分，該端 MUST 保持未連接並產生 blocking ambiguity，不得依 Waler ID、entity order 或 candidate order 任選。超過 600 mm 的交點不得單獨造成歧義，也不得覆寫 600 mm 內的合法唯一交點。

#### Scenario: 射線依序穿越兩支 Waler

- **WHEN** 同一 outward ray 先與 W1 finite segment 相交，之後才與 W2 finite segment 相交，兩者 extension distance 皆 `<= 600 mm`，且 W1 交點唯一
- **THEN** 系統 SHALL 連接 W1
- **AND** MUST NOT 跳過 W1 改連 W2

#### Scenario: 最近位置有無法區分的多支 Waler

- **WHEN** 兩支以上 Waler 在 600 mm 內的最近交點距離落入既有 ambiguity boundary
- **THEN** 系統 MUST 將該端標示為 ambiguous 並阻止完成正式連接
- **AND** MUST NOT 以輸入順序、Waler ID 或 DXF handle 打破工程歧義

#### Scenario: 唯一合法交點後方存在超距離 Waler

- **WHEN** W1 在 600 mm 內形成唯一合法交點，而 W2 的交點超過 600 mm，即使兩者距離差落入 ambiguity tolerance
- **THEN** 系統 SHALL 連接 W1
- **AND** W2 MUST NOT 使該端變成 ambiguous

#### Scenario: 等價輸入順序不影響選擇

- **WHEN** Brace start/end 表示反轉或 Waler collection order 改變，但 WCS geometry 等價
- **THEN** 系統 SHALL 產生等價的兩端 Waler 關係與正式 Brace geometry

### Requirement: 延伸結果必須一致更新正式 Brace 連接

每一端的 direct／extension resolution SHALL 先保存為該次 staged recognition 的 terminal evidence，不得各自直接改寫部分正式 Brace。只有下列條件全部成立時，系統才 SHALL 一次更新兩個正式 endpoints、`FromWaler`、`ToWaler` 與完整 formal Brace geometry：start 與 end 各自恰好具有一筆唯一 terminal evidence；任一端均無 blocking terminal issue；兩端連接至不同且可識別的有限 Waler；兩端 Waler 的 selected contact face 均已正式完成而非 provisional；Brace 軸線與兩個 selected contact faces 各自具有合法有限交點；且以兩個交點形成的提交後 Brace 長度符合既有合法長度規則。

若任一上述條件未成立，包含任一端為零解／ambiguous、兩端指向同一 Waler、任一 selected contact face 尚未正式完成、缺少合法有限交點或提交後長度不合法，整支 Brace MUST 維持 unresolved 並產生 blocking validation：任何單端成功結果、source-supported endpoint、provisional axis 或 Candidate Point 均不得單獨成為部分正式 Brace truth。world／local geometry、Candidate Points、connection diagnostics、Review state 與 Project conversion MUST 使用同一份完整性判定；不得同時保留來源端點與 resolution endpoint 兩套正式 truth，也不得在 Candidate Points 顯示超過 600 mm 的自動軸向延伸候選。

此 Requirement 是 DXF Recognition Hard Constraint，不改變 Project schema 或 Solver 規則。

#### Scenario: 兩端皆由延伸完成

- **WHEN** Brace 兩個 source-supported endpoints 各自沿 outward ray 在 600 mm 內唯一命中不同有限 Waler
- **THEN** 系統 SHALL 以兩個交點一次建立完整 Waler-to-Waler formal Brace
- **AND** SHALL 清除該 Brace 的 not-connected connection error

#### Scenario: 一端直接連接、一端延伸

- **WHEN** Brace 一端唯一直接連接 W1，另一端沿 outward ray 在 600 mm 內唯一命中不同的 W2
- **THEN** 系統 SHALL 以兩端 resolution evidence 一次建立完整 Waler-to-Waler formal Brace
- **AND** 正式 geometry SHALL 同時採用 W1 與 W2 的 resolved endpoints

#### Scenario: 一端成功而另一端無解

- **WHEN** Brace 一端可唯一直接連接或合法延伸，另一端找不到 600 mm 內的唯一有限 Waler
- **THEN** 系統 SHALL 保留成功端與未成功端的 evidence 供 Review 追溯
- **AND** 整支 Brace MUST 維持 unresolved，不得提交單端 connection 或混合正式／來源 endpoints
- **AND** SHALL 以 blocking validation 阻止完成 import

#### Scenario: 一端成功而另一端 ambiguous

- **WHEN** Brace 一端只有一支合法 Waler，另一端最近合法位置有兩支以上無法區分的 Waler
- **THEN** 系統 SHALL 保留唯一端及競爭端的 evidence 供 Review 追溯
- **AND** 整支 Brace MUST 維持 unresolved，不得把唯一端或任一競爭端提交為部分正式 connection

#### Scenario: 兩端指向同一支 Waler

- **WHEN** direct／extension evidence 使 Brace 兩端都指向同一 Waler
- **THEN** 系統 MUST NOT 將該結果視為合法 Waler-to-Waler Brace
- **AND** SHALL 產生 blocking connection validation 並維持整支 Brace unresolved

#### Scenario: 任一 Waler contact face 尚未正式完成

- **WHEN** Brace start／end 均具有唯一且不同的 Waler terminal evidence，但任一端 Waler 仍只有 provisional geometry，尚未產生 selected formal contact face
- **THEN** 整支 Brace MUST 維持 unresolved 並產生 blocking validation
- **AND** 系統 MUST NOT 以 provisional Waler axis／face 建立正式 endpoint、`FromWaler`、`ToWaler` 或 formal Brace geometry

#### Scenario: Selected contact face 沒有合法有限交點

- **WHEN** Brace 兩端 Waler contact faces 已正式完成，但 Brace 軸線與任一 selected contact face 沒有合法有限交點
- **THEN** 整支 Brace MUST 維持 unresolved 並產生 blocking validation
- **AND** MUST NOT 只提交另一端的合法交點或改用無限延長線建立端點

#### Scenario: 提交後 Brace 長度不合法

- **WHEN** Brace 軸線與兩個 selected contact faces 均有有限交點，但兩交點形成的提交後 Brace 長度不符合既有合法長度規則
- **THEN** 整支 Brace MUST 維持 unresolved 並產生 blocking validation
- **AND** MUST NOT 提交任一單端 endpoint 或部分 connection

### Requirement: 延伸失敗不得改變可靠 recognition 軸或提交不完整 Project

若任一端找不到合法 finite Waler、最近合法候選 ambiguous、軸為零長度／不可靠，或兩端無法形成不同 Waler 的完整關係，系統 SHALL 保留原本的 reliable recognition geometry 與 source identity 作為 staged Review evidence，但 MUST 將該 member 明確標示為 unresolved，而不是 formal Brace。blocking problem SHALL 指出 Brace identity、失敗端別、失敗類型；多解時還 SHALL 列出所有參與最近等價位置的競爭 Waler identities。

unresolved Brace MUST 留在 staged DXF Review，不得產生 Project Brace row、Waler forbidden point 或 Solver input，也不得修改既有 committed Project 或 Solver result。系統 SHALL 沿用或細化既有 `BRACE_NOT_CONNECTED`、`BRACE_ONE_END_NOT_CONNECTED`、`AMBIGUOUS_WALER_CONNECTION` 與 `AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION` blocking behavior；錯誤碼的實作選擇不得降低上述資訊與阻擋條件。

#### Scenario: Outward ray 找不到 Waler

- **WHEN** Brace 未連接端的 outward ray 不與任何 extension distance `<= 600 mm` 的有限 Waler segment 相交
- **THEN** 系統 SHALL 保留該端的 source-supported endpoint 作為 Review evidence
- **AND** SHALL 回報未連接 blocking problem並維持整支 Brace unresolved

#### Scenario: 多解問題列出競爭 identities

- **WHEN** Brace 任一端的最近合法位置對應 W18 與 W19 且兩者無法唯一區分
- **THEN** blocking problem SHALL 識別該 Brace、該端及 W18／W19
- **AND** MUST NOT 只回報其中一支 Waler 或把另一支隱藏為一般候選

#### Scenario: 延伸失敗保留既有 committed state

- **WHEN** DXF Review 中的 Brace validation 因無解、超距離、歧義或不完整兩端關係而失敗
- **THEN** 使用者 MUST 無法以該 unresolved Brace 完成正式 import
- **AND** 既有 ProjectDataModel 與 committed Solver result MUST 保持不變

#### Scenario: Unresolved Brace 不形成下游工程資料

- **WHEN** staged Review 中仍存在 unresolved Brace
- **THEN** 該 Brace MUST NOT 產生 Project row、Waler forbidden point 或 Solver input
- **AND** source-supported geometry SHALL 僅作 Review evidence，不得被下游視為 formal geometry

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

### Requirement: Y05 Brace 軸延伸案例必須穩定成立

Y05 中 whole-axis recognition 已成功、但來源端點停在 Waler 前的 Brace SHALL 以實際 WCS geometry 驗證本 capability。至少 MUST 涵蓋兩端各約延伸 425 mm 才分別命中 W1／W2 的 root `9E9`，以及一端已連接 W4、另一端在目前 fixture 約延伸 503 mm（歷史觀測約 528 mm）命中 W5 的 root `B9C`；這些觀測值皆不得超過 600 mm，且不是新的全域工程 tolerance。另須以超過 600 mm 的等價案例證明系統不會為完成連接而長距離延伸。

#### Scenario: Y05 root 9E9 兩端延伸

- **WHEN** 系統辨識與 Y05 root `9E9` 等價的 Brace whole axis 及 W1／W2 finite geometry
- **THEN** 系統 SHALL 沿兩端 outward ray 分別建立 W1 與 W2 交點
- **AND** 結果 SHALL 為完整連接的一支 Brace，而不是 `BRACE_NOT_CONNECTED`

#### Scenario: Y05 root B9C 補齊單一未連接端

- **WHEN** 系統辨識與 Y05 root `B9C` 等價的 Brace，其中一端已直接連接 W4，另一端 outward ray 在 600 mm 內唯一命中 W5
- **THEN** 系統 SHALL 保留 W4 並完成 W5 端連接
- **AND** 結果 SHALL 不再是 `BRACE_ONE_END_NOT_CONNECTED`

#### Scenario: Y05 型長距離交點不得自動延伸

- **WHEN** 與 Y05 Brace 等價的 reliable whole axis 只能在超過 600 mm 處命中有限 Waler
- **THEN** 系統 MUST 保留 source-supported endpoint
- **AND** SHALL 維持既有未連接 blocking validation

### Requirement: 候選方向證據必須與正式連接 identity 分權

每一個依既有 direct／axis-extension 資格成立的 Brace terminal-to-Waler candidate relation SHALL 可保存為只供該候選 Waler contact-face finalization 使用的 side-only evidence。端點層級唯一且合法的 terminal relation SHALL 另建立正式 identity evidence；即使同一 Brace 因另一端無解、ambiguous 或其他 member-level 條件失敗而整體 unresolved，該唯一 identity evidence 與其方向 evidence 仍 SHALL 保持有效。

若某端 ambiguous，系統 MUST 保留所有 competing Waler identities 並阻止該端建立正式 identity；但各合法 candidate relation 的非退化 Waler-to-member 方向 SHALL 可分別支援對應 Waler 的 contact-face 判定。Side-only evidence MUST NOT 建立 Brace 正式 endpoint、`FromWaler`／`ToWaler`、Candidate Point adoption、forbidden point、Project row 或 Solver input，也 MUST NOT 被解讀為 Brace 同時連接所有候選 Waler。

Waler contact-face finalization MUST 對同一 Waler 採 unique-first precedence：若存在任何可靠 unique direction evidence，Brace 的 competing side-only evidence MUST NOT 參與接觸側選擇；若其方向與 authoritative unique result 相反，系統 SHALL 保留 unique result 並產生不阻擋、可追溯至 Waler 與兩類 member sources 的 warning。只有該 Waler 沒有任何可靠 unique evidence 時，Brace competing side-only evidence 才可參與接觸側選擇。

Waler contact-face finalization SHALL 只消費目前 candidate／identity direction evidence 及既有 Waler envelope facts；其後建立的 member-level verdict 只控制 Brace 是否成為 formal member，MUST NOT 回頭新增、移除或改派 evidence，也 MUST NOT 影響已由 evidence 判定的 Waler contact face。資料依賴 MUST 維持 `terminal candidates -> Waler contact-face finalization -> Brace member-level verdict`，不得形成由 verdict 或已選 contact face 回饋候選 identity 的循環。

此 Requirement 是 DXF Recognition／Workflow contract，不改變 Waler envelope 規則、Solver Preference 或 Project schema。

#### Scenario: Brace 整體 unresolved 仍保留唯一端側向 evidence

- **WHEN** Brace start 對 W16 具有唯一合法 terminal evidence，而 end 因其他原因使整支 Brace unresolved
- **THEN** W16 contact-face finalization SHALL 仍可使用該 start evidence 判定 member-side
- **AND** Brace unresolved verdict MUST NOT 移除或降級該 evidence

#### Scenario: Ambiguous 端可提供不具連接權限的候選方向

- **WHEN** Brace end 同時對 W18 與 W19 形成無法區分的 terminal candidates
- **THEN** 該 end SHALL 可為 W18 與 W19 分別建立不具連接權限的 side-only evidence
- **AND** W18／W19 contact-face finalization SHALL 可各自使用該 evidence 判定支撐側
- **AND** Brace end MUST 維持 identity ambiguous，不得正式連到 W18 或 W19

#### Scenario: Ambiguous 端不得建立正式連接 identity

- **WHEN** Brace end 同時對 W18 與 W19 形成無法區分的 terminal candidates
- **THEN** 該 end MUST NOT 為 W18 或 W19 建立具有正式連接權限的 identity evidence
- **AND** 該 end SHALL 可為每一支合法候選 Waler 建立不具連接權限的 side-only evidence
- **AND** W18／W19 contact-face finalization SHALL 只可使用其方向語意，不得把它解讀為正式 Brace connection

#### Scenario: Unique evidence 優先於 Brace competing direction

- **WHEN** Waler A 已有指向上側的可靠 unique evidence，且 ambiguous Brace candidate 另對 A 提供指向下側的 competing side-only evidence
- **THEN** A SHALL 保留由 unique evidence 決定的上側正式接觸面
- **AND** competing evidence MUST NOT 使 A 變成 contact-face ambiguous
- **AND** 系統 SHALL 產生 warning 並保留 A、unique member sources 與 competing Brace sources 的 provenance

#### Scenario: Member-level verdict 不回饋 contact-face 判定

- **WHEN** terminal evidence 已完成 Waler contact-face finalization，之後 Brace member-level verdict 因 contact face、交點、長度或另一端問題判定 unresolved
- **THEN** verdict MUST NOT 回頭改變任何 Waler contact face 或重新分配 terminal evidence
- **AND** rebuild SHALL 從目前 active sources 重新依相同單向順序計算，而不是循環重試至某個 Brace 成為 formal

#### Scenario: Y29 B15 的唯一端與 ambiguous 端分流

- **WHEN** Y29 B15 start 唯一對應 W16，而 end 同時對應 W18 與 W19
- **THEN** W16 SHALL 可使用 B15 start evidence 完成其 contact-face 判定
- **AND** W18 與 W19 SHALL 可各自使用 B15 end 的 side-only evidence 完成其接觸側判定
- **AND** B15 整體 SHALL 維持 unresolved

#### Scenario: Waler contact face 已完成仍不得繞過 Brace identity ambiguity

- **WHEN** 一個 ambiguous Brace end 的所有候選 Waler 均已由 side-only evidence 完成 formal contact face
- **THEN** Brace MUST 仍等到該端只剩唯一合法 identity 後才可進行 atomic formal commit
- **AND** 系統 MUST NOT 以已選 contact face、距離或候選順序挑選其中一支 Waler

### Requirement: Y29 重疊 Waler 端點必須維持未解析

Y29 未人工調整編號的 B15（Brace source handle `71E`）SHALL 作為重疊 Waler terminal regression。當其一端唯一連接 W16、另一端同時對應 W18（source handle `69F`）與 W19（source handle `720`）時，系統 MUST 回報 blocking ambiguity 並維持整支 B15 unresolved；來源輪廓推得的 P02 只可保留為 source-supported evidence，不得成為 formal endpoint。當 active sources 中只剩唯一 W19 且其 selected formal contact face 已完成時，系統 SHALL 依既有規則取 Brace 軸線與 W19 selected formal contact face 的合法有限交點作為 resolved endpoint；此 fixture 預期該交點在既有具名 `endpoint_tolerance_mm` 內等價於 P07，而 P07 可由 P04／P06 在軸線上的中點描述。

此 Requirement 是 DXF regression contract；P01、P02、P04、P06、P07 為該 fixture 的可追溯點位名稱，不是新的全域幾何演算法或 tolerance。系統 MUST NOT 將「取 P04／P06 中點」實作成端點計算方法；P07 只用來驗證既有軸線／selected formal contact-face 交點結果。

#### Scenario: W18 與 W19 同時存在

- **WHEN** Y29 B15 source `71E` 的終端最近合法位置同時對應 active W18 source `69F` 與 W19 source `720`
- **THEN** 系統 SHALL 回報包含 B15、該端、W18 與 W19 identities 的 blocking ambiguity
- **AND** P02 與 P07 均 MUST NOT 成為該端的正式 endpoint
- **AND** B15 MUST 維持 unresolved，即使另一端已唯一對應 W16

#### Scenario: 只剩唯一 W19

- **WHEN** W18 source `69F` 被排除或不存在，B15 兩端分別唯一對應 W16 與 W19，且 W19 selected formal contact face 已完成
- **THEN** 系統 SHALL 建立完整 formal B15
- **AND** W19 端 SHALL 採用 Brace 軸線與 W19 selected formal contact face 的合法有限交點，而不是突出 Waler 的 P02
- **AND** 該 fixture 交點 SHALL 在 `endpoint_tolerance_mm` 內等價於 P07
- **AND** MUST NOT 以直接計算 P04／P06 中點取代既有交點規則

#### Scenario: 輸入順序不影響歧義結果

- **WHEN** W18／W19 collection order、DXF entity order 或 B15 start／end 表示反轉，但 WCS geometry 與 active source identities 等價
- **THEN** 系統 SHALL 產生等價的 unresolved result、競爭 identities 與 blocking status
- **AND** MUST NOT 因順序不同而採用 W18、W19、P02 或 P07

### Requirement: 正式連接失敗不得抹除可靠 Brace 軸線資格

當 Brace 已由唯一可追溯來源取得可靠 recognition axis 時，正式 Waler 連接失敗 SHALL NOT 使該軸線在 Review eligibility 或 non-committing probe 中失去幾何資格。

此規則 MUST NOT 建立正式 From／To、採用延伸端點，或把 `selection_source` 直接改回正式成功狀態。

#### Scenario: Atomic connection 失敗但軸線可靠

- **WHEN** Brace 因另一端缺失而清除正式 From／To
- **AND** 原 recognition axis 仍有唯一來源及可靠幾何證據
- **THEN** 系統 SHALL 保留該 axis 作為 Review member eligibility 證據
- **AND** MUST NOT 將它視為已完成正式連接

### Requirement: Brace pending 必須遵守既有完整關係硬條件

Brace 的跨高程 probe SHALL 重用既有 direct、finite intersection、ambiguity、same-Waler 與 axis-extension 規則。只有完整兩端、唯一、不同 Waler 且每個必要 axis-extension `<= 600 mm` 時，才可形成 `unique_complete` probe outcome。

#### Scenario: 唯一其他高程完整成立

- **WHEN** 目前高程無法完成正式連接
- **AND** 另一既有高程的兩端各有唯一合法 Waler，且符合 `600 mm` 規則
- **THEN** probe MAY 回報 `unique_complete`
- **AND** MUST NOT 保存 Waler identities 或 adopted endpoints

#### Scenario: 任一端缺失

- **WHEN** 任一端在所有既有高程都沒有合法 Waler
- **THEN** Brace SHALL 維持 blocking connection error
- **AND** MUST NOT 顯示 pending

#### Scenario: 超過六百毫米

- **WHEN** 任一必要 axis-extension 超過 `600 mm`
- **THEN** Brace SHALL 維持 blocking error
- **AND** MUST NOT 顯示 pending

#### Scenario: 同一 Waler

- **WHEN** 兩端只會解析至同一 Waler
- **THEN** Brace SHALL 維持 same-Waler blocking error
- **AND** MUST NOT 顯示 pending

### Requirement: Waler 多解優先於 pending

任何 Brace endpoint 的 Waler 多解 SHALL 維持 blocking ambiguity，並優先於 pending presentation。

#### Scenario: 歷史 Y29_test B15 的 W18／W19 歧義

- **WHEN** `Y29_test.dxf` B15 同一端同時具有 W18 與 W19 合法候選
- **THEN** 系統 SHALL 維持 blocking ambiguity
- **AND** MUST NOT 降為 pending

#### Scenario: Y29 第一層 B15

- **WHEN** 系統評估 Y29 第一層 fixture 的 B15
- **THEN** 系統 SHALL 使用該 fixture 的實際來源與 Waler 集合
- **AND** MUST NOT 套用歷史 `Y29_test.dxf` B15 的 W18／W19 結論

### Requirement: 正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則

正式重新連接（改高程後、選取候選點後、人工端點重播後的重新連接；圍令接觸調整平移過的斜撐在之後的正式重新連接中亦同）判斷 Brace 端點接哪支 Waler 時，不論 Brace 來源（`auto`、`unresolved`、`cad_manual`、`manual_candidate_points`、`waler_contact_adjustment` 等），SHALL 使用與初次辨識相同的端點規則：直接相接的距離量測對象是 Waler 外框的兩個面（由 Waler 正式資料的中心線與唯一寬度重建；雙圍令沿用其實體面），而不是只量到 Waler 正式接觸線；找不到直接相接時，SHALL 沿用相同的向外軸線延伸、競爭判定與雙圍令優先規則。兩端各自唯一、不同，且兩支 Waler 的接觸面皆已正式確定（`contact_face_state == "formal"`）時，正式端點 SHALL 取在該 Waler 正式接觸線與 Brace 軸線的交點；MUST NOT 以端點垂直投影到接觸線的點作為正式端點。任一端只接到接觸面未正式確定的 Waler 時，整支 Brace SHALL 維持未連接。

篩選順序、容差數值、整支原子連接與訊息代碼 MUST NOT 改變。Waler 沒有可用中心線、寬度不唯一、正式線為人工修補，或正式接觸線已不在「中心線 ± 寬度／2」上時，SHALL 以其正式線作為唯一量測對象。人工來源 Brace 連接失敗時，SHALL 保留其人工 `selection_source`。

在相同 active sources 與相同高程下，同一支自動來源 Brace 的初次辨識與正式重新連接 SHALL 得到相同的兩端 Waler identity、相同的整支結果與相同的訊息代碼；人工端點 Brace 以其人工端點作為 Brace 軸線套用同一規則。

#### Scenario: 端點落在圍令本體內但離接觸線超過直接相接容差
- **WHEN** Brace 終點落在同高程 Waler 本體內，離其遠側面 80 mm、離其正式接觸線 320 mm（y29 B21 與 W6，高程皆 0 m）
- **THEN** 正式重新連接 SHALL 判定終點直接接到該 Waler，與初次辨識相同
- **AND** 起點若只碰到不同高程 Waler，整支 Brace SHALL 依原子規則維持未連接，代碼為 `BRACE_ONE_END_NOT_CONNECTED`

#### Scenario: 改到另一層高程後接到該層圍令
- **WHEN** 使用者把上述 Brace 改到與第二層 W13、W9 相同高程（100 mm）並重新連接
- **THEN** Brace SHALL 兩端分別接 W9、W13，終點取在 W13 正式接觸線上
- **AND** 第一層 W6 因高程不同 MUST NOT 參與判斷

#### Scenario: 一般端點結果不變
- **WHEN** Brace 端點位於 Waler 正式接觸線附近（Y05 第一層、Y1A 範例圖的斜撐，或使用者選取推薦候選點對）
- **THEN** 正式重新連接的兩端 Waler 與現行結果 SHALL 相同，端點差 <= 1 mm

#### Scenario: 重疊圍令競爭仍維持未解析
- **WHEN** Brace 端點對兩支以上同高程 Waler 形成無法區分的直接相接關係（例如平面重疊的兩支圍令）
- **THEN** 該端 SHALL 維持 ambiguous，整支 Brace 維持未連接，產生原有的競爭訊息
- **AND** MUST NOT 因改量外框而選出任一支

#### Scenario: 人工點選位置離圍令 250 至 600 mm
- **WHEN** 使用者人工選取的 Brace 端點離同高程 Waler 外框 > 250 mm，且沿 Brace 軸線向外 <= 600 mm 唯一遇到該 Waler
- **THEN** 正式重新連接 SHALL 以軸向延伸接上該 Waler，端點取在軸線與正式接觸線交點
- **AND** SHALL 產生 `BRACE_AXIS_EXTENDED_TO_WALER` 提示

#### Scenario: 人工點選位置不在接觸線上
- **WHEN** 使用者人工選取的 Brace 端點在接觸線 250 mm 內，但不在接觸線上
- **THEN** 正式端點 SHALL 為 Brace 軸線（兩個人工端點連線）與正式接觸線的交點
- **AND** MUST NOT 為端點垂直投影到接觸線的點

#### Scenario: 人工點選接到接觸面未確定的圍令
- **WHEN** 使用者人工選取的 Brace 一端只接到接觸面未正式確定的 Waler（例如 Y05 第一層 B5、B6 點選 W9 交點）
- **THEN** 整支 Brace SHALL 維持未連接
- **AND** Brace 的 `selection_source` SHALL 維持人工來源

### Requirement: 斜撐只因端點碰到接觸面未確定的圍令而未連接時必須在斜撐訊息說明

初次辨識與正式重新連接中，Brace 依同高程 Waler 判定時，若某端點唯一碰到一支接觸面未正式確定（`contact_face_state` 不是 `formal`）的 Waler，該端點 MUST NOT 成為正式端點，整支 Brace 維持未連接（既有硬性規則，不變）。此時 Brace SHALL 有自己的未連接訊息：以「接到接觸面已正式確定 Waler 的端點數」決定代碼，0 端為 `BRACE_NOT_CONNECTED`、1 端為 `BRACE_ONE_END_NOT_CONNECTED`，嚴重度 error，文字沿用同代碼既有文字（辨識與重新連接各自的既有句型）。訊息句尾 SHALL 加註碰到的端點、Waler 顯示 ID 與「接觸面未確定」原因，格式與 `member-elevation-connections`「斜撐端點因高程或接觸面未確定不能相接時必須說明原因」的加註相同。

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
