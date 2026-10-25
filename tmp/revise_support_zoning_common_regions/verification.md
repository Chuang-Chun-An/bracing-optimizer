# revise-support-zoning-common-regions 實作核對

## 閱讀導航

- P0 現在必讀：本檔「契約證據」及「驗證狀態」。
- P1 實作前閱讀：change 的 design D2～D6、三份 delta specs。
- P2 需要時再讀：同目錄完整測試 logs、before 備份與 initial_manifest.json。

## 契約證據

已逐項對照三份 delta 的 34 個 requirement blocks（含兩項移除）及 173 個 scenarios；同一契約的多個 scenarios 共用以下測試群組，不把 scenario 數當作獨立測試數。

| 契約 | 實作 owner／函式或欄位 | 測試證據 |
|---|---|---|
| DXF 新支撐未分組、Append 保留舊值、Main 提示 | `dxf_import.models.Strut.to_project_row()`；`ProjectService` import transition；Main zoning selection | `test_dxf_initial_zoning`、`test_project_service`、`test_dxf_module_boundaries` |
| 普通長短／錯開、同向、全組正長 overlap、原相鄰排序 | Domain `build_longitudinal_frame()`、`validate_support_axes()`；builder `_build_adjacency_contract()` | `test_support_common_regions`、`test_support_adjacency_geometry`、`test_solver_input_builder` |
| 投影 threshold／positive overlap 數值認證、translation／row reorder | `ProjectionExpression`、`SupportProjectionNumericPolicy.compare()`、`ProjectedPredicateResult`；`certified_compare()` | exact500／499.9、naive normalization、irrational refinement、320位仍不確定、zero／tiny-positive overlap、平移及角度投影案例 |
| raw→rounded→effective provenance、1mm components／median planes | `SupportColumnSource`、`CanonicalColumnPlane`、builder `_build_common_geometry()`、`build_common_regions()` | chain0/.75/1.5拒絕、median與1mm邊界、shared真實lane來源、合併boundary多plane與空區 |
| 自動 target boundary 對齊與嚴格 multiset；人工豁免 | `SupportCommonRegions.map_target()`、`SupportTargetMapping`、unit `mapped_target_regions`；`build_geometry_zone()` | 內部缺柱、第二lane第二目標優先錯誤、重複目標、最大count一致／少count子集、manual target豁免 |
| Shared B 每lane實際位置、全部同共同區域 Cartesian pairs | `SupportJackComparisonFact`、`project_jack_fact()`；`assemble_support_unit_candidates()`、`evaluate_support_unit_pair()` | 4300／4400對6300最小1900；對4850最小450失敗；shared↔shared四pairs；第二local center invariant；不同共同區域不硬拒絕 |
| Phase2／minimum／diagnostics 同源、不能 raw local fallback | `SupportUnitCandidate.comparison_facts`；`_unit_pair_snapshots()`；`JackComparison.predicate` | `test_support_adjacency_phase2`；長短mixed-count完整工程合法fixture的獨立 enumeration oracle；missing common contract拒絕 |
| 局部搜尋／必要接點／cache 保留 | local generator未引入common欄位；wrapper外加facts；required preflight／contexts／cache key 保留 | 真實apply前producer五組完整候選fixture逐欄相等；`test_support_required_joints`、`test_support_candidate_cache_key`；cache命中後world_point重新投影 |
| 人工 staged全組重算、invalid可保存、取消／stale／no-op保留 | `SupportPlanEditing.stage_edit()`、geometry-only builder；完整成功後 `complete_common_result()` | `test_plan_editing`、plural workflows、required-joints；shared人工超長layout保存invalid並標示coverage；numeric-unresolved保留原成果 |
| Marker／U1／typed saved與current狀態 | Application `support_comparison_view()`、`SupportComparisonView`、saved/current enums；`_audit_saved_evidence()` | absent／null／bool／未知及nested marker；missing／unknown-version／malformed／minimum mismatch；只讀trial不升級；no_neighbor／no_common_actual_region |
| Evidence完整性及raw diagnostics保存 | `complete_common_result()`保留非reserved keys；四個reserved keys同次重建；hydrate／serialize深複製 | 全部physical identities、shared四pairs、zero／excess Jack、terminal與minimum IDs；unknown nested extension alias隔離；actual prechange schema4 payloads不重算 |
| UI／Excel／DXF同來源而不改工程bool | `ExportSupportProvenance`；`MaterialDetailRow.comparison_provenance`；Main／Dialog消費Application outcomes | `test_support_comparison_provenance`、Excel／DXF result export、presentation boundaries及Main editing |
| 輸出機制及交易式交付 | Excel第13欄、原11／12欄保留；DXF `support_semantics` XDATA、`SD_RESULT_SOURCE_CJK`；獨立 reread validator | source labels／table範圍／數量、兩種DXF模式／實體identity／CJK／anchor、source-validator失敗保留目的檔；既有warning tests保留 |

