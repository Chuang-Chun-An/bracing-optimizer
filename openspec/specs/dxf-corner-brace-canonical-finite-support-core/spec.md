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

核心 SHALL 消費與當次實際 raw sources／leaf／有限 coverage 完整對應的來源幾何證據。未依 scope R1 證明屬同一既有 assembly 計算範圍的不同 root，以及不同 role／usage、實際 source owner／權限 partition 或 visibility，MUST NOT 直接合併；protected／confirmation／保存紀錄的存在不是另一種幾何，也不是拒絕同一核心計算的充分理由。

同一可靠既有來源組的已解析 mixed-style SHALL 按 scope R2／visible R1–R2 提供完整有限支持，不要求整組同 style 或全部差異被吸收。逐組 exact／合格近似去重後，未去重的有效支持 SHALL 原樣共同進入相同 seeds／windows／pairs／Body 與所需後段分析；MUST NOT 只分析實線、成功去重子集或舊 selected 支持。只有可去重性失敗而非真正來源缺項時，MUST NOT 拒絕整組或切換另一套算法。

幾何可計算、採用權限、高程與正式關係 SHALL 分開驗證。Unknown、pending 或 excluded 不得被洗成 active／auto-only；必要來源或權限未證明時依 scope R4–R6 保留資料及具名未解、阻止不安全採用。Composite SHALL 依 scope R1 區分原 constituent root 與 aggregate 計算身分，完整保存 atom→raw→leaf／constituent→實際 owner／authority 對應；原 root 不改寫、未知 owner 不視為共同 proof。共同計算 scope 內仍逐 partition 驗 exact／visible R2／G1 條件，不創造 joined owner 或略過問題 leaf。直接 caller SHALL 使用真實 standalone inputs，不偽造 Workflow absence proof。

每 root SHALL 建立自己的 supports／coverage，首次使用前獨立完整 audit；同 root 實際 immutable 結構事實可依 T3 重用，每次仍驗 active operation、fingerprint、context／authority／activity／依賴及逐 Body coverage。僅合格 T1–T8 可跨 INSERT 共用純局部幾何，不共用 root bundle／audit／raw WCS 來源。資料 SHALL 為不可變當次派生值，不持有 live 可編輯引用、不 global／跨 operation cache／持久化。此為 DXF recognition contract／Implementation Detail，不新增 Solver 或材料限制。

已證明既有 assembly 的完整 supports／audit SHALL 仍逐 constituent 回查原來源，不能借單一 constituent 的 proof 宣稱整體 proved。Bundle／replay trace 的 root 檢查 SHALL 驗證完整 assembly membership 及原 leaf root 對應；MUST NOT 只刪 equality 檢查而接受任意 foreign root。

#### Scenario: 完整proof對應原輸入
- **WHEN** 同一可靠來源由 auto-only 變成 protected，但真實幾何與有效決策未改
- **THEN** SHALL 由同一核心計算相同工程幾何，另驗人工採用保護；不得拒絕核心再改走舊算法

#### Scenario: Proof失配或人工保護
- **WHEN** actual raw／leaf／coverage 失配或來源邊界無法唯一證明
- **THEN** SHALL 保留原來源及未解，不跳過問題 fragments、借另一 root proof、偽造共同 owner 或用舊辨識救援

#### Scenario: 既有assembly與foreign constituent
- **WHEN** 完整既有 assembly 的多個 constituent 共同提供本體／cut，或額外混入不屬其組裝證據的 foreign leaf
- **THEN** 前者 SHALL 在共同計算範圍消費全部來源並保留原 root／owner 映射；後者 MUST 拒絕不完整或失配 proof，不能因 aggregate key 相同或移除 root guard 而通過

#### Scenario: 操作結束或失敗
- **WHEN** 完成或丟棄本次 operation
- **THEN** SHALL 釋放 bundle／view／tokens，拒絕 stale／foreign 使用，不流入 serializer 或跨 operation cache

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 T1–T8，或其模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別使用合格局部幾何最佳化或同一完整核心；原來源／權限／有限覆蓋與真正阻擋 MUST 保持，不切換舊辨識器。

