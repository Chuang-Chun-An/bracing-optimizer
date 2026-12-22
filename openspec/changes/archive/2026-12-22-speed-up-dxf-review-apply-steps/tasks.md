# Tasks

## 實作前閱讀

- 第 1 組：proposal「現況與目標」；design D1；`dxf-review-engineering-data-presentation`「顯示重算必須重用既有 helper 且只產生投影」。
- 第 2 組：design D2 與「等價條件」；`dxf-double-waler-settings`「證據重用須保留完整依賴及交易目前性」。
- 第 3 組：design D3、D4、「風險」；兩份 spec delta 的新增段落與新增 Scenario。
- 第 4 組：proposal「需要你確認的事」「重新評估的條件」。

## 1. 問題清單共用一次角撐連接檢查

- [x] 1.1 修改 `dxf_import/validation.py` 的 `build_problem_records()` 與 `_project_problem_description()`（D1）。驗證：一次 `build_problem_records()` 最多呼叫一次 `evaluate_corner_brace_connections()`，沒有角撐連接訊息時不呼叫；單獨呼叫 `_project_problem_description()` 的行為不變。
- [x] 1.2 新增測試：以計數方式驗證呼叫次數，並以 Y29 排除後狀態比對修改前後的問題清單內容與順序逐筆相同。驗證：既有診斷文字測試不修改也通過。

## 2. 內容摘要改為等價的快速算法

- [x] 2.1 修改 `dxf_import/waler_pair_permission_context.py` 的 `evidence_signature()`（D2）；呼叫端不變。驗證：判斷順序與錯誤訊息和 `_frozen` 相同。
- [x] 2.2 新增測試：保留原算法作為對照，比對邊界型別與 Y29 各階段、Y05 審查狀態的雜湊逐一相同；非有限浮點數與不支援型別仍報錯。驗證：既有雙路與權限測試不修改也通過；記錄 Y29 開啟雙路視窗前後秒數。

## 3. 排除結果等於重新辨識，暫停重開可沿用

- [x] 3.1 修改 `dxf_import/review_workflow.py` 的 `plan_source_exclusion_change()`：在私有複本上執行 `_rebuild_derived_state()`，以整理後的結果組成預覽與提交內容（D3）。驗證：失敗時 live Workflow 不變；`_adopt_source_exclusion_plan()` 仍只做指派。
- [x] 3.2 新增測試：設計模式下排除與還原後，材料來源標記、問題清單、訊息與確認狀態，和以相同存檔內容重新辨識的結果相同。驗證：涵蓋 spec 的「排除後結果等於重新辨識」「還原來源後結果等於重新辨識」。
- [x] 3.3 把成果版本標記的設定移到 `_recognize_staged_with_trace()` 結尾，只在設計模式下設定（D4）。實作前先以 Y29 各階段比對沿用與重新辨識的結果；某條路徑有差異就不標記該路徑並回報。驗證：第一次辨識的結果不變。
- [x] 3.4 新增測試：排除來源後、修改高程後暫停重開會沿用暫存成果且結果與重新辨識相同；沒有成果版本標記的暫存成果會重新辨識。驗證：涵蓋 spec 新增的三個 Scenario；既有暫停重開測試不修改也通過。

## 4. 驗證與收尾

- [x] 4.1 用 Y29 模擬流程比較修改前後：每個步驟的狀態、問題清單、訊息相同（排除後的材料標記與訊息順序依 D3 改為重新辨識的結果），並記錄排除、LISP 補線、改高程、開啟雙路視窗、暫停重開的秒數。驗證：沒有預期外的差異。
- [x] 4.2 執行 DXF 審查、來源排除、暫停重開、雙路與雙圍令、初始設計設定相關的 focused 測試，以及 boundary 測試。驗證：結束碼皆為 0。
- [x] 4.3 若有修改既有測試的斷言，請 Codex 審查並逐條判定。驗證：審查紀錄寫入 `tmp/speed-up-dxf-review-apply-steps/review_N.md`，沒有放寬檢查。
- [x] 4.4 提交後執行全套 `--clean` 驗證。驗證：結束碼為 0，沒有新失敗。
- [x] 4.5 對照 proposal、design、spec、tasks 完成 OpenSpec 驗證，寫入 `verification.md`。驗證：`openspec validate --strict` 通過，沒有超出範圍的修改。
