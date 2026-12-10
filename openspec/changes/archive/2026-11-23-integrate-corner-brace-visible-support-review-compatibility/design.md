## 閱讀導航

- **P0 現在必讀**：D1 分流與 gate、D2 人工身分續接、D4 診斷；對應 proposal 不變事項與 spec R6/R7。
- **P1 實作前閱讀**：Stage E 讀 D2/D3、Stage F 讀 D4、activation／驗收讀 D1/D5/D6 及 tasks 對應 group。
- **P2 需要時再讀**：planning-evidence 的原始 snapshots／完整 proof。B–D 已驗演算法、ranking census 與舊失敗 logs 可先跳過，不重做一般 geometry 調查。

## 最終狀態（2026-11-23）：27/27；accepted with documented runtime cost，未archive

**Performance measurement and review completed; accepted with documented runtime cost.** 使用者明確接受Y29 median 7.367→8.477秒（約+1.11秒）、Y1A 5.140→7.022秒（約+1.88秒），Y05第一層13.500→13.427及第三層136.193→135.896秒接近持平。這不是普遍加速或performance無退步；舊未通過gate與全部48／32筆樣本原檔保留。未擴大producer→consumer lifecycle重構。

本次新跑final regression為993 pass、0 failure/error（consumer929＋core49＋oracle15）；9 Tcl method skips、1 class setup skip及2個未執行methods分列。四檔新跑legacy/mixed完整World／Review／debug逐欄位exact符合核准reference。實際canonical/fallback為40/2、26/0、4/93、67/82；corecalls40／26／4／67，fallback逐root皆0。Y05第三層正式為60 CornerBrace／277 body evidence／60 assessments／290 diagnostics；隔離full-canonical 513／290／213只作oracle，不套到正式mixed。新版Y29使用固定1298b84c…e63完整新版輸入，Y29_test正式排除。

本輪未改production或tests；只更新三份正式文件及本change收尾artifacts。C1 scope／authority與C2幾何／ownership政策不變，core有先前授權私有reuse實作diff，不能宣稱byte不變。原manual／value、pending/excluded、高程、confirmation、fingerprint及Resume安全通過；無新schema／serializer欄位或persistent alias/cache。完整性與GUI限制另列。已具備進入archive流程的條件，仍停止等待final review，不自動archive／sync main specs或操作真實Project。

單一最新證據入口：[最終報告](../../../tmp/corner_brace_change3_accepted_cost_final_20261123/report.md)。Scope、11 requirements／64 scenarios、strict、implementation verification及archive prerequisite均在同目錄；本輪開始前全部artifacts與三份docs原bytes保存在artifacts-and-docs-before。以下舊狀態及planning流程是各日期歷史，不能取代本段最新驗收。

## 歷史狀態：Tasks 5.1–5.4 通過，停止等待 review

**歷史驗收（2026-11-22）：22/27；correctness通過，performance gate停止。** 四份同輸入完整controls／52個Y1A完整formal records及v4 regression通過：core49、oracle15、consumer899，合計963 pass、0 failure/error；9 Tcl method skips、1 class setup skip及2個未執行methods另列。四檔各4組、共32個fresh-process配對樣本全部保留；Y29呈可重現退步，依Task6.3停止完成宣告等待review，不改core／加cache補KPI。正式docs未更新，6.3–7.3未勾選，未archive。最新證據入口 [Tasks 6–7繼續驗收](../../../tmp/corner_brace_change3_restore_acceptance_20261121/report.md)。

**已接受的Stage5歷史（2026-11-20）：20/27；tasks 5.1–5.4 通過。** 當次149 roots為67 canonical／82 legacy，67次正式core呼叫、fallback全0；完整World／Review／debug與同輸入legacy before exact一致，60／277／60／290保持。67 canonical roots均未形成body，不代表已取得Y05效能收益。完整證據集中 `tmp/corner_brace_route_activation_20261120/report.md`。未進tasks6–7、其他三份standalone controls after、performance或archive；無新產品／schema決策，停止等待review。

<details>
<summary>歷史 trace-input 停止證據</summary>

## 歷史輸入與驗收狀態：Task3.1 before完成、runtime trace gate未完成

Task3.1本輪完成104筆before與exact physical-support／明確relationship對照，104筆皆唯一；這不是operation-local runtime transition通過。104筆分屬52筆歷史Y29_test saved corpus與52筆Y1A；既有portable corpus沒有當次typed raw／leaf／transform／authority view或live token，歷史scope decision摘要亦不能充當當次proof。Y1A可由現有正式輸入產生當次trace；52筆歷史Y29_test在正式DXF已排除且不得從saved geometry重建raw identity的界線下，尚無已核實可用的完整runtime trace輸入，不能猜造fixture或把Planning104/104當runtime證明。因此在production接線前停止，Task3.1未勾選、進度仍7/27；未進3.2／F／activation。這是驗收provenance輸入缺口，不是已證明saved target不唯一或需要schema migration；不重開B1/B2、不更改排除或產品政策。下一步需review這52筆的完整可用trace證據來源／驗收範圍，不能自行恢復、替代或測試Y29_test DXF。完整逐筆證據入口 `tmp/corner_brace_stage_E_elevation_owner_20261120/report.md`。

