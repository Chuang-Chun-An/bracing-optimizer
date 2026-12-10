## 閱讀導航

- **P0 現在必讀**：R1完整scope及當次生命週期、R4 selected-body共同frame、R8正式流程零變化。
- **P1 實作前閱讀**：幾何／來源讀R2/R3/R5；terminal/ownership讀R6/R7；驗收讀R9與design對應Decision。
- **P2 需要時再讀**：planning-evidence所列父change核准證據；人工identity、Resume及diagnostic producer不在本能力，可先跳過。

## Purpose

定義尚未接入正式CornerBrace recognition的可獨立驗證有限幾何核心：在完整同scope proof內，以exact continuous support建立方向與body測量，完整保留原fragments的有限來源證據，並向既有terminal／ownership政策提供一致輸入。此能力不啟用產品分支，不改正式工程結果或持久資料。

## ADDED Requirements

### Requirement: R1 核心只能消費完整同scope proof且資料限當次root

核心 SHALL僅接受與實際原source／leaf集合相符、來源可追溯且完整的既有same-scope proof。不同root、role/usage、elevation owner/status、resolved style/visibility或authority MUST NOT合併。Protected、unknown、missing、conflicting或無唯一partition的root SHALL整體回報不可建立canonical輸入並保留原流程；MUST NOT跳過問題fragments做部分canonical，或以兩個None、同layer、同數值／幾何重合替代proof。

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

### Requirement: R2 計算支持只能作exact有限閉區間聯集

核心 SHALL將原binary64座標當作精確幾何值，僅對exact同一直線上的duplicate、reverse duplicate、covered、部分重疊及端點完全相等的閉區間聯集，形成maximal continuous supports。任何正gap與真正不同的supporting line MUST保留；MUST NOT以rounding、quantization、approximate collinearity、SOURCE_PRECISION_MM、bbox、50mm seam或像素授權union。無法安全表示的nonfinite／退化／unsupported輸入 SHALL保留原來源並使整root不可canonical，不得近似成功。

原signed zero的binary64 bits SHALL保留於provenance；計算幾何可將+0/-0視為同一位置。可見branch仍 SHALL保留為實際有限幾何，hidden covered endpoints僅作coverage界點，不自行新增物理graph junction。

#### Scenario: Duplicate covered overlap與相接
- **WHEN** 同scope輸入[0,600]、反向[600,0]、[100,300]、[500,800]及[800,900]的exact共線支持
- **THEN** computation geometry SHALL為[0,900]，全部原閉區間仍可逐段追溯

#### Scenario: 任意正gap
- **WHEN** 兩個同線閉區間端點相差任意正值，包含小於SOURCE_PRECISION_MM或50mm的gap
- **THEN** 核心 MUST保留為兩個continuous supports，不把gap長度計入visible coverage或seed

#### Scenario: 近似共線不授權union
- **WHEN** 兩線僅在既有數值容差內接近，而原精確幾何不是同一條直線
- **THEN** 核心 MUST保留不同supports；下游既有容差判斷不能反向授權exact union

#### Scenario: 表示重排與signed zero
- **WHEN** 只反轉／重排原fragments、加入exact duplicate或改變座標零的符號
- **THEN** canonical finite geometry及順序 SHALL不變，原方向、順序與binary64 bits SHALL仍可追回

### Requirement: R3 方向seed須基於continuous support且完整列舉

核心 SHALL在graph intersection splitting之前，以長度`>=100.0 mm`的maximal exact continuous support提供方向seed；小於100mm者不得獨立seed，但 SHALL沿既有規則加入已成立方向。Direction、normal及代表支持 SHALL依physical geometry deterministic決定，不依原ID／handle、multiplicity或entity order；既有方向差`<=2°`、normal spread`<=25.0 mm`、完整track-window與track-pair列舉 SHALL保留。

核心 MUST NOT以first-fit、first seed、longest-only、固定80% projection overlap、端板必要條件或graph小edge重新套seed而漏掉合法hypothesis。最長support只是已成立hypothesis的代表方向規則，不得成為刪除其他非等價方向的規則。

#### Scenario: 600與8乘75
- **WHEN** 同一600mm可見支持分別為一段、8×75mm exact adjacent或正反向混合fragments
- **THEN** 核心 SHALL得到相同合法方向與幾何hypotheses；其他工程證據相同時不因75mm fragments失去body

#### Scenario: 100mm等號與graph切分
- **WHEN** maximal support恰100mm，branch使下游graph分成兩條50mm edges
- **THEN** support SHALL仍可提供seed；真正小於100mm的獨立supports不得靠跨gap相加取得seed

#### Scenario: Normal windows存在多個合法解
- **WHEN** physical supports的offsets為0、20、40mm
- **THEN** SHALL保留所有合法非等價windows，包括{0,20}與{20,40}，不得合併spread40mm或選第一個window

