# edit-engineering-members-atomically 實作驗證（2026-10-20）

## 閱讀導航

- **P0 現在必讀**：下方「結論與未完成項目」及「驗證結果」。全部20項任務完成；實際 Windows DPI 補驗見 [dpi-visual-acceptance.md](dpi-visual-acceptance.md)。
- **P1 實作前閱讀**：[design.md](design.md) D1～D5、[tasks.md](tasks.md)、本文件的 Requirement／Scenario 對照。
- **P2 需要時再讀**：測試完整輸出位於 repository 的 `tmp/edit_engineering_members_atomically/`；先前診斷失敗 log 可跳過，以標示 final 的紀錄為準。

## 結論與未完成項目

- **Completeness：20/20 tasks**。15 項 Requirement 均有實作；61 個 Scenario 逐項對照如下，實際 Windows 100%／150% DPI 情境已完成補驗。
- **Correctness：功能、交易、事件及入口回歸通過**。保留既有全案工程／Solver gate，沒有新增雙路 partner 編輯 gate。
- **Coherence：符合 D1～D5 及現有分層／原子採用政策**。草稿僅屬 Presentation；完整解析在 Application；正式成果 effects、rename、snapshot barrier、rebase 沿既有交易。
- **CRITICAL：無未完成項目**。先前 Computer Use native pipe／os error 2 阻塞已在更新環境並重新初始化後解除；完成實際 Windows 100%（96 DPI）及150%（144 DPI）畫面、長編號、三槽、Jack表單與套用／取消可達性驗收，並還原原本125%（120 DPI）。詳 [dpi-visual-acceptance.md](dpi-visual-acceptance.md)。
- 沒有已知未解決功能或驗收問題；本案主規格同步與 archive 尚未執行，保留為另行操作。

## 實作對照

| Requirement | Code path／責任 | 證據 |
| --- | --- | --- |
| R1 工程欄位共用單筆草稿 | `presentation/member_draft.py::MemberDraft / EngineeringMemberEditing`；Main 三類 detail、inline | G／T／E |
| R2 驗證最終完整草稿 | `application/engineering_draft.py::parse_engineering_draft`；沿用 Jack／joint staging、位置／高程 parser | A；雙路逐筆 G |
| R3 保留既有原子交易 | `main.py::_commit_engineering_row` 接受建立時 row／elevation／source facts；原 EngineeringInputEditing、確認重建及 runtime outcome | T（含 stale、rebase、projection failure） |
| R4 子設定與表格不得繞過 | Main Jack 完成設定、無獨立斷點按鈕；Mixin inline staging、No 欄「未套用」 | G／J／R |
| R5 使用或離開前處理草稿 | Mixin `_resolve_pending_engineering_draft / _ask_member_draft_action`；Main completion、navigation、DXF／row guard | G／N／C |
| R6 不隱含轉換／ID 例外 | parser 保留手填 station／side；既有 rename transaction 同步 Waler 的 Strut／Brace 引用 | T 的 S5 兩順序、Waler 改名＋幾何 |
| engineering-input-change-impact：先驗證完整修改並識別無變更 | Application parser → Main 一次交易；不增加 partner gate | A／T |
| main-project-validation：驗證前完成一般編輯 | `validate_data`／四個 Solver 入口 → 同一 completion gate | N／E／main_project_validation |
| main-window-project-controls：File 選單與快捷鍵必須使用相同命令 | 保留既有 menu／root shortcut handler，Save／Save As 共用 completion | C／main_project_editing |
| support-jack-configuration：摘要單一入口 | 草稿摘要明示尚未套用、表格雙擊同入口 | J |
| support-jack-configuration：依數量顯示完整目標 | 原 child 顯隱／完整 canonicalization | J |
| support-jack-configuration：保留完整套用與正式資料 | child 僅帶回 parent；正式確認只在 parent Apply | G／J |
| support-jack-configuration：版面與鍵盤 | 保留目標 Enter、取消鍵盤／Esc；長訊息 font-scale geometry 測試 | J；實際 Windows 100%／150% [補驗通過](dpi-visual-acceptance.md) |
| support-required-joints：主畫面三組斷點 | 三槽直接編輯 parent；Enter 僅 staging、Esc 整筆取消；新幾何範圍 | G／R |
| unsaved-changes-navigation-guard：Clean Project navigation | 有草稿先處理；Open 先固定有效目標；之後才既有 dirty guard | N／既有 navigation |

## 驗證結果

