# 驗收紀錄：defer-beam-relation-preview-until-beam-page

## 閱讀導航

- **現在必讀**：「結論」與「需要使用者知道的事」。
- **需要時再讀**：「驗證證據」「證據封存」。

## 結論

設計分區與型式視窗只在托梁頁顯示時才重算托梁關聯，計算函式與文字格式沒有修改。Y29 實際流程比較，56 支托梁的關聯文字與草稿在修改前後完全相同；全套 `--clean` 驗證通過，沒有新失敗。

## 需要使用者知道的事

1. **等待移到切換托梁頁時**：設定有變更後切到托梁頁，Y29 約等 3 秒；設定沒變則不重算。
2. **按「確定」的時間沒有改變**：套用時仍正式重算整張圖，不在本案範圍。

## 驗證證據

| 項目 | 結果 | 證據 |
|---|---|---|
| 1.1、1.2 視窗測試 | 30/30 通過；既有測試沒有修改 | `tests/test_member_design_settings_gui.py` |
| 2.1 Y29 新舊比較 | 關聯文字 56 支相同、草稿相同；切到托梁頁前的重算 12 → 0 次 | `tmp/.../compare.txt` |
| 2.1 操作時間 | 開啟視窗 6.48 → 0.10 秒；會觸發重算的移動約 2.4～5 秒 → 0.02 秒以內 | `tmp/.../compare.txt` |
| 2.2 focused | 結束碼 0：456 通過；1 個首次失敗、單獨重跑通過（`test_dxf_review_layout…test_not_created_preview_matrix`） | `tmp/.../focused.log` |
| 2.2 boundary | 結束碼 0：30/30 通過 | `tmp/.../boundary.log` |
| 2.3 全套 `--clean`（HEAD 499b4d36，低負載） | 結束碼 0：4751 通過、1 跳過（既有）、新失敗 0、新跳過 0、沒有偶發重跑 | `tmp/.../full_clean_1.log` |
| 2.4 OpenSpec 驗證 | change 與主規格 `--strict` 通過 | — |

沒有做跨模型審查：本案沒有修改既有測試的檢查，也沒有動到 Solver 或工程計算。

2.3 的 HEAD 也包含 `recognize-corner-braces-on-switched-off-layers` 的程式，因此該案可引用這次全套結果。

## 證據封存

`tmp/defer-beam-relation-preview-until-beam-page/` 已壓縮至 `C:\archive\2026-12-22-defer-beam-relation-preview-until-beam-page_tmp.zip`，上表 `tmp/.../` 對應壓縮檔內的同名資料夾。可由 commit 499b4d36 重新產生的程式匯出（`clean_499b4d36`）與 `__pycache__` 未收入。`tmp/` 只保留各次驗證的 log 與 `compare.txt`。
