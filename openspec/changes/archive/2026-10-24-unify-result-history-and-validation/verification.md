# unify-result-history-and-validation 實作驗證

## 閱讀導航

- **P0 現在必讀**：「驗證結果」「已確認行為」「已知限制」。
- **P1 實作前閱讀**：本 change 的 proposal、design D1～D9 及相關 delta；本頁記錄已完成的實作證據，不替代規格。
- **P2 需要時再讀**：「實作定位」「逐條 Requirement 對照」及完整測試 log，可先跳過其他 capability 的細節。

## 驗證結果

| 面向 | 結果 |
|---|---|
| 完整度 | 50／50 tasks；15 capabilities、72 Requirement 標題（含移除覆蓋確認）與 274 scenarios 已核對 |
| 正確性 | 2,777 項完整回歸，0 failures／0 errors、1 skipped；其餘 2,776 項通過 |
| 一致性 | 逐構件唯一排列／選用、目前驗證、staged transaction 與 D1～D9 一致；沒有改動工程硬限制或搜尋政策 |
| OpenSpec | `openspec validate unify-result-history-and-validation --strict` 通過 |

結論：本 change 的實作與驗證完成，沒有阻擋交付的 CRITICAL；尚未 sync／archive，也未修改其他 change。

## 測試證據

- 最終命令：`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`，exit code 0；log 為 `tmp/result-history-final-complete.log`。實際執行 Tcl/Tk，沒有因 sandbox 略過 GUI。
- 完整回歸先前發現的 8 個舊 GUI 確認預期及 2 個 fixture 問題已修正；受影響 60 項重跑通過，並再次執行上述完整回歸。沒有刪除測試、降低 assertion 或放寬工程門檻。
- 輸出近距離 35 項通過，真實成果視窗 6 項通過，架構／交易／保留／驗證近距離 47 項通過；最後全量亦涵蓋它們。
- 凍結 schema 4 fixtures、legacy retained source 結構拒絕、schema 5 完整往返、Project／Review 設定隔離與無隱式 evaluator 均有回歸證據。
- 受影響 tracked files 的 `git diff --check` 通過。

## 已確認行為

- 單支圍令／支撐共用候選列表、單一圖塊與明確套用面板。最多顯示五案，首列預選；計算、記憶載入、預覽與取消不提交，套用只加入選中一案。
- 四類有效採用皆追加批次與逐構件方案、直接選用新案及保留舊案。同一 event 不重複；另次計算即使排列相同仍留下新紀錄。
- 雙頁籤列出全部 Waler／Strut，包括未算者與 RC 不適用；方案數、批次現存數及目前使用數取自同一模型。改選只讓組合 pending，沒有自動搜尋／完整驗證。
- 實質工程、材料、庫存、分區、高程等修改保留全部方案與勾選，全部驗證 pending；純改名、備註及 no-op 不重驗。必要草稿、取消、stale、CAD ACK 與 projection guards 保持。
- 人工確認覆寫原 plan／batch，保持原選用、更新人工修改時間，不新增計算批次或更新求解時間。只評估 draft 必要範圍，不執行完整組合驗證。
- 只有成功加入新成果及明確結果驗證按鈕執行完整驗證；檢查全部已存方案及目前完整幾何組合。缺 B 不 bridge A／C，500 通過、499.9 失敗，shared／多 Jack 使用全部實體 Cartesian pairs；numeric unresolved 不假造 0，也不掩蓋其他可確定 boundary。
- 刪除只移除該構件全部歷史、選用及正式引用，修剪空批次；存留 shared partner 保留。改名轉移 typed references／proof，歷史來源文字不全文取代。
- D4 全部列明 paths 已移除換料立即 issue 重驗、regroup、runtime source consolidation。D8 的 11 條衝突成果契約依對應 delta 逐條核對；v1／legacy 成果政策一致。
- 舊 `retained_design_source` 只留在 schema 4 結構讀取與 adapter；同 set 全範圍轉同一既有批次，不同 set 保持獨立。schema 5 不寫該欄位；`support_design_settings` v1、resolver、入口、寬度比較、匯入交接及 Review 隔離維持。
- 主／獨立預覽、圖片、Excel 與兩種 DXF 讀同一目前狀態。pending／invalid／incomplete 可附狀態輸出；缺原因明示、不重驗、不換尾塊或縮放排列。壞引用、非有限、不可定位及 audit 失敗仍沿原原子檔案保護。
- README／ARCHITECTURE／WORKFLOW／SOLVER 已更新 ownership、驗證與保存 truth，重複的舊清除／覆蓋段落一併改正；本 change 沒有修改 Domain 硬規則、scoring、候選數、beam、seed 或搜尋階段。

