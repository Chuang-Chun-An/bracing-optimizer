# Verification Report — verified with warnings

## 閱讀導航

- **P0 現在必讀**：「結論」及「CRITICAL／WARNING／SUGGESTION」。本報告確認實作與核准契約一致，完整 suite 實際非全綠，效能仍 inconclusive。
- **P1 驗證時閱讀**：本獨立審查只更新 evidence；核對 [requirement／scenario 完整 mapping](implementation-scenario-mapping.md) 與 [Tasks](../tasks.md) Stage G，不再修改辨識邏輯。
- **P2 需要時再讀**：原始 focused logs、四檔完整 ledger、人工／Resume 控制輸出；未變更 Solver 與 25 mm 演算法可先跳過。

Change：`select-complete-corner-brace-body-per-source-group`。審查日期：2026-12-03。範圍為目前 working tree 的實作與五份 delta specs；使用者既有工程政策及 apply 授權不重開。**獨立審查本身只更新evidence，不修改production／tests／main specs或既有資料**；整輪apply的實作修改另依source manifest與受控delta記錄，不將整輪apply描述為read-only。沒有sync／archive。

## 結論

目前 **correctness 與 coherence 檢視未發現新的工程政策缺口或未處理的 code blocker**。實作遵守 admission → source-unit proof／completeness proposal → 同 root 全來源 active Ownership → finite 關係重驗 → actual connection／人工與高程 replay → typed final disposition。未知分組保持原路徑，不給 protected／pending／excluded 新 canonical authority；winner 被真實 blocker 擋住不改選次名。

**Verified with warnings。** 13 requirements／114 scenarios 的實作與 assertions 已逐項對照，四樣本160項驗收、正式GUI suite逐失敗控制、最新metadata focused／完整Y05對照及三模式效能證據均已交付。沒有未處理的實作或驗證缺口；沒有確認B2新增回歸。完整suite非全綠、效能inconclusive、快照及protected Resume限制如下保留。

Tasks已完成 **30／30**。Root已完整核對本報告、strict／status／source integrity並接受verified with warnings，7.6已記錄完成；沒有新增blocker。未自動sync／archive。

## 三維度審查摘要

| 維度 | 已核對證據 | 結論與限制 |
|---|---|---|
| Completeness | 五份 delta 的13 requirements／114 scenarios；122個實際test method連結的AST起始行全有效；四樣本after-final160 checks；正式suite及全部41失敗blocks分類；效能三模式 | 驗證證據已完整；30／30 tasks完成，root最後核對通過，沒有另待實作或測試項目 |
| Correctness | unit proof scope／來源／cross-unit／gap；兩層 global-max ≤1e-6 分數；真共享端板／循環／有限支持；late actual connection 失敗；full admission equality／typed stop projection；人工／Resume 同 state 控制 | 未發現需擴大產品政策的新增問題。原 Body／admission 真值、未歸屬來源、真正 blocker 保留；同碼／同 root 不是刪訊息依據 |
| Coherence | pure grouping／ranking／disposition helpers；operation owner 整合；Workflow late finalization；private runtime data 不序列化；DOMAIN／WORKFLOW／ARCHITECTURE 更新；1,301 immutable hashes | 符合既有 DXF 垂直責任及 staged transaction；無 persistent unit／alias／cross-operation cache，沒有 Solver 變更 |

## G4 來源索引增量的續審

首次draft之後另發現：operation清除後，原typed record只有opaque unit keys／proof kind，無法直接由result查回原GEOMETRY→raw alias→leaf／Block lineage／unit extent。這是G4可調查性的窄缺口，不是正式工程幾何錯誤。[最小摘要增量及獨立審查](independent-g4-source-audit-review.md)已封閉：每root共享frozen source摘要，per-Body保存原selected IDs；不留live owner、不新增schema或authority，compare=False／hash=False保證摘要不影響原decision equality／去重／blocking／cache guard。

[獨立窄focused](tests/independent-g4-source-audit-summary.json) **31／31 passed，7.852 s**；包括6新source-audit、原11disposition、13actual-operation／Workflow、1個Replay隔離目標case。Root另有 [Replay整class](tests/replay-oracle-final-summary.json) **17／17 passed**，兩批有重疊不相加。

Full-suite發現Replay舊測例以任何欄名包含`disposition`一律拒絕，與本change已核准G4私有Body ledger衝突，屬D類contract oracle差異。新assert精確允許唯一private Body欄與正確型別/default/compare/repr，同時遞迴禁止原 `_CornerBraceReplayDisposition` 及原input tuple進入result/report，保留Frozen與report要求，並驗證真正Workflow serializer不洩漏，沒有降低原Replay call-local契約。

