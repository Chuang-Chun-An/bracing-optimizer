# 必要接點實作任務

## 實作前閱讀

- **P0 現在必讀（3 項）**：`proposal.md`「快速摘要／已確認決策」、「前置 change 與範圍」；本文件「執行順序與就緒狀態」及尾端「Apply 驗證報告」。先確認基線及交付邊界。
- **P1 實作前閱讀**：依下表只讀目前工作組的 design／Requirements；每次改 Solver 前讀 `docs/SOLVER.md` 與對應 regression。
- **P2 需要時再讀**：`docs/ARCHITECTURE.md` boundary、`docs/WORKFLOW.md` input invalidation／result adoption／manual editing、前置 schema 4 metadata contract；Waler／DXF recognition 可先跳過。

| 工作組 | Design | 直接相關規格 |
|---|---|---|
| 1 基線 | Context／交付與相容性 | 前置 `add-independent-support-jacks` 全部已同步 contract |
| 2 設定／ingress | D1／D6 | required-joints「主畫面每支支撐可設定三組斷點」；Project delta |
| 3 評估 | D2／D2.1a／D2.2 | required-joints「精確內部交界」「Jack 側別只限制斷點所在分區」「算術不可達」；Shim delta |
| 4 搜尋 | D3 | required-joints「必要位置必須參與候選生成」「空設定及既有搜尋政策維持」 |
| 5 shared／cache／failure | D4 | required-joints 雙路／快取／失敗 Requirements |
| 6 人工 | D5 | editor delta；required-joints 共用驗證 |
| 7 保存 | D6 | Project delta；前置 plural results／issues 結構與 saved verdict contract |
| 8 整合 | Architecture Alignment／Risks | 本 change 全部驗收 scenarios 及 proposal scope |

## 執行順序與就緒狀態

此清單只規劃工作，未勾選不代表正在實作。先完成 1，再依 2→3→4→5→6→7→8；每個 task 的 focused tests 通過後才繼續下一組。不得同時將前置雙 Jack／共同區域功能混入本 change。

**規劃修訂輪的邊界（歷史）**：當時只修七份 planning，未實作、驗證或勾選。2026-10-17 使用者明確以 `$openspec-apply-change add-required-support-joints` 授權本次 code／tests／正式 assets／implementation verification；進度依下列勾選與尾端驗證報告，不把 planning-only 限制套用到已授權的 apply。2026-10-14 前置雙 Jack 已封存／同步且程式為 schema 4，改為核對已成立基線，不再描述為未實作。U1 已確認材料累積整數 mm 精確命中，並加入 4780 等已證明算術不可達的預檢。schema 4 是否對外發布仍需沿原相容性 gate 核對，不從 archive 推論；共同區域 change 不是硬依賴，不實作或修改它。

## 1. 固定前置完成後的驗證基線

- [x] 1.1 Apply 開始前只讀核對前置 archive／主規格及既存驗證記錄、schema 4 發布狀態與 U1 決策，記錄正式 count／targets／issues／persistence contract；gate 不符只回報，不重做或改寫前置 change。（proposal「基線核對／U1」／design Context）
- [x] 1.2 保留前置單／雙 Jack、普通／shared 及 RC／Steel 代表 fixture 的 candidates／scores／breakdown／deterministic global outcomes，供空清單 exact equality；驗證現有相關 Solver regression 在本次改動前通過，不覆寫尚未釐清的 expected。（required-joints「空設定」）

## 2. 逐支設定、畫面及新資料入口

- [x] 2.1 在 project_data／project_domain／project_mapper／solver_input_builder 加入 RequiredJoints與immutable三槽typed記錄；驗證零至三啟用槽、位置／side配對、空槽身份、逐支獨立、正確From frame及mapping不回寫row。（D1／Project delta）
- [x] 2.2 建Application三槽完整draft parser及intrinsic／range validation；測試空位置、清位置連side回any、不排序／不壓縮、拒絕CSV／小數／bool／非正／重複position／未知side／多於三槽／r>=L，整份atomic拒絕、L未知可保存；不改Column／Beam parser。（D1／三組設定 Requirement）
- [x] 2.3 在main.py既有Strut detail直接提供三欄兩列位置／side、From說明、清楚的不限及空槽disabled狀態；經Application一次套用／Enter、Esc還原。以UI smoke／editing tests驗證無選取停用、切換支撐不串值、失敗保留row、side-only變更invalidation及canonical no-op保留dirty／結果；不以Solver或成果Editor作唯一設定入口。（D1／三組設定 Requirement）
- [x] 2.4 更新manual／DXF／CAD新row及copy路徑，以三個各自獨立的空槽物件作default；驗證geometry update保留完整position／side／slot，copy不共享list或巢狀物件，不改recognition或LSP施工輸入。（D6／Project新row）

