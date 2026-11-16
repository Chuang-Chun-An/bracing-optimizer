# support-adjacency Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「v2 DXF 新匯入支撐必須建立可編輯初始分區」、「群組幾何不得要求支撐縱向重疊」及「相鄰 Jack 必須不分區域比較投影間距」。
- **P1 實作前閱讀**：同向、SharedLayoutGroup physical lane facts、Phase2、人工、minimum 及 diagnostics；投影數值、局部資料與成果來源讀 `../support-common-regions/spec.md`。
- **P2 需要時再讀**：Main edits、failure preservation 及 unrelated behavior；Jack／必要接點讀 `../support-jack-configuration/spec.md` 與 `../support-required-joints/spec.md`。Waler 及 DXF member recognition 可先跳過。
- **規則分類**：有效軸線、5°、同向、橫向排序與全 physical pair spacing >=500 mm 是 Engineering Hard Constraints；普通支撐不要求共同重疊，shared 內部 5 mm 與局部 invariants 保留。自動 local targets 是搜尋條件，人工豁免；來源 marker、local／projection 分離與 None 是資料契約，不調整 Phase1 評分或 RequiredJoints station。

- **P1 單支重算實作前閱讀**：最後三條「單支重算須在已勾集合尋找最近鄰支」「單支重算不得任意挑選多個已勾鄰支方案」「局部鄰支選擇與實體比較範圍必須分開」；操作與保存讀 [單支重算規格](../single-support-reoptimization/spec.md)。只處理整組求解或人工編輯時，可先跳過這三條。

- **歷史說明**：Purpose 中「新 DXF 支撐留白」保留舊背景；全新 v2 依本檔初始分區條款，legacy／v1 維持留白。

## Purpose

定義使用者依設計圖指定 Support Zoning、新 DXF 支撐留白、同組長短及錯開幾何驗證、與輸入順序無關的相鄰 units，以及求解、人工修改、minimum與diagnostics共用的現場 Jack 投影比較。雙路以一個layout unit保留全部physical lane facts，歷史成果附比較來源限定。

## Requirements

### Requirement: Main Zoning edits shall remain user-controlled

Main SHALL 保存使用者依設計圖、材料及斷面指定的Zoning，不依幾何、Waler identities、材料或Project順序重新分組。編輯／保存／載入 SHALL 允許暫時無效與未分組資料，求解幾何與每支局部目標檢查延後到求解輸入建立；其他row／shared基本驗證保持。沒有重疊或ordinary跨支撐targets不同 SHALL 不再是求解錯誤。

#### Scenario: User-defined Zoning is retained in Main

- **WHEN** 使用者改派Zoning、改材料或存檔重開
- **THEN** SHALL 保留明確membership，不自動恢復DXF建議或重分

#### Scenario: Editing and saving do not enforce solver geometry tolerance

- **WHEN** 同組方向超差／混向、暫時未分組、普通支撐無重疊或各自local targets不同
- **THEN** Main SHALL 允許編輯與保存；求解只檢查仍適用的geometry／local規則，不要求重疊或跨ordinary target一致

#### Scenario: Solver validates the current Project grouping

- **WHEN** 使用者選非空Zoning求解
- **THEN** SHALL 以當下membership驗證，不重新執行DXF或材料分組

### Requirement: Common directions shall be derived deterministically from the full zoning geometry

合法 Zoning 的 common Strut direction SHALL 由全組 physical Strut geometry 建立，並 SHALL 將等價的 Start／End 反轉視為同一無方向性 axis。Row direction SHALL 為 common Strut direction 的垂直方向。二者的建立 SHALL NOT 依賴第一筆 Project row、UI order、optimization order 或 `SharedLayoutGroup` 第一次出現的位置。

#### Scenario: Reordered rows produce the same direction semantics

- **WHEN** 同一組 Project geometry 以不同 Project／UI／input row order 提供
- **THEN** 系統 SHALL 產生相同的 common undirected Strut direction 與等價 row direction

#### Scenario: Reversed endpoints preserve transverse geometry

- **WHEN** 一支或多支 Struts 的 Start 與 End 交換，但實際線段 geometry 不變
- **THEN** 系統 SHALL 保持相同的橫向 adjacency semantics

### Requirement: Adjacency units shall use geometry-defined representative positions

普通 Strut SHALL 形成一個 adjacency unit，且其 representative position SHALL 為 axis midpoint。合法 `SharedLayoutGroup` 的兩支 lanes SHALL 共同形成一個 adjacency unit，其 representative position SHALL 為兩支 lane axis midpoints 的幾何中心。

#### Scenario: Normal Strut uses its axis midpoint

- **WHEN** 系統建立普通 Strut 的 adjacency unit
- **THEN** representative position SHALL 等於 axis Start 與 End 的 midpoint
- **AND** SHALL NOT 使用 `FromWaler` endpoint、`ToWaler` endpoint 或其他 endpoint-based 位置

#### Scenario: Shared layout group uses the center of both lane midpoints

- **WHEN** 系統建立一個由兩支 lanes 構成的 `SharedLayoutGroup` unit
- **THEN** 兩支 lanes SHALL 在 adjacency ordering 中只產生一個 unit
- **AND** group representative position SHALL 等於兩支 lane midpoints 的幾何中心
- **AND** 交換兩支 lanes 的 row order SHALL NOT 改變 representative position

#### Scenario: All shared lanes remain physical members

- **WHEN** `SharedLayoutGroup` 被建立為一個 adjacency unit
- **THEN** 系統 SHALL 保留兩支 lanes 各自的 Strut identity
- **AND** SHALL 將兩支 Struts 的材料用量分別計數
- **AND** SHALL 繼續要求兩支 lanes 共用 ordered piece layout

### Requirement: Unit ordering and adjacency shall be geometry-based

系統 SHALL 將每個 adjacency unit 的 representative position 投影至 row direction，依 projection 建立 deterministic linear order，並只將排序後的 consecutive units 建立為 adjacency pairs。Project row order、UI order、`SupportConfig` order、Phase 1 candidate order、StrutID 與 group first occurrence SHALL NOT 作為工程排序依據或 fallback。

