# dxf-corner-brace-occluded-rail-recognition Spec Delta

## 閱讀導航

- **必讀**：「無唯一合法解必須阻止 DXF Review 完成」中的接觸位置定義、唯一最近位置、current-position revalidation及「Current facts完整後才發布Ownership結果」；這是本 change 的完整行為契約。
- **條件式閱讀**：實作雙圍令或 Waler split handoff 時，閱讀「雙圍令只採最近位置」「同 source 的不同子構件不得合併」與「原接觸位置失效不得改配」。
- **條件式閱讀**：實作 diagnostics／provenance 時，閱讀「同位置重疊有限線共同作證」及「輸入順序不影響 ambiguity」。
- **可先跳過**：visible-length interval union、Terminal／Ownership、人工修補、persistence及 Solver 規格；本 delta 不改那些規則。

## MODIFIED Requirements

### Requirement: 無唯一合法解必須阻止 DXF Review 完成

系統 MUST按「provisional Body前段准入 → admitted Body的Terminal／Ownership → Body唯一性 → formal relationship」順序處理。某Body的有限關係為零組或多組、slenderness不合格、每端連接恢復超限或visible-length不合格時，該Body MUST保留structured rejection evidence但停止下游。Root中沒有admitted Body、Ownership後Body零解／多解、或最終唯一Body的目前active relationship不再唯一時，系統 MUST保持unresolved並阻止Review完成。

CornerBrace對Waler的automatic relationship唯一性 SHALL以「有限接觸位置」為單位。有限接觸位置 MUST由Body midline與current active Waler有限工程線的實際交點、該線的supporting direction及相容的role／usage、elevation、authority與activity scope共同證明；僅無限延長後相交、只有端點接近、scope缺失或不相容者 MUST NOT共同作證。幾何比較 SHALL沿用既有finite relationship容差，MUST NOT新增較寬鬆的距離或按顯示像素判定。

兩條或多條Waler有限線即使source identity、起終點或總長不同，只要各自的有限範圍確實覆蓋同一接觸、supporting direction相同或反向、接觸位置在既有容差內相同且scope相容，SHALL視為同一接觸位置群。群組 MUST保留全部貢獻member subjects、source handles、原有限線與deterministic ordering；不得任選一條線宣稱為唯一來源，也不得將位置群提升為全域Waler合併或人工target identity。

當同一Body端存在多個不同Waler接觸位置時，系統 SHALL依Body canonical station，比較每個接觸位置至該Waler側selected physical supports有限端部的實際軸向距離，只允許唯一最小者進入relationship。距離比較 MUST使用既有finite geometry與容差；在既有容差內並列最小的不同位置 MUST保持多解，不得以source handle、member ID、double-Waler slot、輸入順序、浮點微差、first-match或另一項後段分數選擇。共享source handles、parent或root不使不同位置相同；雙圍令近側與遠側仍為兩個接觸位置，只有唯一最近位置可被採用。

Admission evidence MUST保存所選接觸位置、finite intersection、全部貢獻Waler identities／source handles、Strut relationship及既有量測。Formalization SHALL驗證同一operation中的current active facts仍能證明同一接觸位置；同位置的另一條合法重疊有限線 MAY繼續提供證據。若原位置沒有合法證據、scope改變、出現另一個並列最近位置或Strut relationship不再唯一，系統 MUST保持unresolved並保留可定位diagnostic，不得改配另一個Waler位置或重新以較粗source identity選winner。

只有通過前段准入的Bodies才 SHALL依既有Terminal／Ownership政策繼續；最終唯一Body只可沿其前段所選接觸位置與Strut relationship建立formal CornerBrace。接觸位置分組及最近位置判定 MUST NOT改變Body geometry、selected supports、centerline、width、visible union、slenderness、每端`600.0 mm`連接恢復、Terminal、Contour、Ownership winner、人工target或persistence。Structured diagnostics MUST顯示位置群的全部來源及真正競爭位置，但不得把同位置contributors顯示為多組工程relationships。

#### Scenario: Body具有唯一關係且通過所有hard gates
- **WHEN** Ownership後Body唯一，Waler端只有一個current active有限接觸位置群，Strut relationship唯一，且既有width、slenderness、extension與visible-length gates全部通過
- **THEN** 系統 SHALL automatic建立該formal CornerBrace及connection

#### Scenario: 雙圍令只採最近位置
- **WHEN** 同一Body在Waler端與雙圍令近側及遠側各形成一個合法有限接觸位置，且近側到該端selected physical supports有限端部的軸向距離嚴格較小
- **THEN** 系統 SHALL只使用近側接觸位置計算relationship及後續formalization
- **AND** MUST NOT因兩支圍令共享source handles、parent或root而把兩個位置合併或同時回查

#### Scenario: 不同位置並列最近保持未解
- **WHEN** 兩個不同Waler接觸位置至Body同一有限端部的距離在既有容差內並列最小
- **THEN** Body SHALL因多個最近位置保持unresolved並保存兩組位置證據
- **AND** MUST NOT依handle、member ID、slot、輸入順序或浮點微差選擇

