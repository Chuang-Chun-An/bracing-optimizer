# dxf-corner-brace-canonical-finite-support-core Specification

## 閱讀導航

- **P0 現在必讀**：R1完整scope及當次生命週期、R4 selected-body共同frame、R8正式caller整合gates與持久輸出邊界。
- **P1 實作前閱讀**：幾何／來源讀R2/R3/R5；terminal/ownership讀R6/R7；驗收讀R9與design對應Decision。
- **P2 需要時再讀**：planning-evidence所列父change核准證據；人工identity、Resume及diagnostic producer不在本能力，可先跳過。

- **本體選擇／條件式閱讀（P1）**：本規格引用 G1–G4 時，另讀[來源內分組與完整本體選擇](../dxf-corner-brace-body-group-selection/spec.md)；未證明範圍保留原流程與原阻擋。
- **P1／圖塊模板適用時必讀**：[同圖塊本體模板 T1–T8](../dxf-corner-brace-block-body-template/spec.md)；下列完整辨識規則的模板例外僅限該能力資格，未命中與 fallback 保持原契約。
- **P1／合格模板條件式閱讀**：[模板 T8](../dxf-corner-brace-block-body-template/spec.md) 的完整集合、跨組獨立性與重型分析未執行例外；資格不足仍維持目前完整辨識。

## Purpose

定義可獨立驗證的CornerBrace有限幾何核心：在完整同scope proof內，以exact continuous support建立方向與body測量，完整保留原fragments的有限來源證據，並向既有terminal／ownership政策提供一致輸入。核心不自行授權產品分支；正式caller僅可依R8通過整合gates後按當次proof使用，不改本核心幾何／ownership政策或持久資料結構。

## Requirements

### Requirement: R1 核心只能消費完整同scope proof且資料限當次root

root-owned supports／proof／coverage SHALL 仍各自建立與驗證；同 root 的實際 immutable 證據 SHALL 依 dxf-corner-brace-block-body-template T3 一次建立、一次獨立完整結構檢核後重用，逐 consumer 的 live 授權與逐 Body coverage 不省略。僅同能力 T1–T7 的純局部 Body 模板可跨合格 INSERT 共用，不共用 root bundle／scope proof／raw WCS 幾何。

核心 SHALL僅接受與實際原source／leaf集合相符、來源可追溯且完整的既有same-scope proof。不同root、role/usage、elevation owner/status、resolved style/visibility或authority MUST NOT合併；唯一style例外須有visible-finite-support R2完整直接代表證明且符合normalization-scope-proof R2／R5，其他root／role／usage／elevation owner/status／authority／activity／operation及visibility／lineage邊界不變。Protected、unknown、missing、conflicting或無唯一partition的root SHALL整體回報不可建立canonical輸入並保留原流程；MUST NOT跳過問題fragments做部分canonical，或以兩個None、同layer、同數值／幾何重合替代proof。

Support／provenance／measurement資料 SHALL為不可變當次派生值，不得持有live Workflow或可編輯DXF引用；正常結束與例外離開均不得留在global、跨root／operation cache、Review／Project或persistent payload。這是DXF recognition contract／Implementation Detail，不新增Solver或材料Engineering Hard Constraint。

#### Scenario: 完整proof對應原輸入
- **WHEN** 呼叫者提供完整active、auto-only且同scope的proof與完全對應的原finite sources
- **THEN** 核心 SHALL允許建立當次canonical輸入，並保留每項proof的producer與owner reference

#### Scenario: Proof失配或人工保護
- **WHEN** proof缺失、對應另一source集合、含protected/pending/excluded/unknown authority，或存在多scope partition
- **THEN** 整root SHALL不可建立canonical輸入，原來源及人工record保持不變，不得提升局部proof

#### Scenario: 操作結束或失敗
- **WHEN** 這次root計算完成、被丟棄或發生例外
- **THEN** 新派生bundle／view SHALL隨當次私有資料釋放，不寫入result、serializer或任何跨operation cache

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R2 計算支持僅允許exact聯集及已證明的近似完整覆蓋

