# Design：Waler／Strut／Brace 共用 CAD 來源工程線修補

## 閱讀導航

- **P0 現在必讀（4 項）**：D1「一個共用 transaction」、D2「exact source 與 occupancy」、D3「最小建立基線」、D4「共用完整重算」。
- **P1 實作前閱讀**：D5「成功採用與工程完成分離」、D6「canonical persistence」、D7「exclusion／recovery」、D8「共用 CAD request／UI」及 Migration Plan。
- **P2 需要時再讀**：修改 Brace 端點時讀 D3／D4 與 `openspec/specs/brace-axis-waler-extension/spec.md`；修改保存時讀 D6／D7；修改 Dialog／LISP 時讀 D8。
- **可以先跳過**：Solver、Project conversion、材料最佳化、CornerBrace 專用 repair與其他自動recognition演算法；本change不修改其規則。

## 方案摘要

```text
ReviewItem
  -> common target(role + exact source + revision + fingerprint)
  -> common occupancy(update | create | reject)
  -> one source-bound CAD request
  -> staged role policy applies WCS line
  -> one full rebuild
  -> current diagnostics + ReviewItems + confirmations
  -> guarded atomic commit
  -> canonical source decision for save/replay
```

本設計把四個狀態分開：Review member已建立、manual engineering line已採用、formal connection已成立、import-ready。CAD線足以建立／更新一支Review member；elevation、width、material、terminal、connection與association由採用後重算與validation決定。來源原始幾何只提供role、exact identity與provenance，不再限制source-create的entity type。

這些名稱沿用現有模型語意：Review member是`DXFImportResult.walers／struts／braces`中的member；Brace formal connection沿用`has_formal_connection`；import-ready沿用`DXFImportResult.can_import`。本change不新增平行的`formal／provisional／unresolved`產品狀態欄位。

## 決策對照

| Decision | 解決的需求 | 對應實作群組 |
|---|---|---|
| D1 共用 transaction | 三角色同一入口、沒有平行路徑 | 共用contract、workflow transaction |
| D2 exact source／occupancy | 一來源一構件、衝突拒絕 | target／occupancy |
| D3 最小建立基線／role policy | failed source也能由CAD線建立 | Strut／Brace／Waler staged factory |
| D4 共用完整重算與diagnostic producer ledger | 採用後重新計算所有相關連接，且只移除可證明已被取代的舊錯誤 | rebuild extraction／diagnostic ownership |
| D5 adoption成功與工程完成分離 | 新錯誤保留構件、阻止匯入 | validation／Review state |
| D6 canonical persistence | 三角色同一保存語意、版本不升級 | model／parser／capture／replay |
| D7 exclusion／recovery | 復原後走同一replay、無hidden member | exclusion／resume／relink |
| D8 共用request／UI | 同一入口、先復原才能指定 | CAD bridge／Dialog |

## Context

參見 [proposal.md](proposal.md) 的 Why 與現況／目標。與本設計直接相關的現況是：

1. `add-cad-waler-source-repair` 已提供source-bound request、Waler target／occupancy、staged plan、atomic commit與missing-member replay。
2. 既有 `apply_candidate_change()` 已能在Strut／Brace工程線修改後重建connections、double support、associations、CornerBrace attachment、duplicates與diagnostics。
3. ReviewItem對unresolved source保留role與canonical source handles；Block Strut／Brace以root INSERT handle作exact source，多handle來源以完整handle set作identity。
4. source catalogue只包含成功候選，且同一Strut source可能有多筆不同geometry；它不能作source-create必要authority。
5. `SourceManualOverride`可保存generic WCS endpoints，但目前只有Waler legacy flag能表示「即使沒有automatic member也要source-create」。

本change以既有Waler與member-edit行為為基線，整理成一條共用路徑，不新增角色專用transaction。

## Goals / Non-Goals

**Goals:**

- 讓Waler／Strut／Brace從同一Review入口以exact source指定CAD工程線。
- 支援唯一existing member update與零owner source-create。
- 允許source-created Review member帶著current blocking errors留在Review並繼續修改。
- 讓existing update與source-create共用同一full-rebuild與atomic commit contract。
- 保存一個與formal connection分離的canonical adoption intent。

**Non-Goals:**

- 改寫automatic recognition或讓failed Block自動產生可靠centerline／width。
- 從source geometry、layer、CAD Z、鄰近Waler或catalogue row推測缺少的工程資料。
- 修改Brace連接邊界、Waler contact工程規則、Solver或Project conversion。
- 為各角色建立獨立的request、plan、commit、save或restore流程。

## Architecture Alignment

