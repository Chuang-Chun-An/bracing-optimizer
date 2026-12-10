## 閱讀導航

- **P0 現在必讀**：方案摘要、D1未啟用邊界、D5 root/body frame隔離；其他Decision可按Stage閱讀。
- **P1 實作前閱讀**：B讀D2/D3；C讀D4/D5；D讀D6；各Stage驗收／rollback讀D7，spec R1–R9及tasks對照。
- **P2 需要時再讀**：planning-evidence的現行code與已核准oracle索引；父D5/D6人工相容及diagnostic producer屬Change 3，可先跳過，不重新設計。

## 方案摘要

`原fragments＋既有scope proof → B immutable exact-support bundle／coverage → C root tracks＋selected-body measurement view → D finite source／terminal adapter → 原ownership與selection`。

此路徑只由focused tests與隔離驗收呼叫。正式Importer仍走原legacy；沒有feature flag或`if proved: canonical()`。一個CornerBrace限定support模組承載有限幾何／trace與body view，既有pure recognition模組保留候選、工程門檻與resolver的owner，不建立新通用framework。

## 決策對照

| Decision | Delta | Tasks／交付 |
|---|---|---|
| D1 消費Change 1、正式route不接線 | R1/R8 | 1.x、6.x；scope負例、canonical calls=0 |
| D2 原binary64 exact line／interval union | R2 | 2.x；exact gaps與方向不變性 |
| D3 不可變raw provenance與atomic coverage | R1/R5 | 2.x；逐part來源、無權限擴張 |
| D4 Continuous seed與完整hypotheses | R3 | 3.x；100mm、75mm、pair ledger |
| D5 Selected-only body測量與root score分離 | R4 | 3.x；共同frame／有限長積分／反向測試 |
| D6 Terminal／ownership有限輸入adapter | R6/R7 | 4.x；完整source IDs、continuation／競爭反證 |
| D7 分層oracle、legacy exact、停止回復 | R8/R9 | 5.x、6.x；逐筆證據與完整scope review |

## Context／目標

動機見proposal。已封存Change 1實作在`corner_brace_scope.py`三類frozen records，Importer原展開旁附leaf metadata，Workflow在唯一`_recognize_staged`→convert接點凍結context；`_Primitive/_GeometryGroup.scope_evidence`不進result。不能再照父Stage A舊草案重建這些records或修改Workflow其他假定入口。

目前`corner_brace_recognition.py`以單segment長度選seed、端點一票平均offset，body直接比較兩track各自offset；selection用root投影interval union與共用fragment IDs，ownership也要求selected IDs可在source table解析。這些實際接點決定B–D需要分開root view、body view及source adapter。

目標是交付可測的canonical core及完整finite evidence；不是另一套正式recognizer、不變更Domain/Solver／Review交易。工程hard gates保持原owner，selected-only frame與length weighting沿用父change已核准D2/D3，不再選政策。

## D1 依賴與未啟用邊界

前置為已封存的`2026-11-19-prepare-corner-brace-normalization-scope-proof`及main spec `dxf-corner-brace-normalization-scope-proof`。沿用`_CornerBraceLeafScope/_CornerBraceOperationScope/_CornerBraceScopeDecision`與`_assess_corner_brace_scope`，不修改其producer／eligibility政策，不將`proved`單獨當作可任意重用的安全旗標。

Core入口從同次caller的group／完整leaf facts／operation context取得immutable snapshot，核對現有root、sources與proof一致；沒有完整對應即整root不可canonical。必要的再核對使用原evaluator及實際來源，不建立新scope resolver／token registry。禁止將舊decision套到已換geometry/leaf集合或其他operation。

實作落點與依賴：

| 位置 | 最小改動 | 正式行為邊界 |
|---|---|---|
| 擬新增`corner_brace_visible_support.py` | exact-support／raw fragment／coverage／body measurement小型frozen值、pure幾何helpers | 只依stdlib、既有geometry/models/scope contract；不import Importer／Workflow／GUI |
| `corner_brace_recognition.py` | canonical限定私有builders／measurement adapters；原enumeration／relationship gates重用 | 既有public caller未提供canonical view時完全保留legacy；不全域改`canonical_direction/_q/_stable_hash` |
| `recognition.py` | 原primitive→source轉換的最小共用helper、獨立私有canonical core協調入口 | `_corner_brace_candidates_from_group`仍只原legacy build/ownership/selection；不把core結果做正式Candidate／messages |
| 既有graph／ownership modules | 作不改政策的consumer與測試邊界 | `build_finite_source_graph/classify_corner_brace_end_plates`及memo／LRU不改算法 |
| Importer／Workflow／models／state consumers | 本change不改 | 所有正式route、serializer、人工state仍原行為 |

