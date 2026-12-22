# Verification Report: preserve-valid-corner-brace-railtrack-subwindows

## 閱讀導航

- **P0／現在必讀**：Summary Scorecard、Formal GUI follow-up、Final Assessment。
- **P1／archive 審查時閱讀**：Requirement／Scenario mapping、Y05 與 full-suite 證據。
- **P2／需要時再讀**：逐 root ledger、benchmark runs 與完整 test output；日常審查可先跳過。

## Summary Scorecard

| Dimension | Status | Evidence |
| --- | --- | --- |
| Completeness | **PASS**：26/26 tasks，1/1 modified requirement | [tasks.md](../../tasks.md)、[delta spec](../../specs/dxf-corner-brace-canonical-finite-support-core/spec.md) |
| Correctness | **PASS**：1/1 requirement、10/10 scenarios 有 implementation 與測試證據 | `dxf_import/corner_brace_recognition.py`、focused tests、Y05 ledgers |
| Coherence | **PASS**：design D1–D6、public evidence、identity、downstream gates 與 layer boundary 一致 | [design.md](../../design.md)、`docs/ARCHITECTURE.md` |

Implementation 與核准 proposal、R3 delta spec、design D1–D6 一致。它先列舉合法 finite windows，再對同一 final frame 的有效 records 執行 maximality；不會把完整 endpoint spread 大於 `25.0 mm` 的 members 合併，也沒有改變 B2 Body selection、Terminal、Ownership、schema、DXF／golden／corpus 或 Solver。

## Requirement／Scenario mapping

### R3：方向 seed 內的 continuous support 不可過早刪除

- `_corner_brace_finite_window_member_sets()` 使用每條 source 的兩個 world endpoints 建立 finite envelope，候選上限為每 seed `2n` events，沒有 power-set 或全圖 scan。
- `_corner_brace_valid_rail_window()` 以 deterministic representative frame 重投影全部 endpoints，沿用既有 binary64 `<= 25.0 mm` 邊界。
- `build_corner_brace_rail_tracks()` 保留原本已成立的合法 Tracks；只有 first-endpoint parent 無效時才恢復合法 finite subwindows，且只有 valid records 參與 recovered-window maximality。
- 恢復的 Tracks 仍通過原有 pair、Body、visible-length、Terminal、Ownership、relationship 與 selection gates，沒有新增優先權。

| Scenario | Coverage |
| --- | --- |
| 600 與 8×75 window | `tests/test_corner_brace_canonical_core.py` |
| 100 mm seed 與 graph 邊界 | `tests/test_corner_brace_canonical_core.py` |
| 多個合法 normal windows | exhaustive oracle |
| 無效超集合不得刪合法子視窗 | `tests/test_corner_brace_recognition_evidence.py` |
| 斜線另一端造成完整 spread 超界 | real H1 cases 與 Y05 H1 ledger |
| 25 mm、上下 1 ULP | `tests/test_corner_brace_recognition_evidence.py` |
| exact 與短 support | exhaustive oracle 與 fixed-random comparison |
| reverse／permutation | `tests/test_corner_brace_recognition_evidence.py` |
| nested Block world transform | `tests/test_corner_brace_recognition_evidence.py` |
| 恢復 Track 仍走原 downstream 規則 | focused Track→pair→Body tests |

## Y05 與回歸證據

- **Y05 H1**：8/8 missing outer sources 已恢復到完整 spread `<=25.0 mm` 的 Tracks；8/8 roots 形成預期 outer-support pair／Body evidence。B1 沒有把它們直接提升為 formal。詳見 [y05-h1-summary.json](y05-h1-summary.json)。
- **Y05 全檔**：既有 509 筆 structured bodies 與 admission evidence 保留，新增 93 筆合法 hypotheses。既有 60 支 formal CornerBrace、relationship 與 contact position 逐筆相同。詳見 [y05-after-summary.json](y05-after-summary.json)。
- **H350 ledger**：Tracks 341→357、pairs 3476→3818、raw／structured bodies 329→422；每個新增 Track 可回溯合法 finite-window proof，沒有合法 Track 消失。
- **列舉界線**：4,222 個 eligible seeds、6,430 個 sources、1,572 個 events，沒有超過 2,568 個 `2n` 上限，也沒有 power-set。
- **Focused formal-GUI run**：指定 10 個 B1 modules 共 228 tests，216 passed、12 skipped、0 failed、0 errors；finite-window oracle、25 mm/ULP、invalid-superset、reverse/permutation/nested-transform、H1 Tracks、formal 60 與 module boundaries 均通過。

## Formal GUI follow-up

正式程序內設定 Tcl/Tk library 後，Tcl 8.6.13、Tk 8.6.13 與 `win32` desktop session 可正常建立、更新與銷毀 Tk root。原 41 個 `init.tcl` error blocks 已全部執行到測試主體並通過。

完整正式命令：

```text
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

結果：4,233 個 test methods，4,149 passed、23 failed、10 errors、51 skipped，執行 2,688.253 秒。unittest 額外展開 subtests，因此文字輸出有 30 個 failure entries；逐一正規化後為 23 個 failing methods。

剩餘 33 個 failure／error methods 中：

- 36 個原始 output entries 的 test identity 已存在於先前 full run，並有既存或 pre-B1 隔離證據。
- 3 個正式 GUI 新暴露案例以 pre-B1 RailTrack builder 重現同一失敗。
- 1 個 Support Jack 窄視窗 GUI layout case 現行隔離重跑 5/5 失敗，但測試與匯入鏈完全沒有 CornerBrace／RailTrack 依賴，屬本 change 未修改的獨立功能。
- 33 個唯一 methods 的分類為：31 個 B（既存或獨立非 B1）、2 個 C（缺少 sample asset、assets 目錄多出 `.dxf.bak`）。
- 沒有 failure／error 與 valid-window enumeration 或 maximality 直接相關，沒有 B1 新增 regression。

完整環境、逐項 triage 與 archive 判定見 [formal-gui](../formal-gui/b1-final-archive-readiness.md)。

## Performance

完整 recognition 的 paired variation 大於觀察差異。完整 wall time 結論維持 **inconclusive**，不得宣稱 B1 加速或確定退化，也沒有為改善時間刪除合法 hypotheses。

## Issues by Priority

### CRITICAL

無。

### WARNING

1. **Repository suite 仍非全綠**：33 個 failure／error methods 已證明為既存或獨立非 B1 問題；它們不阻止本 change 的 archive 審查，但若要達成 repository 全綠，需在各自 change 或環境工作中處理。
2. **完整 wall-time 結論 inconclusive**：目前證據只支持沒有可定位的 stage regression，不支持加速或確定退化的宣稱。

### SUGGESTION

無。

## Final Assessment

**No critical issues. Two warnings are documented. Change 已具備 archive 審查條件。**

本 verification 沒有執行 archive、sync 或 main specs 修改。
