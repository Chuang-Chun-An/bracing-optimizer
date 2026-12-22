# Implementation Verification：unify-corner-brace-recognition-across-review-lifecycle

## 閱讀導航

- **P0 現在必讀**：「結論」與「未決／限制」。
- **實作前閱讀**：不適用（本檔為完成後驗收）。
- **需要時再讀**：「Requirement 對照」逐表；各證據原始資料見 [tasks.md](tasks.md) 各項證據及 [apply-log.md](apply-log.md)。

驗收日期 2026-12-14，程式基準 `3a417469`（6.3／6.4 後）。驗證者：Claude，依 tasks 6.5。

## 結論

| 面向 | 狀態 |
|---|---|
| 完整度 | tasks 29/30 完成（6.6 交接為本報告之後的最後一步，不影響實作）；7 份 delta spec 全部 Requirement 有實作與測試對應 |
| 正確性 | 最終完整回歸 311 模組 4599 tests；與 HEAD `ef20a1af` 基線比，只多使用者決定另開 change 的 4 項 |
| 一致性 | design D1–D6 遵循；6.1 決策已補入 D6；長期文件已同步（6.4） |
| Strict validation | `openspec validate --strict` 通過 |

**Stop Gate C（B 退役）判定：通過。** 依據：(1) `tests/test_corner_brace_legacy_retirement.py` AST 清查正式程式 0 個舊函式 caller，全入口（Workflow fresh／cached／disk Resume、排除／還原、direct `convert()`、repair）在舊 recognizer／legacy refinement／`build_corner_brace_body_hypotheses`／`_terminal_plates` 呼叫即失敗下皆成功；(2) 正式 route 只剩 canonical／具名 unresolved（Importer 排除 owner 的 legacy 紀錄不經辨識）；(3) reader 只解碼／唯一對應，不生成舊幾何（`_refine_corner_brace_axis_intersections` 遇無 Body evidence 候選即 AssertionError）；(4) 完整回歸與本驗證通過。

## Requirement 對照

### dxf-corner-brace-canonical-finite-support-core

| Requirement | 實作 | 測試／證據 |
|---|---|---|
| R1 同 scope proof、限當次 root | `corner_brace_activation.py` `_stage_source_candidates`、`corner_brace_scope.py` | `test_corner_brace_route_activation`、`test_corner_brace_normalization_scope`、`test_corner_brace_source_models` |
| R2 exact 聯集／近似完整覆蓋 | `corner_brace_visible_support.py`、`corner_brace_tolerant_support.py` | `test_corner_brace_visible_support_geometry`、`test_corner_brace_tolerant_activation`、`test_corner_brace_support_audit` |
| R8 全正式入口共用核心 | `candidates()` 一律經統一核心；`importer.py` `_convert_with_standalone_operation` | `test_corner_brace_legacy_retirement`、`test_corner_brace_bypass_retirement`、`test_corner_brace_standalone_handoff` |
| R9 來源遷移逐項驗收 | Gate A 證據（CB1 24 線、Y05 第一層 65 支） | tasks 2.x／3.1 證據；`test_corner_brace_ownership_comparison`、`test_corner_brace_canonical_core` |
| R10 生命週期不改工程答案 | `review_workflow.py`、`member_elevations.py` | 5.4 Y1A 52 支逐身分、5.5 矩陣、6.1 產品 dispatch 矩陣；`test_corner_brace_synthetic_lifecycle`、`test_dxf_initial_design_settings`（含無 Body 高程紀錄 Resume） |

### dxf-corner-brace-normalization-scope-proof

| Requirement | 實作 | 測試 |
|---|---|---|
| R1 可追溯、限當次 operation | `corner_brace_scope.py`、`corner_brace_replay_trace.py` | `test_corner_brace_normalization_scope`、`test_corner_brace_replay_trace` |
| R2 layer／style／visibility 繼承 | `importer.py` leaf scope | `test_corner_brace_normalization_scope`、`test_corner_brace_scope_assessment` |
| R3 leaf lineage／transform／Z | `importer.py`、`corner_brace_assembly.py` | `test_corner_brace_actual_assembly_input`、`test_corner_brace_synthetic_lifecycle` |
| R4 高程與人工 authority | `review_workflow._corner_brace_scope_context` | `test_corner_brace_normalization_scope`（含收窄到觸及 root 三案） |
| R5 具名結果非舊算法 | `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED`／`AUTHORITY_UNRESOLVED` | `test_corner_brace_route_activation`、`test_corner_brace_support_audit` |
| R6 入口統一、持久邊界 | 同 core R8 | `test_corner_brace_legacy_retirement`、`test_corner_brace_stage_E_state` |

### dxf-corner-brace-visible-finite-support