</details>

## 歷史Task2.4驗收狀態：Task2.4通過

本輪Task2.4完整通過，進度7/27；Task3.1可開始但依本輪界線未開始。188筆非目標diagnostics完整唯一對應，176原位／12僅A類移位，B/C/D=0；legacy初辨識derived rebuild與restore staged assignment既有排序不同，Apply前與current在同新版DXF逐操作exact一致。只修3個tests檔，以structured subject完整比對取代cross-lifecycle index比較，同operation exact sequence與兩次exclude/restore coverage保留；沒有production／StageF／activation變更。本輪同snapshot539 tests：535 pass、0 failure/error、4 Tcl environment skips；11真實templates亦新跑11/11，canonical／automatic guards全0。Y29_test正式排除，四檔inputs與Importer／test_dxf_input外部bytes保持。單一證據入口 `tmp/corner_brace_stage_E_diagnostic_order_review_20261120/report.md`。

下方為各輪歷史證據，不代表仍停止在舊ordering failure。

## 歷史輸入與驗收狀態（新版正式接受後）

現版Y29第一層是使用者正式更新的新版產品輸入，geometry／handles／types／layers等變更均已接受；固定SHA256為1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63。不找舊版、不還原、不要求僅layer差異，也不用歷史output expected。新版完整legacybefore已建立：42roots、40proved／2fallback、679tracks、227raw bodies、130body evidence、272diagnostics，目前完整case template下Waler／Strut／CornerBrace為0；六個正式canonical spies全0，完整binary64／scope／terminal／ownership／Review／debug保留。Y29_test正式排除，controls維持四份；Importer與test_dxf_input外部bytes獨立保存且未改。Task2.4因W3 lifecycle非目標diagnostic ordering在兩輪局部fixture修正後仍失敗而依使用者上限停止；實驗性fixture改動已撤回、原assertions與source snapshot保持。未重跑其餘suite，不冒稱完整gate通過；進度6/27，不進3.1／F／activation。證據單一入口：`tmp/corner_brace_stage_E_current_input_20261120/report.md`。

以下為各輪歷史紀錄，舊DXF差異不是目前stop gate。

## 歷史輸入與驗收狀態（2026-11-20）

使用者已確認Y29第一層預設圖層修改，現版SHA256 `1298b84c619a50ea55468754bd4d568c7112a08d52887975a33ea1c06d014e63` 為正式輸入，不要求歷史hash相同、不還原、不再列不明workspace drift。Y29_test正式排除，不恢復、替代或測試，不列缺失／未完成；後續controls為現版Y29第一層、Y1A簡化、Y05第一層與第三層。Importer及test_dxf_input既有外部diff另存hash，仍不歸入本change。本輪唯讀source比較發現歷史四條LINE與現版19C827 polyline的finite endpoints／handles不同，無法僅由layer修改解釋；依指定stop gate停止，尚未執行新snapshot tests或建立新recognition before，不冒稱2.4通過或進3.1。最近94a6歷史DXF bytes unavailable，不能斷言此差異發生在哪次編輯；不歸因本change。逐點證據及限定範圍的單一入口：`tmp/corner_brace_stage_E_fixed_snapshot_20261120/report.md`。

## 方案摘要

沿既有 Workflow 建立當次 authority context → Importer 消費原 scope decision → proved root 使用已驗 canonical core／其他整 root legacy → 同一份 body／relationship evidence 交給 Review consumers。正式接線之前，先完成 E 人工／高程／Resume 與 F diagnostic producer；根據實際分流建立混合輸出驗收，最後才量 wall-time。

Physical payload 是可核對的幾何身分內容；trace identity 是原 fragment／handle／instance 證據。兩者用途不同，不創造兩份可編輯 truth，也不把 core 的 computed ID 變成人工權限。

## 決策對照

本文 `V` 指 visible-finite-support；`S` 指 scope-proof；`C` 指 canonical-core；`O` 指 occluded-rail delta。

| 決策 | Requirement | Tasks |
|---|---|---|
| D1 實際 proof、整 root route 與原子失敗 | V R1–R5、S R6、C R8、O 完整候選 | 1、5 |
| D2 physical identity／唯一 legacy mapping | V R6 | 2 |
| D3 高程、confirmation、Resume | V R6、S R6、C R8 | 3 |
| D4 producer 保留未解 evidence／正式診斷 | V R7、C R8、O 完整候選 | 4 |
| D5 分開 oracle／mixed route／performance | V R8、C R9（不修改） | 5–6 |
| D6 階段回復、文件與 scope 驗收 | V R1/R6/R7/R8 | 1–7 |

