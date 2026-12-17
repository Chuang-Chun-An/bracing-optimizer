## 閱讀導航

- **必讀**：ADDED「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」（取代 REMOVED 的「正式重新連接必須使用與辨識相同的圍令外框端點規則」：移除人工例外；保留原自動來源 scenario；新增人工端點 scenario）。
- **條件式閱讀**：MODIFIED「Review 與人工端點操作必須沿用同一連接語意」——改人工端點重播、套用前提醒時讀；改動處為第二段「與辨識相同的端點規則」、scenario「人工端點重播優先」與新增的「套用前提醒與正式結果一致」，其餘 scenario 文字不變。
- **可先跳過**：Y05 軸延伸案例、候選方向證據、Y29 重疊、pending、Waler 多解等其他 Requirement，本案不改。
- **分類**：DXF Recognition Engineering Hard Constraint 的一致性（含「接觸面未確定時不得形成正式 Brace」）；不改容差數值，不是 Solver Preference。

## ADDED Requirements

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

## MODIFIED Requirements

### Requirement: Review 與人工端點操作必須沿用同一連接語意

距離不超過 600 mm 的 direct／extension candidates SHALL 顯示為可追溯 evidence，保留 Brace 與 Waler source provenance；只有屬於兩端皆唯一且連至不同 Waler 的完整 resolution，才可顯示或選取為正式 endpoints。當任一端 ambiguous 時，Candidate Points MUST NOT 預選、建議或採用任一競爭 Waler 的交點，也不得以 source-supported endpoint 將該 Brace 表示成 formal member。超過 600 mm 的交點 MUST NOT 顯示成可採用的自動延伸候選。

Source exclusion／restore、recognition rebuild、manual endpoint replay、confirmation invalidation、Pause／Resume 與 completed import MUST 沿用既有 Review lifecycle。使用者明確採用的人工端點重播後，系統 SHALL 以目前 active sources 及與辨識相同的端點規則（見「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」，含外框量測與軸向延伸）重新推導 Waler identity，不得保存或沿用舊 Waler identity。只有重新推導後仍能唯一驗證兩端 Waler identities 且兩端不同，才可形成 formal Brace；只選取幾何點 MUST NOT 解除兩支重疊 Waler 的 identity ambiguity。套用 Brace 候選點前的「端點可能無法連接」提醒（`CANDIDATE_ENDPOINT_NOT_NEAR_WALER`）SHALL 依同一規則判斷：該端點在同高程 Waler 中可唯一接上時 MUST NOT 出現；提醒只是 warning，不阻擋套用。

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
- **AND** 依同一規則無法唯一接上時 SHALL 照舊產生該 warning（訊息格式不變）

#### Scenario: Production import 必須提供 member-level verdict

- **WHEN** 正式 DXF import 流程將 Brace terminal／contact-face 結果交給 connection finalization
- **THEN** 每支 Brace SHALL 具有 authoritative member-level verdict，明確表示完整 resolved pair 或 unresolved
- **AND** unresolved Brace MUST NOT 因缺少 committed pair 而進入 legacy nearest-Waler fallback
- **AND** legacy fallback MAY 僅供未使用正式 staged recognition contract 的既有獨立呼叫者維持相容

## REMOVED Requirements

### Requirement: 正式重新連接必須使用與辨識相同的圍令外框端點規則

**Reason**：該條只適用自動來源 Brace，並明文規定人工端點 Brace 維持現行規則（scenario「人工端點斜撐不受影響」）。使用者 2026-12-17 決定人工端點 Brace 也改用相同規則，原條文與新行為相反。

**Migration**：由 ADDED「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」取代；原有自動來源 scenario（B21 80／320 mm、改到 100 mm、一般端點不變、重疊圍令競爭）全數保留於新條文。
