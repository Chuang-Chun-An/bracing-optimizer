## 閱讀導航

- **P0 現在必讀**：下方「母案承接追溯」的結論、需求表、38項task表及結案限制；舊Phase 5調查可先跳過。
- **P1 實作前閱讀**：當前Stage的raw索引／code依賴與planning-consistency-review.md需求對照。
- **P2 需要時再讀**：舊pickle、timings與中止probe；不能當正常baseline。

## 母案承接追溯（2026-11-23）

### 追溯結論與本輪邊界

本次依使用者「好，請開始母案的追溯」核對`normalize-corner-brace-visible-finite-support`與三份已封存子change。只讀取現有artifacts、main specs、已保存驗收JSON及hash，不重新recognize、不跑產品tests／performance，不操作真實Project。本節是追溯紀錄，沒有重新授權Apply或archive。

**9項requirements及38項tasks皆找到承接索引，沒有發現需再實作的產品缺口。** 33項tasks可依原契約承接；另5項（6.3、6.6、7.1、8.1、8.3）必須帶入後續使用者核准的範圍限定／取捨，不能把原文字面直接標為全部完成。38項checkbox仍0/38，兩份舊delta不改、不重新同步；本案尚未結案封存。

重要限制仍存在且不是新產品failure：52筆歷史高程只有saved-state證明，9項Tcl method skips、1項class setup skip及2個未執行methods未補跑；Y29／Y1A已接受約1～2秒成本，未證明普遍加速。

### 承接案與證據入口

下表簡稱C1／C2／C3只供閱讀，不是runtime root或政策allowlist。

| 簡稱 | 實際archive及責任 | 完成證據 |
|---|---|---|
| C1 | [2026-11-19-prepare-corner-brace-normalization-scope-proof](../archive/2026-11-19-prepare-corner-brace-normalization-scope-proof/)：Stage A | [21/21 tasks](../archive/2026-11-19-prepare-corner-brace-normalization-scope-proof/tasks.md)、[6 requirements／22 scenarios verification](../archive/2026-11-19-prepare-corner-brace-normalization-scope-proof/implementation-verification.md)。當時全部legacy；67 proved／82 fallback只為scope census。 |
| C2 | [2026-11-19-build-corner-brace-canonical-finite-support-core](../archive/2026-11-19-build-corner-brace-canonical-finite-support-core/)：Stage B–D | [26/26 tasks](../archive/2026-11-19-build-corner-brace-canonical-finite-support-core/tasks.md)、[完整verification](../archive/2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-verification.md)、[report及raw索引](../archive/2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-report.md)。完整remaining regression／五檔exact／正式calls=0均有核對，不以149-root proof取代。 |
| C3 | [2026-11-23-integrate-corner-brace-visible-support-review-compatibility](../archive/2026-11-23-integrate-corner-brace-visible-support-review-compatibility/)：Stage E–F、activation及最終驗收 | [27/27 tasks](../archive/2026-11-23-integrate-corner-brace-visible-support-review-compatibility/tasks.md)、[verification](../archive/2026-11-23-integrate-corner-brace-visible-support-review-compatibility/implementation-verification.md)、[最終完整report](../../../tmp/corner_brace_change3_accepted_cost_final_20261123/report.md)、[實際archive一致性](../../../tmp/corner_brace_change3_archive_20261123/13-archive-consistency.json)。 |

本輪重新計算三案的逐檔SHA256及tree hash，均與先前manifest一致：C1共9檔、C2共9檔、C3共12檔；`.openspec.yaml`亦包含在內。Tree hash算法為relative POSIX path→file SHA256之mapping，以`json.dumps(sort_keys=True, ensure_ascii=True, separators=(',', ':'))`編碼再SHA256。

| Archive | 本輪實際tree SHA256 |
|---|---|
| C1 | `11858b4040d1605cd3fb84a054e75d7aa97ca5540bd51510e4856f2166ce967e` |
| C2 | `74c3b0eebc9207a1e6791d7a3b65f6e90d367df1691f36774aa59b3dbc395e46` |
| C3 | `6eccd3e64f6dc2ed633cf7d9c02224371c839c171a24237fae736c4a7f179903` |

C1／C2的原對照manifest在`tmp/corner_brace_change3_accepted_cost_final_20261123/06-archive-prerequisite-review.json`；C3在`tmp/corner_brace_change3_archive_20261123/12-post-archive-manifest.json`。舊檔案及停止／failure記錄均未改寫，這些證據只證明各自時間點，不把C1/C2當時的零calls要求套到已核准C3 activation後。

### 母案requirements逐項承接

母案兩份delta共9項requirements、44個scenarios。逐requirement全文及scenario名稱對照最新main：7項全文相同；R6／R7為後續已核准細化，沒有任何原scenario名稱消失，並新增7＋2個scenarios。這是文件承接查核，不把scenario數當成新跑測試數。

| 母案要求 | 原scenario數 | 實作／驗收承接 | 最新main及差異 |
|---|---:|---|---|
| V R1 同scope／表示不變性 | 2 | C1 1–5；C2 2.1／5.3；C3 5.1／5.4／6.1 | V R1全文相同；scope-gated實際route，不用149-root oracle湊proof。 |
| V R2 Exact finite closed union | 3 | C2 2.2／2.3／5.3；C3 1.3 | V R2全文相同；正gap、near-collinear不合併，raw bits保留。 |
| V R3 Continuous seed／selected-only frame／finite weighting | 6 | C2 3.1–3.5；C3 5.2 | V R3全文相同；10,071 pairs／1,702 frames／442＋72逐筆，不只總數。 |
| V R4 Junction／terminal與ownership分層 | 3 | C2 4.1–4.4／5.2；C3 5.2 | V R4全文相同；finite contacts、outside continuation、全部反證。 |
| V R5 Provenance完整且不作票數 | 2 | C1 leaf metadata；C2 2.3／4.2；C3 2.1–2.4 | V R5全文相同；raw→atom→support→selected可逆，短fragment不擴權。 |
| V R6 Physical identity／人工authority | 5 | C3 2.1–3.5及Stage E驗收 | V R6保留原5 scenarios，新增7個trace-only、operation lifetime、template/body分流、同label、pending／restore及saved-only情境；不是放寬人工唯一mapping。 |
| V R7 工程diagnostics／ambiguity | 4 | C3 4.1–4.4／5.4／6.1 | V R7保留原4 scenarios，新增2個fallback producer情境；canonical與legacy分開，fallback不改geometry／body／ownership，只以完整structured證明控制候選duplicate warning emission。 |
| V R8 完整效能成本揭露 | 2 | C3 6.2–6.4／7.3、accepted performance review | V R8全文相同；量測完成並明確接受成本，未增加加速KPI。 |
| O 完整候選全部列舉並優先於遮蔽fallback | 17 | C2 3–5；C3 4.3／5.2／6.1 | O對應requirement全文相同；所有原scenarios保留。 |

