# Implementation verification：suppress-lines-contained-in-waler-blocks

## 閱讀導航

- **P0 現在必讀（2 項）**：下方「驗證結果」與「已知限制」，即可判斷此次完成範圍。
- **P1 實作前閱讀／維護時閱讀**：「需求與情境證據」、「執行結果」；搭配 [tasks.md](tasks.md) 的完成項目。
- **P2 需要時再讀**：[proposal.md](proposal.md)「來源分類與既有工程流程的責任邊界」、[design.md](design.md) D1～D6、兩份 delta spec；Domain／Solver 文件可先跳過。

## 驗證結果

| 維度 | 結果 |
| --- | --- |
| Completeness | 21／21 任務完成；9 項新增 Requirement 與 1 項修改 Requirement 有實作／回歸證據 |
| Correctness | 新能力 35 個 Scenario、組別 delta 新增 5 個 Scenario 已對照下列測試；組別原有 7 個 Scenario 沿既有契約作回歸 |
| Coherence | D1～D6 均有對應；純幾何、來源保護投影、importer 分流及 Workflow 續作責任分離 |
| 執行驗證 | 選定 425 個 unittest 通過；production 變動模組 pylint errors-only 通過；OpenSpec strict validation 通過 |

本次 review 沒有發現 CRITICAL、WARNING 或需處理的 SUGGESTION。未略過線的原有診斷仍存在，並未把本案視為全圖可匯入保證。未執行主規格 sync 或 archive。

## 需求與情境證據

以下路徑相對於 repository root。新增測試均位於 `tests/test_dxf_waler_block_line_suppression.py`。

| Requirement | 實作位置 | 情境與測試證據 |
| --- | --- | --- |
| 圖塊必須先以自身來源完成一次辨識 | `dxf_import/importer.py` `_prepare_waler_block_sources`、正式路徑重用 prepared candidate；`waler_block_line_suppression.py` `build_waler_block_region` | `test_raw_duplicate_lines_suppressed_before_merge_without_source_identity_drift` 驗證一次呼叫／原來源不變；`test_region_rejects_unknown_ambiguous_degenerate_and_crossed_facts` 驗證無解／歧義；`test_root_assignment_presence_value_or_status_does_not_gate_raw_suppression` 驗證正式條件不成為幾何資格 |
| 散線必須整條位於實際有限範圍內 | `waler_block_line_suppression.py` `contains_segment`、`_point_inside`、區域邊界交點分段 | `test_whole_line_containment_including_boundary_and_precision`、`test_containment_does_not_imply_boundary_equivalence` 涵蓋邊界、內部、越端及精度；`test_rotation_and_large_wcs_keep_local_numerical_precision` 涵蓋旋轉包圍框空白；`test_concave_region_checks_middle_not_just_endpoints` 涵蓋中段越界；第三層基準與完整圖測試驗證外側 28 mm 不收入 |
| 散線還必須與圖塊實際有限邊界等價 | `waler_block_line_suppression.py` `segments_equivalent`、`_source_covers`、`matching_boundaries` | `test_equivalence_requires_full_finite_bidirectional_coverage` 涵蓋完整／反向／尾差／偏移／短子段／延伸；`test_containment_does_not_imply_boundary_equivalence` 涵蓋內部斜線與平行線；`test_raw_duplicate_lines_suppressed_before_merge_without_source_identity_drift` 包含另一條實際邊；`test_open_rails_define_region_but_not_physical_end_caps`、`test_numerical_source_support_never_fills_recognition_sized_gap` 排除虛擬端部與 recovery 缺口；旋轉／大 WCS 測試保護局部精度 |
| 只有相同圍令用途的原始頂層 LINE 才適用 | `importer.py` `_suppress_duplicate_block_lines` 型別／usage 分支 | `test_only_source_usage_matches_allow_suppression`、`test_contained_nonduplicates_other_usages_and_entity_types_are_retained`、`test_root_assignment_presence_value_or_status_does_not_gate_raw_suppression`：同組跨 CAD layer 可用，跨組、其他來源型別／角色、子圖元不適用；root 高程不作資格 |
| 已有獨立資料的來源必須保留 | `source_protection.py` `SourceProtection`、`project_source_protection`；`review_workflow.py` `_block_line_source_protection`；importer 在幾何之前查保護 | `SourceProtectionTests` 全部 5 項涵蓋各種來源事實、複合鍵、invalid／無法解析、紀錄只讀 presence、debug 不成保護；`test_protected_composite_and_any_elevation_record_status_are_preserved`、`test_old_identity_manual_and_invalid_persisted_decisions_protect_before_replay`、`test_old_identity_protection_survives_second_disk_round_trip_even_if_unresolved`：複合來源、各高程狀態、無高程舊身分與無效人工資料均保留；fresh 測試驗證無資料才略過 |
| 略過只改散線分流且不可回流 | `importer.py` 在 loose LINE merge／catalogue 前移除重複 group；prepared root 不吸收 LINE；多 matches 只作 debug | `test_raw_duplicate_lines_suppressed_before_merge_without_source_identity_drift`、`test_fresh_suppression_never_creates_independent_review_or_elevation_subjects`、完整第三層測試涵蓋下游失敗不回流；`test_multi_root_matches_are_all_traced_without_picking_owner` 驗證多 root 穩定追溯、不選 owner |
| 分流須可穩定重建且不改保存格式 | Workflow cache 保護失效檢查、原始來源重新辨識、既有 `elevation_independent_subjects` 保存身分 | `test_real_exclusion_restore_and_excluded_disk_resume_keep_source_evidence`、`test_unreliable_root_never_supplies_range_even_when_excluded`、`test_fresh_memory_and_disk_resume_produce_same_trace_without_new_schema`、`test_usage_and_changed_file_reclassify_without_bypassing_fingerprint_safety`；另以 cache 新保護、第二次磁碟 round-trip、人工材料／工程線測試驗證不採過時分類或正式修正線作來源邊界 |
| 略過須可追溯但不新增人工排除操作 | importer debug 的 reason、usage、root、boundary identity、containment、equivalence、root_excluded；保留 SourceGeometry | active／excluded importer 測試及 exclusion／restore Workflow 測試檢查完整 trace、原始 source／DXF bytes／raw counts，沒有額外人工排除或正式工程效果 |
| Y05 第三層須驗證正確分流而非保證全圖成功 | 原始 DAF first-pass facts 與分流結果 | `ThirdFloorSourceBaselineTests` 3 項：原五線 28 mm 失敗基準、DAF 自身 358 mm、完整素材三二分流；`test_contained_nonduplicates_other_usages_and_entity_types_are_retained` 與純幾何反例驗證內部非等價線保留 |
| 不同組的來源不得被去重合併（有限例外） | 同 usage 檢查與來源保護先行；其他 consolidation／HATCH／一般 dedup 路徑維持原契約 | 新增 5 個 Scenario 分別由跨組／同組跨 layer、舊獨立資料、內部非等價、root 高程不 gating 的測試覆蓋。原有 7 個 Scenario 沿 `test_dxf_waler_level_groups`、contact-face 與 elevation／source-exclusion 既有測試作受影響回歸，沒有新增工程高程政策 |

