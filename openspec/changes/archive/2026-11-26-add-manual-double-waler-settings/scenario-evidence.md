# Scenario 驗證對照

## 閱讀導航

- **P0 現在必讀**：驗收結論與執行結果見 [verification-report.md](verification-report.md)。本檔提供逐項可追溯證據。
- **P1 實作前閱讀**：修改對應行為前，讀本表指向的 delta spec、測試與 [design.md](design.md) D1～D6。
- **P2 需要時再讀**：Gate A／B 的歷史證據見 [stop-gate-a.md](stop-gate-a.md)、[stop-gate-b.md](stop-gate-b.md)。Solver 搜尋細節可先跳過。

本表列出全部 10 Requirements／45 Scenarios 的實作與測試對照。測試名稱由 AST 確認存在；是否執行通過以主驗收報告及原始日誌為準，不以名稱存在當作通過。

## 實作責任

| 規格 | 實作接點 |
| --- | --- |
| 人工新增、占用、權限 | `waler_pair_models.py`、`waler_pair_projection.py`、`waler_pair_permission_context.py`、`waler_pair_engineering.py`、既有 contacts／Application contracts |
| 移除、雙頁交易 | `pair_settings_transaction.py`、`review_workflow.py`；UI 不決定工程資格 |
| 清單與詳細資訊 | `waler_pair_view.py`、`waler_settings_page.py`、既有 editor；詳細資訊用同次 staged result |
| 保存與恢復 | `double_waler_persistence.py`、`waler_pair_lifecycle.py`、Workflow、`review_recovery_planner.py`、既有 ProjectService／atomic save |
| 工程資料與正式群組 | `waler_group_projection.py`、`project_row_context.py`、`models.py`、`dialog.py`、`field_labels.py`、Main rows context |

## 測試代號


| 代號 | 測試檔 |
| --- | --- |
| P | `tests/test_waler_pair_projection.py` |
| W | `tests/test_waler_pair_workflow.py` |
| S | `tests/test_waler_pair_persistence.py` |
| R | `tests/test_waler_pair_permissions.py` |
| G | `tests/test_waler_group_projection.py` |
| V | `tests/test_waler_pair_view.py` |
| U | `tests/test_manual_double_waler_ui.py` |
| M | `tests/test_waler_pair_models.py` |
| E | `tests/test_double_waler_settings_ui.py` |

## dxf-double-waler-settings

[Delta spec](specs/dxf-double-waler-settings/spec.md)

