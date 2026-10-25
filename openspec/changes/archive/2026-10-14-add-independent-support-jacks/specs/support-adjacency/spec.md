# 同區域多 Jack 相鄰檢核

## 閱讀導航

- **P0 現在必讀**：「同一 Zoning 的 From→To 必須同向才可求解」、Adjacent Jack spacing、SharedLayoutGroup external fact Requirements。
- **P1 實作前閱讀**：Phase 2、manual editing、minimum distance、diagnostics Requirements；對照 `../../design.md` D4～D6。
- **P2 需要時再讀**：主規格 Zoning geometry／unit ordering 與 validation failure；它們仍維持既有契約。DXF initial Zoning 演算法可先跳過。

## 已確認的方向決策（U1）

**規劃就緒（已授權 apply；實作／驗證進度見 `../../tasks.md`）**：使用者選擇同一 Zoning 的 From→To 方向不一致時拒絕求解，待其統一。common_direction與midpoint投影仍不代表normalized longitudinal station；本delta不新增canonical transform、共同世界原點或實體柱identity mapping。

通過同向gate後，station仍從各自From量測，相等的local actual region_id依既有同向柱序語意作同區比較；不按Waler ID、Jack ordinal或target猜測。既有<=5°／<=5 mm／projection-tie及geometry pair set不改；全組同向可朝任一邊，僅反轉部分axes則拒絕。全組反轉不保證未同步local資料／pieces的distance或region結果不變。

## MODIFIED Requirements

### Requirement: Adjacent Jack spacing shall use longitudinal station offset

每個 geometry-adjacent、跨 unit boundary SHALL 在全Zoning同向gate通過後，只針對相等local actual region_id的Jack pairs 檢查 `abs(first.center - second.center) >= 500 mm`。適用 pairs SHALL 是雙方全部實體 Jack facts 中相同實際區域的笛卡兒組合，而非按 Jack ordinal 配對；若人工讓同側兩支 Jack 在同區，亦 MUST 完整比較。不同實際區域 MUST NOT 比較、不產生 hard issue。local center SHALL 從各Strut自身From沿軸線量測，region SHALL 使用該local frame的既有柱序公式；MUST NOT 建立共同原點、物理柱重新配對、L−center轉換、角度投影／長度縮放或二維歐氏距離。即使支撐只配置一支，也 SHALL 使用此同區篩選。無共同實際區域的 boundary SHALL 通過 spacing，且距離為不適用，不得以 0、平均中心或第一支代替；此spacing豁免 MUST NOT 豁免方向gate。

#### Scenario: Adjacent station offset below 500 mm is illegal

- **WHEN** 同向gate通過的兩個geometry-adjacent units同區Jack pair，其local station offset `< 500 mm`
- **THEN** 系統 SHALL 將該 candidate combination 視為 hard-constraint failure

#### Scenario: Adjacent station offset at or above 500 mm is legal

- **WHEN** 兩個 geometry-adjacent units 同區 Jack pair 的 station offset `>= 500 mm`
- **THEN** 系統 SHALL 將該 pair 視為通過 Jack spacing constraint
- **AND** offset 正好為 `500 mm` SHALL 被接受

#### Scenario: Non-adjacent units are not compared for spacing

- **WHEN** 兩個 units 不是 geometry ordering 中的 consecutive units
- **THEN** 系統 SHALL NOT 對它們套用相鄰 Jack `500 mm` constraint

#### Scenario: The feature does not reinterpret Jack station

- **WHEN** 系統計算 adjacency spacing
- **THEN** 系統 SHALL 使用完整 Jack facts 中沿各支撐軸線的 center station
- **AND** SHALL NOT 建立 canonical Jack coordinate transformation
- **AND** SHALL NOT 根據二維 Project 座標重新計算 Jack distance

#### Scenario: 不同實際區域不比較

- **WHEN** 相鄰 units 的 Jack 實際區域不同
- **THEN** 即使 station 差小於 500 mm，系統 MUST NOT 以該組 Jack 判定 spacing invalid
- **AND** 若沒有其他同區 pair，boundary distance SHALL 為不適用

#### Scenario: 單 Jack 與雙 Jack 依區域配對

- **WHEN** A 有區域 2 的 Jack，B 的第一支在區域 1、第二支在區域 2
- **THEN** spacing SHALL 比較 A 的 Jack 與 B 的第二支
- **AND** SHALL NOT 依 first-to-first ordinal 比較