## 已知限制

- **WARNING（測試環境）**：`test_dxf_saveas_minimal_repro.DXFSaveasMinimalReproTests.test_compare_source_saveas_dimension_block_and_full_export` 因缺少專案根目錄的外部 `source_配置標註.dxf` fixture 略過。沒有以其他檔案替代或降低 assertion；本 change 的 DXF export／atomic failure 測試有實際執行並通過。
- `add-support-design-zones-and-forms` 已實作但仍 active、未由本次 archive／sync；其舊成果政策已由本 change 的實作取代，設定功能保持。本次不修改其 artifacts；後續規格整合須採本 change 的目標成果政策，避免舊 delta 覆蓋新政策。
- 本次沒有猜補已遺失的舊計算歷史，也不提供把 schema 5 歷史降版丟回舊格式的工具；相容與回復邊界依 design D7。

## 實作定位

- 唯一方案／批次：`bracing_optimizer/application/result_history.py:68`、`:174`。
- 統一輸入 effects／改名：`bracing_optimizer/application/history_input_changes.py:20`、`:103`。
- snapshot／原子發布：`bracing_optimizer/application/result_validation.py:96`；目前 context：`result_validation_context.py:27`；單支／組合評估：`result_validation_engineering.py:25`、`:80`。
- 人工同案覆寫：`bracing_optimizer/application/manual_result_history.py:57`、`:96`。
- 四類採用：`project_results.py:577`、`:723`，以及 single support adoption／zone store；Main 自動驗證：`main.py:4117`；明確改選：`main.py:6029`、`:6041`。
- 共用候選 UI：`bracing_optimizer/presentation/dialogs/candidate_panel.py:6`；雙頁籤：`presentation/result_history_panel.py:9`。
- 舊檔適配：`result_history_projection.py:47`、`result_history_persistence.py:5`；Project hydrate／save：`project_service.py:405`、`:462`；原結構入口：`infrastructure/project_persistence.py:243`。
- 狀態呈現：`application/result_status.py:17`、`:39`；DXF terminal adapter：`infrastructure/dxf_result_export.py:1990`。

## 逐條 Requirement 對照

### dxf-result-export

實作：`bracing_optimizer/infrastructure/dxf_result_export.py:export_results_to_dxf／_draw_validation_status／_validate_status／_write_clean_export`。

測試：`tests/test_dxf_result_export.py、tests/test_result_history_delivery.py`。

- 共同的結果範圍與失敗安全（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 不合法配置在專用警告圖層標示（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 兩種 DXF 匯出模式使用相同警告契約（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

### engineering-input-change-impact

實作：`bracing_optimizer/application/history_input_changes.py:stage_history_input_change／prepare_member_deletion／rename_history；engineering_input_editing.py；main.py 的工程交易`。

測試：`tests/test_history_input_changes.py、test_engineering_result_changes.py、test_engineering_edit_transactions.py、test_cad_builder_integration.py`。

- 先驗證完整修改並識別無變更（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 依修改前後的有效相依輸入決定影響（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 雙路支撐依共同布局單位處理（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 有成果變更時先顯示實際影響（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 取消與未接受的修改保留正式狀態（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 確認須提交仍有效的同一份影響計畫（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 真正刪除才移除全部構件歷史（ADDED Requirements）：已對照上述實作與相關 scenario 測試。

### excel-result-export

實作：`bracing_optimizer/application/project_results.py:collect_visible_material_details／collect_visible_export_legality；infrastructure/excel_result_export.py:ExcelResultExporter`。

測試：`tests/test_excel_result_export.py、tests/test_result_history_delivery.py`。

