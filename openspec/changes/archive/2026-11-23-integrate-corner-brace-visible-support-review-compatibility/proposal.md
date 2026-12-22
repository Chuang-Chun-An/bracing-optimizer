## 閱讀導航

- **P0 現在必讀**：本頁快速摘要與不變事項、design D1「正式分流」、D2「人工與舊身分」；spec `dxf-corner-brace-visible-finite-support` R6/R7。
- **P1 實作前閱讀**：Stage E 讀 design D2/D3、tasks 2–3；Stage F 讀 D4、tasks 4；接線讀 D1/D5、tasks 5–6。
- **P2 需要時再讀**：planning-evidence 的既有 B1/B2 與 Change 2 證據索引。已驗證的 exact union、D2/D3、terminal/ownership 演算法可先跳過，不重新設計。

## 最終狀態（2026-11-23）：27/27；accepted with documented runtime cost，未archive

**Performance measurement and review completed; accepted with documented runtime cost.** 使用者明確接受Y29 median 7.367→8.477秒（約+1.11秒）、Y1A 5.140→7.022秒（約+1.88秒），Y05第一層13.500→13.427及第三層136.193→135.896秒接近持平。這不是普遍加速或performance無退步；舊未通過gate與全部48／32筆樣本原檔保留。未擴大producer→consumer lifecycle重構。

本次新跑final regression為993 pass、0 failure/error（consumer929＋core49＋oracle15）；9 Tcl method skips、1 class setup skip及2個未執行methods分列。四檔新跑legacy/mixed完整World／Review／debug逐欄位exact符合核准reference。實際canonical/fallback為40/2、26/0、4/93、67/82；corecalls40／26／4／67，fallback逐root皆0。Y05第三層正式為60 CornerBrace／277 body evidence／60 assessments／290 diagnostics；隔離full-canonical 513／290／213只作oracle，不套到正式mixed。新版Y29使用固定1298b84c…e63完整新版輸入，Y29_test正式排除。

本輪未改production或tests；只更新三份正式文件及本change收尾artifacts。C1 scope／authority與C2幾何／ownership政策不變，core有先前授權私有reuse實作diff，不能宣稱byte不變。原manual／value、pending/excluded、高程、confirmation、fingerprint及Resume安全通過；無新schema／serializer欄位或persistent alias/cache。完整性與GUI限制另列。已具備進入archive流程的條件，仍停止等待final review，不自動archive／sync main specs或操作真實Project。

單一最新證據入口：[最終報告](../../../tmp/corner_brace_change3_accepted_cost_final_20261123/report.md)。Scope、11 requirements／64 scenarios、strict、implementation verification及archive prerequisite均在同目錄；本輪開始前全部artifacts與三份docs原bytes保存在artifacts-and-docs-before。以下舊狀態及planning流程是各日期歷史，不能取代本段最新驗收。

## 快速摘要

**歷史驗收（2026-11-22）：22/27；correctness通過，performance gate停止。** 四份同輸入完整controls／52個Y1A完整formal records及v4 regression通過：core49、oracle15、consumer899，合計963 pass、0 failure/error；9 Tcl method skips、1 class setup skip及2個未執行methods另列。四檔各4組、共32個fresh-process配對樣本全部保留；Y29呈可重現退步，依Task6.3停止完成宣告等待review，不改core／加cache補KPI。正式docs未更新，6.3–7.3未勾選，未archive。最新證據入口 [Tasks 6–7繼續驗收](../../../tmp/corner_brace_change3_restore_acceptance_20261121/report.md)。

**已接受的Stage5歷史（2026-11-20）：20/27；tasks 5.1–5.4 通過。** 當次149 roots為67 canonical／82 legacy，67次正式core呼叫、fallback全0；完整World／Review／debug與同輸入legacy before exact一致，60／277／60／290保持。67 canonical roots均未形成body，不代表已取得Y05效能收益。完整證據集中 `tmp/corner_brace_route_activation_20261120/report.md`。未進tasks6–7、其他三份standalone controls after、performance或archive；無新產品／schema決策，停止等待review。

<details>
<summary>歷史 Task 3.1 trace-input 停止點（已由使用者分組驗收決策解除）</summary>