核心 SHALL將原binary64座標當作精確幾何值，僅對exact同一直線上的duplicate、reverse duplicate、covered、部分重疊及端點完全相等的閉區間聯集，形成maximal continuous supports。任何正gap與真正獨立的supporting line MUST保留。唯一近似例外 SHALL完整遵守visible-finite-support R2的同scope、finite distance／方向漂移<=ε、完整覆蓋（端部偏差<=ε）、exact零gap、每member直接對最終既有代表及deterministic geometry規則；ε目前為待驗證1e-10 mm候選。MUST NOT以rounding、quantization、一般approximate collinearity、SOURCE_PRECISION_MM、bbox、50mm seam或像素授權union。無法安全表示的nonfinite／退化／unsupported輸入 SHALL保留原來源並使整root不可canonical，不得近似成功。

原signed zero的binary64 bits SHALL保留於provenance；計算幾何可將+0/-0視為同一位置。可見branch仍 SHALL保留為實際有限幾何，hidden covered endpoints僅作coverage界點，不自行新增物理graph junction。

#### Scenario: Duplicate covered overlap與相接
- **WHEN** 同scope輸入[0,600]、反向[600,0]、[100,300]、[500,800]及[800,900]的exact共線支持
- **THEN** computation geometry SHALL為[0,900]，全部原閉區間仍可逐段追溯

#### Scenario: 任意正gap
- **WHEN** 兩個同線閉區間端點相差任意正值，包含小於SOURCE_PRECISION_MM或50mm的gap
- **THEN** 核心 MUST保留為兩個continuous supports，不把gap長度計入visible coverage或seed

#### Scenario: 近似共線不授權union
- **WHEN** 兩線僅在既有數值容差內接近，未通過visible-finite-support R2完整直接代表證明
- **THEN** 核心 MUST保留不同supports；下游既有容差判斷不能反向授權exact union

#### Scenario: 表示重排與signed zero
- **WHEN** 只反轉／重排原fragments、加入exact duplicate或改變座標零的符號
- **THEN** canonical finite geometry及順序 SHALL不變，原方向、順序與binary64 bits SHALL仍可追回

#### Scenario: 嚴格近似代表只計一次
- **WHEN** 每member直接對同scope既有最終代表通過visible R2且來源完整
- **THEN** 核心 SHALL只計一份physical support，raw geometry／provenance不改，不增加seed／track／pair／width／body／terminal／ownership票數

#### Scenario: 近似鏈及正gap不造支持
- **WHEN** A/B、B/C合格但A/C不合格，或有正gap、超ε尾端或真獨立offset
- **THEN** MUST NOT以傳遞性、代表ID或seam補成連續支持；原有限來源及反證保持

### Requirement: R3 方向seed須基於continuous support且完整列舉

本 Requirement 的完整 seeds／windows／pairs 列舉 SHALL 適用模板建立者及所有完整辨識／fallback。符合 dxf-corner-brace-block-body-template T1–T7 的後續實例 SHALL 直接產生模板本體，省略本實例未執行的本體搜尋；MUST 不偽造未列舉 Tracks／pairs。此為路徑契約例外，不改本演算法的完整 25.0 mm 邊界、validity／maximality、方向規則或 oracle。

核心 SHALL在graph intersection splitting之前，以長度`>=100.0 mm`的maximal continuous physical support（exact union或visible-finite-support R2已證明之既有代表）提供方向seed；小於100mm者不得獨立seed，但 SHALL沿既有規則加入已成立方向。Direction、normal及代表支持 SHALL依physical geometry deterministic決定，不依原ID／handle、multiplicity或entity order；既有方向差`<=2°`、normal spread`<=25.0 mm`、完整track-window與track-pair列舉 SHALL保留。

每個RailTrack window MUST在同一候選方向frame中，以所有member的全部有限端點證明normal spread `<=25.0 mm`後才成為valid window。Set maximality MUST只在valid windows之間判定；尚未驗證或已因完整有限端點、方向或其他既有window條件失敗的超集合，MUST NOT刪除、遮蔽或取代其中仍合法的singleton／子視窗。對同一合法方向hypothesis，系統 SHALL保留全部inclusion-maximal valid windows及其既有deterministic track identities；嚴格包含於另一個valid window的同方向子集合 MAY依既有maximality規則移除。

