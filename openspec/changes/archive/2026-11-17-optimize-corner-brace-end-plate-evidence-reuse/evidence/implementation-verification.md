# Implementation verification：全部驗收通過

## 閱讀導航

- P0 現在必讀：結論／scorecard、R1–R7對照、remaining issues。
- P1 實作前閱讀：[design](../design.md) D2–D8、[tasks](../tasks.md)；原始performance report位於 `tmp/corner_brace_contour_investigation/evidence_reuse/phase5/report.md`。
- P2 需要時再讀：各samples／summary／runtime metrics、scope-audit、regression-applicability、control-regression、strict log及歷史focused證據。

## 結論與 scorecard

建議 **Keep**。使用 openspec-verify-change 檢查 completeness／correctness／coherence，16/16 tasks、7/7新增Requirements、15/15 scenarios有實作／測試或驗證流程證據。Critical 0、Warning 0；沒有未完成項或Blocking。具備archive條件，但本輪停止等待使用者review，未archive或sync主規格。

| 維度 | 驗證結果 |
|---|---|
| Completeness | 16/16 tasks；Phase 5完整S-BEAM三組與完整workflow兩組皆通過；192 tests紀錄與161 control roots通過 |
| Correctness | 原canonical correctness payload hash在所有完整workflow runs完全相同；149 roots逐項與有序欄位exact；所有root memo清空 |
| Coherence | A root-local／ephemeral／finite-only；31個原函式body除核准forwarding外AST一致；原LRU與predicate不改 |

## Requirement／scenario 對照

| Requirement／全部scenarios | 實作與驗證證據 |
|---|---|
| R1 同root相同輸入／相近但不相同 | geometry.py:73 `_RootJunctionMemo` 的72-byte key及保守admission；junction_reuse.py:32 bit-exact order／orientation／signed-zero／ULP／precision測試；focused與full-layer實際hits/misses |
| R2 下一root／重新辨識／root例外 | ownership.py:514 root with scope；junction_reuse.py:48、124正常／例外清空、第二root與既有LRU-hit測試；Phase5每run149 memo records均clear=0且context有效 |
| R3 空結果／原predicate失敗／完整reference | junction_reuse.py:16、23、48、81原數值與例外／empty hit契約；`_query`只在成功return後publish，例外不存；完整payload hash與所有per-root reference exact |
| R4 不同segment IDs同座標／多宿主與原未證明 | ownership.py:71 caller仍每次附加source.id／edge.segment_ids；336原ownership邏輯AST未變；junction_reuse.py:108完整graph／outlines／provenance；192既有tests及所有reference中的ambiguity／unresolved／diagnostics保留 |
| R5 非標準或mutable輸入／runtime context漂移 | junction_reuse.py:63、81、95型別／nonfinite／兩alias／helper／precision drift fallback；正式_query保留當前caller原predicate，未知key清空並停用root memo，無新工程錯誤 |
| R6 高hit但root無改善／counts與benchmark可核對 | 歷史focused曾停止並保留全部samples，使用者核准補驗後才Continue；正式runtime counts恆等式、root/layer/workflow範圍分開；正常wall與逐query observer分開，不用cProfile cumulative或hit-rate推算加速 |
| R7 第一predicate收益不足／需要超scope | 前輪stop及後續使用者review紀錄；Phase5 layer gate fail禁止workflow的probe流程；scope-audit證明沒有其他predicate cache、cycle／BCC／contour／規則修改，沒有以擴張scope補KPI |

上述檔名 shorthand 對應 `dxf_import/corner_brace_end_plate_geometry.py`、`dxf_import/corner_brace_end_plate_ownership.py`、`tests/test_corner_brace_junction_reuse.py`。完整9個新增focused tests與四組既有corner-brace regression、DXF／application domain boundary checks共192 tests已通過；本輪正式source hashes與該次pass後相同，因此不重跑純量測不影響的tests，不改assertion。本輪另以完整serialization補驗Y05第一層97／Y29 38／Y1A 26，共161 control roots。

## 精確輸出與performance gate

S-BEAM：124.199536→101.635238、113.693465→103.381889、111.414314→102.742237 s，三組皆改善。149 roots、28,610 contours、442 hypotheses、441 raw candidates與全部messages／ownership／來源／ordering一致。

完整Y05：143.506381→134.054064、146.000393→133.380168 s，兩組皆改善；before差2.494 s低於paired median gain11.036 s，方向一致，依使用者覆核安排未需第三組。60 final braces／277 body evidence／60 relationships／454 diagnostics與完整geometry／provenance／ambiguity／unresolved／deterministic ordering一致。

Correctness payload SHA-256：`26c96640a5e2f4be54deb7c0ba332cf9a0c889f5a22eea7fccdebf41a110fa2e`。Source DXF／reference inventory／root inputs未改，golden未覆寫或放寬。

Runtime：4,766,591 calls=eligible；4,283,157 hits；483,434 misses=actual executions；0 bypass／failure。Entries sum483,434、single-root peak7,910，149 roots離開後均0；正常after runs逐root entries與observer run一致。完整graph／contours／全部hypotheses的before/after witness也一致，沒有以數量代替內容。

## Design／scope review

D1–D5：只兩個production modules、private保守guard、完整bit key、不變predicate／immutable成功結果／ephemeral with scope；D6：原reference完整序列比較；D7：依使用者2026-11-17覆核workflow先兩組、必要時三組，未降低correctness；D8：先focused、再layer、再workflow逐gate推進，沒有近似法或其他cache。

Scope audit對照original snapshot：geometry16與ownership15個原函式去除核准forwarding後AST相同；finite_junctions算法／回傳順序、既有LRU signature／decorator／原body不變。Git diff check通過。本輪沒有新增production／tests修改；正式既有變更僅核准兩模組與新增focused test，沒有長期Architecture／Domain／Workflow truth變更，無需改長期文件。

## Remaining issues／archive條件

CRITICAL：無。WARNING：無。歷史9.760535 s保留為無法歸因舊樣本，使用者已明確接受不單獨阻擋後續驗證；不是新的correctness缺口或性能KPI豁免。

Strict validation已通過；最後再以全數tasks狀態驗證一次。完成後停止等待review，沒有archive、Git state-changing操作或主規格sync。
