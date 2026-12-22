# 驗證紀錄：relax-double-waler-pair-corner-brace-blocking

## 閱讀導航

- **P0 現在必讀**：「結論」「驗證結果」。
- **P1 需要時再讀**：「跨模型審查」「測試修改」「已知限制」。
- **P2 證據檔**：`tmp/relax-double-waler-pair-corner-brace-blocking/`。

## 結論

依使用者 2026-12-16 決策（只放寬角撐、配對完全不受影響）完成：

- 未解角撐（目標未知、只有共同 root、候選含任一支、本體未解、待確認修補）不再撤銷雙圍令配對，不使整組不可完成，也不讓圍令顯示紅字。
- 已正式連接的角撐照常算作該側有連接。
- 支撐、斜撐的規則不變。
- 角撐的匯入阻擋只看角撐自身的錯誤訊息與待確認修補，與附近有沒有雙圍令無關（design D4）。

實作提交：`9ab6b7ce`。

## 驗證結果

| 項目 | 結果 | 證據 |
|---|---|---|
| 修改前目標測試 | `test_waler_group_projection…test_other_rows_and_auxiliary_values_are_unchanged_by_manual_group` 失敗 | `target_before.txt` |
| 範例圖快照（Y05 第一層、Y05 第三層、Y1A、第四層、y29 第一層） | 修改前後完全相同，含存檔內容 | `baseline/`、`after/`（sha256 相同；2026-12-19 移到 `C:\archive\2026-12-16-relax-double-waler-pair-corner-brace-blocking_snapshots.zip`） |
| 範例圖匯入資格與配對評估 | 五張圖的 can_import、配對數、blocked、revoke、impacts、blocking_error_count 修改前後完全相同 | `snap_gate.py` 輸出（審查 1 原文亦獨立重現） |
| 牙齒檢查 | 改寫與新增的測試在修改前程式下全部失敗（14 failures、6 errors） | `teeth.txt` |
| focused（32 模組） | 通過：361 passed；目標測試由已知失敗轉為通過 | `focused2.txt` |
| focused（審查後，6 模組含 `test_dxf_review_layout`） | 通過：165 passed | `focused3.txt` |
| boundary | 通過：27 passed | `boundary.txt` |
| full `--clean`（`9ab6b7ce`） | 4712 項：passed 4654、skipped 54；已知失敗 1；新失敗 2，都在 `test_dxf_recognition_progress_gui`，都是計時逾時：(1) `test_worker_queue_stage_elapsed_and_action_guards`（已列偶發，全套中單獨重跑仍逾時）；(2) `test_official_fixture_background_equals_synchronous`（單獨重跑通過）。本輪全套耗時約 3 小時，平常約 50 分鐘，機器負載異常高。之後整個模組單獨執行 2 次皆通過。兩者不涉及雙圍令程式。使用者 2026-12-16 決定將第 (2) 項列為偶發，已加入 KNOWN_FAILING_TESTS §1.3（`test_verify_tool` 偶發數同步為 12）；第 (1) 項原已列偶發。依此判定全套通過 | `full_clean.txt` |

## 跨模型審查

Codex（gpt-5.6-sol，read-only）2 輪，見 `review_1.md`、`review_2.md`：

- 第 1 輪：發現漏改 `test_dxf_review_layout` 的一個測試，已改；指出異常 role 資料不會被分流，判定不修改（會落入較嚴格的舊行為，修改屬資料契約變更）；指出匯入阻擋文字與 D4 不一致，已修正文件。
- 第 2 輪：沒有程式或測試覆蓋缺口；剩下的文件措辭（proposal、DOMAIN、spec、閱讀導航）已修正。

## 測試修改

逐測試的原 assertion、新 assertion 與理由見 `test_changes.md`。原則：以未解角撐製造配對錯誤的 assertion 改為新行為；仍有效的配對錯誤規則（伙伴連動、未知範圍不證明零連接、兩側皆有、去重、清單／預覽／詳細樣式）改由支撐觸發，保留覆蓋。

## 已知限制

- 若真實圖面有「本體未解卻沒有錯誤訊息」的角撐靠近雙圍令，以前會經由配對擋住匯入，現在可以匯入（D4）。五張範例圖沒有這種情況。
- `SourceManualOverride` 沒有限制 `corner_brace_repair` 只能搭配 role=corner_brace。異常資料會落入支撐／斜撐的較嚴格規則，不會因此放寬。

## 暫存檔封存

`tmp/relax-double-waler-pair-corner-brace-blocking/` 只保留報告與本紀錄引用的檔案；其餘 3370 個檔案（乾淨匯出、verify 紀錄、探針、diff）已壓縮到 `C:\archive\2026-12-16-relax-double-waler-pair-corner-brace-blocking_tmp.zip`，並已驗證可完整讀取。

2026-12-19 使用者決定：修改前後快照 `baseline/`、`after/`（共 20 個檔案，約 200 MB）移出 `tmp/relax-double-waler-pair-corner-brace-blocking/`，壓縮到 `C:\archive\2026-12-16-relax-double-waler-pair-corner-brace-blocking_snapshots.zip`，已逐檔比對 sha256 確認與原檔相同。