| Layer | 責任 | 不得承擔 |
|---|---|---|
| Presentation／Dialog | 顯示role、啟動request、預覽draft、要求明確採用、刷新mutation | 判斷create／update、推導baseline、重算connection |
| CAD infrastructure | 傳遞role、request identity與一條WCS線 | 讀Review state或決定member |
| DXF workflow | target、occupancy、plan、commit、revision／fingerprint guard、state adoption | 複製幾何工程規則 |
| DXF repair policy／geometry | staged member、role-specific line semantics、full rebuild helpers | UI、Project、Solver orchestration |
| Persistence／recovery | normalize、capture、serialize、replay、recovery classification | 保存derived connection或member ID作authority |

## Single Sources of Truth

| State／contract | Authority | 不是authority |
|---|---|---|
| Repair target | role＋canonical exact handles＋fingerprint＋base revision | display ID、layer、任一單handle相交 |
| Source occupancy | current active members、manual subjects、pending decisions、exclusions、split／double state | source catalogue row數量、UI選項 |
| Adopted engineering line | canonical manual decision＋WCS endpoints | live formal status、diagnostic、old member ID |
| Member geometry | current staged／live rebuilt member | original source geometry、old connection |
| Import readiness | current validation與Review completion | adoption成功本身 |
| Display ID | current result配置 | durable subject identity |

## Decisions

### D1：一個共用 repair transaction

建立共用immutable target與plan，例如：

```python
plan_source_engineering_line_repair(target, world_start, world_end, *, request_adoption_id)
commit_source_engineering_line_repair(plan, *, request_adoption_id)
```

Target包含role、canonical exact handles、existing member reference（只在update）、source fingerprint、base revision、occupancy signature與request identity。Plan包含WCS line、staged world/result、current problems、ReviewItems、confirmations、CandidatePointStore及完整projection signature。

Plan不得修改live workflow。Commit重新解析current target／occupancy並重跑或驗證staged projection；任何revision、fingerprint、exact source、occupancy、request adoption或projection不一致都拒絕。Adoption只做已準備好的state swap；unexpected failure以snapshot rollback。

既有Waler專用API應遷移或成為立即委派共用API的薄wrapper。不得新增`plan_strut_source_repair`、`plan_brace_source_repair`或角色專用restore entry。

**選擇理由**：stale guard、rollback、diagnostic replacement與persistence只有一份。

### D2：exact source集合全等與三態occupancy

Canonical source identity為`role + sorted unique uppercase full handle set`。Occupancy resolver掃描：

- Waler／Strut／Brace active members；
- Waler split／Double Waler child與其他durable child subject；
- active／pending manual decisions；
- excluded sources；
- repair draft所綁定的current target。

輸出只有：

- `update(member)`：唯一同role且handle set全等的existing member；
- `create`：零active owner且沒有manual／excluded／partial conflict；
- `reject`：多owner、跨role、部分handle overlap、excluded、ambiguous child subject或其他占用。

Source catalogue與SourceGeometry可補充provenance，但不算active owner，也不得用row順序選winner。既有Double Waler的一source多child是明確conflict，不得source-create第三支；有明確child member target的既有Waler修補仍由update處理。

### D3：最小建立基線與role policy

Source-create的最小基線只有：

- role是`waler|strut|brace`；
- canonical exact source handles非空；
- current source fingerprint／revision有效；
- occupancy是`create`；
- CAD WCS線finite、非零長度並通過既有最小長度檢查；
- 可取得的source layer／entity types只作provenance，可為空或多種類型。

下列資料不是建立前置條件：source catalogue member、source geometry順序、Block transform、world Z、elevation record、width、material、terminal evidence、Waler winner、formal connection或association。

Role policy只負責建立／更新staged member並解讀CAD線：

- **Waler**：CAD線是manual contact face；width state為unknown、material可空，後續沿用既有contact finalization。
- **Strut**：CAD線是manual center axis；不沿用failed recognition的width／terminal result；material沒有獨立可靠證據時留空。terminal、connections與associations交給D4。
- **Brace**：CAD線是manual center axis；初始不預填`FromWaler`／`ToWaler`或formal verdict，source width為unknown。D4可將它重建為formal或unresolved。

原始LINE、INSERT、nested INSERT、MLINE、HATCH、polyline或多handle來源均使用同一規則；entity type不構成allowlist或reject原因。CAD線取代其幾何辨識authority，原始來源仍保留provenance與排除／恢復identity。

Member ID由staged current result按既有W／S／B配置規則產生，不提前消耗live ID，也不持久化為authority。resume／relink可重新配置display ID，所有derived relations用重建後ID。

