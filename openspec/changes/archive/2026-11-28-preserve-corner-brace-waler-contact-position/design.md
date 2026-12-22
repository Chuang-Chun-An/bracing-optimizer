# Design

## 閱讀導航

- **P0 現在必讀**：D1 接觸位置資料模型、D2 唯一最近位置、D3 Admission／Formalization共用resolver、D8 current-facts後的原子root activation。
- **P1 實作前閱讀**：D4 evidence與consumer邊界、D5 diagnostics與determinism、D6相容性／persistence、D7驗證順序。
- **P2 條件式閱讀**：修改Waler split／repair consumer時讀「下游需要單一Waler target」；效能量測時讀D7。H350、RailTrack、Ownership演算法可先跳過。

## 方案摘要

本設計在既有 CornerBrace finite relationship probe 中加入一個小型、typed、operation-local 的 `WalerContactPosition` evidence。每個 current active Waler 先產生有限接觸 contributor；幾何位置與工程 scope 相同者形成一組。Probe 只保留 Waler 側唯一最近的位置，再與既有 Strut contact 建立 relationship。

```text
_Candidate Waler + durable subject + finite line + active scope
  → ContactContributor
  → deterministic ContactPosition groups
  → unique nearest Waler position
  → _CornerBraceFiniteRelationship
  → existing admission hard gates
  → same-position revalidation
  → formal CornerBrace / diagnostics
```

Admission 與 Formalization 呼叫同一個 pure grouping／selection helper。Admission 保存所選位置的完整 evidence；Formalization 重新投影 current active facts後，只接受等價的同一位置，不以 source handles 再找一次 winner。

CornerBrace root 在 importer 的早期 role traversal 只保存 deferred geometry、raw source graph 與原 subject／elevation identity。Waler／Strut current facts 完整後，operation 以同一份 current facts 依序執行 admission、admitted-only Terminal／Ownership、candidate projection 與 Formalization；這四步作為單一 root activation，不發布早期 provisional Ownership。

## 決策對照

| Decision | 影響的spec／task |
| --- | --- |
| D1：以有限接觸位置群取代source-handle count | Spec「同位置重疊有限線共同作證」；Tasks 1、2 |
| D2：只選Waler側唯一最近位置 | Spec「雙圍令只採最近位置」「不同位置並列最近保持未解」；Tasks 2、3 |
| D3：Admission／Formalization共用同一resolver | Spec「原接觸位置失效不得改配」；Tasks 3、4 |
| D4：保留全部contributors，單一target consumer不得猜配 | Spec「Scope不相容」「同source的不同子構件」；Tasks 1、4、5 |
| D5：diagnostics只投影structured evidence | Spec「輸入順序不影響ambiguity」；Tasks 4、5 |
| D6：不新增persistence／manual authority | Proposal「不變事項」；Tasks 5、7 |
| D7：先focused correctness，再Y05 60支及回歸 | Proposal驗收；Tasks 2–7 |
| D8：current facts完整後原子執行admission與Ownership | Spec「Current facts完整後才發布Ownership結果」；Tasks 6、7 |

## Context

動機與產品決策見 [proposal.md](proposal.md)。現況有三個已確認事實：

1. `_CornerBraceFiniteMember`只保存`source_handles`與`line`；`_CornerBraceFiniteRelationship`也只保存Waler／Strut handles、交點與量測。
2. Admission從一條具體current Waler工程線得到有限交點，但`_refine_corner_brace_axis_intersections()`在Formalization以normalized source handles回查。雙圍令children共享source handles，因此Y05 H300固定回查兩支。
3. `waler_reference_identity(handles, split_subject)`及`WalerSubjectKey`已提供durable child identity；這些identity可以區分近／遠側，但產品決策又允許同一接觸位置上的多條有限線共同作證，因此不能只把source handles換成single subject後結束。

現有 `CornerBraceBodyRelationshipAssessment` 已有 optional `waler_subject`，但其 singular fields 不足以如實表示同位置多contributors。`DXFImportResult.to_dict()`雖會投影 assessments，目前沒有被Review persistence workflow用來恢復recognition truth；實作前仍須以consumer ledger核對repair、Waler split、diagnostics及tests，不能假設欄位只是debug。

## Goals / Non-Goals

**Goals:**

- 建立可測試、deterministic且不依Waler顯示ID的finite contact-position evidence。
- 讓雙圍令使用唯一最近位置，同位置重疊有限線不製造假多解。
- 讓Formalization驗證Admission所選位置，不重新猜配target。
- 保留全部Waler subject／source／finite-line provenance及既有scope安全。
- 讓現有Body、Terminal、Ownership及visible-length結果保持不變。
- 保證前段停止的Body不參與Ownership host／competitor計算，同時保留其raw geometry與structured evidence。

