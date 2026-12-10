## 閱讀導航

- **P0 現在必讀**：本頁Planning授權、實作前閱讀表、目前所選Stage及S/R停止回復契約。
- **P1 實作前閱讀**：proposal不變事項、design D1/D7與該Stage Decision、spec對應Requirement；實際Stage evidence另見本輪Apply目錄。
- **P2 需要時再讀**：planning-evidence的code／oracle索引；父Stage E/F、B1人工樣本及diagnostics全文可先跳過。

## 實作前閱讀

| Group | Proposal | Design | Spec |
|---|---|---|---|
| 1 前置／原source adapter | 依賴／In Scope／不變事項 | D1 | R1/R5/R8 |
| 2 Stage B | 主要流程1–2 | D2/D3 | R1/R2/R5 |
| 3 Stage C | 主要流程3 | D4/D5 | R3/R4 |
| 4 Stage D | 主要流程4 | D6 | R6/R7 |
| 5 分層oracle | Impact／已核准證據邊界 | D7 | R9 |
| 6 正式非干擾 | 不變事項／Out of Scope | D1/D7 | R8/R9 |
| 7 最終驗收 | 停止條件與交付 | Architecture Alignment／回復 | R1–R9 |

**Apply已獲使用者明確授權。** 僅實作Change 2，依Stage B→C→D的focused／evidence／diff gate逐步勾選；任一correctness failure立即停止，不以fallback掩蓋。Proposal/design原planning敘述保留歷史，產品契約不變。正式canonical calls維持0，不執行performance、真實Project/Review adopt/commit或archive，不建立Change 3。

依B→C→D順序完成相鄰focused與Stage evidence/diff review再繼續。S＝此task獨立停止條件；R＝撤回此task最小未接線接點／helper，保留原legacy與所有人工record、DXF、golden及原有dirty內容。正常資料不足可回報整root不可canonical；correctness bug不得無聲fallback掩蓋。任何schema／scope／D2/D3／ownership政策或人工權限變更需要回review，不設safe-root數或效能KPI。

## 1. 前置與原source contract

- [x] 1.1 位置：本change驗收evidence與Change 1既有scope契約；保存Apply前最新legacy全欄位reference及檔案manifest，核對已封存依賴與原producer/current call graph，不重新建立scope records。驗：既有34項scope tests與`test_dxf_module_boundaries.py`相鄰檢查；新reference對原五檔hash可解釋，真實authority／67 proved/82 fallback前提分開。S：需改Change 1 guard／producer或偽造proof才能開始；R：停止並保留reference，不動正式code。（D1/D7；R1/R8/R9）
- [x] 1.2 位置：`recognition.py:_corner_brace_candidates_from_group`的原primitive→source抽取為最小共用私有helper，raw snapshot在ordered line之前保存；既有ID、length filter與legacy呼叫不改。驗：擬新增`test_corner_brace_visible_support_geometry.py`的原方向／signed zero／IDs／順序case及`test_corner_brace_recognition_evidence.py`、legacy source/candidate args exact；禁止從ordered endpoints反猜方向。S：抽取改預設行為、資料缺失或出現兩套ID生成器；R：還原原inline producer，只撤新wrapper。（D1/D3；R5/R8）

## 2. Stage B：Exact支持與完整provenance

- [x] 2.1 位置：擬新增`corner_brace_visible_support.py`的最小frozen fragment／interval／coverage／bundle records與入口proof核對，消費原scope records/evaluator。驗：新geometry tests加scope正負例，完整positive、None／protected／excluded／pending／mixed／失配context整root不成立、record不含live mutable物件；既有scope tests不變。S：局部proof升整root、unknown/protected可建bundle或新增authority truth；R：撤回新records／入口，不改Change 1。（D1/D3；R1/R5）
- [x] 2.2 位置：新support module的exact rational line key、interval canonical order與closed union。驗：geometry tests的exact/reverse、covered/multiple covered、partial overlap、adjacent、signed zero、near-collinear、subprecision正gap、nonfinite／退化負例，端點bits與原finite聯集不變。S：rounding／quantization／SOURCE_PRECISION／50mm填gap或近似成功；R：撤回B union helper，原geometry原樣保留。（D2；R2）
- [x] 2.3 位置：同module的atomic coverage／端點closed coverage→全部原records、duplicate/covered關係。驗：geometry tests逐part查所有source/segment IDs、leaf/root/Block path、transform proof、原方向/endpoints bits/順序，短handle不擴到全carrier、trace端點不成graph split。S：只留代表來源、缺任一raw record或coverage放大；R：撤回mapping helper，不刪原fragments。（D3；R2/R5）
- [x] 2.4 位置：bundle生命週期與深不可變資料，僅當次root caller持有。驗：geometry tests正常／exception釋放、兩operation不共享、nested/reflected Block及entity-order不改computed geometry，無global／cache／result／debug字段洩漏。S：mutable alias、跨root／operation state或serializer多值；R：撤回bundle持有與export接點，保留原source。（D1/D3；R1/R5/R8）
- [x] 2.5 位置：Stage B實作evidence／diff review。驗：B focused全部通過、每個scope與gap負例有證據、portable fixture來源hash及raw/computation mapping可檢查，正式core calls仍0。S：來源或branch/gap未證明、測例失敗被當正常fallback；R：停在B並撤失敗未接線helper，不進C。（D2/D3/D7；R1/R2/R5/R9）

