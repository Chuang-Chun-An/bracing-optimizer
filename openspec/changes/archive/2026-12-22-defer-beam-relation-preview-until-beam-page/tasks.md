# Tasks

## 實作前閱讀

- 第 1 組：proposal「現況與目標」；design D1、D2；spec delta 的「關聯預覽」段落與最後六個 Scenario。
- 第 2 組：design D3；proposal「重新評估的條件」。

## 1. 切到托梁頁才重算

- [x] 1.1 修改 `bracing_optimizer/presentation/dialogs/member_design_settings_dialog.py` 的 `_refresh_beams()`（D1、D2）。驗證：1.2 的測試通過，計算函式與文字格式沒有修改。
- [x] 1.2 在 `tests/test_member_design_settings_gui.py` 新增測試。驗證：涵蓋最後六個 Scenario，以重算次數與收到的設定判定；既有測試不修改也通過。

## 2. 驗證與收尾

- [x] 2.1 用 Y29 專案圖的實際審查流程，比較修改前後的托梁關聯文字，並量測移動一次的時間。驗證：關聯文字完全相同；分區頁移動不再包含連接重算。
- [x] 2.2 執行設計分區視窗、DXF 審查與主視窗設定相關的 focused 測試，以及 boundary 測試。驗證：結束碼皆為 0。
- [x] 2.3 提交後執行全套 `--clean` 驗證。驗證：結束碼為 0，沒有新失敗。
- [x] 2.4 對照 proposal、design、spec、tasks 完成 OpenSpec 驗證，寫入 `verification.md`。驗證：`openspec validate --strict` 通過，沒有超出範圍的修改。