`25.0 mm`邊界 MUST使用既有binary64有限幾何直接比較：完整spread等於`25.0 mm` SHALL合法，`math.nextafter(25.0, +∞)`及任何更大的正超界 SHALL不合法。系統 MUST NOT以epsilon、rounding、quantization、座標大小、Block transform、名義寬度、root／handle或第一端點特例放寬此邊界。Window validity、maximality及輸出ordering SHALL不受source輸入順序、有限線起終點方向或等價nested Block traversal順序影響。

核心 MUST NOT以first-fit、first seed、longest-only、固定80% projection overlap、端板必要條件或graph小edge重新套seed而漏掉合法hypothesis。最長support只是已成立hypothesis的代表方向規則，不得成為刪除其他非等價方向的規則。恢復的RailTrack只 SHALL進入既有pair／Body／downstream gates；它本身不得授權Body selection、formal CornerBrace、Terminal、Ownership或relationship winner。

#### Scenario: 600與8乘75
- **WHEN** 同一600mm可見支持分別為一段、8×75mm exact adjacent或正反向混合fragments
- **THEN** 核心 SHALL得到相同合法方向與幾何hypotheses；其他工程證據相同時不因75mm fragments失去body

#### Scenario: 100mm等號與graph切分
- **WHEN** maximal support恰100mm，branch使下游graph分成兩條50mm edges
- **THEN** support SHALL仍可提供seed；真正小於100mm的獨立supports不得靠跨gap相加取得seed

#### Scenario: Normal windows存在多個合法解
- **WHEN** physical supports的offsets為0、20、40mm
- **THEN** SHALL保留所有合法非等價windows，包括{0,20}與{20,40}，不得合併spread40mm或選第一個window

#### Scenario: 無效超集合不得刪除合法子視窗
- **WHEN** 一個由第一端點形成的較大window在完整有限端點frame中spread大於25mm，但其中singleton或較小member集合的完整spread仍`<=25.0 mm`
- **THEN** 較大window MUST被拒絕，且每個未被其他valid window嚴格包含的合法子視窗 SHALL仍形成RailTrack hypothesis
- **AND** 系統 MUST NOT因較大window曾被視為maximal而遺失其合法members

#### Scenario: 斜線末端使大視窗超界
- **WHEN** 一條方向差`<=2°`的有限斜線與其他supports在第一端點落入25mm，但其另一端使整組完整spread大於25mm
- **THEN** 包含該斜線的超界window MUST被拒絕
- **AND** 不含該斜線且完整spread合法的子視窗 SHALL依valid-window maximality保留

#### Scenario: 25 mm等號與1 ULP邊界
- **WHEN** 兩個或多個members的全部有限端點normal spread分別為`math.nextafter(25.0, 0.0)`、`25.0`及`math.nextafter(25.0, +∞)`
- **THEN** 前兩者 SHALL可形成valid window，後者 MUST被拒絕
- **AND** 後者不得因座標轉換誤差、epsilon或rounding被提升為合法

#### Scenario: Exact同線短support與長support
- **WHEN** 小於100mm的短support與已合法seed的長support在同一方向hypothesis中形成完整spread`<=25.0 mm`的valid window
- **THEN** 短support SHALL可加入該window且不必重新取得seed資格
- **AND** 若包含它的另一個超集合無效，該無效超集合不得刪除此valid window

#### Scenario: 順序及方向不影響視窗集合
- **WHEN** 相同finite supports改變輸入順序、反轉任意線段起終點或改變等價source traversal順序
- **THEN** valid windows、maximal member sets、RailTrack identities及deterministic ordering SHALL保持等價

#### Scenario: Nested Block世界座標
- **WHEN** 相同local fragments經nested Block transform投影為world finite endpoints，且world frame中一組spread`<=25.0 mm`、另一組spread`>25.0 mm`
- **THEN** 系統 SHALL只依world finite geometry保留前者並拒絕後者
- **AND** MUST NOT因transform深度、local座標或root identity改變25mm邊界

