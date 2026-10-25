# 獨立千斤頂配置規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「支撐必須有明確的千斤頂數量及目標區域」、「兩支千斤頂之間至少隔一段合法鋼材」及「自動配置逐支符合目標而人工配置使用實際區域」。
- **P1 實作前閱讀**：「完整成果必須保留每支千斤頂的位置」、「候選及快取必須涵蓋全部千斤頂」及「多千斤頂評分必須延用既有構件計算」。
- **P2 需要時再讀**：「人工編輯與輸出必須呈現全部千斤頂」及「目標區域 multiset 不建立永久 Jack identity」；相鄰 spacing／方向讀 `../support-adjacency/spec.md`，存檔讀 `../project-input-row-schema/spec.md` 與 `../project-schema-compatibility/spec.md`。Waler／DXF recognition 可先跳過。
- **規則分類**：實際數量、尺寸、Steel separation 及既有禁區是 Engineering Hard Constraints；自動目標與 Jack-edge 是 Solver Preferences。有限候選／diversity 是 Search Heuristics，不保證完備；canonical multiset、完整 placements 與 persistence projection 是 Implementation Detail／資料契約。

## Purpose

讓同一支實體支撐可配置一支或兩支獨立千斤頂，明確保存數量與逐支目標區域，並使候選生成、合法性、完整位置資料、人工修改與成果輸出一致處理所有千斤頂。

## Requirements

### Requirement: 支撐必須有明確的千斤頂數量及目標區域

每支 Strut SHALL 有數量 `1` 或 `2`，以及長度相等的目標區域 canonical multiset；persisted representation SHALL 非遞減排序且保留重複個數。使用者輸入順序 MUST NOT 表示永久 Jack 身份，`[4,2]` 在完整draft驗證後可正規化為 `[2,4]`；loader要求本來canonical，不排序修補。UI SHALL 用「目標區域 1／2」表示槽位；結果中的Jack ordinal只表示當前local layout的station順序，移動可改ordinal。數量及區域編號 MUST 為真正正整數而非 bool。每個目標區域 SHALL 對應沿 From→To station、中間柱依位置排序切分的既有 Jack region，不得與 Support optimization `Zoning` 混用。設定 SHALL 支援同一 Zoning 內不同 Strut 使用不同數量／目標，雙路 group 則 SHALL 依既有同排列語意要求兩條 lane 的數量及 canonical target multiset（含multiplicity）完全一致。新建手動／DXF／CAD row SHALL 預設一支、目標區域 2，延用既有預設；增加第二支時使用者 MUST 完成第二個區域設定，系統 MUST NOT 猜測區域或自動改數量。更新不完整或不合法的設定 MUST 保留先前正式 row。

#### Scenario: 設定兩支獨立 Jack

- **WHEN** 使用者設定數量 2、目標區域 2 與 4
- **THEN** 系統 SHALL 保存兩個目標並準備兩支各 600 mm Jack 的求解輸入
- **AND** SHALL NOT 以一支 1200 mm Jack 代替

#### Scenario: 不完整或超出支援數量

- **WHEN** 數量為 0／3／bool，或數量 2 只提供一個區域，或區域含非正整數
- **THEN** 系統 MUST 拒絕採用設定並指出數量／區域問題
- **AND** 原正式 row、results、cache 與 dirty state MUST 維持不變

#### Scenario: 混合數量

- **WHEN** 同一 Zoning 中普通 Strut 分別設定一支與兩支 Jack
- **THEN** 系統 SHALL 允許此設定並逐支使用各自配置

#### Scenario: Shared group 的設定衝突

- **WHEN** 同一 SharedLayoutGroup 兩條 lane 的數量或目標區域配置不同
- **THEN** 求解輸入 MUST 明確拒絕該 group 並保留既有 committed result
- **AND** MUST NOT 任選一條 lane 的設定

### Requirement: 兩支千斤頂之間至少隔一段合法鋼材

完整 ordered layout 的 Jack 數量 SHALL 等於支撐設定，且每支 Jack SHALL 恰為 `600 mm`。兩支 Jack 中間 MUST 至少有一段正長、屬於該 Material Spec 可購買集合的 Steel piece；直接 Jack／Jack 或僅 Jack／Shim／Jack SHALL 為 engineering invalid。separation只是存在符合型別／正長／可購買尺寸的Steel，不代表這段所有接頭均合法。這項分離規則 SHALL 適用自動及人工配置；不得另加未確認的同支 Jack 中心距離門檻。全部 piece boundaries SHALL 繼續套用端部 `1600 mm`、Column `±830 mm`、Beam `±550 mm`、gap `0～150 mm` 及現有唯一 RC terminal Shim／Steel 例外。

