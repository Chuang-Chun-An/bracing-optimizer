# 實作與驗證任務

## 閱讀導航與實作前閱讀

- **P0 現在必讀（3 項）**：proposal「已確認規則／本輪白箱修正／前置 change」；design D0／D6；下表目前即將開始的 task group。先跳過其他 groups 的模組細節。
- **P1 實作前閱讀**：每 group 按表讀對應 requirements；修改 Solver 檔案前另讀 `docs/SOLVER.md` 及最近的 regression tests，修改 layer boundary 前讀 `docs/ARCHITECTURE.md`。
- **P2 需要時再讀**：manual／persistence／diagnostics 讀 design D5／D6；shared 讀 D4。Waler、DXF member 辨識及 unrelated active changes 可先跳過。

**Marker、U1、1e-9精密重算觸發、S1現場column來源及雙路B已確認；雙 Jack 與必要接點均已完成實作／驗證／同步／封存。S2新增人工range拒絕維持撤除。D0.2第六份delta已補齊；本輪D0.4必要接點介接更新及完整文件／模擬merge／strict planning檢查通過，三份delta共173個scenarios、50個實作checkbox未勾選，無待決工程／產品或檔案範圍選項，READY FOR APPLY僅表示規劃就緒。** 所有checkbox代表未來實作／基線核對，保持未完成；本輪只修本change六份planning artifacts，不改code／tests／主規格／前置或archive／schema／assets，不執行apply／implementation verification／sync／archive。下列測試及verification／sync皆是未來任務。

前置證據見 `../archive/2026-10-14-add-independent-support-jacks/tasks.md`「完成驗證摘要／封存紀錄」；已有40／40 tasks、既有1959 tests零failures／2 skips及五份主規格同步紀錄。本change全部實作checkbox仍未完成；規劃補齊不勾選實作任務。

目前基線另含 `../archive/2026-10-17-add-required-support-joints/tasks.md`「Apply 驗證報告」「Sync／Archive 紀錄」的29／29 tasks、2017 tests／1 skip及四個capability同步證據，code／test來源見design D0.4。同步／封存由其他流程完成；本輪只讀其結果。該報告不是本change已實作或本輪重跑測試。

| Group | 開始前必讀的 proposal／design／spec |
|---|---|
| 1 前置與基線 | proposal scope／前置 change；design D0／D0.4白箱；jack-configuration兩個MODIFIED requirements；common「必要接點與共同區域必須維持獨立契約」；正式 plural／required-joints／same-direction／schema 4 契約 |
| 2 匯入與手動分組 | proposal流程；D1；adjacency「DXF 新匯入支撐必須保留未分組」、Main |
| 3 幾何與全組交集 | proposal共同重疊；D2；adjacency geometry／ties；common「共同位置」 |
| 4 柱列與嚴格目標 | proposal已確認規則；D3；common「正交柱列」「局部目標」「嚴格共同目標」「不裁切」 |
| 5 候選投影與比較 | proposal 500 mm／不變事項；D4；adjacency spacing／SharedLayoutGroup／Phase 2／minimum |
| 6 人工與診斷／快取／來源 | proposal failure流程及U1已確認決策；D5／D6；common人工／語意識別／完整提交／顯示與匯出；adjacency歷史成果／diagnostics／failure |
| 7 Round-trip／長期文件／最終驗證 | proposal scope／白箱修正；D6／Architecture Alignment；common marker round-trip／no-op；adjacency failure／unrelated |

## Apply 執行狀態

使用者已於本輪明確要求 apply，授權依本清單修改本 scope 的 production／tests 與驗證；上方 planning-only 邊界為先前規劃輪紀錄，不再限制本次 apply。起始198項回歸通過、1個既有skip；五組現行局部候選及四組原始歷史成果已保存於 `tests/fixtures/support_common_regions_baseline.json` 與 `tests/fixtures/support_common_regions_legacy_projects.json`。原始log及他人既有修改快照位於 `tmp/revise_support_zoning_common_regions/`，不回復或覆蓋其他工作。未完成的行為不勾選；同步／封存另依完成時授權與workflow處理。

