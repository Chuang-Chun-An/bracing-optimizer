# add-dxf-elevation-display-filter 實作審查

日期：2026-10-19。範圍：DXF Import／Review Preview；單選高程、來源、overlay、命中與 session 邊界。

## 證據入口

- `preview-regression.log`：62 項 Preview 測試，包括 8 項實際 Tk 驗收；另有 `fit-gui.log` 的 1 項實際 fit 驗收，共 63 項／9 項 Tk。
- `dxf-regression.log`：完整 DXF regression。
- `scope-audit.json`、`dialog.diff`：相對 apply 開始前的備份核對；清單方法零變更，`preview.py` 未修改。
- `baseline-known-failure.log`、`verify_baseline_failure.py`：以 apply 前 Dialog 重現既有 snapshot deepcopy 失敗。
- `baseline.json` 與 `baseline/`：保留工作樹當時版本，沒有使用 Git HEAD 覆蓋其他既有修改。

## Completeness／Correctness／Coherence

七項 delta Requirement 均有實作與證據；32 個 scenario 的對照如下。D1～D6 分別落在：typed `ElevationFilter`／唯讀 `ElevationProjection`、共用 member predicate、明確 source provenance 索引、selection／association／hover overlay、原 scheduler／hit／fit 路徑，以及獨立 readonly Combobox／session 初始化。

顯示 helper 只讀 Workflow 已解析的 readings，不建立或分離 assignment。當清冊來源 identity 已是正式 subject，Workflow 只公開該正式 reading；helper 沿正式對應查詢，不要求另一筆不存在的 source ID。已公開但無效的 source reading 仍優先於較大 owner。

正式高程來源分離後，即使批次設回相同數值，也不得由顯示功能強迫重新合併獨立 assignment。測試採用當前 Workflow 重建結果，確認最新 provenance 與選項，沒有更改原工程規則。

### Scenario 對照

縮寫：P=`tests/test_dxf_preview_elevation_filter.py`、G=`tests/test_dxf_preview_elevation_gui.py`、V=`tests/test_dxf_preview_visibility.py`。以下方法名稱省略 `test_`。

