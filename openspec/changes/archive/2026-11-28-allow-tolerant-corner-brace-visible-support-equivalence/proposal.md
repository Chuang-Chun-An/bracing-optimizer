# CornerBrace 極小誤差有限支持等價規劃

## 閱讀導航

| 優先 | 要回答的問題 | 文件／段落與目的 |
| --- | --- | --- |
| P0 現在必讀 | 本次核准什麼方向？ | 本頁「快速摘要」至「不變事項」；先理解產品邊界 |
| P0 現在必讀 | 哪些結果可以改變？ | 本頁「In Scope」及 [design.md](design.md) D4／D5；automatic候選完整重算；人工target另驗唯一mapping |
| P0 現在必讀 | 何時停止？ | [design.md](design.md)「Stop Gate」；不以驗收數量放寬政策 |
| P1 實作前閱讀 | 如何證明、測試與分流？ | [design.md](design.md) D1–D8、[tasks.md](tasks.md) Stages A–F；相關 delta specs 見 Capabilities |
| P2 需要時再讀 | 研究數字及原始證據？ | [planning-evidence.md](planning-evidence.md) E1–E8；可先跳過大型 raw tables、已封存 Change 1～3 的歷史量測與與本次無關的 Solver specs |

## 快速摘要

**最終驗收（2026-11-25）**：Gate 1／2及Stage F已完成，正式誤差定稿為精確`1e-10 mm`；原82 fallback採用76個Block roots，整檔實際143 canonical／6 legacy。24筆正常配對實測median改善12.547秒（8.70%），6／6組較快；344項最終回歸與strict通過。現在先讀[最終驗證](verification-report.md)及[效能報告](stage-f-report.md)；下方「候選／尚未授權／本輪」為原規劃及各Gate歷史狀態，不代表目前仍停在Gate 1。未sync／archive。

**Stage F續行（2026-11-24）**：Gate 2交付後，使用者最新「請繼續」授權接續效能驗收；下方Gate 1／Gate 2範圍敘述保留為歷史。先完成6組ABBA／BAAB與完整計時邊界；通過R8性能門檻後才接續必要文件與最終驗證，失敗則停止review。產品契約不變；不新增優化、不sync／archive。

**Gate 2續行（2026-11-24）**：Gate 1交付後已獲使用者「好，請繼續」及「請繼續」授權正式接合與Stage E驗證。本文原「本輪／Gate 1」限制描述歷史授權；新一輪僅擴及4.3及Stage E，Stage F／正式docs／sync／archive仍未授權。產品幾何、scope與人工安全契約不變。

- 使用者已核准產品方向：在相同工程權限範圍內，極小誤差內完整重合的有限線可以只提供一份工程支持。候選值為 `1 × 10⁻¹⁰ mm`，仍須全檔正負驗證，尚非正式常數。
- **Physical support** 是用於工程計算的一段有限支持；**direct representative** 是每條近似重線都須直接通過檢查的既有代表支持；原始線及實際覆蓋範圍全部保存。詳見 visible-support delta R2／R9。
- 76 個 Block roots 是驗證對象，沒有預先核准 canonical（新核心路徑）。只有完整 R1 驗收通過者才可新增分流；其餘整 root legacy（原流程）。6 個 composite roots 第一階段均維持 legacy。
- 近似重線合併後，以新physical finite supports完整重算automatic候選及衍生terminal／ownership／diagnostics；舊automatic候選可消失、合併或重組，不要求一對一counterpart，不補回舊較窄window子集合。原始sources及人工／持久資料不適用這項豁免。
- 本輪已獲授權更新契約、strict後完成Gate 1（Stage B／C、Stage D proof producer及候選分類）；正式route維持67／82、tolerant正式calls=0。完成後停止待Gate 2 review，不activation、不performance、不更新正式docs／sync／archive。

## 現況與目標

| 項目 | Before：正式基線／研究限制 | After：待驗證目標 |
| --- | --- | --- |
| 幾何同線 | binary64 exact 共線／有限閉區間 union；近似線不合併 | 在明列狹義條件下容許極小有限幾何偏差；任何正 gap 仍禁止跨接 |
| Y05 第三層 | 149 roots；67 canonical／82 legacy；其中 76 Block、6 composites fallback | 只讓逐 root 通過 R1 者新增 canonical；最終數量依實測 |
| 正式結果 | 60 CornerBrace、60 relationships、442 raw hypotheses、277 structured body evidence、290 diagnostics、1,411 RailTracks | 原raw／authority保全；新supports完整重算，不以舊automatic集合或總數限制新結果 |
| 競爭證據 | 178D／18AF／19D4 原 raw competing bodies 為 31／15／25 | 獨立原始supports保留；新body集合的全部terminal／ownership／反證重算，舊automatic競爭hypotheses不要求保留 |
| 安全與速度 | Change 3 已驗人工／高程／pending／excluded／confirmation／Resume／atomicity；正常完整 recognition 歷史 median 約 136 秒 | 重新驗證新等價政策的所有 consumers；correctness 後量測至少 6 組 paired runs，改善至少 10 秒或 10% 且至少 4／6 組 after 較快 |

## 主要流程

1. 讀取當次原始來源與既有 root／role／usage／elevation／authority／activity／operation 事實。
2. 以嚴格候選誤差建立直接代表映射，保存全部原始 coverage；不能跨正 gap、不能沿近似鏈擴張。
3. 隔離比較 legacy、exact canonical、tolerant canonical 及完整 downstream，核對原始事實保全、新集合完整列舉及人工target安全。
4. Gate 1完成Stages A–C與Stage D proof producer／R1～R4候選分類；不接正式activation。R1只代表Gate 2候選資格，正式仍67／82。
5. Gate 1交付後停止待review；Gate 2正式activation及後續controls／performance須另獲授權，不混入seed reuse或cache。

