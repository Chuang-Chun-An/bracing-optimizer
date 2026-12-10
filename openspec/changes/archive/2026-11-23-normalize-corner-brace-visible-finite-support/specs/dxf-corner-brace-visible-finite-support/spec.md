## 閱讀導航

- **P0 現在必讀**：R1 scope／invariance、R3 seed／width、R6人工安全、R7 diagnostics。
- **P1 實作前閱讀**：R2/R4/R5與design D1–D6；量效能時讀R8、tasks Phase 6。
- **P2 需要時再讀**：planning-evidence.md原始payload；既有memo與Solver規格可先跳過。

## Purpose

定義既有CornerBrace root與工程權限範圍內，以真正連續且有界的可見線形辨識角撐，而不讓不可見重複製圖資訊改變width、方向、junction或工程判斷。同時保留所有原始來源追溯、人工決策與高程權限，並明定相容性未證明時的保守停止行為。

## ADDED Requirements

### Requirement: R1 同scope的可見有限支持必須具有表示不變性

本契約屬DXF recognition product policy，MUST NOT改變Solver或既有材料hard constraints。系統 SHALL 僅在相同既有CornerBrace root、role/用途、elevation scope、已解析visible style/visibility及人工authority boundary內正規化。無法證明相同scope時 MUST 保留原fragments並使用原處理，不得以兩個缺值或幾何重合推定同scope。

同scope相同visible finite support的exact duplicate、reverse duplicate、covered、部分相交及exact adjacent表達 SHALL 得到相同physical body幾何、width、terminal語意、工程關係、ambiguity／unresolved及diagnostic工程問題／owner／順序；trace payload SHALL 如實反映原來源變動。系統 MUST NOT跨不同root或loose-source roots創造新group。

#### Scenario: 同可見支持不同overdraw
- **WHEN** 同scope只新增或反轉完全重疊fragment，visible finite support不變
- **THEN** 工程判定及physical target SHALL 不變，新增來源只進provenance

#### Scenario: Scope不足或不同
- **WHEN** 重合fragments屬不同root、role、高程、visible style或人工authority，或無足夠scope資料
- **THEN** 系統 MUST NOT合併，SHALL保留原流程及來源，不能把缺少資料當作相同scope

### Requirement: R2 只允許exact有限閉區間聯集

系統 SHALL 以原binary64座標的精確幾何值辨識同一supporting line；只對exact相同／反向、共線且覆蓋／閉區間相交／端點完全相接的interval作union。MUST 保留finite extent與任何正gap。MUST NOT rounding、quantization、approximate collinearity、以SOURCE_PRECISION_MM合併近似線、以50mm seam延長visible support或以像素作辨識輸入。

Visible branch／intersection SHALL 保留，graph SHALL 由canonical finite supports的實際finite intersections切分；hidden covered endpoint只能是provenance coverage界點，MUST NOT自行成為額外物理junction。後續既有數值closure政策 MUST NOT反向用來授權此union。

#### Scenario: 覆蓋與相交
- **WHEN** 共線[0,600]、[100,300]及[500,800]屬同scope
- **THEN** 計算支持 SHALL 為[0,800]，所有原有限區間與方向 SHALL 保留追溯

#### Scenario: Exact adjacent與正gap邊界
- **WHEN** interval端點完全相等，或相差任何正值
- **THEN** 前者 SHALL union，後者 MUST 保留兩個continuous supports，包含小於SOURCE_PRECISION_MM的正gap

#### Scenario: 近似共線不能授權union
- **WHEN** 兩線僅在正式數值精度內接近而非exact共線／相接
- **THEN** 此normalization MUST NOT合併，既有下游容差判定另依原規則處理

### Requirement: R3 方向與width必須基於唯一continuous finite support

同scope maximal exact continuous support長度 `>=100.0 mm` SHALL可提供direction seed；小於100mm不能獨立提供。Graph分割後小edges MUST NOT重新套用seed門檻。正gap兩側線長 MUST NOT相加成單一seed；短supports仍可按既有規則加入其他已成立方向。

