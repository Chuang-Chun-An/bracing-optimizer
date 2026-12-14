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
| 3A | `test_dxf_assets.test_sample_dxf_sources_are_an_exact_readable_allowlist` | `d460ce38`（WIP 快照） | 待使用者決定（範例資產） |
| 3A | `test_dxf_input.test_explicit_saved_and_case_settings_stop_before_inference` | `d460ce38`（WIP 快照） | 待使用者決定（圖層對照） |
| 3A | `test_dxf_input.test_layer_defaults_are_scoped_by_project_code_and_saved_selection_wins` | `d460ce38`（WIP 快照） | 待使用者決定（圖層對照） |
| 3A | `test_dxf_waler_block_line_suppression.test_fourth_asset_without_waler_inserts_keeps_all_existing_results` | `d460ce38`（WIP 快照） | 待使用者決定（圖層對照） |
| 3B | `test_dxf_elevation_editing_gui.test_y1a_keeps_sixteen_braces_and_shared_outline_centerline_elevations` | `d460ce38`（WIP 快照） | 測試過時（待同意） |
| 3B | `test_dxf_elevation_review_refresh.test_group_edit_refreshes_waler_brace_and_global_issues_and_clears_them` | `d460ce38`（WIP 快照） | 程式錯誤（待決定處理方式） |
| 3B | `test_dxf_elevation_review_refresh.test_individual_edit_refreshes_selected_detail_and_global_issues` | `d460ce38`（WIP 快照） | 程式錯誤（待決定處理方式） |
| 3B | `test_support_design_entry_gui.test_main_creates_zone_and_moves_only_selected_member_without_losing_versions` | `d460ce38`（WIP 快照） | 測試過時（待同意） |
| 3C | `test_double_waler_sources.test_both_child_manual_inputs_capture_and_replay_without_root_collision` | `d460ce38`（WIP 快照） | 測試過時（待同意） |
| 3C | `test_dxf_waler_block_line_suppression.test_manual_engineering_line_does_not_move_the_original_boundary` | `d460ce38`（WIP 快照） | 待判定（疑同 3C 根因） |
| 3C | `test_dxf_waler_loose_line_integration.test_saved_manual_authority_replays_exact_single_source_only` | `d460ce38`（WIP 快照） | 程式錯誤（待決定處理方式） |
| 3C | `test_dxf_waler_split_lifecycle.test_failed_replay_retains_intent_and_hides_failed_parent_until_safe_cancel` | `d460ce38`（WIP 快照） | 程式錯誤（待決定處理方式） |
| 3C | `test_waler_group_projection.test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` | `d460ce38`（WIP 快照） | 待判定（疑同 3C 根因） |
| 3D | `test_dxf_input.test_error_column_uses_red_cross_and_label_without_status_ring` | `d460ce38`（WIP 快照） | 測試過時（待同意） |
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

### 第 3A 組：範例 DXF 與圖層預設（4 個，待使用者決定）

- WIP 快照 `d460ce38` 同時改了範例圖檔與 `dxf_import/importer.py` 的案例圖層對照：
  - 刪除 `Y29_test.dxf`。
  - 修改 `y29第一層.dxf`、`第四層支撐平面圖.dxf`、`Y05第三層支撐平面圖.dxf`。
  - `Y29_FIRST_FLOOR_LAYER_MAPPING` 刪除 `ES-壓樑`→托梁；`ES-圍令H400x400`／`H350x350` 改為 `第一層圍令`→第一層、`第二層圍令`→第二層；`ES-圍令背填` 從輔助線改為連續壁；新增 `ES-DW`→輔助線。
  - `Y05_THIRD_FLOOR_LAYER_MAPPING` 的 `S-BEAM` 從角撐改為連續壁。
  - 移除 y29 案號對照。
- 已提交的 `y29第一層.dxf` 實際圖層：
  - 有 `ES-壓樑`（32 個圖元）、`ES-圍令RC`（15 個，未對照）。
  - 只有 `SE-DW`，沒有 `ES-DW`。
- `test_fourth_asset_without_waler_inserts…`（實際讀的是 y29 第一層）因對照中的 `ES-DW` 不存在於圖中而報錯「DXF 中沒有圖層：ES-DW」。審查畫面會先過濾掉圖中不存在的圖層，所以畫面不受影響，但對照與圖檔名稱不一致。
- `Y29_test.dxf` 刪除後，共有 43 個測試以「Y29 資產不存在」為由跳過（先前口頭報告的 47 誤把 5 個「Superseded」跳過算進去，已更正），不會報錯，也不會被執行。（2026-12-14 以 `-v` 實測 11 個模組的 skip 原因。）

