# 圍令分區求解實作驗證

## 閱讀導航

- **P0 現在必讀（2 項）**：「目前結論」「全案回歸與限制」。先區分本功能定向驗證與整個 repository 的結果。
- **P1 實作前閱讀**：「完整性／正確性／一致性對照」及 [tasks.md](tasks.md) 未完成項目；範圍見 [proposal.md](proposal.md)。
- **P2 需要時再讀**：下方實際命令及 `tmp/zone-waler-full.log`；可先跳過依賴案的完整 DXF 辨識與 GUI 歷史。

## 封存檢查（2026-11-07）

使用者已選擇先同步主規格再封存。四份 planning artifacts 均 done，26／26 任務完成；下方保留實作階段的原始測試結果與限制，封存時未重跑 production tests。

三份 delta 已同步：新增 `zone-waler-optimization` 六項要求、在 `main-project-validation` 新增一項要求，並修改 `global-waler-result-adoption` 兩項要求。九項要求及 31 個情境與主規格逐項比對一致；其他要求保持，原要求的情境均保留。`openspec validate --specs --strict` 為 68 passed／0 failed；change strict validation 通過。既有三項 Y05 失敗與環境跳過不列為通過。

封存位置為 `openspec/changes/archive/2026-11-07-add-zone-waler-optimization/`；開發歷程由封存後的專案 updater 記錄。

## 目前結論

功能程式、介面、來源保存及長期文件已實作。設定 v2 一次一區，舊模式仍全部求解；保留完整 Project 工程關係、舊歷史與區外選用。沒有修改 Algorithms 搜尋／評分、Project schema 或結果格式版本。

目前為 **26／26 tasks 完成，9／9 Requirements 有實作及驗證證據**。本功能定向／原生整合測試通過；全案 discover 的原始結果並非全綠，已將各類失敗及後續定向結果分開記錄，不宣稱整套重跑後全綠。本次未 sync 主規格、archive 或提交 Git。

| 驗證面向 | 結論 |
|---|---|
| Completeness | 26／26 tasks；9／9 Requirements；依賴 v2 已完成並核對 |
| Correctness | 分區選擇／完整工程 context／準備／stale／原子採用／來源保存／原生 callback 有通過證據；本功能無未解 CRITICAL |
| Coherence | 沿用 D1～D6 與既有責任分層／結果歷史，沒有改 Algorithms 政策或新增格式版本 |
| 全案警告 | 3 項原有 Y05 編號差異仍失敗；沙箱 Tcl、缺 fixture 與長跑原始碼快照限制詳下節 |

## 完整性／正確性／一致性對照

| Requirement | 實作證據 | 驗證證據 |
|---|---|---|
| 批次入口依設定模式分流 | `main.py` 工具列與 `_open_waler_global_solver`／`_open_waler_zone_solver`；`waler_solve_scope.py` 模式解析 | `test_waler_zone_workflow` 原生模式切換、空白單選、取消與不分配 snapshot；既有 `test_single_support_dialog` 舊模式 |
| 自身歸屬／全部必要成員 | `resolve_waler_scope`、`require_complete_waler_units`，不推算支撐區或材料 | `test_waler_zone_scope` own assignment、空區、RC、未知型式、缺料長、零 Qty、同區雙圍令與跨區拒絕 |
| 完整工程關係 | `WalerInputBuilder.build_zone` 保留完整 Project，重用 `_build_prepared(target_ids=...)` | 完整／scoped W1 inputs 精確相等；區外連接仍有禁接點，區外缺高程仍阻擋 |
| 只改組合範圍 | `OptimizeWalerGlobalRequest.solve_scope`，原候選保留及 Exact DP 不變 | 新 scope controlled pool、原 `test_optimize_waler_global`／`test_waler_global` rank 6、Out、比例／policy／取消案例；雙圍令仍原共用搜尋 |
| 採用前固定範圍 | request envelope、Main current guard、`validate_waler_scope_result`、既有 registry／pair guards | 成員改派、input 變動、缺支／多支／重複／區外輸出、比例不一致拒絕；原 registry／CAD failure 回歸 |
| 來源區分全案／分區 | optional batch provenance、`CalculationBatch` 結構驗證、`batch_source_label` | roundtrip、改區名仍保留歷史、malformed 新標記拒絕、缺省舊批次維持原讀取 |
| 新模式準備限定本區 | `CalculationOperation.WALER_ZONE`、共同 report 及 public scoped builder | B 缺型式／料長不擋 A；本區不得略過必要成員，原全案基本 gate／Qty=0 保留 |
| 合法結果自動採用 | 原複本 staging／單批次 adoption，增加完整範圍核對 | 區外選用保留、event 重送不新增、Main commit 後 refresh failure 保留、原生背景 callback 自動採用且只驗證一次 |
| Dialog 摘要與關閉 | 同一 scope 產生標題／比例／進度／採用文案，原 close policy | 新原生 Tk picker／solver／完成關閉；原 `test_waler_global_reliability` failure／running close／無 Apply 回歸 |

