## 閱讀導航

- **P0 現在必讀**：proposal 快速摘要／不變事項、design D1/D2/D4；只 review Change 3，不重新設計 core。
- **P1 實作前閱讀**：下表對應 task group；`V/S/C/O` 縮寫同 design 決策對照。
- **P2 需要時再讀**：planning-evidence 的完整 corpus／oracle／raw logs；B–D 已通過證據與母 change 歷史可先跳過。

## 最終狀態（2026-11-23）：27/27；accepted with documented runtime cost，未archive

**Performance measurement and review completed; accepted with documented runtime cost.** 使用者明確接受Y29 median 7.367→8.477秒（約+1.11秒）、Y1A 5.140→7.022秒（約+1.88秒），Y05第一層13.500→13.427及第三層136.193→135.896秒接近持平。這不是普遍加速或performance無退步；舊未通過gate與全部48／32筆樣本原檔保留。未擴大producer→consumer lifecycle重構。

本次新跑final regression為993 pass、0 failure/error（consumer929＋core49＋oracle15）；9 Tcl method skips、1 class setup skip及2個未執行methods分列。四檔新跑legacy/mixed完整World／Review／debug逐欄位exact符合核准reference。實際canonical/fallback為40/2、26/0、4/93、67/82；corecalls40／26／4／67，fallback逐root皆0。Y05第三層正式為60 CornerBrace／277 body evidence／60 assessments／290 diagnostics；隔離full-canonical 513／290／213只作oracle，不套到正式mixed。新版Y29使用固定1298b84c…e63完整新版輸入，Y29_test正式排除。

本輪未改production或tests；只更新三份正式文件及本change收尾artifacts。C1 scope／authority與C2幾何／ownership政策不變，core有先前授權私有reuse實作diff，不能宣稱byte不變。原manual／value、pending/excluded、高程、confirmation、fingerprint及Resume安全通過；無新schema／serializer欄位或persistent alias/cache。完整性與GUI限制另列。已具備進入archive流程的條件，仍停止等待final review，不自動archive／sync main specs或操作真實Project。

單一最新證據入口：[最終報告](../../../tmp/corner_brace_change3_accepted_cost_final_20261123/report.md)。Scope、11 requirements／64 scenarios、strict、implementation verification及archive prerequisite均在同目錄；本輪開始前全部artifacts與三份docs原bytes保存在artifacts-and-docs-before。以下舊狀態及planning流程是各日期歷史，不能取代本段最新驗收。

## 2026-11-23 review前驗收：22/27；局部 exact reuse 通過 correctness，performance acceptance 仍停止

依使用者授權完成五組局部成本修正：root-local exact support projection、共同 root provenance facts、consumer projection reuse、原 immutable scalar getter reuse、canonical diagnostic 副本未消費 boundary output 的省略。沒有更改 C1 scope／authority、C2 union／ranking／seed／D3／terminal／ownership 政策；core module 有私有實作 diff，不能宣稱檔案 byte 不變。無 schema、global／persistent／cross-root cache 或 serializer 欄位。

同一 source snapshot（450c78a4624cb0694ac0ced14dd1b7ba2ca641176b24cd42264fdb3fc91e9c9a）實跑 993 pass、0 failure/error；9 Tcl method skips，另1 class setup skip及2個未執行 methods。14個已退役原始輸入 cases 是不適用，Y29_test 不恢復／替代／測試。四檔完整 World／Review／debug，以及 48 筆正常樣本，都逐欄位 exact 符合原核准 mode-specific reference，未改 golden。實際 mixed canonical calls 為40／26／4／67，fallback 各 root 仍0；不是把 Change 2 的「正式 calls=0」沿用到已 activation 的 Change 3。

四檔各六組、全部48筆與舊32筆保留。Median before→after：Y29 7.367→8.477秒（1/6較快）；Y1A 5.140→7.022秒（0/6）；Y05第一層13.500→13.427秒（3/6）；第三層136.193→135.896秒（4/6）。Y1A有穩定額外成本，不能以Y05接近結果抵銷或自行視為合理通過。6.3–7.3維持未完成，正式 docs 未更新，未 archive。唯一待review是是否接受此 exact 契約的實測 runtime 成本；未證明必須重寫整條 pipeline。

單一證據入口：[本輪完整歸因與48樣本](../../../tmp/corner_brace_change3_performance_round5_20261123/report.md)；逐段成本／每root-fragment-pair-body分母見11-stage-attribution.csv；完整性、環境限制與五項未完成task見12／17 JSON。以下原文均為當時歷史，不能取代本段最新狀態。