V為[最新visible-finite-support main spec](../../specs/dxf-corner-brace-visible-finite-support/spec.md)，O為[occluded-rail main spec](../../specs/dxf-corner-brace-occluded-rail-recognition/spec.md)。當前V／O相關共53個scenarios；C3驗收11 requirements／64 scenarios另包括scope R6與core R8，不與母案9／44相加或混稱。

### 母案38項tasks逐項承接

**狀態定義：**「承接」表示在指定子案找到原契約的實作／驗收證據；「核准限定」表示已有交付但必須依後續明確核准的範圍或取捨解讀。兩者都不代表本輪重跑測試，也不直接改母案checkbox。下表共有38列，5列核准限定。

| 母案task | 狀態 | 子案task／驗收 | 逐項核對與限制 |
|---|---|---|---|
| 1.1 基線／B1/B2 projections | 承接 | C2 1.1／5.1–5.2；C3 1.1–1.3 | Legacy、isolated full-canonical、actual mixed三層分開；保留原輸入及typed證據，不以513替正式277。 |
| 1.2 三案拆分及Stage gates | 承接 | C1／C2／C3 proposal、tasks及三案archive | Stage A→B–D→E–F／activation依賴已完成；不是僅建立三個名稱。 |
| 2.1 Frozen scope records／carriers | 承接 | C1 1.1–1.2／4.1 | 實際records在`corner_brace_scope.py`，不是母案預估單一visible_support檔；私有不可變及無persistent schema契約不變。 |
| 2.2 Leaf／style／transform producer | 承接 | C1 2.1–2.3／7.1 | Nested BYLAYER／BYBLOCK／有效visibility、lineage及OCS/WCS；raw geometry不重變換。 |
| 2.3 Workflow elevation／authority context | 承接 | C1 3.1–3.3 | 一個實際staged convert接點供間接入口；None／同value／drawing Z不作proof，人工／pending／excluded保護。 |
| 2.4 Group guard／legacy isolation | 承接 | C1 4.2／5.1–6.2；C3 5.1 | C1時全部legacy；只有C3 E/F通過才接actual proof route，fallback core calls持續0。 |
| 2.5 Stage A review與原輸出 | 承接 | C1 7.2–8.3及implementation verification | 6 requirements／22 scenarios、五檔完整exact及67/82 census；不把safe數作KPI。 |
| 3.1 Exact binary64 geometry key | 承接 | C2 1.2／2.2／5.3 | 原向／signed-zero raw bits保存，near-collinear不合併；legacy float行為不全域改寫。 |
| 3.2 Closed interval union | 承接 | C2 2.1–2.2 | Duplicate／reverse／covered／overlap／adjacent；任意正gap及nonfinite／退化負例。 |
| 3.3 Atomic coverage到全部raw | 承接 | C2 2.3／4.2；C3 2.1–2.3 | 每個finite part追回全部真實raw coverage；hidden endpoints僅trace，無carrier authority擴張。 |
| 3.4 Immutable operation/root lifetime | 承接 | C2 2.4／6.1／6.4；C3 2.3 | 不跨root／operation、無persistent bundle；protected trace-only不升級proved。 |
| 3.5 Stage B review | 承接 | C2 2.5及B evidence | Focused scope／gap／provenance矩陣通過後才進C；原failures保留。 |
| 4.1 Continuous100mm seed | 承接 | C2 3.1／5.3 | 600與8×75、100等號、graph split50、短selected加入已成立方向；不加body gate。 |
| 4.2 Selected-only frame／weighting | 承接 | C2 3.2–3.3 | 最長exact squared-length代表、exact tie、同frame、offset15／width290；390方向oracle校正未改其他expected。 |
| 4.3 全pairs／既有hard gates | 承接 | C2 3.5／5.1–5.2；C3 1.3／4.3 | 149 roots／1,411 tracks／10,071 pairs、442 retained＋72理由逐筆；250/600等gates維持。 |
| 4.4 Relationship frame與selection隔離 | 承接 | C2 3.4；C3 5.2 | Station／coverage／gap同body frame，root projection不回寫；initial67-brace假唯一不得重現。 |
| 4.5 Stage C逐pair review | 承接 | C2 3.5／7.3、ranking focused review鏈 | 1,702 frames，390限root_track_directions；10筆selection inputs差異未改body集合／selection。 |
| 5.1 Finite terminal contacts | 承接 | C2 4.1 | T中段／端點／covered、兩rail finite cut、outside continuation保留；零plate不淘汰body。 |
| 5.2 Computation source／selected-ID trace | 承接 | C2 4.2–4.3／5.2 | 同carrier disjoint不假衝突，不同IDs真shared反證保留；不改ownership resolver／memo／LRU。 |
| 5.3 149-root ownership／三focus roots | 承接 | C2 4.4／5.2；C3 4.3 | 完整149 physical proofs，178D／18AF／19D4保留31／15／25 competing、unproved及0 formal／relationship。 |
| 5.4 Stage D source→coverage review | 承接 | C2 4.4／7.3、physical namespace audit | 11,533 raw→6,430 pieces、966,635 references；15A5以可逆mapping修helper，不忽略provenance。 |
| 6.1 Physical payload／原signature consumers | 承接 | C3 2.1–2.2 | Physical identity與provenance validation分離，兩者均須通過；原人工record／數值不改。 |
| 6.2 Repair／11 templates／selection | 承接 | C3 2.2–2.4、Stage E第一部分 | 11真實subjects重跑、reference／adopted line exact；無mapping的T1／SYN／OTHER fixture仍拒絕。 |
| 6.3 Elevation bindings／104 records | 核准限定 | C3 3.1 | 52 Y1A有當次raw／leaf／authority runtime transition；52歷史Y29只驗saved compatibility，無當次trace則保留value／record並review，不宣稱104 runtime。 |
| 6.4 Replay／pending／exclusion／restore | 承接 | C3 2.3–2.4／3.4／5.3 | 唯一mapping才重播，missing／ambiguous不猜配、失敗automatic calls0；錯subject不清pending，restore本身不洗active。 |
| 6.5 Confirmation／Resume guard | 承接 | C3 3.2–3.4／5.3 | 完整工程signature重驗、stale cache拒絕、fingerprint gate先行；operation view/token不進serializer或長期state。 |
| 6.6 Stage E完整coverage review | 核准限定 | C3 3.5／6.2及最終verification | 10＋7／104／11逐項有證據，但104分層如6.3；9 Tcl＋1 class setup／2 methods未執行均保留，不能稱GUI全驗。 |
| 7.1 Formal duplicate與候選consolidation | 核准限定 | C3 4.1／5.4／6.1 | Canonical保留非等價body；fallback僅不生成有structured證明的候選warning，既有legacy geometry／body selection及evidence不改，不套canonical合併。 |
| 7.2 Debug structured projection | 承接 | C3 4.2 | 既有debug出口投影，不以debug字串作formal truth，不新增persistent registry／serializer欄位；真duplicate保留。 |
| 7.3 B2全文diagnostic expected | 承接 | C3 4.3、isolated oracle及final oracle15 pass | Full-canonical 514 raw→513 structured／60／60／290，87＋122＋81逐工程subject；213是debug events，不是正式diagnostic數。正式mixed另驗。 |
| 7.4 E/F聯合review後才允許接線 | 承接 | C3 4.4及獲准的5.x | E/F及portable oracle通過時正式calls仍0；其後才依當次scope啟用，不拿歷史149強制proved。 |
| 7.5 Scope-gated atomic activation | 承接 | C3 5.1–5.4 | Proved active auto-only才canonical，protected／unknown整root legacy；core correctness failure停止staged採用，不以成功fallback掩蓋。 |
| 8.1 Y05與正式controls | 核准限定 | C3 5.4／6.1、最終07 controls | 改用4份controls；新版Y29固定hash、重建legacy before；Y29_test正式排除。Y05 actual67/82、60／277／60／290，不能硬套513。 |
| 8.2 Final regression及boundaries | 承接 | C3 6.2／7.3；C2 boundary修正鏈 | 最終993 pass、0 failure/error；22個C2 boundary controls及不可變probes保留，沒有刪assertion／放寬golden。 |
| 8.3 正常wall-time／成本透明 | 核准限定 | C3 6.3–6.4、accepted-performance-review | 48筆正式paired＋舊32／partial、ABBA／BAAB／長尾／timer controls全保留；使用者明確接受Y29＋1.11s、Y1A＋1.88s，非普遍加速。 |
| 8.4 正式Domain／Workflow／Architecture文件 | 承接 | C3 7.1、main sync與archive history | 已驗truth更新三份docs；scope/core Purpose按gated現況校正，未改Domain／Solver程式或schema。 |
| 8.5 Scope／strict／implementation verification | 承接 | C3 7.2–7.3及archive consistency | 原完整verification通過；本輪另查母案文件，嚴格區分strict PASS與舊delta不可直接archive同步。 |
| 8.6 最終report／review／不自動交易 | 承接 | C3 6.4／7.3、後續明確archive授權 | Final review後才封存C3，無真實Project adopt／commit；母案仍未封存，不把C3授權挪用於母案。 |