## 1. 確認前置完成與回歸基線

- [x] 1.1 Apply 起始依雙Jack／必要接點的封存及主規格同步紀錄核對正式 JackCount／TargetJackRegions／placements／RequiredJoints／required contexts／schema 4／同向 gate／人工 target 豁免；必要接點四個capability以已同步主規格為正式來源，封存delta僅供追溯，不重複套用。保留工作樹既有修改，若再drift先修本change，不修改其他change。（D0／D0.4、proposal前置依賴）
- [x] 1.2 讀 current scoped diff，以必要接點完成版本固定普通／shared、單／雙Jack、空／非空RequiredJoints的local pieces、centers／regions、valid／reason、score components、候選順序與deterministic retained pool baseline；既有support_required_joints_baseline.json只證明空設定對更早版本回歸，不能代替非空基線。只對本scope共同target／比較接受後續global差異，保留他人修改與原assertions。（D0.4／D4、common必要接點／adjacency unrelated）
- [x] 1.3 核對同步後完整support-adjacency與本delta，包含未改動的requirements，不只核對scenario名稱。2026-10-16已補完整方向gate／缺值契約MODIFIED，保留原8／5個scenarios；確認一般5 mm限制不殘留、shared內部5 mm保持、距離適用性使用common region而非local同號，None與歷史unassessed／numeric-unresolved分開。後續基線新增或語意衝突先停、修本change並strict validate，再進group2。（D0.1、三份delta）
- [x] 1.3a 實作起始重讀2026-10-17已補齊的support-jack-configuration delta，核對兩個完整MODIFIED requirements與主規格的4／3個原scenarios、5個新增cases，確認跨unit local comparison／禁止common mapping舊文字已由delta替換，而local保存／canonical排序／人工豁免／身份規則不變。對完整support-adjacency與support-jack-configuration做read-only模擬merge／strict planning；若基線再變動先修本change，不直接改主規格。此checkbox是未來基線核對，不是本輪planning補件完成標記。（D0.2、jack-configuration兩個requirements）
- [x] 1.4 依U1從必要接點已完成、common尚未實作的producer取得通過當前完整結構（含RequiredJoints三槽／required issue來源）的無common marker真實歷史fixture，記錄完整local placements、stored valid／score／minimum／diagnostics原狀，保留invalid與無Support result案例。不以新common producer預設值或手工替舊封存快照補欄假冒歷史；較早缺RequiredJoints檔另作拒絕載入案例，不改正式assets／schema。（D0.4／D6.4、common成果語意）
- [x] 1.5 對照D0.4實際函式／fields／tests與必要接點已同步主規格，逐項確認整數交界／actual local side、最多六點shared contexts、預檢／cache版本、空非空搜尋與失敗adoption、人工三槽stale／invalid保存及required metadata；核對封存19條requirements／96個scenarios已進入主規格，再以現行main→本三份delta做read-only模擬merge，不重複套用required deltas，保留全部原scenarios／未改requirements。契約衝突先回報。（D0.4、common「必要接點與共同區域必須維持獨立契約」）

## 2. 退出 DXF 自動分組，保留手動分區

