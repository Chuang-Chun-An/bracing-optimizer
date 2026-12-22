## 閱讀導航

- **P0 現在必讀**：本頁「已成立的前置狀態」與「證據用途」；方案與任務只讀 design D1–D5／tasks。
- **P1 實作前閱讀**：當前 Stage 的 consumer／test 索引與 reference-index；不可把本頁已讀證據當新產品執行結果。
- **P2 需要時再讀**：所有原始 JSON／gzip／ranking 及首次失敗 logs；舊資料完整保留，不重跑一般調查。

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

## 歷史狀態：Tasks 5.1–5.4 通過，停止等待 review

**最新進度（2026-11-20）：20/27；tasks 5.1–5.4 通過。** 當次149 roots為67 canonical／82 legacy，67次正式core呼叫、fallback全0；完整World／Review／debug與同輸入legacy before exact一致，60／277／60／290保持。67 canonical roots均未形成body，不代表已取得Y05效能收益。完整證據集中 `tmp/corner_brace_route_activation_20261120/report.md`。未進tasks6–7、其他三份standalone controls after、performance或archive；無新產品／schema決策，停止等待review。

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

以下各輪結果是其當時snapshot的歷史證據；不作本輪已重跑或Task2.4通過證明。

## 本輪範圍與重現

### 最新：template/body mode分流與workspace drift獨立核對

本輪使用者核准分離reference-template與body-selection的saved-side contract，並允許private helper/fixture問題保留首次證據後在同一Stage最小修正。Design D2、visible R6及tasks 2.3已同步；不更動scope/core/archives、payload或golden。新單一證據入口為 `tmp/corner_brace_stage_E_template_replay_20261120/report.md`，逐筆11個Workflow subjects、reason-to-consumer matrix、完整gates與Y29 prerequisite drift均只在該處索引。下方各輪停止點保留作歷史，不代表最新結果。

### 2026-11-20：兩筆replay修正與真實template gate停止

已核准的input disposition／subject isolation契約同步design D2與visible R6。實測、完整ambiguity逐target proof、原始failures、同label disposition矩陣及Y05新regression，集中 `tmp/corner_brace_stage_E_subject_replay_20261120/report.md`。進度仍5/27，2.3未完成、2.4未開始；不以11筆template直接重建通過，宣稱正式Workflow replay也已通過。

### 2026-11-20：核准trace-only契約與Stage E實作停止點

使用者已核准將replay trace與canonical eligibility分離；契約只在design D2補充與visible R6維護，tasks 2.3先handoff後replay。本輪實際gate／失敗分類／raw coverage與hash鏈的單一入口為 `tmp/corner_brace_stage_E_trace_handoff_20261120/report.md`；implementation-status記目前5/27、2.3停止、2.4未開始。以下Planning-only／27項全未執行等文字是其各日期前置調查的歷史狀態，不代表目前Apply進度；本輪未重開B1/B2、未改scope/core/archives/oracle。

### 2026-11-20：前置實證與 fallback R7 限界（目前版本）

本輪只唯讀查核Change 2最終資料，再按使用者明確要求修訂本change Planning；不Apply、不進Stage E、不建立新change、不archive。新證據在 `tmp/corner_brace_change3_prerequisite_review_20261120/`，原11/19調查／logs／scripts不變。

- `prerequisite-verification.json`：完整Change 2最終證據索引及逐檔SHA256、9檔archive內容與封存前manifest相符、26/26、22 boundary tests、474 regression／6 Tcl skips、五檔before projection重新計算hash與已記錄after hash相符、原runner確實逐payload比較、六個正式spies皆0、serializer與人工state驗收鏈；本輪沒有重跑產品。
- `verify_prerequisites.py`：只讀原JSON／gzip／logs／archive／source hashes，重驗完整最終驗收而非僅149-root proof；執行`.venv/Scripts/python.exe -B tmp/corner_brace_change3_prerequisite_review_20261120/verify_prerequisites.py`。
- `report.md`：19/26→20→22→24→25→26/26進度鏈、boundary處理／所有正負例、五檔與serializer限制、archive hash與最終結論的單一人讀入口。
- `protected-before.json`、`change3-before.json`、`before-artifacts/`：本輪起點，2,517份前置正式檔案／舊raw evidence及原Change 3 artifacts原bytes；保護Change 1／2 archives、core、oracle、ranking390、physical-proof fixtures與三份舊probes。
- `verify_planning_consistency.py`／`planning-consistency-check.json`／`scope-verification.json`／`strict-validation.json`：目前Planning與唯讀scope核對。R7明確細化fallbackwarning邊界，其他V R1–R6/R8與O修改內容保持；27項tasks仍未執行。

實際archive ID：`2026-11-19-build-corner-brace-canonical-finite-support-core`；路徑 `openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core/`。Archive tree SHA256：`74c3b0eebc9207a1e6791d7a3b65f6e90d367df1691f36774aa59b3dbc395e46`；算法為將9筆「相對路徑→檔案SHA256」以ASCII JSON、key排序、無額外空白序列化後計算SHA256。封存前manifest SHA256：`3d70dbb4784892856338c633773ab5d2e7f55edde5729f7812f59c41991bede9`，逐檔hash見JSON。