### 核准限定的具體依據與現況

1. **人工trace與104筆高程。** C3 tasks2.3、3.1及main V R6已寫入protected trace-only與兩類saved body／reference-template consumer；52歷史Y29資料沒有當次raw proof，不是無唯一mapping而猜配。原值、record、legacy trace完整保留，saved-only不能當runtime pass，也不需要因此擴schema。11真實template與52 Y1A runtime已在C3重跑，本輪只核對證據。
2. **R7 fallback收斂。** 主案原文字未完整區分canonical與fallback的body處理。C3已依使用者review將fallback嚴格限定為producer warning emission：不改原fragment／RailTrack／body／width／handles／boundaries／selection／terminal／ownership／relationship，不刪BODY_UNRESOLVED或競爭證據，不搬root／owner。Structured證明不足時保留原warning並停止producer驗收，不靠code名單刪除。
3. **控制輸入變更。** 母案8.1的原五檔驗收已被C3明確核准四檔取代。新版Y29第一層SHA256為`1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63`，geometry／handles／entity types等變更是使用者新版內容；before／after同hash，不套歷史expected。Y29_test不恢復、不替代、不測試、不列缺失／skip／未完成。
4. **Ranking／proof表示修正。** C2的390 hashes只校正canonical oracle之`root_track_directions`；legacy float、其他oracle欄位、1,702 frames／width／midline／body set不變。15A5及embedded body references由完整physical namespace mapping比較，未忽略role／atomic coverage，原失敗log保留。這些屬已核准原exact政策的驗證校正，不是新產品規則。
5. **已接受的效能成本。** **Performance measurement and review completed; accepted with documented runtime cost.** Y29 median7.367→8.477s、Y1A5.140→7.022s、Y05第一層13.500→13.427s、第三層136.193→135.896s。未宣稱普遍加速、固定百分比、segments同比wall-time收益，未以GC／排程猜測解釋成本；沒有為補KPI改proof／scope或加入新cache。舊失敗、48正式／32舊樣本及partial樣本保留。

最終[四檔完整controls證據](../../../tmp/corner_brace_change3_accepted_cost_final_20261123/07-four-control-final-summary.json)的actual mixed-route摘要如下；完整World／Review／debug比較對各自核准reference，不宣稱新結果與legacy全部相等：