#### Scenario: 恢復Track不跳過後段規則
- **WHEN** valid-subwindow規則恢復先前遺失的RailTrack及其pair／Body hypothesis
- **THEN** 該hypothesis SHALL仍完整通過既有width、coverage、visible-length、relationship、Terminal、Ownership及Body selection規則後才可成為formal CornerBrace
- **AND** 系統 MUST NOT僅因其來自恢復的valid window而優先選擇或正式化

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R4 每個body必須在selected-only共同frame積分測量

本 Requirement 下文的 selected-only 逐 Body 積分 SHALL 保持於完整辨識與模板建立者。只有 dxf-corner-brace-block-body-template T1–T7 合格套用者 SHALL 使用第一支選中本體的局部 frame／width／midline／有限範圍經實例變換的幾何，不以目前實例重新積分改寫模板量測。這是核准的幾何量測例外；實際 selected source coverage、visible unions、當地關係與 hard gates SHALL 仍依本實例計算，並依 T7 驗收差異，MUST 不用 0.5／12 mm 放寬原工程門檻。

特定body的common direction／canonical normal SHALL僅由其實際selected physical rail supports決定：選最長continuous interval、等長以exact geometry key決定代表，再由可見幾何deterministic固定正負號。Root內未選supports、fragment IDs／handles、順序或multiplicity MUST NOT影響此frame。Root方向已合法成立時，selected短supports MUST NOT重新被要求各自`>=100mm`，不得新增body淘汰規則。

兩條selected tracks SHALL投影至上述同一body frame後計算offset、separation、midline、station、coverage及gap。每track offset SHALL等於其唯一physical finite線形的弧長積分平均：各不重複同線interval的真實長度，乘兩端normal offset平均值，再除以全部真實長度；gap與重疊票數不貢獻額外長度。不同offset的真可見支持各自計入，不按fragment或interval數投票；加總順序 SHALL依canonical geometry固定。

Body measurement view MUST NOT回寫root RailTrack／coverage projection、修改既有maximum-evidence selection評分或以不同frame offsets直接相減。Relationship-dependent結果 SHALL獨立保存，不污染body geometry；width`>250且<=600mm`、coverage`>=50%`、expected slenderness`>=3`、每端extension`<=600mm`及逐gap有限證據規則 MUST保持。

#### Scenario: Selected短支持與未選長支持
- **WHEN** root有合法continuous seed，而某body選中的支持都短於100mm，另有較長但未選的tilted support
- **THEN** selected supports SHALL可依原規則形成body；未選支持改長／重排不得改body共同frame或再淘汰該body

#### Scenario: Covered票數不改290mm
- **WHEN** 同track在offset0及20mm有等長可見支持，對面track在offset300mm，任意增加covered／reverse fragments
- **THEN** 前者offset SHALL為10mm、separation SHALL固定290mm，不得變成293.333或295mm

#### Scenario: 有限長度比例不同
- **WHEN** 同hypothesis在offset0的可見支持長300mm，在offset20的支持長900mm，切分方式不同
- **THEN** offset SHALL為15mm，gap與fragment數不得改變權重

#### Scenario: 共同frame與selection隔離
- **WHEN** 兩selected tracks原各有不同root normal，或同body評估多組relationships
- **THEN** body尺寸及每組relationship測量 SHALL使用一致body frame；root tracks／selection score SHALL不變，各relationship結果隔離

#### Scenario: 工程等號邊界
- **WHEN** separation恰250或600mm、coverage恰50%、slenderness恰3或extension恰600mm
- **THEN** 250mm separation MUST不合格；600mm separation、50% coverage、3 slenderness及600mm extension SHALL按原包含等號規則處理，不以本core放寬其他條件

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R5 原fragment evidence必須完整且局限其實際coverage

本次模板集合 SHALL 依T1–T8／G1／G3完整證明所有組及當地來源；raw／physical supports／atomic coverage、逐Body selected IDs／有限範圍與Terminal carrier／cut witness仍逐項驗證。只有重型graph／contour／outline／Ownership可未執行，相關來源鏈在實際產生該證據時完整查核；未執行時依當地有限本體／cuts／集合與獨立性證據，不塞空proved、不借首支權限。不同組及未歸屬來源全部可查，不能只驗成功的一組。