| Requirement | 實作 | 測試 |
|---|---|---|
| R1 表示不變性 | `corner_brace_visible_support.py` | `test_corner_brace_visible_support_geometry` |
| R2 exact／嚴格近似 | `corner_brace_tolerant_support.py` | `test_corner_brace_tolerant_activation` |
| R6 physical identity 與人工 authority | `corner_brace_replay_trace.py`、`source_exclusion.py` | `test_corner_brace_replay_trace`、`test_corner_brace_elevation_restore` |
| R7 diagnostics／ambiguity | `corner_brace_body_disposition.py` | `test_corner_brace_diagnostic_producer`、`test_corner_brace_canonical_diagnostics`、`test_dxf_corner_brace_occluded_recognition` |
| R9 原始事實保全、automatic 重算 | `review_workflow.py` | `test_corner_brace_stage_E_state`、`test_corner_brace_elevation_restore` |

### dxf-corner-brace-body-group-selection

| Requirement | 實作 | 測試 |
|---|---|---|
| G1 分組保留權限、證明本體邊界 | `corner_brace_body_selection.py` | `test_corner_brace_body_group_selection`、`test_corner_brace_body_selection_activation`、`test_corner_brace_pure_body_units` |
| G4 落選事實保留、不衍生假阻擋 | `corner_brace_body_disposition.py` | `test_corner_brace_body_selection_activation`、`test_corner_brace_canonical_diagnostics` |
| G5 工程身分逐筆驗收 | — | 5.4 Y1A 52 支 18 欄、5.5 矩陣、`test_corner_brace_design_owner` |

### dxf-corner-brace-block-body-template

| Requirement | 實作 | 測試 |
|---|---|---|
| T1 同操作內相同圖塊 | `corner_brace_block_body_templates.py` | `test_corner_brace_template_qualification`、`test_corner_brace_template_independence` |
| T5 當地檢查、單次完整 fallback | 同上 | `test_corner_brace_block_template_activation`、`test_corner_brace_independent_template_activation` |
| T7 幾何差異與效能分開驗收 | — | `test_corner_brace_template_acceptance`、`test_corner_brace_block_template_y05`；5.2 kernel calls、6.3 效能實況 |

### dxf-corner-brace-repair-tool

| Requirement | 實作 | 測試 |
|---|---|---|
| 修補決策可追溯且安全重播（含 2026-12-13 preferred ID 新 ID 套用、unresolved 修補來源已自動辨識） | `source_exclusion.replay_manual_overrides`、`corner_brace_repair._unresolved_subject_key` | `test_dxf_corner_brace_repair`（`test_unresolved_replay_commits_under_free_id_when_preferred_id_is_taken`、`test_unresolved_repair_replays_when_source_is_now_auto_recognized`）、`test_dxf_source_exclusion_fixture_regression`（Y05 三項）、`test_corner_brace_replay_trace`、`test_corner_brace_template_replay` |

### dxf-review-initial-design-settings

| Requirement | 實作 | 測試 |
|---|---|---|
| 可靠未採用 Waler catalogue 候選取得初次一般設定 | `initial_design_settings.py` | `test_waler_candidate_initial_design`（六個 Scenario 各有對應測試） |

## 一致性檢查發現與處理

- **已修正**：repair delta 的 S14 Scenario 原以顯示編號 CB66～CB70 及 `W13` 描述；`W13` 與 HEAD 前測試（`W11`）原本就不一致，且統一核心下顯示編號重排。已改以修補來源 handle 及 source identity 描述，顯示編號只供呈現。
- **保留（不影響）**：core R8、scope R6、visible R7 部分 Scenario 標題沿用歷史名稱（如「Proved與fallback均仍legacy」），但內文已規定不得呼叫舊算法，與實作一致；不更名以保留追溯。

## 未決／限制

- 依使用者 2026-12-13 決定另開 change，本案保留失敗：`test_corner_brace_pair_uses_original_axis_member_intersections`（成對 INSERT critical）、`test_numerically_equal_waler_relations_block_connection` 及 `test_dxf_bim_block_recognition` 兩項（具體 Waler／BRACE_ONE_END 訊息被通用 unresolved 取代）。
- HEAD 既存失敗（非本案）：test_dxf_input 3 項、dxf_assets（`.dxf.bak`）、bim_block 3 項、Waler 相關多模組、elevation GUI 2 模組、support design entry、loose-line saved manual authority。
- 既有限制：Y1A 清除設計分區高程再恢復，正式角撐 52→28（HEAD 同），待另開 change。
- 效能：calls 相同的素材中位數慢 15–23%，未 profiling；未做 Y05 指紋加速（6.3 報告）。
- 5.5 列明的既有缺陷（排除採用路徑跳過衍生投影、設計模式改檔恢復）、設計分區 v2 × 人工修補，均已決定另開 change。
- 不自動 sync／archive；main spec `dxf-corner-brace-normalization-scope-proof` Purpose 的「保守整root fallback」敘述於 sync 時更新。
