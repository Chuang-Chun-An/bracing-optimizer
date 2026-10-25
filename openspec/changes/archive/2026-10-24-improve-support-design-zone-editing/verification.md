# improve-support-design-zone-editing 實作驗證

## 閱讀導航

- **P0 現在必讀（3 項）**：「驗證結果」「已實作行為」「已知限制與封存依賴」。先判斷實作及回歸是否完成。
- **P1 實作前／Review 閱讀**：「Requirement 與 Scenario 對照」「設計一致性」；對照 [proposal.md](proposal.md)、[design.md](design.md)、[設定規格](specs/support-design-zone-settings/spec.md) 及 [tasks.md](tasks.md)。
- **P2 需要時再讀**：工作區 `tmp/improve_support_design_zone_editing/` 的 baseline、focused／full 測試紀錄；舊成果政策及 Solver 內部可先跳過，這次沒有修改它們。

## 驗證結果

2026-10-24。20/20 tasks 完成；五項需求、28 個情境均核對實作與測試。未發現未解決的實作問題。完整回歸原始結果含四項檢查失敗，已確認是執行中另有作業修改來源檔造成的行號錯位，並以新程序重跑完整相關模組通過；詳細證據見下方「測試與範圍證據」。原主規格同步依賴已於下列封存收尾解除，change 已移至封存目錄。

| 維度 | 證據 |
|---|---|
| 完整度 | 20/20 tasks、5/5 Requirements、28/28 Scenarios 有對應實作／測試；proposal 範圍內完成。 |
| 正確性 | 164 項近距離整合、真實 Tk GUI 及三組 boundary tests 全通過，沒有 skip。完整回歸 2,804 項：2,799 通過、4 項來源行號錯位失敗、1 項缺 fixture 跳過；失敗所屬兩模組另起程序重跑 52 項全通過，另補測同步新增的驗證入口 6 項全通過。 |
| 一致性 | D1～D5 對應既有 Domain／Application／Presentation ownership，schema 5／設定 v1／成果歷史 v1 及全域 proof／rule 版本不變。 |

## 封存收尾（2026-10-24）

- 已補齊原分區 change 在 `support-design-zone-settings` 缺少的八條需求，保留原主規格三條較新的成果歷史規則；入口／材料來源兩條中已被取代的舊成果政策亦依目前保留＋pending 契約合併。
- 本 change 的兩條 ADDED 與三條 MODIFIED 已同步；最終主規格共 13 條需求，五條 delta 與主規格逐條一致，沒有重複標題或 delta operation header。
- 封存前 `openspec validate --specs --strict --json`：59 passed、0 failed；本 change strict：valid、issues 為空，原 MODIFIED 基準缺失 INFO 已解除。
- 僅封存 `improve-support-design-zone-editing`。原 `add-support-design-zones-and-forms` 仍為 active，其餘 capability 不在這次同步範圍。封存文件對外連結已依目錄深度修正，`.openspec.yaml` 原樣保留。
- 本次封存處理規格、文件連結與開發歷程，未重跑程式測試；先前實作測試及原始失敗／補測紀錄保留如下。同步證據位於 repository 的 `tmp/improve_support_design_zone_editing/archive_20261024/`。

## 已實作行為

- `domain/support_design.py:74` 的 `rename_support_form` 原子改型式識別碼及全部 form_id 引用；trim、非空、精確唯一、未知舊碼、同碼 no-op，保留相容 name。
- `application/support_design_result_changes.py:12` 證明完整清冊 ID 替換及全部工程語意相同；`stage_design_result_changes` 只重綁仍有效的舊 proof，沿原共用 history transaction 提交。不修改全域 semantic input、不新增 proof 版本、不重新求解或驗證、不改唯讀 result_items。
- 共用 Dialog 的 `sync_fields` staging 全部欄位；失敗保留輸入並阻擋切型式／切頁／新增／刪除／搬移／確定，取消仍可丟草稿。Main／Review 的型式欄位與選單移除獨立名稱。
- `_move_members` 依來源可見順序接續選取，焦點、捲動與詳細資訊一致；尾端選前列、來源空清除舊資訊，目的側無自動選取，沒有選取或拒絕時不改派。
- `support_design_import.py:31` 在寫 staged rows 或配置分區 ID 前拒絕全部型式衝突；不同碼同材料可獨立，改碼後可重試。分區 ID 仍映射；取代同型式碼不拒絕。

## Requirement 與 Scenario 對照

以下測試檔路徑均相對於 repository 的 `tests/`。28 個情境皆核對可觀察結果，沒有以刪除測試、放寬工程 assertion 或只檢查 widget 存在代替行為。

### 型式識別碼必須可由使用者設定並同步引用

