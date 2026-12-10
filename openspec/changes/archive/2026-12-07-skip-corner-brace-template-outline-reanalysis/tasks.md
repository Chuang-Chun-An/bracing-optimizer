# 實作任務：模板安全資格與可靠集合重用

## 閱讀導航

- **封存狀態入口**：[封存紀錄與保留限制](archive-summary.md)；下文Apply時點的未sync／未archive字樣不代表目前狀態。

- **P0 現在必讀**：[proposal](proposal.md)「快速摘要」「主要流程」「不變事項」及下方「實作前閱讀」「核准範圍與目前進度」。A–G共27／27已完成；實測結果、非全綠suite分類與限制見[驗證報告](verification-report.md)。
- **P1 實作前閱讀**：依Stage閱讀[design D1–D7](design.md)與表列規格；每個任務緊接驗證，不用重新通讀全部specs。
- **P2 需要時再讀／可先跳過**：未改的B1列舉、端板resolver、歷史數量表及Solver；回歸需要時才追入。

## 實作前閱讀

| Stage | 必讀 |
|---|---|
| A 基線及前置預期 | proposal全頁；design D1–D3／D7；模板T1／T2／T7／T8、G1／G3／G5 |
| B 模板專用證明與發布資格 | design D1–D3；模板T1／T2／T7／T8、G1／G2／G3 |
| C 當地完整重綁 | design D2–D5；模板T3／T4／T5、core R5／R6／R8、scope R5／R6 |
| D 省略與失敗接線 | design D4／D5；模板T5／T8、G3／G4、core R5–R8 |
| E 來源／診斷／人工 | design D6；模板T6、G3–G5、visible R4／R7／R9 |
| F 正確性及效能 | design D7；模板T7、core R9、G5及各負例scenarios |
| G 收尾 | proposal scope；全部delta／tasks；design Architecture Alignment／D7 |

證據放本change evidence／tmp或tmp/skip_corner_brace_template_outline_reanalysis/，不放production、不覆寫核准reference。規劃調查的52／106項測試與隔離控制不算以下implementation tasks完成；歷史8／67／1、264 Bodies及26秒不預填為新結果。只在實際實作／驗證後勾選。

## 核准範圍與目前進度

2026-12-06使用者核准本次只處理模板安全資格與重用。B1原列的一般principal分組缺口修補已明確移出，改為模板專用完整清冊證明與保守拒絕；不能把移出的工作標成已修復。一般分組缺口，以及18B0類「端板線拼出的假設／真正第二支角撐」區分，記於proposal後續獨立工作，本輪不建立新change。

Planning修訂時進度為4／27；使用者隨後明確授權繼續Apply，完成狀態依下方checkbox。恢復後固定來源focused tests為112／112通過、0 failures／errors／skipped，來源前後無變動，見`tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/b1-b3/`。純幾何／獨立性／資格helper及finite adapter通過不代表後續正式整合完成。F1／F3另驗18B0類正常miss不改目前完整辨識；A1–A4證據保持原檔，重新對映修訂後驗收範圍，不改核准reference或舊expected。


### 本輪Apply收尾

A–G共27／27完成，詳見[驗證報告](verification-report.md)及`tmp/skip_corner_brace_template_outline_reanalysis/apply-resume/`。58個後續root省略重型端部／Ownership，18個保留完整後段；18B0維持既有本體模板＋完整Ownership。76支formal及264筆Body／admission保持，diagnostics與Review逐欄符合A1，World只接受明列的模板摘要、未執行detail及私有guard差異。

正式suite為4438項：4351通過、23 failure cases、13 error cases、51 skipped，原log不改；其中1項核准契約故障探針遷移後，68／68相關安全／交易測試通過。其餘35項分為32個既存／獨立問題、3個資料／GUI時序問題，沒有本次新增產品回歸，不宣稱suite全綠。兩模式各暖機1次＋5次正常完整流程及獨立profiling皆保存；效能只採本輪配對，不混加歷史秒數。一般分組缺口及端板假設區分仍未處理，未sync、未archive。

