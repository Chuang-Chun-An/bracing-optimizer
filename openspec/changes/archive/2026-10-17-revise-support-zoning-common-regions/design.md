# 手動 Zoning 與共同區域設計

## 閱讀導航

- **P0 現在必讀（4 項）**：D2.1 投影數值；D3 canonical boundary mapping；D4 shared來源與有效範圍；D6.3／D6.4 raw保存、typed狀態及匯出。先略過其他DTO／cache細節。
- **P1 實作前閱讀**：D0已完成前置基線（含D0.4必要接點apply後的介接）；D1匯入／分組ownership；D4完整comparison facts及Architecture Alignment。對照三份delta與tasks group表，D0.2說明Jack設定capability的同步邊界。
- **P2 需要時再讀**：人工／diagnostics／cache 讀 D5；存檔／發布讀 D6；數值邊界與限制讀「風險與取捨」。Waler 與 DXF recognition internals 可先跳過。

## 方案摘要

`Project Zoning` 仍由使用者控制。DXF 不填分區。Application 選定 Zoning 後，請 Domain pure helpers 建立共同 frame、全組軸線交集、正交柱列及 target mapping；自動模式先做嚴格 target gate。local facts 保留，unit assembly 衍生 common facts 後交 Phase 2；人工模式不執行自動 target gate。成果另有比較語意來源：Load／Save 不升級舊結果，只有完整共同評估結果提交時寫入新標記。

## 決策對照

| Decision | 規格與驗證 | Tasks |
|---|---|---|
| D0 前置完成與 successor 基線 | proposal「前置 change」；adjacency scope；jack-configuration兩個MODIFIED requirements | 1 |
| D0.4 必要接點完成基線與局部／共同邊界 | common「必要接點與共同區域必須維持獨立契約」；adjacency unrelated／failure；jack-configuration人工規則 | 1.5、4.4、5.5、6.3a、6.5a、7.1a |
| D1 手動分組／留白 | adjacency「DXF 新匯入支撐必須保留未分組」、Main | 2 |
| D2 共同比較frame／全組交集／數值predicate | common「投影數值判定必須保留工程門檻」「共同位置」；adjacency geometry／spacing | 3、5.3 |
| D3 column source→plane／boundary mapping／strict multiset | common「正交柱列」「局部目標」「嚴格共同目標」「不裁切」 | 4 |
| D4 lane provenance／shared範圍與 B 方案實體 facts | common「Shared column source 與各 lane Jack facts 必須保留來源語意」；adjacency SharedLayoutGroup／Phase2／minimum | 4.1、5.2 |
| D5 人工／cache／diagnostics 同源 | common「局部資料分離」「人工配置」；adjacency manual／diagnostics／failure | 6 |
| D6 比較語意／local persistence／來源顯示及匯出 | common「成果比較語意必須獨立辨識」「語意升級必須伴隨完整評估提交」「舊成果顯示與匯出必須附來源限定」；adjacency minimum／diagnostics | 6.6～6.9、7 |

## 背景與白箱證據（Context）

動機見 proposal「Why」，此處只記錄規劃時真正觀察到的入口：

- `ProjectService.stage_dxf_review_apply()` 在 `project_service.py` 約 308 行呼叫 `with_initial_zoning()` 後才 `to_project_rows()`；`dxf_import/initial_zoning.py` 建立一般幾何／Waler-chain groups；`Strut.to_project_row()` 在 `models.py` 約 485 行使用 `initial_zoning or "DXF"`。
- `SupportInputBuilder.build_zone()` 及 `_build_adjacency_contract()` 都呼叫 `validate_support_axes()`；現行 `domain/support_adjacency.py` 對所有 pairs 檢查 5°／5 mm。只刪第一個 gate 會在第二個入口或人工重算仍被擋下。
- 現行 `SupportOptimizationUnit` 保存 member configs、代表 midpoint、transverse projection；`SupportAdjacencyContract` 有 common_direction、row_direction、ordered units、pairs，沒有普通 Strut 的 From point／unit axis／common comparison mapping。
- **前置完成基線（2026-10-14）**：規劃初期曾觀察 result serializer／schema 過渡狀態，後續重新白箱讀取已確認 `SupportConfig.jack_count／target_jack_regions`、完整 `JackPlacement`、plural result serialization 及 schema 4。此次補齊前另核對封存紀錄：前置 40／40 tasks 完成，已有 implementation verification、1959 tests 零 failures／2 skips 的既有執行紀錄，五份 delta 已同步並封存。本輪沒有重跑該測試或寫入 code／tests，也沒有回復 concurrent 修改。
- `main.py` 約 10096 行先做 row validation、列出非空 Zoning，再 `build_zone()`，成功才開 Solver Dialog。留白目前不列入選取，因此不需要新增未分組求解群組。
- baseline tests 包括 `test_dxf_initial_zoning`、`test_solver_input_builder`、`test_support_adjacency_geometry`、`test_support_adjacency_phase2`、`test_optimize_support_zone`、`test_plan_editing`、`test_project_results` 及三類 boundary tests。
- `add-independent-support-jacks` 已完成、驗證並同步，方向 U1 已關閉，正式基線保留 local station、拒絕 mixed From→To。封存的五份 delta 共 32 Requirements 與同步主規格逐 requirement 內容一致；本 change 是其後續階段，需保留新增 scenarios 而明確替換指定的 comparison 語意。
- **成果語意缺口**：`ProjectResultModel.serialize_result_item()` 逐欄保存 GlobalSolution.valid／score／min_jack_distance，並 deep-copy search_diagnostics；deserialize 同樣直接 hydrate，不重算。最新 `support_result_contract.validate_support_result_contract()` 檢查 input 引用、shared identity、effective piles、actual pieces／placements、local center／region、issues 型別及非負 minimum，沒有 common semantics marker 或共同 spacing 重算，也不重判 stored score／valid。前置 design D7 的結構驗證不能稱作 common-region 驗證。
- **現行 tests 的證據範圍**：`test_support_result_round_trip_preserves_runtime_model` 已改為 plural placements，檢查原 diagnostics 保留及 runtime adjacency 不被持久化；`test_support_solver_diagnostics_round_trip_is_optional` 明確移除 search_diagnostics 後仍可 hydrate 為空 dict。這些只證明 metadata 透明／可缺少，尚未覆蓋 local-spacing→common-region 來源辨識或禁止自動補標記。全部為讀取測試來源，未執行本 change 的 implementation verification 或 tests。
- **marker 遺失與誤升級入口**：`SolverDiagnostics.from_dict()` 只接受 dataclass 已知 keys，未知 marker 若經 from_dict→to_dict 會被丟掉。`SupportPlanEditing.stage_edit()` 的 no-op 分支直接返回原 solution；有實際修改才 clone 並全域重算。`support-editor-result-mutation` 要求 no-op／cancel 保存原 result metadata／時間／dirty。新 marker 必須在完整重算提交時產生，不能放在 loader、serializer、view normalization 或 no-op 分支。
- **呈現缺口**：`collect_visible_export_legality()` 目前由 plan.valid／reason 投影，`MaterialDetailRow`／`ExportLegality` 沒有 comparison semantics。僅在 result 存 marker 仍不足，未來 UI／匯出投影也須顯示來源，不由 stored valid 猜新合法性；使用者已確認 U1：保留顯示與附來源標示匯出。

### 本輪數值／來源白箱證據（2026-10-14）

下表是讀取 current code、主規格及 test source 的證據；本輪未執行 tests 或 implementation verification。新共同契約是規劃，不是既有 helper 已實作。

