# Spec Delta

## 閱讀導航

- **必讀**：本 delta 修改的「Waler 來源辨識必須保留完整構件 envelope」，特別是 recovered envelope 的資格與虛擬閉合限制。
- **條件式閱讀**：實作 topology recovery 時搭配新 capability `dxf-waler-source-topology-recovery`；修改 width 或 contact side 時再閱讀 main spec 的正交寬度與 unique-first Requirements。
- **可先跳過**：本 delta 不修改 terminal identity competition、人工正式化、source exclusion lifecycle 或 HATCH RC material precedence。

## MODIFIED Requirements

### Requirement: Waler 來源辨識必須保留完整構件 envelope

對具有可靠實體寬度的 Waler，系統 MUST 先證明 boundary evidence 共同支持單一 Waler component，形成 qualified component scope，才可在該 scope 內保留 provisional reference axis、完整橫向 envelope，以及 envelope 兩側可證明的最外實體表面。同 layer、同一 GeometryGroup、端點相接、彼此平行、長度相近或 longitudinal coverage 重疊，均不足以單獨證明多條 boundary evidence 屬於同一 component。內部平行線、H 型鋼細部線、局部輪廓或首先出現的平行線對不得縮小完整 envelope，也不得單獨成為接觸面。

完整 envelope 與其最外表面 MUST 只由 Waler 自身來源幾何建立，不得使用 Strut／Brace endpoint 反向決定 Waler 的 source geometry。只有在單一 qualified component scope 內，系統才可沿 transverse direction 選擇 extreme outer faces；不得跨 component 對 raw evidence 取全局 min/max。同一 source scope 或 GeometryGroup 若支持兩個以上不等價的完整 component envelopes，系統 MUST 保留可證明的分離 interpretations，或在無法唯一分離時回報 blocking ambiguity，不得合成一個較寬的假 envelope。對可靠 HATCH RC Waler，HATCH exterior boundary 所支持的兩條最外 longitudinal faces MUST 參與同一 contract。對本來就只以單一正式工程線表達、且沒有可證明寬度的既有 Waler，系統 SHALL 保留該線作為正式接觸線，不得製造虛構 envelope。

依 `dxf-waler-source-topology-recovery` capability 合法建立的唯一 recovered envelope SHALL 視為本 Requirement 的 qualified component envelope，並 MUST 進入與精確閉合 envelope 相同的正交寬度及 downstream contact-face contract。Topology-only virtual closures只證明同一來源外框的boundary continuity；它們 MUST NOT 成為longitudinal outer face、改變原始source extent、參與`source_width`量測或取得獨立source identity。若recovery仍有多解或證據不足，系統 MUST 保留既有blocking ambiguity／unresolved semantics，不得由contact-side evidence反向選擇envelope。

#### Scenario: 四條縱向線保留最外兩側
- **WHEN** 同一 Waler source scope 具有四條共同支持單一構件的縱向線，其中兩條是完整 envelope 的最外表面、兩條是內部細部線
- **THEN** 系統 MUST 保留完整 envelope 的最外兩側作為可選接觸面
- **AND** MUST NOT 只因任一內部線與另一條線平行、等長或較早出現就縮小 envelope

#### Scenario: 同一 group 中相接的兩支 Waler 不形成共同 envelope
- **WHEN** 同 layer 或同一 GeometryGroup 中有兩支端點相接、但各自具有完整且不等價 envelope 的 Waler components
- **THEN** 系統 MUST 保留兩個分離 component interpretations，或在無法唯一分離時回報 blocking ambiguity
- **AND** MUST NOT 以兩支 Waler 的全部 rails 建立一個共同 envelope

#### Scenario: 同方向多支 Waler 不以平行關係合併
- **WHEN** 同一 source scope 或 GeometryGroup 中有兩支方向相同、長度相近或 projection coverage 重疊，但 topology 不足以證明為單一 component 的 Waler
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
- **WHEN** 一支既有 Waler 只有一條可靠正式工程線，且來源幾何無法證明另一側或實體寬度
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

