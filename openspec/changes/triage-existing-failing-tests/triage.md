# 判定紀錄：整理既有失敗測試

## 閱讀導航

- **P0 現在必讀**：「起點資料」說明數字從哪裡來；「總表」看每個測試目前的判定。
- **P1 處理某一組時讀**：「各組判定」中該組的小節。
- **P2 需要時再讀**：「使用者決定」。只有「測試過時」的項目和範例資產會記錄在這裡。
- **可先跳過**：Out of Scope（OOS）的 4 項。它們只記錄在這裡，不在本案處理。

## 起點資料（2026-12-14）

- **三個環境的比較**：同一組 13 個測試模組分別在下列三個環境執行。
  - 本機工作目錄：HEAD `a50f0a03`。另有未提交的第四層 DXF 修改，以及兩個 `.bak` 檔。
  - 乾淨的 HEAD 取出目錄：沒有 `tmp/` 資料夾。
  - master `03df9a6b` 取出目錄。
- **三個提交點**：分支內才失敗的 18 個測試，另外在 `d460ce38`、`ef20a1af`、`1120b3c5` 各跑一次（已補上 `tmp/`，排除第 0 組的影響）。
- **結果**：
  - 本機失敗 22 個，乾淨取出目錄失敗 39 個，master 失敗 4 個。
  - 第 0 組的 17 個只在乾淨取出目錄失敗。
  - 第 3 組的 14 個在 `d460ce38` 就已失敗。
  - OOS 的 4 個在 `ef20a1af` 還通過，到 `1120b3c5` 才失敗。
- **判定基準**：以乾淨取出目錄為準。本機差異（未提交的第四層 DXF）另外註明。

## 總表

