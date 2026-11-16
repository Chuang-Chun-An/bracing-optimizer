# 雙圍令實作驗證

## 閱讀導航

- **P0 現在必讀**：「驗證結論」「實圖結果與限制」。
- **P1 實作前閱讀**：「Requirement／Scenario 對照」及 [tasks.md](tasks.md)；工程契約仍以本 change specs 為準。
- **P2 需要時再讀**：「回歸證據」「既有失敗」。原始執行紀錄位於 repository 的 `tmp/`，不需逐份閱讀。

## 驗證結論

截至本輪檢查，11 份 delta specs 共 33 個 Requirements、169 個 Scenarios，包含原規格完整保留的情境。實作範圍涵蓋來源辨識、正式分組、共同求解、成果生命週期、DXF 設定及版本相容性；以下對照列出實作及測試接點，不把測試數量當成工程完備性證明。

**狀態：49／49 tasks 完成，已驗證並保留既有失敗警示。** 實作驗證階段未自動封存；後續於 2026-11-06 依使用者指示同步主規格並封存，見末節「封存核對」。未增加 PairLongitudinalFrame、共同世界起點、世界接頭切面約束或起點錯開門檻；Support Solver 及單支 Waler 搜尋 tuning 不因本 change 修改。

| 維度 | 結論 |
| --- | --- |
| 完整性 | 49／49 tasks；33／33 Requirements 及 169 個新舊 Scenarios 有實作／既有行為與測試對照。 |
| 正確性 | 新增功能與指定回歸通過；完整執行 3,279 項後修正舊測試契約並重跑，未新增未解失敗。仍有三項工作樹原有失敗及一項缺少 fixture 跳過，詳見下文。 |
| 一致性 | 遵循 D1～D8、既有交易／來源權限及架構邊界；不新增 frame 或 Solver tuning，不改其他 active changes；本案主規格於後續封存階段同步。 |

Implementation verification 無本案未完成或缺少實作的 CRITICAL 項；三項 baseline 失敗仍列 WARNING，未刪除原測試。另保留一次未持續重現的 Windows Tk 焦點失敗與其完整模組重跑證據。這不是「所有測試全綠」的結論。

## Requirement／Scenario 對照

以下模組未另標目錄者，DXF 位於 `dxf_import/`，Application 位於 `bracing_optimizer/application/`，測試位於 `tests/`。

| 規格 Requirement | 實作證據 | Scenario 測試接點 |
| --- | --- | --- |
| 辨識：寬度分流 | `double_waler_recognition.py`、`double_waler_adapter.py`、`importer.py` | `test_double_waler_recognition` 的 699.999／700／700.001、短突出線、旋轉、整組 828；`test_double_waler_sources` 的保護來源 |
| 辨識：對稱拆分 | 同上，最大匹配及完整 seam／內緣分解 | `test_double_waler_recognition` 的 0／50／50.001、短軸線、非等價最大匹配、多主軸、中心線反例 |
| 辨識：每支來源資格 | `_child` 重用原散線資格 | 同模組的 250／467 邊界與完整外緣；`test_double_waler_settings` 的個別材料 |
| 辨識：來源方向 | 群組主軸一次定向；兩支軸及自身 faces 對齊；contact finalization 保留 | `test_double_waler_recognition` 的任一 LINE 反向／順序及近垂直微小誤差；`test_double_waler_contacts` 的實際 owner／伙伴 face 方向 |
| 辨識：子構件身分 | `double_waler_models.py`、subject-aware materialization／replay／elevation | `test_double_waler_sources` 的同 parent 雙 subject、個別材料／高程／人工設定、順序／反向；`test_double_waler_recovery` 的重新對應 |
| 辨識：工程線權限 | `double_waler_contacts.py`、`double_waler_contact_refresh.py` | `test_double_waler_contacts` 的最近合法 sibling、其他競爭保留、paired_face、paired_axis、pending、新關係與解除撤權 |
| 辨識：來源生命週期 | `double_waler_persistence.py`、`double_waler_recovery.py`、Review Workflow／recovery planner | `test_double_waler_state`、`test_double_waler_recovery`、`test_double_waler_settings` 的排除還原、memory／disk Resume、解除、來源失配及歧義 |
| 辨識：實圖驗收 | immutable 原 DXF；exact root 1272 及 source-indexed 比較 | `test_double_waler_y05`、`test_double_waler_sources` 的真實 root；五圖差異分類 |
| 共用：正式分組 | Project TABLE_SPECS／Domain Waler／mapper、Main 欄位、ProjectService 原 input-change 交易 | `test_double_waler_groups` 的角色命名空間、逐筆不一致、保留歷史及選用；schema／round-trip 測試 |
| 共用：後期驗證 | `waler_group_contract.py`、ProjectDataValidator、WalerInputBuilder 及所有求解／採用 gate | `test_double_waler_groups` 的 5／5.001、規格／高程、單支及整組反向、own origin、singleton；兩支空白仍可建立 context |
| 共用：連接資格 | `waler_connection_facts.py`、同一 group contract | `test_waler_connection_facts`、`test_double_waler_groups` 的三種允許組合、跨種類雙側、角撐無 forbidden point、pending |
| 共用：共同排列 | `optimize_waler_pair.py` 逐支原 evaluator，canonical tail 比較 | `test_optimize_waler_pair` 的相同順序／local joints／tail、個別 Gap、5700.4 禁接點、tail resolver 邊界、不可變輸入及錯開自身起點 |
| 共用：整組求解候選 | Pair Single adapter；Global whole options 在 material merge 前成組 | `test_optimize_waler_pair` 的完整保留集合先過共同資格再 Top5；`test_double_waler_global` 的不可拆選擇、實體 brute-force oracle、一次搜尋及缺半組拒絕 |
| 共用：成果原子性 | `double_waler_results.py`、`double_waler_editing.py`、ProjectResultModel／history 接點 | `test_double_waler_results`、`test_double_waler_editing` 的一次批次兩案、replay、伙伴 stale、歷史精確 link、invalid draft、no-op、正式反向保留歷史並阻擋舊 context |
| 共用：DXF 雙頁籤 | `double_support_settings.py`、combined Workflow draft | `test_double_waler_settings`、`test_double_waler_settings_ui` 及原 `test_dxf_manual_double_support_ui`：切頁、共同 Apply、取消、失敗零提交、DPI／小視窗 |
| 共用：解除 | immutable source state 保存 exact-source suppression；解除後借用權限重驗 | `test_double_waler_settings`、`test_double_waler_contacts`、`test_double_waler_state`：兩支／材料保留、組號同時清除、重建不復活、獨立權限保留 |
| 共用：材料／預覽／輸出 | 兩筆既有實體結果與原輸出流程 | `test_double_waler_outputs` 的六段 Steel、兩份 own Gap、Excel／DXF／PNG 與預覽幾何；Global counts oracle |