每track offset SHALL以唯一physical有限線形的弧長積分平均計算：每canonical interval以真實有限長度加權其兩端normal offset平均值，同線overlap只算一次、gap不貢獻長度。MUST NOT按原fragments、duplicates、covered來源或canonical interval數投票。不同offset的真正可見支持各自參與；計算一個body的separation及midline時，兩selected tracks SHALL投影至同一body canonical normal／共同frame後比較，不得直接相減不同normal相對原點的offset。固定canonical計算順序 SHALL消除entity order依賴。既有2°、25mm spread、width>250且<=600、coverage、extension與slenderness門檻 MUST保持。

Direction hypothesis成立 SHALL仍由同root／scope合法maximal continuous supports提供seed，沿用完整列舉與既有方向規則。特定body的共同frame／canonical normal SHALL只由該body實際selected physical rail supports決定，按最長continuous interval、等長exact geometry key及由幾何決定正負號的deterministic rule建立；MUST NOT使用未選root支持、fragment IDs、handles、entity order或multiplicity。兩selected tracks的offsets、separation、midline及width SHALL全部在該共同frame計算。Selected supports MUST NOT重新要求各自>=100mm；root合法seed已成立時，短supports SHALL仍可按既有規則加入並形成body，MUST NOT新增body淘汰規則。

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

#### Scenario: 兩側fragmentation不同
- **WHEN** 正常角撐一側或兩側rails拆成75mm exact adjacent fragments，其他工程證據不變
- **THEN** 兩側 SHALL與continuous rail得到相同body／width／terminal／ownership工程結果，真正多解仍保持多解

#### Scenario: Covered票數不得改width
- **WHEN** 同track在offset0及20mm有等長visible supports，另一track在300mm，新增任意同線covered fragments
- **THEN** 第一track offset SHALL固定10mm，separation SHALL固定290mm，MUST NOT變293.333或295mm

#### Scenario: 不連續interval不是各一票
- **WHEN** 同hypothesis一條offset0支持長300mm，另一條offset20支持長900mm，且各interval的切法不同
- **THEN** offset SHALL為15mm，切段或增加covered provenance MUST NOT改此值，gap MUST NOT計入權重

### Requirement: R4 Junction與terminal ownership必須分開證明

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

### Requirement: R6 Physical identity與人工authority必須安全

同scope相同physical finite supports及body角色 SHALL有穩定physical target identity，不依fragment IDs、重新編號、multiplicity或原順序。不同root／authority或實際物理支持不同者 MUST NOT僅因幾何接近共用target。Raw provenance變動但physical支持不變 SHALL不自行使人工target失效；confirmation仍 MUST依目前完整工程狀態驗證，不能只靠physical key沿用。

Legacy target只有在保留原payload且同root／authority、physical支持、body role與原relationship target都唯一一對一證明時，才 SHALL允許映射。資料不足／多對一／一對多／不確定時 MUST保留原人工record及高程，阻止受影響subject自動採用並要求review；MUST NOT最近、ordinal、first-match猜配或以新automatic結果覆蓋人工決定。Apply前 MUST完成現有replay、清除／明確重新指定、source exclusion／restore、relationship targeting、elevation、confirmation及Resume相容性證明；MUST NOT新增不存在的CornerBrace專屬withdraw作為解除條件，亦不得以Column withdraw或Preview cancel代替。缺真實consumer樣本時 SHALL允許以既有serializer／public API的最小相容性fixture補驗，不因缺實例要求新schema；只有實際payload不足且無法由既有資料安全唯一重建而需要migration時，MUST先指出具體缺少欄位並停止等待migration review。

#### Scenario: 表示改變但人工target唯一
- **WHEN** raw fragmentation改變而同authority physical target與relationship可唯一證明相同
- **THEN** 人工選擇 SHALL保留，elevation SHALL僅按原規則唯一繼承；confirmation SHALL另驗當前完整工程簽章

#### Scenario: 無法唯一映射舊決策
- **WHEN** Resume或source exclusion／restore的automatic replay找不到唯一legacy→physical target映射
- **THEN** 系統 SHALL保留原決策與數值並要求review，MUST NOT靜默丟棄、覆寫或改用新automatic結果

#### Scenario: 實際工程狀態改變
- **WHEN** physical支持不變但高程、relationship或其他confirmation工程事實改變
- **THEN** target identity不應假裝幾何改變，但confirmation SHALL依既有狀態簽章失效／重新驗證，不自動沿用

