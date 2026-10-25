# 分析結果頁籤攤平設計

## 閱讀導航

- **P0 現在必讀**：D1「同層組裝」、D2「正式成果與刷新」，了解如何移除一層並避免兩頁資料分歧。
- **P1 實作前閱讀**：處理 `main.py` 前讀 D3「導覽與共用資訊」；修改測試前讀 D4「行為驗證」。需求以 [delta spec](specs/result-history-selection/spec.md) 為準，範圍以 [proposal.md](proposal.md) 為準。
- **P2 需要時再讀**：「風險與取捨」「相容性與回復」；遇到刷新錯誤才追讀現有 projection guard。可先跳過 Solver、DXF 辨識與資料 migration 文件。

## 方案摘要

由 `main.py` 的 `analysis_notebook` 擁有五個直接子頁。把 `ResultHistoryPanel` 改成不含 Notebook 的單一視角元件，同一類別分別建立構件及批次視角；共用既有投影、預覽與編輯方法，兩個實例不保存各自的正式成果。驗證與範圍資訊保留一組共用元件，只在兩個歷史頁顯示。

本設計的「視角」是畫面用途與可用操作；「投影」是由正式 Project 成果產生的顯示資料；「查看位置」只包含選取列等 UI 狀態，並非正式選用。

## 決策對照

