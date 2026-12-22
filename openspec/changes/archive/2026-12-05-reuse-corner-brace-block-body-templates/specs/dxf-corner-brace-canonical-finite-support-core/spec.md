# dxf-corner-brace-canonical-finite-support-core 變更規格

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的模板例外；完整行為先讀[模板規格 T1–T7](../dxf-corner-brace-block-body-template/spec.md)。
- **P1 實作前閱讀／條件式閱讀**：原 Requirement 全文與 Scenarios，配合[設計 D1–D6](../../design.md)。
- **P2 需要時再讀／可先跳過**：本檔未修改的原規格 Requirements；原完整演算法保持。

## MODIFIED Requirements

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

