# 單支 Jack 設定與跨支撐共同區域比較

## 閱讀導航

- **P0 現在必讀（2 項）**：「自動配置逐支符合目標而人工配置使用實際區域」與「目標區域 multiset 不建立永久 Jack identity」。本 delta 只替換這兩項的跨 unit 比較語意，保留單支局部設定、完整位置資料與人工保存契約。
- **P1 實作前閱讀**：`../support-common-regions/spec.md` 的唯一映射、嚴格共同目標、Shared 各 lane facts、人工配置與「必要接點與共同區域必須維持獨立契約」；`../support-adjacency/spec.md` 的 spacing、SharedLayoutGroup 與 minimum；`../../design.md` D0.2／D0.4／D3～D5。自動目標在候選生成前檢查，actual Jack 在候選產生後比較。
- **P2 需要時再讀**：已同步主規格 `../../../../specs/support-jack-configuration/spec.md` 的完整 placements／快取／評分／輸出規則，以及 `../../design.md` D6 的 marker、raw diagnostics 與歷史成果政策。本輪不修改上述主規格；DXF 辨識、Waler Solver 與材料設計可先跳過。

本文件為既有 capability 的完整 MODIFIED delta。兩條 requirements 的原有 7 個 scenarios 全數保留；局部區域資料仍是單支正式資料，共同區域對應僅供本次比較，不建立另一份 Project truth。

## MODIFIED Requirements

### Requirement: 自動配置逐支符合目標而人工配置使用實際區域

自動候選 SHALL 具有指定數量；local placements 按 local center 排序所得 actual local region 序列，SHALL 與 canonical local target multiset 逐項相同（包含重複個數），MUST NOT 只比較 set 或把槽位當永久 Jack 身份。local region 本身的定義 SHALL 維持：使用每支 Jack 中心 station 與正式 effective 中間柱 stations 的既有分類公式，首柱前為 1，柱 station 屬柱後區域，最後一柱後為 `N+1`；無柱為區域 1。Project 的 local targets／centers／regions／pieces 及既有保存投影驗證 SHALL 不因共同對應而改寫。

自動求解 SHALL 在 Phase 1／候選 cache 前，依 support-common-regions 完成幾何、現場柱列、每條 physical lane 的 local target 唯一共同映射、shared target 一致性與 unit-level 嚴格目標檢查；shared 兩 lane SHALL 折為一個 unit 參與嚴格目標，而非按兩根重複計算。候選生成後 SHALL 逐 lane 核對全部 actual common regions 與各自 mapped target multiset，MUST NOT 以 lane 展開後的 fact 數改寫 JackCount，也不把兩 lane 的 actual multiset 合併後與單 lane 目標比較。無法唯一映射或嚴格目標衝突 SHALL 明確回報並保留既有 result／input／cache／dirty，不猜區或移動 Jack。

跨 unit SHALL 先通過 From→To 同向與正式群組幾何 gate，再依 support-adjacency 的既有 geometry-consecutive unit boundaries，比較全部 actual common region 相同的實體 Jack Cartesian pairs，使用共同縱向投影距離 `>= 500 mm`（等號接受）；不同共同區域 SHALL 跳過，無適用 pair 的 distance SHALL 為 None。MUST NOT 以 local region_id 相等、Jack ordinal、target 或 raw local station 差代替實際共同比較。共同柱列 SHALL 從當前正式 source station／axis 衍生，不重建或要求持久化 DXF Column identity，不增加未實際遇到柱的支撐之物理避讓。

SharedLayoutGroup SHALL 保持相同 ordered layout 與全部 local Jack centers invariant，仍作為一個求解單位；依已確認 B，各 lane 的每個實體 Jack SHALL 用自身 actual position 決定 common center／region。每個外部 unit boundary SHALL 僅建立一次並涵蓋全部適用 physical pairs；MUST NOT 平均兩 lane Jack 位置、只取第一 lane，或因兩個對應 Jack 分屬不同共同區域就新增拒絕。shared 內部兩 lane SHALL 不互查一般 500 mm spacing，材料仍按兩份實體 layout 計量。