**當輪進度（2026-11-20）：7/27；Task3.1 runtime trace驗收輸入待review。** Task3.1本輪完成104筆before與exact physical-support／明確relationship對照，104筆皆唯一；這不是operation-local runtime transition通過。104筆分屬52筆歷史Y29_test saved corpus與52筆Y1A；既有portable corpus沒有當次typed raw／leaf／transform／authority view或live token，歷史scope decision摘要亦不能充當當次proof。Y1A可由現有正式輸入產生當次trace；52筆歷史Y29_test在正式DXF已排除且不得從saved geometry重建raw identity的界線下，尚無已核實可用的完整runtime trace輸入，不能猜造fixture或把Planning104/104當runtime證明。因此在production接線前停止，Task3.1未勾選、進度仍7/27；未進3.2／F／activation。這是驗收provenance輸入缺口，不是已證明saved target不唯一或需要schema migration；不重開B1/B2、不更改排除或產品政策。下一步需review這52筆的完整可用trace證據來源／驗收範圍，不能自行恢復、替代或測試Y29_test DXF。完整逐筆證據入口 `tmp/corner_brace_stage_E_elevation_owner_20261120/report.md`。

</details>

- Change 1 已提供同 scope proof；Change 2 已完成未接線的 canonical finite-support core。**Stage F before全部legacy；本輪已依當次proof啟用canonical／legacy mixed route**。
- Change 3 沿已核准順序完成 Stage E 人工／高程／Resume 相容性，Stage F 正式診斷 producer，再以完整 proof 接通正式路徑。
- Physical target 是同 root／authority 下的實體有限支持與 body 角色；原 fragments 完整保留作 provenance，不再提供重複幾何票數。舊人工決策只接受可證明的唯一一對一續接。
- Protected、pending、excluded、unknown 或 proof 不完整者整 root 保持 legacy。Fallback 的 R7 僅判斷 unresolved candidate consolidation 是否產生正式 user-facing duplicate warning；不改原 geometry／body evidence 或任何工程結果。
- **目前Stage E／F、正式接線及四檔controls均通過；tasks27/27。** Performance依2026-11-23明確review接受已揭露成本，不宣稱全面加速；未改golden、DXF、既有main specs或前置archives。

## 現況與目標

| Before：最新已封存產品 | After：本change已驗證的分支契約 |
|---|---|
| 所有正式入口 canonical calls = 0 | 只有當次完整 proved、active、auto-only 的 root 可進 canonical；其他整 root legacy |
| Body signature 仍含 fragment-sensitive evidence | Canonical body 以可檢查的 physical payload 定身分；既有人工 record／數值與 fingerprint 權限保留 |
| 通用近軸線 dedup 可合併 unresolved interpretations 並產生 user warning | Canonical 保留非等價 hypotheses；fallback 完整保留原 geometry／body evidence，只依 structured evidence 區分正式 duplicate warning 與非正式候選 consolidation |
| Y05 第三層正式 legacy 為 149 roots／60 braces／277 body evidence／60 relationships／454 diagnostics | 正式新結果由**實際分流逐 root**決定；全 canonical 513／60／60／290 僅隔離 oracle，不硬套正式或 protected 資料 |

## 主要流程

1. 固定 Change 1／2 完成證據、最新 legacy reference 與既有 B1/B2 核准契約。
2. Stage E：既有 repair、relationship selection、elevation、confirmation、exclusion／restore、Resume consumers 通過唯一 mapping／人工保護驗收。
3. Stage F：producer 區分正式重複構件、未解 body interpretations 與純 debug consolidation，完整驗工程問題／owner／順序。
4. E/F gates 通過後，才在既有 Importer 邊界依當次 proof 原子分流；staged rebuild/replay 成功後沿既有 Workflow 採用。
5. 分別驗完整 canonical oracle、真實 proved/fallback 混合輸出、四檔 controls 與人工 state；correctness 後才量正常 wall-time。

## 不變事項

人工最高權限，原 record、pending/excluded intent、數值及明確 Waler/Strut target 不猜配、不被 automatic 覆蓋。Scope producer／authority 政策不改；Change 1 的當前 67 proved／82 fallback 是保留的 snapshot，不是 runtime allowlist。DXF fingerprint、changed-content recovery、staged transaction、既有清除／重新指定維持；不新增 CornerBrace withdraw。

不改 exact union、representative exact squared-length ranking、100mm continuous seed、selected-only common frame／unique finite-length weighting、terminal 或 ownership 政策。保留全部合法 pairs、contours、競爭證據及 hard gates；legacy branch 保留原 float 行為。沒有 schema／persistent cache／public feature flag／UI／通用 identity framework／跨 root 合併。

Legacy fallback 的原 fragments、RailTracks、body hypotheses／原 body evidence、width、handles、boundaries、selection、terminal、ownership、relationships 均保持；不能用 canonical physical identity 重新合併 legacy bodies。不得刪除 BODY_UNRESOLVED／競爭 hypotheses／ownership evidence，不搬 warning root／owner。只有 structured evidence 足以證明該事件是非正式 unresolved candidate consolidation 時，producer 才可不產生相應正式 duplicate warning；無法證明即保留原工程證據及原 warning、停止該 producer 驗收，不使用 code／root／handles 名單事後刪除。