四檔160工程checks與已完成的完整suite使用較早metadata snapshot，須保留該版本界線；本增量先由上述focused、serializer、inertness與 [actual18B0 source-only查回](g4-runtime-source-audit-18b0.json)補驗，其後另有下一節最新snapshot的完整Y05工程對照。這不宣稱最終exact snapshot完整4302 suite或其餘三檔formal capture重新跑完。效能仍inconclusive，摘要建置成本未宣稱為零。

## 最新metadata snapshot的完整Y05工程對照

[normal-b2-01完整read＋recognize](performance/normal-b2-01/summary.json)使用最新固定source，`code_snapshot_unchanged=true`、DXF SHA256保持；產生76formal／76relationships／602Bodies／602admissions、CornerBrace正式diagnostics為0。

[metadata delta behavior comparison](performance/metadata-delta-behavior-comparison.json)與核准after-final逐項比較：完整11欄projection exact；World只明確移除新增`_corner_brace_body_dispositions[].selected_source_ids`及`source_audit`兩欄後，其餘所有原欄JSON exact（包含private guard）；Review exact；602筆source摘要structural checks零錯，`passed=true`。這是latest metadata後實際全檔Y05執行，沒有用focused fixture推定全檔相同。

欄數更正：Before／after-final／normal／control的projection均為11個頂層keys，前次文字誤記12；整份dict exact結論不變。Body dispositions的獨立gzip及World私有欄不在projection內。這是derived說明的計數修正，不改原capture或driver，也不影響12個skipped測試等其他數字。

完整repository suite依舊是pre-G4 metadata snapshot，不能與這次Y05全檔對照混稱為最新全套suite。最新normal／instrumented的完整projection、含新audit的World及Review亦exact，memo disabled／invalid requests與query內disable次數均0。

## 效能證據與實際工作量

[正式效能報告](performance/performance-report.md)及[summary](performance/performance-summary.json)保存三個fresh process的實際觀測，三次未與完整suite或其他重型DXF辨識並行：normal read＋recognize **179.595022s**（無observer）、candidate control **120.203882s**、instrumented attribution **124.141492s**。單次normal比candidate control長 **59.391140s／49.41%**，保留這個方向性觀測；不能宣稱加速，也不能定為確定退化。

Candidate control的11欄projection及Review和Before相同，但World新增typed runtime欄、private guard也不同，故`strict_historical_equivalent_control=false`；沒有放寬忽略政策、沒有把它稱為等價歷史baseline。每個模式僅一次，normal／instrumented較大的時間差沒有足夠因果證據，**完整wall time結論維持inconclusive**。

原10640 fragments／2281 supports／1257 Tracks／10118 pairs／602 Bodies與全部admission truths均保留。215 admitted hosts降為76 active Ownership hosts，outlines5614→3876；集中16 roots的155 admitted hosts降為16 active hosts、outlines2134→396。全部215筆admitted的terminal／provenance views仍建立，不能把active host減量當作所有下游等比例加速。Attribution的grouping10.797728s、ranking0.015169s、core3.594141s、contours24.603826s、outlines10.878837s、Ownership adapter43.825142s、provenance view13.100160s、runtime audit0.045638s為重疊inclusive成本，不相加。逐root及實際memo／grouping計數見[phase CSV](performance/phase-costs.csv)、[root phase CSV](performance/root-phase-costs.csv)、[work counts](performance/root-work-counts.csv)、[execution counts](performance/execution-counts-summary.json)；outline loop數只稱機會上界，未假裝成predicate執行次數。

## 已完成的直接與整合驗證

