# dxf-corner-brace-visible-finite-support Spec Delta

## 閱讀導航

- **必讀**：R3的physical-support量測邊界與新增R9的visible-length來源語意。
- **條件式閱讀**：修改manual target、Resume或diagnostics時，仍須閱讀主規格R5–R7；本delta不放寬那些authority規則。
- **可先跳過**：R1／R2 tolerant equivalence、R6 replay trace及R8效能報告細節；本change不修改它們。

## MODIFIED Requirements

### Requirement: R3 方向與width必須基於唯一continuous finite support

同scope maximal exact continuous support長度`>=100.0 mm` SHALL可提供direction seed；小於100mm不能獨立提供。Graph分割後小edges MUST NOT重新套用seed門檻。正gap兩側線長 MUST NOT相加成單一seed；短supports仍可按既有規則加入其他已成立方向。

每track offset SHALL以唯一physical有限線形的弧長積分平均計算：每canonical interval以真實有限長度加權其兩端normal offset平均值，同線overlap只算一次、gap不貢獻長度。MUST NOT按原fragments、duplicates、covered來源或canonical interval數投票。不同offset的真正可見支持各自參與；計算一個Body的separation及midline時，兩selected tracks SHALL投影至同一Body canonical normal／共同frame後比較，不得直接相減不同normal相對原點的offset。固定canonical計算順序 SHALL消除entity order依賴。既有`2°`、`25 mm` spread、`250 mm < width <=600 mm`、每端connection extension `<=600 mm`及expected slenderness `>=3`門檻 MUST保持；舊逐軌coverage與逐gap occluder資格 SHALL由`dxf-corner-brace-occluded-rail-recognition`的新visible-length admission取代。

Direction hypothesis成立 SHALL仍由同root／scope合法maximal continuous supports提供seed，沿用完整列舉與既有方向規則。特定Body的共同frame／canonical normal SHALL只由該Body實際selected physical rail supports決定，按最長continuous interval、等長exact geometry key及由幾何決定正負號的deterministic rule建立；MUST NOT使用未選root支持、fragment IDs、handles、entity order或multiplicity。兩selected tracks的offsets、separation、midline及width SHALL全部在該共同frame計算。Selected supports MUST NOT重新要求各自`>=100 mm`；root合法seed已成立時，短supports SHALL仍可形成provisional Body，之後只依正式Body admission規則判定。

#### Scenario: Root seed與Body frame分離
- **WHEN** root合法continuous seed已建立方向，Body實際selected supports皆短於`100 mm`，或root另有較長但未選支持
- **THEN** 短selected supports SHALL不因seed門檻再次被淘汰；Body frame SHALL只由selected physical geometry決定
- **AND** relationship量測 SHALL使用Body共同frame，不能混用root與Body station

#### Scenario: 600 mm與8乘75 mm
- **WHEN** `600 mm` continuous support分別由單段、8×75 mm exact adjacent、正反向混合或nested Block展開構成
- **THEN** 各表達 SHALL提供相同direction seed及相同physical-support length

#### Scenario: 100 mm等號及graph分割
- **WHEN** continuous support恰`100 mm`而graph把它切成兩條`50 mm` edges
- **THEN** 原support SHALL仍可seed；真正小於`100 mm`的獨立support不得靠多段總長seed

#### Scenario: 兩側fragmentation不同
- **WHEN** 正常角撐一側或兩側rails拆成exact-adjacent fragments，其他工程證據不變
- **THEN** Body／width／visible union／Terminal／Ownership工程結果 SHALL與continuous rail相同

#### Scenario: Covered票數不得改width或visible length
- **WHEN** 同一track新增任意同線covered fragments
- **THEN** offset、separation及visible union SHALL不變，overlap不得重複增加證據