#### Scenario: Three or more units use only consecutive geometry pairs

- **WHEN** geometry projection order 為 `U1, U2, U3, U4`
- **THEN** adjacency pairs SHALL 為 `U1 ↔ U2`、`U2 ↔ U3` 與 `U3 ↔ U4`
- **AND** SHALL NOT 額外建立 `U1 ↔ U3`、`U1 ↔ U4` 或 `U2 ↔ U4`

#### Scenario: Row reordering preserves adjacency pairs

- **WHEN** 相同 Project geometry 的三個以上 units 以不同 row／UI／input order 提供
- **THEN** 系統 SHALL 產生相同的 adjacency pair set

#### Scenario: Reversing row direction preserves the engineering pair set

- **WHEN** deterministic row direction 的表示方向整體反轉
- **THEN** unit traversal order MAY 整體反轉
- **AND** unordered adjacency pair set SHALL 保持相同

### Requirement: Ambiguous transverse projections shall be rejected

任兩個不同 adjacency units 的 projection difference `<= 1 mm` SHALL 被視為 transverse geometry ambiguous，並 SHALL 使整個 Zoning geometry invalid。系統 SHALL NOT 使用 row order、UI order、input index、StrutID 或其他 secondary tie-break 強行排序。

#### Scenario: Projection below the tolerance is invalid

- **WHEN** 兩個不同 adjacency units 的 projection difference `< 1 mm`
- **THEN** 系統 SHALL 拒絕該 Zoning
- **AND** SHALL NOT 進入 Phase 2

#### Scenario: Projection exactly at the tolerance is invalid

- **WHEN** 兩個不同 adjacency units 的 projection difference `= 1 mm`
- **THEN** 系統 SHALL 拒絕該 Zoning
- **AND** SHALL NOT 使用任何 fallback order

#### Scenario: Projection above the tolerance passes the tie rule

- **WHEN** 所有不同 adjacency units 的 projection difference `> 1 mm`
- **THEN** 系統 SHALL 將該 Zoning 視為通過 projection-tie validation
- **AND** 仍 SHALL 驗證其他 Zoning geometry rules

#### Scenario: Shared lanes do not tie with each other

- **WHEN** 兩支 lanes 屬於同一 `SharedLayoutGroup`
- **THEN** 系統 SHALL 先將它們建立為一個 adjacency unit
- **AND** SHALL NOT 在組內套用跨 unit 的 `1 mm` projection-tie rule

### Requirement: SharedLayoutGroup shall expose physical lane Jack facts within one unit

SharedLayoutGroup SHALL 保留兩lane同ordered pieces、全部對應local centers一致、merged piles local region及正式relationship invariants；任一不一致 SHALL 拒絕assembly，不能平均修復。Shared仍一個input／candidate／adjacency unit，對外每physical lane每actual Jack一份fact，使用各自世界中心投影，不用代表點、第一lane、平均總長或target替代。兩lane投影不同 SHALL NOT 本身造成拒絕。共同柱列／mapping／coverage交集不再是比較前提；finite invalid人工center沿既有B契約計q及coverage metadata，不新增range hard gate。代表點只供橫向排序，local merged piles及材料兩實體layouts保持。每external boundary只建立一次、內含全部physical Cartesian pairs；shared內部不互查一般500mm，不加transition／penalty或重複材料。

#### Scenario: Shared Jack mismatch is an invariant violation

- **WHEN** 任一對應shared Jack local centers不一致，包括只第二個不同
- **THEN** SHALL 拒絕assembly，不平均或只取第一lane

#### Scenario: Shared group region uses merged pile centers

- **WHEN** shared local invariants成立
- **THEN** local regions SHALL 仍由完整merged piles決定；projection只用各lane世界幾何，不建comparison regions；lane order不改facts

#### Scenario: Lane length difference does not define the group region

- **WHEN** shared lanes通過既有自身同形條件且實長略不同
- **THEN** SHALL 不以平均長度重新定local region或縮放Jack投影；不要求一個代表共同區域

#### Scenario: Internal shared lanes do not form an adjacency boundary

- **WHEN** 兩lane屬同一SharedLayoutGroup
- **THEN** SHALL 不建內部500mm pair或內部region penalty

#### Scenario: External group boundaries are counted once

- **WHEN** unit order為A、G、B且G是shared
- **THEN** SHALL 僅建A↔G、G↔B，各boundary含全部physical Cartesian pairs；材料仍兩lane

#### Scenario: 第二個共同位置不一致

- **WHEN** shared第一個local center相同但第二個不同
- **THEN** SHALL 回SHARED_JACK_INVARIANT_VIOLATION並指出第二支完整facts，不採用平均位置或新result

#### Scenario: 雙路雙 Jack 對外不重複

- **WHEN** shared兩lane各2Jack與普通unit相鄰
- **THEN** SHALL 保留4physical facts並與外部全部Jack全積比較，每identity pair一次；材料四Jack且無內部pair

#### Scenario: 雙路對應 Jack 跨共同區域不新增拒絕

- **WHEN** 人工shared local invariants成立，對應Jack實際位置位於原共同柱列兩側
- **THEN** SHALL 保持共用layout並全部逐lane比較；不建立共同區域或SHARED_JACK_COMMON_REGION_INCONSISTENT，完整可評估invalid仍可按既有政策確認保存

#### Scenario: 最短實體距離不能被平均代表位置放大

- **WHEN** 純comparison fixture shared投影4300／4400、外部4850，原plane4350
- **THEN** SHALL 比較550及450，minimum450且spacing失敗；不使用plane或平均4350，lane reorder不改結果，也不宣稱其他local工程條件已通過

#### Scenario: 兩個雙路相鄰仍只有一個 boundary

- **WHEN** 相鄰shared各兩lane每lane一Jack，不論local regions
- **THEN** SHALL 建一boundary、4physical pairs；minimum取全部，不增內部pair／transition或重複材料

### Requirement: Jack region consistency shall use the same adjacency pairs

Region penalty component SHALL 維持0，不因local targets或actual regions不同加preference、hard gate或調權重。比較pairs SHALL 與幾何consecutive boundaries及全部physical Cartesian product一致；spacing仍獨立要求>=500mm。

