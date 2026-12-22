# Design

## 閱讀導航

- **現在必須理解**：D1（刪什麼）、D2（測試四類處理原則）、D4（測試資料產生器改用新流程）。
- **實作前閱讀**：D3（改寫 5 個新流程沒測到的行為）、D5（退役測試改寫）、Risks、附錄 A。
- **需要時再讀**：附錄 A 的證據代號表與規格代號表。

## Context

- 舊辨識器在 11 月統一角撐核心上線時退出正式流程（F 6.1）。目前 `tests/test_corner_brace_legacy_retirement.py` 以靜態檢查與故障注入保證正式程式不呼叫它，但程式本身留作「歷史 oracle」。
- 規劃時的靜態分析（只看名稱層級，偏保守）：刪除 4 個退役函式後，另有 `_corner_brace_center_axis`、`_rail_pair_midline` 兩個函式只被它們使用，合計約 745 行。Codex 獨立分析結論相同，並指出 `recognition.py:75` 的 import 與 `corner_brace_recognition.py:1663` 的 `__all__` 匯出要一起刪除。
- 正式程式從不傳入 `_raw_sources`（規劃時已 grep 確認），所以測試資料產生器的 `legacy=True` 模式驗證的是正式流程不會走到的路徑。

## 決策對照

| Decision | spec | task |
|---|---|---|
| D1 刪除 6 個函式與匯出 | R8 Scenario「Proved與fallback均仍legacy」 | 2.1 |
| D2 測試四類處理 | R9（歷史對照改為封存證據） | 1.1、2.2～2.4 |
| D3 改寫 5 個行為測試 | 原規格 occluded-rail S3、body selection | 1.2 |
| D4 測試資料產生器改用新流程 | — | 1.3 |
| D5 退役測試改為「名稱不存在」 | R8 | 2.5 |

## Decisions

### D1 刪除範圍

- `dxf_import/recognition.py`：`_corner_brace_candidates_from_group`、`_refine_corner_brace_axis_intersections_legacy`、`_corner_brace_center_axis`、`_rail_pair_midline`；刪除 `build_corner_brace_body_hypotheses` 的 import。
- `dxf_import/corner_brace_recognition.py`：`build_corner_brace_body_hypotheses`、`_terminal_plates`；從 `__all__` 移除。
- 不刪：`build_corner_brace_rail_tracks`、`classify_corner_brace_end_plates`、`_corner_brace_candidates_from_evidence`、`_corner_brace_finite_core_from_group`、`_corner_brace_visible_support_from_group`。這些新流程仍在使用。
- 刪除後重跑同一套靜態分析，確認沒有其他函式因此變成沒人呼叫；若有，列入 verification，不在本案擴大刪除。

### D2 測試四類處理原則

1. **只做防呆**：只拿掉 patch 那幾行，其餘斷言不動。
2. **測舊辨識器本身、新流程已有等價測試**：刪除。刪除前逐項打開附錄 A 指出的等價測試，確認它涵蓋同一個邊界或行為，寫入 verification 對照表。
3. **測舊辨識器本身、新流程沒有等價測試、規格仍要求**：改寫成測新流程（D3）。
4. **只把舊程式當測試資料產生器**：測試保留，只改資料產生器（D4）。
5. **測的是已被規格取代的舊模型**（例如逐缺口遮擋規則，已由「可見本體長度」取代，見 occluded-rail spec:316）：刪除，不照原斷言改寫。

刪除任何測試之前，必須先在附錄 A 找到對應列並確認證據；附錄寫「待查」或證據不成立的項目一律不刪，回報後再決定。

### D3 改寫 5 個新流程沒測到的行為

`tests/test_dxf_corner_brace_occluded_recognition.py` 中下列測試改用 canonical computation 建立候選，需要正式候選時再用 `_corner_brace_candidates_from_evidence`。原本的幾何輸入與預期結論保留。

實作採用 D4 的「依測試目的選最小正式函式」：這些測試的輸入是沒有 DXF scope 證據的合成 group，因此 helper `_canonical_candidates` 直接走 `_supports_for_lines` → `_build_canonical_geometry` → `_canonical_finite_ownership`，而不經需要 operation scope context 的 `_corner_brace_finite_core_from_group`；後者的 scope／bundle 組合由 route activation、replay 與 provenance 測試覆蓋。（實作期間依 review_1 第 3 點更新本段。）

