# Stage G 效能證據

## 閱讀導航

- P0／現在必讀：下列觀測與結論、比較限制。
- P1／實作前閱讀：`../performance-method.md` 的隔離契約與 hook 範圍。
- P2／需要時再讀：`performance-summary.json`、逐 root CSV 及三個原始 capture 目錄。

## 觀測與結論

**完整 wall time 結論仍是 inconclusive。** 三個 fresh process 依序執行，未與完整 suite 或其他重型 DXF 辨識並行。正式 normal 沒有 observer；attribution 是另一個有記時 hook 的執行。

| 執行 | read + recognize 秒 | read 秒 | recognize 秒 | formal／Bodies |
|---|---:|---:|---:|---:|
| normal-b2-01 | 179.595022 | 1.089405 | 178.496814 | 76／602 |
| candidate-control-01 | 120.203882 | 1.882377 | 118.319126 | 60／602 |
| attribution-b2-01 | 124.141492 | 1.377985 | 122.761108 | 76／602 |

單次 normal 比 candidate control 長 **59.391140 秒（49.41%）**。保留這個方向性觀測；目前不能宣稱加速，也不能將它定為確定退化。attribution 的較短 wall 也不能用來反推正式流程較快。

候選 control 的11個原 projection fields、keys 與 Review 全部和 Before 相同；World 新增 `_corner_brace_body_dispositions`，私有 guard 也不同，所以未通過原本嚴格的歷史等價條件。**沒有擴大忽略欄位，也沒有把它稱為歷史 baseline。**

最終 normal 和 accepted after-final 的11欄 projection、Review、私有 guard 與所有原 World 欄位完全相同；World 僅多出已核准的來源摘要 metadata。normal／instrumented 的完整 projection、含新 audit 的 World、Review 全部完全相同。memo disabled／invalid requests 及 query 內 disable 次數都是0。

## 工作量

| 範圍 | raw／supports | Tracks／pairs／Bodies | admitted | Ownership active hosts | contours | outlines |
|---|---:|---:|---:|---:|---:|---:|
| 全部76 roots | 10640／2281 | 1257／10118／602 | 215（不變） | 215→76 | 28576→28576 | 5614→3876 |
| 集中增加的16 roots | 2240／477 | 357／3818／422 | 155（不變） | 155→16 | 6016→6016 | 2134→396 |

原始 fragments、25 mm Tracks／pairs／Bodies 與全部 admission truths 保留。減少的是進入 active Ownership 的 hosts 及其 outlines；全部215筆 admitted 的 terminal／provenance proof views 仍會建立（其中16 roots為155筆）。不能將 host 減少視為所有下游成本等比例下降。

`hosts × 2 terminals × contours` 的 outline 迴圈機會上界，全76 roots為161680→57152，16 roots為116560→12032；這是機會上界，**不是實際幾何 predicate 比較次數**。實際 memo requests、entry additions 與 grouping comparisons 在 `execution-counts-summary.json`。

## 分段成本（秒）

下表為 attribution 的 inclusive 成本。Ownership adapter 包含 terminal／Ownership；Ownership 包含 contours／outlines；outlines 包含 anchoring。**不能加總這些列，也不能與 drawing-only 成本或完整 wall 相加。**

| Phase | 全部76 roots | 16 roots |
|---|---:|---:|
| grouping | 10.797728 | 2.504278 |
| ranking | 0.015169 | 0.007133 |
| core | 3.594141 | 1.585687 |
| terminal_cuts | 0.425215 | 0.217448 |
| contours | 24.603826 | 6.868244 |
| outlines | 10.878837 | 2.236067 |
| anchoring | 9.219363 | 1.832286 |
| ownership_adapter | 43.825142 | 11.032992 |
| ownership_total | 35.624509 | 9.121579 |
| provenance_view | 13.100160 | 2.852652 |
| provenance_runtime_audit | 0.045638 | 0.009849 |
| diagnostic_stopped_evidence | 0.066260 | 0.038271 |

Drawing-only phases 沒有依候選數分攤到16 roots：

| Phase | 秒 |
|---|---:|
| diagnostic_finite_finalization | 0.009219 |
| diagnostic_projection | 12.128664 |
| diagnostic_result_finalization | 0.016294 |
| provenance_materialization | 0.088018 |
| relationship_revalidation | 0.020627 |

finite finalization 位於連接建立前；result finalization 位於實際 Workflow connection 之後，兩者分開量測。G4 runtime audit 按 root共享建立，不把 evidence JSON 匯出時間算成產品 provenance 成本。

## 比較限制

每個模式只有一次觀測；沒有可通過嚴格全 World 契約的歷史隔離控制，也沒有統計重複。三次 wall 不同，無證據能將差值歸因於單一 phase。Tk初始化、序列化、gzip匯出與hash在計時外。完整 suite／四檔 after-final 屬 metadata delta 前快照；最後 actual Y05 pipeline 與 metadata exact比較另列，不能說成重新執行完整 suite。

詳情：`metadata-delta-behavior-comparison.json`、`candidate-control-01/control-validation.json`、`candidate-control-01/control-validation-supplement.json`、`phase-costs.csv`、`root-phase-costs.csv`、`root-work-counts.csv`。不外推全檔效益，不宣稱加速或確定退化。
