# dxf-waler-contact-face-recognition Delta

## 閱讀導航

- **P0 現在必讀**：「Waler 來源辨識必須保留完整構件 envelope」新增散線資格及單線相容邊界。
- **P1 實作前閱讀**：「可靠 Waler envelope 的代表寬度必須使用正交間距」及新散線 spec；設計 D4 說明共同 truth。
- **P2 需要時再讀**：主規格的支撐側、unique-first 及人工正式化條款；其餘接觸面行為本案不變，可先跳過。

## MODIFIED Requirements

### Requirement: Waler 來源辨識必須保留完整構件 envelope

對具有可靠實體寬度的 Waler，系統 MUST 先證明 boundary evidence 共同支持單一 Waler component，形成 qualified component scope，才可在該 scope 內保留 provisional reference axis、完整橫向 envelope，以及 envelope 兩側可證明的最外實體表面。同 layer、同一 GeometryGroup、端點相接、彼此平行、長度相近或 longitudinal coverage 重疊，均不足以單獨證明多條 boundary evidence 屬於同一 component。內部平行線、H 型鋼細部線、局部輪廓或首先出現的平行線對不得縮小完整 envelope，也不得單獨成為接觸面。

完整 envelope 與其最外表面 MUST 只由 Waler 自身來源幾何建立，不得使用 Strut／Brace endpoint 反向決定 Waler 的 source geometry。只有在單一 qualified component scope 內，系統才可沿 transverse direction 選擇 extreme outer faces；不得跨 component 對 raw evidence 取全局 min/max。同一 source scope 或 GeometryGroup 若支持兩個以上不等價的完整 component envelopes，系統 MUST 保留可證明的分離 interpretations，或在無法唯一分離時回報 blocking ambiguity，不得合成一個較寬的假 envelope。對可靠 HATCH RC Waler，HATCH exterior boundary 所支持的兩條最外 longitudinal faces MUST 參與同一 contract。對已完成 Project、有效人工正式化或其他不適用頂層圍令散線自動路徑的既有單一正式工程線，系統 SHALL 保留其既有相容性，不得製造虛構 envelope。新辨識或重新辨識的頂層圍令 LINE 則 SHALL 依 dxf-waler-loose-line-recognition；無法有效配對時 MUST 保留錯誤來源，MUST NOT 自動將單線當正式接觸線。

依 `dxf-waler-source-topology-recovery` capability 合法建立的唯一 recovered envelope SHALL 視為本 Requirement 的 qualified component envelope，並 MUST 進入與精確閉合 envelope 相同的正交寬度及 downstream contact-face contract。Topology-only virtual closures只證明同一來源外框的boundary continuity；它們 MUST NOT 成為longitudinal outer face、改變原始source extent、參與`source_width`量測或取得獨立source identity。若recovery仍有多解或證據不足，系統 MUST 保留既有blocking ambiguity／unresolved semantics，不得由contact-side evidence反向選擇envelope。

另由 dxf-waler-loose-line-recognition 在合法來源範圍內，通過固定 250～467 mm、兩端差、間距變化、完整縱向支持資格、maximum-cardinality matching／normalized engineering outcome 及對稱優先／唯一最寬選擇，並已解析全部主要候選競爭的來源長邊配對，SHALL 視為 qualified component envelope。只有競爭解析後可合法歸屬的線才 SHALL 納入 internal detail，MUST NOT 先吸收 corridor 內的其他 valid／competing major candidate；symmetry pairing ambiguity MUST NOT 被任意配對或 contact-side evidence 解除。此為明定的散線來源資格，不要求兩端 terminal boundary，不得由「同組」或「平行」單一事實取代全部檢查。系統 MUST 保留其兩側實體長邊、來源支持的有限範圍及正交寬度，進入本 capability 相同的 contact-face finalization；不得補造實體端板或用對稱軸當正式接觸面。已證明分離的其他 components、跨用途／跨高程及既有獨立來源限制仍 SHALL 保持。