| Owner／具體入口 | 現行型別、計算及保存邊界 | 已讀測試／規格及證據限制 |
|---|---|---|
| Domain `Point`／`LineSegment.length`；`support_adjacency.build_axis_fact()`／`_undirected_axial_mean()` | 有限 float 座標；hypot normalize、atan2／fsum axial mean；`NUMERIC_EPSILON=1e-9` 用於 angle／length／tie 及方向 canonicalization，沒有投影 spacing／strict-positive 共用 comparator | `test_support_adjacency_geometry` 的 angle boundary、order／endpoint reversal、1 mm tie；不證明投影的 500 mm／零 overlap 誤差處理 |
| Algorithms `evaluate_support_unit_pair()`／`get_jack_region_id()` | `JackPlacement(piece_index:int, center:float, region_id:int)` tuple；同 local region Cartesian，直接 `abs(center_a-center_b)>=500`；local 柱邊界採前閉後開 | `test_support_jack_configuration.test_cartesian_same_region_and_boundaries` 覆蓋 499／500／501、None，未覆蓋共同浮點投影 |
| Application `SupportInputBuilder._build_configs()`／`merge_support_pile_centers()`／`effective_support_pile_centers()` | 原 `Strut.column_positions:tuple[float,...]` 先 `int(round())`，shared sorted union 逐筆保留第一個與已有值距離 >1 mm 的 station；結果是 `list[int]`，不是 median clustering，也不含 lane provenance | `test_support_plural_workflows.test_shared_effective_piles_use_existing_dedup_policy`：8000.1／8000.7／8002.1 → [8000,8002]；不可改此 local／保存契約來實作新 common clustering |
| Application `_build_adjacency_contract()` | `SupportOptimizationUnit.representative_position:tuple[float,float]` 為兩 lane 軸線 midpoint 的中心，僅供橫向排序；沒有權威 representative_length 或 column 世界位置對應 | `test_solver_input_builder.test_shared_layout_collapses_before_ordering_and_keeps_both_configs`、`test_shared_lane_row_order_does_not_change_pair_set`；不能由 midpoint 推論同 local station 就是同一現場柱列 |
| Algorithms `assemble_support_unit_candidates()` | shared 同 ordered signature、全部 center 逐項 `math.isclose(rel_tol=0, abs_tol=SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM=1e-9)`；merged plan piles 整數 set union 後決定 local region | `test_support_adjacency_phase2.test_shared_region_uses_shared_station_and_merged_piles`／`test_shared_jack_mismatch_is_not_resolved_by_lane_order`；只支持 local facts，不證明世界柱列等價 |
| Application `OptimizeSupportZone._execute()`／`SupportPlanEditing.stage_edit()`／`recalculate_global_solution()` | 自動末端用 `diagnostics.to_dict()` 替換 raw dict 後 update adjacency snapshot；人工 deepcopy solution、重建 score／minimum／validity，現行重算不重建整份 raw search diagnostics；no-op 回傳原 solution | `test_optimize_support_zone` fresh/cache；`test_plan_editing.test_support_editing_same_normalized_layout_is_no_op`／shared no-op；須另防舊 comparison metadata 覆蓋新來源 |
| Algorithms `GlobalSolution.search_diagnostics`／`SolverDiagnostics.from_dict()`／`to_dict()` | 前者 `Dict[str,object]`；後者只接已知 dataclass keys，to_dict 用 asdict 並省略四個 optional None keys；unknown marker 不會 round-trip 經 typed diagnostics | `test_solver_search.test_diagnostics_round_trip_and_legacy_missing_value` 只驗已知 fields，不能當 raw extension key 的保存證據 |
| Application `ProjectResultModel.serialize_result_item()`／`deserialize_result_item()`；Infrastructure `ProjectSerializer.validate()` | serializer deepcopy raw diagnostics；hydration `dict(...)` 為淺層 copy；`validate_support_result_contract()` 要求 search_diagnostics 是 dict，但不限制 extension keys；schema 4 不重算 saved verdict | `test_project_results.test_support_result_round_trip_preserves_runtime_model`、`test_support_plural_workflows.test_roundtrip_preserves_every_saved_fact_and_verdict`；未證明未知巢狀 raw 值無 alias，須補 future coverage |
| Application `collect_visible_export_legality()`／`MaterialDetailRow`／`ExportLegality` | frozen dataclasses；以 result/member identity、visibility、plan valid／reason 提供 `bool`、`tuple[str,...]`；無 comparison semantics 欄位；Support valid=True 但 reason 非空仍正規化為不合法 | `test_project_results.test_export_legality_normalizes_support_missing_valid_and_reason_conflict`；來源新增不能改既有正規化 |
| Infrastructure Excel `_write_detail_sheet()`／`ExcelResultExporter._validate_staged_workbook()` | `Sequence[MaterialDetailRow]`；原十二欄，11／12 是合法性與原因；重讀驗 header／行數及內容、os.replace 前驗證；彙總獨立 | `test_excel_result_export.test_export_writes_typed_detail_and_summary_tables`／`test_staged_validation_failure_does_not_replace_destination`；沒有來源欄位或預設自動支持第十三欄 |
| Infrastructure DXF `MemberExportPlan`／`_draw_invalid_warnings()`／`_set_result_xdata()`／`_validate_invalid_warnings()` | frozen plan 有 valid／reasons、無來源；MTEXT 在 `SD_WARNING_INVALID_RESULT`、`SD_WARNING_CJK`／mingliu.ttc；XDATA 有 role／member／result／item_type；結果計數只認 dimension／jack | `test_dxf_result_export.test_invalid_warning_is_equivalent_in_both_modes_and_uses_cjk_style`／`test_double_support_invalid_warnings_are_separate_and_deterministic`／`test_legal_results_do_not_create_warning_layer_or_style`；來源文字不得冒充 invalid warning |

已讀 `support-adjacency`、`support-jack-configuration`、`project-schema-compatibility`、`support-editor-result-mutation`、Excel／DXF export 主規格及 docs 的 Domain／Solver／transaction／export ownership。`dxf_import.geometry` 的 1e-6 overlap／intersection tuning、`solver_input_builder.project_point_to_segment_station()` 的 1e-6 線段定位、Solver score rounding 均非本次工程 predicate 的通用 helper，不能借用成 spacing／overlap tolerance。

## 目標與非目標（Goals / Non-Goals）

目標是讓手動群組能正確表達長短／錯位支撐，並以共同實體區域協調 Jack。新 common helper 必須可獨立用程式化幾何測試，且與 UI、JSON、DXF provenance 無依賴。

不新增輸入欄位、群組目標模板檔或數據 migration；不在 UI 重新分類材料／截面；不在本 change 重新實作雙 Jack Phase 1。共同柱列不是新實體 Column，不輸入單支物理避讓。

## 決策（Decisions）

### D0：依前置 change 完成後的正式基線實作

`add-independent-support-jacks` 的完成、驗證及主規格同步條件已滿足，封存路徑為 `../archive/2026-10-14-add-independent-support-jacks/`；完成與封存證據見該 `tasks.md`。本 change 的 MODIFIED blocks 保留同步後全部既有 scenario 名稱；前輪補齊的 scenarios 沿用同區 Cartesian／shared boundary 不重複／manual actual region／None 及第二支 minimum。2026-10-16依B進一步明確替換shared平均external fact契約，但不改local共用排列與材料計量。

在 production／test 修改前仍重讀正式 JackCount、canonical TargetJackRegions、complete placements、local metadata、schema 4、方向 gate、None 與人工 invalid 保存契約，核對當下工作樹。若契約有後續變動，先回報及修訂本 change，而非修改前置 artifacts 或以 scalar adapter 暫代 plural contract。

本 change 會替換 successor 基線中的「一般長差 5 mm」、「各自身起點 station 差／local region_id 比較」及「禁止 common mapping」。From→To 同向、5°、transverse tie 與雙路內部同形條件仍保留。這是明示的後續 scope，不是把兩個 change 同時 apply。

**D0.1 未修改主規格區塊的語意核對（2026-10-16）。** Delta 已明示完整修改「同一 Zoning 的 From→To 必須同向才可求解」及「沒有適用同區距離必須以單一缺值契約表示」，保留原8／5個scenario名稱。前者移除一般5 mm長差的保留文字、保留shared內部5 mm與同向gate；後者移除local同區作為comparison適用性，改為共同區域／距離及D2.1數值outcome，與D6 saved／current狀態一致。另補長短支撐不被方向gate攔截、local不同共同同區、local同號共同異區及numeric-unresolved scenarios。實作前及未來sync後都須核對**包含未被delta改動的完整capability**，不能只檢查modified block內scenario名稱是否齊全；主規格與前置archive本輪不修改。

**D0.2 跨 capability delta已補齊（2026-10-17）。** 前次白箱發現 `openspec/specs/support-jack-configuration/spec.md` 的「自動配置逐支符合目標而人工配置使用實際區域」「目標區域 multiset 不建立永久 Jack identity」仍要求跨unit用local actual region，前者另禁止物理柱identity mapping，與共同規則衝突。使用者已明確允許新增本change的 `specs/support-jack-configuration/spec.md`；兩個完整MODIFIED blocks保留原4／3個scenarios並新增5例，跨unit改用共同投影／actual common region，逐lane實體comparisons依D4 B，不將common mapping誤當永久Jack身份。local region／target、canonical排序、方向gate、人工豁免與「完整成果必須保留每支千斤頂的位置」之保存／禁止平均／scalar fallback規則原樣保留。本輪只補planning delta，不直接修改主規格或前置archive。檔案範圍與缺件blocker已關閉；以完整capabilities的read-only模擬merge核對所有原scenario、未修改requirements及local保存契約，再strict planning，不能把CLI artifact完整狀態單獨當成語意驗證。

**前次第六份delta補件檢查紀錄（2026-10-17）。** 當時三份delta共160個scenarios；原兩份delta的148個全部保留，新delta保留兩條主規格的原7例並新增5例。Read-only模擬merge確認support-adjacency的RENAMED／MODIFIED／ADDED／REMOVED可套用、兩個既有capabilities原scenario未遺失，support-jack-configuration另外6個requirements原樣保留，舊跨unit local比較／禁止共同mapping文字不殘留。當時strict planning通過、46個實作／起始基線核對checkbox未勾選；本次必要接點更新後的結果另見D0.4，不沿用這份舊就緒紀錄。