## Change 2 前置驗證（2026-11-20）

實際依賴為 `openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core/`（archive ID 同目錄名）。唯讀核對其 [implementation verification](../archive/2026-11-19-build-corner-brace-canonical-finite-support-core/implementation-verification.md)、26/26 tasks、boundary／剩餘 regression、五檔正式 after 與 exact-equivalence、正式 calls=0、serializer／人工 state 證據，並確認9份 archive 檔案與封存前 manifest 逐檔相同；不以 Stage D proof 代替最終驗收。

完整索引及 archive tree SHA256 見 `tmp/corner_brace_change3_prerequisite_review_20261120/prerequisite-verification.json` 與 planning-evidence。本依賴已核實，不因舊19/26停止點重新改寫 Change 2；前置核對當時尚未Apply；目前本change的27項tasks驗收見本頁最新狀態及implementation-verification。

## Why

本子change已完成核心與人工state、工程診斷及正式Review的安全接合，僅啟用具當次實際資格的roots；離線全canonical結果仍不能當正式分流資格。

## What Changes

- **BREAKING recognition representation／diagnostics**：合法 canonical scope 採 visible finite support；fallback 僅收斂已證明的候選 consolidation warning，不改其原幾何或 body evidence。變更須逐工程 subject 與 provenance 驗收，不能把 canonical 的允許差異擴及 fallback。
- 將穩定 physical target 與一次性 legacy mapping 接入既有 consumers，無唯一證明時保留原人工及高程、阻止該 subject automatic 採用並要求 review。
- 拒絕缺政策／當前 context proof 的舊 derived cache，沿既有隔離 rebuild/replay 恢復，不清除原 state、不繞過 fingerprint。
- 完成 scope-gated activation 與分支別 correctness／正常 wall-time 驗收；不承諾硬性加速百分比。

## Capabilities

### New Capabilities

- `dxf-corner-brace-visible-finite-support`：承接父 planning 已核准的 R1–R8，定義正式 visible-support 不變性、人工／高程續接、diagnostics 與效能透明；不重新選政策。

### Modified Capabilities

- `dxf-corner-brace-normalization-scope-proof`：僅修改 R6 消費邊界，將已交付 metadata-only 的全 legacy 限制收斂為完成整合 gates 後的 guarded consumption；R1–R5 producer／authority 不改。
- `dxf-corner-brace-canonical-finite-support-core`：僅修改 R8 未接線限制，允許通過本整合 gates 的正式 caller；R1–R7／R9、演算法與已封存證據不改。
- `dxf-corner-brace-occluded-rail-recognition`：沿父 delta 修改「完整候選必須全部列舉並優先於遮蔽 fallback」，接 continuous seed、selected-body common frame 與 finite-support 輸入，保留所有既有 scenarios／工程 gates。

## In Scope

Stage E→F→最小正式接線、既有 consumers／serializer 相容驗證、portable B1/B2 references、proof-normalized 完整比對、四檔 regression／controls、最後 performance evidence 與已驗證 long-term truth 文件更新。細節以 design D1–D6 為單一入口，raw evidence 只在 planning-evidence 索引。

## Out of Scope

重新實作 B–D core、修改 Change 1 producers／authority、重新開啟已解除 B1/B2、遷移 schema、通用 alias registry、背景／persistent cache、新 UI／API／withdraw、Domain／Solver 程式、跨 root／scope union、近似幾何、刪 candidate／cycle、ownership resolver／selection／memo／LRU 改寫、其他 predicate cache、真實 Project 的 adopt／commit 與自動 archive。

## Impact

沿既有 `dxf_import` recognition→Importer→Workflow ownership，不改架構依賴方向；實際模組／相鄰 tests 見 design「Architecture Alignment」。實際授權runtime／tests接點與本輪三份docs收尾diff由最終scope manifest逐檔列出；外部dirty changes另行隔離。

本change已完成正式DXF recognition／Review派生資料接合，並在驗收後最小更新DOMAIN §4.9、WORKFLOW人工續接／Resume及ARCHITECTURE evidence邊界；Solver工程政策不變。目前不需要 schema migration，但不可由未驗證範圍推論全面免 migration。

## 待決事項與停止條件

沒有重新開啟的產品政策選擇。正常容器／私有 helper 接合是 implementation detail；正式混合輸出的逐筆 expected 是未來驗收產物，不能在 Planning 編造或指定總數。若發現真實 payload 缺欄位而不能唯一重建、新人工權限風險、核准 core／工程 expected 矛盾，停止並列具體證據供 review；不得以 fallback 或改 golden 掩蓋 correctness failure。