目標區域 SHALL 是自動搜尋 filter，MUST NOT 作為人工 layout 的 hard constraint 或 score。人工跨目標區域的 layout SHALL 依各實體 Jack 的 actual common region 及其他 hard constraints 評估；不同實際共同區域的外部相鄰 Jack 不比較 spacing，但不豁免方向／幾何 gate。可解析且可完整評估的 engineering-invalid layout SHALL 沿既有確認保存流程；幾何／來源／數值無法完整評估 SHALL 保留舊成果並拒絕不完整 staging。不可達目標或無合法候選 SHALL 提供涉及 Jack／區域的 diagnostics，MUST NOT 靜默換區、變更數量或以有限搜尋失敗宣稱工程無解。

此人工 target 豁免 SHALL 不解除已成立的 RequiredJoints hard constraints：必要交界／side 仍使用各支自身 From 的整數累積及 actual local region 評估，不換成 common region。Shared 兩 lane SHALL 可保留不同 own 三槽，逐 lane 驗證同一布局；共同目標一致性 MUST NOT 額外要求 RequiredJoints 相等。自動 required preflight、受限制搜尋、失敗 adoption／cache guards 與人工 stale／issue contracts SHALL 依 support-common-regions「必要接點與共同區域必須維持獨立契約」保留。

#### Scenario: 第二個目標也必須符合

- **WHEN** 設定 local 目標為 2、4，候選 actual local 區域為 2、3
- **THEN** 該候選 MUST NOT 進入 Phase 2
- **AND** SHALL 記錄第二個目標不符，而非只檢查第一支

#### Scenario: 人工跨目標區域可以合法

- **WHEN** 人工將 Jack 移至不同於其目標的區域，但數量、分離、joints、gap 及適用的同共同區域 spacing 均合法
- **THEN** layout／全域結果 SHALL 保持合法
- **AND** 顯示 SHALL 同時列出目標與實際區域，不以不符目標宣告 invalid

#### Scenario: 中間柱邊界沿用既有區域

- **WHEN** 中心恰在正式 local 中間柱 station
- **THEN** local 區域分類 SHALL 使用柱後的區域
- **AND** 現有 joint 禁區 SHALL 仍獨立計算，不因區域分類取得例外；共同區域另由 actual 投影分類，不回寫 local region

#### Scenario: 無中間柱而目標不存在

- **WHEN** 無柱 Strut 設定 local 目標 2
- **THEN** 求解 SHALL 明確回報區域不可達／候選不足並保留既有 result
- **AND** MUST NOT 改成區域 1 或添加假想中間柱；其他支撐產生共同柱列亦不得憑空增加本支 local 區域

#### Scenario: 局部編號不同但共同同區仍檢查間距

- **WHEN** 純 comparison fixture 的外部相鄰 Jack local region_id 不同，但 actual common region 相同且共同縱向差為 499.9 mm
- **THEN** SHALL 比較該 physical pair 並判 spacing 不合法，不因 local 編號不同而跳過
- **AND** SHALL 保留兩支的原 local metadata，不以此 comparison fixture 宣稱完整單支工程條件已通過

#### Scenario: 局部編號相同但共同異區不比較

- **WHEN** 人工評估中，外部相鄰 Jack 的 local region_id 相同、actual common region 不同，且該 boundary 沒有其他同共同區域 pairs
- **THEN** SHALL 跳過 spacing 並回 distance=None，不因 local 同號強制比較
- **AND** 個別工程規則及其他適用 boundaries SHALL 仍獨立檢查，不據此宣稱整體合法

#### Scenario: 雙路人工跨共同區域保留逐 lane 比較

- **WHEN** shared 完整 local layout／center invariant 成立，但兩個對應 Jack 的 actual common regions 不同
- **THEN** SHALL 保留共用配置，逐 lane 依實際位置與外部相鄰 unit 建立適用 physical pairs，不以平均代表區域或跨區本身拒絕
- **AND** shared 內部 SHALL 不形成一般 spacing pair，人工 SHALL 不套 automatic target gates

#### Scenario: 自動共同目標失敗先於候選與快取