19/26是原boundary stop前狀態，保留於`tmp/corner_brace_boundary_acceptance_20261119/before-tasks.md`；不能用它取代後續最終驗收。Archive內implementation-report的「等待review／未archive」是封存前報告原文，沒有為吻合現況改寫；實際archive-result、目錄hash、active change已不存在與development history記錄共同證明已封存。

Fallback的R7只判斷非正式unresolved candidate consolidation是否生成正式duplicate warning；原legacygeometry、fragments、RailTracks、body hypotheses／原body evidence、width、handles、boundaries、selection、terminal、ownership、relationships及競爭／BODY_UNRESOLVED證據保持。不canonical identity合併、不搬root／owner、不按code／root／handles名單刪warning；structured證明不足保留原工程證據及原warning、停止producer驗收。Proposal／design D4／V R7／bridge deltas／tasks4.1、5.4、6.1已同一邊界。

下節為11/19建立Planning的歷史證據，原`verify_planning.py`檢查「V全部byte-identical於父delta」，不適用本輪已授權的R7細化，故保留原script／JSON不覆寫；目前重現使用11/20新目錄的checker。

### 2026-11-19：建立 Planning（歷史，不覆寫）

只建立 `integrate-corner-brace-visible-support-review-compatibility` Planning。讀取現行 code／tests／docs／specs、父 Phase 5計畫、已封存 Change 1／2 與 B1/B2 證據；不 import／執行產品、不跑 tests、recognize、performance、adopt／commit／Apply／archive。

本輪新 raw evidence 在 `tmp/corner_brace_visible_support_integration_planning_20261119/`：

- `before-manifest.json`：1,565份既有 production／tests／docs／OpenSpec 等檔案 hash；排除本次新 change，不要求原 worktree clean。
- `source-symbol-index.json`：AST-only 函式／class 定位，不 import 或執行產品。
- `reference-index.json`：21份既有 B1/B2、完整 Stage D、最新 legacy驗收及三份 immutable probes 的路徑／SHA256。
- `verify_planning.py`：從 repository root 執行 `.venv/Scripts/python.exe -B tmp/corner_brace_visible_support_integration_planning_20261119/verify_planning.py`，重驗既有檔案／references未變、artifacts導航／task依賴與完整scenarios、parent政策不改，執行strict並保存當次結果；不重建before或改舊證據。
- `planning-consistency-check.json`、`scope-verification.json`、`strict-validation.json`、`planning-status.json`：本輪收尾證據，沒有implementation verification通過宣告。

## 已成立的前置狀態

| 項目 | 已觀察證據 | 本輪用途／限制 |
|---|---|---|
| Change 1 已archive | `openspec/changes/archive/2026-11-19-prepare-corner-brace-normalization-scope-proof/`、main scope spec | producer／authority完整，scope proof本身不授權activation；不再沿父舊文字稱producer未實作 |
| Change 2 已archive | `openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-verification.md` | B–D已完成；未接正式callgraph，不能據此省略E/F與正式分流 |
| 最新legacy before | `tmp/corner_brace_boundary_acceptance_20261119/acceptance-summary.json`與各五檔graph reference | Y05第三層149／60／277／60／454；source geometry／serialized state完整typed projections，不覆寫 |
| 實際scope | 同目錄`final-scope-review.json`／`implementation-verification.json`及各scope-decisions | 當前Y05 67 proved／82 fallback，全部仍legacy；數字不是runtimeallowlist，context變動必須重驗 |
| B–D完整proof | `tmp/corner_brace_stage_D_proof_namespace_review_20261119/D-full-149.json`及`all-149-reversible-lineage-audit.json` | 全149root、finite intervals／roles／atomicprovenance比對已通過；不是live資格。Hashes見reference-index |
| Ranking390校正 | 已封存Change 2的Stage C evidence及portable pairs fixture | 校正只在canonical `root_track_directions`，未改pair／frame／442＋72／selection；不再校正／擴allowlist |
| 環境限制 | Change 2 verification與remaining-regression log | 474 tests無failure/error，6個Tcl skip records含一個classsetup；本輪不重跑，不冒稱GUI已驗 |

這些是前輪實際驗證結果，本輪只核對，不算本輪執行測試或新效能成績。

## 已核准 B1/B2：只索引，不重新設計

根目錄：`tmp/corner_brace_visible_support_d3_selected_frame_20261119/`。