#### Scenario: Region penalty follows geometry adjacency

- **WHEN** 重算global solution
- **THEN** comparison records SHALL 來自geometry boundaries全部physical pairs，region penalty=0

#### Scenario: Shared group region penalty is not duplicated

- **WHEN** shared與外部unit相鄰
- **THEN** SHALL 不因展開lane重複加入penalty或boundary

#### Scenario: 人工跨區仍沒有區域懲罰

- **WHEN** 人工相鄰units使用彼此不同或不符合自動目標的local actual regions
- **THEN** SHALL 全部比較實際投影間距且region penalty=0，不因區域不同單獨invalid；間距及其他工程規則照常檢查

### Requirement: Phase 2 shall consume the geometry adjacency contract

Phase2 SHALL 消費當前Project geometry的ordered units、consecutive pairs及投影frame，不要求共同柱列／region contract。Algorithms MUST NOT 從rows、flattened plans、IDs或區域重猜鄰居。local cached candidates SHALL 每operation以當下geometry重建physical projection facts；所有搜尋階段／fallback使用同一全pair語意。

#### Scenario: Row reorder does not alter Phase 2 engineering results

- **WHEN** 相同geometry只重排rows
- **THEN** adjacency、投影spacing verdict與zero region penalty SHALL 等價，不受不存在的共同目標mapping影響

#### Scenario: Shared member expansion does not create extra transitions

- **WHEN** shared保留兩physical plans
- **THEN** SHALL 不從flattened list建立shared內部或重複external transitions

#### Scenario: Search stages use the same adjacency

- **WHEN** cache命中或search升級階段
- **THEN** SHALL 使用本次frame及全部physical pairs，不沿用別次operation facts或恢復同區filter

### Requirement: Manual support editing shall reuse geometry adjacency

人工全域重算、neighbor與分析 SHALL 使用同一當前geometry／投影全pair語意。Angle／signed／tie／無效axis／shared invariant／numeric不可評估 SHALL 拒絕staging並保留正式結果；無共同重疊、柱列或target mapping不再是錯誤。自動local targets不是manual hard constraint；可解析finite engineering-invalid布局仍按既有confirm／cancel／stale／no-op政策保存。既有人工結果不被cache／readonly／Load／Save／export覆寫，只有明確input invalidation或完整新結果提交可改正式狀態。

#### Scenario: Manual recalculation uses the initial-solve pair set

- **WHEN** 人工實際修改後重新stage全組
- **THEN** SHALL 使用相同current geometry boundaries及全部physical projected pairs，不用flattened order或同區filter

#### Scenario: Manual neighbors are external unit neighbors

- **WHEN** 檢視shared或普通支撐neighbor
- **THEN** SHALL 報external unit，列兩端local及projected facts，不把partner lane當一般spacing neighbor

#### Scenario: Invalid manual adjacency is not committed

- **WHEN** 無法建立保留的有效幾何／shared invariant或numeric認證失敗
- **THEN** SHALL 拒絕staging並保留committed result；無重疊本身不拒絕

#### Scenario: 人工移動第二支必須使用實際區域

- **WHEN** 使用者移動第二Jack到新local actual region且staging完整可計算
- **THEN** SHALL 由全部placements重建全部投影pairs；不符合自動target本身不invalid，spacing不足仍走engineering-invalid確認政策

### Requirement: Validation failure shall preserve the committed result

geometry、每支local target或shared invariant的求解前失敗 SHALL 不更新input、Zoning、results（含來源marker）、candidate cache、dirty及其他正式state；原有result保留，無result仍No Result。前置檢查 SHALL 在local candidates／cache使用前完成，不能改目標、補marker、保留部分候選或row-order fallback掩蓋。共同映射／strict跨ordinary目標／正長重疊已退役，不得再以此拒絕。cancel／stale／部分評估亦不升級成果。

RequiredJoints已證明的預檢失敗 SHALL 在cache key／lookup、生成及Phase2前停止。非空required contexts自動缺候選、shared交集或Phase2失敗 SHALL 沿既有guard不採用invalid／無限制fallback，丟棄當次staged cache updates；即使已完成comparisons也不授權提交此自動失敗或marker。人工可完整評估的required engineering-invalid仍依原確認政策，不與自動失敗混同。

#### Scenario: Previous result survives geometry validation failure

- **WHEN** 有正式結果，新求解因仍適用的群組／local前置檢查失敗
- **THEN** SHALL 原樣保留result／cache／input，不commit部分新結果；不把已取消的共同mapping當檢查失敗

#### Scenario: No-result state remains unchanged after validation failure

- **WHEN** 沒有正式結果，新求解前置檢查失敗
- **THEN** SHALL 維持No Result，Phase1／Phase2均未執行

#### Scenario: 必要接點自動失敗不因共同比較完成而採用

- **WHEN** 非空required contexts的自動搜尋缺候選、無shared交集或Phase2失敗，即使部分新投影comparisons已算完
- **THEN** SHALL 不採用invalid fallback或提交部分result／cache／marker，保留開始時狀態；完整可評估人工required-invalid仍可按既有確認流程保存

### Requirement: Existing unrelated solver behavior shall remain unchanged

本change SHALL 只移除共同重疊／共同區域與跨支撐自動target契約，改外部全physical投影pairs及來源版本。前置1／2Jack local generation／region formula／boundary、材料／joint／Shim／Gap legality、候選容量／seed／stages／材料比例、schema4、editor transaction及DXF空Zoning政策 SHALL 維持。不新增物理柱位避讓或region penalty；新global可因全pairs而改變，不保證舊global score等價。RequiredJoints完成版的逐lane evaluator、own／partner完整contexts、required_joints_nominal_v1 cache identity、issue priority／metadata、三槽stale與row contract SHALL 不變。DXF新row三空槽及geometry update保留RequiredJoints不變。

#### Scenario: 共同投影保留必要接點完成後的局部搜尋

- **WHEN** 普通／shared、單／雙Jack及空／非空RequiredJoints使用相同完整local inputs進新projection wrapper
- **THEN** local candidates／pieces／centers／regions／scores／retained order SHALL 與必要接點完成版相同，兩lane三槽／contexts不遺失；只取消後置common target filter並改external comparisons