#### Scenario: 同區多個 Jack 全部比較

- **WHEN** 相鄰兩個 units 各有兩支實際區域皆為 2 的 Jack
- **THEN** SHALL 比較四個跨 unit 同區 pairs
- **AND** 任一距離小於 500 mm SHALL 使 boundary invalid

#### Scenario: 不跳過沒有共同區域的中間 unit

- **WHEN** geometry order 為 A、B、C，A／C 有同區 Jack 而 B 沒有該區 Jack
- **THEN** SHALL 保留 A↔B、B↔C adjacency，MUST NOT 新增 A↔C 比較

### Requirement: SharedLayoutGroup shall expose one external Jack fact

同一 SharedLayoutGroup 的兩條 lanes SHALL 共用相同 ordered layout，且全部 Jack center 序列 SHALL 一致。對外 SHALL 暴露一份包含完整 Jack placements 的 unit fact；一份 fact 可含一支或兩支 Jack，而非一個 scalar center。group-level 每支 Jack 的實際 region SHALL 以共同 center 與合併後的 Column stations／pile_centers，逐支使用既有 get_jack_region_id 規則決定。lane 長度或排列順序 MUST NOT 決定 region。組內一般 spacing SHALL 豁免；每個對外 boundary 的同區 Jack comparisons SHALL 計一次，材料仍按兩條實體 lane 分別計數。任一 Jack station 不一致 SHALL 回報 SHARED_JACK_INVARIANT_VIOLATION，不任選第一支或某一 lane。

#### Scenario: Shared Jack mismatch is an invariant violation

- **WHEN** 同一 `SharedLayoutGroup` 兩支 lanes 的 完整 Jack center 序列不同
- **THEN** 系統 SHALL 回報 `SHARED_JACK_INVARIANT_VIOLATION`
- **AND** SHALL NOT 任意選用任一 lane 的 Jack station
- **AND** SHALL NOT 將它降級為一般 region mismatch

#### Scenario: Shared group region uses merged pile centers

- **WHEN** 同一 `SharedLayoutGroup` 兩支 lanes 具有相同完整 Jack center 序列
- **AND** 兩支 lanes 的 Column stations 已合併為 shared `pile_centers`
- **THEN** 每支 group-level Jack 的實際 region SHALL 由該支 shared Jack center 與 merged `pile_centers` 透過既有 `get_jack_region_id()` 唯一決定
- **AND** row order 或 lane order SHALL NOT 改變各 Jack 的 region

#### Scenario: Lane length difference does not define the group region

- **WHEN** 同組 lanes 通過 `<= 5 mm` Zoning length validation
- **THEN** 系統 SHALL NOT 以 lane 平均長度、`representative_length` 或任何 length-based rule 計算 group-level Jack region

#### Scenario: Internal shared lanes do not form an adjacency boundary

- **WHEN** 兩支 lanes 屬於同一 `SharedLayoutGroup`
- **THEN** 系統 SHALL NOT 執行組內一般 `500 mm` spacing
- **AND** SHALL NOT 產生組內 Jack region consistency penalty

#### Scenario: External group boundaries are counted once

- **WHEN** geometry unit order 為 `Normal A, SharedLayoutGroup G1, Normal B`
- **THEN** adjacency pairs SHALL 為 `A ↔ G1` 與 `G1 ↔ B`
- **AND** 每個 external boundary 的 spacing 與 region consistency SHALL 各計算一次
- **AND** SHALL NOT 建立一般工程 pair `G1-A ↔ G1-B`

#### Scenario: 第二個共同位置不一致

- **WHEN** shared lanes 第一支 center 相同但第二支 center 不同
- **THEN** SHALL 回報 shared Jack invariant violation 並指出第二支 facts
- **AND** 不得只驗證第一支而採用新 result

#### Scenario: 雙路雙 Jack 對外不重複

- **WHEN** shared unit 含兩支共同 Jack 且與普通 unit 相鄰
- **THEN** SHALL 比較共同 facts 的適用同區 pairs 一次
- **AND** 材料統計仍 SHALL 計 shared lanes 共四支 Jack

### Requirement: Jack region consistency shall use the same adjacency pairs

