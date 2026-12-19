# Tasks

## 實作前閱讀

- 群組 1：proposal「現況與目標」；spec 兩個 Requirement；design D1～D3。
- 群組 2：design Risks；AGENTS §7.4 跨模型審查。

## 1. 實作與測試

- [ ] 1.1 `dxf_import/__init__.py` 改為 `_PUBLIC_API` 登記＋`__getattr__`／`__dir__` 延後載入，`__all__` 不變（design D1）。
- [ ] 1.2 `tests/test_dxf_module_boundaries.py`：`test_package_init_is_an_import_only_public_api` 改為「無類別定義、函式只允許 `__getattr__`、`__dir__`」（design D2）。
- [ ] 1.3 同檔新增子程序測試：只匯入 `dxf_import.models`、`dxf_import.review_workflow`、存檔程式用的 5 個 DXF 模組時，`tkinter` 與 `dxf_import.dialog` 未載入；只匯入 `dxf_import` 時四個擁有模組未載入。先在改 1.1 前執行，確認新測試在舊程式上失敗。
- [ ] 1.4 `docs/ARCHITECTURE.md` §5 補記延後載入與兩項接受的跨層依賴（design D3）。

## 2. 驗證與收尾

- [ ] 2.1 focused：`test_dxf_module_boundaries`、`test_dxf_boundary_source_scope`、`test_dxf_review_items`、`test_dxf_review_workflow`、`test_dxf_input`、`test_project_persistence`；boundary。
- [ ] 2.2 跨模型審查（Codex，Level 2：既有測試檢查調整），紀錄於 `tmp/lazy-load-dxf-dialog/review_1.md`，逐條判定。
- [ ] 2.3 commit 後 `full --clean`；比較全套耗時與前次（34 分鐘）作參考，不作驗收條件。
- [ ] 2.4 `openspec validate lazy-load-dxf-dialog --strict`；寫 `verification.md`。