其餘 delta Requirements 保留原行為，新增雙圍令限定例外的對照如下。

| Delta capability（Requirements 數） | 實作及回歸證據 |
| --- | --- |
| `dxf-double-support-recognition`（1） | 原支撐四欄／人工新增移除／draft 保留；共用視窗容器與整體交易。原人工雙路及真實 ttk 測試，圍令無新增按鈕。 |
| `dxf-waler-contact-face-recognition`（5） | 普通 envelope、unique-first、來源重建不改；只有經證明的雙支可取得新權限，paired_axis 不作 contact。既有 contact、BIM、repair、Corner／elevation regression 及新增 contact suites。 |
| `dxf-waler-loose-line-recognition`（1） | 原合法 assembly／usage／來源隔離；double routing 位於 local collapse 前，原數學與一般來源門檻不放寬。既有 loose-line／input 與新增 geometry suites。 |
| `dxf-waler-source-topology-recovery`（3） | 可靠單支 authority、虛擬封口及多解 blocker 保留，不能從失敗 double 任選局部 pair。原 topology suite、五份 immutable 圖比較及來源保護測試。 |
| `global-waler-result-adoption`（1） | 原 staging／commit 交易接受完整兩支，再一次發布。新增 Global／result tests 的 complete pair、stale、事件重放及原 Global adoption regression。 |
| `project-input-row-schema`（1） | 唯一新正式欄位為 Waler 字串 SharedLayoutGroup。原 row／Jack／其他格式仍嚴格驗證；新增 schema 與原 schema3／Project suites。 |
| `project-schema-compatibility`（2） | writer／上限 6；原 schema3 adapter 後僅 known 3／4／5 補缺少的空分組，current／未知版本不修；result format 1 不變。新舊 schema、全成果 round-trip、失敗 rollback、偽降版及原位元不變測試。 |
| `single-waler-candidate-selection`（1） | 僅明確 Apply 才一次建立兩筆／一批，運算與預覽不提交。新增 Single ttk／results 及原 Single UI suites。 |
| `waler-editor-result-mutation`（1） | 兩筆精確 linked 歷史為 draft／stale／Confirm scope，取消／no-op 不改；invalid 沿原政策保存但不繞過組合方向 gate。新增 Editor 及原 history／plan-editing suites。 |

## 實圖結果與限制

