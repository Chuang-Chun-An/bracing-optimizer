# 實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「不變事項」及本檔「實作前閱讀」，先確認本次只改顯示。
- **P1 實作前閱讀**：依下表讀取該組 design Decisions／Requirements，完成一組 focused tests 後再往下。
- **P2 需要時再讀**：現行主規格的採用與快照、Domain／Solver 工程限制及封存歷史；未修改相關 owner 時可以先跳過。

## 實作前閱讀

| 任務組 | Proposal | Design | Spec Requirement |
| --- | --- | --- | --- |
| 1 紀錄與狀態 | 「主要流程」「In Scope」 | D2、D5 | [圍令 delta](specs/single-waler-candidate-selection/spec.md)「計算狀態與重要問題須直接可見」「執行紀錄須按需開啟且保留同輪內容」 |
| 2 圍令版面與明細 | 「現況與目標」 | D1、D3、D5 | 圍令 delta「候選視窗沿用單支支撐的操作」「選中方案須先呈現工程摘要再展開評分拆解」 |
| 3 支撐閱讀方向 | 「範圍與方向約定」「不變事項」 | D4、D5 | [支撐 delta](specs/single-support-reoptimization/spec.md) 全部三條 Requirements；[工程鄰接](../../../specs/support-adjacency/spec.md) 最近已勾與實體範圍條款 |
| 4 整合與交付 | 「Impact」「Out of Scope」 | 「驗證策略」「Architecture Alignment」「相容與遷移」 | 兩份 delta 全部；[執行中關閉政策](../../../specs/solver-dialog-running-close-policy/spec.md) 與兩個單支主規格的採用／失效條款 |

每次 structural edit 前重讀當時最新版受影響檔案。工作區有既有變更，不執行 reset／checkout／覆寫，也不修改其他 active changes。不得改 `support_adjacency.py` 的 row direction、`optimize_single_support.py` 的 relation／計算順序或任何 Solver 參數來達成顯示需求。

## 1. 先完成圍令執行紀錄與可見狀態

- [x] 1.1 在 `waler_solver_dialog.py` 實作本輪記憶體 log buffer、重設與主執行緒 append，將原 `_append_message()`、worker logger／traceback 及記憶載入轉入既有 queue bridge；保持原 lease／registry／memory 時序。驗證：新增 focused tests，未開檢視仍完整累積、下一輪不混入上一輪訊息、記憶載入清楚標來源且不呼叫搜尋。對應 D2、圍令紀錄 Requirement。
- [x] 1.2 實作單一附屬唯讀紀錄視窗與狀態旁入口，不設額外獨占 grab；重開從同一 buffer 投影、開啟中接續追加、保留非底部捲動位置、父關閉清理。驗證：真實 Tk 測試覆蓋重複開啟 focus、關閉期間持續收集、重開內容一致、子關閉不停止計算、父關閉沒有遺留檢視／callback。對應 D2、圍令紀錄 Requirement。
- [x] 1.3 將長度／料長／請求建立錯誤、worker 啟動／完成錯誤、搜尋限制、零候選、取消、記憶、失效與採用拒絕接到主狀態，保留完整原因及診斷；維持 execution gate。驗證：focused tests 顯示重要原因不需開 log 可見、未找到不宣稱無解、stale 後晚到進度不覆寫、套用狀態與正式成果不變；重跑 `tests.test_solver_dialog_operation_gate`、`tests.test_solver_dialog_close_policy`。對應 D2、D5、圍令狀態 Requirement。

## 2. 精簡圍令主畫面與評分拆解

- [x] 2.1 移除 `waler_solver_dialog.py` 的雙層摘要 LabelFrame 與底部常駐 log，依 spec 配置構件資訊／狀態／候選／圖塊／單一明細／操作列，保留輸入條件入口及原最小尺寸。驗證：`tests.test_result_history_ui` 的真實 Tk 測試確認結構、三個按鈕可操作、最小尺寸正常、沒有第二個常駐 log 區；單支支撐及全域視窗不受影響。對應 D1、圍令候選視窗 Requirement。
- [x] 2.2 在 `result_formatters.py` 增加預設相容的可選拆解輸出控制，維持既有摘要、完整輸出及所有相容推導，不新增／修改評分公式。驗證：formatter focused tests 比較預設輸出維持、收合保留長度／餘量／總分、展開分項等於原值、無法計算時不新增假零分。對應 D3、圍令拆解 Requirement。
- [x] 2.3 在圍令方案明細增加預設收合的評分控制，維持同一視窗選擇；摘要常駐材料順序／接點／問題，切換候選完整同步。必要時僅對 `candidate_panel.py` 增加預設相容的可選插槽。驗證：切換兩案、展開／收合及 resize 後圖塊／摘要／分項／套用指向同一案；控制本身不呼叫 optimizer／採用 callback。對應 D3、圍令拆解 Requirement。
- [x] 2.4 在 `tests.test_result_history_ui` 與必要的單支圍令 GUI 測試，覆蓋輸入條件展開、完整錯誤換行、紀錄開關與小視窗操作；做 Windows 100%／125% 縮放視覺驗收並留存截圖或明確記錄環境限制。驗證：重跑該組 GUI focused tests 及 `tests.test_interface_presentation`，確認單支支撐原版面、五案限制、明確套用／取消不變。對應 D1、D3、D5、圍令全部顯示條款。