### Requirement: R2 計算支持僅允許exact聯集及已證明的近似完整覆蓋

核心 SHALL將原binary64座標當作精確幾何值，僅對exact同一直線上的duplicate、reverse duplicate、covered、部分重疊及端點完全相等的閉區間聯集，形成maximal continuous supports。任何正gap與真正獨立的supporting line MUST保留。唯一近似例外 SHALL完整遵守visible-finite-support R2的同scope、finite distance／方向漂移<=ε、完整覆蓋（端部偏差<=ε）、exact零gap、每member直接對最終既有代表及deterministic geometry規則；ε沿用已核准精確十進位1e-10 mm。MUST NOT以rounding、quantization、一般approximate collinearity、SOURCE_PRECISION_MM、bbox、50mm seam或像素授權union。無法安全表示的nonfinite／退化／unsupported輸入 SHALL保留原來源、具名缺項及未解結果，阻止受影響不安全採用；不得近似成功或轉用舊辨識器，既有合法來源支援仍須通過 R8 的完整遷移驗收。

上述 exact 規則 SHALL 同樣處理同組不同已解析線型的重疊支持，不將 style 差異本身當成額外幾何或整組入場限制。近似配對不合格 SHALL 只保留原獨立支持，不自行變成來源無效；ε SHALL 沿用已核准精確十進位 `1e-10 mm`，不因本次來源資格修訂增減。原 LINE 的顯示 pattern MUST NOT 被轉成額外幾何 gap；真正原線間的任何正 gap 仍 MUST 保留。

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

#### Scenario: Mixed-style去重與獨立支持共同分析
- **WHEN** 同一可靠組內有不同已解析線型的 exact 重複／部分重疊／相接，以及不能去重的獨立有限支持
- **THEN** SHALL 對前者只計一次、後者保持獨立，完整集合使用同一核心；不要求全組 style 吸收，不增減原幾何票數、短線門檻或反證

#### Scenario: Patterned LINE不改有限幾何
- **WHEN** 有限起終點相同的原 LINE 使用不同已解析顯示 pattern，且其餘真實來源邊界相同
- **THEN** SHALL 使用相同有限幾何及 exact／近似規則並保留各自 style；真正由多條不相接原線構成的 gap MUST NOT 被此情境消除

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

### Requirement: R8 所有正式角撐入口必須共用有限支持核心

所有正式 CornerBrace 入口 SHALL 使用本有限支持核心及相同本體、admission、選擇、Terminal／Ownership、關係重驗規則，包含 Workflow、direct Importer、來源重建、cached／disk Resume、排除／還原與 repair 來源查核。不同來源格式只可轉接真實有限來源及必要證據，MUST NOT 另行執行舊本體、近端板或 legacy axis refinement 產生平行工程答案。保存格式 reader／唯一 mapping 相容性可以保留，不等於保留舊 recognizer。

既有一般 LINE／polyline、INSERT／nested／有效變換、style、完整既有 composite 及原 legacy 支援來源 SHALL 完成支援遷移；不符合模板不等於不符合完整核心。未達來源覆蓋與相容性 gate 前 MUST NOT 宣告舊路徑退役或以部分遷移結案，也不得把原可合法辨識者一律改成 unsupported。真正無效來源依 scope R5 保留具名未解，非預期錯誤 abort，不回舊算法。

正式採用仍 MUST 通過真實 active source、人工決策保護、有效同高程、完整有限關係與所有原工程 gate；幾何成功不得建立跨高程關係、無權 attachment／adoption／forbidden point 或 Project／Solver 效果。Excluded 不產生 active formal。T1–T8 保留合格集合原子重綁、來源獨立性、當地 cuts 與未執行重型調查的如實記錄；正常 miss 沿同一完整核心，適用後當地失敗不換模板／winner，不以省略冒充 proved。

