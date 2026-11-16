# Implementation verification

## 閱讀導航

- **P0 現在必讀（2 項）**：「驗證摘要」與「已知限制與結論」。實作及原生補測完成，保留完整回歸中的既有失敗紀錄；本次不自動 archive。
- **P1 實作前閱讀**：「需求與情境覆蓋」及 [design.md](design.md) D1～D7；來源初始化修正見 [implementation-status.md](implementation-status.md)。
- **P2 需要時再讀**：「實際命令及證據」、對應測試的方法與 fixtures。完整測試逐案輸出位於 `tmp/unify-design-full-regression.log`，完成摘要位於 `tmp/unify-design-full-summary.json`。

## 驗證摘要

2026-11-07，change `unify-design-zones-forms-and-elevations`，schema `spec-driven`。

| 面向 | 目前結果 |
|---|---|
| Completeness | 39／39 tasks；完整 regression、原生補測與規格核對完成 |
| Correctness | 七份 delta 共 40 個 requirement 區段（含兩個 REMOVED）及 225 個 scenario 描述，依下表核對新模式與保留相容模式的實作／測試 |
| Coherence | D1～D7 的權威設定、獨立 owner、原子提交、一次性 mapping、輔助身分與明確轉換均有對應；工程連接仍要求實際有效同高程 |
| OpenSpec 格式 | `openspec validate unify-design-zones-forms-and-elevations --strict` 通過 |
| 未解項目 | 本次變更無未解 CRITICAL；3 項 Y05 基線編號斷言為 WARNING，另有 1 項缺 fixture 跳過 |

225 是規格情境數，並非新增 225 個測試；多個情境可由同一參數化／整合測試覆蓋。保留的 v1／legacy 情境依 requirement 所述模式前提核對，不將其逐支高程／兩頁介面誤套至 v2。

## 需求與情境覆蓋

以下 `application/`、`domain/` 指 `bracing_optimizer/` 下的模組，`member_design_port.py` 等來源 adapter 位於 `dxf_import/`；測試模組均位於 `tests/`。每列涵蓋該 requirement 下的 scenario 集合；測試證據同時包含原有相容測試與本次新增測試。