## 1. Stage A：固定目前baseline及前置預期

- [x] 1.1 (A1；T7／G5；D7) 固定實際Git revision／dirty file hashes、目前DXF／assets／mapping、Python／OS／真Tk及完整World／Review baseline。驗證76支Y05 formal、逐筆來源／關係、全部Body／diagnostics／cuts／選項與人工狀態。重新確認並行雙圍令變更；先前BM1來源高程失敗或程式變動的run不能算完整通過，也不在本change繞過或修其工程邏輯。
- [x] 1.2 (A2；T2／T7／T8、G1／G3；D1–D3) production接線前在固定snapshot重現並落盤：細節接線A／B與四種當地成功組合、實際雙本體來源、獨立真端板／無關未歸屬線、共享端板未獲獨立證明、12／24mm短線0.555562mm反例。保存完整geometry／admission／單位／來源／依賴／界限ledger，不只比formal數。
- [x] 1.3 (A3；T3–T8、core R5–R8；D3–D5) 保存隔離counterfactual的完整集合／每組可靠Body／獨立性及誤差資格、當地bind／cuts、正常miss／當地工程false／correctness failure預期及允許差異白名單。證明可用摘要資格而非逐root完整oracle，超界者不發布；不能塞空Ownership或用首支成功取代證據。
- [x] 1.4 (A4；T7／G5；D7) 先核對保守資格及完整miss路徑不會漏組／掩蓋blocker，正常語料可保留76支formal與關係及人工契約，再進B。若目前baseline無法完成、無保守誤差依據或需新排名／容差，保留具體差異並停止相應接線，不事後改expected或默放寬。

## 2. Stage B：模板專用完整清冊、獨立性及集合建立

- [x] 2.1 (B1；T2、G1／G2；D1) 建立僅供模板呼叫的純來源／幾何單位證明入口，覆蓋未admitted與未歸屬來源、全部Track／Body／cross-unit，不以一般principal／admitted winner證明集合完整。A-only／B-only／both／none控制須產生相同完整模板清冊，或明確拒絕發布，不得A-only漏B；不修一般principal缺口、不改一般分組入口、admission／G2排名或disposition。緊接驗18B0正常辨識仍選原本體、模板無法證明時miss且不新增blocker；不改25mm完整列舉。
- [x] 2.2 (B2；T8／G3；D2) 以既有獨立來源區域及完整清冊證明建立小型不可變獨立性依據，覆蓋selected／continuation／cuts／outline／包含／共板／互斥／循環／未歸屬依賴；不作新owner或polygon模板。測試整組vs逐組的outlines／支持／保留／component語意，以及shared／unknown拒絕資格；raw接觸、hull或沒有diagnostics單獨不能授權。
- [x] 2.3 (B3；T7；D3) 建立完整候選族的保守幾何／來源摘要與誤差資格，不能只看首次winner／width spread；涵蓋當地對應有限接點／D的必要界限。測試0.5／12.0等號及上下1ULP、0.555562mm反例、近不穩定交會／來源變換及正gap；界限不足不發布／採用，不改工程gate／量測、不以每次完整列舉量誤差。
- [x] 2.4 (B4；T1／T2／T6；D1／D6) 擴充corner_brace_block_body_templates及operation registry為完整有序單位集合，保存各組可靠Body／definition leaf索引／未歸屬與獨立性／誤差依據。測試同圖塊多組、純本體可靠但連接失敗的B仍保存、沒有唯一Body不發布部分集合、遍歷順序／generation／內容漂移；不把false admission改true或猜winner。

## 3. Stage C：每個INSERT完整重綁及資格