Source geometry／catalogue、binary64 provenance、其他角色及正式 payload 結構／schema SHALL 保持。不得新增 public 新舊版開關、persistent policy／alias／cache 或通用 framework。Private bundle／view／proof／guard 不流入 serializer；derived cache 缺少或不符當前 policy／context 時隔離重建，保留 saved intent。Core correctness、selected IDs／coverage、Terminal／Ownership、foreign evidence 或非預期 exception SHALL 丟棄整個 staged 結果、保護 live state，不 broad-exception retry 舊算法。

#### Scenario: 通過整合才允許正式caller
- **WHEN** 相同來源與有效 inputs 分別從 Workflow、direct Importer 或 Resume 辨識
- **THEN** SHALL 使用同一核心與相同工程規則，不以 caller／保存歷史選擇舊本體或端部算法

#### Scenario: Proved與fallback均仍legacy
- **WHEN** 檢查正式程式碼並執行全入口矩陣
- **THEN** 舊 recognizer（`_corner_brace_candidates_from_group`）、近端板 builder（`build_corner_brace_body_hypotheses`、`_terminal_plates`）與 legacy axis refinement（`_refine_corner_brace_axis_intersections_legacy` 及只供它使用的 helper）SHALL 不存在於正式程式碼，也 MUST NOT 被任何模組匯出；原合法來源、人工重播與錯誤保護仍須通過，不得只改名複製舊算法

#### Scenario: Core異常與legacy隔離
- **WHEN** 遇到來源具名缺項或非預期核心錯誤
- **THEN** SHALL 分別保留具體未解或 abort staged；不得以另一套算法回傳成功或部分發布

#### Scenario: Runtime證據不能變成持久state
- **WHEN** 保存資料可讀但 runtime guard 不符
- **THEN** SHALL 以同一核心隔離重建，保留原人工與高程；不新增 schema，不在 Completed Project Open／Save 自動重辨識

#### Scenario: 未接線core存在但保存或Resume
- **WHEN** 處理既有保存資料或舊版本 derived cache，或使用歷史未接線 core reference 作對照
- **THEN** SHALL 保留原人工 record／數值及 fingerprint gate；當前重新辨識一律使用共同核心，reference／舊 reader 不得變成正式舊幾何分支。

### Requirement: R9 核心與既有來源遷移必須逐項驗收

驗收 SHALL 固定當前實際程式／DXF／環境，保存逐 root／constituent／實際有限來源、完整 World／Review／state／completion／確認及所有正式入口 baseline。歷史 canonical references SHALL 保留作只讀對照；舊 recognizer 已自程式移除，歷史 legacy 對照只保留在已封存的驗收證據中，不再以可執行程式保存。上述對照均不作產品 fallback、固定 root 數或強制工程結果的證明；禁止為湊歷史數字偽造 scope。

原 canonical 已支援來源 SHALL 逐 selected supports、width／midline、admission、finite Terminal／Ownership、工程選項／candidate points／catalogue、formal／relationships、diagnostics 及人工設定核對。原 legacy 來源 SHALL 全部有統一核心的逐項遷移結果與原來源證明，包含目前可取得的六組 composite 索引；不能只比正式支數、刪私有／debug 整段、排序全部輸出或放寬 assertion／golden。

Mixed-style 驗收 SHALL 包含 exact 重複／反向／部分重疊／相接、嚴格近似正反例、獨立 offset／短支持／正 gap、重排及未知／矛盾 style／visibility／foreign evidence。當前 Y05 第一層 SHALL 對 A 組 65 支逐身分核對原來源、Body／selected supports、工程線、admission、Terminal／Ownership、正式關係、選項／catalogue、完整 World／Review／診斷與設定；其他非正式來源也 SHALL 列完整遷移結果，不能只保留已知成功組。CB1／F9E 的 20 實線型＋4 patterned SHALL 全部保留並回查原 leaf／bits／coverage，不只餵原 6 條 selected 線，也不按 handle／線型白名單給資格。純幾何控制或支數恢復不構成正式遷移 gate 通過；工程差異仍依下文逐項驗收。

