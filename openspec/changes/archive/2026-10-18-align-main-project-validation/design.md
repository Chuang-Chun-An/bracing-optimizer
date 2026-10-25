# 主畫面驗證一致化設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1 共用投影、D2 編輯收尾、D3 基本錯誤與準備提示。
- **P1 實作前閱讀**：D4 整數庫存及全部 spec；task group 開始前依 tasks.md 導航。
- **P2 需要時再讀**：相容性與風險；docs/ARCHITECTURE.md §3、Domain §4.7～4.8；DXF 辨識和搜尋細節可先跳過。

## 方案摘要

一般草稿採用 → 基本資料 validator → 唯讀求解準備 checker → 原訊息框呈現。Domain 提供既有 Main 連接的有限線段投影，validator 及 Waler builder 同時使用；檢查不修正正式 XY。

## 決策對照

| 決策 | 理由與替代方案 | Spec／Tasks |
| --- | --- | --- |
| D1 共用有限投影、保留 50 mm | 避免改動既有驗證邊界；拒絕只放寬無限直線距離或直接改座標 | 連接一致；1 |
| D2 在 validate_data 收尾一般草稿 | 外部直接呼叫也安全；保留三 Solver 原先 preflight，第二次只做無草稿 no-op | 編輯收尾；2 |
| D3 準備提示獨立服務 | 基本 validator 亦供 CAD 等交易使用，不將 Solver 狀態升成其 gate | 群組／準備／唯讀；3 |
| D4 整數庫存 | 使用者明確選擇，驗證拒絕非整數、不取整；零仍可採購 | 整數庫存；3 |

## 背景與目標

已讀現有 Architecture。`ProjectDataValidator` 也在 CAD staged transaction 使用；Main 的三 Solver 會先收尾，再呼叫驗證。`SupportInputBuilder.build_zone` 已有方向、排序、shared length gates，`get_jack_region_count` 已是自動 local target 判定來源。相關測試基線 19 項通過。動機與外部範圍見 proposal，不重寫搜尋流程。

## D1：有限線段投影只有一份規則

新增 Domain 純函式 `waler_connection_station` 與具名 `MAIN_WALER_CONNECTION_TOLERANCE_MM = 50.0`。以 start/end、point 計算 clamped projection、到有限線段距離，再回傳 round 後 station；零長、非法數值及超標回傳 None。validator `_point_on_waler` 保留座標非法時避免級聯訊息的既有行為，合法座標才委派。builder 現有公開 `project_point_onto_segment` 委派同函式且保留其預設嚴格容許值；Waler builder 明確傳 Main 的 50 mm。因此其他呼叫者不被不明擴大門檻。不同高程／正式 Brace 關係資格仍由相鄰 change 處理。

## D2：沿用既有一般編輯交易

`validate_data()` 最前先呼叫 `_complete_engineering_edits_before_solver()`。三 Solver 原有 preflight 不移除，以保留 guard ordering 與測試／callback 合約；第二次沒有草稿時無額外交易。取消、非法或 pending 直接 False；不清舊錯誤標籤、不顯示驗證結果、不建 snapshot。Jack／斷點草稿仍須明確套用。

## D3：基本錯誤與求解準備分開

validator 的 shared group 比較 canonical count／targets，兩列各已有合法設定才比對，避免重複失敗訊息。新增 Application `ProjectSolverReadiness.check()`，回傳現有 `ValidationIssue` tuple，基本資料合法後才使用。逐支提示未分區及 named spec 無料長，non-RC 判斷沿用 Application `is_rc_waler_material`；逐區呼叫既有 Support builder、捕捉 typed build error、沿 geometry member_ids 定位，再對成功 configs 用既有 local region helper 判斷不存在的 target。

不新增持久化 readiness state，ProjectDataModel 是輸入唯一 owner；report 每次重建。Main 顯示「基本資料通過」並另列「求解準備」，bool 回傳仍只反映基本錯誤。現有選取範圍 gate 保留，不因另一區尚未備妥而阻擋合法區計算。空 Project 提示尚無工程構件。checker 不啟搜尋、不改 caches／results。

## D4：庫存整數語意

以既有有限數字 parser 取得數值；inventory 欄位額外排除 bool 並檢查值為整數，Length > 0、Qty >= 0。`6000.0` 與字串 `"6000.0"` 是整數值，`6000.4` 不通過。只回報，不修改 row，不增加 Save／Load gate；不改 Qty 零時可購買集合的意義。

## Architecture Alignment

沿用既有架構。Presentation → Application → Domain／Algorithms。Domain 純投影不依賴 Application；Application checker 重用 builder 與 Algorithms 的既有唯讀 helper；validator 不反向 import checker，避免循環依賴。Main 只完成編輯、定位及呈現。無新依賴，沒有 schema／row shape／公開 Solver request 改動。

## 相容性、風險與部署

- [同檔已有大量未提交工作] → 只套用局部 patch，測試既有編輯／CAD／結果交易，不回復其他變更。
- [readiness 與實際規則分岔] → 呼叫現有 builder/helper，不重寫幾何或 region；測試同一輸入的預檢與實際 build 結果。
- [每次驗證會逐區 build] → 僅建輸入、不搜尋；基本錯誤時略過，不新增快取避免第二份真相。
- [其他高程 change 尚未完成] → 不宣稱高程檢查已完成；其全案 gate 接入後同樣保留本次報告分層。
- 無資料 migration。部署後對目前輸入重新驗證；舊成果不重算。必要時回復本次局部 changes，無持久化新狀態需清除。