Jack region consistency SHALL 與 spacing 使用相同 geometry adjacency boundaries 及實際同區 Jack pair 集合。不同 region MUST NOT 比較或添加一致性 penalty；同區 pair 的 region difference 為 0，因此 GlobalSolution 的既有 jack_region_penalty component SHALL 為 0。系統 MUST NOT 再以第一支、平均區域、目標區域序列或不同區域配對添加懲罰。保留既有 score component 名稱及數值權重，不新增 replacement penalty；本 change 明確改變跨區比較的適用範圍，並非聲稱舊 global scores／ranking 全部不變。

#### Scenario: Region penalty follows geometry adjacency

- **WHEN** 系統重算一個 Support global solution
- **THEN** 每一組適用 spacing／region comparison 的 pair SHALL 來自 geometry-based adjacency contract
- **AND** SHALL NOT 來自 flattened physical-plan list order

#### Scenario: Shared group region penalty is not duplicated

- **WHEN** `SharedLayoutGroup` 與一個外部 unit 相鄰
- **THEN** 系統 SHALL 使用 完整 group-level Jack facts 計算對外適用 pairs，region penalty 為 0
- **AND** SHALL NOT 因兩支 physical lanes 重複計分

#### Scenario: 人工跨區仍沒有區域懲罰

- **WHEN** 相鄰 units 使用不同於彼此或目標的實際 Jack regions
- **THEN** 跨區 Jack SHALL 不比較且 region penalty SHALL 為 0
- **AND** 不得因區域不同單獨改成 invalid

### Requirement: Phase 2 shall consume the geometry adjacency contract

Support Phase 2 SHALL 依 deterministic geometry unit order 處理 candidates，並 SHALL 以 unit adjacency 及完整 Jack facts 套用實際同區 spacing 與 region consistency。Algorithms SHALL NOT 從 flattened `SupportPlan` list、Project rows 或 `SharedLayoutGroup` member expansion 重新推測 adjacency。

#### Scenario: Row reorder does not alter Phase 2 engineering results

- **WHEN** 相同 Project geometry 以不同 row order 求解，且 Solver settings 相同
- **THEN** Phase 2 SHALL 使用相同 adjacency pair set
- **AND** `500 mm` legality 與 Jack region penalty SHALL 保持相同

#### Scenario: Shared member expansion does not create extra transitions

- **WHEN** Phase 2 內部保留 `SharedLayoutGroup` 的兩支 physical plans
- **THEN** 系統 SHALL NOT 將兩支 lanes 之間的 list transition 解讀為一般 adjacency
- **AND** member expansion order SHALL NOT 改變 group 對外的 adjacency pairs

#### Scenario: Search stages use the same adjacency

- **WHEN** Support global search 升級至不同 search stage 或 Phase 1 candidate cache 命中狀態改變
- **THEN** 所有 stages SHALL 繼續使用同一份 geometry adjacency contract

### Requirement: Manual support editing shall reuse geometry adjacency

人工修改 Support plan 後的全域重算、neighbor checks 與結果分析 SHALL 使用與 initial solve 相同的 geometry adjacency semantics，並 SHALL NOT 以現有 `solution.plans` 順序作為 adjacency。

#### Scenario: Manual recalculation uses the initial-solve pair set

- **WHEN** 使用者人工修改一個 Support plan 並觸發 staged global recalculation
- **THEN** 系統 SHALL 重建或取得當前 Project geometry 的 adjacency contract
- **AND** SHALL 以該 contract 重新檢查 spacing 與 region consistency

#### Scenario: Manual neighbors are external unit neighbors

- **WHEN** 使用者檢視普通 Strut 或 `SharedLayoutGroup` member 的前一支／後一支支撐
- **THEN** neighbor checks SHALL 回報 geometry unit order 中的 external previous／next units
- **AND** SHALL NOT 將同組另一支 lane 當作一般 `500 mm` spacing neighbor

#### Scenario: Invalid manual adjacency is not committed

- **WHEN** 人工修改後無法建立有效 geometry adjacency 或發生 shared Jack invariant violation
- **THEN** staged result SHALL NOT 被 commit
- **AND** 現有 committed result SHALL 保持不變

#### Scenario: 人工移動第二支必須使用實際區域

- **WHEN** 使用者將第二支移至新的實際 region 並成功 staging
- **THEN** SHALL 以兩支的完整實際 facts 重建同區 comparisons
- **AND** 未符合自動目標本身 MUST NOT 使方案 invalid
- **AND** 一般 spacing 違規仍依既有 engineering-invalid 確認保存流程處理