**拒絕方案**：要求source catalogue、唯一elevation或可靠width先存在。它會排除真正需要修補的failed Block（例如Y29 source `642`），並把derived completion facts錯當creation facts。

### D4：一個完整重算pipeline

抽出workflow-internal staged full-rebuild operation，existing member CAD edit與source repair都使用。固定順序為：

1. 套用manual WCS geometry，清除target舊selected endpoints與derived connection fields；
2. 依role重建Waler contact face或Strut／Brace terminal evidence；
3. 以全體current Walers重建所有Strut／Brace member-level connection verdict，包含新鄰居發現；
4. 重建double-support candidates與既有合法decision projection；
5. 重建Column／Beam associations與CornerBrace attachment；
6. 重建duplicate與current validation diagnostics；
7. 套用coordinate system，重建ProblemRecords、ReviewItems、confirmations與CandidatePointStore；
8. 計算`can_import`與mutation effects。

Role-specific policy只能提供input與terminal/contact facts，不得自行複製downstream rebuild。Existing update與source-create在stage member完成後必須進同一operation。

Diagnostic replacement先建立producer／consumer ledger，再依ledger執行。現有`ValidationMessage`只有`code`、`role`、`source_handles`與`member_ids`，沒有通用`producer`欄位，因此不得假設所有code都能安全歸因。Ledger對每一個準備移除的code family至少記錄：實際producer、role、exact-source ownership規則、issue category、是否由manual geometry取代，以及full rebuild後由哪個consumer重產current結果。

Ledger分類如下：

| Issue family | 採用manual line後的處理 | 必要證據 |
|---|---|---|
| centerline／outline／whole-extent／body-width recognition | 只有證明為同role＋exact source且幾何authority已被manual line取代時移除 | 唯一producer code family＋完整owner handles；若同code有多producer，需補operation-local structured origin |
| loose／provisional source recognition | 只有證明該issue描述被採用線取代的同一source subject時移除 | producer＋role＋exact source＋child subject無歧義 |
| elevation／material | 保留或依current facts重產 | current validation，不屬replacement scope |
| terminal／connection | 由full rebuild重產 | current role policy、terminal evidence與elevation eligibility |
| duplicate／association／CornerBrace attachment | 由full rebuild重產 | current members與current relations |

不得以diagnostic message、文字關鍵字、code前綴、display ID、任一handle相交或source-wide filter代替structured ownership。若任一預計移除的issue無法由現有欄位與唯一producer family證明，實作必須先補足operation-local structured origin；若仍無法證明，Stop Gate B失敗並停止Apply。留下舊issue雖然較保守，也不能用來宣稱本change已完成。

高程會影響terminal／connection是否可可靠判定。若member缺少必要高程或高程仍requires-review，full rebuild SHALL沿用既有`ELEVATION_RELATION_REQUIRES_REVIEW`作主要blocker，且不得同時把尚未評估的狀態輸出成確定的`STRUT_NOT_CONNECTED`、`BRACE_NOT_CONNECTED`或等價零連接結論。高程完成後再由同一full rebuild產生missing、ambiguous或formal connection結果；不新增新的產品狀態。

### D5：採用成功與工程完成分離

成功採用的條件是target、occupancy、CAD線、staged rebuild與commit integrity有效；`can_import`不必為true。Commit後：

- source-created／updated member立即存在於目前Waler／Strut／Brace Review collection；
- canonical adoption intent與manual WCS線保留；
- current blocking diagnostics顯示在該Review member／source；
- 使用者可修改高程、材料、其他Review資料或再次從同一入口指定CAD線；
- `can_import == false`時只阻止完成匯入，不撤銷member或人工線。

Brace的adoption intent與formal connection完全分離。任一端missing／ambiguous、同一Waler、超過延伸限制或contact未完成時，Brace仍保留manual axis與Review member，但`FromWaler`／`ToWaler`依current verdict保持空白或unresolved，並顯示blocking error。

`can_import == false`時，現有`DXFImportResult.to_project_rows()`邊界必須繼續拒絕轉換；Project adapter與Solver input不得看見這支不完整member。這是現有completion boundary的驗收，不新增另一套Project／Solver filter。

### D6：一個canonical persistence intent，版本維持不變

在`SourceManualOverride`加入共用optional boolean，例如`source_engineering_line_adopted`。合法decision由以下資料構成：

```text
role
canonical exact source handles
source_engineering_line_adopted = true
geometry_selection_source
world_start / world_end (WCS)
```

Capture從durable manual decision provenance讀取，不得從live formal connection、`selection_source`、diagnostic或display ID反推。

Hydrate normalization：