## 3. 純交界判斷與正式共用評估

- [x] 3.1 依已確認材料累積 nominal 模型建立小型 pure boundary helper；獨立驗證 L_geom／L_nom、normalized pieces／raw manual 輸入分層、整數精確相等且不借 1e-9／1 mm 容差，4500／4501 各自保留；覆蓋含 Steel 種類／多點、Jack／Shim 不合格及末端 S／Gap 區間非 joint。（D1.1／D2／數值模型 Requirement）
- [x] 3.2 接入完整validator，新增missing／kind／invalid_required_joint_jack_side issues與facts；測試早期gates保留安全可算的完整issues，接點依position、side依position／slot／piece_index排序，每slot／actual Jack不重複，保留not_evaluable／not_applicable契約。（D2／D2.1a／Shim priority）
- [x] 3.3 保留legacy scoring，只讓base合法→新接點或side invalid套generic penalty一次；驗證已滿足條件scores exact equal、原invalid含未受legacy扣分者不變、多槽／多Jack不重複加罰，其他components不變。（D2／Shim scoring）
- [x] 3.4 原禁區 validator 處理 required boundaries，Column／Beam 預檢保留 RC 例外；驗證 L10780／S10700／Shim100／Gap80 的 To-boundary 是 10600 而非 10680、From boundary=h、S／Gap 區間非 joint，非零 Gap 不新增拒絕 gate；保留 1600／830／550 等號，不由 Preview／DXF 量測推導物理 Gap allocation。（D2.1／Gap 與整支工程 Requirements）

- [x] 3.5 實作有效尺寸的必要算術可達性預檢及side／target提供的prefix Jack count必要界；以4780、r4500單Jack同區inside不可達、合法4750、50倍數非充分、不同Steel來源、無適用target不誤拒絕、取消不宣稱不可達及三槽4780可保存驗證。警告含支撐／slot／position／side／尺寸且在cache lookup、Phase1／2前停止整次求解，保留開始時results／cache，不以搜尋容量截斷當證明。（D2.2）

- [x] 3.6 建立pure region-scoped Jack side判斷；測試inside b<=r、outside a>=r、貼齊等號、跨線中心假通過、可隔鋼材、any、其他區域／無Jack為不適用、第二區點而第一區Jack自然在內、同區雙Jack全部檢查、兩點AND區間、actual與target分開。用既有effective local piles、含shared來源，保留柱邊界規則且不存region。（D2.1a／側別 Requirement）

## 4. 位置感知的 Phase 1 搜尋

- [x] 4.1 非空effective設定啟用bounded full-piece prefix DP，以完整ordered prefix＋含position／side／cut_region及兩lane來源的context＋continuation mode作identity，sum只作容量桶；驗證原5300／6300中心、不同side／region來源、terminal與remaining resources碰撞不誤合併，三空槽仍走基線。（D3.1／prefix state）
- [x] 4.2 在prefix DP／每combo full-piece beam的Jack及assembly展開時加入全部適用側別及boundary剪枝，再選combo／witness；驗證不只filter無限制Top N，witness計入原容量，Jack／Shim內部boundary仍檢查，雙Jack分離／terminal Shim維持。（D3／生成與側別 Requirements）
- [x] 4.3 接回完整 evaluator／全部 Jack target filter／既有 plural diversity 與 retention；驗證不同 prefix 的 boundaries／score／placements 保留，identity 去重、正確性剪枝與容量截斷分開計數，每 sum 所有 terminal／資源 families 合計不超原 policy，不按 anchor 倍增。（D3.1／required-joints「搜尋政策／prefix」）
- [x] 4.4 擴充獨立小型exhaustive layout oracle為必要交界＋同區全Jack側別；覆蓋一至三點、雙Jack同區、多點形成區間、可隔鋼材及符合條件不在原Top N的有解案例。既有容量內應找到代表解；無解小案例不得假合法，不將oracle當production或大型完備性承諾。（D3）
- [x] 4.5 在 DP／combo／beam 安全點保留 cancellation，量測代表性單多點及單雙 Jack raw／pruned／retained／elapsed；驗證取消不產生可採用部分 cache／result、repeated runs deterministic 及空設定精確回歸，不為效能自行調參。（D3／required-joints「failure」「空設定」）