統一命令前綴：`.venv/Scripts/python.exe -B -X utf8 -m unittest`，其後接下列 module（完整命令可據此重現）。各列有重複測試，不加總成獨立測試數。

| Log | Modules／範圍 | 結果 |
| --- | --- | --- |
| `core-final.log` | engineering_member_draft、engineering_member_draft_transactions、engineering_member_draft_navigation、main_project_editing、main_project_validation、project_navigation_guard、engineering_edit_transactions、engineering_edit_cache、elevation_edit_transactions、project_state_transactions、solver_dialog_operation_gate、application_domain_boundaries、presentation_module_boundaries、dxf_module_boundaries（均 tests.test_ 前綴） | 179 passed |
| `gui-final.log` | tests.test_engineering_member_draft_gui、tests.test_engineering_edit_gui、tests.test_support_jack_settings_gui、tests.test_support_required_joints | 90 passed，真 Tk，無 skip |
| `application-final.log` | engineering_input_change_impact、engineering_result_changes、engineering_result_lifecycle、engineering_constraint_projection、engineering_constraint_sources、member_elevation、member_elevation_workflows、project_validation_rules、support_jack_configuration、engineering_member_draft_navigation | 127 passed |
| `interface-final-3.log` | tests.test_engineering_member_draft_gui、tests.test_main_window_layout_smoke、tests.test_interface_presentation | 58 passed，含更強鍵盤守衛、Waler／Brace 真 Tk |
| `transactions-final.log` | tests.test_engineering_member_draft_transactions | 11 passed，含新增刪除／列重用／移位 stale |
| `file-controls-final.log` | tests.test_main_window_project_controls | 11 passed |
| `cancel-identity-final.log` | tests.test_engineering_member_draft_gui.EngineeringMemberDraftGuiTests.test_cancel_after_external_identity_change_or_removal_loads_current_state | 1 passed，外部改名／刪除後取消 |
| `dpi-gui-final.log` | tests.test_support_jack_settings_gui、tests.test_engineering_member_draft_gui、tests.test_main_window_layout_smoke（DPI版面修正後完整回歸） | 35 passed，真Tk、無skip |
| `dpi-core-regression.log` | tests.test_engineering_member_draft、tests.test_engineering_member_draft_transactions、tests.test_application_domain_boundaries、tests.test_presentation_module_boundaries | 32 passed |
| Windows 實際 DPI | 100%／96 DPI、150%／144 DPI，以Computer Use操作驗收，結果見補驗文件；已還原125% | 通過 |
| OpenSpec | `openspec validate edit-engineering-members-atomically --strict` | valid |

補充紀錄：舊欄位立即提交的測試改為明確套用父草稿，保留原正式狀態／副作用 assertion；非法 inline 文字移到母草稿後關閉 cell editor，仍禁止 persistence。斷點 GUI teardown 先完成 Matplotlib idle draw，再清 root callbacks，避免錯誤 owner 刪 Tcl command；不以吞例外或 skip 掩蓋。預設按鈕改為顯示後取得焦點，鍵盤測試以真實事件迴圈間隔送鍵並設逾時。PowerShell 將 unittest stderr 記為 NativeCommandError 的外層文字不代表測試失敗，以上結果依 unittest 最後的 Ran／OK；沒有把 FAILED log 算成通過。

## Scope review

- 新增 Application `engineering_draft.py`、Presentation `member_draft.py` 及四份新草稿測試；Main 僅修改草稿／入口／確認基準整合及本案詳情版面可達性。
- 與 session baseline 比較，既有 Application 檔只有 `project_validation.py` 新增共用 parser wrapper；EngineeringInputEditing、project_data、result effects、Solver／Domain 及 Infrastructure 原樣保留。
- 更新對應既有 UI／交易／高程測試、`docs/WORKFLOW.md` 與 `docs/ARCHITECTURE.md` owner 說明。原工作樹已存在大量變更，未還原或混列為本案成果。
- 本案未寫入 Y05／Y29 原始專案、主規格或 archive，未修改另一個 change。S5 使用記憶體最小等價 fixture，沒有修改測試中的 live Project。
- 沒有 schema／Domain／Solver 政策變更，沒有方向對調、群組修改、自動鏡射／partner 工程同步或下一案欄位錯誤標色。既有 status label 文字色不構成新的錯誤定位系統。
- 前置 R1 四案實作前均已封存／同步；九項 MODIFIED 標題存在。R2 重測 Jack／柱位／必要斷點單 lane 可 stage／apply，shared closure 處理成果，partner row 保留，原全案 gate 維持，詳 tasks §0 紀錄。