### Requirement: Minimum adjacent Jack distance shall use geometry adjacency

GlobalSolution.min_jack_distance SHALL 為同向gate通過後全部geometry-based跨unit boundaries上實際同區Jack pair的local station差之最小值。組內 shared lanes、不同實際區域及非相鄰 units MUST 排除。沒有任何適用同區 pair 時 SHALL 表示無相鄰距離資料，不得填 0、無限大或虛構距離；這亦適用有兩個以上 units 但彼此沒有共同區域。方向gate失敗 SHALL 是求解／重算拒絕，不得以無適用距離冒充成功結果。

#### Scenario: Minimum distance uses only consecutive units

- **WHEN** 一個 Zoning 含有兩組以上 geometry adjacency pairs，且至少有一個適用同區 Jack comparison
- **THEN** `min_jack_distance` SHALL 等於這些 boundaries 上所有適用同區 Jack pairs 的 station offsets 最小值

#### Scenario: Fewer than two units has no adjacent distance

- **WHEN** 一個 Zoning 少於兩個 adjacency units
- **THEN** `min_jack_distance` SHALL 表示沒有相鄰距離資料

#### Scenario: 多個 units 但沒有適用同區 pair

- **WHEN** Zoning 有多個 geometry-adjacent units 而各 boundary 皆無共同實際 region
- **THEN** min_jack_distance SHALL 是runtime None、JSON null，UI「不適用」
- **AND** spacing summary SHALL 表示不適用，不能判為不足 500 mm

#### Scenario: 最小距離來自第二支

- **WHEN** 第二支的同區 comparison 是所有適用 pairs 中最短距離
- **THEN** min_jack_distance SHALL 使用該距離而非第一支距離

### Requirement: Diagnostics shall report geometry-based adjacency facts

Support validation、Phase 2、fallback、人工 neighbor checks 及 summaries SHALL 使用同一 geometry adjacency／實際同區 comparison contract。boundary diagnostics SHALL 保存雙方 unit／member identity、全部 Jack identity／center／實際 region、適用同區 pairs 的 distance／500 mm verdict、region difference／penalty 為 0，以及 shared context。不同區域 SHALL 標示 skipped／not-applicable，不得以缺少共同 region 當成錯誤。structured status SHALL 明確分成no_neighbor、no_common_actual_region、applicable_comparisons。完整engineering issues SHALL 讀正式issue collection，不從primary reason文字拆解；safe facts與not-evaluable metadata均可詳細呈現。shared invariant diagnostics SHALL 指出所有不一致位置。

#### Scenario: Pair diagnostics match solver pairs

- **WHEN** Phase 2 建立 adjacency-pair diagnostics
- **THEN** diagnostics 中的 pair set SHALL 與 spacing 及 region consistency 實際使用的 pair set 相同
- **AND** SHALL NOT 由 `solution.plans` list order 另行產生 pairs

#### Scenario: Invalid angle diagnostic is explicit

- **WHEN** Zoning 因 angle difference `> 5°` 失敗
- **THEN** diagnostic SHALL 包含 Zoning ID、涉及的 Strut IDs、實際角度、`5°` tolerance 與 Phase 2 未執行的說明

#### Scenario: Invalid length diagnostic is explicit

- **WHEN** Zoning 因 length difference `> 5 mm` 失敗
- **THEN** diagnostic SHALL 包含 Zoning ID、涉及的 Strut IDs、實際長度或長度差、`5 mm` tolerance 與 Phase 2 未執行的說明

#### Scenario: Projection tie diagnostic is explicit

- **WHEN** Zoning 因 unit projection difference `<= 1 mm` 失敗
- **THEN** diagnostic SHALL 包含發生 tie 的 units、實際 projection difference、`1 mm` tolerance 與 Phase 2 未執行的說明

#### Scenario: Shared Jack invariant diagnostic is explicit

- **WHEN** `SharedLayoutGroup` 兩支 lanes 的 任一 Jack stations 不一致
- **THEN** diagnostic SHALL 識別 group 與兩支 member IDs
- **AND** SHALL 明確說明這是 shared-layout invariant violation，而非一般 Jack region mismatch

### Requirement: Existing unrelated solver behavior shall remain unchanged

