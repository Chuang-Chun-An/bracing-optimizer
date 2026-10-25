# 支撐投影間距設計

## 閱讀導航

- **P0 現在必讀（3項）**：方案摘要、D1投影基準、D2局部目標；先跳過歷史evidence細節。
- **P1 實作前閱讀**：D3完整pair集合、D4數值與提交、Architecture Alignment、`tasks.md`；精確行為見三份delta specs。
- **P2 需要時再讀**：保存／UI／匯出讀D5～D6；追溯現況讀白箱對照。封存change只作歷史背景，不作新規則來源。

## 方案摘要

每支先依自己的柱位／目標求局部候選，再把全部實際Jack中心投影到共同支撐方向。只在幾何相鄰units之間比較全部physical pairs，逐一要求≥500 mm；不建立共同柱列／共同區域，不要求支撐重疊。

「unit」是普通單支或一個SharedLayoutGroup；「physical fact」是實體member內某個piece_index的Jack；「共同方向」只作量距座標，不表示共用局部區域或把雙路合成一條支撐。這些分別對應proposal主要流程的群組驗證、局部搜尋、相鄰比較。

## 決策對照

| Decision | 受影響規格（本change下） | 實作任務 |
|---|---|---|
| D1 投影frame不含重疊gate | `specs/support-adjacency/spec.md`「群組幾何不得要求支撐縱向重疊」；`specs/support-common-regions/spec.md`「共同位置必須由現場幾何投影」 | 2.1～2.3 |
| D2 自動只檢查local targets | `specs/support-jack-configuration/spec.md`「自動配置只依各支局部目標而跨支撐比較不分區域」 | 2.4～2.5、3.1 |
| D3 全部physical pairs | `specs/support-adjacency/spec.md`「相鄰 Jack 必須不分區域比較投影間距」「SharedLayoutGroup shall expose physical lane Jack facts within one unit」 | 3.2～3.4 |
| D4 共用numeric／局部工程／transaction | `specs/support-common-regions/spec.md`「投影間距數值判定必須保留工程門檻」「必要接點必須保持局部工程語意」 | 3.5、4.1～4.2 |
| D5 新舊來源與evidence分派 | `specs/support-common-regions/spec.md`成果識別、完整提交、raw保存、typed投影四項 | 4.3～4.5 |
| D6 UI／匯出不另算規則 | `specs/support-common-regions/spec.md`「舊成果顯示與匯出必須附來源限定」 | 5.1～5.3 |

## 現況與白箱對照

動機見`proposal.md`的Why；下表是本輪讀取現行code／tests的觀察，不表示已完成新實作。已同步的`support-adjacency`、`support-common-regions`、`support-jack-configuration`目前明文要求共同區域／同區pair；本change明確取代這些條款，不把它們當成現行bug。RequiredJoints、schema相容及輸出主規格保持。

