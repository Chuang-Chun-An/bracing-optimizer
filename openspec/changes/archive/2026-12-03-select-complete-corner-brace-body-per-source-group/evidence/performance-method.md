# Stage G 效能證據方法與限制

## 閱讀導航

- **P0 現在必讀**：量測範圍、對照組判定、不可相加的成本。
- **P1 執行前閱讀**：下方命令與 phase hook 表；`measure_performance.py` 及 Stage A manifest。
- **P2 需要時再讀**：各次 `performance/<label>/` 完整 projection／World／Review、逐呼叫 attribution events；細節可先跳過。

本文件定義量測方法。三次 fresh-process 量測已完成，實際觀測與限制見 [效能報告](performance/performance-report.md) 及 [summary](performance/performance-summary.json)，結論仍為 **inconclusive**。重現時應先確認程式穩定、其他大型工作已釋放，避免並行 capture／完整 suite 扭曲負載。這只是工作負載協調，不新增使用者 approval gate。

## 量測範圍

每次命令使用新的標準 Python 程序、相同正式 Tcl/Tk 程序環境與同一份目前 DXF／source。先實際建立、更新、銷毀 Tk root，再開始量測。兩種執行分開：

1. **正常 wall time**：不安裝 record observer、phase wrappers 或 predicate counter。計時涵蓋 `DXFImporter.read`、mapping／Workflow 建立、完整 `workflow.recognize` 與後段更新，另記 read／recognize 時間。Tk 初始化、JSON 匯出、gzip 與 hash 檢查均不算進此 wall time。
2. **Instrumented attribution**：另一次新程序，包裝指定函式，只記時間／計數並原樣呼叫原函式。保存每筆 parent／child nesting、原 root、實際返回數量與 root ledger。這次 wall time 只代表帶 instrumentation 的執行，不和正常 wall time 混用。

所有輸出放 change evidence。各次保存實際 source SHA256、全部 DXF source 模組 SHA256、driver SHA256、Python／Tk／OS、完整 World／Review／CornerBrace projection；偵測執行中 code 或 DXF 改動。它不是歷史 source checkout，沒有復原 dirty workspace。

## 原流程候選對照組

`--control` 只在程序內暫時替換 operation 的 `_body_selection`，回傳 unproved unit plan 及同一份完整原 admission 的 ranking；依產品現有 fallback 保留原 root 的全 admitted Ownership／原選擇。沒有改 DXF、reference、正式程式檔或現有 hard gates。

這是**目前程式的原 route 隔離候選**，不是歷史 source，也仍有當前 guard／typed metadata／rank 呼叫成本。必須先對照 Stage A：

- 完整 CornerBrace projection 每欄及 ordering 都相同；
- 完整 World 除私有 `_corner_brace_review_guard` 外無任何差異；
- 完整 ReviewItems／problem records／completion status 相同。

只有以上全部成立，`control-validation.json` 才標記 `strict_equivalent_control=true`。若新 runtime 欄位或任何其他事實不同，也照實列出、視為尚未取得嚴格等價對照；不得隨意擴大忽略欄位。未通過時，只能保存觀測資料，不能以它宣稱 pre-B2 baseline 或相減推估收益。沒有可靠對照時允許不做後續 baseline 時間比較。

即使通過投影對照，單次原 route 隔離仍不能證明歷史程式的效能，沒有重複／交錯／統計分析；本輪效能結論維持 **inconclusive**，B1 原有同樣限制不改。

## Phase hook 清單