**D0.3 雙路辨識白箱邊界。** `detect_double_support_candidates()` 使用可靠 WCS axes、預設角差≤2°、中心線距1000±150 mm、投影 overlap／較短投影≥0.9、實際長差≤250 mm；`_qualify_waler_topology()` 要求唯一且相同無向 Waler pair，完整 pairing graph 決定 one-to-one ambiguity，只有 eligible+accepted 由 `to_project_rows()` 輸出 SharedLayoutGroup 並 canonicalize 方向。函式不要求兩 From 的縱向投影相等；等長平移100 mm仍可有99% overlap。`test_double_support` 的 inclusive-boundary source 更明列等長錯開1000 mm、90% overlap候選，並非完整匯入驗證。本 change 不增加端點對齊／Waler正交 gate、不調 recognition 數值；辨識250 mm與求解shared內部5 mm是不同層次。

### D0.4：必要接點 apply 完成後的基線與介接（2026-10-17）

`add-required-support-joints` 已完成實作與驗證：29／29 tasks、19 requirements／96 scenarios 的既有對照紀錄，全套原始 log 記錄 `Ran 2017 tests`／`OK (skipped=1)`；唯一 skip 為既有缺少 source DXF fixture。證據見 `../archive/2026-10-17-add-required-support-joints/tasks.md`「Apply 驗證報告」「Sync／Archive 紀錄」及 repository 的 `tmp/add_required_support_joints/full_suite_verified.log`。本次檢查期間其他流程已完成四個 capability 的主規格同步及封存，現在以已同步主規格（project-input-row-schema、support-required-joints、support-editor-result-mutation、support-shim-joint-validation）為正式契約，封存 deltas 僅供追溯。核對其19條requirements／96個scenarios已進入主規格後，再以現行主規格模擬合併本change三份delta，不重複套用已同步的required deltas。本輪僅讀取紀錄與source，沒有重跑tests／implementation verification，也未執行sync／archive或修改其產物。

| 現行 owner／具體型別或函式 | 本 change 必須保留的契約 | 已讀 test source 證據 |
|---|---|---|
| Domain `RequiredJointSetting(position:int\|None, jack_side:Literal["any","inside","outside"])`；`validate_required_joints()`／`required_joints_from_data()` | immutable 三槽 tuple，位置為排除 bool 的整數、槽位及 position／side 配對保存；nominal 材料累積精確命中，不借投影 roundoff 或 column matching 容差 | `RequiredJointSlotTests.test_fixed_slots_keep_position_side_and_blank_identity`／`test_nominal_endpoint_is_rejected_without_rounding_the_position` |
| Domain `evaluate_required_joints()`／`local_jack_region()`；Algorithms `validate_support_layout()` | `RequiredJointEvaluation(joint_issues:tuple, side_issues:tuple, facts:tuple[dict,...])`；局部整數材料交界至少一側 Steel，side 依 effective piles 的 local region；inside 為完整 Jack end≤r，outside 為 start≥r；保持現行 issue priority／not_evaluable gates | `RequiredJointEngineeringTests.test_whole_jack_side_equality_and_nonadjacent_steel`／`test_other_region_and_no_actual_jack_do_not_create_side_issue`／`test_early_gates_keep_complete_joint_and_side_facts_and_original_scores` |
| `SupportConfig.required_joints:Tuple[RequiredJointSetting,...]`／`required_joint_contexts:Tuple[SupportConfig,...]`；`SupportInputBuilder._build_configs()` | 保留每 lane 原設定；shared 在 merged effective piles 建立後，以完整兩 lane configs 建立 contexts，不要求 RequiredJoints 相同、不擴張到同 Zoning 普通支撐。現行共用設定一致性仍是 JackCount／local targets | `RequiredJointIngressTests.test_shared_builder_keeps_six_local_points_and_lane_order_is_equivalent`／`RequiredJointSearchTests.test_shared_members_can_require_six_positions_without_truncation` |
| `preflight_required_joints()`；`OptimizeSupportZone._solve()`／`execute()` | 必要算術／無條件禁區預檢在 cache key／lookup、生成與 Phase 2 前；非空 own／shared contexts 的候選、shared 交集或 Phase 2 失敗不採 invalid fallback，丟棄 staged cache updates。空設定維持既有分支，不新增一律拒絕 fallback | `RequiredJointOperationTests.test_unreachable_point_stops_before_cache_lookup_and_generation`／`test_candidate_and_phase2_failure_discard_all_staged_cache_updates` |
| `required_support_search.context_key()`／`refresh_required_diagnostics()`；`build_support_candidate_cache_key()`／`get_support_config_key()` | 非空鍵保留 `required_joints_nominal_v1` 及兩 lane 的 member id、total_length、effective piles／beams、count／targets、端部材料、可用 Steel、成對位置／side；同條件的 slot 換序可重用布局，但 facts 依當前槽位重建；空設定鍵與生成路徑不變 | `RequiredJointSearchTests.test_actual_phase1_cache_key_includes_side_columns_partner_and_slot_equivalence`；`EmptyRequiredJointRegressionTests.test_prechange_candidates_and_global_outcomes_are_exact` |
| `SupportPlanEditBaseline.required_joint_settings:tuple[tuple[str,tuple],...]`；`SupportPlanEditing.semantic_baseline()`／`semantic_baseline_matches()` | own 與同步 shared partner 的完整三槽納入 stale，無關 member 不單獨 target-stale；人工可保存可解析 missing／kind／side-invalid，使用 actual local region，不套自動 targets 或 required 自動預檢；no-op／cancel 不重判保存值 | `RequiredJointManualTests.test_side_only_changes_are_stale_and_manual_invalid_still_stages`／`test_shared_partner_is_in_baseline_but_unrelated_member_is_not`／`test_manual_side_uses_actual_region_and_does_not_enforce_target_filter` |
| `ProjectSerializer` row validation；`support_result_contract._validate_issue_metadata()`；`ProjectResultModel` | persisted schema 4 row 必須有三槽 RequiredJoints；新 issue codes 為 missing_required_joint／invalid_required_joint_kind／invalid_required_joint_jack_side，facts 引用 own slot／position／side、local cut_region／actual_region、piece index／端點。Load 核對來源與結構，不重判工程 verdict／score | `RequiredJointPersistenceTests.test_storage_requires_three_exact_records_and_never_repairs_them`／`test_invalid_side_result_round_trip_preserves_verdict_and_never_evaluates`／`test_malformed_issue_source_slot_region_and_endpoints_are_rejected` |

**局部與共同規則各自保留。** RequiredJoints 不是 Column source，不能加入 D3 plane clustering 或 boundary ledger。局部 required position／cut_region／actual_region／Jack start/end 不吸附 canonical plane，不反投影成新整數，也不因 common region 相同而擴大側別適用範圍。同一 local region 內的 required side 仍須檢查，即使該 required position 與 Jack 被他支柱列切成不同 common regions。共同 target boundary 對齊只改 derived comparison interval，不改傳入必要接點 evaluator 的 effective piles、local pieces 或 r。局部 exact integer 模型與 D2.1 浮點精密重算處理不同資料，沒有數值規則衝突。

**Shared 仍是一套局部排列、兩份工程判斷。** 兩份三槽可不同，最多六個位置只限制此 shared 的相同 local ordered pieces；每 lane 從自身 From=0 檢查 own side、Gap、Beam／Column、端部及 verdict／score。不要求世界接點共線，不因 B 各 lane facts 展開就複製 required slots、side／issues 或省略 partner evaluator。兩 lane actual common regions 不同只影響 external pairs；它既不解除 required hard constraint，也不構成新增 shared hard constraint。

**起始回歸與版本邊界。** 以必要接點完成後的空設定／非空設定、普通／shared、單／雙 Jack producer 固定 local candidates、scores／breakdown、retained order 及 diagnostics 基線；不要用 10-14 舊快照覆蓋新受限制搜尋。`tests/fixtures/support_required_joints_baseline.json` 是必要接點 change 保留的「空設定對更早版本 exact regression」證據，不可冒充涵蓋非空設定的新基線。共同比較造成的 global 差異屬本 change scope；必要接點 evaluator／生成政策及 local scores 的差異不在 scope。此介接沿既有規則，沒有新增待決策工程誤差或產品政策。

**本次planning檢查結果。** 六份既有planning文件已補齊；三份delta共173個scenarios（原160例保留，新增13例介接／相容性案例），50個實作／起始基線checkbox全部未勾選。Read-only核對必要接點封存的19條requirements／96個scenarios與現行主規格文字一致（允許scenario排序不同），再模擬合併本change三份delta，原scenario名稱保留，adjacency的4個及jack-configuration的6個未修改requirements原樣保留；六份閱讀導航／Markdown檔案引用通過。`openspec validate revise-support-zoning-common-regions --strict`通過。此為規劃就緒檢查，沒有執行implementation verification、production tests、sync或archive；其他流程的同步／封存只作本次基線輸入。

### D1：移除一般 initial Zoning 入口，保留 DXF 工程辨識

Application 的完成匯入 staging 不再呼叫 `with_initial_zoning()`；DXF 新 row projection 一律輸出空 Zoning，忽略 stale `initial_zoning` 並移除 `"DXF"` fallback。若確認 `initial_zoning` helper／field 只用於本功能，精確退役該入口及對應測試；不藉此整理整個 importer。正式 accepted double-support pair 的 `SharedLayoutGroup`、column／beam association 及 canonical lane mapping 保留。

