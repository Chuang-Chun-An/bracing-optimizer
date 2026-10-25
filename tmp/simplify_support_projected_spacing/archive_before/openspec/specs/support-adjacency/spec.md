# support-adjacency Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「DXF 新匯入支撐必須保留未分組」、「Zoning geometry shall be valid before Phase 2」及「Adjacent Jack spacing shall use longitudinal station offset」。
- **P1 實作前閱讀**：同向、SharedLayoutGroup physical lane facts、Phase2、人工、minimum及diagnostics；共同柱列、target mapping與成果來源讀 `../support-common-regions/spec.md`。
- **P2 需要時再讀**：Main edits、failure preservation及unrelated behavior；Jack／必要接點讀 `../support-jack-configuration/spec.md` 與 `../support-required-joints/spec.md`。Waler及DXF member recognition可先跳過。
- **規則分類**：同向、正長overlap與同共同區域相鄰spacing是Engineering Hard Constraints；自動target為搜尋條件，人工豁免。來源marker、local／common分離及None為資料契約；不調整Phase1評分或RequiredJoints station。

## Purpose

定義使用者依設計圖指定 Support Zoning、新 DXF 支撐留白、同組長短及錯開幾何驗證、與輸入順序無關的相鄰 units，以及求解、人工修改、minimum與diagnostics共用的現場 Jack 投影比較。雙路以一個layout unit保留全部physical lane facts，歷史成果附比較來源限定。

## Requirements

### Requirement: Main Zoning edits shall remain user-controlled

Main SHALL 保存使用者指定的 Zoning，允許依設計圖、材料與斷面設計手動分組；MUST NOT 依幾何、圍令 IDs／chains、材料規格或完整 Project 橫向順序自行重新分類或要求使用者改組。編輯、儲存與載入 SHALL 允許暫時無效或未分組資料；求解幾何及嚴格自動目標檢查 SHALL 延後至求解輸入建立。其他既有 row／shared relationship 基本資料驗證維持。

#### Scenario: User-defined Zoning is retained in Main

- **WHEN** 使用者將支撐改派分區、改材料或存檔重開
- **THEN** SHALL 保留其明確指定的 membership，不自動恢復 DXF 建議或重新分組

#### Scenario: Editing and saving do not enforce solver geometry tolerance

- **WHEN** 同組方向超容差、混向、沒有全組重疊、目標衝突，或支撐尚未分組
- **THEN** Main SHALL 允許編輯及保存
- **AND** SHALL 在明確求解時檢查相應群組，不自動修正輸入

#### Scenario: Solver validates the current Project grouping

- **WHEN** 使用者選擇非空 Zoning 求解
- **THEN** SHALL 以當下 membership 驗證，SHALL NOT 重新執行 DXF 或材料分組

### Requirement: Zoning geometry shall be valid before Phase 2

系統 SHALL 在自動求解開始前及人工 staged 全域重算前，驗證同組全部 physical Struts（含 shared lanes）的有效非零軸線、任兩支無向角差 `<= 5°`、前置 change 的 From→To 同向、全組共同縱向重疊及既有可唯一橫向排序條件。一般支撐長度差 SHALL NOT 再受 5 mm 上限限制；SharedLayoutGroup 兩 lane 的原有內部 `<= 5 mm` 同形長差求解條件 SHALL 保留，不擴充雙路工程契約。

每支軸線投影至共同縱向方向的涵蓋區間 SHALL 用於全組交集。最大起點 SHALL 嚴格小於最小終點；相等、分離或只有相鄰逐一重疊 SHALL 視為無共同正長區段。失敗 SHALL 不修改 Zoning 或進行 row-order fallback。群組單一有效 unit 仍須通過其 physical geometry，不要求至少兩支普通支撐。

Positive overlap SHALL 使用 support-common-regions 的具名數值 predicate：1e-9 mm 只觸發精密重算，零不得補成正長，也不得將小於1e-9但可證明的正長判零。numeric-unresolved SHALL 回報計算不可判定並保留正式狀態，不當成成功評估或新增最小工程重疊長度。

#### Scenario: Boundary-valid parallel geometry is accepted

- **WHEN** 任兩支無向角差均 `<= 5°` 且其他條件成立
- **THEN** SHALL 通過平行驗證，正好 5° SHALL 接受
- **AND** 全組同向反轉可通過；只反轉部分 physical Struts SHALL 依前置同向 gate 拒絕

#### Scenario: Excessive angle difference rejects the zoning

- **WHEN** 任兩支方向差 `> 5°`
- **THEN** SHALL 拒絕求解／staging，不以平均方向掩蓋、不自動拆組

#### Scenario: 不同長度具有共同重疊可接受

- **WHEN** 普通支撐分別涵蓋 0～12000、4000～10000 mm，且其他條件成立
- **THEN** SHALL 接受共同重疊 4000～10000 mm，不因長度差超過 5 mm 而拒絕

#### Scenario: Boundary-valid length difference is accepted

- **WHEN** 任兩支普通支撐的長差 `<= 5 mm`，且其他群組條件成立
- **THEN** SHALL 接受，這個舊邊界不再是普通 Zoning 的最大長差
- **AND** shared 兩 lanes 自身長差正好 5 mm SHALL 仍通過其內部同形長差檢查

#### Scenario: Excessive length difference rejects the zoning

- **WHEN** 同一 SharedLayoutGroup 的兩 lanes 長差 `> 5 mm`
- **THEN** SHALL 因 shared 內部同形條件拒絕該組求解
- **AND** 此 scenario 的長差拒絕 scope SHALL 僅限 shared 內部，不套用兩個普通支撐或不同 units 的長短差

#### Scenario: 相鄰逐一重疊不足以成立整組

- **WHEN** A、B、C 涵蓋 0～10000、8000～18000、16000～26000 mm
- **THEN** SHALL 因全組交集為空拒絕，即使 A↔B 與 B↔C 各自重疊