- 每筆匯出配置包含合法性欄位（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- Excel 匯出沿用正式結果合法性（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

### global-waler-result-adoption

實作：`bracing_optimizer/application/project_results.py:stage_waler_global_result；main.py:_apply_waler_global_result／_schedule_result_validation`。

測試：`tests/test_waler_global_apply.py、test_interface_presentation.py、test_solver_dialog_operation_gate.py`。

- 人工修改成果須於求解前確認覆蓋（REMOVED Requirements）：已對照上述實作與相關 scenario 測試。
- 合法全域結果須立即自動採用（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 部分輸入變更不清除無關單支方案（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 原全域選擇的結論不得冒充目前結論（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 工程修改後晚到的全域結果不得採用（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

### member-elevation-connections

實作：`bracing_optimizer/application/result_validation_context.py:CurrentResultContext；result_validation_engineering.py:validate_plan／validate_combination；history_input_changes.py`。

測試：`tests/test_result_validation_engineering.py、test_member_elevation_workflows.py、test_elevation_edit_transactions.py、test_elevation_calculation_gates.py`。

- 全案驗證與所有計算入口必須一致（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 高程修改須依有效相依影響確認及提交（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 歷史成果保留但不得冒充已依高程驗證（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

### partial-result-lifecycle

實作：`bracing_optimizer/application/result_history.py；history_input_changes.py；result_status.py；main.py 的 runtime barrier／cache／renderer`。

測試：`tests/test_engineering_result_lifecycle.py、test_history_input_changes.py、test_result_validation.py、test_support_comparison_provenance.py`。

- 單支布局與整體判定分開（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 缺失支撐不使其餘布局消失（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 所有畫面及輸出使用同一成果狀態（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 有成果 effects 才使全部 Solver snapshot 失效（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 兩類 runtime 快取只在接受成果 effects 後清空（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 修改與保存不偽造計算時間（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 設計分區變更必須保留每個方案的身分與布局（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 材料同步不得偽造重新計算結論（ADDED Requirements）：已對照上述實作與相關 scenario 測試。

### project-schema-compatibility

實作：`bracing_optimizer/application/result_history.py:from_data；result_history_projection.py:import_legacy_items；result_history_persistence.py:migrate_result_payload；project_service.py；infrastructure/project_persistence.py`。

測試：`tests/test_result_history_contract.py、test_result_history_delivery.py、test_result_history_legacy_fixtures.py、test_project_persistence.py、test_project_service.py、test_support_design_roundtrip.py`。

- 以版本上限與現行結構共同判斷是否可載入（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 成功儲存一律寫入現行版本（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 新格式成果一致性與工程合法性必須分開（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 選用成果狀態可保存且不重驗載入（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 部分成果仍須通過來源與完整 shared 結構驗證（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 歷史格式須保存唯一方案批次與選用（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 舊格式多選衝突不得默默丟失（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 設計設定必須完整往返且不得推測舊分組（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 缺設定區塊的專案必須保留 legacy 編輯模式（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 材料問題與分區保留狀態不得被當成檔案毀損（ADDED Requirements）：已對照上述實作與相關 scenario 測試。

### rc-waler-optimization-exclusion

實作：`bracing_optimizer/application/project_results.py 的新批次採用；result_validation_engineering.py:validate_plan／validate_combination；main.py 的 non-RC solve scope`。

測試：`tests/test_waler_global_apply.py、test_main_project_editing.py、test_support_waler_type_rules.py`。

- Global Waler workflow 必須排除 RC Waler（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- Waler 材料切換必須使既有 Solver state 失效（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

### result-history-selection

實作：`bracing_optimizer/application/result_history.py:adopt／select／select_batch／overwrite／delete_member；presentation/result_history_panel.py；main.py:_select_history_plan／_select_history_batch`。

測試：`tests/test_result_history.py、test_result_history_actions.py、test_result_history_ui.py、test_history_input_changes.py`。