Append 留舊 rows、Replace 留本次新 rows，既有 inventory／material specs／staged result invalidation 不變。Main 保留非空分區選取；未分組顯示簡短操作指引或數量提示，不新增強制 confirmation state、持久化旗標或自動獨立分區。原 Project 載入不清空既有 Zoning，也不批次重分組。

拒絕：按材料自動分類、每支自動命名、全部填 DXF；這些仍會把辨識誤當設計決策。

### D2：Domain pure frame 與全組共同重疊

沿用 `support_adjacency.py` 的完整 physical axes 事實、pairwise 5° 與 deterministic undirected axial mean；繼承前置有向 dot 符號一致 gate。共同 longitudinal unit vector `d` 取 common_direction 並依全組同向符號一次翻轉，使所有正式 From→To 對 d 的 dot 為正；不用第一筆 row 決定方向。橫向排序維持原 common_direction 的法向與既有 geometry unit representatives，實際 unordered pair set 不改。

共同原點 O 選全組 physical axis endpoints 的幾何 lexicographic 最小點，明定為數值實作選擇，不以 ID 或 row 順序選擇。對普通支撐 i：

```text
u_i = normalize(To_i - From_i)
P_i(t) = From_i + u_i * t
q_i(t) = dot(P_i(t) - O, d)
I_i = sorted(dot(From_i-O,d), dot(To_i-O,d))
overlap = [max(I_i.lower), min(I_i.upper)]
```

Overlap 使用每支真實幾何軸線端點，不用 rounded total_length 或 shared 平均長度。數學條件只有 `upper > lower`；零長接觸／負值不合法，不拿 1 mm 或 epsilon 作工程放寬。共同 overlap 不作候選 position filter；運算結果採下面 D2.1 的具名 predicate，不能直接以最後一個 float 的正負判定。

#### D2.1：共同投影數值比較（已確認）

現行沒有可直接套用的通用 projection comparator。新增 Domain-owned `SupportProjectionNumericPolicy` 與 `compare_projected_spacing()`／`classify_projected_overlap()`；**參照而不擴大現有 `support_adjacency.NUMERIC_EPSILON` 的 1e-9 mm 精度**，它只作 proximity／精密重算觸發帶，既有 angle／tie 等 predicates 不因本 change 重寫。不可改成 `distance >= 500-1e-9`、`overlap > -1e-9`、`overlap > 1e-9`，也不使用相對 world-coordinate tolerance。

數學語意分開：spacing 為 `abs(q_a-q_b) >= 500 mm`，等號接受；overlap 為 `min(upper_i)-max(lower_i) > 0`，等號拒絕，任意可證明的正長不得因小於觸發帶被當成零。1 mm 只屬柱列 matching。

計算只依 formal finite input，先建立相對 O 的座標與 affine 係數 `q_i(t)=dot(From_i-O,d)+t*dot(u_i,d)`；不先把 local station 加到巨大 world point 再扣 O，也不以兩個巨大已格式化 q 值相減。比較保留原始 operands／投影 expression，可直接由相對位移形成 pair difference。共享點以相同 source identity／expression 重用，endpoint-only 相等不得因兩次獨立運算變成正 overlap。geometry sort／fsum／source key 順序 deterministic，ID 只識別 provenance，不作數值 fallback。

快速float路徑須攜帶由normalize／dot／sum導出的roundoff bound，覆蓋方向誤差，不只量最後scalar的ULP。若expression距門檻≤1e-9 mm，**或error bound跨門檻，即使大於觸發帶**，重算完整依賴鏈；不只對失準float做Decimal(str(value))。提案採標準庫Decimal從formal float exact ratio／Decimal.from_float開始，80→160→320 digits有界提高精度；方向採相同數學axial mean／normalize，可用等價代數式，不能換另一種平均方向。每階段須保守包住運算誤差（含sqrt與方向）或提供精確相等identity；兩次小數相同不是證明。中間float overflow／非finite亦須重算；不能建立finite證據則indeterminate，不將Infinity／NaN寫入新diagnostics。

輸出 frozen `ProjectedPredicateResult(raw_value:float|None, refined_value:str|None, error_bound_mm:float|None, method, precision_digits:int, verdict:bool|None)`；只有finite raw／error才存數字，否則用None及method描述。method 至少區分 float-certified、refined、exact-identity、indeterminate。只有整個誤差區間確定通過／失敗，或精確等號被證明，才給 bool；到具名最大精度仍跨界則 `NUMERIC_PROJECTION_UNRESOLVED`，不當一般 spacing-invalid、不當無適用 pair。自動不得採用受影響候選，人工 staging 不提交未完整評估成果，舊 result／cache／dirty 保留。理論 500 得到 raw 499.99999999999994 時，若精密 expression 確認 500，接受；真實 499.9 失敗；真實零 overlap 不接受。

認證不是數值顯示穩定：80／160／320 digits 的Decimal值相同、連續兩次相同或formatter字串相同均不是證據。須有完整source expression的exact identity，或保守interval確定全落在工程門檻的通過側／失敗側（spacing含500，overlap不含0）；仍跨界就indeterminate。未來解析fixture須特別涵蓋各precision顯示相同但interval仍跨500，預期 `NUMERIC_PROJECTION_UNRESOLVED` 及整筆operation不提交，不允許最後一次float／formatting補判。

任何本次共同evaluation的predicate到最大精度仍indeterminate時，Application停止該次求解／staging並回報，不以將它當非法候選淘汰、部分minimum或fallback偽裝成評估完成；不採用該operation的result／cache updates。這是已確認的數值不可判定處置，不調搜尋quota或恢復跨區比較。

所有 pair verdict、global minimum、diagnostics／formatter 引用同一 outcome；呈現只格式化已算值，禁止 parse 顯示數字再判。剛好門檻的顯示與 raw／refined 證據並列，避免顯示為500但用另一算式判非法。浮點規則只處理計算誤差：平移後 formal relative geometry 不變、row／lane 重排時 verdict 必須相同；若把座標加到極大值已令輸入本身量化成不同幾何，不能聲稱能恢復丟失資料，須回報 source precision 不足，不擴 tolerance 掩蓋。上述高精度／error-bound helper 尚未實作；future tasks 必須以解析 ground truth 驗證，不把 Decimal 的存在當成自動正確。

`validate_support_axes()` 的普通長差 gate 應退出一般 Zoning，而在已確認 shared 兩 lanes 的 scope 保留原 5 mm 同形求解條件；不能留一個 default 5 mm 使第二次驗證或 manual 再被擋。這不是改 DXF 雙路 recognition 的 250 mm eligibility。

Domain 建立小型 frozen value objects（例如 `SupportLongitudinalFrame`、axis projection、overlap outcome），可放新增 `domain/support_region_mapping.py`；Application DTO 只引用其值，不新增大型 coordinator。

### D3：柱列與目標唯一映射；不裁切 Jack 區域

Local region／target 的 station source 保持前置 config effective piles；普通為自己的 rounded column stations，shared 為既有 merged source，不能改 local region 公式。共同柱列依原 Project column source 的 raw station 與所屬lane實際軸線投影，保留raw→rounded→effective→plane對應；此現場來源方案已由本輪使用者確認，不由merged list猜世界位置。全部comparison projections在同一d上切區，不重新追索DXF Column entity IDs。

**數值方案（Implementation／geometry matching policy）**：新增具名 `COMMON_COLUMN_ALIGNMENT_TOLERANCE_MM = 1.0`，只是與既有 `SUPPORT_STATION_DEDUP_TOLERANCE_MM` 相同的數值，**不是重用其 greedy 整數去重演算法**，也不從 Application import 到 Domain。以 sorted projections 找相鄰差 `<= 1.0 mm` 的連通成分；只有成分全距 `<= 1.0 mm` 才等價，canonical plane取其 median（偶數個取兩個中值的平均）。若 chained proximity 全距 `> 1.0 mm`，以 `COMMON_COLUMN_ALIGNMENT_AMBIGUOUS` 將整個當次 Zoning common contract 判為 geometry-unevaluable，不擅自拆群、選median／第一筆／nearest plane，也不只略過涉及該成分的 targets 後繼續評估其他區域。自動／人工整組重算均停止，不提交部分 result／minimum／marker／cache／dirty；唯讀 current assessment 同樣為 geometry-unevaluable，原 committed snapshot 保留。排序／1 mm邊界／median使用D2.1同一數值來源，near-boundary不能靠顯示rounding猜。保留每筆projection、source member／input index／raw station／rounded station／effective station、cluster membership及range；正好1 mm可等價，1.001不等價，0／0.75／1.5的鏈不合併。這不是修改spacing或overlap門檻。

共同區域用完整sorted planes定義`(-∞,c1)`、`[c1,c2)`、…、`[cN,+∞)`，外側以open-ended bound表達，不寫JSON Infinity。無柱為一區。region ID是當次deterministic ordinal，另含boundary/source context，不持久化成另一份truth。Actual Jack q與canonical plane採D2.1同源數值predicate；數學等號屬後區，不加1 mm matching margin，不以最後raw float或formatter再判。

