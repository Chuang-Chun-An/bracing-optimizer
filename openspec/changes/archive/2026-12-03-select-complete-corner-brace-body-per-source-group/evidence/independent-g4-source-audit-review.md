# G4 runtime 來源摘要：獨立實作審查

## 閱讀導航

- **P0 現在必讀**：「結論」、「測試及 snapshot 界線」。本頁只驗證最小來源摘要增量，不能代替正式全 suite。
- **P1 實作前閱讀**：本輪不實作；核對 [G4 runtime 來源索引 review](g4-runtime-source-index-review.md)、[Design D4／D5](../design.md) 及 [G4／G5](../specs/dxf-corner-brace-body-group-selection/spec.md)。
- **P2 需要時再讀**：原始 focused log、18B0 原始查詢輸出及 scenario mapping；未變更幾何演算法可先跳過。

## 結論

最小摘要已補足 G4 要求的「原始來源索引及分組證明可查」，沒有新增 authority、schema、live owner、persistent alias 或跨 operation cache。獨立審查未發現此增量的實作 blocker。摘要只由既有原 geometry／bundle／unit plan 複製索引；不重新分組、不重新量測、不參與 winner 或 stop blocking 判斷。

新增 `_CornerBraceRawSourceReference`、`_CornerBraceSourceUnitSummary`、`_CornerBraceRootSourceAudit` 均 frozen，tuple 巢狀欄位也正規化成 immutable tuples。每 root 一份摘要由各候選共用；包含 GEOMETRY→raw indices（含 tolerant alias contributors）、raw ID／leaf handle／instance path、unit sources／raw extent／principal supports／proof kind 及 unassigned IDs。每 Body 另保存左右原 RailTrack 的 selected GEOMETRY IDs；晚期 physical signature 投影不改這些原 IDs。

`selected_source_ids` 與 `source_audit` 的 dataclass 欄位為 **compare=False／hash=False**。這是必要的 inert 邊界：若摘要進入 semantic equality，原本相同 final disposition 只因摘要差異，就可能被既有 conflicting-row guard 重新變成 blocker或影響Importer去重。現在相同 admission、原 status／unit／winner／proof／原 error payload 的完整語意比較保持；去掉摘要或換成假 root／假 selected IDs／空 units 的摘要，都不能改變 equality、hash、blocking、cache guard 或序列化輸出。真正未成功的單位依舊阻擋。

Standalone investigation projector 輸出 detached 摘要；正常 `to_debug_dict` 與實際 Workflow Review serialization 不輸出這些資料。此處的「debug」是明確 investigation API，未把原正式 persistence serializer 擴成另一個 schema。

## 實際查回與生命週期

[18B0 actual-source 實驗](g4-runtime-source-audit-18b0.json) 使用目前真實 Importer／scope 與固定原 admission，兩個 operation 清除後仍可由31筆 disposition共用摘要查回32 supports／140 raw refs。例：`GEOMETRY:00000008 → [119,120,121,122]`，raw119對應`18B0:119:0`／leaf `1896`／path `('18B0','1896')`。Bodies及admission與固定Before相同，原stop payload保留。

此實驗只驗來源索引，不宣稱重跑正式角撐、Ownership 或四檔全流程；既有 [after-final160 checks](implementation-acceptance.json) 是先前完整工程驗收，與此增量證據分開。

## Replay oracle 的精確契約

Full suite 發現的舊 replay test L671 以欄名包含`disposition`禁止任何 result 欄位，與已核准 G4 私有 Body ledger 衝突；分類為 **D：核准契約差異**，不是資料 schema／persistence 洩漏。

Root另保存 [Replay oracle契約核對](replay-oracle-contract-review.md)及原test備份；本頁的分類以原Replay規格與G4不同型別／責任比對，不以測試失敗本身推定核准差異。

原 visible R6 的 `_CornerBraceReplayDisposition` 仍只在當次人工input處理呼叫內，不能留在result／report／cache／serializer。修正後 assertion 明確只允許 `_corner_brace_body_dispositions` 這個 private inert欄位，驗證default空tuple／compare=False／repr=False／正確Body型別；遍歷整個dataclass及container圖，禁止原ReplayDisposition或原input disposition tuple進入result／report。原Frozen及report禁止disposition的assertions保留，並驗證`to_debug_dict`及真正Workflow `serialize_review_state`沒有Body／Replay／audit欄位。這是精確分開兩個不同責任，沒有刪除或降低原人工隔離要求。

## 測試及 snapshot 界線

- [獨立窄範圍正式GUI focused summary](tests/independent-g4-source-audit-summary.json)／[完整log](tests/independent-g4-source-audit.txt)：**31／31 passed，7.852 s，0 failures／0 errors／0 skipped**。包含6個新source-audit、11個disposition、13個actual-operation／Workflow activation、1個精確Replay oracle目標case。
- Root另保存 [ReplaySubjectIsolation整個class](tests/replay-oracle-final-summary.json)：**17／17 passed**；它與上述31筆有重疊，不相加當成不重複測試總數。
- Runner使用標準專案interpreter與原正式TCL／TK程序環境，實際建立／更新／銷毀Tk root後進入assertions，沒有skip／mock GUI。
- 六個新增source-audit案例覆蓋：operation結束後原selected IDs及共享摘要可查；exact duplicates／covered來源與nested lineage；tolerant alias超出representative atoms的contributors；known cross-unit左右各自歸屬與未歸屬來源；缺少／偽造metadata不改任何決策或serializer；detached projection不保留live source-unit objects。
- 正在執行的完整suite若已載入較早模組，不能稱為本metadata delta後exact snapshot完整suite。既有full-suite證據、此增量focused／serializer／metadata-inertness證據及檔案SHA256須分開呈現；後續由root依全部正式實測更新最終Verification Report。
- 來源摘要建置有實際成本；本輪沒有宣稱成本0。完整wall time仍 **inconclusive**，不把原候選減量或舊snapshot wall time當作此增量加速證據。

## 完成度

後續latest固定metadata snapshot另有 [完整Y05 normal run](performance/normal-b2-01/summary.json)及 [全欄工程行為對照](performance/metadata-delta-behavior-comparison.json)：11欄projection exact、只明確移除新增兩個audit欄後原World全欄exact（含guard）、Review exact、602摘要structural checks零錯。這超出本頁最初source-only probe範圍，提供實際全檔Y05對照；不改完整suite仍屬pre-G4 snapshot的界線。單次179.595s不足比較速度，仍inconclusive。

本獨立審查只更新evidence／mapping／verification draft；沒有production、tests或tasks checkbox修改。7.2／7.3／7.4／7.6仍依正式實測結果由root判定，不在本頁提前完成，不sync／archive。
