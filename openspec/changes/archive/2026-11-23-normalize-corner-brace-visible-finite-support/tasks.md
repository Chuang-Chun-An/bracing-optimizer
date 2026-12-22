## 閱讀導航

- **P0 現在必讀**：下方追溯狀態、planning-evidence.md「母案38項tasks逐項承接」；原Stage工作表僅供對照。
- **P1 實作前閱讀**：下表design Decision與delta requirement；B1/B2已核准，不再開一般調查。
- **P2 需要時再讀**：planning-evidence的raw索引與歷史停止紀錄；目前Stage無關細節可先跳過。

## 2026-11-23 追溯狀態：保留原38項checkbox

三份implementation changes已完成並封存，本母案不另行Apply。[38項逐項承接表](planning-evidence.md#母案38項tasks逐項承接)列出33項原契約承接及5項依後續核准限定／取捨承接；「承接」是查核結果，不是本輪執行或重跑該task。尤其6.3／6.6不能冒稱104筆全runtime／完整GUI，7.1不能擴大fallback geometry變更，8.1不再測已排除輸入，8.3不宣稱普遍加速。

本輪38項原文與勾選全部保持，CLI仍為0/38；尚未決定母案的結案標記及封存方式。以下「未來／不勾選／未建立」為拆分前規劃快照，不應重複建立子change或執行舊驗收計畫。

## 實作前閱讀

| Task group | Proposal | Design | Spec／已核准驗收 |
|---|---|---|---|
| 1 基線／preflight | 快速摘要、實作拆分 | P5拆分與正式接線gate | R1–R8；B1/B2完整expected |
| 2 Stage A | Scope、不變事項 | D1/D5、P5 A | R1/R5/R6；producer→guard proof |
| 3 Stage B | Exact finite support、provenance | D2、P5 B | R1/R2/R5；exact union、negative gaps |
| 4 Stage C | Seed／width政策 | D2/D3、P5 C | R3及modified rail requirement；10071-pair ledger |
| 5 Stage D | Terminal／ownership邊界 | D4、P5 D | R4/R5；完整ownership與interval反證 |
| 6 Stage E | 人工最高權限 | D5、P5 E | R6；B1的10＋7／104／11 |
| 7 Stage F | 已核准engineering expected | D6、P5 F | R7；逐筆513／60／60／290 |
| 8 最終驗收 | 不變事項、out of scope | D7、P5驗收順序 | R1–R8；controls、regression、performance、verification |

**PHASE 5 IMPLEMENTATION PLANNING ONLY / NO APPLY。** 使用者已接受B1/B2並解除Planning Blocking；本頁替換原Phase 5 placeholders，不再要求重審D2/D3或更多真實人工樣本。本輪只讀碼與更新planning；以下checkbox全是未來工作，不執行、不勾選。建議3個implementation changes（A／B–D／E–F與integration），只列建議名稱、不建立。每Stage的模組／資料、不變行為、tests、stop、rollback、observable contract與依賴詳見design P5。

A及B–D完成時正式入口仍legacy；E/F相容與diagnostic gates通過後才review接線。沒有新public開關／cache／schema。Safe/fallback由真實producer決定，unknown/protected整root legacy；不能為達149-root oracle強制safe。原26個placeholder tasks保存在本輪evidence的approved-before/tasks.md，未冒稱code完成。

## 1. 已核准基線與實作前gate

- [ ] 1.1 取得本Phase 5計畫review與明確Apply授權後，固定code／dirty baseline、B1 corpus／10＋7 fixtures及B2完整typed projections；驗149 roots／1411 tracks／10071 pairs／514 raw／513 evidence／60 braces／60 relationships／290 diagnostics與原檔hash，不採歷史277／276／441／454／455或無效67／236／321作golden。（D2–D6；R1–R7）
- [ ] 1.2 依review決定是否另立P5建議的3個implementation changes，建立scope／dependency及每Stage diff gate；驗各子change不重定政策、不單獨啟用B–D，不把Planning CLI complete當Apply授權。（P5拆分；R1–R8）

## 2. Stage A：Scope metadata producer與guard

- [ ] 2.1 在擬新增corner_brace_visible_support.py定義小型CornerBrace限定frozen scope／authority／decision records，recognition._Primitive/_GeometryGroup只帶runtime reference；scope tests驗無context為unknown、serialization與raw SourceGeometry／catalogue不變，無persistent schema。（D1、P5 A；R1/R5）
- [ ] 2.2 Importer._extract_entity/_geometry_groups傳effective child layer/usage、resolved BYLAYER/BYBLOCK style/visibility、leaf instance path／原leaf及composed transform／有效Z；新增test_corner_brace_visible_support_scope.py並驗nested layer0、off/frozen/invisible、dash unknown、lineage缺失與OCS/WCS controls，geometry不重套transform，unknown整root fallback。（P5 A；R1/R2/R5）
- [ ] 2.3 Workflow._recognize_staged/_recognize_current/_new_source_values各實際convert入口投影既有elevation owner/status/proof、active/excluded owner及authority partition；相鄰elevation_context／source_exclusion tests驗兩None／同layer／同value／drawing Z不構成證明，pending/excluded/人工elevation權限不降低。（D1/D5；R1/R6）
- [ ] 2.4 Importer.convert→group接只讀guard與fallback reason；scope tests驗protected／unknown／非唯一partition整root legacy，mixed scope不混合，low-level無context不啟用。Workflow／module-boundaries tests驗正式recognition尚全legacy、非CornerBrace與既有SourceProtection不變。（P5 A；R1/R5/R6）
- [ ] 2.5 交付A review：逐欄producer→record→consumer census、fallback reasons及原result/hash相等；unknown root被標safe、geometry改變或權限降低立即停，撤回A接線，不猜值、不以safe數作KPI。（P5 A gate；R1/R6）

## 3. Stage B：Canonical support／provenance adapter

- [ ] 3.1 在corner_brace_visible_support.py以原binary64精確有理數建立supporting-line key／finite interval／geometry順序；新增test_corner_brace_visible_support_geometry.py驗exact/reverse、signed zero計算同位置但raw位元保留、near-collinear不合併，不用_q／rounding／quantization。（D2、P5 B；R2/R5）
- [ ] 3.2 實作exact duplicate／covered／partial overlap／exact adjacent閉區間union與maximal intervals；geometry tests驗任意正gap含subprecision保留、非finite／unsupported整root不成立，不把50mm downstream seam當union。（D2；R1/R2）
- [ ] 3.3 建atomic coverage到所有原segment IDs／handles／Block path／方向／endpoints／子區間，接_corner_brace_candidates_from_group未啟用adapter；geometry tests驗全fragment可追、hidden covered endpoints不成graph node、單handle不擴成全carrier權限。（P5 B；R2/R5）
- [ ] 3.4 驗bundle immutable、operation/root-local釋放、copy／exception與legacy isolation；scope/geometry tests驗entity order／nested Block／duplicate不改computed intervals、authority隔離、原catalogue不刪改且正式入口仍legacy。（P5 B；R1/R5/R6）
- [ ] 3.5 交付B review及provenance完整性diff；gap／scope／branch／來源遺失或mutable alias失敗即停，撤回未接線helper；proof不足整root legacy，不跳過問題fragment做部分canonical。（P5 B gate；R1/R2/R5）

## 4. Stage C：Continuous seed／selected-body common frame

- [ ] 4.1 Canonical分支接build_corner_brace_rail_tracks的maximal continuous >=100mm seed，保留root方向/window與短support加入；evidence／occluded tests驗600對8×75、100等號、graph切50、selected short＋合法root seed，不新增body gate。（D2/D3；R3）
- [ ] 4.2 build_corner_brace_body_hypotheses建立selected-only body measurement view；evidence tests驗最長exact support／geometry tie／正負號不受IDs／multiplicity／unselected tilted seed影響，290固定、300/900加權offset15、兩track同frame的width／midline。（D3；R1/R3）
- [ ] 4.3 保留shared finite-support／2°／25mm／(250,600]及完整pair列舉；逐10071-pair ledger驗資格／拒絕原因、442舊raw全保留＋72新增及514raw，不只驗總數。（P5 C；R3及modified requirement）
- [ ] 4.4 assess_corner_brace_relationship／_refine_corner_brace_axis_intersections用body frame測station／coverage／gap；root tracks與select_corner_brace_body_outcome原projection／score不回寫。Evidences／occluded tests驗原coverage／extension／slenderness及initial-probe負例，不產生67-brace假唯一。（D3、P5 C；R3/R4）
- [ ] 4.5 交付C review：pair ledger／body physical projection／immutable root-score diff；漏pair、重套selected seed、新gate或selection假消歧即停，撤回未接線C，保留A/B及原formal流程。（P5 C gate；R3）

## 5. Stage D：Terminal／ownership輸入adapter

- [ ] 5.1 _terminal_plates及_corner_brace_candidates_from_group接visible finite contacts／interval-specific atoms；ownership／junction tests驗T中段／端點／covered同結果、hidden endpoint不成terminal boundary、outside continuation保留，零plate不淘汰body。（D4；R4/R5）
- [ ] 5.2 Adapter供build_finite_source_graph／classify_corner_brace_end_plates／anchor_end_plate_outlines／_body_support一致source IDs與finite支持，不改算法／memo／LRU；ownership tests驗同carrier disjoint intervals非假互斥、真shared interval保留反證、untraceable ID安全停。（P5 D；R4/R5）
- [ ] 5.3 逐149-root ownership proof驗全contours、兩rail錨定、continuation、競爭host及唯一無循環分解；178D／18AF／19D4保留31／15／25 bodies、unproved、BODY_UNRESOLVED與0 formal brace／relationship。跑end-plate／occluded／junction-reuse tests，不搬warning。（D4/D6；R4/R7）
- [ ] 5.4 交付D review及source→finite coverage證明；缺支持／裁continuation／shared ID假conflict／需改ownership policy即停，撤回D adapter，不改resolver或砍contours讓輸入過關；正式入口仍legacy。（P5 D gate；R4/R5）

## 6. Stage E：Physical identity／人工consumers

- [ ] 6.1 Canonical-body physical payload依scope／exact supports／role，沿既有signature欄位與repair subject API接合，不改其他roles；repair／elevation tests驗同支持不同fragmentation同target、異authority不共用，原record／handles保留。（D5；R6）
- [ ] 6.2 Repair saved template／legacy adopted reconstruction及relationship selection只採唯一body＋明確Waler/Strut對照；將B1的11模板及10基礎fixtures相關cases納相鄰repair／source-exclusion tests，驗adopted line exact、不rerank、不新增withdraw。（D5；R6）
- [ ] 6.3 既有staged result.source_elevation_bindings producer傳唯一legacy owner alias給MemberElevations.reconcile；將104真實records納elevation regression，驗唯一member／explicit relation／原值／legacy trace，不只改local bindings、不增schema／registry。（D5、P5 E；R6）
- [ ] 6.4 replay_manual_overrides／resolve_pending_manual_input及staged rebuild驗無唯一／多對一／一對多保留原record和值並阻擋automatic／完成；source-exclusion／repair tests驗明確同subject重新指定、pending/excluded／restore不洗成active，人工權限不降低。（D5；R6）
- [ ] 6.5 Confirmation與_valid_initial_world_result／Resume接最小policy/context guard；跑confirmation／workflow／recovery及B1的7個cached runtime fixtures，驗target同仍重驗confirmation、stale／無proof cache拒絕、fingerprint gate不繞過、serializer無runtime bundle／新schema。（P5 E；R6）
- [ ] 6.6 交付E review：10＋7／104／11完整coverage與manual state／JSON diff；誤配／遺失／值改／pending放行即停並丟staged result；若真實payload不足列具體缺欄位等待migration review，不workaround，無直接矛盾不重開B1。（P5 E gate；R6）

## 7. Stage F：Diagnostic producer與正式接線

- [ ] 7.1 _deduplicate_candidates／_corner_brace_candidates_from_group區分正式duplicate與unresolved interpretations；occluded／ownership tests驗非等價body／競爭證據全留、不做破壞性近軸合併、不生成正式DUPLICATED_COMPONENT、不搬owner，fallback亦遵R7。（D6；R7）
- [ ] 7.2 _finalize_debug／既有EntityDebugInfo出口投影structured events，隔離generic函式mutation；review-items tests驗formal problems不解析debug文字、不事後按code刪warning、其他roles真duplicate保留，未增persistent fields。（P5 F；R5/R7）
- [ ] 7.3 依B2逐diagnostic驗code／severity／owner／handles／physical subject／member subject／全文／ordering，以及513 evidence、60 braces／60 relations／290 diagnostics、87 BODY_UNRESOLVED／122 RELATIONSHIP_UNRESOLVED／81其他與完整geometry／ownership；opaque encoding以lossless physical projection比對，不偷改工程文字、不只驗count。（D6；R7）
- [ ] 7.4 交付F及A–E聯合review：synthetic／B1／B2 gates、實際scope census與檔案guard通過後才允許最小正式route接線；任一未核准expected／policy／authority差異停止，不靠改golden通過。（P5 F gate；R1–R7）
- [ ] 7.5 Importer→recognition入口按scope decision原子分流canonical／legacy，protected/unknown整root fallback；workflow/exclusion/Resume tests驗每入口與staged失敗零live副作用，full canonical oracle不硬套protected controls，不新增public開關／schema／cache；失敗撤回接線組。（P5 F；R1/R6/R7）

## 8. 最後驗收、performance與implementation verification

- [ ] 8.1 正式接線後驗Y05第三層149-root完整新expected與safe/fallback逐root差異，再跑Y05第一層、Y29_test／第一層、Y1A controls；逐geometry／source／ownership／relationships／ambiguity／ordering／diagnostic核對，不因count符合忽略protected語意。（D7；R1–R7）
- [ ] 8.2 跑corner／ownership／repair／elevation／confirmation／exclusion／Resume／review與module-boundary regression；只在另獲准後新增契約expected並保留舊reference，不刪tests、放寬assertions或覆寫golden掩蓋差異。（D7；R1–R7）
- [ ] 8.3 Correctness及人工gates全通過後才量performance：正常wall-time平衡配對、保留全部樣本與process/GC條件，隔離heavy tracing；揭露normalization/provenance成本、segments／tracks／bodies／graph／contours／anchoring／ownership及S-BEAM／完整recognition，不設硬百分比、不加cache補收益。（D7；R8）
- [ ] 8.4 實作驗收後若long-term truth確變，僅更新DOMAIN 4.9及實際受影響WORKFLOW／ARCHITECTURE段落；驗Solver／Domain程式及schema未擴scope，本輪Planning不執行。（Architecture Alignment；R1/R6）
- [ ] 8.5 完成scope/diff review、strict validation及OpenSpec implementation verification；驗每Stage focused結果、B1/B2 expected與人工權限符合核准契約，必要時停／撤回接線組，strict pass不替代implementation證明。（D7/P5；R1–R8）
- [ ] 8.6 交付實作／performance report、未完成與rollback條件等待最終review；無使用者明確指示不archive、不adopt／commit真實Project或清人工state。（P5回復計畫；R6/R8）


## 行政結案 closure／disposition（2026-11-23）

### 閱讀導航

- **P0 現在必讀**：本區結案語意、38項承接表及5項限定；原checkbox保留歷史。
- **P1 核對時閱讀**：[closure report](closure-report.md)、[metadata](closure.json)、[source→main correspondence](closure/requirement-scenario-correspondence.json)。
- **P2 需要時再讀**：原planning evidence及歷史停止記錄；不重新Apply。

Implemented and verified through archived child changes; parent tasks were not directly executed.

母案為規劃與產品契約來源，實作及驗收已由三份封存子案分階段承接完成；母案原tasks未直接執行，因此保留原checkbox作歷史紀錄。

38/38是承接disposition，不是母案直接執行38/38。

| 母案task | Closure disposition | 承接子案task／evidence | 限定及證據 | 剩餘產品缺口 |
|---|---|---|---|---|
| 1.1 基線／B1/B2 projections | 承接完成 | C2 1.1／5.1–5.2；C3 1.1–1.3 | Legacy、isolated full-canonical、actual mixed三層分開；保留原輸入及typed證據，不以513替正式277。 | 無 |
| 1.2 三案拆分及Stage gates | 承接完成 | C1／C2／C3 proposal、tasks及三案archive | Stage A→B–D→E–F／activation依賴已完成；不是僅建立三個名稱。 | 無 |
| 2.1 Frozen scope records／carriers | 承接完成 | C1 1.1–1.2／4.1 | 實際records在`corner_brace_scope.py`，不是母案預估單一visible_support檔；私有不可變及無persistent schema契約不變。 | 無 |
| 2.2 Leaf／style／transform producer | 承接完成 | C1 2.1–2.3／7.1 | Nested BYLAYER／BYBLOCK／有效visibility、lineage及OCS/WCS；raw geometry不重變換。 | 無 |
| 2.3 Workflow elevation／authority context | 承接完成 | C1 3.1–3.3 | 一個實際staged convert接點供間接入口；None／同value／drawing Z不作proof，人工／pending／excluded保護。 | 無 |
| 2.4 Group guard／legacy isolation | 承接完成 | C1 4.2／5.1–6.2；C3 5.1 | C1時全部legacy；只有C3 E/F通過才接actual proof route，fallback core calls持續0。 | 無 |
| 2.5 Stage A review與原輸出 | 承接完成 | C1 7.2–8.3及implementation verification | 6 requirements／22 scenarios、五檔完整exact及67/82 census；不把safe數作KPI。 | 無 |
| 3.1 Exact binary64 geometry key | 承接完成 | C2 1.2／2.2／5.3 | 原向／signed-zero raw bits保存，near-collinear不合併；legacy float行為不全域改寫。 | 無 |
| 3.2 Closed interval union | 承接完成 | C2 2.1–2.2 | Duplicate／reverse／covered／overlap／adjacent；任意正gap及nonfinite／退化負例。 | 無 |
| 3.3 Atomic coverage到全部raw | 承接完成 | C2 2.3／4.2；C3 2.1–2.3 | 每個finite part追回全部真實raw coverage；hidden endpoints僅trace，無carrier authority擴張。 | 無 |
| 3.4 Immutable operation/root lifetime | 承接完成 | C2 2.4／6.1／6.4；C3 2.3 | 不跨root／operation、無persistent bundle；protected trace-only不升級proved。 | 無 |
| 3.5 Stage B review | 承接完成 | C2 2.5及B evidence | Focused scope／gap／provenance矩陣通過後才進C；原failures保留。 | 無 |
| 4.1 Continuous100mm seed | 承接完成 | C2 3.1／5.3 | 600與8×75、100等號、graph split50、短selected加入已成立方向；不加body gate。 | 無 |
| 4.2 Selected-only frame／weighting | 承接完成 | C2 3.2–3.3 | 最長exact squared-length代表、exact tie、同frame、offset15／width290；390方向oracle校正未改其他expected。 | 無 |
| 4.3 全pairs／既有hard gates | 承接完成 | C2 3.5／5.1–5.2；C3 1.3／4.3 | 149 roots／1,411 tracks／10,071 pairs、442 retained＋72理由逐筆；250/600等gates維持。 | 無 |
| 4.4 Relationship frame與selection隔離 | 承接完成 | C2 3.4；C3 5.2 | Station／coverage／gap同body frame，root projection不回寫；initial67-brace假唯一不得重現。 | 無 |
| 4.5 Stage C逐pair review | 承接完成 | C2 3.5／7.3、ranking focused review鏈 | 1,702 frames，390限root_track_directions；10筆selection inputs差異未改body集合／selection。 | 無 |
| 5.1 Finite terminal contacts | 承接完成 | C2 4.1 | T中段／端點／covered、兩rail finite cut、outside continuation保留；零plate不淘汰body。 | 無 |
| 5.2 Computation source／selected-ID trace | 承接完成 | C2 4.2–4.3／5.2 | 同carrier disjoint不假衝突，不同IDs真shared反證保留；不改ownership resolver／memo／LRU。 | 無 |
| 5.3 149-root ownership／三focus roots | 承接完成 | C2 4.4／5.2；C3 4.3 | 完整149 physical proofs，178D／18AF／19D4保留31／15／25 competing、unproved及0 formal／relationship。 | 無 |
| 5.4 Stage D source→coverage review | 承接完成 | C2 4.4／7.3、physical namespace audit | 11,533 raw→6,430 pieces、966,635 references；15A5以可逆mapping修helper，不忽略provenance。 | 無 |
| 6.1 Physical payload／原signature consumers | 承接完成 | C3 2.1–2.2 | Physical identity與provenance validation分離，兩者均須通過；原人工record／數值不改。 | 無 |
| 6.2 Repair／11 templates／selection | 承接完成 | C3 2.2–2.4、Stage E第一部分 | 11真實subjects重跑、reference／adopted line exact；無mapping的T1／SYN／OTHER fixture仍拒絕。 | 無 |
| 6.3 Elevation bindings／104 records | 依核准限定承接完成 | C3 3.1 | 52 Y1A有當次raw／leaf／authority runtime transition；52歷史Y29只驗saved compatibility，無當次trace則保留value／record並review，不宣稱104 runtime。 | 無（核准限定保留） |
| 6.4 Replay／pending／exclusion／restore | 承接完成 | C3 2.3–2.4／3.4／5.3 | 唯一mapping才重播，missing／ambiguous不猜配、失敗automatic calls0；錯subject不清pending，restore本身不洗active。 | 無 |
| 6.5 Confirmation／Resume guard | 承接完成 | C3 3.2–3.4／5.3 | 完整工程signature重驗、stale cache拒絕、fingerprint gate先行；operation view/token不進serializer或長期state。 | 無 |
| 6.6 Stage E完整coverage review | 依核准限定承接完成 | C3 3.5／6.2及最終verification | 10＋7／104／11逐項有證據，但104分層如6.3；9 Tcl＋1 class setup／2 methods未執行均保留，不能稱GUI全驗。 | 無（核准限定保留） |
| 7.1 Formal duplicate與候選consolidation | 依核准限定承接完成 | C3 4.1／5.4／6.1 | Canonical保留非等價body；fallback僅不生成有structured證明的候選warning，既有legacy geometry／body selection及evidence不改，不套canonical合併。 | 無（核准限定保留） |
| 7.2 Debug structured projection | 承接完成 | C3 4.2 | 既有debug出口投影，不以debug字串作formal truth，不新增persistent registry／serializer欄位；真duplicate保留。 | 無 |
| 7.3 B2全文diagnostic expected | 承接完成 | C3 4.3、isolated oracle及final oracle15 pass | Full-canonical 514 raw→513 structured／60／60／290，87＋122＋81逐工程subject；213是debug events，不是正式diagnostic數。正式mixed另驗。 | 無 |
| 7.4 E/F聯合review後才允許接線 | 承接完成 | C3 4.4及獲准的5.x | E/F及portable oracle通過時正式calls仍0；其後才依當次scope啟用，不拿歷史149強制proved。 | 無 |
| 7.5 Scope-gated atomic activation | 承接完成 | C3 5.1–5.4 | Proved active auto-only才canonical，protected／unknown整root legacy；core correctness failure停止staged採用，不以成功fallback掩蓋。 | 無 |
| 8.1 Y05與正式controls | 依核准限定承接完成 | C3 5.4／6.1、最終07 controls | 改用4份controls；新版Y29固定hash、重建legacy before；Y29_test正式排除。Y05 actual67/82、60／277／60／290，不能硬套513。 | 無（核准限定保留） |
| 8.2 Final regression及boundaries | 承接完成 | C3 6.2／7.3；C2 boundary修正鏈 | 最終993 pass、0 failure/error；22個C2 boundary controls及不可變probes保留，沒有刪assertion／放寬golden。 | 無 |
| 8.3 正常wall-time／成本透明 | 依核准限定承接完成 | C3 6.3–6.4、accepted-performance-review | 48筆正式paired＋舊32／partial、ABBA／BAAB／長尾／timer controls全保留；使用者明確接受Y29＋1.11s、Y1A＋1.88s，非普遍加速。 | 無（核准限定保留） |
| 8.4 正式Domain／Workflow／Architecture文件 | 承接完成 | C3 7.1、main sync與archive history | 已驗truth更新三份docs；scope/core Purpose按gated現況校正，未改Domain／Solver程式或schema。 | 無 |
| 8.5 Scope／strict／implementation verification | 承接完成 | C3 7.2–7.3及archive consistency | 原完整verification通過；本輪另查母案文件，嚴格區分strict PASS與舊delta不可直接archive同步。 | 無 |
| 8.6 最終report／review／不自動交易 | 承接完成 | C3 6.4／7.3、後續明確archive授權 | Final review後才封存C3，無真實Project adopt／commit；母案仍未封存，不把C3授權挪用於母案。 | 無 |

### 五項核准限定

1. **6.3**：52筆Y1A operation-local runtime transition＋52筆歷史Y29 saved-state compatibility；不宣稱104筆全runtime。原record/value/status/legacy trace保留，缺當次trace要求review。
2. **6.6**：10＋7 fixtures、104 records、11 templates均有承接證據；保留9 Tcl method skips、1 class setup skip及2個未執行methods，不宣稱GUI全驗。
3. **7.1**：Canonical保留全部非等價hypotheses；legacy fallback只在structured證明下不生成candidate-consolidation user warning，原geometry/RailTracks/body pool/width/selection/terminal/ownership/relationship/BODY_UNRESOLVED保持，不作canonical body合併。
4. **8.1**：正式controls只有新版Y29第一層、Y1A簡化、Y05第一層與第三層。新版Y29 SHA256為1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63。Y29_test正式排除，不恢復／替代／測試，不列missing或skip。
5. **8.3**：Performance measurement and review completed; accepted with documented runtime cost. Y29約+1.11s、Y1A約+1.88s、兩份Y05接近持平；不宣稱普遍加速，不以segments減量推wall-time。使用者明確接受成本以維持exact geometry、完整provenance與人工資料安全。

### 三份承接子案／證據入口

- C1：[2026-11-19-prepare-corner-brace-normalization-scope-proof](../2026-11-19-prepare-corner-brace-normalization-scope-proof/implementation-verification.md)，21/21 tasks；tree SHA256：11858b4040d1605cd3fb84a054e75d7aa97ca5540bd51510e4856f2166ce967e。
- C2：[2026-11-19-build-corner-brace-canonical-finite-support-core](../2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-verification.md)，26/26 tasks；tree SHA256：74c3b0eebc9207a1e6791d7a3b65f6e90d367df1691f36774aa59b3dbc395e46。
- C3：[2026-11-23-integrate-corner-brace-visible-support-review-compatibility](../2026-11-23-integrate-corner-brace-visible-support-review-compatibility/implementation-verification.md)，27/27 tasks；tree SHA256：6eccd3e64f6dc2ed633cf7d9c02224371c839c171a24237fae736c4a7f179903。

Main-spec synchronization already completed through archived child changes; parent delta synchronization intentionally skipped.

完整原tasks文件bytes保存於[closure/original-tasks.md](closure/original-tasks.md)，SHA256：4c24a7aadefdbd81a2a37eb3bf601d5c9896d1bc984eced3f7592cddf2d1679f。本區僅追加至完整原bytes之後；原38項task文字、0/38checkbox及歷史註記不改。移入archive前後的增補版tasks.md亦須byte-exact。