#### Scenario: 同位置重疊有限線共同作證
- **WHEN** scope相容的Waler有限線A為`[0,5000]`、B為`[2000,7000]`，兩者位於相同supporting line且CornerBrace接觸位置落在兩者實際重疊範圍
- **THEN** A與B SHALL形成一個接觸位置群及一組automatic relationship證據
- **AND** 系統 SHALL保存A、B全部subjects、source handles與原有限範圍，不得因contributors為兩筆而停止為多關係

#### Scenario: 反向與不同端點不改變接觸位置
- **WHEN** 同一Waler有限證據改變line start／end方向，或由另一條不同長度但仍覆蓋接觸的同向／反向有限線共同表示，其他scope與幾何事實不變
- **THEN** 接觸位置群、最近位置判定、formal結果及diagnostic工程語意 SHALL保持等價

#### Scenario: 只在無限延長線上重合不得共同作證
- **WHEN** 兩條Waler線的supporting lines相同，但其中一條有限範圍未覆蓋CornerBrace接觸，只能靠超出既有relationship規則的無限延長到達
- **THEN** 未覆蓋者 MUST NOT加入該接觸位置群或提供relationship authority
- **AND** MUST NOT以端點接近、總長或共同source補足有限證據

#### Scenario: Scope不相容的重合線不得合併
- **WHEN** 兩條有限工程線在接觸處幾何重合，但role／usage、elevation、authority或activity scope不相容或不足
- **THEN** 系統 MUST NOT把它們合成同一接觸位置群
- **AND** protected／pending／excluded／unknown來源不得因幾何重合取得automatic authority

#### Scenario: 同source的不同子構件不得合併
- **WHEN** 兩支double-Waler children具有相同source handles但不同durable subject及不同平行工程線
- **THEN** 它們 MUST保持兩個接觸位置，subject identity SHALL保留於各自provenance
- **AND** source handles MUST NOT單獨成為Formalization resolver或合併依據

#### Scenario: 原接觸位置由另一條重疊線繼續證明
- **WHEN** Admission選定的位置原由A、B共同作證，而Formalization時A不再是current active contributor，但scope相容的B仍以有限範圍證明完全相同位置且沒有新的並列最近位置
- **THEN** Formalization SHALL可沿原接觸位置完成
- **AND** MUST NOT因最初單一line object改變而另選新的Waler位置

#### Scenario: 原接觸位置失效不得改配
- **WHEN** Admission選定的接觸位置在Formalization時已沒有任何current active合法有限證據，但另一個較遠或不同位置仍存在
- **THEN** 系統 MUST保持completion-blocking unresolved並指出current active relationship changed
- **AND** MUST NOT重新選最近、first-match或改配另一位置

#### Scenario: 關係零組在Ownership前停止
- **WHEN** provisional Body無法取得合格finite Waler接觸位置或唯一Strut relationship
- **THEN** 該Body MUST不進入Terminal／Contour／Ownership
- **AND** 系統 SHALL保留structured zero-relationship原因與raw source geometry

#### Scenario: 關係多組在Ownership前停止
- **WHEN** provisional Body在Waler位置分組及最近距離比較後仍有兩組以上合法最近relationships
- **THEN** 該Body MUST不進入Terminal／Contour／Ownership或automatic winner selection
- **AND** competing位置與全部contributors SHALL保留供Review定位，但不得預選

#### Scenario: 沒有admitted Body
- **WHEN** root所有provisional Bodies都在前段失敗
- **THEN** 系統 SHALL建立completion-blocking unresolved diagnostic並保存每筆structured stop evidence

#### Scenario: 多個admitted Bodies
- **WHEN** Ownership後仍有多個非等價admitted Bodies
- **THEN** 系統 SHALL保持body unresolved，不得由接觸距離、relationship結果或位置群反選Body

#### Scenario: 可見長度等於門檻
- **WHEN** 左右兩側最大可見長度恰好等於`0.5 × (D - 600 mm)`
- **THEN** 該Body MUST前段失敗並保持structured unresolved evidence

#### Scenario: 所有候選皆不合法
- **WHEN** source的所有Body或relationship hypotheses均未通過既有hard gates
- **THEN** 系統 SHALL保留structured rejection reasons並保持unresolved

#### Scenario: Unresolved不阻止其他來源處理但阻止完成
- **WHEN** 一個CornerBrace source unresolved
- **THEN** operation MAY繼續處理其他獨立來源
- **AND** DXF Review MUST在該來源未排除或合法修正前禁止完成

#### Scenario: 輸入順序不影響ambiguity
- **WHEN** 同位置contributors、competing Waler位置、Strut sources或Body hypotheses改變輸入順序
- **THEN** 位置群、最近位置判定、stop reason、candidate identities、diagnostic owner及ordering SHALL維持等價