- [x] 2.1 更新 `project_service.py` 的 completed Review staging，不再呼叫 initial Zoning preparation；以 `test_project_service`／`test_dxf_initial_zoning` 驗證 Replace／Append、未完成Review、staging不改current state，Append舊membership不變。（D1、adjacency匯入）
- [x] 2.2 更新 `dxf_import/models.py` 新 row projection 為 Zoning 空字串，移除 DXF fallback／stale initial值影響；以 `test_dxf_input` 與 boundary tests 驗證普通／accepted shared rows留白，IDs、geometry、constraint associations、plural預設與sharedcanonicalmapping不變；RequiredJoints新row三空槽各自獨立、既有geometry update／copy保留原position／side／slot契約。（D1／D0.4、匯入／unrelated）
- [x] 2.3 精確退役僅供一般 initial grouping 的 helper／入口／field，將原自動分類測試改為新匯入契約scenario，不藉刪tests掩蓋差異；驗證沒有production call再產生DXF-Zn或按Waler／material分類，不改雙路recognition。（D1、REMOVED requirements）
- [x] 2.4 Main支撐求解入口顯示先指定分區的指引並只選非空Zoning；以UI入口tests驗證全留白不開Solver、部分留白不阻擋合法Z1、手動分組／存檔不被auto-reclassification覆寫，shared兩lane基本同分區檢查保留。（D1、Main／未分組scenario）
- [x] 2.5 執行 nearest DXF／Project／Main focused tests 及 `test_dxf_module_boundaries`，確認辨識出的工程 geometry／shared 關係未因取消分組改變，通過後進 group 3。（D1、adjacency unrelated）

## 3. Pure共同 frame 與群組幾何

- [x] 3.1 在Domain建立小型typed共同frame／projection outcomes並沿用前置方向gate；以新`test_support_common_regions`驗證非零axis、任兩角差5°含等號、mixed From→To拒絕、全同向／全反向、row reorder及O平移不改距離／對應，Domain不依賴Application／GUI。（D2、common共同位置）
- [x] 3.1a 實作 D2.1 Domain numeric policy／frozen predicate outcome，1e-9只是重算觸發、沒有 engineering epsilon／relative world tolerance；near threshold或error bound跨界重算完整expression，80→160→320與精確identity／保守誤差界明示。以解析 oracle 驗 raw 499.99999999999994但真值500接受、499.9失敗、500兩側、endpoint零／負／微小正overlap、已判定微小正長不被抹掉、最大精度不可判定保留正式state、large origin／row／lane permutations。新增各precision值／顯示字串相同但保守interval仍跨500的fixture，必須NUMERIC_PROJECTION_UNRESOLVED；穩定Decimal不是認證。確認formatter／minimum引用同一outcome、不提交任何部分result／marker／minimum／cache。（D2.1、common投影數值）
- [x] 3.2 普通Zoning移除5mm長差gate，保留shared內部5mmscope及5°／transverse tie；更新`test_support_adjacency_geometry`／`test_solver_input_builder`，驗證長短合法、shared內部仍受原限制、兩個builder入口與manual共用入口／方向gate皆不殘留普通length拒絕。覆蓋新增「同向長短普通支撐不被方向gate重新擋下」，混向仍在cache／Phase1前拒絕。（D2、adjacency geometry／方向gate）
- [x] 3.3 用全部physical projected axis intervals建立交集，新增正長／零長接觸／分離／鏈式重疊／單unit／shared含全部lanes測試；正好接觸拒絕、0～12m與4～10m接受，不用rounded length或1mmepsilon補成重疊。（D2、geometry overlap scenarios）
- [x] 3.4 Application 擴充既有 ZoneInput／AdjacencyContract 傳共同 frame 及 unit mapping，保留既有 geometry representatives／consecutive pair set；以 builder permutation／shared／跨 Zoning tests 驗證只有選定組參與，不按 ID／row 猜 order。（D2／D4、Phase 2）
- [x] 3.5 執行`test_application_domain_boundaries`及最近geometry／inputtests；輸入失敗must保留Project、result、cache、dirty，Domain新增module不形成反向依賴。（Architecture Alignment、failure）

## 4. 正交柱列、唯一映射與嚴格目標

