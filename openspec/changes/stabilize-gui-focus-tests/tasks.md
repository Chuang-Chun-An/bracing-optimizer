# Tasks

## 實作前閱讀

- 群組 0：proposal「快速摘要」「尚未決定的事項」。
- 群組 1：design D1、D2、D3；spec「需要前景視窗的測試模組必須一次只跑一個」前三個 Scenario。
- 群組 2：design D1；spec「漏標記」Scenario。
- 群組 3：design D4。

## 0. 基線

- [x] 0.1 以 `python -m tools.verify --tier focused --workers 6 --change stabilize-gui-focus-tests` 跑 11 個焦點模組 2 次，記錄平行階段失敗的測試（證據放 `tmp/stabilize-gui-focus-tests/`）。只是參考，不重現也不阻擋後續。

## 1. 驗證工具排程（`tools/verify.py`、`tests/test_verify_tool.py`）

- [x] 1.1 新增具名常數與 `requires_foreground(tests_dir, module) -> bool`，以文字讀原始碼宣告。驗證：單元測試涵蓋有宣告、無宣告、`模組.類別.方法` 目標、檔案不存在。
- [x] 1.2 `run_verification` 依 D2 分兩個池排程。驗證：沙盒測試以 2～3 個 worker 跑兩個前景假模組與一個一般假模組，用時間戳記檔案證明前景模組時段不重疊、且前景與一般模組時段有重疊。
- [x] 1.3 驗證分類與 worker=1 行為不變。驗證：既有 `test_verify_tool` 全部通過；新增測試：同一組含失敗的假模組有／無宣告時分類相同。

## 2. 標記

- [x] 2.1 在 9 個模組頂層加 `VERIFY_REQUIRES_FOREGROUND = True`：`test_dxf_elevation_review_refresh`、`test_dxf_preview_elevation_gui`、`test_dxf_preview_pan_gui`、`test_dxf_review_layout`、`test_engineering_member_draft_gui`、`test_manual_double_waler_ui`、`test_result_history_ui`、`test_support_design_settings_gui`、`test_support_jack_settings_gui`。不改其他內容。（原列 11 個；`test_dxf_preview_visibility`、`test_main_preview_popout` 只定義假物件的焦點方法，沒有呼叫，依 review_1 N2 不標記。）
- [x] 2.2 `test_verify_tool` 新增漏標記檢查測試（掃 `tests/test_*.py`）；先暫時拿掉一個模組的標記確認它會失敗並列出名稱，再恢復。
- [x] 2.3 focused：`test_verify_tool` 與 11 個原列模組（`--workers 6`）通過；boundary 通過。

## 3. 實測與清單

- [x] 3.1 重跑 0.1 的焦點模組 focused 2 次，與基線對照。
- [ ] 3.2 commit 後跑 `full --clean` 2 輪（各自記錄 HEAD、結果、平行階段失敗清單）。
- [ ] 3.3 依 D4：兩輪都沒有焦點類項目失敗 → 從 `docs/KNOWN_FAILING_TESTS.md` §1.3 移除 10 項；否則暫停回報。
- [x] 3.4 README §11.1a 補一句：需要前景視窗的測試模組要加宣告。

## 4. 收尾

- [x] 4.1 Codex 審查（`tmp/stabilize-gui-focus-tests/review_N.md`），逐條判定。
- [ ] 4.2 `openspec validate stabilize-gui-focus-tests --strict` 通過；寫 `verification.md`（含已知限制：helper 間接查焦點不會被自動偵測）。

## 附註

- 實作時發現 `test_verify_tool.KnownListTests.test_real_list_is_readable` 的偶發數量仍是 13，但上一案（使用者 2026-12-18 決定）已列入 2 項，清單實際為 15。這是計數同步，與本案一起修正為 15；3.3 移除項目後會再同步一次。