| 正式輸入 | Roots | Canonical／fallback | Actual core calls／fallback calls | CornerBrace | Body evidence | Relationship assessments | Diagnostics |
|---|---:|---|---|---:|---:|---:|---:|
| 新版Y29第一層 | 42 | 40／2 | 40／0 | 0 | 227 | 0 | 175 |
| Y1A簡化 | 26 | 26／0 | 26／0 | 52 | 52 | 52 | 19 |
| Y05第一層 | 97 | 4／93 | 4／0 | 65 | 74 | 74 | 119 |
| Y05第三層 | 149 | 67／82 | 67／0 | 60 | 277 | 60 | 290 |

Y05第三層67個canonical roots均zero-body、約0.51s，主要成本仍在legacy fallback；不是149-root全canonical oracle的513-body正式部署。正式controls結果及runtime成本皆為C3既有量測，本輪不新跑。最終regression993 pass／0 failure／0 error，環境限制為9 Tcl method skips、1 class setup skip及2 methods未執行；14個依賴已退役raw輸入的舊cases為不適用，不能混算GUI skip或稱已跑。

### 原始證據hash與保護邊界

本輪首次唯讀查核`tmp/corner_brace_change3_archive_20261123/12-post-archive-manifest.json`的1658個檔案項目，全部SHA256相符後才整理母案。該歷史manifest之SHA256為`44e3719d2a6dbec1bb9629778b4d6994df06f3c97efdfda9d34e11b6c1d0fa39`，不覆寫成新狀態。

| 既有證據 | SHA256 |
|---|---|
| C3 final implementation verification JSON | `880c30ebc93de8e9031adf50bd451fef39aaeb3bb0590be12c21b3ba301b4c68` |
| C3 archive consistency JSON | `554080c5d33198c04fb7d41181cb44485b1518700fc939ede4fa936e69af4d25` |
| 48筆paired sample index JSON | `a229572a077c5a4e54695cdea5b271e29500f3e0dad4134468c74516650f668f` |

本輪文件整理前5份母案SHA256：proposal=`781125c32903dd9e19670d086afb0049965cd6584d876e70b1230b3df3177677`；design=`0aabd3ad29003f8123ce11408e3aefe3b0caa8ef02f45e7838292c03f8e4a5f8`；tasks=`1926e2b5bc9d2d4daa7a33899bec6d868db382bd6b395b8b4e0f524b676a03ee`；planning-evidence=`e9c48b8dc4cfde8e02e26b6c73c3ce80dacd018618c65e9dd6f578c5bf9778ca`；planning-consistency-review=`4fae28924c81c3da5ead15ff7d063a5fd93e165a89030b4649a7ea3810dc0682`。後續只允許這5份planning文件新增追溯／導航；歷史manifest記錄的是整理前狀態，不能回寫以掩蓋此授權的文件差異。

### 結案限制與建議下一步

本輪已先執行`openspec validate normalize-corner-brace-visible-finite-support --strict --json --no-interactive`：1/1 passed、0 failed，但有INFO：`Archive would refuse this delta ... ADDED failed ... R6 ... already exists`。這是舊母案delta與已成立main重複的封存程序限制，不是新增產品failure，也不是可以忽略的archive readiness證明。

因此**不要再Apply母案、不要重同步其舊ADDED delta、不要把C3的archive授權當作母案授權**。下一步建議review本承接表，再明確以「規劃母案已由三份子案承接」處理結案標記及不重複同步的封存流程。需要如實處理0/38 checklist／歷史delta，不能假勾38/38、刪原tasks或篡改舊驗收證據讓archive checker過關。本輪只完成追溯，不自行決定或執行這個行政收尾。

### 本輪追溯完成後的文件驗證

- 母案strict再次執行：1/1 passed、0 failed，保留上述ADDED already-exists INFO；全部main specs strict為77/77 passed、0 failed。這不是重新跑產品tests，也不代表可直接同步archive。
- 38個原task IDs與追溯表38列逐一同順序匹配；33承接、5核准限定（6.3／6.6／7.1／8.1／8.3）；checked仍0。唯讀重建檢查只移除本輪追溯註記並恢復原P0導航，就能得到原tasks.md SHA256 `1926e2b5bc9d2d4daa7a33899bec6d868db382bd6b395b8b4e0f524b676a03ee`，證明原38項任務文字及checkbox均未改。
- 對封存後1658-file manifest再比對，只出現本輪授權的5份母案planning文件差異，其餘1653項SHA256完全一致。三份archives、main specs、母案兩份舊delta、production／tests／DXF／golden／saved corpus及歷史probes／oracle保持。
- 本節與其餘四份文件新增的archive／main spec／既有evidence路徑均能解析；沒有為修cross-reference改寫任何已封存artifact。
- 重現方式：從repo root，以UTF-8讀取母案兩份delta與對應main spec，按`### Requirement:`及`#### Scenario:`逐項比對；讀取三案tasks及上述tree manifests重算SHA256；將母案38個task IDs與本表對照，再跑母案strict及`openspec validate --specs --strict --json --no-interactive`。不必執行辨識、GUI、adopt／commit或舊evidence生成scripts。

本輪沒有新增產品政策、schema migration需求或需回復實作的Blocking；保留原GUI／saved-only／效能限制。以下均為2026-11-19原planning evidence，不再描述當前產品現況。

## 本輪：Phase 5 implementation planning（不執行）

使用者已接受下節B1/B2證據、解除Planning Blocking，並授權只細化Phase 5計畫。本輪只讀現有code／docs／已核准artifacts、AST symbol index及CLI；沒有recognize、tests、performance、apply/adopt/commit/archive或真實Project／Review交易。R1–R8及兩份delta byte不變，沒有重寫產品政策／golden。

最小方案集中design P5：3個建議implementation changes、6個Stage；每Stage都有實際函式、runtime資料、不變行為、focused tests、stop／rollback、observable contract與依賴。A先補proof但不啟用；B–D只建立未接線pure core；E/F相容／producer及完整驗收後才review正式接線。未知／protected整root legacy，metadata目前0safe/149fallback現況不變，沒有新增cache／UI／schema／通用framework。

新只讀planning證據在[`tmp/corner_brace_visible_support_phase5_planning_20261119/`](../../../tmp/corner_brace_visible_support_phase5_planning_20261119/)：