#### Scenario: 只有端點接觸不算共同區段

- **WHEN** 全組最大投影起點等於最小投影終點
- **THEN** SHALL 拒絕，不以 1 mm 柱列精度或 transverse tie 容差放寬重疊

#### Scenario: 一般長差放寬不解除雙路內部條件

- **WHEN** 已確認 shared 兩 lane 的長差超過原有 5 mm
- **THEN** SHALL 保留其資料但於求解前回報 shared 內部 geometry 問題
- **AND** SHALL NOT 因普通長短支撐已被允許而解除或重建 shared relationship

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

### Requirement: Adjacent Jack spacing shall use longitudinal station offset

每個既有 geometry-consecutive、跨 unit boundary SHALL 對實際共同區域相同的全部 Jack 做笛卡兒比較，要求共同縱向 station 的絕對差 `>= 500 mm`。共同 facts SHALL 依 support-common-regions 由現場位置投影；local center／region metadata SHALL 保留各支原定義。不同共同區域 SHALL 不比較、不產生 spacing hard issue；無適用 pair 的 boundary SHALL 為 valid、distance=None，不代表個別 plan 工程合法。

全部Jack SHALL 包含shared兩physical lanes的每個正式placement，各自用member identity／piece_index及actual位置投影；一個unit boundary內 SHALL 枚舉兩側同共同區域physical Cartesian pairs，不用lane平均／第一lane代表。不同member即使共同位置相同 SHALL 保留不同來源，完全相同physical identity pair SHALL 只比較一次；minimum／verdict SHALL 消費同一完整set。

MUST NOT 依 raw local region_id、first-to-first ordinal、各自身起點的 station 差、平均全部 Jack 或二維距離代替共同比較。非相鄰 unit 及 shared 內部 lane pair SHALL 不建立一般 spacing boundary；缺席某區的中間 unit SHALL 不被跳過而新增非相鄰 pair。

Spacing SHALL 使用共同 numeric predicate 的同一次可判定 outcome；1e-9 mm 只觸發精密重算、不降低500 mm門檻。理論等號的 raw 下偏 SHALL 依精密 expression 判定，499.9 mm SHALL 仍失敗；到最大精度仍不能判定 SHALL 不採用該新成果，不把不可判定當工程 spacing-invalid 或無共同區域。

#### Scenario: Adjacent station offset below 500 mm is illegal

- **WHEN** 同共同區域的相鄰 Jack projected station 差 `< 500 mm`
- **THEN** SHALL 判該組合不合法

#### Scenario: Adjacent station offset at or above 500 mm is legal

- **WHEN** 同區 projected 差 `>= 500 mm`
- **THEN** SHALL 通過此 spacing 檢查，正好 500 mm SHALL 接受，不另加 epsilon 放寬工程門檻

#### Scenario: Non-adjacent units are not compared for spacing

- **WHEN** unit order 為 A、B、C，A 與 C 有同區 Jack 而 B 沒有
- **THEN** SHALL 保留 A↔B、B↔C，不新增 A↔C

#### Scenario: local facts 保留但共同位置決定距離

- **WHEN** 不同起點的兩支 Jack local station 不同但現場投影相同
- **THEN** SHALL 使用共同差值 0 mm 檢查，不改寫 local centers

#### Scenario: The feature does not reinterpret Jack station

- **WHEN** 建立共同 comparisons
- **THEN** persisted／local Jack station 的定義 SHALL 保留，不改寫成世界座標或共同 station
- **AND** 本後續 change SHALL 明確新增 transient 正交 comparison mapping，spacing 用共同縱向差；此 scenario 不再禁止 mapping，也不採二維歐氏距離

#### Scenario: 單雙 Jack 不按 ordinal 配對

- **WHEN** A 一個 Jack 在 R3，B 的兩個 Jack 分別在 R2、R3
- **THEN** SHALL 比較兩者 R3 的 facts，不比較 R2 或依 Jack 1／2 身份配對

#### Scenario: 同區複數 Jack 全部比較

- **WHEN** 相鄰兩 units 各有兩個 Jack 皆在同一共同區域
- **THEN** SHALL 執行四個跨 unit comparisons，任一 `< 500 mm` SHALL 使 boundary invalid

#### Scenario: 不同實際區域不比較

- **WHEN** 相鄰 units 的 Jack 實際共同區域不同
- **THEN** 即使共同 station 差小於 500 mm，系統 MUST NOT 以該組 Jack 判定 spacing invalid
- **AND** 若沒有其他同共同區域 pair，boundary SHALL 為 valid、distance=None，不代表個別 plan 工程合法

#### Scenario: 單 Jack 與雙 Jack 依區域配對

- **WHEN** A 有共同區域 R2 的 Jack，B 的第一支在 R1、第二支在 R2
- **THEN** spacing SHALL 比較 A 的 Jack 與 B 的第二支，使用共同縱向 station 差
- **AND** SHALL NOT 依 first-to-first ordinal 或 local region_id 配對

#### Scenario: 同區多個 Jack 全部比較

- **WHEN** 相鄰兩個 units 各有兩支實際共同區域皆為 R2 的 Jack
- **THEN** SHALL 比較四個跨 unit 同共同區域 pairs
- **AND** 任一共同縱向差小於 500 mm SHALL 使 boundary invalid，正好 500 mm SHALL 通過該 pair

#### Scenario: 不跳過沒有共同區域的中間 unit

- **WHEN** geometry order 為 A、B、C，A／C 有同共同區域 Jack 而 B 沒有該區 Jack
- **THEN** SHALL 保留 A↔B、B↔C adjacency，MUST NOT 新增 A↔C 比較

### Requirement: SharedLayoutGroup shall expose physical lane Jack facts within one unit