## 歷史背景（Planning起點，非目前正式call graph）

動機見 proposal「Why」。現行碼確認：

本 change 的 Change 2 依賴統一為 `openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core/`；[最終驗收](../archive/2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-verification.md)與26/26 tasks、boundary／剩餘 regression、五檔 after／exact-equivalence、正式calls=0及封存9檔hash鏈，已於2026-11-20唯讀核對。完整索引在 `tmp/corner_brace_change3_prerequisite_review_20261120/prerequisite-verification.json`；此處不把只完成Stage D或歷史19/26停止點當最終狀態，也不修改前置archive／core／oracle／ranking390／physical-proof fixtures。

- `recognition._corner_brace_visible_support_from_group/_corner_brace_finite_core_from_group` 已存在，但無正式 caller；它們驗當前 proof／raw coverage，再消費 B–D core。
- `Importer.convert` 約803–834行收集 `group.scope_evidence` 後仍直接呼叫 legacy `_corner_brace_candidates_from_group`。Workflow `_recognize_staged` 已傳私有 `_corner_brace_scope_context`。
- Canonical core 的 `CORE-BODY:` signature 是隔離幾何表示；`corner_brace_repair.repair_subject_key/repair_subject_signature`、`member_elevations.elevation_identity`、`review_confirmation` 使用不同既有責任的 keys／完整狀態。不能只換一個 hash 便宣稱 consumer 相容。
- `MemberElevations.reconcile` 只保留有實際 owner 的 `result.source_elevation_bindings`，在區域 dict 加 alias 會被丟掉；須沿既有 producer→consumer 接點。
- `_deduplicate_candidates` 會 mutation survivor 的 handles／width／boundaries 並發 `DUPLICATED_COMPONENT`；不能拿 unresolved pool 本身去做這項合併，再只刪 messages。
- `_valid_initial_world_result` 已驗 fingerprint、usage、其他 recognition policy／tolerances；目前沒有本政策的 runtime guard。

當前 scope snapshot 為67 proved／82 fallback，Y05 第三層正式仍60 braces／277 body evidence／60 relationships／454 diagnostics。父文件中的0／149是 Change 1 實作前歷史，不能當目前現況；513／290則是全 canonical 隔離 oracle。詳細定位與來源 hashes 只在 planning-evidence。

## 目標與非目標

交付 E→F→最小正式接線，安全承接既有 artificial decisions／高程／Resume，按當前 proof 啟用已驗核心。Synthetic／舊 corpus 完成證據不重新作政策選擇，但仍須以正式實作補 regression。

不重算一套 Review body、不新增 generic identity framework／persistent alias table，不修改已驗 B–D geometry／ownership／selection 政策，不重寫 Change 1 producer。計算 geometry 與原來源抽取／serializer 結構保持分離。長期文件已在本次完整驗收及明確成本review接受後最小更新；不改工程契約。

## D1：當次 scope 才授權分流，先 E/F 再接線

正式入口沿 `DXFReviewWorkflow._recognize_staged` → `Importer.convert` → group recognizer，消費已存在的 operation context 與 scope decision。只對完整 proved、active、auto-only 且 bundle 可建立的整 root 呼叫 core；不得先 canonical 一部分 primitive 再處理剩餘資料。直接 Importer／正式 CLI 無完整 Workflow context 仍 legacy，不新增 public flag 或第二個辨識入口。

Protected、pending、excluded、unknown、leaf／style／transform／Z／elevation proof不足、非唯一 partition、nonfinite／退化／unsupported 或不能完整證明 source mapping，依既有輸入拒絕契約整 root legacy。Scope producer／evaluator 不改，也不以「剛做過唯一人工 mapping」把 protected 重新標為 auto-only。人工 context 必須在正式 route 前完整投影；cached context 不可冒充當前狀態。

Canonical 成功後，候選 adapter 使用同一 immutable geometry／ownership result，將 selected-body 測量 view 傳給既有 relationship assessment／axis refinement 接點；不得重新列舉 tracks、回寫 root selection projection 或取正式 relationship 成功反推 ownership。原 fragments 仍作 trace／source points 的原數值來源；100mm、2°、25mm、250/600mm、50%／3／600mm 與 downstream seam 界線均沿已核准 core。

新 core invocation 必須在原 metadata 收集的容錯區塊之外，不得擴大 `except Exception` 包住 union／frame／coverage／terminal／ownership bugs。可預期 unsupported 是正常 guard；core correctness failure／無法解析 selected IDs／ownership反證遺失是停止該 Stage 與 staged adoption 的錯誤。沿既有 candidate workflow，成功後原子換入；exception 不改 live result、Project、revision、manual／高程 record。