#### Scenario: 中間有合法鋼材

- **WHEN** 兩支 600 mm Jack 中間至少有一段可用 Steel，且所有其他 hard constraints 成立
- **THEN** 該 layout SHALL 通過separation fact；整體validity仍獨立依size、Shim、gap、所有joint／Column／Beam／terminal／Steel checks判斷

#### Scenario: 直接相鄰或只隔 Shim

- **WHEN** layout 包含 Jack／Jack 或兩支 Jack 間僅有 Shim
- **THEN** layout SHALL 為 invalid 並指出兩個 Jack 間缺少鋼材

#### Scenario: 第二支 Jack 的接頭違規

- **WHEN** 第一支 Jack 相關 joints 合法，但第二支 Jack 任一 boundary 落入現有禁區
- **THEN** layout SHALL 為 invalid
- **AND** MUST NOT 因第一支合法而忽略第二支

#### Scenario: 不合法鋼材不形成合法分離

- **WHEN** 兩支 Jack 間只有不可購買的 Steel piece
- **THEN** layout SHALL 為 invalid 並完整保留分離及鋼材料長檢查事實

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

### Requirement: 完整成果必須保留每支千斤頂的位置

每個Support result SHALL 保留全部實體Jack的0-based piece_index、local center station、local actual region，以及完整structured validation issues／not-evaluable metadata。位置來源 SHALL 是ordered pieces與已驗證的effective input pile stations，不是stored center／region。clone、cache hit、shared assembly、signature、diagnostics、round-trip SHALL 保留完整資料；不得取第一支、平均中心或scalar fallback。無Support result的schema4 Project SHALL 仍可載入。

persisted consistency MUST 使用以下單一規則：

- placements數量恰等於實際pieces中的Jack數量；每個index是真整數而非bool、有效、指向Jack、無重複／無缺漏。工程count不等於input JackCount本身 MUST NOT 被當作結構毀損；已確認的count-invalid布局（包含0／超額Jack）SHALL 可保存及重開。
- placements SHALL 按當前local center嚴格遞增且與piece_index順序一致；equal／wrong order拒絕，不在load重排。
- center MUST finite且非bool，用pieces累積長度投影；absolute誤差 SHALL <= `SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM=1e-9 mm`、relative tolerance為0。此值沿用shared center invariant數值精度，只驗證projection，不改工程500 mm門檻。
- ordinary的effective piles SHALL 由canonical input ColumnPositions沿既有round-to-int規則建立；shared SHALL 由兩lane相同已確認frame的ColumnPositions使用現有1.0 mm去重合併。stored plan.pile_centers SHALL 與effective source一致；region MUST 是非bool正整數且完全等於projected center及此source的既有公式。center tolerance不得放寬region邊界。
- support_id／shared members與input引用、source snapshot、issues型別／fixed order／finite facts SHALL 一致；projection或identity矛盾 MUST 整筆Open失敗，保留目前Project／dirty state，不丟單筆result繼續load。
- load SHALL 只檢查結構／projection，不重算valid、reason、score、breakdown或工程issues；JSON最小距離null保留None。loaded完整issue facts直接恢復，新的runtime evaluation只在明確重算時建立。

#### Scenario: 第二支位置不同的成果不相等

- **WHEN** 兩個結果第一支位置相同、第二支不同
- **THEN** cache／candidate／solution signatures SHALL 識別它們的差異

#### Scenario: 雙 Jack round-trip

- **WHEN** 新格式Project保存兩支Jack的已確認result再載入
- **THEN** pieces、全部placements／issues／not-evaluable metadata、score／breakdown、valid／reason、visibility、時間及shared identity SHALL 相同

#### Scenario: 成果位置投影矛盾

- **WHEN** persisted placements的center／region／actual count與pieces／effective piles不一致
- **THEN** 載入 MUST 整筆拒絕並保留目前Project
- **AND** MUST NOT 用scalar／平均中心／first-Jack fallback

#### Scenario: 合法單 Jack 成果

