# CornerBrace Visible Finite Support Specification

## 閱讀導航

- **P0 現在必讀**：R1 scope／表示不變性、R6人工與高程、R7 diagnostics、R9 visible-length量測與來源追溯。
- **P1 實作前閱讀**：R2–R5 exact／嚴格近似union、continuous seed、selected-only frame、terminal與provenance；效能驗收讀R8。
- **P2 需要時再讀**：已封存整合change的design、planning與implementation evidence；歷史失敗及量測可先跳過。

- **本體選擇／條件式閱讀（P1）**：本規格引用 G1–G4 時，另讀[來源內分組與完整本體選擇](../dxf-corner-brace-body-group-selection/spec.md)；未證明範圍保留原流程與原阻擋。
- **P1／圖塊模板適用時必讀**：[同圖塊本體模板 T1–T8](../dxf-corner-brace-block-body-template/spec.md)；下列完整辨識規則的模板例外僅限該能力資格，未命中與 fallback 保持原契約。
- **P1／合格模板條件式閱讀**：[模板 T8](../dxf-corner-brace-block-body-template/spec.md) 的完整集合、跨組獨立性與重型分析未執行例外；資格不足仍維持目前完整辨識。

## Purpose

定義既有CornerBrace root與工程權限範圍內，以真正連續且有界的可見線形辨識角撐，而不讓不可見重複製圖資訊改變width、方向、junction或工程判斷。同時保留所有原始來源追溯、人工決策與高程權限，並明定相容性未證明時的保守停止行為。

## Requirements

### Requirement: R1 同scope的可見有限支持必須具有表示不變性

本 Requirement 的 root／scope 正規化與表示不變性保持；另允許 dxf-corner-brace-block-body-template T1–T7 的純局部本體幾何於同 operation 的合格 INSERT 間重用。此例外不搬移 scope／authority、不跨 root union；成功模板實例按 T7 容許與逐 root 重選的幾何差異，原 raw／人工資料仍完整保存，未命中與 fallback 保持原契約。

本契約屬DXF recognition product policy，MUST NOT改變Solver或既有材料hard constraints。系統 SHALL 僅在相同既有CornerBrace root、role/用途、elevation scope、已解析visible style/visibility及人工authority boundary內正規化；僅對本能力R2完整直接代表證明吸收的resolved style重畫差異允許狹義例外，其他root／role／usage／elevation owner/status／authority／activity／operation及visibility／lineage證據仍須完整一致。無法證明相同scope時 MUST 保留原fragments並使用原處理，不得以兩個缺值或幾何重合推定同scope。

同scope相同visible finite support的exact duplicate、reverse duplicate、covered、部分相交及exact adjacent表達 SHALL 得到相同physical body幾何、width、terminal語意、工程關係、ambiguity／unresolved及diagnostic工程問題／owner／順序；trace payload SHALL 如實反映原來源變動。系統 MUST NOT跨不同root或loose-source roots創造新group。

#### Scenario: 同可見支持不同overdraw
- **WHEN** 同scope只新增或反轉完全重疊fragment，visible finite support不變
- **THEN** 工程判定及physical target SHALL 不變，新增來源只進provenance

#### Scenario: Scope不足或不同
- **WHEN** 重合fragments屬不同root、role、高程、visible style或人工authority，且不符合R2狹義例外，或無足夠scope資料
- **THEN** 系統 MUST NOT合併，SHALL保留原流程及來源，不能把缺少資料當作相同scope

#### Scenario: 有一對近線不代表全root安全
- **WHEN** 某root有合格近似pair，但剩餘來源仍有其他scope差異或proof缺項
- **THEN** SHALL保存逐來源證據並整root legacy，MUST NOT以單pair替代整root proof

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R2 有限支持只允許exact聯集或嚴格近似完整覆蓋

系統 SHALL保留以原binary64精確幾何辨識exact duplicate／reverse／covered／partial overlap／exact adjacent閉區間union的既有行為，不跨任何正gap。新增近似例外僅依下列完整契約：

系統 SHALL僅對同root、role、usage、elevation scope及owner/status、authority boundary、activity／excluded狀態、operation context均已證明相同的來源使用近似完整覆蓋例外；完整visibility、leaf lineage與transform仍須證明。候選誤差暫為 `ε=1 × 10⁻¹⁰ mm`，在五值全檔正負及consumer驗收前 MUST NOT視為正式常數。不同style／linetype名稱不能單獨授權或禁止此規則，未知或矛盾style不能吸收；不新增輔助線角色。

