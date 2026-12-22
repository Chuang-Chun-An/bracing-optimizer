# dxf-corner-brace-visible-finite-support Delta

## 閱讀導航

- **P0 現在必讀**：本頁修改的 scope／有限支持規則及新增 scenarios；驗收後正式定稿精確`1e-10 mm`，任何正 gap 仍禁止。現況見[最終驗證](../../verification-report.md)；後文候選與Gate敘述保留規劃條件及歷史。
- **P1 實作前閱讀**：[design.md](../../design.md) D1–D6 與 [tasks.md](../../tasks.md) Stages A–E；本頁全部 Requirements 及原主規格未修改的相關 consumer 契約。
- **P2 需要時再讀**：[planning-evidence.md](../../planning-evidence.md)；未涉及的 Solver／UI 規格與 archived 量測可先跳過。

## RENAMED Requirements

- FROM: `### Requirement: R2 只允許exact有限閉區間聯集`
- TO: `### Requirement: R2 有限支持只允許exact聯集或嚴格近似完整覆蓋`

## MODIFIED Requirements

### Requirement: R1 同scope的可見有限支持必須具有表示不變性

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

同scope maximal continuous physical support（exact union或R2已證明之既有代表）長度 `>=100.0 mm` SHALL可提供direction seed；小於100mm不能獨立提供。Graph分割後小edges MUST NOT重新套用seed門檻。正gap兩側線長 MUST NOT相加成單一seed；短supports仍可按既有規則加入其他已成立方向。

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

## ADDED Requirements

### Requirement: R9 原始事實與人工資料保全且automatic證據完整重算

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