## 實作前閱讀

| Task group | Proposal | Design | Spec |
|---|---|---|---|
| 1 固定入口與 references | 現況／不變事項 | D1/D5/D6 | V R1、C R9 |
| 2 Stage E target／replay | What Changes 人工續接 | D2 | V R6 |
| 3 Stage E 高程／confirmation／Resume | 不變事項 | D3 | V R6、S R6、C R8 |
| 4 Stage F diagnostics | What Changes 診斷 | D4 | V R7、O 完整候選 |
| 5 正式分流／mixed correctness | 主要流程4–5 | D1/D5 | V R1–R7、S R6、C R8 |
| 6 Regression／performance | Impact／不變事項 | D5/D6 | V R8、C R9 |
| 7 收尾與review | Out of Scope／Impact | Architecture Alignment／D6 | 全部 delta |

**歷史驗收（2026-11-22）：22/27；correctness通過，performance gate停止。** 四份同輸入完整controls／52個Y1A完整formal records及v4 regression通過：core49、oracle15、consumer899，合計963 pass、0 failure/error；9 Tcl method skips、1 class setup skip及2個未執行methods另列。四檔各4組、共32個fresh-process配對樣本全部保留；Y29呈可重現退步，依Task6.3停止完成宣告等待review，不改core／加cache補KPI。正式docs未更新，6.3–7.3未勾選，未archive。最新證據入口 [Tasks 6–7繼續驗收](../../../tmp/corner_brace_change3_restore_acceptance_20261121/report.md)。

**已接受的Stage5歷史（2026-11-20）：20/27；tasks 5.1–5.4 通過。** 當次149 roots為67 canonical／82 legacy，67次正式core呼叫、fallback全0；完整World／Review／debug與同輸入legacy before exact一致，60／277／60／290保持。67 canonical roots均未形成body，不代表已取得Y05效能收益。完整證據集中 `tmp/corner_brace_route_activation_20261120/report.md`。未進tasks6–7、其他三份standalone controls after、performance或archive；無新產品／schema決策，停止等待review。

<details>
<summary>歷史 Task 3.1 trace-input 停止點（已由使用者分組驗收決策解除）</summary>

**當輪進度（2026-11-20）：7/27；Task3.1 runtime trace驗收輸入待review。** Task3.1本輪完成104筆before與exact physical-support／明確relationship對照，104筆皆唯一；這不是operation-local runtime transition通過。104筆分屬52筆歷史Y29_test saved corpus與52筆Y1A；既有portable corpus沒有當次typed raw／leaf／transform／authority view或live token，歷史scope decision摘要亦不能充當當次proof。Y1A可由現有正式輸入產生當次trace；52筆歷史Y29_test在正式DXF已排除且不得從saved geometry重建raw identity的界線下，尚無已核實可用的完整runtime trace輸入，不能猜造fixture或把Planning104/104當runtime證明。因此在production接線前停止，Task3.1未勾選、進度仍7/27；未進3.2／F／activation。這是驗收provenance輸入缺口，不是已證明saved target不唯一或需要schema migration；不重開B1/B2、不更改排除或產品政策。下一步需review這52筆的完整可用trace證據來源／驗收範圍，不能自行恢復、替代或測試Y29_test DXF。完整逐筆證據入口 `tmp/corner_brace_stage_E_elevation_owner_20261120/report.md`。

</details>

前置依賴統一為 `openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core/`；[最終驗收](../archive/2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-verification.md)、26/26 tasks、boundary／剩餘regression／五檔after／exact-equivalence／正式calls=0與封存hash鏈已於2026-11-20唯讀核對，完整索引在 `tmp/corner_brace_change3_prerequisite_review_20261120/prerequisite-verification.json`。前置核對本身不代表下列任務完成；勾選依本次 Apply 的逐項證據。

## 1. 固定最新基線與不可變 references