依賴的設定 v2 已由 `MemberDesignSettings`／`resolve_member_design` 提供；沒有重建另一套 assignments。Application／Presentation／DXF boundary tests 通過。原 provenance participants 仍是歷史參與身分，新增區名只是字串快照，不會在改派／改名後反寫歸屬。

## 實際命令及結果

案例組有交集，數量不可相加成唯一總數。

- `python -X utf8 -m unittest tests.test_waler_zone_scope tests.test_member_design_settings tests.test_member_design_readiness tests.test_project_solver_readiness -q`：第一組 28 tests 通過。
- 包含原 Global use case／apply／readiness 與新 scope 的組合：44 tests 通過。
- Application／Presentation／DXF boundaries、registry、Waler core／apply／persistence／reliability、readiness／main validation、result history／validation 組合：127 tests 通過，沒有 skip。
- 原生 Windows Tk：`tests.test_result_history_ui tests.test_single_support_dialog`：30 tests 通過。測試內故意注入的 refresh exception 有 log，不是 test failure。
- 原生 Windows Tk：`tests.test_waler_zone_workflow.WalerZoneNativeGuiTests` 最終 3 tests 通過，含實際按「開始」→背景完成→一次自動採用→關閉，以及工具列模式切換。先前新測試的驅動方法名稱與清理順序錯誤已修正，最終原生命令無 skip。
- `tests.test_waler_zone_scope tests.test_waler_zone_workflow.WalerZoneWorkflowTests tests.test_double_waler_global tests.test_double_waler_results`：35 tests 通過，含同區整組／跨區拒絕。
- 實際 `save_project_case`／`load_project_case`：`tests.test_waler_global_persistence` 2 tests 通過；新增案例保留分區來源與 rank 6，並斷言不呼叫搜尋／結果驗證。
- 最後 scope／workflow／persistence／Global use case／apply／雙圍令／Application＋Presentation boundaries 組合：75 tests 通過。
- 最終原生整合命令涵蓋 `test_waler_zone_scope`、`test_waler_zone_workflow`、`test_waler_global_persistence`、`test_waler_global_reliability`、`test_waler_global_apply`、`test_optimize_waler_global`、`test_waler_global`、`test_project_solver_readiness`、`test_main_project_validation`、`test_double_waler_global`、`test_double_waler_results`、Application／Presentation boundaries、registry、history 及 result validation：**153 tests，9.719 秒，全部通過、沒有 skip**。包含正式轉換提交後立即刷新工具列、native callback，以及跨區雙圍令的共同準備報告修正。
- 規格對照補齊跨區雙圍令的共同 scoped readiness 報告後，scope／readiness／member-design-readiness／main validation／double-waler groups＋global：57 tests 通過（0.344 秒）。斷言相同資料只拒絕相關單區操作，舊 Global／Single 準備語意保持。
- 舊案轉換介面最後定向回歸 `tests.test_design_conversion_gui`：原生 3 tests 通過（10.521 秒）。
- 再補上無分區／全 RC 不建立 worker 的兩項入口案例後，scope＋headless workflow 共 23 tests 通過（0.292 秒）；沒有因此修改功能程式或取消既有驗收條件。
- `openspec validate add-zone-waler-optimization --strict` 通過；針對本案涉及檔案的 `git diff --check` 無 whitespace error。