- `approved-before/`：本輪編修前5份artifact原bytes，保留舊26 placeholders，不把新tasks當已實作。
- `source-symbol-index.json`／`adjacent-test-files.json`：AST-only來源函式及相鄰tests位置；沒有import或執行product code。
- `before.json`／`repository-before.json`／`scope-verification.json`：當輪起點與formal／既有raw evidence byte guard；不假設worktree原本clean。
- `planning-consistency-check.json`：Stage A–F／8項契約、task依賴、導航、全部未勾選、既有delta不變及新產品問題檢查。
- `strict-validation.json`：本輪strict原始輸出，只驗結構、不代表implementation ready。
- `audit.py`：從repo root以`.venv/Scripts/python.exe -B tmp/corner_brace_visible_support_phase5_planning_20261119/audit.py verify validate`重驗scope及strict；before／references是本輪初始化，已有證據後不可重跑覆寫。

沒有需要使用者新增決策的產品問題；三份子change僅建議名稱，未建立。Schema結論仍為「目前不需要，但不可由未驗證範圍推論全面免 migration」。本輪完成後停止等待implementation plan review，不Apply。

## 已核准證據：selected-support D3／B1與B2 closure

**B1/B2 Planning evidence已由使用者接受並解除Blocking；沒有Apply。** 完整結論、consumer coverage、16 affected roots表、逐筆工程原因、全文expected及重現方法只放前輪目錄[`tmp/corner_brace_visible_support_d3_selected_frame_20261119/report.md`](../../../tmp/corner_brace_visible_support_d3_selected_frame_20261119/report.md)，下方皆為歷史證據，不覆寫。

- `closure.json`：B1/B2 Planning closure、原source_geometry typed binary64 exact不變、60 formal target／Waler/Strut不變、工程diagnostic subject multiset保留。
- `B1-minimal-fixtures.json`／`B1-cached-manual-runtime-resume.json`：既有API 10＋7 fixtures pass；manual record／1375mm值保留，pending/excluded不因restore洗成active，無正向apply/adopt/commit或真實Project改動。
- `B1-104-full-D3-transition.json.gz`／summary：104/104對新正式member、明確relationship、原值及legacy trace。使用既有result.source_elevation_bindings傳validated alias，沒有新schema／framework。`B1-real-11-templates-new-D3.json`：11/11唯一重建且adopted lines exact。
- `Y05_3.D3.all-track-pair-ledger.json.gz`／`B2-all-raw-body-delta.json.gz`：149 roots、1411 tracks、10,071 pairs，442舊raw bodies全留＋72新增＝514；不是用441舊selected索引作新golden。`B2-new-72-width-gate-reasons.exact.json`逐pair追既有舊gate與新D3。
- `B2-all-149-root-expected.json.gz`／`B2-complete-149-ownership-proofs.pkl.gz`／`B2-formal-CornerBrace-expected.json.gz`：完整terminal/ownership／513 evidence／60正式braces／60 relationships；三focus roots仍31／15／25 competing bodies、unproved、BODY_UNRESOLVED、0正式connection。
- `B2-diagnostics-fulltext-owner-order.json.gz`：新完整流程產生290筆（87 body unresolved／122 relationship unresolved／81其他），全文／owner／handles／physical subject／deterministic index齊全；歷史164/165候選warning不生成，本輪213 generic events只在debug，無warning搬root。
- `D2-D3-synthetic-invariance.json`／`B2-all-root-input-order-provenance-proof.json`／`selection-projection-scope-check.corrected.json`：表示不變性、root seed與selected short body frame分離、149-root原fragment mapping及root selection投影不回寫皆通過。
- `initial_projection_scope_attempt/`保留第一版67-brace raw結果與scripts：該版把body測量projection回灌selection score、錯誤消除16 roots ambiguity，已修正，不採為expected。舊測量／probe失敗不刪除。
- `canonical-reference-index.json`供raw重現hash；不是修改golden或規定persistent opaque-ID encoding。`scope-verification.json`／`planning-consistency-check.json`／`strict-validation.json`是本輪收尾證據。B3 producer尚未實作、目前0safe/149fallback，完整數量只指已證明同scope的canonical branch oracle。

Schema結論不擴張：**目前不需要，但不可由未驗證範圍推論全面免 migration**。前輪26 placeholders全未勾選；本輪依授權細化為Stage A–F的未執行implementation tasks，見tasks.md。沒有重跑或覆寫前輪證據。

## 歷史 focused review：B1 fixture boundary／B2 common frame（已被本輪完成證據取代）

本節保留上一輪停止點，不再代表目前Blocking狀態。完整舊consumer表、root逐筆狀態、計算式與重現方法保存在[`tmp/corner_brace_visible_support_planning_focus_20261119/report.md`](../../../tmp/corner_brace_visible_support_planning_focus_20261119/report.md)，未覆寫。

- `B1-104-canonical-support-resolution.json.gz`／`...summary.json`：104筆真實elevation assignments全部對exact-union saved physical support及saved member唯一，無多對一／一對多／無法解析；未證明完整新D3 formal member，也未改record／value。
- `B1-consumer-coverage.json`：body-selection、confirmation、manual paused Resume、exclusion/restore、pending/excluded及unmappable guard可用既有serializer／public API最小fixture，不把缺真實範例當gate。CornerBrace專屬withdraw不適用，不新增能力；現有清除／重新指定仍須保護。
- `B1-minimal-fixture-results.json`：snapshot-only純planner未找到適用unresolved target，未建立人工選擇／執行serializer或Resume；不是成功fixture，也不是產品功能失敗。B2 stop後未再擴fixture。**B1尚缺受控fixtures與104筆新D3正式target轉換**，不是需要新corpus。
- Schema結論：**目前不需要，但不可由未驗證範圍推論全面免 migration**。沒有直接payload不足或缺少欄位證據；不能因缺實例／fixture未跑就要求migration review。只有實際資料不足且既有資料不能唯一重建才停止做migration review，不設workaround。
- `B2-common-frame-contract-boundary.json.gz`／`...summary.json`：沿既有441 pairing做共同frame候選集前置檢查，244組兩pool有代表，其中63組／16roots width差>1e−6mm，最大50.982mm。root pool皆有方向代表，197組selected pool沒有>=100mm代表；不得因此新增body淘汰gate。這是未核准讀法敏感性，不是正式新D3 expected。
- `decision-needed.json`：D2尚未明定如何供應D3 body共同frame的方向候選集。依使用者stop gate，先請確認root內相容seed pool／selected-body support邊界，未默選、未改既定weighting。停止新D3 terminal／ownership／relationships與diagnostic整理，不給正式總數。
- `B2-root-review-status.json`：149roots逐列標明舊pairing、frame敏感性及下游NOT RUN。178D／18AF／19D4分別3／4／4組受兩讀法影響；不可套用舊31／15／25、277／276、441或290作新golden。
- 164／165筆候選consolidation DUPLICATED_COMPONENT不生成正式user warning，留structured/debug trace，不搬root、不刪非等價hypotheses／競爭ownership／BODY_UNRESOLVED。新D3全文／owner／handles／ordering尚未定。
- 本輪無performance run、recognize、tests、adopt/commit/apply、archive或既有Project／Review寫入；strict／一致性及formal檔hash核對保存新目錄。B1/B2仍Blocking，26 tasks未勾選；CLI validation不是Apply readiness。