**正式 boundary mapping 步驟**：先從有效 local pile list 的排序與region definition取得目標的左右邊界身份，不以浮點近鄰搜尋 plane。每個 finite boundary 必須透過正式 source record／cluster-membership 得到唯一 canonical plane ID；shared merged boundary 的contributors若落在不同planes，該boundary為unresolved，不任選最近、第一lane或median跨群。之後只在衍生 comparison interval 中，以canonical plane值替換有柱來源的finite boundary；保留original bounds、source IDs、plane IDs、aligned bounds及各自shift。From／To或外側範圍端點不是柱，仍取其真實投影，不snap、不造plane。最後把aligned interval與該unit有效幾何station覆蓋範圍相交，**不截至全組 overlap**，再以正長interior檢查是否全部屬同一共同region。

左右柱邊界落入同一plane導致空區、次序顛倒、boundary一對多、無有效跨度或跨多區都拒絕自動target mapping。保留1 mm成分來源才可替換boundary，不將任何距plane≤1 mm的數字都snap。內部缺柱例local3～9m被group plane6m切開仍一對多。Actual Jack的q(t)永遠不snap至plane；自動候選仍先滿足原local target，再核對actual common region，落在raw→canonical小帶內但分類不同者記入candidate mismatch／counts，manual只按actual region且不套自動target gate。

純mapping例：兩個柱source投影3000.0、3000.8 mm，同一成分的plane為3000.4。各自含此柱的finite target boundary都透過source identity對應3000.4，不把兩個原raw boundary各自當不同region。某Jack真實q=3000.2仍位於plane前；不能為了符合plane後目標把它移到3000.4。若兩個不同local boundary都映至同一plane，它們之間的target為空，不把matching precision變成可配置寬度。

例：長支撐 local 2 是 3～6 m，短支撐 local 1 是 4～6 m；兩者 map 到共同 [3,6)。長支撐 Jack 3.5 m 的區域對應不因 overlap 而被拒，但此位置例子不代表已通過 Column／joint 避讓等完整 layout 驗證。短支撐不存在的 3～4 m 不生成局部材料範圍，也不補造 4 m 柱列。

自動 target gate 以 `SupportOptimizationUnit` 為比較主體：先逐 physical lane 用原 effective local source 做完整 target→common 唯一 mapping，shared 兩 lane 的 JackCount／local target multiset 沿既有規則相同，且完整 mapped common multisets 必須一致；不以合併／第一 lane 隱藏第二 lane 的 mapping failure。boundary-source失敗回 `TARGET_COMMON_REGION_UNRESOLVED`，映射均唯一但 shared target不同回 `SHARED_TARGET_COMMON_REGIONS_INCONSISTENT`，均含所有涉入 member IDs；此為 automatic-only 設定診斷，不是 actual Jack 跨區 hard constraint。通過後 shared 折為一個 unit、一份 target multiset；M=max(unit.JackCount)，所有 count=M units 的 canonical lists 一致，較少 count 的 Counter 逐區 `<=` 共同 Counter。不去重 `[R2,R2]`，不依 Jack ordinal、不以最長／第一筆支撐當真相。全單 Jack須同區；混合單雙可缺席某區。

順序固定為 physical axes／direction／overlap → source ledger與canonical planes → 每條lane完整target mapping → shared輸入與mapped-target一致性 → assembled input units → Zoning strict unit gate → Phase 1／local candidate cache → candidate layout／全部local centers invariant → 逐lane actual common facts與automatic target核對 → Phase 2。輸入 unit assembly 與 `assemble_support_unit_candidates()` 的候選 assembly 是不同階段；actual placement尚未產生，不得把actual shared檢查寫成Phase 1前置條件。lane級錯誤先於Zoning target conflict，失敗spy應確認generator／cache未呼叫。上述 automatic target gates 只檢查選定Zoning，不套人工。

拒絕：以 local 編號相等判對應、只比較 targets 的 set、以 overlap 裁區、挑 majority、補 Jack 或靜默換 target。

「Phase 1／cache 前」亦須保留 D0.4 的 required preflight：完整 local configs／shared contexts 建立後，仍由 `OptimizeSupportZone._solve()` 在 cache key／lookup及生成前執行，保留其早於既有 local target unreachable 檢查的順序；不能將共同比較包裝成捷徑而略過預檢。共同 geometry／target gate 可先在 input builder 失敗，不新增不同前置問題的跨層優先序承諾；任一失敗都不得啟動 cache／生成／Phase 2。人工不套這些 automatic gates，仍執行 required actual-local evaluator。

### D4：Application 包裝共同 facts，Algorithms 比較同區全部 Jack

擴充現有 `SupportZoneInput`／`SupportAdjacencyContract`，包含 Domain frame、各 unit 的 station-to-common mapping、planes／local target mapping 及 automatic-only target assessment。前置正式 plural Jack placements 保持 local facts；unit assembly 後產生 transient `SupportJackComparisonFact`，至少含 unit／local piece identity、local center／region、world point、common center／region及 source。Algorithms 不讀 Project rows、也不自行構建 frame；pure projection helper屬 Domain，可由 Application 配置的值物件供候選轉換使用。

**已確認 B（2026-10-16）。** 普通每個實體Jack一份fact；shared仍先驗現行完整ordered layout／全部local center invariant（absolute 1e-9 mm、relative 0，不改signature或local legality），之後兩lane**每個正式placement各一份** `SupportJackComparisonFact(unit_id, member_id, piece_index, local_center, local_region, world_point, common_center, common_region, source)`，用 `P_i(t_i)=From_i+u_i*t_i` 各自投影／分類，不作Jack平均代表點或同區壓縮。formal tolerance內兩center仍各自保留；超tolerance維持 `SHARED_JACK_INVARIANT_VIOLATION`，不能以投影或平均掩蓋。即使對應Jack確定分屬不同common regions，也不新增 `SHARED_JACK_COMMON_REGION_INCONSISTENT` gate；人工按actual facts評估，自動另受D3既定目標filter。原兩lane軸線midpoint中心只供**橫向排序**，仍可保留，不能用來決定Jack共同位置／區域。

一個 `SupportUnitCandidate` 包兩份physical plans及完整flat physical fact tuple，不增加Phase 2 units／transitions。unit.JackCount仍是每lane設定，不用展開fact數改寫count／targets；自動actual目標核對逐lane進行，不能把兩lane facts合成一份multiset後與單lane目標比較。每個既有consecutive unit boundary只建立一次，於內部對兩側全部physical facts取同common-region Cartesian product。pair identity為兩端 `(unit_id, member_id, piece_index)` 的canonical組合；相同pair只算一次，lane／row reorder不改pair set／involved IDs／verdict。不同member即使投影重合仍保留各自source record，不因數值相同去重；shared內部lane pair從不建立一般spacing比較。兩個shared相鄰時，一Jack／lane形成最多4組適用physical pairs；一shared雙Jack對普通單Jack形成最多4組。boundary的validity為全部適用pairs通過，minimum取全部實際差的最小值；boundary count／既有score formulas與region penalty=0不因展開lane額外加權。材料仍依兩份local plans計量，不從comparison records推算材料。

純comparison fixture：A起點0、B起點100，兩者local Jack=4300，故actual q=4300／4400；共同plane4350只來自第三支C的實體柱，C actual Jack=6300。A屬前區、B／C屬後區，只比較B↔C=1900，minimum=1900，不能用平均4350得到1950，也不能因A／B跨區拒絕manual。若C確有該柱、A／B無柱，不增加A／B的Column exclusion。此例的automatic local target可能跨兩common regions而在D3拒絕；B不是解除該已確認gate。另以純comparison oracle固定外部Jack4850、plane仍4350時，平均法會算500通過，但B真實距450應失敗；此oracle只驗spacing，不宣稱外部Jack已通過Column／joint等完整工程驗證。

**D4.1 現場column source（S1已確認）。** `merge_support_pile_centers()`／`effective_support_pile_centers()` 的integer greedy結果與local config／plan piles不改。Application在來源尚未丟失時建立transient `SupportColumnSource(member_id, input_index, raw_station:float, rounded_station:int, effective_station:int)`；ordinary不額外dedup，shared逐sorted rounded value重演既有greedy分配，保留所有被併入的contributors，而不是只保留retained值。source→effective ledger要與既有helper結果逐項相等；不增加Project欄位、不從saved merged piles反推不存在的lane來源，當下Project不足以建立ledger則source-unresolved。

這裡raw指目前Project正式`Strut.column_positions`在Solver取整前的float，不是未保存的DXF原始柱幾何；不聲稱能找回先前已量化的station或重建DXF Column identity。Domain只接Application提供的immutable幾何／station值，不讀Project rows、Infrastructure或DXF provenance。

共同column point取`P_member(raw_station)`，不是把effective station套在lane平均曲線上、也不是將raw以1 mm再次round。原raw資料已在Project，保留raw→rounded差只作provenance，不改变formal local避讓。某shared effective boundary若所有contributors落到同一canonical plane，才可用該plane正式替換各lane的derived target boundary；若多plane則boundary-unresolved，自動target涉及它就拒絕。共同planes本身仍按完整source建立，manual actual classification不因自動target空區／歧義而新增hard issue。

