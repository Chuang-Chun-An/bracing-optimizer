# unify-result-history-and-validation 實作驗證紀錄

## 閱讀導航

- **現在必讀**：驗證狀態、關鍵行為與限制。
- **實作前閱讀**：本 change 的 proposal／design D1–D9／各 delta；本頁僅記錄證據，不修改規格。
- **需要時再讀**：逐條 Requirement 對照與測試 logs。

## 驗證狀態

- 規格：15 capabilities、72 Requirement 標題（含移除覆蓋確認）及 274 scenarios 已對照。
- `openspec validate unify-result-history-and-validation --strict`：通過。
- 完整 `unittest discover -s tests -v`：GUI 舊預期／fixture 修正後重新執行中，UTF-8 log 為 `tmp/result-history-final-complete.log`，完成後補入結果。
- 不進行主規格 sync、其他 change 修改、archive 或 Git state mutation。

## 關鍵行為與取代查核

- 四類有效計算採用皆追加批次、保留舊案及直接選用；同一 event 不重複。
- 改選只使組合 pending；實質輸入修改使全部驗證 pending，不啟動 evaluator。純改名／備註／no-op 保留目前證明。
- 人工確認保留 plan／batch／選用，更新人工修改時間；不更新求解時間或全套組合判定。
- 目前輸入驗證所有已存方案；完整幾何不 bridge 缺失中間構件；500 通過、499.9 失敗；多 Jack／shared 全實體 Cartesian pairs。
- 舊／新入口順序對同一當前工程及選用給同一結論；numeric unresolved 不假造 0、不掩蓋其他可確定 boundary。
- 舊換料 issue 重驗、regroup、來源 consolidation runtime 路徑已移除；D4 的設定／工程／材料／人工／單支路徑均接統一 ownership。
- D8 的 11 條舊成果衝突契約逐條以其對應 delta 及下列證據核對；設定清冊、入口、resolver、寬度比較、匯入與 Review 隔離維持。
- 凍結 schema 4 fixtures 是修改前的輸入：相同 retained set 跨容器轉同一既有批次、不同 set 分開；非法原結構仍拒絕。schema 5 不寫 retained 欄位，support_design_settings v1 原樣保留。
- 主／獨立預覽、圖片、Excel、兩種 DXF 輸出讀同一目前狀態；pending／invalid／incomplete 可輸出，壞引用／非有限／不可定位及 audit 失敗仍沿原原子保護。

## 測試證據

- `tmp/result-history-all-gui-current.log`：真實 Tcl/Tk 的 27 項視窗測試通過（候選共用面板、650px 視窗、雙頁籤、單支支撐、工程草稿）。
- `tmp/result-history-focused-current.log`：137 項通過，1 項略過；最終完整測試另列 skip 原因。
- `tmp/result-history-final-focused.log`：236 項，僅一個舊測試以內部表示比較而失敗；已改驗正式成果／選用／批次／快取及 owner identity，該模組 10 項重跑通過。
- `test_result_validation_engineering + test_result_validation + test_result_history_actions`：27 項通過，含 unresolved boundary 不遮蔽後續已知違規。
- `test_history_input_changes + test_support_design_regrouping + test_engineering_result_changes`：32 項通過，含純改名目前原因與保留歷史；拆出舊 fixture 時同步修正 visibility 的未知 member 引用，未放寬 loader。
- 先前 persistence、transaction、CAD、Solver、export 近距離回歸均已執行；`tmp/result-history-final-full.log` 在最終邊界修正後中止；全量驗證以新啟動的 `tmp/result-history-final-complete.log` 為準。

- 最終補修後：輸出 35 項通過、真實 Tk 成果視窗 6 項通過、架構與交易／保留／驗證 47 項通過。

- 完整回歸第一次跑完 2,777 項：10 個舊 GUI 預期／fixture 失敗、1 個缺少外部 fixture 的 skip。已定位並改為正式保留／pending 契約，修正 W10 正式 owner fixture 及 immutable snapshot 的值比較。受影響 60 項真實 GUI／採用／DXF 測試重跑全部通過（`tmp/result-history-final-repairs.log`）。未刪測試或降低工程規則，最後全量重跑中。

## 完整度與一致性

目前剩下完整回歸及最後驗證勾選；README／ARCHITECTURE／WORKFLOW／SOLVER 的成果政策與保存說明已更新，重複舊段落一併改正。完成前不將規劃完成視為實作完成。工程硬限制、評分、搜尋數量／階段／seed 未為本 change 修改。Domain 文件不新增硬規則。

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

