# Tasks：高程只影響相接，不讓圖塊支撐因高程而消失

## 閱讀導航

- **P0 現在必讀**：各節標題與勾選狀態（接續工作以勾選為準）。
- **P1 實作前閱讀**：第 2 節的測試清單；`design.md`「範圍的備援規則」「選定圍令只因高程不能相接」。
- **P2 需要時再讀**：第 6 節驗收細節。
- **可先跳過**：已勾選項目。

## 1. 基準

- [ ] 1.1 在 HEAD 產生 Y05 第一層、Y05 第三層、Y1A、y29、第四層以原始高程辨識的快照（構件、訊息、待選清單），存到 `tmp/recover-elevation-blocked-block-struts/baseline/`。

## 2. 測試先行

- [ ] 2.1 新增 `tests/test_recover_elevation_blocked_struts.py`（合成 BIM 圖）：支撐缺高程、圍令缺高程、兩者都缺、高程不同 → 支撐為正式、未連接、只有連接類問題、可加入分區；圍令判側 formal、可指派。
- [ ] 2.2 測試補回流程：正確高程 → 相接；錯誤高程 → 仍顯示、未連接、可改指派。
- [ ] 2.3 測試備援失敗：全部圍令仍多解或不完整 → 維持 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`，不建立支撐。
- [ ] 2.4 測試同高程時真正的交點失敗仍報 `WALER_CONTACT_FACE_UNRESOLVED`。

## 3. 規則實作

- [ ] 3.1 `importer.py`：以 `_route_block_strut_with_elevation_fallback` 取代 `_explain_elevation_blocked_strut_span`。
- [ ] 3.2 `waler_contact_face.py`：選定圍令只因高程不在可相接集合時不報錯。
- [ ] 3.3 1.1 的四張範例圖重跑快照比對；有差異先暫停回報。

## 4. 前案提示收斂

- [ ] 4.1 `elevation_missing_diagnostics.py`：移除 A1、A2 借用判側與清冊替身；保留 A3 與根因提示。
- [ ] 4.2 `review_workflow.missing_elevations()`：移除補列消失支撐。
- [ ] 4.3 改寫 `test_missing_elevation_root_cause` 中以「支撐消失」為前提的測試；修改 assertion 前先跨模型審查（與 5.1 同一輪），紀錄於 `tmp/recover-elevation-blocked-block-struts/review_1.md`。

## 5. Y1A 與文件

- [ ] 5.1 恢復 `test_dxf_unassigned_source_deduplication` 的 Y1A 測試為「15 支相接、缺高程清單為空」。
- [ ] 5.2 `docs/DOMAIN.md` 補上圖塊支撐範圍的備援規則。

## 6. 驗收

- [ ] 6.1 `python -m tools.verify` focused、boundary 通過。
- [ ] 6.2 commit 後 full `--clean` 通過。
- [ ] 6.3 撰寫 `verification.md`（測試結果、快照比對、審查摘要、已知限制）。