- **WHEN** 一支Jack的index／center／region及其他結構一致
- **THEN** schema4 result SHALL 原樣 hydrate而不重算verdict

#### Scenario: 沒有 Support result

- **WHEN** schema4 input及其他資料合法而Support result不存在／為null
- **THEN** Project SHALL 成功載入，不要求虛構placements或result

#### Scenario: 工程 count mismatch 可重開

- **WHEN** 數量設定2，但使用者確認只含一支或零支Jack的engineering-invalid pieces，placements完整等於實際Jack集合
- **THEN** Save／Load SHALL 成功並保留既有invalid／count issue／reason／score
- **AND** 不因期待數量不符拒絕，也不自動補Jack

#### Scenario: Placements count 缺漏

- **WHEN** pieces有兩支Jack但placements只有一筆
- **THEN** SHALL 以projection consistency failure整筆拒絕Open

#### Scenario: Index 重複或指錯構件

- **WHEN** piece_index為bool、out-of-range、指向Steel／Shim、重複或缺少實際Jack index
- **THEN** SHALL 拒絕，不以相同piece內容或JSON順序修補

#### Scenario: Center 數值與等號 tolerance

- **WHEN** index／order／region一致且center absolute誤差<=1e-9 mm
- **THEN** SHALL 通過center projection檢查
- **AND** 誤差>1e-9 mm、NaN／Infinity／bool SHALL 被拒絕，不能改relative tolerance接受大station誤差

#### Scenario: Ordinary／shared 的區域資料來源

- **WHEN** 驗證ordinary或same-frame shared的persisted region
- **THEN** SHALL 分別使用input effective piles或existing dedup merged piles，並驗證saved snapshot一致
- **AND** wrong stored region或source snapshot SHALL 整筆拒絕，不由stored region推回資料

#### Scenario: Wrong placement order

- **WHEN** placements collection順序與pieces累加local center順序不同或center相等
- **THEN** SHALL 拒絕而非load排序修補

#### Scenario: 載入不重算合法性

- **WHEN** 可解析但size／Shim／joint／Steel工程違規的schema4成果通過projection結構驗證
- **THEN** SHALL 保留已保存valid／reason／score／issues及metadata，不因load啟動Solver或新verdict

### Requirement: 候選及快取必須涵蓋全部千斤頂

長度組合 SHALL 扣除全部 Jack 長度；候選生成 SHALL 同時配置所有 Jack 並依正式 validator 評估。快取 identity SHALL 納入數量、完整目標區域與本次候選語意，MUST NOT 使用舊的單值 cache。雙 Jack 候選多樣性 SHALL 考慮完整位置組合，且第二支位置不同不得僅因第一支相同而合併。等價單Jack Phase1的candidate pieces、valid、primary reason、既有structured issue語意、score components／total、deterministic retained order及retained count SHALL 完全相同；internal object type、plural tuple／diagnostics、cache identity及新增signature欄位可改，只要工程結果不變。既有 DP／候選上限、Beam Width、seed、search stages 與多樣性 quota 數值 MUST 維持；診斷 SHALL 區分原始、合法、目標相符及截斷後候選，有限搜尋失敗 MUST NOT 宣稱證明工程無解。

#### Scenario: 長度扣除兩支 Jack

- **WHEN** 支撐設定數量 2
- **THEN** 材料配置 SHALL 為 Steel 總長加 `1200 mm` 加 Shim 加 gap 等於支撐總長

#### Scenario: 數量或目標改變後 cache 不命中

- **WHEN** geometry／材料相同但數量或任一目標區域不同
- **THEN** 系統 SHALL 使用不同候選 cache identity

#### Scenario: 有限候選與第二個位置

- **WHEN** 多個合法雙 Jack layouts 第一支相同但第二支位置不同
- **THEN** 候選多樣性 SHALL 區分完整位置組合並 deterministic 地依原容量限制保留
- **AND** diagnostics SHALL 能看出第二支的覆蓋與截斷

#### Scenario: 單 Jack Phase 1 回歸

- **WHEN** 等價單 Jack input、材料、search settings 與 seed 提供給新舊 Phase 1
- **THEN** candidate pieces、valid、primary reason、structured issue語意、每個score component／total、deterministic retained order及retained count SHALL 完全相同
- **AND** internalrepr／object serialization／cache schema／plural metadata MUST NOT 被要求byte-for-byte相同
- **AND** Phase 2 跨區域結果的變化 SHALL 依本次 spacing／penalty 規格單獨驗證