### Requirement: R4 每個body必須在selected-only共同frame積分測量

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

### Requirement: R5 原fragment evidence必須完整且局限其實際coverage

每個canonical interval SHALL有atomic coverage→全部原fragments的mapping，保存原source handles、segment IDs、entity type、root／leaf Block instance path、transform proof、原方向、原world endpoints／binary64 bits、原順序、authority references及duplicate／covered關係。原source catalogue／geometry MUST保持原樣；MUST NOT只留代表handle。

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

### Requirement: R6 Junction與terminal cut只能來自可見有限接觸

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

核心 SHALL向既有完整來源圖、anchoring、全部body支持、競爭反證及component分解提供一致的有限sources、selected IDs與trace mapping。相同carrier上兩個不相交有限區間 MUST NOT僅因carrier ID相同而互斥；真正共用非零有限支持／角色 SHALL仍保留原反證，不因計算切段而消失。

核心 MUST保留全部原visible supports、可形成的合法contours、真正板外continuation、完整polygon包含、兩rail同端錨定、多host競爭與唯一無循環分解政策。不得補邊、裁carrier捏造plate、先選宿主、刪cycle／polygon／candidate、改memo／LRU或將relationship成功當ownership依據。既有body set選擇目標與ambiguity SHALL保持；未通過ownership的component保留其全部原hypotheses。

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
- **THEN** SHALL保留全部相關競爭body與unresolved，不使用票數、順序、最小polygon或關聯分數挑winner

### Requirement: R8 新核心不得進入正式recognition或改持久輸出

本change的canonical core SHALL僅由focused tests／隔離驗收直接呼叫，正式Importer／Workflow所有入口、scope proved與fallback均 MUST繼續legacy。不得新增public feature flag／UI、正式canonical caller、schema、persistent cache或跨root機制。完整proof不授權啟用。

正式members、source geometry/catalogue、RailTrack/body evidence、terminal、ownership、relationships、ambiguity／unresolved、diagnostics全文／owner／handles／ordering、人工/pending/excluded/elevation/confirmation及Review derived state SHALL與同輸入的change-before產品exact equivalent。Project／Review／debug serializer MUST NOT多出新bundle／view／scope欄位；既有模型與其他roles的預設helper行為 MUST不變。Physical identity遷移、人工target mapping及diagnostic producer留後續獨立change。

#### Scenario: Proved與fallback均仍legacy
- **WHEN** 正式recognize處理完整proof、unknown、protected或無context root
- **THEN** canonical core呼叫次數 MUST為0；原candidate arguments與正式結果 SHALL不變

#### Scenario: 未接線core存在但保存或Resume
- **WHEN** 使用既有Project/Review serializer、cached／disk Resume或source exclusion／restore
- **THEN** 原payload、人工record與數值 SHALL不變，不因core存在新增schema、policy marker或target alias

#### Scenario: Core異常與legacy隔離
- **WHEN** 未接線core函式被fault injection或canonical bundle無法建立
- **THEN** 正式legacy入口 MUST不呼叫它，原正式結果／exceptions／messages SHALL不變；core correctness失敗仍須停止該Stage驗收

### Requirement: R9 驗收必須分開核心oracle與正式legacy reference

驗收 SHALL先B exact geometry/provenance，再C逐track-pair/D3，後D完整terminal/ownership及selection，最後驗正式輸出不變。SHALL使用已接受的逐physical-support evidence與完整理由，不以body／message總數相同代替；保留舊references，不更新或放寬golden。

149-root歷史canonical oracle SHALL作geometry／ownership契約索引，不作live normalization資格。各實際root使用Change 1真實proof時，unknown／protected／fallback MUST維持其限制，不得為湊149或60而偽造scope；低階測例只可使用其明確給定的幾何與scope前提，不回寫產品authority。未來正式activation、人工相容、diagnostic expected及正常wall-time效能驗收不屬本change的完成宣告。

#### Scenario: Pair ledger逐筆驗證
- **WHEN** 驗證已核准10,071-pair與514 raw body索引
- **THEN** SHALL逐physical supports、frame、width及接受／拒絕理由對照，包含442保留與72新增的原因；不得只斷言514或因此更新正式golden

#### Scenario: Oracle不升級未知scope
- **WHEN** 歷史oracle涵蓋149 roots，而目前實際scope snapshot只證明部分roots
- **THEN** SHALL分別報告core測例前提與真實proof/fallback；不得把oracle存在當成剩餘roots同scope的證明

#### Scenario: 需超出既定政策
- **WHEN** 完成core需改scope guard、D2/D3、ownership/selection工程政策、人工權限、schema或正式route
- **THEN** SHALL停止並列具體矛盾供review，不擴scope、不用近似、cache或刪候選補驗收
