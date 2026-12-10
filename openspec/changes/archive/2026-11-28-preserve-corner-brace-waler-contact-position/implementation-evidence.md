# Implementation evidence

## OpenSpec validation and verification

- `openspec validate preserve-corner-brace-waler-contact-position --type change --strict`：通過，change artifacts 結構與 scenarios 有效。
- `$openspec-verify-change`：已完成 implementation mapping、task completeness、requirement／scenario coverage 與 D1–D7 coherence 檢查；完整報告見 [verification-report.md](verification-report.md)。
- 驗證結論：current-source fixture／mapping drift已依使用者核准的新版Y05／Y29正式資料閉環；目前剩餘阻擋是既有pre-Ownership admission phase order沒有在current runtime成立，因此change保持in progress，不archive。

## 閱讀導航

- **現在必讀（P0）**：本檔的「Consumer ledger」與「Persistence boundary」。
- **實作前閱讀（P1）**：修改 resolver 時讀 `design.md` D1–D6；判斷驗收時讀 `tasks.md` Group 6。
- **需要時再讀（P2）**：Y05 原始根因明細在 `tmp/y05-corner-brace-root-cause-20261127/y05-h300-relationship-identity-report.md`。

## Consumer ledger

本表由 `rg` 搜尋 `_CornerBraceFiniteMember`、`_CornerBraceFiniteRelationship`、`waler_source_handles`、`waler_subject` 與 `relationship_assessment` 後逐筆核對 production 路徑所得。

| Consumer | 目前讀寫語意 | Contact-position change 所需契約 | Exact Waler target？ |
|---|---|---|---|
| `corner_brace_activation.py::_measure_admissions` | 將 current active Waler／Strut candidate 投影成有限 member，呼叫 pure admission | 傳入 normalized handles、Waler durable subject、usage／elevation／authority scope 與 finite line；不得自行 grouping 或排名 | 否，只產生 position evidence |
| `corner_brace_recognition.py::_probe_corner_brace_finite_relationships` | 建立 Waler×Strut finite relationships | 先依 scope、有限交點、方向、共線與正 overlap 分組，再依 selected-support Waler 側端點選唯一最近 position；tie 維持多解 | 否 |
| `recognition.py::_refine_corner_brace_axis_intersections` | Admission 後再次查 current active facts並建立 formal assessment | 使用同一 pure resolver；只接受相同 saved position、相同 Strut identity、仍為唯一 relationship | 否；single contributor 才投影 exact target |
| `corner_brace_diagnostics.py` | 判斷 formal／unresolved consolidation evidence | multi contributor 以一個 position 顯示全部 contributors；不得要求 singular handles 才視為 formal | 否 |
| `corner_brace_repair.py` replay／body relationship selection | 以 provenance 或 assessment 找唯一 Waler target | 人工 provenance 繼續要求 exact durable target；multi-contributor automatic position不得轉成 repair target或預選第一筆 | 是；缺少時保守 review |
| `waler_split.py::_target_dependencies`／`committed_split_facts` | 在 mutation 前保存 committed exact Waler relations | single contributor 維持既有保護；若目標屬於 multi-contributor position，split eligibility 必須阻擋 | 是 |
| `waler_split_relations.py::transfer_assessment` | 將被切割的 exact Waler subject 一對一轉接至 child | single contributor 可依有限接點唯一轉接並更新 runtime evidence；multi contributor 不得 first-match | 是 |
| `models.py::CornerBraceBodyRelationshipAssessment` | 公開 runtime/debug assessment，已有 singular `waler_source_handles`／`waler_subject` | 僅在 position 恰有一 contributor 時填值；multi contributor 保持空 singular target | 條件式 |
| `importer.py` result materialization | 從 evidence candidates 建立 formal CornerBrace、assessments與 runtime result | 另收集 private body-signature→position mapping；不得寫入 Project／Review schema | 否 |

搜尋亦找到其他 `waler_source_handles` 使用者，但它們屬於 Strut／Brace terminal、double-Waler contact、initial zoning或一般 Waler identity，不讀 CornerBrace assessment，故不在本 change 修改。

## Persistence boundary