## 證據摘要

初版只閱讀既有調查與產品碼。Blocking review另讀真實saved Project／Review，執行既有pure subject/template reconstruction及離線snapshot比對；沒有recognize、apply/adopt/commit、tests或performance optimization。以下不是新實作成效。

| 證據 | 結果 | 邊界 |
|---|---|---|
| Offset band | width290→293.333→295mm，visible support相同 | 證明multiplicity偏重；長度積分是新提案，尚未實作驗收 |
| 雙rail20×75mm | current0→canonical1 brace | 不能推任意600mm短body都通過slenderness |
| 600mm每rail8×75mm | current0→canonical2 RailTracks | 只驗seed；完整正常body用1500mm |
| T middle/endpoint/covered | 同4nodes/3edges、完整各1brace | Junction不等於ownership唯一 |
| Y05_3 149roots | segments11533→6430；tracks1411/rawbodies442/contours28610不變 | 不推44.2%總加速 |
| Graph | V/E3750/4517→3679/4446 | 原graph已exact去重 |
| Final | braces60/relationships60不變；body277→276、diagnostics454→455 | 不是完整工程等價或核准golden |
| Geometry／terminal | 29支<=1e−6mm float差；25支terminal表示變但coverage同 | 不是binary64 exact全等 |
| Ownership projection | 可比78roots，77shape同；178D outlines416→419 | 狀態/reasons/suppression/retained數同，不保證同host/polygon |
| Provenance | 149roots每原segment均有mapping | 不保證所有style/manual scope或saved identity已證明 |

## Raw索引（repo root相對路徑）

主要目錄`tmp/corner_brace_visible_support_investigation/`本輪只讀、不覆寫：

- `report.md`、`final-checks.json`、`baseline-world-exact.json`、`readonly-verification.json`：baseline world exact／無product drift，counterfactual非完整工程等價。
- `fixture-definitions.json`、`synthetic-summary.json`、`synthetic-results/*.raw.pkl.gz`：17fixtures／34完整runs。
- `seed-and-junction-proof.json`、`finite-support-checks.json`：600mm seed與T有限graph oracle，沒有pixel辨識。
- `y05-results/Y05_3.baseline.raw.pkl.gz`、`Y05_3.visible_union_instrumented.raw.pkl.gz`、`.root-outputs.pkl.gz`：完整產品與root ownership proof。
- `authoritative-runtime-stage-counts.json`、`ownership-decision-review.json`、`y05-engineering-comparison.json`：runtime counts與具名投影。
- `Y05_3.*.interval-provenance.json.gz`、`y05-results/*.provenance.json.gz`：原segments／root Block metadata／coverage mapping。
- 前輪`tmp/corner_brace_visible_geometry_semantics/synthetic-results/offset_band.multi.current.json`：295mm；該目錄`signature-dependency-audit.json`區分重編號與selected-fragment真依賴。
- 原reference保留於`tmp/corner_brace_contour_investigation/`、`tmp/corner_brace_pre_recognition_segment_dedup/`、`tmp/dxf_recognition_rebaseline/`，不改golden。

## 白箱依賴

| 現有位置 | 觀察 | Planning影響 |
|---|---|---|
| corner_brace_recognition.py build_corner_brace_rail_tracks | eligible>=minimum_component_length_mm，所有fragment endpoints平均offset，hash含IDs | D2/D3/R3明確改政策 |
| 同檔 `_terminal_plates` | 原segment endpoints匹配rail terminal | D4改visible contact輸入，不改ownership資格 |
| recognition.py `_corner_brace_candidates_from_group` | ID為handle:primitive_index:segment_index，body後接ownership | 重編號可製造signature差，不能當physical key |
| corner_brace_end_plate_geometry.py build_finite_source_graph | 已去exact/reverse duplicates | 不把cycles當自動收益 |
| ownership.py `_classify_cached` | 只有exact bodies才建graph；仍須finite continuation／competing support | 零body graph不是產品成本 |
| member_elevations.py elevation_identity | automatic corner key含body.signature | B1驗高程繼承／owner衝突 |
| source_exclusion.py body_relationship_selection | candidate.body_signature比對saved provenance.body_signature | 唯一mapping及人工權限必須先證明 |
| corner_brace_repair.py signature／plan／adopt | body target與人工subject evidence耦合 | Preview/adopt及現有重新指定不能猜換target；無CornerBrace專屬withdraw |
| review_confirmation.py identity及member lookup | corner subject可含body key，lookup要求唯一 | Physical穩定不能取代工程確認 |

已讀README、ARCHITECTURE、DOMAIN角撐條件、WORKFLOW及直接相關main specs。CLI/context root為目前repo，schema為spec-driven。完整consumer追蹤現見下方Blocking review；追到consumer不等於真實跨版本狀態已驗收。

## 已知限制

699.934s／554.595s／228.230s含不同比例tracing、provenance歸因與process overlap，不是正常配對benchmark，保留但不推加速。中止獨立stage probe曾誤建零body graph／重建probe IDs；partial evidence保留但不納驗收。權威計數以上表為準。