每條較短有限支持兩端到既有較長代表有限線段的最短距離 SHALL均 `<=ε`，方向相同或反向且線性方向漂移 SHALL `<=ε`；向量d/e的漂移平方定義為 `cross(d,e)²/min(d·d,e·e)`。較短線完整有限區間 SHALL被代表覆蓋，僅容許 `<=ε` 的端部偏差（等號包含），超過ε的未覆蓋尾端 SHALL拒絕。兩線沿代表方向的有限投影閉區間間任何正gap MUST拒絕，包括小於或等於ε、1 ULP及subnormal的gap，不能補線。近似partial overlap而有超ε尾端、端點只接近卻不共線、真正不同offset的獨立工程支持 SHALL保留。

每個member SHALL直接對同一最終既有完整representative通過全部條件，不得以A近B、B近C的傳遞鏈宣告A近C。代表 SHALL由既有maximal exact continuous supports按精確長度及無向geometry total order deterministic決定，不使用handle、entity order、first-match或linetype優先順序；不平均、snap、延長或合成新線。相同計算幾何保留全部來源而不選代表handle winner。計算映射不擴張任何fragment原有限authority，不能將shared representative ID視為原線相接或直接等價。

原binary64 endpoints及各finite coverage SHALL保留；MUST NOT以rounding、quantization、一般approximate collinearity、SOURCE_PRECISION_MM、50mm seam或像素授權合併。這是DXF recognition product policy，非Solver tolerance。若候選誤差內存在無法安全區分的真正獨立工程線，SHALL停止該root採用與誤差定稿並回review，不自行改數值迎合結果。

Visible branch／intersection SHALL 保留，graph SHALL 由canonical finite supports的實際finite intersections切分；hidden covered endpoint只能是provenance coverage界點，MUST NOT自行成為額外物理junction。後續既有數值closure政策 MUST NOT反向用來授權此union。

#### Scenario: 覆蓋與相交
- **WHEN** 共線[0,600]、[100,300]及[500,800]屬同scope
- **THEN** 計算支持 SHALL 為[0,800]，所有原有限區間與方向 SHALL 保留追溯

#### Scenario: Exact adjacent與正gap邊界
- **WHEN** interval端點完全相等，或相差任何正值
- **THEN** 前者 SHALL union，後者 MUST 保留兩個continuous supports，包含小於SOURCE_PRECISION_MM的正gap

#### Scenario: 近似共線不能授權union
- **WHEN** 兩線僅在一般數值精度內接近，且沒有通過本R2完整直接代表證明
- **THEN** 此normalization MUST NOT合併，既有下游容差判定另依原規則處理

#### Scenario: 候選誤差的下方等號上方
- **WHEN** 有限距離、方向漂移及尾端偏差分別在ε下方、等號或上方
- **THEN** 只有全部量<=ε且其餘條件成立者可通過；任何一量>ε SHALL拒絕，不得四捨五入通過

#### Scenario: 容許誤差內端部偏差而禁止任何正gap
- **WHEN** 較短線與代表全長近似覆蓋，尾端偏差<=ε且沒有正gap，或另一測例存在極小正gap
- **THEN** 前者 SHALL可投影一份支持並保留原尾端及coverage；後者 MUST拒絕跨gap合併，不增加任何來源authority

#### Scenario: 正反向signed zero與nested WCS
- **WHEN** 線段反向、含signed zero／1 ULP差異或來自nested Block transform後WCS
- **THEN** SHALL依同一有限幾何邊界處理並保存原bits／方向／順序／lineage；1 ULP不自動保證通過

#### Scenario: 近似鏈不能傳遞
- **WHEN** A對B、B對C合格但A對最終C不合格
- **THEN** MUST NOT用連通閉包合併三者，每member SHALL直接重驗最終代表；所有輸入排列的計算分組 SHALL一致

#### Scenario: 既有carrier不抹除子來源間gap
- **WHEN** A、B各自直接被原本已存在完整C覆蓋，但A/B間存在正gap
- **THEN** SHALL可分別映射既有C，不新增C；MUST保留原gap／coverage／junction限制，不宣稱A/B直接等價或延長其authority

#### Scenario: 真獨立工程線在誤差內
- **WHEN** 全檔負例發現ε內會合併真獨立offset或不同工程用途支持且無法安全區分
- **THEN** SHALL停止採用及數值定稿並回review，不自行調大或縮小ε迎合Y05

### Requirement: R3 方向與width必須基於唯一continuous finite support

本 Requirement 的完整 seed／frame／offset 積分 SHALL 適用完整辨識與模板建立者。只有 dxf-corner-brace-block-body-template T1–T7 合格套用者 SHALL 用模板的 selected 本體局部幾何取得 width／midline，不在每個 INSERT 重新找方向、列舉候選或排名；當地 selected source finite coverage 與 visible length 仍須獨立取得，不把模板量測當成 raw 支持合併或 gap 覆蓋。