## 5. 雙路有效條件、快取及失敗處理

- [x] 5.1 正式group gates／boundary函數一致才建立最多六點transient位置聯集，side predicates逐lane保留；測試兩lane各三點、同r不同side／cut_region、shared不可行不解除共用排列、不同world origins、L10780／10784與Gap80／84、partner-only Beam及lane換序；不截回三點、不clone代表lane verdict或回寫設定。（D4／雙路 Requirement）
- [x] 5.2 Cache identity含成對position／side／cut_region／region source、effective位置及兩lane完整generation fingerprints與rule versions；測試僅side改變、Column改變cut_region、partner改L／禁區而union不變仍miss、槽位重排語意等價可重用布局但facts依當前slot重建，cache開關結果一致。（D4.2／快取 Requirement）
- [x] 5.3 接入preflight／diagnostics及operation failure，區分算術／side必要界／禁區的已證明衝突、side correctness prune、boundary crossing／kind、invalid、target、容量及global failure；測試保留開始時committed state與不採用部分cache，無限制／換側不得fallback。相鄰同側不新增warning，仍檢查原500 mm。（D2.2／D4／失敗）

## 6. 人工編輯與設定變更一致性

- [x] 6.1 plan_editing及Editor detail使用主畫面正式三槽、own有效local regions及同一evaluator；驗證missing／wrong-kind／wrong-side可解析draft皆能invalid確認保存、多點／雙Jack／shared facts完整，按actual region不因target mismatch單獨invalid，取消不採用且Editor不改input設定。（D5／editor delta）
- [x] 6.2 target及同步shared members完整三槽position／side／slot納入semantic baseline；驗證side-only變更、partner變更皆拒絕舊draft，無關member變更不單獨target stale、input已invalidate時不提交舊fallback。（D5／editor delta）
- [x] 6.3 以既有 `test_plan_editing.py` 及 Projectmutation tests 擴充 confirm／cancel／no-op／dirty／time／Previewprojection 回歸；驗證開啟查看及 same-layout no-op 不偷改 saved verdict，所有新 issues 從 core 投影且無 UI 工程複製。（D5／editor delta）

## 7. schema 4 保存載入及正式素材

- [x] 7.1 擴充canonical row validation／round-trip為RequiredJoints恰三筆position／jack_side物件；驗證nullable真整數、side enum、空槽null／any、允許位置亂序並保留slot、拒絕重複／缺key／未知key／長度0／2／4／空位置非any／4500.0／bool，範圍與4780自動入口gate分開。舊提案欄／缺新欄不轉換，atomic Open保留現案，不存derived region／shared union。（D1／D6／Project delta）
- [x] 7.2 新issue codes／facts加入前置metadata結構驗證；驗證slot 0..2、position／side／region／actual端點、side-invalid保存重開、no-result及malformed metadata atomic拒絕，不load重算verdict／score、不另存一份設定。（D6／saved verdict）
- [x] 7.3 Apply 只整理tracked assets/project_cases兩個正式schema4快照，加入三空槽並驗證開啟／保存／重開及release asset tests；不改其工程內容、source DXF或runtime cases。先前 planning-only 輪未執行，此處依本次 apply 授權完成。（D6／Project正式快照）

## 8. 整合驗證與長期文件