例一：A From縱向0、raw column3000；B From100、raw column2900。local merged=[2900,3000]，兩source world projection皆3000，因此兩effective boundaries都map到同一plane；local第2區空、拒絕自動，第1／3區可map柱前／後（仍須通過其他target／layout檢查）。不造2950／3050虛擬柱列。例二：A／B raw皆3000、From仍0／100，merged只有3000，但source投影3000／3100非等價；此merged boundary有兩plane，涉及它的自動target無法唯一對應，不選lane或做平均。

**D4.2 有效station範圍與既有invalid保存。** 分清lane實際幾何長`L_i=axis.length`、Solver整數長`int(round(L_i))`、共同axis覆蓋交集；不能用rounded／平均長代替source幾何。每個column source的物理coverage為其來源lane的`[0,L_i]`，不是兩lane intersection；只在長lane上有柱仍保留該source，不把merged值投影到沒有柱的短lane。原Domain僅保證finite／nonnegative，Main另有row length upper-range驗證，不能宣稱每個builder／loaded source已滿足真實geometry upper bound。保留`source_coverage`及raw／rounded差，沿既有input validation回報超範圍；不把超範圍source或仿射點宣稱成lane內實際柱，不snap端點或補柱。本change不把新物理coverage判斷加到Load／Save。缺失provenance／axis或數值不可判定，才是無法形成comparison contract，與單純station超coverage分開。

共享相同local station參數t的共同可用domain仍為`[0,min(L_1,L_2)]`，但B方案不再建立代表Jack曲線：shared target先與此共同t domain相交，再由每條lane自己的`P_i(t)`投影並依D3完整mapping，不能將兩lane world interval取平均或只查其中一條。普通target則使用自身domain。例：L1=10000、L2=9998，長lane source柱t=10000仍是有效lane source；短lane不需有這根柱，shared target位於10000之後則與共同t domain交集為空。Actual Jack保留各lane正式`t_i`與自身domain，不以平均／rounded length消除station差異；人工超coverage沿下段既有invalid契約處理。

**撤除S2的新人工拒絕提案。** 使用者指出normal solve逐lane生成合法候選再取shared共同layout；不能拿人工故意超長的invalid例子假設自動會產生合法的超range Jack。對可解析invalid人工布局，本change保持正式invalid保存契約，不以station超物理coverage新增staging hard constraint。`P_i(t)=From_i+u_i*t`是明確定義的仿射station換算，對finite t仍可計算；若manual actual在coverage外，按其完整pieces／placement來源計算數值comparison，另記`outside_physical_coverage`，不移位、不裁切，不宣稱這是lane內合法位置，原工程validator的invalid／issues仍保留。這不提供自動合法候選或重算歷史成果的fallback。

只有contract缺source／geometry、shared invariant失敗或D2.1數值仍不可判定，才沿已確認規則拒絕完整新共同評估；finite仿射投影可完成的engineering-invalid布局仍可完整評估／確認保存並取得common marker（marker不等於合法）。歷史Load／view／export原樣沿U1；此範圍說明不能偷偷移除marker或改saved validity。

各支 local Phase 1 及 final retained pool不因 mapping 重寫；assembly 衍生每個 Jack common region並在自動模式核對 mapped target multiset。數值邊界造成投影 actual 不符目標時清楚記錄，不把 target 或 center挪動以通過。候選不足沿既有 diagnostics／有限搜尋限制回報，不提高 TopN 或束寬、不宣稱工程無解。

Pair evaluator 在每個 consecutive boundary對兩側全部physical facts的同共同actual region做Cartesian comparisons，逐個使用D2.1 spacing predicate；不同區skipped，沒有比較為None，region penalty為0。最小值只取真正適用且可判定comparisons。shared一份包含兩lane全部facts的external collection、每boundary一次；single/dual混合、同區重複targets均保留完整facts。fallback、summary、legacy adapters不得退回raw local offset、lane平均或第一lane；operation缺common contract／數值未確定明確fail，不猜幾何。

### D5：自動與人工共用幾何，分開 target gate；快取不存共同真相

`SupportInputBuilder` 分成共用 geometry／frame 建立與 automatic target assessment。自動 `build_zone()` 先通過 D2／D3 再交 request；manual／analysis 只取同份 geometry與actual映射，不把不一致輸入 target變成人工 hard constraint。`SupportPlanEditing` 重算、neighbor checks、staged edits均使用complete current facts；target外的可解析layout仍按actual region檢查，工程invalid保存語意維持，geometry/shared無法形成則拒staging。

Diagnostics新增具名codes：`ZONING_NO_COMMON_OVERLAP`、`COMMON_COLUMN_ALIGNMENT_AMBIGUOUS`、`TARGET_COMMON_REGION_UNRESOLVED`、`ZONING_TARGET_REGIONS_INCONSISTENT`；一般 5 mm failure退出，shared內部問題附shared scope。錯誤包含Zoning、Strut／unit IDs、raw intervals／localtargets、mapped regions／multiplicity、停止phase及修正指引。Projection tie／5°／同向 gate保留前置分類；顯示不靠解析reason字串。

World幾何及common derivedfacts可放當次 immutable contract，不放 persistent Project或local Phase1 cache。命中local cache後仍於當次assembly換算；不得clone先前commonfacts當localplan。若前置clone/type會把transient字段一起存入，改用分離wrapper避免drift。Phase1 cache key、localscores與候選排序不因group origin改變；current geometry contract的runtime identity需包含完整axes與effectivepiles，但不新增Project欄位。所有searchstages、minimum、diagnostics重用同一contract。

「local identity 不因共同投影改變」不表示回復必要接點 apply 前的舊鍵。必須保留 D0.4 的 own／partner generation contexts、`required_joints_nominal_v1` 及當前 slot facts 重建；只有完整 local 條件等價時才允許 cache hit。`SupportInputBuilder` 新 wrapper／replace 路徑須同時保留 `required_joints` 與 `required_joint_contexts`，不能只複製 count／targets／piles。人工 staging 保留 `SupportPlanEditBaseline.required_joint_settings`，common current assessment 不替代 own／partner 三槽 stale 比對。

Main只顯示localized「局部第2區 → 共同柱列3～6m」及設定衝突，不在UI算投影。Validation在UI開Solver前處理不更新input/results/cache/dirty；manual保留atomic confirm/cancel/stale/no-op；原dirty input mutation流程不變。

人工權限沿proposal總則：automatic target／候選／cache／背景分析不能自行覆寫已確認的人工placements或保存verdict；明確新操作通過既有完整commit guards才可替代。這不是人工結果永久鎖定：使用者正式修改input仍沿既有invalidation。actual兩lane跨common regions只改D4的適用pair set，不是shared local invariant失敗，也不新增拒存條件；全部適用spacing可判定但違規仍屬可確認保存engineering-invalid。來源缺失、canonical plane set歧義或numeric-unresolved是評估無法完成，必須與上述工程invalid分開。

### D6：schema 4 結構與成果比較語意分開辨識

**D6.1 獨立語意識別。** schema 4 表示前置的資料形狀，不表示使用 common station／region。marker 放在既有 `GlobalSolution.search_diagnostics["support_comparison_semantics"]`，以完整字串 `"common-regions-v1"` 識別本 change 的比較規則；不新增 input/result 頂層欄位或 schema 版本、不存權威共同區域表。schema label 缺少／較舊但結構符合 schema 4 的資料，仍按相同 marker 分類，不以 label 推論規則。若前置完成後把 diagnostics 改成 closed contract 而無法保留這個 key，D0 必須回報與本輪不改 schema 的限制衝突，不自行擴格式。

| 原始 marker | runtime 分類 | 可宣稱的比較語意 |
|---|---|---|
| exact `common-regions-v1` | 宣告共同語意的保存快照 | 是否有完整一致的保存評估另由D6.4a evidence audit判斷；不代表Load重算或工程已重驗 |
| 缺少／未知值／不是字串 | legacy-or-unknown | common 未重算；不宣稱已確知 producer 或強猜是某個 local 版本 |

分類是 Application 唯讀 view；保留 raw marker／diagnostics，不在 Load 把缺值補成 local 或 common。仍先遵守前置的 schema／local placement／input snapshot 檢查，不能用 legacy 分類放過資料毀損。schema_version、policy_id／version、Jack 數量、placements、phase2_executed、adjacency records、valid=True、calculated_time 均不是替代 marker 的證據。

**D6.2 生產與提交時機。** 自動重算或有實際 layout 修改的人工 staged 全域重算，必須從當下完整 Zoning geometry 與全部實際 placements 建立共同 facts、完成所有適用 comparisons，以及共同 minimum／全域分數／validity／comparison diagnostics 的一致更新，才在新的 staged solution 上寫 common marker。marker 隨同該 result 一次 commit。合法及依既有入口可保存的 engineering-invalid 結果都可有 common marker；marker 只表示比較規則已用過，不等於 valid=True 或重新搜尋過 Phase 1。D0.4 非空必要接點的自動失敗仍不得採用 invalid fallback；人工 missing／kind／side-invalid 可完整評估後確認保存，不能把兩種入口的 adoption 政策混同。