#### Scenario: 修補後依current facts完整重算
- **WHEN** 使用者合法修補、排除或還原Waler source，使current active接觸位置或contributors改變
- **THEN** 系統 SHALL從Body admission重新計算位置群、最近位置及全部後續證據
- **AND** MUST NOT重播先前顯示順序、暫時選擇或stale位置群

#### Scenario: Current facts完整後才發布Ownership結果
- **WHEN** CornerBrace provisional Bodies先於Waler／Strut current active facts、source activity及member elevation完整建立
- **THEN** 系統 MUST等current facts完整後，依「Body admission → admitted Body的Terminal／Contour／Ownership → candidate projection → Formalization」順序原子計算該root
- **AND** 前段停止的Body MUST NOT以host／competitor身份參與Ownership，亦不得留下可被後段使用的早期provisional Ownership結果
- **AND** 全部raw source geometry、structured stop evidence、原subject／elevation、source handles、diagnostic owner與deterministic ordering SHALL保留

#### Scenario: Body 零解或多解
- **WHEN** exact source無合法Body，或Ownership後仍有多個非等價Body solutions
- **THEN** 系統 SHALL建立completion-blocking unresolved diagnostic
- **AND** MUST NOT提供relationship-selection repair或以接觸位置反選Body

#### Scenario: Body 唯一且一組 hard-valid relationship
- **WHEN** unique Body經位置分組與最近距離判定後只有一組hard-valid Waler位置／Strut relationship
- **THEN** 系統 SHALL automatic建立該connection

#### Scenario: Body 唯一且多組 hard-valid relationships
- **WHEN** unique Body經位置分組與最近距離判定後仍有兩組以上hard-valid relationships
- **THEN** automatic recognition MUST保持unresolved
- **AND** Review SHALL保存每組structured position、contributors及Strut candidate供定位，不得預選

#### Scenario: 幾何重合 Waler identities
- **WHEN** 兩個active Waler sources的有限工程線在CornerBrace接觸處幾何重合、supporting direction及scope相容，且各自有限範圍覆蓋同一接觸
- **THEN** 系統 SHALL視為一個接觸位置群但保留兩個Waler identities作contributors
- **AND** MUST NOT把兩支Waler全域合併、猜成單一人工target或遺失任一來源

#### Scenario: 排除其中一個 Waler 後重算
- **WHEN** 使用者排除一個Waler contributor或competing position後重新辨識
- **THEN** 系統 SHALL依current active facts重建位置群與最近位置；原位置仍有合法contributors且仍唯一最近時 MAY建立connection
- **AND** MUST NOT重播先前Preview暫時選擇或把已排除來源保留為authority

#### Scenario: Unresolved 不阻止其他來源處理但阻止完成
- **WHEN** 一個CornerBrace source unresolved
- **THEN** 系統 MAY繼續辨識與檢核其他獨立來源
- **AND** DXF Review MUST在該來源未排除或合法解決前禁止完成

#### Scenario: 多個非等價遮蔽候選
- **WHEN** 多個非等價occluded Body hypotheses競爭相同evidence且無法唯一消歧
- **THEN** 系統 MUST回報Body ambiguity，不得依接觸位置、距離、分數或順序選擇Body

#### Scenario: Unresolved CornerBrace 不阻止其他構件繼續處理
- **WHEN** CornerBrace unresolved
- **THEN** operation SHALL繼續處理其他獨立來源

#### Scenario: Unresolved CornerBrace blocks Review completion
- **WHEN** unresolved source尚未被排除或合法修正
- **THEN** DXF Review MUST NOT完成

#### Scenario: 重複重合圍令使角撐關聯保持 unresolved
- **WHEN** unique Body對兩個幾何重合但scope不相容、supporting direction不同、有限範圍未共同覆蓋接觸，或無法完整證明同一位置的Walers形成relationships
- **THEN** automatic connection SHALL保持unresolved
- **AND** MUST NOT只因幾何接近或名稱顯示為重複而合併

#### Scenario: 排除重複圍令後重新辨識
- **WHEN** 使用者排除其中一個competing Waler並重新辨識
- **THEN** 系統 SHALL只依剩餘current active finite facts重建位置群與assessment

#### Scenario: 重複重合圍令輸入順序不影響 ambiguity
- **WHEN** 同位置contributors或真正competing Waler positions的輸入順序互換
- **THEN** 接觸位置群、relationship ambiguity與candidate identities SHALL維持等價

#### Scenario: 重複圍令輸入順序不影響 ambiguity
- **WHEN** 同位置Waler contributors或真正competing Waler positions的來源輸入順序互換
- **THEN** 接觸位置群、relationship ambiguity與candidate identities SHALL維持等價

#### Scenario: 單一圍令關聯可完成 connection
- **WHEN** unique Body只有一個唯一最近Waler接觸位置群及一組hard-valid finite Strut relationship
- **THEN** 系統 SHALL automatic建立該connection