## 設計一致性

- **D1**：先準備所有同用途 CAD layers 的 root；正式辨識重用首次結果。HATCH 既有 catalogue 路徑使用 raw candidate copy，沒有重新 characterize root。
- **D2**：先 containment 再有限邊界等價；唯一精度為既有 `NUMERICAL_GEOMETRY_PRECISION_MM = 1e-6 mm`。不採 5／25／50 mm 擴張；虛擬端部及未被實際來源覆蓋的邊不能匹配。
- **D3**：完整投影已存在的 member／manual／persisted 來源參照；無效或解析不安全的事實保守保留。高程值／狀態不參與 suppression。
- **D4**：只移出原始 LINE 分流，不修改 DXF、SourceGeometry、root handles、來源軸／外緣／端部；debug 保留所有成功 root／boundary matches，不建 owner。
- **D5**：excluded root 的可靠原始幾何仍可證明重複，但沒有正式 member／材料／contact／連接效果。原 cache 與保存格式續用，新的保護事實使衝突的派生 cache 失效。
- **D6**：第三層局部來源證據、完整圖、幾何反例、保護／排除／保存續作與其他四份素材共同驗證；架構邊界測試通過。

本案沒有修改 Domain、Solver、主規格、schema 或素材；沒有更改一般 grouping／dedup／topology／contact-face／材料／工程高程 eligibility 或 validation ordering。既有工作區的其他修改不屬於此次實作差異。

## 執行結果

Python 使用 `.venv\Scripts\python.exe`，執行器為專案 `unittest`。

| 測試集合（`python -m unittest … -q`） | 結果 |
| --- | --- |
| `tests.test_dxf_waler_block_line_suppression` | 37 passed |
| `tests.test_dxf_waler_contact_face_recognition` | 83 passed |
| `tests.test_dxf_waler_level_groups`、`tests.test_dxf_source_exclusion`、`tests.test_dxf_source_exclusion_fixture_regression`、`tests.test_dxf_elevation_context`、`tests.test_dxf_elevation_sources`、`tests.test_dxf_member_elevations`、`tests.test_dxf_review_workflow`、`tests.test_dxf_input`、`tests.test_dxf_assets` | 278 passed |
| `tests.test_dxf_module_boundaries`、`tests.test_application_domain_boundaries`、`tests.test_presentation_module_boundaries` | 27 passed |
| **合計** | **425 passed** |

其他檢查：

- `python -m pylint --errors-only dxf_import/waler_block_line_suppression.py dxf_import/source_protection.py dxf_import/importer.py dxf_import/review_workflow.py` 通過。
- `openspec validate suppress-lines-contained-in-waler-blocks --strict` 通過。
- 本案 tracked 變更的 scoped `git diff --check` 通過；新增檔案另作 whitespace 檢查。未將其他既有工作區變更納入此次通過宣告。
- 未略過既有 staged mutation／manual replay 失敗、completed Project Open／Save 相關回歸；上述 278 項包含這些生命週期測試。

## 素材差異與已知限制

- 第三層：`D8D／DA3／DA8` 略過，均追溯到 `DAF` 實際有限邊界；`D8E／DA9` 保留。DAF handles 仍為 `DAF`，寬度 **358 mm**，來源軸 x = -56093、y = -9800～9800，未被外側線擴成 386 mm。
- 保留兩線仍有 `WALER_RECOGNITION_FAILED`、`WALER_ENGINEERING_LINE_FAILED`，來源為 `D8E／DA9`；測試維持這些失敗斷言。此 change 不保證 W1 或整張圖完成工程辨識。
- 舊第一層另確認 `CA2` 與 `C90` 的實際完整邊界重複。受影響基準以原 SourceGeometry 與實際匹配邊界證明此差異；未刪除舊預期列或放寬其他幾何／材料／contact gate 斷言。構件定位改用 `C86／C97` 來源身分，保留 C97 接觸側 unresolved 與 blocking 斷言，避免 W* 顯示編號位移混淆來源。
- 舊 Review 已有獨立構件／人工／保存事實時刻意保護，不自動清理舊 W1。解析不安全的保存參照也採保守保留，原 validation／replay 繼續處理。
- 本次完成原始碼實作與選定測試；沒有重建 EXE、同步主規格或封存 change。