| # | Spec scenario | 證據 |
| --- | --- | --- |
| 1 | 實際值去重且零值獨立 | P `exact_options_are_sorted_unique_and_zero_is_not_unset` |
| 2 | 個別例外依實際值而非批次歷史 | P `current_individual_values_and_missing_restored_values_are_read_only`、`role_switch_does_not_reset_filter_or_its_available_options` |
| 3 | 待確認歷史值不冒充有效高程 | P `review_value_is_unset_and_history_does_not_supply_a_value` |
| 4 | 新建零值與舊檔缺值依原工程資料區分 | P zero／unset 測試、G `old_missing_values_stay_unset_until_original_engineering_command`；既有 `test_dxf_member_elevations.py` fresh／resume 測試 |
| 5 | 同高程與角色開關取交集 | P `role_switch_does_not_reset_filter_or_its_available_options`、`reference_roles_are_not_elevation_filtered` |
| 6 | 參考內容不會被強制開啟 | P reference／role 測試、V `source_visibility_applies_role_filter_after_existing_eligibility`、G 含 auxiliary 背景的實際視窗 |
| 7 | 角色批次操作維持高程選值 | P role switch、V batch／excluded eligibility 測試 |
| 8 | 構件與來源外框共同篩選 | P `filter_updates_members_labels_sources_text_and_hits_together` |
| 9 | 共用來源只依匹配聯集顯示一次 | P `shared_root_uses_union_without_showing_other_member`；既有 renderer 逐 source 繪製一次且未修改 |
| 10 | 未辨識錯誤來源不猜配高程 | P `excluded_and_absent_history_do_not_create_options`、source_matches 缺映射為 unset；V 原診斷 eligibility |
| 11 | 只有來源候選仍可按其實際高程檢視 | P `catalogue_only_source_supplies_options_without_formal_members` |
| 12 | 合併來源查詢與明確分離後顯示一致 | P `real_canonical_edit_and_source_split_use_resolved_workflow_values`、`unavailable_catalogue_source_cannot_borrow_canonical_value`；G source split |
| 13 | 清單選取其他高程構件 | P `hidden_selected_member_stays_selected_but_stale_hover_tooltip_disappears`；G 真實 tree selection 保留 |
| 14 | 選取跨高程問題再解除 | P `focus_only_reveals_the_existing_requested_source`、error-source focus 測試 |
| 15 | 工具中的高程切換不新增候選或取消操作 | G `active_pick_candidates_temporary_line_and_escape_keep_original_contract` |
| 16 | 關聯構件不繼承跨高程定位例外 | P `cross_elevation_associations_do_not_inherit_selection_exception`，含 Column 及切回全部 |
| 17 | 滑鼠未移動時也須移除失效 hover | P `hidden_selected_member_stays_selected_but_stale_hover_tooltip_disappears` |
| 18 | 隱藏之後不可命中且不重設視野 | P members／sources／hit 交叉測試、G tree／viewport 不變與 active tool 測試；G `real_fit_uses_visible_geometry_and_keeps_empty_view_operable` 另驗可見／空畫面／選取例外的實際 fit 與切換選取後舊提示消失 |
| 19 | 修改最後一支符合高程的構件 | P `vanished_exact_and_unset_values_update_without_automatic_switch` |
| 20 | 未設定構件獲得有效值 | G `old_missing_values_stay_unset_until_original_engineering_command` |
| 21 | 真實高程修改重建後不殘留舊來源圖面 | G `source_split_rebuilds_canvas_without_old_items_or_list_refresh`，核對所有舊 Canvas ID 消失、來源 state 與新命中 |
| 22 | Preview 重開與 Resume 有不同初始化邊界 | G `hide_reopen_pause_memory_and_disk_resume_keep_only_session_choice` |
| 23 | 最小工作區仍可操作 | G `minimum_window_controls_and_native_keyboard_remain_usable`：640×480，展開／收合、控制與 Canvas 界限、Tab 與原生 dropdown |
| 24 | 篩選前後清單完全一致 | G `all_real_trees_and_formal_state_survive_every_filter_and_idle_flush`：實際既有圍令／問題 filter、全部 Treeview 遞迴 snapshot |
| 25 | 隱藏 blocker 不改變完成資格 | 同 G 測試比較完整 immutable snapshot 與保存 payload，含原問題 severity／blocking／can_import；無修改 Main／dirty owner |
| 26 | 真實工程修改沿原有清單流程 | G 原編輯 Return 提交一次、batch／exclusion／failure、source split；scope audit 證明原命令與清單方法未改 |
| 27 | 圖面重繪不連帶刷新清單 | P `idle_flush_only_redraws_preview_and_keeps_real_selection_events`、G 六個具名 callback spy 全為零 |
| 28 | 工程角色與原始外框同時開啟 | V `two_waler_display_keys_keep_draw_tags_and_hits_independent`、P member／source 共同篩選 |
| 29 | 只關閉原始外框 | P member／source 共同篩選、V `source_total_switch_does_not_hide_engineering_member_items` |
| 30 | 角色關閉優先於原始外框總開關 | V source role eligibility、P role switch；原角色 predicate 與高程以 AND 組合 |
| 31 | 來源型角色不受外框總開關影響 | V `source_geometry_and_text_share_role_visibility_projection`、P reference bypass |
| 32 | 角色與外框開啟仍須符合高程 | P `filter_updates_members_labels_sources_text_and_hits_together`，含切回全部恢復幾何／來源 |

另有真實 changed-source recovery 測試：P `real_changed_source_recovery_is_unset_without_initializing_or_reusing_history`，確認 requires_review／組歷史不變成有效值，也不補零。來源排除計畫未採用及 stage 失敗不改 payload／選值；實際正式命令仍由 Workflow 重建與提交。

## 實際 Tk 重現

在 repository root 的 PowerShell 設定僅對測試程序有效的 `TCL_LIBRARY`／`TK_LIBRARY`，分別指向本機 Python312 的 `tcl/tcl8.6`、`tcl/tk8.6`；以 `.venv/Scripts/python.exe -m unittest discover -s tests -p "test_dxf_preview*.py" -v` 執行。受限環境無法初始化本機 Tcl，實際驗收使用已通過自動審查的本機執行方式；未修改系統環境或安裝套件。

