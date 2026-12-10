## 閱讀導航

- **P0 現在必讀**：方案摘要、D4 eligibility／legacy-only、D5輸出與回復；其他Decision可在實作該producer時讀。
- **P1 實作前閱讀**：record讀D1、DXF展開讀D2、Workflow接合讀D3；spec R1–R6及tasks對應段落。
- **P2 需要時再讀**：planning-evidence與父change P5 Stage A；canonical union／D2/D3 weighting、identity及B1/B2 raw可先跳過。

## 方案摘要

Workflow已有authority／elevation truth，Importer已有原DXF展開truth。本change只將它們凍結成CornerBrace限定的當次metadata，沿原primitive/group傳到私有evaluator，產生可追溯的proof／fallback reasons。**原CornerBrace recognizer永遠仍吃原fragments**；本change沒有canonical分支、feature flag或未來geometry helper。

Scope是來源與權限可共同證明的範圍；proof是附producer及owner reference的事實，不是合併授權。Root可有已知partition證據，但某partition proved不能代表全root同scope；fallback是私有eligibility結論，不是新的工程錯誤。

## 決策對照

| Decision | Delta | Tasks／可檢查結果 |
|---|---|---|
| D1 最小private records與生命週期 | R1/R6 | 1.x、4.x；frozen／無context unknown、非序列化 |
| D2 原展開旁附leaf／effective屬性證據 | R2/R3 | 2.x；inheritance／transform與原geometry不變 |
| D3 Workflow唯一state owner | R4 | 3.x；elevation／manual facts與所有既有入口 |
| D4 保守evaluator及legacy-only接合 | R5/R6 | 5.x、6.x；fallback reason、entity-order、canonical呼叫0 |
| D5 non-interference與停止／回復 | R6 | 7.x、8.x；完整輸出／payload相等、scope/diff review |

## Context／Goals

動機見proposal。現況`_Primitive`保存XY points／root handle，`_GeometryGroup`保存root／role／layer但沒有完整leaf style／authority；`_extract_entity`遞迴virtual_entities，最內層identity與Z在目前2D模型中不足。Workflow已有manual／pending／excluded／高程及saved state，因此應投影現有facts，而非另建owner系統。

目標是內部可測、可追溯的scope proof與正式輸出零變化；不改任何recognition predicate、seed、body、signature、ownership、diagnostic producer、Workflow交易或schema。主change已核准的D1/D2/D3/B1/B2不重新調查；完整canonical expected不是本change的驗收golden。

## D1 私有、ephemeral records

擬新增一個`dxf_import/corner_brace_scope.py`，只依賴標準庫與既有唯讀值／geometry型別；不依賴Workflow、Dialog或其他角色服務。這是父plan Stage A的小型scope模組落點，不提供canonical computation geometry，也不建generic metadata／dependency framework。

只需三類CornerBrace限定frozen records，巢狀內容一律tuple／frozenset／scalar，不保留live dict、DXF entity或Workflow reference：

| Record（私有建議名） | 最小內容 | Owner／consumer |
|---|---|---|
| `_CornerBraceLeafScope` | 原root／leaf reference、instance path；effective child layer／usage／role；resolved style／visibility及各解析狀態；完整transform與有效Z證據；每欄producer／source reference | Importer建立；primitive/group及evaluator讀 |
| `_CornerBraceOperationScope` | 本次context完整性、root來源集合；elevation owner/status/proof；active/excluded source owner；auto-only/protected/unknown、target owner與保護來源 | Workflow凍結；Importer/evaluator只讀 |
| `_CornerBraceScopeDecision` | root/partition proof projection、必要欄位證據、proved或fallback與穩定reason tuple；不含geometry／member結果 | group當次建立；相鄰tests可直接檢查 |

欄位缺失保留unknown及來源，不新增通用「可填任何value」record。既有owner identity只作reference，不能以新token創建工程owner；額外operation identity僅避免拿錯snapshot，不能persistent或作cache key。