- [x] 1.1 位置：本 change Apply evidence／既有五檔 reference、`openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core/`；驗：沿2026-11-20 prerequisite-verification索引重核當次dirty baseline、Change 1／2實際archive／portable fixtures／149-root proof／ranking390校正 hashes與完整Change2最終驗收，不以StageD取代boundary／regression／五檔after／serializer／26/26／archive檢查；逐 source snapshot確認當前實際67 proved／82 fallback與全部正式calls=0，保留60／277／60／454 legacy reference；不將歷史0/149或全canonical513/290冒充現況。停：前置證據hash不符／正式caller已變；回復：停止Apply，保留raw，不改前置artifacts。（D1/D5/D6；V R1、C R9）
- [x] 1.2 位置：`tests` 相鄰 fixture／本 change evidence；驗：將核准B1的10＋7 fixtures、104 elevation records／11 template subjects及B2全文expected轉成可分發fixtures，保留來源hash、去除本機path／tmp／pickle依賴，載入只用portable檔；既有Change 2 oracle／assertions不改。停：遺失原record／值／coverage、需要修改原oracle；回復：移除本次新fixture，不覆寫historical evidence。（D2–D5；V R6/R7、C R9）
- [x] 1.3 位置：`tests/test_corner_brace_canonical_core.py`、`test_corner_brace_physical_proof.py` 及本 change gate report；驗：既有B–D focused／portable consumer回歸、10,071 pairs／442＋72／1,702 frames與149-root完整proof鏈保持，390 ranking allowlist只在已封存校正證據；正式call spies仍0。停：新pair／frame／coverage／engineeringgate差異；回復：停止E，不改core／oracle或使用fallback掩蓋。（D1/D5；V R2–R5、C R9）

## 2. Stage E：Physical target 與原人工 consumer

- [x] 2.1 位置：`corner_brace_recognition.py`／`recognition.py` 的私有 consumer projection；驗：同scope exact selected-support／role／finite coverage payload在duplicate／reverse／covered／adjacent／entityorder變形下同target，異root／authority／role／finiteextent不同，原signedzero bits／handle／segment／Block trace保留；canonical core／rootselection evidence不改。停：computedID當authority、rounding／hash-only相等、unselected影響frame；回復：撤新投影，原core不動。（D2；V R1/R5/R6）
- [x] 2.2 位置：`corner_brace_repair.repair_subject_key/repair_subject_signature/reconstruct_saved_template_candidate/reconstruct_legacy_adopted_candidate`；驗：相鄰repair tests及11 templates逐subject唯一、原adopted line exact、明確body/Waler/Strut selection不rerank；純automatic不依repair。停：猜配／原record或template選擇改變；回復：撤consumer接點，保留原payload／人工target。（D2；V R6）
- [x] 2.3 前置：依D2補充先完成trace-only producer／單次private handoff focused gate，protected仍非proved且bundle拒絕、正式canonical calls=0、正常／失敗清空及token失效、無result／serializer／cache／長期state洩漏。位置：`source_exclusion` replay／pending resolution及既有repair consumer；驗：10基礎fixtures相關cases逐record／值／relationships，body-selection仍需完整saved/current body唯一mapping；reference-template依原manual subject/reference/targets/line/local values及當次raw/leaf/authority trace唯一重建，不要求不存在的saved body/signature，不能從payload發明raw。1→1暫時mapping僅operation-local，多→1、1→多、unmapped均保留原record與數值、pending／requires-review並阻擋受影響automatic採用／完成；新operation唯一template replay才可解除其pending，restore本身不解決pending；無新withdraw／UI／API。停：nearest／first-match／ordinal、權限/schema/工程語意風險；private helper/fixture/dispatch錯誤保留首次log後最小修正並完整Stage重驗，不改expected。回復：丟staged candidate，live Review／Project不變。（D2/D6；V R6）
- [x] 2.4 位置：Stage E identity evidence／repair／source-exclusion相鄰tests；驗：現有清除／明確重新指定、source exclusion／restore、protected legacy與physical target trace全部正負cases，沒有runtime alias registry或signature污染selection；交付E第一部分diff／fixtures。停：需新schema／payload真實缺欄位／人工權限風險；回復：停止mapping，保存缺欄位證據供migration review，不workaround。（D2/D6；V R6）

## 3. Stage E：高程、confirmation 與 Resume