- `DXFImportResult.to_debug_dict()` 會輸出既有 `corner_brace_relationship_assessments`，Review `serialize_review_state()` 以此作 debug snapshot；因此完整 multi-contributor position 不可新增為 assessment dataclass欄位。
- 完整 evidence 存於 `DXFImportResult._corner_brace_contact_positions`，和既有 `_corner_brace_admission_evidence` 一樣為 `repr=False, compare=False` 的 runtime field，`to_debug_dict()` 明確不輸出。
- single contributor 可使用 assessment 已存在的 `waler_source_handles`／`waler_subject`，沒有新增 schema key。
- Project materialization只讀 formal member／connection row；private position mapping不參與 Project serializer。
- focused test `test_runtime_contact_position_is_absent_from_debug_serialization` 已證明 runtime mapping存在但不出現在 debug／Review payload入口。
- 沒有 consumer 迫使系統永久保存一個虛構的單一 Waler ID；需要 exact target 的 repair與split均可保守阻擋。

## Baseline and current Y05 H300 state

- Source SHA-256 為 `92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec`，與 2026-11-27 root-cause evidence 完全相同。
- 使用者已核准目前Y05／Y29為正式資料；mapping、fixture identity、共同76 roots及H350對照見 [current official DXF baseline review](evidence/current-official-dxf-baseline.md)。
- Current Y05 exact projection fixture gzip SHA-256為`df050d89ce10e191b494bd1dc109d7a4d88e7af5ff94469929fa6c256235f9ed`（解壓payload為`cadcad53b151d76e7682f442e8f688d4af034b0061b37940a01ec305da0ad867`）；它固定完整509 Bodies／admissions、60 formal／relationships／positions、136 diagnostics與76 admitted-only Ownership debug，不只固定數量。
- Fresh recognition 產生 60 formal CornerBraces、509 structured Bodies、509 admission records、60 relationship assessments與60 contact positions。
- 60/60 H300 的 selected supports、midline、width、visible lengths、Waler contact point、single contributor durable subject與Strut identity逐筆符合 root-cause reference；Formalization assessment亦保留同一 Waler subject。
- 全檔沒有 `current_active_relationship_changed`。342個未通過 admission 的 Body 均保留structured stop evidence；其中60個formal roots依既有root-level語意發布120筆`CORNER_BRACE_ADMISSION_STOPPED`，16個已由`CORNER_BRACE_BODY_UNRESOLVED`阻擋的roots不重複發布逐Body訊息。
- 完整逐支資料見 [Y05 contact-position verification](evidence/y05-contact-position-verification.json)；驗證腳本不修改 DXF、golden或saved corpus。

## Verification log

- `tests.test_corner_brace_visible_body_admission`：34 passed。
- Task 1.3指定四個modules：62 tests通過、5筆歷史149-root oracle skip。
- Task 5.2 diagnostics modules：通過；current 76-root exact projection驗證position contributors、owner、handles與ordering。
- `tests.test_corner_brace_route_activation`加 lifecycle handoff：19 passed。
- manual replay／source restore／Review compatibility：64 passed。
- Waler split與relation transfer：12 passed；multi-contributor position 明確阻擋 split。
- Double-Waler recognition：19 passed。
- CornerBrace occluded recognition：30 passed、7 skipped（舊 Y29 fixture unavailable）。
- 舊149-root／Y05 `20DF`／Y29 layer mapping drift已由核准的current-source baseline處理；`tests.test_dxf_input`為78 passed、2 skipped，current Y05／Y29 focused組為29 passed、5筆歷史skip。
- 剩餘3個OwnershipWorkflow failures不是fixture數字漂移：current flow讓stopped Bodies先進Ownership，產生4筆suppressed Bodies，restore案例則由預期5筆structured evidence變成1筆。這與已成立的visible-body pre-Ownership契約衝突，未降低assertion或在本change改寫phase orchestration。
- Task 6.3完整命令：158 tests／359.895 s，3 failures、12 skipped、其餘143通過；失敗僅為上述3個OwnershipWorkflow案例，contact-position、current Y05 baseline、Review、occluded recognition、Waler split及19個double-Waler tests均通過。
- Fresh Y05完整 recognition wall time為164.944 s；同一執行的contact／position／relationship數為509／60／60。不同source hash的舊performance資料不作前後速度比較。
- Pure resolver microbenchmark見 [contact resolver performance](evidence/contact-resolver-performance.json)：single position中位數69.9 µs/call，near＋far 212.8 µs/call，同位置雙contributors 185.9 µs/call。僅掃描Body當次current finite contacts，沒有全圖scan、persistent cache或cross-operation state。
- `docs/ARCHITECTURE.md`已補上finite contact-position grouping、唯一最近Waler位置與same-position revalidation；`DOMAIN.md`、`SOLVER.md`、`WORKFLOW.md`沒有本change新增truth，未修改。

## Current-facts late activation correction