- [x] 4.1 依已確認各lane現場source建共同柱列，Domain實作1 mm projection clustering、成分全距／median，不能改local greedy dedup；測試0.999／1／1.001mm、0／0.75／1.5鏈式歧義、median與source membership、row／lane重排、無柱／outerregions、邊界exact後區及D2.1數值重算，不修改local piles／Column exclusion。鏈式歧義須COMMON_COLUMN_ALIGNMENT_AMBIGUOUS，整個當次Zoning為geometry-unevaluable；auto／manual／readonly不能只跳過部分targets，不提交部分result／minimum／marker／cache／dirty。（D3／D4、common柱列）
- [x] 4.2 實作finite boundary source→plane ID唯一mapping→derived bound替換→unit有效範圍相交→positive interior核對，保留original／aligned bounds、shift／plane IDs及local編號；測試長local2／短local1同區、同編號異區、internal缺柱一對多、3000／3000.8→3000.4的對齊、同plane空區／顛倒／多plane來源、From／To不snap／不補柱、actual q=3000.2不移位、自動mismatch counts與manual豁免，不靠候選猜區。（D3、common局部目標）
- [x] 4.3 先逐physical lane完整target mapping，驗shared原local數量／targets及mapped multisets一致，才折成一個SupportOptimizationUnit計算M／Counter。測試雙Jack[R2,R3]一致、單Jack子區、[R2,R4]衝突、全單Jack異區、[R2,R2]multiplicity、shared只算一unit與row／lane重排。第二lane第二target映射失敗回TARGET_COMMON_REGION_UNRESOLVED，唯一但shared映射不同回SHARED_TARGET_COMMON_REGIONS_INCONSISTENT，先於一般Zoning conflict且不被第一lane掩蓋；兩者只限automatic。（D3、嚴格共同目標）
- [x] 4.4 自動build_zone／request依physical geometry→ledger／planes→lane mapping→shared target invariant→input units→strict unit gate，並保留_solve既有required preflight在cache key／lookup、生成／Phase2前及local target unreachable前執行；input builder common gate可先失敗，不另訂跨層錯誤優先序。完整own／partner required_joints／required_joint_contexts不可被wrapper／replace丟掉；actual placement／local center invariant與B facts仍在生成後處理。spy驗mapping／shared target或已證明required預檢失敗時key／lookup／generator／Phase2未呼叫，正式state不變。（D0.4／D3／D5、failure）
- [x] 4.5 驗證「共同重疊不裁切Jack」：程式化純mapping／comparison fixture固定長0～12m、短4～10m，長Jack3.5m、短Jack5m均對應3～6m、差1.5m；不要把這個純位置例子當作未驗證完整pieces合法性。（D3、common不裁切scenario）
- [x] 4.6 執行purecommon及builder focusedtests，精確核對正式localregion公式／metadata不被替換；通過後才整合候選。（D3、局部資料分離）

## 5. 全部 Jack 共同 comparisons 與 Phase 2

