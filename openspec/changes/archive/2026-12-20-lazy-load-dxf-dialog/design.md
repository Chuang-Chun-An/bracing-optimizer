# Design

## 閱讀導航

- **現在必須理解**：D1（怎麼延後載入）、D2（要調整一個既有測試檢查，需跨模型審查）。
- **實作前閱讀**：D3（文件補記）、Risks。
- **需要時再讀**：被拒絕的方案。

## Context

- `dxf_import/__init__.py` 目前在最上方直接 `from dxf_import.dialog import ...` 等，匯入任何 `dxf_import.<模組>` 時 Python 都會先執行套件入口，因此帶進 `dialog.py`（Tkinter、約 1 萬行）及其所有相依。
- 實測（以替身套件入口模擬，不改檔案）：只匯入 `dxf_import.models` 由 2.36 秒降到 0.17 秒；`dxf_import.review_workflow` 0.63 秒且不載入 Tkinter；存檔程式開檔檢查用的 5 個 DXF 模組合起來也不載入 Tkinter。
- 專案內沒有任何程式使用 `from dxf_import import ...`（`test_repository_uses_owner_modules_instead_of_package_root` 已保證）；主程式、bootstrap 都直接從擁有模組匯入。套件入口只剩「對外公開 API」與既有測試在用。
- 既有測試 `test_package_init_is_an_import_only_public_api` 要求套件入口不得定義任何類別或函式。

## Goals / Non-Goals

**Goals:** 套件入口不再主動載入實作模組；公開名稱、取得的物件、`__all__` 不變。

**Non-Goals:** 不改任何實作模組、不處理 `dialog.py` ↔ `cad_builder.py` 的互相依賴、不移除存檔程式對 DXF 的依賴。

## 決策對照

| Decision | spec | task |
|---|---|---|
| D1 PEP 562 延後載入 | 套件入口須延後載入公開名稱 | 1.1 |
| D2 調整既有測試檢查並新增載入測試 | 兩個 Requirement 全部 Scenario | 1.2、1.3、2.2 |
| D3 架構文件補記 | — | 1.4 |

## Decisions

### D1 以模組層級 `__getattr__` 延後載入

- 套件入口保留 `__all__`，並以一個 `_PUBLIC_API: dict[str, str]`（名稱 → 擁有模組）登記公開名稱，內容與 spec 表格相同。
- `__getattr__(name)`：名稱在 `_PUBLIC_API` 時 `importlib.import_module(owner)` 取出屬性，寫回套件全域（之後直接命中，不再進 `__getattr__`）並回傳；否則 `raise AttributeError(f"module 'dxf_import' has no attribute {name!r}")`。
- `__dir__()` 回傳 `sorted(set(globals()) | set(__all__))`，讓互動式工具仍看得到公開名稱。
- 不使用 `TYPE_CHECKING` 匯入區塊；專案沒有對套件入口做型別檢查的需求，避免多一份名稱清單。
- 子模組屬性：Python 匯入 `dxf_import.dialog` 時本來就會把 `dialog` 設成套件屬性，`__getattr__` 不需處理子模組名稱。

### D2 調整既有測試檢查（AGENTS §7.2 Level 2）

- `test_package_init_is_an_import_only_public_api`：由「不得有任何類別或函式定義」改為「不得有類別或 async 函式定義；同步函式恰好是一個 `__getattr__` 與一個 `__dir__`」。其他函式、缺少其中一個或重複定義都會失敗。這是把唯一必要的例外寫成精確清單，不是放寬成「允許函式」（審查 1 發現 1 後收緊）。
- 同步保留 `test_package_root_exports_only_the_stable_public_api`（`__all__` 與物件同一性）與 `test_package_root_does_not_export_private_helpers` 原檢查不動；它們會經過 `__getattr__`，正好驗證 D1。
- 新增測試（同一檔案）：
  - 在子程序（`sys.executable -c`，`cwd` 為專案根）分別只匯入 `dxf_import.models`、`dxf_import.review_workflow`、存檔程式用的 5 個 DXF 模組，斷言 `tkinter`、`dxf_import.dialog` 都不在 `sys.modules`。用子程序是因為測試程序本身可能早已載入 Tkinter。
  - 子程序只執行 `import dxf_import`，斷言四個擁有模組都未載入。
  - 子程序執行 `from dxf_import import DXFImportDialog`，斷言取得同一物件、`__all__` 與原本順序相同、`dir()` 除已載入的 DXF 子模組外恰好是公開名稱（審查 1 發現 3 後新增）。
- 套件入口以私有別名 `_import_module` 使用 `importlib`，不讓 `importlib` 成為套件屬性（審查 1 發現 2）。
- 修改既有 assertion 屬 Level 2：實作後請 Codex 審查，紀錄在 `tmp/lazy-load-dxf-dialog/review_1.md`。

### D3 架構文件補記

- §5「DXF Public API」：補一句「套件入口以延後載入提供公開名稱，匯入任何 DXF 子模組不會因套件入口而載入 Dialog／Tkinter」。
- §5「Accepted Dependency Exceptions」新增兩項：
  - `project_persistence` 開檔檢查時在函式內延後匯入 `dxf_import` 的 `design_zones`、`double_waler_persistence`、`member_design_projection`、`member_elevations`、`waler_split_persistence`，用來驗證 `dxf_import_state`。
  - `cad_builder` 在模組層級匯入 `dxf_import.models.GeometryTolerances`；`dxf_import.dialog` 在方法內延後匯入 `cad_builder`，兩者互相依賴但不形成模組載入時的循環，目前接受。
- 文件只在實作與測試通過後更新（長期文件描述已成立的事實）。

## Architecture Alignment

讓實際載入行為符合 §3.6 與 §5 已寫的規則（審查流程不依賴 Dialog／Tkinter）；不新增相依方向，不改資料格式或 persistence。

## Risks / Trade-offs

- **打包**：PyInstaller 靜態分析看不到 `importlib.import_module` 的字串匯入。但 `main.py` 直接匯入 `dxf_import.dialog`、`dxf_import.models`、`dxf_import.source_exclusion`，而 `dialog.py` 在模組層級匯入 `dxf_import.importer`，四個擁有模組都仍會被打包（規劃時已 grep 確認）。不執行打包。
- **依賴副作用**：若某處程式只匯入 DXF 子模組、卻依賴「Dialog 已被載入」的副作用（例如直接讀 `sys.modules['dxf_import.dialog']`），會壞掉。已用 grep 確認產品程式沒有讀取 `sys.modules` 中 DXF 模組的寫法；全套測試會再驗證。
- **測試時間**：預期部分測試模組啟動變快，不是本案驗收條件。

## 被拒絕的方案

- **把 Dialog 名稱移出公開 API**：會改變對外 contract 與既有測試的 `PUBLIC_API`，超出本案。
- **刪掉套件入口的所有匯入、只留 `__all__`**：`from dxf_import import X` 會失效，破壞公開 API。
- **不定義函式、改用 `importlib.util.LazyLoader` 等機制**：較隱晦，除錯與維護成本高於兩個明確的小函式。