`recognition._Primitive`／`_GeometryGroup`只新增最後一個可選metadata欄位，default unknown／None且`compare=False, repr=False`；保留既有positional constructors、equality、原geometry／handles／iteration。Group decision可放同一metadata holder，不另改serialized models。`DXFImportResult`、CornerBrace、SourceGeometry及repair records**不新增欄位**。Record在convert/root操作結束或exception時釋放，不儲存在Importer跨operation屬性／Workflow cache／global。

## D2 Importer：在原展開旁建立證據

實際修改界線只有`DXFImporter._extract_entity`、`_geometry_groups`、`convert`及小型私有helper；geometry主路徑和既有SourceGeometry建立順序保留。不修改`_Primitive.segments()`或任何recognizer。新增遞迴metadata stack／optional keyword時，舊caller沒有stack仍可完成原geometry流程，metadata標unknown。

| Evidence | Producer與引用 | 傳遞／失敗界線 |
|---|---|---|
| 原root／effective layer／usage／role | `_geometry_groups`原root身份；`_extract_entity`leaf／parent layer0繼承及convert既有layer classification | 保存raw/effective差異，不改group.role/layer或child使用方式；不同usage只是proof barrier |
| Resolved style／visibility | 原leaf attrs、實際layer table與完整parent BYBLOCK/BYLAYER stack；color/linetype/scale/lineweight及可見性解析 | 只保存resolved值與producer，raw None/BYLAYER/BYBLOCK不是已解析值；不同或unsupported visibility不作同scope證明 |
| Leaf instance path | 原INSERT instance鏈＋leaf reference／copy lineage | 兩instances用相同定義leaf仍可區分；禁止以primitive_index、virtual enumeration順序猜leaf |
| Transform／有效Z | 與既有ezdxf展開相符的完整composed transform及WCS Z／平面來源 | 記錄現有展開證據，不再次變換XY、不rounding／snap、不用Z授予工程高程 |

現有ezdxf具`Insert.matrix44`與virtual copy lineage，可只讀取得transform來源；style可用既有套件屬性解析的薄adapter（如RenderContext的property resolution，不render）。這些是implementation choice，不建立renderer或新dependency；若解析器需要改geometry才能給metadata，停止該方案，不改geometry。Nested繼承需分清raw leaf與已套transform的virtual entity，完整transform不得重乘已套用部分。

Unsupported clipping／MINSERT lineage／非finite或無法證明的平面／virtual copy缺leaf只產生unknown／reason，整root fallback；不以新增展開、忽略實體或改既有debug列表來「修好」原圖。用目前virtual_entities流產生一次原geometry，不為收集metadata重排／重跑正式geometry或改source handle。Solid／polyline等既有展開若沒有足夠proof，保留原認識輸入但不宣告scope proved。

## D3 Workflow：單向凍結既有authority／elevation facts

**實際唯一直接convert接點為`DXFReviewWorkflow._recognize_staged`（目前review_workflow.py:1082）。** `_recognize_current`傳目前capture／saved／cached overrides進該stage；`recognize_staged`／exclusion planning亦轉入同一stage。`_new_source_values`只準備v2初始設計值，不直接呼叫convert，無需為本change改它。必要時在同一Workflow類中加私有context builder，不重寫public workflow。

| 現有authority truth | 目前可取得位置 | 本次projection |
|---|---|---|
| 高程／初始值 | stage的`state.records/source_bindings`、建立的`ElevationContext`、既有`_initial_design_values` | 原owner／group／status／reason與來源proof；僅讀既有resolver，不修改elevation_context.py或member_elevations.py |
| Active/excluded來源 | stage實際`excluded_sources`參數、既有bound-owner facts及source身份 | 原active/excluded owner，不以「幾何存在」當active、不復活排除來源 |
| 人工／pending／excluded overrides | stage實際`manual_overrides`、目前world.pending_manual_overrides、原excluded payload、matching initial state及cached manual來源 | 有人工事實即protected；無法歸屬的引用為unknown，不能被parser略過後當absence proof |
| Confirmation／saved targets／references | Workflow.review_confirmations、同fingerprint saved converted/member/manual資料及現有repair reference payload | 只讀owner/reference存在與status，不重驗／重寫target、signature或manual record |
| Pending source exclusion draft | Workflow現有pending draft與既有操作guard | 保護現有intent；不改原本禁止recognize的guard、不為本change執行任何pending交易 |