- [x] 5.1 在 `optimize_support_zone.py`／Domain 值物件的消費邊界，為每個 local candidate placement 衍生共同 comparison fact；測試起點 offset 造成局部差 1000 mm 但共同差 0 mm、微角度正交投影，並驗證完整 piece identity 與 local metadata 不變。（D4、common共同位置／資料分離）
- [x] 5.2 Shared先驗既有local完整invariants，再按B逐lane每個actual Jack產生一份physical fact（unit/member/piece identity），不用平均／第一lane／同區壓縮；column用各lane raw source投影，round／greedy merge前建ledger且逐項等同既有effective piles。測From0／100配column3000／2900為同plane、同raw3000為兩plane、dedup contributors保留、只第二local Jack不一致仍拒絕、formal tolerance內各center保留、lane重排／小角度、兩份材料。區分source自身coverage／shared min-L共同t domain，targets各用自身axis投影；長lane柱10000／短lane9998不外插短lane柱。超長invalid manual仍仿射評估／按原契約保存，不新增range或actual跨區hard gate；缺source／數值未確定拒絕不完整評估。（D4.1／D4.2、common Shared來源）
- [x] 5.2a 以B comparison oracle驗shared actual4300／4400、plane4350、外部6300只比較後區1900，minimum不是平均1950；外部4850的純spacing fixture必須450失敗而非平均500通過，不宣稱fixture完整local合法。驗兩lane同區／跨區／plane等號屬後區、normal↔shared／shared↔shared全部physical Cartesian pairs、不同member重合不丟來源、boundary只一個、同physical pair不重算、無內部spacing／額外權重／材料倍增，lane重排診斷IDs穩定。（D4 B、adjacency shared／spacing／minimum）
- [x] 5.3 統一purepair evaluator與現有adapters為同commonregionCartesian comparisons；測試共同差499／500／501mm、one-vs-two跨ordinal、同區四組、不同區skipped、不跳過缺某區的中間unit、缺commoncontract不退回raw差。（D4、adjacency spacing）
- [x] 5.4 Phase2、globalsummary／fallback／minimum共用全部physical facts，保留zero regionpenalty及Nonecontract；測所有stages同pairset、singleunit／無共同actualregion為None、shared boundary一次但兩lane適用pairs完整、minimum不取lane平均／flattened raw fallback，localinvalid仍invalid。對照原5項及新增缺值scenarios：local異號共同同區仍比較、local同號共同異區跳過、legacy null不是完成no-pairs、numeric-unresolved停止operation且不提交部分minimum／cache。（D4／D6、Phase2／minimum／缺值契約）
- [x] 5.5 自動assembly逐lane核對actual common multiset符合各自mapped targets；unit.JackCount仍是單lane設定，不把physical fact數當input count／targets，不要求兩lane RequiredJoints相等或複製代表lane verdict。新增near-boundary counts／failurediagnostics，不移Jack／提高quota。比對group1空／非空required設定的Phase1 pieces／scores／retained pool精確回歸；測required position精確4500／4501不snap、same-local／different-common與反例、shared六點逐lane且不外溢普通支撐。人工不套target filter，但保留required actual-local evaluator。（D0.4／D3／D4、common必要接點／strict／unrelated）
- [x] 5.6 執行`test_support_adjacency_phase2`、`test_optimize_support_zone`及前置單／雙Jacksolverregression；建立一個完整工程合法的長短／offset／mixed-count整合fixture，與小型enumeration oracle比較共同pairs／距離，記錄counts與search限制。覆蓋補齊的 spacing 四項、shared 兩項與 minimum 兩項 scenarios，明確驗證同區 Cartesian、跨區不比較、不跳過中間 unit、第二支 invariant／minimum、雙路材料四 Jack 與外部比較不重複、已評估無 pair 的 None。新jack-configuration delta的local異號共同同區／local同號共同異區／人工shared跨區／自動gate／共同對應非永久身份五例分別沿5.3、6.1、4.4及7.1覆蓋。（D3／D4／D5、三份spec整合）

## 6. 人工、快取、診斷與 UI 同源

