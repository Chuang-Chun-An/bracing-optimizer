# CornerBrace 可見本體長度准入技術設計

## 閱讀導航

| 優先 | 實作者需要理解的Decision | 何時閱讀 |
| --- | --- | --- |
| P0 現在必讀 | D1兩階段recognition、D2唯一有限關係、D3visible union | 開始修改recognition前 |
| P0 現在必讀 | D4Body角色與raw source分離、D5唯一Body後正式化 | 修改Ownership或Importer前 |
| P1 實作前閱讀 | D6structured stop evidence與diagnostics／repair | 修改models、validation、repair、dialog前 |
| P1 實作前閱讀 | D7backward compatibility、D8驗證與效能gate | 修改decode／replay或準備驗收前 |
| P2 需要時再讀 | Risks、Migration及rejected alternatives | 發現快照差異、舊payload或效能不符時；可先跳過Solver、Project schema及其他構件模組 |

## 方案摘要

目前CornerBrace在root內立即建立Bodies並執行完整Ownership，等所有roles建立後才找Waler／Strut關係。本設計把CornerBrace拆成兩個內部phase：第一階段只產生raw source bundle與provisional Bodies；第二階段在Waler／Strut正式候選已可讀時，先做有限關係與visible-length admission，再只把survivors交給既有Ownership。

```text
physical supports → RailTracks → provisional Bodies → width
                                              ↓
                         finite relationship probe (0 / 1 / many)
                                              ↓ exactly 1
                         extension + slenderness + visible union
                                              ↓ pass
                Terminal / Contour / Ownership → unique Body
                                              ↓
                              formal CornerBrace + connection
```

`BodyGeometryEvidence`仍是幾何truth；admission是一次operation的判定truth。被停止Body失去Body／host／competitor角色，但它的raw lines仍留在source graph。

## 決策對照

| Decision | 解決的契約 | 對應tasks |
| --- | --- | --- |
| D1 兩階段recognition | occluded-rail「完整候選…」 | Stage B、C |
| D2 唯一有限關係先於Ownership | occluded-rail「無唯一合法解…」 | Stage B、D |
| D3 exact visible union與嚴格門檻 | occluded-rail「可見本體長度…」、visible-support R3／R9 | Stage A、B |
| D4 Body eligibility與raw source分離 | ownership「既有端板…」、visible-support R9 | Stage C |
| D5 formalization不再依complete／occluded | occluded-rail「第二份truth」 | Stage D |
| D6 typed stop evidence供diagnostics／repair | repair與presentation新增Requirements | Stage E |
| D7舊result／repair只讀相容 | repair replay scenarios | Stage E、F |
| D8correctness先於performance | proposal驗收與全部delta scenarios | Stage F、G |

## Context

動機與產品規則見[proposal.md](proposal.md)。目前`_corner_brace_candidates_from_group`在只有root geometry時就呼叫完整end-plate ownership；Waler／Strut contacts則到`_refine_corner_brace_axis_intersections`才建立，而且只評估Ownership已選為unique的Body。`assess_corner_brace_relationship`同時執行coverage、gap enumeration、occluder search、extension與classification；Importer又以`complete／occluded`classification挑正式assessment。新契約因此不能以單一predicate取代，必須調整phase ownership。

現有`CornerBraceBodyGeometryEvidence`已保存selected tracks、midline、separation、canonical direction、fragments與source intervals；現有relationship assessment已保存finite identities／intersections、expected span、slenderness、coverage、extensions及rejection reasons。設計優先重用這些boundary，不建立全域SourceTable、不改Solver或Project schema。

規劃期read-only量測顯示新probe成本遠低於Ownership，但量測fixture為513 structured Bodies，既有attribution為511 structured candidates；兩者只能支持設計方向，不能作implementation驗收數字。

## Goals / Non-Goals

**Goals:**

- 在Contour／Ownership前排除零關係、多關係、extension／slenderness或visible-length不合格Body。
- 保持physical Body geometry、raw provenance、Terminal／Ownership政策及人工authority只有一份truth。
- 讓Review與repair直接消費typed stop evidence，顯示可核對量測而不重算工程規則。
- 保持舊result及repair payload可讀；任何舊manual winner不得繞過current新gate。
- 以focused boundaries、Y05／Y29反事實與正常full-pipeline timing證明correctness及淨收益。

**Non-Goals:**

- 不重設RailTrack、Body、Ownership或repair的整體資料模型。
- 不辨識遮擋矩形、不分類gap原因、不新增occluder類型。
- 不消除所有legacy CornerBrace fallback；沒有structured provisional Body的route維持原行為。
- 不新增persistent／cross-operation cache、Project／Review schema migration或golden自動更新。

## Decisions

### D1：以deferred root bundle建立兩階段CornerBrace recognition

第一階段沿用現有source row、physical-support、RailTrack及Body builder，但不呼叫Ownership，也不建立正式`_Candidate`結果。它回傳private、operation-owned的root bundle，至少包含root／scope identity、完整raw source segments、全部provisional Bodies、external source context與deterministic order。