| Owner／函式或欄位 | 現行行為與本次落點 | 既有證據／未來驗證 |
|---|---|---|
| Domain `support_common_regions.py::build_longitudinal_frame`、`SupportLongitudinalFrame` | exact expression軸向平均；frame含`overlap_lower/upper/outcome`且無正重疊即raise；須把投影建構與重疊判定拆開 | `test_support_common_regions.py`；補分離／endpoint-only／chain cases |
| Domain `SupportCommonRegions`／`build_common_regions`／`SupportTargetMapping` | 1mm柱列matching、canonical planes、local bounds唯一mapping；新live流程不再呼叫 | 同檔column／mapping tests；保留其歷史意義，不再作新admission oracle |
| Domain `SupportJackComparisonFact`／`project_jack_fact` | `unit_id,member_id,piece_index,local_center,local_region,world_point,common_center,common_region,station,outside_physical_coverage`；新facts只需要投影及local metadata，不製造共同region | physical lane／人工B fixtures |
| Domain `support_projection_numeric.py` | `ProjectionExpression`的Fraction AST；`SupportProjectionNumericPolicy.compare`與`compare_projected_spacing`提供certified predicate | 現有numeric cases，加平移／重排／500與499.9回歸 |
| Application `solver_input_builder.py::_build_adjacency_contract`／`_build_common_geometry` | `SupportAdjacencyContract.common_frame/common_regions/target_mappings`及`SupportOptimizationUnit.mapped_target_regions`耦合共同模型；`build_geometry_zone`即使manual也建柱列 | `test_solver_input_builder.py`、`test_support_adjacency_geometry.py` |
| Algorithms `assemble_support_unit_candidates`／`_project_support_units` | actual共同region multiset與mapped targets後置filter | `test_support_adjacency_phase2.py`；改為不改local pool的投影assembly |
| Algorithms `evaluate_support_unit_pair`／`JackComparison` | 雙迴圈但跳過不同`common_region`；comparison含單一`region_id:int` | 新pair不假造region，保留first/second local regions；同檔及plural workflows |
| Algorithms `_unit_pair_snapshots`／`global_spacing_status`／`global_solution_result_summary` | snapshots有跨區skip；null在多unit推成`no_common_actual_region` | 新規則改用實際pair集合及新terminal status；歷史v1走保存audit |
| Application `OptimizeSupportZone` | pre-cache共同target gate、post-local mappingfilter、complete producer；numeric unresolved已有operation-abort | `test_optimize_support_zone.py`、`test_solver_diagnostics_integration.py` |
| Application `SupportPlanEditing` | changed重建geometry／全組facts／comparison；no-op保留原物件；RequiredJoints三槽stale | `test_plan_editing.py`、`test_support_required_joints.py`；只換共同比較contract |
| Application `support_comparison.py` | `SupportComparisonSemantics`、saved/current enums、`_audit_saved_evidence`、`support_comparison_view`、`complete_common_result`；v1完整證據依saved共同region篩pair | `test_support_comparison_provenance.py`需分v1/v2 audit，不可把現有v1 fixture改成假v2 |
| `GlobalSolution.search_diagnostics:dict`／`SolverDiagnostics.from_dict/to_dict` | 前者是raw truth；後者是搜尋typed view、未知extensions不能經typed round-trip回存 | `test_project_results.py`／`test_project_persistence.py`／provenance tests |
| `ProjectResultModel`、serialize/hydrate及Infrastructure persistence | raw nested diagnostics深拷貝／JSON round-trip，marker非Project schema | 同上，補raw alias、mixed versions、失敗／no-op完整對照 |
| `MaterialDetailRow`／`ExportLegality`／`collect_visible_export_legality()` | 工程合法性與`ExportSupportProvenance`來源獨立；adapters不解析marker | Excel／DXF export與provenance tests；沿用欄、annotation及原子audit |
| `main.py::_format_support_global_analysis_lines`／SupportDialog | 顯示共同區／target mapping、跨區不適用；新結果改成投影間距／local targets，歷史照來源顯示 | interface／dialog／summary tests |

Shared目前effective piles／merged pile製作及lane provenance用於local constraints；代表點為兩axis midpoint的平均，只供橫向排序。新比較直接用各lane的正式From／To與各自local center，不需要merged column ledger、canonical plane或兩lane交集station範圍；不得改existing shared生成／長差／local同布局判定。

實際Y1A S13／S14：DXF row柱位約`[7849.94,13449.9]`及`[8549.94,12749.9]`mm，各選local2；現行第一支跨共同柱列被preflight擋下。`test_support_shim_fixture_regression.py::_build_y1a_support_project`有完整15支fixture與這兩組柱位；`test_y1a_actual_group_rejects_ambiguous_common_target_before_local_search`須改為可進local search，不承諾必定有完整合法全域解。既有`test_y1a_local_pool_and_declared_station_phase2_keep_prechange_snapshot`與`support_common_regions_baseline.json`只作local不變基線；新global合法性另外以現場投影全pair oracle檢查，不沿用declared station假設。

## 目標與設計邊界