以既有state完整性證明auto-only，不是用一個空manual列表推論沒有人工資料。Matching-state／fingerprint失配照原流程處理，scope層不繞過。拿得到authority但某record不明確是正常unknown；若整體需要的人工authority根本不能從既有Workflow邊界取得，觸發Stop gate，不去UI／Project persistence增新資料。

`convert`擬新增可選keyword-only的私有CornerBrace context參數，default None；舊直接Importer入口仍相容、全部legacy，context=None的scope結果為fallback。不要用現有Waler `SourceProtection`替代本proof：它只有來源存在保護，不能證明elevation／manual partition。也不修改現有SourceProtection內容或用途。

Context在建立geometry group前凍結，scope evaluator不能讀回Workflow或採用新automatic member作authority。Scope helper遇metadata解析失敗只標fallback並保留原legacy geometry；不得讓新增optional metadata exception改原convert的成功／失敗結果。既有geometry／讀檔例外仍按原流程傳遞，不把它包成metadata成功。Future focused故障注入須驗兩種例外分離。

## D4 Eligibility、partition與legacy-only

Evaluator只接三類當次record與既有root身份，返回不可變decision。先驗context及各來源完整性，再驗每leaf effective facts、elevation/activity與人工authority；收集所有missing／conflicting理由並固定排序。只有全套明確、相容、auto-only的**輸入範圍**才能proved，protected／unknown從任何分支都不能升級。

Root與partition結論分開：已證明不同scope的子集可以各有證據，但不能把一個partition的proof提升整root同scope，也不在本change建立／合併新geometry groups。Protected、unknown、缺失／矛盾或不能唯一partition的root整體fallback；多個不同scope清楚可辨時保留partition界線，整root不作單一same-scope授權。這只記錄既有D1 barrier，不設計未來canonical partition流程。

具名reason（只供私有record，固定順序，不加工程message）：

| Reason | 觸發證據 |
|---|---|
| `missing_operation_context` | context未提供／完整性未證 |
| `root_or_usage_unproved` | 原root、effective layer／usage／role缺失或不一致 |
| `style_unresolved`／`visibility_unresolved` | raw placeholder／未知屬性／unsupported clipping／可見性無法解析 |
| `leaf_path_unproved`／`transform_or_z_unproved` | 缺唯一instance lineage或完整展開／有效Z來源 |
| `elevation_owner_unproved`／`elevation_status_unproved` | 無共同既有owner／有效status proof；數值或Z不能補 |
| `source_activity_unproved`／`excluded_source_owner` | active/bound-owner不明或原來源excluded |
| `protected_authority`／`authority_unknown` | 原manual/pending/excluded/elevation等保護或無完整absence proof |
| `partition_nonunique`／`distinct_scope_partitions` | 無唯一partition或已證不同scope、不可宣稱全root同scope |
| `metadata_conflict` | 來源對同一事實矛盾；不能last-write-wins |

相同root/leaf/instance資料只重排entities時，scope結論、partition proof projection與reason tuple相同；不要為達此不變性去排序／改寫原primitives、handles或legacy候選。原source序列／trace不改。

**強制legacy：** `convert`建立metadata／decision後，仍使用完全相同的既有candidate route及原group.primitives。`_Primitive`／`_GeometryGroup`的metadata不參與equality／repr／hash、source key、sorting、dedup、score或diagnostic。沒有`if proved: canonical()`、沒有新canonical callable、public旗標或分支開關。本change不修改`_corner_brace_candidates_from_group`、RailTrack／body、finite graph／terminal／ownership演算法；tests可從group或pure evaluator檢查decision，但正式結果不能保留它。

Cached Resume若本來不經convert，維持原路徑、不新增cache invalidation／policy marker／metadata回復；metadata不是持久結果，下一次實際convert才重新建立。這與父change未來Stage E的canonical cache相容工作分開，本change不提前實作。

## D5 驗收、風險與回復

