# Proposal：只用 DXF 資料結構時不再載入視窗程式

## 閱讀導航

- **P0 現在必讀**：本文「快速摘要」「現況與目標」；`specs/dxf-import-package-boundary/spec.md` 的兩個 Requirement。
- **P1 實作前閱讀**：`design.md` D1～D3（特別是 D2：要調整一個既有測試的檢查）。
- **P2 需要時再讀**：`docs/ARCHITECTURE.md` §3.6「DXF Subsystem」、§5「DXF Public API」「Accepted Dependency Exceptions」；`tests/test_dxf_module_boundaries.py`。
- **可以先跳過**：所有辨識、Solver、工程規則相關規格。

名詞：
- **套件入口**：`dxf_import/__init__.py`，讓外部可以寫 `from dxf_import import ...` 的那個檔案。
- **延後載入**：真的用到某個名稱時才去載入它所在的檔案，而不是一開始就全部載入。

## 快速摘要

- **問題**：DXF 子系統的套件入口一開始就載入 1 萬行的 DXF 視窗程式（含 Tkinter）。因此只要用到任何 DXF 檔案，例如資料結構 `models.py`、審查流程 `review_workflow.py`，甚至開專案時檢查存檔內容，都會連帶載入整個視窗程式。實測只載入資料結構要 2.36 秒；不經過視窗程式只要 0.17 秒。架構文件規定審查流程不得依賴畫面，但實際上載入時會帶進畫面。
- **決定（使用者 2026-12-19 開案）**：套件入口改成延後載入，用到 `DXFImportDialog` 等名稱時才載入對應檔案。對外公開的名稱與用法不變。
- **順帶補記**：存檔程式（`project_persistence.py`）在開檔時會用到 DXF 子系統的 5 個模組，`cad_builder.py` 用到 `dxf_import.models`。這是既有的跨層依賴，架構文件的「接受例外」清單沒寫，本案補上，不改程式。
- **不變事項**：工程行為、辨識結果、Solver、存檔格式、DXF／golden 都不變。

## 現況與目標

| 情況 | 現況 | 目標 |
|---|---|---|
| 只匯入 `dxf_import.models` | 載入 Tkinter 與整個視窗程式，約 2.36 秒 | 不載入 Tkinter、不載入視窗程式（實測約 0.17 秒） |
| 只匯入 `dxf_import.review_workflow` | 同上 | 不載入 Tkinter、不載入視窗程式 |
| 開專案時檢查 DXF 存檔內容 | 連帶載入視窗程式 | 不載入視窗程式 |
| `from dxf_import import DXFImportDialog` 等公開名稱 | 可用 | 仍可用，取得的是同一個物件 |
| 主程式開啟 DXF 匯入視窗 | 可用 | 不變（主程式本來就直接從 `dxf_import.dialog` 匯入） |

## 主要流程

1. 程式匯入 `dxf_import.<某模組>` 時，套件入口只登記公開名稱，不載入任何實作檔案。
2. 有人讀取 `dxf_import.DXFImportDialog` 這類公開名稱時，才載入擁有它的模組並回傳同一個物件。
3. 讀取不在公開清單內的名稱，照常回報找不到（`AttributeError`）。

## In Scope

- `dxf_import/__init__.py` 改成延後載入。
- `tests/test_dxf_module_boundaries.py`：調整「套件入口不得定義函式」的檢查（只允許延後載入所需的兩個特定函式），並新增「只匯入資料結構／審查流程不會載入 Tkinter 與視窗程式」的測試。
- `docs/ARCHITECTURE.md`：§5 補記延後載入與兩項既有跨層依賴。

## Out of Scope

- 不改任何模組的內容或搬家，不處理其他大型檔案或循環依賴。
- 不移除存檔程式對 DXF 子系統的依賴（只寫進文件）。
- 工程規則、辨識、Solver、存檔格式、DXF、golden。

## 受影響的 capability

- 新增 `dxf-import-package-boundary`。
- 長期文件：只更新 `docs/ARCHITECTURE.md` 的 DXF Public API 與 Accepted Dependency Exceptions；不改 Domain、Solver、Workflow 文件。
