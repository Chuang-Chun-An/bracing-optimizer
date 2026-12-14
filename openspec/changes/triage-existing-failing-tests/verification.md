# Verification：整理既有失敗測試

## 閱讀導航

- **P0 現在必讀**：「結論」與「全套回歸」。
- **P1 需要時讀**：「Requirement 對照」。
- **P2 可先跳過**：判定細節見 `triage.md`；仍失敗的清單見 `docs/KNOWN_FAILING_TESTS.md`。

## 結論

- tasks 19/19 完成。`openspec validate triage-existing-failing-tests --strict` 通過。
- 在乾淨取出目錄執行全套測試，所有失敗都列在 `docs/KNOWN_FAILING_TESTS.md`，沒有新的退化。
- 範圍內的 35 個失敗測試，處理結果如下：

| 處理方式 | 數量 | 內容 |
|---|---:|---|
| 修正程式 | 1 | 禁接點錯誤訊息 |
| 修正環境依賴 | 17 | `tmp/` 未建立造成的失敗 |
| 經使用者同意更新為新行為 | 9 | Y05 BIM 編號 3、y29 圖層預設 2、Y1A 1、分區編輯 1、雙圍令序列化 1、錯誤欄 1 |
| 依使用者決定另開案，列入已知清單 | 8 | 審查重開與人工輸入重播相關 7、範例清單（第四層圖檔）1 |

- 另外修正 1 個全套回歸時才發現的環境依賴：`test_optimize_waler` 原本讀取本機的 `project_cases/`。

## 全套回歸（task 7.2）

- **第一次**：在 HEAD `05969b0d` 的乾淨取出目錄執行 313 個模組、4618 個測試，7 個 worker，耗時 2316 秒。
  - 16 個失敗在已知清單上，另有 7 個不在清單上。
  - 其中 6 個角撐 Y05 第三層測試是 S-BEAM 改為角撐造成的。經使用者第三次確認（兩份規格衝突），改回連續壁。
  - 另 1 個是 `test_optimize_waler` 的環境依賴，已修。
- **修正後**：在 HEAD `ca950e86` 的乾淨取出目錄重跑受影響的 7 個模組。
  - 角撐診斷、Y05 角撐模板、Y05 pair、Y05 雙圍令、`test_optimize_waler` 全部通過。
  - `test_dxf_input` 只剩清單上的 2 個 OOS 失敗；`test_dxf_assets` 只剩清單上的第四層圖檔項目。
- **偶發**：`test_dxf_recognition_progress_gui` 在平行執行時曾偶發失敗，單獨執行通過，已列為偶發項目。

## Requirement 對照

| Requirement | 證據 |
|---|---|
| 測試必須能在乾淨取出目錄執行 | `_project_tmp_dir()` 修正 4 個檔；`test_optimize_waler` 改讀已追蹤的案例；全套測試在乾淨取出目錄執行完成，`git status` 沒有測試產生的檔案 |
| 更新測試預期值必須有證據且經使用者同意 | `triage.md` 逐筆記錄最早失敗版本、依據與使用者決定。更新後的 assertion 檢查強度相同或更嚴格，例如 Y05 加上實體來源 handle、Y1A 分別檢查兩種角色。沒有刪除測試、加 skip 或放寬 assertion |
| 仍失敗的測試必須有清單與負責的後續案 | `docs/KNOWN_FAILING_TESTS.md` 列出 4 類失敗與 43 個跳過，以全套結果核對 |
| `release-package-assets`：四份素材 | `SupportSolver.spec` 移除 `Y29_test.dxf`；`tests/sample_dxf_assets.py` 清單同步。y29 第一層對照只引用圖中實際存在的圖層（`SE-DW`、`ES-壓樑`）；Y05 第三層 `S-BEAM` 為連續壁 |

## 範圍核對

- 沒有修改 Solver、評分或工程硬限制。
- 唯一的正式程式邏輯修改是 `waler_solve_scope.py` 的檢查順序，接受與拒絕的條件不變。
- 資料修改只有使用者逐項同意的圖層對照。範例 DXF 內容沒有修改；本機未提交的第四層 DXF 沒有提交。
- 程式錯誤依使用者決定另外開案，未在本案修改。

## 已知限制

- 範例清單測試在乾淨取出目錄仍會失敗，原因是第四層圖檔不在發行清單，待使用者決定。
- 移除 `Y29_test.dxf` 後，`brace-axis-waler-extension` 等規格以 Y29 為 fixture 的條款目前無法用真實圖檔驗證。
- 封存時，`release-package-assets` 主規格的 Purpose 段落仍寫「五份 DXF 素材」，需要手動同步為四份；delta 無法修改 Purpose。