舊projection hash `6113b909e778477db252aafac14981c1bb120ef7ebb1a87ef89e39e8a25ea9f7`含Review狀態，不與不同typed world-only hash混比。60signature差含probe重編號，不是60個必然物理變動。Saved人工決策、跨版本Resume、schema migration與所有scope metadata均尚未證明。

## 重現方法

先讀舊目錄report／script，不覆寫有效樣本。未來若核准新investigation，使用全新output folder、同產品hash／官方layers／design v2，比對raw工程projection而非只count；正常wall-time隔離heavy mapping與concurrent processes。初始化script只能在新目錄執行。本輪沒有執行上述replay。

## 歷史 Blocking review：B1真實saved state（最新判斷見上節）

Raw在`evidence/blocking-review/B1-saved-corpus.json`、`B1-manual-targets.json`、`B1-real-template-reconstruction.json`、`B1-saved-body-support-matches.json.gz`。`evidence/blocking_audit.py`只讀檔及純計算，沒有recognize、apply或commit。

檢查7份現存Project：project_cases下123、Y05-3、Y05第一層、Y29第一層、Y1A重跑案例，以及assets/project_cases兩份第一層範例。每檔path／SHA256／schema／workflow status/state version見raw。兩份REVIEW（123、Y05-3）沒有人工CornerBrace targets；人工targets在兩份COMPLETED Y05第一層Project，22筆實體records、11個不同subject，不能重複報22個成功案例。

| 可驗範圍 | 1→1 | 多→1 | 1→多 | 無法／未證明 |
|---|---:|---:|---:|---:|
| 11個真實reference-template人工subjects：同DXF舊subject相等＋既有saved-template reconstruction | 11 | 0 | 0 | 0 |
| 74個不同saved automatic body有限支持→canonical snapshot body（兩檔148列） | 74 | 0 | 0 | 0 |
| 真實body_relationship_selection、corner confirmation | 無樣本 | 無樣本 | 無樣本 | 未驗證，不得填0當通過 |
| 104筆真實corner center-elevation→其saved body/member payload（不是新target轉換） | 104 | 0 | 0 | 到canonical／Resume的轉換仍未驗證 |

11筆repair保存subject fingerprint/handles/target_kind/base_geometry_key、adopted world line、Waler/Strut identities、明確template與offset/station。對canonical Y05_1 snapshot全部subject唯一、既有reconstruct_saved_template_candidate成功，adopted line最大差**0mm**。沒有真的Resume／adopt／withdraw，也不是完整新D3 policy驗收。74筆body保存完整fragments/rail_tracks/signature，並非hash-only。

高程實例保存在`center_elevations.assignments`，不是runtime的records欄位。123（Y29_test來源）與Y1A Project各52筆，共104筆corner records；每筆identity都能唯一解析到同saved檔的一個完整body及member。見`B1-real-elevation-payload-resolution.json`。這證明舊payload非hash-only，**不證明不同DXF的canonical comparator或跨版本高程採用**；沒有對Y29_test/Y1A跑normalization或Resume。Consumer函式／行號／欄位／產品hash另存`B1-consumer-callsite-index.json`。

### B1 consumer逐條追蹤

| Consumer | Runtime／saved依據 | 證據與限制 |
|---|---|---|
| Manual body selection | corner_brace_repair.plan依唯一body.signature篩relationship assessments，candidate/provenance保存body_signature | 真實樣本0，template不能代替 |
| Repair/adopt | review_workflow.commit_corner_brace_repair驗revision、subject_signature、重新plan及candidate相等；apply存provenance／selected body | 本輪未呼叫commit/apply |
| Template replay | source_exclusion.replay_manual_overrides要求subject唯一，再依保存template重建 | 11/11唯讀重建，未採用或選最近reference |
| Body-selection replay | 同函式比body_signature、Waler/Strut identity及adopted endpoints | 新key影響此分支，缺實例仍Blocking |
| Withdraw／清除 | **沒有CornerBrace專屬withdraw**；withdraw_column_association_repair是Column，dialog cancel只關Preview；resolve_pending_manual_input只清明確重指定的同corner_subject | 不宣稱withdraw已驗過，不設新UI/workaround |
| Exclusion／restore | excluded source攜manual_override；plan_source_exclusion_change收集active/old/new excluded overrides，stage replay，commit原子交換可rollback | 不能只保護active member，pending/excluded人工也須保留；本輪未mutation |
| Pending state | replay失敗→needs_review/pending_manual_overrides；capture_manual_overrides合併pending/active，resolve_pending只清同subject重新指定部分 | 不能忽略replay失敗後接受automatic，資料與completion blocker都要保留 |
| Relationship targeting | target_waler_identity、target_strut_identity、reference.subject_key | 11筆由既有reconstruction唯一解析，不用display ID／最近幾何 |
| Elevation | elevation_identity：repair用provenance.subject_key，automatic用source＋body.signature；ElevationContext proxy同樣讀body | 104真實Review corner records各能解析唯一saved body/member；仍缺canonical轉換／Resume驗證，不以Project表格高程代替 |
| Confirmation | validation產corner_confirmation_subject，review_confirmation用它找唯一member及當前工程簽章；serialize只留valid confirmations | corner confirmations樣本0，穩定target不代表舊確認仍有效 |
| Saved Review／Resume | serialize_review_state→to_debug_dict保存converted全body/repair、body arrays、source geometry，再加overrides/exclusions/confirmations/elevations；ProjectSerializer/ProjectService承載dxf_import_state；Resume constructor先驗fingerprint | 沒有帶人工CornerBrace的paused Review跨版本roundtrip |
| Changed-content recovery | review_recovery_planner._corner_repair_entries：同source存續也REQUIRES_REVIEW，source缺失DISABLED，不按幾何重綁 | 真正DXF fragmentation改檔會改SHA256，不能用physical key繞source authority |