Stage E 與 F 單獨開發時正式 route 保持關閉，正式 canonical calls 仍0。E/F／隔離 oracle gates 全通過且接線 task 獲准後才放行 route；activation 後不再把「所有正式 calls=0」當 pass gate，改驗 **fallback root calls=0、proved route 有正向實際 calls、逐 root proof／caller／fallback reason 可對上**。不把149-root oracle當runtime資格，沒有root allowlist。

## D2：Physical target 與 legacy consumer 的最小續接

沿父 D5 已核准定義：版本化 physical payload 包含既有 root／scope authority identity、body role、selected exact physical rail supports 及實際分配的 finite coverage／角色。Exact line／interval 使用 rational numerator／denominator，幾何規定方向／順序；原 IDs、handle 集合的代表、fragment 數、原排序、rounded body 數值不作幾何身分。既有 root／authority 邊界本身仍保留，不把這條限制解讀成可跨 root 合併。

Payload 在私有 consumer adapter 建立，使用既有 signature 欄位承載可重建的身分；同一 operation 保留可檢查 payload／摘要對照，不新增 serializer 欄位。Core 的 intermediate signatures、selected IDs 與已驗 oracle 不改；只有交給 consumers 的不可變投影帶新 target key，保留 core ID→physical payload→raw finite coverage 的可逆 trace。不可將新 body view 回灌 root score／selection，也不能用15A5等 root 特判。

Legacy resolution 僅用原 saved converted body／source geometry、既有 root／authority、body role、明確 Waler／Strut relationship target 形成唯一一對一證明。原 record／signature／數值／template 選擇不改寫；當次暫時對照供 consumer 使用後丟棄，不生成通用 alias registry。多對一、一對多、缺 payload 或真正物理變動均保留原 record，停止受影響 subject replay／automatic採用／完成，走現有 pending／requires-review。不得 nearest、ordinal、first-match、最小handle、重新排序模板或以60支數量猜配。

實際接點：`corner_brace_repair.repair_subject_key/repair_subject_signature/reconstruct_saved_template_candidate/reconstruct_legacy_adopted_candidate`；`source_exclusion._repair_subject_key_from_mapping/replay_manual_overrides/resolve_pending_manual_input`；recognition／core evidence 的私有 physical projection。Automatic recognition 只建幾何 payload，不反向 import repair 或讀 Workflow；repair 使用相同 pure payload 投影，維持既有依賴。

B1既有10個 API fixtures、11個真實 template subjects 是驗收索引：驗明確 body relationship selection、original adopted line exact、原 references／target／1375mm值與 trace 保留。沒有 CornerBrace withdraw；僅測現有清除／明確重新指定、exclusion／restore、paused Resume，不能借 Column withdraw 或 Preview cancel 填 coverage。

### D2 補充：Replay trace 與 canonical eligibility 分離（2026-11-20 核准）

Importer 在原 primitive／leaf／raw-source table 尚存在且尚未排除來源時，以 CornerBrace 私有 immutable trace-only projection 保存 exact finite coverage atoms、原 binary64／方向／順序、Block lineage、實際 authority owner/status/reference，以及原 scope decision/reasons。允許記錄 protected／pending／excluded／unknown；資料不足者標示不完整，不能供唯一 mapping 成功證明。這些 trace intervals 不是 recognition carriers，不產生 RailTrack、body、D3、terminal、ownership 或 target 結論。

Workflow `_recognize_staged` 擁有單次 with-block collector/token，經 `convert` private keyword-only sink 取得當次 trace，僅在呼叫內交給既有 manual consumer。沒有 sink 的 caller 輸出保持；convert 或 staged exception 清空 collector 並令 token 失效，正常離開亦清空／失效。Trace/token 不放 DXFImportResult、debug／Project／Review serializer、same-fingerprint cache 或 Workflow 長期 state，無 global/thread-local registry。

原 `_assess_corner_brace_scope`、`_make_support_bundle`、canonical provenance validator 不放寬；protected 仍不 proved、無 canonical bundle、無正式 canonical calls。Body-selection 的 saved projection 僅能使用既有 converted body/source geometry/relationship 與當次可核對 raw table，不能發明 persisted raw identity。Reference-template 採下方專屬 saved-side 契約；不能完整證明時保留原 record 並要求 review。先完成 handoff focused gate，才接 replay；2.3／2.4完整通過前不進高程／confirmation／Resume/F/activation。歷史 handoff 證據保留於 `tmp/corner_brace_stage_E_trace_handoff_20261120/`。

### D2 補充：逐input disposition與pending隔離（2026-11-20核准）