- [x] 3.1 位置：Importer／staged `source_elevation_bindings` producer、`member_elevations.elevation_identity/MemberElevations.reconcile` 的CornerBrace接點；驗：52筆Y1A依現行正式DXF取得當次raw／leaf／transform／authority／atomic trace，逐筆runtime唯一formal owner／physical support／明確relationship／原value／status／legacytrace；52筆歷史Y29只驗saved-state唯一body/member／physical／relationship與原assignment完整，不恢復、替代或測試已排除DXF、不宣稱104runtime。Alias經既有result欄位存活於reconcile，缺當次proof或非唯一不猜配、不pop／disabled／遺失，阻擋受影響automatic與完成；其他roles不變。局部helper／fixture／接線問題保留首次log、自行最小修正及重跑完整gate，不按輪數停止；真正政策／schema／人工權限問題才停。回復：丟stagedresult，原高程record保留待review。（D3；V R6）
- [x] 3.2 位置：`review_confirmation` CornerBrace payload／signature consumer；驗：confirmation tests驗physicaltarget同仍按完整geometry／高程／relationships／工程problem簽章重驗，display-only既有處理不變，原record不被automatic重寫。停：key相同就錯繼承確認或忽略工程事實；回復：撤相容接點，保留原確認與原state待重驗。（D3；V R6）
- [x] 3.3 位置：`review_workflow._valid_initial_world_result/_recognize_staged` 與必要 `models.DXFImportResult` 私有runtimeguard；驗：7 cached fixtures及active↔protected／source/elevation/context變動、無marker／policy/tolerances不符均拒絕stale cache並隔離rebuild/replay，missingproof不授權；guard／bundle／mapping不出現在debug／Review／Project serializer。停：stalecache接受／persistentfield／flag或livecontext洩漏；回復：拒絕cache、撤新guard接線，savedstate不清除。（D3；V R6、S R6、C R8）
- [x] 3.4 位置：source-exclusion／workflow／recovery既有交易；驗：paused manual Review→serializer→disk/cached Resume、pending/excluded／restore不洗active，原1375mm／record／reference保留，changedfingerprint仍過原recoverygate，Completed Project Open／Save不重辨識；正式route仍legacy、canonicalcalls=0。停：人工state丟失／fingerprint繞過／真實Project副作用；回復：丟隔離result，保留原source及Reviewpayload。（D3/D6；V R6、C R8）
- [x] 3.5 位置：Stage E完整evidence／diff review；驗：10＋7／104／11逐項coverage、headless結果／實際GUI環境skip揭露、原serializer結構與數值不變，無migration直接證據時保持限定結論；E通過才進F。停：任一identity/elevation/confirmation/Resume correctness或authority failure；回復：停止F，撤本change未採用E接線組，不改B1核准政策。（D2/D3/D6；V R6）

## 4. Stage F：正式 diagnostic producer

- [x] 4.1 位置：`recognition._corner_brace_candidates_from_group/_deduplicate_candidates`；驗：occluded／ownership tests分支驗收；canonical保留全部非等價未解body／競爭證據並隔離generic mutation，fallback只以既有structured evidence證明「正式工程duplicate／非正式unresolved candidate consolidation」來決定user-facing duplicate warning emission；fallback原geometry／fragments／RailTracks／body hypotheses／原body evidence／width／handles／boundaries／selection／terminal／ownership／relationships完整不變，不用canonical physical identity合併，不刪BODY_UNRESOLVED／競爭／ownership evidence，不搬root／owner。停：上述任一fallback欄位改變、真duplicate消失，或structured證據不足；不足時保留原工程證據與原warning並停止producer驗收，不按code／root／handles名單刪除。回復：撤Fproducerdiff，原legacybody及state不改。（D4；V R7、O 完整候選）
- [x] 4.2 位置：`Importer._finalize_debug`／現有`EntityDebugInfo.detail`與debug出口；驗：operation-local structured events有限投影可追sources，正式ReviewItems／messages不解析debug字串、不新增persistentregistry／serializerfield、不輸出bundle／scope，debug觀察不污染候選。停：observer影響工程結果或需改UI二次過濾；回復：撤debug投影，不以丟trace換通過。（D4；V R5/R7、C R8）
- [x] 4.3 位置：隔離完整canonical branch fixture／本change expected證據；驗：逐149root、10,071pair、442＋72、514raw→513structured、60formal／60relations與290diagnostics的每geometry／width／terminal／ownership／physicaltarget／owner／handles／severity／全文／順序；178D/18AF/19D4保留31/15/25、unproved、0formal/relationship，真other-roleduplicates保留；不只驗count。停：任何未核准工程expected差異、warning搬owner或golden需放寬；回復：停止activation，保留diff，不覆寫oracle。（D4/D5；V R7、C R9）
- [x] 4.4 位置：E/F gate report／productioncallgraph檢查；驗：E所有consumer、F全文expected、immutablecoreproof全部通過，正式canonicalcalls仍0，normalization與diagnostic政策未擴張；交付Fdiff與接線前review。停：任一gate未過／core或scopepolicy被改；回復：維持legacy正式route，撤本changeF接點，不用fallback掩蓋問題。（D1/D4/D6；V R1/R6/R7、C R8）