| Scenario | 可執行測試證據（代號：method） |
| --- | --- |
| 兩個獨立來源與同 root 子構件均可選 | P：`test_stable_source_binding_survives_display_id_and_coordinates_without_geometric_guess`；U：`test_remove_auto_then_add_same_children_is_manual_and_keeps_exclusion` |
| 不合法身分拒絕新增 | P：`test_missing_corrupt_excluded_usage_duplicate_and_overlapping_roots_fail_source_binding`；U：`test_add_search_arbitrary_text_same_member_and_cancel_are_draft_only` |
| 同樣工程問題在首次與後續採相同意圖契約 | P：`test_axis_direction_height_and_material_conditions_are_c_and_remain_occupied`；W：`test_c_only_can_be_added_committed_and_retained_then_removed_before_repairing_partner` |
| 長差邊界只影響共同資格 | P：`test_length_five_and_five_point_zero_zero_one_reuses_main_gate` |
| 雙側正式關係或非法借權不能建立 | P：`test_zero_one_two_formal_relationships_and_independent_pending`；R：`test_complete_auto_exclude_manual_remove_third_return_lifecycle` |
| pending 的安全邊界 | P：`test_zero_one_two_formal_relationships_and_independent_pending`；R：`test_paired_axis_requires_zero_pending_and_is_never_a_contact` |
| 失效但完整綁定仍占用 | P：`test_active_and_invalid_bound_both_block_third_and_reverse_duplicate` |
| 草稿先移除失效組再改配 | P：`test_final_draft_releases_committed_pair_and_new_pair_occupies_only_private_result`；W：`test_c_only_can_be_added_committed_and_retained_then_removed_before_repairing_partner` |
| 僅一端可解析也不猜占 | P：`test_partial_unresolved_and_changed_content_do_not_reserve_live_endpoint`；S：`test_partial_and_fully_missing_manual_can_be_removed_by_saved_key` |
| unresolved 來源恢復產生衝突 | S：`test_unresolved_releases_both_and_restored_conflict_has_no_winner` |
| 序列化與顯示不另算占用 | S：`test_pause_resume_after_other_review_edit_keeps_intentions_and_occupancy`；V：`test_list_and_options_bind_only_without_engineering_rebuild_and_sort_naturally` |
| 同組排除與人工恢復 | R：`test_complete_auto_exclude_manual_remove_third_return_lifecycle`；W：`test_workflow_complete_exact_child_lifecycle_and_safe_unconnected_third` |
| 改配第三支不得殘留舊權限 | R：`test_complete_auto_exclude_manual_remove_third_return_lifecycle`；W：`test_workflow_complete_exact_child_lifecycle_and_safe_unconnected_third` |
| 再回原組也不能重用舊 token | R：`test_stale_fingerprint_revision_token_baseline_and_settings_are_rejected`；R：`test_pending_elevation_policy_tolerance_exclusion_restore_and_subject_changes_revoke_or_reject` |
| assessment 與晚期失敗保持 live | R：`test_assessment_and_late_failure_leave_every_live_owner_and_cache_unchanged`；W：`test_any_stage_or_prepublication_failure_isolates_all_owners_and_importer` |
| 排除後以人工新增同組 | U：`test_remove_auto_then_add_same_children_is_manual_and_keeps_exclusion`；S：`test_auto_exclusion_and_manual_exact_child_restore_survive_real_recognition_and_renumbering` |
| committed manual 移除不自動復活 | W：`test_workflow_complete_exact_child_lifecycle_and_safe_unconnected_third`；M：`test_pure_draft_intention_arithmetic_noop_and_committed_removal` |
| 草稿新增移除回到 baseline | W：`test_new_add_remove_and_committed_remove_readd_are_exact_noops` |
| 新增安全但目前不可算 | U：`test_c_only_can_join_and_apply_both_pages_once_with_panel_refresh`；V：`test_main_panel_keeps_c_intention_and_draft_does_not_leak_until_apply` |
| 部分來源或 changed-content | V：`test_unresolved_pending_excluded_and_quarantined_use_distinct_status_and_no_fake_partner`；U：`test_pending_selected_row_uses_explicit_rebuild_and_quarantine_disables_waler_edit` |
| stale 詳細資訊不能授權套用 | V：`test_details_cache_rejects_source_or_material_change_without_revision_increment`；U：`test_select_and_details_are_read_only_and_cached_but_apply_rechecks` |
| 兩頁變更但任一頁失敗 | W：`test_b_appearing_only_after_private_rebuild_rejects_both_pages`；W：`test_any_stage_or_prepublication_failure_isolates_all_owners_and_importer`；E：`test_stale_apply_keeps_both_live_pages_unchanged_and_displays_error` |
| 只有 C 的圍令設定可提交 | W：`test_two_pages_keep_one_draft_and_commit_once_without_aliases`；U：`test_c_only_can_join_and_apply_both_pages_once_with_panel_refresh` |
| 有 result 及其他 Review 修改後仍保存新區塊 | S：`test_pause_resume_after_other_review_edit_keeps_intentions_and_occupancy`；S：`test_no_result_and_result_serialization_preserve_exact_known_and_unknown_json_without_binding` |
| unknown 或 corrupt 原樣保存且禁止部分覆寫 | S：`test_unknown_corrupt_and_conflict_lock_only_waler_edits_and_block_complete`；S：`test_pending_owner_locks_unknown_data_and_survives_support_only_commit` |
| 衝突資料沒有 winner | P：`test_restored_sources_create_whole_block_conflict_without_winner_or_raw_loss`；S：`test_unknown_corrupt_and_conflict_lock_only_waler_edits_and_block_complete` |
| 舊資料與同來源 child | S：`test_old_v2_without_block_has_empty_new_owner_and_no_key_added`；S：`test_auto_exclusion_and_manual_exact_child_restore_survive_real_recognition_and_renumbering` |
| changed-content 不生效且不丟失 | S：`test_changed_content_fresh_candidate_and_final_state_keep_raw_but_no_group_occupancy_or_grant`；S：`test_explicit_different_pair_rebuild_is_atomic_and_pending_baseline_cannot_be_reused` |
| Completed 保存與 atomic failure | S：`test_completed_prepare_hydrate_payload_save_open_preserves_new_json_rows_and_history_without_runtime`；S：`test_new_settings_survive_json_and_managed_dxf_atomic_failure` |

