# add-support-design-zones-and-forms 驗證紀錄

## 閱讀導航

- **P0 現在必讀（2 項）**：完成狀態、全量測試與基線限制。
- **P1 實作前閱讀**：需求對照表、交易與保存邊界。
- **P2 需要時再讀**：原始測試紀錄、基線重現腳本與 source fingerprints。可先跳過逐一 traceback。

## 完成狀態

本 change 的雙入口、分區／型式、材料同步、改派、保存與 legacy 分流已實作。以 openspec-verify-change 對照 proposal、design D1～D9、五份 delta specs 的 **22 條 requirement／81 個 scenario**；不含舊專案導入、第二次 DXF 匯入、新輸出欄位或 archive。

| 維度 | 結果 |
|---|---|
| Completeness | 功能、文件及驗證任務已完成，tasks 最終為 44/44 |
| Correctness | 五份 delta specs 均有實作與測試證據，沒有本 change 的未解決失敗 |
| Coherence | 兩 owner 分離、既有工程 gate、原子提交與 schema 4／row contract 維持 |

**全案測試尚未全綠。** 全量首輪有既有失敗，且執行期間的 Main 更新造成部分原始碼檢查行號失配；全部失敗群組已在固定版本的新程序重跑。剩餘 **14 errors／2 failures** 在 apply 前 Main／Review snapshot 備份下均可重現，沒有只在目前版本失敗的案例。未刪除或降低這些測試的 assertions。

## 需求與實作對照

| Delta spec | Requirement／Scenario | 主要實作 | 驗證證據 |
|---|---:|---|---|
| support-design-zone-settings | 11／38 | `domain/support_design.py`、共用 `SupportDesignSettingsDialog`、Main／Review adapters、`support_design_import.py` | `test_support_design_settings`、`test_support_design_editing`、`test_support_design_settings_gui`、`test_support_design_entry_gui`、`test_dxf_review_design_zones`、`test_support_design_integration` |
| engineering-input-change-impact | 1／8 | `support_design_editing.py`、`engineering_input_editing.py`、Main 的兩種提交入口 | 材料／混合幾何修改、legacy 清除對照、整筆草稿三選、結果確認取消與 stale baseline、實際 inline 分區 GUI |
| partial-result-lifecycle | 3／8 | `support_design_result_changes.py`、`support_design_sources.py`、`project_results.py`、人工／單支採用 | 隱藏／人工／多方案同步、雙路跨區與修回、同來源視圖、來源不混合、全部 snapshot stale 與 cache clone 現行材料 |
| main-project-validation | 2／8 | resolver、`SupportInputBuilder`、既有 project_checks／readiness 消費路徑 | 空材料 fallback、未選型式、其他區未準備不擋本區、跨區唯讀診斷與原方向／排序／Jack 回歸 |
| project-schema-compatibility | 5／19 | `ProjectService`、`ProjectSerializer`、Review 序列化／既有 recovery matching port | Save／Save As／Open、新空 v1／legacy 缺省、invalid 材料成果、跨區來源、完整 shared／piles、來源恢復、清冊撞號與失敗重試 |

### 交易與保存邊界

- Review 的高程旁入口與 Main 單支配置左側入口，實際開啟同一兩頁元件；各自提交只更新自己的 owner。GUI 測試包含 1024×768 可操作範圍、左右清單多選、取消及失效指派移出。
- Main 的設定提交與分區欄位提交共用 Application 設計交易。分區草稿立即投影型式／材料，正式資料在套用前不變；重新 staging 不因隨機保留容器 ID 而重複確認。
- 材料同步保留全部方案的排列、Jack、Gap、接點、來源、visibility 與時間，只更新材料問題；保存分數標示未重新最佳化。實際長度／柱位／Jack／shared 契約變更與 legacy 換料仍沿原清除政策。
- 雙路暫時跨區可保存，計算仍拒絕。Persistence 的 v1 結構投影只延後設計一致性，仍對原資料驗證完整 lanes、ordered pieces、Jack placements、piles 與來源關聯；沒有放寬計算 Domain 規則。
- 首次附加保留既有清冊，先保留本批未撞號 ID 才替撞號配置新 ID；分區重名整筆拒絕並回 Review 修正。取代採用完整 Review 清冊。Project 新 ID 與 Review 原 ID 各自保存，不在 Save／Open 再映射。
- Main 寬度只讀明確且未 stale 的 Project→DXF binding；缺來源顯示無法比較。>1 mm 黃色差異不進入工程 verdict、確認或計算 gate，也不回寫來源幾何。
- 所有新專案有空 v1。缺區塊 legacy 保持缺省，Main 入口隱藏、Review 新入口停用並提示；原自由分區、逐支材料及原匯入保留。非法 present 區塊與模式矛盾會拒絕。