原source轉換只抽出一次既有生成規則：`source_handle:primitive_index:segment_index`、原length filter與ordered line保持exact；額外raw snapshot在排序前另存原方向、endpoints bits、leaf metadata、原ordinal。不得由已排序`CornerBraceSourceSegment.line`反猜原方向。若共用抽取會影響舊call contract，保留legacy wrapper與完全相同輸出，不新增第二套ID生成器。

新入口由tests直接呼叫，正式call graph沒有它；可在existing pure helpers增加私有可選view接點，defaults走舊路。不能先掛到Importer再靠常數False「暫時停用」。新module不反向import recognition/core，避免循環依賴；協調入口在現有recognition owner。

**不變事項／回復：** 正式canonical calls=0；新helpers故障不影響legacy。抽取helper或預設分支造成任何差異就撤回該接線，不改golden。這個change未部署部分產品政策。

## D2 Stage B：Exact finite support

以標準庫的精確有理數表達每個有限binary64值（`as_integer_ratio`），對兩點建立`a*x+b*y+c=0`，清分母／gcd並固定符號得到exact line key。沿非零座標作exact interval參數；順序、相等、區間聯集與最長support比較均不用`_q`、float投影、bbox或tolerance。

每line閉區間僅在overlap／包含／端點相等時union。每個maximal interval保留實際extrema的原精確座標，不按SOURCE_PRECISION_MM或50mm seam填gap。計算+0/-0同位置，raw bits分開保存。Nonfinite、退化或無法表示者回報整root不可建立，不略過有問題的輸入繼續部分canonical。

Graph仍在下游依原有限交點／數值閉合政策建立；union不採用該數值精度。正gap不會增加visible線長、seed或板外continuation，即使downstream既有seam允許coverage分類合併。新geometry ID／canonical order只依scope與exact finite geometry；其digest保留可檢查內容，不是正式member identity或新persistent key。

**Focused與停止：** exact/reverse、covered/multiple covered、partial overlap、exact adjacent、subprecision正gap、near-collinear、signed zero、entity-order、nested/reflected Block原世界geometry。任何填gap、近似union、跨scope或原binary64丟失即停；撤回B helper，正式legacy無須state migration。

## D3 Stage B：來源與coverage是另一層

只新增必要的CornerBrace值，不設generic metadata hierarchy：

| 私有資料 | 最小內容／owner |
|---|---|
| Raw fragment record | 原segment ID、root source handle、leaf handle、entity type、instance path／transform證據、原WCS endpoints及bits、方向、原順序、authority引用；原catalogue仍唯一source truth |
| Canonical interval與coverage atom | exact line／endpoints、各positive interval interior的原fragment集合、端點closed coverage、duplicate/covered關係；只作trace |
| Root support bundle | 同次scope proof＋有序maximal supports＋完整raw/coverage；由root caller擁有，無live entity或Workflow |
| Selected-body measurement view | selected support references、body common frame、兩側實際／merged投影intervals、weighted offsets／midline／width；不回寫root tracks |

每atom精確指出原片段只覆蓋哪個子區間；相鄰閉區間共享端點也要能追溯。Trace界點不能全部塞給graph當split markers；否則會把hidden endpoints重新升為物理證據。Global carrier、body-selected finite interval、graph實際intersection及raw coverage atom各有用途，不以一個ID代替全部。

Bundle與view保持深不可變、無global持有、無cache、無serializer field；完成或exception丟棄。既有資料models不新增欄位；當次core結果可持有typed body/ownership evidence與mapping供tests核對，但不掛到正式`DXFImportResult`、`EntityDebugInfo`、ReviewItem或debug payload。原fragments可變數量／順序只改trace，不改幾何權重。

**Focused與停止：** 每個原ID／方向／Block path／bits都能追回，短handle不得支持整carrier。若無唯一leaf/provenance或有mutable alias則整root不可canonical／停止Stage；不選最小handle補缺。

## D4 Stage C：Root方向與tracks

在canonical supports split成graph edges前，以exact squared length比較合法`>=100mm` seed與代表長度；恰100可seed，600拆8×75相同。Directions仍依原2°規則完整列舉、所有maximal offset windows保留；代表取最長continuous interval、等長用exact geometry key，正負號由geometry固定。不全域改既有canonical_direction的小數行為，以私有canonical branch處理geometry-only tie。

較短supports沿原規則加入已成立方向，不要求body兩selected tracks各自重新seed。Track offset以unique finite-length積分；其root normal、實際finite投影、50mm seam後merged view與selected-body測量分別保持。不同可見offset的支持不可因投影重疊被當成duplicate。

