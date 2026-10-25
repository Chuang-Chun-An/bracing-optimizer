# 實作驗證：separate-member-and-project-validation（2026-10-20）

## 閱讀導航

- **P0 現在必讀（3 項）**：「目前結論」「Requirement 對照」「封存結果」。測試批次與限制見「測試結果與限制」。
- **P1 實作前閱讀**：後續維護看「29 個 Scenario 對照」、[design.md](design.md) D1～D5 與 [tasks.md](tasks.md)。
- **P2 需要時再讀**：「可重跑命令」「前置與範圍保護」及本機 log；Solver 搜尋與錯誤標色案可先跳過。

## 目前結論

本案已完成實作與驗證，schema 為 `spec-driven`。單筆套用檢查本構件可確定的完整輸入；「驗證資料」及四個自動計算入口共用 Application 報告。基本錯誤仍阻擋全部四種計算，準備問題依使用者選定的 A 方案，只阻擋受影響操作／構件／分區。

| 維度 | 結果 |
| --- | --- |
| Completeness | 16/16 tasks；5/5 Requirements 有實作路徑；29/29 Scenarios 有對照證據 |
| Correctness | 基線、267 項核心回歸、最後修正後 97 項 focused 回歸通過；真 Tk 與記憶體手動驗收見完整紀錄 |
| Coherence | 符合 D1～D5；Application 擁有規則與唯讀報告，Presentation 顯示及協調；公開 builder、最終 preflight 與 registry 保護保留 |
| OpenSpec | `openspec validate separate-member-and-project-validation --strict` 通過；前置缺少 MODIFIED target 的 INFO 已解除 |

未發現未處理的 CRITICAL、需求／設計矛盾或缺少實作的 scenario。實作驗證完成時尚未 sync／archive；使用者後續已明確要求封存，結果見末節「封存結果」。

## 前置與範圍保護

先前本檔的前置阻擋已解除：使用者後續另行要求封存整筆套用案，`edit-engineering-members-atomically` 已 sync 並位於 [2026-10-20-edit-engineering-members-atomically](../2026-10-20-edit-engineering-members-atomically/verification.md)，20/20 tasks；其七份 capability 同步及 strict validation 已完成。本次 apply 沒有再次修改該 archive。

本案實作前、後均核對兩個 MODIFIED 標題：

| 主規格 | 標題 | 結果 |
| --- | --- | --- |
| `openspec/specs/engineering-member-draft-editing/spec.md` | 套用必須驗證最終完整草稿 | 存在 |
| `openspec/specs/main-project-validation/spec.md` | 基本資料與求解準備分開報告 | 存在 |

實作前 focused 基線為 50 項通過、0 skip，沒有這批基線的既存失敗。當時 `highlight-engineering-input-errors` 尚未實作；本案保留既有列標記，只新增文字與型別化 scope，未新增欄位／槽位顏色或修改標色案。

以 `tmp/separate_member_and_project_validation/preserve.json` 比對 80 個保護檔案的 SHA-256，最終變更清單為空：Y05／Y29 原檔、目前主規格、標色案 artifacts、Algorithms 與 Domain 均未變動。另與實作前副本比對既有檔案，修改限於本案的 Main、draft／validation／readiness、兩份長期文件及兩份既有測試；新增兩份 Application 模組與三份測試。未執行 Git state-changing operations。

## Requirement 對照

production 路徑相對 repository root；表中 `application/` 與 `presentation/` 位於 `bracing_optimizer/`。