SharedLayoutGroup SHALL 延用兩lanes同ordered layout、每個Jack的local center一致及merged pile source所算local region的完整invariant；任何對應local Jack不一致 SHALL 回報shared invariant，不任選lane。依已確認B，共同comparisons SHALL 為每個physical lane的每個正式Jack各保留一份fact，包含unit_id／member_id／piece_index及各自actual world position投影所得common center／region。MUST NOT 用平均代表位置、第一lane、target、rounded station或平均總長代替actual common位置／分類。兩lane對應Jack分屬不同common regions本身 SHALL NOT 是拒絕條件，不新增SHARED_JACK_COMMON_REGION_INCONSISTENT hard gate。

現場共同column source SHALL 沿已確認S1，保留raw／rounded／merged station與lane provenance，投影真正來源lane，不將merged station套在group representative curve上造柱列。local merged region invariant與world共同plane mapping SHALL 分開；local finite boundary來源一對多或mapped target空區 SHALL 只按自動target規則拒絕，不改manual target豁免。來源column的自身domain與shared同station coverage SHALL 分別保留；可解析invalid人工layout的finite仿射comparison沿既有確認保存契約，記錄outside coverage，不以新range check新增manual hard constraint。

兩lane的physical layouts／materials SHALL 保留，shared仍為一個input／candidate unit；外部unit boundary SHALL 只建立一次，內含所有適用physical pairs，各identity pair只處理一次。shared內部不形成一般spacing pair，也不因lane展開增加transitions／額外score權重／材料數。原local invariant gate必須先於共同投影，MUST NOT 平均不一致的local Jack centers使其變合法。僅供橫向排序的兩axis midpoint代表點 SHALL 保留，不拿來計算Jack spacing／common region。

#### Scenario: Shared Jack mismatch is an invariant violation

- **WHEN** 任一對應 shared Jack 的 local centers 不一致，包括只第二個不一致
- **THEN** SHALL 拒絕 assembly，不以共同平均位置消除 mismatch

#### Scenario: Shared group region uses merged pile centers

- **WHEN** shared local invariants 成立
- **THEN** local regions SHALL 仍由完整 merged piles 決定，comparison regions 再由同一共同模型衍生
- **AND** 不同 lane order SHALL 不改 facts

#### Scenario: Lane length difference does not define the group region

- **WHEN** shared lanes 通過自身同形條件
- **THEN** SHALL 不以平均 lane 長度或長差決定 local／common region

#### Scenario: Internal shared lanes do not form an adjacency boundary

- **WHEN** 兩 lanes 屬同一 SharedLayoutGroup
- **THEN** SHALL 不執行組內 500 mm 檢查、不建立組內 region penalty

#### Scenario: External group boundaries are counted once

- **WHEN** unit order 為 A、G、B，G 是 shared group
- **THEN** SHALL 僅建A↔G、G↔B；G的每個lane每個實際Jack一份fact，各boundary內完整比較適用physical pairs，材料仍計兩lanes

#### Scenario: 第二個共同位置不一致

- **WHEN** shared lanes 第一支 local center 相同但第二支 local center 不同
- **THEN** SHALL 回報 SHARED_JACK_INVARIANT_VIOLATION 並指出第二支完整 facts，拒絕 assembly
- **AND** SHALL NOT 只驗證第一支，或平均第二支現場位置後採用新 result

#### Scenario: 雙路雙 Jack 對外不重複

- **WHEN** 通過 local invariants 的 shared unit 含兩支 Jack 且與普通 unit 相鄰
- **THEN** SHALL 保留兩lanes共四份physical Jack facts，與外部全部Jack取同共同區域Cartesian pairs，每個physical pair只比較一次
- **AND** 材料統計仍 SHALL 計 shared lanes 共四支實體 Jack，不建立內部一般 spacing pair

#### Scenario: 雙路對應 Jack 跨共同區域不新增拒絕

- **WHEN** 人工shared local invariants成立，但對應兩Jack分別投影到共同柱列兩側
- **THEN** SHALL 保持共用layout，以各lane actual region選外部適用pairs，不選平均區域或回SHARED_JACK_COMMON_REGION_INCONSISTENT
- **AND** 全部比較可完成時 SHALL 沿既有合法／engineering-invalid確認保存流程，不新增人工target gate

#### Scenario: 最短實體距離不能被平均代表位置放大

- **WHEN** 純comparison fixture的shared兩actual centers=4300／4400、plane4350、外部actual center4850
- **THEN** SHALL 比較後區4400↔4850得到450 mm並判spacing失敗，不用平均4350算500
- **AND** boundary最小距離 SHALL 為450，lane重排不改pair identities／verdict；不宣稱此fixture其他local工程條件已通過

#### Scenario: 兩個雙路相鄰仍只有一個 boundary

- **WHEN** 相鄰兩shared units各有兩lanes，每lane一Jack且四Jack同共同區域
- **THEN** SHALL 建一個boundary與四組不同physical pairs，minimum取全部四組，不增加內部pair／額外transition或重複材料

### Requirement: Jack region consistency shall use the same adjacency pairs

共同區域 SHALL 用於嚴格自動目標及同區 spacing 適用性，不新增跨區域 preference。沿用前置 change：不同實際共同區域不比較，region penalty component SHALL 為 0；不得恢復舊 local region difference 懲罰或調整權重。適用 pairs SHALL 與 geometry contract 一致。

#### Scenario: Region penalty follows geometry adjacency

- **WHEN** 重算 global solution
- **THEN** comparison records SHALL 來自既有 geometry boundaries，region penalty SHALL 為 0

#### Scenario: Shared group region penalty is not duplicated

- **WHEN** shared group 與外部 unit 相鄰
- **THEN** SHALL 不因展開兩 lanes 重複加入 penalty 或 boundary

#### Scenario: 人工跨區仍沒有區域懲罰

- **WHEN** 人工配置的相鄰 units 使用不同於彼此或自動目標的實際共同 Jack regions
- **THEN** 不同共同區域的 Jack SHALL 不比較且 region penalty SHALL 為 0
- **AND** SHALL NOT 因彼此區域不同或不符合自動目標而單獨改成 invalid；其他適用 spacing 與工程規則 SHALL 仍檢查

