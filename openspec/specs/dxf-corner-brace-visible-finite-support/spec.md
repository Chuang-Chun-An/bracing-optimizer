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

本契約屬DXF recognition product policy，MUST NOT改變Solver或既有材料hard constraints。系統 SHALL 僅在相同既有CornerBrace root、role/用途、elevation scope、visibility及人工authority boundary內正規化；root／role／usage／elevation owner/status／authority／activity／operation及visibility／lineage證據仍須完整。已解析 style 差異 SHALL 保留原屬性與來源，但不要求整 root 具有共同 style 或所有差異都被重畫吸收。Exact union 與嚴格近似去重 SHALL 分別按 R2 逐支持組驗證；不能去重的有效支持 SHALL 原樣保留，與去重結果共同分析完整候選，MUST NOT 因 mixed-style／局部未吸收而拒絕可靠整組。真正無法證明來源或權限邊界時 MUST 保留原fragments並使用統一核心的具名結果處理，不得以兩個缺值或幾何重合推定同scope或回舊算法。

同scope相同visible finite support的exact duplicate、reverse duplicate、covered、部分相交及exact adjacent表達 SHALL 得到相同physical body幾何、width、terminal語意、工程關係、ambiguity／unresolved及diagnostic工程問題／owner／順序；trace payload SHALL 如實反映原來源變動。相同有效輸入的初辨、重建及恢復另 MUST 通過 core R10 的完整工程一致性；保存狀態或採用保護標籤不是新的 physical support，也不授權跨真實來源／權限邊界合併。系統 MUST NOT跨不同root或loose-source roots創造新group。

本 R1／R2 的同 root 計算範圍 SHALL 按 scope R1 區分原來源 root 與已證明的既有 assembly；轉接該既有 grouping 不屬新增 group。Aggregate 計算身分不能取代 leaf 的原 root／owner，只有完整 constituent membership、raw／coverage／權限映射及其餘同 scope 條件均成立時才可使用原 exact／R2 規則；不同真實來源／權限／role／visibility 等邊界、缺項或只有 joined key 者 MUST NOT union，已解析 style 的差異另依本 R1／R2 處理。此定義不放寬 R2 任一幾何、直接代表或 provenance 條件。

#### Scenario: 同可見支持不同overdraw
- **WHEN** 同scope只新增或反轉完全重疊fragment，visible finite support不變
- **THEN** 工程判定及physical target SHALL 不變，新增來源只進provenance

#### Scenario: Scope不足或不同
- **WHEN** 重合fragments屬不同且未證明共同既有 assembly 的root、不同role、高程、visibility或人工authority，或 style／來源資料真正未知或矛盾，而非僅已解析線型不同
- **THEN** 系統 MUST NOT合併，SHALL保留原來源並依統一核心的來源資格／未解結果處理，不能把缺少資料當作相同scope

#### Scenario: 有一對近線不代表全root安全
- **WHEN** 某root有合格近似pair，但剩餘來源仍有其他scope差異或proof缺項
- **THEN** SHALL 只對已完整證明的支持組去重；若剩餘來源僅是不同 resolved style／不能去重而其餘證據可靠，SHALL 原樣共同分析；真正來源／權限缺項依 scope R5 未解，MUST NOT以單pair替代整root proof或切回舊辨識器

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R2 有限支持只允許exact聯集或嚴格近似完整覆蓋

系統 SHALL 保留以原 binary64 精確幾何辨識 exact duplicate／reverse／covered／partial overlap／exact adjacent 閉區間 union 的既有行為，不跨任何正 gap。同一可靠既有組內不同已解析 style SHALL 使用相同 exact 規則，保留各自來源屬性，不要求整 root style 差異全部吸收。未去重的有效支持 SHALL 原樣與去重結果共同分析；不能去重本身不構成整組來源錯誤。

近似完整覆蓋仍 SHALL 僅限同 root、role、usage、elevation scope 及 owner/status、authority boundary、activity／excluded 狀態、operation context 均已證明相同的來源；完整 visibility、leaf lineage 與 transform 仍須證明。ε SHALL 沿用已核准的精確十進位 `1e-10 mm`，不增減數值。不同 style／linetype 名稱不能單獨授權或禁止此規則，未知或矛盾 style 不能吸收，不新增輔助線角色。

