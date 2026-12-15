# Tasks：缺高程時在問題清單說明根本原因

## 閱讀導航

- **P0 現在必讀**：第 1、5 節（基準與驗收）。
- **P1 實作前閱讀**：第 2–4 節，對照 `design.md`「根因提示」「加註規則 A1–A3」「接線位置」。
- **P2 需要時再讀**：`design.md`「調查紀錄」。
- **可先跳過**：無。

## 1. 基準

- [x] 1.1 以目前 HEAD 產生 4 份範例圖（Y05 第一層、Y05 第三層、Y1A、y29）高程齊全時的完整輸出快照，放在 `tmp/missing_elevation_side_20261215/`。
- [x] 1.2 以探針記錄 Y05 第三層三種缺高程情況（只缺支撐、只缺圍令、全缺）改前的訊息清單。

## 2. 測試先行

- [x] 2.1 新增 `tests/test_missing_elevation_root_cause.py`，用合成圖塊支撐圖涵蓋：
  - 只缺支撐、只缺圍令、全缺、齊全；
  - 根因提示：是否存在、排序、列出的構件、截斷文字；
  - A1–A3 加註的正例與反例，包括中間柱與自身有高程的角撐不加註；
  - 錯誤代碼、嚴重度與數量不變；
  - 冪等；補齊後提示與加註消失；
  - 缺高程清單包含消失的圖塊支撐。
- [x] 2.2 確認新測試在改前程式上失敗，而且失敗原因正確。

## 3. 根因提示與 A1

- [x] 3.1 `importer.py`：圖塊支撐範圍失敗時依 A1 判定並加註；依 design「接線位置」選定傳遞方式，並確認不進入 serializer。
- [x] 3.2 新增 `dxf_import/elevation_missing_diagnostics.py`，實作根因提示，含冪等的移除與重建。
- [x] 3.3 缺高程清單納入 A1 標記、自身缺高程的圖塊支撐（實作於 Review 的 `missing_elevations()`；理由見 design「接線位置」3）。

## 4. A2、A3 與接線

- [x] 4.1 實作 A2（圍令判側）與 A3（構件自身缺高程）加註。
- [x] 4.2 在 `revalidate_elevation_relations` 最後呼叫；確認高程修改路徑也經過，否則補上同一呼叫。
- [x] 4.3 執行新測試與相關模組：`test_dxf_initial_design_settings`、`test_dxf_elevation_review_refresh`、`test_dxf_bim_block_recognition`、`test_dxf_waler_contact_face_recognition` 等。

## 5. 驗收

- [x] 5.1 4 份範例圖高程齊全時的完整輸出，與 1.1 快照逐位元相同。（y29 實際有 32 支斜撐缺高程，只差預期的根因提示與加註；見 verification.md）
- [x] 5.2 Y05 第三層三種缺高程情況：
  - 根因提示列出的構件正確；
  - 只缺支撐時，缺高程清單 ≥ 21 筆；
  - 加註數量合理，並與 1.2 比對：原訊息代碼與數量不變，只多一則根因提示。
- [x] 5.3 `python -m tools.verify --tier focused` 執行受影響模組，新失敗 0。
- [ ] 5.4 `python -m tools.verify --tier full --clean` 全套驗收，新失敗 0。
- [ ] 5.5 撰寫 `verification.md`。