- [x] 8.1 完成 end-to-end 設定→生成→shared／Phase 2→人工→save／load 驗證，執行 nearesttests、Support Solver regression、`test_application_domain_boundaries`／`test_presentation_module_boundaries`／相關 DXF boundary，最後 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；保留 failure 具體證據，不刪 test 或降低 assertion。（全部 specs／Architecture Alignment）
- [x] 8.2 在功能及測試成立後更新 `docs/DOMAIN.md`、`docs/SOLVER.md`、`docs/WORKFLOW.md` 與 README 必要設定／schema 摘要；只有確有新增 owner 決策時補 Architecture，不改前置 artifacts 或把尚未成立行為寫成現況；逐項對照實作及 spec 驗證文件一致。（proposal Impact）
- [x] 8.3 執行 `openspec validate add-required-support-joints --strict` 及 `$openspec-verify-change` implementation verification，逐項核對全部 requirements／tasks／proposal scope、空設定 exactbaseline、搜尋容量及已知限制；產出驗證報告，未通過不宣稱完成、不 sync 或 archive。（Definition of Done）

## Apply 驗證報告（2026-10-17）

### 閱讀導航

- **P0 現在必讀（2 項）**：「結果」及「交付與限制」。requirements／scenarios 的完整對照表可先跳過。
- **P1 實作前閱讀**：後續修改時依「Requirement 對照」找正式 owner 與 tests，再回到對應 delta／design 決策。
- **P2 需要時再讀**：「Scenario 索引」、benchmark、原始測試 log；本報告不取代正式 spec。

### 結果

| 維度 | 結果 |
|---|---|
| Completeness | 29／29 tasks；19／19 requirements 已找到實作及驗證證據 |
| Correctness | 96 scenarios 逐項白箱核對；直接案例與既有共用回歸證據列於下表 |
| Coherence | D1～D6 與 proposal scope 一致；架構 boundary 通過 |
| OpenSpec | `openspec validate add-required-support-joints --strict` 通過 |
| CRITICAL／WARNING／SUGGESTION | 無未解決的 implementation issue；有限搜尋與 fixture 限制另列，不當作完備性承諾 |

### 執行與證據

- Apply 前 nearest baseline：202 tests 通過。保留五組單／雙 Jack、RC／Steel 完整 candidates、score／breakdown 及 global outputs 於 `tests/fixtures/support_required_joints_baseline.json`；既有 shared identity、cache／fresh 及實圖 golden regression 同時保留。
- 逐組驗證設定／ingress、純規則／scoring、搜尋／cache、人工／persistence；222 項 focused、281 項擴充及351項 GUI／Solver／release／boundary 回歸通過（執行集合重疊，不累加）。
- 第一輪全套2012 tests：1 failure、1 skip。failure 是 `test_main_commit_targets_have_no_tk_trace`；新增 UI 改用 KeyRelease／FocusOut／Paste 事件而非 Tk variable trace，40項 transaction／Main GUI／layout 回歸通過，未降低原 assertion。原 log：`tmp/add_required_support_joints/full_suite.log`。
- 第二輪全套2016 tests：5 errors、1 skip。五個 errors 均由同一舊 diagnostics test factory 的 support_id-only SimpleNamespace 缺少 RequiredJoints／contexts 引起；factory 改用正式 SupportConfig，原有分類 assertions 全部保留，23項 diagnostics／operation／transaction tests 通過。原 log：`tmp/add_required_support_joints/full_suite_final.log`。
- 第三輪完整 `.\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v`：**2017 tests，997.707s，exit code 0，OK (skipped=1)**。唯一 skip 為既有 `test_compare_source_saveas_dimension_block_and_full_export` 缺少 `source_配置標註.dxf`。原始 UTF-8 log：`tmp/add_required_support_joints/full_suite_verified.log`；最新預檢警告與正式 test factory 已納入本輪。
- 全套執行期間另補預檢警告的 Presentation 路徑：`PREFLIGHT` 顯示 modal warning 與適用尺寸，不誤稱全域搜尋已執行。55項 Dialog／operation／transaction 回歸、14項 preflight／engineering tests 及最後89項完整功能／cache／GUI focused tests 通過；第三輪全套再對包含此警告及test factory修正的版本執行。
- GUI 使用完整 Windows/Tcl 環境；sandbox 找不到已安裝的 Tcl library，真實 Tk smoke 已在核准的完整環境通過。未修改 Tcl 安裝。
- `git diff --check` 通過；無 sync／archive、Git state-changing operation；前置 change、共同區域 change 及不相關既有未提交修改未改寫。

### Requirement 對照

每個 R 編號對應該 requirement 的全部 scenarios；直接 assertions 與共用回歸同時列入，不宣稱每個 scenario 都有獨立 test function。

