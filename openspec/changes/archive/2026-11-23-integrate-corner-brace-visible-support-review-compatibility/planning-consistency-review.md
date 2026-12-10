## 閱讀導航

- **P0 現在必讀**：結論、依賴與 contract 對照；本頁不取代 design／spec。
- **P1 實作前閱讀**：當前 Stage 的停止／回復、tasks group 與 planning-evidence 來源；先 E/F，最後才正式接線。
- **P2 需要時再讀**：tmp 完整 JSON／原始 corpus／ranking390與首次失敗 logs 可先跳過，全部保留。

## 最終狀態（2026-11-23）：27/27；accepted with documented runtime cost，未archive

**Performance measurement and review completed; accepted with documented runtime cost.** 使用者明確接受Y29 median 7.367→8.477秒（約+1.11秒）、Y1A 5.140→7.022秒（約+1.88秒），Y05第一層13.500→13.427及第三層136.193→135.896秒接近持平。這不是普遍加速或performance無退步；舊未通過gate與全部48／32筆樣本原檔保留。未擴大producer→consumer lifecycle重構。

本次新跑final regression為993 pass、0 failure/error（consumer929＋core49＋oracle15）；9 Tcl method skips、1 class setup skip及2個未執行methods分列。四檔新跑legacy/mixed完整World／Review／debug逐欄位exact符合核准reference。實際canonical/fallback為40/2、26/0、4/93、67/82；corecalls40／26／4／67，fallback逐root皆0。Y05第三層正式為60 CornerBrace／277 body evidence／60 assessments／290 diagnostics；隔離full-canonical 513／290／213只作oracle，不套到正式mixed。新版Y29使用固定1298b84c…e63完整新版輸入，Y29_test正式排除。

本輪未改production或tests；只更新三份正式文件及本change收尾artifacts。C1 scope／authority與C2幾何／ownership政策不變，core有先前授權私有reuse實作diff，不能宣稱byte不變。原manual／value、pending/excluded、高程、confirmation、fingerprint及Resume安全通過；無新schema／serializer欄位或persistent alias/cache。完整性與GUI限制另列。已具備進入archive流程的條件，仍停止等待final review，不自動archive／sync main specs或操作真實Project。

單一最新證據入口：[最終報告](../../../tmp/corner_brace_change3_accepted_cost_final_20261123/report.md)。Scope、11 requirements／64 scenarios、strict、implementation verification及archive prerequisite均在同目錄；本輪開始前全部artifacts與三份docs原bytes保存在artifacts-and-docs-before。以下舊狀態及planning流程是各日期歷史，不能取代本段最新驗收。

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

## 結論與本輪邊界

收尾另觀測到Y29第一層DXF由本輪起始hash 94a6b189...變為1298b84c...並出現.bak；未由本輪操作寫入/還原/替換。實際測試結果屬較早載入的程式與輸入snapshot，不能當作當前完整checkout驗證；最終scope與input integrity gates均未通過。2.4保持未完成，不進3.1。

**最終驗證邊界**：6/27、2.3功能證據完成；2.4因Y29原輸入error及最後workspace scope gate失敗而未完成。最後scope review另發現本輪修改操作未觸及的importer.py及test_dxf_input.py晚期異動；保留hash/diff、不還原、不納入本change，也不宣稱目前整個checkout已完成驗證。

**最新Stage E補充**：已依本輪授權同步design D2、visible R6與tasks 2.3：template saved side使用既有manual/reference payload，current side保留operation-local source/leaf/authority及有限工程驗證；body-selection仍要求完整saved/current body mapping。Canonical eligibility不放寬。Pending template只有新operation唯一manual replay成功才可解除，restore本身不解決pending；private helper/fixture/dispatch修正可在保留失敗後同Stage完整重驗。最新測試及workspace drift索引在 `tmp/corner_brace_stage_E_template_replay_20261120/report.md` 與implementation-status；以下prerequisite／Planning-only段落為原核對歷史，不是當前Apply進度。沒有啟用Stage F或canonical route。