CornerBrace replay以本次呼叫的原immutable override record建立private immutable disposition（input reference、status、reason、resolved target），僅供本次pending membership判斷；不進result、report payload、serializer、cache或Workflow長期state。既有display labels與report文字不變，只作顯示；不同root／corner subject／authority／relationship不能因同label互相清除或保留pending。成功僅移除該input，失敗保留該原input；明確重新指定仍沿既有corner_subject規則。Pending與excluded共存時，restore本身不能把pending洗成active；reference-template只有在新operation完成本次唯一manual replay後才可解除自身pending，body-selection維持原保護條件。

### D2 補充：Selection-mode-specific template replay（2026-11-20核准）

`reference_template` 的 saved-side evidence 是原人工 subject/source fingerprint、selected template/reference、明確Waler/Strut identities、adopted world line及原offset/station；不要求不存在的saved body signature或saved DXFImportResult。Private template resolver另驗當次原raw/leaf/atomic trace、活動來源及protected authority reference，且以既有重建consumer驗唯一template、current有限target relationship與原line bits；不新增raw identity、假body signature、nearest或模板重排名。Current body evidence不存在不單獨否定既有template consumer；若source、reference或current工程關係無法唯一證明則保留pending。

`body_relationship_selection`仍要求完整saved/current physical body、同authority及全部provenance的一對一證明，不得借template例外。Template trace validation與canonical eligibility是不同consumer：elevation owner/status、style及canonical partition不足不單獨否決原manual template，但actual source/activity/authority、leaf lineage、原source multiset binary64、atomic coverage和relationship仍須完整；unknown/conflict不升權，不產生canonical bundle。Reason-to-consumer逐項證據統一在 `tmp/corner_brace_stage_E_template_replay_20261120/report.md`。

Template current-runtime reference沿既有consumer以完整source subject key/reference class唯一解析後，使用當前member_id顯示編號（例如來源排除後CB61→CB57）；不以該編號作identity，也不把舊編號覆蓋回current projection。Original saved input及其reference payload不改；runtime copy只沿既有reference projection更新已唯一解析的顯示引用，source subject/class、原選定template、adopted line與數值不變。這是既有exclusion expected的namespace相容，不新增alias或persistent欄位。

本輪stop gate遵循最新授權：新增private helper、comparison、fixture或selection-mode接線問題保留首次log後作最小修正及完整Stage重驗；人工權限、schema、產品政策或正式工程語意問題立即停止，不以fallback或改expected掩蓋。Y29第一層使用者修改後現版為正式輸入，Y29_test正式排除；同一新snapshot建立legacybefore再比mixedafter，不沿用舊output expected。現版geometry／handles／types／layers等變更已整體接受，不再要求解釋舊新版差異；僅固定snapshot後再次輸入變動才觸發integrity gate。局部helper／fixture／dispatch／operation-local接線每個問題最多修正兩輪，仍失敗則保留證據停止；不以一般實作細節要求新產品政策。

Ambiguity fixture以實際方向記錄「saved=1/current=2」與「saved=2/current=1」，兩側競爭target都必須具有完整trace、selected supports及各自matching relationship；逐target單獨可解析／重建candidate，合併才因非唯一拒絕。不修改resolver／scope／authority政策。私有trace consumer檢查原body fragments與selected-track fragments的完整membership及multiplicity，不把兩種投影的iteration order當額外gate；raw原順序及binary64仍獨立完整保存，缺／多fragment仍拒絕。

### D2 補充：Stage E legacy lifecycle diagnostic comparison

對跨fresh recognition與assignment-only source restore的Stage E fixture，先以真實producer／完整source owner／exact physical subject建立唯一對照，再比severity、role、handles、member references、body/relationship arguments及全文；不得sort、count/multiset替代或first-match。僅在全量證明內容不變且既有legacy不同路徑無cross-operation全域sequence契約時，排除sequence index作cross-lifecycle pairing。相同operation與固定輸入仍要求完整exact sequence；StageF canonical ordered expected及fallback各自legacy relative ordering不放寬，本helper不得代替R7逐項驗收。證據與相關九個producer AST／Apply前重現只在本輪report-details索引，不改production policy或R7 producer。

## D3：高程／confirmation／Resume 沿原 owner 與交易

`member_elevations.elevation_identity` 只在 CornerBrace body-sensitive 分支使用已證明的 physical target，不改其他 roles／manual replay key。唯一 legacy owner projection 透過 Importer／staged result **既有 `source_elevation_bindings`** 交給 `MemberElevations.reconcile`，必須保留原值、status、legacy trace、明確 relationship，不能只改 local bindings。原 record 無唯一 mapping 或碰撞時，不能讓 reconcile 靜默 pop／disabled 成為 automatic 成功；先保留原證據並阻擋 affected subject 採用。104筆驗收依最新授權分成 **52筆Y1A當次Importer／Workflow runtime transition** 與 **52筆歷史Y29 saved-state compatibility**；分開逐筆驗證，不宣稱104/104 runtime。歷史組不恢復、替代或測試已排除DXF，不由saved geometry／proof文字猜造operation trace；沒有當次proof時保留原assignment／value／status／legacy owner／trace，阻止自動搬移並要求review。