此 capability SHALL 保護既有 DXF initial Zoning、無向angle／length及projection-tie驗證、midpoint unit ordering、consecutive unit pair set、Jack region formula／boundary、SharedLayoutGroup identity 與 station 距離定義。support-jack-configuration 與 Project delta 明確改變的數量、候選、完整 facts 及 schema，以及本 capability 新增的From→To同向gate與同區 spacing／region penalty 適用範圍 SHALL 依其新規格執行。原無向幾何的endpoint reversal不變性 SHALL NOT 被解讀成混合方向可通過新增求解gate。除此之外，Waler Solver、DXF recognition、CandidatePoint、材料比例及搜尋數值設定 MUST NOT 改變。

#### Scenario: General DXF recognition remains unchanged

- **WHEN** DXF Import 為已辨識的 Struts 建立初始 `Zoning`
- **THEN** 此步驟 SHALL 消費既有 member recognition 的結果
- **AND** SHALL NOT 改變哪些 DXF entities 被辨識為 Strut 或其他工程構件

#### Scenario: Existing Jack region rule is preserved

- **WHEN** 系統計算普通或 shared unit 的 Jack region
- **THEN** 系統 SHALL 繼續使用現有 `get_jack_region_id(jack_center, pile_centers)` 語意
- **AND** SHALL NOT 引入 length-based region rule

#### Scenario: Phase 1 and persistence contracts remain unchanged

- **WHEN** 本 capability 被套用
- **THEN** 等價單 Jack Support Phase 1 candidate behavior SHALL 保持不變；雙 Jack SHALL 依 support-jack-configuration 處理
- **AND** Project persistence SHALL 使用本 change 明確規定的 schema 4，且不提供舊結構 migration

## ADDED Requirements

### Requirement: 同一 Zoning 的 From→To 必須同向才可求解

每次Support自動求解及相關人工staged全域重算／neighbor或analysis建立adjacency時，系統 SHALL 檢查當前Zoning所有physical Struts的有向From→To，包括每條SharedLayoutGroup lane。全組在既有近似平行範圍內同向 SHALL 接受，全組一起朝反方向亦 SHALL 接受；混合相反方向 SHALL 以`ZONING_DIRECTION_INCONSISTENT`拒絕該Zoning求解／重算，待使用者統一。不同Zoning SHALL 各自檢查，MUST NOT 強制全專案同方向或同一FromWaler／ToWaler ID。

此gate SHALL 在自動Phase1生成／候選cache使用及Phase2前執行；不同Jack regions、shared組內spacing豁免或沒有external neighbor MUST NOT 豁免有向檢查。原無向angle `<=5°`、length `<=5 mm`及projection-tie邊界 SHALL 保持，不新增角度門檻，也不放寬長短支撐限制；方向gate與原幾何驗證 SHALL 分層，原endpoint reversal不影響無向幾何的語意仍維持。

方向失敗的正式diagnostic SHALL 包含Zoning、涉及的Strut IDs、各自From／To Waler IDs與有向axis facts，明確提示統一From→To方向後重試，並指出求解／Phase2未執行。系統 MUST NOT 生成fallback result、commit manual draft、猜測spacing或改input、既有results／cache、DXF state、path與dirty state。系統 MUST NOT 自動交換endpoints、Waler identities、Column／Beam stations、targets或pieces；本change不新增方向修正UI。使用者明確修改input後 SHALL 遵循既有invalidation流程，不保證保留舊result。

Main編輯與保存、schema4 Open SHALL NOT 套用此Solver gate，MAY保留待修正的混合方向Project；Open仍須符合其結構及projection契約。已有schema4成果 SHALL 原樣hydrate，不在Open重算方向verdict；下一次明確求解／人工重算 SHALL 執行gate。既有DXF shared canonical endpoint mapping SHALL 保持，gate只讀其正式Project投影後的axes，不修改recognition或來源資料。

#### Scenario: 混合方向先拒絕求解

- **WHEN** 同一Zoning兩支Project Struts一支左→右、另一支右→左，雖然無向angle／length合格
- **THEN** SHALL 拒絕求解並提示涉及Strut及From／To方向，Phase1／Phase2與fallback皆不執行
- **AND** 原input、committed results、cache、DXF state、path及dirty state SHALL 不變

#### Scenario: 全組同向可朝任一邊

