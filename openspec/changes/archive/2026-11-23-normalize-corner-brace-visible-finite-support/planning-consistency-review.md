## 閱讀導航

- **P0 現在必讀**：下方「2026-11-23 承接追溯一致性review」及planning-evidence.md的逐項需求／task表；舊結論為歷史。
- **P1 實作前閱讀**：design P5所選Stage與tasks；既有D1–D7／R1–R8依Stage導航讀，不重開B1/B2。
- **P2 需要時再讀**：planning-evidence索引、新planning source-symbol-index及歷史完整expected；前輪review原bytes保存在approved-before，可先跳過。

## 2026-11-23 承接追溯一致性review

三份子案的21/21、26/26、27/27與實際archive各自核對，不以Stage D proof或CLI planning complete代替完成證據。9項母案requirements／44個原scenario名稱皆有main spec承接；其中7項requirement全文相同，R6／R7有已核准細化，current main共增加9個相關scenarios。38項task全數有子案／驗收對照，其中33項原契約承接、5項帶核准限定／取捨承接；完整證據集中[planning-evidence](planning-evidence.md#母案承接追溯2026-11-23)，不在此重複表格。

Proposal／design／tasks均已補上同一最新追溯入口；舊規劃正文、38個checkbox與兩份delta原樣保留。沒有發現需恢復母案Apply的產品缺口；未把52筆saved-only當runtime、未把全canonical 513套正式mixed 277，也未宣稱普遍加速或GUI全驗。Runtime、serializer、scope／geometry／ownership政策與三案archive未改。

母案strict結構檢查通過，但INFO明示舊ADDED requirement已存在，archive同步會拒絕；不能將它視為普通可同步的待實作change。剩餘是母案結案／不重複同步舊delta的administrative review，尚未archive或標38/38。下方「本輪／未建立／未Apply」是2026-11-19 planning review歷史。

## 結論

**本輪完成Phase 5 implementation planning，未Apply。** 使用者已接受B1/B2 evidence與完整新D3 expected，Planning Blocking解除；產品政策及兩份delta不變，沒有重新調查或新的產品決策／migration／人工權限問題。未因CLI planning complete或strict pass宣稱implementation ready。

Proposal、design、tasks、planning-evidence與本review同步：建議3個implementation changes、6個Stage，各Stage具8項實作契約；38項未來工作全未勾選。本輪沒有執行recognize、tests、performance、adopt、commit、Apply或archive，沒有新change。

## 拆分／正式接線gate

| 建議change（未建立） | Stage | 依賴 | 正式observable行為 |
|---|---|---|---|
| prepare-corner-brace-normalization-scope-proof | A | 現有state/DXF owner；無新core | 只補metadata／guard，正式recognition全legacy，輸出與JSON schema不變 |
| build-corner-brace-canonical-finite-support-core | B→C→D | A的明確scope proof | Pure helper／focused tests可用，不接正式Importer route；沒有半套normalization部署 |
| integrate-corner-brace-visible-support-review-compatibility | E→F→接線 | E可先用核准snapshots；接線依賴A–F | B1／diagnostic gates後才切safe root；protected/unknown整root legacy；再跑controls／performance |

三份建議依「scope可獨立驗、geometry不提前改人工identity、完整相容／diagnostics後才啟用」拆分，不按Python檔案隨意拆。每Stage仍可獨立review、測試及停止。無public flag、persistent cache／schema、通用metadata／identity framework、UI或CornerBrace withdraw。E/F不是schema migration工程。

## 需求／設計／tasks一致性

| 已核准要求 | Design／delta | 未來tasks／驗證 |
|---|---|---|
| Producer補effective layer/usage、resolved style/visibility、leaf path/transform/有效Z | P5 A、D1；R1/R5 | 2.1–2.2；scope／OCS-WCS tests，raw geometry不重變換 |
| Workflow擁有elevation owner/status/proof及manual/excluded/target authority | P5 A/E、D5；R1/R6 | 2.3–2.5；不得用None、同layer、drawing Z或Waler SourceProtection替代scope證明 |
| Unknown/protected／非唯一partition整root legacy | P5 A/B/F；R1/R6 | 2.4／3.4／7.5；所有convert入口及low-level無context負例 |
| Exact line key／closed interval union、任意正gap、raw atomic provenance | P5 B、D2；R2/R5 | 3.1–3.5；new pure helper＋geometry tests；hidden coverage界點非junction |
| Root continuous seed、selected shorts不重套100 | P5 C、D2/D3；R3 | 4.1；600/8×75、split50、root seed＋selected短supports |
| Body frame只用selected supports、geometry tie、finite-length weighting | P5 C、D3；R3 | 4.2–4.3；290／offset15、unselected seed不改frame；10071逐pair |
| Root投影／selection評分不回灌，relationship測量同body frame | P5 C、D3；R3/R4 | 4.4–4.5；initial-probe負例，不接受67-brace假唯一 |
| Terminal finite inputs、真outside continuation／shared interval反證 | P5 D、D4；R4/R5 | 5.1–5.4；保留所有contours／competing hosts／唯一分解算法及原memo/LRU |
| 人工legacy mapping／elevation aliases／confirmation／Resume | P5 E、D5；R6 | 6.1–6.6；10＋7 fixtures／104 records／11 templates；source_elevation_bindings producer不能丟trace |
| Candidate interpretations不是正式duplicate、producer分類 | P5 F、D6；R7 | 7.1–7.3；不事後按code刪warning，不丟非等價body、競爭ownership或BODY_UNRESOLVED |
| 完整oracle／controls後才performance與實作驗證 | P5驗收、D7；R8 | 7.4–7.5／8.1–8.6；全部wall samples、無硬百分比、strict與implementation verification分開 |

每Stage的實際函式、最小資料、不可改行為、focused test檔、獨立stop、fallback／rollback、外部observable contract與前後依賴均集中design P5；tasks每項連verification。沒有在多份文件複製完整raw證據。

## 已核准基線不重開

B1採前輪真實corpus＋10個基礎／7個cached runtime fixtures；104/104高程唯一formal member／explicit relationship／原值／legacy trace，11/11真實template target重建且adopted line exact。CornerBrace withdraw不存在，不作gate。缺更多真實實例不是migration理由。

B2採完整canonical branch expected：149 roots、1411 RailTracks、10071 pairs、514 raw bodies（442舊全保留＋72新）、513 structured evidence、60 formal CornerBraces、60 assessments／formal relationships、290 formal diagnostics。178D／18AF／19D4仍31／15／25 competing bodies、unproved、0 formal brace／relationship。完整全文owner／handles／ordering及engineering原因只連planning-evidence中的前輪raw，不重跑或改golden。

舊277／276、441 selected索引、454／455及164／165候選warnings不能作新golden；初版67／236／321錯誤raw保留且不採用。真實工程diagnostic保留；candidate consolidation只structured/debug，不搬root、不按目標count清訊息。

B3 scope政策已定、metadata尚未實作：目前入口0safe／149fallback。A要實際證明哪些root安全，不預設149都可normalization；B2全canonical oracle不可硬套protected／unknown／異authority controls。R7工程訊息分類仍適用fallback，不能因geometry legacy就繼續把未成立候選說成正式工程duplicate。

## 相容性／回復界線

Schema結論：**目前不需要，但不可由未驗證範圍推論全面免 migration。** Runtime scope／support／measurement view不可被asdict順帶寫入existing Review JSON。若最小Resume policy marker需要models調整，僅runtime並明確不序列化；不是跨operation canonical bundle cache。既有source catalogue、source geometry及原manual records持續是trace／authority truth。

無唯一mapping保留原record與值、pending/requires-review並阻擋受影響automatic採用／完成，不以geometry最近、ordinal或first match猜配。Protected root保留legacy，不能為B2 count繞過authority。Old cached world缺新policy/current authority proof時拒絕cache，沿既有隔離rebuild/replay；fingerprint／changed-content recovery gate不改。

正常缺metadata走整root fallback；算法bug、pair差異、ownership policy需要改、人工錯配或未核准expected差異則停止相應Stage／candidate，不silent fallback掩蓋驗收失敗。Rollback撤回最小code／接線組，保留原檔與state，不清人工／高程、不改golden作回復。實際payload不足才列具體缺欄位等待migration review；一般資料容器／exact編碼不重新請產品決策。

## 本輪驗證與停止

新證據只在tmp/corner_brace_visible_support_phase5_planning_20261119：approved-before保存本輪前5份artifact；AST-only index定位實際函式與tests；before/scope-verification比較正式檔、兩份delta、真實Project及舊investigation資料；planning-consistency-check記錄6 Stage×8項及38 unchecked tasks；strict-validation保存本輪CLI結果。舊證據不覆寫，worktree既存dirty不是本輪修改。

本輪只修改5份planning artifacts，spec byte不變；production／tests／golden／DXF／Domain／Workflow／Architecture與真實Project／Review完全未改。最後執行 openspec validate normalize-corner-brace-visible-finite-support --strict；通過只表示結構正確，不是implementation verification或Apply授權。尚未實作，故本輪不執行implementation verification，該項已列最終tasks。

**停止等待Phase 5計畫review，不建立子change、不Apply、不archive。**