本change的owner transition只沿既有result binding consumer搬移已唯一證明的assignment，舊identity由既有source binding保存trace；不建立第二個persistent alias registry。未證明者保留原assignment，透過既有collision／missing-elevation阻擋完成，不影響已唯一解析subject的reading。Operation view／token只在call內驗證與丟棄，不保存在binding內容或serializer。局部helper／fixture／namespace／接線問題持續最小修正、保留首次log並重跑gate，不再按修正輪數停止；只有最新使用者指示列出的產品／架構／schema／人工權限決策才停止。Stage E／F已review通過；本輪只完成已授權tasks5.1–5.4，其他controls／performance須下一輪review。

`review_confirmation` 保持完整工程事實簽章：physical target 續接不等於確認續接；高程、relationship、問題、材料或其他有效工程事實改變仍依既有規則失效。不得為避免使用者重確認而忽略真實 provenance／工程變化。只有原本 display-only 欄位保持既有非工程處理。

Same-fingerprint runtime cache 沿 `_valid_initial_world_result` 增加小型私有 policy／tolerances／當前 authority/elevation/source context guard。`DXFImportResult` 已有 nonpersistent runtime policy欄位模式，可依同模式承載最小 immutable token，**不放 bundle、mapping registry 或 live context**；明確排除 `to_debug_dict`／Review／Project serializer。不得建立新的 persistent version／schema／cache。Guard 缺失／不符時拒絕 derived cache、經既有隔離 rebuild／replay，原 saved state 不清除；active→protected與protected→auto-only都重驗。

Paused Review 的7個 cached fixtures 與10個基礎 fixtures分開驗。Fingerprint／source relink／changed-content recovery仍先行；真DXF改fragmentation必定過原changed-content gate，physical equality不能直接授權搬人工決策。Completed Project Open／Save不自動重辨識或重算正式rows。

Schema結論仍為：**目前不需要，但不可由未驗證範圍推論全面免 migration。** 若實際 payload 無法由既有來源／geometry／relationship唯一重建，列具體缺欄位停止 migration review，不設猜配 workaround、不增加欄位。

## D4：Producer 區分候選解讀與正式工程問題

在 `recognition._corner_brace_candidates_from_group/_deduplicate_candidates` 接點依 structured body resolution／實際 stage 區分正式構件重複、非等價 unresolved interpretations、純 candidate consolidation。**以下 canonical pool 行為只適用實際 proved 的 canonical branch**：保留全部非等價 hypotheses、finite supports、ownership競爭與 `BODY_UNRESOLVED`；不能以近midline／generic mutation丟 body 或改 width／handles。Equivalent physical proof只有在完整同scope／role／coverage證明下才能合為一份工程 evidence，全部原trace保留，不向 legacy fallback 延伸。

**Legacy fallback 的 R7 是 warning producer 邊界，不是重新處理候選的入口。** 對相同輸入／既有狀態，沿原 legacy 流程取得原 fragments／geometry、RailTracks、body hypotheses／原body evidence、width、handles、boundaries、selection、terminal、ownership、relationships；這些值、有限支持、競爭hypotheses及ownership evidence全部保持。不得以「隔離generic mutation」為理由改其原dedup／body處理，也不得使用canonical physical identity重新合併legacy bodies。不能刪除 BODY_UNRESOLVED、搬移 warning 的root／owner或用全canonical expected替換fallback evidence。

Fallback producer只能消費既有 structured stage／body resolution／formal membership evidence，證明某 duplicate emission 確實只是 unresolved candidate consolidation，而非正式工程 duplicate；證明成立才不生成該user-facing duplicate warning，事件可留在structured/debug trace。這不是先生成再按code／root／handles名單刪除；其餘工程diagnostics的全文、owner、handles與相對順序維持。若structured evidence不足，保留原工程證據及原warning，停止該producer驗收並列缺項，不猜測、也不藉canonical重建fallback來補證明。

若需保留 generic consolidation 資訊，只在隔離不可變副本做觀察，不能使 observer 影響工程候選／selection。Typed events 為 operation-local evidence，透過現有 `EntityDebugInfo.detail`／debug出口的有限投影保存調查內容；不新增持久 events registry／serializer欄位，不把scope proof、bundle、全部runtime物件遞迴輸出。`Importer._finalize_debug`只聚合已建立的events／正式輸出，不重做body。