#### Scenario: 持久payload不足
- **WHEN** 舊資料無法重建唯一physical mapping且需要新增或遷移schema
- **THEN** 本change MUST停止Apply，先review版本、舊檔、雙向相容及回復方案，不能假設不需migration

#### Scenario: DXF改檔不能繞過來源authority
- **WHEN** 真正修改DXF fragmentation使source fingerprint改變，即使可見physical support相同
- **THEN** 系統 MUST保留既有Resume fingerprint／changed-content recovery gate，不得用physical key直接重綁人工target；存續repair source仍 SHALL要求review，原決策不能被automatic覆蓋

### Requirement: R7 Diagnostics與ambiguity必須反映canonical工程問題

同scope同physical body的不同raw proofs SHALL不產生額外duplicate component warning；真正不同的工程構件／source identities仍依既有規則診斷。Diagnostic SHALL依canonical工程subject與問題定owner、保留全部相關handles及coverage證據、採deterministic問題／physical subject順序。MUST NOT用fragment count、first source或事後依code刪警告維持舊數量。

真問題維持、等價proof重複合併、representation-only假警告消失、owner重定位只在有工程證明時成立。真正多body／terminal／ownership解 SHALL保持ambiguity／unresolved；表示only split或浮點路徑不能新增工程ambiguity。對舊人工target無唯一映射者 SHALL停止自動採用要求review。Y05新增契約expected MUST逐root／body／warning先review，不得把277→276、454→455或60支相同當成自動核准。

同一unresolved來源的非等價body interpretations MUST保留各自有限支持與競爭證據，不能僅因midline接近就當成多個已合併正式工程構件，產生DUPLICATED_COMPONENT或丟失body evidence。這不取消真正不同正式構件的既有duplicate診斷；不得事後按code清訊息。

#### Scenario: Raw overdraw不是重複構件
- **WHEN** 同physical support新增covered或reverse duplicates且沒有額外工程構件
- **THEN** 系統 MUST NOT僅因此新增DUPLICATED_COMPONENT，SHALL保留所有來源trace

#### Scenario: 真正多解不靠hidden票數解除
- **WHEN** 相同visible支持存在兩種非等價body或ownership解
- **THEN** 任意新增covered endpoint／重複線或改entity order MUST NOT選出唯一答案，SHALL保持unresolved

#### Scenario: Y05預期差異須先核准
- **WHEN** 178D／18AF／19D4的body或warning owner／數量改變
- **THEN** SHALL逐筆提供physical對應、工程原因與正式expected順序供review，未核准前 MUST NOT更新golden或進入production實作

#### Scenario: 多解候選不是已合併的正式構件
- **WHEN** 同source body仍unresolved且沒有正式CornerBrace，通用近軸線dedup只是合併其候選interpretations
- **THEN** 系統 MUST保留多解body evidence與原root unresolved owner，MUST NOT產生「正式工程構件已合併」warning或把該warning移至另一root；完整新D3下的總數未驗證前不得用441／290等條件式數量更新golden

### Requirement: R8 效能驗收必須揭露完整成本與語意

系統驗收 SHALL先通過synthetic invariance、人工identity／Resume與已核准Y05契約，再測效能。SHALL分別揭露raw／computation segments、roots、RailTracks、raw／final body evidence、graph V/E、contours、anchoring及ownership comparisons、candidates／正式braces及完整recognition wall time；揭露normalization／provenance成本、process條件、run order與全部樣本。MUST NOT以segments減幅、cProfile cumulative相加、heavy observer或parallel process觀察宣稱正常加速；不得刪合法cycle／candidate、放寬工程規則或加其他cache補KPI。

#### Scenario: Segments下降但contours不變
- **WHEN** computation segments減少44%左右但tracks、bodies與contours維持相同
- **THEN** SHALL如實報告，MUST NOT推估總時間同比下降，SHALL用低干擾正常wall-time驗證淨收益

#### Scenario: 語意或authority gate未通過
- **WHEN** 任一correctness、scope、人工mapping或診斷expected仍Blocking
- **THEN** SHALL停止實作／效能成功宣告並回review，不以速度換取誤配或刪除原evidence