2026-11-20 prerequisite與planning consistency複核：Change 2實際已26/26完成並封存於 `openspec/changes/archive/2026-11-19-build-corner-brace-canonical-finite-support-core/`；9份archive檔案與封存前manifest一致，tree SHA256為`74c3b0eebc9207a1e6791d7a3b65f6e90d367df1691f36774aa59b3dbc395e46`。原19/26是已保留的before停止點，後續boundary／regression／五檔／scope／verification milestone依序完成；完整索引見新目錄 `tmp/corner_brace_change3_prerequisite_review_20261120/` 的report與JSON，不以Stage D proof代替整體驗收。

Change 3已按核准名稱建立，現僅修訂前置依賴文字與fallback R7限界。**本輪只有 prerequisite verification／Planning，沒有 Apply 或 implementation-ready 宣告。** 所有27個implementation tasks未勾選，沒有跑產品tests／recognize／performance／adopt／commit／archive，沒有更動production／tests／golden／DXF／既有main specs／父change或前置archives。

B1/B2核准政策不重開；目前沒有需要使用者新增選擇的產品Blocking直接證據。未來Apply仍須新的明確授權，mixed-route expected、相容consumer實作、regression與walltime全未執行，不能因CLI artifacts齊全或strict通過稱已可部署。

## 依賴與 contract 對照

### 本輪一致性補充：subject disposition與真實template regression

Design D2／visible R6區分input membership與report label，pending/excluded不洗active；scope/core/physical identity/serializer政策未變。完整兩方向ambiguity fixture與subject-isolation focused通過，只有private consumer membership檢查修正，不改原raw順序或coverage。Source-exclusion完整gate在82/86失敗：11筆真實reference_template的Workflow replay不能由直接reconstruct測試代替。Proposal、tasks、implementation-status與planning-evidence統一維持5/27、2.3停止／2.4未開始，原expected/archives/core/oracle保留，strict不代表產品gate已過。詳細缺口只在本輪report，不在多份文件複製raw。

### 最新一致性補充（2026-11-20，非完成宣告）

本輪核准的trace-only契約已同步design D2、visible R6與tasks 2.3前置gate：可記錄protected/pending/excluded/unknown真實trace，不授予proved scope或canonical bundle，不新增persistent欄位，先handoff後replay。Proposal／implementation-status／planning-evidence統一目前5/27與2.3停止狀態；詳細證據集中新handoff report，不複製全部raw。原Change1/2 bridge/spec/core政策不改，B1/B2不重開。Handoff gate通過不能取代replay：最後4-test矩陣2 failures，2.3/2.4未完成，不具Stage E completion或activation readiness。下文原27項未執行／Planning-only是先前日期紀錄。