| 組 | 測試（模組.方法） | 最早失敗 | 判定 |
|---|---|---|---|
| 0 | `test_dxf_waler_loose_line_integration.test_cache_rechecks_independent_source_integration_even_at_same_elevation` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_closed_line_frame_obeys_new_width_gate_but_polyline_keeps_authority` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_duplicate_geometric_rails_with_numerical_tail_are_one_outcome` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_endcaps_are_details_and_do_not_vote` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_exclusion_rebuilds_candidates_and_restoration_never_exposes_inner_walers` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_geometry_cache_policy_invalidates_legacy_but_not_material_changes` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_insert_children_are_not_mistaken_for_top_level_line_cache` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_loose_alternative_cannot_grow_prepared_root_sources_or_envelope` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_material_set_does_not_change_370mm_geometry` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_memory_and_disk_resume_match_without_new_schema` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_open_two_rails_use_shared_envelope_without_inventing_caps` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_pairing_and_axis_ambiguities_never_emit_placeholder_waler` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_single_and_collinear_chain_stay_source_only` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_support_side_finalizes_same_rails_and_strut_endpoints` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_symmetry_winner_owns_six_lines_and_leaves_extra_source_error` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_dxf_waler_loose_line_integration.test_usage_groups_and_other_role_are_isolated` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 0 | `test_support_design_entry_gui.test_review_gui_to_main_handoff_conflict_retry_append_and_replace` | 乾淨取出目錄（無 `tmp/`） | 環境問題（已修） |
| 1 | `test_dxf_bim_block_recognition.test_actual_d4b_characterizes_local_pair_then_imports_whole_section` | master `03df9a6b` 前 | 測試過時（待同意） |
| 1 | `test_dxf_bim_block_recognition.test_b8_rejects_local_160_width_and_uses_300_outer_envelope` | master `03df9a6b` 前 | 測試過時（待同意） |
| 1 | `test_dxf_bim_block_recognition.test_characterization_separates_general_pure_and_connection_outcomes` | master `03df9a6b` 前 | 測試過時（待同意） |
| 1 | `test_waler_forbidden_points.test_invalid_producer_adoption_preserves_all_committed_state` | master `03df9a6b` 前 | 程式錯誤（已修） |
| 3A | `test_dxf_assets.test_sample_dxf_sources_are_an_exact_readable_allowlist` | `d460ce38`（WIP 快照） | 待判定 |
| 3A | `test_dxf_input.test_explicit_saved_and_case_settings_stop_before_inference` | `d460ce38`（WIP 快照） | 待判定 |
| 3A | `test_dxf_input.test_layer_defaults_are_scoped_by_project_code_and_saved_selection_wins` | `d460ce38`（WIP 快照） | 待判定 |
| 3A | `test_dxf_waler_block_line_suppression.test_fourth_asset_without_waler_inserts_keeps_all_existing_results` | `d460ce38`（WIP 快照） | 待判定 |
| 3B | `test_dxf_elevation_editing_gui.test_y1a_keeps_sixteen_braces_and_shared_outline_centerline_elevations` | `d460ce38`（WIP 快照） | 待判定 |
| 3B | `test_dxf_elevation_review_refresh.test_group_edit_refreshes_waler_brace_and_global_issues_and_clears_them` | `d460ce38`（WIP 快照） | 待判定 |
| 3B | `test_dxf_elevation_review_refresh.test_individual_edit_refreshes_selected_detail_and_global_issues` | `d460ce38`（WIP 快照） | 待判定 |
| 3B | `test_support_design_entry_gui.test_main_creates_zone_and_moves_only_selected_member_without_losing_versions` | `d460ce38`（WIP 快照） | 待判定 |
| 3C | `test_double_waler_sources.test_both_child_manual_inputs_capture_and_replay_without_root_collision` | `d460ce38`（WIP 快照） | 待判定 |
| 3C | `test_dxf_waler_block_line_suppression.test_manual_engineering_line_does_not_move_the_original_boundary` | `d460ce38`（WIP 快照） | 待判定 |
| 3C | `test_dxf_waler_loose_line_integration.test_saved_manual_authority_replays_exact_single_source_only` | `d460ce38`（WIP 快照） | 待判定 |
| 3C | `test_dxf_waler_split_lifecycle.test_failed_replay_retains_intent_and_hides_failed_parent_until_safe_cancel` | `d460ce38`（WIP 快照） | 待判定 |
| 3C | `test_waler_group_projection.test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` | `d460ce38`（WIP 快照） | 待判定 |
| 3D | `test_dxf_input.test_error_column_uses_red_cross_and_label_without_status_ring` | `d460ce38`（WIP 快照） | 待判定 |
| OOS | `test_dxf_bim_block_recognition.test_recognized_brace_with_one_waler_keeps_axis_but_no_partial_connection` | `ef20a1af`..`1120b3c5` 之間 | 待判定 |
| OOS | `test_dxf_bim_block_recognition.test_waler_context_does_not_choose_or_extend_brace_geometry` | `ef20a1af`..`1120b3c5` 之間 | 待判定 |
| OOS | `test_dxf_input.test_corner_brace_pair_uses_original_axis_member_intersections` | `ef20a1af`..`1120b3c5` 之間 | 待判定 |
| OOS | `test_dxf_input.test_numerically_equal_waler_relations_block_connection` | `ef20a1af`..`1120b3c5` 之間 | 待判定 |

判定值：`環境問題`、`測試過時`、`程式錯誤`、`另案處理`、`待判定`。

## 各組判定

### 第 0 組：測試依賴 `tmp/` 已存在（17 個，環境問題，已修）

- **錯誤**：`FileNotFoundError: ...\tmp\tmpXXXX`。原因是 `tempfile.TemporaryDirectory(dir=...)` 不會自動建立上層資料夾，而 `tmp/` 已列入 `.gitignore`，乾淨取出目錄裡沒有這個資料夾。
- **依據**：spec「測試必須能在乾淨取出目錄執行」。
- **修法**：在 4 個測試檔中加入 `_project_tmp_dir()`，以專案根目錄為基準建立並回傳 `tmp/`。暫存位置不變，assertion 不變。修改的檔案：
  - `test_dxf_waler_loose_line_integration.py`
  - `test_support_design_entry_gui.py`
  - `test_support_design_integration.py`
  - `test_support_design_roundtrip.py`
  - 其他引用 `tmp` 的測試都已自行建立資料夾，未修改。
- **驗證**：
  - 在沒有 `tmp/` 的乾淨 HEAD 取出目錄執行上述 4 個模組，共 58 個測試。FileNotFoundError 全部消失。
  - 剩下 2 個失敗分屬 3B（`test_main_creates_zone…`）和 3C（`test_saved_manual_authority…`）。
  - `git status` 只顯示修改的 4 個測試檔，沒有新增檔案。

### 第 1 組：master 前就失敗（4 個）

#### 1-a Y05 BIM 圍令編號（3 個，測試過時，待使用者同意）

- **測試**：
  - `test_characterization_separates_general_pure_and_connection_outcomes`：DE9 預期接 `("W14","W13")`。
  - `test_b8_rejects_local_160_width_and_uses_300_outer_envelope`：DD9 預期接 `("W14","W13")`。
  - `test_actual_d4b_characterizes_local_pair_then_imports_whole_section`：D4B 預期接 `{"W7","W15"}`。
- **錯誤**：實際分別是 `("W12","W11")`、`("W12","W11")`、`{"W7","W13"}`。座標相關的 assertion 全部通過。
- **調查**：
  - 預期值寫於 `4d5e7220`（09-28）與 `a9636deb`（09-30）。
  - Y05 範例 DXF 從 09-28 至今是同一個 blob（`4363cb8f`），沒有改過。
  - 用同一份 DXF，逐一在 `a9636deb`、`109977e0`、`b6a954d5`、`32ad37ac`、`c95d333d`、`b8ad4f95`、`25cfa7cd` 的程式上執行。
  - 前 6 個提交：16 支圍令，DE9→W14/W13，D4B→W15/W7。
  - `25cfa7cd`（11-16）起：14 支圍令。來源 `C72`（圍令層單一 LINE，(56400,−9800)→(39000,−9800)）與 `CA2`（圍令層單一 LINE，(22039,−23900)→(−22351,−23900)）不再成為圍令，後面的編號因此往前移 2 號。
  - 對照來源 handle，實際連接的是同一批圍令：
    - DE9／DD9 連到 `163D`（x=−37000 直向）與 `E65`（y=−23200 左段）。
    - D4B 連到 `C86`（W7）與 `1647`（y=−23200 右段）。
  - 斜撐軸線端點 (−37000, −20769)／(−34569, −23200) 確實落在這兩支圍令上。
- **依據**：
  - 單一 LINE 不形成圍令、只保留為來源錯誤，是刻意的規則。見 `tests/test_dxf_source_exclusion_fixture_regression.py` 註解：「The saved-state protected single LINE subjects C72 / CA2 now remain source errors without W* numbers」。
  - `test_dxf_waler_loose_line_integration.test_single_and_collinear_chain_stay_source_only` 也鎖定同一規則。
- **擬修**：
  - 預期編號改為 `("W12","W11")` 與 `{"W7","W13"}`。
  - 另外新增 assertion：確認對應圍令的來源 handle 是 `163D`／`E65`／`1647`／`C86`。這會讓檢查更嚴格，以後編號再變時能分辨是編號改了、還是連到別支圍令。
- **使用者同意**：（待補）

#### 1-b 禁接點錯誤訊息（1 個，程式錯誤，已修）

- **測試**：`test_waler_forbidden_points.test_invalid_producer_adoption_preserves_all_committed_state`，7 個 subTest。
- **錯誤**：非法禁接點仍然被拒絕，也沒有寫入任何成果。但錯誤訊息是較籠統的「分區圍令成果與本次完整參與集合不一致」，沒有指出是哪支圍令、哪個禁接點。
- **依據**：主 spec `openspec/specs/global-waler-result-adoption/spec.md` 的 Scenario「非法來源仍在正式提交前拒絕」要求：「錯誤 SHALL 可辨識圍令與禁接點欄位」。原因是 `25cfa7cd` 在 `validate_waler_scope_result` 新增的參與集合檢查比禁接點檢查早執行。這個問題在 `2026-11-26-add-manual-double-waler-settings` 的 verification-report 已有紀錄，但當時沒有修。
- **修法**：在 `bracing_optimizer/application/waler_solve_scope.py` 的 `validate_waler_scope_result` 中，先對每筆結果呼叫既有的 `validate_waler_forbidden_points`，再做集合檢查。接受與拒絕的條件不變，只是讓錯誤訊息恢復到能指出出錯欄位。
- **驗證**：
  - `tests.test_waler_forbidden_points` 17 個測試全部通過。
  - 與圍令、Solver 相關的 32 個模組只剩已知的 3C 失敗（`test_waler_group_projection`）。

（其他組處理時補上。每筆紀錄包括：錯誤內容、依據、擬修方式；屬於「測試過時」的，另外記錄使用者同意。）

## 使用者決定

| 日期 | 項目 | 決定 |
|---|---|---|
| 2026-12-14 | 本案範圍 | 第 0、1、3 組共 35 個納入；OOS 4 個留給後續「角撐成對圖塊」與「圍令判斷不明確時的提示文字」案 |
