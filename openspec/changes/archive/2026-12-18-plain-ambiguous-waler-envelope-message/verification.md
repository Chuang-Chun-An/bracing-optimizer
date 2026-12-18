# Verification

## 閱讀導航

- **現在必讀**：「結果摘要」。
- **需要時再讀**：「測試紀錄」「已知限制」。

## 結果摘要

- y29 第一層 W15（來源 16A349，圖層「第二層圍令」的 7 頂點封閉多段線，直段＋斜段的轉折圍令）的錯誤說明，在問題清單顯示為：
  `圍令來源 W15（16A349） 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。`
- code `WALER_ENVELOPE_AMBIGUOUS`、severity error、role、source handles、member IDs、構件欄 W15、`can_import` False 都不變。
- 規格兩個 Scenario 都有測試：`tests/test_waler_envelope_ambiguous_message.py`（y29 原始文字、y29 顯示文字、沒有正式 owner 時保留 handle）。

## 測試紀錄

| 項目 | 結果 |
|---|---|
| 新測試模組 | 3 tests OK |
| focused（新模組、`test_dxf_review_items`、`test_dxf_review_workflow`、`test_dxf_input`、`test_dxf_waler_engineering_line_repair`、`test_dxf_waler_contact_face_recognition`、`test_brace_elevation_blocked_notes`） | exit 0；passed 294、skipped 20 |
| boundary | exit 0；27 tests |
| y29 快照（與 explain-provisional-waler-brace-endpoints 的 snap_after2 比較；兩者之間 `dxf_import`、`bracing_optimizer` 程式沒有變動） | 只有這一則訊息文字不同；訊息數 93、can_import、blocking、斜撐、支撐、配置全部相同 |
| full --clean（HEAD 40ac85b1） | exit 1：4790 tests，passed 4731、skipped 54；已知失敗 1；偶發重跑通過 3；新失敗 1 |

全套的新失敗是 `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_background_location_keeps_role_elevation_and_formal_data_unchanged`：`focus_get()` 為 None，單獨重跑通過。該類別單獨跑 3 次：第 1 次 2 個焦點測試失敗，後 2 次通過。本案只改訊息文字，與視窗焦點無關。使用者 2026-12-18 決定列為偶發，已加入 `docs/KNOWN_FAILING_TESTS.md` §1.3，`test_verify_tool` 偶發數同步為 17（31 tests OK）。

## 已知限制

- 同一 code 的另外兩種文字（`waler_contact_face.py` 的有限缺口復原、互相重疊外框）不在本案，仍未帶出來源。
- 存檔的審查狀態若保存舊文字，要重新辨識後才會換成新文字。

## 跨模型審查

未進行：只改一則訊息文字，加上一個新測試模組，不涉及 AGENTS §7.2 Level 2 的情形。

## 暫存資料

- 保留：`tmp/plain-ambiguous-waler-envelope-message/full_1.md`（全套結果）、`y29_after.json`（y29 快照）。
- 其餘 660 個檔案（探查腳本、測試結果與 log）已壓縮至 `C:\archive\2026-12-18-plain-ambiguous-waler-envelope-message_tmp.zip`（testzip 通過），原檔已刪除。
