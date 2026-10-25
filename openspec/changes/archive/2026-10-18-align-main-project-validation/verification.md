# 實作驗證紀錄

## 閱讀導航

- **P0 現在必讀 1**：「結論與限制」確認通過範圍及未執行的 GUI 驗證。
- **P0 現在必讀 2**：「行為對照」確認五項修補有對應證據。
- **P1 實作前閱讀**：後續續作先讀 proposal／design／spec 與 tasks；高程 change 仍須自行完成。
- **P2 需要時再讀**：tmp/align_main_project_validation/regression_retry.json／regression_retry.log；初回失敗 log 供追查，Solver 搜尋細節可先跳過。

## 結論與限制

本 change 的 9 項任務已完成，無未決產品問題。修補未改 Solver scoring、搜尋參數、DXF recognition、Project schema 或一般未完成資料的保存政策。

- 第一組投影 focused：22 項通過。
- 編輯收尾／交易 focused：30 項中 24 通過、6 GUI skip。
- 完整功能 focused：41 項全部通過。
- 擴大回歸：336 項中 **329 通過、7 GUI skip、0 failures、0 errors**。
- `openspec validate align-main-project-validation --strict` 通過；相關 tracked files `git diff --check` 通過。

GUI skip 原因為 Tk 找不到可用 init.tcl。設定現有 Tcl/Tk 路徑及暫時複製 runtime 至 workspace 均無法完成初始化，未修改全域環境、未安裝套件；暫存 runtime 已清理。新 GUI 測試已加入，但不能宣稱已完成實際畫面驗收。Headless tests 已覆蓋編輯採用／取消、非法高程停止及回傳語意。

首回擴大回歸有 3 項 inspect.getsource 讀到相鄰函式的失敗；新程序重跑三項均通過，再完整重跑亦全部通過。重跑紀錄保存 main.py 執行前後相同 SHA-256（`94c269197b94099e5b29ce8851b6f8f1a355247f3ac945cf7308f5dd0eaa1676`）。未藉修改／削弱這三項測試解決，初回紀錄保留。

## 行為對照

| Spec／修補 | 實作 | 證據 |
| --- | --- | --- |
| 接受的連接必須帶入禁接點 | Domain waler_connection；validator 與 Waler input 共用 | test_waler_connection：0／10／50／超過 50 mm、有限端點、反向、零長、兩角色、角撐 offset、不改 XY |
| 驗證先收尾一般編輯 | Main validate_data 的既有 preflight | test_main_project_validation、engineering_edit_transactions；GUI cancel case 已加入但環境 skip |
| 雙路 Jack 契約 | ProjectDataValidator canonical count／target 比較 | test_project_validation_rules：衝突兩列、同值重複 target、普通混合及非法單列 |
| 整數庫存 | 基本 validator 回報欄位，不自動改值 | test_project_validation_rules：小數／bool／非有限／負值拒絕、整數值表示及零庫存接受 |
| 基本資料與求解準備分開 | ProjectSolverReadiness；Main 原訊息框 | readiness／Main tests：未分區、真實 builder 幾何拒絕、不可達 target、shared merged piles、named spec、RC／blank／Qty 0、空 Project、不搜尋及唯讀 |

## 回歸執行方式

使用 `.venv/Scripts/python.exe -B` 與 unittest loader，載入 regression_retry.json 中列出的 20 個 test modules，以 TextTestRunner verbosity 2 執行並保存完整 log。涵蓋 Main editing／交易、CAD、Application／Presentation boundaries、Support／single／global Waler use cases，以及 adjacency、Jack、required joints、projected spacing regression。

## Scope Review

保留 From／To 留白、空白規格 fallback、RC 排除、Qty 零可採購、Zoning 可保存與普通支撐混合 Jack 設定。準備提示沒有加入 CAD／Save gate；未更動既有成果或歷史 verdict。高程缺值、跨高程關係、同高程 duplicate、Brace 完整關係原子性與所有計算旁路 gate 仍由 enforce-same-elevation-connections 負責，未在本次冒稱完成。未封存或執行 Git state-changing 操作。