每條較短有限支持兩端到既有較長代表有限線段的最短距離 SHALL 均 `<=ε`，方向相同或反向且線性方向漂移 SHALL `<=ε`；向量 d/e 的漂移平方定義為 `cross(d,e)²/min(d·d,e·e)`。較短線完整有限區間 SHALL 被代表覆蓋，僅容許 `<=ε` 的端部偏差（等號包含），超過 ε 的未覆蓋尾端 SHALL 拒絕去重。兩線沿代表方向的有限投影閉區間間任何正 gap MUST 拒絕合併，包括小於或等於 ε、1 ULP 及 subnormal 的 gap，不能補線。近似 partial overlap 而有超 ε 尾端、端點只接近卻不共線、真正不同 offset 的獨立工程支持 SHALL 保留。

每個 member SHALL 直接對同一最終既有完整 representative 通過全部條件，不得以 A近B、B近C 的傳遞鏈宣告 A近C。代表 SHALL 由既有 maximal exact continuous supports 按精確長度及無向 geometry total order deterministic 決定，不使用 handle、entity order、first-match 或 linetype 優先順序；不平均、snap、延長或合成新線。相同計算幾何保留全部來源而不選代表 handle winner。計算映射不擴張任何 fragment 原有限 authority，不能將 shared representative ID 視為原線相接或直接等價。去重證明 SHALL 按實際支持組成立，不要求每個獨立支持都帶有同一 style；其餘可靠支持不因未被代表吸收而消失。

原 binary64 endpoints、style、partitions 及各 finite coverage SHALL 保留；MUST NOT 以 rounding、quantization、一般 approximate collinearity、SOURCE_PRECISION_MM、50mm seam 或像素授權合併。這是 DXF recognition product policy，非 Solver tolerance。若誤差內存在無法安全區分的真正獨立工程線，SHALL 停止該 root 不安全採用並回 review，不自行改數值迎合結果。

Visible branch／intersection SHALL 保留，graph SHALL 由 canonical finite supports 的實際 finite intersections 切分；hidden covered endpoint 只能是 provenance coverage 界點，MUST NOT 自行成為額外物理 junction。後續既有數值 closure 政策 MUST NOT 反向用來授權此 union。已解析 LINE 顯示 pattern SHALL 不改原有限起終點／coverage，不另產生 dash fragments／gap；真正分離原線的任何正 gap MUST 保持。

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
- **THEN** SHALL停止不安全採用並回review，不自行調大或縮小ε迎合Y05

#### Scenario: 不同線型的exact重疊與相接
- **WHEN** 其餘來源邊界完整的同組支持帶不同已解析線型，形成 exact duplicate、reverse、covered、partial overlap 或 exact adjacency
- **THEN** SHALL 依相同閉區間規則只計一次有限幾何，保存全部原 style／raw／coverage，不要求代表線型優先或原屬性相同

#### Scenario: 部分去重與獨立支持同時存在
- **WHEN** 同組有合格近似重畫，也有非重疊 patterned、獨立 offset、短支持或不合格近似配對，且完整來源可靠
- **THEN** SHALL 只對合格組去重，其餘支持原樣參與完整候選與所需後段分析；不因未全吸收拒絕整組，不把未選來源僅留在 sidecar，不增加票數或刪真正歧義

#### Scenario: 顯示虛線不等於實際斷線
- **WHEN** 一條原 LINE 帶已解析非空 pattern，另一輸入為中間有正 gap 的多條原線
- **THEN** 前者 SHALL 使用原有限 LINE 幾何，後者 MUST 保留實際 gap；不得從顯示間距增刪幾何、補線或改 seed／visible-length 門檻

#### Scenario: 混合線型不掩蓋真正來源錯誤
- **WHEN** 同組另有未知／矛盾 style 或 visibility、缺 leaf／coverage、foreign root／owner／token
- **THEN** SHALL 保留具名缺項或按原契約 abort／阻止不安全採用；不能把 mixed-style 支援解讀為清除全部 scope guard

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