### Requirement: Phase 2 shall consume the geometry adjacency contract

Phase 2 SHALL 消費由當前 Project geometry 建立的 ordered units、consecutive pairs 及共同 frame／region contract。Algorithms SHALL NOT 從 rows、flattened plans、IDs 或共同區域缺席情況重猜相鄰關係。local cached candidates SHALL 在本次 geometry 下重建 common facts；各 search stages SHALL 使用同一 contract。

#### Scenario: Row reorder does not alter Phase 2 engineering results

- **WHEN** 相同 Project geometry 僅重排 rows
- **THEN** adjacency、共同對應、spacing 合法性及 zero region penalty SHALL 等價

#### Scenario: Shared member expansion does not create extra transitions

- **WHEN** Phase 2 保留 shared 兩 physical plans
- **THEN** SHALL 不從 list transition 建 shared 內部或重複外部 pair

#### Scenario: Search stages use the same adjacency

- **WHEN** cache 命中或 search 升級階段
- **THEN** SHALL 使用當次相同共同 contract，不沿用另一 operation 的投影 facts

### Requirement: Manual support editing shall reuse geometry adjacency

人工全域重算、neighbor 與分析 SHALL 重建當下相同 geometry／common-region semantics。共同重疊、平行／同向、projection tie 及 shared invariant 失敗 SHALL 拒絕 staging；自動 target 一致性 SHALL 不成為人工 hard constraint。可解析 engineering-invalid layout 的保存、confirm／cancel／stale／no-op SHALL 延用前置與正式 editor 契約。

shared invariant在此 SHALL 指既有local layout／全部centers／正式成員來源等一致性，不包含「兩lane actual共同區域必須相同」新要求。依B，人工actual跨區 SHALL 只影響適用physical comparisons，不因此拒存。已確認人工成果 SHALL 不被候選／cache／readonly／Load／Save／export自動覆寫；使用者明確input修改仍沿原invalidation，新成果須完整成功commit才能取代。

#### Scenario: Manual recalculation uses the initial-solve pair set

- **WHEN** 人工 staged 修改後重新計算
- **THEN** SHALL 使用相同 current geometry pair set 及共同 actual positions／regions，不用 flattened list order

#### Scenario: Manual neighbors are external unit neighbors

- **WHEN** 檢視 shared member 或普通支撐鄰居
- **THEN** SHALL 回報外部 geometry unit，顯示 local 及 common facts，不把另一 shared lane 當 spacing 鄰居

#### Scenario: Invalid manual adjacency is not committed

- **WHEN** 不能建立有效共同 geometry 或 shared invariant 失敗
- **THEN** SHALL 拒絕 staging、保留原 committed result

#### Scenario: 人工移動第二支必須使用實際區域

- **WHEN** 使用者將第二支 Jack 移至新的實際共同 region 並成功 staging
- **THEN** SHALL 以全部 Jack 的完整 local placements 及當下 geometry 重建共同 facts 與同共同區域 comparisons
- **AND** 未符合自動目標本身 MUST NOT 使方案 invalid
- **AND** 適用 spacing 違規仍 SHALL 依既有 engineering-invalid 確認保存流程處理

### Requirement: Minimum adjacent Jack distance shall use geometry adjacency

新完整共同評估的最小相鄰距離 SHALL 只取 geometry-consecutive boundaries 中實際同共同區域全部適用 comparisons 的共同 station 差最小值。shared 內部及非相鄰 units SHALL 排除；已完整評估但無適用 comparisons SHALL 為 None，MUST NOT 將全部 local centers 排序、用 0／Infinity 或第一個 Jack 補值。舊 local／unknown result 的 stored minimum SHALL 只作歷史值保留，current common minimum 尚未評估，不能冒充前述無適用 pair 的 None 狀態。

Shared minimum SHALL 包含兩lane所有適用physical comparisons，不先平均對應Jack。exact common marker的saved minimum只有與完整保存evidence一致才可分類為saved applicable-comparisons／no-applicable-pairs；缺失／矛盾 SHALL 為saved-assessment-inconsistent，保留原工程值與raw diagnostics，不在Load重算／拒絕原本結構合法的Project。

#### Scenario: Minimum distance uses only consecutive units

- **WHEN** 存在多個適用同區 comparisons
- **THEN** minimum SHALL 等於它們共同差值的最小值

#### Scenario: Fewer than two units has no adjacent distance

- **WHEN** 少於兩 units，或所有相鄰 boundaries 無實際同共同區域 Jack
- **THEN** minimum SHALL 為 None，顯示不適用而不虛構距離

#### Scenario: 多個 units 但沒有適用同區 pair

- **WHEN** 已完整共同評估的 Zoning 有多個 geometry-adjacent units，而各 boundary 皆無相同實際共同 region 的 Jack pair
- **THEN** min_jack_distance SHALL 是 runtime None、JSON null，UI「不適用」
- **AND** spacing summary SHALL 表示不適用，不能判為不足 500 mm，也不能將舊成果未重算歸入此已完成狀態

#### Scenario: 最小距離來自第二支

- **WHEN** 已完整共同評估中涉及第二支 Jack 的同共同區域 comparison 是所有適用 pairs 中最短距離
- **THEN** min_jack_distance SHALL 使用該共同縱向差，而非第一支距離或 raw local station 差

### Requirement: Diagnostics shall report geometry-based adjacency facts

求解前失敗 SHALL 顯示 Zoning、涉及 Strut／unit IDs、實際幾何或 local target、共同區域對應、原因及求解未執行。Pair diagnostics SHALL 保留 local center／region／piece identity，另列共同 center／region、完整適用 comparison set、實際 500 mm 差值與 shared context。局部編號不一致但共同一致 SHALL 顯示可對應，不誤報。不得再對一般支撐輸出舊 5 mm 長差失敗；shared 內部長差問題 SHALL 明確標示 scope。

