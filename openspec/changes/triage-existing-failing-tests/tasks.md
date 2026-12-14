# Tasks：整理既有失敗測試

## 實作前閱讀

| Task group | 開始前要看 |
|---|---|
| 全部 | proposal「失敗測試分組」「In Scope／Out of Scope」；design D1、D2；spec「更新測試預期值必須有證據且經使用者同意」 |
| 1 | design D3；spec「測試必須能在乾淨取出目錄執行」 |
| 2 | design D1、D2 |
| 3 | design D4；`openspec/specs/dxf-layer-name-preselection/spec.md`「預選必須保留已保存設定與案例對照優先權」；`openspec/specs/release-package-assets/spec.md` |
| 4、5、6 | design D5 |
| 7 | design D6；spec「仍失敗的測試必須有清單與負責的後續案」 |

共同規則：
- 每筆判定都記錄在本案 `triage.md`，格式見 design D2。
- 「測試過時」要先取得使用者同意，才能改預期值。
- 不刪除測試、不加 skip、不放寬 assertion。

## 1. 測試在乾淨取出目錄也能跑（第 0 組，17 個）

- [x] 1.1 建立 `triage.md`（D2 格式），寫入 2026-12-14 的三環境比較與三個提交點結果作為起點。驗證：文件列出 35 個在範圍內的測試和 4 個 Out of Scope 測試，各自有最早失敗版本。
- [x] 1.2 修正 `tests/test_dxf_waler_loose_line_integration.py` 的暫存資料夾準備：資料夾不存在時先建立，位置不變，assertion 不改。驗證：在沒有 `tmp/` 的乾淨 HEAD 取出目錄執行該模組，原本因 FileNotFoundError 失敗的 16 個不再出現該錯誤；`git status` 沒有新的未忽略檔案。
- [x] 1.3 修正 `tests/test_support_design_entry_gui.py` 中 `dir="tmp"` 的用法，改以專案根目錄為基準，並確保資料夾存在。檢查 `test_support_design_integration.py`、`test_support_design_roundtrip.py` 是否有相同問題，若有一併修正。驗證：乾淨取出目錄執行這三個模組，不再出現找不到 `tmp` 的錯誤。

## 2. master 前就失敗的測試（第 1 組，4 個）

- [ ] 2.1 判定 3 個 Y05 BIM 測試的圍令編號差異（預期 W14／W13，實際 W12／W11）。查出編號規則的來源，以及何時改變，寫入 `triage.md`。驗證：判定紀錄完整；若為「測試過時」，附證據並等使用者同意。
- [ ] 2.2 判定 `test_waler_forbidden_points` 的錯誤訊息差異（預期含「W1 forbidden_points[0]」，實際是較籠統的訊息）：確認目前的訊息是否還能讓使用者找到出錯的點。驗證：判定紀錄完整；若為程式錯誤，修正後 7 個 subTest 全部通過。
- [ ] 2.3 依 2.1、2.2 的判定與使用者決定執行修正。驗證：`tests.test_dxf_bim_block_recognition`、`tests.test_waler_forbidden_points` 只剩 Out of Scope 的 2 個 `BRACE_ONE_END` 失敗。

## 3. 範例 DXF 與圖層預設（第 3A 組，4 個）

- [ ] 3.1 比對 WIP 快照 `d460ce38` 前後的差異：範例 DXF 清單（刪除 `Y29_test.dxf` 等）、y29 第一層與第四層圖檔的圖層、程式裡的案例圖層對照。也確認哪些測試仍引用 `Y29_test.dxf`。寫入 `triage.md`。驗證：每一項差異都有「目前狀態」和「測試預期」的對照。
- [ ] 3.2 把 3.1 的結果用白話整理給使用者，逐項詢問以哪一邊為準。驗證：`triage.md` 記錄每一項的使用者決定與日期。
- [ ] 3.3 依 3.2 的決定修正測試或資產。本機未提交的第四層 DXF 不提交。驗證：在乾淨取出目錄，`tests.test_dxf_assets`、`tests.test_dxf_input` 的圖層相關 2 個測試，以及 `tests.test_dxf_waler_block_line_suppression` 的第四層測試都通過，或已依決定列入已知失敗清單。