#### Scenario: General DXF recognition remains unchanged

- **WHEN** DXF建立新rows或更新geometry
- **THEN** member identities、geometry、Column／Beam associations、accepted shared relationships及RequiredJoints保存 SHALL 保持既有語意；Zoning仍不自動分類

#### Scenario: Existing Jack region rule is preserved

- **WHEN** 評估單支local region
- **THEN** SHALL 沿原柱位切區及邊界公式，不建立或回寫comparison region

#### Scenario: Phase 1 and persistence contracts remain unchanged

- **WHEN** 本change實作並產生新結果
- **THEN** Phase1及schema4 SHALL 保持，不增schema migration／調參；新來源只在既有diagnostics，Save/version label不升級語意

### Requirement: 同一 Zoning 的 From→To 必須同向才可求解

每次自動求解及相關人工changed重算／neighbor／analysis建立adjacency時，系統 SHALL 檢查Zoning全部physical Struts的From→To（含每shared lane）。近似平行且全組同向 SHALL 接受，全組一起反向亦接受；混向 SHALL 以ZONING_DIRECTION_INCONSISTENT拒絕，不自動反轉任何endpoints／Waler IDs／local stations／targets／pieces。不同Zoning獨立，不要求普通支撐同Waler pair。此gate SHALL 在Phase1／cache使用／Phase2前，無neighbor、零Jack、區域不同或shared內部spacing豁免不豁免方向檢查。Angle<=5°／tie規則保留、普通長差無5mm限制、shared內部<=5mm保留；不再要求共同重疊／plane mapping。失敗 SHALL 保留input／result／cache／DXF／path／dirty，不產fallback或commit draft；diagnostics含Zoning、Strut IDs、From／To Waler IDs、有向axis與統一方向指引。Main保存及schema4 Open SHALL 不套此求解gate、不修改saved verdict／marker；明確input修改仍走既有invalidation，DXF canonical endpoint mapping不改。

#### Scenario: 混合方向先拒絕求解

- **WHEN** 同一Zoning一支左→右另一支右→左，其他無向條件有效
- **THEN** SHALL 拒絕並指出Strut及From／To，Phase1／Phase2／fallback不執行；input／result／cache／DXF／path／dirty不變

#### Scenario: 全組同向可朝任一邊

- **WHEN** 全組physical axes同向，包括全組右→左
- **THEN** SHALL 通過有向gate，不依第一row決定canonical方向；local資料不改，實際投影依完整frame

#### Scenario: 不同圍令ID不等於方向衝突

- **WHEN** 普通相鄰Struts連接不同Waler IDs但axes同向且其餘條件有效
- **THEN** SHALL 接受，不按ID文字判方向；shared內部精確relationship規則保持

#### Scenario: 不同區域仍須統一方向

- **WHEN** 同一Zoning local regions不同或某側零Jack但axes混向
- **THEN** SHALL 拒絕，不以無pair／None minimum豁免方向gate

#### Scenario: Shared lanes及外部支撐共同檢查

- **WHEN** 某shared lane與組內其他physical Struts反向，即使只有一shared unit
- **THEN** SHALL 拒絕，row／lane reorder不改identity；source反向經既有canonical mapping後Project同向則不拒絕

#### Scenario: 不同Zoning方向互不限制

- **WHEN** Zoning A全左→右、B全右→左
- **THEN** SHALL 分別通過；單一普通Strut自然通過方向gate但仍檢查其他geometry

#### Scenario: 人工重算共用拒絕語意

- **WHEN** 人工changed staging／neighbor／analysis建立混向Zoning contract
- **THEN** SHALL 回相同gate failure、保留committed結果，不當可確認的一般spacing invalid

#### Scenario: 保存與載入不套用方向求解gate

- **WHEN** 混向Project及saved results符合schema4既有結構／projection契約
- **THEN** SHALL 可保存／載入且不重算／反轉；下次明確求解或changed全域重算仍拒絕混向

#### Scenario: 同向長短普通支撐不被方向gate重新擋下

- **WHEN** 同向普通支撐長差>5mm，符合angle／sorting，無共同重疊或common target對應
- **THEN** SHALL 通過相關geometry並繼續各自local target搜尋；shared自身長差>5mm仍拒絕

### Requirement: v2 DXF 新匯入支撐必須建立可編輯初始分區

全新 v2 DXF Review SHALL 對來源可靠的 Strut 自動建立一般可編輯的非空分區與對應空材料型式，在 Review 發布時即可供設定與正式匯入使用，不要求等到完成匯入才分區，也不增加初始分區確認狀態。legacy／v1 新匯入及非本 capability 範圍的既有資料 SHALL 維持原行為。

普通支撐自動同區的方向資格 SHALL 使用全組任兩 physical axes 的無方向性夾角 `<= 5°`，含等號；超出者 MUST NOT 自動同區。SHALL 依完整候選集合計算共同方向及橫向投影，檢查原 `<= 1 mm` ordering tie；MUST NOT 依 DXF entity order、顯示 S 編號、端點正反、第一筆列或 tie 時仍存在的陣列順序決定 membership。1 mm SHALL 只用於排序歧義，不是構件重複判定或分群距離。原數值精度政策維持。

初始分組 SHALL 依以下三層處理。第一層只採可靠正式 same-elevation topology：已通過目前 identity／finite geometry 資格的兩端 Waler subjects；若採 chain 等價，必須有可靠 chain mapping。非空 From／To 字串、顯示 Waler ID、provisional nearest Waler、contact-face outcome、未解 competing candidates、planar side-only 或跨高程判側 relation MUST NOT 當作可靠 topology。相同正式 subjects 的 pair 比較不受 From／To 反向影響；不同 subjects 沒有可驗證 chain mapping 時 SHALL 視為 topology 不足，不猜等價。明確不同可靠 pairs SHALL 分區；同 pair 還須通過全組方向與唯一排序。