Shared records SHALL 逐physical member／piece可追溯，不只記unit平均位置；每boundary只一筆容器、內含全部適用physical pairs。COMMON_COLUMN_ALIGNMENT_AMBIGUOUS SHALL 使整個當次Zoning為geometry-unevaluable，不跳過該成分繼續提交其他區域。numeric-unresolved SHALL 保持獨立未完成狀態；兩者均不得當成功no-pairs。保存evidence不足／矛盾 SHALL 只作typed來源限定，不新增工程warning或修改raw verdict。

成果來源 SHALL 按每個 result item 的 raw semantics marker 顯示，不從 typed search view 或 schema version 推論。Legacy-or-unknown SHALL 明確顯示共同比較未重算；試算不能覆蓋 committed snapshot 的 provenance。完整重算提交時 pair diagnostics／minimum 與新 marker SHALL 一致，不能只補 marker 保留舊 local comparison records。

數值 diagnostics SHALL 直接保存該 predicate outcome 的 raw／refined 值、method／error bound 與 verdict；formatter SHALL 不重算或由顯示的四捨五入數字判合法性。Application typed source/status view SHALL 區分歷史未評估、saved common no-applicable-pairs、本次 geometry-unevaluable／numeric-unresolved，不將它們都顯示成「不適用」。Export provenance SHALL 與原工程合法性正規化分開。

#### Scenario: Pair diagnostics match solver pairs

- **WHEN** Phase 2 或人工分析輸出 comparisons
- **THEN** records SHALL 與實際 spacing／minimum 使用的 pair set 及共同 facts 一致

#### Scenario: Invalid angle diagnostic is explicit

- **WHEN** 任兩支角差 `> 5°`
- **THEN** SHALL 顯示涉及支撐、actual angle、5° 容差及未求解

#### Scenario: 全組重疊失敗診斷

- **WHEN** 最大起點 `>=` 最小終點
- **THEN** SHALL 顯示各投影區間、限制交集的支撐及無共同正長區段，不建 fallback

#### Scenario: Invalid length diagnostic is explicit

- **WHEN** 已確認 shared 兩 lanes 因內部長差 `> 5 mm` 失敗
- **THEN** SHALL 顯示 shared group／members、actual length difference、5 mm 內部容差及未求解
- **AND** 普通支撐長差 SHALL NOT 產生這個拒絕診斷

#### Scenario: Projection tie diagnostic is explicit

- **WHEN** unit 橫向投影差 `<= 1 mm`
- **THEN** SHALL 保留既有 tie 診斷，指出 units、actual difference、1 mm 容差與未求解

#### Scenario: 目標衝突與無法唯一對應可區分

- **WHEN** target mapping 跨多區，或唯一映射後 multiset 不一致
- **THEN** SHALL 分別顯示 mapping ambiguity 或共同目標衝突及實際區間／個數

#### Scenario: Shared Jack invariant diagnostic is explicit

- **WHEN** 任一 shared Jack local invariant 失敗
- **THEN** SHALL 指出 group、兩 members 及涉及的完整 Jack facts，不降級為一般區域 mismatch

#### Scenario: 歷史合法性帶比較來源限定

- **WHEN** 顯示舊 result 的 stored valid／score／minimum
- **THEN** SHALL 同時指出舊／來源未確認的比較語意，不能呈現為已通過 common-region 檢查
- **AND** 已保存 common marker SHALL 也只代表保存時的快照，Load 不重新判合法

### Requirement: Validation failure shall preserve the committed result

geometry、共同映射、自動 target 或 shared invariant 的求解前失敗 SHALL 不更新 input、Zoning、results（含原語意 marker）、candidate cache、dirty 或其他正式 state；原有 result 保留，無 result 仍為 No Result。自動前置檢查 SHALL 在 local candidates／cache 使用前完成；不得以保留部分候選、補新 marker、改目標或 row-order fallback 掩蓋設定失敗。cancel／stale／部分評估 SHALL 同樣不升級既有成果。

必要接點的已證明預檢失敗 SHALL 同樣在 cache key／lookup、生成及 Phase 2 前停止。對非空 required contexts，自動缺候選、shared 交集或 Phase 2 失敗 SHALL 沿既有 guard 不採用 invalid／無限制 fallback，丟棄當次 staged cache updates；完整做過 comparisons 本身不授權提交這種自動失敗結果或 marker。人工可完整評估的 required engineering-invalid 仍沿原確認保存政策，MUST NOT 與自動失敗混同。

#### Scenario: Previous result survives geometry validation failure

- **WHEN** 有正式結果，新求解因任何群組前置檢查失敗
- **THEN** SHALL 原樣保留結果、cache 及輸入，且不 commit 新結果

#### Scenario: No-result state remains unchanged after validation failure

- **WHEN** 無正式結果，新求解前置檢查失敗
- **THEN** SHALL 維持 No Result，Phase 1／Phase 2 皆未執行

#### Scenario: 必要接點自動失敗不因共同比較完成而採用

- **WHEN** 非空 required contexts 的自動搜尋缺候選、無 shared 交集或 Phase 2 失敗，即使部分 common comparisons 已算完
- **THEN** SHALL 不採用 invalid fallback、不提交部分 result／cache／marker，保留開始時正式狀態
- **AND** 可完整評估的人工 required-invalid SHALL 仍可依既有確認流程保存，不以此自動失敗 guard 拒存

### Requirement: Existing unrelated solver behavior shall remain unchanged

本 change SHALL 只改手動 Zoning ingress、一般群組幾何與共同 comparison／自動 target 前置契約。前置 change 的 1／2 Jack local candidate generation、local region formula／boundary、材料／接頭／Shim／Gap legality、候選容量、seed、search stages、材料比例、schema 4 與正式 editor transaction SHALL 維持。不得把共同柱列加入不存在的物理避讓或恢復跨區 penalty；global 結果可因正確共同 comparisons 改變，不承諾舊 local-offset global score 等價。

