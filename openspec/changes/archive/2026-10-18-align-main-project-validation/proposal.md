# 主畫面資料驗證與求解準備檢查一致化

## 閱讀導航

- **P0 現在必讀 1**：「快速摘要」「現況與目標」掌握漏算風險與修補結果。
- **P0 現在必讀 2**：「主要流程」「不變事項」「範圍」確認基本錯誤與求解準備提示的差別。
- **P0 現在必讀 3**：「決策與相鄰 change」確認庫存政策及高程工作的邊界。
- **P1 實作前閱讀**：design.md D1～D4、specs/main-project-validation/spec.md 全文、tasks.md「實作前閱讀」。
- **P2 需要時再讀**：docs/DOMAIN.md §4.7～4.8、§5.1、§6.2；高程 change 的 D5。Solver 搜尋、評分、DXF 辨識與成果輸出規格可先跳過。

## 快速摘要

- 主畫面連接驗證接受端點偏離圍令 50 mm，但圍令輸入投影只接受近乎精確共線，已重現通過後漏掉禁接點。
- 沿用現行 50 mm 有限線段距離，讓驗證與禁接點共用同一投影，不修改正式座標。
- 獨立驗證按鈕先完成一般欄位／高程草稿；取消或非法時停止，不驗證舊值。
- 雙路支撐須具有相同 Jack 數量與完整目標區域；把既有求解前規則提早回報。
- 求解準備提示獨立呈現，不改允許保存未分區或不合法分區的政策，也不重新搜尋方案。

## 現況與目標

| 項目 | Before | After |
| --- | --- | --- |
| 端點偏離 10 mm | 驗證通過，圍令禁接點可能遺漏 | 驗證接受的連接會產生對應 station |
| 按驗證時有草稿 | 按鈕未主動完成草稿 | 與求解相同先收尾，失敗就停 |
| 雙路 Jack 不同 | 建立 Solver input 才拒絕 | 基本資料驗證直接定位群組 |
| 未分區／分區幾何／不存在的 Jack 區域／規格無料長 | 分散到後續才發現 | 同份畫面報告列為求解準備提示 |

## 主要流程

1. 收尾一般 cell、detail 與高程草稿，沿用既有變更確認；Jack／斷點的明確套用草稿不自動提交。
2. 執行無副作用的基本資料驗證，錯誤沿原畫面定位並阻擋。
3. 基本資料合法後，唯讀彙整各分區與構件的求解準備問題。
4. 以現有訊息框區分錯誤、警告及求解準備；開始求解時仍由既有選取範圍 gate 判定。

## 不變事項

維持原 From／To 留白、空白材料規格 fallback、RC 不參與材料分段、Qty 零仍可採購政策。維持 Zoning 可編輯／保存，普通相鄰支撐的 Jack 設定不必相同。歷史成果不重算；不新增清單或重設對話框，不改 Solver scoring／搜尋參數與工程避讓距離。

## Why

使用者要求在正式測試前修補主畫面驗證缺口。連接通過後漏投影會改變工程輸入，其餘散落檢查則使驗證訊息難以判讀，應以既有規則為基礎一致化。

## What Changes

- 共用有具名 50 mm 容許值的有限線段投影，涵蓋 Strut／Brace 的 Waler 禁接點。
- 驗證按鈕新增既有編輯收尾，基本 validator 補雙路 Jack 契約。
- 新增唯讀求解準備報告，沿用既有 builders／local region helper，不呼叫搜尋、不清成果或快取。
- 為幾何邊界、草稿失敗、群組一致性及準備提示新增測試。

## 範圍

**In Scope**：Main 驗證入口、Application validator／投影／準備檢查、對應測試及已成立流程文件。

**Out of Scope**：同高程資格、同平面重複辨識、斜撐完整連接原子性與計算旁路 gate（由 enforce-same-elevation-connections 處理）；DXF recognition；Solver 搜尋／評分；schema migration；大規模 UI 或架構重構。

## Capabilities

### New Capabilities

- `main-project-validation`：基本驗證、連接投影一致性、編輯收尾及求解準備提示。

### Modified Capabilities

無；沿用 project-input-row-schema、support-adjacency 與 support-jack-configuration 的既有規則。

## Impact

主要影響 main.py、application/project_validation.py、solver_input_builder.py，以及小型純投影與準備檢查服務。Application 持有規則及報告，Presentation 只顯示與協調。維持現行依賴方向，無新增依賴與保存格式。驗證後補充 Domain 中既有 Main 連接容許值與 Workflow 驗證流程，不變更 Algorithms 政策。

## 決策與相鄰 change

使用者已授權修補上述既有缺漏，並明確採用庫存整數規則：數量為非負整數、料長為正整數 mm，拒絕非整數及布林值而不自動取整；整數值的數字表示如 `6000.0` 可正規化為 `6000`。本次在基本驗證落實，不修改現行允許保存未完成資料的政策。高程 change 目前 5/41，本次不代做或覆寫其工作；完成後須保留本次共用投影與準備報告。無剩餘產品決策。
