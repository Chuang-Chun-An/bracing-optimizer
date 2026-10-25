# compact-dxf-preview-visibility 實作驗證紀錄

## 閱讀導航

- **P0 現在必讀**：「驗證結果」、「已知限制」。
- **P1 實作前／維護前閱讀**：「Requirement 與 Scenario 對照」及本 change 的 design D0～D4。
- **P2 需要時再讀**：同目錄 `smoke.py`、`tab_check.py`、JSON 結果與六組收合／展開 PNG；它們是隔離驗證證據，不是正式 runtime。

## 驗證結果

| 面向 | 證據 |
| --- | --- |
| Completeness | 5 個 delta Requirements、31 個 scenarios 已依下表對照；tasks 狀態以 change 的 tasks.md 為準 |
| Correctness | 顯示控制 focused 30 tests、Review workflow 44 tests、settings 17 tests、layout 65 tests 通過 |
| Final regression | `python -m unittest discover -s tests -p "test_dxf*.py" -q`：Ran 1039，1038 通過、1 跳過；無失敗或錯誤 |
| Coherence | 只修改 `DXFImportDialog.__init__`、`_build_preview_visibility_controls`、`_on_preview_visibility_changed` 三個既有方法，新增五個局部 UI helpers；與 apply 開始時完整原始檔比較，其餘既有方法未改 |
| Boundary | DXF module boundaries 包含於上述回歸；Main、Workflow、recognition、renderer、Domain、Solver 與資料格式未修改 |
| Real Windows Tk | Tk 8.6.13／win32，100%／125%／150% 的 Tk 字型 DPI scaling；640×480、1100×800，共六組。結果與圖片見 `smoke-results.json`、`tab-results.json`；不變更作業系統顯示設定 |

## Requirement 與 Scenario 對照

行號為本次實作位置；函式及測試名稱可持續定位。

| Requirement／scenarios | Implementation | 自動／真實 Tk 證據 |
| --- | --- | --- |
| 分組展開：新 Review 收合、完整分組 | `dxf_import/dialog.py:1862` 初始化；1889 建置 header／body | `test_new_dialog_initializes_collapsed_without_projection_or_save`、`test_visibility_registry_contains_only_nine_value_controls`；真實六組新 Dialog |
| 分組展開：收合無顯示副作用、隱藏重開、重畫／snapshot／selection 同步 | `dialog.py:1965` toggle；既有 hide／open／draw／sync 方法未改 | `test_expand_restores_mapping_without_moving_focus_or_mutating_review`、`test_hide_reopen_redraw_and_snapshot_sync_keep_expanded_state` |
| 分組展開：下一個 Review、cache／disk Resume、reset 無額外投影 | `__init__` 唯一呼叫初始化 helper；Main／Workflow 建構路徑原樣 | `test_cached_and_disk_resume_create_fresh_collapsed_visibility_state`、`test_pause_saves_preferences_before_destroying_live_dialog`；smoke 使用真實 Pause、cache／disk Resume |
| 摘要：restore 6/8、legacy fallback、單項更新、空角色 | `dialog.py:1881` 只從 canonical BooleanVar snapshot 計數；8209 單項回呼先刷新摘要 | `test_initial_summary_uses_sanitized_preferences_and_legacy_fallback`、`test_single_role_refreshes_summary_before_one_projection`；registry 保留全部八角色、計数不依 model |
| 摘要：外框、selection／focus／overlay 不计入 | `_refresh_preview_visibility_summary` 不讀 scene／result／overlay；source callback 不改 role | `test_source_and_focus_changes_do_not_affect_summary`、既有 candidate／focus projection tests；smoke 的外框按鍵與角色 map 比對 |
| 批次：全開／全關與既有可見性、外框、排除／聚焦／命中 | `dialog.py:1998` 寫完八值後投影一次；source／member projection 未改 | `test_batch_projects_only_final_values_once_and_preserves_source`、`test_batch_reuses_member_source_focus_and_hit_projection`；原有 eligibility、focus、candidate 測試及 DXF 回歸 |
| 批次：重複操作、stale 摘要 no-op、原保存時機 | batch no-op 只 refresh 純摘要；既有 `_save_ui_state` 未改 | `test_batch_no_op_repairs_summary_without_callbacks_hits_render_or_save`、`test_batch_final_values_are_saved_only_at_existing_save_boundary`；smoke Pause 保存及 payload 欄位檢查 |
| 八角色獨立控制：完整入口、單一工程／來源角色、無偏好預設 | registry 僅 show_source + 八 role Checkbuttons，綁原有 BooleanVars | registry／sanitize／單項及原有 source geometry／text 投影 tests；native Tab 可抵達全部九個 value controls |
| 工作區：最小尺寸、geometry、收合前移焦、展開不移焦、外部焦點 | toggle 只修改 mapping／expanded／文字；1980 focus helper；尺寸與 geometry constants 未改 | ordered focus tests、six-case screenshots／requested widths／canvas heights；real focus 在 checkbox、batch、說明 Label、外框、Canvas 的檢查 |
| 工作區：None／destroyed／查詢或移焦失敗、tool／Escape、hidden Tab | focus helper catches TclError／lookup KeyError；無新增按鍵 binding | focus 安全與 active state tests；real Escape 取消既有 pick；`tab_check.py` 連續真實 KeyPress-Tab 驗證收合排除、展開可達 |

## 已知限制

- 回歸中跳過 `test_dxf_saveas_minimal_repro.DXFSaveasMinimalReproTests.test_compare_source_saveas_dimension_block_and_full_export`，原因為既有來源 fixture 缺失；沒有刪除測試或降低 assertion。
- 這台 Win32 Tk 的 TButton／TCheckbutton 原生 Space 會啟動；Return 沒有 class binding，實測不啟動。它不列為 Return 通過，也沒有新增全域 binding。符合本 change 保留原生標準鍵盤行為的規格。
- 縮放矩陣使用真實 Windows Tk 字型 DPI scaling（96／120／144 DPI），沒有改動使用者 Windows 顯示設定或驗證跨螢幕 OS DPI 切換。
- Canvas resize 的既有 `CADViewport.configure` 保留中心與資料比例，會隨尺寸調整世界範圍；原始浮點 bounds 不需逐位相等。toggle 本身不清空 bounds、不 fit、不另設 render 路徑。
- 在 640×480、較大字型與長構件名稱下，既有「目前選取」工具列的右側操作可能裁切，見 `150-640-expanded.png`。該工具列在 `_open_preview_window`，本次與 apply 前內容完全相同，未因新增控制改變寬度。新增 header／八角色／批次按鈕本身無裁切；這項既有工具列排版限制仍保留，未擴張成其他 UI 重構。
- DXF regression 的既有 ezdxf FIELD 複製警告有輸出，但 suite 沒有失敗；未改 DXF exporter 或 CAD 檔案規則。

未執行 sync／archive，未變更本機 UI preference 的格式或保存時機。隔離 smoke 的 UI state 只寫入本 tmp 目錄，使用者本機設定未改。

## 最終評估

本 change 的五個 Requirements 與 31 個 scenarios 有實作及測試／真實 Tk 證據，19/19 tasks 完成；沒有本 change 引入的 CRITICAL issue。原生 Return 不支援啟動、來源 fixture 缺失與既有長名稱工具列裁切依上列限制如實記錄，未宣稱這些項目已修復。OpenSpec strict validation 通過；待使用者另行要求 sync／archive。