| Requirement | 實作證據 | 主要驗證 |
| --- | --- | --- |
| 套用必須驗證最終完整草稿 | `application/member_input_validation.py` 共用長度／位置 predicate；`engineering_draft.py:parse_engineering_draft` 以同次草稿檢查零長與 Column／Beam 範圍；Jack／斷點／高程 helpers、交易與 ID 同步沿用 | `test_validation_levels.OwnMemberValidationTests`、既有 draft／transactions／GUI |
| 既有資料問題不得冒充未套用修改 | `presentation/member_draft.py:_member_draft_modified` 比較解析後草稿與基準，保留非法 raw 差異並正規化等價表示；`_apply_engineering_draft` 的 no-op 不 commit、不 dirty／清 cache，也不宣稱工程合法 | `DraftValidityAndModificationTests`、真 Tk 舊錯誤取消／切換／保存前收尾 |
| 基本資料與求解準備分開報告 | `application/project_checks.py:check_project` 先基本再準備；`main.py:validate_data` 分開基本錯誤／warning／準備及影響範圍，舊 bool 仍只代表基本合法 | Main validation、readiness、真 Tk 報告文字 |
| 驗證資料與計算前必須共用同一檢查報告 | `ProjectCheckReport`、Main 的 `_current_project_check`／`_check_calculation_basics`／`_check_calculation_preparation`；四入口讀當前資料，成功才 register snapshot；全案仍重檢 own 條件 | 四入口、navigation／transactions／公開 builder／registry 回歸 |
| 計算準備問題只阻擋受影響的操作 | `project_solver_readiness.py:CalculationOperation`／`ScopedReadinessIssue`／`scoped_check` 以 operation、ID、zone 建 scope；`ProjectCheckReport.blockers`／`can_execute` 套用 A 矩陣 | `ProjectOperationScopeTests`、四入口、single-support 真 builder／preflight 回歸 |

準備報告在已完成基本驗證後使用 `SupportInputBuilder._build_zone`，不從協調器呼回公開 builder 的基本 gate。獨立 `ProjectSolverReadiness.check` 及公開 builders 的既有呼叫相容性保留。

四入口為 Main 的 `_open_waler_solver`、`_open_waler_global_solver`、`_open_single_support_solver`、`_open_support_solver`。選取／確認後再驗證當前資料；圍令輸入若在 modal 期間改變，要求重開。單支支撐沿既有成果容器、固定鄰支與 `preflight_single_support`，不把固定鄰支的自動目標當成本次搜尋 gate。

## 29 個 Scenario 對照

測試模組均位於 `tests/`。每列是實作與測試證據，不代表新增 29 個 test methods。新增行為集中在 `test_validation_levels.py`、`test_validation_operation_entries.py`、`test_validation_levels_gui.py`，而非分散新增到 tasks 原先預估的兩份測試模組；沿用前置案測試驗證未變契約。

### engineering-member-draft-editing（13）

| Scenario | 測試證據 |
| --- | --- |
| S5 手動完成兩端交換 | draft `test_final_endpoints_are_compared_to_each_other`；transactions `test_s5_manual_reversal_preserves_stations_side_and_other_members` |
| 以同次新長度檢查斷點 | draft `test_joints_use_new_length_and_never_submit_a_partial_row`；GUI 新長度／原值不變測試 |
| 多項輸入失敗 | draft `test_bad_geometry_does_not_manufacture_a_joint_range`、`test_local_errors_are_reported_together_and_no_solver_gate_is_added` |
| 未完成構件可逐步補完 | draft `test_unchanged_incomplete_fields_can_be_filled_gradually` |
| 雙路群組可逐筆解除 | draft `test_double_supports_can_be_edited_one_lane_at_a_time`；GUI `test_two_lane_detach_and_jack_changes_allow_sequential_application`；全案 basic-error 矩陣 |
| 雙路Jack設定可逐筆改成相同配置 | 同上；`test_project_validation_rules.test_shared_count_and_full_target_multiset_must_match`；own 柱位／斷點仍保留各 lane 語意 |
| 座標齊全的零長構件 | own `test_all_three_member_types_reject_zero_length`，覆蓋 Waler／Strut／Brace |
| 柱位與托梁位置的含端點邊界 | own `test_column_and_beam_bounds_use_same_final_geometry`，含 -1、0、L、L+1、小數及重複位置 |
| 同次縮短與位置修改 | 同上；真 Tk `test_complete_draft_rejects_overrun_and_accepts_joint_geometry_correction` |
| 不能解析長度時仍回報確定問題 | own `test_unknown_length_never_uses_old_length`；既有多錯誤／無效幾何測試 |
| 已有不合理值需要同筆修正 | `test_editing_remark_requires_fixing_known_own_error_then_cancel_can_leave`；真 Tk 完整草稿。Strut 實際沒有 Remark，採既有 `AssociatedColumnIDs` 描述性欄位驗證同樣整筆契約，未新增工程欄位 |
| 舊問題不是新修改 | `test_existing_invalid_values_are_not_pending_modifications`、兩項等價數字／複合表示 no-op 測試；真 Tk 舊非法值 |
| 取消後可離開非法舊資料 | 上述描述性編輯／取消測試；真 Tk `test_old_invalid_form_can_cancel_switch_and_finish_save_without_guard_loop`；保存／navigation 回歸 |