本次完整性與獨立性證明 SHALL 只作模板安全資格，不改一般分組／G2排名或新增端板分類。證明不足者 SHALL 保留目前完整路徑及其既有可用本體模板／完整後段；不得以新guard改一般active集合、原winner或工程blocker，也不得將一般principal缺口宣稱為本案已修復。

模板套用的幾何與目前實例的有限來源 SHALL 分開保存：dxf-corner-brace-block-body-template T3/T4 要求按 actual leaf／instance path／有限區間對回當地支持，不按第一支的 alias 集合、source ID 或近似 geometry 猜配。完整原 raw facts 及 atomic coverage 仍 SHALL 保持；同 root 的結構檢核可依 T3 共用，逐 Body IDs／有限片段／registered cuts／witnesses 仍逐次驗證。模板 midline／有限範圍 MUST NOT 擴張任何原 fragment 權限。

每個canonical interval SHALL有atomic coverage→全部原fragments的mapping，保存原source handles、segment IDs、entity type、root／leaf Block instance path、transform proof、原方向、原world endpoints／binary64 bits、原順序、authority references及duplicate／covered關係。原source geometry及catalogue中的原始／人工資料 MUST保持；automatic派生alternatives依visible R9完整重算，MUST NOT只留代表handle。

Atomic coverage僅供trace及有限權限查詢，MUST NOT把單一短fragment的來源權限擴張至整條carrier、作width票數、hidden terminal或獨立物理junction。計算interval身份只供當次幾何／角色對應，MUST NOT被當成正式physical member identity、人工target alias或persistent signature遷移。

#### Scenario: 相鄰片段由不同來源覆蓋
- **WHEN** 一條canonical carrier的前後部分由不同原handles及segment IDs提供
- **THEN** trace SHALL逐區間指出實際來源，不得宣稱任一handle支持整條carrier

#### Scenario: Nested Block及反向來源
- **WHEN** 同support來自多個leaf instances、反向LINE及不同原iteration order
- **THEN** computation geometry SHALL只計一次，原instance path、方向、原endpoints及來源順序 SHALL完整保留

#### Scenario: Covered邊界只有trace意義
- **WHEN** 長support內部新增一條任意covered short而沒有新的可見branch
- **THEN** SHALL更新其atomic provenance coverage，不新增計算幾何票數、物理junction或人工ownership權限

Tolerant witnesses SHALL保存原linetype／layer、raw→direct representative投影／偏差及原coverage。原authority以各自原有限geometry為準，shared representative不授權原分離來源相接。Finite junction仍依實際有限接觸；terminal full carrier／cut、contours／outlines、outside continuation、全部body支持／ownership反證及source catalogue SHALL可回查同一witness，不得只有normalizer sidecar保存raw就宣告完整consumer證明。

#### Scenario: Carrier及工程選項來源保全
- **WHEN** 去重計算後下游建立terminal／boundary／工程線點選項或ownership component
- **THEN** SHALL保留原carrier／原coverage／角色及真continuation，新automatic選項依visible R9完整重算；人工引用無唯一當次trace則保留原資料並requires-review，不依ordinal ID或geometry猜配

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R6 Junction與terminal cut只能來自可見有限接觸

合格T8後續實例仍 SHALL 計算及檢核當地Terminal cuts／carrier／selected rail contacts，保持boundary與工程選項／candidate points／catalogue。省略的是重型graph／contour／outline／Ownership，不是本Requirement的finite cut規則。沒有cut的結果只能是實際有限搜尋所得，不得因省略重型分析假造空cuts。

核心 SHALL由canonical finite supports的實際有限intersections建立junction。Terminal cut SHALL由符合原transverse規則的同scope carrier與兩selected rails同端的可見有限contacts界定，且cut全段具有實際source coverage。Hidden covered endpoints、無限延長或virtual seam MUST NOT建立terminal cut；carrier在cut之外的真實有限continuation SHALL完整保留。

Terminal cut與端板輪廓／ownership SHALL分層：junction或cut不自動授權端板歸屬、body eligibility或connection，零端板不得單獨淘汰body。既有finite graph的數值閉合政策留在原階段，不反向授權union。