#### Scenario: 四條縱向線保留最外兩側
- **WHEN** 同一 Waler source scope 具有四條共同支持單一構件的縱向線，其中兩條是完整 envelope 的最外表面、兩條是內部細部線
- **THEN** 系統 MUST 保留完整 envelope 的最外兩側作為可選接觸面
- **AND** MUST NOT 只因任一內部線與另一條線平行、等長或較早出現就縮小 envelope

#### Scenario: 同一 group 中相接的兩支 Waler 不形成共同 envelope
- **WHEN** 同 layer 或同一 GeometryGroup 中有兩支端點相接、但各自具有完整且不等價 envelope 的 Waler components
- **THEN** 系統 MUST 保留兩個分離 component interpretations，或在無法唯一分離時回報 blocking ambiguity
- **AND** MUST NOT 以兩支 Waler 的全部 rails 建立一個共同 envelope

#### Scenario: 同方向多支 Waler 不以平行關係合併
- **WHEN** 同一 source scope 或 GeometryGroup 中有兩支方向相同、長度相近或 projection coverage 重疊，但 topology 不足以證明為單一 component、且未通過 dxf-waler-loose-line-recognition 全部資格的 Waler
- **THEN** 平行、等長與 coverage evidence MUST NOT 單獨使它們成為同一 qualified component scope
- **AND** 系統 MUST NOT 跨兩支 Waler 選擇 transverse extremes

#### Scenario: 跨 component raw minmax 不得製造假 envelope
- **WHEN** raw longitudinal evidence 的最小與最大 transverse offsets 分別來自不同 Waler components
- **THEN** 系統 MUST NOT 直接以該全局 min/max 建立一個 envelope
- **AND** MUST 先完成 component qualification與分離，否則回報 blocking ambiguity

#### Scenario: 多個完整 envelope interpretations 不得任意合併
- **WHEN** 同一 source scope 的 geometry 同時支持兩個以上不等價且各自完整的 component envelope interpretations
- **THEN** 系統 MUST 保留可唯一證明的分離 interpretations，或將無法唯一分離的結果標示為 ambiguous
- **AND** MUST NOT 依 candidate order、first occurrence 或較寬的 combined extent 選擇單一 interpretation

#### Scenario: W7 與 W12 不在 envelope extraction 中合併
- **WHEN** 與 Y05 W7、W12 等價的兩個 Waler components 位於同一 drawing region且彼此鄰近
- **THEN** envelope extraction MUST 將兩者維持為不同 qualified component scopes
- **AND** MUST NOT 以 W7、W12 的共同 transverse extremes 建立一個假 envelope

#### Scenario: HATCH RC Waler 使用 exterior envelope
- **WHEN** HATCH RC Waler 已由唯一可靠 exterior boundary 建立中心參考軸、實際寬度與兩條最外 longitudinal faces
- **THEN** 該 Waler MUST 使用本 capability 的共用支撐側判定
- **AND** MUST NOT 建立 HATCH 專用的接觸面規則

#### Scenario: 單一 Waler 工程線保持相容
- **WHEN** 已完成 Project、有效人工正式化或本案散線自動路徑以外的既有 Waler 只有一條可靠正式工程線，且來源幾何無法證明另一側或實體寬度
- **THEN** 系統 SHALL 保留該工程線
- **AND** MUST NOT 因缺少 envelope 而任意 offset 或複製另一條線

#### Scenario: 合法復原 envelope 使用共用 contact-face contract
- **WHEN** 同一 exact Waler source scope 已依 topology-recovery capability 唯一建立完整 recovered envelope
- **THEN** 系統 SHALL 以該 envelope 的來源 longitudinal outer faces進行既有正交`source_width`量測
- **AND** SHALL 依既有 member-to-Waler relation與unique-first precedence選擇正式contact face
- **AND** MUST NOT建立recovery專用的內外側規則