保留local資料為工程truth、一次建立projection facts、一次certified比較供全部consumers。刪除不再成立的live gates與derived fields，避免只略過一個error卻在manual或cache後路徑再次受common planes限制。不改層級架構、不建新的大型比較framework，不引入schema migration或另一套epsilon。已同意工程變更僅為取消共同區域／重疊與改全pairs；其餘既有條款保持。

## 決策

### D1：沿用共同方向與現場投影，frame不再計算共同重疊

Engineering Hard Constraint：有效finite非零axes、全組無向pairwise angle≤5°、From→To同向、幾何橫向排序與≤1mm tie拒絕均保留。普通長差不限制；shared內部≤5mm保持。沿用現行完整群組軸向平均與確定性origin／direction，不依第一row、lane或候選選方向。全組一起反向仍接受；不自動反轉local資料。

對member i，`P_i(t)=From_i+t*u_i`，`q_i(t)=(From_i-O)·d+t*(u_i·d)`。`u_i`是該member正式From→To單位向量，`d`是群組共同有向單位方向；`t`沿用完整local center，不按兩lane／兩支長度比例縮放。兩Jack間距為`abs(q_i(t_i)-q_j(t_j))`。這等於各Jack中心所作垂直於d的直線之間距離，不是兩中心的2D Euclidean距離。

例：A起點0、local6000，B起點2000、local4500，兩軸平行，q分別6000及6500，距離500可接受；local差1500不是判定值。橫向相隔6000但q相同，距離仍0而非6000。允許小角度時使用dot product，不把自己的實長乘上代表長度比例。whole-group translation、row reorder及lane reorder不改判定（以未因輸入精度而失真的相同幾何為準）。

`SupportLongitudinalFrame`的新live contract只含origin／direction／各member projection expressions。不得先做overlap分類再吞掉error：0～10000與12000～20000、endpoint-only、只有pairwise chain overlap均不要求正長共同交集，也不因irrelevant overlap numeric unresolved而abort。舊overlap／plane pure helpers若仍有真正consumer可保留，但不允許新runtime偷偷繼續使用；不作無關module搬移。

拒絕保留overlap gate：已不影響新量距定義；拒絕raw local offset fallback：起點不同即錯；拒絕raw world float相減再加epsilon：會失去既有certification。

### D2：自動只驗證每支自己的目標，shared局部契約不變

Engineering Hard Constraint：每支JackCount／canonical local target multiset、目標存在、local generated placements符合自己的targets、兩Jack間合法Steel等維持。Ordinary相鄰支撐可以不同count／不同target multiset、不同local柱位。群組不再建立或要求canonical planes、boundary snapping、1mmcolumn equivalent matching、唯一local→common map、max-count strict target或candidate actual-common-target一致性。

Builder將`common_regions/target_mappings/mapped_target_regions`從新live contract移除，以frame取代；`build_geometry_zone`也不得再建common column sources。有效local region範圍仍依各自effective piles判定（shared是既有merged piles）。目標存在性預檢沿用`OptimizeSupportZone`的自動求解pre-cache路徑：不存在local target要在local search/cache前提供既有清楚輸入錯誤，不把「跨共同區」當local不存在。不得將此自動限制無條件移入共用builder，`build_geometry_zone`／人工重算不以自動target不存在拒絕可解析布局；shared內部count／canonical local targets相同的既有基本資料驗證仍保留。

`SharedLayoutGroup`維持相同JackCount／canonical local target multiset、同ordered pieces、全部對應local centers以既有abs1e-9、rel0比較、merged pile local regions／own+partner RequiredJoints contexts。兩lane有限長差／實際世界位置不同可以有不同q；不強迫合成一個代表region或平均q。自動local solver既有constraints決定每lane可用center；manual可解析finite但outside own coverage之工程invalid layout仍依既有B契約計算仿射q並標記，不新增兩lanecoverage交集gate／外插裁切修復。

拒絕只把strict gate設成optional卻保留common facts：仍可能因column chain／來源mapping錯誤拒絕本來有效的manual／auto輸入。