- 五份 DXF 的檔案 fingerprint 均未改變；比較以本次實作前的工作樹停用 double routing 作獨立 baseline，並非拿 Git HEAD 替代使用者現有修改。
- 前四份圖的工程 records 不變。Y05 第三層只有 exact roots `1272`／`12E6` 各由一支分解成兩支，Waler 總數 8→10；其餘六支圍令及六支不相干 Strut records 不變。
- `1272`：X=-39000～39000，整組寬 828、組軸 Y=8386，兩支各 414，間隙 0。來源軸 Y=8179／8593；15 支真實 Strut 只連到靠近的一支，另一支使用自身同側 face，不產生假連接。
- 15 支受影響 Strut 的變化限於雙圍令衍生的正式端點、引用、terminal topology 及 Column／Beam／Corner 派生位置；來源、材料等 facts 不變。顯示 W* 不作永久來源 identity。
- 全圖仍有 122 筆 `CORNER_BRACE_RELATIONSHIP_UNRESOLVED`，並非所有角撐問題都被本 change 解決。未把這些錯誤當成已通過工程驗證。
- 比較證據：`tmp/double-waler-before.json`、`tmp/double-waler-after.json`、`tmp/double-waler-comparison.json`。
- 最後近垂直方向修正後，重新讀取原 DXF 的 `1272`／`12E6` 並建立 prepared source outcome；兩組所有 child identity、source axes 及 own faces 與上述凍結 after records 精確相同。最新完整回歸亦通過 Y05 acceptance。
- [1272 辨識驗收圖](../../../../tmp/double-waler-y05-1272.png) 以凍結的實圖工程 records 繪製；上方為整段壓縮示意，下方為等比例局部，區分兩支來源軸、自身正式工程線與真實支撐。不是捏造的共同求解成果。

## 回歸證據

下列為已完成的各次獨立執行，不相加當成互不重複的測試總數。

Task 9.3 指定的原 suites：`test_dxf_input` 75、`test_dxf_manual_double_support` 37、`test_dxf_waler_contact_face_recognition` 83、`test_dxf_waler_loose_line_recognition` 37、`test_dxf_waler_topology_recovery` 19、`test_project_persistence` 46 均通過；接觸面以更新正式 row 欄位斷言後的完整模組重跑為準，其餘由完整回歸對應模組核對。Waler evaluator／搜尋回歸另見下表。

| 驗證範圍 | 結果／紀錄 |
| --- | --- |
| 核心新增 suites | 118 通過；`tmp/double-waler-feature-final.log` |
| 最後方向修正及鄰近 geometry／contact／source | 48 通過；`tmp/double-waler-direction.log` |
| Y05 immutable 實圖 acceptance | 2 通過；`tmp/double-waler-y05-acceptance.log` |
| combined settings 真實 ttk＋原雙路 UI | 8 通過（以 Tk scaling 對應 100／125／150% 字體縮放，含小視窗及原新增工具；不等同跨螢幕 Windows DPI 人工驗收） |
| Single 真實 ttk＋原 UI／Global／輸出／Editor | 29 通過；`tmp/double-waler-single-final.log` |
| source recovery／source／state | 63 通過；`tmp/double-waler-recovery-verified.log` |
| schema6／result1／來源／解除 round-trip | 25 通過；`tmp/double-waler-roundtrip.log` |
| 舊 Project／schema3／editing | 120 通過；`tmp/double-waler-project-verified.log` |
| 原 Waler evaluator／characterization＋pair | 61 通過；`tmp/double-waler-pair-solver.log` |
| Global oracle／原 Global／pair | 43 通過；`tmp/double-waler-global.log` |
| architecture boundaries 及鄰近 suites | 51 通過（包含全部 27 個 boundary checks）；`tmp/double-waler-boundaries-verified.log` |
| contact／BIM／repair／Corner／elevation | 358 項中 355 通過、3 個既有失敗；`tmp/double-waler-contact-regression.log` |
| 現行接觸面完整模組 | 83 通過；`tmp/double-waler-contact-current.log`。一般 Waler row 的 expected keys 加入本案新欄位，另確認空分組及 contact state 不寫入正式 row。 |
| 現行 Main 介面＋鄰近雙圍令採用／Editor／Single ttk／Global | 66 通過；`tmp/double-waler-main-verified.log`。更新舊介面測試替身的新預設欄位／`result_id` 關鍵字，Editor 採用使用正式 WalerPlanEditResult，不放寬原交易斷言。 |
| 既有支撐設定真實 Tk 重跑 | 20 通過；`tmp/double-waler-jack-settings-verified.log`。全量曾出現一項鍵盤焦點失敗；同項獨立重跑及整個模組重跑均通過，未修改該測試或支撐介面程式。 |
| 最終完整 unittest discover | 已執行 3,279 項；原始結果為 5 failures／8 errors／1 skipped。九項舊測試契約問題修正後完整模組重跑通過，一項焦點失敗未持續重現且原模組重跑 20 項通過；目前未解為三項獨立 baseline 失敗。原始 `tmp/double-waler-full-current.log` 與分類 `tmp/double-waler-full-summary.json` 均保留。 |