#### Scenario: 虛擬閉合不得成為實體 face
- **WHEN** recovered envelope包含一個或多個topology-only virtual closures
- **THEN** 這些closures MUST NOT成為可選contact face或材料寬度量測基準
- **AND** 正式outer faces與`source_width` MUST只由Waler來源支持的實體geometry建立

#### Scenario: Contact side 不得解除 recovery ambiguity
- **WHEN** 同一Waler source scope仍支持多個不等價recovered envelopes，即使Strut／Brace evidence只位於其中一個interpretation的某一側
- **THEN** 系統 MUST保留blocking envelope ambiguity
- **AND** MUST NOT使用contact-side evidence選擇source envelope winner

#### Scenario: 合格散線無封口仍有共同外緣資料
- **WHEN** 頂層圍令 LINE 已依散線 capability 唯一選出外緣，但來源沒有端板
- **THEN** 系統 SHALL 接受其 qualified envelope 並以既有支撐側規則選擇正式接觸面
- **AND** MUST NOT 再以缺 terminal boundary 產生同一來源的 envelope unresolved blocker

#### Scenario: 新辨識單線不能走既有相容例外
- **WHEN** 新辨識或重辨識的頂層圍令 LINE 無有效配對且沒有可合法重播的人工正式化
- **THEN** 系統 SHALL 保留來源錯誤
- **AND** MUST NOT 以單線相容條款建立 automatic formal Waler

### Requirement: 可靠 Waler envelope 的代表寬度必須使用正交間距

當 Waler 來源辨識已在單一 qualified component scope 內建立兩條最外 longitudinal faces 時，系統 MUST 以這兩條 faces 所在 supporting lines 之間的正交間距作為唯一代表 `source_width`。完全平行時，該值 MUST 為固定的 line-to-line perpendicular distance；在既有 `parallel_angle_tolerance_deg` 內但不完全平行時，系統 MUST 使用對稱正交量測，即分別量取每條 face 中點到另一條 supporting line 的正交距離，再取兩者平均。

此規則屬於 DXF Recognition Engineering Policy。有限 rail 的縱向端點錯位、overhang、斜端長度或端點到另一有限 segment 的距離 MUST NOT 增加或減少代表寬度。系統 MUST 將同一 `source_width` 提供給 Review 顯示、Waler contact review baseline 與既有材料規格辨識，不得由 downstream path 重新推導第二套寬度。

除 dxf-waler-loose-line-recognition 明定的散線來源資格、固定 250～467 mm geometry gate 及單線錯誤政策外，此量測規則 MUST NOT 改變既有 outer-face qualification、`parallel_angle_tolerance_deg`、`minimum_projection_overlap_ratio`、一般構件最大寬度 gate、contact-face finalization、單線 Waler unknown-width semantics，或材料規格的 `material_width_tolerance_mm = 1.0` 唯一匹配規則。

#### Scenario: 對齊的平行外側線維持原寬度
- **WHEN** qualified Waler envelope 的兩條平行外側 supporting lines 正交相距 `350.000 mm`，且有限線段端點沿縱向對齊
- **THEN** 系統 SHALL 產生 `source_width = 350.000 mm`
- **AND** 既有 envelope、接觸面與材料規格流程 SHALL 維持相容

#### Scenario: 縱向端點錯位不增加寬度
- **WHEN** qualified Waler envelope 的兩條平行外側 supporting lines 正交相距 `400.000 mm`，但其中一條有限 rail 沿縱向延伸或縮短，使端點不對齊或端部形成斜邊
- **THEN** 系統 SHALL 產生約 `400.000 mm` 的 `source_width`
- **AND** MUST NOT 將斜邊長度、longitudinal residual 或有限端點到另一 segment 的距離納入寬度

