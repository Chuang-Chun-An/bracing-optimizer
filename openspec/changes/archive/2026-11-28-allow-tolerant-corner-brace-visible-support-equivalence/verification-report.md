# 最終 implementation verification（2026-11-25）

## 閱讀導航

- **P0 現在必讀**：「結論與完成度」及「限制與保留事項」。本change可完成implementation review；沒有archive或sync。
- **P1 實作前閱讀**：「Requirements對照」、「驗證證據」及[design.md](design.md) D1–D8；精確行為仍由四份delta規格定義。
- **P2 需要時再讀**：[逐Requirement／Scenario索引](../../../tmp/corner_brace_tolerant_stage_f_20261124/verification-index.json)、[Gate 1](gate1-report.md)、[Gate 2](gate2-report.md)、[Stage F](stage-f-report.md)。可先跳過大型raw ledgers及既有archived changes。

## 結論與完成度

| 面向 | Review結果 |
| --- | --- |
| Completeness | 31／31 tasks完成；四份delta共15項Requirements、93個Scenarios有實作、測試及全檔ledger對照 |
| Correctness | 原raw／authority保全、新physical supports完整列舉、manual／elevation／Resume／交易安全及實際mixed route通過 |
| Coherence | 遵循D1–D8、typed operation-local adapter及既有DXF模組邊界；無Solver／schema／winner政策變更 |
| Performance | 24筆normal fresh-process樣本，144.158833 → 131.612109秒，改善12.546724秒／8.7034%，6／6組較快 |
| Strict validation | valid，0 issues |
| CRITICAL／WARNING | 0／0；下面列的是已納入契約的限制，沒有以例外豁免未完成工作 |

幾何常數為精確十進位`Fraction('1e-10') mm`。76個原Block fallback roots依當次完整R1 proof正式使用新流程；6個aggregate保持legacy。原82中安全採用76，整檔實際143 canonical／6 legacy；沒有root allowlist或靠預期數量放行。

正式60 CornerBrace及60 relationships保持；原raw binary64／handles／segment IDs／方向／順序／layer／linetype／Block lineage／有限coverage及scope事實保持。Automatic body／terminal／ownership／catalogue／diagnostics依新支持集合完整重算，raw bodies442→512、structured277→511；diagnostics仍290，其中134則文字改變，owner／handles／ordering不變。這些是已核准的表示政策差異，不是舊automatic集合全欄位等價。

## Requirements對照

索引列出每一項Requirement、全部93個Scenario的原標題／行號、實作檔案hash及對應測試case／行號。下表是review入口；它不是以關鍵字匹配宣稱自動證明或程式碼coverage百分比。

| Delta／Requirement | 實作與驗證重點 |
| --- | --- |
| Core R1 | activation、typed bundle與context／token／fingerprint驗證；拒絕跨root／operation／protected；正常及失敗離開清空owner |
| Core R2 | exact union加嚴格直接有限覆蓋；五值門檻、signed zero／ULP／subnormal正gap、方向漂移、尾端、反向／排列及A–B–C非傳遞測試 |
| Core R3 | 100mm continuous seed、完整2°／25mm windows與pairs；selected-only frame及unique finite-length weighting；不補舊較窄window |
| Core R5 | raw有限authority、carrier／cut及catalogue／人工consumer追溯；nested Block／反向／原bits與完整lineage測試 |
| Core R9 | legacy／exact／tolerant隔離，五值全檔、原67與76逐root及新完整body／terminal／ownership；oracle不是scope授權 |
| Scope R2 | 既有實際style／visibility繼承；resolved pattern僅在整root直接重畫證據完整吸收時例外；unknown不放行 |
| Scope R5 | 完整root boundary、未吸收partition整組fallback；6 composites全檔來源／owner／partition審查，沒有joined owner或leaf partial activation |
| Scope R6 | 真實producer／activation及canonical各一次、fallback core零次；failure injection atomicity；private runtime facts不序列化，無schema／alias／cache |
| Occluded完整候選 | unchanged完整列舉、0／1／2端板、50mm seam、100mm seed、normal windows、競爭／附屬ownership與finite relationship gates；完整源資料controls |
| Visible R1 | 表示不變性、root整體證明、獨立supports保留；不同scope不因近線或重畫票數合併 |
| Visible R2 | exact rational邊界、direct deterministic代表、任何正gap不補線、原代表不延長；全檔沒有已知獨立工程線誤合併 |
| Visible R3 | unchangedseed／frame／width／coverage／extension；不讓raw multiplicity或未選supports影響body measurement |
| Visible R5 | 10,640筆Block raw原始事實完整保全；計算支持2,203，不把代表coverage移轉給短fragment |
| Visible R8 | correctness後24筆完整normal認列，6組平衡排程、全部raw保留、observer另跑、實測秒數／配對門檻；不混入seed reuse補KPI |
| Visible R9 | 新supports完整重算及16／14筆舊automatic案例審查；無counterpart可接受；真正人工引用無唯一trace仍保留資料並requires-review |