真實 Tk 測試因 sandbox 無法讀取既有 Tcl scripts，在核准的外部測試程序中執行；未以 skip 代替新增 UI 驗證。舊的完整執行 `double-waler-full-final.log` 因載入尚未更新的 schema writer 斷言且未涵蓋最後方向修正而中止，不當成最終結果。Schema writer 的舊 expected 5 改為現行 6；舊檔載入保留舊 label 的 assertions 沒有因此改為 6。

最新完整執行載入後，另發現 `test_contact_face_state_is_review_only_and_project_row_is_unchanged` 的舊 expected keys 未包含本案正式新增的 `SharedLayoutGroup`。該項原斷言未放寬：更新為現行精確 keys，並新增一般圍令分組必須為空字串的檢查。未修改 production code，整個現行接觸面模組 83 項重跑通過；完整執行原始 log 中的這一筆失敗須連同重跑結果閱讀，不列為未解失敗。

同輪發現 `test_interface_presentation` 的八項錯誤均來自舊 SimpleNamespace／Mock 未包含新 `shared_layout_group`／`paired_results` 契約或不接受 Editor 的 `result_id`。更新測試替身及精確呼叫斷言後，該模組 44 項與相鄰雙圍令 suites 合計 66 項通過；本次未以 production fallback 掩蓋不完整測試替身，也沒有刪除或忽略原測試。完整 log 的八項錯誤應與此現行重跑結果一同閱讀。

`test_support_jack_settings_gui...test_keyboard_can_choose_quantity_and_tab_only_visits_visible_controls` 在全量曾失敗；同項獨立重跑通過（`tmp/double-waler-jack-keyboard.log`），整個原模組 20 項亦重跑通過。該次失敗未持續重現，保留紀錄而不以修改本案外支撐介面或放寬斷言處理。

完整回歸亦通過 `test_support_shim_fixture_regression` 兩項實圖 Solver 測試，包括原候選池／方案摘要 SHA-256 與固定評分，不調整其預期值。最後執行 `openspec validate add-double-waler-shared-layout --strict` 通過；逐 Requirement／Scenario／task 的核對見上表。完整執行後僅更新上述測試契約與驗證文件，production code 未再變更，因此不為同一程式版本重複整輪長時間回歸。

## 既有失敗

以下三項為 Y05 舊固定顯示 ID 斷言。在本工作樹將 `dxf_import.importer.prepare_double_waler_group` patch 為未觸發 outcome，三項仍全部失敗，獨立紀錄為 `tmp/double-waler-contact-disabled-baseline.log`。保留原 assertions，未為本 change 改寫無關期望：

1. `Y05BraceCenterAuthorityRegressionTests.test_b8_rejects_local_160_width_and_uses_300_outer_envelope`：expected W14／W13，baseline 及本案均為 W12／W11。
2. `Y05BraceSourceCharacterizationTests.test_characterization_separates_general_pure_and_connection_outcomes`：同上固定 W* 差異。
3. `Y05S19WalerConstrainedRegressionTests.test_actual_d4b_characterizes_local_pair_then_imports_whole_section`：expected W7／W15，baseline 及本案均為 W7／W13。

這些失敗不表示完整 suite 全綠；最終評估必須保留此限制。未改動的其他 active changes、主規格歷史落差及本案外工程問題，不在這次實作中順便修正。

## 封存核對（2026-11-06）

- 依使用者明確指示封存，49／49 tasks 完成，四項 planning artifacts 均為 done；上述三項 baseline 失敗及缺圖限制照實保留，不重新標成成功。
- 全部 11 份 delta 完成逐 Requirement 同步：新增 `double-waler-shared-layout`／`dxf-double-waler-recognition` 兩份主規格，合併其餘九份；共 17 項新增及 16 項修改。33 項內容與 delta 一致，既有 Purpose 及未涉及的 Requirements 保留，重跑合併無剩餘差異。
- `openspec validate --specs --strict`：67 passed、0 failed；同步後 change 的 strict validation 亦通過。這是文件與規格驗證，封存本身未重跑 production tests。
- 來源 change 目錄已移至 `openspec/changes/archive/2026-11-06-add-double-waler-shared-layout`，包含 `.openspec.yaml`、完整 specs、tasks 及驗證證據說明；本輪不修改 production code 或 tests。
- 專案 development-history updater 回傳 `updated`；`docs/DEVELOPMENT_HISTORY.md` 已新增唯一封存紀錄，明載同步範圍與既有測試警示。README 與封存文件的相對連結已修正。