1. canonical欄位必須是strict boolean；true還必須有合法role、source與WCS endpoints；
2. canonical缺少且role是Waler、legacy `waler_engineering_line_formalized == true`時，轉為canonical intent；
3. canonical與legacy同值時只產生一筆decision；衝突時row無效，不選winner；
4. legacy flag出現在非Waler、型別錯誤或缺endpoint時不產生authority；
5. 沒有canonical intent的既有generic manual geometry維持existing-member replay，不自動升級成source-create。

Writer只寫canonical intent；Project schema維持6、Review state version維持2。這是既有optional manual-override row的backward-read擴充：新版本必須讀舊資料；不承諾舊版本無損保存新decision。正式Project rows與Project adapter不改。

### D7：resume、relink、exclusion與recovery共用replay

Same-fingerprint resume、EXACT_MATCH relink與source restore都呼叫同一canonical replay entry：

```text
decision
  -> resolve current role + exact source
  -> resolve occupancy
  -> stage update/create by role policy
  -> full rebuild
  -> current diagnostics
  -> atomic adoption
```

Replay不要求automatic recognition先建立member，也不保存／恢復old member ID、old connection、old diagnostic或factory snapshot。

Source exclusion plan先capture decision，再從staged active source set移除該source的decision、member與downstream effects，然後以剩餘來源完整重建。Override可附在exclusion record供restore使用。Excluded source必須先由使用者按「復原」解除exclusion，才可再次指定；runtime request／draft在exclude、restore、role change或target rebuild時全部revoke。

Changed-content recovery不自動套用舊線：同role＋exact source存在且可處理時列`requires_review`；source缺失、role改變、occupancy衝突或不可處理時列`disabled`。Display ID相同不能轉移authority。

### D8：共用CAD request envelope與一份Dialog state machine

沿用既有source-bound envelope，role allowlist擴為`waler|strut|brace`，purpose保持同一source engineering-line repair值。Request綁定session、request ID、generation、role、source fingerprint、base revision與exact source signature；CAD端只回傳一條WCS線及request identity。

Dialog保存一份active request與一份draft。Workflow決定update／create／reject；Dialog不顯示「取代既有辨識／由來源建立」選項。使用者第一次按下入口啟動request，CAD事件只形成draft，明確採用才執行plan／commit。

取消、重新指定、target改變、Review rebuild、source exclude／restore、role change、workflow close或commit success都經同一revoke function。舊generation或stale event永遠不能復活。

## Stop Gates

### Stop Gate A：Target、occupancy與Review member建立

完成D2、D3與canonical model／strict hydrate後，必須先用無Dialog tests證明：

- Waler／Strut／Brace的role＋exact source形成排序無關的stable target，多handle不拆分；
- zero owner=`create`、唯一同role exact owner=`update`；multi-owner、cross-role、partial overlap、excluded與ambiguous child subject=`reject`；
- LINE、INSERT、nested INSERT、MLINE、HATCH、polyline與多handle來源不因entity type被拒絕；
- missing elevation／width／material不阻止建立Review member，也不從source geometry、layer、CAD Z、鄰近Waler或catalogue row補猜；
- staged ID不污染live allocator；Double Waler不建立第三支；CornerBrace不進共用入口；
- 帶blocker的Review member可存在，但`can_import == false`，`to_project_rows()`拒絕，因此不會進Project／Solver。

Gate A失敗時不得進入full-rebuild抽取或UI工作。

### Stop Gate B：Full rebuild、diagnostic ownership與Review邊界

完成D4、D5後，必須先證明：

- existing Waler／Strut／Brace edit在抽取前後逐欄等價；source-create與等價existing update走同一full rebuild；
- 新member可發現repair前不存在的新鄰居；role policy只提供contact／terminal input，不形成第二套transaction；
- CandidatePointStore、associations、double support、CornerBrace attachment、duplicates、diagnostics、ReviewItems與confirmations都由current state重建；
- producer ledger覆蓋所有準備移除的diagnostics；同role＋exact source舊geometry issue才移除，不同role、其他source及current blockers不受影響，stale producer不會使已取代issue復活；
- elevation不足時以`ELEVATION_RELATION_REQUIRES_REVIEW`阻擋，不誤報確定零連接；設定高程後才產生current connection verdict；
- current blockers可隨成功commit保留，`can_import == false`阻止Review completion與Project rows；
- plan／commit late failure完整rollback；existing edit與source repair具相同stale guard與prepared-state比較強度。

Gate B失敗時不得接persistence replay或UI。

### Stop Gate C：Canonical persistence完整往返

完成capture／replay／recovery／exclusion後，必須在接Dialog前驗證：