同scope相同physical finite supports及body角色 SHALL有穩定physical target identity，不依fragment IDs、重新編號、multiplicity或原順序。不同root、真實 source-owner／人工target權限對象或實際物理支持不同者 MUST NOT僅因幾何接近共用target；auto-only／protected標籤、確認存在或保存履歷本身 MUST NOT改 physical identity。來源／採用權限仍須在當次獨立驗證，不能藉移除真正的權限邊界使所有key相同。Raw provenance變動但physical支持不變 SHALL不自行使人工target失效；confirmation仍 MUST依目前完整工程狀態驗證，不能只靠physical key沿用。

Legacy target只有在保留原payload且同root／authority、physical支持、body role與原relationship target都唯一一對一證明時，才 SHALL允許映射。資料不足／多對一／一對多／不確定時 MUST保留原人工record及高程，阻止受影響subject自動採用並要求review；MUST NOT最近、ordinal、first-match猜配或以新automatic結果覆蓋人工決定。正式切換／退役前（Stop Gate B）MUST完成現有replay、清除／明確重新指定、source exclusion／restore、relationship targeting、elevation、confirmation及Resume相容性證明；Planning前置檢查僅要求既有來源／payload的可表達性與相容路徑盤點，不要求尚未實作的完整驗收先完成。MUST NOT新增不存在的CornerBrace專屬withdraw作為解除條件，亦不得以Column withdraw或Preview cancel代替。缺真實consumer樣本時 SHALL允許以既有serializer／public API的最小相容性fixture補驗，不因缺實例要求新schema；只有實際payload不足且無法由既有資料安全唯一重建而需要migration時，MUST先指出具體缺少欄位並停止等待migration review。

#### Scenario: 相容性驗收在正式切換前完成
- **WHEN** 來源／payload 相容路徑已盤點，開始依 tasks 實作統一核心、人工重播、模板及 cache guard
- **THEN** SHALL 在對應實作步驟建立 focused 證據，並於 D 4.1–4.3／E 5.1–5.3 完成後執行 E 5.4／5.5；全部相容性通過 Stop Gate B 前 MUST NOT 正式切換／退役，不把這些實作成果誤列為開始 Apply 的前置要求

Replay trace evidence SHALL與幾何可計算性及正式採用權限分離。Importer SHALL僅從當次真實 primitive／leaf／raw-source table 投影 private immutable finite coverage trace，保存原 authority 與 scope rejection reasons；protected／pending／excluded／unknown 可被觀察及在來源幾何證據完整時由同一核心計算，但 MUST NOT 因此取得 auto-only、active、正式連接或覆蓋人工決策的權限。實際缺少來源證據者仍拒絕不安全採用，不以舊辨識器替代證明。不完整 trace MUST拒絕 mapping。Handoff SHALL由單次 operation owner 透過 private call-local sink/return 完成，正常或失敗離開後清空並失效，不進 result、serializer、cache 或長期 state。Saved trace MUST能由既有 saved evidence 與本次 raw table 完整核對，不能由名稱／近似 geometry 發明 mapping；無法證明仍保留原人工 record 要求 review。

#### Scenario: Protected來源可追溯但不能canonical辨識
- **WHEN** 當次 Importer 具有 protected／pending／excluded source 的完整 raw／leaf／finite coverage
- **THEN** SHALL提供如實 authority 的來源證據，來源完整時使用同一核心；人工採用、pending與excluded保護另驗，不因可計算就洗成auto-only或產生無權formal

#### Scenario: Replay trace operation結束或失敗
- **WHEN** convert 或 staged 操作正常結束、拋出 exception，或 consumer 提供另一 operation token
- **THEN** Collector SHALL清空且原 token 不可再用於 mapping，trace MUST NOT留在 result、serializer、cache 或 Workflow 長期 state