| 檢查 | 收斂結果 | Requirement／task |
|---|---|---|
| 前置依賴 | Change1 scope及Change2整體最終驗收已完成／archive；實際Change2路徑與9檔hash、26/26、boundary／regression／五檔exact／calls0／serializer均已核對，非只B–D proof | V R1–R5；1.x |
| 現況正確 | 67 proved／82 fallback、正式legacy60／277／60／454；父0/149只是歷史 | D1/D5；1.1、5.4 |
| 接線順序 | E target/elevation/confirmation/Resume→E gate→F producer／完整oracle→F gate→正式分流→controls／performance | S R6、C R8；2–6 |
| 未接線舊spec | scope R6／core R8以MODIFIED顯式承接gated activation；原requirement識別標題及全部原scenario名稱保留，不讓歷史全legacy限制與新route內文互相矛盾 | 兩份bridge delta；5.x |
| scope／核心政策 | scope R1–R5與core R1–R7/R9未修改；不能因mapping唯一讓protected進canonical | V R1、S R6；5.1 |
| 既定D2/D3／terminal | 新visible R1–R8與occluded修改承接父已核准內容；exact squared-length representative／selected-onlyframe／rootselection／完整ownership契約不變，不擴390allowlist | V R2–R5、O 完整候選；1.3、5.2 |
| 人工最高權限 | 同root/authority、role、exactphysical支持及明確relationship唯一1→1才續接；原record／值／trace保留，無唯一則pending/requires-review，禁止automatic覆蓋 | V R6；2.x、3.x |
| 高程／confirmation | 104筆legacyowner從既有resultbindings到reconcile，非localalias；完整工程確認不因key同而沿用 | D3；3.1–3.2 |
| Resume／來源authority | 7 cached fixtures＋10 API fixtures、11template與104records，守same/changedfingerprint、兩方向context變動，無新withdraw／schema／persistentcache | V R6、C R8；3.3–3.5 |
| Producer | Canonical保留非等價unresolved body；fallback保留原geometry／fragments／tracks／body hypotheses／width／handles／boundaries／selection／terminal／ownership／relationships／BODY_UNRESOLVED，R7僅控制有structured證明的候選duplicate warning emission；證據不足保留原warning與原工程證據並停producer驗收，不canonical identity合併／不刪證據／不UI過濾／不按code/root/handles名單刪除／不搬owner | V R7；4.1、5.4、6.1 |
| 全oracle對正式輸出 | 149／10,071／442＋72／1,702／513／60／60／290只屬全canonical完整oracle；正式mixed逐rootproof/calls/geometry驗，不預填總數 | V R8、C R9；4.3、5.4、6.1 |
| 三focusroots | 全canonical178D／18AF／19D4仍31／15／25 competing、unproved、0formal／relationship；fallback按真實legacybranch驗，不借oracle強制修改 | V R7；4.3、5.4 |
| Provenance與IDnamespace | 只用已驗一般physical finite proof normalization；root/role/exactinterval/atomiccoverage/用途齊全，不刪segmentIDs或只比geometry | V R5；1.3、5.2 |
| Serialization | 無新version/field/schema；既有signature內容依法可變，原人工值／payload不改；runtimeguard及bundle不能洩漏debug/persistence | V R6、C R8；3.3、7.2 |
| Architecture／truth | 沿DXF現有owners，automatic不反向依repair；未來實作成立後才最小更新Domain4.9／Workflow／Architecture | design Architecture Alignment；7.1 |
| Stop／rollback | correctness bug不是正常fallback；撤本change staged/route組、原live state不變，不resetdirtytree、不清人工或重寫golden | D6；每task停／回復 |
| 效能 | correctness後至少3組正常walltime平衡配對、全部樣本／GC/process條件，無硬百分比／無其他cache或刪候選 | V R8；6.3–6.4 |

## Spec 與 artifact 完整性

四份delta：新visible-support8requirements，以及scopeR6／coreR8／occluded完整候選各1個MODIFIED requirement；全部共11requirements、57scenarios（本輪R7新增2個fallback正／負情境）。原scenario無刪除；V只細化R7，scope/core同步fallback限界，其他規則與occluded delta不變，不動既有producer／core policies。父change是aggregateplanning，不在本輪勾選或重複Apply；新child承接E/F，不修改前置archives。

所有artifacts開頭有P0/P1/P2閱讀導航。Tasks按1→E→F→route→controls/performance→review排列；每task有位置、驗證、停止條件、rollback及spec/design對照，27項全未執行。Code/task定位採實際AST，不使用不存在的`repair_subjects.py`或CornerBracewithdraw。

本輪hashguard覆蓋2,517份前置正式檔案／舊evidence，另保留原Change3 artifacts before副本；亦重核11/19的1,565份前置正式檔案無差異，Change2core／oracle／ranking390／physical-proof fixtures未被Change3修改。新寫入僅既有Change3 planning與11/20獨立tmp目錄。當前重現使用新`verify_planning_consistency.py`，舊11/19 checker／JSON保持原樣，不覆寫歷史byte-identical假設。這是planning結構及scope驗證，不能代表產品runtimegate通過。

## 風險與待review事項

目前不需要schema migration，但不可由未驗證範圍推論全面免migration。若未來實作發現真實payload缺欄位且無法唯一重建、新人工權限風險、core／工程expected矛盾，立即停並列具體決策，不新增schema／workaround。正式mixedroutecount／diagnostic全文不是本輪已測結果，須未來task5.4完整產生並review。

既有6筆Tclskip保持揭露；未來新suite亦須列實際skip，不能把headless測試當GUI通過。正式接線前canonicalcalls=0、接線後fallbackcalls=0的區別已明確；沒有將Change2全legacyexactequivalence沿用成新政策唯一gate。

完成本輪後停止等待Planning review；不啟動任何implementation階段。
