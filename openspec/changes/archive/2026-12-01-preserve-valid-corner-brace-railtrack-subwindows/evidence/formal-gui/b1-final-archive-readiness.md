# B1 最終 Archive 審查準備度

## 閱讀導航

- **P0／現在必讀**：完成判定與結論。
- **P1／審查時閱讀**：剩餘失敗分類與 Y05 基線。
- **P2／需要時再讀**：CSV、JSON 與完整測試日誌。

## 完成判定

| 條件 | 結果 | 證據 |
| --- | --- | --- |
| Tcl/Tk 正式環境正常 | PASS | `formal-gui-environment.md` |
| 原 41 個 Tcl error blocks 進入測試主體 | PASS，41/41 且全部通過 | `tcl-tk-rerun-results.csv` |
| B1 直接相關測試 | PASS，216 passed／12 skipped／0 failed／0 errors | `b1-direct-formal.txt` |
| 完整 suite 無 B1 新增 regression | PASS | `remaining-failures-triage.csv` |
| 剩餘 failure／error 有非 B1 或環境證據 | PASS | 31 個既存／獨立非 B1 methods；2 個 sample asset／環境 methods |
| Y05 H1 恢復 | PASS，8/8 | `../after/y05-h1-summary.json` |
| Y05 H300 formal | PASS，60 支逐筆一致 | `../after/y05-after-summary.json` |
| 超界 RailTrack | PASS，0 | `../after/y05-h1-summary.json` 與 B1 direct tests |
| OpenSpec strict validation | PASS | 本輪重跑結果 |
| Verification 與實際測試一致 | PASS | `../after/verification-report.md` |

## 正式 suite 結果

- 總 test methods：4,233
- Passed：4,149
- Failed：23 個 methods；unittest 因 subtests 印出 30 個 failure entries
- Errors：10
- Skipped：51
- 執行時間：2,688.253 秒

完整 suite 仍非全綠，但剩餘 33 個 failure／error methods 均不符合 B1 新增回歸的必要條件。其中 31 個分類為 B（既存或獨立非 B1），2 個分類為 C（缺少 sample asset、assets 目錄多出 `.dxf.bak`）。沒有任何失敗與 valid RailTrack finite-window enumeration 或 maximality 直接相關。

## 新暴露的 4 個案例

正式 Tcl/Tk 環境讓 4 個先前未執行到 assertion 的案例暴露：

1. Support design entry GUI：pre-B1 builder 同樣發生 `Item strut:S1 not found`。
2. Y1A elevation GUI：pre-B1 builder 同樣得到 `84 != 32`。
3. DXF layer preselection：pre-B1 builder 同樣發生 `Template must skip inference`。
4. Support Jack 窄視窗 layout：現行隔離重跑 5/5 失敗；測試與匯入鏈沒有 CornerBrace／RailTrack 依賴，屬獨立 GUI layout 功能。pre-B1 runner 曾因 GUI 排版時序通過，不能用該次通過反推 B1 因果。

前三項有相同 pre-B1 結果；第四項位於本 change 完全未修改且未呼叫 B1 builder 的獨立功能。四項均分類為 B：既存或獨立非 B1 失敗。另有兩個舊案例分類為 C：缺少第四層 sample asset，以及 `.dxf.bak` 使 sample allowlist 不再精確。

## 保留的產品與效能結論

- H1 8/8 outer-source Tracks 與 outer-support Body evidence 保持。
- 既有 60 支 H300 formal CornerBrace、relationship 與 contact position 保持。
- 沒有大於 25.0 mm 的完整 endpoint spread 被合併。
- B1 只恢復合法 hypotheses；不解決 B2 Body selection，也不表示 16 支 H350 已全部 formal。
- 完整 wall time 結論仍是 **inconclusive**；不宣稱 B1 加速或確定退化。

## 結論

**Change 已具備 archive 審查條件。**

本輪沒有執行 archive、sync 或 main specs 修改。
