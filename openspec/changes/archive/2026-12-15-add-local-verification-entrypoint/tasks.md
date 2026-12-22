# Tasks：新增本地驗證入口

## 實作前閱讀

| Task group | 開始前要看 |
|---|---|
| 1. 清單格式 | proposal「In Scope」；design D3；`specs/regression-test-baseline/spec.md` |
| 2. 驗證核心 | design D1、D2、D4、D5、D8；`specs/local-verification/spec.md` 的「驗證範圍與負載」「判定是否有新失敗」「偶發失敗單獨重跑」「結束碼」 |
| 3. 狀態與乾淨模式 | design D6、D7；spec 的「進度與中斷可由狀態檔得知」「乾淨取出目錄模式」 |
| 4. 文件與驗收 | proposal 的驗收條件；`docs/KNOWN_FAILING_TESTS.md` |

依使用者決定（2026-12-14）：本 change 中途不 commit，全部驗證通過後一次提交，而且只提交本 change 的路徑。

## 1. 已知失敗清單改為程式可讀（只改格式）

- [x] 1.1 用 `python -m unittest discover -s tests -v` 跑相關模組，找出「其他（多資產 fixture）」實際對應的模組名稱。在 `docs/KNOWN_FAILING_TESTS.md` 把它改成該模組名稱。驗證：改後 §2 各模組跳過數加總仍為 43。
- [x] 1.2 §1.2、§1.3、§1.4 的表格加上「判定」欄（§1.3 填 `偶發`，其餘填 `失敗`）；§1.1 維持條列。驗證：改前改後列出的測試完整名稱集合相同（用 diff 或腳本比對，結果記在 `tmp/add-local-verification-entrypoint_20261214/list_format_check.txt`）。

## 2. 驗證核心

- [x] 2.1 新增 `tools/verify_worker.py`：載入單一模組或單一測試，輸出逐測試結果 JSON（D1）。驗證：`tests/test_verify_tool.py` 以臨時假模組測試通過、失敗、錯誤、跳過、預期失敗、意外通過、載入失敗七種情況。
- [x] 2.2 新增清單解析（D3）。驗證：工具測試涵蓋三種情況：
  - 用真實的 `docs/KNOWN_FAILING_TESTS.md` 解析，得到 §1.2 七項、§1.3 四項偶發、§1.4 一項，以及 §2、§3 的跳過表；
  - §1.1 的已解決項目不在結果中；
  - 格式錯誤（判定值非法、重複項、模組名非法）回傳工具錯誤。
- [x] 2.3 新增平行排程與逾時處理（D2）。驗證：工具測試涵蓋三種情況：
  - 假模組其中一個會讓程序崩潰，其他模組仍有結果；
  - 逾時模組記為模組錯誤；
  - `--workers 1` 與 `--workers 3` 的分類結果相同。
- [x] 2.4 新增分類與重跑（D4、D5）。驗證：工具測試逐條對應 spec 的 Scenario：
  - 清單外失敗 → 新失敗；
  - 清單上的失敗 → 已知；
  - 偶發重跑通過 → 不影響結果；
  - 偶發重跑仍失敗 → 新失敗；
  - 清單外失敗重跑通過 → 仍是新失敗並標註；
  - 新跳過 → 不通過；
  - 已知失敗已通過 → 只提示。
- [x] 2.5 新增 CLI 與結束碼（D8）。驗證：工具測試確認以下情況：
  - 通過時結束碼為 0；
  - 注入失敗時為 1；
  - 清單不存在時為 2；
  - focused 未指定模組時為 2，且不執行任何測試；
  - `--tier boundary` 只跑那三個邊界模組。

## 3. 狀態檔與乾淨模式

- [x] 3.1 狀態檔與心跳（D6）。驗證：工具測試在執行中讀取狀態檔，內容是合法 JSON 且含 spec 列出的欄位；完成後判定欄位正確；另產生 `verify_last.md`。
- [x] 3.2 `--status` 與中斷判定。驗證：工具測試涵蓋兩種情況：
  - 模擬程序已不存在的執行中狀態檔，回報「已中斷」與進度；
  - 心跳逾時同樣回報「已中斷」。
- [x] 3.3 `--clean` 模式（D7）。驗證：在有未提交修改的工作目錄執行 `python -m tools.verify --tier boundary --clean --change add-local-verification-entrypoint`，比對執行前後的 `git status --porcelain` 與 `git worktree list`，兩者都相同；暫存目錄已刪除。

## 4. 文件、回歸與驗收

- [x] 4.1 README §11 加上 `tools.verify` 的用法，包括三種範圍、`--clean`、`--low-load`、`--status` 與結束碼。驗證：README 中的指令實際執行一次可以運作。
- [x] 4.2 Focused 回歸：`python -m tools.verify --tier focused test_verify_tool test_development_history`，以及 `--tier boundary`。驗證：結束碼 0。
- [x] 4.3 全套驗收：`python -m tools.verify --tier full --clean --change add-local-verification-entrypoint`。驗證：
  - 結束碼 0：所有失敗都在清單上，沒有新跳過；
  - 與 2026-12-14 基線比對（4618 個測試左右，失敗都屬於清單）；
  - 記錄耗時與 worker 數。
  - 若出現清單外的失敗，視為真實發現：記錄後回報使用者，不得修改清單或測試。
- [x] 4.4 注入驗收：在乾淨模式的匯出目錄中，暫時加入一個必定失敗的假測試模組（不進入 repository），執行 focused。驗證：
  - 該測試被標為新失敗，結束碼 1；
  - 用一個列為偶發的已知測試確認它會自動單獨重跑。
- [x] 4.5 中斷驗收（2026-12-14 使用者要求暫停時實測：full 跑到 64/315 時終止程序樹，`--status` 回報 interrupted、64/315、最後心跳 20:11:00）：執行 full 時於中途終止程序，再執行 `--status`。驗證：回報已中斷、已完成模組數與最後心跳時間。
- [x] 4.6 `openspec validate add-local-verification-entrypoint --strict` 通過，並撰寫 `verification.md`（Requirement 對照、實測結果、已知限制）。長期文件確認：Architecture、Domain、Solver、Workflow 的 truth 不變，不需更新。
- [x] 4.7 全部通過後一次 commit，只包含本 change 的路徑：`tools/verify*.py`、`tests/test_verify_tool.py`、`docs/KNOWN_FAILING_TESTS.md`、README、`openspec/changes/add-local-verification-entrypoint/`。驗證：`git show --stat` 不含其他 session 正在修改的檔案。