## Scenario 逐項對照

縮寫：A=`tests/test_engineering_member_draft.py`；T=`tests/test_engineering_member_draft_transactions.py`；G=`tests/test_engineering_member_draft_gui.py`；N=`tests/test_engineering_member_draft_navigation.py`；E=`tests/test_engineering_edit_gui.py`；J=`tests/test_support_jack_settings_gui.py`；R=`tests/test_support_required_joints.py`；C=`tests/test_main_window_project_controls.py`。未列前綴的 module 亦位於 tests/test_*.py。
### engineering-input-change-impact

| Scenario | 證據 | 結果 |
| --- | --- | --- |
| 等價數值與未變設定 | T.test_cancel_and_noop_preserve_all_official_state | 通過 |
| 完整設定中任一值不合法 | A.test_joints_use_new_length_and_never_submit_a_partial_row；G.test_detail_inputs_focus_and_selection_only_change_draft | 通過 |
| 暫時無效分區 | A.test_local_errors_are_reported_together_and_no_solver_gate_is_added；既有 engineering_edit_transactions 分區容許 | 通過 |
| 完整最終設定一次套用 | T.test_row_elevation_jack_and_joints_share_one_confirmation | 通過 |

### engineering-member-draft-editing

| Scenario | 證據 | 結果 |
| --- | --- | --- |
| 同時修改一般欄位與設定 | G.test_jack_completion_only_updates_parent_and_can_be_reopened；G.test_complete_direction_coordinates_elevation_and_joint_apply_once | 通過 |
| 取消修改 | G.test_cancel_noop_and_cancelled_confirmation_preserve_state；G.test_cancel_after_external_identity_change_or_removal_loads_current_state | 通過 |
| S5 手動完成兩端交換 | T.test_s5_manual_reversal_preserves_stations_side_and_other_members（兩種順序） | 通過 |
| 以同次新長度檢查斷點 | A.test_joints_use_new_length_and_never_submit_a_partial_row；G.test_new_length_checks_new_joint_and_original_is_untouched_on_error | 通過 |
| 多項輸入失敗 | A.test_bad_geometry_does_not_manufacture_a_joint_range | 通過 |
| 未完成構件可逐步補完 | A.test_unchanged_incomplete_fields_can_be_filled_gradually；main_project_editing 空白列補完 | 通過 |
| 雙路群組可逐筆解除 | A.test_double_supports_can_be_edited_one_lane_at_a_time；G.test_two_lane_detach_and_jack_changes_allow_sequential_application | 通過 |
| 雙路Jack設定可逐筆改成相同配置 | A.test_double_supports_can_be_edited_one_lane_at_a_time；G.test_two_lane_detach_and_jack_changes_allow_sequential_application | 通過 |
| 一次套用與一次確認 | T.test_row_elevation_jack_and_joints_share_one_confirmation | 通過 |
| 確認取消或全部無變更 | T.test_cancel_and_noop_preserve_all_official_state；G.test_cancel_noop_and_cancelled_confirmation_preserve_state | 通過 |
| CAD 更新同一筆構件 | T.test_starting_baseline_rejects_changed_row_and_even_blank_elevation_draft；T.test_deleted_reused_or_moved_row_rejects_stale_whole_draft；T.test_traced_source_baseline_is_checked_before_confirmation | 通過 |
| 完成 Jack 子設定後仍未套用 | G.test_jack_completion_only_updates_parent_and_can_be_reopened | 通過 |
| 斷點無獨立提交入口 | G.test_new_length_checks_new_joint_and_original_is_untouched_on_error；G.test_joint_escape_discards_whole_draft_and_inline_navigation_keeps_raw | 通過 |
| Inline草稿在表格本列有未套用標記 | G.test_inline_stays_in_parent_and_marks_own_row；G.test_complete_direction_coordinates_elevation_and_joint_apply_once | 通過 |
| 儲存時套用失敗 | N.test_invalid_draft_stops_save_save_as_validate_and_all_solvers；main_project_editing 非法 pending 保存拒絕 | 通過 |
| 驗證前明確放棄 | G.test_guard_decisions_and_invalid_draft_do_not_use_old_values；main_project_validation 的已採用值與 stay | 通過 |
| 切換列選擇留在編輯 | G.test_selection_and_tab_stay_restore_current_member | 通過 |
| 草稿守衛的Enter與Esc | G.test_guard_keyboard_enter_applies_and_escape_stays（初始 Enter／Esc、非法、成果確認取消、成功） | 通過 |
| 修改方向後保留手填設定 | T.test_s5_manual_reversal_preserves_stations_side_and_other_members | 通過 |
| Waler改名與其他欄位同筆套用 | T.test_waler_rename_and_geometry_commit_references_atomically | 通過 |