正式 `ValidationMessage` 在 producer 決定是否為真工程問題。保留真正不同正式構件 duplicate、其他 roles warnings、全部ownership反證、unresolved與原root owner；不在 `diagnostic_projection`／Review UI 事後依 code／root／handles刪warning，不把warning搬到另一root。Legacy fallback 只共用上述 warning emission 分類，不共用 canonical body 合併、identity、投影或重排。

Canonical diagnostics採固定工程問題順序＋stable physical subject排序；fallback不採canonical identity重排或重定owner，保留未被證明為候選事件之工程diagnostics的原順序／owner。明確 handles、role、finite coverage、severity、全文與subject皆逐筆驗。不以display ID、最小handle、first match定owner。全canonical oracle的178D／18AF／19D4仍31／15／25 competing bodies、ownership unproved、0正式brace／relationship；未知／protected的正式legacy root按其實際分支驗原geometry／body evidence及R7唯一允許的warning emission差異。

## D5：三種 reference 必須分開

| Reference | 用途與允許差異 |
|---|---|
| 最新正式 legacy before | Change 2五檔payload保留為歷史；當前四檔controls另固定同輸入snapshot，Y29第一層須重建現版legacybefore，不能沿用舊output expected |
| 全149-root canonical oracle | 低階同scope前提；10,071 pairs、1,702 selected-only frames、442 retained＋72新增raw bodies、514 raw→513 evidence→60 braces／60relationships→290diagnostics；逐筆檢查，不是正式route總數 |
| 真實 mixed-route after | 逐root核對實際proof／route；proved用已驗core，fallback保留原legacygeometry／body／selection／terminal／ownership／relationships與handles／boundaries；fallback僅容許有structured證明的候選duplicate warning不生成。總數由完整執行產生、解釋逐筆差異，不能先填513／290或277／454 |

全canonical diagnostics的290＝87 BODY_UNRESOLVED＋122 RELATIONSHIP_UNRESOLVED＋81其他，是逐工程subject／全文／owner／handles／順序的索引。真其他role `DUPLICATED_COMPONENT` 40與`DUPLICATE_ENGINEERING_COMPONENT` 1保留；213 generic debug events及歷史164/165候選warning都是觀察索引，不能作runtime刪除條件。60 formal body與Waler／Strut targets逐支對照，不能只看60。

使用Change 2已驗的一般 physical finite-support namespace normalization 比對全部 root／role／exact finite interval／raw atomic coverage／body/outline/terminal用途；不能因ID不同忽略provenance或只比幾何。舊16C8方向校正390 hashes已完成且封存，本change不擴allowlist、不改oracle、legacy ranking、selected frame或body eligibility。

B1 fixtures及完整 oracle通過後才 activation；接線後再跑四檔 `assets/sample_dxf/`（現版Y29第一層、Y1A簡化、Y05第一層／第三層；Y29_test正式排除），使用目前正式 layer roles與逐構件設計v2，分別比較全結果、mixed路由、source binary64、geometry／width、terminal／ownership、body／relationships、ambiguity、diagnostics與人工payload。Canonical允許的工程變化與fallback不變條件分開列：fallback逐欄位比原legacy幾何／body evidence，只有有structured證明的候選duplicate warning emission及其非正式debug事件可不同；不能沿用canonical physical proof normalization忽略fallback IDs／handles／coverage／boundaries／順序差異，也不放寬hash或assertion。

最後才量 `DXFReviewWorkflow.recognize()` 的正常wall-time：不含read／Tk／Canvas，包含Importer、關聯、初始設計、validation與Review derived state。Before/after至少3組平衡配對，保留全部samples與process／GC條件；重型attribution隔離。揭露normalization/provenance成本、raw/computationsegments、tracks／bodies／graph／contours、anchoring／ownership、S-BEAM與完整時間，不以44%segments、hit率或cProfile cumulative當加速。無硬百分比；若可重現退步停止成功宣告供review，不修改其他predicate/cache或刪evidence補KPI。

### D5 最終review決策（2026-11-23）

先前可重現退步已依原stop gate停止並完整review；使用者現明確接受Y29約+1.11秒、Y1A約+1.88秒，Y05兩檔接近持平。Task6.3完成定義為「Performance measurement and review completed; accepted with documented runtime cost」，不要求或宣稱普遍加速。原48筆、長尾、timer controls、inclusive限制與歷史未通過證據保持；不新增cache、改proof／fallback／候選／工程政策補KPI。完整數據只在最終report及immutable performance index維護。

## D6：依賴、回復及 stop gates

順序為1 baseline → 2/3 Stage E → E evidence/diff gate → 4 Stage F → F／canonical oracle gate → 5正式route → 6 mixed correctness/regression／performance → 7 review。每Stage先focused、再相鄰regression及diff review；測例必須portable、不依tmp／pickle。