Pending membership、成功移除及requires-review歸屬 SHALL依原subject/input record判斷，MUST NOT以display ID、report label或message text作身分。必要disposition SHALL只在當次呼叫內存在、immutable且不持久化；既有user-facing label格式 SHALL保持。不同subjects即使label相同 SHALL獨立處理；pending與excluded共存者restore後 MUST NOT因可追溯而自動轉active，SHALL保留原record要求review；reference-template僅在新operation完成其專屬唯一manual replay後，才可解除該input的pending。

`reference_template` replay SHALL以原manual payload中的subject/source fingerprint、選定template/reference、明確Waler/Strut targets、adopted world line及offset/station形成saved-side contract，MUST NOT要求不存在的saved body signature或僅因saved result不存在而拒絕。Current side SHALL另以同一operation的raw/leaf/atomic trace、活動來源、protected authority及既有template reconstruction的有限relationship完整驗證；MUST NOT從payload發明raw provenance。Body-selection SHALL仍要求完整saved/current physical body及唯一provenance mapping，MUST NOT借template路徑繞過。

Template manual trace consumer SHALL與automatic採用資格分離；只影響automatic高程／採用或normalization資格的缺項，MUST NOT單獨否定已有完整來源／authority及有限關係證明的原人工template續接。實際authority/source/leaf/coverage或relationship缺失、矛盾及非唯一 SHALL拒絕manual mapping；protected／unknown MUST NOT因此變auto-only或取得automatic採用權限；幾何使用共同核心不等於人工重播成功。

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

所有正式入口 SHALL 從同一份統一核心的 structured geometry／admission／單位／選擇／Terminal／Ownership／relationship 事實投影診斷，不再有 legacy branch 專屬幾何或 warning 例外。相同有效輸入 SHALL 依工程 subject 與問題定 owner、保留相關 handles／coverage、以 deterministic 問題／physical subject 順序呈現。其他角色原規則不變。

相同 scope／physical body 的多份 raw proof 不得單獨產生正式 DUPLICATED_COMPONENT；真正不同構件及來源仍依既有規則診斷。同一未解來源的非等價 interpretations MUST 保留有限支持、競爭與 BODY_UNRESOLVED，不因 midline 接近、fragment count、first source 或通用候選合併冒稱正式構件合併。等價合併或 owner 重定位只在完整工程證明下成立，不能在出口按 code／root／handles 清訊息。

G1／G2／G3 成功且候選可唯一歸入最終成功單位時，落選／停止事實 SHALL 依 G4 保留原 verdict、原因、owner、來源及 winner 對應為非阻擋調查紀錄；未證明部分、單位同分／無 winner、真正跨組支持／Terminal／Ownership、多關係、人工／高程／authority 問題仍保持原阻擋。缺優化證明本身不新增工程錯誤，也不藉另一單位成功消除錯誤。

T8 SHALL 如實記錄每組當地 Body／來源／cuts／admission／relationship、獨立性依據及重型分析未執行，不捏造未列舉 hypotheses、假 contour=0 或 Ownership proved。已適用組當地失敗保持具體 blocking，不換模板／winner；來源／獨立性不足時沿同一完整核心處理，不能用 miss 改一般排名／阻擋或私下轉舊路徑。

舊 legacy 與統一核心的 diagnostics 差異 SHALL 按 core R9／R10 逐來源與工程理由驗收；歷史 277／454、60+16 或其他數量不是目前 expected，MUST NOT 靠改 golden、排序全部結果或刪 evidence 通過。

#### Scenario: Raw overdraw不是重複構件
- **WHEN** 同一物理支持新增 covered／reverse duplicates 而沒有額外工程構件
- **THEN** SHALL 保留全部原 trace，不單獨增加正式構件重複警告；初辨及恢復使用相同判準

#### Scenario: 真正多解不靠hidden票數解除
- **WHEN** G1／G2 後仍有非等價同分、active Bodies 有真正 Ownership 多解或來源未解
- **THEN** SHALL 保留競爭與阻擋，不以新增 covered endpoint、重排或另一單位成功選出答案

#### Scenario: Fallback分類缺乏structured證明
- **WHEN** 缺少 structured evidence 區分工程 duplicate 與非正式 candidate consolidation
- **THEN** SHALL 保留原工程證據與具體未解，停止該 producer 驗收並列缺項，不按代碼／handles 清除或回舊算法

