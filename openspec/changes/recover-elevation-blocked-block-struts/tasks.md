# Tasks：讓因高程而消失的圖塊支撐可以在設計分區補回

## 閱讀導航

- **P0 現在必讀**：各節標題與勾選狀態（接續工作以勾選為準）。
- **P1 實作前閱讀**：第 2 節的測試清單；`design.md`「待選來源的判定」「待選清單」。
- **P2 需要時再讀**：第 6 節驗收細節。
- **可先跳過**：已勾選項目。

## 1. 基準

- [ ] 1.1 在 HEAD 產生 Y05 第一層、Y05 第三層、Y1A、y29、第四層的辨識快照（構件、訊息、待選清單），存到 `tmp/recover-elevation-blocked-block-struts/baseline/`。
- [ ] 1.2 用同一工具列出各圖以原始高程辨識時符合「因高程而消失」判定的支撐。任何一張不為 0 → 暫停回報（proposal 重新評估條件）。

## 2. 測試先行

- [ ] 2.1 新增 `tests/test_recover_elevation_blocked_struts.py`，以合成 BIM 圖建構：支撐缺高程、圍令缺高程、兩者都缺、高程不同、不篩高程也決定不了。
- [ ] 2.2 測試：欄位內容、清冊項目（Y05 型：`source_route` 沒有候選時也補入）。
- [ ] 2.3 測試：待選項目、可指派、兩種標示；不合格來源不列入；正式支撐與消失紀錄同 handles 時以正式為準。
- [ ] 2.4 測試：高程投影到來源紀錄；擁有者不同不覆寫。
- [ ] 2.5 測試：補回流程（正確高程 → 正式支撐且指派保留；錯高程 → 仍在清單）。
- [ ] 2.6 測試：圍令借用判側後可指派，正式判側不變；借用後仍不唯一則不可指派。
- [ ] 2.7 測試：Review 重建（修改高程後重新驗證）後欄位仍在。

## 3. 辨識端

- [ ] 3.1 `DXFImportResult` 新增 `elevation_blocked_strut_sources`（runtime-only，`repr=False, compare=False`）。
- [ ] 3.2 `importer.py`：判定、記錄 handles、必要時補清冊；`_explain_elevation_blocked_strut_span` 回傳判定結果，A1 加註條件不變。

## 4. 設計分區端

- [ ] 4.1 `member_design_entries` 為欄位中的來源產生待選項目與標示。
- [ ] 4.2 `review_design_elevations` 投影這些 catalogue_only 支撐。
- [ ] 4.3 `_geometry_qualified_contact_faces` 加入這些範圍；確認對話框顯示名稱與標示（必要時只補 presentation 字串）。

## 5. 缺高程提示

- [ ] 5.1 `elevation_blocked_source_struts` 改讀欄位，保留替身退路。
- [ ] 5.2 A2 `_side_provable_walers` 改用 4.3 的同一判斷（或共用內部函式）。
- [ ] 5.3 執行前案測試 `test_missing_elevation_root_cause` 全數通過。

## 6. 驗收

- [ ] 6.1 恢復 `test_dxf_unassigned_source_deduplication` 中 Y1A 測試為「15 支補回、缺高程清單為空」；修改 assertion 前先跨模型審查，紀錄於 `tmp/recover-elevation-blocked-block-struts/review_1.md`。
- [ ] 6.2 重跑 1.1 快照並比對：四張範例圖與基準相同，欄位為空。
- [ ] 6.3 `python -m tools.verify` focused、boundary 通過。
- [ ] 6.4 commit 後 full `--clean` 通過。
- [ ] 6.5 撰寫 `verification.md`（測試結果、快照比對、審查摘要、已知限制）。