Body／Terminal 等舊派生解釋可在同一已成立的有限支持規則下改正，但 MUST 先提供逐項來源、原因與預期差異；合法構件、人工決策、真正競爭／歧義、跨組反證及 blocker 不得無理由消失。新的工程政策、無法安全支援既有來源、超出已核准模板總界限或需要 schema migration SHALL 停止相應 gate 回 review，不能自動擴門檻、停用模板、保留 runtime 暗門或改寫 corpus 補通過。

歷史 seeds／windows／pairs、selected-only frame、exact／direct representative、1 ULP／正 gap、finite cuts／continuation／完整 Ownership oracle SHALL 保持；低階幾何成功不授予 live source／manual 權限。模板仍依 T7 核對完整／省略差異，不能偽造未列舉 evidence。Y05 wall-time SHALL 另列正常完整成本與觀察計時；本案不以局部較快宣稱解決雙圍令效能問題。

#### Scenario: 既有來源不能靠unsupported退役
- **WHEN** 舊入口合法來源在統一核心中缺轉接或必要證據
- **THEN** SHALL 停止來源覆蓋 gate 並補齊該既有能力，不能全改 unsupported 或保留舊 runtime 分支結案

#### Scenario: 工程差異先對帳
- **WHEN** 原 legacy Terminal 或 Body evidence 與統一有限支持結果不同
- **THEN** SHALL 逐實際支持、有限接觸及後段工程結果說明差異，確認人工保護及合法構件未退化；未證明差異不得直接採用

#### Scenario: CB1與Y05第一層不能靠丟線恢復支數
- **WHEN** 遷移當前 CB1 的 mixed-style 來源與 Y05 第一層完整來源集合
- **THEN** SHALL 以全部原來源經統一核心逐筆對帳原 65 支及完整工程結果，保留未選與未正式來源；不得刪 patterned、只取舊 selected、偽造共同 style／authority 或由舊算法補回

#### Scenario: 反例與不安全修改
- **WHEN** 1 ULP、正 gap、來源／settings／高程／authority 改變、foreign token 或 abort 發生
- **THEN** SHALL 保持原硬邊界、freshness 與原子性，保留完整 failure evidence，不用舊流程掩蓋

#### Scenario: Pair ledger逐筆驗證
- **WHEN** 使用歷史 10,071-pair／514 raw-body 索引或當前固定 ledger 驗核心
- **THEN** SHALL 逐 physical supports、共同 frame、width、接受／拒絕理由及完整來源核對，不用總數、歷史 safe 分類或強制 root 名單取代當次 proof。

#### Scenario: Oracle不升級未知scope
- **WHEN** 歷史 oracle 涵蓋的來源目前缺 raw／leaf／owner／authority 證據
- **THEN** SHALL 分開幾何控制與 live 採用資格，保留原資料及具名缺項；不得偽造 scope，也不得靠舊 runtime 算法結案。

#### Scenario: 需超出既定政策
- **WHEN** 實作超出本案來源轉接／分流退役／採用分工而要改數值、一般分組政策、Ownership resolver、人工權限或 schema
- **THEN** SHALL 列具體矛盾停止 review，不放寬 ε、刪候選或用 cache 補驗收。

#### Scenario: 三路counterfactual不變更scope
- **WHEN** 以已封存的 legacy 證據、exact／tolerant 的歷史控制或隔離試算對照統一核心
- **THEN** SHALL 保存完整 supports／tracks／pairs／Body／Terminal／Ownership／formal／relationships／diagnostics／catalogue／provenance；控制不得授予 live authority 或保留產品舊入口。

#### Scenario: 近似正規化後完整新集合
- **WHEN** 合法近似去重改變合法 windows、Body 或 automatic Terminal／Ownership evidence
- **THEN** SHALL 按新支持完整重算，保留所有合法 hypotheses 及反證，不補舊子集合、不改 gates；人工資料仍依唯一當次 mapping 保護。

