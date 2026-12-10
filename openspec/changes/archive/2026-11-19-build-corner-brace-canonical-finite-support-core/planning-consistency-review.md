## 閱讀導航

- **P0 現在必讀**：結論、scope／依賴、review表；不必先讀完整oracle。
- **P1 實作前閱讀**：design D1/D7與所選Stage、spec R1–R9、tasks各group；Apply仍須另行授權。
- **P2 需要時再讀**：planning-evidence的code/raw索引與本輪consistency JSON；B1／diagnostics／performance屬Change 3可先跳過。

## 結論

Change 2依使用者已接受的三changes順序建立，精確名稱為`build-corner-brace-canonical-finite-support-core`。Proposal／design／delta／tasks一致：只B–D、pure core、消費已封存Change 1 proof、正式route全部legacy、無持久payload改動。9 requirements／31 scenarios／26項未來tasks；全部tasks未勾選。

本輪只讀source與既有evidence、建立planning artifacts與新tmp guard、執行strict結構驗證；沒有Apply、產品tests、recognize、performance、adopt／commit、archive或Change 3。沒有重新開啟已解除B1/B2，也沒有新增產品policy選擇／migration／人工authority問題。**Planning完整不等於新core已實作或implementation verification已通過。**

## 範圍與依賴檢查

| 項目 | 一致性結果 |
|---|---|
| 前置Change 1 | 已封存、main spec已同步；沿用3私有records與assessor，不重做producer／guard |
| Stage B | exact rational line/interval、全部closed union類型、正gap/near-collinear負例、深不可變raw coverage；不新增geometry票數 |
| Stage C | continuous>=100 seed在graph split前、短selected不重套seed、selected-only共同frame與有限長積分；root投影/selection score不回灌 |
| Stage D | visible finite contacts、carrier外支持、source/selected/edge IDs與finite interval衝突一致；graph/ownership/selection政策不重寫 |
| 正式入口 | 核心只tests/isolated calls；Importer/Workflow不接、safe proof亦legacy、canonical calls=0；無public flag |
| 後續邊界 | physical member identity、人工/elevation aliases、Resume、diagnostic producer與正式接線留Change 3，未建立該change |
| 能力範圍 | 只有新core capability delta，不提前改occluded正式seed契約或end-plate policy，不同步父production delta |
| Source／serialization | 原source catalogue與binary64不改、新bundle/view不進DXFImportResult/debug/ReviewItem/Project/Review，不加schema/cache |
| 參考基線 | 正式legacy149/60/277/60/454與歷史canonical oracle分開；67 proved/82 fallback不能為149 oracle被升級 |

## Requirement／Decision／Task coverage

| Requirement | Design | Tasks與重點驗證 |
|---|---|---|
| R1 scope／當次資料 | D1/D3 | 1.1、2.1、2.4、6.4；完整positive、全部拒絕路徑、lifetime |
| R2 exact union／gap | D2 | 2.2–2.5、5.3；duplicate/reverse/covered/overlap/adjacent/subprecision／near-collinear／bits |
| R3 seed／列舉 | D4 | 3.1、3.5；600/8×75、100等號、graph50、0/20/40、2°／25mm及每pair |
| R4 selected D3／root隔離 | D5 | 3.2–3.5、5.2；290、15、未選支持、短selected、共同frame、硬門檻／不回灌 |
| R5 完整provenance | D1/D3 | 1.2、2.3–2.4、4.2、5.1；原方向在ordered前保存、逐part權限／leaf path |
| R6 junction／terminal | D6 | 4.1–4.4；T、hidden short、true continuation、零plate、finite不足負例 |
| R7 ownership有限支持 | D5/D6 | 4.2–4.4、5.2；真shared／假carrier衝突、完整polygon／全部支持／多host／唯一分解 |
| R8 legacy-only／payload | D1/D7 | 6.1–6.4、7.1–7.3；calls=0、fault isolation、五檔exact、人工state及serialization |
| R9 oracle與Stop gate | D7 | 1.1、3.5、4.4、5.x、7.x；分層逐筆、無偽造proof、不因strict pass宣稱實作完成 |

每task明列實際位置、相鄰tests／可檢查結果、獨立S停止與R回復，順序B→C→D→非干擾→regression／implementation verification。Plan不把generic「先探索」留給Apply；必要follow-up僅是已指定ledger／原typed fixture轉portable契約資料與局部接點編碼。

## 語意／相容性矛盾檢查

- `dxf-corner-brace-normalization-scope-proof`要求所有正式root仍legacy；新core delta明確未接線，沒有覆寫該要求。
- 現行DOMAIN／occluded spec的fragment seed是正式legacy truth；新continuous seed僅進未啟用core，正式policy migration留後續，不提前改長期文件。
- 原source producer將端點ordered，不能用其輸出推回原方向；design D1／task1.2明定排序前snapshot，原source IDs／legacy輸出完全保留。
- Root/body雙frame不能靠替換整個body後傳回selector處理；design D5與task3.4保留initial67-brace負例，不藉D3改selection目標。
- Trace atoms不是物理graph split markers；finite source atoms只對齊真selected/contact支持，source table全可追，不以carrier ID或代表handle擴張來源權限。
- 149-root geometry oracle是歷史明示前提，不是current live scope proof。31/15/25與514等只作逐筆契約索引，不替代正式diagnostic producer／identity相容驗收。
- Parent舊proposal的0 proved歷史描述保留不改；本change引用Change 1已實作67/82 census，不假稱本輪量了新census。沒有safe數KPI或速度收益承諾。

## Validation與Blocking

本輪strict結果見`tmp/corner_brace_canonical_core_planning_20261119/strict-validation.json`；結構／導航／task格式與scope hash檢查另存同目錄。Strict不證明algorithm、性能、人工compatibility或正式activation。

目前無需使用者選擇的新產品Blocking；上述未來Stage stop gates仍全部有效。Artifacts可review，是否Apply由使用者下一次明確授權決定。未啟用core的完成也不等於父change或Change 3完成。