| Capability／Requirement | 實作證據 | 測試證據 |
|---|---|---|
| auxiliary：唯一設定身分 | `application/auxiliary_design_members.py`、來源 v2 codec | `test_auxiliary_design_members`、`test_member_design_integration` |
| auxiliary：獨立托梁及跨區關聯 | `application/beam_design_relations.py`、DXF 同責任 adapter | `test_beam_design_relations`（含同一連續 Beam 跨兩個垂直方向分區）、`test_member_design_settings_gui` |
| auxiliary：不得偽造／覆蓋條件 | `engineering_constraint_projection.py`、manual contribution | `test_beam_design_relations`、`test_engineering_constraint_projection`、`test_dxf_constraint_sources` |
| auxiliary：完整交接及來源重建 | `member_design_port.py`、`support_design_import.py`、`ProjectService` | `test_member_design_roundtrip`、`test_dxf_member_design` |
| validation：準備問題依操作範圍 | `support_design_settings.py`、`project_solver_readiness.py`、`result_validation_context.py` | `test_member_design_readiness`、`test_support_design_integration`、`test_elevation_calculation_gates`、`test_waler_solver_guard` |
| validation：共同解析值 | `member_design_projection.py`、`member_elevations.py` | `test_member_design_integration`、`test_member_design_editing`、`test_beam_design_relations` |
| center elevations：移除四組視窗 | `DXFImportDialog` 移除按鈕及四組視窗命令 | `test_dxf_elevation_editing_gui`、`test_support_design_entry_gui` |
| center elevations：移除勾選覆蓋操作 | 新模式命令拒絕四組覆寫，legacy API 相容保留 | `test_dxf_member_design`、`test_dxf_elevation_review_refresh` |
| center elevations：單位與未設定 | 整數 mm parser／Domain resolver，v2 不初始化零值 | `test_member_design_settings`、`test_member_design_editing`、`test_dxf_member_design`、`test_dxf_unassigned_source_deduplication` |
| center elevations：個別入口階段 | Main row draft／Review commands 依模式分流 | `test_member_design_editing`、`test_dxf_elevation_editing_gui`、`test_support_design_entry_gui`、既有 `test_member_elevation_workflows` |
| center elevations：完成匯入與暫停 | `missing_elevations()`、完成入口／port | `test_dxf_member_design`、`test_member_design_roundtrip`、`test_member_design_preview_gui` |
| center elevations：no-op／失敗原子性 | Main prepare、Review 私有重建／一次採用 | `test_member_design_editing`、`test_dxf_member_design`、`test_dxf_unassigned_source_deduplication` |
| center elevations：重驗關係／成果 | canonical effects、來源 contribution 與 pending | `test_member_design_editing`、`test_beam_design_relations`、`test_member_design_readiness`、`test_support_design_result_changes` |
| connections：同區／雙路資格 | `shared_design_zone_valid()`、共同 validation | `test_member_design_readiness`、`test_member_design_editing`、`test_member_design_settings_gui` |
| connections：來源隔離／無拆分入口 | 原來源高程／preserved subjects，v2 去重準備與 alias 保存 | `test_dxf_elevation_sources`、`test_dxf_member_elevations`、`test_dxf_unassigned_source_deduplication`、`test_dxf_waler_split_identity` |
| connections：設定歸屬不阻擋跨區 | 連接 predicates 不增加 zone equality | `test_member_design_readiness`、`test_beam_design_relations`、`test_member_design_integration`、`test_member_design_preview_gui` |
| persistence：唯一實際值 | resolver 與保存前 canonical projection 驗證 | `test_member_design_roundtrip`、`test_member_design_editing` |
| persistence：完整交接／保存 | role mapping、aux registry、schema 6 payload | `test_member_design_roundtrip`、`test_member_design_integration`、既有 `test_support_design_roundtrip` |
| persistence：選用資料完整驗證 | strict v1／v2 codec，非法資料不 fallback | `test_member_design_settings`、`test_auxiliary_design_members`、`test_member_design_roundtrip` |
| persistence：生命週期不錯繼承 | typed rename／delete／CAD、來源 recovery proof | `test_member_design_editing`、`test_dxf_member_design`、`test_project_member_elevations`、`test_support_design_runtime` |
| schema：版本與結構 | schema 3／4／5 原 adapter，v2 僅 schema 6 | `test_member_design_roundtrip`、`test_schema3_project_loading`、`test_double_waler_schema` |
| schema：成功保存及原子失敗 | 既有 asset transaction，保存前投影驗證 | `test_member_design_roundtrip`、`test_project_persistence`、`test_schema3_project_loading` |
| schema：缺高程與壞區塊 | 區分 None 與非法值，無自動啟用 v2 | `test_member_design_roundtrip`、`test_member_design_settings`、`test_design_conversion` |
| schema：設定完整往返 | 完整清冊／空區／未用型式／輔助來源保存 | `test_member_design_roundtrip`、`test_member_design_integration`、`test_support_design_roundtrip` |
| schema：缺設定保留 legacy | 載入不建 v2、Main 整理入口明確確認 | `test_support_design_integration`、`test_design_conversion_gui`、`test_design_conversion` |
| schema：schema 3 metadata 缺省 | 原 fixtures 及結果歷史保留，無來源不造身分 | `test_schema3_project_loading`、`test_design_conversion` |
| schema：來源驗證不猜測 | sources v1／v2 codec、aux 一對一驗證 | `test_auxiliary_design_members`、`test_dxf_constraint_sources`、`test_member_design_roundtrip` |
| schema：可取消整理 | Application candidate／差異確認／paused Review adapter | `test_design_conversion`、`test_design_conversion_gui` |
| settings：分區／型式關係 | `domain/member_design.py` strict immutable settings | `test_member_design_settings`、`test_member_design_integration` |
| settings：完整草稿提交 | 三頁私有設定及正規化 no-op | `test_member_design_settings_gui`、`test_member_design_editing`、`test_dxf_member_design` |
| settings：材料與成果 | 保留全部 history／pieces／selected，pending 效果 | `test_member_design_editing`、`test_support_design_result_changes`、`test_material_spec_editing` |
| settings：模式分流 | 明確 settings version、new_project v2、舊案不升級 | `test_member_design_roundtrip`、`test_support_design_integration`、`test_design_conversion_gui` |
| settings：左右清單歸屬 | typed role 篩選、只搬明確選取成員 | `test_member_design_settings_gui`、`test_support_design_entry_gui`、`test_support_design_settings_gui` |
| settings：所有輸入同一材料來源 | row/CAD/editing adapter 及 readonly controls | `test_member_design_editing`、`test_support_design_runtime`、`test_support_design_entry_gui`、`test_cad_builder_integration` |
| settings：識別碼改號／引用 | 全清冊 form ID、四槽／Beam 引用與 proof equivalence | `test_member_design_settings`、`test_member_design_settings_gui`、`test_support_design_form_ids`、`test_support_design_result_changes` |
| settings：接續來源清單操作 | 保留既有 focus／search／多選移動元件 | `test_support_design_settings_gui`、`test_member_design_settings_gui`、`test_support_design_entry_gui` |
| settings：正式來源與加入資格 | 缺設定可修正，geometry／collision／excluded 不繞過 | `test_dxf_member_design`、`test_dxf_review_design_zones`、`test_support_design_integration` |
| settings：辨識與設計寬度 | 原 `section_width`、Main 明確來源 lookup | `test_member_design_settings_gui`（1／1.1 mm）、`test_support_design_integration`、`test_support_design_settings_gui` |
| settings：Review 正式交接 | source-bound settings、typed full-role mapping | `test_dxf_member_design`、`test_member_design_roundtrip`、`test_support_design_roundtrip` |
| settings：首次附加／取代 | 全部 form 碼碰撞拒絕、zone ID 重映射、失敗不採用 | `test_member_design_roundtrip`、`test_support_design_integration` |