### D3：單一完整physical Cartesian pair集合

`unit_records`保留每個actual physical Jack `(unit_id,member_id,piece_index)`。相鄰boundary U↔V的pair集合固定為`facts(U)×facts(V)`，無region／ordinal／target篩選；不同boundaries不重複。不跨越中間unit去找較遠鄰居；shared內部不互比一般500mm。normal1對normal2有2pairs；normal2對shared雙lane雙Jack有8pairs；兩shared雙lane雙Jack相鄰有16pairs。

每pair用D4同一次numeric result提供distance／valid／predicate metadata。boundary與global minimum從這些records聚合，保存全部並列minimum identities；global spacing合法需全部適用pairs合法，其他工程validity照舊。Region penalty固定0，不加跨區preference／重複transition／score權重。不承諾新global winner／score與舊同區filter相等。

新facts及`JackComparison`不要求`common_region/region_id`；local region可保留供說明，兩端分開記，不假造共同region=1。全部Phase2 stages、fallback、`pair_penalty`／summary／minimum、manual neighbor、diagnostics／readonly trial共用同一evaluator，禁止顯示端重新算q或distance。

完整評估但無pair：單一unit為`no_neighbor`；既有consecutive boundary某側零actual Jack為`no_actual_jack_pairs`。兩者minimum均None，global saved狀態為no-applicable-pairs（若其他boundary有pairs，global仍applicable）。零／額外Jack的可解析invalid manual資料須完整列actual facts，不補Jack、不bridge空unit、不把缺數當幾何失敗。`no_common_actual_region`僅留給v1歷史reader；新流程兩側各有Jack不可能因區域不同而無pair。

### D4：重用numeric、局部搜尋與交易契約

Implementation Detail：重用Domain `SupportProjectionNumericPolicy.compare`、`ProjectionExpression`及`compare_projected_spacing`。數學門檻仍`abs(q_i-q_j)>=500`；1e-9mm僅為精密重算trigger，並非容許不足；既有IEEE outward bounds、exact Fraction expression及Decimal80／160／320次序不另造epsilon。`ProjectedPredicateResult`的raw/refined/error_bound_mm/method/precision_digits/verdict隨pair保存；formatter只讀同一結果，不由顯示四捨五入數再判定。500含等號、499.9失敗；無法認證即numeric-unresolved，不能當pass／no-pairs／普通無解fallback。

Local config／cache key、required_joints_nominal_v1、seed／capacity／search stages、材料比例／local score維持。Cache只存local candidates；每operation使用當下geometry重建facts，不把projection facts加進local identity，也不重用舊frame。RequiredJoints nominal position／side／三槽完整metadata、逐lane evaluator、各自contexts／issue priority／人工stale與無完整candidate的emptyfallback維持。

Automatic builder及數值失敗須保留舊results／cache／dirty／path，numeric在Phase2發生時沿現有accurate phase2_executed診斷；完整可採用結果才原子提交。Manual changed先完整stage，geometry／numeric／shared invariant不可評估拒絕；全部可評估但spacing<500是engineering-invalid，沿既有confirm政策保存。No-op仍不重建frame／新evidence、不升級來源；cancel／stale同樣不改正式狀態。

### D5：新marker及同容器evidence v2，v1作歷史契約保留

Backward compatibility／Implementation Detail：沿用raw `GlobalSolution.search_diagnostics`：

| raw marker `support_comparison_semantics` | `support_common_assessment.evidence_version` | 保存audit規則 |
|---|---|---|
| 缺少／未知（含非字串） | 任意 | legacy-or-unknown，saved unassessed；raw原值不改 |
| exact `common-regions-v1` | 1 | 原v1 saved共同region篩選的完整coverage、terminal、minimum audit |
| exact `projected-spacing-v1` | 2 | 新全部physical Cartesian pairs，無共同region依賴 |
| 已識別marker配錯／缺／未知evidence版本 | 任意不相容值 | semantics保持已識別類型，saved-assessment-inconsistent，不新增load拒絕 |