| 決策 | 對應 Requirement | 對應任務群組 |
| --- | --- | --- |
| D1 同層組裝與固定視角 | [結果頁提供構件總覽及計算紀錄](specs/result-history-selection/spec.md#requirement-結果頁提供構件總覽及計算紀錄) | tasks §1、§2 |
| D2 單一正式成果與同步刷新 | [兩個結果歷史頁同步顯示同一份正式成果](specs/result-history-selection/spec.md#requirement-兩個結果歷史頁同步顯示同一份正式成果) | tasks §1、§2、§3 |
| D3 直接導覽與共用驗證資訊 | [結果入口與輔助資訊對應目前頁面](specs/result-history-selection/spec.md#requirement-結果入口與輔助資訊對應目前頁面) | tasks §2、§3 |
| D4 真實 Tk 行為驗證 | delta spec 全部 Scenario | tasks §1–§4 |

## 背景與現況

動機見 proposal「Why」。目前已確認的整合點：

- `_create_results_tab` 建立四個分析頁，把唯一 `ResultHistoryPanel` 放在「配置結果」內。
- `ResultHistoryPanel` 自建 Notebook，以索引判斷總覽或批次，並共用一組方案列表、材料圖塊及問題明細。
- `_refresh_results_tree` 先更新正式歷史投影，再刷新 `history_panel`、驗證狀態、材料及操作狀態。
- `_select_results_tab` 目前選取 `configuration_results_tab`；目前區域文字由 `_update_context_toolbar` 讀分析頁標籤。
- `result_validation_var`、`result_scope_var`、`result_scope_label` 已有其他刷新使用者，範圍提示還會更新顏色。
- `tests/test_result_history_ui.py` 以真實 Tk 驗證批次逐支操作禁止；`test_engineering_edit_gui.py` 透過 `app.history_panel.members` 查看狀態。

此次跨 `main.py` 與結果歷史元件重新組裝，且需要先決定刷新及元件生命週期，因此建立 design，並非純文字重新命名。

## 設計目標與界線

目標是移除內部 Notebook，讓既有五個功能直接到達並維持同一正式配置。技術上不修改 Application 選用交易、不移植驗證邏輯、不引入新的成果 model／事件系統；也不藉機刪除舊結果樹 fallback。

## 決策

### D1：主分析 Notebook 組裝五個頁，結果元件以固定視角建立

`_create_results_tab` 建立構件總覽與計算紀錄兩個獨立 Frame，後接原材料、診斷、匯出頁。初始選取構件總覽。為兩個結果頁保存明確 Frame 參照，導覽不以數字索引猜測。

`ResultHistoryPanel` 以明確固定視角參數建立，例如 `view="members"` 或 `view="batches"`。每個實例只建立自身頂部列表及共用下部內容，不再建立 Notebook。總覽有構件列表及逐支選用；批次有批次列表、整批選用，逐支操作停用並由 handler 同步防守。材料圖塊、問題明細與人工編輯共用既有方法，不各寫一份工程解讀。

保留 `app.history_panel` 指向總覽實例，`app.results_tree` 仍指向其 `members`，降低既有介面依賴的變動；另以明確屬性保存批次實例。內部 `panel.notebook` 是被移除結構，相應 GUI 測試改操作外層真實 Notebook，保留原有狀態與副作用 assertions。`configuration_results_tab` 若仍需短期內部相容，可指向總覽 Frame，但不得對使用者呈現舊頁籤。

**替代方案**：把既有兩個 Tk Frame 動態重新掛到另一個 parent，涉及 Tk 元件固定 parent 與共用下部內容，風險高；完全複製兩個類別會造成操作限制和顯示邏輯漂移，均不採用。

### D2：沿用一個成果 model，以既有刷新入口同步兩頁

正式 truth 為 `_ensure_project_results()` 回傳的 `ProjectResultModel` 及其 `plan_records`、`batches`、`selected_plan_ids`、`current_validation`；構件來源為目前 `ProjectDataModel`。兩個 UI 實例只保留 widget 資料與查看位置，不能複製一份可獨立修改的成果 model。

`_refresh_results_tree` 沿用原順序：取得目前 model、更新一次歷史投影、刷新兩個視角、更新共用驗證／材料／操作狀態。每個視角刷新時重新取目前 model，避免正式交易以新 model 取代舊 model 後繼續讀舊參照。開啟、清空、採用、選用、人工修改與驗證均沿既有正式刷新路徑；換頁只更新 UI 情境與 footer 顯示，不再另觸發正式投影或完整驗證。

兩頁各自依穩定 member／batch／plan identity 保留有效查看位置。重建列表後只恢復仍存在且屬於該列表的選取；失效時清除方案列表、圖塊與明細。切換 Project 時清除兩頁查看位置，即使不同 Project 恰好有相同顯示 ID，也不沿用前一 Project 的查看狀態。

選用、整批選用與人工編輯仍呼叫原有 app callback。批次視角的 click／space／直接 `_toggle` 都必須拒絕逐支選用。歷史圖塊只讀所選列；右側正式預覽、材料與匯出仍讀正式選用。

沿用 `_project_after_commit`／projection guard 的錯誤邊界：任一頁刷新出錯不撤回正式成果。不要新增 UI 自動復原交易或用另一頁的舊內容補造 model。

**替代方案**：每頁持有自己的成果副本會形成兩個 truth；只在切換頁面時才更新隱藏頁會增加 stale model 與漏刷入口，均不採用。兩次 widget 填表的成本接受，投影計算只做一次，不新增效能調參。

### D3：導覽指向總覽，驗證與範圍保留一組共用元件

`_select_results_tab` 直接選取外層分析工作區及構件總覽 Frame。使用者手動離開／返回工作區不呼叫此明確跳轉，不重設其分析頁。

把現有 validation bar 與範圍 label 組成分析工作區內、Notebook 外的共用 footer；只在總覽或紀錄為目前分析頁時顯示，其他三頁隱藏。兩頁使用同一 `result_validation_var`、`result_scope_var` 及 `result_scope_label`，包含範圍文字顏色；按鈕沿用 `_validate_current_results`（既有工程草稿守衛後呼叫 `_schedule_result_validation`）、`_show_current_validation_details`。透過局部 layout 排序保留 footer 的可操作空間，不建立兩組驗證資料或回呼。

`_on_analysis_tab_changed` 在更新目前區域與操作列時，同步 footer 可見性；初始化要容許回呼早於 footer 建立。保留通用目前區域規則，使五頁自然顯示「分析結果／頁名」，不加入工程編輯操作。

匯出說明改稱「構件總覽中目前選用的方案」或「目前選用方案」；只更正已消失的導覽名稱，保留一般描述配置結果的文字。材料、診斷、匯出頁仍為原 Frame 及原功能，右側 `MainPreviewSurface` 不重建。

**替代方案**：在兩頁各建驗證 footer 雖能共用變數，仍需同步顏色及按鈕狀態；單一 footer 可直接沿用所有既有 label 參照。將 footer 常駐所有分析頁會增加未要求的畫面變動，故只在兩個歷史頁顯示。

### D4：以可觀察行為驗證結構、操作及同步

- `test_result_history_ui.py`：覆蓋固定視角與外層 Notebook 整合；維持支撐／圍令兩種批次的 click、space、停用按鈕與直接 handler 防守；確認明確整批選用才更新正式配置，總覽仍能逐支勾選，兩頁可編輯原歷史方案。
- `test_main_window_layout_smoke.py`：驗證三個工作區、五頁名稱順序與同層關係、無第三層結果 Notebook、預設／明確跳轉／手動返回行為；900×600、1024×768、最大化下切換五頁並確認內容與 footer 可使用。標籤可點擊與內容可操作須實際檢查，不能僅呼叫 `select` 就視為通過。
- 以完整 app fixture 驗證單支／整批選用、人工修改、驗證及 Project 更換後兩頁一致；換頁前後比對正式 payload、dirty、驗證呼叫次數及 Solver callback。處理空資料、移除選取列與各頁查看位置。
- `test_interface_presentation.py` 保留匯出功能位置檢查，補充導覽文字；既有 actions、engineering edit GUI、preview popout 測試作回歸。新增 behavior 測試優先於只比對 source 字串。

## Architecture Alignment

沿用 [ARCHITECTURE.md](../../../../docs/ARCHITECTURE.md) §3.1／§3.2。改動位於 Presentation：`main.py` 組裝及協調 UI，結果元件負責列表、預覽及事件；正式狀態與選用交易繼續歸 Application。依賴方向保持 Presentation → Application → Domain／Algorithms，Infrastructure contract 不變。

不把合法性、材料計算、人工編輯或批次選用規則移入視角元件；diagnostics、summary、export 仍沿既有來源。這不是新的 Architecture 決策，不需為此重寫 Architecture、Domain 或 Solver 文件；實作完成後更新 README 主畫面與 Workflow 結果導覽的必要敘述。

## 風險與取捨

- **事件早於元件完成建立** → 初始化明確設定預設頁與 footer，回呼保留局部存在檢查，測試空 Project 起動。
- **拆成兩個 widget 後漏刷或保留過期選取** → 單一刷新入口更新兩頁，Project 切換清除查看位置，移除列清空下部內容。
- **批次頁變成可逐支選用** → 固定視角 guard 與 GUI／直接 handler 雙重驗證，不能只停用按鈕。
- **五標籤在小視窗超出分析區** → 實測標籤區域與操作，必要時僅調整分析區局部間距／尺寸；不得偷偷縮減入口或改為方案 B。
- **其他工作正在修改共用 `main.py`** → apply 前重讀相關方法及工作樹差異，只合併本次導覽修改，保留其他 change；本提案階段不改任何程式。

## 相容性與回復

無 Project schema、serialization 或新 UI preference persistence，舊專案仍沿既有讀取與歷史正規化。每次新主視窗初始使用總覽，視窗內手動返回保留當前分析頁；不承諾跨啟動記住頁籤。

實作依固定視角元件、主畫面組裝／刷新、整合回歸依序完成。若需回復，只回復本 change 的 Presentation／測試／導覽文件改動，既有資料與正式成果不需回復或轉換；不覆寫其他進行中的變更。

## 待決事項

無阻擋產品或技術方向的待決事項。固定視角參數的具體型別及輔助函式名稱可在 apply 時決定，不改變上述 contract。