- **WHEN** 全部Project axes有向同向，包含全組右→左，且其他gate成立
- **THEN** SHALL 通過方向gate，不強制使用canonical正向或依第一筆row決定方向
- **AND** SHALL 保留各自local center／region；不承諾未同步local資料的全組反轉保持spacing結果

#### Scenario: 不同圍令ID不等於方向衝突

- **WHEN** 相鄰Struts連接不同Waler IDs但有向axes同向且其他幾何gate成立
- **THEN** SHALL 通過方向gate，不要求相同Waler pair或依ID文字順序判方向

#### Scenario: 不同區域仍須統一方向

- **WHEN** 同一Zoning沒有適用同區Jack pairs，但physical axes方向混合
- **THEN** SHALL 拒絕求解，不以no_common_actual_region或None distance豁免方向gate

#### Scenario: Shared lanes及外部支撐共同檢查

- **WHEN** 一條shared lane與同Zoning其他physical Struts反向，即使僅有一個shared unit
- **THEN** SHALL 拒絕；row reorder／lane order不改判定或diagnostic涉及的identity
- **AND** source反向DXF members若經既有mapping後Project全組同向 SHALL 不因source方向被拒絕

#### Scenario: 不同Zoning方向互不限制

- **WHEN** Zoning A全左→右而Zoning B全右→左
- **THEN** SHALL 分別通過方向gate，不做跨Zoning方向比較
- **AND** 單一普通Strut的Zoning SHALL 自然通過方向gate

#### Scenario: 人工重算共用拒絕語意

- **WHEN** 人工staging／neighbor／analysis讀取混合方向的目前Zoning
- **THEN** SHALL 回報相同方向gate failure，不commit draft或輸出猜測的spacing
- **AND** committed result SHALL 不變，不能當成可確認保存的一般500 mm工程違規

#### Scenario: 保存與載入不套用方向求解gate

- **WHEN** 混合方向Project及已保存成果符合schema4結構與projection契約
- **THEN** SHALL 允許保存／載入並保留既有verdict，不自動反轉或修補input
- **AND** 下一次明確求解／人工重算 SHALL 拒絕，待使用者統一後重試

### Requirement: 沒有適用同區距離必須以單一缺值契約表示

Algorithm／Application projection SHALL 用`float | None`；沒有適用same-region comparison時為None，JSON為null，loader保留null，不改0／Infinity。UI SHALL 顯示「不適用」，formatter MUST NOT 對None呼叫float()；score／sorting MUST NOT 把None視為0距離或添加不足500的penalty。

structured diagnostics SHALL 區分no_neighbor、has-neighbor但no_common_actual_region、applicable_comparisons。最小距離只取全部geometry boundaries適用同區comparison的min，排除internal shared lanes／different regions／nonadjacent units。None時不得從flattened／sorted raw centers計算fallback。

Excel目前沒有Jack-distance欄位，SHALL 維持既有材料／legality範圍，不為本change新增該欄；若既有projection需表示缺值 SHALL 使用blank。DXF MUST NOT 為None建立虛構距離標註，僅輸出實際piece／gap。Save／Load SHALL 保留None／null而不重跑Phase2或改saved verdict。

#### Scenario: 沒有鄰居

- **WHEN** 目標unit沒有geometry neighbor
- **THEN** status SHALL 是no_neighbor，distance None，UI顯示不適用

#### Scenario: 有鄰居但無共同實際區域

- **WHEN** boundary有兩個units而沒有適用同區comparisons
- **THEN** status SHALL 是no_common_actual_region，distance None、spacing通過，不代表individual plans通過
- **AND** MUST NOT 產生numeric fallback或距離不足penalty

#### Scenario: 有適用 comparisons

- **WHEN** 同向gate通過且boundary有一個以上local實際同區pairs
- **THEN** status SHALL 是applicable_comparisons，distance取真實最小station差
- **AND** 499／500／501 mm SHALL 分別依既有<／=／>邊界判斷

#### Scenario: null round-trip

- **WHEN** GlobalSolution min_jack_distance是None並保存再載入
- **THEN** JSON SHALL 是null、runtime恢復None，valid／reason／score不變且formatter不拋float(None)錯誤

#### Scenario: 無適用距離的輸出

- **WHEN** 可見成果全部無適用same-region distance
- **THEN** Excel SHALL 沿用既有材料及合法性輸出，DXF SHALL 無虛構Jack-distance尺寸