- [x] 6.1 `plan_editing.py` 使用共用 geometry builder，但不執行自動 target gate；實際 Jack 位置仍用共同區域分類。以 `test_plan_editing` 驗證目標外人工 layout 可合法、目標衝突不阻擋人工重算、invalid geometry／shared 拒絕 staging，以及 spacing-invalid 保存與 confirm／cancel／stale／no-op 語意不變。（D5、common人工／adjacency manual）
- [x] 6.1a 驗已確認人工placements／stored verdict不被automatic target、候選／cache、readonly／background／Load／Save／export覆寫；shared local layout相同但actual共同跨區仍按B完整評估／可確認保存，不冒充local invariant錯誤。使用者正式input修改仍沿既有invalidation，no-op／cancel／stale不升級；幾何／source／numeric失敗仍拒絕不完整staging。（proposal人工權限、D5、common人工）
- [x] 6.2 neighbor／analysis與diagnostics引用同一completecomparisonrecords，顯示local及common身份；測試samecommon但local編號不同不誤報、sharedexternal鄰居、invalidoverlap／mapping／stricttarget分開codes、所有actualpairs與minimum相符。（D5、diagnostics）
- [x] 6.3 localPhase1cache維持localidentity，禁止保存／重用transientcommonfacts；測試同localinputs不同worldorigin的cachehit仍重投影、effectivepiles變更重建region、重算／searchstage不沿用舊contract、不污染正式cacheentry。（D5、commoncache／Phase2）
- [x] 6.3a 保留required_joints_nominal_v1、context_key兩lane完整generation條件與refresh_required_diagnostics；以test_support_required_joints／test_support_candidate_cache_key驗own／partner side、長度／Beam／effective piles改變使舊validated candidates失效，等價slot重排可reuse但facts按當前slot重建，空設定舊分支／鍵保持。驗required預檢先於key／lookup；非空缺候選／shared交集／Phase2失敗或取消不採invalid／無限制fallback、不提交staged cache／result／marker，空設定既有fallback不被一律刪除。（D0.4／D5、common必要接點／adjacency failure）
- [x] 6.4 Main／SupportDialog／result顯示未分組、local→common對應及精確修正指引，僅取Applicationoutcomes；測試求解前失敗不開Dialog／不改state、None顯示不適用、localtarget欄位維持、UI無第二套投影。（D1／D5、Main／failure）
- [x] 6.5 執行`test_plan_editing`、`test_solver_diagnostics_integration`與`test_presentation_module_boundaries`；驗證自動與人工對同一actualfixture的commonpairs一致，manual不誤用automatictargetfilter。覆蓋補齊的「人工跨區仍沒有區域懲罰」「人工移動第二支必須使用實際區域」，保留 engineering-invalid 確認保存流程。（D5、Architecture Alignment）
- [x] 6.5a 人工新common staging保留SupportPlanEditBaseline.required_joint_settings及required evaluator；驗own／同步partner的完整三槽position／side／slot變更為stale、無關member不單獨target-stale、missing／kind／side-invalid可確認保存且facts仍為local。No-op／cancel／stale不改原issues／時間／dirty／marker；自動required預檢不可套人工。保留required codes／priority／not_evaluable及serialization allowlist來源驗證；comparison metadata重建不整欄刪required-search validation_issues／REQUIRED_JOINT_PHASE1_DIAGNOSTICS，人工未重跑的Phase1資料只標歷史。（D0.4／D5／D6.5、common必要接點／jack-configuration人工豁免）
- [x] 6.6 新增frozen SupportComparisonView／semantics、saved status、current assessment與typed evidence issues；直接讀raw。測無／未知／非字串／nested marker、新舊混合、無Support result、missing／older／4 label。無marker+None仍unassessed；exact marker只有完整D6.3 evidence與minimum一致才為applicable／no-pairs。補missing／unknown-version／malformed／coverage缺漏／finite與None矛盾→saved-assessment-inconsistent，semantics不降legacy、raw snapshot／valid／reason／score／minimum原樣round-trip，不做Load重算／拒絕。trial geometry／numeric失敗不改saved status，no_neighbor／no_common_actual_region保留。（D6.3／D6.4a、common typed projection）
- [x] 6.7 完整自動／實際修改人工全域重算後，依D6.3產生support_common_assessment（version／complete、完整unit/member physical facts、全部boundary與適用pair outcomes、count／minimum／minimum pair IDs），與comparison／score／validity／marker原子提交。驗零／超額Jack invalid facts不被input count截斷、shared physical pairs完整、no-neighbor明示記錄、保存invalid可有marker、no-op／cancel／stale／失敗／單neighbor不升級、其他Zoning不改標；未知合法raw extensions保留，不加schema或nested load拒絕規則。（D6.2～D6.4a、common完整提交）
- [x] 6.8 UI／summary引用typed source/status outcome，不把原valid／minimum冒充currentcommon，不改工程bool。測試 raw dict 中未知nested extension及marker absence／null／bool／unknown值於serialize／hydrate／deepcopy／adoption隔離alias；typed from_dict→to_dict不回存，自動final snapshot與manual舊dict不能蓋新comparison／marker。Save／SaveAs／Open／view／cancel／no-op保留原metadata／時間／dirty；結構毀損仍按前置拒絕。（D6.3／D6.4、common raw保存）
- [x] 6.9 Application提供typed ExportSupportProvenance，以result/member identity／visibility join；Excel原12欄後附第13欄來源，維持valid／reason正規化與彙總，修改header／table／print range及重讀來源內容；DXF在SD_RESULT_SUPPORT以XDATA item_type=support_semantics／獨立CJK result style建立MTEXT，構件role仍為plan.role（strut），member／result identity不變；新增expected-source／重讀validator，不冒充invalid warning。以test_excel_result_export／test_dxf_result_export覆蓋舊valid=True／False、新舊混存、Waler來源留白、shared兩member、兩種mode、identity／font／anchor／文字／count故障保留目的檔；不增加dimension／Jack／warning或材料數量，不建空warning／Project／background layer，不讀marker或重算，不改Projectstate/schema。（D6.4b、common來源輸出）
- [x] 6.9a 驗saved-assessment-inconsistent在UI／Excel／DXF一致顯示「共同區域語意；保存評估證據不足或矛盾」，不降成legacy或宣稱no-pairs，不改stored工程bool／reason、不增加invalid warning／阻擋或確認流程。Round-trip保留missing／unknown-version／矛盾raw evidence，readonly trial不能修補保存來源。（D6.4a／D6.4b、typed保存一致性）

