# 分析結果頁籤攤平實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「不變事項」與本檔「實作前閱讀」；實作前確認這次只採方案 A。
- **P1 實作前閱讀**：依下表讀對應 [design.md](design.md) Decision 及 [delta spec](specs/result-history-selection/spec.md) Requirement，不必每組重讀所有文件。
- **P2 需要時再讀**：[主結果歷史規格](../../../specs/result-history-selection/spec.md) 的人工修改／原子性、[ARCHITECTURE.md](../../../../docs/ARCHITECTURE.md) §3.1／§3.2；可先跳過 Solver、Domain 工程限制、DXF 辨識與 schema migration。

## 實作前閱讀

下表以 R1 指「結果頁提供構件總覽及計算紀錄」，R2 指「結果入口與輔助資訊對應目前頁面」，R3 指「兩個結果歷史頁同步顯示同一份正式成果」，三者均位於本 change delta spec。

| 任務群組 | Proposal 段落 | Design 決策 | Spec 與驗證重點 |
| --- | --- | --- | --- |
| §1 固定視角元件 | 不變事項、In Scope | D1、D2、D4 | R1 的完整欄位／批次操作防守、R3 的查看位置 |
| §2 主畫面整合 | 現況與目標、主要流程 | D1–D4 | R1 的五頁層級、R2 的導覽／驗證、R3 的同步刷新 |
| §3 整合行為 | 不變事項、Impact | D2–D4 | R1–R3 的狀態、副作用與相容性情境 |
| §4 完成驗證 | In Scope、Out of Scope、Impact | Architecture Alignment、風險與取捨 | 全部 Scenario 及 scope 對照 |

依 §1 → §2 → §3 → §4 實作；每組 focused tests 通過後再往下。勾選表示對應行為與驗證均已完成，證據見 [verification.md](verification.md)。

## 1. 將結果歷史元件拆成固定視角

- [x] 1.1 修改 `bracing_optimizer/presentation/result_history_panel.py`，讓同一元件以固定構件／批次視角建立、移除內部 Notebook，重用方案列表、材料圖塊、問題明細及人工編輯流程；調整 `tests/test_result_history_ui.py` 元件 fixture，驗證 R1 的完整構件／批次欄位、零方案、RC 不適用及無內層頁籤。
- [x] 1.2 以視角防守 `_toggle`、click、space 與按鈕，批次保留「選用此批方案」及人工編輯、總覽保留逐支選用；在同一 GUI 測試保留支撐／圍令兩種情境的原狀態 assertions，驗證 R1 的逐支禁止不能繞過，且雙頁人工編輯仍呼叫既有 callback。
- [x] 1.3 調整元件刷新取得當前正式 model，分別保留有效構件／批次及方案列選取，清除失效列的圖塊與明細；新增 R3 空資料、刪除目前列、保留查看位置測試，執行 `.\.venv\Scripts\python.exe -m unittest tests.test_result_history_ui -v` 通過。

## 2. 在主畫面建立五個同層分析頁

- [x] 2.1 修改 `main.py::_create_results_tab`，建立指定順序的五頁與兩個固定視角實例，保留 `history_panel.members`／`results_tree` 的總覽參照，接入單一歷史投影與兩頁刷新；在 `test_main_window_layout_smoke.py` 驗證 R1 的頁名、同層關係、初始總覽、無第三層結果 Notebook，並測空 Project 可起動。
- [x] 2.2 修改 `_select_results_tab`、分析頁切換與共用 footer 組裝，兩歷史頁共用原驗證／範圍變數、label 與 callback，其他三頁隱藏 footer；新增 R2 測試，驗證從任一頁明確跳轉至總覽、手動離開返回保留原頁、雙頁驗證及明細可操作、範圍顏色一致、目前區域正確且無工程編輯操作。
- [x] 2.3 更新 `main.py` 匯出頁等導覽文字，保留材料／診斷／匯出 Frame 及右側共用預覽；於 `test_interface_presentation.py` 保留原匯出功能位置 assertions 並驗證 R2 不再指向舊頁籤。執行 `.\.venv\Scripts\python.exe -m unittest tests.test_result_history_ui tests.test_main_window_layout_smoke tests.test_interface_presentation -v` 通過。

## 3. 驗證跨頁正式狀態與小視窗行為

- [x] 3.1 在 `test_result_history_ui.py` 或緊鄰的主畫面 GUI 測試，以完整 app fixture 覆蓋新採用、逐支選用、整批選用、人工確認及結果驗證後兩頁的選用／批次使用數／驗證狀態；依 R3 比對材料與正式預覽仍來自正式選用，依 R1 證明換頁與歷史預覽不改 payload、dirty、計算時間，不觸發 Solver／完整驗證。
- [x] 3.2 接好 `main.py` 既有開啟／清空 Project 與刷新路徑中的兩頁 UI 狀態清除，新增同名構件跨 Project、刪除目前查看構件／批次、清空 Project 的 R3 整合測試；注入任一頁刷新失敗，驗證沿既有 projection guard 且已提交成果不回滾。
- [x] 3.3 擴充 `test_main_window_layout_smoke.py`，在 900×600、1024×768 與最大化下實際檢查五個頁籤標籤可點擊及頁面內容可用，總覽／紀錄保留列表捲動、圖塊、明細及驗證控制；若必要只調整分析區局部 layout，完成 R1 小視窗情境並記錄人工視覺檢查結果，不以程式 `select` 成功代替可點擊驗證。

## 4. 文件、回歸與 OpenSpec 完成驗證

- [x] 4.1 功能驗證通過後，僅更新 `README.md`「6.3 分析結果」與 `docs/WORKFLOW.md` 的結果頁導覽說明，對照 proposal 與 R1／R2 確認五頁及選用語意一致；不提前將未完成行為寫成現況，不改 Domain／Solver／Architecture 規則。
- [x] 4.2 執行 final regression：`.\.venv\Scripts\python.exe -m unittest tests.test_result_history_ui tests.test_main_window_layout_smoke tests.test_interface_presentation tests.test_result_history_actions tests.test_result_history_delivery tests.test_engineering_edit_gui tests.test_main_preview_popout -v`；記錄通過／失敗／skip，GUI skip 不算完成 GUI 驗證，在可用 Tk 環境補驗，不刪測試或降低 assertion。
- [x] 4.3 完成 OpenSpec implementation verification：逐一對照 delta spec 全部 Scenario、design D1–D4、tasks 及 proposal scope，執行 `openspec validate flatten-analysis-result-tabs --strict`，確認無 Application／Solver／格式越界與無不相關修改，交付驗證證據及已知限制；本任務不自動封存、同步主規格或修改 Git 狀態。
