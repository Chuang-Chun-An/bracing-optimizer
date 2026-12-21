# Tasks

## 實作前閱讀

- 第 1 組：proposal「現況與目標」；design D1、D2、D4；scope delta R2 的「隱藏狀態」段落與最後五個 Scenario。
- 第 2 組：design D3；訊息 delta 全文。
- 第 3 組：proposal「重新評估的條件」。
- 全套測試使用 `--low-load`，把電腦資源留給使用者。

## 1. 關閉圖層的角撐照常辨識

- [x] 1.1 修改前保存四張範例圖的辨識快照與 Y05 第三層辨識時間；在 `importer.py`、`corner_brace_scope.py` 記錄隱藏原因（D1）。驗證：關閉、凍結、圖元隱藏、上層圖塊關閉、layer 0 繼承各有測試，既有 `visible` 檢查不修改也通過。
- [x] 1.2 在 `corner_brace_scope.py` 放行整個來源都關閉的情況，並拒絕混合狀態（D2）。驗證：合成圖測試涵蓋全關、部分關閉、關閉加凍結、關閉加隱藏，以及由多個圖元組成的來源。
- [x] 1.3 更新 Y29 測試（D4）。驗證：關閉與打開的角撐、連接、診斷完全相同；凍結時 0 支、82 則錯誤、不能匯入；圖檔沒有修改。

## 2. 說明寫出原因

- [x] 2.1 在 `corner_brace_activation.py` 附上隱藏原因，並在 `validation.py` 轉成中文（D3）。驗證：三種文字、多種原因並列、用途不一致與混合其他原因維持通用說明；代碼、嚴重度、來源與阻擋不變；畫面沒有英文代碼。

## 3. 收尾

- [x] 3.1 重新產生四張範例圖的快照並比對，量測 Y05 第三層時間。驗證：四份逐位元相同，時間沒有明顯增加。
- [x] 3.2 Codex 只讀審查程式與測試變更，包含 1.3 的既有 assertion 修改。驗證：逐條判定並記錄於 `tmp/recognize-corner-braces-on-switched-off-layers/review_1.md`。
- [x] 3.3 更新 `docs/DOMAIN.md` 的角撐來源規則。驗證：內容與 R2 一致。
- [x] 3.4 執行受影響模組的 focused 測試與 boundary 測試。驗證：結束碼皆為 0。
- [ ] 3.5 提交後執行全套 `--clean` 驗證。驗證：結束碼為 0，沒有新失敗。
- [ ] 3.6 對照 proposal、design、spec、tasks 完成 OpenSpec 驗證，寫入 `verification.md`。驗證：`openspec validate --strict` 通過，沒有超出範圍的修改。