### 來源回歸與共用圍令實案

Y1A 新模式曾因取消初始零值，把原本同一斜撐的 LINE／外框各自建立為獨立構件，16 支變成 32 支。修正後實際來源配對與舊流程一致，首次匯入、未設定 JSON 暫停恢復、指定分區高程、清空、重辨識及再次恢復都維持 16 支，無重複構件錯誤。未知高程查詢仍為 None，不授權工程連接；來源別名 handles 仍受完整 owner 保護。

小型真實 DXF 的兩側 Waler 分派不同設定區，Strut 在同高程下仍可連接；Y1A 將一般構件交錯指派 A／B 兩區，沒有新增同區連接 gate。App 整合另驗證四類一般構件的共同區值、五類材料、獨立 Beam 及 schema 6 往返。連續 Beam 以 L 形有限 path 分別接觸水平／垂直 Strut，兩區同高程時保留單一 Beam 身分。上述驗證不把圖面其他既有幾何／辨識診斷改為通過。

### Preview 專項

`test_member_design_preview_gui` 以原生 Windows Tk 執行兩份實際 DXF（含 Y1A）：未設定不產生 0 選項、兩區共用同一數值選項、Beam 獨立零值、外框／工程標籤／命中、設定更新移除舊 Canvas items、保留數值選值／viewport／selection、清空、搬移構件、Beam 正值 1200 mm、同 session 重開保留、JSON Pause／Resume 回全部。從實際 Review 開啟三頁設定、修改區與托梁後取消，正式 payload 及 Preview 值保持原樣。顯示切換不呼叫辨識、改 revision 或 payload。三頁錯誤草稿另由 `test_member_design_settings_gui` 覆蓋；原顯示工具／hover／清單互動契約由既有 Preview GUI／filter 測試維持。

第一次 Y1A Preview 測試因測試只預設部分 layer roles，未明確忽略其餘圖層，觸發既有「分類未重新辨識不能保存」護欄。已修正測試輸入完整性；未更動產品的分類／保存保護，重跑兩項皆通過。

## 實際命令及證據

案例有交集，不將下列數量相加為唯一案例總數。

