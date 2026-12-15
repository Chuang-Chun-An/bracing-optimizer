# 已知失敗與停用的測試

本清單列出目前已知會失敗或被跳過的測試，以及各自的原因與負責的後續案。
- **用途**：在乾淨取出目錄跑全套測試時，若出現不在本清單上的失敗，就視為新的退化。
- **維護方式**：修好的項目要移出清單，並註明解決的提交。
- **建立**：2026-12-14，`triage-existing-failing-tests` 案。
- **判定證據**：見該案的 `triage.md`。

## 1. 會失敗的測試

### 1.1 角撐統一核心切換後的行為差異（已全部解決）

原本 4 個在 `ef20a1af` 還通過，到 `1120b3c5` 才失敗：
- `test_dxf_input.DXFInputRecognitionTests.test_corner_brace_pair_uses_original_axis_member_intersections`：由 `fix-corner-brace-pair-insert-source-models` 案（`fb660427`）解決。
- `test_dxf_bim_block_recognition` 的 `test_recognized_brace_with_one_waler_keeps_axis_but_no_partial_connection`、`test_waler_context_does_not_choose_or_extend_brace_geometry`，以及 `test_dxf_input.DXFInputRecognitionTests.test_numerically_equal_waler_relations_block_connection`：由 `preserve-waler-connection-ambiguity-messages` 案（`e7430455`）解決。

### 1.2 重開審查時人工修改與暫存成果的保存（後續新案，2026-12-14 使用者決定另開）

| 測試 | 判定 | 原因摘要 |
|---|---|---|
| `test_dxf_elevation_review_refresh.ElevationReviewRefreshGuiTests.test_group_edit_refreshes_waler_brace_and_global_issues_and_clears_them` | 失敗 | 用已保存狀態加記憶體成果重開審查時，角撐 cache guard 不一致，成果被丟棄，畫面沒有構件 |
| `test_dxf_elevation_review_refresh.ElevationReviewRefreshGuiTests.test_individual_edit_refreshes_selected_detail_and_global_issues` | 失敗 | 同上 |
| `test_dxf_waler_loose_line_integration.LooseLineImporterTests.test_saved_manual_authority_replays_exact_single_source_only` | 失敗 | 只設舊欄位的人工權威無法重播；改用新欄位後，含不存在來源 handle 的人工輸入仍被接受 |
| `test_dxf_waler_split_lifecycle.WalerSplitLifecycleTests.test_failed_replay_retains_intent_and_hides_failed_parent_until_safe_cancel` | 失敗 | 重開後人工 CAD 支撐修改沒有重播，原本應失敗的切割仍是 active |
| `test_dxf_waler_block_line_suppression.BlockLineWorkflowTests.test_manual_engineering_line_does_not_move_the_original_boundary` | 失敗 | 人工工程線移動了原本的邊界；疑與人工輸入重播同一根因，尚未細查 |
| `test_waler_group_projection.WalerGroupProjectionTests.test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` | 失敗 | 人工分組投影出現阻擋錯誤；疑與人工輸入重播同一根因，尚未細查 |
| `test_dxf_waler_block_line_suppression.ExistingFirstFloorSourceRegressionTests.test_fourth_asset_without_waler_inserts_keeps_all_existing_results` | 失敗 | y29 第一層在 `SourceProtection(unresolved=True)` 下的角撐結果與一般匯入不同（與是否加入 `ES-壓樑` 無關） |

### 1.3 偶發失敗