Root intervals的實際union與seam merged intervals都保留：`<=50mm` seam仍由原downstream規則處理，但gap沒有source coverage。Track/pair無first-fit、longest-only、80%預篩或候選cap。`GeometryTolerances`及其他roles不改。

**Focused與停止：** 100等號、graph分50、未選長support、0/20/40 windows、2°／25mm兩側邊界及全10,071-pair oracle。漏pair或新增selected seed否決即停，撤回C未接線接點，不改容差。

## D5 Stage C：Selected-only共同frame與D3積分

對每一pair的兩selected physical支持作exact finite union，代表取其中最長continuous interval（用exact squared length比較），同長依exact端點key。只用這些selected geometry建立body canonical direction/normal及符號；禁止根據未選root supports或raw IDs取代表。此處不套100mm gate。

在同一normal n下，對每track唯一finite線形計算：

`offset = sum(length(s) * (dot(n,a_s)+dot(n,b_s))/2) / sum(length(s))`。

Canonical order固定加總；overlap一份、gap零份、不同offset支持各自計入。長度正規化／浮點單位向量只是測量出口，exact union/key不轉回float判等。Separation是兩offset差絕對值，midline由共同frame與兩側finite extent構造；保留全部既有工程門檻。

**兩種view不可混用：** root track／selection view保留原root projection與maximum-evidence score來源；body view供width／midline、terminal contacts與relationship station／coverage／gap。`select_corner_brace_body_outcome`不能吃到回寫了body投影的root tracks。需要既有model形狀時以私有adapter產生臨時measurement copy，保留同一selected support references；不能用`replace`後的body copy回灌selection。Body evidence仍無relationship分類／coverage結果。

`assess_corner_brace_relationship`的canonical私有接點重用同body view與既有hard gates；`_refine_corner_brace_axis_intersections/_corner_brace_center_axis`只作未接線測量helper接合來源，不改正式candidate mutation／connection／diagnostic producer，也不在core重建整份Review。允許focused直接提供既有有限Waler/Strut事實驗measurement，正式工程association留Change 3。

**Focused與停止：** 290固定、300/900→15、selected短支持、未選tilted長線、direction/sign tie、permutation；逐ledger核對frame／width／gate理由。保留442舊raw physical bodies與72已核准新增的原因，不只驗514總數。保留initial-probe「body projection回灌selection導致67正式braces」負例；若root score被改或假消歧即停，不調KPI／expected。

## D6 Stage D：Finite terminal／ownership輸入

`_terminal_plates`保留legacy預設，canonical私有接點由同scope transverse carrier與兩selected rails同端finite contacts形成cut，cut每段要有actual coverage；carrier真外側支持不能裁掉。只有一contact、無限延長才相交、缺coverage或非terminal者不得造cut。Terminal cut不是ownership或body成立必要條件。

供graph/ownership的computation sources採一致的finite interval IDs：依真selected coverage、可見contacts及必要支持邊界建立當次有限pieces，不把raw coverage atoms全作graph splits。Graph仍以實際有限intersection建立分割，全部visible分支保留。Source table、body selected fragments、outline edge支持與trace lookup必須可互相解析；hidden covered端點本身不給junction／terminal權限。

Computation `source_handle`只承載既有consumer所需的已證明root owner membership；完整原root/leaf handles仍由bundle原子mapping提供，不能以scalar欄位宣稱某short覆蓋整carrier。沒有唯一owner或完整interval映射就不可canonical，不用代表handle／first match猜配。

同carrier disjoint selected intervals不因ID相同而假衝突；真shared nonzero finite interval以一致atoms及角色保持衝突。Atomization只對齊已存在的selected finite支持，不憑空裁rail造獨立body。Ownership的same-rail continuation仍到真正中斷處，不能為維持獨立性隱藏合法反證。Selection的最大evidence目標、原root分數及ownership component政策不改；若需改目標／tie政策才能通過，停止回review。

`build_finite_source_graph`、`classify_corner_brace_end_plates/anchor_end_plate_outlines/_body_support`讀adapter sources／bodies，保留完整polygon／contours、兩rail錨定、真正板外continuation、全部本體支持及競爭host／唯一無循環分解。保留原`<=1e-6mm`數值政策、finite_junctions root-local memo與ownership LRU；不新增predicate cache、不改resolver特判Y05。

**Focused與停止：** T中段／端點／covered、長carrier hidden short、零plate、outside continuation、真／假shared finite支持、多host／缺邊／凹polygon／cycle、untraceable selected ID。完整149-root ownership證據是逐root oracle索引；178D/18AF/19D4的31/15/25競爭bodies、unproved與0正式brace/relationship語意保留，core回傳resolution供核對，未產生正式warning。任何丟支持／造continuation／假conflict或需要改ownership policy即停，撤回D adapter。