| 類別 | 實際 hook | 記錄 |
|---|---|---|
| 分組 | `_prove_corner_brace_body_units` | 時間；selection 專用 finite-junction alias 的實際比較次數 |
| 完整度 | `_rank_corner_brace_body_units` | 時間；原 Body／各單位／active／cross-unit 數量由最終 route ledger 提取 |
| Core | `_build_canonical_geometry` | 時間與實際 tracks／pairs／Bodies 返回數；分開標記原 root geometry 與 grouping 內 partition probe |
| Terminal | `_canonical_terminal_cuts` | 時間與實際返回 cuts 數量 |
| Ownership adapter | `_canonical_finite_ownership` | 包含 source partition／track adaptation／terminal／ownership 的外層時間 |
| Contours | ownership 的 `build_finite_source_graph` alias | 時間與實際 contour 返回數量 |
| Outlines | `anchor_end_plate_outlines` | 時間、實際 outlines 返回數、`Bodies × 2 terminals × contours` 迴圈機會數（不是實際通過判斷次數） |
| Anchoring | `_rail_terminal_evidence` | 實際呼叫數與時間，保留原 rail cache |
| Ownership | `classify_corner_brace_end_plates`、`_subsidiary_relations`、`_resolve_component` | 外層／relation／component 時間及實際呼叫數 |
| Finite junction 查詢 | `_RootJunctionMemo._query` observer | 實際 memo requests、memo entry additions；不冒稱為全部原 predicate 執行數 |
| Provenance | `_corner_brace_body_provenance_view`、`_collect_corner_brace_admission_evidence` | 原 view 驗證／materialization 時間；後者只有 drawing 層歸因 |
| Diagnostics | stop payload／stopped evidence／typed finalization／canonical projection／ownership debug | 各層時間及呼叫次數；無法歸到個別 root 的工作明列 drawing-only |
| Relationship | `_refine_corner_brace_axis_intersections` | 目前關係重驗的 drawing 層時間 |

**不包裝** `finite_junctions` 的 geometry／ownership 真函式、geometry scalar getters、`_exact_interval`、`_finite_input` 或 provenance dependency predicates，避免使既有 dependency identity guards／memo／scalar reuse 失效。分組專用 alias 與 memo observer 不改上述 guard 的引用。Instrumented 輸出仍須和正常執行逐欄相同，否則該 attribution 無法當作相同行為證據。

## 不可相加的成本與範圍

`ownership_adapter` 包含 cuts、Ownership；Ownership 包含 contours、outlines、anchoring 等。**inclusive totals 不得相加**。事件另記 `exclusive_of_observed_children_seconds`，只扣除此 hook 表中的子呼叫，不代表所有內部實際 CPU 成本已完全歸類，也不包括 observer 之外的整體 overhead。

各 root 原支持／tracks／pairs／Bodies 數量直接讀原 route；partition probes 的 core 工作另列。Y05 的集中增加組以「已證明單單位、admitted >1、ranking.ready」實際資料辨識，預期 16 組但不寫入產品條件；輸出完整 root 清單、全部 root 及該集合的 phase aggregates。保存其他 root／drawing-only 工作，不用 16 組候選數外推全檔秒數。

## 執行命令（等待負載協調後使用）

```powershell
$env:TCL_LIBRARY = 'C:\Program Files\Git\mingw64\lib\tcl8.6'
$env:TK_LIBRARY = 'C:\Users\ChunAn\AppData\Local\Programs\Python\Python312\tcl\tk8.6'
$env:PYTHONIOENCODING = 'utf-8'
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/measure_performance.py --label normal-b2-01
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/measure_performance.py --label candidate-control-01 --control
.venv\Scripts\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/measure_performance.py --label attribution-b2-01 --instrumented
```

每個 label 必須是新的輸出目錄，避免覆寫舊證據。正式 suite／其他 DXF capture 同時執行時，不把其 wall time 當成隔離的正常執行。


## Final result diagnostic timing

The instrumentation records `finalize_body_dispositions` as `diagnostic_finite_finalization` before Workflow connections. It separately records `finalize_result_body_dispositions` as `diagnostic_result_finalization` after connection materialization, where the actual final-result guard is applied. Both whole-operation hooks remain drawing-scoped; their inclusive costs are not assigned to the 16 selected roots or summed with nested diagnostic phases. New runtime disposition fields are included in the strict candidate-control World comparison, without broadening the private-guard exception. A failed equivalence check makes that control ineligible as a historical baseline.


The core observer also replaces the pre-imported BodySelection core alias with the same wrapper, so grouping partition probes are recorded separately from the original core invocation. Recognition's ownership alias and Importer's debug-summary alias likewise use the same wrappers; each alias identity is checked before installation. No invocation is wrapped twice. Actual memo disabled/invalid-request and in-query disable counts are recorded to expose any unexpected dependency-guard change. Normal runs install none of these hooks.

G4 adds one explicit `provenance_runtime_audit` hook on `_corner_brace_root_source_audit`, recording build time plus counts of root audits, GEOMETRY index rows, raw references and unit summaries. This observes construction once per root, not JSON evidence export; the normal wall includes its actual cost without a hook. Final hook table contains 18 owner functions, 3 pre-imported aliases and 3 operation methods.