- [正式完整GUI suite summary](tests/full-suite-formal-summary.json)／[原始log](tests/full-suite-formal.txt)：**4302 tests，4217 passed／24 failure methods／10 error methods／51 skipped，4046.723 s**；原始failure blocks為31、error blocks為10，subtest blocks不另當method總數。`successful=false`，不能稱全綠。[正式逐項分類](tests/remaining-failures-triage.csv)及[分類summary](tests/remaining-failures-triage-summary.json)為 **A0／B38／C2／D1 blocks，unclassified 0**；以不重複方法計為B31／C2／D1，沒有已確認B2新增回歸。
- [從正式suite抽出的10個required modules](tests/required-modules-from-formal-suite.json)：**233 methods＝221 passed＋12既有skipped，0 failures／0 errors**。目前Y05七個強化oracle均由正式suite fresh執行通過，不再只有cached assertions。這是完整suite的read-only extraction，不是第二次獨立測試執行。
- [新 helper／active Ownership／disposition／route focused](tests/new-stages-b-c-d-e-summary.json)：68／68 passed，沒有 skip。
- [最終 actual-operation／Workflow integration](stage-e-activation-final.txt)：13／13 passed，12.581 s。包含成功 loser／stop、late connection 失敗、當前關係失效不改次名、不同 root 同碼 blockers、真斜向共板、零 admitted／雙同分、protected authority、stale/current cache、disk Resume、changed-fingerprint Recovery、晚期失敗 rollback。
- [Exact finite adapter／namespace audit](tests/scenario-mapping-finite-summary.json)：17 tests，13 pass／1 failure／3 errors；其中 8 個 finite adapter cases 全通過，明確核對同 carrier 不同有限區間不誤競爭、不同 computed edges 真共享有限支持仍保留反證。
- [正式四樣本驗收](implementation-acceptance.json)：after-final **160／160 checks passed**。Y05 第三層 76 formal，原60全工程欄位／contact 保留，新增16對應事前 mapping；602 Body tuple／602 admission事實、387 stopped payload、H1 8／8 保留。Y29 74／227、Y1A 52／156、Y05第一層65／74，關係、route／legacy 及其他角色原錯誤／ordering 保持。
- [Immutable integrity](implementation-integrity-summary.json)：固定前置1,830檔，1,301 immutable files 無變更，無 missing／unexpected change；DXF、golden、saved corpus、核准 reference 及未授權範圍未改。
- [最新G4 metadata focused](g4-runtime-source-audit-summary.json)／[delta及精確source界線](g4-runtime-source-audit-delta.md)：70／70 focused及boundary13／13通過；獨立31／31與Replay17／17另列且彼此重疊不相加。四檔160工程checks及完整suite使用pre-G4 metadata module snapshot；最新metadata後另有上述完整Y05normal run／11欄＋原World＋Review exact對照，但未重跑整個4302 suite或其餘三檔formal capture。Finalsource hashes由 [最新完整性檢查](implementation-integrity-summary.json)保存，本次獨立讀取比對亦與磁碟一致；這不把舊suite改稱最終exact snapshot。
- `openspec validate select-complete-corner-brace-body-per-source-group --strict`：本 read-only 審查重新執行通過；既有 [strict log](implementation-strict-validation.txt) 保留。Strict 只證明規格結構／格式，不代替實作或全 suite 驗證。

完整 requirement／scenario 索引及逐 testcase line 見 [implementation-scenario-mapping.md](implementation-scenario-mapping.md)，沿用 [Stage A 原始 mapping](stage-a-contract-mapping.md) 的相同 R01–R13／S001–S114 編號。

## 失敗分類與 coverage 限制

1. [原 required focused run](tests/required-focused-summary.json) 是228 tests，213 pass／3 failure／0 errors／12 skipped，不能稱全通過。兩個舊Y05 oracle failure已有批准delta下的強化逐項assertions（原602／原60／新增16／contacts／387事實／原Ownership）；七項 [cached assertions](tests/stage-g-y05-oracle-cached-summary.json)及其後正式fullsuite fresh執行目前七項測例均通過。Evidence helper module-boundary import已修正為owner-module，正式suite boundary13項與metadata boundary rerun13項通過，原failure log保留。
2. 本 audit 的四個 ownership-comparison 非通過有**雙重 B 類既存非 B2 證據**：[封存 B1 正式 GUI triage](../../archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows/evidence/formal-gui/remaining-failures-triage.csv) 已列相同四 testIDs／首失敗點；當前同 fixture [B2-off control](tests/scenario-mapping-pre-b2-control-summary.json) 9 tests 仍5pass／相同1failure＋3errors。三個 `body, = ...` 在L47／65／72因多Body失敗，一個 namespace helper L240 `len(matches)==1` 失敗。沒有降低 assertion 或改 fixture；詳 [控制核對](scenario-mapping-control-review.json)。它們不是通過，也不是這次新選擇政策造成的回歸。
3. Historical Y29 duplicate-Waler fixture 的7個既有 skipped cases 及 historical full-canonical oracle 的5個 skipped cases 保留原理由，不計為passed。S090／S098／S105有通用 exclusion／restore／current-facts assertions；exact historical duplicate-Waler exclusion/replay coverage依現有fixture限制明列，不假造補足。
4. 首次未帶程序 TCL_LIBRARY 的 audit runner 在 Tk init 前停止，0 tests。依 [正式 GUI 程序環境](before/formal-gui-environment.md) 重跑後，真實 Tcl／Tk 8.6.13、win32、root建立／更新／銷毀成功，進入測試主體。未 mock、skip GUI 或修改永久環境。
5. [W3 lifecycle獨立控制核對](independent-w3-control-review.md)證明目前fullsuite與同fixture B2-off控制的完整traceback／完整AssertionError payload逐字exact，且40roots各2calls皆供應unproved selection，exclude／restore均42／42legacy、無body ranking。這封閉archive尚未到達後段assert的歸因缺口，支持此項B類；不是只按同testID，也沒有把control failure計passed。
6. [全41 blocks獨立覆核](independent-triage-review.md)與[正式控制比較](tests/final-failure-control-comparison.json)一致。14方法控制21 blocks中19個完整traceback exact，加ownership4項及W3共24個本輪exact控制。Asset allowlist repr順序差改以Before的7個檔案集合／hash、未改allowlist及讀DXF前assert核對；缺Y29_test及額外bak／第四層檔是C類資料環境問題。另一C類是第四層資產不存在ES-DW。GUI正式及archive同在L154失敗且exception同為509<=458；隔離控制另在L166 widget mapping失敗，**不稱完整控制payload exact**。該GUI fixture無DXF、B2 calls0，test／main source hash與Before同，原首錯及exception有精確歷史證據。D類Replay oracle已按核准私有runtime metadata契約強化驗證且整class17／17通過。