## 3. Stage C：Continuous seed與selected-body測量

- [x] 3.1 位置：`corner_brace_recognition.py:build_corner_brace_rail_tracks`的私有canonical接點與新support helper，legacy defaults不改。驗：新geometry/evidence tests的600對8×75、100等號／小於100、graph切50、正gap不可湊seed、0/20/40 windows、2°與25mm邊界；完整方向／window/pair列舉不靠raw IDs。S：漏hypothesis、新first-fit／cap或改公用方向預設；R：撤C canonical seed接點，保留B及原builder。（D4；R3）
- [x] 3.2 位置：`build_corner_brace_body_hypotheses`私有canonical路徑與selected-body measurement view。驗：geometry/evidence tests的selected-only最長exact support／geometry tie／正負號、短selected＋合法root seed、unselected tilted長支持／handles／order不改body frame。S：selected重新要求100mm、未選支持改frame或root track被改；R：撤body view producer，原body builder不變。（D5；R4）
- [x] 3.3 位置：同view的unique finite-length offsets、separation／midline與固定geometry加總。驗：290不變、300/900→15、不同offset支持各算自身有限長、duplicates/covered/gap無額外權重，width250/600邊界及原數值語意；新tests不改舊assertions。S：按fragment／interval投票、不同normal直接相減或改hard gate；R：撤積分／測量接點，不改tolerances。（D5；R2/R4）
- [x] 3.4 位置：`assess_corner_brace_relationship`及recognition既有axis/center測量的私有adapter接合；root selection view與body view分離。驗：evidence／occluded tests的station/coverage/gap同frame、50mm seam非visible線、coverage>=50%／slenderness>=3／extension<=600及多assessment隔離；initial67-brace回灌反例、root score／selection輸入immutable。S：測量copy進selector造成假唯一、改正式candidate mutation或relationship政策；R：撤canonical view接點，原正式association不變。（D5；R4/R7/R8）
- [x] 3.5 位置：Stage C逐pair evidence及diff review，依已接受10,071-pair ledger。驗：每pair physical supports、selected frame、width／接受拒絕理由；442舊raw retained與72新增原因可核對，514只作索引，低階oracle前提不提升live scope。S：漏pair／新gate／root score改變或只拿總數當通過；R：停止C，撤失敗測量接點，不改ledger/golden、不進D。（D4/D5/D7；R3/R4/R9）

## 4. Stage D：Finite terminal／ownership adapter

- [x] 4.1 位置：`_terminal_plates`的canonical有限contacts接點，legacy預設不改。驗：新geometry／ownership／occluded tests的T中段/端點/covered、長carrier＋hidden short、原transverse條件、只一contact／finite不足負例、零plate不淘汰；outside continuation全保留。S：hidden endpoint或seam造cut、裁carrier補plate／改端板資格；R：撤D terminal接點，保留原terminal extractor。（D6；R6）
- [x] 4.2 位置：新support module的interval-specific computation sources／selected-ID／trace adapter，recognition獨立pure core協調入口。驗：graph／ownership tests核對所有selected IDs、outline支持、同carrier disjoint不假衝突、不同edges真共享反證、raw coverage atoms不全塞graph，真可見branches完整。S：缺ID／來源權限擴張／憑空裁出body或shared ID假conflict；R：撤有限source adapter，原raw/group不變。（D6；R5/R6/R7）
- [x] 4.3 位置：協調入口呼叫原`build_finite_source_graph/classify_corner_brace_end_plates`與body selection，measurement view與root-score view各送正確consumer。驗：既有end-plate／junction-reuse／evidence tests加canonical cases，完整polygon/contours、兩rail錨定／板外continuation、全部body support、競爭host／唯一無循環分解保留，memo/LRU與原resolver不改。S：丟反證、改ownership／selection目標或需刪cycle/candidate才能過；R：撤D呼叫接點，不改resolver／cache。（D5/D6；R6/R7）
- [x] 4.4 位置：Stage D逐root ownership/selection evidence及diff review。驗：149-root oracle完整索引與实际proof/fallback分開、每root contour／anchoring／retained/suppressed／競爭理由可核對；178D/18AF/19D4保留31/15/25非等價bodies、unproved及0正式brace／relationship語意，沒有正式messages producer。S：假唯一、source不完整、67-brace反例重現或需要改政策；R：停D並撤失敗adapter，正式legacy保持，不用fallback掩蓋bug。（D6/D7；R6/R7/R9）