```text
create／update -> commit -> capture -> serialize -> hydrate
-> replay -> full rebuild -> current diagnostics
```

矩陣覆蓋Waler、Strut、formal-connection Brace、unresolved Brace、legacy Waler、same-fingerprint Resume、EXACT_MATCH Relink、changed-content、exclusion／restore、display ID重排與failure零副作用。並證明canonical intent strict parsing、canonical／legacy衝突不選winner、unresolved Brace intent不遺失、generic manual geometry不升格、runtime request／draft／generation不持久化、Project schema 6與Review state version 2維持、新版本可讀舊資料，以及已接受舊版本可能丟失新optional欄位的限制。

Gate C失敗時不得接CAD bridge／Dialog入口。

## Data Flow and Contracts

### Target signature

```text
role
canonical_source_handles
source_fingerprint
base_revision
occupancy_mode              # update | create
existing_member_reference   # update only; not durable authority
occupancy_signature
```

### Plan integrity

```text
target signature
request adoption identity
world_start / world_end
canonical decision
staged world/result
current problems/review items/confirmations
candidate point store
projection signature
```

### Mutation result

沿用`ReviewMutation`，回報changed source／members、issues added／removed、invalidated confirmations、candidate point變更、selection／hit-index invalidation與`can_import`變化。Dialog只消費mutation刷新read model。

## Backward Compatibility and Persistence Impact

- 舊合法Waler `waler_engineering_line_formalized`：新版本hydrate成canonical intent，只replay一次。
- 既有沒有canonical intent的generic manual geometry：仍只更新existing member，不升級成missing-member source-create。
- 新Waler／Strut／Bracedecision：same-fingerprint與EXACT_MATCH可依current source重建，display ID可變。
- Changed-content：不自動套用，分類requires-review／disabled。
- Project schema 6、Review state version 2不變；舊版forward preservation不在scope。

## Risks / Trade-offs

- **[Risk] 帶blocking error的Review member影響既有假設** → 先以tests固定collection、ReviewItem、completion與Project conversion boundary；`to_project_rows()`必須在`can_import == false`時拒絕；若現有contract硬性禁止，停止Apply回到Spec。
- **[Risk] source kind不限會把不完整provenance當成幾何** → factory只使用role＋exact handles＋CAD線；source geometry永不提供repair axis／width／elevation。
- **[Risk] recognition diagnostics清除過寬** → 先完成producer ledger；現有欄位不足時補operation-local structured origin，仍無法證明即停止Apply；current engineering diagnostics全部重算。
- **[Risk] 共用rebuild抽取造成existing edit regression** → 抽取前加入characterization tests，抽取後逐欄比較；不等價即rollback。
- **[Risk] optional欄位被舊版丟失** → 已接受不支援舊版開啟／保存新版專案；新版本對舊資料backward-readable。
- **[Risk] display ID改變影響derived references** → 不保存ID作authority，所有connection／association／confirmation以current rebuilt members重建。
- **[Risk] Waler baseline既有行為退化** → 先固定既有可修補Waler的contact-face、正式化、重建、保存、replay與error replacement結果，再驗證非LINE來源的新增source-create eligibility；automatic Waler recognition不擴張。

## Migration Plan

1. 加入共用target／occupancy、canonical intent model／strict parser與legacy Waler normalization；writer暫不切換。
2. 加入三角色最小baseline與staged role factory，完成Stop Gate A；驗證所有source entity types、missing elevation／width／material仍可建立Review member。
3. 為existing Waler／Strut／Brace edits加入characterization，建立diagnostic producer ledger，抽出full-rebuild operation並完成Stop Gate B。
4. 切換capture／writer至canonical intent，完成resume／EXACT_MATCH／changed-content／exclusion／restore，通過Stop Gate C。
5. 將source repair與existing edit接到同一plan／rebuild／commit；加入Y29 `642`、高程dependent diagnostic與blocking-success案例。
6. Gate A／B／C全部通過後才泛化CAD request／Dialog state machine，移除Waler專用主要入口與任何create／replace UI分支。
7. 更新`docs/WORKFLOW.md`，執行完整regression、strict validation與OpenSpec implementation verification；只宣告Apply完成，不自動sync main specs或archive。

任一步驟若需要預設elevation／width／material、限制source entity type、新增角色專用transaction，或以文字／source-wide filter刪除diagnostic才能前進，停止Apply並回到OpenSpec。任何未解Stop Gate、consumer、persistence或scope差異都使change維持未完成。Rollback未發布實作只需還原code；planning artifacts保留本次已確認行為。

## Open Questions

無。產品行為、source kind、incomplete member、版本相容與member identity均已確認。
