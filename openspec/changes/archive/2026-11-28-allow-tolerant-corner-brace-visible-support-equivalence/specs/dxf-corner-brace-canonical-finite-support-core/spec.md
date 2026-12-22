# dxf-corner-brace-canonical-finite-support-core Delta

## 閱讀導航

- **P0 現在必讀**：本頁修改的 scope／有限支持規則及新增 scenarios；驗收後正式定稿精確`1e-10 mm`，任何正 gap 仍禁止。現況見[最終驗證](../../verification-report.md)；後文候選與Gate敘述保留規劃條件及歷史。
- **P1 實作前閱讀**：[design.md](../../design.md) D1–D6 與 [tasks.md](../../tasks.md) Stages A–E；本頁全部 Requirements 及原主規格未修改的相關 consumer 契約。
- **P2 需要時再讀**：[planning-evidence.md](../../planning-evidence.md)；未涉及的 Solver／UI 規格與 archived 量測可先跳過。

## RENAMED Requirements

- FROM: `### Requirement: R2 計算支持只能作exact有限閉區間聯集`
- TO: `### Requirement: R2 計算支持僅允許exact聯集及已證明的近似完整覆蓋`

## MODIFIED Requirements

### Requirement: R1 核心只能消費完整同scope proof且資料限當次root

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

核心 SHALL在graph intersection splitting之前，以長度`>=100.0 mm`的maximal continuous physical support（exact union或visible-finite-support R2已證明之既有代表）提供方向seed；小於100mm者不得獨立seed，但 SHALL沿既有規則加入已成立方向。Direction、normal及代表支持 SHALL依physical geometry deterministic決定，不依原ID／handle、multiplicity或entity order；既有方向差`<=2°`、normal spread`<=25.0 mm`、完整track-window與track-pair列舉 SHALL保留。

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

### Requirement: R5 原fragment evidence必須完整且局限其實際coverage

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

### Requirement: R9 驗收必須分開核心oracle與正式legacy reference

驗收 SHALL先B exact geometry/provenance，再C逐track-pair/D3，後D完整terminal/ownership及selection，最後依原branch契約及visible-finite-support R9逐項驗收正式輸出；Automatic差異依新physical supports完整重算及自身正確性驗收，不要求舊automatic counterpart；原始／人工／持久資料完整保護。SHALL使用已接受的逐physical-support evidence與完整理由，不以body／message總數相同代替；保留舊references，不更新或放寬golden。

149-root歷史canonical oracle SHALL作geometry／ownership契約索引，不作live normalization資格。各實際root使用Change 1真實proof時，unknown／protected／fallback MUST維持其限制，不得為湊149或60而偽造scope；低階測例只可使用其明確給定的幾何與scope前提，不回寫產品authority。近似完整覆蓋政策 SHALL另依visible-finite-support R8／R9完成五值全檔負例、全部affected roots、16及14筆automatic案例的原始保全／新完整列舉、人工／高程／diagnostic及正常wall-time驗收，不能沿用exact oracle直接宣稱通過。

#### Scenario: Pair ledger逐筆驗證
- **WHEN** 驗證已核准10,071-pair與514 raw body索引
- **THEN** SHALL逐physical supports、frame、width及接受／拒絕理由對照，包含442保留與72新增的原因；不得只斷言514或因此更新正式golden

#### Scenario: Oracle不升級未知scope
- **WHEN** 歷史oracle涵蓋149 roots，而目前實際scope snapshot只證明部分roots
- **THEN** SHALL分別報告core測例前提與真實proof/fallback；不得把oracle存在當成剩餘roots同scope的證明

#### Scenario: 需超出既定政策
- **WHEN** 實作超出visible-finite-support R2及normalization-scope-proof R2／R5狹義例外而需改scope guard、D2/D3、ownership/selection工程政策、人工權限、schema或正式route
- **THEN** SHALL停止並列具體矛盾供review，不擴scope、不擴大近似政策、不用cache或刪未核准候選補驗收

#### Scenario: 三路counterfactual不變更scope
- **WHEN** 比較legacy、exact canonical及tolerant canonical
- **THEN** SHALL保存完整supports／tracks／pairs／bodies／terminal／ownership／formal／relationships／diagnostics／catalogue／provenance，正式scope decisions保持控制組，isolated core成功不授權canonical

#### Scenario: 近似正規化後完整新集合
- **WHEN** 合格近似去重改變25mm maximal windows、body集合或舊automatic terminal／ownership證據
- **THEN** SHALL只按新supports及既有規則完整重算全部seeds／tracks／pairs／bodies／terminal／contours／ownership／relationships／diagnostics，不要求舊automatic counterpart，不補舊子集合或改gates；原始與人工資料依visible R9保全
