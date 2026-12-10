# dxf-corner-brace-canonical-finite-support-core Delta

## 閱讀導航

- **P0 現在必讀**：各修改Requirement開頭的適用分界；共同資格見[模板T1／T2／T7／T8](../dxf-corner-brace-block-body-template/spec.md)及[分組G1／G3](../dxf-corner-brace-body-group-selection/spec.md)。
- **P1 實作前閱讀／條件式閱讀**：[design D1–D7](../../design.md)、[tasks Stages A–G](../../tasks.md)，依實際修改consumer閱讀下方完整規則／scenarios。
- **P2 需要時再讀／可先跳過**：未改的完整列舉、resolver及歷史gates／數量；歷史階段條件不能當成本次當前route或模板資格。

## MODIFIED Requirements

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