新producer使用版本2而不是把舊v1字段改意義；保留原key是避免新一套存放路徑，key中的common僅是歷史名稱，不表示新comparison仍有區域。v2最小evidence：`complete=True`、完整ordered unit/member identities與全部physical Jack facts（local center／local region／world point／projected center／numeric所需保存結果／coverage flag）、每consecutive boundary的兩端identities／完整comparisons及terminal、applicable_pair_count、minimum_mm、全部minimum_pair_ids。comparison保留兩實體Jack identity、projected centers、certified distance／outcome／predicate metadata，不要求或生成shared `region_id`。診斷DTO中的表示可小幅調整，但保存audit不得依當前geometry重算。

v2 audit逐identity與結果pieces核對actual facts（一支不漏，含zero/excess）；expected pair identities為所有相鄰facts全積，拒少一pair、多pair、重複pair、偷作同區skip、非consecutive邊、非法terminal、min／並列來源不完整。v1 audit仍用其saved regions及原no_common_actual_region；禁止用v2規則將原合法v1證據判矛盾，亦禁止把v1無pair／min當新投影判定。證據不足不表示stored engineering bool失效：不修改saved valid/reason/score/minimum、raw marker或未知extensions。

Typed `SupportComparisonView`把semantics、saved status（unassessed／applicable-comparisons／no-applicable-pairs／saved-assessment-inconsistent）、evidence issues及current assessment分開。三類semantics互不升級；當次new trial的current outcome為applicable-comparisons／no-applicable-pairs／geometry-unevaluable／numeric-unresolved，後兩者無已完成verdict／minimum。讀取v1或legacy的current新規則值unavailable，明確readonly trial可另附current outcome但不寫回snapshot。

完整newproducer須原子重建四個reserved keys：marker、assessment、adjacency_units、adjacency_pairs；不將舊common target／skipped-region comparison records覆蓋回新版本。其餘合法JSON extensions含未知巢狀值deepcopy保留；`SolverDiagnostics.from_dict()/to_dict()`只作搜尋view，不能拿typed view取代raw。`GlobalSolution`clone、ProjectResult serialization/hydration、persistence、manual/adoption皆保留absence／raw types並隔離mutable alias。JSON-safe數值，不存Decimal／NaN／Infinity。不新增Project schema欄或nested必填load validator；既有dict容器與RequiredJoints結構拒絕不放寬。

拒絕沿用common-regions-v1標記新結果：舊filter與新全pair的同樣minimum=None完全不同。拒絕load時重算／升級：破壞U1歷史保存及no-op。拒絕只查marker或minimum：無法知道完整coverage。

### D6：UI與既有匯出owner只讀typed來源／比較結果

新結果analysis顯示兩端local regions、實際projected centers及distance，說明不分區域比較；移除新流程的common target mapping／跨區跳過說法。Target輸入仍寫局部區，DXF新Zoning仍空白。Historical v1的舊比較資料可顯示，必須清楚來源，不把其同區minimum當current all-pair minimum。

沿既有Application來源DTO，不在adapter讀marker。舊labels保留：legacy「舊語意／來源未確認；共同規則未重算」、v1一致「共同區域比較（已保存判定）」、v1不一致「共同區域語意；保存評估證據不足或矛盾」。新v2一致「投影間距比較（不分區域；已保存判定）」、不一致「投影間距語意；保存評估證據不足或矛盾」。此為保存來源，均不宣稱Load／export重新驗證；v1／legacy頁面另明示新投影間距規則未重算。已保存工程invalid仍依原warning政策。

`MaterialDetailRow`的來源投影與`ExportLegality`保持分開，`collect_visible_export_legality()`不因來源變bool。Excel沿第13「比較語意」欄，前12欄／筆數／material數量不變。DXF沿SD_RESULT_SUPPORT的source MTEXT、SD_RESULT_SOURCE_CJK style、role=strut／item_type=support_semantics及每visible physical member identity；不移入invalid warning層或增加Jack／dimension／warning計數。兩DXF模式、shared逐lane均沿既有磁碟重讀audit與原子replace；驗證失敗保留目的檔／正式狀態。