### main-project-validation（16）

| Scenario | 測試證據 |
| --- | --- |
| 未分區仍可驗證基本資料 | readiness `test_missing_zoning_is_preparation_only`；scope `test_missing_zoning_and_other_zone_direction_are_local_preparation` |
| 幾何或區域不符合求解條件 | readiness geometry 與實際 builder 拒絕／有效 local regions；scope shared 長差／投影 |
| 庫存為零仍有料長 | scope `test_waler_material_is_scoped_and_qty_zero_still_purchasable`；readiness RC／blank／料長 |
| 有準備問題不宣稱所有計算就緒 | 真 Tk `test_report_marks_affected_operation_and_only_blocks_support`；Main 準備 warning／空案文字 |
| 未按驗證也同樣拒絕 | entries `test_basic_errors_block_all_four_entries_without_snapshot`；Main 四入口相同無關基本錯誤 |
| 非Main入口仍重檢本構件 | own `test_formal_data_from_other_entry_is_rechecked`；Main `test_public_builders_enforce_full_project_rule_for_other_selected_member` 及公開 builder 回歸 |
| 修正後不沿用舊報告 | scope `test_report_is_read_only_never_searches_and_requires_fresh_input`；entries modal mutation 重新判定，回合法後可開啟 |
| 草稿與選取取消不產生計算 | entries `test_target_selection_cancel_creates_no_snapshot`；draft navigation 非法／stay／child-dialog／pending 與 GUI 守衛 |
| 重複檢查不改工程狀態 | scope read-only 深度比對／不搜尋與材料算術；entries `test_support_target_problem_allows_both_waler_entries_without_mutating_state`；既有 readonly |
| 支撐目標不存在仍可算圍令 | scope `test_support_preparation_does_not_block_walers_or_fixed_neighbor_targets`；兩個 Main 圍令入口及真 Tk |
| 未分區不阻擋其他合法分區 | scope missing-zoning；entries `test_other_zone_preparation_does_not_block_selected_zone` |
| 分區混向只阻擋相關支撐計算 | scope missing-zoning／other-zone-direction；readiness 原 geometry 錯誤格式 |
| 材料準備依本次參與範圍 | scope waler 材料矩陣；entries `test_missing_waler_lengths_block_only_selected_or_global` |
| 固定鄰支不套自動目標gate | entries `test_fixed_neighbor_target_does_not_block_single_support` 使用真 builder／preflight；scope 固定鄰支無料長；single-support input／dialog 鄰支資格、布局及間距回歸 |
| 基本錯誤仍阻擋無關計算 | scope `test_any_basic_error_blocks_all_operations_before_preparation`；四入口／高程 gate／方向／shared partner 基本規則 |
| 無目標與零庫存邊界 | report missing-target／empty／RC、entries cancel、Main 空案、readiness 空白材料與 Qty0 |

## Design 與 task group 對照

