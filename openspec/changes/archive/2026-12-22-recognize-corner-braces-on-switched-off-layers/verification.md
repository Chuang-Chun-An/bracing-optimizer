# Verification：關閉的圖層也照常辨識角撐

## 閱讀導航

- **現在必讀**：「結論」與「驗證結果」表。
- **需要時再讀**：「全套測試經過」「跨模型審查」。
- **可以先跳過**：「證據封存」。

## 結論

10/10 tasks 完成。關閉圖層上的角撐照常辨識，凍結、圖元隱藏與部分關閉維持拒絕並以白話說明原因。四張範例圖辨識結果逐位元相同；只有 Y29 專案圖改變，符合 proposal。沒有修改角撐本體、寬度、連接、高程規則、Solver、存檔格式、DXF 或 golden。

程式提交：483849bb（功能）、8ba4aec7（Y29 雙支撐測試的快取補上驗證標記）。

## 驗證結果

| 項目 | 結果 | 證據 |
|---|---|---|
| 1.1、1.2 隱藏原因與放行規則 | `tests/test_corner_brace_hidden_layers.py` 11/11（全關、部分關閉、關閉加凍結、關閉加隱藏、多圖元來源、上層圖塊關閉、說明文字）；2026-12-22 以目前程式重跑仍 11/11 | 本機重跑輸出 |
| 1.3 Y29 | 關閉與打開時角撐 52 支、訊息、連接相同；完整結果只差在來源紀錄「線不顯示」的旗標；凍結時 0 支、82 則錯誤、不能匯入 | `tests/test_dxf_corner_brace_occluded_recognition.py` |
| 2.1 說明文字 | 三種說明、多原因依序列出、其他原因維持通用說明；代碼、嚴重度、來源、阻擋不變 | 同上兩檔 |
| 3.1 範例圖快照 | 四張範例圖修改前後逐位元相同；Y05 第三層辨識時間沒有增加 | `before_*.txt`、`after_*.txt`（壓縮檔） |
| 3.2 跨模型審查 | 見下節 | `review_1.md` |
| 3.3 DOMAIN | `docs/DOMAIN.md` 角撐來源規則已補，內容與 R2 一致 | 483849bb |
| 3.4 focused／boundary | focused 936/936 結束碼 0；boundary 30/30 結束碼 0 | `focused.log`、`boundary.log` |
| 3.5 全套 `--clean` | 2026-12-22 HEAD e47e169d（包含本案兩個提交）結束碼 0：4762 通過、1 跳過（既有）、新失敗 0；偶發重跑通過 1（已列偶發的千斤頂鍵盤測試） | `tmp/speed-up-dxf-review-apply-steps/full_clean_1.log` |
| 3.6 OpenSpec 驗證 | `openspec validate recognize-corner-braces-on-switched-off-layers --strict` 通過；修改範圍與 proposal In Scope 一致 | — |
| 使用者要求的補充檢查（2026-12-22） | 以 Y29 實際圖層對照匯入：關閉／打開都是 52 支、30 則本體無法確定、2 則接點無法確認，問題清單相同；凍結 82 則並顯示凍結說明；三種狀態問題清單都沒有英文代碼。角撐只差在內部特徵碼中的顯示旗標，換成相同後 52 支全部相同 | `y29_manual_check.py`、`y29_member_diff.py`（壓縮檔） |

## 全套測試經過

1. 第一次全套（HEAD 483849bb）有 5 個新失敗：4 個 Y29 C25 雙支撐測試，以及 1 個平移畫面測試（單獨重跑通過）。Y29 測試失敗是因為這張圖現在有角撐，測試直接傳入的辨識結果缺少角撐快取的驗證標記，被系統正確地重新辨識。
2. 8ba4aec7 只在測試前置資料補上驗證標記，沒有修改任何斷言；`test_double_support` 與平移畫面測試 focused 58/58 通過。
3. 第二次全套依使用者指示（「可以不用跑全套」）中途停止；之後由 2026-12-22 的全套（HEAD e47e169d）涵蓋，結果通過。

## 跨模型審查

Codex（gpt-5.6-sol，read-only）一輪：放行與拒絕邏輯、測試強度、範圍沒有問題。唯一發現「來源另有高程等原因時仍顯示請解凍」判定不採用：高程與人工保護不會產生這個錯誤，改為在 spec 寫清楚並補測試 `test_elevation_or_manual_protection_does_not_mask_the_frozen_layer`。

## 證據封存

快照、探查腳本、Codex 原始輸出與檢查腳本壓縮於 `C:\archive\2026-12-22-recognize-corner-braces-on-switched-off-layers_tmp.zip`；`tmp/recognize-corner-braces-on-switched-off-layers/` 保留 `review_1.md` 與各次測試 log。