- [x] 3.1 (C1；T3／T4／T8、scope R5；D2／D3) 對全部組及未歸屬來源作actual leaf／path／finite interval重綁及當地獨立性／界限重驗，維持每root一次producer＋一次完整audit及每次live scope。測試實際兩INSERT平移／旋轉、0／37／90／180度、大平移supports數不同但raw單位索引相同、style／visibility／WCS gap／窗口邊界；不能複製首支coverage或以未知值匹配。
- [x] 3.2 (C2；T3／T4、core R5／R6、visible R4；D4) 分離finite source／Body／Terminal cuts及重型Ownership adapter，保留pieces／selected IDs／carrier／cuts／witness、boundary ordering及工程線／候選點／catalogue。緊接逐欄控制驗完整路徑不變、同Body省略重型分析時上述資料exact；missing／foreign witness必拒絕。
- [x] 3.3 (C3；T4／T5、scope R5／R6；D5) 全集合原子採用；一組不能唯一綁回或獨立性／界限不足，整root沿目前route完整處理一次，保留既有可用本體模板及有效root evidence，不部分新集合／部分完整混用。fault probes驗builder／producer／audit次數，區分新省略資格miss、既有本體模板miss及真正scope legacy fallback；corrupt／foreign不能包成miss。

## 4. Stage D：省略重型分析與失敗分流

- [x] 4.1 (D1；T3／T6、core R5–R8；D4) 將recognition的root／body provenance及corner_brace_diagnostics._finite_body_trace接到實際有限本體／cuts與已註冊完整集合證據；完整Ownership路徑仍完整查核。測試formal／unresolved／dedup consumer無需虛構assessment，且fake／缺組／缺coverage／foreign操作不能採用。
- [x] 4.2 (D2；T8／G3；D2／D4) 合格後續集合省略build_finite_source_graph／contour／simple polygon／anchor_end_plate_outlines／完整Ownership classifier，保留當地cuts；首次及shared／unknown仍完整處理。以逐root／組caller計數與fault probes驗原重型kernel為0、cuts確有執行，不能靠LRU、改名／包wrapper假稱省略。
- [x] 4.3 (D3；T5／G4；D5) 套用後每組重驗唯一當地關係、visible、slenderness、每端extension、高程及finalization；失敗保留該Body／blocker，不full retry／換winner、不撤其他獨立組。測試四種成功組合、600mm及上方1ULP、visible門檻等號、零／多關係與晚期關係變動。
- [x] 4.4 (D4；T2／T3／T5；D5) 修正_template_finite_success／_check_template_finalization及外層restart，純當地false不撤有效集合或重找其他root；真正definition／來源／單位／獨立性／界限證據失效仍撤依賴generation並abort適當staged。fault injection驗foreign owner／bits／依賴漂移／非預期exception及late prototype／target failure，live state保持、不採失效部分。

## 5. Stage E：來源檢查、診斷與人工保全

- [x] 5.1 (E1；T6／G3／G5；D6) 以當次可信不同單位與candidate／來源唯一對應，修正Importer._validate_one_model_per_source對合法同INSERT多組的誤報；保留同組重複、來源未證／foreign、其他角色衝突。測試合法雙組不報MULTIPLE_MODELS_FROM_ONE_SOURCE，無證據者仍報，不按recognition_method全面白名單或新增持久alias。
- [x] 5.2 (E2；T6／G4／G5、visible R7；D6) 既有debug detail如實輸出完整清冊／組、建立來源／generation、獨立性／界限摘要、當地bind／cuts／關係／stop及重型Ownership未執行；不作假的proved／contour=0或複製首支。逐欄比messages全文／severity／owner／handles／ordering及原選項／candidate points／catalogue，白名單限核准調查／guard／T5停止差異。
- [x] 5.3 (E3；T6、visible R9、G5；D6) 驗兩種修補、reference-template／body selection／adopted geometry、高程／confirmation及cached／disk Resume／Recovery／exclusion／restore。必要修改限consumer接線；用原來源／角色／有限支持及目前relationship唯一映射，無映射保留record／value／status requires-review，不讓protected／pending／excluded變auto-only。
- [x] 5.4 (E4；T3／T6／T8、core R8；D6) 更新private runtime policy guard並保留operation close／abort釋放、serializer與transaction boundary。以boundary／atomicity／serialization測試驗集合／live evidence不進payload、不加schema／cross-operation cache／SourceTable；保留目前進度callback／worker與其他change行為。