#### Scenario: T接點不依賴hidden endpoint
- **WHEN** 同branch位於長線中間、原fragment endpoint，或在同可見聯集內加減covered short
- **THEN** 可見junction及terminal判定 SHALL一致，graph splitting不得取消合法continuous seed

#### Scenario: 長carrier與端板short重畫
- **WHEN** 長transverse carrier具有兩rail同端contacts，covered short只重畫兩contacts之間區間
- **THEN** terminal cut SHALL相同；carrier真正板外支持仍保留，不因short增加一份物理端板票數

#### Scenario: 有junction但ownership證明不足
- **WHEN** 僅一個contact、finite coverage缺失、輪廓缺邊、同板多host或continuation不足
- **THEN** MUST NOT靠junction宣稱唯一ownership，SHALL保留競爭hypotheses及既有unresolved結果

### Requirement: R7 Ownership與body衝突須使用一致有限支持而不改政策

完整建立者與未獲T8資格的範圍 SHALL 保持下文完整來源Ownership及resolver政策。對有完整清冊、可靠本體及G3跨組獨立性證據的一組或多組後續模板， SHALL 保留有限sources／cuts而省略重型共同Ownership，明示未執行；本體不同或當地成功本身不構成獨立性。真跨組共用有限支持、端板、包含／宿主依賴、循環及未知來源不得進此資格，仍完整處理相關active Bodies。

核心 SHALL向既有完整來源圖、anchoring、全部body支持、競爭反證及component分解提供一致的有限sources、selected IDs與trace mapping。相同carrier上兩個不相交有限區間 MUST NOT僅因carrier ID相同而互斥；真正共用非零有限支持／角色 SHALL仍保留原反證，不因計算切段而消失。

核心 MUST保留全部原visible supports、可形成的合法contours、真正板外continuation、完整polygon包含、兩rail同端錨定、多host競爭與唯一無循環分解政策。不得補邊、裁carrier捏造plate、以端板評分先選宿主、刪cycle／polygon／原候選ledger、改memo／LRU或將relationship成功當ownership依據。

對具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 範圍，系統 SHALL 在前段 admission 後採每單位完整度唯一 proposed winner，取代原 body-set 數量目標；完整路徑中同原root全部active winners SHALL 在完整來源上共同接受Ownership（合格獨立後續集合另依T8省略重型計算），再重驗關係並決定正式發布。落選解釋不再獨立競爭，但原有限支持、geometry、admission 與處置證據 MUST 完整保留。跨單位真 shared-support／terminal／ownership 及 G2 同分 MUST 維持未解；不得把落選稱作已證明端板。缺少 G1／G2 證明的範圍 SHALL 保持原路徑、既有 body-set 目標及原結果：原流程已未解者維持未解，原可成立者 MUST NOT 僅因缺少新證明而新增 blocker。

#### Scenario: 同carrier的分離選段
- **WHEN** 兩bodies使用同一carrier上互不相交的有限區間
- **THEN** MUST NOT只因carrier或support ID相同建立假衝突，原有限／角色規則仍須完整評估

#### Scenario: 不同computed edges仍共用有限支持
- **WHEN** 兩bodies用不同computed IDs解釋同一非零finite interval
- **THEN** SHALL仍保留真shared-support衝突及競爭反證，不因ID不同而宣稱獨立

#### Scenario: 全部支持與continuation查核
- **WHEN** selected pair在plate內，但同rail continuation或相關獨立body支持在plate外
- **THEN** SHALL保留該body及反證；若來源ID無法追回實際finite support，核心 MUST回報不完整證明，不能當作零支持或ownership成功

#### Scenario: 多host或無唯一分解
- **WHEN** 一個component有非等價端板／host、循環或無唯一完整分解
- **THEN** SHALL保留全部相關 active 競爭body、原候選 evidence 與unresolved，不使用票數、順序、最小polygon或關聯分數挑winner

### Requirement: R8 新核心不得進入正式recognition或改持久輸出