同scope maximal continuous physical support（exact union或R2已證明之既有近似重畫代表）長度`>=100.0 mm` SHALL可提供direction seed；小於100mm不能獨立提供。Graph分割後小edges MUST NOT重新套用seed門檻。正gap兩側線長 MUST NOT相加成單一seed；短supports仍可按既有規則加入其他已成立方向。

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
- **WHEN** continuous physical support（同上R2）恰100mm而branch把它切成兩條50mm graph edges
- **THEN** 原support SHALL仍可seed；真正小於100mm的獨立support MUST NOT僅靠多段總長seed
#### Scenario: Covered票數不得改width
- **WHEN** 同track在offset0及20mm有等長visible supports，另一track在300mm，新增任意同線covered fragments
- **THEN** 第一track offset SHALL固定10mm，separation SHALL固定290mm，MUST NOT變293.333或295mm
#### Scenario: 不連續interval不是各一票
- **WHEN** 同hypothesis一條offset0支持長300mm，另一條offset20支持長900mm，且各interval的切法不同
- **THEN** offset SHALL為15mm，切段或增加covered provenance MUST NOT改此值，gap MUST NOT計入權重

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R4 Junction與terminal ownership必須分開證明

T8合格完整集合只可省略重型graph／contour／outline／Ownership， SHALL 保留當地Terminal cuts／carrier／finite junction witnesses及全部原raw trace。首次獨立性只表示各組無相互影響，不等於端板已proved；實際執行的所有junction／cuts／polygon／continuation仍遵守下文規則，不用當地關係成功作歸屬證明。

本次變更 SHALL 僅涵蓋模板專用安全資格及其省略例外，一般分組缺口修補與新的端板假設分類另案處理。新資格miss SHALL 保留目前完整辨識、既有可用本體模板、原一般選擇與diagnostics；不得將未能證明可重用誤報為工程錯誤，也不得把視覺端板解釋作新增刪候選權限。

系統 SHALL由可見有限支持的實際intersection建立junction，不需hidden short endpoint。Terminal cut SHALL由同scope實際transverse finite coverage與兩selected rails的同端finite contacts界定；任意covered fragment endpoints MUST NOT成為物理terminal boundary。Carrier超出cut的真實coverage MUST保留，不能裁掉以製造端板。

Junction或terminal cut MUST NOT單獨授權ownership、body eligibility或正式connection。系統 SHALL保留既有完整非自交finite contour、雙rail同端錨定、真正板外continuation、全部body支持、競爭反證、唯一無循環ownership與engineering gates；不得補邊、用無限延長或hidden票數消歧。零端板不應單獨否定原本合格body。

#### Scenario: T接點表達不變
- **WHEN** 同一branch接長線中段、fragment endpoint，或另增／移除covered short，有限可見聯集相同
- **THEN** junction SHALL一致，graph小edge不應消滅direction seed

#### Scenario: 長carrier與hidden terminal short
- **WHEN** 長transverse carrier與兩rails具有同端finite contacts，而covered short只重畫contacts之間範圍
- **THEN** terminal cut語意 SHALL相同，carrier真正外側延續 SHALL保留，MUST NOT因short另給一份端板證據

#### Scenario: Junction不代表唯一定板
- **WHEN** junction存在但輪廓缺邊、同板多宿主、板外continuation不足或component有競爭分解
- **THEN** 系統 MUST NOT依junction排除body，SHALL保留競爭假設及ambiguity／unresolved

### Requirement: R5 原始來源必須完整保存且不作額外幾何票數

系統 SHALL保存所有原source handles、segment IDs、entity type、Block/root metadata、原方向、原endpoints與可用原數值語意、原順序、人工authority／source identity，以及每canonical interval各子區間覆蓋的原fragments。MUST NOT只保留代表handle、刪DXF或把原short handle權限擴張到整條merged carrier。Provenance SHALL供diagnostics與人工追溯，MUST NOT回灌成width／offset權重、hidden terminal、duplicate physical support或junction必要條件。

#### Scenario: Canonical interval由多來源組成
- **WHEN** 兩個原fragment只各自覆蓋merged interval不同部分
- **THEN** trace SHALL能指出各part的來源與原方向，不能將任一handle宣稱覆蓋全長

#### Scenario: Block與反向來源
- **WHEN** 相同support由nested Block、反向LINE或不同entity order展開
- **THEN** 計算support SHALL不變，原Block/root、segment身份、方向與順序 SHALL仍可追回

近似projection SHALL提供 `physical support → direct equivalence group → raw fragment及原有限coverage` 的可稽核mapping，保存linetype、layer、原binary64及完整Block lineage。Raw authority MUST NOT被代表coverage取代。只提供一份計算支持，MUST NOT因重畫增加direction seed、RailTrack票數、track pair、width／offset權重、raw body、terminal／contour／ownership票數或正式diagnostic。全部consumer仍須依R9保全來源。