求解前失敗、部分評估、cancellation、stale、缺 common contract、shared invariant 失敗，不得為原 result 寫 marker。局部 re-evaluation、只算某個 neighbor、開啟／檢視 Editor、no-op 確認、cancel、Load、Save、Save As 都不得升級舊成果。需要重算但 pieces 未改時，重新執行 Support Solver 是既有明確入口；不把同值確認偷偷變成重算。無比較對象但已完整建立組與 facts 是 common 評估完成、distance=None；無法評估則不是同一狀態。

**D6.3 保留與正規化。** serializer／deserializer／Save／Save As 只透明保留 marker，不看執行中的程式版本補預設。Application 直接讀原始 diagnostics 建立 semantics view；不得經會濾未知 key 的 `SolverDiagnostics.from_dict()` 取得或保存 marker。自動最後 diagnostics 重建、manual clone／recalculate、result adoption 都要使用同一 reserved-key contract，不能被舊 snapshots 覆蓋或被 typed view 丟掉。共同評估提交時重建所有 comparison-derived diagnostics，不能只加 marker 而保留舊 local adjacency／minimum；與此次評估無關的歷史搜尋資料只能明確作歷史來源保留。

Raw保存邊界是schema4已要求的`search_diagnostics` object，不是typed搜尋dataclass。reserved key有／無、null／bool／未知字串／合法JSON巢狀值及其他extension keys按原JSON值保留；container非dict沿既有結構驗證拒絕。新producer只產生JSON-safe metadata，不能將Decimal物件／Infinity／NaN寫入；本change不新增nested key allowlist、診斷schema驗證或migration，無法由既有serializer處理的Python值沿原序列化錯誤處理，不虛稱舊code已有深層JSON檢查。GlobalSolution、serialize／hydrate、manual deepcopy、adoption／persisted projection隔離nested mutable alias；現行shallow hydrate不足以證明此點，future deep-copy已驗證raw object，不增加schema欄位。typed search view只讀，不做from_dict→to_dict回存。

新producer另在既有raw diagnostics extension namespace寫 `support_common_assessment` 保存稽核快照，與marker同次提交，不新增Project頂層／input欄位、必填形狀或migration。此key是本次comparison-derived key，不是新load拒絕條件；缺失／未知版本／內部型別錯誤只影響D6.4a typed saved status，原JSON值仍透明保存。它不是可回填Project或下次求解的共同幾何truth。最小producer evidence contract：`evidence_version=1`、`complete=True`（真bool）、完整`unit_records`（unit/member IDs與每個正式physical Jack的member_id／piece_index／saved common_region）、恰涵蓋所有consecutive boundaries的`boundary_records`、`applicable_pair_count`、`minimum_mm`及`minimum_pair_ids`。每個boundary有兩端unit IDs、status、全部適用physical pair IDs與各自已認證的distance／predicate outcome；no_common_actual_region明示零適用pairs，單unit的no_neighbor也有terminal記錄，不能用缺records代替。unit facts須與保存plans的全部實際placements一一對應（包括可保存的零／超額Jack），不按input JackCount截斷；pair set由saved region facts驗其完整Cartesian coverage，internal shared／非相鄰pair不得混入。每個identity唯一且與raw result成員一致，不因shared兩lane區域不同而拒絕evidence。

唯讀audit只核保存evidence的型別、identity、coverage、terminal status、數字有限性及與保存minimum的一致性，不執行geometry projection／Solver／工程validator。unit_records須保留producer的完整unit順序，以稽核consecutive boundaries，不按ID重排鄰接。N>0時，每個pair outcome須為已判定（可含spacing=False的engineering-invalid），`minimum_pair_ids`須非空且指向同一次producer認證選定的最小距離records，`minimum_mm`與global `min_jack_distance`須等於該materialized值且不大於任何其他保存pair distance；不得用raw浮點或formatter重算門檻verdict。N=0時，全部boundary須完整證明無適用pair、兩個minimum均None、minimum IDs空；完整空layout仍按實際零facts而非遺失facts處理。以上只證明保存快照自洽，不證明當前幾何合法或本次已重算；有缺漏／矛盾一律保守inconsistent，不補值、不改raw。

現行 automatic finalization 的 `diagnostics.to_dict(); update(adjacency_snapshots)` 順序及 manual 重算保留舊 dict 都是覆蓋風險：新 producer 須先排除舊 comparison-derived keys／舊 reserved marker，重建本次完整 metadata，最後寫 exact marker，與新 staged result 同次提交；只有與比較無關的既有搜尋 keys 可明確保留為歷史。No-op／cancel／Load／Save 不做這個 merge。不得把不完整／數值未確定的新 evaluation 蓋到舊 raw dict。

**D6.4 舊快照呈現與 U1。** stored pieces、local targets／centers／regions、valid／reason／score／minimum 保持原值。common validity／common minimum view 在未重算時為 unavailable；不能拿歷史 minimum 填新共同欄位，也不能把「未重算」顯示成已 common 評估但無適用 pair 的「不適用」。不把 legacy status 改成工程 invalid，不清空結果。新／舊 Zoning 結果可同時存在，分類必須逐 result item，不能以整個 Project 或最後一次運算版本標全部新語意。唯讀 trial analysis 如存在，與 committed snapshot 分開，不能自動升級已保存成果。

U1 的先決條件是通過**現行完整結構**檢查：必要接點 apply 後包含 RequiredJoints 三槽 row contract、plural facts 及新 issue metadata 來源核對。缺 RequiredJoints 的較早 schema 4 檔仍按既有規則 atomic 拒絕 Open，不補三空槽；有 marker 或 legacy-or-unknown 都不豁免。歷史來源 fixture 從必要接點完成、common 尚未實作的真實 producer 取得；較早不合現行 row contract 的快照僅可作拒絕載入案例，不手工補欄後稱為原始 producer 快照。這是相容性邊界澄清，不改 U1 或 Project schema。

U1 已於 2026-10-14 由使用者選擇 1 關閉：保留顯示及匯出，附來源限定，不新增因歷史語意而阻擋匯出或要求確認的流程，不在匯出時觸發 Solver。Application 從逐 result item 的 raw marker 建立唯讀來源投影，由 UI／summary／Excel／DXF 共用。`legacy-or-unknown` 顯示「舊語意／來源未確認；共同規則未重算」；不能因缺少 marker 就斷言由某版 local solver 產生。exact marker且保存evidence一致顯示「共同區域比較（已保存判定）」，evidence不足／矛盾則按D6.4a附限定，均不表示本次顯示／匯出重新驗證。

Excel 材料明細在既有合法性欄位之外附加「比較語意」欄，逐筆帶出所屬成果的來源限定；歷史 valid／reason／score／minimum 如有輸出，須同時附該限定，不能填入 current common 欄位。DXF 在每個可見支撐的對應位置附可識別其來源的文字標示，shared 成果的兩個實體 member 均須可追溯；標示與原 engineering-invalid 警示分開。新舊 Zoning 混合輸出時逐成果保留來源，不以整份輸出一個「新規則已驗證」標題涵蓋舊結果。

來源狀態不修改 engineering valid／reason，也不因 legacy 將其改為 False；已保存 invalid 成果仍沿用既有可匯出政策與工程警示，另加來源標示。輸出材料數量、pieces 與實體 Jack 座標仍取正式 local 資料。此投影與標示只改輸出呈現，不新增 Project schema 欄位、不補 marker、不改 comparisons／metadata／calculated_time／dirty；匯出失敗也不提交成果狀態。

**D6.4a Typed projection。** 新 Application frozen `SupportComparisonView`（現行沒有此型別）按 result_id 建立，包含 `semantics:SupportComparisonSemantics`（legacy-or-unknown／common-regions-v1）、`marker_present:bool`、`saved_status:SavedCommonAssessmentStatus`、typed `evidence_issues:tuple[SavedAssessmentIssue,...]`、歷史snapshot欄位及分開的`current_assessment:CurrentCommonAssessment|None`。無／未知marker一律saved unassessed，即使minimum=None或有看似common evidence；exact marker只有在D6.3完整evidence與finite minimum一致時為applicable-comparisons、完整零適用pair證據與None一致時為no-applicable-pairs。exact marker但evidence缺失／未知版本／矛盾為 `saved-assessment-inconsistent`，issues至少區分missing_evidence、unsupported_evidence_version、coverage_mismatch、minimum_mismatch／malformed_evidence。semantics仍是common-regions-v1，不把來源marker降格成legacy，不改valid／reason／score／minimum或raw diagnostics，不新增load／save拒絕條件。無Support result回None，Waler不套此view。

inconsistent狀態顯示「共同區域語意；保存評估證據不足或矛盾」，不能宣稱已證明no-pairs或新共同合法；UI／Excel／DXF沿D6.4b同份typed projection附限定，不把來源訊息塞進工程reason／warning、不阻擋U1匯出。唯讀分析成功或失敗都不修補saved evidence／status，只有明確完整新評估提交才可替換快照。