當Waler／Strut candidates已完成目前階段的finite engineering lines後，coordinator對每個bundle執行admission，再把survivor Bodies與原完整raw sources送入既有Ownership，最後沿既有candidate projection進入後續流程。Bundle只活在一次recognition call，不進serializer、cache或long-term workflow state；例外離開不得留下可重用狀態。

選擇這個方案是因為現有per-root函式當下沒有Waler／Strut authority；若在函式內猜測外部構件，會複製member recognition並形成第二份truth。另一方案是在現有late refinement才篩除，雖改動小，卻已支付Contour／Ownership成本，無法達成主要目標。

### D2：關係probe只使用現有finite member truth，先判0／1／many

Probe重用現有midline與finite-segment intersection primitives，對current active Waler／Strut engineering lines建立contacts。Plausible corridor沿用既有語意：以Body實際finite extent為基準，各端向外最多`600.0 mm`；identity key包含normalized source identities與實際finite intersections，不合併幾何重合但source不同的構件。

Probe順序固定為：width已由Body builder通過 → finite contacts與每端extension → distinct relationship count。零組或多組立即停止，不計算Terminal／Contour／Ownership，也不以距離、length或order排名。恰好一組才計算`D`、slenderness與visible union。這個順序符合「關係不唯一就等待修補」並避免為多組假設做後續工程判定。

### D3：visible union只計physical intervals，嚴格比較

`D`使用唯一Waler／Strut finite intersections投影至Body canonical direction後的絕對station差。每側visible length使用selected physical support的實際finite intervals裁切至Waler–Strut span，排序後只合併overlap／exact adjacency；gap兩側分別貢獻，gap本身永遠是零。不得使用RailTrack的`<=50 mm` seam補長，也不因terminal區域另扣numerator。

Threshold以binary64正常運算取得`0.5 * (D - 600.0)`，verdict為`max(left, right) > threshold`。等號失敗；不另加epsilon。`D / separation >=3`且separation`>250 mm`保證正式候選的`D`大於`600 mm`，不需為負threshold新增產品例外。公式的`600.0`用具名recognition policy constant，與per-end extension limit分開命名、分開測試，即使目前數值相同也不得共用語意。

拒絕以bounding box或最長fragment近似visible length，因為會重複計overlap或遺失gap兩側合法interval；也拒絕先裁掉兩端300 mm再量visible length，因使用者已決定端部實際線段照常提供證據。

### D4：前段只移除Body角色，raw source graph保持完整

Admission輸出兩個集合：admitted Body identities與stopped Body evidence。Ownership收到完整root raw sources與admitted Bodies；graph V／E、contours及terminal source lookup仍可看見所有原始線。Stopped Body不得出現在body representatives、host／subsidiary、body-to-body competitor或anchoring Body迴圈中。

這個分離避免兩種錯誤：若整筆刪raw lines，可能使survivor的terminal／outline／ownership改變；若只標記Body但仍送進Ownership，則沒有節省且失敗假設仍可能改變winner。Ownership本身的polygon、junction、continuation、component及winner規則不改。

### D5：formalization使用admitted relationship，不再依classification配對

通過admission的Body保存其唯一relationship identity及measurements；Ownership後若唯一保留Body仍是同一physical identity，formalization直接以該Body對應的唯一admitted finite relationship建立axis與connection。Current active Waler／Strut identities在採用前必須仍一致；不一致即重新probe或停止，不可沿用stale record。

Importer不再以`assessment.classification == candidate_kind`搜尋`complete／occluded`assessment。新automatic formal result只讀admission verdict及唯一relationship。舊`CornerBraceBodyRelationshipAssessment`的coverage、gap、occluder及classification fields維持decode相容，但新recognition不以它們決定eligibility；不刪欄位、不遷移saved corpus。

### D6：以專用immutable stop evidence連接recognition、diagnostics與repair

新增小型private immutable admission／stop record，不放進`BodyGeometryEvidence`。Record保存root、Body signature／physical target、selected support IDs、relationship identities／intersections、可選的`D`／slenderness／extensions／visible lengths／threshold、verdict、reason及source handles。零／多關係在未執行visible calculation時，對應量測欄位為明確missing，不填0或NaN。

Record在一次Review result runtime中供diagnostic producer、display projection與repair planner讀取，但排除於Project／DXF Review persistence serializer之外；Pause／Resume與source mutation一律由source重新recognize。若現有result lifecycle無法安全攜帶非持久typed evidence，實作必須停止回報，而不是塞入message、通用display sidecar或新增schema。

Diagnostics由record產生既有或專用CornerBrace blocking code，owner／handles／ordering依physical subject及current root決定。Presentation只格式化record。多關係列出competitors但不選；visible failure顯示`D`、threshold、left／right。Repair只把record當成說明與重新定位證據，不能單靠stop reason創造candidate。

### D7：舊repair payload與legacy route採保守相容