## Architecture Alignment

沿用既有Architecture，依`docs/ARCHITECTURE.md`的Domain／Application／Algorithms／Infrastructure／export ownership，不改dependency direction。Domain負責frame與numeric pure rules；Algorithms只接typed projection contract建立候選unit／pair／global；Application負責Project→contract、完整提交、來源audit及export DTO；Presentation讀DTO；Infrastructure只作序列化／格式輸出及audit。Domain不依賴UI／Application／檔案，Algorithms不解讀rows或raw marker。

Single source of truth：Project axes／local piles／TargetJackRegions／RequiredJoints為輸入；完整local placements為成果實體；本次frame與certified pair records為當次derived assessment；raw saved diagnostics為保存來源。UI、summary、export不另造classification／epsilon／pair集合；typed view只讀raw，不寫回另一truth。既有歷史例外維持，不作無關架構整理。

## 規格替代與覆蓋策略

MODIFIED沿原Requirement與全部Scenario標題保留其他邊界；已相反的舊功能用REMOVED（含Reason／Migration）及新ADDED明確替代，避免把舊「跨區不比較」scenario偷偷刪掉又稱不變。

| 退役規則 | 替代及必保留邊界 |
|---|---|
| 全組正重疊幾何 | 新群組幾何；finite／5°／signed／tie／shared5mm仍測，分離／接觸／chain可進搜尋 |
| 同區spacing／minimum／diagnostics／無同區狀態 | 新全部投影pair／minimum／diagnostics／無actual pair；等號、shared、人工、numeric失敗均覆蓋 |
| column matching／canonical planes／unique mapping／strict targets／overlap clipping | local-only targets；舊1mmchain、missing column、長短錯開、shared來源boundary不再是admission gate |
| 舊shared來源／local-common資料分離 | physical lane projection／local-projection分離；不平均、不複製merged柱到代表線、不改local engineering |
| 舊必要接點與共同區域關係 | 新必要接點保持局部工程語意；全部nominal、side、issue、cache、stale與失敗保護不變 |
| 自動common target及manual同區規則 | local自動targets、人工豁免、全部external pairs；不移除count／separation／shared local一致性 |

## 風險與取捨

- [跨區pairs增加，新全域解可能變少／選解變更] → 明示BREAKING；每boundary最多依現有1／2Jack及兩lane有限展開，不以容量調參掩蓋工程限制。
- [漏改manual／summary／fallback使兩套規則並存] → 共用evaluator、獨立全pair oracle、明確搜尋新live `common_region/mapped_targets/skipped_pairs/no_common_actual_region`殘留；歷史reader命中不等於殘留bug。
- [v1證據被新audit錯判或新結果偽裝舊版本] → 捕捉真實現行producer v1 fixture、版本交叉矩陣、缺一pair／minimum tie負例。
- [既有dirty work／其他change同時演進] → apply前重新讀狀態與相依contract，只修改本scope；不還原任何既有變更。
- [輸入float本身已因巨大平移丟失幾何] → 維持既有numeric可認證邊界，不宣稱可恢復遺失資訊；不確定時明確拒絕評估。

## 遷移與回復計畫

本輪僅規劃。Apply時先捕捉現行local及v1 producer基線，再改liveframe／pairs，接來源分派與UI／exports，完成針對性及Solver／boundary回歸後才更新長期docs。無Project migration、無自動重算、無批次改assets；現有v1／legacy照U1可開啟／保存／顯示／匯出。使用者下一次明確完整auto或changed manual提交才取得新marker。

若需回復本實作，不能把新v2改標v1；較舊程式若不認識新marker，應保守當unknown來源。現有raw extension round-trip使檔案結構可保存，但不保證舊程式可聲稱新comparison已驗證。無未決工程問題；若實作需要更動既有schema、RequiredJoints或未授權工程規則，另行回報決策。