正式caller SHALL 依T1–T8消費當次完整集合、獨立性及各組有限本體／cuts證據，不強迫每組先有一份完整Ownership結果。集合須全部唯一重綁後原子採用；資格不足走原完整route一次，並非改scope或強制canonical轉legacy。已適用組的當地失敗保留本體／blocker，不整root重搜或撤掉其他獨立組；corrupt來源／依賴或非預期錯誤仍abort。下文歷史接線前gates只在其原階段適用，不得據此推翻已核准正式接線；runtime／serializer／人工保護持續有效。

Canonical core SHALL保持 isolated 可驗證能力；完整 same-scope proof 本身 MUST NOT啟用正式 caller。`integrate-corner-brace-visible-support-review-compatibility` 的 Stage E 人工／高程／Resume gates、Stage F producer／逐項 canonical oracle gates 及正式接線授權完成前，正式 Importer／Workflow 所有入口、proved 與 fallback 均 MUST繼續 legacy，canonical calls 為0。

完成上述 gates 後，正式 caller SHALL僅以當次實際完整 proved、active、auto-only 且有限來源可完整追溯的 root 消費本 core；protected／pending／excluded／unknown／不完整 proof 或正常 unsupported 輸入 MUST整 root fallback。所有合法 hypotheses、selected-only frame、有限 terminal／outside continuation、ownership 反證與來源 coverage MUST遵守 R1–R7；physical target 與 legacy mapping SHALL另依 visible-finite-support R6，不得把 computed edge ID 或單一 carrier 當人工 authority。

正式 source geometry／catalogue、原 binary64 provenance 及其他 roles 預設 helper 行為 SHALL保持。Canonical 派生 body／relationships／ambiguity／diagnostics SHALL逐項符合核准工程 expected。Fallback依原legacy geometry／fragments／RailTracks／body hypotheses／width／handles／boundaries／selection／terminal／ownership／relationships及原body evidence；R7只授權以完整structured證明決定候選consolidation的duplicate warning emission，不授權canonical identity合併、刪BODY_UNRESOLVED／競爭／ownership證據或搬owner。無足夠structured證明 SHALL保留原證據及原warning並停止producer驗收，不按code／root／handles刪除。人工／pending／excluded／elevation／confirmation SHALL由既有 Workflow state 及唯一相容性證明管理，automatic 不得覆蓋、清除或猜配。

不得新增 public feature flag／UI、schema、persistent cache 或跨 root 機制。Project／Review payload 的欄位與版本 MUST保持；既有 signature 欄位可按核准 physical payload 契約變更內容，不得另加 persistent alias。Canonical bundle／view／scope records 與 runtime policy/context guards MUST NOT流入 Project／Review／debug serializer。Debug 僅能由既有出口投影 structured consolidation events，不新增 persistent registry。Core failure MUST保留錯誤並停止 staged 採用，不能以 broad exception fallback 掩蓋。

#### Scenario: Proved與fallback均仍legacy
- **WHEN** 正式 recognize 處理完整 proof、unknown、protected 或無 context root，且整合 gates／接線尚未完成
- **THEN** canonical core 呼叫次數 MUST為0；原 candidate arguments 與正式結果 SHALL不變

#### Scenario: 未接線core存在但保存或Resume
- **WHEN** 使用既有 Project／Review serializer、cached／disk Resume 或 source exclusion／restore
- **THEN** 原人工 record 與數值 SHALL保留；新派生結果只可在當前 proof、政策及 context 驗證後採用，不得新增 schema、persistent policy marker／target alias 或繞過 fingerprint gate

#### Scenario: Core異常與legacy隔離
- **WHEN** 尚未接線或當次屬 legacy fallback，且 core 函式被 fault injection 或 bundle 無法建立
- **THEN** 正式 legacy 入口 MUST不呼叫 core，原幾何結果／exceptions SHALL不變；診斷僅能有核准 producer 變化，core correctness 失敗仍須停止相應 Stage

#### Scenario: 通過整合才允許正式caller
- **WHEN** E/F／core correctness gates 均完成、接線獲准且當次 root 實際 proved
- **THEN** 正式 caller SHALL使用已驗 core 與完整 provenance，不再要求全正式入口 calls=0；非 proved roots 的 core calls MUST仍為0，須逐 root 揭露分流