**Non-Goals:**

- 不改Waler recognition、split、dedup或正式工程線生成方式。
- 不建立可持久化的全域`ContactPosition` entity或Waler合併registry。
- 不讓automatic位置群取代manual repair／split所需的exact Waler target。
- 不處理H350 RailTrack／Body selection，也不藉本change刪其他unresolved候選。

## Decisions

### D1：建立private finite contact contributor與position group

`_CornerBraceFiniteMember`應補足當次probe已知的Waler contributor事實：normalized source handles、durable Waler subject identity（若有）、finite engineering line，以及由current active set／elevation context提供的相容scope discriminator。Strut仍沿既有identity契約，不在本change建立新的Strut subject系統。

Pure probe先建立Waler contact contributors。每筆至少包含：

- finite intersection point；
- canonical supporting direction及原finite line；
- normalized source handles與optional durable subject；
- active role／usage、elevation、authority／activity scope；
- 沿Body canonical direction的contact station。

`WalerContactPosition`是一次operation內的immutable group，保存canonical contact point／supporting direction、scope及ordered contributors。兩contributors只有在下列條件全部成立時才可同組：

1. 都是current active且scope相容；缺scope不能靠幾何補足。
2. finite segment各自確實產生合法contact；不能只靠無限延長或endpoint nearness。
3. contact points在既有finite relationship tolerance內相同。
4. supporting directions相同或反向，並符合既有方向／點線距離容差。

Grouping採deterministic complete-span限制，不能用會產生A≈B、B≈C、A≉C鏈式放寬的單純connected components。排序key只使用canonical geometry、scope與durable contributor identities；raw iteration order、display ID或object identity不得參與。

選擇這個typed group，而非直接把handles換成`WalerSubjectKey`，是因為後者能修正目前60支雙圍令回查問題，卻會把使用者已允許的同位置重疊有限線再次當成多解。也不以全域Waler合併處理，因為位置等價只服務本次CornerBrace contact，不改Waler構件本身。

### D2：在relationship hypotheses中只保留唯一最近Waler位置

Probe仍用既有finite segment intersection、plausible corridor及每端`600.0 mm`上限建立候選，不增加全圖搜尋。對每個Waler position與Strut contact形成原本可量測的relationship hypothesis後，以Waler contact相對Strut contact的station順序判斷Waler側：

- Waler station小於Strut station時，Waler側有限端部是selected physical supports的最小observed station。
- Waler station大於Strut station時，Waler側有限端部是最大observed station。
- 最近距離是Waler contact station與該側有限端部的絕對軸向距離；使用現有binary64 geometry，不round、不quantize。

只在已通過既有finite plausibility的relationships間比較。最小距離若相對其他位置嚴格唯一，保留該Waler position的relationships；不同位置若差值在既有endpoint／finite-contact tolerance內，全部視為並列最近並交給既有0／1／many gate形成unresolved。相同position的多contributors先在D1合組，因此不增加relationship count。

Strut仍保持原0／1／many語意。同一最近Waler position若配到兩個不同Strut identities，仍是兩組relationships，不因Waler唯一而自動選Strut。

拒絕以double-Waler slot直接選近側，因slot是來源拓撲而非CornerBrace端部距離；也拒絕依expected span、visible length、Ownership或member ID排名，避免後段結果反選relationship。

### D3：Formalization重新投影current facts，但只接受原位置

Admission evidence保存完整`WalerContactPosition`、Strut identity、finite intersections與既有量測。Formalization不得再用`waler_source_handles`過濾current members；它應呼叫與Admission相同的pure contact grouping／nearest resolver，得到current selected relationship，並逐項驗證：

- Body signature及selected physical supports未變。
- current selected Waler position與saved position在相同scope、supporting line及contact tolerance內等價。
- current Strut identity及兩端finite intersections仍唯一相容。
- 沒有新的並列最近位置，且既有hard gates仍由保存的admission truth成立。

若current resolver選到另一位置、零位置或多個最近位置，即產生`current_active_relationship_changed` unresolved。即使另一位置目前較近，也不能在Formalization偷偷改配；下一次完整recognition operation才可從Body admission依current facts重新計算。

同一saved position可由原contributors的任意非空子集或新加入的合法同位置contributor證明；這是位置不變，不是target改配。所有current contributors重新寫入當次structured evidence，不能沿用stale contributor list。

### D4：rich evidence是一份truth，singular target只在真的唯一時投影

Single source of truth是private admission relationship內的`WalerContactPosition`，不是`source_handles`、diagnostic文字或UI順序。為了讓formal result、diagnostics與安全consumer都能如實看到contributors，實作應建立小型immutable runtime contact evidence，至少保存position、supporting line、scope及ordered contributor identities。