第二層在 topology 不足時 SHALL 僅用既有方向資格與 unit 投影 facts。完整候選集合全組 <=5°、可唯一形成橫向順序且沒有互斥歸屬時，SHALL 可形成共同初始區；這只是一份可編輯建議，不是工程上已證明同排。唯一 ordering MUST NOT 單獨被當作 membership 證明。候選範圍與歸屬不得以 proximity heuristic 建立，也不得為了取得合格子集任意切段或挑選較近的群。若未知 unit 可同時加入兩個互斥候選區，SHALL 保守自行成區，不選第一個／最近者／多數者。

第三層對 tie、非唯一方向分組或其他 competing assignment，SHALL 讓無法唯一歸屬的 units 自行成區。可以保守地將整個未能證明唯一的候選範圍分為單 units，不要求最少區數或最大合併率；其餘要合併的集合仍須重新通過完整資格。方向相容的傳遞閉包 MUST NOT 取代全組 pairwise 檢核；0°／4°／8° 且無其他可靠區分 facts 時 SHALL 各 unit 自行成區，不從 `{0,4}`／`{4,8}` 任選一組。可靠孤立 Strut SHALL 有自己的正常初始區，真正無法辨識的 Strut 不得以分區假造正式構件。

所有層級 MUST NOT 因普通支撐長度不同、縱向無重疊或單純相隔較遠而拆組；不得恢復歷史 `length difference <= 5 mm`，也不得引入 maximum gap／spacing、nearest-neighbor distance、density、connected-component distance、bbox overlap、pitch、gap factor、重疊比或額外 proximity tolerance。拓樸不足可導致較多 zones，不得為了分得漂亮猜測合併。

只有已正式接受的 SharedLayoutGroup 兩 lane SHALL 作不可拆 initial unit；其代表位置沿現有 physical unit 語意，以 lane 中點平均計算。未正式接受／pending pair 的可靠 Struts SHALL 各作普通 units，保留原問題；MUST NOT 因初始化接受 pair、建立／修復 group、改 partner／origin、反轉 lane、改 ordered layout 或放寬 Jack／Shim／RequiredJoint 及 shared 內部工程資格。

初始化後分區 SHALL 是一般使用者資料。編輯、重辨識、保存／開啟或重新求解 MUST NOT 自動恢復初始分組。Append SHALL 保留既有 rows，只交接本批設定；Replace SHALL 採用本次設定。沒有必要新增自動分組警告；正式幾何、來源與計算錯誤 SHALL 依原規則回報。Solver SHALL 仍以當下 membership 執行同向、排序、Jack、雙路及材料準備檢核，不因自動分區保證有解。

#### Scenario: 初次 Replace 已有分區
- **WHEN** 全新 v2 Review 的兩支支撐方向與橫向次序合格、同一 Waler-chain pair，使用者未開設定視窗便完成必要確認後 Replace
- **THEN** 兩支 SHALL 已在相同非空初始分區，型式存在而材料空白，無額外預設確認

#### Scenario: 長短及縱向錯開仍可同區
- **WHEN** 同排普通支撐長差大於 5 mm、縱向不重疊，但全組方向與橫向次序合格
- **THEN** SHALL 可自動同區，不套用舊等長或共同重疊門檻；計算仍按當前規則驗證

#### Scenario: 角度及投影邊界
- **WHEN** 全組最大無方向夾角分別為 5.000°、5.001°，或兩個獨立 unit 的橫向投影差分別為 1.000、1.001 mm
- **THEN** 5.000° SHALL 通過角度 gate，5.001° 不通過；1.000 mm SHALL 不任選順序，1.001 mm 可進一步依其餘條件分組
- **AND** 原幾何數值精度政策維持，不以顯示取整判定

#### Scenario: 不同排與不確定歸屬
- **WHEN** 平行支撐有可靠正式不同 Waler-chain pairs，或一支缺 topology 的 unit 同時符合兩個互斥候選區
- **THEN** 前者 SHALL 分區，後者自行成區；不依最近、橫向間距、處理順序或多數票選一區，亦不增加僅說明自動預設的提醒

#### Scenario: 沒有 topology 但完整幾何集合唯一
- **WHEN** 四支可靠 Struts 無可靠 topology，完整集合全組方向相容、unit 橫向排序唯一，且沒有 competing assignment
- **THEN** SHALL 可作同一初始區，不要求新增距離、長度、縱向重疊或密度條件
- **AND** 此 membership 只是一般可編輯初始設定，不代表正式工程同排 authority

#### Scenario: 兩群很遠仍不以距離拆分
- **WHEN** 無 topology 的 S1／S2 與 S3／S4 全組方向相容、投影排序唯一且無 competing assignment，只是兩群相隔很遠
- **THEN** SHALL 可同一初始區；單純增減群間距而不改上述資格時，不得用隱含 gap／nearest cluster 將其拆成兩區

#### Scenario: Projection tie 不以縱向位置解開
- **WHEN** 兩個獨立 units 的橫向 projection 差 <=1 mm，即使其縱向相隔很遠
- **THEN** SHALL 保守各自成區，不用縱向位置、ID 或輸入順序硬排；不得把此 tie 說成兩支構件重複

#### Scenario: 方向鏈無唯一分組時各自成區
- **WHEN** 三個 units 方向為 0°／4°／8°，相鄰方向相容但全組超過 5°，且無其他可靠 facts 區分兩種互斥合併
- **THEN** SHALL 形成三個單 unit 初始區，不 chain merge，也不任選 `{0,4}` 或 `{4,8}`

#### Scenario: 判側證據不得成為分區 topology
- **WHEN** 100 mm 圍令由 0 mm 支撐的 planar side-only relation 成功選面，但兩者沒有正式同高程連接
- **THEN** 該 relation MUST NOT 生成支撐的 Waler-chain pair，D4 SHALL 將其視為 topology 不足，只能依其餘既有方向／排序資格或單 unit fallback

#### Scenario: Y1A 由可靠正式 pair 直接分區
- **WHEN** 正式辨識的 Y1A S1～S15 全部指向 W3→W2、全組方向 `(0,1)`、橫向排序 S15…S1 唯一且無 tie
- **THEN** SHALL 形成同一初始支撐區，不需要 topology-missing spatial heuristic，也不使用 5000 mm fixture 間距作通用門檻

