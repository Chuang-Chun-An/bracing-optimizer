# Tasks

## 實作前閱讀

- 群組 1：proposal「測試怎麼處理」；design D2～D4；附錄 A。
- 群組 2：design D1、D5；spec delta 的 R8／R9 修改處。
- 群組 3：AGENTS §7.4（跨模型審查）；design Risks。

## 1. 先改測試（舊程式仍在時，確認改寫後的測試能通過）

- [ ] 1.1 在 HEAD 取範例圖辨識快照（Y05 第一層、Y05 第三層、Y1A、y29 第一層），存到 `tmp/remove-retired-corner-brace-recognizer/baseline/`。
- [ ] 1.2 改寫 D3 的 5 個行為測試，改為測新流程。
- [ ] 1.3 依 D4 改寫測試資料產生器（`corner_brace_operation_provenance`、`plate_fixture`、`replay_fixture`、`corner_siblings`、`unresolved`／`formal_components`、`assess_sample_group` 的保留消費者等），並刪除 `legacy=True` 模式；所有依賴它們的測試以原斷言通過。
- [ ] 1.4 依附錄 A 刪除第 2、5 類測試。每刪一項，先打開對應的等價測試確認，並記錄在 `tmp/remove-retired-corner-brace-recognizer/deletion_ledger.md`。「待查」或證據不成立的項目不刪，先回報。
- [ ] 1.5 拿掉 14 個測試檔與 3 個測試輔助模組中的防呆 patch。
- [ ] 1.6 focused（低負載）：本群組改到的所有測試模組。

## 2. 刪除舊程式

- [ ] 2.1 依 D1 刪除 6 個函式、`recognition.py` 的 import 與 `corner_brace_recognition.__all__` 的匯出。
- [ ] 2.2 重跑靜態分析，確認沒有新的沒人呼叫的函式；有的話記入 verification，不擴大刪除。
- [ ] 2.3 範例圖快照與 1.1 比較，必須完全相同。
- [ ] 2.4 `docs/ARCHITECTURE.md` 若提到舊辨識器作為測試對照，同步改寫。
- [ ] 2.5 依 D5 改寫 `tests/test_corner_brace_legacy_retirement.py`。

## 3. 驗證與收尾

- [ ] 3.1 focused（低負載）：所有改到的測試模組，以及 `test_corner_brace_canonical_core`、`test_corner_brace_canonical_terminal`、`test_corner_brace_canonical_diagnostics`、`test_corner_brace_visible_body_admission`、`test_corner_brace_active_body_view`；boundary。
- [ ] 3.2 跨模型審查（Codex，Level 2：刪除與修改既有測試），紀錄於 `tmp/remove-retired-corner-brace-recognizer/review_1.md`，逐條判定。
- [ ] 3.3 commit 後 `full --clean`（使用者用電腦時用低負載）。
- [ ] 3.4 `openspec validate remove-retired-corner-brace-recognizer --strict`；寫 `verification.md`，附刪除對照表摘要。