- 失敗基線固定為3個`OwnershipWorkflowTests`：closed polyline與disk resume各出現4筆不應存在的suppressed Bodies，elevation exclusion／restore只回復1筆而非5筆structured evidence。
- 根因是canonical root在Importer早期role traversal以全部provisional Bodies先計算Ownership，晚期`shadow_admissions()`只附加admission evidence；因此4筆stopped Bodies已先作為Ownership competitors。
- 修正後early phase仍建立原route的deferred geometry與來源索引；`_resolve_waler_contact_geometry()`取得完整current Waler／Strut facts後，原子執行admission、admitted-only Ownership、candidate projection與Formalization。
- Canonical route重用`_canonical_finite_ownership`；protected Resume維持原`legacy` route身分及原legacy recognizer呼叫，只在operation-local current facts完整後使用既有legacy Ownership adapter。Unknown、excluded、non-unique、degenerate與6個legacy composite routes的資格沒有放寬。
- Late candidate依原body signature接回early dedup建立的`elevation_sources`；raw geometry、4筆stopped evidence、source handles、diagnostic owner與ordering仍保留。Ownership debug在late computation完成後以同一assessment刷新，不再顯示早期provisional suppression。
- 三個原失敗案例全部通過；`tests.test_corner_brace_route_activation`、`tests.test_corner_brace_visible_body_admission`與三個Ownership workflow案例共54 tests通過。Protected／unknown／excluded／non-unique仍保持whole-root `legacy`，nonfinite／degenerate fallback仍呼叫legacy一次且不進canonical core。
- Current Y05逐欄比較結果：509筆admission identity／verdict／reason完全相同，60 formal、60 relationships與60 contact positions完全相同；222個前段停止Body移除舊early Ownership產生的`terminal_plate_evidence`，76筆Ownership debug改為admitted-only assessment。這兩類差異皆是spec要求的phase修正；H350的16個真正Ownership ambiguity roots仍為unresolved，沒有handle或H300特例。
- Stage counts為509 provisional Bodies、167 admitted、342 stopped、60 formal與16 unresolved roots。Canonical focused test以mock證明early Ownership呼叫為0、late activation後每root為1；Y05有76筆late Ownership debug，沒有第二份provisional assessment。程式只掃描各Body當次current finite contacts，沒有新增全圖overlap scan、persistent cache或cross-operation state。
- Fresh Y05 exact recognition實測為189.698–296.954 s（同一正式source、不同機器負載）；最終158-test regression為437.342 s。此範圍只作本change成本紀錄，不外推固定加速。
- 完整指定回歸最終結果為158 tests、146 passed、12 skipped；skips為5筆已由正式76-root基線取代的歷史149-root oracle與7筆缺失的舊`Y29_test.dxf`案例。新版正式Y29第一層實檔的multi-body／Ownership regression通過；Y1A W2 split的26組CornerBrace relations亦通過。
- `openspec validate preserve-corner-brace-waler-contact-position --type change --strict`通過；proposal In／Out of Scope、design D1–D8、delta spec與tasks schema一致。

## Final verification report

| Dimension | Result |
| --- | --- |
| Completeness | 27／27 tasks完成；1個modified requirement與34個scenarios均有production path及測試證據 |
| Correctness | current-position grouping／nearest selection／revalidation、admission-before-Ownership、unresolved blocker與runtime-only persistence boundary均符合delta spec |
| Coherence | 實作遵循design D1–D8及既有Infrastructure／Workflow ownership；Architecture已同步，Domain／Solver／Workflow truth未變 |

- **CRITICAL：0。WARNING：0。SUGGESTION：0。**
- `_probe_corner_brace_finite_relationships()`負責finite position grouping與唯一最近位置；`activate_deferred_roots()`在current facts完整後依序執行admission與單次admitted-only Ownership；Formalization使用同一position evidence重新驗證。
- Runtime contact mapping保持private且不進`to_debug_dict()`／Project／Review persistence；manual repair與Waler split需要single exact target時維持保守阻擋。
- Y05 exact fixture、Y1A 26 relations、新版Y29第一層實檔及158-test regression（146 passed、12 skipped）均通過；未發現未解consumer、非預期formal／unresolved差異或持久化影響。
- 全repo `git diff --check`只回報使用者核准新版Y05 DXF內既有文字尾端空白；本change的Python、tests、OpenSpec與Architecture路徑之scoped diff check及compileall均通過，未修改DXF內容。
- Verification結論：implementation與planning artifacts一致，可供後續archive；本輪依指示不執行archive。