## 5. 已核准oracle與表示不變性驗收

- [x] 5.1 位置：本change必要的portable contract fixtures及新geometry tests，從已保存JSON／typed physical evidence建立最小只讀projection並記source hash，不把本機tmp/pickle當產品或發布測試依賴。驗：10,071-pair與全部相關149-root inputs/proofs索引可重現、原references不被覆寫、exact支持與raw bits欄位不丟。S：需要猜scope／放寬expected／僅保留count或修改舊golden；R：保留舊evidence，撤本次新fixture並回報具體缺項。（D7；R5/R9）
- [x] 5.2 位置：新core isolated oracle verifier與原typed geometry／ownership projections。驗：逐track/body/terminal/finite support／ownership component／selection／relationship測量對照，特別178D/18AF/19D4、442＋72與投影回灌負例；514/513/60/290分層標註，不拿diagnostic count作core gate。S：無法唯一解釋差異、只看hash/count或抑制非等價proof；R：停止core成功宣告，保留差異，不擴到F producer。（D5/D6/D7；R4/R7/R9）
- [x] 5.3 位置：新geometry tests的synthetic／已核准Y05抽樣metamorphic矩陣。驗：duplicate/reverse、covered/multiple covered、partial overlap、exact adjacent/8×75、真gap、T、nested Block／reflection、entity order與signed zero計算等價，trace如實不同；bundle tests的actual proof與低階幾何測例前提分開。S：表示only變更改geometry/body語意，或unproved root被湊進canonical；R：停在失敗Stage，撤最小helper、不填gap／改政策。（D2–D7；R1–R7/R9）

## 6. 正式legacy與state非干擾

- [x] 6.1 位置：Importer/Workflow既有呼叫邊界的focused spies／fault injection，product code不接canonical。驗：既有scope tests加新core isolation tests，safe/protected/unknown/no-context全部原legacy、canonical calls=0；新core故障不影響原輸出／exception。S：任何正式caller啟用core或public旗標分流；R：撤caller／新接線，禁止建立Change 3。（D1；R8）
- [x] 6.2 位置：五份正式sample latest legacy before/after完整只讀correctness probe。驗：typed source bits、catalogue、每root candidates/ownership、body/relationships、messages全文/owner/handles/order、ambiguity及Review/debug全payload exact；Y05第三層149/60/277/60/454不變，禁止換513/290。S：任一未解欄位差異／root缺失；R：撤造成差異的shared helper／預設接線，不改reference/golden。（D7；R8/R9）
- [x] 6.3 位置：既有repair／source-exclusion／member-elevations／confirmation／review-workflow／recovery tests，無人工consumers implementation改動。驗：manual/pending/excluded/restore／elevation values、Project/Review serializer、completion及cached/disk Resume全維持原行為，沒有新bundle/view/alias/policy marker欄位。S：人工record／值改、pending洗active或serializer多字段；R：撤新資料外洩接線，不設schema workaround。（D1/D7；R1/R5/R8）
- [x] 6.4 位置：`test_dxf_module_boundaries.py`與新core call graph／export／lifetime tests。驗：support module無Importer/Workflow/GUI/IO依賴、package public API不擴、無global/cache、root view不mutate、正式route不引用canonical入口。S：循環／反向依賴、persistent state或formal call不可隔離；R：撤新增依賴及入口，保留最小pure helpers。（Architecture Alignment；R1/R8）

## 7. Regression、scope review與交付

- [x] 7.1 位置：最終相關test suites與驗收report。驗：依最近變更先focused，再corner evidence／occluded／ownership／junction-reuse／scope／OCS-WCS及6.3–6.4 regression；列全部結果與環境skip，不刪assertions，不將相同測試多跑次數相加；無未解新failure。S：correctness／權限／ordering不等價；R：停交付並撤最小失敗接線，不補其他predicate/cache。（D7；R8/R9）
- [x] 7.2 位置：本change production/tests／fixture diff、serialization與scope manifest review。驗：只新support module／兩個既有recognition模組與必要tests；Importer/Workflow/models／ownership算法／memo/LRU／正式docs／DXF／父change／已archive Change 1不改，無identity/diagnostic producer或Change 3。既定architecture/domain/workflow truth不變即不改長期docs；若實際需改truth則回review。S：scope擴張／schema／policy需求或超界dirty變動；R：撤超界diff、不覆寫他人原有修改。（D1／Architecture Alignment；R8/R9）
- [x] 7.3 位置：本change strict validation／implementation verification／B–D evidence report。驗：逐R1–R9與所有tasks、Stage gates及完整legacy比對，CLI strict通過不能代替實作證明；記錄proof/fallback、未啟用與rollback，完成後停等待review，不自動archive／建立Change 3／跑performance。S：任一未完成task、unexplained差異或產品stop gate；R：停止完成宣告、保留raw evidence與原正式state。（D7；R1–R9）