- `test_selected_rails_drive_center_axis_and_public_line_evidence`：改為驗證 selected-body measurement projection（`_canonical_body_measurement_projection`），不再測 `_corner_brace_center_axis`。
- `test_mitered_closed_body_accepts_unequal_rails_without_fallback`
- `test_arbitrary_closed_outline_without_parallel_body_rails_is_rejected`
- `test_disjoint_complete_candidates_are_all_created_regardless_of_order`
- `test_competing_complete_candidates_are_ambiguity_without_fallback`：經 body selection 驗證 unresolved。

如果新流程對同一輸入的結論和原斷言不同，視為「規格與實作落差」：停止並回報，不改斷言遷就程式。

### D4 測試資料產生器改用新流程

依需要選最小的正式函式：

- 只需要 finite support／body 幾何：`_supports_for_lines` → `_build_canonical_geometry`。
- 需要 terminal／ownership：`_canonical_finite_ownership`。
- 需要 operation 範圍的 computation：`_corner_brace_finite_core_from_group`。
- 需要正式候選：`_corner_brace_candidates_from_evidence`。
- 需要端到端 workflow、人工重播、確認：`DXFImporter.convert`。

不在測試裡手工重建舊式 `BodyEvidence`，避免多出第三套幾何資料。

`tests/corner_brace_operation_provenance.py` 的 `legacy=True` 模式刪除：`traced_pair` 的 saved 端改用新流程的 body；`test_corner_brace_provenance_reuse.test_legacy_raw_source_table_is_still_validated_per_body` 驗證的是正式流程不會傳入的 `_raw_sources`，因此刪除。`_raw_sources` 參數本身不在本案處理。

改寫後，原本依賴這些產生器的測試必須全部通過，且斷言不變。若因資料來源改變導致斷言不再成立，先判斷是 fixture 選錯本體還是行為差異；屬後者時停止回報。

### D5 退役測試改為「名稱不存在」

`tests/test_corner_brace_legacy_retirement.py`：

- `RETIRED` 改名為 `REMOVED_NAMES`，納入 D1 的 6 個名稱。
- 靜態檢查改為：正式程式碼中沒有這些名稱的定義、import、屬性存取或名稱引用；移除 `allowed_module_exports` 例外。
- 加執行期檢查：`recognition`、`corner_brace_recognition` 都沒有這些屬性，`build_corner_brace_body_hypotheses` 不在 `__all__`。
- 刪除對不存在名稱做 patch 的故障注入。原本的全入口 lifecycle 流程保留成一般回歸測試。

這是修改既有測試的檢查（AGENTS §7.2 Level 2），由 Codex 審查。

## Architecture Alignment

只刪除正式流程不執行的程式，以及對應的測試。不改相依方向、資料格式或任何正式辨識規則。

## Risks / Trade-offs

- **誤刪仍有價值的測試**：以 D2「逐項驗證證據、待查不刪」控制，並請 Codex 審查實作 diff。
- **fixture 改用新流程後，測到的本體不同**：fixture 以「明確預期的有限幾何」挑選本體，不靠 ID 或順序；斷言不得放寬。
- **範例圖結果**：刪除的是不會執行的程式，預期 Y05 第一層、第三層、Y1A、y29 的辨識快照完全相同，實作後驗證。
- **時間**：牽涉約 28 個測試檔，全套測試約 30～60 分鐘；使用者用電腦時改用低負載模式。

## 被拒絕的方案

- **保留舊程式，只搬到測試資料夾當 oracle**：等於保留第二套幾何真相，與 R8「不得只改名複製舊算法」的精神相反。
- **把舊程式產生的結果凍結成靜態測試資料**：正式流程不會產生這種資料，凍結它只是保存舊模型，沒有回歸保護價值。

## 附錄 A：逐項測試對照

以下由 Codex（gpt-5.6-sol，read-only）獨立分析產生，原始輸出在 `tmp/remove-retired-corner-brace-recognizer/codex_inventory_raw.md`。規劃時我抽查並確認：250／600 mm 邊界（E1，`test_corner_brace_canonical_core.py:157`）、`test_dxf_input` 4 個測試只測舊路徑（正式路徑遇到沒有 body evidence 的候選會直接拋錯，`recognition.py:3594-3597`）、`legacy=True` 對應的 `_raw_sources` 在正式程式從未傳入、各產生器的使用檔案清單。實作時依 D2 逐項再驗證。