- `python -X utf8 -m unittest tests.test_dxf_unassigned_source_deduplication -q`：4 tests 通過，含真實 Y1A。
- 高程來源／高程關係／新 Review／recovery／block LINE suppression／source exclusion／split 身分與 workflow 的九模組組合：232 tests 通過（306.516 秒）。
- `python -X utf8 -m unittest discover -s tests -p 'test_support_design_*.py' -q`：原生 Tk，124 tests 通過；逐案組合輸出 `tmp/unify-design-focused.log`。PowerShell 把 unittest 的 stderr 輸出記為 NativeCommandError，但 Python 測試報告為 OK、沒有案例失敗；完整回歸改用 Python runner 將結果直接寫檔及回傳 success。
- 新 Domain／auxiliary／Project editing／readiness／roundtrip／Beam／conversion／材料，加原鄰接、Solver input、高程 gate、Waler guard：94 tests 通過；`tmp/unify-design-core-regression.log`。
- `test_member_design_settings_gui`、`test_design_conversion_gui`：原生 Tk 共 9 tests 通過。
- `python -X utf8 -m unittest tests.test_member_design_preview_gui -v`：原生 Tk，2 tests 通過（66.331 秒）。
- 最新完整 Preview 斷言：2 tests 原生通過、無 skip（144.756 秒；含載入 wall time 151.422 秒），`tmp/unify-design-preview-final.log`。包含後補的實際開窗取消、搬移與正值案例。
- `python -X utf8 -m unittest tests.test_beam_design_relations tests.test_member_design_integration -q`：6 tests 通過，含垂直方向兩區共用同一 Beam。
- `python -X utf8 -m unittest tests.test_dxf_member_design tests.test_dxf_elevation_sources tests.test_dxf_elevation_review_refresh tests.test_dxf_review_recovery -q`：62 tests，60 通過、2 原生 Tk 在沙箱跳過（6.272 秒）。新增同值明確確認、被動讀取、重建一次、失敗／過期回滾及不合格來源保護。
- Application／Presentation／DXF boundary：前序驗證 27 tests 通過。
- 完整 regression：原生 Windows Python runner，命令等價於 `python -m unittest discover -s tests -v`；3,347 tests，3,340 通過、5 failures、1 error、1 skipped，6,288.430 秒。失敗逐案見下節，不能稱為完整全綠。唯一跳過為 `DXFSaveasMinimalReproTests.test_compare_source_saveas_dimension_block_and_full_export` 缺 `source_配置標註.dxf` fixture。
- 完整逐案報告已正常寫完；runner 後處理 JSON 時因直接序列化 skipped TestCase 物件失敗，故 `tmp/unify-design-full-summary.json` 依完整 log 重建，並註明來源。測試未因此重跑或變更結果；後續 runner 將物件轉字串。

## 已知限制與結論

- 本次七份 delta 的設定權威、來源隔離、owner 邊界、原子採用、schema 相容與明確轉換均有實作及測試證據；無尚未解決的規格／實作矛盾或 CRITICAL。未更動 Solver 搜尋、工程容差、切割及雙圍令的既定規則，未以降低 assertion 或刪測試取得通過。
- WARNING：完整 regression 並非全綠。三項 Y05 圍令編號斷言在還原本次去重修正前仍可重現，原斷言保留；建議另案對照 `tests/test_dxf_bim_block_recognition.py` 的來源 fixture 與圍令排序，確認預期身分，不直接以目前輸出換掉預期值。
- 限制：缺少 `source_配置標註.dxf` 的最小 Save As repro 跳過 1 項，補齊 fixture 後才能驗證該案；不將其算為通過。
- 本次新發現的 Beam 純呈現、防護匯入、同值確認及工具列回歸已修正並定向驗證；完整回歸原始失敗紀錄保留，不把後續通過冒稱為整套重跑全綠。鍵盤測試的焦點同步修正與證據見下節。
- implementation verification 完成，具上述基線警告及 fixture 限制；本次不 archive、不 sync 主規格、不提交 commit。

### 完整回歸的發現與後續處理