這份「不變」基線 SHALL 包含必要接點完成後的空／非空設定路徑、逐 lane evaluator、完整 own／partner contexts、required_joints_nominal_v1 快取鍵、issue metadata／priority、人工三槽 stale 及嚴格 RequiredJoints row contract；MUST NOT 為整合 common facts 回復較早無 required 限制的生成或欄位複製。DXF 新 row 的三空槽預設及既有 geometry update 保留 RequiredJoints 的契約 SHALL 不變；只取消 Zoning 自動分組，不改必要設定。

#### Scenario: 共同投影保留必要接點完成後的局部搜尋

- **WHEN** 普通／shared、單／雙 Jack 的空／非空必要設定，使用相同完整 local inputs 進入新 common wrapper／assembly
- **THEN** local candidates／pieces／centers／regions／scores／retained order SHALL 與必要接點完成版本相同，兩 lane 原三槽／contexts 不遺失
- **AND** SHALL 只允許本 scope 的 common target filter／external comparisons 改變後續結果，不調整搜尋容量或 required hard constraints

#### Scenario: General DXF recognition remains unchanged

- **WHEN** DXF 新 rows 不再自動填 Zoning
- **THEN** member identities、geometry、Column／Beam associations、accepted double-support relationships SHALL 保持原辨識語意

#### Scenario: Existing Jack region rule is preserved

- **WHEN** 評估單支 local Jack region
- **THEN** SHALL 延用原柱位切區規則，comparison-region 另行衍生，不覆寫 local 編號

#### Scenario: Phase 1 and persistence contracts remain unchanged

- **WHEN** 本後續 change 被實作
- **THEN** 前置 change 的 local Phase 1 行為及 schema 4 結構契約 SHALL 保持，不新增 schema／migration 或搜尋調參
- **AND** 本次新增的比較語意識別 SHALL 位於既有 diagnostics 容器，不能用 Project version label 或保存動作冒充成果升級

### Requirement: 同一 Zoning 的 From→To 必須同向才可求解

每次 Support 自動求解及相關人工 staged 全域重算／neighbor／analysis 建立 adjacency 時，系統 SHALL 檢查當前 Zoning 全部 physical Struts 的有向 From→To，包括每條 SharedLayoutGroup lane。全組在近似平行範圍內同向 SHALL 接受，全組一起朝反方向亦 SHALL 接受；混合相反方向 SHALL 以 `ZONING_DIRECTION_INCONSISTENT` 拒絕該 Zoning 求解／重算，待使用者統一。不同 Zoning SHALL 各自檢查，MUST NOT 強制全專案同方向或相同 FromWaler／ToWaler ID。

此 gate SHALL 在自動 Phase 1 生成／候選 cache 使用及 Phase 2 前執行；不同共同 Jack regions、shared 組內 spacing 豁免或沒有 external neighbor MUST NOT 豁免有向檢查。方向 gate 與群組幾何驗證 SHALL 分層：原無向 angle `<= 5°`、projection-tie 邊界 SHALL 保持；一般支撐長差 SHALL NOT 再受 `5 mm` 上限限制，只有同一 SharedLayoutGroup 兩 lanes 的內部 `<= 5 mm` 同形條件保留，並 SHALL 驗證本 change 的全組正長共同重疊。方向 gate MUST NOT 重新套用一般等長限制。單純 endpoint reversal 不影響無向幾何的原語意保持，但混向仍由有向 gate 拒絕。

方向失敗 diagnostics SHALL 包含 Zoning、涉及 Strut IDs、各自 From／To Waler IDs、有向 axis facts、統一方向的指引及求解未執行。系統 MUST NOT 生成 fallback result、commit manual draft、猜測 spacing，或修改 input、既有 results／cache、DXF state、path／dirty。系統 MUST NOT 自動交換 endpoints、Waler identities、Column／Beam stations、targets 或 pieces；本 change 不新增方向修正 UI。使用者明確修改 input 後 SHALL 遵循既有 invalidation 流程，不保證保留舊 result。

Main 編輯／保存與 schema 4 Open SHALL NOT 套用方向求解 gate，仍依既有基本資料／結構／projection 契約處理，保留已保存 verdict。下一次明確求解／人工重算 SHALL 檢查當下方向。DXF shared canonical endpoint mapping SHALL 保持，gate 只讀其正式 Project axes，不修改 recognition。通過有向 gate 後 SHALL 使用 support-common-regions 的 transient 共同 station／plane mapping；local 資料保持原定義，不能把禁止自動反轉誤解為禁止共同比較投影。

#### Scenario: 混合方向先拒絕求解

- **WHEN** 同一 Zoning 兩支 Project Struts 一支左→右、另一支右→左，且其他無向幾何條件成立
- **THEN** SHALL 拒絕並提示涉及 Strut 及 From／To 方向，Phase 1／Phase 2／fallback 皆不執行
- **AND** 原 input、committed results、cache、DXF state、path／dirty SHALL 不變

#### Scenario: 全組同向可朝任一邊

- **WHEN** 全部 Project axes 有向同向，包含全組右→左，且其他 gate 成立
- **THEN** SHALL 通過方向 gate，不強制 canonical 正向或依第一筆 row 決定方向
- **AND** SHALL 保留各自 local center／region，通過後依實際 From／To 與共同 frame 投影；不承諾未同步 local 資料的端點反轉保持 spacing 結果

#### Scenario: 不同圍令ID不等於方向衝突

- **WHEN** 相鄰普通 Struts 連接不同 Waler IDs，但有向 axes 同向且其他幾何 gate 成立
- **THEN** SHALL 通過方向 gate，不要求普通 Struts 相同 Waler pair 或按 ID 文字判方向
- **AND** shared 內部既有精確 Waler relationship 契約 SHALL 保持

#### Scenario: 不同區域仍須統一方向

- **WHEN** 同一 Zoning 沒有適用同共同區域 Jack pairs，但 physical axes 方向混合
- **THEN** SHALL 拒絕，不以 no_common_actual_region 或 None distance 豁免方向 gate