| 範圍 | 完成證據 |
| --- | --- |
| 0.1～0.2 | 前置 archive／主規格標題；基線 50 通過；保護檔案 hash 不變 |
| D1／1.1～1.2 | 共用 predicates、編輯與全案模式分開；新幾何、雙路逐筆、交易與 ID 引用同步回歸 |
| D4／1.3 | 修改與合法性分開；等價數字、三槽空值、目標順序、非法 raw 及取消／no-op |
| D2、D3／2.1～2.2 | frozen report、typed scope；基本優先、A 矩陣、唯讀、不搜尋／材料算術 |
| D5／2.3 | 兩層 boundary、公開 builders、readiness 相容與單向準備核心 |
| D2～D4／3.1～3.4 | 真正 Main 四入口控制流程；snapshot 延後；取消、modal mutation、fresh rebuild、registry／navigation／Jack 回歸 |
| D1～D4／3.5 | 真 Tk、鍵盤原樣重跑、disposable fixture 手動驗收，見下方紀錄 |
| D5／4.1 | `docs/WORKFLOW.md` 兩層流程與準備範圍；`docs/ARCHITECTURE.md` report owner／依賴及唯一正式狀態 |
| 4.2～4.3 | final regression、逐條 Requirement／Scenario mapping 與本案 strict validation |

## 測試結果與限制

使用 `.venv/Scripts/python.exe -B -X utf8 -m unittest ... -v`。runner 只保留 stdout／stderr 及實際 exit code，log 位於 `tmp/separate_member_and_project_validation/`。批次有重疊，不能相加當成不重複測試數。

| log | 結果 | 範圍／備註 |
| --- | --- | --- |
| `baseline.log` | 50 通過，0 skip | 實作前 focused 基線 |
| `final-core.log` | 267 通過，0 skip | draft／transactions／navigation、validation／readiness、四入口、公開 builders、single-support input、高程 gate、registry、file controls、no-op、Application／Presentation boundary |
| `final-own.log` | 97 通過，0 skip | 最後等價複合輸入 no-op 修正後，直接受影響範圍與相鄰交易／驗證／入口 |
| `gui-focused.log` | 30 通過，0 skip | 真 Tk：新增3、draft14、single-support dialog13；含 real worker、整組計算後單支重算、save/load 與 export |
| `gui-final.log` | 44 執行，43 通過、1 失敗，0 skip | 原有 `test_guard_keyboard_enter_applies_and_escape_stays` 對話框 3 秒逾時；其餘新增 GUI、Jack、工程編輯與 layout 通過。此批不能記為全數通過 |
| `gui-keyboard-recheck.log` | 4 通過，0 skip | 停止手動視窗操作後，原鍵盤測試原樣隔離重跑，連同新增真 Tk 3 項全通過；未降低 assertion／延長 timeout／修改該測試或守衛 |

GUI 逾時未穩定重現；同一鍵盤測試在先前 30 項批次及隔離重跑均通過。混合批次開始時另有手動 QA 視窗操作，焦點干擾是可能原因，尚無證據可斷言根因。保留失敗與重跑 log，不將 timeout 或 skip 當成通過；沒有留下可重現的功能失敗。

手動使用記憶體 disposable fixture 及真實 `SupportInputApp`，沒有開啟／保存 Y05／Y29：

1. 柱位12000、長度10000，套用拒絕；原正式值不變，保留未套用與文字問題，狀態文字與套用／取消可操作。
2. 改為7000沿實際 apply path 採用；`manual-applied.json` 確認正式柱位7000、modified=false。
3. 目標99的驗證報告顯示基本合法、計算準備、不代表全部計算可執行及 S1／支撐自動計算的影響範圍，文字與按鈕可讀。
4. W1 共用準備判定通過；手動 harness 明示不啟動搜尋。S1 阻擋由新增真 Tk 測試確認 solver dialog 未建立；未將未目視的 S1 報告宣稱為手動目視通過。
5. QA 視窗已關閉，沒有寫入專案檔；系統顯示設定未變，沒有新增 DPI 倍率驗收主張。