測試使用暫存 DXF：重疊圍令來源、不同高程、支撐、auxiliary 背景與既有診斷；偏好寫入隔離的 TemporaryDirectory。實際 Preview 最小尺寸保持 640×480，沒有重綁全域 Escape／Return／Space。

## 回歸結果

| 命令（`.venv/Scripts/python.exe -m unittest discover -s tests -p ... -q`） | 結果 |
| --- | --- |
| `test_dxf_preview*.py`，實際 Tk | 62 passed，0 skipped；審查新增的實際 fit 測試另跑 1 passed（共 63） |
| `test_member_elevation*.py` | 19 passed |
| `test_project_member_elevations.py` | 8 passed |
| `test_*boundaries.py` | 27 passed |
| `test_main_preview_popout.py` | 29 passed |
| `test_dxf*.py` | 1,150 tests／1,148 passed／1 既有 error／1 missing-fixture skip；1361.140 秒 |
| `openspec validate add-dxf-elevation-display-filter --strict` | valid |

較早的 focused Review layout／工具回歸為 194 tests，只有下列既有 error；其餘 193 passed。沒有刪除測試或降低既有 assertion。

完整批次啟動後產品程式未再修改；批次啟動時尚未載入後續新增的 changed-source recovery 案例與 9 項 Tk 測試，這 10 項已由 focused／fit 測試另外驗證。目前 DXF loader 共列舉 1,160 項，以上證據共同覆蓋該範圍。機器可讀的摘要見 `test-results.json`。

## 已知既有失敗

`test_dxf_waler_contact_adjustment.WalerContactAdjustmentTests.test_manual_endpoint_conversion_outside_baseline_is_atomic` 在 `copy.deepcopy(workflow.snapshot)` 失敗：`TypeError: cannot pickle 'mappingproxy' object`。以 apply 前備份載入 `dxf_import.dialog` 重現同一錯誤，屬目前 immutable snapshot 的既有測試問題；本 change 不更改 snapshot／Workflow 或該測試。可執行 `python tmp/add_dxf_elevation_display_filter/verify_baseline_failure.py` 重現，腳本只把此已知錯誤視為符合重現條件，沒有修改正式測試。

既有略過項為 `test_dxf_saveas_minimal_repro.DXFSaveasMinimalReproTests.test_compare_source_saveas_dimension_block_and_full_export`，原因是 repository 未提供 `source_配置標註.dxf`。沒有為此捏造 fixture 或放寬原測試。

## Scope 審查

產品程式僅修改 `dxf_import/dialog.py` 並新增 `dxf_import/preview_visibility.py`。原 `preview.py`、所有清單 method、Workflow、Domain、Algorithms、Main、schema、Project／Review serialization 與其他 change 文件未因本次實作改動。原 visibility 測試只擴充 fake Combobox／binding 支援；長期文件只補充 ARCHITECTURE §6 與 WORKFLOW DXF Review 的已驗證行為。

## 最終判定

Completeness：20/20 tasks、7/7 Requirements、32/32 scenarios 具實作與證據。Correctness：本次範圍未發現新增回歸或未處理的行為差異。Coherence：遵守 D1～D6、原 owner／交易／scheduler 邊界，清單 methods 零變更。

CRITICAL：0。WARNING：2 項專案既有驗證限制（snapshot deepcopy error、缺少匯出 fixture），均未由本 change 引入。實作與 apply 審查完成，可在知悉上述限制後封存；本次尚未執行 archive。

## 後續封存（2026-10-19）

使用者要求 archive 後，已同步主規格（新增 6、修訂 1 項 requirement，32 個 delta scenarios 一致；11 個其他 requirement 與 Purpose 原樣保留），主規格嚴格驗證 53/53 通過。已封存至 `openspec/changes/archive/2026-10-19-add-dxf-elevation-display-filter`，開發歷程 updater 回傳 `updated`。封存檔案與 metadata 的 SHA-256 核對通過，原開發歷程內容保留；既有測試限制如實記錄。詳見 `archive-sync-verification.json`、`archive-main-spec-validation.json` 與 `archive-final-verification.json`。