**相鄰tests（只規劃，不執行）：** 擬新增`tests/test_corner_brace_normalization_scope.py`驗records／producer／guard／reason；擴最近的`test_dxf_ocs_wcs.py`、`test_dxf_elevation_context.py`、`test_dxf_review_workflow.py`、`test_dxf_source_exclusion.py`、`test_dxf_module_boundaries.py`的相應fixture。既有corner recognition／ownership／confirmation／elevation／serializer相關tests作non-interference；不因純metadata而新增新geometry或改舊assertions。

驗nested多層BYLAYER/BYBLOCK／explicit styles、effective layer0／usage、off/frozen/invisible及差異visibility、rotation/reflection／scale／有效Z、elevation同owner／異owner／unknown、active/excluded/pending/protected、非唯一partition、missing/conflicting metadata、entity order，以及新增metadata helper故障。完全proved的positive fixture不可省，並須證明**仍legacy且canonical calls=0**；unknown/protected的每條路徑皆不能proved。

Non-interference使用本change實作前最新產品相同輸入的reference：raw SourceGeometry的typed binary64（含signed zero）、catalogue與正式成員／RailTracks/body、ownership／relationships、ambiguity、messages全文／ordering／source handles、人工record／值／pending/excluded／confirmation／completion，以及原Project／Review／to_debug_dict全部payload。Hash／projection必須包含實際欄位，不只member counts；若檔案輸出含原本動態欄位，固定相同測試環境或只單獨隔離該既有環境值，不能把新metadata差異排除掉。舊golden不修改；父canonical的513/290不套本change。

先records／Importer focused，再Workflow／carrier，再evaluator／forced-legacy，接著輸出／serialization及相鄰regression。未來Y05 149-root census只揭露proof／fallback分類及理由，不預設safe數；目前仍0safe/149fallback，planning不宣稱producer完成。任何safe數都不改legacy route。這不是performance change，不跑效能KPI。

| 風險 | 控制／停止與rollback |
|---|---|
| Virtual metadata不完整 | 正常整root fallback；不改geometry／新增展開，原raw仍在 |
| Helper例外改變原成功輸入 | Metadata resolver failure→unknown；focused fault injection若legacy輸出或exception contract變了立即停並撤回該helper接線 |
| Record進入asdict／debug／hash | Metadata只在私有carrier、compare/repr排除；serialized result不加欄位或新EntityDebugInfo；payload diff失敗停止、撤回接線 |
| Authority不完整卻標safe | Complete-context guard＋所有protected/unknown負例；錯誤即停止，不靠調低safe條件或刪fixture |
| 擴成新framework／schema或改已核准政策 | 列具體需要、停止本change回review，禁止自行解決成新設計 |

每task的「S/R」均是可獨立停止／rollback gate：撤回那一步的私有producer/metadata/keyword接線，保留或恢復原legacy呼叫；既有DXF及saved state沒有新寫入，因此不設data migration或state清除回復。一般runtime缺proof是正常fallback，驗收錯誤不是忽略assertion的理由。移除整個change可按Workflow keyword→group carriers→producer/private module逆序撤回，不動工程規則或人工payload。

## Architecture Alignment

沿用DXF subsystem垂直界線：Workflow持有state truth並投影immutable inputs，Importer持有原DXF／展開事實，private scope helper只作純證據判斷，recognition持有原legacy結果truth。沒有Domain／Algorithms、GUI或infra反向依賴；不改現有Architecture／Workflow交易。Scope records不是可修改的第二份state，formal consumers不讀它作工程判定。

不新增schema、persistent cache／resume cache或public API；optional private keyword保持舊Importer caller相容。長期docs目前truth不變，本change不需要改DOMAIN／WORKFLOW／ARCHITECTURE；若實作發現必須改truth，視Stop gate而非順便更新。尚無implementation verification可執行，未來收尾task才驗與本spec一致。

## 未決事項／本輪停止

沒有新的產品問題；record具體命名／helper編碼是局部implementation choice，不能擴成geometry／identity設計。B1/B2已接受且不重開。若觸發proposal Stop gate才要求使用者決策；本輪完成planning consistency及strict後停止，不Apply、不跑tests／recognize、不建立後續changes或archive。