#### Scenario: 省略重型分析仍保留全部工程線選項
- **WHEN** 同一當地本體依 T8 省略重型 Ownership
- **THEN** SHALL 保持 finite pieces／cuts／carrier witness、boundary、工程選項／candidate points／catalogue，僅列明未執行調查與 guard 差異；不得刪 cuts 或將此差異擴成跨生命周期幾何預算。

### Requirement: R10 相同有效輸入的生命週期不得改變工程答案

同一 DXF fingerprint、來源幾何、政策、有效高程／分區／型式、人工決策、active 成員與目標關係相同時，初辨後重建、cached／disk Resume、無實質變更的設定提交與排除後回到相同狀態 SHALL 產生相同工程答案。相同來源及實際 source-owner boundary 的 physical identity MUST 不因 auto-only／protected 標籤、確認存在、普通保存紀錄或 operation token 改變；不能藉移除真實 source／authority 隔離來取得相同 key。

逐 member／Body SHALL 核對 finite supports／axis／width、admission、Terminal／Ownership 語意、formal relationships、工程線選項／candidate points／catalogue、診斷 owner／handles／severity／ordering、有效設定、確認及 completion。只允許精確列明的 operation token、私有 freshness／計算履歷與既有 display-only 差異，不一概忽略 provenance／debug。Display ID 重排只能用當次唯一工程身分配對，不能 sort 全部輸出或最近配對。

同一版本新產生的保存狀態 SHALL 保留仍有效的完整工程確認。舊版保存 target 只依 visible R6 的完整唯一證明續接；舊版完整工程內容真的不同時確認仍失效，不直接搬簽章、不刪 Terminal／Ownership 欄位、不繼承過期 authority。實際高程、幾何、人工 target 或關係改變時 SHALL 從當次 facts 重算並按完整工程狀態使確認失效。

#### Scenario: Y1A完整保存恢復
- **WHEN** 現版 Y1A 初辨、確認、serialize 後，以 cached 及 disk Resume 在相同有效 inputs 重建
- **THEN** SHALL 逐支保留 52 支角撐／52 連接的可靠來源、原分區／型式／0 mm、完整工程證據、仍有效確認及完成 gate，不僅比總數

#### Scenario: 必要圍令散線來源續接不改工程規則
- **WHEN** 相同當前來源、有效設定與人工決策經保存恢復，原可靠散線 Waler 待選來源須由既有來源／owner 證據重新計算
- **THEN** SHALL 保留其清單資格與真實工程／來源診斷，不只因保存失去候選或增加未配對錯誤；必要上下文接線 SHALL 重用既有 helpers，不改圍令幾何、數值或雙圍令政策，不使原未採用候選取得正式採用權限
- **AND** 缺項、多 owner、真實來源競爭、移組、排除、changed-content 與 stale 證據 MUST 保持原阻擋及原子性；不得猜 owner、用缺值當零、清除錯誤、擴張來源合併權限或新增保存 schema

#### Scenario: 新來源的可靠未採用圍令候選也保存初始分區
- **WHEN** 本次全新來源的 Waler catalogue 候選具備可靠來源／軸線、唯一身分及有效初始 0／100 mm 輸入，但因來源競爭尚未正式採用
- **THEN** SHALL 沿普通初始分區與 assignments／center_elevations 設定並保存該候選自身的值，cached／disk Resume 保留同一候選及原 blocking，不使其進入正式 Waler／連接／Project／Solver
- **AND** 正式與 catalogue 同身分 SHALL 只算一次；catalogue 多解、manual／excluded／requires-review、非本次新來源及缺值 MUST NOT 藉初始化取得新預設；不同 owner 的正式紀錄 MUST NOT 被候選設定覆寫，不擴其他角色初次設定對象、不新增 schema

#### Scenario: 舊檔缺少候選設定不能追補預設
- **WHEN** 既有保存資料缺少未採用候選的分區或高程，或使用者已清除其設定
- **THEN** SHALL 保留既有缺值／需調整處理，不從相近正式構件借值、不自動補 0／100 或新分區，不能將新版本初次設定當成舊檔資料遷移