#### Scenario: 雙路與孤立支撐
- **WHEN** 初次結果有正式接受雙路 pair 及一支可靠孤立 Strut
- **THEN** 雙路兩 lane SHALL 保持同一非空區及完整 pair 身分，孤立支撐取得自己的正常區；不隱含接受 pending pair

#### Scenario: 重排與端點反向
- **WHEN** 同一新來源幾何的 entity／集合順序或任一 axis start/end 反向，但幾何與正式關係等價
- **THEN** 初始分區的工程 membership SHALL 等價；MUST NOT 為符合 Solver 同向條件而偷偷改 member 端點

#### Scenario: Append 與人工修改
- **WHEN** 原 Project 已有使用者分區，新 v2 Review Append；或使用者修改本批分區後重辨識／保存重開
- **THEN** 舊 membership 及已接受的新 membership SHALL 保留，不與預設同名區自動合併、不回復自動分區

#### Scenario: 非新模式保持未分區
- **WHEN** legacy／v1 DXF 匯入，或使用者明確將現有支撐移出分區
- **THEN** SHALL 保留原未分區行為與原計算 gate，不把空字串當自動初始群組



#### Scenario: 完成匯入仍不自動分區
- **WHEN** legacy／v1 使用者完成 Review，或 v2 使用者完成已在初次辨識發布時建立且可能已編輯的分區
- **THEN** legacy／v1 新 rows SHALL 仍留白；v2 SHALL 使用目前 accepted membership，完成動作本身不再執行另一次初始分區或繼承舊幾何分組

#### Scenario: Append 保留舊分組
- **WHEN** 原 Project 已有 Z1、Z2，另以 Append 匯入新支撐
- **THEN** 原 rows 的名稱及 membership SHALL 不變；v2 新 rows 使用本批初始化／使用者修改後分區，legacy／v1 新 rows 依原規則留白，不與既有同名區偷偷合併

#### Scenario: 雙路關係保留但分區不猜測
- **WHEN** 完成匯入包含已接受的 SharedLayoutGroup
- **THEN** SHALL 保留兩 lane IDs、shared relationship、canonical mapping 及 constraint association；新 v2 初始兩 lane 同區，已有人工改派不被初始化覆蓋，legacy／v1 依原規則留白；不以分區推測或改造 pair

#### Scenario: 未分組不阻擋已分組求解
- **WHEN** 有未分組 rows 及合法的 Z1，使用者選擇 Z1 求解，其他既有全案資格已成立
- **THEN** 只有 Z1 rows SHALL 參與該次求解；若全部 rows 皆未分組，Main SHALL 顯示先指定分區的指引，不建立空字串群組

### Requirement: 歷史 spacing 成果不得冒充共同評估

載入已有Support result SHALL 逐item區分legacy-or-unknown、common-regions-v1、projected-spacing-v1及其saved evidence狀態；MUST NOT 以schema4、local region_id、stored valid／minimum推稱已完成新全部投影pair評估。v1與legacy的current新規則verdict／minimum／records SHALL unavailable，除非另外明確readonly trial。歷史工程值及U1顯示／匯出 SHALL 保留並附各自來源，無需先重算或新增確認。只有完整auto或實改manual提交可寫新來源；no-op／Load／Save／export不改metadata／時間／dirty。

#### Scenario: 舊距離不能填入新 minimum

- **WHEN** legacy或v1歷史成果有stored minimum數字
- **THEN** SHALL 保存原值作歷史呈現，不填成新全pair minimum或稱current規則已驗證

#### Scenario: geometry 無法建立時保留歷史快照

- **WHEN** 當前geometry無法建立而使用者檢視歷史成果或明確trial
- **THEN** SHALL 保留saved snapshot；trial以geometry-unevaluable區分，不補pair／minimum或改valid

#### Scenario: 看過 Editor 不升級歷史 spacing

- **WHEN** 使用者開啟／取消／同值確認歷史Editor
- **THEN** SHALL 按no-op保留原來源／comparisons／metadata／時間／dirty，不因看過投影分析升級

#### Scenario: 舊 spacing 判定可匯出但不成為共同判定

- **WHEN** legacy或v1歷史spacing成果被匯出
- **THEN** SHALL 沿U1輸出原工程值及來源，不宣稱新投影規則已驗證；Waler與未被更新的其他Zoning不受影響

### Requirement: 群組幾何不得要求支撐縱向重疊

Engineering Hard Constraint：系統 SHALL 接受普通同組支撐長短不同、兩端錯開、完全分離或僅端點接觸，不要求全組positive overlap或任意兩支重疊。群組 SHALL 仍驗證finite非零axes、無向pairwise angle<=5°、From→To同向、既有完整群組方向／代表點／橫向相鄰排序及projection tie<=1mm拒絕。普通長差 SHALL 無5mm上限；同一SharedLayoutGroup內部長差<=5mm與既有辨識／relationship條件 SHALL 保留。新frame建立 MUST NOT 因共同重疊或柱列／區域映射失敗而拒絕；自動幾何失敗仍在Phase1／cache前拒絕並保留正式狀態。

#### Scenario: 沒有共同交集仍可進入局部搜尋

- **WHEN** 平行同向普通支撐涵蓋0～10000與12000～20000mm，橫向排序無tie且其他既有條件成立
- **THEN** SHALL 通過群組幾何並各自搜尋local targets；不產生ZONING_NO_COMMON_OVERLAP或因overlap精密計算拒絕

#### Scenario: 端點接觸與鏈狀重疊不構成新gate

- **WHEN** 同組僅endpoint-only contact，或三支只有鏈狀pairwise overlap而無全組交集
- **THEN** SHALL 不要求任何共同交集；相鄰關係仍依橫向unit order

#### Scenario: 角度與橫向tie邊界保留

- **WHEN** 無重疊支撐的軸角正好5°／大於5°，或橫向代表投影差<=1mm
- **THEN** SHALL 接受angle=5°且其他條件有效的群組；angle>5°或tie<=1mm仍拒絕，不以取消overlap豁免

#### Scenario: 普通與雙路長差分別處理

- **WHEN** 普通支撐長差超過5mm，或同一shared兩lane長差超過5mm
- **THEN** SHALL 不因普通長差拒絕；shared內部仍依既有同形條件拒絕