## 6. Stage F：端到端與效能

- [x] 6.1 (F1；T7／G5、core R9；D7) 對照A baseline及隔離預期逐root／組驗Y05全檔：76 formal、Waler／Strut identities／contacts、geometry、全部實際Body／admission、來源、cuts／選項／points／catalogue、diagnostics及World／Review。相同Body省略重型分析應正式資料exact；18B0類miss須與停用新省略時的目前完整路徑逐欄一致，保留原winner及完整Ownership。新命中差異另列且同時守當前baseline及完整oracle總界限，不重填264／67或修改reference；完整oracle不作強制關閉既有本體模板的fallback政策。
- [x] 6.2 (F2；T1–T8、G1–G5；D7) 對目前核准Y29／Y1A／Y05第一層及人工／Resume語料逐筆驗完整集合、正常miss／legacy、當地false及真跨組blocker；保持工程結果／關係／人工契約，歷史74／52／65等只作索引。保存source／asset／code hashes、完整差異及所有未解，不改DXF／golden／saved corpus。
- [x] 6.3 (F3；T7／T8／G3；D7) 補齊模板資格／獨立性邊界回歸：全部active子集、unassigned獨立本體／無關線、gap不能按接觸拆錯、cross-unit pair、shared plate／support／cycle、25mm與上下1ULP、reverse／permutation／nested不適用／style／變換、超界短線及缺失證明。A／B反例不得發布漏B的新模板，18B0類無唯一附屬證明正常miss；逐Requirement／Scenario驗新重用不漏本體、不新增工程gate、不改一般分組。記錄一般缺口仍未修復，不以其修復或18B0必須命中作本案驗收條件。
- [x] 6.4 (F4；T7；D7) 相同固定環境以兩模式各1 warm-up及至少5組交錯fresh-process正常DXF read→World／Review，profiling另跑。保存每次wall、coarse stages可對帳、inclusive／self／calls／root及組分布、首次分組／獨立性／界限成本、當地bind／cuts／權限／關係與原重型kernel省略量；共享成本另列，包含時間不重加。
- [x] 6.5 (F5；T6／T7；D7) 每次正常量測逐欄驗輸出及核准白名單，彙整新資格命中／miss／停止數、完整wall收益及波動、支持audit殘餘成本與integrity manifest。無穩定matched完整wall保持inconclusive，不將26秒或歷史B1／B2／模板收益相加，不丟失慢樣本／混用profiler秒數／宣稱未完成workflow通過。

## 7. Stage G：正式回歸及收尾驗證

- [x] 7.1 (G1；全部delta；D6／D7) 實作與驗證確認後才更新docs/ARCHITECTURE.md、DOMAIN.md、WORKFLOW.md對應段落，記完整多組集合／獨立性／cuts保留／當地失敗政策及相容性。只更新已成立truth，不改Solver或順便整理其他功能；對照spec／code及真實證據。
- [x] 7.2 (G2；全部delta；D7) 完成focused及正式GUI repository regression：body grouping／ranking／activation／disposition、block templates／activation／Y05、support audit／canonical core／visible admission／diagnostics、end-plate ownership／occluded recognition、source model validation、repair／replay／review compatibility／Resume／module boundaries及完整python -m unittest discover -s tests -v。先驗真Tk root建立銷毀；保存總數／pass／fail／error／skip／環境／logs及matched baseline逐項分類，不skip／mock GUI或降assertions取得通過；獨立功能失敗不得冒稱本change通過證據。
- [x] 7.3 (G3；全部delta；D7) 執行OpenSpec strict validation與implementation verification，建立Requirement／Scenario→tests／evidence mapping，核對完整World／Review、全部task真實狀態、剩餘failure分類及效能限制。新增regression／政策外差異／缺證據不能稱完成；不sync、不archive，等待另行指示。