| 測試 | 判定 | 原因摘要 |
|---|---|---|
| `test_dxf_recognition_progress_gui.RecognitionDialogTests.test_worker_queue_stage_elapsed_and_action_guards` | 偶發 | 與其他測試平行執行時偶發失敗，單獨執行通過；屬於計時相關的 GUI 測試 |
| `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_displayable_preview_matrix` | 偶發 | 2026-12-14 全套平行執行時前景視窗不符而失敗，單獨執行通過；屬於視窗焦點相關的 GUI 測試 |
| `test_support_jack_settings_gui.SupportJackSettingsGuiTests.test_changed_replaced_or_missing_row_rejects_stale_draft` | 偶發 | 2026-12-14 全套平行執行時找不到「資料已變更」提示而失敗，單獨執行通過；屬於計時相關的 GUI 測試 |
| `test_member_design_preview_gui.MemberDesignPreviewTests.test_y1a_real_source_outlines_labels_hits_and_unset_values` | 偶發 | 2026-12-14 全套平行執行時 Y1A 辨識在等待時限內未完成而失敗，單獨執行整個模組通過；屬於計時相關的 GUI 測試 |
| `test_member_design_preview_gui.MemberDesignPreviewTests.test_y1a_first_recognition_displays_candidates_and_picks_endpoints` | 偶發 | 2026-12-15 `tools.verify` 全套平行執行時失敗，單獨重跑通過；屬於計時相關的 GUI 測試。使用者 2026-12-15 決定列為偶發 |
| `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_formal_direction_key_and_idle_preserve_original_keyboard_focus` | 偶發 | 2026-12-15 `tools.verify` 全套平行執行時失敗，單獨重跑通過；屬於視窗焦點相關的 GUI 測試。使用者 2026-12-15 決定列為偶發 |
| `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_not_created_preview_matrix` | 偶發 | 2026-12-15 `tools.verify` 全套平行執行時失敗，單獨重跑通過；屬於視窗焦點相關的 GUI 測試。使用者 2026-12-15 決定列為偶發 |
| `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_iconified_preview_matrix` | 偶發 | 2026-12-14 `tools.verify` 全套平行執行（中斷前）時失敗；同模組單獨執行 80 項全部通過；屬於視窗焦點相關的 GUI 測試。使用者 2026-12-15 決定列為偶發 |
| `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_withdrawn_preview_matrix` | 偶發 | 2026-12-14 `tools.verify` 全套平行執行（中斷前）時失敗；同模組單獨執行 80 項全部通過；屬於視窗焦點相關的 GUI 測試。使用者 2026-12-15 決定列為偶發 |
| `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_background_callbacks_respect_other_and_subsequently_changed_focus` | 偶發 | 2026-12-15 `tools.verify` 全套平行執行（speed-up-corner-brace-hot-paths，HEAD 0693d074）時失敗，單獨重跑通過，單獨執行整個測試類別 3 次也通過；測試圖檔沒有角撐；屬於視窗焦點相關的 GUI 測試。使用者 2026-12-15 決定列為偶發 |

### 1.4 範例清單測試

| 測試 | 判定 | 原因摘要 |
|---|---|---|
| `test_dxf_assets.DXFAssetTests.test_sample_dxf_sources_are_an_exact_readable_allowlist` | 失敗 | 已提交的 `assets/sample_dxf/第四層支撐平面圖.dxf` 不在發行素材清單；使用者 2026-12-14 決定暫列已知、之後再決定其去留。另外，本機未追蹤的 `.bak` 檔也會讓本機工作目錄失敗 |

## 2. 因資產移除而跳過的測試

`Y29_test.dxf` 已依使用者 2026-12-14 決定移出正式素材（`release-package-assets` 改為四份）。仍引用它的測試會以「Y29 資產不存在」為由跳過，共 43 個（2026-12-14 以 `-v` 實測）：

| 模組 | 跳過數 |
|---|---:|
| `test_dxf_waler_contact_face_recognition` | 16 |
| `test_double_support` | 9 |
| `test_dxf_corner_brace_occluded_recognition` | 7 |
| `test_dxf_waler_topology_recovery` | 3 |
| `test_dxf_bim_block_recognition` | 2 |
| `test_dxf_input` | 2 |
| `test_dxf_review_workflow` | 2 |
| `test_dxf_bim_joist_recognition` | 1 |
| `test_dxf_source_exclusion` | 1 |

`test_dxf_waler_contact_face_recognition` 的 16 個中，15 個是 `Y29WalerOverlapRegressionTests`，1 個是需要 Y05／Y29／Y1A 三份素材的 `WalerWidthFixtureCharacterizationTests`（原本列為「其他（多資產 fixture）」，2026-12-15 以實際執行結果確認歸屬）。

部分規格仍以 `Y29_test.dxf` 作為回歸 fixture，例如 `brace-axis-waler-extension` 的「Y29 重疊 Waler 端點必須維持未解析」。資產移除後，這些條款目前無法用真實圖檔驗證。是否改用其他圖檔驗證，留待後續決定。

## 3. 其他既有的跳過

以下 11 個跳過與 `Y29_test.dxf` 移除無關，在 2026-12-14 乾淨取出目錄全套執行時觀察到，原因都早於本清單建立。尚未指定負責的後續案。

| 模組 | 跳過數 | 原因 |
|---|---:|---|
| `test_corner_brace_canonical_diagnostics` | 5 | `FullCanonicalDiagnosticOracleTests` 以 `@unittest.skip` 停用：已由 Y05 正式 76-root 基準取代（自 `d460ce38`） |
| `test_dxf_source_exclusion_fixture_regression` | 5 | 讀 repository 根目錄未追蹤的 `project_cases/`；乾淨取出目錄沒有它（已追蹤的副本在 `assets/project_cases/`）。Y29 類別另需 `Y29_test.dxf` |
| `test_dxf_saveas_minimal_repro` | 1 | 缺少完整匯出 DXF fixture |