### 證據代號

為避免表格每列重複長路徑，以下代號均包含正式測試名與行號。

| 代號 | 正式路徑等價測試 |
|---|---|
| E1 | `tests/test_corner_brace_canonical_core.py:156` `test_width_boundaries_remain_open_then_closed` |
| E2 | `tests/test_corner_brace_canonical_core.py:160` `test_relationship_coverage_extension_and_slenderness_use_one_measurement_view` |
| E3 | `tests/test_corner_brace_canonical_core.py:106` `test_all_windows_and_pairs_remain_enumerated`；`:150` `test_order_reversal_duplicate_and_exact_support_keys_do_not_change_results` |
| E4 | `tests/test_corner_brace_canonical_terminal.py:165` `test_two_finite_contacts_define_terminal_cuts`；`:175`、`:186`、`:193` 的 terminal/visible-T 測試 |
| E5 | `tests/test_corner_brace_canonical_terminal.py:254` 全部 149 roots ownership oracle；`tests/test_corner_brace_canonical_diagnostics.py:108` 全 roots/hypotheses；`:469` ownership provenance |
| E6 | `tests/test_corner_brace_visible_body_admission.py:80` zero/one/many relationship；`:124` extension boundary；`:269` admission 不依賴 terminal/ownership |
| E7 | `tests/test_corner_brace_visible_body_admission.py:323,335,347,363,376,391,410,429,446` visible-length 與 relationship 邊界 |
| E8 | `tests/test_corner_brace_active_body_view.py:76,108,173,195,210`；`tests/test_corner_brace_body_selection_activation.py:229,255,268,321` body selection/active ownership |
| E9 | `tests/test_corner_brace_canonical_diagnostics.py:123,155,239,253,284,469` canonical diagnostics、physical subject、debug event、provenance |
| E10 | `tests/test_dxf_corner_brace_occluded_recognition.py:880` Y29 diagnostics；`:1115`、`:1143` exclusion rerun |

規格代號：

| 代號 | 條文 |
|---|---|
| S1 | `openspec/specs/dxf-corner-brace-canonical-finite-support-core/spec.md:91` R3 完整列舉；`:153` R4 selected-body measurement |
| S2 | 同檔 `:221` R6 terminal cuts；`:241` R7 ownership |
| S3 | `openspec/specs/dxf-corner-brace-occluded-rail-recognition/spec.md:67` 完整列舉；`:164-174` miter/outline/disjoint/competing scenarios |
| S4 | 同檔 `:190` finite relationships；`:280` 禁止第二套真相；`:316` visible length 取代逐 gap occlusion |
| S5 | `openspec/specs/dxf-corner-brace-end-plate-ownership/spec.md:20,80,132,203` contour、unique ownership、subsidiary exclusion、相容性 |
| S6 | `openspec/specs/dxf-corner-brace-body-group-selection/spec.md:83,120,179,235` body selection、全 source ownership、正式/手動 identity |
| S7 | `openspec/specs/dxf-corner-brace-visible-finite-support/spec.md:207-211,227-269,345-359` physical identity、manual replay、operation-local witness |
| S8 | 同檔 `:273-275` 所有正式入口從 unified core 投影 diagnostics，不保留 legacy branch |
| S9 | `openspec/specs/dxf-corner-brace-repair-tool/spec.md:359,473,478,483` confirmation subject、同 root siblings、legacy key 不得 fan-out、collision |
| S10 | `openspec/specs/dxf-corner-brace-normalization-scope-proof/spec.md:145` 不得回到舊 fallback；`:193` 正式流程統一 |

### 一、直接驗證舊 builder／legacy refine 的測試