## 4. 審查畫面找不到構件、Y1A 角撐來源數（第 3B 組，4 個）

- [ ] 4.1 查出 `test_dxf_elevation_review_refresh` 兩個測試找不到 W1／B1，以及 `test_support_design_entry_gui` 找不到 `strut:S1` 的原因（構件編號、畫面項目 id，或辨識結果改變）。寫入 `triage.md`。驗證：每個測試都有判定與證據。
- [ ] 4.2 查出 Y1A 角撐來源數由 32 變 84 的原因（`test_dxf_elevation_editing_gui`），並判定新數量是否符合角撐來源與高程的既有 spec。驗證：判定紀錄完整；牽涉工程規則時先問使用者。
- [ ] 4.3 依判定修正（測試過時的部分先取得同意）。驗證：這 3 個模組在乾淨取出目錄的相關測試都通過；另跑 `tests.test_corner_brace_*` 與 `tests.test_dxf_initial_design_settings`，確認沒有新失敗。

## 5. 圍令人工修改的保存與重新套用（第 3C 組，5 個）

- [ ] 5.1 逐一查出以下 5 個測試的原因：
  - `test_double_waler_sources` 雙子圍令人工輸入重播；
  - `test_dxf_waler_split_lifecycle` 失敗重播狀態；
  - `test_dxf_waler_loose_line_integration` 已保存人工權威重播；
  - `test_dxf_waler_block_line_suppression` 人工工程線；
  - `test_waler_group_projection` 人工分組。

  先找有沒有共同原因，再寫入 `triage.md`。驗證：每個測試都有判定；若有共同原因，寫出共同原因與影響範圍。
- [ ] 5.2 若判定為程式錯誤，依 design D5 決定在本案修，或停下討論。需要修改 spec 時，先以 openspec-update-change 補上 delta。驗證：決定記錄在 `triage.md`。
- [ ] 5.3 執行修正，每個修正都要附上對應的測試。驗證：5 個測試通過或已依決定列入清單；另跑 `tests.test_waler_*`、`tests.test_dxf_waler_*`、`tests.test_double_waler_*`，確認沒有新失敗。

## 6. 錯誤欄顏色（第 3D 組，1 個）

- [ ] 6.1 判定 `test_error_column_uses_red_cross_and_label_without_status_ring` 的顏色差異（預期紅色，實際綠色）：查出是哪一個狀態顯示了綠色，以及這是刻意的設計還是錯誤。驗證：判定紀錄完整；修正後該測試通過，`tests.test_dxf_input` 只剩 Out of Scope 的 2 個失敗。

## 7. 收尾：已知失敗清單、全套回歸、驗證

- [ ] 7.1 建立 `docs/KNOWN_FAILING_TESTS.md`，列出仍失敗的測試、原因與負責的後續案，至少包含 Out of Scope 的 4 個角撐統一核心測試。驗證：清單上的每一項都能對應到全套測試裡的實際失敗。
- [ ] 7.2 在乾淨取出目錄跑全套測試（平行 6–7 個 worker），與 2026-12-14 的基線比較。不穩定的 GUI 測試要單獨重跑確認。驗證：全套測試的失敗都在 `docs/KNOWN_FAILING_TESTS.md` 上；沒有新的失敗。
- [ ] 7.3 執行 openspec-verify-change，並寫 `verification.md`：對照 spec 的 3 個 Requirement 與所有 task，確認沒有超出 proposal 的範圍。驗證：`openspec validate triage-existing-failing-tests --strict` 通過，verify 沒有 CRITICAL。
