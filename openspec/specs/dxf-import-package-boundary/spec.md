# dxf-import-package-boundary Specification

## 閱讀導航

- **必讀**：兩個 Requirement。
- 修改 `dxf_import/__init__.py` 或其公開名稱時，閱讀「套件入口須延後載入公開名稱」。

## Purpose
規範 `dxf_import` 套件入口的公開名稱與載入行為，讓只使用 DXF 資料結構、審查流程或存檔檢查的程式，不會連帶載入 Tkinter 與 DXF 視窗程式。

## Requirements

### Requirement: 套件入口須延後載入公開名稱

`dxf_import` 套件入口 SHALL 只公開以下名稱，且每個名稱 SHALL 與其擁有模組中的物件為同一個物件：

| 名稱 | 擁有模組 |
|---|---|
| `CoordinateSystem`、`DXFImportError`、`DXFImportResult`、`GeometryTolerances` | `dxf_import.models` |
| `DXFImportDialog`、`DXFImportDialogOutcome` | `dxf_import.dialog` |
| `import_dxf`、`read_dxf_layers` | `dxf_import.importer` |
| `review_state_matches_source`、`source_file_fingerprint` | `dxf_import.source_exclusion` |

匯入套件入口本身 MUST NOT 載入上述任何擁有模組；擁有模組 SHALL 在第一次讀取其公開名稱時才載入。讀取不在上表的名稱 SHALL 引發 `AttributeError`，私有 helper 不得經由套件入口取得。

套件入口 MUST NOT 定義類別或其他函式；為延後載入而存在的模組層級 `__getattr__` 與 `__dir__` 是唯一允許的函式定義。

此 Requirement 是 Implementation Detail，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 讀取公開名稱

- **WHEN** 程式執行 `from dxf_import import DXFImportDialog`
- **THEN** 取得的物件 SHALL 與 `dxf_import.dialog.DXFImportDialog` 為同一個物件

#### Scenario: 讀取非公開名稱

- **WHEN** 程式讀取 `dxf_import._Candidate` 或其他不在公開清單內的名稱
- **THEN** SHALL 引發 `AttributeError`

### Requirement: 非畫面模組不得經由套件入口載入視窗程式

在新的 Python 程序中，只匯入下列任一模組時，`tkinter` 與 `dxf_import.dialog` MUST NOT 出現在已載入模組中：

- `dxf_import.models`
- `dxf_import.review_workflow`
- 存檔程式開檔檢查時使用的 `dxf_import.design_zones`、`dxf_import.double_waler_persistence`、`dxf_import.member_design_projection`、`dxf_import.member_elevations`、`dxf_import.waler_split_persistence`

#### Scenario: 只使用 DXF 資料結構

- **WHEN** 新程序只執行 `import dxf_import.models`
- **THEN** `tkinter` 與 `dxf_import.dialog` SHALL 都未被載入

#### Scenario: 只使用審查流程

- **WHEN** 新程序只執行 `import dxf_import.review_workflow`
- **THEN** `tkinter` 與 `dxf_import.dialog` SHALL 都未被載入

#### Scenario: 開專案時檢查 DXF 存檔內容

- **WHEN** 新程序只匯入存檔程式開檔檢查時使用的上述 5 個 DXF 模組
- **THEN** `tkinter` 與 `dxf_import.dialog` SHALL 都未被載入