| 測試 | 它驗證的行為（一句話） | 受測對象 | 正式路徑等價測試 | 規格 | 建議 |
|---|---|---|---|---|---|
| `tests/test_corner_brace_recognition_evidence.py:242` `test_body_separation_interval_is_open_then_closed` | rail separation 的 250 mm 開閉區間 | 舊 body builder 本身 | E1 | S1 | **刪除**；canonical core 已直接覆蓋相同邊界 |
| 同檔`:499` `test_recovered_track_still_uses_existing_pair_and_width_gates` | recovered track 仍遵守 pair 列舉與 width gate | 舊 builder 本身 | E1、E3 | S1 | **刪除** |
| 同檔`:553` `test_body_evidence_has_no_relationship_dependent_fields` | body-stage evidence 不攜帶 relationship 結論 | 舊 builder 本身 | E6 | S1、S4 | **刪除** |
| 同檔`:569` `test_zero_one_or_two_terminal_plates_do_not_change_eligibility` | terminal plate 數量不應改變 body eligibility | 舊 builder 本身 | E4、E6 | S2；另見 occluded spec `:81` | **刪除** |
| 同檔`:603` `test_exact_half_coverage...`；`:619` `test_600_extension...`；`:627` `test_coverage_can_pass_while_800_extension_fails`；`:653` `test_expected_slenderness_three_is_inclusive`；`:664` `test_coverage_and_extension_epsilon_boundaries` | coverage、extension、slenderness 的工程邊界 | 舊函式只用來造 body fixture；實測 relationship assessment | E2 | S1、S4 | **刪除**；E2 已在同一 canonical measurement view 驗證這些邊界 |
| 同檔`:680` `test_same_body_relationship_assessments_are_isolated` | 同 body 的多次 assessment 不互相污染 | 舊函式只作 fixture | E2；canonical measurement projection 亦為 immutable view | S1、S4 | **刪除** |
| 同檔`:633` `test_gap_over_50_requires_its_own_finite_occluder`；`:692` `test_near_parallel_occluder_requires_half_gap_overlap`；`:726` `test_each_of_two_gaps_requires_its_own_finite_segment`；`:755` `test_infinite_extension_or_nearby_segment_is_not_occluder` | 舊式逐 gap occluder 規則 | 舊函式只作 fixture，但行為是已被取代的舊 relationship 模型 | E7 | S4 `:316` 明定 visible length 取代逐 gap occlusion | **刪除**；不可照原 assertion 改寫 |
| `tests/test_corner_brace_visible_support_geometry.py:222` `test_formal_candidate_route_does_not_call_canonical_input_builder` | 舊 `_corner_brace_candidates_from_group` 不呼叫某 canonical builder | 舊辨識器路徑本身 | E8；正式入口統一路徑另由 `tests/test_corner_brace_legacy_retirement.py` 保護 | S8、S10 | **刪除**；測試主張已與現行 unified-core 規格相反 |
| `tests/test_dxf_corner_brace_occluded_recognition.py:151` `test_rail_separation_must_be_strictly_greater_than_250` | width gate 嚴格大於 250 | 舊 builder 本身 | E1 | S1 | **刪除** |
| 同檔`:167` `test_rail_measurement_is_independent_of_endpoint_order` | rail reversal 不改變 width | 舊 builder本身 | E3 | S1 | **刪除** |
| 同檔`:187` `test_selected_rails_drive_center_axis_and_public_line_evidence` | selected rails 決定 center axis 與公開 line evidence | 舊 `_corner_brace_center_axis` 本身 | E8 `active_body_view.py:173`，但沒有逐欄位完全同名測試 | S1、S6 | **改寫**：用 `_build_canonical_geometry` → `_canonical_body_measurement_projection`，驗證 selected-body projection；不要再測 `_corner_brace_center_axis` |
| 同檔`:232` `test_mitered_closed_body_accepts_unequal_rails_without_fallback` | mitered closed body 可由非等長 rails 建立 | 舊候選辨識器本身 | **無**精確等價測試 | S3 `:164` | **改寫**：用 `_corner_brace_finite_core_from_group` 建 canonical computation，再由 `_corner_brace_candidates_from_evidence` 建正式候選 |
| 同檔`:259` `test_arbitrary_closed_outline_without_parallel_body_rails_is_rejected` | 任意閉合輪廓不能假冒 parallel-rail body | 舊候選辨識器本身 | **無** | S3 `:168` | **改寫**，同上 |
| 同檔`:280` `test_disjoint_complete_candidates_are_all_created_regardless_of_order` | disjoint bodies 必須完整列舉且不受順序影響 | 舊候選辨識器本身 | E3 只覆蓋 window/pair，沒有完整 candidate 數量斷言 | S3 `:171` | **改寫**，使用 finite core 與 formal adapter |
| 同檔`:312` `test_competing_complete_candidates_are_ambiguity_without_fallback` | competing complete bodies 必須 unresolved，不能 fallback | 舊候選辨識器本身 | E8 有 selection tie，但沒有此幾何案例 | S3 `:174`、S6 | **改寫**，使用 finite core → body selection |
| 同檔`:348` `test_body_stage_does_not_apply_relationship_coverage_gate` | body enumeration 與 relationship admission 分階段 | 舊 builder 本身 | E6 | S1、S4 | **刪除** |
| 同檔`:364` `test_nearby_infinite_only_and_nonterminal_lines_are_not_evidence`；`:380` `test_external_recognized_brace_must_be_finite_at_terminal` | 舊逐 gap occluder 必須有限且落在 terminal | 舊 builder/舊 relationship fixture | E7 | S4 `:316` | **刪除**；規格已改為 visible finite support |
| 同檔`:398` `test_zero_connection_plates_still_produces_body_evidence` | 無 connection plate 仍能建立 body evidence | 舊 builder 本身 | E4 `:186`、E6 `:269` | S1、S2 | **刪除** |
| 同檔`:419` `test_multiple_non_equivalent_fallbacks_remain_unresolved` | 多個不等價 fallback 不可任選 | 舊 fallback 本身 | E8 `body_selection_activation.py:268` | S6、S10 | **刪除** |
| 同檔`:473` `test_unique_finite_waler_and_strut_relationship_is_adopted`；`:491` `test_missing_or_competing_finite_relationship_is_unresolved` | unique relationship 可採用；missing/competing 必須 unresolved | 舊 `_provisional` 只作 fixture；實測 relationship assessment | E6 `:80`、`:410`、`:617` | S4 | **刪除** |
| 同檔`:531` `test_coincident_active_walers_remain_distinct_and_order_independent`；`:583` `test_single_active_waler_completes_mitered_connection` | coincident/single active waler 的 finite relationship | 舊 builder只作 fixture | E10 | S4 | **刪除** |
| 同檔`:621` `test_each_recognized_component_role_can_supply_finite_gap_evidence` | 每種 component role 可供應舊逐 gap evidence | 舊 builder只作 fixture；斷言屬舊 gap 模型 | E7 | S4 `:316` | **刪除** |
| `tests/test_dxf_input.py:1869` `test_corner_refinement_requires_reliable_axis_for_non_legacy_method` | legacy refine 對 unreliable axis 的分支行為 | 舊 legacy refine 本身 | 無 | S10 不再要求 legacy refine | **刪除** |
| 同檔`:1905` `test_connection_plate_without_rails_keeps_legacy_face_fallback` | 無 rails 時使用 legacy face fallback | 舊 fallback 本身 | 無 | S10 明確不保留舊 fallback | **刪除** |
| 同檔`:1936` `test_reliable_corner_axis_failure_is_atomic`；`:2015` `test_reliable_corner_axis_preserves_reverse_endpoint_selection` | legacy axis refine 的 atomic failure 與 endpoint reversal | 舊 `_refine_corner_brace_axis_intersections_legacy` 本身 | 無 | 無現行規格要求 legacy refine | **刪除** |
| `tests/test_dxf_corner_brace_end_plate_ownership.py:235,261,286,301,321` `CandidatePipelineTests` 五個測試 | 舊 candidate adapter 套用 ownership filter、relationship 與 ambiguity 的順序 | 混合，但入口是舊 `_corner_brace_candidates_from_group` | E8 | S5、S6 | **刪除整個 class 與 `build` helper**；active-body/body-selection 測試已覆蓋正式順序 |