報告只判定輸入及既有準備規則，不試算材料可達性、不保證有解。最終 arithmetic／layout／鄰支與 Run／adoption stale guards 仍由原流程負責。沒有跑全 repository 的無關 DXF／Solver 搜尋套件；使用範圍回歸及 boundary tests，未修改搜尋規則。

## 可重跑命令

以下為各批次對應命令。真 Tk 批次需要互動桌面，執行期間避免其他視窗焦點操作。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m unittest tests.test_validation_levels tests.test_validation_operation_entries tests.test_engineering_member_draft tests.test_engineering_member_draft_transactions tests.test_engineering_member_draft_navigation tests.test_main_project_validation tests.test_project_validation tests.test_project_validation_rules tests.test_project_solver_readiness tests.test_solver_input_builder tests.test_single_support_input tests.test_solver_dialog_operation_gate tests.test_solver_operation_registry tests.test_elevation_calculation_gates tests.test_main_window_project_controls tests.test_main_project_editing tests.test_project_navigation_guard tests.test_engineering_edit_transactions tests.test_engineering_edit_cache tests.test_elevation_edit_transactions tests.test_project_state_transactions tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -v

.venv/Scripts/python.exe -B -X utf8 -m unittest tests.test_validation_levels tests.test_validation_operation_entries tests.test_engineering_member_draft_transactions tests.test_main_project_validation tests.test_engineering_edit_transactions tests.test_project_solver_readiness tests.test_main_project_editing -v

.venv/Scripts/python.exe -B -X utf8 -m unittest tests.test_validation_levels_gui tests.test_engineering_member_draft_gui tests.test_single_support_dialog -v

.venv/Scripts/python.exe -B -X utf8 -m unittest tests.test_validation_levels_gui tests.test_engineering_member_draft_gui tests.test_support_jack_settings_gui tests.test_engineering_edit_gui tests.test_main_window_layout_smoke -v

.venv/Scripts/python.exe -B -X utf8 -m unittest tests.test_engineering_member_draft_gui.EngineeringMemberDraftGuiTests.test_guard_keyboard_enter_applies_and_escape_stays tests.test_validation_levels_gui -v

openspec validate separate-member-and-project-validation --strict
```

## Issues 與後續

- **CRITICAL**：無未完成需求／task 或可重現實作阻擋。
- **WARNING**：無已確認的 spec／design 偏離；GUI 批次逾時與未確定根因完整保留，原樣重跑通過。
- **SUGGESTION**：後續 GUI 回歸保持單一互動焦點；若再現鍵盤逾時，依 unchanged test 與 log 追查焦點／modal 時序，不放寬 assertion。

實作驗證階段未執行本案主規格同步或封存；後續封存記錄如下。

## 封存結果（2026-10-20）

使用者明確要求封存後，已確認 4/4 artifacts、16/16 tasks 完成，並沿 archive workflow 執行：

- 同步 `engineering-member-draft-editing` 與 `main-project-validation`：修改 2 項、新增 3 項 Requirement，全部 29 個 delta scenarios 與主規格一致；保留其他 13 項既有 Requirement、全部原有情境及 Purpose，只調整相關閱讀導航。
- `openspec validate separate-member-and-project-validation --strict` 通過；`openspec validate --specs --strict --no-interactive` 為 54 passed、0 failed。一般長文字 INFO 不影響有效性。
- 移至 `openspec/changes/archive/2026-10-20-separate-member-and-project-validation/`，保留 `.openspec.yaml` 與全部 artifacts。
- 專案 development-history updater 回傳 `updated`，已新增 `docs/DEVELOPMENT_HISTORY.md` 封存條目。
- 封存期間未重跑 production tests、未改 production／tests／專案原檔；另以 296 個檔案 hash 確認同步範圍以外的工程程式、測試、其他主規格與標色案未變動。實作階段的 GUI 逾時與原樣重跑結果仍保留在前文。
