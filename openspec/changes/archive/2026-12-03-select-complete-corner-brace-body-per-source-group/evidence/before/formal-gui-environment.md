# Stage A 正式 GUI 環境與未修改基線

## 閱讀導航

- **P0 現在必讀**：本文件「Tcl/Tk」與最後的 `baseline-integrity-summary.json`。
- **P1 實作前閱讀**：`source-asset-reference-manifest.json`、四份 `*-summary.json`、`y05-third-b1-reference-comparison.json`。
- **P2 需要時再讀**：`formal-gui-environment.json` 的完整 dirty working tree 清單與 `*-capture.txt` 原始輸出；完整 World／Review／root ledgers 可先跳過。

## Tcl/Tk

使用專案標準 `.venv\Scripts\python.exe`，Python 3.12.6、Windows 11。沿用已封存 B1 正式 GUI 驗證的同一組程序內環境：

```powershell
$env:TCL_LIBRARY = 'C:\Program Files\Git\mingw64\lib\tcl8.6'
$env:TK_LIBRARY = 'C:\Users\ChunAn\AppData\Local\Programs\Python\Python312\tcl\tk8.6'
```

當次實際建立、更新並銷毀 `tkinter.Tk` root 成功；Tcl／Tk 均為 8.6.13，windowing system 為 `win32`。未修改 repository、系統或使用者的永久環境，也沒有 skip／mock GUI initialization。未設定上述程序環境的 shell 仍會找不到可用 `init.tcl`，不得將該 shell 當作已正常的正式 GUI 環境。

## 來源與命令

Git HEAD 為 `03df9a6bb3a0c48a5c7776c634d78e699e1acc91`；workspace 已有未提交修改，因此 HEAD 不能單獨代表當次 source。完整 working tree 狀態、實際 Python 路徑、環境及命令保存在 JSON；來源、tests／fixtures、assets、長期規格、docs 與封存 reference 的內容 SHA256 保存在 manifest。

```powershell
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py init
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py capture y05-third
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py capture y29-first
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py capture y1a
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py capture y05-first
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py finalize
```

四份 capture 可同時執行；此為未修改流程的證據保存，不是效能 benchmark。唯一 monkeypatch 是觀察 `_CornerBraceRecognitionOperation.record` 的原值，先原樣呼叫原函式再保存 route，不修改選擇、幾何、Ownership、訊息或正式結果。

## 證據格式與限制

- `*-projection.json.gz`：與既有核准 CornerBrace projection 相同的完整欄位與 ordering。
- `*-world.json.gz`：本次 World dataclass 的全部欄位，包含原生工程結果、來源、diagnostics 與當次私有 metadata。
- `*-review.json.gz`：原生 ReviewItems、problem records 與 completion status。
- `*-root-ledger.json.gz`：原 route、proof／context、完整 bundle／raw provenance／supports、geometry／tracks／pairs／Bodies、admission、Ownership 與 stopped 數量。
- `18B0-ledger.json.gz`：該 root 的完整原始與中間 evidence 及正式／diagnostic 投影。

不能持久化的 operation token 只記錄 runtime type，不能作跨次身分；原始 geometry／raw binary64 值照原值輸出，Fraction 使用精確分數字串。這是調查證據，不是新 Project／Review persistence schema。

原始 capture 日誌由 Windows PowerShell 合併 stdout／stderr 保存，編碼為 UTF-16 LE。Y29／Y1A 的既存 ezdxf `copy process ignored FIELD` 警告會被 PowerShell 包成 `NativeCommandError`，使外層 shell 回報 1；不可把該包裝等同 Python assertion 或產品回歸。須連同完整成功 summary、無 Python traceback、counts/hash 及最終完整性檢查判讀；原始 stderr 不刪除。

尚未執行完整 repository suite；這份環境確認不能代替 Stage G 正式測試。capture 計時包含 route 觀察與並行工作，不用來宣稱加速或退化；B1 與本 change 的效能結論保持 `inconclusive`。