### 二、helper 消費者與遷移判斷

下表列出題目指定 helper 的全部測試消費者。相同遷移方式者合併一列，但每個測試名與行號均有列出。

| 測試 | 它驗證的行為（一句話） | 受測對象 | 正式路徑等價測試 | 規格 | 建議 |
|---|---|---|---|---|---|
| `assess_sample_group`：`tests/test_dxf_corner_brace_end_plate_ownership.py:629` `test_y05_named_cases_deliver_proof_or_explicit_failed_layer`；`:675` `test_y05_current_unresolved_source_is_not_ignored_by_name`；`:684` `test_y29_first_floor_multi_body_sources_keep_original_enumeration_and_import`；`:711` `test_y05_first_floor_named_sources_keep_existing_body_evidence` | 歷史 DXF 樣本的 ownership/body evidence 與正式匯入結果 | 舊 builder只是 sample oracle | E5；E10；`tests/test_corner_brace_canonical_core.py:266` historical oracle | S1、S2、S5 | **刪除這四個 legacy oracle 比較測試與 `assess_sample_group`**；正式全量 oracle 已覆蓋相同 corpus。`sample_corner_groups` 若仍有消費者可保留 |
| `unresolved`：`tests/test_corner_brace_diagnostic_producer.py:63` `test_proved_unresolved_consolidation_keeps_legacy_pool_mutation_but_emits_no_formal_warning`；`:79` `test_missing_or_contradictory_structured_proof_retains_original_warning` | legacy candidate pool consolidation 與 legacy warning | 舊函式只造 fixture，但斷言本身是 legacy diagnostics | E9 | S8 禁止 branch-specific legacy diagnostics | **刪除** |
| 同 helper：同檔`:109` `test_different_sources_are_not_classified_by_axis_or_code`；`:114` `test_events_are_immutable_bounded_and_observing_does_not_change_pool` | diagnostic event 不得以 axis/code 合併 subject，且 observation 不改工程結果 | 舊函式只作 fixture；實測 diagnostic producer | E9 `:155,:253` | S7、S8 | **刪除**亦可；E9 已直接測 canonical subject 與 debug event。若希望保留 serialization shape，則改用 finite core fixture |
| 同 helper：同檔`:141` `test_non_equivalent_near_axes_keep_all_bodies_widths_boundaries_ownership_and_order`；`:266` `test_equivalent_isolation_never_calls_repair_or_changes_existing_manual_state`；`:273` `test_same_axis_different_finite_support_is_not_equivalent` | canonical diagnostics 的 isolation 與 finite-support identity | 舊函式只作 fixture；實測新 diagnostic/isolation | 無完全等價 | S7、S8 | **改寫**：用 `_corner_brace_finite_core_from_group`，再以 `_corner_brace_candidates_from_evidence` 建正式候選 |
| 同 helper：`tests/test_corner_brace_diagnostic_observation.py:33,44,53,65,80,93` 六個 `DiagnosticObservationTests` | events-only、安全 observation、未知 context/type 與 invalid boundary 的 fail-safe | 舊函式只作 module fixture；實測新 observation API | 無完全等價 | S8 | **改寫** `unresolved()`，六個測試保留 |
| `formal_components`：`tests/test_corner_brace_diagnostic_producer.py:96` `test_unique_adoptable_components_and_other_roles_keep_existing_duplicate_semantics` | corner brace 與其他 role 的 duplicate semantics 不被改寫 | 舊 builder只作 corner fixture；實測共用 deduplication | 無 | S8；其他 role 無 corner 專屬規格 | **改寫**：canonical core → formal candidate；保留其他 roles assertions |
| `CornerBraceRelationshipAssessmentTests._body`：`tests/test_corner_brace_recognition_evidence.py:553,569,603,619,627,633,653,664,680,692,726,755` | body evidence 與 relationship/occlusion 邊界 | 前兩項測舊 builder；其餘將它當 fixture | E2、E4、E6、E7 | S1、S2、S4 | **刪除 helper**；各消費者依上一節刪除，沒有仍需保留的 consumer |
| `CandidatePipelineTests.build`：`tests/test_dxf_corner_brace_end_plate_ownership.py:235,261,286,301,321` | 舊 candidate pipeline 與 ownership/body selection 交互作用 | 舊辨識器本身 | E8 | S5、S6 | **刪除 helper 與五個測試** |
| `plate_fixture`：`tests/test_dxf_corner_brace_end_plate_ownership.py:116,129,135,141,147,153,159,168,175,185,198` `TerminalAnchoringTests` | direct junction、terminal role、continuation、transform、source ownership | 舊 builder只作 fixture；實測正式 terminal/ownership 函式 | 僅 E4 涵蓋部分；其餘**無**精確等價 | S2、S5 | **改寫**：由 `_supports_for_lines` → `_build_canonical_geometry` 建 bodies；需要完整 ownership 時呼叫 `_canonical_finite_ownership` |
| 同 helper：同檔`:337,356,368,379,388,399,409,421,428,437,445,454,464,475` `SubsidiaryOwnershipTests` | subsidiary removal、alternative host、cycle、shared plate 與 conservative ownership | 舊 builder只作 fixture；實測現行 ownership | E5 是 corpus oracle，但沒有逐 scenario 等價 | S5 | **全部保留並改寫 fixture**；尤其 shared/cyclic ownership 不可因 broad oracle 而刪 |
| 同 helper：同檔`:522` `test_debug_projection_and_disk_pause_resume_use_current_geometry`；`:569` `test_exclusion_restore_and_elevation_preserve_original_subject`；`:597` `test_closed_polyline_plate_uses_same_conservative_ownership` | workflow、pause/resume、restore 與 closed-polyline ownership | 舊 builder只在 `OwnershipWorkflowTests.setUp` 產生 DXF | 無 | S5、S7 | **改寫** `plate_fixture` 為純 source-lines/canonical fixture，測試保留 |
| 同 helper：`tests/test_corner_brace_active_body_view.py:125` `test_singleton_terminal_ambiguity_keeps_its_actual_unproved_status` | active view 不掩蓋 terminal ambiguity | 舊 builder只供 source lines | 無精確等價 | S5、S6 | **改寫 fixture，保留** |
| 同 helper：`tests/test_corner_brace_junction_reuse.py:108` `test_four_paths_and_provenance_match_without_provider`；`:124` `test_assessment_owns_provider_and_existing_lru_unchanged` | junction reuse/provenance 與 provider lifetime | 舊 builder只作 fixture | 無 | `end-plate-ownership/spec.md:260-316` | **改寫 fixture，保留** |
| `traced_world`／`traced_pair`：`tests/test_corner_brace_operation_provenance.py:15,41,54`；`:91,94,101,107,110,121,126,130`；`:148,151,156,160,163,169,177,185,192,204,208,211,215,227,232` | operation-local provenance 的正例、缺件、跨 operation、authority、raw coverage 與 ambiguity | helper 的正常分支已用正式 `_corner_brace_finite_core_from_group`（`tests/corner_brace_operation_provenance.py:58`）；只有 saved/legacy 分支用舊 builder（`:63`） | 無；這些就是主要 provenance regression | S7 | **改寫 helper，測試全保留**：刪掉 `legacy=True` builder，從 canonical `computation.bodies` 與 source records 組 saved-side representation |
| 同 helper：`tests/test_corner_brace_elevation_transition.py:41,57,70,97,115,123,133` | elevation transition 的 trace、collision、ambiguity 與 record immutability | 舊函式只造 saved fixture | 無 | S7 | **改寫 shared helper，測試保留** |
| 同 helper：`tests/test_corner_brace_review_compatibility.py:200,215` | saved body 只能由完整 geometry/relationship 恢復 | 舊函式只造 saved fixture | 無 | S7 | **改寫 shared helper，保留** |
| 同 helper：`tests/test_corner_brace_diagnostic_producer.py:158,174,182,196` | diagnostics 合併必須有完整、同 operation、同 physical subject 的 proof | 舊函式只造 provenance fixture | 無 | S7、S8 | **改寫 shared helper，保留** |
| 同 helper：`tests/test_corner_brace_projection_reuse.py:100,120,152` | root projection reuse 不能跨 physical target/root | 舊函式只造 provenance fixture | 無 | S7 | **改寫 shared helper，保留** |
| 同 helper：`tests/test_corner_brace_provenance_reuse.py:10,19,30,39,62,83,95,102,116` | provenance cache/reuse 必須重新驗證 operation、source table 與 dependencies | 舊函式只造 fixture；`:95` 明確走 `legacy=True` | 無 | S7 | **改寫 shared helper，保留** |
| 同 helper：`tests/test_corner_brace_candidate_endpoint_uses.py:41,55,61,66,71,76,83,88` | candidate endpoint uses 必須保持 raw source seam/role/handle 證據 | 舊函式只造 fixture | 無 | S7 | **改寫 shared helper，保留** |
| `replay_fixture`：`tests/test_corner_brace_replay_trace.py:416,434,488,502,517,553,598,615,643,694,739,773,802` | one-to-one replay、ambiguity、subject isolation、exclude/restore 與 payload immutability | 舊 builder只造 saved/current body；實測正式 replay | 無 | S7 | **改寫 helper，所有測試保留**：對既有 `group/context` 呼叫 `_corner_brace_finite_core_from_group`，以 canonical computation body 建 saved/current records |
| 同 helper：`tests/test_corner_brace_template_replay.py:179` `test_mixed_template_success_and_body_failure_same_label_are_independent` | template/body replay 同 label 仍須獨立 | 舊 builder只作 fixture | 無 | S7；block-template spec `:228` | **改寫 helper，保留** |
| 同 helper：`tests/test_corner_brace_tolerant_gate1.py:196` `test_disappeared_automatic_body_does_not_delete_its_manual_reference` | automatic body 消失不能刪 manual reference | 舊 builder只作 fixture | 無 | S7 | **改寫 helper，保留** |
| `corner_siblings`：`tests/test_dxf_review_confirmation.py:147,158,165,175,189` | 同 root 多個 corner subjects 的獨立 confirmation、collision、legacy fan-out、renumber 與 recovery | 舊 `_corner_brace_candidates_from_group` 只造兩個 sibling bodies；實測 confirmation | 無；這五個本身是主要 coverage | S9 | **改寫 helper，五個測試保留**：矩形 group → `_corner_brace_finite_core_from_group`／`_corner_brace_candidates_from_evidence`；或用 `DXFImporter.convert` 取得正式 siblings |