Scope R6及Visible R9中Gate 1「有proof仍不activation」的Scenarios是階段條件，已用保留的Gate 1正式67／82／tolerant calls=0證據驗證；不是禁止經後續授權的Gate 2 activation。歷史failure evidence未改寫成通過，也未刪除。

## 驗證證據

- [最終344項regression結果](../../../tmp/corner_brace_tolerant_stage_f_20261124/final-regression.json)及[完整log](../../../tmp/corner_brace_tolerant_stage_f_20261124/final-regression.log)：344 passed、0 failures、0 errors、0 skipped。含當前tolerant helper／Gate1／activation、scope、physical／operation provenance、Review兼容、repair／template／selection replay、高程transition／restore、cached／disk Resume／recovery／atomicity、route isolation、canonical core／relationship、完整列舉、finite contours／terminal／ownership及DXF module boundaries。
- 本輪344的具名classes及全部test IDs已列出；沒有冒稱重跑其未選入的具名legacy-file suites。四個正式輸入由Gate 2完整World／Review／Debug與actual routes controls覆蓋；本輪再以24次固定Y05第三層完整輸出核對。Production／tests在Stage F前後逐檔一致，因此沿用的Gate 2其他三檔controls仍對應同一程式。
- Gate 2的245項regression、81項完整physical oracle等歷史證據保留，與本輪344有重疊，不相加宣稱測試數。最後scalar scope namespace修正後的10項接合及正式Y05 controls已在Gate 2重跑，本輪又涵蓋當前接合測試及24次完整輸出。
- [Stage F正常樣本與門檻稽核](../../../tmp/corner_brace_tolerant_stage_f_20261124/acceptance-audit.json)：24個不同PID，全部12＋12、六組及完整輸出核對成功，0 outlier移除。獨立實際route及粗粒度／逐predicate觀察不混入正常樣本。
- [Strict validation](../../../tmp/corner_brace_tolerant_stage_f_20261124/strict-validation.json)：四份delta及change strict通過、0 issues。OpenSpec CLI的artifact `isComplete`僅表示planning完整；implementation完成另以31項checkbox及本報告／驗證證據認列。
- [最終完整性檢查](../../../tmp/corner_brace_tolerant_stage_f_20261124/final-integrity.json)：Stage F沒有production或tests修改；僅必要DOMAIN／ARCHITECTURE／WORKFLOW及change追蹤／報告，四份delta只更新P0完成閱讀導航、Requirements本文逐行不變。DXF、golden、saved corpus、main specs、archive及36個研究references保持hash；未改Solver、schema或persistent cache。

## 限制與保留事項

六個composites保持2組G4、4組G5：前兩組有跨來源body，其他組缺共同operation owner或完整scope證據；body=0不代表可以跳過unresolved。所有實際tracks／bodies／terminal／ownership仍依原legacy處理。未建立新owner、拆leaf或把proximity當finite junction。逐組來源與原因見Gate 2報告與完整ledger。

R1只表示能安全執行新流程，不表示工程歧義消失。87則BODY_UNRESOLVED與122則RELATIONSHIP_UNRESOLVED仍存在；人工選擇仍遵守明確target及原winner政策。Fresh效能輸入沒有既存人工records／confirmations，人工安全由另外的真實saved corpus／Workflow fixtures驗證，未宣稱已量測含人工replay的效能。

Stage F的分組觀察是inclusive stage成本，不能加總不同階段或分配全部shared downstream給某root；6 composites單次觀察時間不同不構成該群加速證明。唯一正式全檔效能結論來自24筆正常樣本。Seed reuse尚未建立／實作；其歷史12–17秒模型與本次收益重疊，不能相加。

目前沒有待決的新產品政策。原始產品契約及使用者核准的端部`<=ε`例外已實作；任何正gap仍拒絕。若未來缺共同owner、人工mapping不唯一或新負例顯示獨立工程支持誤合併，仍依原Stop Gate停止，不以數量或效能門檻覆蓋。

Implementation review通過。未sync main specs、未archive，也未建立下一個change；後續封存需另行指示。