既有`CornerBraceBodyRelationshipAssessment`的singular `waler_source_handles`／`waler_subject`只有在position group恰有一個contributor時才可表示exact Waler target。多contributors時不得挑第一筆或合成不存在的source identity。可採的最小方案是為runtime assessment增加optional typed contact evidence並讓singular target fields保持明確non-unique狀態；該欄位不得進Project／Review persistence。實作前consumer ledger必須逐一確認：

- `corner_brace_repair.py`：manual target仍要求exact target；位置群不得自動產生repair winner。
- `waler_split.py`／`waler_split_relations.py`：需要單一Waler child的mutation遇到multi-contributor group時保守阻擋，不得用representative contributor。
- diagnostics／presentation：列出group及contributors，不重算grouping。
- runtime result comparison／debug：可觀察contact evidence，但不能把它當saved authority。

若現有consumer無法在不新增persistent schema的前提下區分「位置已唯一、member target非唯一」，Apply必須停止並回報具體consumer。不得為趕進度把第一筆contributor寫入singular欄位。

### D5：diagnostics與ordering只投影structured evidence

Zero relationship、multiple nearest positions及current-position changed沿用既有blocking code／severity／owner政策；訊息可補充position count、每個position的contributors及距離，但不能用message文字作後續判定。

同一position的contributors不得顯示成多組relationships；真正不同位置或不同Strut identities仍完整列出。Ordering依Body physical order、contact station、canonical geometry、scope與durable identities決定。反向line、來源遍歷或contributors順序改變不得改stop reason／owner／handles排序。

### D6：相容性與persistence邊界

本change沿用fresh recognition重建runtime evidence，不新增Project／Review schema、migration、persistent cache或cross-operation identity。舊`CornerBraceBodyRelationshipAssessment`與manual payload保持可讀；沒有新contact evidence的舊資料不得自行推定多contributors等價。

Automatic result可使用新位置群；manual `reference_template`、`body_relationship_selection`、Waler split、source exclusion／restore及same-fingerprint replay仍按各自exact target／current facts契約驗證。位置群只證明automatic contact geometry，不能授予人工authority或把protected／pending／excluded轉為active。

完成實作後，`docs/ARCHITECTURE.md`的CornerBrace兩階段流程應更新為「finite contact position group + same-position revalidation」。`docs/DOMAIN.md`、`docs/SOLVER.md`與`docs/WORKFLOW.md`沒有新的材料、求解或transaction truth，不需為本change改寫。

### D7：驗證順序與效能邊界

驗證分四層，correctness先於效能：

1. **Pure contact grouping**：單線、反向、`[0,5000]`／`[2000,7000]` partial overlap、同點不同方向、有限範圍未覆蓋、scope缺失／不同、contributors permutation及tolerance邊界。
2. **Nearest selection**：雙圍令近／遠、等距tie、same-source different-subject、different-source same-position、不同Strut identities、600 mm extension邊界。
3. **Admission→Formalization**：同位置contributor替換可通過；位置消失、新並列、另一位置更近、authority／elevation transition皆unresolved且不改配；Body、Terminal、Ownership不變。
4. **Fixture regression**：Y05第三層60支H300逐筆由既有admitted Body形成formal relationship；比較Body signature、rails、centerline、width、visible lengths、Terminal、Ownership、Waler position、Strut identity、diagnostics及formal數。其餘roots不得因本change改Body／Ownership，H350已知問題不在本change宣稱修復。

效能只量新增grouping／selection及完整recognition wall time。演算法只處理已進入每個Body probe的active Waler contacts，預期成本為既有contact數的小集合排序／分組；不得新增全圖overlap scan、persistent cache或以60支結果宣稱全檔固定加速。

### D8：在current facts完整後原子啟用root

Importer 的role traversal會在CornerBrace早期階段先看到幾何，但當時Waler／Strut current active facts、source exclusion／restore及member elevation尚未全部定案。早期階段因此只可建立`_CornerBraceDeferredRootBundle`、physical supports、raw／structured Bodies與完整來源索引；這些資料不是可發布的Ownership或formal結果。

`_resolve_waler_contact_geometry()`取得完整`staged` roles後，operation對每個canonical root依固定順序執行：

1. 以current Waler／Strut facts量測每個provisional Body的admission。
2. 從同一份canonical geometry建立只含admitted Bodies的Ownership computation；未admitted Bodies仍留在raw source graph，不得作為host／competitor。
3. 以新的Ownership結果投影retained candidates及每筆stopped evidence，保留原subject、elevation、source handles與deterministic ordering。
4. Formalization只驗證該次admission選定的contact position，並原子替換該root的早期provisional projection。