## 5. E/F 通過後才接正式 route

- [x] 5.1 位置：`Importer.convert`→recognition私有consumer；驗：既有當次decision消費、proved active auto-only正向corecalls，protected/pending/excluded/unknown/missing/nonunique／unsupported整rootlegacy且該rootcorecalls=0，無context正式CLI亦legacy；不改scopeproducer／authority、無flag。停：局部proof升級／混root／normalunsupported之外錯誤被吞；回復：撤本change正式route組，保留原legacy輸入。（D1；V R1–R5、S R6、C R8）
- [x] 5.2 位置：selected-body view→`_refine_corner_brace_axis_intersections`／既有relationshipassessment接點；驗：同一bodyframe測station／coverage／gap／width，所有active finite Waler/Strut identities分開，rootselection不回寫，有限sourceID→atom→rawtrace完整；terminaloutsidecontinuation及true/false sharedsupport不變。停：重列rails／新winner／hardgate翻轉／ownership反證遺失；回復：停止並撤adapter／route，不修改resolver/memo/LRU。（D1/D5；V R3–R6、O 完整候選）
- [x] 5.3 位置：Workflow recognize／exclusion／restore／Resume實際入口tests；驗：當前authoritycontext兩方向變化重驗、corefault不能被metadata容錯catch掩蓋、stagedfailure不改liveReview／Project／revision／manual/高程，部分成功root不先提交。停：broadexcept成功fallback／原子性破壞；回復：丟stagedcandidate並撤activation組，原state不清除。（D1/D3/D6；V R6、S R6、C R8）
- [x] 5.4 位置：Y05第三層正式mixed-route evidence；驗：149roots逐rootactualproof／route／reason／calls及completeafterpayload，proved對已驗canonicalprojection；fallback逐欄位exact比原legacygeometry／fragments／RailTracks／body hypotheses／原body evidence／width／handles／boundaries／selection／terminal／ownership／relationships／競爭證據，只有具既有structured證明的候選duplicate warning emission可不同，其餘工程diagnostics全文／owner／handles／相對順序及BODY_UNRESOLVED不變，不canonical identity合併／不搬root或owner；逐warning附完整分類依據，證據不足保留原證據及原warning並停止producer驗收，不按code／root／handles刪除；67/82只驗當前同輸入snapshot，不runtimehardcode，不預填513/290；交付正式expected供review，不覆寫舊reference。停：任何fallback body欄位差異、無證明warning差異或借oracle偽造資格；回復：停後續controls/performance，保留rawdiff、撤正式接線。（D5/D6；V R1/R6/R7、C R9）

## 6. Controls、regression 與最後 performance

- [x] 6.1 位置：四份正式`assets/sample_dxf/`完整workflow驗收；驗：Y29第一層（目前使用者修改後版本）／Y1A簡化／Y05第一層及第三層使用正式layerroles／逐構件設計v2，Y29_test正式排除、不測試；Y29第一層重建現版legacybefore，不沿用歷史output hash／payload expected，before／mixedafter必須同一DXF SHA256，再次變動才觸發input-integrity gate；保留最新legacybefore與mixedafter全欄位projection，逐geometry／provenance／ownership／relationships／ambiguity／diagnostics／ordering／sourcebinary64核對；fallback的原fragments／RailTracks／body hypotheses／原body evidence／width／handles／boundaries／selection／terminal／ownership／relationships與競爭證據逐欄位exact不變，不canonical physical identity合併、不刪BODY_UNRESOLVED；逐warning只容許structured已證明的非正式候選consolidation不生成duplicate warning，剩餘工程diagnostics全文／owner／handles／相對順序保留，不搬root或owner、不按code／root／handles名單刪除；缺structured證明保留原證據與原warning並停止producer驗收，不將canonical允許差異擴至fallback，otherroles另驗不變。停：fallback任一geometry／body／工程欄位變動、缺證明warning變化或其他未核准差異；回復：停止並保留完整before/after，撤activation組。（D5；V R1–R7）
- [x] 6.2 位置：canonical core／geometry／terminal／physicalproof／occluded／endplate／junctionreuse／OCS-WCS／repair／sourceexclusion／elevation／confirmation／Workflow／Resume／ReviewItems／Project及Reviewserializer／moduleboundary suites；驗：focused後相鄰regression全通過，portablefixtures無tmp／pickle依賴，保留並揭露實際TclGUI skip，不刪assertion、不改歷史evidence。停：任何新增regression或architecturecoverage下降；回復：保留原log及失敗差異，停performance，撤本change相關組。（D5/D6；全部delta）
- [x] 6.3 位置：獨立performanceevidence，不能改product以便量測；驗：correctness全部通過後S-BEAM／完整recognize至少3組平衡before/after、全部walltime／pairedsamples／process/GC／observer條件，排除read/Tk/Canvas，揭露normalization/provenance與segments/tracks/bodies/graph/contours/anchoring/ownership成本；無硬百分比、不用cumulative相加。停：可重現退步或correctness gate失效；回復：停成功宣告供review，不加其他cache／cap／timeout補KPI。（D5；V R8）
**2026-11-23 Task 6.3 review decision：Performance measurement and review completed; accepted with documented runtime cost.** 使用者明確接受新版Y29 median約+1.11秒、Y1A約+1.88秒，Y05兩檔接近持平；不宣稱普遍加速或performance無退步。完整48筆、舊32筆、長尾與timer controls保留，未改exact／provenance／人工安全契約。先前performance gate未通過的原文是歷史，依本次review解除其成本取捨阻擋；6.4／7.1–7.3仍須本輪final gates完成才勾選。單一入口：`tmp/corner_brace_change3_accepted_cost_final_20261123/accepted-performance-review.json`，最終report另列。