#### Scenario: 無效軸線不能因取消重疊而通過

- **WHEN** 群組含零長或非finite正式axis
- **THEN** SHALL 在局部生成及cache使用前拒絕，保留原input／result／cache／path／dirty

### Requirement: 相鄰 Jack 必須不分區域比較投影間距

Engineering Hard Constraint：每個相鄰unit boundary SHALL 比較兩端全部actual physical Jack facts的Cartesian product，不依local／歷史共同region、target或Jack ordinal篩選。距離 SHALL 為兩實際世界中心在同一共同支撐方向上的投影座標差之絕對值，要求>=500mm（=500接受、499.9失敗）。MUST NOT 使用raw local差、總長比例或2D Euclidean距離。普通／shared、單／雙Jack、自動各搜尋階段／fallback／人工／summary SHALL 共用同一pair語意；非相鄰units與shared內部不建立一般500mm pair。

#### Scenario: 不同局部區仍比較

- **WHEN** 相鄰Jack分屬local1及local3，投影中心相距450mm
- **THEN** SHALL 比較並判spacing違規，不以區域不同跳過

#### Scenario: 相同局部區不代表距離合法

- **WHEN** 兩支都選local2，但投影中心距離499.9mm
- **THEN** SHALL 比較且失敗；區號相同不放寬門檻

#### Scenario: 起點錯開而投影正好500

- **WHEN** 平行A起點0／local6000，B起點2000／local4500
- **THEN** SHALL 使用6000與6500的投影位置並接受500mm，不以local差1500判定

#### Scenario: 橫向支撐距離不能替代Jack投影間距

- **WHEN** 平行支撐橫向相隔6000mm而Jack投影位置相同
- **THEN** SHALL 得距離0並判spacing失敗，不能用Euclidean距離6000放行

#### Scenario: 一支對兩支比較全部實體

- **WHEN** 相鄰普通unit分別有1及2個Jack，投影位置1000對1400及3000
- **THEN** SHALL 有2pairs、minimum400並失敗，不只按ordinal比較其中一組

#### Scenario: 兩支對兩支沒有區域過濾

- **WHEN** 相鄰普通units各有2Jack，不同local regions，全部投影差皆>=500
- **THEN** SHALL 有4pairs且spacing通過，其他工程規則另行檢查

#### Scenario: 共同方向及實際位置是唯一量距基準

- **WHEN** 群組在5°內不完全平行且axes／centers可認證
- **THEN** SHALL 依各member世界中心dot同一方向比較；整組平移／row或lane重排不改verdict

### Requirement: 最小相鄰間距必須涵蓋全部實際 Jack 配對

系統 SHALL 從全部相鄰boundary的實際全pair comparison records取得minimum，保留全部並列minimum的physical identities；same-region filtering、flattened list、代表平均Jack或只第一支 SHALL NOT 影響minimum。minimum與spacing bool／diagnostics SHALL 使用同一次certified比較結果；缺值 SHALL 按無實際pair條款處理，不以0或Infinity代替。

#### Scenario: 跨區最近Jack決定minimum

- **WHEN** 兩相鄰units的不同local region Jack相距450，其餘pairs距離>=500
- **THEN** minimum SHALL 為450且spacing失敗，不能只顯示較大的同區距離

#### Scenario: shared最短lane不能被平均

- **WHEN** shared actual投影4300／4400，外部4850
- **THEN** SHALL 比較550及450，minimum450；不得平均4350得到500

#### Scenario: 所有並列來源完整保存

- **WHEN** 多個不同physical pairs得到相同最小距離
- **THEN** SHALL 保存全部minimum identities，lane／row重排不遺漏或重複

### Requirement: 診斷必須呈現全部相鄰投影配對

系統 SHALL 報告Zoning、方向／ordered units／consecutive boundaries、全部physical Jack identities與各自local center／local region／projected center、每pair certified distance／verdict／numeric metadata、pair count、minimum及全部來源。新評估 MUST NOT 聲稱跨區跳過、嚴格共同目標失敗或必要共同重疊；局部target不存在、angle／signed／tie／shared invariant、RequiredJoints及numeric失敗 SHALL 保留各自明確原因與是否執行Phase1／Phase2，不得混成一般無解。Formatter SHALL 不重算比較。

#### Scenario: 完整配對數可核對

- **WHEN** ordinary2與shared兩lane各2Jack相鄰
- **THEN** SHALL 報8個不同physical pairs及實際minimum，不報因區域不同跳過

#### Scenario: 刪除舊gate後仍能指出保留的錯誤

- **WHEN** 群組沒有重疊但同時有反向axis或無效local target
- **THEN** SHALL 指出signed方向或local target錯誤，不報共同重疊／unique common mapping失敗

#### Scenario: 數值不可認證不是零pair

- **WHEN** 任一必要projected spacing在精密重算後仍無法認證
- **THEN** SHALL 回報numeric-unresolved且不提交完整評估，不把它列為no-applicable-pairs

### Requirement: 沒有實際 Jack 配對時必須保留缺值與來源

完成新評估後，只有沒有外部neighbor（no_neighbor）或某相鄰boundary任側沒有actual Jack（no_actual_jack_pairs）可使該範圍無pair；local region不同不得造成缺值。global若完全無pair，minimum SHALL 為None，saved狀態為no-applicable-pairs並有完整evidence；其他boundary有pairs則minimum只從其records取得。可解析zero／extra Jack的invalid人工成果 SHALL 保留全部實際facts與工程原因，不補Jack、不跨空unit建新neighbor。legacy／v1缺值 SHALL 不自動套新解釋。

#### Scenario: 單unit沒有neighbor

- **WHEN** 新完整評估只有普通或shared一個unit
- **THEN** SHALL 無一般內部spacing pair，minimum=None並記no_neighbor

#### Scenario: 零實際Jack的一側

- **WHEN** 三個ordered units中間unit實際零Jack且其他layout可解析
- **THEN** SHALL 保留相鄰兩boundaries的no_actual_jack_pairs，不bridge首尾；工程invalid原因仍保留

#### Scenario: 不同區不再無適用pair