- `test_dxf_review_layout.DxfReviewPhase3LayoutTests.test_beam_paths_and_crossings_are_presented_as_chinese_engineering_data` 發現本次新增 Beam 關聯顯示，在純資料列呈現、尚無 workflow 時直接存取 workflow。已改為只有實際解析出 Beam 設計設定時才附加關聯；原一般 Beam 中文資訊保持可獨立呈現。該模組定向重跑 79 cases，66 執行通過、13 原生 Tk 在沙箱跳過；原生補跑列入最終收尾。
- Y05 的三項斷言為既有圍令顯示編號預期差異：`Y05BraceCenterAuthorityRegressionTests.test_b8_rejects_local_160_width_and_uses_300_outer_envelope`、`Y05BraceSourceCharacterizationTests.test_characterization_separates_general_pure_and_connection_outcomes` 實際為 W12／W11，預期為 W14／W13；`Y05S19WalerConstrainedRegressionTests.test_actual_d4b_characterizes_local_pair_then_imports_whole_section` 實際集合 W7／W13，預期 W7／W15。
- 以記憶體還原本次來源去重修正前的 `can_consolidate` 呼叫及順序，保留工作目錄既有其他辨識變更，三項同樣失敗。證據為 `tmp/unify-design-source-prefixed-baseline.log`（2 tests，63.037 秒）與 `tmp/unify-design-source-prefixed-s19-baseline.log`（1 test，32.835 秒）。本次不調整這三項斷言或工程幾何規則，與本次實作缺陷分開記錄。
- 全量程序在啟動時已載入測試／模組，過程中修正的 Beam 防護與補充的 Preview 移動／正值／取消斷言須以後續定向重跑佐證，不將舊程序的結果冒稱為新斷言已執行。
- 最後規格核對發現同值設定在檢查 requires_review 前過早 no-op。已移到目前來源資格及待確認狀態核對後判定；只有明確提交完整設定、目前來源唯一合格且目標高程非空時才重驗。被動 snapshot／高程讀取／保存不解除標記，來源不合格不解除，重建失敗或 baseline 過期不採用。新增三項測試並通過上列 62-case 組合；完整程序載入舊程式，因此此補充證據單獨記錄。
- `EngineeringMemberDraftGuiTests.test_guard_keyboard_enter_applies_and_escape_stays` 在完整及第一輪原生補測中因逾時失敗。僅加入診斷輸出的記憶體 probe 顯示 `<Escape>`／後續 `<Return>` 在 100 ms 時仍送給主畫布（focus_top 為 root），逾時前對話框按鈕才取得焦點，見 `tmp/unify-design-keyboard-focus-probe.log`。測試改為定位正確標題的 modal，並在原 3 秒上限內等待焦點屬該 modal 才送鍵；未延長上限、未放寬斷言或改產品行為。原生單案通過（12.422 秒；含載入 wall time 20.578 秒），見 `tmp/unify-design-keyboard-final.log`。
- `SingleSupportDialogTests.test_toolbar_only_in_engineering_struts` 發現本次將設定入口擴及三類構件時，誤把設定及單支計算按鈕附加在既有計算按鈕之後。已修正為繪圖按鈕後放設定，計算按鈕仍置末，支撐維持單支／分區的原順序；原斷言保留。該案例與整組 `test_support_design_entry_gui` 原生重跑 14 tests 全通過、無 skip（121.000 秒；含載入 wall time 128.328 秒），證據為 `tmp/unify-design-toolbar-supplement.log`。
- 修正後第一輪原生補測執行 159 tests（451.027 秒，含載入 wall time 463.453 秒），156 通過、1 failure、2 errors、沒有 skip。`test_dxf_review_layout` 79 項全通過，確認 Beam 純呈現防護修正及所有原生焦點案例；新 Review／來源／refresh／recovery 64 項通過。剩餘為鍵盤逾時，以及新補充的兩個 Preview 案例在開啟實際設定視窗時發現 `preview_relations()` 缺 `dataclasses.replace` 匯入的 NameError；已補匯入，兩份真實 DXF 將單獨重跑，不宣稱這輪已通過。
- 上述 Preview NameError 補匯入後，兩份 DXF 最新完整案例皆通過（`tmp/unify-design-preview-final.log`）；不省略最初發現的錯誤。原生補測各階段沒有 GUI skip；相關最終證據依分段結果核對，不重複相加為獨立案例數。