- [x] 6.4 位置：本change correctness／performance report；驗：三種references及fullcanonical／actualmixed／controls分開、收益與fallback覆蓋限制如實呈現，perrootroutecalls可核對，沒有把segments減少等同加速；review所有未解差異／skip。停：證據不足卻宣稱通過或需新policy；回復：保留未完成狀態等待review，不自動archive。（D5/D6；V R8、C R9）

## 7. 文件、scope 與implementation verification

- [x] 7.1 位置：僅在未來實作驗收後更新`docs/DOMAIN.md` §4.9、`WORKFLOW.md`人工續接／Resume、`ARCHITECTURE.md` evidence consumer與runtimeguard段；驗：只記已成立continuousseed／uniqueweightedcommonframe與既有owner／transaction契約，不改Solver/Domain程式。Scope/coremainPurpose在未來授權sync時按實際gated狀態最小校正，非本輪寫入main；停：未驗證truth提前成立／擴schema／新framework；回復：撤未成立文字，原歷史與已archiveartifacts保留。（Architecture Alignment／D6；V R1/R6、S R6、C R8）
- [x] 7.2 位置：本change scope／diff／serialization review；驗：無Change1producer／authority或B–Dcorepolicydiff，無schema／persistentfield／cache／UI／publicAPI／rootallowlist／golden放寬／歷史probe變動，既有Project/Reviewpayload結構與manual/value／trace保留；前置archives／main specs於實作期間不被順改。停：超界diff或不明資料變動；回復：只撤本change超界diff，不重設原dirtytree。（D6；全部delta）
- [x] 7.3 位置：strictvalidation、OpenSpecimplementationverification與最後report；驗：逐requirements/scenarios／tasks／E/F／接線／mixedcorrectness／performance／skip完整核對，strict不取代產品證明；完成後停止等待review，無真實Projectadopt/commit、無自動archive。停：任一未完成gate／未說明差異／新產品決策；回復：保持未完成tasks及raw證據，撤必要接線組而不清原人工state。（D6；全部delta）


## 2026-11-21 Tasks 6–7 驗收停止（20/27）

最新入口：[停止報告](../../../tmp/corner_brace_change3_final_acceptance_20261121/report.md)。四份同輸入 controls 已產生 actual route／core／fallback／完整結果；pure B–D core 49/49 pass。完整 regression 尚未通過：public Workflow synthetic exclusion→restore 的既有0mm elevation record由active變dormant且保存binding消失；正式-3000mm人工record與數值保留，仍不能把差異當ID namespace忽略或放寬expected。Resume完整proof與isolated canonical oracle consumer helper另有未解failures。consumer suite在stop gate中止，未完成methods不算pass/skip。6.1–7.3均維持未完成；未跑performance、未改三份正式docs、production/core/oracle/DXF未變，無archive readiness。此狀態不撤銷已review的5.1–5.4，但不得引用前次subset green作本輪最終驗收。