- 每次成功加入累積方案並直接勾選（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 結果頁提供構件總覽及計算紀錄（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 切換方案只提示重新驗證（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 整批選用只更新該批現存涵蓋構件（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 人工確認覆寫原方案而不新增歷史（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 刪除構件清除其全部歷史並修正批次引用（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 新增選用與顯示須維持原子性（ADDED Requirements）：已對照上述實作與相關 scenario 測試。

### result-validation

實作：`bracing_optimizer/application/result_validation.py:ValidateProjectResults／ensure_validation_fresh；result_validation_engineering.py；result_status.py；main.py:_schedule_result_validation`。

測試：`tests/test_result_validation.py、test_result_validation_engineering.py、test_result_history_actions.py、test_result_history_delivery.py`。

- 只有加入成果與明確按鈕觸發完整驗證（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 工程輸入修改統一標示待驗證（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 各方案依目前輸入驗證而不修改排列（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 組合依目前勾選及完整幾何檢查（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 缺少中間方案不得跨越比較（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 只呈現目前狀態與完整原因（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 驗證不得改變方案與選用或宣稱重新最佳化（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 過時驗證不得覆蓋目前狀態（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 所有輸出使用同一當前驗證投影（ADDED Requirements）：已對照上述實作與相關 scenario 測試。

### single-support-reoptimization

實作：`bracing_optimizer/application/single_support_input.py:SingleSupportInputBuilder；single_support_adoption.py:stage_single_support_adoption；main.py:_open_single_support_solver／_apply_single_support_result`。

測試：`tests/test_single_support_input.py、test_single_support_adoption.py、test_single_support_dialog.py、test_initial_single_support.py、test_initial_single_support_y1a.py`。

- 只重算指定支撐或完整雙路單位（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 套用前必須確認目前工程與鄰支快照（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 採用只替換目標並更新衍生資訊（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 局部檢核不得冒充完整分區最佳解（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 局部檢核不保存且沿用既有成果保存契約（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 首次成果須以既有格式保存並可接續（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

### single-waler-candidate-selection

實作：`bracing_optimizer/presentation/dialogs/candidate_panel.py；waler_solver_dialog.py；single_support_solver_dialog.py；main.py:_open_waler_solver／_store_waler_result`。

測試：`tests/test_result_history_ui.py、test_solver_dialog_close_policy.py、test_solver_dialog_operation_gate.py、test_waler_forbidden_points.py`。

- 候選視窗沿用單支支撐的操作（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 只有明確套用才新增一個正式方案（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 預覽與未採用操作不得改正式成果（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 候選採用須使用仍有效的輸入（ADDED Requirements）：已對照上述實作與相關 scenario 測試。

### support-design-zone-settings

實作：`bracing_optimizer/application/support_design_editing.py:_prepare_results；support_design_result_changes.py:stage_design_result_changes；material_spec_editing.py:_staged_outcome → stage_history_input_change`。

測試：`tests/test_support_design_result_changes.py、test_support_design_regrouping.py、test_support_design_editing.py、test_support_design_integration.py、test_support_design_runtime.py、test_support_design_entry_gui.py`。

- 設定必須以完整草稿一次套用（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 材料變更必須同步既有成果（ADDED Requirements）：已對照上述實作與相關 scenario 測試。
- 專案模式必須以設定區塊明確分流（ADDED Requirements）：已對照上述實作與相關 scenario 測試。

### support-editor-result-mutation

實作：`bracing_optimizer/application/plan_editing.py:SupportPlanEditing.stage_edit；manual_result_history.py:stage_support_history_edit；main.py:_adopt_support_plan_edit`。

測試：`tests/test_plan_editing.py、test_support_design_regrouping.py、test_project_navigation_guard.py、test_interface_presentation.py`。

- Support 人工修改只在確認後提交（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。
- 部分分區可編輯保留的單支布局（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

### waler-editor-result-mutation

實作：`bracing_optimizer/application/manual_result_history.py:stage_waler_history_edit；plan_editing.py:WalerPlanEditing；main.py 的 Editor confirm 交易`。

測試：`tests/test_plan_editing.py、test_result_history_actions.py、test_project_navigation_guard.py、test_waler_plan_evaluation_characterization.py`。

- 只有確認才提交圍令修改（MODIFIED Requirements）：已對照上述實作與相關 scenario 測試。