#### Scenario: 計算去重而來源全保留
- **WHEN** 不同或相同linetype的來源通過R2完整scope及幾何證明
- **THEN** SHALL以一致規則只計一次工程支持，全部原來源及coverage可查回，不縮減既有serializer正式來源資料或只留代表handle

### Requirement: R6 Physical identity與人工authority必須安全

同scope相同physical finite supports及body角色 SHALL有穩定physical target identity，不依fragment IDs、重新編號、multiplicity或原順序。不同root／authority或實際物理支持不同者 MUST NOT僅因幾何接近共用target。Raw provenance變動但physical支持不變 SHALL不自行使人工target失效；confirmation仍 MUST依目前完整工程狀態驗證，不能只靠physical key沿用。

Legacy target只有在保留原payload且同root／authority、physical支持、body role與原relationship target都唯一一對一證明時，才 SHALL允許映射。資料不足／多對一／一對多／不確定時 MUST保留原人工record及高程，阻止受影響subject自動採用並要求review；MUST NOT最近、ordinal、first-match猜配或以新automatic結果覆蓋人工決定。Apply前 MUST完成現有replay、清除／明確重新指定、source exclusion／restore、relationship targeting、elevation、confirmation及Resume相容性證明；MUST NOT新增不存在的CornerBrace專屬withdraw作為解除條件，亦不得以Column withdraw或Preview cancel代替。缺真實consumer樣本時 SHALL允許以既有serializer／public API的最小相容性fixture補驗，不因缺實例要求新schema；只有實際payload不足且無法由既有資料安全唯一重建而需要migration時，MUST先指出具體缺少欄位並停止等待migration review。

Replay trace evidence SHALL與 canonical recognition eligibility 分離。Importer SHALL僅從當次真實 primitive／leaf／raw-source table 投影 private immutable finite coverage trace，保存原 authority 與 scope rejection reasons；protected／pending／excluded／unknown 可被觀察但 MUST NOT 因此取得 proved scope、canonical bundle 或 recognition 權限。不完整 trace MUST拒絕 mapping。Handoff SHALL由單次 operation owner 透過 private call-local sink/return 完成，正常或失敗離開後清空並失效，不進 result、serializer、cache 或長期 state。Saved trace MUST能由既有 saved evidence 與本次 raw table 完整核對，不能由名稱／近似 geometry 發明 mapping；無法證明仍保留原人工 record 要求 review。

#### Scenario: Protected來源可追溯但不能canonical辨識
- **WHEN** 當次 Importer 具有 protected／pending／excluded source 的完整 raw／leaf／finite coverage
- **THEN** SHALL可提供如實 authority 的 trace-only evidence；原 scope decision 仍非 proved，canonical bundle 仍拒絕，正式 canonical calls 仍為0

#### Scenario: Replay trace operation結束或失敗
- **WHEN** convert 或 staged 操作正常結束、拋出 exception，或 consumer 提供另一 operation token
- **THEN** Collector SHALL清空且原 token 不可再用於 mapping，trace MUST NOT留在 result、serializer、cache 或 Workflow 長期 state

Pending membership、成功移除及requires-review歸屬 SHALL依原subject/input record判斷，MUST NOT以display ID、report label或message text作身分。必要disposition SHALL只在當次呼叫內存在、immutable且不持久化；既有user-facing label格式 SHALL保持。不同subjects即使label相同 SHALL獨立處理；pending與excluded共存者restore後 MUST NOT因可追溯而自動轉active，SHALL保留原record要求review；reference-template僅在新operation完成其專屬唯一manual replay後，才可解除該input的pending。

`reference_template` replay SHALL以原manual payload中的subject/source fingerprint、選定template/reference、明確Waler/Strut targets、adopted world line及offset/station形成saved-side contract，MUST NOT要求不存在的saved body signature或僅因saved result不存在而拒絕。Current side SHALL另以同一operation的raw/leaf/atomic trace、活動來源、protected authority及既有template reconstruction的有限relationship完整驗證；MUST NOT從payload發明raw provenance。Body-selection SHALL仍要求完整saved/current physical body及唯一provenance mapping，MUST NOT借template路徑繞過。

Template manual trace consumer SHALL與canonical automatic eligibility分離；僅阻止canonical的elevation owner/status、resolved style或canonical partition不足，MUST NOT單獨否定已證明的原人工template續接。實際authority/source/leaf/coverage或relationship缺失、矛盾及非唯一 SHALL拒絕manual mapping；protected／unknown MUST NOT因此變auto-only或取得canonical bundle。