#### Scenario: Runtime證據不能變成持久state
- **WHEN** 完成辨識、序列化、Pause 或以舊 policy/context 的同 fingerprint cache Resume
- **THEN** Bundle／view／guard SHALL不被序列化；stale／無 guard cache MUST被拒絕並隔離 rebuild/replay，原人工及高程不得被清除或降權

### Requirement: R9 驗收必須分開核心oracle與正式legacy reference

本次 SHALL 以T7／T8及G5固定的新baseline逐root／組驗收完整集合、來源、cuts、正式關係及diagnostics；下文完整端部oracle約束首次／完整路徑，不要求合格後續實例反覆執行重型分析。保留既定0.5／12mm總界限、工程線選項與人工保全；不預填新命中數，不將未完成World／Review或並行snapshot的結果當通過。純幾何控制不能授權live scope，也不是新多組模板已實作驗證。

驗收 SHALL先B exact geometry/provenance，再C逐track-pair/D3，後D完整terminal/ownership及selection，最後依原branch契約及visible-finite-support R9逐項驗收正式輸出；Automatic差異依新physical supports完整重算及自身正確性驗收，不要求舊automatic counterpart；原始／人工／持久資料完整保護。SHALL使用已接受的逐physical-support evidence與完整理由，不以body／message總數相同代替；保留舊references，不更新或放寬golden。

149-root歷史canonical oracle SHALL作geometry／ownership契約索引，不作live normalization資格。各實際root使用Change 1真實proof時，unknown／protected／fallback MUST維持其限制，不得為湊149或60而偽造scope；低階測例只可使用其明確給定的幾何與scope前提，不回寫產品authority。近似完整覆蓋政策 SHALL另依visible-finite-support R8／R9完成五值全檔負例、全部affected roots、16及14筆automatic案例的原始保全／新完整列舉、人工／高程／diagnostic及正常wall-time驗收，不能沿用exact oracle直接宣稱通過。

#### Scenario: Pair ledger逐筆驗證
- **WHEN** 驗證已核准10,071-pair與514 raw body索引
- **THEN** SHALL逐physical supports、frame、width及接受／拒絕理由對照，包含442保留與72新增的原因；不得只斷言514或因此更新正式golden

#### Scenario: Oracle不升級未知scope
- **WHEN** 歷史oracle涵蓋149 roots，而目前實際scope snapshot只證明部分roots
- **THEN** SHALL分別報告core測例前提與真實proof/fallback；不得把oracle存在當成剩餘roots同scope的證明

#### Scenario: 需超出既定政策
- **WHEN** 實作超出本change明列模板專用安全資格及visible-finite-support R2及normalization-scope-proof R2／R5狹義例外而需修一般分組缺口、加端板候選分類、改scope guard、D2/D3、ownership/selection工程政策、人工權限、schema或正式route
- **THEN** SHALL停止並列具體矛盾供review，不擴scope、不擴大近似政策、不用cache或刪未核准候選補驗收

#### Scenario: 三路counterfactual不變更scope
- **WHEN** 比較legacy、exact canonical及tolerant canonical
- **THEN** SHALL保存完整supports／tracks／pairs／bodies／terminal／ownership／formal／relationships／diagnostics／catalogue／provenance，正式scope decisions保持控制組，isolated core成功不授權canonical

#### Scenario: 近似正規化後完整新集合
- **WHEN** 合格近似去重改變25mm maximal windows、body集合或舊automatic terminal／ownership證據
- **THEN** SHALL只按新supports及既有規則完整重算全部seeds／tracks／pairs／bodies／terminal／contours／ownership／relationships／diagnostics，不要求舊automatic counterpart，不補舊子集合或改gates；原始與人工資料依visible R9保全

#### Scenario: 省略重型分析仍保留全部工程線選項
- **WHEN** 相同當地本體與來源只由完整Ownership改走合格T8路徑
- **THEN** finite pieces／cuts／carrier witnesses、boundary ordering、工程line IDs／幾何、candidate points與source catalogue SHALL逐欄相同；差異只限未執行的重型調查與列明guard，不刪cuts取得省略。
