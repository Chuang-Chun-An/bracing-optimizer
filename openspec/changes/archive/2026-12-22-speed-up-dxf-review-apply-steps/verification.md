# 驗收紀錄：speed-up-dxf-review-apply-steps

## 閱讀導航

- **現在必讀**：「結論」「需要使用者知道的事」。
- **需要時再讀**：「驗證證據」「跨模型審查」「證據封存」。

## 結論

三項加速完成，結果不變；唯一可見的改變是排除來源後材料標記立即正確（使用者 2026-12-22 決定一起修）。Y29 修改前後實測：

| 操作（Y29） | 修改前 | 修改後 |
|---|---|---|
| 排除 10 個來源（預覽＋套用） | 38.1 秒 | 15.5 秒 |
| W11 LISP 補線（預覽＋採用） | 49.3 秒 | 30.0 秒 |
| 分區高程改 -3.500 | 84.3 秒 | 23.7 秒 |
| 開啟雙路支撐／雙圍令視窗（草稿＋清單） | 47.8 秒 | 7.2 秒 |
| 以上操作後暫停再重開 | 92.1 秒（整張重新辨識） | 2.5 秒（沿用暫存成果） |

同一台電腦依序執行，同一份起始狀態；量測時另有 focused 測試以 2 個 worker 執行，絕對秒數只供比較（`tmp/.../timing_old.txt`、`timing_new.txt`）。

## 需要使用者知道的事

1. **排除來源後的材料標記**：修改前排除後有 55 支構件的「材料來自分區」標記變空（LISP 補線後仍空，改高程後才恢復）；修改後排除完即為「分區」，與重開後相同。其餘內容逐步相同。
2. **LISP 補線採用仍會再完整算一次**（確認預覽後沒被改過），保留不動；採用從 27.1 秒降到 17.4 秒。
3. **雙路視窗仍做 3 次完整比對**，只是每次較快，符合規格不得以舊結果代替內容比對的要求。

## 驗證證據

| 項目 | 結果 | 證據 |
|---|---|---|
| 1.2 問題清單 | 新測試 3/3；Y29 四個階段新舊輸出逐筆相同，排除後狀態 29.0 → 1.0 秒 | `tests/test_problem_records_corner_evaluation_reuse.py`；`tmp/speed-up-review-apply_20261222/cmp_*.txt` |
| 2.2 內容摘要 | 新測試 5/5（含 Enum 原值、錯誤訊息、實際 Workflow）；Y29 八個階段與 Y05 第一層的設定基準與成果雜湊新舊相同，每次 12～17 → 3.5～6.5 秒 | `tests/test_evidence_signature_equivalence.py`；`sig_1.txt`、`sig_2.txt`、`sig_y05.txt` |
| 3.2、3.4 排除與暫停重開 | 新測試 4/4（Y1A：排除、還原、改分區高程後與重新辨識相同且重開沿用；沒有版本標記會重新辨識）；以修改前的程式執行會失敗（材料標記為空、沒有版本標記） | `tests/test_dxf_exclusion_matches_rerecognition.py` |
| 3.3 各路徑比對 | Y29 排除、還原、改分區高程後，沿用與重新辨識的存檔內容、問題清單、訊息、項目、確認、材料完全相同 | `reuse_excl.txt`、`reuse_restore.txt`、`reuse_elev.txt` |
| 4.1 Y29 新舊逐步比較 | 排除、LISP、改高程三步的問題清單、訊息、項目、確認、構件幾何、分區設定相同；差異只有上述材料標記 | `view_old.json`、`view_new.json` |
| 4.2 focused（74 模組，低負載） | 結束碼 0：1710 通過、1 跳過（既有）、新失敗 0；偶發重跑通過 2（`test_dxf_review_layout` 的兩個畫面焦點矩陣測試） | `tmp/speed-up-dxf-review-apply-steps/focused.log` |
| 4.2 boundary | 結束碼 0：30/30 | `boundary.log` |
| 4.3 跨模型審查 | 見下節 | `review_1.md` |
| 4.4 全套 `--clean` | 結束碼 0（HEAD e47e169d 乾淨匯出，低負載 2 worker，2026-12-22 09:27–10:56）：4762 通過、1 跳過（既有）、新失敗 0、新跳過 0、模組錯誤 0；偶發重跑通過 1（`test_support_jack_settings_gui` 千斤頂鍵盤測試，已列偶發） | `full_clean_1.log`、`verify_last.json` |
| 4.5 OpenSpec 驗證 | `openspec validate speed-up-dxf-review-apply-steps --strict` 通過；程式修改只有 `validation.py`、`waler_pair_permission_context.py`、`review_workflow.py` 與三個新測試，沒有超出 proposal 範圍；未修改連接規則、容差、Solver、DXF、golden 或既有測試斷言 | — |

focused 執行途中修正了 Enum 分支（審查第 1 點）；修正前已跑完的 4 個模組由全套 `--clean` 重新涵蓋。

## 跨模型審查

Codex（gpt-5.6-sol，read-only）一輪：
- **成立並修正**：Enum 值被遞迴正規化，與原算法不同，會讓 list 與 tuple 值的 Enum 摘要相同。改為使用原值，並新增測試；以錯誤寫法執行新測試會失敗。
- **成立並補測試**：還原後暫停重開的沿用沒有正式測試。
- **不採納**：dataclass 欄位名稱依型別快取，動態改寫型別定義時會不同；快取的是程式碼結構不是證據內容，正式程式不會在執行期改寫。
- D1、D3、D4 與新測試未發現問題；沒有修改既有測試的斷言。

## 證據封存

調查、量測與比較資料壓縮於 `C:\archive\2026-12-22-speed-up-dxf-review-apply-steps_tmp.zip`；`tmp/speed-up-dxf-review-apply-steps/` 保留審查紀錄與 focused、boundary、全套 log。
