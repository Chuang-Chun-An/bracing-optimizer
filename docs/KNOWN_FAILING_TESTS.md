# 已知失敗與停用的測試

本清單列出目前已知會失敗或被跳過的測試，以及各自的原因與負責的後續案。
- **用途**：在乾淨取出目錄跑全套測試時，若出現不在本清單上的失敗，就視為新的退化。
- **維護方式**：修好的項目要移出清單，並註明解決的提交。
- **建立**：2026-12-14，`triage-existing-failing-tests` 案。
- **判定證據**：見該案的 `triage.md`。

## 1. 會失敗的測試

### 1.1 角撐統一核心切換後的行為差異（後續「角撐成對圖塊」與「圍令判斷不明確時的提示文字」案）

這 4 個在 `ef20a1af` 還通過，到 `1120b3c5` 才失敗，是使用者先前決定留給後續案處理的項目。

| 測試 | 原因摘要 |
|---|---|
| `test_dxf_bim_block_recognition.BIMBlockCandidateIntegrationTests.test_recognized_brace_with_one_waler_keeps_axis_but_no_partial_connection` | 預期 `BRACE_ONE_END_NOT_CONNECTED`，實際只回報 `BRACE_NOT_CONNECTED` |
| `test_dxf_bim_block_recognition.BIMBlockCandidateIntegrationTests.test_waler_context_does_not_choose_or_extend_brace_geometry` | 同上 |
| `test_dxf_input.DXFInputRecognitionTests.test_corner_brace_pair_uses_original_axis_member_intersections` | 角撐成對證據欄位名稱改變 |
| `test_dxf_input.DXFInputRecognitionTests.test_numerically_equal_waler_relations_block_connection` | 找不到預期的圍令歧義訊息（StopIteration） |

### 1.2 重開審查時人工修改與暫存成果的保存（後續新案，2026-12-14 使用者決定另開）

| 測試 | 原因摘要 |
|---|---|
| `test_dxf_elevation_review_refresh.ElevationReviewRefreshGuiTests.test_group_edit_refreshes_waler_brace_and_global_issues_and_clears_them` | 用已保存狀態加記憶體成果重開審查時，角撐 cache guard 不一致，成果被丟棄，畫面沒有構件 |
| `test_dxf_elevation_review_refresh.ElevationReviewRefreshGuiTests.test_individual_edit_refreshes_selected_detail_and_global_issues` | 同上 |
| `test_dxf_waler_loose_line_integration.LooseLineImporterTests.test_saved_manual_authority_replays_exact_single_source_only` | 只設舊欄位的人工權威無法重播；改用新欄位後，含不存在來源 handle 的人工輸入仍被接受 |
| `test_dxf_waler_split_lifecycle.WalerSplitLifecycleTests.test_failed_replay_retains_intent_and_hides_failed_parent_until_safe_cancel` | 重開後人工 CAD 支撐修改沒有重播，原本應失敗的切割仍是 active |
| `test_dxf_waler_block_line_suppression.BlockLineWorkflowTests.test_manual_engineering_line_does_not_move_the_original_boundary` | 人工工程線移動了原本的邊界；疑與人工輸入重播同一根因，尚未細查 |
| `test_waler_group_projection.WalerGroupProjectionTests.test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` | 人工分組投影出現阻擋錯誤；疑與人工輸入重播同一根因，尚未細查 |
| `test_dxf_waler_block_line_suppression.ExistingFirstFloorSourceRegressionTests.test_fourth_asset_without_waler_inserts_keeps_all_existing_results` | y29 第一層在 `SourceProtection(unresolved=True)` 下的角撐結果與一般匯入不同（與是否加入 `ES-壓樑` 無關） |

### 1.3 Y05 第三層 S-BEAM 改回角撐後的基準（後續新案）

2026-12-14 使用者決定 Y05 第三層 `S-BEAM` 預設為角撐，與 `release-package-assets` 規格一致。以下測試的預期值是在 `S-BEAM`＝連續壁時建立的，需要以角撐重新檢視基準。

| 測試 | 原因摘要 |
|---|---|
| `test_waler_pair_current_y05.CurrentY05PairReadinessTests.test_normal_source_keeps_all_formals_relationships_geometry_and_messages` | 基準建立在 S-BEAM＝連續壁 |
| `test_waler_pair_current_y05.CurrentY05PairReadinessTests.test_partner_lines_are_never_revoked_and_restored_during_initialization` | 同上 |
| `test_waler_pair_current_y05.CurrentY05PairReadinessTests.test_root_1272_has_normal_info_not_historical_error_and_keeps_real_gate` | 同上 |
| `test_double_waler_y05.Y05DoubleWalerAcceptanceTests.test_only_near_child_is_connected_partner_has_own_face_and_unified_corners_have_real_hosts` | 同上 |

### 1.4 偶發失敗

| 測試 | 原因摘要 |
|---|---|
| `test_dxf_recognition_progress_gui.RecognitionDialogTests.test_worker_queue_stage_elapsed_and_action_guards` | 與其他測試平行執行時偶發失敗，單獨執行通過；屬於計時相關的 GUI 測試 |

### 1.5 只在本機工作目錄失敗

| 測試 | 原因摘要 |
|---|---|
| `test_dxf_assets.DXFAssetTests.test_sample_dxf_sources_are_an_exact_readable_allowlist` | 本機 `assets/sample_dxf/` 有未追蹤的 `.bak` 檔；乾淨取出目錄會通過 |

## 2. 因資產移除而跳過的測試

`Y29_test.dxf` 已依使用者 2026-12-14 決定移出正式素材（`release-package-assets` 改為四份）。仍引用它的測試會以「Y29 資產不存在」為由跳過，共 43 個（2026-12-14 以 `-v` 實測）：

| 模組 | 跳過數 |
|---|---:|
| `test_dxf_waler_contact_face_recognition` | 15 |
| `test_double_support` | 9 |
| `test_dxf_corner_brace_occluded_recognition` | 7 |
| `test_dxf_waler_topology_recovery` | 3 |
| `test_dxf_bim_block_recognition` | 2 |
| `test_dxf_input` | 2 |
| `test_dxf_review_workflow` | 2 |
| `test_dxf_bim_joist_recognition` | 1 |
| `test_dxf_source_exclusion` | 1 |
| 其他（多資產 fixture） | 1 |

部分規格仍以 `Y29_test.dxf` 作為回歸 fixture，例如 `brace-axis-waler-extension` 的「Y29 重疊 Waler 端點必須維持未解析」。資產移除後，這些條款目前無法用真實圖檔驗證。是否改用其他圖檔驗證，留待後續決定。
