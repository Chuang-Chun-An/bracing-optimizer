# 正式 GUI 驗證調查完整性

## 閱讀導航

- **P0／現在必讀**：調查範圍與完成狀態。
- **P1／需要查核時閱讀**：證據索引。
- **P2／可以先跳過**：大型原始日誌內容。

## 已完成

- 確認 Python、OS、Tcl/Tk patchlevel、desktop session 與 Tk root lifecycle。
- 以程序內 Tcl/Tk library 設定重跑原 41 個 initialization error cases。
- 執行使用者指定的 10 個 B1 直接相關 modules。
- 執行完整 repository suite，保存未裁切輸出。
- 將 40 個 failure/error entries 正規化為 33 個唯一 test methods。
- 與舊 full run、pre-B1 builder 隔離結果及未修改模組邊界比較。
- 核對 Y05 正式資料 SHA-256 仍為 `92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec`。
- 核對 H1 8/8、H300 formal 60 支與 25 mm 邊界的既有核准證據。
- 重跑 OpenSpec strict validation並更新 verification 報告。

Preview 的兩個 modules 第一次以 package 名稱直接載入時，因測試使用 tests 目錄內的同層 absolute import 而產生兩個 loader errors；這不是 Tcl/Tk 或測試主體失敗。其後改用與 repository discover 相同的 tests-path 載入方式，兩個 modules 共 66 tests 全部通過，其中包含原清單的 23 個 cases。CSV 只採用這次有效重跑結果。

## 證據索引

| 檔案 | 用途 |
| --- | --- |
| `formal-gui-environment.md` | 正式 Tcl/Tk 與桌面環境 |
| `tcl-tk-rerun-results.csv` | 41 個原 Tcl error cases 逐項結果 |
| `b1-direct-formal.txt` | 10 個 B1 modules 原始輸出 |
| `full-suite-formal-environment.txt` | 4,233 tests 完整日誌 |
| `full-suite-formal-summary.json` | 可機讀計數與結論 |
| `remaining-failures-triage.csv` | 40 個 failure/error entries 逐項分類 |
| `newly-exposed-isolated.txt` | 4 個新暴露案例現行隔離結果 |
| `newly-exposed-before-builder.txt` | 4 個案例 pre-B1 builder 對照 |
| `support-jack-current-repeat.txt` | 獨立 GUI layout case 現行流程 5 次重跑 |
| `formal-failure-blocks.json` | full suite failure/error parser 輸出 |
| `b1-final-archive-readiness.md` | 十項完成條件判定 |

## 範圍完整性

沒有修改 CornerBrace 辨識邏輯、25 mm 規則、RailTrack enumeration、Body selection、Terminal、Ownership、tests、DXF、golden、saved corpus 或核准 reference。新增內容只位於 change evidence，另更新該 change 的 verification 報告。

沒有執行 archive、sync 或 main specs 修改。效能結論保持 inconclusive。