## 3. 單支支撐由左至右顯示前後側

- [x] 3.1 在 `single_support_input.py` 為 session 增加顯示順序，依既有橫向軸及零值容差選擇方向；保留原 neighbors tuple／relation、baseline 及工程 contract，不新增保存或 cache 欄位。驗證：`tests.test_single_support_input` 覆蓋垂直、水平、兩類斜向及 ±ε 等號／兩側，原 neighbors／baseline／ordered units／pairs 完全維持。對應 D4、支撐方向與計算不變 Requirements。
- [x] 3.2 在 `single_support_solver_dialog.py` 以同一呈現 helper 對上方 scope 與每案 checks 套用顯示順序，前側先顯示、後側再顯示；不交換配對實體或修改既有 check.relation。驗證：`tests.test_single_support_dialog` 確認 S1、S2 上方／明細側別、來源與無鄰支一致，切兩案及 resize 不回到原標示，預覽不改正式 state。對應 D4、支撐一致映射 Requirement。
- [x] 3.3 加入 Y1A 幾何驗收：輕量案例用已核對 S1–S3 中點，完整案例沿 `tests.test_initial_single_support_y1a` 的正式 DXF 匯入流程，在記憶體明確分區／採用及勾選。驗證：S1 前無後 S2；兩側均勾時 S2 前 S1 後 S3；十五支內部順序仍 S15…S1。不得改案例 JSON／DXF 或假設使用者當前勾選；素材不可用則清楚 skip。對應支撐方向 Requirement 的兩個 Y1A Scenarios。
- [x] 3.4 在 `tests.test_optimize_single_support` 以固定候選池比較相同 request 僅顯示映射不同時的完整有序配對證據、候選 ordered pieces／score／counts／minimum／verdict 相等；擴充未勾、零 Jack、shared 單 lane、其他分區、row reorder／改 ID／全組端點反轉案例，保留混向拒絕。驗證：該組及 `tests.test_single_support_input` 通過，未動搜尋、pair evaluator 或 Domain 排序。對應 D4、D5、支撐計算不變 Requirement。

## 4. 整合回歸與規格驗證

- [x] 4.1 執行跨兩視窗的明確套用、記憶預覽、取消、零候選、錯誤、stale completion、CAD 更新與 close policy 回歸，確認新增紀錄／收合／映射不提交 state、不繞過 adoption baseline、不改正式 cache。驗證：`tests.test_result_history_ui`、`tests.test_single_support_dialog`、`tests.test_single_support_adoption`、`tests.test_solver_dialog_operation_gate`、`tests.test_solver_dialog_close_policy` 全部通過。對應 D5 及兩份 delta 的狀態／計算不變條款。
- [x] 4.2 完成 final regression：先跑 `tests.test_support_adjacency_geometry`、`tests.test_support_adjacency_phase2`、`tests.test_solver_input_builder`、`tests.test_optimize_single_support`、`tests.test_optimize_support_zone`、`tests.test_optimize_waler`、`tests.test_application_domain_boundaries`；再執行一次 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`。驗證：記錄通過／skip／失敗及既有問題，不刪測試、降低 assertion 或改 Solver 參數。對應 D4–D5、計算不變及架構邊界。
- [x] 4.3 功能驗證後僅更新 `docs/WORKFLOW.md`「單支支撐重算」附近的實際圍令版面、紀錄及左右閱讀行為；Architecture／Domain／Solver 真相維持，不把顯示改成工程規則。驗證：文字與已完成行為一致，diff 限於本 scope，未修改 main specs 或其他 active changes。對應 proposal Impact、D5。
- [x] 4.4 逐條對照兩份 delta 與 tasks 完成 OpenSpec implementation verification，記錄測試結果、Y1A 證據、GUI 截圖／環境限制及 scope review 到本 change 的 `verification.md`（含 P0／P1／P2 閱讀導航），執行 `openspec validate simplify-single-member-solver-dialogs --strict`。驗證：無未回報落差、無不相關修改；規格驗證通過不冒充功能驗證，未經新指示不自行同步或封存。對應全部 Requirements 及 Definition of Done。
