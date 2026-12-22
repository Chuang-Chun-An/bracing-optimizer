## 閱讀導航

- **P0 現在必讀**：下方母案追溯註記、planning-evidence.md「母案承接追溯」；只有需追原決策時才讀P5與D2–D6。
- **P1 實作前閱讀**：所選Stage對應的D1–D7／R1–R8及tasks；碰到saved Review／Resume時先讀D5，不可只改辨識器。
- **P2 需要時再讀**：planning-evidence.md的raw索引、風險與替代方案；Solver、其他DXF角色、既有predicate memo實作可跳過。

## 2026-11-23 母案追溯註記

P5所建議的Stage A／B–D／E–F與activation，已由三份已封存子change承接。逐項requirements／38 tasks／證據hash及核准差異見[母案承接追溯](planning-evidence.md#母案承接追溯2026-11-23)。本輪不重設計D1–D7、不動production、舊delta或checkbox；以下未實作／未建立等用語保留為當時設計紀錄。

閱讀既有D5／D6／P5時須帶入子案已核准邊界：protected trace-only不授權canonical；104筆高程為52 runtime＋52歷史saved-only；R7在fallback僅控制有structured證明的候選duplicate warning emission，不改legacy body evidence；全canonical oracle與正式mixed-route分開；四份當前controls及accepted-with-cost取代舊驗收範圍／推測收益。詳細文字只在上述追溯表及子案，不在此複製或另定政策。無剩餘產品實作缺口的結論不等於母案38/38或已獲封存授權。

## 方案摘要

沿用既有CornerBrace入口，先確認scope，再產生不可變的continuous finite support及coverage→原fragment mapping。幾何推理只看唯一physical support，原source catalogue與人工決策仍是來源／authority truth。使用者已接受B1/B2 evidence及expected並解除Planning Blocking；本輪進入Phase 5 implementation planning。B3仍是0/149 production入口proof，未實作；P5提出3個implementation changes／6個review stages，沒有Apply授權。

## 決策對照

| 決策 | Requirement | Tasks |
|---|---|---|
| D1 scope與fallback | R1/R2/R5 | Stage A、B |
| D2 exact union／seed | R2/R3 | Stage B、C |
| D3 finite-length offset | R1/R3 | Stage C |
| D4 junction／terminal | R4/R7 | Stage D、F |
| D5 identity／authority | R6 | Stage E |
| D6 diagnostics／expected delta | R7 | Stage F |
| D7觀察與階段gate | R8 | 最後驗收group 8 |
| P5最小實作切分與回復 | R1–R8（不增政策） | tasks Stage A–F、收尾驗收 |

## 背景與目標

動機見proposal Why。現行`build_corner_brace_rail_tracks`以單fragment >=100mm選seed、以所有fragment endpoints平均offset，track/body hash含fragment IDs。`_terminal_plates`匹配原segment endpoints；graph本身已去exact duplicates。所需改變是fragment表示不變性，不是泛用幾何重寫。

目標是對合法scope內相同有限線形得到相同工程幾何／判定；不追求不同root或authority的幾何相等。非目標包括改ownership唯一分解、任意降輪廓數、改工程容差、重寫Review或新增通用cache。

## D1 合法scope與雙層資料

Scope token包含既有CornerBrace root identity、role/用途、已證明的elevation scope、解析後visible style/visibility、人工authority partition。不能把缺值視為「相同」；可有明確證明共同繼承的未指定scope，但不能以兩個None猜同高程或共同authority。ByLayer/ByBlock須用實際繼承語意與展開transform確認。不同child顯式高程、不同用途或人工target都形成barrier。Protected、unknown、scope不足或不能唯一partition的root完整保留原fragments／legacy流程；不把fallback子集混進canonical計算當額外票數，也不得跨partition合併而改ownership。

Computation geometry是當次CornerBrace辨識的immutable派生資料，owner為該root辨識操作；原catalogue仍唯一來源truth。原record至少含handle、segment ID、entity type、Block/root metadata、展開world endpoints、原方向與順序、原始可用數值bits、scope authority引用。Canonical interval映射到原record集合及atomic coverage subinterval；一段長support不同部分可以對應不同來源。不能把短線handle擴張成整條長線的ownership權限。

物理支持不能依source multiplicity重複計算。Canonical資料不是第二份可修改DXF，不寫回文件、不跨operation cache。工程state改變仍由Workflow原本的重建與commit boundary管理。

B3實查：入口149roots中0具完整proof、149須fallback。Root/role/root layer/world XY可靠；resolved child style/visibility、elevation owner proof及manual/excluded target權限未傳入。最小補充只限：`_extract_entity`遞迴producer提供effective layer/style/visibility、leaf/instance path與transform／Z證據；Workflow既有context→Importer→group提供elevation scope/status/proof、active/excluded owner、明確auto-only/protected/unknown及target owner。Protected或不能唯一partition的root整體fallback，不猜fragment歸屬，不新增schema或framework。Planning邊界已定；實際欄位傳遞與focused驗證留待獲准實作，並非本輪完成production。

## D2 Exact interval union與方向

將有限binary64座標視為精確有理值；non-finite、退化或scope不能證明者保留既有處理。Supporting-line key為exact rational標準式，端點方向正規化只作用於computation copy。相同line上閉區間只在相交／覆蓋／端點完全相等時union；任何正gap都保持分離，不用SOURCE_PRECISION_MM或50mm seam。原signed zero bits保存在provenance；physical geometry中+0/-0是同一位置，這是幾何契約，不是cache key偷換輸入。

Maximal continuous support長度>=100mm才能提供direction seed；用canonical interval在graph切分**之前**的長度判斷。600mm單段與8×75mm相同；若每段間有正gap，不能把總和600mm當單一seed。恰100mm合格，小於100mm不能獨立seed；原有短線加入已成立方向的規則保留。2°、25mm spread與完整列舉不變。

Direction hypothesis是否成立，仍由root內同scope的合法maximal continuous supports提供seed，沿用完整候選列舉、方向與短support加入規則。Root direction／track的代表由合法physical seed supports選最長continuous interval，等長以exact geometry key排序，不依handle、fragment ID或原順序。這不授權root未選支持決定特定body的座標frame，也不得刪除其他非等價方向／track hypotheses。圖中的branch交點在union後重建，graph小edges不用來重新否定長support seed。

特定body common frame只由該body實際selected physical rail supports的exact finite union決定：沿既定最長continuous interval及exact geometry tie-break選代表，方向與normal正負號由同一可見幾何deterministic正規化。此處不重套>=100mm seed；方向已由root合法seed成立時，selected short supports仍可按原規則形成body，不能新增淘汰gate。Unselected root supports、raw multiplicity、IDs／handles／entity order都不能影響body frame。

## D3 Width／offset正式語意

**採用長度加權，拒絕fragment或interval一票制。** 對每個已成立track hypothesis的唯一physical finite line set，沿其canonical normal n，offset定義為 `sum(length(s) * (dot(n,a)+dot(n,b))/2) / sum(length(s))`；s是每條exact supporting line上不重複的finite coverage。這等同沿可見線形的弧長積分，重疊同線只算一次。不同可見offset上的線仍是不同支持，不因投影重疊被刪除。多個不連續interval依各自真正線長貢獻，不各一票；gap的長度貢獻為零。

實作須按canonical key固定加總順序，不依原fragment順序。連續線被切、反向、加covered／duplicate都不能改offset。兩側rail分別計算後，separation為offset之差絕對值，midline使用兩track normalized supporting lines的既有幾何構造；下游relationship expected span不由observed長度替代。

B2座標定義澄清：計算一個body的width／midline時，兩rail的積分offset必須投影到**同一body canonical normal／共同frame**後比較；各track自身frame只用於其方向／hypothesis，不能直接相減不同normal相對原點的offset。Frame依D2的physical geometry deterministic選擇，不依fragment IDs。這是已核准D3的幾何定義；全部pair／ownership／relationship驗收已完成，正式expected見D6，不能回用舊反事實數量。

**Focused review決策已確認**：body frame由selected physical rail supports決定，root內其他未選支持不得參與。兩selected tracks的length-weighted offsets、separation、midline及width全部投影至此共同frame；不得相減不同normal的offset。Selected支持無>=100mm interval不構成新否決條件。前輪候選集歧義已解除，歷史敏感性證據保留於`tmp/corner_brace_visible_support_planning_focus_20261119/`；本輪新逐筆驗證另存`tmp/corner_brace_visible_support_d3_selected_frame_20261119/`。B1/B2本輪已依完整資料流與相容性證據完成Planning closure（見D5／D6），不是僅因方向決策確認而自動解除。

投影adapter不得回改root RailTrack自身的hypothesis／finite coverage projection，也不得將body測量副本回灌到既有maximum-evidence selection評分而消除原ambiguity。Root track evidence保持immutable；body尺度、terminal contacts及relationship的station／coverage／gap測量使用同一body frame的暫時投影。這是維持既定track／selection／ownership規則的邊界，並非新selection政策；實作容器形式留待獲准Apply後決定。

0與20mm兩條等長可見支持合成track的offset為10；對面offset300，故290→293.333→295案例的新預期均為**290mm**。如果兩條可見支持真正長度不同，正式值依長度積分改變，不能硬寫290特例。保留max offset spread<=25mm與width>250且<=600mm等既有hard gates。

## D4 Junction與terminal分工

Exact continuous supports的實際有限intersection建立junction，既有數值closure policy留在後續graph階段，不用來做union。所有可見branch仍是獨立輸入；hidden covered endpoints僅是provenance partition markers，不能提供額外拓樸權限。

`_terminal_plates`的合法計算輸入改為同scope canonical transverse finite support及兩條selected rail的可見有限terminal contacts：原本短terminal line與較長carrier具有同樣contacts時，以兩contacts界定的有限cut記錄terminal evidence，且必須有實際source coverage；carrier兩端的延續另外保留，不裁掉以捏造plate。不能依任意covered short endpoints決定cut。只有一個contact、同側不匹配terminal、無限延長才相交、缺finite支持者不成立cut。

Terminal cut只是evidence，不是ownership資格或正式角撐必要條件。完整非自交contour、兩rail同端直接junction、真正板外continuation、全部body支持、競爭宿主及component唯一無循環分解仍全部使用既有規則；T contact不自動變成端板。不能由body outline閉合一個原圖沒有的P。Continuation必須由原interval coverage證明，不能來自seam、浮點尾巴、overlap差分或虛擬延伸。

Body共享支持衝突必須檢查實際非零有限interval及角色，不能因兩body引用同一merged carrier ID就認定互斥；也不能因分成不同computed edges就失去真共享反證。此為來源表示adapter契約，不改既有ownership分解目標或engineering gate。

## D5 Physical identity、人工權限與相容性（B1 Planning evidence完成）

目標physical key是具版本的canonical內容：穩定既有root/scope authority identity、role、selected physical rail support及實際分配的finite coverage／角色。每個exact端點／line coefficient使用canonical rational numerator/denominator序列，方向／順序由幾何固定；不使用primitive重編號、segment IDs、fragment數量、代表handle或rounded body值。Body hash只是內容摘要，保留可檢查payload；不能只靠hash猜相等。真正不同的有限support、root、authority或角色必須分開；相同visible physical support及policy在同scope應有相同physical target。

Raw provenance集合是獨立trace identity：可增加duplicate／重排，但不改physical key。工程relationship identities、elevation、材料及diagnostics仍是confirmation當前狀態的依據，不因physical key相同直接沿用confirmation。人工已採用的target／選擇保持最高權限；新automatic結果不能覆蓋。沿用現有清除／明確重新指定、exclusion／restore與Resume的subject boundary，不能轉給最近幾何；不新增CornerBrace withdraw能力。

舊signature的安全契約與本輪corpus／fixture可行性已證明，實作尚未開始：讀舊record時保留舊payload；只在同root/authority且全部相關physical支持、body role及原relationship target得到唯一一對一證明後，才可建立當次舊→新對照。不得nearest、ordinal、first-match或單看60支數量猜配。多對一／一對多、資料不足、真正幾何變動、source relink未授權時均停止該subject replay，保留原人工record及高程值，明確要求review，禁止automatic寫回或靜默刪除。

Resume／source exclusion／restore／relationship targeting／confirmation必須共用同一解析結果與原Workflow交易boundary。人工target不能解析時不能以重新recognize解除人工保護。Elevation owner只有唯一映射且符合既有高程採用規則才可繼承，不能把同geometry跨root視為同owner。Confirmation只有當前完整工程簽章仍有效才成立；target mapping成功不等於confirmation自動成功。

**Persistence impact結論**：目前不需要，但不可由未驗證範圍推論全面免 migration。現有payload尚未發現具體缺少欄位；未有真實body-selection／confirmation／paused manual樣本可用既有serializer與public API建立最小fixture，不構成migration理由。只有實際payload不足、既有geometry/source/relationship資料也無法唯一重建，才指出缺少欄位並停止做migration review；本輪沒有這項直接證據，亦不設猜配workaround。新schema、persistent key或通用identity framework皆未授權。

B1完成證據見最新focused report：7份真實Project／Review中11個不同template subjects，對完整新D3 11/11唯一並重建成功，adopted line exact相同。104/104真實corner elevation assignments對新正式member與原Waler／Strut targets均唯一，數值及legacy trace全保留，無多對一／一對多／unmapped。10個既有API基礎fixtures與7個cached runtime fixtures驗body relationship selection、confirmation、active／canonical evidence搭配原manual record／pending／excluded／restore及unmappable guard；原record／1375mm值保留，pending不經restore洗成active，沒有正向apply/adopt/commit。

既有payload足夠：manual provenance與所屬converted member的body／relationship evidence可共同解析target；不改原manual record來追新automatic。104筆唯一高程owner projection使用既有MemberElevations格式及result.source_elevation_bindings承載已證明alias，否則reconcile會移去只存在local bindings的trace。這是最小producer→consumer接合要求，不是新schema、persistent cache或通用identity framework；不能唯一證明就不做projection並保留原值待review。

實際CornerBrace withdraw入口不存在；Column withdraw與Preview cancel不能充當驗收。Saved-state producer是serialize_review_state/to_debug_dict，ProjectSerializer與ProjectService承載dxf_import_state，Resume constructor先驗SHA256 source fingerprint；真正DXF fragmentation改檔不能用physical key略過recovery。Changed-content recovery對存續repair source仍要求review。新automatic不得覆蓋或使無法重播的pending/excluded人工state消失。

## D6 Diagnostics與Y05契約（B2 Planning expected完成）

Duplicate以同scope canonical physical body與既有正式component重複語意判斷；同一physical support的raw overdraw不是額外構件，不能獨立觸發DUPLICATED_COMPONENT。同一scope內等價body proofs合為一份工程evidence，保留全部原provenance。不同root的真重複構件仍交既有cross-component診斷處理，不在這裡合併root。

每筆診斷以實際工程subject／physical body與問題為owner，保留涉及的全部source handles及interval證據；一個相同工程問題不能按fragment數重複warning。Owner不是最小handle或first source猜選。順序按固定工程問題順序與穩定physical subject key；同一資料只重排fragments不改warning數／owner／順序；來源handle真的改變時trace payload允許相應改變。不得事後按code/handle清除警告維持舊golden。

可見工程問題未變者保留；多份等價proof的重複warning合併；純overdraw假警告消失；owner錯配只有完整工程證據支持才重定位。完整新D3 canonical branch的expected為60正式braces／60relationships、513 structured body evidence、290 diagnostics；逐構件physical target與relationship已驗，並由使用者接受，不是只看總數。舊277→276／454→455不是golden；新expected尚未寫入golden，未來依實作驗收授權處理。其他sources的真實工程問題未清除。

B2依資料流完成10,071 pairs→514 raw hypotheses→完整terminal/ownership→513 selected evidence→60正式braces與60relationships→290 diagnostics。442個舊raw bodies皆保留，新D3另增72個，均有逐pair舊gate／新共同frame證據。513包含原441 selected proofs及72新增；不再讓generic near-axis consolidation丟掉非等價unresolved證據。178D／18AF／19D4各保留31／15／25筆競爭body、ownership unproved及原root BODY_UNRESOLVED，0正式brace／relationship，不搬warning到其他root。

最新證據只放tmp/corner_brace_visible_support_d3_selected_frame_20261119，planning-evidence作索引。164/165筆歷史候選consolidation不生成正式user warning；本輪generic比較213筆events只在debug trace，全部非等價body／競爭ownership／BODY_UNRESOLVED保留。完整149-root ownership proof及每訊息全文／owner／handles／physical subject／順序均已保存。這不是事後按code清訊息。

完整新結果290筆由87個BODY_UNRESOLVED、122個RELATIONSHIP_UNRESOLVED及81個其他工程問題組成；工程problem subject multiset與舊結果扣除非工程候選警告後相同，沒有owner重定位。Body proof tokens與12 roots的hypothesis-count文字按新evidence更新，完整新順序另保存，不能冒稱舊全文binary相等。60支formal targets／Waler/Strut不變，最大端點差2.91e−11mm、width差1.82e−11mm。來源source_geometry typed binary64 hash exact不變，149roots方向／order／duplicate變形的canonical input與原fragment mapping皆通過。

真正body／terminal／ownership多解保留ambiguous/unresolved，不以raw票數、hidden endpoint或浮點split選唯一。表示差異本身不新增工程ambiguity。無法判定是不是等價證明時保留證據、阻止受影響subject採用並review，不將產品未定案偽裝成辨識已通過。

## D7 驗收與效能透明

先synthetic契約與identity／人工相容性，再Y05逐項語意expected review，B1–B3關閉後才展開production實作順序。不能把現行golden當唯一gate；舊reference永遠保留，另建立經核准的新契約expected。效能最後用正常wall-time平衡配對，與heavy provenance attribution隔離；揭露149roots、segments、tracks、raw／final bodies、graph V/E、contours、anchoring／ownership comparisons、root candidates、正式braces與完整wall time。不要求硬百分比，保守僅十秒級機會，未證實。

## Architecture Alignment

沿用DXF subsystem models→geometry→recognition→validation/controller/workflow界線，無新Domain／Algorithms依賴，不把CAD provenance滲入Solver。Importer／source expansion提供scope及原來源資料；geometry做exact union/intersections；corner recognition解seed／body；ownership沿既有policy驗證；Workflow擁有人工state、initial settings、elevation、confirmation與commit。Review／repair／diagnostics讀同一structured evidence，不另算一套body。Ephemeral support不是可獨立編輯或長期持久truth。

預期模組：recognition.py、corner_brace_recognition.py、corner_brace_end_plate_geometry.py／ownership.py的輸入接合、models.py、實際scope metadata producer；D5核准後才確認corner_brace_repair.py、source_exclusion.py、member_elevations.py、review_confirmation.py、review_workflow.py及真正Resume serializer的最小變更清單。這些是預期範圍，不授權通用framework或schema變更。

## 風險／替代方案

- Exact rational成本或metadata不足 → fallback保留原流程，最後量淨wall-time，不以segments KPI宣告成功。
- 長度積分會改真不等長可見offsets的舊平均 → explicit expected tests及產品review，不暗稱全舊geometry exact。
- 合併carrier改shared支持或terminal → interval-specific coverage與完整ownership反證測試。
- Physical target錯配／stale elevation → B1唯一一對一證明及人工最高權限，不能自動遷移。
- 保留fragment一票或canonical interval一票：拒絕，仍有製圖票數問題。Duplicate-only：拒絕作完整解，不能修75mm seed。Approx merge／gap fill／global framework／原圖改寫：拒絕，超scope。只接受60支相同或固定454warnings：拒絕，無法保證語意。

## 遷移與回復計畫

本輪不部署。未來先備份舊reference／saved decision corpus，review唯一mapping／未解處理與schema影響；確認受影響狀態可原子重建後才安排實作。若需要新payload，先另review雙版本讀取與回復時不丟人工決策的方案；禁止先寫新key再期待舊版本能讀。任何correctness／authority／scope guard失敗，停止受影響採用並保留原檔與人工state，不以清除state回復成功。

## Planning closure與後續實作界線

B1/B2 Planning證據與expected已由使用者接受，Planning Blocking解除；沒有新產品政策／migration／人工權限Blocking。B3 metadata契約已定但production尚未補，目前入口仍0safe/149fallback。上述全149-root數量是證明同scope的canonical branch oracle，不得硬套unknown／protected fallback。Phase 5本輪只制定下列實作計畫；不修改production／tests／golden，不recognize／adopt／commit／Apply／archive，不宣稱implementation ready。

## P5：Phase 5 implementation planning

### 拆分與正式接線 gate

建議**3個implementation changes、6個可獨立review的Stage**。下列Change ID只作建議，本輪不建立。仍以本change的已核准R1–R8與B1/B2為唯一契約，不另設計geometry、identity、schema或Workflow。

| 建議implementation change | Stage／責任 | 依賴／可交付邊界 |
|---|---|---|
| `prepare-corner-brace-normalization-scope-proof` | A：scope producer與guard | 可先獨立驗證metadata；所有正式recognition仍走legacy，無signature／diagnostic改變 |
| `build-corner-brace-canonical-finite-support-core` | B→C→D：pure support/provenance、D2/D3、finite terminal/ownership輸入 | 依賴A的明確proof契約；只從focused tests呼叫新分支，不接正式Importer route，不部署部分geometry政策 |
| `integrate-corner-brace-visible-support-review-compatibility` | E→F→接線：人工／高程相容、diagnostic producer、完整驗收 | E可先以已核准snapshots驗consumer；正式接線依賴A–F全部通過，先B1/synthetic再149-root expected，最後controls／performance |

不選6個分離release：B/C/D共享同一operation evidence，分開啟用會產生沒有terminal/provenance保護的半成品；E/F未接上前不能改automatic signatures或丟舊人工target。三個change內仍逐Stage review／停止，不把「一次change」當一次大改。也不新增公開feature flag、設定、persistent schema或長期cache：前兩份只交付proof／未接線pure functions，第三份才在現有入口以scope guard作原子分流。

已核准基線不重查：root continuous seed、selected-only body frame、不重套selected 100mm、finite-length weighting、完整raw provenance及人工最高權限。B1採10＋7 fixtures、104 elevations、11 template targets；B2採149／1411／10071／514／513／60／60／290的完整typed physical projections。歷史277／276、454／455、441及164／165候選警告僅作before索引；initial probe的67／236／321不得採用。Expected須逐筆驗，不只count。

下面的record／helper名稱是最小實作落點建議，尚未建立。Runtime records限定CornerBrace；不形成通用metadata或identity framework。既有serialized model欄位不可因`asdict()`順帶增加新payload。原source catalogue／SourceGeometry不變，新scope、exact-support與body測量adapter不得寫入Project／Review；既有body evidence／signature欄位仍按D5可重建、可追溯。

### Stage A：B3 scope metadata producer與guard（R1/R5/R6；tasks 2.x）

**1. 模組／函式。** `importer.py: DXFImporter._extract_entity/_geometry_groups/convert`；`recognition.py: _Primitive/_GeometryGroup`；`review_workflow.py: _recognize_staged/_recognize_current/_new_source_values`各實際convert呼叫點。僅在需要將既有高程owner事實投影給入口時調整`elevation_context.py: ElevationContext.assembly_owner/identity/reading`的相鄰私有adapter，不改其一般解析／status政策。`source_protection.py`現行Waler suppression用途保持不變，不能把它直接當CornerBrace完整scope proof。

**2. 最小資料。** 在擬新增單一私有模組`dxf_import/corner_brace_visible_support.py`中放CornerBrace限定的frozen primitive-scope、operation-authority及scope-decision records；`_Primitive`／`_GeometryGroup`只帶可選runtime reference，defaults為unknown。Workflow凍結本次inputs，Importer補DXF事實，recognition只消費decision。資料不掛到serialized CornerBrace／repair record；group被copy／prepared／legacy merge時proof不得遺失或憑空升級。

| 事實 | Producer | 傳遞→consumer | 缺失／衝突時fallback reason |
|---|---|---|---|
| 原root、role與effective child layer／usage | `_geometry_groups`原group＋`_extract_entity`繼承stack、`layer_roles`用途查詢 | primitive-scope→group scope-decision | `root_or_usage_unproved`；不改既有group／role |
| Resolved color／linetype／lineweight／scale／visibility與BYLAYER／BYBLOCK proof | Importer在virtualization前取leaf實體及parent stack；只取ezdxf屬性解析，不render／不依賴Tk | resolved tuple＋證明→group同scope判定 | `style_or_visibility_unproved`／`mixed_visible_scope`；raw placeholder不能比較 |
| Leaf Block instance path／原leaf handle／完整composed transform／有效WCS Z與平面證據 | `_extract_entity`遞迴時保留原定義與instance；既有WCS geometry不重套transform | immutable leaf record→primitive scope及B provenance | `leaf_or_transform_unproved`／`visibility_clipping_unproved`／`nonfinite_or_plane_unproved` |
| Elevation owner／status／proof | Workflow目前MemberElevations／initial design projection→既有ElevationContext | 本operation明確owner＋status proof→Importer group | `elevation_owner_unproved`／`elevation_status_unproved`；不能由drawing Z或兩個None推論 |
| Active／excluded source owner | Workflow normalized exclusions、現有bound-owner facts；Importer只驗證 | operation-authority→group | `source_activity_unproved`／`excluded_source_owner`；不復活excluded |
| Auto-only／protected／unknown partition、target owner | Workflow目前manual、pending、excluded overrides、confirmation、saved body/reference及elevation facts | immutable authority input→Importer→group decision | `protected_authority`／`authority_unknown`／`target_partition_nonunique` |

新helper可薄用已安裝ezdxf的`RenderContext.resolve_all/push_state/pop_state`及`Insert.matrix44`／copy lineage取得有效屬性；不把整個renderer帶進recognition。虛擬entity失去handle、nested Block或MINSERT／clipping路徑無唯一metadata lineage時，標unknown並整root fallback；不能按virtual_entities順序猜leaf。Instance path只供trace，不作方向tie-break；transform只作證明，不再次變換既有world points。有效Z只證明投影來源／平面，不授予工程高程。

**3. 不變行為。** 不改DXF／source geometry、source catalogue、一般用途分類、非CornerBrace路徑、exclusion及高程規則。Protected、unknown或不能唯一partition的root完整走legacy；已證明有不同scope也不得先混合normalization，不跨既有root。沒有operation authority的直接Importer呼叫保守unknown，不能因空tuple當auto-only。

**4. Focused tests（只規劃）。** 擬新增`tests/test_corner_brace_visible_support_scope.py`；相鄰`test_dxf_ocs_wcs.py`、`test_dxf_elevation_context.py`、`test_dxf_review_workflow.py`、`test_dxf_source_exclusion.py`及`test_dxf_module_boundaries.py`。覆蓋nested BYBLOCK/BYLAYER／layer0／explicit child usage／off/frozen/invisible／dash unresolved、mirrored/nonuniform nested transforms、leaf lineage缺失、有效Z≠高程、兩None、相同value不同owner、pending/excluded/confirmation/人工elevation保護及compound不唯一。每個實際convert入口驗同樣proof，無context的low-level callers驗legacy。

**5. 獨立停止條件。** 任一unknown/protected進canonical、完整raw geometry／既有result改變、解出scope依賴None／handle順序、跨root或manual權限降低即停止。Stage A只核對proof分類與fallback理由，149-root safe數必須由未來實際producer得到，沒有「必須149 safe」KPI；目前0/149不因planning提升。

**6. Fallback／rollback。** 資料不支援是正常整root legacy＋非工程debug reason；producer exception不能被當safe。Focused失敗撤回本Stage metadata接線，保留原result與state，不補猜值、不忽略真實error。正式route此時仍legacy，沒有人工／持久回復工作。

**7. Observable contract。** 認識結果與Review state零變化；只可增加不參與工程判定的runtime proof/debug，不新增user warning／Review problem／JSON schema。

**8. 依賴。** 無前置code change。A交付明確scope-decision後B才可接受proof；E另消費同一authority來源，不能建立第二份state truth。

### Stage B：Ephemeral canonical support與provenance adapter（R1/R2/R5；tasks 3.x）

**1. 模組／函式。** 同一`corner_brace_visible_support.py`的pure build helper；`recognition.py: _corner_brace_candidates_from_group`中原primitive→`CornerBraceSourceSegment`的單一adapter；保留legacy branch。此Stage只讓focused tests直接呼叫新helper，不改正式route。

**2. 最小資料。** Frozen exact-line key、finite canonical interval、atomic coverage和root-local bundle。Binary64用`as_integer_ratio()`精確有理數表示；由兩點建立`a*x+b*y+c=0`，清分母／gcd／固定正負得supporting-line key；沿非零coordinate作exact interval參數。只聯集閉區間相交或exact相接，union端點取原extrema；不依賴float投影相等、bbox、rounding或SOURCE_PRECISION_MM。Signed zero在計算層可同一位置，raw binary64符號完整保留。非finite／退化／無proof不進bundle。

Coverage原子以所有原interval邊界分段，逐atom保存所有fragment IDs、root/leaf handles、instance path／transform、原方向／endpoints、覆蓋子區間及duplicate/covered關係；這些界點**不是**graph split markers。Canonical順序只用exact geometry。原segment ID維持既有生成規則，新的computation ID以scope及geometry決定，兩者不混用。Bundle在本次root辨識內有效，completion／exception即釋放；允許輸出既有debug projection，不能保存adapter、cross-operation cache或把一個handle權限擴到整support。

**3. 不變行為。** 原fragments、SourceGeometry及catalogue不改；no gap fill／近似union／跨root合併。Mapping完整不等於每fragment一票；branch由真正visible finite intersection建立，covered端點只留trace。不能將weighted float key取代exact-line key。

**4. Focused tests。** 擬新增`tests/test_corner_brace_visible_support_geometry.py`：exact/reverse、covered/multiple covered、partial overlap、exact adjacent、任意正gap（含小於SOURCE_PRECISION_MM）、near-collinear、nested Block、原順序／反向／signed zero；逐atom覆蓋與端點、handles、原ID／方向完整，真branch及gap保留。以已核准synthetic證據作測例來源，不執行歷史probe或重寫golden。

**5. 停止條件。** 任一union額外填gap、遺失visible interval／branch／raw provenance、computed key依handle/order變化、異scope進bundle或record可被caller改寫即停；exact表示有無法處理的值不能降為近似成功。

**6. Fallback／rollback。** Proof／輸入無法支援時bundle不成立，整root留legacy；不是跳過問題fragment繼續部分canonical。Bug則撤回本Stagepure helper及未接線adapter，完整保留raw輸入與A guard；不以fallback掩蓋correctness測試失敗。

**7. Observable contract。** 尚無正式輸出變動；未來只在safe root計算層改表示，原來源、人工authority及JSON格式不變。

**8. 依賴。** A→B；C/D/E讀同一bundle與coverage，不複製出第二個canonicalization流程。

### Stage C：RailTrack／body D2–D3（R3；tasks 4.x）

**1. 模組／函式。** `corner_brace_recognition.py: build_corner_brace_rail_tracks/build_corner_brace_body_hypotheses/canonical_direction/canonical_normal/select_corner_brace_body_outcome/assess_corner_brace_relationship`；`recognition.py: _refine_corner_brace_axis_intersections/_corner_brace_center_axis`只接body測量adapter。Legacy分支維持原計算，不全域重寫共享`canonical_direction`／`_q`。

**2. 最小資料。** Bundle供maximal support seed與computation fragments；既有immutable RailTrack／BodyGeometryEvidence保留root-track投影。增加operation-local selected-body測量view（共同direction／normal、兩側投影intervals、weighted offsets、midline／width），不新增persistent欄位。最長selected continuous interval以exact squared length選代表，等長按exact端點key及幾何正負號；僅對selected geometry計算。積分每unique finite interval的長度×端點normal平均值，固定geometry順序求和。Relationship station／coverage／gap使用同一view，source痕跡仍由bundle追回。

**3. 不變行為。** Root合法>=100mm maximal continuous support在graph split前供seed；短supports沿既有方向規則加入、不新增selected seed gate。保留完整track-window／pair列舉、shared finite support、2°／25mm／width(250,600]及原hard gates。`select_corner_brace_body_outcome`的root projection／maximum-evidence score與既有ambiguity不因body view被改寫；finite重疊與真gap依B/D adapter，不能靠shared carrier ID判互斥。Initial probe的67-brace投影回灌錯誤必須有negative regression。

**4. Focused tests。** `test_corner_brace_recognition_evidence.py`、`test_dxf_corner_brace_occluded_recognition.py`及上述新geometry tests：600與8×75、graph切成50仍seed、selected短supports＋root合法seed、未選tilted長support不改body frame、290固定、300/900加權offset15、direction/sign tie與entity order、2°／25mm／250/600及coverage/seam/extension/slenderness邊界。用已核准10,071-pair ledger逐pair對照資格／理由；不只驗514總數。

**5. 停止條件。** Pair漏列、重新對selected用100mm、非選geometry改frame、root evidence被mutate、合法body無工程理由消失／新gate、selection回灌造成假唯一即停。必須442舊raw physical bodies全保留＋72已核准新增，514 raw；未到D/F不得把body count當正式workflow通過。

**6. Fallback／rollback。** 入口guard不足則原root legacy；算法失敗停止Stage、不自動縮候選／改容差／清state。撤回未接線C adapter，保留A/B及原formal流程，body view自然丟棄。

**7. Observable contract。** 新core對safe scope預期改seed／weighting／body identity及候選集合，這是已核准recognition政策；正式activation前無外部變化。非CornerBrace／legacy root原行為不變。

**8. 依賴。** A/B→C；C body view供D terminal及E relationship consumers，不能把測量副本存回root tracks。

### Stage D：Terminal／ownership輸入接合（R4/R5；tasks 5.x）

**1. 模組／函式。** `corner_brace_recognition.py: _terminal_plates`的canonical finite contacts adapter；`recognition.py: _corner_brace_candidates_from_group`準備sources與body view。`corner_brace_end_plate_geometry.py: build_finite_source_graph`及`corner_brace_end_plate_ownership.py: classify_corner_brace_end_plates/anchor_end_plate_outlines/_body_support`是adapter輸入／完整proof的驗收邊界；不重寫其分類、polygon／cycle／continuation／competing host／component唯一分解算法，不改既有LRU或finite_junctions memo。

**2. 最小資料。** B bundle提供的finite carrier加interval-specific selected coverage／visible contacts view。沿所有選定區間端點對carrier coverage建立operation-local atoms，computation IDs標示實際finite interval；不是只用一個carrier ID代表所有區間，也不是拿raw covered端點補物理junction。Graph實際branch／intersection仍由既有finite graph產生。給ownership的sources、selected fragments與trace lookup須一一對得上；outside continuation原完整carrier仍在，不能裁掉以配terminal。原source handles／raw原線維持另外的trace mapping；不修改私有resolver去特判Y05。

**3. 不變行為。** Terminal contact≠ownership；兩rail finite同端錨定、完整封閉輪廓、真正板外continuation、全部支持與競爭宿主／唯一無循環分解規則照舊。Shared carrier但disjoint finite interval不產生假互斥，真正共用interval仍有原反證；所有cycles／contours保留，無hidden邊、無最小polygon捷徑。零terminal不新增body否決。

**4. Focused tests。** `test_dxf_corner_brace_end_plate_ownership.py`、`test_corner_brace_junction_reuse.py`及occluded recognition：T中段／原端點／加減covered同結果，長carrier＋hidden terminal short、outside continuation、disjoint interval同carrier、真正共享interval、同plate多host、缺邊／cycle、untraceable IDs。逐149-root完整ownership proofs；178D／18AF／19D4為31／15／25競爭bodies、unproved、0正式brace／relationship；contours不可按新count刪減。

**5. 停止條件。** Missing selected ID、丟outside continuation、carrier ID造成假conflict、靠covered端點選plate、競爭反證消失、ownership分類規則需要更改或67-brace錯誤重現即停。此Stage交付pure terminal／ownership／selection輸出；尚不接正式Review。

**6. Fallback／rollback。** Scope／metadata不足整root legacy。Proof不能完整表示則停止該canonical分支及接線，不降級成已證明ownership；可撤回D adapter，原formal流程與raw geometry不變。不改既有ownership演算法來讓adapter通過。

**7. Observable contract。** 允許已核准finite輸入表示與terminal證據變化，ownership工程政策不變；未activation無正式輸出變化。

**8. 依賴。** B/C→D；E/F的body／ownership expected依賴D。輸入adapter若需動policy必須停止回review，不能當一般細節帶過。

### Stage E：Physical identity與既有consumers（R6；tasks 6.x）

**1. 模組／函式。** `corner_brace_recognition.py: _stable_hash`的canonical-body專用payload producer（不改其他角色hash）；`corner_brace_repair.py: repair_subject_key/repair_subject_signature/_resolve_saved_references/plan_corner_brace_repair/reconstruct_saved_template_candidate/reconstruct_legacy_adopted_candidate`；`source_exclusion.py: manual_overrides_from_review_state/replay_manual_overrides/resolve_pending_manual_input`；`member_elevations.py: elevation_identity/MemberElevations.reconcile`；`review_confirmation.py: review_confirmation_signature/valid_review_confirmations`；`review_workflow.py: _recognize_staged/_rebuild_derived_state/_valid_initial_world_result/__init__/serialize_review_state`。只改真正依賴body key的分支；現有純重建/serializer若已相容只加測試，不為「完整性」改函式。

**2. 最小資料。** Scope＋exact finite physical support＋body role的私有physical payload，編進既有signature欄位；raw IDs／原handles／人工record仍是trace／authority。Legacy mapping使用每次operation既有saved converted body／source geometry／明確Waler/Strut targets，只有唯一1→1才給暫時對照；不建通用alias registry。唯一高程owner projection由Importer／staged result既有`source_elevation_bindings`傳給`MemberElevations.reconcile`，保留原值與legacy trace，不能只改local map。Confirmation仍獨立驗完整工程簽章。

Same-fingerprint cached Resume沿`_valid_initial_world_result`加最小canonical政策／當前authority-context eligibility檢查：缺proof或版本不符便拒絕舊derived cache，經既有隔離rebuild/replay；不能因fingerprint相同就直接採用舊fragment-sensitive evidence。若需runtime marker只沿`DXFImportResult`既有runtime policy欄位模式、明確排除`to_debug_dict`及serializer；不保留canonical bundle、不新增persistent cache或schema。所有source/excluded/manual/elevation context改變須重驗；真正改DXF仍先過既有fingerprint/recovery gate。

**3. 不變行為。** 人工／pending／excluded／elevation state最高；protected root仍legacy，不為驗149-root oracle而強行canonical。Legacy mapping不足／多對一／一對多時保留原record及值、pending/requires-review、阻擋該subject automatic採用／完成；不nearest／first match、重排template、改mode或直接改原manual record。Existing clear／明確重新指定／restore原語意不變，pending不能洗成active；沒有CornerBrace withdraw／新UI／API。Changed-content recovery仍不搬repair decisions。

**4. Focused tests。** `test_dxf_corner_brace_repair.py`、`test_dxf_source_exclusion.py`、`test_dxf_source_exclusion_fixture_regression.py`、`test_dxf_member_elevations.py`、`test_dxf_review_confirmation.py`、`test_dxf_review_workflow.py`、`test_dxf_review_recovery.py`。將B1 **10＋7** fixtures與104 elevations／11模板corpus轉為相鄰regression，驗record／值／alias／explicit relationships／adopted lines，不只讀取成功；兩方向authority變動、cache marker absent、pending＋excluded＋restore及fingerprint負例均覆蓋。所有修改測試只在未來獲准後執行。

**5. 停止條件。** 任一人工target／value／trace丟失或猜配、confirmation錯繼承、pending放行、scope繞過或stale Resume evidence被接受即停。若發現真實persisted payload不足且既有證據不能唯一重建，列具體缺欄位停止migration review；不設workaround、不新增schema。B1已核准，不因缺更多真實樣本重新開一般調查。

**6. Fallback／rollback。** Protected/unknown整root legacy；無唯一mapping保留原人工與值並要求review，不用legacy「成功」消掉pending。只在既有staged result／replay成功後採用；失敗丟棄candidate，live Review／Project不變。撤回尚未activation的E接線；若最終integration驗失敗，回復整個canonical route及E/F變更組，保留原saved corpus，不清state來回復。

**7. Observable contract。** 有：同physical geometry的target續接、guarded高程alias與失敗requires-review，皆已核准R6；signature encoding可變、原record／值不變。既有state版本及欄位不增，人工行為／transaction與fingerprint契約不重設。

**8. 依賴。** E可先讀已核准B1/B2 snapshot測consumer；正式接線需A–D。F及最後activation須等E全部fixtures通過，不獨立部署新signature。

### Stage F：Diagnostic producer與正式接線（R7/R8；tasks 7.x）

**1. 模組／函式。** `recognition.py: _deduplicate_candidates/_corner_brace_candidates_from_group/_refine_corner_brace_axis_intersections`；`importer.py: convert/_finalize_debug`聚合；`models.py: DXFImportResult.to_debug_dict`只在既有debug出口投影structured events，不能持久化runtime bundle或改schema。`diagnostic_projection.py`的既有Review投影作觀察邊界，沒有證明需要時不改它、不在Review UI二次過濾。

**2. 最小資料。** Operation-local typed classification：formal engineering duplicate、unresolved body interpretation、debug consolidation event。Producer先判所處stage／body_resolution／physical target；非等價unresolved pool保留全部evidence，不進generic近軸線合併而丟body。可在隔離、不可變投影上產生consolidation debug events，不能讓generic函式mutation改正式candidates。Event從既有EntityDebugInfo/debug出口輸出，不新增持久registry；formal messages以工程problem與physical subject穩定排序，來源trace保留全部handles。

**3. 不變行為。** 真正正式構件duplicate、其他roles的warning及BODY_UNRESOLVED／ownership競爭仍保留；R7適用legacy fallback的unresolved候選也不能冒稱正式構件重複，但fallback geometry不改。不按code、root或目標count事後刪警告；不搬owner、不清競爭解、不讓display ID影響排序。

**4. Focused tests。** `test_dxf_corner_brace_occluded_recognition.py`、`test_dxf_corner_brace_end_plate_ownership.py`、`test_dxf_review_items.py`、`test_dxf_review_confirmation.py`及`test_dxf_review_workflow.py`。依B2全文expected驗code／severity／owner／handles／physical subject／member subject／全文／deterministic ordering，以及514raw→513structured→60正式＋60relations→290diagnostics；不是只驗290。真other-role DUPLICATED_COMPONENT 40及DUPLICATE_ENGINEERING_COMPONENT 1保留；213 debug events為本Y05完整oracle觀察值，不是user warning KPI。Body signature opaque encoding用lossless physical payload核對，不能順便改工程文字。

**5. 停止條件。** 候選warning仍冒稱正式duplicate、非等價body／ownership反證被合併、工程warning消失／搬owner或任何未核准expected差異即停。60 formal targets與關係必須逐支對上；初版67／236／321直接失敗。B1/synthetic通過、A實際safe/fallback census可解釋且149-root oracle完整通過後，才允許未來activation review；strict本身不過此gate。

**6. Fallback／rollback。** Unknown/protected保留legacy geometry及R7正確diagnostic producer；正式接線只在既有Importer入口按scope decision分流，不新增UI開關。任何integration失敗停止整次candidate採用，保留原result/state；回復本change的接線組，不按root清錯誤或以舊golden覆蓋新契約。

**7. Observable contract。** 有：不再將候選consolidation當正式user warning，safe scope的recognition輸出採已核准新expected；diagnostic全文／順序以新oracle驗收，原始trace仍全可用。其他工程政策不變，沒有schema／UI改版。

**8. 依賴。** A–E及F producer驗證→最小正式activation接線→Y05／controls regression→最後performance／implementation verification。每次gate失敗先停該implementation stage，不擴predicates／framework補指標。

### 驗收順序、回復與review交付

本輪只規劃，**不執行以下tests／recognize／performance**。未來依次：A proof及legacy exact output → B exact-support/provenance → C完整pairs／frame及score → D完整finite ownership → E的B1全部fixtures／corpus → F全文診斷／149-root canonical branch → 正式入口safe/fallback逐root核對 → Y05第一層、Y29_test／第一層與Y1A controls → corner/repair/elevation/exclusion/confirmation/Resume／boundary regression → 正常wall-time平衡配對（保留全部樣本，無硬百分比）→ scope/diff／strict／implementation verification。

典型focused命令只供未來執行：`.venv/Scripts/python.exe -B -m unittest discover -s tests -p test_corner_brace_visible_support_scope.py -v`，geometry、evidence、ownership及各consumer用相鄰test檔逐一discover，不能從一個大整合run掩蓋Stage失敗。A接受proof/serialization/full legacy projection相等；B/C/D接受pure helper與ledger；E接受真實saved corpus及最小fixtures；F接受完整canonical correctness projection。受保護controls不強套全canonical的513/290。Golden只在相應變更另獲准並逐差異review後才更新，舊reference保留。

每Stage交付最小diff、focused結果、unchanged guard與未接線／已接線狀態，review後才進依賴Stage；不需要為資料容器、精確鍵編碼或一般呼叫接合重問產品政策。只有與核准證據直接矛盾、新policy、人工權限風險、payload不足／migration需要才停止請使用者決策。Runtime不支援scope屬正常guard fallback；邏輯bug不是任意silent fallback理由。

未來code rollback按A／B–D／E–F接線組撤回，原DXF與saved state在驗收前不改；不得以清人工／高程、改fingerprint、改schema或重寫golden作回復。若長期truth確實改變，只在最終實作驗收後更新DOMAIN／WORKFLOW／ARCHITECTURE；本輪不改。Performance不作新產品政策的理由，也不加入其他cache。