#### Scenario: 成功單位保留落選停止事實
- **WHEN** 同次 operation 有成功單位落選紀錄及未證明部分的同類停止事實
- **THEN** SHALL 只對前者投影非阻擋，後者保留其 owner／handles／原因與完成阻擋

#### Scenario: 模板沒有執行重型調查
- **WHEN** T8 合格實例只計算來源、本體、cuts 及當地關係
- **THEN** SHALL 如實記錄未執行，不偽造 Ownership 或把該空缺當成零關係證明

#### Scenario: Y05預期差異須先核准
- **WHEN** 對照原 Y05 與統一核心，有超出本案已選定共同有限支持政策的新工程差異
- **THEN** SHALL 逐來源保存 physical 對應、工程理由與完整 ordering 供 review；不改 golden 或用支數相同跳過，已確認政策內的普通接線修正不反覆重開產品決策。

#### Scenario: 多解候選不是已合併的正式構件
- **WHEN** 同 source 的非等價 interpretations 仍未解，且沒有對應正式 CornerBrace
- **THEN** SHALL 保留各自 Body／競爭／root 未解 evidence，不因通用近軸候選合併產生正式構件已合併警告、搬 owner 或刪反證。

#### Scenario: Fallback只改候選duplicate warning emission
- **WHEN** 遷移舊 fallback 的 candidate-consolidation 診斷契約到統一核心
- **THEN** SHALL 依當次 structured body／formal evidence 區分正式 duplicate 與非正式事件，保留全部工程問題與原來源；此歷史情境不再授權保留舊幾何或 legacy branch。

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 T1–T8，或其模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別使用合格局部幾何最佳化或同一完整核心；原來源／權限／有限覆蓋與真正阻擋 MUST 保持，不切換舊辨識器。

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

全部原DXF fragments的handles／segment IDs／binary64 endpoints／layer／linetype／Block lineage／transform／direction／原有限coverage SHALL完整保存。Root／role／usage／elevation owner/status／authority／activity／excluded／protected／pending／operation context SHALL保持原事實。Direct tolerant groups SHALL逐member對既有代表合格，真正獨立supports保持分開，任何正gap不橋接、原authority不擴張；去重不合格不得採用該合併，可靠未去重支持仍依 R1／R2 共同分析；真正無完整來源／權限證據不得不安全採用。所有新consumer SHALL可回查同一原raw finite coverage，不能只保存sidecar或只驗formal數量。

新automatic工程線／點、source alternatives及diagnostics SHALL依新完整subjects正確產生，來源／角色／valid_for／entity type可追溯；未引用的舊automatic選項不要求保留。新真正多解依新supports保持，unresolved僅在新完整證據可解決時消失，MUST NOT在出口按code／root／handles刪診斷。

Manual records、reference templates、body selections、adopted geometry、elevation values/status、confirmations、pending／excluded及Resume／recovery資料 SHALL完整保存。若舊候選被人工引用，僅在當次真實raw／leaf／authority trace、body角色及明確relationship可唯一對應新正式target且fingerprint有效時續接。無唯一mapping SHALL保留原record／reference／adopted geometry／value／status／owner，標示requires-review並阻止automatic覆蓋及完成；MUST NOT nearest／first-match／ordinal／geometry猜配或繞過fingerprint／changed-content recovery。Automatic豁免不適用人工資料。

Runtime witnesses SHALL僅屬同operation，不加schema／persistent alias／cache，不縮減正式原來源資料。Repair／selection／template／elevation／confirmation／cached及disk Resume／recovery／atomicity／serializer SHALL驗證。歷史Gate 1／Gate 2與67／82僅作當時驗收索引；當前正式route SHALL依core R8統一，不再以歷史分流限制protected來源的幾何計算。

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
- **WHEN** caller只有歷史proof、分類或67／82分流結果，沒有當次來源與採用證據
- **THEN** SHALL依當次來源／權限及core R8重驗，不借用歷史snapshot、不復活舊runtime算法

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