### Requirement: 多千斤頂評分必須延用既有構件計算

正式單支 score SHALL 保留既有 short、joint、gap 與 invalid penalty 的數值公式／權重。Joint count SHALL 計入全部實體 boundaries；端部 preference SHALL 對全部實際 Jack 分別套用既有 `2500 mm` clearance 判斷及 `5000` penalty，再累加為既有 Jack-edge breakdown component，即使actual count不符合設定亦相同。沒有Jack時此component SHALL 為0，MUST NOT 用缺值station／第一支fallback計分；超額Jack亦逐支累計。目標不符 SHALL 不增加人工 invalid penalty；既有 invalid-candidate penalty 觸發條件及 RC legality／legacy scoring 分離語意 SHALL 維持，只有 Jack count 改為符合設定且增加分離失敗的 penalty 觸發條件。實際恰一支的單 Jack score／breakdown MUST 保持相同；count-invalid布局的端部component／因此改變的total與排序明確依使用者A決策改變，不變更其他權重或將其改成合法。不得添加新 Jack 數量成本或改材料比例政策。

#### Scenario: 兩支皆觸發端部 preference

- **WHEN** 兩支 Jack 分別觸發既有端部 preference
- **THEN** Jack-edge component SHALL 為 `10000`
- **AND** 此 preference 自身 MUST NOT 使 layout invalid

#### Scenario: 僅第二支觸發端部 preference

- **WHEN** 第一支不觸發、第二支觸發
- **THEN** Jack-edge component SHALL 為 `5000`

#### Scenario: Count 或分離失敗

- **WHEN** 可解析 layout 的 count 不符合設定或缺少合法鋼材分離
- **THEN** 正式 verdict SHALL 為 invalid，且套用既有 invalid penalty
- **AND** issue reason gate MUST NOT 中止 joints、gap 或其他 breakdown 計算

#### Scenario: 沒有 Jack 不虛構端部懲罰

- **WHEN** 設定1或2，但可解析人工layout沒有Jack並明確重算
- **THEN** jack_edge_penalty SHALL 為0，count issue與invalid verdict仍成立
- **AND** 不採用舊缺值-1造成的5000分；已存成果在load時仍保留saved分數

#### Scenario: 超額 Jack 端部分數完整累計

- **WHEN** actual Jack數量超過設定且layout可解析
- **THEN** SHALL 逐支計全部actual Jack的端部preference，不能只取第一支
- **AND** layout仍count-invalid，其他scoring formulas與weights不變

### Requirement: 人工編輯與輸出必須呈現全部千斤頂

輸入畫面 SHALL 清楚區分 Jack 數量、canonical目標區域槽位與 Zoning。結果／人工 editor／Solver summary SHALL 列出全部 Jack 的local位置／actual區域與獨立target multiset、適用同區 neighbor comparisons；不同區域 SHALL 顯示不適用而非虛構距離。人工 editor SHALL 重用正式 validator／pair evaluation，維持 draft、confirm、cancel、stale、no-op 與可解析 engineering-invalid 保存語意。預覽、Excel、材料統計與 DXF SHALL 按實體 pieces 表達全部 Jack；雙路 group 每條 lane 仍各計一份。

#### Scenario: 雙路雙 Jack 材料與符號

- **WHEN** 兩條 shared lanes 各含兩支 Jack 且結果可見
- **THEN** 材料統計／Excel SHALL 計四支，DXF SHALL 產生四個正確定位的 Jack reference
- **AND** 不得只計共同 facts 集合的一份

#### Scenario: 只改第二支的人工確認

- **WHEN** 使用者改動第二支位置後確認，staging 成功且未 stale
- **THEN** SHALL 視為真正變更，完整重算同區 spacing、score 與 diagnostics 並依既有流程提交
- **AND** 取消或改回全部原 pieces 後確認 SHALL 保持既有 cancel／no-op 語意

#### Scenario: Engineering-invalid 結果仍可匯出

- **WHEN** 使用者確認可解析但工程 invalid 的雙 Jack 結果並匯出
- **THEN** 輸出 SHALL 完整呈現全部 pieces 與既有 invalid 原因／警示
- **AND** MUST NOT 為了匯出而重跑 Solver 或改寫 verdict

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