| R | Requirement | Scenarios | 實作 owner／定位 | 驗證證據 |
|---|---|---:|---|---|
| 1 | Project input 必須符合現行 table contract | 14 | `project_data.py:231／ProjectSerializer／ProjectRowMapper` | RequiredJointSlotTests、RequiredJointPersistenceTests；test_project_persistence、test_support_jack_configuration |
| 2 | 必要位置的新 row 預設與已存檔拒絕必須分開 | 2 | `project_data.build_input_row／dxf_import.models.Strut／CAD mapper` | RequiredJointIngressTests；test_dxf_input、test_cad_builder_integration、test_dxf_assets |
| 3 | 必要接點設定必須納入 target-scoped stale 檢查 | 8 | `plan_editing.py:207／semantic_baseline／stage_edit；Support editor confirm` | RequiredJointManualTests、RequiredJointOperationTests.shared_end_to_end；test_plan_editing、test_project_state_transactions、test_main_project_editing |
| 4 | Validation issues SHALL follow a deterministic priority | 8 | `support.py:1879／validate_support_layout；support_result_contract.py:47` | RequiredJointEngineeringTests.early_gates／mixed issues round-trip；test_support_jack_configuration、test_support_plural_workflows |
| 5 | Optimization behavior outside legality SHALL remain unchanged | 8 | `support.evaluate_single_support／legacy score inputs；empty-input branch` | RequiredJointEngineeringTests.generic_penalty／early_gates；EmptyRequiredJointRegressionTests；test_support_shim_fixture_regression、test_support_waler_type_rules、test_double_support、test_support_adjacency_phase2 |
| 6 | 精確位置必須採單一可辨識的數值模型 | 3 | `support_required_joints.py:95／integer validation／Project mapper` | RequiredJointSlotTests.nominal_endpoint、RequiredJointEngineeringTests.exact boundaries |
| 7 | 算術不可達的必要位置必須警告並停止自動求解 | 6 | `support.py:154／preflight_required_joints；OptimizeSupportZone._solve` | RequiredJointEngineeringTests.preflight；RequiredJointOperationTests.unreachable／failure |
| 8 | Gap 不得變成材料接點或隱含的 station 位移 | 3 | `support_required_joints.evaluate_required_joints／forbidden_piece_joint_hits` | RequiredJointEngineeringTests.nonzero_gap_rc_terminal／exterior boundaries；test_support_waler_type_rules |
| 9 | 主畫面每支支撐可設定三組斷點 | 7 | `main.py:1776／1824；project_data.py:231` | RequiredJointMainSettingsTests、RequiredJointSlotTests；test_project_state_transactions、test_main_project_editing |
| 10 | Jack 側別只限制斷點所在分區 | 7 | `support_required_joints.evaluate_required_joints／local_jack_region` | RequiredJointEngineeringTests.whole_jack／other_region／dual_jacks；RequiredJointManualTests.actual_region |
| 11 | 必要位置必須是至少一側鋼材的精確內部交界 | 4 | `support_required_joints.evaluate_required_joints／joint_issues` | RequiredJointEngineeringTests.steel_jack_shim／generic_penalty；RequiredJointPersistenceTests.mixed issues |
| 12 | 既有整支工程限制不得被必要接點解除 | 3 | `support.validate_support_layout／forbidden_piece_joint_hits／complete_plan` | RequiredJointEngineeringTests.column／RC_terminal；test_support_waler_type_rules、test_support_jack_configuration |
| 13 | 必要位置必須參與候選生成 | 4 | `required_support_search.py:155／fixed_combo_beam／prefix_allowed` | RequiredJointSearchTests.top_n／oracle／RC_witness；RequiredJointEngineeringTests.preflight |
| 14 | 雙路支撐必須同時滿足兩支設定 | 7 | `solver_input_builder.py:578／contexts／complete_plan；shared signature assembly` | RequiredJointIngressTests.shared_builder；RequiredJointSearchTests.shared_contexts／six_points／opposite_sides；RequiredJointOperationTests.shared_end_to_end |
| 15 | 自動人工與診斷共用必要接點驗證 | 2 | `support.validate_support_layout／evaluate_single_support；plan_editing.stage_edit` | RequiredJointEngineeringTests.early_gates；RequiredJointManualTests；test_support_plural_workflows |
| 16 | 必要接點必須影響候選快取且不改寫輸入 | 3 | `support.py:450／build_support_candidate_cache_key；refresh_required_diagnostics` | RequiredJointSearchTests.actual_phase1_cache_key；RequiredJointOperationTests.shared_end_to_end；test_support_candidate_cache_key |
| 17 | 搜尋不能把不同構件前綴當成可替換狀態 | 3 | `required_support_search.py:28／PrefixState／retain` | RequiredJointSearchTests.prefix_identity／RC_witness／top_n；search_metrics.json 每 sum peak60 |
| 18 | 失敗不得放寬條件或採用部分成果 | 2 | `OptimizeSupportZone.execute／_build_support_diagnostics；cancellation checkpoints` | RequiredJointOperationTests.failure；RequiredJointSearchTests.cancellation；test_optimize_support_zone |
| 19 | 空設定及既有搜尋政策維持 | 2 | `support.generate_single_support_candidates empty branch／existing selectors` | EmptyRequiredJointRegressionTests 的五組 full candidate/global snapshot；test_support_shim_fixture_regression、test_support_plural_workflows.real_shared、test_double_support |