#### Scenario: 鄰近端線不是finite cut
- **WHEN** CD52C 代表來源的一端 rail 到 transverse carrier 有約 40.457 mm 真實 gap，另一 rail 有 finite contact
- **THEN** 所有入口 SHALL 依既有 finite-junction helper 得到相同結果，不因在 50 mm 鄰近範圍內就冒充兩 rail 實際 cut，不補 gap

#### Scenario: 實際變更仍須重驗
- **WHEN** 高程、來源、人工 target、active host 或其他工程事實改變
- **THEN** SHALL 重算當前關係並按完整簽章撤銷失效確認，不要求歷史連接重現，不複製舊 attachment／forbidden point／grant

#### Scenario: 模板與生命週期
- **WHEN** 相同有效來源與設定經保存恢復或 auto-only／protected 標籤變化
- **THEN** SHALL 保持相同模板適用語意與工程答案；T7 的 0.5／12 mm 是模板對完整 oracle 的總驗收預算，不是同輸入跨生命週期可以漂移的許可

### Requirement: R11 效能改寫必須結果等價且保留全部檢查

角撐有限支持核心、支持稽核、不可變檢查與端板來源圖的效能改寫 SHALL 只改變計算方式，不改變任何輸出。對相同輸入，改寫後 SHALL 產生與改寫前完全相同的值：支持、alias、稽核結果、例外型別、來源圖節點／邊／輪廓與不安全節點，以及其後的辨識結果、訊息與序列化內容。

改寫 MUST NOT 刪除、略過或放寬既有檢查，包含：
- 獨立稽核；
- 不可變值遞迴檢查；
- 交點 memo 的依賴與輸入檢查；
- operation、fingerprint 與 context 驗證。

預先排除 SHALL 只用於可證明不可能成立的配對：
- 範圍框預篩的安全距離 MUST 以具名常數表示；
- 該距離 MUST 大於既有幾何精度加上浮點誤差。

改寫 MUST NOT 依圖名、圖塊名、構件數、座標範圍或特定範例圖的特徵分支。新增常數 MUST 寫明其所依據的既有規則，MUST NOT 依量測結果調整。效能驗收 SHALL 涵蓋全部 assets 範例圖；任何一份變慢超過 5% 都 SHALL 視為未通過。

改寫產生的中間值 SHALL 只存在於單次函式呼叫內。唯一例外是依 Python 型別對應的 dataclass 欄位名稱表：它只描述程式結構，不含任何辨識證據。改寫 MUST NOT 新增跨呼叫、跨 root 或跨 operation 的證據 cache。

#### Scenario: 合成輸入改寫前後相同

- **WHEN** 以涵蓋重疊、反向重複、共線、相距遠及剛好在精度邊界的合成線段，分別執行改寫前的參考寫法與改寫後的寫法
- **THEN** 兩者的支持、稽核結果、來源圖與例外 SHALL 完全相同

#### Scenario: 隨機輸入改寫前後相同

- **WHEN** 以固定種子隨機產生數千組線段，包含重疊、相接、精度與 margin 邊界附近、極遠、極短及大座標，分別執行改寫前後的寫法
- **THEN** 每一組輸出與例外 SHALL 完全相同

#### Scenario: 範例圖辨識結果不變且不變慢

- **WHEN** 以改寫前後的程式分別辨識 `assets/sample_dxf/` 的全部範例圖
- **THEN** 構件、角撐本體、連接、訊息、診斷與序列化內容 SHALL 逐項相同
- **AND** 每一份的中位數辨識時間 SHALL 不比改寫前慢超過 5%

#### Scenario: 遭竄改的資料仍被拒絕

- **WHEN** 不可變紀錄的欄位被替換成 list 等可變值，或其子類別包含可變值
- **THEN** 不可變檢查 SHALL 與改寫前一樣拋出 TypeError，稽核 SHALL 一樣回傳 False