- **WHEN** 自動求解的 local targets 無法唯一對應共同區域，或 shared／Zoning strict common targets 不一致
- **THEN** SHALL 在 Phase 1／candidate cache 使用前回報對應問題並保留原正式 state
- **AND** 人工另行評估可解析布局時 SHALL 不以該自動目標失敗代替 actual common comparisons 或新增人工 target hard constraint

#### Scenario: 人工目標豁免不解除必要側別

- **WHEN** 人工 actual Jack 跨出自動 target，但與 own required position 同屬 local region 且違反 inside／outside
- **THEN** SHALL 依 required evaluator 判工程 invalid，保留 own slot／local region／Jack 端點 facts，仍可依既有流程確認保存
- **AND** SHALL 不因 actual common region 不同跳過 required side，不以自動 target mismatch 取代該 issue

### Requirement: 目標區域 multiset 不建立永久 Jack identity

TargetJackRegions SHALL 保留重複區域 multiplicity 與 canonical 排序，輸入槽位 MUST NOT 識別永久實體材料。SharedLayoutGroup SHALL 要求兩 lane 的 canonical local target multiset 相同；result piece_index 只識別當前 ordered collection。自動求解的共同 target mapping SHALL 是當次正式幾何下的衍生 multiset，保留重複個數，並依 support-common-regions 逐 lane 驗證後以一個 shared unit 參與嚴格目標規則。

跨 unit SHALL 依同向 gate、既有 adjacency 及各 physical Jack 的 actual common region／共同 station 比較，不以 local region 編號相等或 ordinal 配對。衍生共同對應 MUST NOT 建立永久 normalized Jack／target identity、自動反轉 formal targets，或把共同編號回寫 Project 的 local targets／placements。人工移動後 SHALL 使用當下完整實際位置重建共同比較；formal target multiset 不因 actual ordinal 或共同區域改變而被重寫。

TargetJackRegions 的 canonical 排序 SHALL 不套用到 RequiredJoints；後者沿既有三槽 position／side 配對及空槽 identity 保存，不排序／壓縮，也不以目標槽位或 physical Jack facts 建立必要接點的永久 Jack 對應。

#### Scenario: 輸入順序正規化與 persisted 拒絕

- **WHEN** 使用者 draft 輸入 [4,2] 且完整設定合法
- **THEN** SHALL 以 [2,4] 一次採用；persisted loader 遇非 canonical [4,2] SHALL 拒絕而非排序修復

#### Scenario: 重複區域

- **WHEN** count2 且 targets 為 [2,2]
- **THEN** SHALL 保留兩個區域 2 的目標，不去重；自動布局需兩支各在該 local 區域並至少隔一段符合 separation 的 Steel
- **AND** 衍生 common target multiset SHALL 同樣保留兩筆 multiplicity，不因映到同一區而合併

#### Scenario: 人工移動改變 ordinal

- **WHEN** 使用者移動 pieces 使當前 Jack 順序／piece_index 改變
- **THEN** ordinal SHALL 隨當前 local station 順序改變，formal target multiset SHALL 不因移動而改寫

#### Scenario: 共同對應不建立永久 Jack 身份

- **WHEN** local 目標 [2,2] 在當次幾何下唯一映成共同 [R3,R3]，或人工移動改變實際共同區域
- **THEN** SHALL 保留 local 目標 [2,2] 與全部 local placements，使用衍生 common multiset／actual facts 完成本次比較
- **AND** SHALL 不儲存永久共同 Jack 身份、不依目標槽位配對，亦不以 shared 兩 lane 的 fact 數變更每 lane JackCount

#### Scenario: 目標排序不重排必要接點槽位

- **WHEN** local targets draft 從 [4,2] 正規化為 [2,4]，同支支撐的 RequiredJoints 三槽位置／side 並未排序
- **THEN** targets SHALL 沿原 canonical 規則採用，RequiredJoints SHALL 原樣保存槽位與配對，common mapping 不重排或複製設定
- **AND** required-search 等價槽位重排的 cache reuse 仍 SHALL 依當前槽位重建 facts，不把 target ordinal 當 slot 身份
