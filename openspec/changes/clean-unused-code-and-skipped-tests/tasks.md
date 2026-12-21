# Tasks

## 實作前閱讀

- 第 1 組：proposal「需要你決定的事」；design D1、D2、D5。
- 第 2 組：design D3；`regression-test-baseline`「更新測試預期值必須有證據且經使用者同意」。
- 第 3 組：design D4、附錄 A。
- 測試一律用 `python -m tools.verify ... --low-load`，把電腦資源留給使用者。

## 1. 恢復跳過的測試

- [x] 1.1 `tests/sample_dxf_assets.py`：`Y29_DXF_PATH` 改指發行包專案圖並註明共用。驗證：範例圖清單測試 `test_dxf_assets` 結果不變。
- [x] 1.2 移除 Y29 測試的跳過條件，`test_double_support.py` 改用同一常數。驗證：附錄 B 的 34 個測試執行並通過。
- [x] 1.3 Y29 角撐測試在記憶體中打開圖層（D2），並新增「圖層關閉時得到 0 支與 `visibility_unresolved`」的測試。驗證：3 個測試與新測試通過，圖檔沒有被修改。
- [x] 1.4 專案重播測試改讀 `assets/project_cases`，太慢的 1 個寫明 skip 原因。驗證：4 個測試通過。
- [x] 1.5 另存 DXF 比較改為四份，記錄負責檢查完整匯出的既有測試。驗證：該測試執行並通過。

## 2. 內容過時與固定停用的測試

- [x] 2.1 4 個 Y29 角撐測試：先記錄證據（最早失敗提交、改變來源、對應規格）與等價測試，再改寫或刪除。驗證：不再有空轉的測試；檢查沒有放寬。
- [x] 2.2 2 個 W7 測試改用合成資料，W3／W4／W6 檢查照舊。驗證：3 個拓撲測試通過，缺口與間距數值不變。
- [x] 2.3 刪除 `FullCanonicalDiagnosticOracleTests` 與只供它使用的輔助程式。驗證：同檔其餘測試通過，沒有殘留引用。
- [x] 2.4 Codex 只讀審查第 1、2 組。驗證：逐條判定並記錄於 `tmp/clean-unused-code-and-skipped-tests/review_1.md`。

## 3. 刪除沒人用的程式

- [x] 3.1 刪除前保存四份範例圖的辨識快照。驗證：四份快照存在且可重複產生。
- [x] 3.2 刪除沒有測試使用的 3 個項目與 `raw_sources` 分支。驗證：角撐來源查核相關測試通過。
- [x] 3.3 依附錄 A 逐項改接測試後，刪除其餘 11 個項目，並清掉多餘的 import 與 `__all__`。驗證：每項在 `verification.md` 留下對照；診斷代碼清單測試通過。
- [x] 3.4 重新產生快照並比對。驗證：四份逐位元相同。
- [x] 3.5 Codex 只讀審查第 3 組。驗證：逐條判定並記錄於 `review_2.md`。

## 4. 收尾

- [x] 4.1 更新 `docs/KNOWN_FAILING_TESTS.md` 的跳過表與說明。驗證：清單與實際跳過數一致，仍可由 `tools.verify` 讀取。
- [x] 4.2 執行受影響模組的 focused 測試與 boundary 測試。驗證：結束碼皆為 0。
- [ ] 4.3 提交後執行全套 `--clean` 驗證。驗證：結束碼為 0，沒有新失敗；記錄跳過數與總時間。
- [ ] 4.4 對照 proposal、design、tasks 完成 OpenSpec 驗證，寫入 `verification.md`。驗證：`openspec validate --strict` 通過，沒有超出範圍的修改。