### main-project-validation

| Scenario | 證據 | 結果 |
| --- | --- | --- |
| 驗證讀取剛提交的欄位 | main_project_validation.test_validation_observes_newly_committed_normal_detail；engineering_edit_transactions 全 Solver 入口 | 通過 |
| 取消修改不繼續驗證 | main_project_validation.test_invalid_elevation_draft_stops_validation；E.test_standalone_validation_cancel_keeps_real_detail_and_results | 通過 |
| 明確放棄或保留草稿 | G.test_guard_decisions_and_invalid_draft_do_not_use_old_values；main_project_validation stay | 通過 |

### main-window-project-controls

| Scenario | 證據 | 結果 |
| --- | --- | --- |
| 選單與快捷鍵執行相同 New | C.test_menu_order_labels_handlers_and_shortcuts；N.test_clean_project_pending_draft_cannot_bypass_navigation | 通過 |
| 選單與快捷鍵執行相同 Open | C.test_menu_order_labels_handlers_and_shortcuts；N.test_open_cancel_target_does_not_resolve_or_touch_draft | 通過 |
| 選單與快捷鍵執行相同 Save | C.test_menu_order_labels_handlers_and_shortcuts；main_project_editing 保存 payload | 通過 |
| 合法的未確認值必須納入 Save | main_project_editing.test_save_commits_pending_valid_value_into_current_payload；C.test_root_and_inline_focus_invoke_shared_handler_and_return_break | 通過 |
| 不合法的未確認值必須取消 Save | main_project_editing.test_invalid_pending_value_cancels_save_and_keeps_raw_draft；N.test_invalid_draft_stops_save_save_as_validate_and_all_solvers | 通過 |
| Edit 成功但後續 Save 未完成 | main_project_editing.test_save_as_cancel_after_valid_edit_keeps_committed_value_dirty；N.test_applied_input_survives_save_failure_or_save_as_cancel | 通過 |
| 選單與快捷鍵的 active-editor 結果一致 | C.test_menu_order_labels_handlers_and_shortcuts／test_root_and_inline_focus_invoke_shared_handler_and_return_break；相同 handler 的保存測試 | 通過 |
| 子視窗取得焦點時不觸發主視窗快捷鍵 | C.test_child_toplevel_focus_does_not_trigger_or_intercept_commands | 通過 |
| 主視窗取得焦點時快捷鍵可用 | C.test_root_and_inline_focus_invoke_shared_handler_and_return_break／test_shortcut_implementation_never_uses_bind_all | 通過 |
| 儲存前明確放棄或留在編輯 | G.test_guard_decisions_and_invalid_draft_do_not_use_old_values；N.test_clean_project_pending_draft_cannot_bypass_navigation | 通過 |

### support-jack-configuration

| Scenario | 證據 | 結果 |
| --- | --- | --- |
| 單支與雙支摘要 | J.test_summary_preserves_all_targets_and_multiplicity；G 的母草稿摘要 | 通過 |
| 切換或清除選取 | J.test_selection_loads_own_summary_and_clears_stale_values | 通過 |
| 從表格開啟 | J.test_summary_and_both_table_fields_open_same_settings | 通過 |
| 開啟單支與雙支設定 | J.test_dialog_loads_only_required_rows_without_empty_error_space | 通過 |
| 增加第二支仍需填寫目標 | J.test_second_target_is_required_without_guessing | 通過 |
| 同一彈窗往返切換數量 | J.test_quantity_switch_keeps_draft_and_never_commits_on_focusout／test_single_apply_drops_hidden_value_and_reopen_has_empty_second_draft | 通過 |
| 重複與反序目標 | J.test_duplicate_and_reversed_targets_update_summary_and_table／test_canonical_noop_closes_without_confirmation_or_state_changes | 通過 |
| 非法輸入可在原表單修正 | J.test_invalid_first_or_second_target_preserves_all_committed_state | 通過 |
| 取消成果影響確認 | J.test_cancel_confirmation_preserves_parent_draft_then_noop | 通過 |
| 草稿過期或支撐消失 | J.test_changed_replaced_or_missing_row_rejects_stale_draft；Main 子表單核對父 draft identity／version | 通過 |
| 取消或關閉設定 | J.test_cancel_escape_and_window_close_discard_only_draft；G.test_jack_completion_only_updates_parent_and_can_be_reopened | 通過 |
| 鍵盤完成設定 | J.test_keyboard_can_choose_quantity_and_tab_only_visits_visible_controls／test_entry_enter_applies_once_and_keyboard_cancel_never_applies | 通過 |
| 縮放與長訊息 | J.test_long_identity_and_errors_fit_at_supplemental_tk_font_scales；[實際Windows 100%／150% DPI驗收](dpi-visual-acceptance.md) | 通過 |