## double-waler-shared-layout

[Delta spec](specs/double-waler-shared-layout/spec.md)

| Scenario | 可執行測試證據（代號：method） |
| --- | --- |
| 切頁保留未套用變更 | E：`test_switch_pages_keeps_draft_and_cancel_discards_both`；U：`test_c_only_can_join_and_apply_both_pages_once_with_panel_refresh` |
| 任一頁失敗 | E：`test_stale_apply_keeps_both_live_pages_unchanged_and_displays_error`；W：`test_any_stage_or_prepublication_failure_isolates_all_owners_and_importer` |
| 自動與人工有不同移除標籤 | U：`test_remove_auto_then_add_same_children_is_manual_and_keeps_exclusion`；E：`test_waler_page_has_four_columns_management_tools_and_reachable_actions_at_dpi_scales` |
| 只含共同資格問題仍可保存意圖 | U：`test_c_only_can_join_and_apply_both_pages_once_with_panel_refresh`；G：`test_c_invalid_but_bound_keeps_group_and_main_calculation_gate` |
| 自動關係被解除 | W：`test_workflow_complete_exact_child_lifecycle_and_safe_unconnected_third`；S：`test_auto_exclusion_and_manual_exact_child_restore_survive_real_recognition_and_renumbering` |
| 解除不等於刪除實體 | W：`test_final_recheck_ignores_earlier_assessment_and_external_dirty_project_history_stay_unchanged`；S：`test_completed_prepare_hydrate_payload_save_open_preserves_new_json_rows_and_history_without_runtime` |
| 明確人工重建可重新取得原組權限 | W：`test_workflow_complete_exact_child_lifecycle_and_safe_unconnected_third`；R：`test_proof_contains_every_source_operation_and_intention_key` |
| 移除後改配第三支不沿用舊授權 | W：`test_workflow_complete_exact_child_lifecycle_and_safe_unconnected_third`；W：`test_imported_connected_third_is_b_blocked_even_with_two_independent_lines` |

## dxf-review-engineering-data-presentation

[Delta spec](specs/dxf-review-engineering-data-presentation/spec.md)

| Scenario | 可執行測試證據（代號：method） |
| --- | --- |
| 辨識已配對而規格尚未填寫 | V：`test_panel_auto_w9_w10_append_mapping_and_labels_use_committed_snapshot_without_rebuilding` |
| 人工配對轉交 Project | G：`test_auto_and_manual_share_formal_projection_without_single_member_mutation`；G：`test_reserved_names_and_role_group_namespaces_share_conversion_context` |
| 草稿與提交顯示分離 | V：`test_main_panel_keeps_c_intention_and_draft_does_not_leak_until_apply`；G：`test_draft_is_invisible_until_commit_then_same_snapshot_carries_intentions` |
| 材料不同不隱藏已設定組 | G：`test_c_invalid_but_bound_keeps_group_and_main_calculation_gate`；V：`test_main_panel_keeps_c_intention_and_draft_does_not_leak_until_apply` |
| 座標切換與重新編號不誤綁 | G：`test_rename_reorder_and_coordinate_change_rebind_sources_without_using_old_w_ids` |
| 新增較早排序組只重排 G | V：`test_panel_g_reordering_changes_names_without_moving_partner_or_intentions`；G：`test_earlier_pair_reorders_g_only_leaving_source_occupancy_partner_and_exclusion` |
| 高程或方向不合但來源完整 | P：`test_axis_direction_height_and_material_conditions_are_c_and_remain_occupied`；G：`test_c_invalid_but_bound_keeps_group_and_main_calculation_gate`；G：`test_group_display_does_not_bypass_missing_elevations_or_blocking_line_gate` |
| 來源不完整不顯示假伙伴 | V：`test_unresolved_pending_excluded_and_quarantined_use_distinct_status_and_no_fake_partner`；G：`test_partial_ambiguous_excluded_and_wrong_usage_sources_never_emit_half_group` |
