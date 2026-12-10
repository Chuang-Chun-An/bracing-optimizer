## 閱讀導航

- **P0 現在必讀**：本頁授權與S/R約定、目前要review的task group、design D4強制legacy。
- **P1 實作前閱讀**：下表對應proposal／Decision／Requirement及focused tests；實作結果另見implementation-report與implementation-verification。
- **P2 需要時再讀**：planning-evidence的source位置與父Stage A；canonical／B1/B2 raw不需重查。

## 實作前閱讀

| Group | Proposal | Design | Spec |
|---|---|---|---|
| 1 私有records | In Scope／不變事項 | D1 | R1/R6 |
| 2 Importer展開 | 主要流程2 | D2 | R2/R3 |
| 3 Workflow context | 主要流程1／Stop gate | D3 | R4 |
| 4 Metadata carrier | 主要流程3 | D1/D2 | R1/R5/R6 |
| 5 Eligibility | fallback契約 | D4 | R5 |
| 6 強制legacy | 不變事項 | D4/D5 | R6 |
| 7 Focused與輸出等價 | Observable contract | D5 | R1–R6 |
| 8 Scope／serialization收尾 | Out of Scope／Stop gate | D5／Architecture Alignment | R6 |

**Apply授權已取得：** 使用者明確以`$openspec-apply-change prepare-corner-brace-normalization-scope-proof`核准本change實作；proposal／design中的planning-only描述保留為原規劃歷史，不改產品契約。以下依驗證證據勾選。S＝該task獨立停止條件；R＝撤回該task最小接線／private code並保留原legacy與state，絕不清人工record或改golden。每個group完成相鄰focused驗證及diff檢查後才進下一步。任何schema／framework／authority不可取得或政策改動需求立即停止回review；沒有績效或safe-root數KPI。完成後等待review，不自動archive或建立後續change。

## 1. 最小私有scope records

- [x] 1.1 位置：擬新增dxf_import/corner_brace_scope.py，定義leaf／operation／decision三類frozen records，含每項proof producer與來源reference，無geometry服務。驗：擬新增tests/test_corner_brace_normalization_scope.py的不可變／missing-context／不持有live dict或Workflow cases。S：資料變generic framework、可被caller修改或要求persistence；R：撤回records／該focused additions，尚不接product route。（D1；R1/R6）
- [x] 1.2 位置：同一私有module的unknown defaults／生命週期，僅operation-local建立及釋放。驗：scope tests的None／空authority context均fallback、兩次operation不共享、exception後不留cache；既有module-boundaries tests。S：空值變auto-only、global／跨operation留資料；R：撤回生命週期helper，保留原無metadata流程。（D1；R1/R4/R6）

## 2. Importer展開階段metadata

- [x] 2.1 位置：DXFImporter._extract_entity的私有inheritance stack／helper，保留effective child layer／既有usage-role及BYLAYER/BYBLOCK／explicit style與visibility來源。驗：scope tests的nested layer0／多層style／off/frozen/invisible／visibility差異及unknown placeholder。S：需改既有layer分類、忽略／新增leaf或把placeholder當resolved；R：撤回metadata stack接線、原geometry流程不變。（D2；R2）
- [x] 2.2 位置：_extract_entity的leaf lineage／composed transform／有效Z metadata，保留原virtual_entities／WCS路徑。驗：scope＋test_dxf_ocs_wcs.py的nested Block、定義重用、rotation/reflection/scale、完整transform、有效Z與raw typed binary64不變。S：猜ordinal、double-transform、改XY／來源或無唯一leaf仍proved；R：撤回lineage／transform helper，不改既有展開。（D2；R3）
- [x] 2.3 位置：_extract_entity／_geometry_groups的metadata失敗隔離；不修改原debug或source_geometry列表。驗：scope fault injection令style/lineage resolver失敗、unsupported clipping／Z缺失，原geometry及既有exceptions／debug payload不變。S：新增helper改原成功／失敗結果或吞原geometry error；R：撤回該optional helper，只保留unknown／原legacy。（D2/D3；R3/R5/R6）

## 3. Workflow既有context投影

- [x] 3.1 位置：review_workflow._recognize_staged中的私有snapshot builder，唯讀取既有state／ElevationContext／初始值之owner/status/proof，沿convert的可選keyword傳入。驗：scope＋test_dxf_elevation_context.py的同owner、異owner同value、unknown、drawing Z／None負例及原records不變。S：須改高程解析或persisted欄位才能取得；R：撤回keyword／snapshot builder，原stage照舊。（D3；R4/R6）
- [x] 3.2 位置：同一snapshot builder納入stage實際manual_overrides、world pending、excluded owner/payload、matching saved/cached references、confirmations與pending draft facts。驗：scope＋test_dxf_source_exclusion.py／test_dxf_review_workflow.py的active/excluded/pending/protected/unknown／target無唯一partition。S：既有Workflow拿不到authority或失配record被丟掉後誤判safe；R：撤回authority接線，不改capture/replay／pending guards。（D3；R4）
- [x] 3.3 位置：DXFImporter.convert可選context keyword與Workflow唯一直接呼叫點；_recognize_current／recognize_staged等間接入口不重寫。驗：workflow tests及低階Importer no-context cases，既有caller相容、context來源完整、state/initial design/revision／Resume不變。S：需新增public UI/API或cached Resume policy改動、既有state被改；R：撤回新keyword及caller傳遞，保持原convert／Resume路徑。（D3；R1/R4/R6）

## 4. Primitive／GeometryGroup最小carrier