#### Scenario: 首次template replay沒有saved body
- **WHEN** reference-template原payload完整，saved result不存在且body signature空，但當次source/authority/finite trace與原template relationship可唯一驗證
- **THEN** SHALL沿專屬manual template consumer重播原reference、line及數值；MUST NOT製造body signature或進automatic adoption

#### Scenario: Body selection沒有saved body
- **WHEN** body-selection record缺saved/current physical body mapping，即使附帶template reference或相近geometry
- **THEN** SHALL保留原record於pending/requires-review；MUST NOT以template重建取代body mapping

#### Scenario: 同label不同subject分別成功與失敗
- **WHEN** 不同root的人工inputs使用相同display label，一筆唯一重播成功、另一筆unmapped或ambiguous
- **THEN** SHALL只保留失敗input的pending；成功input不得被同名report文字污染，失敗input不得被成功input清除

#### Scenario: Pending與excluded同時存在後restore
- **WHEN** 原pending人工input隨source exclusion保存，之後restore取得當次trace
- **THEN** SHALL保留原pending/manual record及數值，MUST NOT把source restore本身當成人工input已解決；reference-template僅可在新operation完整唯一manual replay成功後解除自身pending，失敗仍要求review

#### Scenario: 表示改變但人工target唯一
- **WHEN** raw fragmentation改變而同authority physical target與relationship可唯一證明相同
- **THEN** 人工選擇 SHALL保留，elevation SHALL僅按原規則唯一繼承；confirmation SHALL另驗當前完整工程簽章

#### Scenario: 無法唯一映射舊決策
- **WHEN** Resume或source exclusion／restore的automatic replay找不到唯一legacy→physical target映射
- **THEN** 系統 SHALL保留原決策與數值並要求review，MUST NOT靜默丟棄、覆寫或改用新automatic結果

#### Scenario: 實際工程狀態改變
- **WHEN** physical支持不變但高程、relationship或其他confirmation工程事實改變
- **THEN** target identity不應假裝幾何改變，但confirmation SHALL依既有狀態簽章失效／重新驗證，不自動沿用

#### Scenario: 歷史高程只有saved physical evidence而無當次trace
- **WHEN** 舊CornerBrace assignment可在saved body/member、exact selected supports與明確relationship中唯一解析，但沒有對應DXF與當次operation的raw／leaf／authority proof
- **THEN** SHALL保留原record、value、status、legacy owner及trace，阻止automatic owner轉換並要求review；MUST NOT由saved geometry或歷史proof文字重建raw identity，亦不得將saved-state compatibility宣稱為runtime transition

#### Scenario: 持久payload不足
- **WHEN** 舊資料無法重建唯一physical mapping且需要新增或遷移schema
- **THEN** 本change MUST停止Apply，先review版本、舊檔、雙向相容及回復方案，不能假設不需migration

#### Scenario: DXF改檔不能繞過來源authority
- **WHEN** 真正修改DXF fragmentation使source fingerprint改變，即使可見physical support相同
- **THEN** 系統 MUST保留既有Resume fingerprint／changed-content recovery gate，不得用physical key直接重綁人工target；存續repair source仍 SHALL要求review，原決策不能被automatic覆蓋

### Requirement: R7 Diagnostics與ambiguity必須反映canonical工程問題

T8 SHALL 如實投影所有已綁定組、本體、當地cuts／來源／admission／relationship、首次獨立性依據與重型分析未執行，不假造未列舉候選。可靠本體的當地失敗依T5維持該組blocking unresolved，不重搜、不刪其他組。完整來源未證明、真跨組問題或誤差資格不足者保留完整路徑，不能按代碼／handles刪真正工程diagnostics。同INSERT可信不同組的來源多模型誤報只依當次唯一單位證據處理，不全面豁免同handle。

在具實際完整proof的canonical branch，同scope同physical body的不同raw proofs SHALL不產生額外duplicate component warning；真正不同的工程構件／source identities仍依既有規則診斷。該branch的Diagnostic SHALL依canonical工程subject與問題定owner、保留全部相關handles及coverage證據、採deterministic問題／physical subject順序。MUST NOT用fragment count、first source或事後依code刪警告維持舊數量。

Canonical branch真問題維持、等價proof重複合併、representation-only假警告消失、owner重定位只在有工程證明時成立；不得將這些canonical合併／重定owner政策套到legacy fallback。真正多body／terminal／ownership解 SHALL保持ambiguity／unresolved；表示only split或浮點路徑不能新增工程ambiguity。