## 測試紀錄

| 執行 | 結果 | 紀錄 |
|---|---|---|
| 功能／GUI／既有整筆工程草稿集中驗收 | 139 項通過（固定來源版本） | [final_acceptance.log](final_acceptance.log) |
| 保存／服務回歸 | 100 項通過 | [persistence_regression.log](persistence_regression.log) |
| Solver／cache／單支採用／輸出／架構邊界 | 260 項，259 通過、1 個 GUI case 因該程序未指定 Tcl 路徑而跳過；該 case 已在集中驗收用真實 Tk 補跑通過 | [solver_boundary.log](solver_boundary.log) |
| Review／Main 入口、共用元件及 runtime 回歸 | 89 項通過 | [ui_runtime_regression.log](ui_runtime_regression.log) |
| 最後 legacy／同來源採用修正 | 27 項通過 | [final_source_adoption.log](final_source_adoption.log) |
| 明細與材料問題投影追加驗證 | 61 項通過（命令執行紀錄），含新規格、材料問題與保存分數呈現 | `test_support_design_result_changes`、`test_project_results`、`test_main_project_editing`、`test_engineering_result_lifecycle` |
| 全量首輪 `python -m unittest discover -s tests -v` | 2705 項；9 failures、15 errors、1 skipped，詳下節後續處理 | [full_unittest.log](full_unittest.log)、[full_summary.json](full_summary.json) |
| 固定版本重跑全部失敗群組及相鄰案例 | 59 項；14 errors／2 failures 與基線完全相同，current_only／baseline_only 皆空 | [baseline_comparison.json](baseline_comparison.json) |
| OpenSpec strict | 通過 | `openspec validate add-support-design-zones-and-forms --strict` |

測試使用 Python 3.12.6。GUI 程序使用暫存目錄內既有 Tcl／Tk 腳本的相對 `TCL_LIBRARY`／`TK_LIBRARY`；沒有修改系統設定。集中驗收使用實際 Tk，不以跳過 GUI 或只檢查 widget 存在代替流程。

### 全量測試與基線限制

全量執行期間修改 Main，讓已載入函式的舊行號與磁碟內容失配，造成 7 項原始碼檢查差異；固定版本重跑均通過。另有 1 項本次引入的 legacy 採用回歸：同來源整合 helper 不應對單一容器額外讀取 `.plans`。已修復並以既有 projection failure 案例、雙路保留及單支採用回歸驗證。

剩餘 16 項一致的基線問題分為：

- 舊測試替身缺少 `_check_calculation_basics`、`material_specs` 或 `table_column_labels` 等現行依賴。
- 舊 Review snapshot 的 `MappingProxyType` 無法由該測試直接 deepcopy。
- 既有描述文字由「最佳化判定已失效」改為「分區最佳化結論不適用」，測試仍比對舊文字。
- 全類別禁止 `trace_add` 的 assertion，apply 前 Main 備份已含 1 處既有使用。

[重現腳本](audit_preapply_failures.py) 只在獨立程序載入 apply 前 Main 與 Review snapshot 方法，保留目前其他依賴，對同樣 59 項進行前後比較；沒有還原或覆寫 production files。這不是整個 repository 的乾淨 Git checkout，因此報告不宣稱全案基線全綠。

全量的 1 項跳過是 `test_dxf_saveas_minimal_repro` 缺少根目錄的 `source_配置標註.dxf`，與本功能無關。

## 最終判定與範圍

- 本 change 沒有未解決的實作或 scenario 缺口；全案基線測試與缺少圖資保留為警告。
- 未新增 legacy→v1 導入，也未修改主規格、其他 change、archive、預置專案或 Algorithms 搜尋政策；既有工作區變更保留。
- 已局部更新 README、DOMAIN、ARCHITECTURE、WORKFLOW、SOLVER。沒有自動 archive。
- 固定驗收版本的來源指紋見 [final_source_hashes.json](final_source_hashes.json)。完整測試不宣稱全綠；後續 archive 前宜另案處理基線問題，再以不變動的來源重跑全量。