- [x] 4.1 位置：recognition._Primitive/_GeometryGroup最後新增optional private metadata欄位，default unknown、compare/repr排除；Importer._geometry_groups接當次records。驗：scope tests的舊positional constructor、原equality/repr／points／segments／handles／順序不變，serialization無新欄位。S：metadata影響source key、排序、比較或需改serialized models；R：撤回carrier欄位與producer賦值。（D1/D2；R1/R6）
- [x] 4.2 位置：convert對現有group組裝／copy結果建立decision前核對metadata完整性，不改既有merge/group演算法。驗：scope tests的constituent／metadata遺失／mix scope／相同handle多instance，遺失即整root fallback且原groups不變。S：跨root補合／把partition proof升全root、為保metadata改分組；R：撤回carrier接合，保留原group流程。（D1/D4；R1/R5）

## 5. Eligibility evaluator與具名reasons

- [x] 5.1 位置：corner_brace_scope.py pure evaluator，核對完整欄位／producer／compatible scope、activity與auto-only proof。驗：scope tests的完整proved positive及每一unknown/protected/missing/conflicting欄位負例、無唯一partition整root fallback；不同authority/elevation/visibility/role/root不得同scope。S：任何unknown/protected可能proved或修改D1政策；R：撤回evaluator，不啟用任何新流程。（D4；R4/R5）
- [x] 5.2 位置：同evaluator的reason tuple／root-partition proof projection，沿design具名原因收集全部不足，不last-write-wins。驗：scope tests逐reason、同資料entity-order重排、雙重矛盾及局部proof不能升全root；不得重排原primitives。S：reason／結論依ordinal或需改來源order；R：撤回排序／projection邏輯，decision回unknown。（D4；R5）
- [x] 5.3 位置：convert在原candidate route前只計算並附私有group decision，不將record放進result。驗：scope／workflow tests檢查default-none和all-proved輸入，old candidate arguments／group source完全一致、operation結束不殘留。S：decision被拿去改geometry、source或選擇route；R：撤回decision呼叫，legacy仍原路。（D4；R5/R6）

## 6. 強制legacy recognition

- [x] 6.1 位置：Importer.convert既有候選呼叫接點保持原路，不改_corner_brace_candidates_from_group及其下游；增加接點focused tests。驗：test_corner_brace_normalization_scope.py／test_dxf_corner_brace_occluded_recognition.py的safe/protected/unknown全部原legacy，canonical calls=0，source/group／members及diagnostics完全同baseline。S：任何root進canonical或RailTrack/body變；R：撤回所有new metadata消費接線，不改recognizer或golden。（D4；R6）
- [x] 6.2 位置：scope records與reason的輸出邊界，不改DXFImportResult／EntityDebugInfo／serializer。驗：test_dxf_review_workflow.py與source-exclusion cases，fallback不新增messages／problems／debug、manual/pending/excluded/elevation／completion／cached及disk Resume均原行為。S：新warning／trace進payload、state／fingerprint gate改變；R：撤回私有record洩漏的接線，禁止新增schema或cache修補。（D4/D5；R6）

## 7. Focused與既有輸出不變驗證

- [x] 7.1 位置：上述scope／OCS-WCS／elevation-context／workflow／exclusion tests，完成全部positive與negative矩陣並跑最相鄰測試。驗：nested繼承、explicit style、visibility、transform/Z、owner/status、authority、order及故障隔離逐項coverage。S：缺任何unknown/protected路徑或positive proved仍未驗；R：停止擴大接線、撤回失敗task，不放寬assertions。（D5；R1–R6）
- [x] 7.2 位置：既有corner recognition／ownership／confirmation／member-elevations／Review serializer測試的non-interference驗收，保留change-before reference。驗：typed binary64 source、catalogue、tracks/body、formal geometry／ownership／relationships、messages全文/ordering、manual/values及Project/Review/to_debug_dict全payload一致；不使用父canonical的513/290。S：任何未解欄位差異；R：撤回metadata change組、不改golden／刪欄位掩蓋差異。（D5；R6）
- [x] 7.3 位置：正式sample fixtures／read-only驗收probe（獲准Apply後才執行），比較Y05第一／第三層及Y29／Y1A controls的legacy before/after。驗：Y05第三層149-root proof/fallback reasons可解釋、全部legacy且完整輸出相等；不要求safe數、不跑performance KPI。S：root缺失、輸出／診斷／權限改變；R：撤回producer/guard接線，保留舊reference與所有樣本。（D5；R5/R6）

## 8. Scope／diff／serialization review與收尾

- [x] 8.1 位置：本change實際production/tests diff及serialization邊界，跑test_dxf_module_boundaries.py與相鄰最終regression。驗：只碰已列Importer／Workflow／private carrier/records及必要tests，無models持久欄位／cache／UI／Domain／Solver／D2-D3／identity／diagnostics改動。S：scope擴張或長期truth需要改；R：撤回超界diff，必要時回review，不順手改docs或schema。（Architecture Alignment；R6）
- [x] 8.2 位置：OpenSpec本change驗收，執行strict validation及implementation verification，對照R1–R6、tasks及完整focused／legacy-output evidence。驗：metadata可追溯、強制legacy、全部payload相等且無未解差異，CLI pass不替代實作證明。S：任一task未完或六項Stop gate；R：停止完成宣告並撤回失敗接線組，保留原state。（D5；R6）
- [x] 8.3 位置：完成實作證據／scope review，提供safe/fallback census、全部結果及rollback說明等待最終review。驗：沒有新persistent資料、B1/B2未重開、後續changes未自行建立或啟用；無明確指示不archive。S：出現新政策／migration／authority風險；R：停止交付並保留原DXF／Project／Review，不adopt或commit真實state。（proposal Stop gate；R6）