對具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 單位，Body 唯一性 SHALL 按完整度選擇結果判斷；其成功 winner 所屬的落選及前段停止解釋 SHALL 依 G4 保存為非阻擋 typed 調查紀錄。單位同分、無 winner、不同 active 單位的真實 terminal／ownership 衝突及人工／高程／authority blocker MUST 保持。缺少新分組證明者 SHALL 維持原路徑及原結果，MUST NOT 僅因缺證新增 blocker，亦不得解除原有 blocker。此變更不將落選判成等價表示或已證明端板，亦不改 admission verdict；不得按 code／root／handles 刪訊息。對舊人工target無唯一映射者 SHALL停止自動採用要求review。Y05新增契約expected MUST逐root／body／warning先核對，不得把277→276、454→455或60支相同當成自動核准。歷史 tolerant-equivalence／B2 核准不因此重開；本次模板專用資格及G1–G5狹義例外 SHALL 對照 Stage A 的 prospective physical mapping／diagnostic ordering，Stage F 再比對實際結果，不改一般分組或要求再次核准相同政策。

同一unresolved來源的非等價body interpretations MUST保留各自有限支持與競爭證據，不能僅因midline接近就當成多個已合併正式工程構件，產生DUPLICATED_COMPONENT或丟失body evidence。這不取消真正不同正式構件的既有duplicate診斷；不得事後按code清訊息。

對legacy fallback root，本R7 SHALL僅控制「unresolved candidate consolidation是否產生正式user-facing duplicate warning」。對相同輸入及既有狀態，原legacy geometry、原fragments、RailTracks、body hypotheses／原body evidence、width、handles、boundaries、selection、terminal、ownership及relationship結果 MUST全部保持；MUST NOT用canonical physical identity重新合併legacy bodies、改寫其原候選處理、刪除BODY_UNRESOLVED、競爭hypotheses或ownership evidence，亦不得搬移任何warning的root／owner或以canonical subject重排剩餘工程diagnostics。

只有既有structured stage／body resolution／formal membership evidence足以證明某duplicate emission只是非正式unresolved candidate consolidation時，fallback producer才 SHALL不生成該正式duplicate warning，並可保留非正式structured/debug事件；其餘工程diagnostics全文、owner、handles與相對順序 SHALL保持。沒有足夠structured evidence時 SHALL保留原工程證據及原warning，停止該producer驗收並列出證據缺項；MUST NOT使用code／root／handles名單事後刪除、猜測分類，或藉canonical重建／合併fallback geometry補證明。

#### Scenario: Raw overdraw不是重複構件
- **WHEN** 實際proved的canonical branch在同physical support新增covered或reverse duplicates且沒有額外工程構件
- **THEN** 系統 MUST NOT僅因此新增DUPLICATED_COMPONENT，SHALL保留所有來源trace

#### Scenario: 真正多解不靠hidden票數解除
- **WHEN** 實際proved的canonical branch中，G1／G2 後仍有兩種非等價同分 Body、active Bodies 有真實 ownership 多解，或未取得安全單位證明且原流程本已 unresolved
- **THEN** 任意新增covered endpoint／重複線或改entity order MUST NOT選出唯一答案，SHALL保持unresolved
- **AND** 原流程可成立但未取得新分組證明者 SHALL 保留原結果，不因本 scenario 新增 blocker

#### Scenario: Y05預期差異須先核准
- **WHEN** 歷史 tolerant-equivalence 契約中的 178D／18AF／19D4 body 或 warning owner／數量差異尚未核准，或本次 B2 出現 G1–G5 政策外的新差異
- **THEN** 系統 SHALL 保留逐筆 physical 對應、工程原因與正式 expected 順序供 review；未核准的政策外差異 MUST NOT 進入 production，golden MUST NOT 因本 change 改寫
- **AND** 本次已核准 B2 政策內的預期差異 SHALL 在 Stage A 隔離 counterfactual 落盤並技術核對後才接 production，Stage F 再對照實際結果；不得把未落盤的規劃數字當證明，亦不重新要求使用者核准相同政策

#### Scenario: 多解候選不是已合併的正式構件
- **WHEN** 同source body仍unresolved且沒有正式CornerBrace，通用近軸線dedup只是合併其候選interpretations
- **THEN** 系統 MUST保留多解body evidence與原root unresolved owner，MUST NOT產生「正式工程構件已合併」warning或把該warning移至另一root；完整新D3下的總數未驗證前不得用441／290等條件式數量更新golden

#### Scenario: Fallback只改候選duplicate warning emission
- **WHEN** root為legacy fallback，且既有structured evidence完整證明某duplicate emission只是unresolved candidate consolidation而非正式工程duplicate
- **THEN** producer SHALL只不生成該正式duplicate warning，保留其非正式事件與全部原legacy geometry／fragments／RailTracks／body hypotheses／width／handles／boundaries／selection／terminal／ownership／relationships／競爭證據／BODY_UNRESOLVED；MUST NOT改owner或以canonical physical identity合併legacy bodies