| Scenario | 主要證據 |
|---|---|
| 新增自訂編號不必填名稱 | `test_support_design_settings_gui.test_new_form_uses_editable_suggestion_and_blank_material_without_name`；Main 手動新專案入口測試。 |
| 修改被多區引用的編號 | `test_support_design_form_ids.test_custom_id_renames_all_references_without_changing_other_data`；GUI 多引用改號及選單／詳細資訊。 |
| 有效驗證在改號及重開後仍有效 | `test_current_verdicts_proof_and_all_history_survive_without_evaluation`；`test_renamed_form_proof_survives_real_save_save_as_and_open`，涵蓋 passed／failed／incomplete／pending。 |
| 改號不恢復過期判定 | `test_missing_or_stale_proof_never_revalidates_green`，涵蓋缺 proof 及 input／layout／selection／rule 過期。 |
| 同次改號及真實換料仍待驗證 | `test_changed_material_membership_catalog_or_geometry_is_not_a_pure_rename`、`test_same_material_reference_edge_change_is_still_pending`，保留完整歷史。 |
| 舊驗證工作不可覆蓋已提交改號 | `test_old_validation_worker_and_stale_design_baseline_cannot_commit`；既有 registry／材料影響回歸保留。 |
| 重複或空白輸入不部分更新 | `test_invalid_id_keeps_input_and_blocks_switch_add_delete_and_submit`；Domain 原物件不變測試。 |
| 精確識別與同材料不合併 | `test_unused_form_and_case_sensitive_ids_are_independent`；附加同碼同材料拒絕與不同碼同材料並存測試。 |
| 取消及改回原碼 | GUI `test_form_id_changed_back_to_original_closes_as_no_op`；Main `test_renaming_back_before_commit_is_no_op_and_preserves_dirty_and_cache`；取消重開測試。 |
| 舊名稱保存相容且不再顯示 | GUI `test_custom_form_id_updates_every_reference_and_removes_name_displays`；Main／Review 型式僅 id；schema 5 真實往返與舊 schema 4 payload 載入。 |

### 左右清單搬移後必須接續來源清單操作

| Scenario | 主要證據（`test_support_design_settings_gui.py`） |
|---|---|
| S1 向右搬後接續 S2 | `test_move_right_selects_next_left_row_and_returns_keyboard_focus`：selection、列 focus、keyboard focus、bbox、詳細資訊及目的側空選取。 |
| 反向移出也接續來源 | `test_move_left_selects_next_right_row_without_moving_partner`，保留未選 partner。 |
| 多選按可見順序接續 | `test_noncontiguous_multiselect_tail_and_empty_use_visible_source_order`，點選順序與列順序不同。 |
| 搬到尾端及搬空 | 同上，檢查前列回退及空來源；警告樣式與詳細資訊清空。 |
| 搜尋下只在可見列接續 | `test_search_continues_only_among_visible_rows_without_resetting_filter`；清篩選後其他歸屬未變。 |
| 無選取或拒絕不自行移動 | `test_missing_selection_zone_and_invalid_fields_do_not_move_or_autoselect`；另測大量列 `test_continuation_scrolls_into_view_after_moving_far_down_list`。 |

### 分區與型式必須有明確關係

| Scenario | 主要證據 |
|---|---|
| 多區使用同一型式仍分別計算 | 既有 `test_support_design_settings` 多區 resolver、`test_support_design_integration` 的範圍準備 gate；本次多引用同步測試。 |
| 不同編號同規格型式仍可區別 | Domain 大小寫精確識別、GUI 識別碼選單及 import 的同材料不同碼並存。 |
| 材料留白不同於尚未選型式 | 既有 settings／integration 的空材料備援與未選型式 readiness；新型式空材料 GUI。 |

### 設定引用與刪除必須保持一致

| Scenario | 主要證據 |
|---|---|
| 未使用型式仍引用材料 | 既有 `test_support_design_editing.test_unused_form_still_protects_material_and_usage` 及材料定義改名同步測試。 |
| 被使用設定不能直接刪除 | GUI `test_used_zone_and_form_deletion_are_blocked_until_references_removed`；清引用後可刪，reserved IDs 行為保留。 |

### 首次匯入必須依附加或取代交接清冊

| Scenario | 主要證據 |
|---|---|
| 附加遇到相同型式識別碼停止 | `test_colliding_form_ids_reject_same_and_different_material_before_adoption`；直接 staging 測試證明碰撞前不改 rows、不配置 zone IDs。 |
| 同編號同材料仍不可合併 | 同一參數化案例的甲／甲；Main／Review 真實 GUI 附加同 T1／甲 被拒絕。 |
| 改號重試後保留自訂編號 | `test_every_form_conflict_is_reported_and_corrected_ids_survive_retry`；GUI 撞碼→改碼→撞分區名→改名→成功；schema 5 往返。 |
| 分區 ID 撞號仍正確交接 | `test_id_allocation_reserves_other_incoming_ids_and_duplicate_form_names`，本批 Z02 保留、碰撞 Z01 配 Z03，型式碼不變。 |
| 分區名稱重複時退回 Review 修改 | integration 的 `test_conflict_failure_retry_and_replace_do_not_partially_adopt` 及上述 GUI 重試。 |
| 取代清冊不保留舊工程引用 | integration 同碼取代成功，材料定義／庫存保留；GUI append 4 支／replace 1 支及清冊新值。 |
| 交接失敗或基準過時不部分採用 | 既有 stale formal mapping／fingerprint／source／baseline 回歸；修正後重建 mapping、重試結果一致。 |