### 代表搜尋量測

使用既有預設料長及容量；下列為單次本機量測，與全套回歸同時執行，elapsed 不當作效能保證。原始資料：`tmp/add_required_support_joints/search_metrics.json`。

| 案例 | L_nom／點數／Jack數 | 返回候選 | raw partial | pruned partial | DP容量淘汰 | beam容量淘汰 | 每sum峰值 | elapsed(s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| single_one | 20680／1／1；5000 outside | 22 | 190815 | 179770 | 105842 | 0 | 60 | 5.055 |
| dual_one | 21280／1／2；5000 outside | 11 | 225562 | 212365 | 129378 | 0 | 60 | 6.852 |
| single_three | 20680／3／1；5000 outside、10000 any、15000 outside | 30 | 84509 | 78864 | 10501 | 0 | 60 | 1.070 |
| dual_three | 21080／3／2；5000 outside、10000 any、15000 inside | 8 | 126037 | 118295 | 15283 | 0 | 60 | 1.644 |

Witness 計入同一 beam 容量；單獨 beam_width=1 的 RC terminal witness 案例亦通過。DP、beam、retention容量與正確性剪枝分開，不以 raw/pruned 數量推論完備性。

### 交付與限制

- 主畫面三欄兩列／Application atomic三槽解析；Domain pure boundary／region-side；Algorithms 受限制完整 prefix搜尋；Application shared／preflight／cache／failure／manual stale；Infrastructure strict schema4及issue來源；Presentation 僅設定／顯示warning與facts。既有 owner 未變，不另改 Architecture。
- 一般斷點從 own FromWaler 的 normalized 材料累積整數 mm 起算；Gap 不移動 joint、不形成接點；至少一側 Steel。inside／outside 只檢查同區全部實際 Jack，多槽 AND，不強制交錯。Shared最多六點聯集且逐 lane保留side、Gap、禁區與評分。
- 空設定走前置路徑；新分支仍有限搜尋。只有算術可達超集合及無條件禁區預檢排除者屬已證明衝突；容量截斷或多點搜尋失敗只能說本輪未找到，不能宣稱全局無解或擅增 Shim／修改 side。
- schema4不做缺欄／草案格式 migration。沿使用者「未發布 schema4 整合」決策；本機 HEAD 仍schema3、前置已封存且workspace為schema4，沒有相反發布證據，**不把archive當對外發布證明**。若另有外部schema4已發布事實，應先重新決策版本。
- 正式素材僅兩個 tracked release `assets/project_cases/*/project.json` 增加三空槽；release asset load與相關回歸通過，未改工程內容、source DXF或使用者runtime cases。
- fixture skip列於全套結果；不新增skip來掩蓋失敗、不刪tests、不降低assertions。未同步delta到主spec，也未封存本change；本報告只完成本次 apply／verification。

### Scenario 索引（P2）

以下96筆對應上述R的code／test證據，重複名稱保留capability歸屬。

| Capability | Scenario | Requirement證據 |
|---|---|---|
| project-input-row-schema | nominal 範圍與 raw 幾何不同 | R1 |
| project-input-row-schema | 位置不使用其他 station tolerance | R1 |
| project-input-row-schema | Canonical Project rows pass structure validation | R1 |
| project-input-row-schema | Missing current field rejects the row generically | R1 |
| project-input-row-schema | Unsupported field rejects the row generically | R1 |
| project-input-row-schema | Unsupported input table is rejected | R1 |
| project-input-row-schema | 單雙 Jack 與必要位置 round-trip | R1 |
| project-input-row-schema | persisted 位置不能用 runtime default 修復 | R1 |
| project-input-row-schema | Jack 配置型別與個數錯誤 | R1 |
| project-input-row-schema | 新格式單 Jack 與雙 Jack rows | R1 |
| project-input-row-schema | 舊單值結構不轉換 | R1 |
| project-input-row-schema | 槽位配對與不排序 round-trip | R1 |
| project-input-row-schema | 空位置非 any 不能被修復 | R1 |
| project-input-row-schema | 缺新欄或仍用舊提案自由位置欄 | R1 |
| project-input-row-schema | 新 ingress 與既有幾何更新 | R2 |
| project-input-row-schema | 前置 schema 4 缺欄檔案 | R2 |
| support-editor-result-mutation | Shared 人工布局的 Gap、接點與側別 facts | R3 |
| support-editor-result-mutation | Target 或 partner 設定改變 | R3 |
| support-editor-result-mutation | 無關支撐設定改變 | R3 |
| support-editor-result-mutation | 確認缺少接點的人工排列 | R3 |
| support-editor-result-mutation | 開啟與取消不改 verdict | R3 |
| support-editor-result-mutation | 只有側別變更也使 draft stale | R3 |
| support-editor-result-mutation | 人工側別違規可以確認保存 invalid | R3 |
| support-editor-result-mutation | 人工改區按 actual region 評估 | R3 |
| support-shim-joint-validation | Invalid Jack count suppresses later issues | R4 |
| support-shim-joint-validation | Invalid Jack size suppresses later issues | R4 |
| support-shim-joint-validation | Multiple Shims suppress placement and later issues | R4 |
| support-shim-joint-validation | Invalid Shim size suppresses later issues | R4 |
| support-shim-joint-validation | Remaining issues have stable order | R4 |
| support-shim-joint-validation | 分離問題與其他問題完整計算 | R4 |
| support-shim-joint-validation | 側別 issue 與早期 gate 分開 | R4 |
| support-shim-joint-validation | 不適用側別不生成 issue | R4 |
| support-shim-joint-validation | Legal layout keeps existing score | R5 |
| support-shim-joint-validation | Newly invalid candidate uses existing penalty once | R5 |
| support-shim-joint-validation | Invalid candidate keeps existing score and ordering | R5 |
| support-shim-joint-validation | Existing real drawing remains stable | R5 |
| support-shim-joint-validation | Count-invalid 的端部分數採實際數量 | R5 |
| support-shim-joint-validation | Reversed double-support members keep exact identity behavior | R5 |
| support-shim-joint-validation | 只有新側別違規套既有 penalty 一次 | R5 |
| support-shim-joint-validation | 相鄰同側不新增評分或警告 | R5 |
| support-required-joints | raw 幾何與整數 station 分開 | R6 |
| support-required-joints | 近鄰位置不經容差合併 | R6 |
| support-required-joints | 必要位置及 direct input 不偷偷 round | R6 |
| support-required-joints | 4780 警告且不進入求解 | R7 |
| support-required-joints | 4500 接點可達但指定內側不可達 | R7 |
| support-required-joints | 非 500 倍數可由 Jack 與 Shim 組成 | R7 |
| support-required-joints | 50 倍數不是充分條件 | R7 |
| support-required-joints | 多點共用同一塊 Shim | R7 |
| support-required-joints | 設定可保存但自動求解被阻擋 | R7 |
| support-required-joints | To RC terminal Shim 與 Gap | R8 |
| support-required-joints | 材料末端及 Gap 區間不是接點 | R8 |
| support-required-joints | 顯示投影不改工程 verdict | R8 |
| support-required-joints | 固定三組且不限仍須接點 | R9 |
| support-required-joints | 不排序位置與側別 | R9 |
| support-required-joints | 不合法輸入原子拒絕 | R9 |
| support-required-joints | 清空槽位 | R9 |
| support-required-joints | 主畫面切換支撐 | R9 |
| support-required-joints | 相鄰同側可自行指定 | R9 |
| support-required-joints | 長度變更後位置越界 | R9 |
| support-required-joints | 第二區斷點而 Jack 在第一區 | R10 |
| support-required-joints | 第二區 Jack 必須完整落在指定側 | R10 |
| support-required-joints | 點以外且可隔鋼材 | R10 |
| support-required-joints | 同區雙 Jack 都檢查 | R10 |
| support-required-joints | 多點形成允許區間 | R10 |
| support-required-joints | 無適用 Jack 不取消接點 | R10 |
| support-required-joints | 人工按實際區域 | R10 |
| support-required-joints | 三種含 Steel 的交界 | R11 |
| support-required-joints | Jack 與 Shim 的交界不合格 | R11 |
| support-required-joints | 多點中只滿足部分 | R11 |
| support-required-joints | 鄰近接點及材料外端不算 | R11 |
| support-required-joints | 指定接點落在 Column 禁區 | R12 |
| support-required-joints | RC 唯一端部例外 | R12 |
| support-required-joints | 多點不產生多支支撐 | R12 |
| support-required-joints | Jack 位於必要位置之前 | R13 |
| support-required-joints | 可行配置原本不在無限制 Top N | R13 |
| support-required-joints | Jack／Shim assembly 的中間交界 | R13 |
| support-required-joints | 側別在搜尋截斷前生效 | R13 |
| support-required-joints | 雙路兩支設定不同 | R14 |
| support-required-joints | 一條 lane 未設定 | R14 |
| support-required-joints | 共用排列但 Gap 不同 | R14 |
| support-required-joints | Partner 禁區只讓其中一條 lane 失敗 | R14 |
| support-required-joints | local 聯集不是世界共線 | R14 |
| support-required-joints | 雙路六點及側別保留歸屬 | R14 |
| support-required-joints | Shared 側別衝突 | R14 |
| support-required-joints | 同一排列的自動人工結果 | R15 |
| support-required-joints | 早期問題與多個缺少位置同時存在 | R15 |
| support-required-joints | 快取分離與等價輸入 | R16 |
| support-required-joints | shared partner 設定更新 | R16 |
| support-required-joints | 聯集相同但 Partner 長度或禁區改變 | R16 |
| support-required-joints | 同總長與資源但 Jack 位置不同 | R17 |
| support-required-joints | 相同前綴但 terminal 選擇不同 | R17 |
| support-required-joints | 相同 anchor 長度但尚待下一構件 | R17 |
| support-required-joints | 有限搜尋失敗 | R18 |
| support-required-joints | 搜尋取消 | R18 |
| support-required-joints | 未設定回歸 | R19 |
| support-required-joints | 同一合法排列的評分 | R19 |

**結論**：全部必需檢查通過；本次 apply／implementation verification 完成。後續可在 review 後使用 `$openspec-archive-change add-required-support-joints` 進行封存，本輪不執行 sync／archive。


## Sync／Archive 紀錄（2026-10-17）

本節記錄使用者後續授權「先同步主規格，再封存」的操作；上方 Apply 報告中「本輪未 sync／archive」為前一輪實作完成時的狀態。

- 四個 capability 已同步；新建 `support-required-joints`，更新 `project-input-row-schema`、`support-editor-result-mutation`、`support-shim-joint-validation`。
- 19／19 delta requirements、96／96 delta scenarios 與主規格一致；17個未受影響requirements及所有未提及scenarios保留。
- `openspec validate --specs`：44 passed、0 failed；`openspec validate add-required-support-joints --strict` 通過。新 capability Purpose 的過時 planning-only 狀態說明改為已實作／驗證，未修改規則。
- Artifacts 全部done、tasks 29／29；已核對完整測試log為2017 tests、OK (skipped=1)，唯一skip仍為缺少既有fixture。
- 封存目的地：`openspec/changes/archive/2026-10-17-add-required-support-joints/`；開發歷程由專案updater追加管理區紀錄。README連結更新至封存路徑；未改production／tests或其他change。