#### Scenario: Shared lanes及外部支撐共同檢查

- **WHEN** 一條 shared lane 與同 Zoning 其他 physical Struts 反向，即使僅有一個 shared unit
- **THEN** SHALL 拒絕，row／lane order 不改判定或 diagnostics identity
- **AND** source 反向 DXF members 經既有 canonical mapping 後 Project 全組同向時 SHALL 不因 source 方向被拒絕

#### Scenario: 不同Zoning方向互不限制

- **WHEN** Zoning A 全左→右而 Zoning B 全右→左
- **THEN** SHALL 分別通過方向 gate，不做跨 Zoning 方向比較
- **AND** 單一普通 Strut 的 Zoning SHALL 自然通過方向 gate，仍檢查其餘適用幾何條件

#### Scenario: 人工重算共用拒絕語意

- **WHEN** 人工 staging／neighbor／analysis 讀取混合方向的目前 Zoning
- **THEN** SHALL 回報相同方向 gate failure，不 commit draft 或輸出猜測 spacing
- **AND** committed result SHALL 不變，不把方向失敗當可確認保存的一般 500 mm 工程違規

#### Scenario: 保存與載入不套用方向求解gate

- **WHEN** 混合方向 Project 及已保存成果符合 schema 4 結構與 projection 契約
- **THEN** SHALL 允許保存／載入、保留 verdict 與原 semantics marker，不自動反轉／修補／重算
- **AND** 下一次明確求解／人工重算 SHALL 拒絕混向，待統一後重試

#### Scenario: 同向長短普通支撐不被方向gate重新擋下

- **WHEN** 普通支撐同向，長差超過 5 mm，且符合 5°、排序及全組正長共同重疊等其他條件
- **THEN** 方向 gate SHALL 不因長差而拒絕，自動流程 SHALL 繼續共同 target mapping 檢查
- **AND** shared 兩 lanes 若自身長差超過 5 mm SHALL 仍由內部幾何條件拒絕

### Requirement: 沒有適用同區距離必須以單一缺值契約表示

完整共同評估的 Algorithm／Application distance projection SHALL 使用 `float | None`；沒有適用同共同區域 comparison 時 SHALL 為 None，JSON 為 null。此為「已完成評估但不適用」，UI SHALL 顯示「不適用」，formatter MUST NOT 對 None 呼叫 float()；score／sorting MUST NOT 將 None 視為 0 距離或加不足 500 的 penalty。缺少／未知 marker 的歷史 minimum=None SHALL 依 typed provenance view 表示 common unassessed，不能僅因 null 就歸為已 common 評估的 no-applicable-pairs。

完整共同評估的 boundary diagnostics SHALL 區分 no_neighbor、has-neighbor 但 no_common_actual_region、applicable_comparisons。適用性 SHALL 由 actual common region 決定，不使用 local region_id 相等判斷；minimum SHALL 只取 geometry-consecutive external boundaries 全部適用 Cartesian comparisons 的共同 station 差，排除 internal shared lanes、不同共同區域及非相鄰 units。距離／verdict SHALL 來自同一次具名數值 predicate outcome，不從 flattened／sorted raw local centers fallback。

geometry-unevaluable、numeric-unresolved 或部分比較 SHALL 表示該次未完成評估，不可偽裝成上述三種成功的 boundary 狀態、no-applicable-pairs 或新的 None minimum。Application SHALL 保留 committed snapshot 與其 raw marker，不提交部分 result／cache；current typed outcome 與 saved assessment SHALL 分開。

Excel SHALL 保留既有材料／legality 範圍，不新增 Jack-distance 欄位；既有距離缺值投影如需輸出 SHALL 為 blank。DXF MUST NOT 為 None 建立虛構 Jack-distance 尺寸，piece／gap 幾何仍依各自 local 資料；本 change 已確認的比較語意來源文字 SHALL 可獨立輸出，不當作距離尺寸。Save／Load SHALL 保留既有 None／null、verdict 及 marker absence／raw value，不重跑 Phase 2 或自動升級語意。

#### Scenario: 沒有鄰居

- **WHEN** 已完整建立共同評估的目標 unit 沒有 geometry neighbor
- **THEN** boundary status SHALL 是 no_neighbor，distance=None、UI「不適用」
- **AND** saved／current common assessment SHALL 與未重算的歷史來源區分

#### Scenario: 有鄰居但無共同實際區域

- **WHEN** 已完整共同評估的 boundary 有兩個 units，但沒有 actual common region 相同的 comparisons
- **THEN** status SHALL 是 no_common_actual_region，distance=None、spacing 通過，不代表 individual plans 合法
- **AND** MUST NOT 產生 numeric fallback 或距離不足 penalty

#### Scenario: 有適用 comparisons

- **WHEN** 同向 gate 通過且共同評估有一個以上 actual common region 相同的 pairs，數值結果可判定
- **THEN** status SHALL 是 applicable_comparisons，distance 取全部適用 pairs 的共同 station 差最小值
- **AND** 499／500／501 mm SHALL 分別失敗／通過／通過，門檻附近引用同次精密 predicate，不用 raw local 差或顯示值再判

#### Scenario: null round-trip

- **WHEN** GlobalSolution min_jack_distance=None 並保存再載入
- **THEN** JSON SHALL 是 null、runtime 恢復 None，valid／reason／score 及 marker 有／無與原值不變，formatter 不拋 float(None) 錯誤
- **AND** exact common marker 的 saved 狀態 SHALL 為 no-applicable-pairs；無／未知 marker 的 common 狀態 SHALL 為 unassessed，不宣稱 Load 重算

#### Scenario: 無適用距離的輸出

- **WHEN** 可見且已完成共同評估的成果全部沒有適用 same-common-region distance
- **THEN** Excel SHALL 沿用材料／合法性與已確認來源欄位，DXF SHALL 無虛構 Jack-distance 尺寸
- **AND** 歷史未重算成果仍 SHALL 依 U1 允許附來源標示匯出，不假稱已證明無適用距離

