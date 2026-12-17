# Tasks：角撐圖塊內的連接材線不再擋匯入

## 實作前閱讀

- 第 1 組前：design D1、D1a（含「已確認的現況」）。
- 第 2 組前：design D2、D3、D4；spec MODIFIED G4 新增段落與 5 個新 scenario。
- 第 3 組前：proposal「現況與目標」；`tmp/y29-corner-admission-stopped_20261216/findings.md`「實測數據」。

## 1. 候選 root 的停止訊息延後發布

- [x] 1.1 依 design D1a 修改 `corner_brace_activation._activate_deferred_root`：符合條件的 root 不立即發布停止訊息，改記入 pending 交給 finalize。此步尚未加入新處置，所以 finalize 仍會發布全部 152 則。驗證：y29 前後的 `CORNER_BRACE_ADMISSION_STOPPED` 內容與數量相同（只允許位置改變，並列出差異）；其他範例圖快照完全相同；角撐相關 focused 測試結束碼 0。

## 2. 處置與提醒

- [x] 2.1 `corner_brace_activation.finalize_result_body_dispositions`：依 design D2 把符合條件的 `original_path` disposition 改為 `block_non_corner_lines`、`blocking=False`。驗證：合成圖塊測試（一個 INSERT：兩支可成功的角撐 + 兩條遠離圍令的平行線），停止訊息不發布、disposition 為新狀態、admission 與 trace 不變。
- [x] 2.2 反例測試，各自維持原錯誤與阻擋：圖塊內一支角撐連接失敗；停止原因為 `multiple_finite_relationships`；停止本體與角撐共用來源線；散線（非 INSERT）；composite root。
- [x] 2.3 產生 `CORNER_BRACE_BLOCK_EXTRA_LINES_SKIPPED` warning（每 root 一則，N 為不重複來源線數），並在 `validation.py` 加白話描述與分類。驗證：合成測試 N=2、描述文字、`can_import` 不因此為 False。
- [x] 2.4 `corner_brace_body_disposition.corner_brace_blocking_admissions` 承認新非阻擋狀態（design D4）。驗證：新狀態不出現在 blocking 清單；`successful_unit_loser` 既有測試不變。
- [x] 2.5 focused：`python -m tools.verify --tier focused --change skip-connector-lines-in-corner-brace-blocks --workers 6 <角撐 disposition／activation／body selection／validation 相關模組>`，結束碼 0。

## 3. 範例圖比較

- [x] 3.1 y29第一層前後比較（HEAD 與修改後各一份快照，存 `tmp/skip-connector-lines-in-corner-brace-blocks/`）：`CORNER_BRACE_ADMISSION_STOPPED` 152 → 0；新增 38 則提醒；75 支角撐的位置、長度、連接、編號不變；其他訊息代碼與數量不變。
- [x] 3.2 其他範例圖（Y05 第一層、Y05 第三層、Y1A、第四層）前後快照完全相同。
- [x] 3.3 新增 y29 回歸測試（依 repo 慣例可為慢速測試）：152 則消失、38 則提醒、角撐數 75。

## 4. 驗證與文件

- [x] 4.1 `python -m tools.verify --tier boundary --change skip-connector-lines-in-corner-brace-blocks`，結束碼 0。
- [ ] 4.2 `python -m tools.verify --tier full --clean --change skip-connector-lines-in-corner-brace-blocks --workers 6`，結束碼 0。
- [x] 4.3 跨模型審查（Codex，read-only）：重點為 D2 條件是否可能放過真角撐、是否有事後刪訊息；紀錄 `tmp/skip-connector-lines-in-corner-brace-blocks/review_N.md`，逐條判定。
- [ ] 4.4 撰寫 `verification.md`：scenario 對應測試、範例圖比較、已知限制。
- [x] 4.5 `docs/DOMAIN.md` 若有角撐停止辨識的描述，補上本例外；沒有則在 verification.md 註明。
- [ ] 4.6 OpenSpec 實作驗證（openspec-verify-change），無 CRITICAL。