## D7 分層驗收、oracle與交付

| Gate | 輸入／比較 | 不可宣稱 |
|---|---|---|
| B | synthetic exact union／scope／每atom來源、原binary64／順序 | computation減少就是加速 |
| C | 已核准10,071 pairs、physical支持／frame／width／理由；442＋72 raw evidence | 514 raw等於正式workflow通過 |
| D | 全部相關contours／terminal／ownership／finite conflict／selection；逐root proof | graph表示每欄都必須舊版相同，或少warning就是正確 |
| 正式非干擾 | 五份正式sample的完整latest legacy payload、source／manual／serializer；canonical calls=0 | 使用父513／290改本change golden |

Ledger低階測例可直接使用已保存的physical geometry及其明確scope前提，測量helper不授予live scope資格；bundle整合tests一律用Change 1實際proof。歷史149-root oracle不能把當前67 proved／82 fallback升成149 proved。逐149索引標明「core-contract測例／actual proof path／fallback」及前提；不為達歷史總數繞過guard。正式five-sample驗收全部仍legacy，Y05第三層仍149 roots、60 braces、277 evidence、60 relationships、454 diagnostics。

測試資料若從本機tmp evidence轉成portable frozen fixtures，只複製本change所需contract projections並記錄來源hash；不用pickle作產品input、不把tmp當已發布test dependency，不改原reference／golden。Exact-support／來源bits按exact比對；工程測量按既有欄位政策與逐筆oracle理由核對，不臨時加epsilon、刪欄位或只看hash/count。差異需逐項解釋；不能判定就停，不重新開泛用B1/B2調查。

**實作時的test順序：** new geometry/scope→existing rail/relationship＋canonical D3→ownership/junction＋canonical adapter→module boundaries→corner/repair/exclusion/elevation/confirmation/workflow/recovery regression→五檔exact。本輪僅規劃這些測試，不執行。既有4項Tk skip是Change 1環境限制，不當成Change 2已通過；Apply時如仍skip須揭露，不能刪assertions。

沒有performance run或百分比gate，不把core observer時間當產品速度。Change 3未建立；本change完成只表示B–D core可review，不表示正式normalization／identity／diagnostics／Resume或整個父change完成。

## Architecture Alignment

沿用ARCHITECTURE §3.6的DXF pure recognition→models/geometry方向。新support module只管理derived exact值與views，無IO／GUI／Workflow依賴；recognition協調既有pure body／ownership operations，Importer與Workflow是原source與人工state owner，均不改。原raw catalogue是source truth、root tracks是hypothesis truth、body view是單一selected測量派生值；views不能互相回寫，避免另一份可編輯工程truth。

沒有Domain/Solver、schema/persistence或正式Workflow truth變更；本輪不改長期docs。未來實作若真的需要改這些truth則是stop gate，不在收尾順便更新。Manual／diagnostic consumers仍用legacy evidence，不解析新debug，也不在本change另建body。

## 取捨與拒絕方案

| 方案 | 不採原因 |
|---|---|
| 只做duplicate dedup | 不滿足已核准75mm continuous seed與D3契約 |
| 全域改舊rail builder／helper預設 | 會提前啟用半套政策、改legacy結果 |
| 另寫ownership resolver／selection目標 | 超出B–D輸入adapter，可能清掉真競爭證明 |
| 以raw coverage endpoints全部切graph | 重新把hidden fragmentation變成物理票數 |
| 把body投影copy傳回root selector | 已有67-brace反例，造成假唯一 |
| 把全149 oracle當safe proof | 幾何證據不是style／高程／人工authority證明 |
| Framework／schema／cache／public旗標 | 不屬這個未接線pure core的需要 |

## 風險、回復與Migration Plan

Exact arithmetic可能增加core成本，先驗正確性不承諾收益；不換近似／C extension。Adapter可能遺失raw方向、selected IDs或outside continuation，逐atom與完整ownership負例查核。Root/body frame混用以雙view immutable tests及initial反例防止。Shared helper抽取可能改legacy，先保留change-before全欄位reference，任何差異立即停。

B→C→D分Stage review，通過相鄰focused再往後；正常資料缺proof回報不支援，程式錯誤不可被無聲fallback掩蓋。Rollback逆序移除D/C/B未接線接點與新module，還原raw-source抽取wrapper；不回復其他原有dirty檔，不動人工record／DXF／golden。無新持久資料，**不需要本change migration**；這不擴張為未來Change 3全面免migration承諾。

## 未決事項／停止位置

沒有新增產品政策問題；私有helper命名、資料容器拆法及portable test fixture檔名是局部implementation choice，受以上邊界約束。本輪完成Planning consistency與strict即停止，所有implementation tasks保持未勾選；需另行Apply授權。