Current assessment只有本次明確分析／評估才產生，至少區分applicable-comparisons／no-applicable-pairs／geometry-unevaluable／numeric-unresolved，只有完整可判定適用比較才有current minimum／boolean verdict。未評估與「有鄰居無同區」「無鄰居」不共用一個None字串；後兩者可共享no-applicable-pairs，但用pair records原有no_neighbor／no_common_actual_region區分。readonly trial不寫marker、不改saved status；typed view／source label與engineering valid／reason正交，不把unavailable映成valid=False。

**D6.4b Terminal export 邊界。** `collect_visible_export_legality()`的既有Support valid／reason正規化及Waler precedence原樣保留。另建typed `ExportSupportProvenance(result_id, member_id, semantics, saved_status, label)`，以既有result/member identity與visibility join；MaterialDetailRow及DXF MemberExportPlan可帶同份投影，屬runtime/export DTO而非Project schema擴充。Exporter只格式化Application投影，不讀marker／計算common geometry／把來源塞進reasons；直接adapter caller未帶來源時不得預設common已評估，Support顯示來源未確認、Waler留白，不新增阻擋確認。

Excel 第十三欄「比較語意」附加在既有 12 欄之後，原合法性欄11／原因12及材料彙總不搬動；`DETAIL_HEADERS`、row write、width／table range／print range、`_validate_staged_workbook()` 的 header 及逐列來源重讀一致修改，不以來源增加材料筆數／總量。Waler 來源欄留白。未通過來源驗證仍沿 temp→重讀→os.replace 既有原子流程保留目的檔。

DXF 新來源標示是 `SD_RESULT_SUPPORT` 上的 result annotation MTEXT，使用獨立 `SD_RESULT_SOURCE_CJK` style（可參照既有 CJK font config），不能為合法歷史成果建立 `SD_WARNING_INVALID_RESULT`／`SD_WARNING_CJK`。重用 `_set_result_xdata(entity, plan, item_type, index)`：構件 role 沿 `plan.role`（支撐為 `strut`），member／result identity 保持，只有 item_type 為 `support_semantics`，不冒用 dimension／jack／warning item_type。新增獨立 expected-source collection／磁碟重讀 validator，驗 identity、文字、layer、style/font、數量與 anchor；不改 dimension／Jack 計數，也不把 provenance 加進工程違規數。Placement 以原 MemberBinding 的 world 工程線 anchor／deterministic offset，在兩種 export mode 等價，來源文字與 existing invalid warning 避免碰撞但各自恰一筆、各自驗證；shared 兩 visible physical members 各自一筆。Result-only 不新增 Project／background layer；source-backed 只改輸出副本。延用 audit、磁碟重讀及原子替換，標示失敗不發布不完整輸出。

**D6.5 相容性範圍。** 完整 local facts 仍是 persisted 工程資料真相；common planes／ordinal／world facts 是當次衍生資料，semantics marker 是結果來源，兩者不是兩份區域 truth。Open 不改原檔、dirty、calculated_time，存檔保留來源狀態；共同重算失敗保留舊結果。JSON open bounds 用 null／outer-side，不寫 Infinity。若將來 comparison behavior 再改，需新的語意 ID，不能只改 schema label、沿用 v1。

必要接點的 `SupportPlan.validation_issues`／`not_evaluable_checks` 保留其既有 typed codes、priority 與 slot／position／side／local region／piece endpoints 來源，不能換成 common region。搜尋 diagnostics 的 `validation_issues` 現可含 `REQUIRED_JOINT_PHASE1_DIAGNOSTICS`，其 `required_joint_rule_version`、contexts、effective_positions、side_evaluations、counts 等是 required-search 資料，不是舊 comparison-derived keys；重建 common metadata 不可整批刪除此欄或只保留 adjacency issues。新自動評估由當前 required producer 保留／重建這些資料；人工可更新當前 local 工程 issues，但未重新搜尋的 Phase 1 資料只能作歷史搜尋來源保留，不宣稱重跑。Save／Load／no-op 對兩種 metadata 仍透明保存；只增加 common optional diagnostics 不得移除既有必要接點結構驗證。

此方案只保證新程式能分辨舊 schema 4 快照；不保證不認 marker 的舊程式能正確解讀新 common 結果。格式可讀不等於比較語意可互換，回復舊程式不得聲稱舊版已驗證 common 快照。若需要雙向語意相容或新增持久化 geometry identity，須另行決策，不偷偷改 schema／前置 artifacts。

## Architecture Alignment

沿用既有架構，沒有新依賴方向或跨層例外。已讀 `docs/ARCHITECTURE.md` 的3.2～3.4／Dependency Rules／Solver Ownership：

| Layer | 本次責任 | 真相 |
|---|---|---|
| Domain | pure axis／overlap／column projection／region mapping與typed outcomes | current geometry → common mapping |
| Application | 選定Zoning、automatic gate、Solver DTO／unit assembly、manual staging、逐成果唯讀語意來源投影 | ProjectDataModel及當次immutable contract／raw marker |
| Algorithms | local生成、plural candidates、pure comparisons及global search | localplan與傳入comparisonfacts；不猜Project geometry |
| Presentation | 手動輸入、未分組指引、顯示mapping／diagnostics／成果來源限定 | 不擁有工程分類或投影 |
| DXF／Infrastructure | recognized geometry row projection、原schema4 persistence、按Application來源投影附Excel／DXF標示 | 不建立Zoning、推測語意或另存共同區域truth |

依賴保持 Presentation→Application→Domain／Algorithms，Algorithms可用Domainpurevalues。Application已有Solver types引用屬現行契約，不趁此重構全部DTO。

## 風險與取捨（Risks / Trade-offs）

- **前置完成後工作樹仍可能變動** → 雙 Jack 與必要接點均已同步封存，依 D0.4 同讀 current code／已同步主規格與封存證據。task1固定當下完整契約與回歸基線，保留他人未提交修改，若契約 drift 先修規劃，不修改其他 change。
- **1mm對齊對斜列或輸入誤差過於嚴格** → 具名precision與raw證據、邊界測試；不把明顯不同柱列猜成同一列。若需更大tolerance屬工程matching policy重評，不順手調值。
- **部分支撐內部缺柱導致一對多** → 使用者已確認自動求解前拒絕；不以候選位置偷選區。
- **shared平均位置掩蓋真實距離／區域** → 已確認B，逐lane physical facts對外比較；只保留排序midpoint代表，不新增units／內部spacing或以comparison倍增材料。自動unit targets先一致，人工不因actual跨區新增拒絕。
- **共同投影改變global排名** → 保持localpieces／localscore／retained pool精確回歸，接受被共同距離正確修正的global差異，不調權重維持舊排名。
- **actual投影靠近canonical column boundary** → 保留raw/canonical/local/commonfacts；region分類exact、不放寬500；auto候選需符合mappedtarget，manual仍按實際region。
- **候選有限，target投影後可用數量減少** → 記錄各階段counts，沿有限搜尋語意回報，搜尋容量不變。
- **既有Project可含invalid／未分組資料** → 保存允許、求解選定組才gate，保留results及atomic state。
- **同 schema 4 的舊 result 被當成 common 合法成果** → D6 marker／legacy-or-unknown 分類、new-derived 值 unavailable；禁止 loader／Save／no-op 自動補 marker。
- **typed diagnostics／manual clone 遺失或錯保 marker** → marker 從 raw diagnostics 讀取，評估完成後與重建 comparison fields 同次提交；跨序列化、未知值、同值確認與失敗測試。

## 套用與回復（Migration Plan）

1. 前置雙 Jack 與必要接點均已完成實作、驗證、同步及封存；依 D0.4 核對已同步主規格／現行 code、空／非空設定基線與本 delta 的完整 requirements／scenarios，必要時只修本 change 後重新 validate。
2. 依tasks小步改DXFingress、puregeometry、targetmapping、commonconsumers；每步先nearesttests再下一group，原來自動分類expectations明確被新行為scenario取代，不刪assertions掩蓋失敗。
3. Domain／Solver／workflow文件在驗證後更新；無檔案migration、無runtimeprojectcases或正式素材批次改寫。
4. 通過現行結構（含 RequiredJoints）的舊 schema 4 成果才按 marker 唯讀分類；缺欄仍拒絕。新 common marker 只能由完整評估提交產生，沒有批次補欄、補標記或 local 值 migration。回復舊程式的「格式仍可讀」不代表可認證新比較語意，保存來源標示，不自動改寫資料。

## 決策狀態

原分組決策、marker／U1、D2.1數值原則、S1現場column來源及雙路B已確認，未新增需使用者選擇的誤差或工程限制；S2新增人工range拒絕維持撤除。D0.2補件已完成；本次依使用者授權將必要接點完成且已同步封存的實作基線納入D0.4及三份delta／tasks，完整文件／模擬merge／strict planning檢查通過，無待決工程／產品或檔案範圍選項，READY FOR APPLY僅表示規劃就緒。數值helper／evidence／B及匯出仍待未來實作驗證，不能以planning結果冒充implementation verification。本輪只修本change六份planning artifacts，不改code／tests／主規格／前置／archive／schema／assets，不執行apply／implementation verification／sync／archive。
