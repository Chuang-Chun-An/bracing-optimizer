# Apply evidence report

## 閱讀導航

| 優先序 | 現在要讀什麼 | 何時閱讀 |
|---|---|---|
| P0 現在必讀 | 「結論」「Correctness」「Paired performance」 | 判斷本 change 是否可完成 apply |
| P1 實作前閱讀 | [performance.json](performance.json) 與 [benchmark.py](benchmark.py) | 重跑或審查計時方法時 |
| P2 需要時再讀 | proposal、design D8、五份 delta specs | 追查個別工程規則；可先跳過其他專案文件 |

## 結論

實作已將 visible-body admission 放到 Terminal／Contour／Ownership 之前。Y05 frozen engineering oracle 保持60支正式 CornerBrace 的 physical Body、midline、width、Terminal、Ownership、relationship與provenance；核准Y29/Y1A案例保持52支。相關332個regression tests、28個Y29/elevation tests及完整Y05 oracle皆通過。

效能採相同process、source、revision與冷衍生cache的ABBA量測。Y05 early stop將fresh production route的中位wall time由158.910秒降為101.687秒，少57.223秒（36.0%）；Y29沒有stopped Body，沒有可歸因收益，其約0.48秒反向差異視為量測噪音。before是保守counterfactual：在保持與after完全相同的正式結果前提下，額外支付一次完整 provisional-Body Ownership並丟棄該結果。

## Correctness

| Evidence | Result |
|---|---|
| Synthetic admission/geometry | 23 focused tests通過；涵蓋0/1/many relationship、600 mm、slenderness等號、visible `<`／`=`／`>`、任一側、gap、adjacent、overlap、反向及binary64 endpoint |
| Frozen Y05 | `FullCanonicalDiagnosticOracleTests.test_formal_60_and_structured_513_by_physical_subject_not_count_only`：60 formal、513 structured，逐physical subject及工程欄位通過；runtime約492.366秒 |
| Y29/elevation | 28 tests通過，核准52 formal維持；source exclusion／restore與elevation alias sequencing通過 |
| Broad affected regression | 332 tests通過，1個因缺少不相關sample asset而skip；涵蓋recognition、route、terminal、ownership、repair、Review、persistence、source exclusion及module boundaries |
| Typed runtime evidence | 同physical signature的admitted與stopped records均保存；完全相同reference才dedupe；serialization與repr不持久化private evidence |
| Source safety | 本change未寫入DXF、golden、saved corpus或核准reference。工作樹原先已有sample DXF差異，未納入本change。 |

Y05 correctness oracle與performance fixture用途不同。Oracle先依有限幾何proof正規化既有與current physical-support namespace，再逐筆驗60支；fresh performance route直接量測現行production orchestration，因此其正式輸出為22、structured evidence為430。performance六次run全部保持同一physical-result digest；不得把fresh route的22當成frozen oracle的替代驗收，也不得反向由60推算時間。

## Paired performance

環境與fixture SHA-256完整記於`performance.json`。每次run均在timer外建立Importer／Workflow、清除相同bounded derived cache並執行GC；DXF read、setup與JSON serialization不計時。四個full timing依`before, after, after, before`交錯，另各做一次低干擾stage observation。

| Fixture | Before samples (s) | After samples (s) | Median before | Median after | Delta | Range before / after | Result equality |
|---|---:|---:|---:|---:|---:|---:|---|
| Y05 third floor | 155.900, 161.919 | 100.410, 102.964 | 158.910 | 101.687 | -57.223 s (-36.0%) | 6.019 / 2.554 s | 22 formal、430 structured及physical digest全相同 |
| Y29 approved 52 | 6.170, 5.869 | 6.532, 6.468 | 6.019 | 6.500 | +0.481 s (+8.0%) | 0.301 / 0.064 s | 52 formal、52 structured及physical digest全相同 |

Y29的156個provisional Bodies全部admitted，before沒有額外Ownership pass，因此沒有本change可節省的工作。0.48秒差小於兩組run的正常整體波動，不能解讀成產品效能回歸或收益。

### Y05 stage attribution

分項為nested inclusive timing，只用於歸因，不可相加成full wall time。

| Stage | Before | After | Observed change |
|---|---:|---:|---|
| Candidate geometry | 2.997 s；1375 tracks／9843 pairs／509 Bodies | 2.557 s；數量相同 | gate前候選列舉不變 |
| Admission probe | 0.366 s；509 Bodies，167 admitted，342 stopped | 0.346 s；數量相同 | probe成本低且結果相同 |
| Contour graph | 35.108 s；154 calls，57186 contours | 17.389 s；78 calls，28610 contours | stopped Bodies不再觸發完整pass |
| Terminal anchoring | 41.140 s；225 calls，10483 outlines | 13.131 s；149 calls，4651 outlines | outline工作顯著減少 |
| Body support | 679 calls，0.705 s | 170 calls，0.211 s | stopped Bodies不作host／competitor |
| Ownership comparisons | 225 calls，1.982 s | 149 calls，0.282 s | component比較減少 |
| Ownership total | 95.844 s | 39.177 s | 主要收益來源 |
| Relationship/diagnostics | 0.003 s | 0.003 s | downstream reuse同一admission relationship |
| Provenance materialization | 299 calls，3.009 s | 299 calls，2.554 s | raw provenance數量未刪除 |

## Scope and limitations

- before counterfactual刻意丟棄完整Body Ownership結果，再回傳production filtered結果；因此它量測「early stop避免的工作」，不是另一套工程policy。
- graph／anchoring數量包含nested full與filtered passes；full wall time才是正式效能值。
- 沒有建立persistent或cross-operation cache。benchmark只在每次run前清除既有bounded pure-derived cache，且不修改production module。
- Y29沒有stopped Body，所以此change在該fixture沒有可歸因效能收益；這是有效的零收益結果。
- 本change未archive。
