# 正式 GUI 驗證環境

## 閱讀導航

- **P0／現在必讀**：環境、命令與快照界線；此文件不代表完整 suite 全綠。
- **P1／實作前閱讀**：[Stage D 結果與限制](stage-d-report.md)、[tasks Stage E／F](../tasks.md)。
- **P2／需要時再讀**：`tmp/block_body_templates/stage-e-full-suite-01/` 的環境、source manifest、完整 log 與 outcomes。

Python 為 `C:\Users\ChunAn\support_distribution_uv\.venv\Scripts\python.exe`，3.12.6、Windows 11 build 26300、Console desktop。每個正式 runner 先實際建立 `tkinter.Tk()`、withdraw、update、destroy，再載入 suite；Tcl／Tk 均為 8.6.13、windowing system 為 win32。沒有 mock GUI initialization、加入 skip 或移除測試。

僅設定子程序環境：

```powershell
$env:TCL_LIBRARY='C:\Program Files\Git\mingw64\lib\tcl8.6'
$env:TK_LIBRARY='C:\Users\ChunAn\AppData\Local\Programs\Python\Python312\tcl\tk8.6'
$env:PYTHONIOENCODING='utf-8'
.venv\Scripts\python.exe -B tmp/block_body_templates/full_suite.py stage-e-full-suite-01
```

Runner 透過 `runpy` 執行標準 `unittest discover -s tests -v`，沒有變更探索範圍、測試內容或 GUI。只在 `TextTestResult` callback 額外保存 case、subtest、完整 traceback 及成功／skip 狀態。Skips 與 failures／errors 不計入 passed；同 parent 的多個 subtest blocks 不偽裝成多個 test cases。

Git revision 為 `03df9a6bb3a0c48a5c7776c634d78e699e1acc91`，原 workspace 有未提交修改。Stage A／B source snapshots、full-suite source manifest 與最終限定 diff 共同界定實作，而非只依 revision。Source manifest 在 suite 執行期間保存，當時所列 566 個 source／tests／fixtures 檔案沒有任何檔案晚於 suite 起始時間修改；不把它誤稱成事先取得的 manifest。

## Suite 與後續窄測試的界線

完整 suite 的 production 程式固定不變。執行後發現一項舊 fault injection 仍指向 validator 重建 alias；本 change 明定移除該重建，因此需校正為真正 scope producer 的 `corner_brace_visible_support._project_tolerant_supports`。原完整 suite 的錯誤結果保留，不能改寫為 passed。校正只改測試注入位置，保留 abort／禁止 fallback／owner expiry 斷言，並加上 producer 必須被呼叫一次；`stage-e-actual-producer-fault.txt` 的 15 項實際 producer／獨立 audit 測試另行全部通過。

Test-only diagnostic recorder 另補實際抽出的 `_activate_deferred_root` producer 名稱及原 `deferred` 引數，沒有修改比較 assertions 或產品 diagnostics。10 項 recorder controls 通過，W3 原有 lifecycle mismatch 保留。完整 suite 為 4,355 tests、4,270 passed、23 failed cases、11 error cases、51 skipped；後續窄重跑不回寫此原始結果。詳見 [Stage E 分類](stage-e-report.md)。原生 Tcl stderr 與 Python unittest log 分檔保存，均保留。