### 第 3B 組（4 個）

- **`test_dxf_elevation_review_refresh` 2 個：程式錯誤。**
  - 用同一份來源、已保存的審查狀態與記憶體成果重開審查時，`DXFReviewWorkflow._valid_initial_world_result` 因角撐 cache guard 不一致而丟棄成果，審查畫面因此沒有構件。
  - 實測發現兩處不一致：
    1. 同一 workflow 辨識後立即重算的 guard，已經和成果上記錄的 guard 不同（記錄的值過期）。
    2. 重開時 `_saved_elevation_independent_subjects` 的身分格式不同：新辨識是 `brace:CDA17|CDA1E`，重開後是 `brace:CDA17`。
  - 影響：暫停後繼續審查（記憶體續作）時，可能無法沿用成果。
- **`test_support_design_entry_gui.test_main_creates_zone…`：測試過時（待同意）。**
  - WIP 快照把分區編輯左側清單由「未加入本區」改為「未分區」，只列出尚未分區的構件。
  - 已在其他分區的 S1 因此不再出現在左側，無法直接搬到新分區。
  - 沒有 spec 規範這個清單。
- **`test_dxf_elevation_editing_gui.test_y1a_keeps_sixteen…`：測試過時（待同意）。**
  - catalogue-only 來源共 84 個：`brace` 32 個（與測試預期相同），另外新增 `corner_brace` 52 個。這是角撐統一生命週期讓角撐來源進入來源 catalogue 的結果。
  - 擬修：改為分別檢查 brace=32、corner_brace=52。這比原本更嚴格。

### 第 3C 組（5 個）

- **`test_double_waler_sources.test_both_child…`：測試過時（待同意）。**
  - 測試用 `asdict()` 序列化人工輸入，再用 `manual_override_from_mapping` 讀回。WIP 快照新增的 `source_engineering_line_adopted` 對圍令採嚴格檢查，值為 `None` 時拒絕讀回。
  - 正式保存流程使用的是 `manual_override_to_mapping`，它會省略 `None`。
  - 擬修：測試改用正式序列化函式；assertion 不變。已用暫存副本驗證可以通過。
- **`test_dxf_waler_loose_line_integration.test_saved_manual_authority…`：程式錯誤（待決定）。**
  - 測試只設定舊欄位 `waler_engineering_line_formalized=True`，沒有轉成新欄位，所以無法重播（0 支圍令）。
  - 改用新欄位後，又出現另一個問題：來源 handle 多了一個不存在的 `FFFF` 時，人工輸入仍被接受，圍令的來源記錄成 `('32','FFFF')`。
  - 這違反「只重播完全相同的來源」規則。
- **`test_dxf_waler_split_lifecycle.test_failed_replay…`：程式錯誤（待決定）。**
  - 人工把 S1 拉成斜線，使它與 W1 的交點落在切割點 4000 旁 150 mm 處（小於 300 mm 接頭淨距）。
  - 存檔後重開，S1 被還原成原本位置 (0,0)→(10000,0)：人工 CAD 修改沒有重播，切割因此仍是 active。
  - 未重開時，同一個 session 也沒有把該切割標成需要檢視。
- **`test_dxf_waler_block_line_suppression.test_manual_engineering_line…`、`test_waler_group_projection.test_other_rows…`：尚未細查。** 錯誤分別為「人工工程線移動了原本的邊界」與「投影時出現阻擋錯誤」，疑似與上面的人工輸入重播是同一個根因。

### 第 3D 組（1 個，測試過時，待同意）

- `test_error_column_uses_red_cross…`：WIP 快照把預覽的問題等級來源由 `problem_records` 改為審查項目的 `presentation_category`，並新增 `pending` 等級。
- 測試只提供 `problem_records`，所以柱被畫成綠色。
- 擬修：測試補上一筆 `presentation_category="error"` 的審查項目；紅色 assertion 不變。

（其他組處理時補上。每筆紀錄包括：錯誤內容、依據、擬修方式；屬於「測試過時」的，另外記錄使用者同意。）

## 使用者決定