## CRITICAL／WARNING／SUGGESTION

**CRITICAL：0。** 未發現未實作requirement、未處理code blocker或仍缺證的suite失敗。原待辦7.3已由正式效能報告封閉，7.4已由逐項控制分類封閉；7.6驗證報告與mapping已完成，root最後收件核對通過，30／30 tasks已記錄完成。

**WARNING：5項已確認限制。**

1. 完整suite實際非全綠。保留A0／B38／C2／D1原始分類、41 blocks證據及GUI non-exact控制限制；本change不順帶修正既存獨立問題或資產環境。
2. 完整wall time inconclusive。保留normal較candidate control長49.41%的單次方向性觀測，沒有嚴格等價歷史control／重複統計；後續若要效能結論須另設等價基線及重複量測。
3. 正式suite及四檔after-final是pre-G4 metadata快照，最新source用70／70 focused、boundary13／13、獨立31／31、Replay17／17及完整Y05 exact對照補驗；不宣稱最新exact snapshot重跑完整4302 suite或其餘三檔formal。上述批次重疊，不相加。
4. Protected disk Resume fixture無唯一physical mapping時保持requires-review；derived converted formal1→0及原BODY blocker完整明列，資料與authority不變，不保證自動重建canonical runtime facts。
5. 12個既有skipped required cases沒有當pass；S090／S098／S105的exact historical duplicate-Waler fixture coverage仍受原fixture限制，通用current-facts／exclusion斷言已通過，不能冒稱補足原精確案例。

**SUGGESTION：0。** 沒有為本次審查新增無關重構、產品政策或使用者核准流程。

## 其他必須保留的工程邊界

- 完整 wall time **inconclusive**；B1 舊限制保持，不從 active Body 數下降推估全檔速度，不加總重疊階段成本。
- 此 change 選完整本體，不改 25 mm 全列舉、width／midline、visible-length、600 mm extension、Terminal／Ownership winner幾何政策，不把落選判作已證明端板。
- Fresh Y05 有76formal，不表示其他角色錯誤皆解決、整份DXF可直接Complete；其他角色原blockers保持。
- Protected disk Resume 需依原 route重新證明，不能保證重新建立canonical runtime dispositions。具體fixture無 exact physical mapping，derived converted formal1→0；[完整同 state B2-off控制](stage-f-protected-resume-control.json.gz)確認World／state完全一致、helper0calls、保存意圖／高程／authority完整、requires-review及BODY blocker阻擋完成，沒有auto-only promotion，不猜配舊target。
- 目前沒有待使用者重新決定的工程政策；若正式suite出現政策外工程差異，須保存具體案例另行討論，不默改預期。

## 最終狀態

**Verified with warnings：核准scope的實作與驗證已完成，未確認B2新增回歸，沒有需使用者重決的工程政策。Root已核對最終strict／status／integrity，30／30 tasks完成；本報告不宣稱suite全綠或效能提升。未sync，未archive。**
