# 驗證紀錄：skip-connector-lines-in-corner-brace-blocks

## 閱讀導航

- **現在必讀**：「結果摘要」「範例圖比較」「已知限制」。
- **需要時再讀**：「Scenario 對應測試」「審查」「既有測試修改」「測試指令」。

## 結果摘要

- 實作 commit：b476e376（主體）、410cf22b、0f6e65a7（full 驗證與 review_3 後的修正）。
- 角撐圖塊內，所有角撐都已辨識並正式連接時，只因「碰不到圍令／支撐」而停止的連接材線不再擋匯入，每個圖塊改為一則提醒：「角撐圖塊內有 N 條線找不到圍令，未辨識為角撐，已略過，不影響匯入。」
- 判定在訊息產生前，由結構化處置（disposition）決定，不事後刪除訊息。

## 範例圖比較

快照在 `tmp/skip-connector-lines-in-corner-brace-blocks/before|after/*.json`，腳本為 `snap.py`、`run_snaps.sh`。

| 範例圖 | 結果 |
|---|---|
| y29 第一層 | `CORNER_BRACE_ADMISSION_STOPPED` 152 → 0；新增 38 則提醒（38 個不同圖塊，各 4 條線）；阻擋錯誤數 188 → 36；角撐 75 支，位置、連接不變；其他訊息逐字相同、順序相同；構件數不變 |
| Y05 第一層、Y05 第三層、Y1A、第四層 | 快照完全相同 |

- y29 仍無法匯入。剩下 36 個阻擋錯誤與本案無關，其中包含斜撐高程問題，由 `fix-brace-initial-zone-and-elevation-messages` 處理。

## Scenario 對應測試

| Scenario | 測試（`tests/test_corner_brace_block_connector_lines.py`） |
|---|---|
| 已辨識角撐圖塊內的連接材線 | `ConnectorLinesInsideBlockTests`（合成圖：停止訊息不發布、一則提醒、admission 與角撐不變、關掉判定時原 4 則停止訊息逐字相同）；`Y29ConnectorLinesTests` |
| 圖塊內角撐失敗時照舊阻擋 | `ConnectorLineDecisionGuardTests`（one_corner_failed、other_blocking、ownership_blocked、already_published）；`ConnectorLineEndToEndGuardTests`（沒有支撐 → 沒有連接） |
| 停止原因不只是找不到關係 | `ConnectorLineDecisionGuardTests`（other_reason） |
| 與角撐共用來源線 | `ConnectorLineDecisionGuardTests`（shared_source） |
| 非圖塊散線照舊阻擋 | `ConnectorLineDecisionGuardTests`（loose_lines）；`SourceHandleHelperTests`（散線、composite root） |
| 同來源被判為多個模型時照舊阻擋（review_1 補上） | `SourceModelConflictTests` |

## 審查

- 第 1 輪（`tmp/skip-connector-lines-in-corner-brace-blocks/review_1.md`）：1 個 CRITICAL 成立，已修正。問題是同一圖塊有 `MULTIPLE_MODELS_FROM_ONE_SOURCE` 時，仍會略過並顯示「不影響匯入」。修正方式是 importer 產生該訊息時，以結構化方式記錄衝突，判定時排除該圖塊。
- 第 2 輪（`review_2.md`）：0 個發現。修正完整，assertion 修改沒有放寬。

## 既有測試修改（Level 2，已經 Codex 審查）

細節見 `tmp/skip-connector-lines-in-corner-brace-blocks/test_changes.md`。

- `tests/test_dxf_review_items.py`：訊息代碼總數 107 → 108，原因是新增了一個代碼。
- `tests/test_corner_brace_pair_insert_source_models.py` 的 `assert_pair`：原本「其他訊息逐字相同」的檢查保留，另外新增停止訊息與提醒的數量檢查，以及原始內容比對。

## 測試指令與結果

- focused：`python -m tools.verify --tier focused --change skip-connector-lines-in-corner-brace-blocks --workers 6 <16 個角撐相關模組>`，468 通過、2 個原本就有的 skip、0 新失敗（`focused2.txt`）。
- boundary：27/27 通過（`boundary2.txt`）。
- full --clean（HEAD 05702354，同時涵蓋 `bind-design-zones-through-corner-brace-repair`）：見下方「Full 結果」。

## Full 結果

- 第 1 次（HEAD 05702354，`full_run.log`）：3 個新失敗。
  - `test_dxf_source_exclusion` 的 y29 生命週期測試：測試輔助不認得新提醒的 producer。
  - `test_dxf_waler_block_line_suppression` 的 y29 protected 測試：舊 assertion 沒預期到改判。
  - `test_dxf_recognition_progress_gui`：已列偶發；之後單獨執行 3 次都通過。
  - 前兩項依 review_3 修正（producer 改以 `group` 為主體；assertion 修改已經 Codex 審查）。
- 第 2 次（HEAD 410cf22b，`full_run2.log`）：4674 passed、54 skipped、新失敗 1。
  - 新失敗是 `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_formal_mouse_selection_and_idle_preserve_original_keyboard_focus`（GUI 鍵盤焦點）。單獨重跑通過；整個類別單獨執行 3 次都通過（12/12）。本案沒有改 GUI，判斷為負載下的偶發。是否列入 `docs/KNOWN_FAILING_TESTS.md` 由使用者決定。
  - 已知失敗 1 個，偶發重跑通過 2 個（同一個 GUI 類別）。
- 最終 commit 0f6e65a7 與 410cf22b 只差 producer 參數與兩個測試檔。受影響模組的 focused 驗證 258/258 通過（`focused3.txt`）；兩個 y29 測試另外單獨執行，12/12 通過。

## 已知限制

- D1a 延後發布後，符合條件、但最後仍阻擋的停止訊息，在訊息清單中的位置會移到辨識訊息之後。目前範例圖沒有這種情形，因為 y29 的 38 個圖塊全部改判。
- `MULTIPLE_MODELS_FROM_ONE_SOURCE` 以外的整份結果錯誤（例如高程關係錯誤），本來就不屬於圖塊層的條件，不影響判定。
- 文件：`docs/DOMAIN.md` §4.9 的角撐單位段落已補上本例外。

## 暫存資料封存

- 封存日 2026-12-17：`tmp/` 中未被本文件或規劃文件引用的原始輸出（審查原始輸出與提示、verify logs／results、探針、測試原檔備份等）已壓縮到 `C:\archive\2026-12-17-corner-brace-repair-and-connector-lines_tmp.zip`（800 個檔案，已驗證完整）。本文件引用的報告與快照仍保留在 `tmp/`。