#### Scenario: 容許角度內的外側線使用對稱正交量測
- **WHEN** qualified Waler envelope 的兩條外側 faces 不完全平行，但角度差 `<= parallel_angle_tolerance_deg`
- **THEN** 系統 SHALL 以兩個「face 中點到另一條 supporting line」正交距離的平均作為 `source_width`
- **AND** MUST NOT 改用有限 segment 最短距離、四端點平均、最小寬度或最大寬度

#### Scenario: 旋轉、端點方向與來源順序不改變寬度
- **WHEN** 同一 qualified Waler envelope 只改變整體 WCS 旋轉、兩條 faces 的 start／end 表示方向或 source entity iteration order，而幾何保持等價
- **THEN** `source_width` SHALL 保持數值等價
- **AND** 對應材料規格辨識結果 SHALL 保持相同

#### Scenario: Y29 W18 使用修正後寬度配對材料
- **WHEN** 系統辨識 Y29 W18 source handle `69F`，其兩條 longitudinal outer supporting lines 正交相距約 `400.000 mm`，且圍令材料選項同時包含 `H400x400` 與 `H414x405`
- **THEN** W18 的 `source_width` SHALL 約為 `400.000 mm`，而不是 `404.682 mm`
- **AND** 既有 `±1.0 mm` 唯一匹配規則 SHALL 自動選擇 `H400x400`
- **AND** MUST NOT 自動選擇 `H414x405`

#### Scenario: Y29 W19 維持既有寬度與材料
- **WHEN** 系統以相同正交公式辨識 Y29 W19 source handle `720`，且圍令材料選項包含 `H400x400`
- **THEN** W19 的 `source_width` SHALL 維持約 `400.000 mm`
- **AND** 既有 `±1.0 mm` 唯一匹配規則 SHALL 維持自動選擇 `H400x400`
- **AND** W19 SHALL 維持通過既有 `maximum_component_width_mm = 600.0` gate

#### Scenario: W18／W19 overlap 與 B15 端點歧義不受影響
- **WHEN** Y29 W18 source `69F` 的 `source_width` 改以正交方式量測，而 W18、W19 source `720` 的 outer faces、provisional axes、contact faces 與 source identities 均未改變
- **THEN** 系統 SHALL 維持 `69F`／`720` 的 `WALER_SOURCE_OVERLAP` 與相關 `WALER_OVERLAP_COMPETITION` 結果
- **AND** B15 source `71E` SHALL 維持對 W18／W19 的 `AMBIGUOUS_WALER_CONNECTION`
- **AND** B15 MUST NOT 因寬度修正而取得正式 endpoint choice

#### Scenario: 單線 Waler 不製造寬度
- **WHEN** 已完成、有效人工正式化或本案散線自動路徑以外的 Waler 只有一條可靠正式工程線，且來源幾何無法證明第二條外側 face
- **THEN** 系統 SHALL 維持既有 unknown-width semantics
- **AND** MUST NOT 為套用正交量測而複製、offset 或猜測另一條 supporting line

#### Scenario: HATCH 與 MLINE 等價 envelope 不產生回歸
- **WHEN** HATCH RC 或 MLINE Waler 已提供兩條幾何對齊、正交間距可靠的外側 faces
- **THEN** 其 `source_width` SHALL 與既有可靠幾何寬度保持等價
- **AND** HATCH RC material precedence 與 MLINE provenance SHALL 維持不變

#### Scenario: 散線寬鬆辨識不放寬材料型號匹配
- **WHEN** 合格散線量得 370 mm，位於固定 250～467 mm 區間但沒有在原 1 mm 容差內唯一匹配的材料
- **THEN** 系統 SHALL 保存正交實測值 370 mm 及來源 envelope
- **AND** 材料型號 SHALL 保持未自動配對，不吸附成 350 或 400 mm
- **AND** Material Specs 新增／刪除、空集合或 RC-only MUST NOT 改變散線 geometry qualification；既有 downstream material completion contract SHALL 仍獨立適用