| 日期 | 項目 | 決定 |
|---|---|---|
| 2026-12-14 | 本案範圍 | 第 0、1、3 組共 35 個納入；OOS 4 個留給後續「角撐成對圖塊」與「圍令判斷不明確時的提示文字」案 |
| 2026-12-14 | 1-a Y05 圍令編號 | 同意：更新為新編號，並加上實體圍令來源 handle 檢查 |
| 2026-12-14 | 3B Y1A catalogue-only 來源數 | 同意：改為分別檢查 brace=32、corner_brace=52 |
| 2026-12-14 | 3B 分區編輯左側清單 | 同意：左側只列未分區是刻意的行為，測試照新流程更新 |
| 2026-12-14 | 3C 雙圍令材料序列化、3D 錯誤欄顏色 | 同意：測試改用正式序列化函式／補上審查狀態，assertion 不變 |
| 2026-12-14 | 3A `Y29_test.dxf` | 確定不要這個檔案：範例清單接受移除；因此跳過的測試列入已知清單 |
| 2026-12-14 | 3A y29 第一層圖層對照 | 改對照配合圖檔：`ES-DW` 改為 `SE-DW`→輔助線，補回 `ES-壓樑`→托梁；快照其他改動保留，測試照新對照更新 |
| 2026-12-14 | 3B 審查重開成果遺失、3C 人工輸入重播錯誤 | 另開新案處理；本案列入 `docs/KNOWN_FAILING_TESTS.md` |
| 2026-12-14 | 3A `Y29_test.dxf` 與發行規格衝突 | 確定移除，並一起修改規格：`release-package-assets` 改為四份素材，`SupportSolver.spec` 不再複製 `Y29_test.dxf` |
| 2026-12-14 | Y05 第三層 `S-BEAM` 預設 | 改回規格的角撐（快照改成連續壁是錯的） |
| 2026-12-14 | Y05 第三層 `S-BEAM`（第二次確認） | 改回角撐後，`test_waler_pair_current_y05` 3 個與 `test_double_waler_y05` 1 個失敗，因為它們的基準建立在 S-BEAM＝連續壁。告知後，使用者仍決定改回角撐；這 4 個測試列入已知清單，由後續案重建基準 |

## 處理結果摘要（2026-12-14）

- **已修或已更新**（通過）：
  - 第 0 組 17 個；
  - 1-a 3 個、1-b 1 個；
  - 3A 的圖層預設 2 個；
  - 3B 的 Y1A、分區編輯 2 個；
  - 3C 的雙圍令序列化 1 個；
  - 3D 1 個；
  - Y05 第三層預設測試改為角撐 1 個。
- **`Y29_test.dxf` 移出**：範例清單、`SupportSolver.spec` 與 `release-package-assets` delta 一起修改。在乾淨取出目錄，`test_dxf_assets` 預期會通過；本機因 `.bak` 檔仍會失敗。
- **列入 `docs/KNOWN_FAILING_TESTS.md`**：
  - 審查重開與人工輸入重播 7 個，含第四層測試；
  - OOS 4 個；
  - 偶發 1 個；
  - 範例清單 1 個（第四層圖檔）；
  - 跳過 43 個。

### 全套回歸（task 7.2）發現的補充事項

- 在乾淨取出目錄跑 313 個模組、4618 個測試。另有 7 個不在清單上的失敗：
  - **`test_optimize_waler.test_raw_y05_y29_waler_lengths_resolve_with_canonical_tail`：環境問題（已修）。** 測試讀取 git 忽略的根目錄 `project_cases/`。改讀已追蹤的 `assets/project_cases/` 發行副本後通過；assertion 不變。兩份 `project.json` 的雜湊不同，但所有 assertion 都通過。
  - **6 個角撐 Y05 第三層測試**（`test_corner_brace_canonical_diagnostics` 4 個、`test_corner_brace_block_template_y05` 2 個）：S-BEAM 改回角撐後，roots 由 76 變為 151，與 `dxf-corner-brace-body-group-selection` 等規格的正式 76-root 基準衝突。
- `test_dxf_assets` 在乾淨取出目錄仍失敗，原因是已提交的 `第四層支撐平面圖.dxf` 不在發行清單。

| 日期 | 項目 | 決定 |
|---|---|---|
| 2026-12-14 | Y05 第三層 `S-BEAM`（第三次確認，兩份規格衝突） | 採連續壁：發行規格改為 S-BEAM＝連續壁，與角撐正式 76-root 基準及 Y05 圍令配對基準一致；先前列入清單的 4 個 Y05 測試移出 |
| 2026-12-14 | `第四層支撐平面圖.dxf` 不在發行清單 | 暫列已知清單，之後再決定 |