這個late activation必須重用既有`_canonical_finite_ownership`與candidate projection contract，不複製Terminal／Contour／Ownership工程規則。不得把完整`staged` roles提前傳進early traversal，因為實測已證明該時點的elevation／scope仍可能不完整，會讓合法formal CornerBrace在elevation更新後消失。

被拒絕的替代方案是保留早期all-body Ownership、晚期只附加admission annotations。該做法讓已停止Body改變Ownership winner，直接違反既有兩階段contract。另一個替代方案是在early traversal傳入當下`candidates_by_role`；它會把中途狀態誤當current facts，也不採用。

## Architecture Alignment

本change沿用既有Architecture，不修改layer dependency direction：

- `dxf_import/corner_brace_recognition.py`擁有pure finite contact grouping、nearest selection、relationship量測及immutable admission evidence。
- `dxf_import/corner_brace_activation.py`只把current active Waler candidate的finite line、durable subject與既有scope context交給pure recognizer，不自行分組或選winner。
- `dxf_import/recognition.py`以同一resolver revalidate saved admission position並建立formal candidate；不複製geometry policy。
- `dxf_import/models.py`只有在consumer ledger證明需要時承載runtime typed projection；不取得recognition計算責任，也不新增persistence authority。
- Repair、Waler split、diagnostics及Presentation只消費structured evidence，manual mutation仍由原workflow／transaction擁有。

依賴方向維持`DXF workflow/coordinator → recognition pure operations → models/geometry`。沒有Domain→Infrastructure、Algorithms→UI或Presentation工程計算。

## Risks / Trade-offs

- **[Risk] tolerance grouping形成chain merge** → 使用deterministic complete-span／all-members predicate，測A≈B、B≈C、A≉C邊界，不以connected component擴張容差。
- **[Risk] 最近距離選錯Body端** → 由Waler／Strut contact station順序決定Waler側，再以selected supports的actual observed endpoint量測；正反向Body與line都做對稱測試。
- **[Risk] runtime assessment singular欄位被舊consumer誤當target** → 先完成consumer ledger；multi-contributor時不填假target，mutation consumer保守阻擋。
- **[Risk] Formalization重跑resolver形成第二份winner** → 共用同一pure helper並要求current結果等價saved position；不同即unresolved，不採用新winner。
- **[Risk] 同位置跨authority誤合併** → scope discriminator是group必要條件；缺值保守分開，protected／pending／excluded無automatic authority。
- **[Risk] Y05 60支修復但其他diagnostics改序** → focused permutation tests及逐root diagnostics全文／owner／handles／ordering comparison。
- **[Risk] late activation遺失人工subject、高程或diagnostic owner** → Deferred bundle保存原identity；focused workflow tests逐欄比較source exclusion／restore、elevation與disk pause／resume。
- **[Risk] 重算Ownership增加成本** → early phase不再發布all-body Ownership，late phase每root只計算一次admitted-only Ownership；以stage instrumentation驗證，不新增cache。

## Rejected Alternatives

- **只保存`WalerSubjectKey`**：可修正目前雙圍令source-handle回查，但會把同位置多線再次當多解，未完整實現已確認產品規則。
- **Formalization重新找目前最近Waler**：可能在Admission後改配另一位置，形成兩份relationship truth。
- **依double-Waler slot選近側**：slot不是CornerBrace端部距離，無法處理旋轉、一般重疊線或非雙圍令。
- **按source handles或root合併**：會把共享來源的近／遠側真實雙圍令誤合併。
- **全域合併重疊Walers**：超出CornerBrace scope，會改Waler member identity、人工target與其他relationship。
- **選第一個contributor作formal target**：輸入順序依賴且對manual／split consumer宣稱不存在的唯一性。

## Migration Plan

1. 建立private contributor／position evidence與pure grouping tests，尚不切production Formalization。
2. 接上Admission的nearest-position normalization，保留shadow comparison並驗證Body／hard-gate量測不變。
3. 將Formalization改為同一resolver revalidation；任何current position差異保守unresolved。
4. 在current facts完整後原子執行admission、admitted-only Ownership、candidate projection與Formalization；驗證停止Body不參與Ownership且原subject／elevation不變。
5. 完成assessment／diagnostics／repair／Waler split consumer ledger及focused tests後，才允許multi-contributor formal結果。
6. 重跑Y05 H300 60支及CornerBrace、double-Waler、Waler split／repair focused regression。
7. 更新`docs/ARCHITECTURE.md`長期truth並執行OpenSpec verification。

Rollback以Formalization route切換為界：若consumer或fixture驗證失敗，恢復舊source-identity relationship route及原diagnostics；不修改saved payload、DXF、golden或corpus。

## Open Questions

無。若D4 consumer ledger證明某正式downstream contract只能接受永久單一Waler ID，這是proposal已列出的停止條件，不在implementation中以任選contributor或schema擴張解決。