#### Scenario: Fallback分類缺乏structured證明
- **WHEN** fallback root無足夠structured evidence區分正式工程duplicate與非正式candidate consolidation
- **THEN** SHALL保留原工程證據、原warning及原owner，停止該producer驗收並列缺項；MUST NOT按code／root／handles刪warning、猜配分類或重建canonical body以改變fallback結果

#### Scenario: 成功單位保留落選停止事實
- **WHEN** G1／G2／G3 及最終關係均成功，且某停止 Body 可唯一歸入該單位
- **THEN** 系統 SHALL 保留其原 verdict、原因、owner／handles／來源及 winner 對應為調查紀錄，不生成另一支角撐的完成阻擋
- **AND** 同 root 未證明部分與其他角色的真實錯誤 SHALL 保持

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R8 效能驗收必須揭露完整成本與語意

系統驗收 SHALL先通過synthetic invariance、人工identity／Resume與已核准Y05契約，再測效能。SHALL分別揭露raw／computation segments、roots、RailTracks、raw／final body evidence、graph V/E、contours、anchoring及ownership comparisons、candidates／正式braces及完整recognition wall time；揭露normalization／provenance成本、process條件、run order與全部樣本。MUST NOT以segments減幅、cProfile cumulative相加、heavy observer或parallel process觀察宣稱正常加速；不得刪合法cycle／candidate、放寬工程規則或加其他cache補KPI。

#### Scenario: Segments下降但contours不變
- **WHEN** computation segments減少44%左右但tracks、bodies與contours維持相同
- **THEN** SHALL如實報告，MUST NOT推估總時間同比下降，SHALL用低干擾正常wall-time驗證淨收益

#### Scenario: 語意或authority gate未通過
- **WHEN** 任一correctness、scope、人工mapping或診斷expected仍Blocking
- **THEN** SHALL停止實作／效能成功宣告並回review，不以速度換取誤配或刪除原evidence

本次誤差定稿前 SHALL全檔比較 `1e-11、5e-11、1e-10、5e-10、1e-9 mm`，逐值列所有matching raw pairs、direct representative edges／groups、indirect-only shared-representative pairs、roots／roles／工程用途、body／terminal／ownership／formal／diagnostic差異及誤合併負例。選能涵蓋目標且不合併任何已知獨立工程支持的最小值；152已知pairs命中不是充分條件，其他pairs與原67canonical roots亦須驗。

Correctness及人工安全全部通過後，Y05第三層 SHALL至少6組fresh-process paired full-recognition runs，ABBA／BAAB交替，每組A/B各兩次並以組內median配對，保留至少24筆全部raw samples／設定／input hashes，不刪outlier。Timer SHALL含normalization／proof／provenance／core及完整downstream，排除DXF read、Tk/Canvas、observer、JSON/gzip。全體before/after median改善 SHALL至少10秒或10%，且至少4/6組after較快；不增加fallback比例換速度，不混入seed reuse或persistent cache。Correctness過而性能未達 SHALL停止review，不自行加其他優化補KPI。

#### Scenario: 五值全檔而非只驗152對
- **WHEN** 152對全命中，但額外pairs／間接group membership或consumer差異尚未完整審核
- **THEN** MUST NOT定稿production數值或預先核准76roots，SHALL保留未通過roots原route並列缺項

#### Scenario: 性能門檻失敗
- **WHEN** correctness過而正常paired benchmark未同時達成median門檻與至少4/6組較快
- **THEN** SHALL停止review並保留全部樣本，不刪outlier、改golden或加入seed reuse／cache補KPI

### Requirement: R9 原始事實與人工資料保全且automatic證據完整重算

本次 SHALL 保留全部原來源、每root自己的支持producer／audit及每組當地cuts／工程關係。僅T1–T8已完整適用且獨立的一組／多組後續集合省略完整body搜尋／排名與重型端部分析，明示未執行；首次完整建立仍完整列舉，新資格miss依T5保留目前辨識及既有可用本體模板／完整後段，需要完整列舉的原路徑仍完整執行。整集合原子採用，不局部新集合／局部完整混用。未知／共享／未歸屬獨立本體、人工／高程／權限及指紋保護不享例外。下文近似重線／B2歷史清冊與gates依其原完整路徑快照適用，不將602或67／82當目前基線與授權。

近似重線依R2正規化後，系統 SHALL從新的physical finite supports完整重新列舉direction seeds、所有合法maximal RailTrack windows、全部track pairs／raw bodies／structured evidence，並完整執行terminal full carrier／cut、contours／outlines、ownership、relationships、ambiguity／unresolved及diagnostics。新結果 SHALL不依entity／handle／first-match／輸入順序，反向及重排保持工程語意。25mm windows、width／midline計算、terminal／ownership winner及其他工程gates MUST NOT改變。