## 設計一致性

| Decision | 實作核對 |
|---|---|
| D1 | 直接編輯 id；name 保留舊值／新型式建議值，不作顯示，不新增 code 或 schema。 |
| D2 | 純 Domain 改號與完整 GUI staging；同一 callback 提交，Main／Review state 仍隔離，失敗／取消／no-op 保護。 |
| D3 | 同一 `_move_members` 服務兩方向；普通 refresh／搜尋不觸發搬移，單 lane 不帶 partner，焦點／詳細資訊原子恢復。 |
| D4 | 型式衝突先於 ID 配置及 rows 修改；全部衝突明示；zones 映射、replace 原流程及歷史檔相容。 |
| D5 | 完整 ID／引用替換與 semantic 比較後，僅轉接與 before 完全相符的 proof；共用 history transaction 與全域 semantic／proof 格式未修改，過期工作仍拒絕。 |

## 測試與範圍證據

- 近距離整合命令包括設計設定、改號、runtime、GUI、Main／Review、import、roundtrip、history input changes、result validation 及 Application／Presentation／DXF boundaries；`tmp/improve_support_design_zone_editing/focused.log`：164 tests，OK，沒有 skipped。
- 完整命令：`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；log：`tmp/improve_support_design_zone_editing/full_unittest.log`。2,804 tests／2312.437 秒；原始 exit code 1，`FAILED (failures=4, skipped=1)`：2,799 通過、4 項暫時失敗、1 項缺 fixture 跳過。沒有將原始全套結果記成單次全綠。
- 四項失敗位於 `test_interface_presentation` 的工程流程委派、支撐編輯器、圍令編輯器來源檢查，以及 `test_main_ui_layout` 的響應式版面來源檢查。回歸啟動後，另有作業在 `main.py` 加入 `_validate_current_results` 及按鈕 callback，造成舊 code object 的行號與當下檔案不一致，`inspect.getsource` 因而取到其他函式。用回歸啟動版本在記憶體編譯、再讀目前檔案，精確重現相同四筆 assertion；診斷程式與 log 為 `tmp/improve_support_design_zone_editing/reproduce_source_inspection.py`、`source_inspection_repro.log`。未回寫來源檔或修改 assertion。
- 新測試程序重跑 `tests.test_interface_presentation`、`tests.test_main_ui_layout` 兩個完整模組：52 tests／0.473 秒，全部通過、沒有 skip；log：`tmp/improve_support_design_zone_editing/interface_modules_rerun.log`。另執行同步新增的 `tests.test_result_validation_entry`：6 tests／0.131 秒，全通過。這些結果解決上述四項失敗，沒有重跑未改動且已通過的大量圖面案例。
- 真 Tk 執行使用既有 Tcl 8.6.13 runtime，設定該測試程序的 TCL_LIBRARY／TK_LIBRARY；因 sandbox 的 Tcl 原生檔案存取限制，在已授權的外部測試程序執行。沒有略過 GUI、改產品啟動設定或安裝依賴。
- 已對本次 Python 檔做 AST／空白檢查，artifact 本機連結均有效。本 change 對 `main.py` 僅修改兩處型式字串投影、對 `dxf_import/dialog.py` 僅一處型式投影；基準比對中另見上述其他作業新增的驗證入口，予以保留，未算成本次實作。共享 `history_input_changes.py` 原檔與隔離 baseline 完全一致。Solver 搜尋／評分、合法性門檻、schema、全域 semantic input／proof／rule、主規格及其他 change 都未由本次修改。
- 長期文件僅更新 DOMAIN 的型式識別、WORKFLOW 的操作／撞號／驗證保留，以及 ARCHITECTURE 的既有 ownership 內 proof 轉接說明。

## 已知限制與封存依賴

- **CRITICAL：0**，未發現未完成需求或未解決的實作失敗。**WARNING：0**，原主規格同步依賴已解除，詳見「封存收尾」。**SUGGESTION：0**。
- 完整回歸有一項既有外部圖面缺漏：`test_dxf_saveas_minimal_repro` 所需 `source_配置標註.dxf` 不在工作區。此次功能相關 GUI、整合、持久化與 boundary tests 均未 skip。原全套的四項同步改檔失敗與解決證據完整保留於上節，未宣稱重新執行過單次全綠的完整回歸。
- Apply／verify 時曾有 MODIFIED 基準缺失的 INFO；本次封存依已核准的同步順序補齊原分區條款、保留較新成果歷史政策後套入本 delta，strict 重驗已無 issues。
- 實作階段僅 apply／verify；本次依使用者 archive 指示完成本 capability 同步並封存此 change。沒有替其他 change 勾選、改寫 artifacts 或一併封存。