沒有structured provisional Body的legacy fallback維持原geometry與diagnostics；本change不以canonical evidence重建legacy Body。舊serialized relationship assessments及`body_relationship_selection`payload保持decode。

Same-fingerprint replay時，saved relationship-selection只有在current exact subject／physical Body／target identities／adopted line唯一相符，而且current admission只剩該一組relationship並通過visible-length時才可提交。若仍是多關係，保存的manual winner不具有新gate authority，replay轉`needs_review`／candidate-based state。Changed-content recovery、source exclusion／restore、confirmation與preferred ID沿現有安全contract。

### D8：驗收先證明語意，再量測正常pipeline

Focused tests覆蓋strict等號、任一側、gap union、overlap、terminal interval、0／1／many relationships、source identity、600 mm兩種語意、ordering及raw-line retention。Integration依序驗Y05第三層與Y29：60及52支既有formal subjects必須逐一保持physical Body、midline、width、terminal、ownership、formal connection與source identity；原本unresolved仍不得被新gate自動formalize。

Performance使用同process、相同source／code、交錯run order與低干擾stage timing。報告probe、Body survivors、graph V/E、contours、anchoring、body-support、Ownership及full recognition wall time。規劃期`0.136 s`／`0.040 s`及`57.65 s`模型只作comparison reference，不是acceptance threshold；不得以Body減幅直接宣告秒數。

## Architecture Alignment

本change沿用既有Architecture，不修改layer dependency direction。

- `dxf_import/geometry`：只提供pure finite intersection／interval primitives，不知道Review或UI。
- `dxf_import/recognition`：擁有phase orchestration、current member candidates、Body admission與formal candidate建立。
- `dxf_import/corner_brace_recognition`：擁有pure Body probe／visible-union calculation及immutable evidence construction。
- `dxf_import/corner_brace_end_plate_ownership`：只消費admitted Bodies與完整raw source graph；不讀UI或repair選擇。
- `dxf_import/corner_brace_repair`／review workflow：消費structured evidence並擁有explicit Apply transaction；不重算另一套visible gate。
- Presentation：只格式化typed projection，不推導engineering verdict。

Single source of truth分成兩層：physical geometry由`BodyGeometryEvidence`擁有；當次admission由immutable admission record擁有。Formal、diagnostics、repair及display只引用這兩者，避免assessment classification、message文字或UI重算形成drift。

## Risks / Trade-offs

- **[Risk] phase拆分可能改變candidate ordering或root diagnostics** → 保留現有canonical Body sort key；所有survivors與stop records使用physical subject deterministic ordering，逐欄比較owner／handles／順序。
- **[Risk] raw lines保留而Body移除可能仍讓Ownership間接受影響** → focused案例同時比較source graph、contours、terminal anchors及survivor winner，不只比較formal數量。
- **[Risk] runtime-only evidence在Pause／Resume遺失** → Resume必須重新recognize；若某入口無source而只靠saved result，顯示保守fallback並要求review，不新增schema。
- **[Risk]舊complete／occluded consumers仍暗中決定formal或repair** → 搜尋所有classification／coverage／gap consumers，建立consumer ledger並逐一測試；任何未遷移winner consumer阻擋Apply完成。
- **[Risk]多關係提前停止使舊manual workflow不可用** → 保留candidate identities與Waler／source repair入口；舊saved relationship selection僅按D7安全重播。
- **[Risk]性能模型因511／513 snapshot差異失真** → 驗收只採相同revision的新鮮paired full-pipeline measurements，完整揭露樣本。

## Rejected Alternatives

- **在late relationship refinement才套visible gate**：無法避免Contour／Ownership成本。
- **只取最長側或最長Body當winner**：會把證據量變成selection score，破壞真正多解。
- **先裁掉兩端各300 mm再量visible length**：與已確認「端部實際線段照常計入」衝突。
- **保留逐gap occluder作第二層保險**：延續使用者希望移除的複雜度，形成兩套eligibility。
- **刪除失敗Body的所有raw lines**：可能遺失survivor的outline／ownership evidence及provenance。
- **新增persistent admission cache或schema**：不需要且增加stale／migration風險。

## Migration Plan

1. 先加入pure probe、evidence model與synthetic tests，不接production route。
2. 建立deferred bundle與shadow comparison，確認Body geometry／ordering不變。
3. 接上pre-Ownership admission及raw-source separation，完成Ownership focused regression。
4. 切換formalization、diagnostics、repair與Presentation consumers，保留舊decode。
5. 執行Y05／Y29及saved repair／Resume驗收；任一正式subject或authority差異未解即停止。
6. 執行paired performance；correctness與淨收益皆通過後才完成change。

Rollback以feature implementation的單一路由切換為界：在尚未完成consumer migration前保持舊route正式；不得同時輸出兩套formal results。若activation後驗收失敗，回復舊route及舊formalization，不修改saved payload或corpus。

## Open Questions

無。若實作證明runtime-onlytyped evidence無法供現有Review lifecycle安全消費，將觸發proposal所列重新評估條件，而非在implementation中自行新增persistence schema。