#### Scenario: local編號不同但共同同區仍有適用距離

- **WHEN** 相鄰兩 Jack 的 local region_id 不同，但 actual common region 相同
- **THEN** SHALL 建立 applicable_comparisons，取共同 station 差判定 minimum／500 mm
- **AND** MUST NOT 因 local 編號不同回傳 no_common_actual_region／None

#### Scenario: local編號相同但共同不同區沒有適用距離

- **WHEN** 相鄰 boundary 的 local region_id 相同，但沒有任何 actual common region 相同的 Jack pair
- **THEN** SHALL 為 no_common_actual_region、distance=None，不以 local 同號強行比較

#### Scenario: 數值無法判定不是沒有適用pair

- **WHEN** 同共同區域有適用 pair，但數值 predicate 到最大精度仍無法判定
- **THEN** current typed assessment SHALL 為 numeric-unresolved，不產生新的已完成 minimum／verdict
- **AND** SHALL 停止該次 operation，保留原 result／marker／cache／dirty，不改成 no_common_actual_region 或成功的 None distance

### Requirement: DXF 新匯入支撐必須保留未分組

DXF 圖層辨識、Review、Pause 與完成匯入 SHALL NOT 推導或套用一般支撐 Zoning；新 imported Strut rows 的 `Zoning` SHALL 是空字串，MUST NOT 套用 DXF-Zn、共用 `DXF`、逐支自動名稱或 Waler／材料分類替代值。正式接受的 SharedLayoutGroup relationship SHALL 仍完整保留，兩 lane 的 Zoning 均留白。

Append SHALL 保留所有既有 rows 的 Zoning，僅新增留白 rows；Replace SHALL 對本次新 rows 留白，不從舊 geometry 繼承分組。未分組 rows SHALL 可編輯與保存，但不參與任何非空 Zoning 的求解；Main SHALL 說明需先指定分區，且不阻止其他已分組支撐求解。

#### Scenario: 完成匯入仍不自動分區

- **WHEN** 使用者完成 Review 並以 Replace 匯入兩支或多支支撐
- **THEN** 所有新支撐 Zoning SHALL 留白
- **AND** SHALL NOT 執行幾何／Waler-chain 分組或繼承舊分區

#### Scenario: Append 保留舊分組

- **WHEN** 原 Project 已有 Z1、Z2，另以 Append 匯入新支撐
- **THEN** 原 rows 的名稱及 membership SHALL 不變
- **AND** 新 rows SHALL 留白，不與 Z1／Z2 或同一 DXF 名稱合併

#### Scenario: 雙路關係保留但分區不猜測

- **WHEN** 完成匯入包含已接受的 SharedLayoutGroup
- **THEN** SHALL 保留兩 lane IDs、shared relationship、canonical mapping 及 constraint association
- **AND** 兩 lane 的 Zoning SHALL 均為空，後續由使用者指定相同分區

#### Scenario: 未分組不阻擋已分組求解

- **WHEN** 有未分組 rows 及合法的 Z1，使用者選擇 Z1 求解
- **THEN** 只有 Z1 rows SHALL 參與該次求解
- **AND** 若全部 rows 皆未分組，Main SHALL 顯示先指定分區的指引，不建立空字串群組

### Requirement: 歷史 spacing 成果不得冒充共同評估

載入已有 Support result 時，系統 SHALL 先依 support-common-regions 的獨立成果語意分類，不使用 Project schema 4、local region_id、stored valid 或舊 adjacency／minimum 直接宣稱共同評估已完成。局部／未知語意的 committed result SHALL 保留原值與來源；對新共同規則的 minimum／validity／pair view SHALL 為 unavailable，唯讀試算 SHALL 與正式保存值分開。

歷史 committed result SHALL 可顯示及匯出，並逐成果附「舊語意／來源未確認；共同規則未重算」限定。來源限定 SHALL 與 engineering valid／reason 分開；舊 minimum 或 valid=True SHALL NOT 被當成新共同判定。匯出 SHALL NOT 為此自動重算、補 marker 或新增確認流程。

只在完整明確重算提交後 SHALL 更新其語意與比較衍生值；檢視、存檔、no-op 不改。已保存 common 快照 SHALL 仍保留前置「Load 不重判」契約，不能宣稱載入時重新跑過 geometry／spacing；完整資料毀損仍依原結構與 placements 檢查拒絕。

#### Scenario: 舊距離不能填入新 minimum

- **WHEN** 無／未知 marker 的 result 有 stored minimum=1000 mm
- **THEN** SHALL 可保留原歷史值，但不得將其呈現為已驗證的 common station 差
- **AND** 即使舊 pair diagnostics 齊全，current common minimum SHALL 仍為 unavailable

#### Scenario: geometry 無法建立時保留歷史快照

- **WHEN** 舊 result 在新共同幾何／目標檢查中不能重算
- **THEN** SHALL 保留歷史布局、原 verdict、分數、距離與來源，顯示新規則評估未完成
- **AND** SHALL 不補 marker、不清空資料或將舊 valid 當新合法性

#### Scenario: 看過 Editor 不升級歷史 spacing

- **WHEN** 舊 result 只被開啟檢視、no-op 確認或取消
- **THEN** SHALL 不提交新 comparison records 或 marker，metadata／時間／dirty 不變

#### Scenario: 舊 spacing 判定可匯出但不成為共同判定

- **WHEN** 使用者匯出帶有歷史 minimum／validity 的 legacy-or-unknown committed result
- **THEN** SHALL 保留原工程值，對該成果附未共同重算的來源限定
- **AND** 材料數量及 Jack 實體座標 SHALL 仍依正式 local pieces／placements，不以 common projection 改寫
- **AND** SHALL 不產生 current common minimum／validity 或提交新語意 marker