## 全案回歸與限制

沿用的引擎限制：若所有保留組合都沒有可計算比例的短／中／長材料（全是 Out），Global 回傳「所有組合都沒有可計算比例的短／中／長材料」，不採用半套結果。原有 `tests/test_waler_global.py:test_all_out_materials_fail_instead_of_dividing_by_zero` 明確驗證此規則；本案保留，未改評分／合法性或為小區另開例外。單支入口仍可獨立使用，不能把此搜尋結論說成已證明構件工程不合法。

執行 `python -X utf8 tmp/run_zone_waler_regression.py`，使用未篩選的 `unittest.defaultTestLoader.discover('tests')` 與 verbose runner，等價於專案規定的全部 discover。原始結果為 **3,369 tests，2,127.437 秒；3,158 通過、10 failures、16 errors、185 skipped**，exit code 1。完整輸出保留在 `tmp/zone-waler-full.log` 與 `tmp/zone-waler-full-summary.json`；下列補驗結果不覆寫這份原始紀錄。

這輪整套測試在實作過程中啟動，載入的是當時的模組／案例快照；最後的工具列提交刷新、共同準備提示及新增邊界案例，另以上述最終原生整合與定向測試驗證，不宣稱整套 discover 又以最終檔案重跑一次。

- 16 errors 中 **10 項是 Tcl 初始化檔在沙箱不可讀**。已以原生 Windows 重跑：`test_double_waler_settings_ui` 4 tests、`test_double_waler_single_ui` 2 tests、`test_dxf_manual_double_support_ui` 4 tests 均通過。185 skips 中 184 項同屬 Tcl／Tk 環境限制，另 1 項缺少 `source_配置標註.dxf` fixture；沒有將所有 skipped UI tests 算為原生通過，只有上方明確列出的定向案例有原生證據。
- 其餘 **6 errors 是本次新入口揭露的測試 fixture 不完整**：`test_interface_presentation.make_global_waler_preflight_app` 原先以裸 `object()` 代替 Project。新模式分流必須讀取正式設定，故把該 fixture 換成既有 `same_plane_project()`（舊模式）；保留原先六項 assertions，不用 runtime fallback 接受非法 Project，也未更改需求。
- 10 failures 中 **7 項原始碼反射測試在全案長跑期間因模組行號與已更新檔案錯位，讀到了其他函式**。例如原 Excel 分頁檢查讀到 CAD 分頁、編輯器檢查讀到 discard 函式。以最終檔案在新 Python process 重跑 interface／main layout／notebook style／software-information wiring 後通過；沒有修改這七項的 assertions 或相關產品功能。
- 清理上述 fixture 後，實際重跑 `tests.test_interface_presentation tests.test_main_ui_layout.MainUILayoutTests tests.test_main_window_project_controls.WorkspaceNotebookStyleTests tests.test_software_information.SoftwareInformationMainWiringTests`：**55 tests 通過，0 failures／errors（0.264 秒）**，包含六項舊模式 preflight 及七項 source checks。
- 剩餘 **3 項是與前置案[既有紀錄](../../unify-design-zones-forms-and-elevations/verification.md)名稱及實際差異一致的 Y05 編號斷言**：`Y05BraceCenterAuthorityRegressionTests.test_b8_rejects_local_160_width_and_uses_300_outer_envelope`、`Y05BraceSourceCharacterizationTests.test_characterization_separates_general_pure_and_connection_outcomes` 皆為實際 `W12／W11`、預期 `W14／W13`；`Y05S19WalerConstrainedRegressionTests.test_actual_d4b_characterizes_local_pair_then_imports_whole_section` 實際含 `W13`、預期 `W15`。本案未改相關辨識模組、fixtures 或 assertions，也未將這些案例算成通過。
- 本次功能無尚未解決的規格／實作矛盾；整個 repository 仍保有上述既有失敗及環境／fixture 限制。未以改工程規則、降低 assertion 或刪測試取得通過，未執行 archive。