歷史B1結論為子集已證明、所有consumer未驗；本輪已將缺真實範例與可用fixture驗證分開，並補104筆saved physical-support唯一性，最新remaining gate／schema結論見頂部。無唯一mapping仍須保留legacy payload／人工state與數值，阻擋受影響subject automatic採用／完成，要求review；既有fingerprint及changed-content recovery不變。不是所有mapping失敗都需要migration，只有直接資料不足且既有證據不能唯一重建才需migration review。

## 歷史 Blocking review：B2逐body／diagnostic attribution（非新D3 expected）

Raw：`B2-per-physical-support-pairs.json.gz`、`B2-root-candidate-catalogues.json.gz`逐筆保存physical supports、body geometry/normal/width、terminal、ownership、retained/suppressed、relationships、handles、candidate index；`B2-focus-ownership-relationships.json.gz`詳三roots；`B2-*-diagnostic-dispositions.json.gz`逐訊息列code/owner/handles/原順序與處置理由。`B2-per-body-ownership-index.json.gz`逐body列host／terminal／完整polygon及component成員，有限邊／junction／outside continuation／competing support完整proof保存在`B2-complete-ownership-proofs.pkl.gz`，以mode/root/signature/index引用，避免把共享DAG反覆展開成巨大JSON。

將舊selected fragments映射到同root完整exact carrier僅作對照，不授權整carrier ownership，得到**441組唯一1→1 raw physical-support配對**。兩邊raw retained hypotheses都是441，generic near-axis dedup後才變277/276。後兩者都不是正確physical equivalence的證明；必須保留不同有限支持的body interpretations，不能因軸線接近丟掉證據。

| Root | Raw retained（兩邊） | generic-dedup後before→canonical | duplicate warning before→canonical | 本輪提出的工程expected |
|---|---:|---:|---:|---|
| 178D | 31 | 10→9 | 21→22 | 保留unresolved與全部競爭支持；這21/22筆merge warnings不成立，不搬owner |
| 18AF | 15 | 8→7 | 7→8 | 同理，不產生這7/8筆warnings |
| 19D4 | 25 | 9→10 | 16→15 | 同理，不產生這16/15筆warnings；不能因少一筆當改善 |

三者無formal CornerBrace／relationship；保留原source owner與ambiguity。Ownership status/reasons、retained/suppressed不因warning處置改變；178D outlines416→419仍需逐host/polygon驗證。其他受影響body亦全部在441組pairing內。

全檔164/165筆角撐DUPLICATED_COMPONENT均位於有BODY_UNRESOLVED、無正式CornerBrace的source，是候選解被通用近軸線consolidation當成工程構件合併的訊息；這批應停止產生，**不重定位**。其他真實工程問題保留。兩邊各去這批後剩290筆，code/severity/owner/handles/member IDs及相對順序完全相同；122筆relationship-unresolved文字含不同body_signature，不能說全文相同，見`B2-retained-diagnostic-text-differences.json`。未來應在生成前按physical工程語意分類，不事後按code刪訊息。

更細的physical-subject ordering比對見`B2-diagnostic-physical-subject-order.json`：把訊息中明列的signature與既有structured body evidence作離線join（不作產品邏輯），**有60個位置指向不同physical body**。因此相同code/handles順序仍不足以證明同一sub-body訊息順序；正式ordering也未核定，不能說只是無意義的文字hash差。

**B2仍Blocking，正式body evidence／diagnostics總數及完整expected未定**。441-body pool與290-message序列只是在舊counterfactual下的條件式對照。它仍用舊offset平均，新D3未完整驗全track-pair資格／body集合／ownership／relationships。共同body normal的唯讀積分檢查有136/441筆寬度差>1e−6mm，最大約211.235mm（19D4：512.797→301.562mm）；差異包含共同frame及weighting，不能全歸因碎線，也不是正式新值。已檢既有pairs仍在width範圍，但未證明未列舉pairs不新增或midline／terminal／relationship不變。因此不能直接核准277、276、441、454、455或290；不得放寬golden。

## Blocking review：B3入口metadata與最小傳遞

`B3-entry-scope-census.json`逐列149roots與理由。`_Primitive`只有points/closed/entity_type/source_handle/source_width；`_GeometryGroup`有key/role/root layer/handles/block_instances/root_handle/type/constituents/elevation_assembly_unresolved。**目前入口可完整證明safe scope為0、必須fallback149**。每root都缺resolved per-primitive style/visibility、explicit elevation-scope proof、manual target/authority context；不代表實際149roots都混合或永久不安全。

| 欄位 | 目前可靠性 | 最小producer→consumer補充 |
|---|---|---|
| Root／role | group key/handles/role/root type可靠；compound須保留constituents | 沿用原值，不重組sources |
| Usage／layer | 根layer與role可信，沒有child實際layer／用途繼承 | Importer展開時保留effective child layer/用途證據 |
| Elevation | Workflow/Importer有ElevationContext及明確初始值/records/bindings；入口無此proof；assembly_unresolved不是相同高程證明，XY已丟Z | 傳同一既有owner/scope與status/proof；不用None、缺值或drawing Z當工程高程；unknown fallback |
| Style／visibility | 原DXF有raw attributes及BYLAYER/BYBLOCK，primitive/group沒有resolved tuple | `_extract_entity`用父style/layer table傳resolved style、visibility與proof；placeholder不等於相同；dash或可見性不明fallback |
| Block transform | virtual_entities的world XY已轉換，BlockInstanceInfo只有部分2D資料，無逐leaf完整path/transform | 展開同時帶instance path/leaf來源及完整transform/有效Z證據，不改原幾何 |
| Exclusion | 上游已filter excluded/bound owner；raw geometry另保存，入口無active token | 同operation傳active/excluded owner證明，不用persistent cache |
| Manual authority | Workflow知道active/pending/excluded overrides、confirmations、saved references；SourceProtection不是入口target partition | Workflow→Importer→group傳auto-only/protected/unknown及target owner；protected或不能唯一partition則整root fallback，不猜fragment歸屬 |

**B3的Planning未知已釐清並關閉**：scope定義、0/149現況、fallback理由與最小傳遞路徑已明確，沒有新schema／通用framework或工程政策待猜。Production metadata尚未補，沒有root因planning取得資格；完成focused producer→consumer驗收前不能宣稱safe>0。B1/B2已接受，本輪只進Phase 5 implementation planning，不Apply。