舊automatic body candidates及其衍生terminal／ownership／relationship／diagnostics SHALL可消失、合併、重組或由不同候選取代，MUST NOT要求每個舊automatic候選有唯一保留counterpart，不以舊集合限制新完整列舉。MUST NOT為保留舊候選補列較窄window子集合、補回舊body、調ε、改25mm／width／midline或golden。原16筆178D×6／18AF×4／18B1×4／19D1×2及14筆18B0×6／1941×6／19D3×2 SHALL逐root驗原始保全、新集合完整重算、獨立supports分開及人工引用安全；原failure evidence保留歷史，不要求一對一automatic counterpart。

全部原DXF fragments的handles／segment IDs／binary64 endpoints／layer／linetype／Block lineage／transform／direction／原有限coverage SHALL完整保存。Root／role／usage／elevation owner/status／authority／activity／excluded／protected／pending／operation context SHALL保持原事實。Direct tolerant groups SHALL逐member對既有代表合格，真正獨立supports保持分開，任何正gap不橋接、原authority不擴張；不合格或無完整scope不得採用。所有新consumer SHALL可回查同一原raw finite coverage，不能只保存sidecar或只驗formal數量。

新automatic工程線／點、source alternatives及diagnostics SHALL依新完整subjects正確產生，來源／角色／valid_for／entity type可追溯；未引用的舊automatic選項不要求保留。新真正多解依新supports保持，unresolved僅在新完整證據可解決時消失，MUST NOT在出口按code／root／handles刪診斷。

Manual records、reference templates、body selections、adopted geometry、elevation values/status、confirmations、pending／excluded及Resume／recovery資料 SHALL完整保存。若舊候選被人工引用，僅在當次真實raw／leaf／authority trace、body角色及明確relationship可唯一對應新正式target且fingerprint有效時續接。無唯一mapping SHALL保留原record／reference／adopted geometry／value／status／owner，標示requires-review並阻止automatic覆蓋及完成；MUST NOT nearest／first-match／ordinal／geometry猜配或繞過fingerprint／changed-content recovery。Automatic豁免不適用人工資料。

Runtime witnesses SHALL僅屬同operation，不加schema／persistent alias／cache，不縮減正式原來源資料。Repair／selection／template／elevation／confirmation／cached及disk Resume／recovery／atomicity／serializer SHALL驗證。Gate 1 SHALL僅產生proof及R1候選分類，正式route維持67／82、tolerant正式calls=0，完成後停止待Gate 2 review。

#### Scenario: 舊automatic無counterpart仍完整重算
- **WHEN** 合格近似正規化使舊automatic body或其terminal／ownership／diagnostics消失或重組且沒有一對一counterpart
- **THEN** SHALL驗原raw／authority保全及新支持集合完整重算，不將此差異單獨列Stop Gate，不補舊window子集合

#### Scenario: 真正獨立支持與新列舉完整性
- **WHEN** 178D等案例中support35與36相隔約25mm且遠超ε，或新supports有多個合法maximal windows
- **THEN** SHALL保留獨立supports分開及所有合法新windows／pairs／bodies，完整執行terminal／ownership；誤合併或漏列 SHALL停止review

#### Scenario: helper保存raw仍不足
- **WHEN** normalizer有raw但新terminal carrier／catalogue／ownership／人工consumer無法追回原coverage或角色
- **THEN** SHALL不可R1，不因formal=0或舊automatic不需保留而跳過新完整證據

#### Scenario: 人工引用消失候選且mapping不唯一
- **WHEN** 舊automatic候選被manual／template／selection／elevation引用但沒有當次唯一raw／leaf／authority及relationship mapping
- **THEN** SHALL保留原record／reference／adopted geometry／value／status、requires-review並阻止automatic覆蓋及完成，不按geometry／nearest／ordinal猜配

#### Scenario: Fingerprint或Resume不相容
- **WHEN** DXF內容改變或derived cache不符當次policy／context
- **THEN** SHALL沿既有changed-content recovery及isolated rebuild保留人工／高程／confirmation，不用新physical key繞過fingerprint或持久化alias

#### Scenario: 新automatic多解及診斷
- **WHEN** 新支持完整重算仍有真正多解、未解ownership或relationship錯誤
- **THEN** SHALL依既有winner政策保留新ambiguity／unresolved及正確subject／owner／handles／ordering診斷，不以舊候選豁免刪除新反證

#### Scenario: Gate 1不授權activation
- **WHEN** private proof及R1候選分類完成而Gate 2尚未核准
- **THEN** SHALL保持正式67／82及tolerant正式calls=0，不跑Stage F、不更新正式docs／sync／archive，停止待review

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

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