## 7. Round-trip、文件與完整驗證

- [x] 7.1 未來用 `test_project_results`／`test_project_persistence` 驗證前置 schema 4 local targets／placements／pieces 與 raw marker 原樣 round-trip；覆蓋無／未知／common marker、null minimum、valid=True／False、新舊 results 混存。Load 不改 verdict／score、Save／Save As 不升級舊語意，schema 頂層／input 字段不變；明確重算才重建 comparison truth，outer bounds 不寫 Infinity。（D6、common資料分離／來源保存）
- [x] 7.1a 使用1.4真實歷史producer fixture驗完整RequiredJoints／invalid required issues及raw required-search診斷round-trip，patch evaluator確認Load／Save不重判；slot／position／side／local cut_region／actual_region／端點損毀仍按既有規則atomic拒絕。缺RequiredJoints的較早schema4檔不補三空槽、無論marker何值皆拒絕且保留現案；完整現行結構僅無common marker仍依U1顯示／匯出，不借marker分類放過毀損、不改schema或正式assets。（D0.4／D6.4／D6.5、common成果語意／必要接點）
- [x] 7.2 對`test_double_support`及DXF／Exceladapter回歸確認sharedrecognition、材料計量、實體Jack座標仍依各支localpieces，不拿commonprojection當繪圖位置；不修改素材或runtimeprojectcases以配合測試。（D4／D6、adjacencyunrelated）
- [x] 7.3 功能及focusedtests通過後，更新`docs/DOMAIN.md`、`docs/SOLVER.md`、`docs/WORKFLOW.md`及README分組摘要；Architecture只更新確實新增owner，對照proposalscope，不將前置未成立行為寫成既有事實。（D6、長期真相）
- [x] 7.4 執行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；彙整nearest／boundary／Solverregression與最終結果，保留所有非scopeassertions，不刪tests、不降assertion、不調Solver數值掩蓋失敗。（全spec、AGENTS Testing）
- [x] 7.5 執行 `openspec validate revise-support-zoning-common-regions --strict` 及 `$openspec-verify-change`，逐條確認scenario／tasks／scope及D0.2已補delta在當下基線仍一致。實作驗證完成後sync套用全部delta，包括Shared外部fact的RENAMED＋完整MODIFIED、方向gate／缺值契約及support-jack-configuration兩個requirements，移除舊自動Zoning／一般5mm／跨unit local適用性／禁止common mapping／平均shared Jack文字；保留local保存、shared內部與其他規則並更新Purpose。核對完整capabilities與原scenario保存，strict不能代替語意核對。（D0.1／D0.2／D6）
- [x] 7.6 最終review僅本scope檔案與contract，記錄雙Jack／必要接點完成基線、required local／common邊界、numeric／matching precision、B逐lane實體比較與僅排序midpoint代表、finite-search限制及D0.2／D0.4狀態；只有驗證完成才標task完成，archive由使用者另行要求。（proposal DoD／scope、D0.4／D6）