### support-required-joints

| Scenario | 證據 | 結果 |
| --- | --- | --- |
| 固定三組且不限仍須接點 | R.test_fixed_slots_keep_position_side_and_blank_identity／test_three_columns_two_rows_atomic_apply_and_selection | 通過 |
| 不排序位置與側別 | R.test_fixed_slots_keep_position_side_and_blank_identity；T.test_s5_manual_reversal_preserves_stations_side_and_other_members | 通過 |
| 不合法輸入原子拒絕 | R.test_invalid_draft_is_atomic_and_does_not_accept_a_free_list；A.test_joints_use_new_length_and_never_submit_a_partial_row | 通過 |
| 清空槽位 | R.test_runtime_clear_resets_side_but_storage_never_repairs_it；Presentation 清空位置 trace 同步 side | 通過 |
| 主畫面切換支撐 | R.test_three_columns_two_rows_atomic_apply_and_selection；G.test_selection_and_tab_stay_restore_current_member | 通過 |
| 相鄰同側可自行指定 | 既有 R.test_prechange_candidates_and_global_outcomes_are_exact；Domain／Solver 政策原樣保留 | 通過 |
| 長度變更後位置越界 | R.test_nominal_endpoint_is_rejected_without_rounding_the_position；G.test_new_length_checks_new_joint_and_original_is_untouched_on_error | 通過 |
| 座標與三槽同筆提交 | G.test_complete_direction_coordinates_elevation_and_joint_apply_once／test_new_length_checks_new_joint_and_original_is_untouched_on_error | 通過 |

### unsaved-changes-navigation-guard

| Scenario | 證據 | 結果 |
| --- | --- | --- |
| Clean Project 執行 New | 既有 project_navigation_guard clean New；N.test_discard_draft_then_new_uses_formal_input_without_saving | 通過 |
| Clean Project 執行 Open | 既有 project_navigation_guard clean Open；N.test_open_cancel_target_does_not_resolve_or_touch_draft | 通過 |
| 正式資料clean但有工程草稿 | N.test_clean_project_pending_draft_cannot_bypass_navigation／test_apply_still_requires_dirty_decision_and_cancel_keeps_applied_input | 通過 |


## DPI 補驗後實作複核

- 僅補 Main Jack摘要隨可用寬度換行及詳情捲軸預留寬度，沒有修改工程解析、交易、全案驗證、Solver或下一案scope。
- 新增窄詳情版面回歸，35項真Tk完整回歸及32項核心／邊界回歸通過。實際96／144 DPI均已操作三槽及套用／取消，記憶體快照確認取消恢復正式資料。
- 20/20 tasks、15 Requirements及61 Scenarios複核完成；沒有待處理CRITICAL／WARNING，未進行本案sync／archive。

## 封存前主規格同步確認（2026-10-20）

- 使用者明確要求封存本案後，已同步全部7個capability：新增 `engineering-member-draft-editing` 的6項Requirement，更新其餘6份主規格的9項Requirement。新增主規格沿用原Purpose及完整6項Requirement／scenarios，沒有delta operation headers或TBD Purpose。
- 逐項比對15項Requirement的描述及scenarios與本案delta一致；6份既有主規格的未涉及Requirement與前言保持原樣。正式程式、tests、專案案例及另外兩個active changes的檔案hash保持不變。
- `openspec validate --specs --strict --json`：54/54通過、0失敗；本案strict validation通過。`separate-member-and-project-validation` 的strict validation也通過，缺少目標主規格的INFO已解除；沒有啟動下一案實作。
- 本次只同步已驗證的規格與處理封存，不重跑前述功能測試，也不把既有測試結果描述成此次新執行。封存前確認20/20任務完成，目標目錄 `archive/2026-10-20-edit-engineering-members-atomically` 尚不存在；先前「未sync／archive」敘述為當時驗證的歷史狀態，以本節及封存後開發歷程為最新狀態。