#### Scenario: 不連續interval按實際長度貢獻
- **WHEN** 同一selected support含多個不連續finite intervals
- **THEN** offset weighting與visible union SHALL只加總各實際interval長度，gap不貢獻長度
- **AND** interval切段或covered provenance MUST NOT改值
#### Scenario: Root seed與body frame分離
- **WHEN** root合法continuous seed已建立方向，body實際selected supports皆短於100mm，或root另有較長但未選的支持
- **THEN** 短selected supports SHALL不因缺seed再次被淘汰；body共同frame SHALL只由其selected physical geometry決定，未選支持、來源重排或overdraw MUST NOT改body frame／length-weighted width
- **AND** body測量投影 MUST NOT回寫root RailTrack hypothesis／coverage projection或改變既有body-selection評分規則；relationship測量 SHALL使用body共同frame，不能混用root與body的station
#### Scenario: 600mm與8乘75mm
- **WHEN** 600mm continuous support分別由單段、8×75mm exact adjacent、正反向混合或nested Block展開構成
- **THEN** 各表達 SHALL提供相同方向seed；其他條件相同的body／terminal判斷 SHALL相同
#### Scenario: 100mm等號及graph分割
- **WHEN** continuous support恰100mm而branch把它切成兩條50mm graph edges
- **THEN** 原support SHALL仍可seed；真正小於100mm的獨立support MUST NOT僅靠多段總長seed
#### Scenario: Covered票數不得改width
- **WHEN** 同track在offset0及20mm有等長visible supports，另一track在300mm，新增任意同線covered fragments
- **THEN** 第一track offset SHALL固定10mm，separation SHALL固定290mm，MUST NOT變293.333或295mm
#### Scenario: 不連續interval不是各一票
- **WHEN** 同hypothesis一條offset0支持長300mm，另一條offset20支持長900mm，且各interval的切法不同
- **THEN** offset SHALL為15mm，切段或增加covered provenance MUST NOT改此值，gap MUST NOT計入權重


## ADDED Requirements

### Requirement: R9 Visible-length量測必須只讀physical support及必要來源索引

Visible-length admission MUST以`BodyGeometryEvidence`已選定的兩側physical supports、共同frame、finite intervals及當次唯一有限relationship交點計算。原始fragments只提供interval provenance、diagnostic handles及人工追溯；fragment multiplicity、linetype、Block leaf數量、端點方向與原始短線票數 MUST NOT改變union length。停止向下游展開已被physical support完整代表的短線時，Importer raw source及physical-support-to-source索引 MUST仍足以重建diagnostic owner／handles、manual target safety及Resume驗證。

Raw source line即使所屬Body在前段停止，仍 MUST保留於同root finite source graph，供其他admitted Body的Terminal、Contour與Ownership使用；它不得因失去獨立Body eligibility而從DXF、provenance或raw graph刪除。只有Body／host／competitor角色停止，source geometry本身不停止。

#### Scenario: 多段原始短線由physical support完整代表
- **WHEN** 同一selected側由多個exact-adjacent、covered或reverse fragments形成相同physical finite intervals
- **THEN** visible union SHALL與單段表達相同
- **AND** diagnostics仍可列出全部原始handles而不讓它們各自增加長度

#### Scenario: 失敗Body的線仍支持另一Body輪廓
- **WHEN** Body B在前段失敗，但B的某條raw line同時是admitted Body A的合法finite contour evidence
- **THEN** 系統 SHALL保留該line供A的Terminal／Contour／Ownership
- **AND** MUST NOT讓B以Body／host／competitor身份參與Ownership

#### Scenario: 只保留physical support與來源索引仍可追溯
- **WHEN** 下游工程量測不再逐筆讀取已被完整代表的raw short fragments
- **THEN** formal centerline、width、visible length、Terminal、Ownership及relationship SHALL不變
- **AND** source索引 MUST仍可產生相同工程owner、handles及人工target安全判定

#### Scenario: Provenance不足不得猜配
- **WHEN** physical support無法唯一追溯原source／authority或manual target
- **THEN** 系統 MUST保留unresolved／requires-review，不得以相近geometry或第一筆fragment補足
