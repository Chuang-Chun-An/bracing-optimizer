# 規格同步與封存前核對

## 閱讀導航

- **P0／現在必讀**：同步結果與驗收限制；本次不是重新執行完整測試。
- **P1／實作前閱讀**：[Implementation Verification](../implementation-verification.md)、[完整效能](../stage-f-performance.md)、[GUI／失敗分類](../stage-e-report.md)。
- **P2／需要時再讀**：同目錄 `sync-result.json`、main-before snapshots／hashes、strict logs 與保留的 failures CSV／summary。

## 同步結果

使用者於 2026-12-05 明確選擇「先同步 main specs，再封存」。本次讀取一次有效的
specs artifact instructions 後合併；只同步該 change status 所列的五個 delta paths。

| Capability | 新增 Requirements | 修改 Requirements | 其餘逐欄保留 |
|---|---:|---:|---:|
| dxf-corner-brace-block-body-template | 7 | 0 | 新能力 |
| dxf-corner-brace-body-group-selection | 0 | 5 | 0 |
| dxf-corner-brace-canonical-finite-support-core | 0 | 4 | 5 |
| dxf-corner-brace-normalization-scope-proof | 0 | 3 | 3 |
| dxf-corner-brace-visible-finite-support | 0 | 4 | 6 |

合計新增 7、修改 16；14 個未提及 Requirements 的完整內容保留。
23 個 delta blocks 與同步後 main blocks 完全相同，120 個 delta Scenarios 均存在，
各修改條款的原 Scenarios 全文及次序保留。沒有刪除、重新命名或退休 capability。
既有四份 main Purpose 保持；新能力 Purpose 從 delta 原文建立，沒有 TBD。
Main specs 使用單一 `## Requirements`，沒有 delta operation headers；閱讀導航補正為 main 相對連結。

同步後驗證：

- `openspec validate --specs --strict`：**81 passed、0 failed**。
- `openspec validate reuse-corner-brace-block-body-templates --strict`：**valid**。
- main specs hash inventory 僅此五份改動；其餘 main specs 不變。
- 同步期間 production、tests、assets 與原始長期文件 hashes 不變；沒有重新執行或改寫測試結果。

## 保留的驗收限制

所有 artifacts 完成、tasks 29／29；原正式 GUI suite 4,355 tests：4,270 passed、
23 failed cases、11 error cases、51 skipped，**不是全綠**。剩餘 31 個既存功能／GUI cases、
2 個資料環境 cases 有 Before／獨立證據；舊 producer fault injection 的 test-only 遷移
已另跑通過。不存在尚未封閉的本次產品 regression，不把既存 failures 宣稱為 passed。
原 `remaining-failures-triage.csv` 與 summary 亦複製到此目錄，方便封存後追溯。

Y05 76 formal／原關係保持；8 prototypes、67 templates、1 完整 fallback。幾何差異仍按
核准 T7 驗收，不能宣稱全部 Terminal／Body ledger／派生 JSON 相同，也不能放寬25 mm或原 hard gates。

本 change 五組同環境正常 wall 中位 99.485826→74.884979 秒（減24.600847秒，約24.7%）。
支持檢核重用與模板的單獨增益仍只有各一次 observer，不能各自宣稱穩定秒數；
不保證70秒，不把舊47／30／15秒相加，不改寫歷史 B1／B2 的 inconclusive 結論。
正式功能限已證明的頂層 LINE 圖塊與本次 operation；沒有輪廓模板、Ownership結論重用、
跨 operation cache、新工程政策、Solver、DXF、golden、saved corpus或核准reference修改。

Implementation Verification 的「尚未 sync／archive」是實作階段結束時的事實；
本同步紀錄是其後使用者明確授權的生命週期動作，不回寫或掩蓋原測試快照。