#### 建議的 fixture 建立層級

依測試目的選擇最小正式函式：

- 只要 finite support/body geometry：`_supports_for_lines` → `_build_canonical_geometry`
- 需要 terminal/ownership：`_canonical_finite_ownership`
- 需要 operation-scoped computation：`_corner_brace_finite_core_from_group`
- 需要正式 candidate dataclass：`_corner_brace_candidates_from_evidence`
- 需要 body admission/relationship：`_canonical_body_measurement_projection` → `_admit_corner_brace_body`／`_probe_corner_brace_finite_relationships`
- 需要端到端 workflow、manual replay、confirmation：優先由 `DXFImporter.convert` 取得正式結果

不建議在測試裡手工重建 legacy `BodyEvidence`；那會形成第三套幾何真相。

### 三、只做 patch 防呆的測試檔

以下檔案對六個待刪名稱只有 `patch()`、spy 或 fault-injection 引用，沒有拿回傳值當 fixture。刪函式後應只移除對應 patch clause，保留原本正式流程／結果斷言：

- `tests/test_corner_brace_actual_assembly_input.py:128`
- `tests/test_corner_brace_block_template_activation.py:288`
- `tests/test_corner_brace_body_selection_activation.py:295,422,530`
- `tests/test_corner_brace_elevation_restore.py:97,205`
- `tests/test_corner_brace_normalization_scope.py:383,571`
- `tests/test_corner_brace_ownership_comparison.py:53-57`
- `tests/test_corner_brace_route_activation.py:72,132,162,183,203,220,335`
- `tests/test_corner_brace_source_models.py:64`
- `tests/test_corner_brace_standalone_handoff.py:45-48`
- `tests/test_corner_brace_standalone_input.py:62,91`
- `tests/test_corner_brace_support_audit.py:293`
- `tests/test_corner_brace_synthetic_lifecycle.py:74`
- `tests/test_corner_brace_tolerant_activation.py:52,117,167,244`
- `tests/test_corner_brace_unresolved_reason.py:15`

以下不是「只做 patch 防呆」，因為同檔還有直接 fixture/舊路徑消費，不能列入上方清單：

- `tests/test_corner_brace_diagnostic_producer.py`
- `tests/test_corner_brace_replay_trace.py`
- `tests/test_corner_brace_visible_support_geometry.py`
- `tests/test_dxf_corner_brace_end_plate_ownership.py`
- `tests/test_dxf_corner_brace_occluded_recognition.py`
- `tests/test_dxf_input.py`
- `tests/test_dxf_review_confirmation.py`

測試支援模組中也有 patch/oracle 引用，需要隨消費者一起清理：

- `tests/corner_brace_diagnostic_comparison.py:51`
- `tests/corner_brace_diagnostic_oracle.py:126,177,227`
- `tests/corner_brace_elevation_fixtures.py:81-83`