- **WHEN** 相鄰兩unit各有至少1actual Jack而local regions不同
- **THEN** SHALL 至少有1pair，不得回no_common_actual_region

#### Scenario: 未評估與完整無pair不同

- **WHEN** legacy缺值與新完整零pair成果同時被檢視
- **THEN** SHALL 依各自semantics／evidence分類，不能只看None或用0／NaN／Infinity冒充間距

### Requirement: 單支重算須在已勾集合尋找最近鄰支

單支重算 SHALL 使用目標目前同一非空 Zoning 的正式幾何，沿用完整分區共同支撐方向、法向量與 unit 代表位置的 deterministic 排序及驗證。其局部鄰支集合 SHALL 僅包含有已勾 physical 成果的外部 units，加上必定納入的目標完整 unit；先排除沒有已勾成果的外部 units，再於目標前／後各取最近一個。法向量取反 SHALL 只互換前後標示，不改 unordered pair set；UI／ID／row order 不得決定鄰接。單側找不到 SHALL 省略該側；兩側均無 SHALL 無外部 pair，但目標自身工程規則仍適用。不跨 Zoning，不因隱藏而移除 Project geometry 或更改 frame。此規則 SHALL 只適用單支重算，不更改原完整分區 Phase2、人工重算或部分成果缺失政策。

#### Scenario: 跳過未勾中間支撐
- **WHEN** 幾何順序 A、B、C，重算 A，B 無已勾方案而 C 有一個
- **THEN** SHALL 以 C 為該側鄰支、比較 A↔C，不因 B 實際存在而停止尋找

#### Scenario: 選最近已勾鄰支
- **WHEN** 順序 A、B、C、D，重算 A，B 無勾、C 與 D 有勾
- **THEN** SHALL 只選 C，不額外檢查 A↔D

#### Scenario: 位於邊緣或全部外部隱藏
- **WHEN** 目標一側沒有已勾 unit，或兩側都沒有
- **THEN** SHALL 分別顯示該側無鄰支或全部外部比較不適用，不以 distance=0 或錯誤無解表示

#### Scenario: 其他分區更近
- **WHEN** Z2 某支撐比 Z1 鄰支更靠近目標，但目標屬 Z1
- **THEN** SHALL 不將 Z2 支撐納入局部鄰支；原分區幾何角度／同向／tie 驗證仍維持

#### Scenario: 完整分區仍保留原鄰接
- **WHEN** A、B、C 的 B 未勾，執行原整組求解或評估完整分區成果容器
- **THEN** SHALL 仍依 A↔B、B↔C 的完整幾何鄰接評估，不使用本功能的 A↔C

### Requirement: 單支重算不得任意挑選多個已勾鄰支方案

單支重算 SHALL 由正式逐支 visibility 與既有 fallback visibility 語意解析已勾成果來源。被選為鄰支的任一 physical member 同時有超過一個已勾方案時，SHALL 顯示該 ID 與衝突方案，要求先保留一個，再開始重算；MUST NOT 取第一個、最新／最低分，或同時對多個方案施加交集限制。零個已勾方案 SHALL 視為該支撐不在本次鄰支集合，非 Project 刪除。與本次最近前／後鄰支無關的較遠衝突 SHALL 不擴張為全案禁用；若它之後成為最近鄰支，SHALL 在該次 preflight 檢查。

#### Scenario: 最近鄰支多選
- **WHEN** B 為 A 的最近已勾鄰支，但 B 有兩個正式方案被勾選
- **THEN** SHALL 在候選生成及 worker 啟動前停止，提示 B 只保留一個，不自選布局或改勾選

#### Scenario: 遠處支撐多選
- **WHEN** A 最近鄰支 B 唯一，B 外側的 D 同時勾兩個方案
- **THEN** SHALL 不因 D 而拒絕 A 的本次局部搜尋，且不納入 D 的 Jack facts

### Requirement: 局部鄰支選擇與實體比較範圍必須分開

SharedLayoutGroup SHALL 沿原兩 lane midpoint 中心形成單一排序 unit；至少一 lane 有已勾成果時，該 unit SHALL 參與局部最近鄰支選擇，但只有實際已勾 physical lanes 提供固定外部 Jack facts，不以未勾 lane 補數量。已勾兩 lane 若呈現互相矛盾的共同排列 SHALL 拒絕本次輸入，不平均或任取一支。目標為 shared 時 SHALL 不論自身 visibility 都重算兩 lane，逐 lane 對外比較；內部不套 500 mm。

最近已勾鄰支若可解析但有零 actual Jack，SHALL 保留它作為已選鄰支，該側顯示無實際 Jack pair，不再跨越它找更遠的 Jack；其他數量的 actual Jack 均完整比較，不套鄰支自動 target gate、不自行修復其人工 invalid 布局。缺失／非有限或無法建立可靠 facts 的資料 SHALL 拒絕操作，不假裝零 Jack、無勾選或無鄰支。排序代表位置不作 longitudinal spacing 位置，spacing SHALL 沿用各 physical lane 世界中心及 certified predicate。

#### Scenario: 鄰支雙路只勾一支
- **WHEN** 最近 unit 是 B1／B2 雙路，只有 B2 有已勾成果
- **THEN** SHALL 依雙路 unit 代表位置選鄰支，外部只比較 B2 的全部 actual Jack，不因 B1 隱藏而新增其 facts

#### Scenario: 鄰支雙路共同排列矛盾
- **WHEN** B1／B2 都勾選唯一方案但 ordered pieces 不一致
- **THEN** SHALL 提示修正雙路成果，不開始搜尋，不取平均或只取第一 lane

#### Scenario: 最近已勾鄰支零 Jack
- **WHEN** A、B、C 依序，B 與 C 有勾，但 B 的可解析人工布局零 actual Jack
- **THEN** SHALL 選 B 並將 A↔B 標為無實際配對，不另檢查 A↔C，也不把 B 自動判成不存在

#### Scenario: 壞資料不能冒充沒有 Jack
- **WHEN** 最近鄰支的 Jack 資料非有限或與布局無法一致解析
- **THEN** SHALL 停止並保留原成果，不把該側改成不適用