## 架構及範圍

- Domain只持有幾何／數值規則，Algorithms只持有候選與比較；Application持有builder、staging、typed projection與marker producer。Infrastructure只消費export DTO，Presentation只格式化已計算outcomes。
- 保留 Project schema4、局部placements／RequiredJoints正式station、Phase1評分與保留池；未修改release assets、必要接點前置／archive artifacts。
- `initial_manifest.json` 與 `before/` 用於區分本次修改及原工作樹修改；不採用 git reset／checkout／commit 或清理無關檔案。

## 驗證狀態

- apply前baseline：198 tests通過，1項既有skip。
- DXF ingress：129 tests通過。
- geometry：58 tests通過。
- mapping：121 tests通過，1項既有skip。
- comparisons：185 tests通過，1項既有skip。
- 真實local producer baseline：五組候選逐欄相等。
- group6整合：357 tests通過，1項既有skip；後續新增的shared人工超長／無成果UI案例另有focused重測。
- OpenSpec strict與模擬merge：通過；三份主規格已完成semantic sync，sync後strict及`openspec validate --specs`通過。合計42個正式requirements／217個scenarios；10個未修改requirements逐段保留。

## 最終驗證結果

| 維度 | 結果 |
|---|---|
| Completeness | 50／50 tasks；34個delta requirement blocks（含兩個移除）、173個delta scenarios已對照 |
| Correctness | 初次全套2055 tests已執行；15個失敗案例均有修正後通過的對應重測；無未處理測試失敗 |
| Coherence | Domain／Application／Algorithms／Infrastructure責任符合design；B、marker／U1與RequiredJoints契約保留；schema／release assets／前置archive未改 |

測試紀錄須區分首輪與重測，**沒有把首輪全套記為零失敗**：

- `full_first.log`：2055 tests，4 failures、11 errors、3 skips。9個errors是仍用舊local-spacing的fixture，另外2個是無柱目標2與Y1A目標跨共同柱列；4個source-inspection failures發生於該process載入舊Main後檔案行號已變動。
- `affected_final.log`：402 tests通過、1 skip，涵蓋共同比較、required-joints、staging、round-trip、exports、cache、Main與presentation boundaries。
- `full_failures_retested.log`：156 tests通過，涵蓋首輪全部失敗case。Y1A保留原有全部候選池digest、方案digest、總分、valid及順序assertions，明確作declared-station歷史基線；另新增實際Project的TARGET_COMMON_REGION_UNRESOLVED／S13及未進cache／generator的assertions。
- 最後數值diagnostic修補另重測`test_support_comparison_provenance`及`test_optimize_support_zone`共20 tests通過：Phase2前／內的numeric-unresolved均保留舊cache與結果，phase2_executed如實區分。
- `scope_review.json`記錄15個首輪失敗與重測對應、39個已存在檔案的本輪差異；所有原有其他修改保持。

最後修補後未再重跑耗時的完整DXF套件；重跑所有失敗所在modules及受影響modules，保留完整首輪／重測logs，不把重疊測試數相加宣稱獨立測試總數。

三項環境skip沿既有環境：一個缺少`source_配置標註.dxf` fixture，兩個缺少可用Tk/Tcl（主畫面實際尺寸smoke與required-joints實際Tk操作）。純資料／來源／UI wiring測試均通過；上述實際GUI smoke未驗證。

沒有待使用者決策的工程規則，沒有未實作contract；沒有執行archive或Git state-changing操作。

早期測試失敗log保留作追蹤；其中舊local-spacing fixture已遷移為明確的common facts，未降低分數、材料、穩定性或工程assertions。