## 不變事項

任何正 gap（含 1 ULP／subnormal）不得補線；容許候選誤差內的端部偏差，但不延長代表線或原 fragment authority。保留原 handles、segment IDs、Block lineage、binary64 endpoints、方向、順序、linetype 及實際 coverage。不得跨 root／role／usage／elevation owner／authority／activity 或 operation；相同數值及幾何接近不代替 owner proof。

既有 width、seed 門檻、2°／25 mm windows、50 mm downstream seam、terminal／ownership winner、relationship hard gates、人工最高權限、fingerprint 與交易語意不改。Protected／pending／excluded 不成 auto-only，body 為 0 亦不得跳過 unresolved evidence。Serializer／schema、DXF／golden／saved corpus 不改。

## Why

Y05 第三層的微小浮點重畫差異會提供重複工程支持，並阻擋部分 root 的新流程資格。既有調查已找到最小研究候選，但 76 roots 仍全為 T2：中間來源、terminal／ownership 或 target catalogue 安全未完整證明，因此需要新的明確產品契約及分階段驗收，不能直接啟用研究 helper。

## What Changes

- **BREAKING recognition representation／diagnostics**：新增極小誤差有限支持等價，依合併後supports完整重算automatic結果；允許舊automatic候選及衍生證據重組，不刪原始source或人工record、不無證據搬移authority。
- 將直接代表證據送到 seed、tracks、body、terminal／ownership、工程線／點 catalogue 及人工 mapping consumers，而非只在 sidecar 保存 raw。
- 以 R1–R4 驗 76 Block roots，狹義吸收已證明的 resolved style partitions；不全域移除 style guard。6 composites 僅只讀盤點共同 owner 事實。
- 以新鮮 paired full-recognition 量測淨收益，與暫停中的 RailTrack seed reuse 分開歸因。

## Capabilities

### New Capabilities

無；沿用現有四項 capability。

### Modified Capabilities

- `dxf-corner-brace-visible-finite-support`：R1／R2／R3／R5／R8 的 scope、近似完整覆蓋例外、唯一支持、provenance 及驗收；新增 R9 候選差異／target consumer 保全。
- `dxf-corner-brace-canonical-finite-support-core`：R1／R2／R3／R5／R9，將狹義直接代表支持接到既有 core；保留 finite junction、terminal 及 ownership 判定政策。
- `dxf-corner-brace-normalization-scope-proof`：R2／R5／R6，僅允許被完整直接代表證據吸收的 resolved style 差異；維持整 root proof、authority 與 fallback 原子性。
- `dxf-corner-brace-occluded-rail-recognition`：「完整候選必須全部列舉並優先於遮蔽 fallback」，將合法支持包含經本政策證明的重畫等價，不改完整列舉及工程門檻。

## In Scope

Stages A–F：pure direct-representative helper／synthetic boundaries、五個候選誤差全檔 ledger、76 roots 完整隔離反事實、16筆及14筆舊automatic案例的原始保全／新完整重算審查、raw carrier／工程線點與人工安全、完整 scope 接合、四檔正式 controls、最後性能驗收。6 composites 只讀 task 可提出既有共同 owner 的未來補接建議，不能啟用。

## Out of Scope

RailTrack seed evidence reuse、ownership／anchoring cache、metadata completeness generalization、composite joined-owner 實作／grouping 改動／leaf 或 partial adoption、跨 root normalization、approximate body／terminal／ownership predicates、seam／engineering gates／Solver／UI／public API、persistent schema／alias／cache、DXF 修圖、golden 放寬。不得重開或改寫已封存 Change 1～3；本輪僅在Gate 1範圍最小修改private helpers／proof producers及tests；不正式activation、不改67／82、不跑Stage F、不更新正式docs／main specs、不archive、不建第二個change。

## Impact

預計接點為 `corner_brace_visible_support.py`、`corner_brace_scope.py`、`corner_brace_recognition.py`、`corner_brace_activation.py`、`recognition.py`、Importer 與既有 Review 相容性 consumers；依已獲Gate 1 Apply授權最小實作，activation另待Gate 2。沿既有 DXF subsystem ownership，無新架構層或外部 dependency。

本 change 明確提議放寬 `docs/DOMAIN.md` §4.9 的 exact-only recognition policy；Architecture 的 evidence 邊界及 Workflow 的人工安全保持，Solver truth 不改。未來驗收完成後才最小更新確實改變的長期 truth，本輪不把提議寫成既定行為。

## 待驗證事項與重新 review 條件

產品方向及「誤差內端部偏差可接受、任何正 gap 禁止」已確認。數值、完整raw grouping、新支持集合完整列舉／consumer及人工target安全、R1數量是Gate 1驗收項目；效能另待後續授權，尚無通過結論。若候選誤差會吞掉真獨立工程線、需要不同產品政策或觸發 design Stop Gate，停止並回 review；不得自行調數值、改 expected／golden 或加 cache。

## 已核准契約修訂與歷史

2026-11-24使用者核准：舊automatic body candidates及其衍生證據不要求保留；人工引用仍須唯一raw／leaf／authority及relationship mapping，否則保留原record／reference／adopted geometry／value／status、requires-review並阻止automatic覆蓋及完成。原[implementation-status.md](implementation-status.md)及16筆failure evidence保留為舊契約下的歷史紀錄，不改寫成當時通過；目前以本proposal、design及delta的新重算契約驗收。