預期scope拒絕保留legacy；任何union／pair／frame／gate／terminal／coverage／ownership bug不能變fallback。人工value/record遺失、pending洗active、confirmation錯繼承、stalecache通過、非工程warning仍冒充正式duplicate、真warning消失／owner搬移、未核准expected差異、schema需要等均停。

Rollback僅撤本change尚未採用的E/F／正式接線diff組，不回復其他原有dirty變動；交易失敗丟棄stagedresult，不清人工／高程／fingerprint，不改DXF或savedcorpus。已保存含新signature資料的舊版本相容性須用原payload與已核准reader驗，不能宣稱重寫code即可無條件讀新資料。若無法證明相容或須migration，先停止review。

## Architecture Alignment

沿既有DXF subsystem責任，不新增layer／依賴方向：Workflow擁有manual／elevation／confirmation／transaction，Importer只適配scope／source／pipeline，pure recognition產生唯一body／assessment，repair／Review讀同一evidence，Presentation不建立第二套判斷。Domain／Algorithms／Solver程式不改；automaticrecognition不依repairplanner。

| 實際模組 | 最小計畫變更／相鄰tests |
|---|---|
| `recognition.py`、`corner_brace_recognition.py` | 私有physical payload／candidate接點、commonframeassessment與diagnosticproducer；canonical core/evidence/terminal、occluded/endplate tests |
| `importer.py` | 既有convert分流／bindings／debug聚合；OCS/WCS、scope、workflow tests；不改extract／geometrygroup scope producers |
| `corner_brace_repair.py`、`source_exclusion.py` | 原subject/reconstruction/replay/pending接點；repair、exclusion與fixturesuites |
| `member_elevations.py`、`review_confirmation.py` | 唯一owner及完整confirmation；member-elevation／confirmation tests |
| `review_workflow.py` | staged／cachepolicy／rebuild接合；workflow／recovery／ReviewItems tests |
| `models.py` | 僅必要nonpersistentruntimeguard模式；serializer／persistence／boundary tests，無persistentfield |

`corner_brace_scope.py`及primitive／geometrygroup producers不改。`diagnostic_projection.py`、ProjectSerializer、ProjectService原接點先只測；沒有直接證據不為「完整性」修改。本次完整驗收後已依授權最小更新DOMAIN §4.9（continuous seed／unique-weighted同frame）、WORKFLOW（唯一續接與cache/rebuild）、ARCHITECTURE（同evidenceconsumer／runtimeguard），不改政策或架構依賴方向。

## 風險與取捨

- 舊payload不足／人工猜配風險 → 原record與值保留、該subject停止自動採用，列具體缺欄位做migrationreview；不宣稱全面免migration。
- 全canonicaloracle被誤用為runtime資格 → 三種reference獨立，67/82只是snapshot，不補proof湊數。
- Debug觀察污染候選 → immutable隔離投影，不用genericmutation回寫真pool。
- 新signature影響savedstate／confirmation → existingconsumer逐筆proof＋same/changedfingerprint正負fixtures，confirmation不因key相同自動成功。
- GUI環境缺Tcl → 保留6筆歷史skip及實際新執行狀況；headless通過不冒稱GUI已驗，缺環境不刪assertion。
- Rational／provenance成本抵銷收益 → 完整正常wall-time最後測；不承諾大幅加速，不加cache或改政策補收益。

## 拒絕的替代方案

先開正式route再補manual／diagnostics：違反stagegate。全149root強制canonical：違反authority。保留每fragment一票或用duplicate-only代替：違反已核准continuoussupport契約。Nearest／first-match／persistentalias registry：降低人工權限並擴scope。ReviewUI過濾warning／只更新countgolden：失去producer與工程證明。全域改legacybuilder、epsilonranking／刪cycle：不在本change。

## 遷移、部署與最終界線

本change已依授權完成Stage E／F、正式proof-gated mixed route及四檔完整驗收；performance measurement完成且已明確接受成本，不宣稱普遍加速。無新schema／資料遷移，不操作真實Project adopt／commit或archive；建立新契約expected只能從核准逐筆evidence轉portablefixture並保留原reference，遇新差異先review，不改assertion或原oracle掩蓋。

上述是已核准產品方向的實作收斂，沒有尚未決定且會改產品政策的openquestion。正式mixed結果與walltime由本change實際執行並逐筆保存；strict／artifactcomplete本身仍不等於implementation通過，最終依完整correctness、scope與明確review成本接受判定。


### D4 實作補充：Stage F producer boundary

私有frozen event在原producer決定warning emission；fallback保留全部原candidate mutation與body證據。隔離canonical observer只複製可變容器，共用immutable finite proof，不回寫正式pool。有限debug投影沿既有EntityDebugInfo.detail；既有private cache guard僅補diagnostic policy dependency，沒有新cache／flag／schema。Stage F當時完整canonical接線僅在portable tests；本輪tasks5.1–5.4已授權並完成正式分流，詳見最新report。