- `B1-minimal-fixtures.json`／`B1-minimal-fixture-payload.json`：10個既有serializer／public API最小fixtures，包含body relationship selection、confirmation、manual paused state、exclusion／restore、unmapped保留原record／1375mm、明確重新指定、changed-fingerprint guard。
- `B1-cached-manual-runtime-resume.json`／payload：7個cached cases（active、canonical evidence＋原record、restored projection、pending、excluded、pending+excluded、pending-restored），原record／值保留；不是產品implementation已接線證明。
- `B1-104-full-D3-transition.json.gz`／summary：104／104唯一formalowner、原value／explicitrelationship／legacytrace；沒有多對一／無映射。
- `B1-real-11-templates-new-D3.json`：7份真實Project/Review的11個不同template subjects，11／11唯一重建、adopted line exact；不要求新增現行不存在的CornerBrace withdraw。
- `B2-final-summary.json`、`B2-all-raw-body-delta.json.gz`／`B2-all-149-root-expected.json.gz`：149roots／10,071pairs，442舊raw bodies全留＋72新增；514raw→513structured evidence；16個affected roots，逐筆理由已核准。
- `B2-formal-CornerBrace-expected.json.gz`：60formal／60relationships，逐physicaltarget及原Waler/Strut對應；不能以60筆相同取代geometry／terminal／ownership驗收。
- `B2-diagnostics-fulltext-owner-order.json.gz`：全canonical290＝87body unresolved＋122relationship unresolved＋81其他，全文／owner／handles／subject／index齊全。歷史164／165候選warnings不再生成，213debugevents只作觀察，不是runtime刪除配額。
- `closure.json`：B1/B2 Planning已解除，原sourcegeometry typed binary64不變、formalrelationshiptargets不變。當年0/149 metadata文字是歷史，不覆蓋Change 1／2現況；亦未證明全149root有正式scope資格。

本輪不複製／重寫舊gzip expected，不以513／290作新正式golden。未來實作先將已核准參照轉portable fixtures，完整保留原來源hash與provenance；正式mixed after由實際scope／route逐筆驗證並交review。

## 實際 code／test 索引

| 現行owner／入口 | 讀到的事實／最小計畫 | 相鄰tests |
|---|---|---|
| `recognition.py:923–977` | 原source row producer與未接線bundle／finite core入口；只新增consumer投影／正式接線，不改raw抽取 | `test_corner_brace_canonical_core.py`、`test_corner_brace_visible_support_geometry.py`、`test_corner_brace_canonical_terminal.py` |
| `importer.py:803–834` | 已有scope decision，仍legacy candidates；proof消費與candidate接合 | `test_corner_brace_normalization_scope.py`、`test_dxf_ocs_wcs.py`、workflow |
| `corner_brace_recognition.py:745–785` | root geometry signature是CORE-BODY，低階proof／selection已驗；consumer physical target不能把computed IDs當權限 | core／physical-proof／recognition-evidence tests |
| `corner_brace_repair.py:366–417,1467,1646` | subject key/signature與savedtemplate／legacy reconstruction的真實名稱；不照父文件泛稱虛構新API | `test_dxf_corner_brace_repair.py` |
| `source_exclusion.py:117,730,952` | 原manual target decoder、pending與replay接點；保留交易，不擴UI | source-exclusion及fixture-regression tests |
| `member_elevations.py:61–79,202–258` | auto-body elevationkey含signature；reconcile只保留有實owner的resultbindings，collision處理需guard | `test_dxf_member_elevations.py`、Project member-elevations |
| `review_confirmation.py:140–175,222` | 已區分display metadata與工程payload；仍需完整state signature，不靠key直接確認 | `test_dxf_review_confirmation.py` |
| `review_workflow.py:536,1044,1199` | existing cache checks、authority context producer、staged convert/replay；只改消費guard／相容接線，不改scope政策 | workflow／recovery／ReviewItems／settings |
| `recognition.py:1645–1750,2992` | genericdedup mutation survivor＋warning；structuredbody與relationship已有單一資料路徑 | occluded／endplate／review-items tests |
| `models.py:1326–1341`、Importer `_finalize_debug` | 現有elevationbindings與nonpersistentpolicy模式／debug聚合；不加persistentfield或通用registry | serializer／Project persistence／module boundary |

AST-only完整定位在source-symbol-index。本輪曾讀到父計畫的泛稱函式，實際任務採現有 `repair_subject_key/repair_subject_signature`，沒有新增 `repair_subjects.py` 或新的public API。

## Spec 邊界處理

Inventory已核對：new visible-support capability尚未存在main；其他三個capability均已存在。新visible R1–R8承接父delta，本輪只在R7明確細化legacy fallback的warning-only邊界；occluded修改內容不變。Scope只MODIFIED R6、core只MODIFIED R8，追加同一fallback限制，保留原requirement識別標題與所有scenario名字，內容明確限定「完整proof本身不授權、gates前全legacy、gates後實際proved才接線」。舊標題作sync定位，不作繞過新內文的另一套政策。

Core R1–R7/R9與scope R1–R5不改。Main Purpose目前描述未接線，未來完成實作並授權sync時需最小校正為gated使用，見task7.1；本輪不寫main。父change是已核准aggregate roadmap，不另重複Apply或自動勾選／archive；此子change承接E/F，不重開B1/B2。

## 歷史Planning未執行與限制（建立當時）

未取得本change Apply授權；本輪沒有正式calls、formal mixed expected、新performance數字、migration實作或implementationverification。不存在新產品Blocking的直接證據；若實際payload／權限／工程expected矛盾才stop。Schema結論仍是「目前不需要，但不可由未驗證範圍推論全面免 migration」。
