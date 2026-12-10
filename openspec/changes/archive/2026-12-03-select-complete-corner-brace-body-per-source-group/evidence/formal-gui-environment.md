# 本次正式 GUI 測試環境

## 閱讀導航

- **P0 現在必讀**：環境與實際命令；完整 suite 結果另看最終 summary，這份文件不宣稱全綠。
- **P1 實作前閱讀**：[固定前置環境](before/formal-gui-environment.md)、[原始 manifest](before/source-asset-reference-manifest.json)。
- **P2 需要時再讀**：`tests/*-summary.json` 的逐項結果及 `implementation-integrity-summary.json` 的完整 source hashes。

本次使用 `C:\Users\ChunAn\support_distribution_uv\.venv\Scripts\python.exe`，Python 3.12.6，Windows 11 build 26300、Console desktop session。Tcl／Tk 均為 8.6.13，windowing system 為 win32。

每個正式 runner 在載入 suite 前實際建立 `tkinter.Tk()`、withdraw、update，再 destroy；未 mock initialization、未增設 skip 或修改測試來繞過 GUI。

程序環境：

```powershell
$env:TCL_LIBRARY='C:\Program Files\Git\mingw64\lib\tcl8.6'
$env:TK_LIBRARY='C:\Users\ChunAn\AppData\Local\Programs\Python\Python312\tcl\tk8.6'
$env:PYTHONIOENCODING='utf-8'
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/run_unittest_verification.py full-suite-formal --discover
```

沒有修改 Windows 永久環境；未設定 `PYTHONPATH`、`DISPLAY` 或 `VIRTUAL_ENV`。直接選用 `.venv` interpreter，不依賴 shell activation。UTF-8 僅指定測試程序的文字輸出編碼。

Wrapper 使用標準 `unittest` 的 `discover(start_dir='tests')` 語意與 verbosity 2，與 `.venv\Scripts\python.exe -m unittest discover -s tests -v` 相同探索範圍；不加篩選或更改 test bodies，只另外保存逐 case 結果、subtest traceback、環境與時間。既有 skips 分開計數，不計為 passed。

Git revision 為 `03df9a6bb3a0c48a5c7776c634d78e699e1acc91`；workspace 原已有未提交修改，所以 revision 不代表完整程式快照。Stage A manifest、限定的實作變更及 integrity summary 共同界定本次 snapshot。

歷史及少數單獨 audit shell 未設定上述 Tcl 路徑時，會在 Tk initialization 停止，不能計為 tests passed；本次正式完整 runner 使用已實際驗證的程序設定。具體執行結果以 `tests/full-suite-formal-summary.json` 為準。

正式完整執行已結束：4,302 tests，4,217 passed、24 failure cases、10 error cases、51 skipped，耗時 4,046.723 秒。Unittest 原始輸出為31 failure blocks／10 error blocks；同一 parent case 的多個 subtest blocks 不重複算成多個測試。這是非全綠的真實結果，逐失敗分類及後續契約重跑另列，不回寫原 summary。

## 完整 suite 與後續窄增量的快照界線

完整 suite 於 20:07:47 啟動；[當時 source hashes](tests/full-suite-source-snapshot.json) 另行固定。其後 G4 審查發現 operation 結束後的 debug 出口缺少來源索引摘要，因此在 `corner_brace_body_disposition.py` 與 `corner_brace_activation.py` 補上 inert runtime audit，另增 source-audit focused tests。這些摘要不參與選擇、admission、blocker 或保存格式。

完整 suite 不宣稱覆蓋啟動後的程式增量。最終驗證須同時讀完整 suite 原快照與窄增量的 focused／serializer／inertness 證據；後續正常與 instrumented DXF 執行則使用增量後的最終程式。原檔完整備份及 hashes 見 `tmp/pre-g4-audit-delta/`，不得把較早 suite 記為增量後完整重跑。
