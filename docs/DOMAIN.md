# 工程領域模型

## 1. Purpose

本文件定義 SupportOptimizer 所處理之工程問題的共同語言、概念關係與已確認規則。

目的如下：

- 讓工程人員、開發者與 AI 對 Waler、Strut、Brace、Material 等名詞有一致理解。
- 區分不可違反的工程限制、使用者偏好、Solver 搜尋／評分政策與程式 fallback。
- 說明 DXF 辨識資料進入 Project 後，哪些資訊具有工程語意。
- 避免把目前演算法、UI 欄位或暫時 workaround 誤認為正式工程規則。

本文件不是 Python class reference、Solver 演算法說明、UI 操作手冊或架構文件。模組責任與依賴方向見 `ARCHITECTURE.md`；搜尋流程與評分細節應記錄於 `SOLVER.md`。

---

## 2. Domain Model Overview

```text
Project
├─ Waler（圍令）
│  ├─ Axis
│  ├─ Strut / Brace connection
│  └─ Material Spec
├─ Strut（支撐）
│  ├─ FromWaler / ToWaler
│  ├─ Column / Beam stations
│  ├─ Zoning
│  ├─ SharedLayoutGroup
│  ├─ JackCount
│  ├─ TargetJackRegions
│  └─ Support material layout
├─ Brace（斜撐）
│  └─ Waler connection
└─ Material / Inventory
   ├─ Purchasable Length
   ├─ Inventory Qty
   └─ Steel Piece / Jack / Shim
```

Project 以 Waler、Strut 與 Brace 表達正式工程幾何；材料與庫存資料提供可用規格、合法料長及最佳化依據。Column、Beam 與 Corner Brace 的完整來源幾何主要存在於 DXF 辨識階段，Project 僅保留後續工程計算所需的衍生資訊。

---

## 3. Core Engineering Entities

### 3.1 Point / Axis

`Point` 表示 Project 座標系中的平面位置。`Axis` 由起點與終點形成，代表 Waler、Strut 或 Brace 的中心軸線及方向。

軸線方向會影響 station 的量測基準；幾何長度則是材料配置與 Solver input 的基礎。

DXF 人工來源工程線依角色解讀：Waler 線是正式接觸面，Strut／Brace 線是構件中心軸。
一個 exact source 只建立或更新一支同角色構件；人工線只取代該來源已證明失效的幾何辨識
結果，terminal、connection、association、duplicate 與其他工程關係都必須依目前完整資料
重新推導。缺少高程、寬度或材料表示該事實未知，不得補成 0 或預填沒有連接；構件可先以
Review member 保留，並由目前 blocker 阻止完成匯入。Brace 的使用者指定軸線與重建所得的
formal connection 分開保存：兩端尚未唯一連上不同 Waler 時仍保留人工軸線，待事實完整後
再由同一連接規則正式化。

### 3.1.1 構件中心高程

中心高程是相對專案共同工程基準的絕對數值，以 m 輸入與顯示、解析度 0.001 m，保存為整數 mm；正值、零及負值皆合法。「未設定」與 0.000 m 不同，不從 DXF Z、材料、XY 原點或圖層組別推定。適用 Waler、Strut、Brace、CornerBrace、Beam；Column 不設定。

舊模式保存的「第一層圍令／支撐／角撐」、「第二層圍令」、「斜撐」、「托梁」是既有四組操作歷史，個別例外仍可讀，不要求永久相等，也不限制第二層一定較高或較低。設定 v2 的一般構件改由唯一歸屬分區取得共同高程，托梁獨立設定；不從四組歷史繼承。

同高程是連接／關聯的必要 Engineering Hard Constraint：兩個有效的整數 mm 必須完全相等，之後仍須符合原幾何規則。不使用平面距離容差，不增加 RC／鋼材或構件種類配對限制。Column 不設高程，維持原有關聯與競爭規則；跨高程角撐模板及遮蔽證據也不等於准許實際連接。不同高程的平面重疊構件分別保留，不互相合併、連接或產生跨平面 duplicate／competition blocker。同高程後重複者保留原 ID 與資料，由驗證阻擋計算。

legacy／設定 v1 的 Main／CAD 新建及全新 DXF 合格構件保留原 0 mm 初始化；設定 v2 的 Main／CAD 新建及已有未分區構件保持未設定；全新 v2 DXF 的確定新來源在私有辨識交易內初始化為 0 mm，第二層圍令為 100 mm（0.100 m），成功後只由正常分區／托梁設定解析。舊檔載入、續作缺值或來源失配均不補零。正式 Waler／Strut／Brace 任一缺值、指定關係不同高程或同高程重複時，全案資料驗證與所有計算入口均阻擋；開啟、保存、檢視及匯出舊成果仍可使用。高程不參與 Solver 評分或搜尋參數。

Main 的托梁 station／四個角撐長度是輔助條件：舊 scalar 未附來源時保留原值，照既有數值與範圍規則計算，不要求來源或輔助高程。新 DXF 匯入記錄可追溯來源；只有這些自動 contribution 依目前宿主幾何、高程及固定圍令引用重建。人工修改該欄位會取代其自動條件，相同數值提交維持 no-op。

### 3.2 Waler（圍令）

Waler 是沿工程邊界配置的構件，以軸線、識別碼及材料規格表示，也是 Strut／Brace 的正式連接對象。RC Waler 仍完整保留幾何與連接關係，並提供 Support Solver 判定 RC／Steel 接觸面；但 RC 不是鋼圍令材料分段與接頭配置的計算對象。

對參與 Waler 材料配置的 non-RC Waler，接頭必須避開由 Strut 或 Brace 連接位置形成的 forbidden point，且每一段材料必須符合對應材料規格的可購買料長。所有 Steel segments 之後可使用零或一塊 `100／150／200／300 mm` 尾端調整塊，再保留 `0～150 mm` Gap；完成長度必須等於 required length。調整塊不形成 joint，也不參與 Steel allocation、材料分類、ratio 或 scoring。`not RC` 只是最佳化排除判斷，不取代既有材料規格與資料合法性驗證。

DXF Waler 外框辨識允許在同一 exact source scope 內，以最多 `5.0 mm` 的有限虛擬 closure 補足唯一完整外框拓撲。closure 只能連接既有 rail endpoint 與 terminal-boundary endpoint（包含等價的 open polyline 首尾 corner junction），不得投影到長邊中段、連接兩條 rail、連接兩段 terminal、補造缺少的端板，或跨 source／component 合併。多解、branch、self-intersection 或證據不足時維持 ambiguous／unresolved。虛擬 closure 只屬 recognition provenance，不修改原始 DXF、不成為 physical outer/contact face，也不進入 Project 或 Solver。此 `5.0 mm` 是 Engineering Policy／DXF recognition tuning，不是 Solver tolerance。

### 3.3 Strut（支撐）

Strut 是主要支撐構件。它由軸線、`FromWaler` 與 `ToWaler` 關係、材料規格及支撐配置屬性組成。

Strut 的起點是 station 零點；`ColumnPositions`、`BeamPositions` 與 Support material joint 都沿 Strut 軸線量測。Strut 在平面上可能有不同方向，因此不限定為水平構件。

### 3.4 Brace（斜撐）

Brace 是連接 Waler 的斜向構件。它的連接位置會成為 Waler 分段時必須避讓的工程位置。

DXF 辨識中的正式 Brace connection 是 Engineering Hard Constraint：起點與終點必須各自
唯一對應一支 Waler、兩端 Waler identity 必須不同，且兩支 Waler 的 contact face 都已正式
完成；Brace 來源軸必須分別與兩個 selected contact faces 形成合法有限交點，提交後長度也
必須合法。上述條件必須全數成立才形成正式 Brace。任一端零解、多解、接觸面仍為
provisional、交點無效、兩端同一 Waler 或結果長度不合法時，整支 Brace 維持 unresolved，
不得保留單端正式 connection、forbidden point、Project row 或 Solver-facing 資料。

端點 relation 與 member verdict 是單向依賴。每個合法 terminal-to-Waler 候選都保留同一份
canonical relation，並標示為 `unique` 或 `competing`：只有正式同高程的 `unique` relation 能建立正式
Brace endpoint、`FromWaler`／`ToWaler` 與 forbidden point；`competing` relation 不具連接權限，
但可提供 Waler 判斷接觸側所需的方向證據。Waler 若有任何可靠 `unique` 方向證據，只採用
`unique` evidence；方向相反的 `competing` evidence 僅產生可追溯 warning，不得推翻正式
接觸面或使其 ambiguous。只有在沒有可靠 `unique` evidence 時，才以 `competing` evidence
判側；同側可完成正式接觸面，兩側衝突則維持 contact-face ambiguous。member verdict 只決定
Brace 能否成為正式構件，不反向撤銷 Waler 已消費的側向 evidence。

Waler 平面判側可使用其他高程的有限 member body evidence，沿用原 unique-first、direct／extension 與衝突規則；它只選目標 envelope 的實體外面。正式 terminal topology 仍只使用同高程事實；跨高程 side-only 不授權端點調整、From／To、forbidden points 或 association；初始分區已不使用拓樸。

高程只決定能否相接，不決定構件是否存在或顯示範圍。圖塊（BIM INSERT）支撐由兩側圍令決定範圍時，先只用同高程圍令；若因高程篩除圍令而範圍不完整，改用全部圍令以同一規則再決定一次，唯一時採用，否則維持原結果。如此成立的支撐若兩側圍令高程不同或缺值，仍是正式但未連接的支撐（只有連接類問題），可經設計分區補正高程；正式 From／To 仍只接同高程圍令（recover-elevation-blocked-block-struts）。

斜撐連接同樣先只用同高程圍令判斷，結果不變；但若某個未相接端點在不分高程時會唯一接到一支圍令，而該圍令只因高程不同或缺值被排除，該斜撐自己的未連接訊息句尾加註端點、圍令顯示 ID 與雙方高程（缺值寫「未設定」），代碼、嚴重度與來源不變；不分高程仍無圍令或仍有競爭時不加註。辨識後與重新連接後使用同一判斷產生相同加註。連接失敗（`unresolved`）的可靠斜撐仍依初始高程加入初始分區，人工來源不由初始化指派（fix-brace-initial-zone-and-elevation-messages）。所有斜撐（自動來源 `auto`、`unresolved`，與人工端點 `cad_manual`、`manual_candidate_points`）的正式重新連接、上述加註、高程待補試算與套用前的「端點距圍令過遠」提醒，與辨識使用同一套端點判斷：端點量到圍令外框兩面（由正式接觸線、辨識中心線與寬度重建；雙圍令用實體面；不可重建者只量正式線），端點落在圍令本體內也算相接；接不到時沿斜撐軸線往外延伸最多 600 mm；正式端點取斜撐軸線與接觸線的交點（不是垂直投影）；接觸面未確定（provisional）的圍令不可作為端點，需先處理圍令（unify-brace-reconnect-rule、unify-manual-brace-reconnect-rule）。人工來源連接失敗時來源維持人工。斜撐端點唯一碰到接觸面未確定的圍令時，斜撐自己也有未連接訊息：代碼依「接到正式接觸面的端點數」決定（0 端 `BRACE_NOT_CONNECTED`、1 端 `BRACE_ONE_END_NOT_CONNECTED`），句尾加註「（終點碰到 W9，但 W9 接觸面未確定）」；高程也不同時兩個原因並列；沒有高程資料時同樣加註；辨識與重新連接一致；能否匯入不變（圍令本身已阻擋）。套用前提醒依原因寫「碰到 {圍令}，但接觸面未確定」或「同時接近 {圍令清單}，無法唯一決定」，其他情況維持距離寫法（explain-provisional-waler-brace-endpoints）。

Waler 背填或寬度調整使接觸線平移時，正式 Brace 採 Engineering Hard Constraint：
兩端必須使用同一個 WCS 平移向量，並分別落在兩端最終 Waler 的有限線段上，因此
Brace 的向量、長度與角度保持不變，兩端 longitudinal station 可以同時改變。非平行
Waler 由兩端約束聯立唯一解；平行且相容時採 minimum-norm 平移；平行不相容、有限
線段外、identity 無效或 baseline drift 均阻止整次 Waler adjustment，不得以旋轉、伸縮、
clamp 或 nearest snap 取代。

Brace 與 Corner Brace 不應混為同一概念：Brace 是 Project 中的正式構件；DXF 中的 Corner Brace 幾何主要用來推導與 Strut 端部相關的工程限制。

### 3.5 SupportGroup（支撐群組）

SupportGroup 表示需要使用同一 ordered piece layout 的實體 Strut 集合。目前對應的工程情境是 `SharedLayoutGroup` 所代表的雙路支撐，固定由兩支並列 Strut 組成。

群組共享材料排列方式，但每支 Strut 的材料數量仍分別計算。

---

## 4. Support Geometry and Constraints

### 4.1 FromWaler / ToWaler 與方向

`FromWaler` 與 `ToWaler` 定義 Strut 軸線兩端所連接的 Waler，也確立起點到終點的方向。所有 station 均以 Strut 起點為零，沿此方向量測。

方向改變時，station 必須依新方向重新解讀；不能只交換端點而保留原 station 數值。

### 4.2 Column / Beam station

`ColumnPositions` 與 `BeamPositions` 分別代表中間柱／托梁與 Strut 交會位置的 station。它們不是完整 Column 或 Beam 幾何，而是 Support 配置所需的軸向位置。

DXF 中已由 whole-source geometry 證明的雙 C 型 BIM Joist assembly，可以由一個 root
表示兩支實體 Joist axes。兩軸必須與同一有限 Strut 建立實際垂直接觸，且位於同一
formal Column station 的相反兩側；其 station spacing 採 `518 ± 5 mm`（含邊界），pair
midpoint 與 Column station 的差採 `±2 mm`（含邊界）。這組數值只適用於已證明的雙 C
型式，不泛化為所有托梁。

若 Joist source axis 終點停在具有可信 `source_width` 的 Strut 外緣，可在近乎垂直、
唯一有限 Strut 且 `abs(投影距離 - source_width / 2) <= 25 mm` 時建立工程接觸：來源軸與
外緣接觸點保持不變，只有 relationship crossing point 投影到 Strut 中心線以計算 station。
一般無限延長、nearest snap、Brace 外緣或多個同樣合格的 Strut 均不可套用此規則。

在 DXF runtime validation 中，Beam 的連接狀態只由兩種既有事實組成：
`beam.crossings` 中的 `BeamCrossing`，或 `beam.brace_contacts` 中的
`BeamBraceContact`。任一集合非空即視為已連接；兩者皆空才是未連接。
Strut contact 仍只投影為 `BeamCrossing`，不建立第二份 Strut contact collection。

`BeamBraceContact` 只表示 Beam 與正式 Brace 有近乎垂直的有限線段真實交點；真實共用
端點可成立，但 endpoint face projection、nearest point、有限 gap 與無限延長線交點均
不成立。其工程 identity 為 Beam、Brace 與 tolerance-equivalent WCS contact point；
Beam path segment index 僅為 provenance。Brace contact 不產生 Strut station，亦不增加
`BeamPositions`、`AssociatedBeamIDs`、`ComponentAssociation` 或 Solver input constraint。

Support material joint 必須避開：

- Column station 左右各 `830 mm`。
- Beam station 左右各 `550 mm`。

這兩個 exclusion half-width 是固定 Engineering Hard Constraint。它們以較大構件尺寸作保守簡化，使不同構件的避讓判斷一致；不是 Solver scoring preference。

### 4.3 端部 exclusion

Strut 兩端各 `1600 mm` 內不得配置 Support material joint。`1600 mm` 是考量角撐影響距離後採用的固定 Engineering Hard Constraint。

唯一例外是 RC 接觸端的 terminal Shim 與朝 Strut 內部第一段 Steel 的交界；此交界只豁免同一 RC 端的 `1600 mm` exclusion。其他 piece joint 以及 Column／Beam exclusion 均不豁免。Waler 類型缺失、空白或無法辨識時視為 Steel，不適用 RC 例外。

### 4.4 Piece sequence、Joint 與 Gap

一個 Support material layout 是沿 Strut 軸線排列的 ordered piece sequence，內容可包含 Steel Piece、Jack 與 Shim。相鄰 piece 的交界形成 joint。

`Gap` 是配置完成後允許的支撐餘量：

- 合法範圍為 `0～150 mm`，屬 Engineering Hard Constraint。
- `80 mm` 是 Solver Preference；合法方案中越接近 `80 mm` 越受偏好。

Support gap 與 Waler 尾端 Gap 是不同概念；兩者目前雖同為 `0～150 mm`，Support 另有 `80 mm` preference，而 Waler 尾端 Gap 不進 scoring。

Support 的正式材料 station 是 normalized Steel／Jack／Shim 長度由 FromWaler 起逐段累加的整數 mm。令 S 為材料總長，Gap = L_nom − S；Gap 不平移內部接點，不加入 Jack 長度，材料外端 S、To 端點與 Gap 區間均不形成接點。L_geom 的既有 rounding 只用於取得 L_nom，不用於修正指定位置。例如 L_nom10780、S10700、尾端 Shim100 時，其內側接點為10600，並非10680。Terminal 描述材料序位與 placement，不單憑非零 Gap 或渲染投影推論物理接觸。

### 4.5 Jack、Jack center 與 Jack region

Jack 是 Support piece sequence 中的調整構件。`Jack center` 是 Jack 在 Strut 軸線上的中心位置；`Jack region` 用來描述其所在區域。

`JackCount` 可設定 1 或 2；每支 Jack 固定 600 mm，兩支間至少有一段正長且可購買 Steel，不能只隔 Shim。`TargetJackRegions` 是依編號排序、保留重複的目標 multiset，個數必須等於 JackCount（例如 `[2,2]` 合法）。它是自動候選 filter，不是人工 hard constraint；人工離開目標區本身不使方案失效。數量與完整目標分區一次套用，不建立永久 Jack ID。

同一Zoning中，幾何相鄰units的全部physical Jack取Cartesian pairs，按實際世界中心在共同支撐方向上的投影差比較，不受local region／target／ordinal限制。每pair間距至少`500 mm`；499.9不合法、500合法。區域差異懲罰固定0，不比較非相鄰units或shared內部兩lane。完整評估後只有無neighbor或某側零actual Jack才可沒有pair，min distance為None；歷史成果的None不代表已依新規則完成評估。

對每支i，實際中心`P_i(t)=From_i+t*u_i`、共同投影`q_i=(P_i-O)·d`，間距為`abs(q_i-q_j)`；u_i是自己的From→To單位方向，d由完整群組確定。不是local center直接相減、長度比例縮放或平面二維距離。各支local region／center／pieces／必要接頭保留原定義；不要求共同重疊、不建立共同區域、不裁切Jack可用位置。

### 4.6 Shim placement

Shim 的配置依 Strut 兩端接觸的 Waler 類型決定：

- 每個 ordered layout 只能有零塊或一塊非零 Shim；Shim 設定為 `0` 時不建立 Shim piece。
- 兩端皆為 Steel Waler 時，非零 Shim 必須與 Jack 相鄰。
- 接觸 RC Waler 時，Shim 放在 RC 接觸面。
- 兩端皆為 RC Waler 時，一塊 Shim 可放在任一 RC 端。
- Waler 類型缺失、空白或無法辨識時一律視為 Steel。
- 位於 RC 端部的 Shim 不會解除 Column／Beam exclusion zone，相關 joint 仍須符合避讓規則。

已保存的舊 Support result 在 Project 載入時不會自動重新驗證或改寫；下一次完整 Support 重算或人工 staged recalculation 才套用上述規則。

### 4.7 SharedLayoutGroup

Strut 的 `SharedLayoutGroup` 表示雙路支撐；Waler 同名欄位使用獨立角色命名空間，見 §5.5。支撐同一群組：

- 固定代表兩支並列 Strut。
- 兩支在 canonical direction 下的同端必須連接相同的精確 Waler ID；僅位於同一 Waler chain 或具有相同 Waler 類型並不足夠。
- 兩支必須使用相同 JackCount、完整 TargetJackRegions 與 ordered piece layout；完整 Jack centers 逐項一致。
- 材料數量仍按兩支 Strut 分別計算。
- Column 與 Beam constraint 在工程概念上都必須讓兩支共同避讓。

目前 Beam station 未額外跨 lane 合併，是因既有工程／辨識規則下，托梁會通過雙路支撐的兩支 Strut，使兩支各自取得相對應 crossing；這不表示 Beam 不需共同避讓。

#### 4.7.1 必要斷點與同區 Jack 側別

每支 Strut 的 `RequiredJoints` 固定三槽，槽位保存 position／jack_side 配對，不排序或壓縮。空槽為 null／any；啟用位置須為排除 bool 的正整數 mm、小於 L_nom 且不得重複。斷點用途不限交維。必要接點屬 Engineering Hard Constraint：須精確命中內部材料交界，至少一側為 Steel，允許 Steel／Steel、Steel／Jack、Steel／Shim 及相反順序，不允許 Jack／Shim。既有禁區、Jack 數量及最多一塊 Shim 的規則同時適用。

`inside` 是 From 側、`outside` 是 To 側、`any` 不限制側別但仍要求接點。側別只適用於斷點所在有效 local column region 中的全部實際 Jack；inside 要求 Jack end ≤ position，outside 要求 Jack start ≥ position，允許貼齊及隔著 Steel。其他區域或無適用 Jack 為不適用，不新增缺 Jack、強制交錯或相鄰同側警告。多點條件取 AND；自動 target 仍是候選 filter，人工按實際 region 判斷。

輸入另有側別與自動目標的設定一致性檢查：令斷點區域為 c，只計入存在的目標區域 t；每槽 inside 至少一個 t≤c、outside 至少一個 t≥c 即通過，存在目標非空且全部反向才回報該槽一筆設定錯誤。槽內為 OR、三槽之間為 AND；各槽可由不同目標滿足，不要求永久 Jack 配對或一定同區。例如第 2 區／inside、targets `[1,3]` 通過方向檢查，第 1 區／inside、targets `[2,2]` 則回報一筆錯誤並列出兩個第 2 區目標。空槽、any 或沒有任何存在目標不新增方向錯誤；不存在的目標仍由原有求解準備及自動 gate 拒絕。普通支撐用 own rounded 柱位，雙路用正式有效聯集；r 恰在柱位時沿既有公式歸後方區域。

此檢查是設定一致性，與實際布局 Engineering Hard Constraint 分開。同區全構件側別、算術及禁區仍獨立檢查，方向通過不保證有解。目標不因此成為人工布局硬限制；純布局評估的跨區不適用及歷史 verdict 不變，但使用全案基本驗證的人工入口須先修正正式設定錯誤。格式合法的矛盾設定仍可保存、載入及修改。

SharedLayoutGroup 兩 lane 保留各自三槽／側別。通過既有正式 geometry／group gates 後，同一 ordered layout 的材料 boundary 累加函數相同，故搜尋可取最多六個 local positions 的聯集；這不要求世界原點相同，也不代表世界共線。各 lane 的 Gap、端型、禁區及側別仍分別評估，聯集不寫回輸入。

### 4.8 Zoning 與 adjacent Strut

`Zoning` 是使用者把「同一排、需要共同協調 Jack placement 的 Strut」組成同一個 Support optimization group。它不是樓層、施工區或單純 UI 分組。

不同方向、不同排的 Strut 應分屬不同 Zoning，因為其 Jack placement 不應互相比較。同一 Zoning 內會進行 Jack placement 的全域協調。

相鄰 Strut 的正式工程意義應依現場幾何位置判斷，而不是依 Project row 或 optimization unit 的輸入順序。

進入 Support Phase 2 前，同一 Zoning 的 physical Struts 必須符合：

- 任兩支無向軸線的方向差 `<= 5°`。
- 普通支撐允許長短、兩端錯開、端點接觸或完全分離，不要求共同縱向交集；SharedLayoutGroup內部原有`<= 5 mm`長度差限制保留。
- 所有 physical Struts（含 shared lanes）的 From→To 有向 axis 對 common direction 的 dot 符號一致。全正或全負接受；混向以 `ZONING_DIRECTION_INCONSISTENT` 在 Phase1／cache 前拒絕，待使用者統一，不自動 reversal 或做 station／region mapping。此 gate 不限制 Save／Open。
- 以全組幾何建立共同 Strut direction，再以垂直方向投影各 adjacency unit；任兩個 unit 的投影差 `<= 1 mm` 時無法建立唯一線性順序，視為 invalid。

一般Strut的排序代表位置是軸線midpoint；SharedLayoutGroup是兩lane midpoint的中心，僅供相鄰排序。對外保留每lane每actual Jack自己的投影位置，不能取代表線／平均。雙路仍共用ordered pieces與全部local centers（absolute tolerance 1e-9mm、relative tolerance0），局部merged piles與RequiredJoints各lane contexts不變；材料計兩份，內部不套一般500mm。

自動候選只須符合每支自己的canonical local target multiset，不要求ordinary相鄰支撐count／targets相同。不存在的local target由自動use case在cache使用前拒絕；人工重算不套此gate。Shared兩lane仍須相同count／canonical local targets。共同柱列matching、canonical planes、boundary snapping、唯一local→common map、strict common targets及候選後common filter已退役；各自local柱位的round-to-int與shared既有1mm dedup保持，缺柱或舊column chain不形成新的群組gate。

`SupportProjectionNumericPolicy`的1e-9mm只是高精度重算trigger，spacing仍為≥500。計算使用共同平移原點、exact-source expression與完整誤差界，必要時Decimal80／160／320位；仍無法認證就停止整次操作，保留舊成果及cache。新frame不做overlap認證；1mm local dedup／橫向tie均不是spacing容差。minimum、diagnostics及formatter讀同一批certified pair結果，不以四捨五入距離重新判定。

上述 tolerance 是 Solver 前置驗證，不限制 Main 編輯或保存。使用者可保留 invalid Zoning；求解時系統回報錯誤、不自動拆組、改名或覆寫 Zoning，且不進入 Phase 2。

legacy／v1 DXF 匯入的新 Strut 的 Zoning 留白。v2 新來源提供可編輯的初始分區，只依來源用途分兩組：第一層圍令、Strut、Brace、CornerBrace 共用一個 0 mm 起始區，第二層圍令一個 100 mm 起始區，空組不建區；Beam 維持獨立設定。初始 membership 不依 Waler pair、方向、橫向排序、長度、距離或正式連接分群，0°／4°／8° 或不同 pair 的支撐也先同區。同區只是可編輯的起始資料，不代表已形成合法 Solver 群組；求解仍驗證全組 <=5° 無向角、有向一致、<=1 mm 排序 tie 拒絕、Jack 間距與材料等原規則，系統不為通過求解而反轉端點或改幾何。正式 accepted shared lanes 保留原實體與資格，不提升 pending pair。使用者修改後不重套。Append 不重分或覆寫既有 Project rows。

### 4.9 CornerBrace 本體 rail 寬度與 visible finite support

CornerBrace 完整辨識路徑的本體寬度由已選定兩條 physical rail tracks 量測。具完整 scope proof
的 canonical branch 使用下述 selected-only common frame 與 unique finite-length weighting；
無法證明完整有限來源支持的 root 以具名原因 unresolved 阻擋，不再退回舊 fragments 規則。正式 rail separation
仍必須位於 `(250.0, 600.0] mm`；恰好 `250.0 mm` 或更小，以及大於 `600.0 mm` 均不合格。
端板長度、兩端板平均值或有限 rail 端點距離不能代替本體寬度；平行 supporting lines
相距 `300 mm` 時，有限 overhang 不會把寬度放大。

這些 visible-support、seed、frame 與 provenance 契約是 DXF recognition policy，不是
Solver 材料規則、scoring 或候選偏好。既有 CornerBrace 寬度 hard gate 不變；一般 Brace
仍依下一節的獨立規則，Strut、Waler、Column 與 Beam 不受本政策影響。

圖面隱藏狀態（使用者 2026-12-21 決策，DXF recognition policy）：角撐來源的全部線都只因
圖層關閉（off）而隱藏，且該圖層已被指定為角撐時，照常辨識，結果與圖層開啟時相同。圖層凍結、
圖元或上層圖塊設為隱藏、無法解析，或同一來源同時有開啟與關閉的線時，整個來源維持未解並
阻擋匯入，不只採用看得見的部分。來源證據仍記錄為不可見。

Canonical normalization 只在既有 root 內、已證明相同 role／用途、layer／visibility、
leaf instance／transform、elevation owner／status、authority／activity 及當次 operation
boundary 的 scope 進行。先以原 binary64 值的 exact supporting line 與 closed finite
interval union 消除 exact／reverse duplicates、covered、overlap 及 exact adjacent fragments。
另外只容許有限距離、方向漂移及未覆蓋尾端全部 `<= 1e-10 mm`、有限投影具有正重疊且
無任何正 gap 的直接完整覆蓋，映射到既有 maximal exact support。誤差以精確十進位值
比較，包含等號；代表按 exact 長度及無向幾何排序決定。每 member 必須直接對最終代表
合格，不沿近似鏈傳遞，不平均、snap、延長或合成新線。一般 near-collinear、不同 offset
的獨立工程支持或超過誤差的尾端仍分開；任何正 gap（含1 ULP／subnormal）不得補線，
不用 rounding、量化、SOURCE_PRECISION 或50mm seam授權此合併。

Resolved style 差異只有在整 root 的直接重畫證據完整吸收、其餘 scope 事實一致時才可
使用此例外；不依 linetype 名稱或將某種虛線定義為輔助角色。Unknown、protected、pending、
excluded、未吸收 style 或無完整共同 owner 的 composite 均整 root legacy，不跨 root、
用途或工程權限。完整原 handles、segment IDs、entity type、方向、順序、endpoints bits、
layer／linetype、Block lineage／transform 與各 atomic coverage 仍可追回；短 fragment
只對其實際有限區間有 source authority，共用代表不表示原片段相接或擴張其權限。

方向 seed 作用於 graph splitting 前的 maximal continuous support，長度 `>= 100 mm`
包含等號。`8 × 75 mm` exact adjacent 與一條 `600 mm` support 可建立相同方向；獨立
短 support 不能建立方向，但方向成立後仍可按既有規則加入，不對 selected supports
重新套用100 mm gate。完整路徑維持方向差 `<= 2°`、整組 normal spread `<= 25 mm`、所有合法
windows／track pairs 的完整列舉，不以 first-fit、fragment IDs 或 entity order 選 winner。

完整路徑每個 body 的 common frame／canonical normal 只由其實際 selected physical supports
依 deterministic exact geometry 規則決定；root 內未選 supports、handles、multiplicity
與順序不能影響它。兩條 selected tracks 在同一 body frame 投影，以不重複 finite support
的真實長度積分計算 offsets、separation、midline 與 width；overlap 只算一次，gap 不算，
不同 offset 的真實支持各自計入。Body measurement view 不得回寫 root score 或 selection。
既有 downstream `<= 50 mm` seam 幾何仍可供其他輪廓用途使用，但不得增加 visible
union、不得成為 automatic eligibility，也不延長真實來源、不把 genuine gap 拼成
direction seed 或板外 continuation。

同 operation 的合格 LINE 圖塊可重用局部 width／midline／span。既有單一本體模板保持，
新增省略重型端部分析的資格須另由完整幾何清冊證明全部可靠本體組、未歸屬來源、跨組
獨立性及既有誤差界限；不以當地唯一 admitted winner 當作圖塊只有一支的證明。一般
principal 分組、G2 排名及完整 Ownership 政策不改；證明不足不新增工程 blocker。
後續相同實際定義／有效內容、受支援正單位 XY rigid transform 的實例，整份唯一重綁
自己的 leaf／path／有限來源／coverage 及獨立性，不跨 root 共用支持、權限或第一支接點。
合格時保留當地 Terminal cuts／carrier witnesses 及來源選項，省略重型 graph／contour／
outline anchoring／Ownership，明示未執行；單組也必須排除未列的獨立本體，多組則須
完整證明各組無共享支持、共板、包含、互斥、循環或未知依賴。真依賴及未知者仍完整處理。

每組仍以自己的有限資料檢查既有 25 mm validity、width／slenderness／每端 extension、
唯一當地 Waler／Strut、actual visible union、正式 connection、人工與高程。採用前正常
資格 miss 沿目前路徑完整處理一次，保留既有本體模板能力；完整適用後的當地失敗保留
可靠本體及具體 blocking unresolved，不完整重搜或試次名，也不撤掉其他獨立組。

此重用採明確的 DXF 前後驗收預算：width 差、對照無限軸橫向偏移、同角色接點位移、
正式 Waler–Strut 長度差各 `<=0.5 mm`，有限 midline **長度差** `<=12.0 mm`；等號包含，
上方 1 ULP 不接受。這是 DXF 模板與完整 oracle 的總驗收界限，不是 runtime 補 gap、
support union、manual mapping 或 Solver tolerance。新省略資格須於發布及套用前提供完整
清冊／來源／量測的保守依據，當地待採用有限關係另驗接點及 D 的界限；不足者不採新集合，
不靠每次完整辨識後才量誤差。不能保證所有未知圖面均可取得此資格，也不放寬工程 gates。
模板不把派生中心線／範圍當成 raw 覆蓋；任何正 gap 與原 binary64／provenance 均保留。

CornerBrace evidence 分層：`BodyGeometryEvidence` 保存來源、tracks／selected pair、
frame、midline、separation 與 finite intervals；獨立、當次 operation 的 admission evidence
保存有限 Waler／Strut identities 與交點、D、slenderness、每端 extension、左右 visible
union、threshold 及停止原因。只有 admission 通過的 Body 才由 finite contacts／graph
建立可見 junction 及 terminal cut，再由完整 polygon／continuation／競爭支持證明 ownership。
Hidden covered endpoints 只作 trace boundary，不獨立建立 graph split、junction 或端板。
完整路徑的新 physical supports 會重算全部合法 windows／pairs／bodies 與 terminal／ownership
證據；成功模板實例只記當次實際綁定的 Body，仍保留完整當地來源及 cut 外 continuation。
不偽造未列舉 hypotheses、不將未計算候選宣告落選。舊 automatic 候選與衍生診斷可消失、
合併或重組，不要求一對一 counterpart，也不補回舊較窄 windows；端板不構成 body 成立
的必要條件。人工 record／template／selection／adopted geometry、高程 value／status、
confirmation 及 pending／excluded 不適用 automatic 豁免；只有當次唯一 raw／leaf／
authority、body role、明確 relationship 與有效 fingerprint 可續接。無唯一 mapping 保留
原資料並 requires-review，阻止 automatic 覆蓋／完成，不按 geometry／nearest／ordinal 猜配。
Body 寬度通過後、Terminal／Contour／Ownership 前，admission 沿 Body midline 與目前
選定的 finite Waler／Strut 工程線列舉 source-identity relationships。必須恰好一組，
且 expected span／separation `>= 3.0`、Waler 端與 Strut 端 outward extension 各自
`<= 600 mm`。零組或多組立即停止，不依距離、handle、輸入順序或分數選 winner。

令兩個有限交點沿 canonical direction 的距離為 `D`。每條 selected physical support
只在該 span 內合併實際 finite interval overlap／exact adjacency；overlap 只算一次，
任何正 gap 長度為零，但 gap 兩側的實際區間仍分別計入，terminal portion 也照實計入。
左右任一側 visible union 必須嚴格大於 `0.5 × (D - 600.0 mm)`；等號不合格。
公式中的 `600.0 mm` 代表兩端各 `300.0 mm` 的固定扣除，與每端最多 `600 mm` 的
connection extension 是兩個獨立規則。舊雙側 coverage、逐 gap occluder 與
`complete／occluded` classification 不再決定 automatic eligibility 或 formalization。

前段停止的 Body 不可作 host、competitor 或 ownership candidate，但其 raw source lines
仍留在同 root source graph，供其他 admitted Body 的 terminal／contour／ownership 使用。
在已證明的 canonical auto-only root 內，可依完整有限來源證明一支角撐的辨識單位；
不同頂層 INSERT 仍分開，同一 INSERT 內可有多個獨立單位。Raw contact 或 gap 不能
單獨證明拆組；缺證維持原流程與原阻擋，不新增雙側 visible hard gate。
每單位只對 admitted Bodies 依實際左右 visible unions 總長、再依共同縱向覆蓋排序。
兩階段各取距全單位最大值 `<=1e-6 mm` 者；非等價同分未解，不以 Body 數、來源票數
或顯示 ID 決定。此精度僅用於分數，不放寬幾何或補 gap；既有 width／midline 不變。

同原 root 的所有選中 Body 共同接受完整來源 Ownership；落選解釋不是已證明端板，
其 raw lines 仍供端部、contour 及反證使用。真正共享端板、支持互斥或循環仍阻擋，
選中者後續失敗也不改試次名。通過同一組 admission relationship、既有 terminal、
ownership、高程與 authority gates 才建立 formal CornerBrace；只有正式 connection
及後段重驗也成立，成功單位的落選／停止事實才投影為非阻擋調查證據。
完整路徑的全部 Body／false admission 真值保留，模板保留當次實際 Body／admission。
缺證來源仍用原選擇與 unresolved 語意；
零／多 relationship 不參與排名，本流程不建立 relationship-selection winner。

角撐圖塊內的連接材線（使用者 2026-12-17 決策）：同一頂層 INSERT root 內，所有 admitted
Body 都已成為正式角撐、hard-valid 且各有唯一正式連接，root 沒有 Ownership 阻擋或其他
仍阻擋的未准入處置，且停止的 Body 只因 `zero_finite_relationships` 停止、raw 來源線與
角撐不重疊時，這些停止 Body 處置為非阻擋的 `block_non_corner_lines`：不產生
`CORNER_BRACE_ADMISSION_STOPPED`，改由每個圖塊一則 warning 提醒略過幾條線。判定以 root
為單位全有或全無，在訊息產生前由 typed disposition 決定；散線、composite root、
其他停止原因或任一角撐失敗時維持原阻擋。

### 4.10 Brace 本體寬度與中心 authority

任何由 MLINE、closed outline、parallel edges、rail pair 或 whole-root envelope 實測本體
而建立的自動 Brace，其實體寬度必須嚴格大於 `250.0 mm`。恰好 `250.0 mm` 或更小均
不合格；此邊界不套用 `width_tolerance_mm`、epsilon 或顯示值四捨五入。只有來源確實是
單一工程中心線、沒有可量測 body envelope 時，`source_width == 0.0` 才表示 unknown，
並維持既有 single-line 流程。

Closed outline 的正式寬度必須由主要工程方向兩側、共同支持 longitudinal corridor 的
outer supporting sides 之正交間距取得。Axis-aligned／rotated bounding box、端板長度、
最遠點、短突出 detail、內部 web／flange 或孔洞邊均不得替代 supporting-side width；
兩側不唯一或 coverage 不足時，該 topology width 不可靠。

完整、無分支且可唯一解讀的斜切 closed outline，可由「兩條 outer longitudinal rails
加兩個有限 terminal cuts」的封閉拓撲證明 body 完整性，不要求兩條 rails 各自覆蓋
整個 outline longitudinal extent 的 `80%`。其 source-supported axis 位於兩條 rail
supporting lines 的正中位置，兩端分別由該 midline 與兩個有限 terminal cuts 的交點
界定；不得再以所有 outline vertices 的最小／最大投影把軸線外伸到實體端面之外。

此 closed-topology 例外仍要求兩條 rails 各自長度 `>= 100 mm`、沿主要方向具有正的
longitudinal overlap，且 terminal cut 不得在既有 `2°` 平行角度 tolerance 內與 rails
平行。寬度仍須位於 `(250.0, 600.0] mm`，axis 仍須通過既有 minimum length 與
slenderness。開放 rail pair、fragmented evidence、whole-root envelope 與 local rail-pair
fallback 的 `minimum_projection_overlap_ratio == 0.8` 不變；不得為退化外框另加匿名
角度、比例或長度門檻。

Component-like Brace 必須由同一 root source 的完整／connected body topology、whole-root
longitudinal bands，或能同時支持主要方向、可靠 terminal extent 與 body envelope 的整體
證據成立；單一局部 pair、短 detail、branch 或零散 fragments 不足以成立。成立後，候選
依 `TOPOLOGY → WHOLE_ROOT_ENVELOPE → LOCAL_RAIL_PAIR` 分層，但每個候選必須先完成
完整性、extent、寬度量測及 `> 250.0 mm` hard gate，authority 才屬於最高仍有合法候選
的 tier。該 tier 多解時阻擋；所有 tiers 無合法候選時失敗，不得回一般 route 繞過限制。

此規則屬 DXF recognition 的 Engineering Hard Constraint，不是 Solver scoring 或 candidate
偏好。`connection_tolerance_mm == 250.0` 是端點連接容許距離，
`maximum_brace_axis_extension_mm == 600.0` 是辨識後連到 Waler 的延伸上限；兩者都不得
作為 Brace 本體寬度門檻。

---

## 5. Waler Geometry and Constraints

### 5.1 Waler axis 與 connection

Waler axis 定義 Waler 的起終點、方向與總長度。Strut 與具有完整正式 connection 的 Brace 才會把連接位置投影為沿 Waler 軸線量測的 forbidden point；unresolved Brace 不產生 forbidden point。

Main 的指定端點平面檢查沿用距 Waler **有限線段 `<= 50 mm`** 的容許值，
由 Domain 的 `waler_connection_station` 與具名
`MAIN_WALER_CONNECTION_TOLERANCE_MM` 共用。通過其他連接資格的端點，
在驗證與圍令輸入使用同一有限投影；station 限制在圍令兩端內，再依既有規則取整數 mm。
此投影不改寫 Project XY，也不放寬 DXF 辨識、正式連接或高程資格。

#### DXF Review 圍令切割

正式圍令可在其目前起點起算的有限距離切成兩個獨立工程構件；兩段共用同一切點並保持原方向。
距離可含小數 mm，兩段均須符合 `GeometryTolerances.minimum_component_length_mm`（預設 100 mm）。
這是構件幾何的最短長度，與材料的 1000 mm 下限、500 mm 料長級距分開。

切割前須已有唯一正式線、來源／用途與有效實際高程，以及完整的必要有限連接與禁止點證據。
切點到有效 Strut、正式 Brace、CornerBrace 衍生禁止點亦須至少 300 mm；沿用有限投影的既有 station 取整，
保留偏移後小數與線段外有效衍生點，不另加容差。任何切割若使既有有效自動／人工雙路支撐失效、
兩路改指不同子段或遺失既有有效限制，均拒絕。第一、第二層各自操作；切割不改支撐分區、型式或原始 DXF。

#### DXF 頂層圍令散線政策

DXF 頂層圍令散線的來源政策：同 layer／usage 且通過既有來源與高程整合資格，
兩側原始主要線長度至少 100 mm、有正長共同區間、兩端縱向投影差各 `<=5 mm`、
共同全長的間距變化 `<=1 mm` 且不交叉，正交實測寬度固定為 `[250,467] mm`。
寬度區間不隨材料清單變動；材料唯一匹配仍獨立使用既有 ±1 mm 規則。

可靠對稱優先：全長鏡射誤差 `<=1 mm`，distinct 長線建立最大基數一對一匹配，
支持數為兩倍配對數加真正軸上線數。所有最大匹配的支持線、外緣、主要／細部歸屬、
剩餘線與競爭結果須等價；最高支持數多軸或非等價 pairing 均阻擋。完全無可靠對稱
才選唯一最寬；所有候選競爭先解析，再以來源直接連通證據歸屬細部。

單線／無第二側的共線鏈只建立來源錯誤，不自動成為圍令。這些是 DXF recognition
policy，與共用 GeometryTolerances、Solver hard rules 分開；INSERT／HATCH／MLINE／
獨立 POLYLINE 維持原規則。有效既有人工正式化仍按 exact identity 重播。

### 5.2 Forbidden point 與 Waler joint

Waler joint 是兩段 Waler 材料的接合位置。每一 joint 與任一 forbidden point 的最小避讓距離為 `300 mm`：

- 距離 `< 300 mm` 不合法。
- 距離 `= 300 mm` 可接受。

這是固定 Engineering Hard Constraint，不是評分偏好。

### 5.3 Segment 與可購買料長

Waler segment 是相鄰 joint 或端部之間的一段材料。正式材料長度範圍為 `1000～10000 mm`；實際 segment 同時必須存在於該 Material Spec 對應的 `Purchasable Length` 集合。

僅落在數值範圍內，並不代表該長度對所有材料規格都合法。

### 5.4 Waler 尾端調整塊與 Gap

Waler 的完成長度必須滿足：

```text
steel length + tail adjustment + gap = required length
tail adjustment ∈ {0, 100, 150, 200, 300} mm
0 <= gap <= 150 mm
```

令短差為 `required length - steel length`。短差在 `0～150 mm` 時能不用調整塊就不用，`tail adjustment = 0` 且 Gap 等於短差；短差大於 `150 mm` 時，選擇能讓 Gap 合法的最小非零調整塊。因此最大可完成短差為 `450 mm`，短差超過 `450 mm`、不存在合法組合或 Steel 超過 required length 時均不合法。

非零調整塊固定在全部 Steel segments 之後、Gap 之前，不得放在 Steel 中間，不形成 Waler joint，也不參與 purchasable-length validation、Steel inventory allocation、Short／Mid／Long／Out 分類、ratio 或 scoring。結果 payload 為相容既有 consumer，仍以 `tail_adjustment` 及尾端 `("shim", length)` 表示；它不是 Support Shim placement。

---

### 5.5 雙圍令共同配置

每支 Waler 保留自己的正式有向起終點、幾何、材料及實體數量；字串 `SharedLayoutGroup` 是正式分組的唯一可變資料，空白表示獨立。同號 Strut 不與 Waler 合併。逐筆修改組號或規格可以暫時不一致，不同步改伙伴；主畫面驗證與計算入口才檢查全組。

有效組恰有兩支、可靠且平行的正式軸、相同有效中心高程、相同最終有效規格，以及原始幾何長差 `<=5 mm`（不先取整）。兩支同為空白規格仍沿用原料長備援，RC 沿原排除政策。兩支方向必須相同：各自 Start 是 local station 0，各自 End 是尾側；起點世界位置可錯開，不要求世界接頭切面重合。Main 改反一支時保留輸入、歷史及選用並標待驗證，拒絕共同計算／新候選採用；兩支一起反向可通過方向項，不靜默鏡射舊結果。

真實關係包含有效 Strut／Brace 端點引用及可追溯 CornerBrace contribution，已知失配關係標 pending，不以空 forbidden points 當作無連接。允許（有，無）、（無，有）、（無，無）；兩支都有關係時保留全部資料並禁止共同求解。每支仍依自身 geometry 投影、使用自己的 forbidden points，不跨支聯集或反寫。

共同排列共享 ordered Steel、local joints 及 canonical 尾端調整，各支使用自己的原 evaluator、required length 與 Gap。兩支 resolver 選到不同尾塊時不能形成合法共同候選，不強塞另一支的尾塊；每支 Gap 仍須在 `0～150 mm`。共同求解與歷史選用／Editor 以完整兩支為單位，材料按兩個實體計數；不引入 Waler 的 Zoning、共享柱位、Jack 或額外 station frame。

DXF 只在原來源組寬度 `>=700 mm` 時嘗試雙支對稱分解；間隙 `<=50 mm`，每支來源寬度 `250～467 mm`，原來源分組及可靠單支 authority 不變。兩個來源子構件共用真實 parent handles、各有 subject。單側有真實接觸時，伙伴以 `paired_face` 選自己的同側外緣，不產生假連接；兩側均無有效或待解關係時，`paired_axis`／`not_applicable` 只授權自己的來源中軸排料，不是正式接觸面。解除配對撤銷借用權限並重驗，保留兩支實體及個別材料。

原同源雙圍令的身分／原組工程線證明，與目前完成／共同計算資格分開判斷。完整原 assembly、兩個 child subjects、目前政策／操作與自身來源幾何仍有效，而且目前完整關係候選能確定問題只屬於有連接側、排除伙伴的正式或待解連接時，不因連接側的支撐／斜撐問題撤回伙伴自己的原組工程線。整組仍不可完成或共同計算；直接側與伙伴在 Review 均顯示 error，但伙伴連動不代表伙伴自己有連接或工程線失效。

未解的角撐關係（目標未知、只有共同 root、候選含任一支、本體未解、待確認修補）完全不參與雙圍令配對評估：不撤銷配對、不使整組不可完成，也不讓圍令顯示紅字；角撐只在自身顯示錯誤，匯入由角撐自身的錯誤阻擋。已正式連接的角撐照常算作該側有連接（使用者 2026-12-16 決策）。

支撐／斜撐只有共同 root、缺 target、候選涵蓋伙伴，或兩側均有關係、原組證明已失效時，不能推定伙伴為零連接，仍須撤回無法證明的借用權限。空正式引用、空禁止點或未執行端部分析都不是零連接證明。成功單位中已由結構化處置退役的落選假設，以及已採用角撐其他未使用的替代限制欄位，不是額外的待解連接；支撐／斜撐的真正失配與未解本體仍保持阻擋；未解角撐只保留角撐自身的錯誤與匯入阻擋（錯誤訊息、待確認修補），不成為雙圍令阻擋。這些影響由目前事實重算，不持久化顏色、伙伴錯誤或有效性。

## 6. Material Domain

### 6.1 Material Spec

Material Spec 識別構件使用的材料規格。它決定該 Usage 下可取得的標準料長集合，並作為查詢庫存的條件之一。

### 6.2 Purchasable Length 與 Inventory Qty

`Purchasable Length` 表示特定 Usage／Material Spec 允許取得或購買的標準料長，是材料合法性條件。

`Inventory Qty` 表示該標準料長目前的庫存數量。即使某料長 Qty 為零，只要它仍在 Purchasable Length 集合中，就仍是合法且可採購的材料。

Main 基本資料驗證要求庫存料長為正整數 mm、數量為非負整數；非整數、布林值與
非有限數字均拒絕，不自動取整。`6000.0` 等整數值表示可接受，`6000.4` 不可接受。
此檢查不自動改寫輸入，也不新增未完成資料的保存 gate。

因此：

- 庫存不足不使方案非法。
- Solver 應偏好使用現有庫存並減少新增採購。
- 可購買料長與現有數量不可互相取代。

### 6.3 Steel Piece、Jack 與 Shim

- `Steel Piece`：構成 Support 或 Waler 主要長度的標準鋼材。
- `Jack`：Support 中可調整長度並形成 Jack center 的構件。
- `Shim`：Support 中依端部 Waler 類型配置的固定尺寸調整材料。
- `Waler tail adjustment`：圍令 Steel 尾端的單一固定尺寸調整塊；payload 為相容既有 consumer 使用 `shim` piece kind，但不套用 Support Shim placement。

Jack 只屬於 Support piece sequence。Support Shim 與 Waler tail adjustment 是不同工程概念，不得共用 placement、joint 或 scoring 規則。

### 6.4 Short / Mid / Long / Out

材料長度分類是正式 Engineering Policy：

| Category | Length |
| --- | --- |
| Short | `4000 ≤ L < 6000 mm` |
| Mid | `6000 ≤ L ≤ 8000 mm` |
| Long | `8000 < L ≤ 10000 mm` |
| Out | 其他長度 |

Short 不代表所有小於 `4000 mm` 的材料；Solver 對 under-4000 material 的 penalty 是另一個概念。

### 6.5 Domain policy、Solver preference 與 fallback

以下三類資訊不可混淆：

- Domain／Engineering Policy：標準可購買料長、合法材料組合、Short／Mid／Long 分類及庫存不足仍可採購。
- Solver Preference：偏好現有庫存、減少採購，以及目前用來平衡材料分布的比例 scoring。
- Implementation Fallback：Material Spec 空白時，以 Usage 下的料長及每種 `99` 根近似無限庫存，使資料不完整時仍可執行。

Support Solver 現行 Short／Mid／Long 預設比例為 `38% / 40% / 22%`，Waler 為 `20% / 50% / 30%`。兩者各自由使用者調整，只影響 scoring 與結果排序，屬於 Temporary Solver Heuristic，不是固定工程政策。Material Spec 空白時的 `99` 根也不是正式 Domain rule。

---

## 7. DXF → Project Domain Boundary

DXF Import／Review 負責把圖面來源轉成可確認的工程資訊。以下資料是辨識 provenance 或 Review workflow 資料，不屬於 Core Project／Solver Domain：

- DXF handle、layer、block／entity 來源。
- recognition confidence、recognition method 與 validation message。
- CandidatePoint、ReviewItem、ProblemRecord 與 manual override 狀態。
- source geometry、world／local alternatives 與 selection state。

經使用者確認及座標投影後，真正跨入 Project 的工程資訊包括：

- Waler、Strut、Brace 的正式軸線與連接關係。
- Strut 上的 Column／Beam station。
- 由 Corner Brace 推導並保留的端部限制資訊。
- Material Spec、Zoning、SharedLayoutGroup 與 TargetJackRegions。
- Waler、Strut、Brace 的可持久化中心高程（獨立 metadata）；CornerBrace／Beam 高程隨 DXF state 保存。

Solver input 會再把 Project 資訊整理成特定求解問題，例如 Strut 總長、forbidden zones、可購買料長、庫存項目及 Waler forbidden points。這些 Solver DTO 不應反向成為 Project 的資料定義。

---

## 8. Domain Vocabulary

| Term | 中文名稱 | Engineering Meaning | Scope |
| --- | --- | --- | --- |
| Point | 點位 | Project 平面座標中的位置 | Core Domain |
| Axis | 軸線 | 構件起終點、方向與長度基準 | Core Domain |
| Member center elevation | 構件中心高程 | 專案共同工程基準下的絕對中心高程，m 顯示、整數 mm 保存；未設定不等於零 | Engineering Data / Project Metadata |
| Waler | 圍令 | 與 Strut／Brace 連接的正式構件；non-RC 可進行鋼材分段，RC 保留連接與 Support 接觸語意 | Core Domain |
| Strut | 支撐 | 主要支撐構件及 Support layout 的幾何主體 | Core Domain |
| Brace | 斜撐 | 連接 Waler，並形成 Waler 避讓位置的構件 | Core Domain |
| SupportGroup | 支撐群組 | 必須共用 ordered piece layout 的 Strut 集合 | Core Domain |
| Column station | 中間柱樁號 | Column 與 Strut 交會的軸向位置 | Project/Application Model |
| Beam station | 托梁樁號 | Beam 與 Strut 交會的軸向位置 | Project/Application Model |
| Zoning | 支撐計算／設計分區 | v1 由設計清冊指定；legacy 沿原自由分組。與 TargetJackRegions 無關 | Project/Application Model |
| SharedLayoutGroup | 共用配置群組 | Strut 雙路支撐或 Waler 雙圍令，各有獨立角色命名空間 | Project/Application Model |
| CornerBrace rail separation | 角撐本體寬度 | selected body rail supporting lines 的正交間距，正式值須嚴格大於 `250.0 mm` | Engineering Policy / DXF Recognition |
| Brace body width | 斜撐本體寬度 | body-derived Brace 兩側 outer supporting sides 的正交間距，正式值須嚴格大於 `250.0 mm`；centerline-only 為 unknown | Engineering Policy / DXF Recognition |
| JackCount | 千斤頂數量 | 1 或 2，每支 600 mm | Engineering Hard Constraint |
| TargetJackRegions | 目標千斤頂分區 multiset | 使用者指定的搜尋／配置偏好 | Solver Preference |
| Piece sequence | 構件排列 | 沿 Strut 依序配置的 Steel、Jack、Shim | Solver Concept |
| Joint | 接頭 | 相鄰材料 piece 的交界位置 | Core Domain |
| Support gap | 支撐餘量 | 合法 `0～150 mm`，偏好接近 `80 mm` | Core Domain / Solver Preference |
| Jack center | 千斤頂中心 | Jack 在 Strut 軸線上的中心位置 | Core Domain |
| Forbidden point | 禁止點 | Waler joint 必須避開的連接位置 | Core Domain |
| Waler steel shortfall | 圍令鋼材短差 | `required length - steel length`；`0～450 mm` 可由單一合法尾端調整塊與 `0～150 mm` Gap 完成 | Core Domain |
| Waler tail adjustment | 圍令尾端調整塊 | `0／100／150／200／300 mm`；非零時固定在全部 Steel 之後且不形成 joint | Core Domain |
| Material Spec | 材料規格 | 決定可購買料長及庫存查詢範圍 | Project/Application Model |
| Purchasable Length | 可購買料長 | 合法可取得的標準料長集合 | Core Domain |
| Inventory Qty | 庫存數量 | 目前現有數量；不足時仍可採購 | Project/Application Model |
| Short / Mid / Long | 短／中／長料分類 | 依正式長度區間分類材料 | Core Domain |
| Source handle | 來源圖元代碼 | DXF 辨識來源與 provenance | DXF Recognition |
| ReviewItem | 審查項目 | 匯入階段等待確認或修正的辨識結果 | DXF Recognition |
| 99-piece fallback | 99 根 fallback | Material Spec 空白時的暫時執行策略 | Implementation Fallback |

---

## 9. Hard Rules vs Preferences

| Rule / Concept | Classification | Meaning |
| --- | --- | --- |
| Strut 端部 exclusion `1600 mm` | Engineering Hard Constraint | 端部範圍內不得配置 Support material joint；唯一例外是 RC terminal Shim 與第一段 Steel 的交界 |
| Column exclusion `±830 mm` | Engineering Hard Constraint | Column 附近不得配置 Support material joint |
| Beam exclusion `±550 mm` | Engineering Hard Constraint | Beam 附近不得配置 Support material joint |
| Support gap `0～150 mm` | Engineering Hard Constraint | 超出範圍的 Support layout 不合法 |
| Support gap 目標 `80 mm` | Solver Preference | 合法範圍內偏好接近此值 |
| 相鄰unit全部physical Jack Cartesian投影間距 `≥ 500 mm` | Engineering Hard Constraint | 不分區域；非相鄰與shared內部不比較 |
| Zoning方向差 `<= 5°`、From→To同向 | Engineering Hard Constraint | 不要求重疊；普通長差不限，shared內部仍限制5mm；求解前驗證 |
| Zoning unit 投影差 `> 1 mm` | Engineering Hard Constraint | `<= 1 mm` 無法建立唯一幾何順序，求解前拒絕 |
| TargetJackRegions | User / Solver Preference | 引導自動搜尋，不單獨決定人工方案合法性 |
| SharedLayoutGroup 共用排列 | Engineering Hard Constraint | 雙路支撐兩支 Strut 必須使用相同 ordered layout |
| CornerBrace rail separation `> 250.0 mm` | Engineering Hard Constraint | 以 selected rail supporting lines 的正交間距判斷；`= 250.0 mm` 不合格，端板長度與有限端點平均不得替代 |
| Body-derived Brace width `> 250.0 mm` | Engineering Hard Constraint | 先由 outer supporting sides 可靠量寬再做嚴格比較；`= 250.0 mm` 不合格，centerline-only unknown 不套用 |
| Waler joint clearance `≥ 300 mm` | Engineering Hard Constraint | `< 300 mm` 不合法，`= 300 mm` 可接受 |
| Waler segment `1000～10000 mm` 且屬可購買集合 | Engineering Hard Constraint | 數值範圍與對應 Purchasable Length 都必須符合 |
| Waler 尾端完成長度 | Engineering Hard Constraint | `steel + tail adjustment + Gap = required`；Gap 為 `0～150 mm`，短差 `0～150 mm` 不用調整塊，較大短差使用最小合法調整塊，超過 `450 mm` 無解 |
| RC / Steel Shim placement | Engineering Hard Constraint | 每個 layout 最多一塊非零 Shim；位置依兩端 Waler 類型決定，缺失／未知類型視為 Steel |
| 庫存不足仍可採購 | Engineering Policy | Inventory Qty 不直接限制材料合法性 |
| 優先庫存、減少採購 | Solver Preference | 在合法方案間影響選擇 |
| Short／Mid／Long 長度區間 | Engineering Policy | 固定材料分類，不是評分權重 |
| `38 / 40 / 22` 材料比例 | Temporary Solver Heuristic | 暫時平衡材料分布，未來可被其他 scoring policy 取代 |
| 空白 Material Spec → 每種 `99` 根 | Implementation Fallback | 讓資料不完整時仍可執行，不是工程規則 |

---

## 10. Known Gap 與已確認的暫時政策

Known Gap 表示 Domain 已確認，但目前程式尚未完全符合；它不等同於自動待辦事項，後續修改仍須獨立定義 Feature Spec。已確認的暫時政策則是目前刻意保留的產品／Solver 行為，不應再被描述成需求未定或實作落差。

### Gap 1 — Support Inventory Preference

- Domain：庫存不足仍可採購，但 Solver 應偏好使用現有庫存並減少採購。
- Current implementation：Waler Solver 已部分考慮庫存與採購；Support Solver 尚未把 Inventory Qty／purchase quantity 納入 scoring。
- Future：以獨立 Feature Spec 定義 Support 的庫存與採購偏好。

### 已確認暫時政策 1 — Empty Material Spec fallback

- Product decision：Material Spec 可以留空，不因資料不完整而拒絕求解。
- Current implementation：Material Spec 空白時，以 Usage 下料長及每種 `99` 根近似無限庫存；使用者若提供 Material Spec 與 Inventory Qty，仍使用其目前輸入值進入既有流程。
- Re-evaluation trigger：未來接上可靠且可持續更新的庫存系統時，再重新評估此 fallback。

### 已確認暫時政策 2 — Material Ratio Heuristic

- Domain：Short／Mid／Long 分類正式有效；ratio target 不是工程合法性條件。
- Current implementation：Support 預設 `38 / 40 / 22`，Waler 預設 `20 / 50 / 30`；兩者各自由使用者調整，只影響 scoring 與結果排序。
- Re-evaluation trigger：可靠庫存系統與庫存導向 Solver 成熟後，重新評估或取代此 heuristic；Support／Waler 不共用 ratio target。

---

## 11. Out of Scope

本文件不展開下列內容：

- Beam Search、Genetic Algorithm、Dynamic Programming。
- Candidate generation、candidate cache、search escalation。
- score formula、penalty weight、candidate count 與 random seed。
- Tkinter 畫面、Dialog 操作與 UI state。
- Project persistence、managed DXF asset 與檔案格式。
- DXF Import／Review 的操作流程與 recognition implementation。

Solver 搜尋與評分細節屬於 `SOLVER.md`；使用流程屬於 `WORKFLOW.md`；模組責任、資料流與 persistence boundary 屬於 `ARCHITECTURE.md`。

## 單支重算的已勾鄰接範圍

單支重算先以同一非空 Zoning 的完整幾何建立共同方向與單位排序，再在目標兩側選最近具有正式已勾布局的單位。未勾單位會略過；最近已勾單位沒有實際 Jack 時不繼續找更遠者。最近同一實體若勾選多個來源，必須先保留一個方案。此契約只決定本輪局部比較範圍，不改變完整分區的 consecutive-unit 規則。

SharedLayoutGroup 目標包含完整兩支，鄰支則僅以已勾實體 lanes 提供 Jack facts；兩 lane 都勾時必須共用完整排列。與每側鄰支的全部實體 Jack Cartesian pairs 都沿共同支撐方向比較實際中心投影，使用既有 certified predicate，要求 >=500 mm。無鄰支及沒有適用實際配對均顯示不適用，不能以零距離替代。

局部通過與完整分區工程判定各有範圍。完整容器中未勾布局仍參與完整工程檢核，故局部候選可通過而完整結果仍不合法；部分成果不重接成完整鄰接。單支重算不構成整組最佳化完成。

## 設計分區、型式與高程（v2）

每個 Waler、Strut、Brace、CornerBrace 最多歸屬一個分區；分區有一個可未設定的共同中心高程，以及四類各至多一個相符型式引用。型式只有種類與材料、識別碼在全清冊唯一，可供多區共用，不收納構件。同一型式不使不同區共用高程。一般構件的有效材料／高程只從歸屬解析，未分區不 fallback 個別值；單一構件也可建立專用分區。

Beam 有唯一設定身分，獨立選型式及高程，不歸屬服務區。其實際接觸／限制可服務多個同高程區，不複製 Beam 或保存可編輯的服務區清單。來源可靠的 Beam／CornerBrace 即使目前沒有有效 contribution 仍保留；無來源的舊 scalar 不猜建新構件。

設定歸屬與工程連接分開：共用 Waler 由唯一 owner 區決定材料／高程，其他區可在同有效高程且原幾何條件成立時連接。SharedLayoutGroup 的兩支 Strut 必須同一個有效非空分區；同高程不同區仍不具雙路計算資格。只搬一支可以保存，保留 group、partner、pair origin 及成果歷史，修正同區後按目前資料恢復資格，不自動搬 partner 或恢復歷史通過判定。

型式材料用途為支撐、圍令、斜撐、角撐、托梁；庫存／採購及 Solver 用途仍只有支撐、圍令。未選型式與已選空材料不同：前者依操作範圍尚未準備完成，後者沿原材料備援，不新增其他構件 Solver。支撐與圍令寬差提醒共用未取整差值 >1 mm 規則。

v2 DXF 初始型式材料留空，來源的材料判讀、實測寬度及 provenance 在 Review 工程資訊保留為唯讀資訊；不吸附圖面寬度或自動決定設計材料。只有圍令的 100 mm 分區合法。已有缺值、刻意清空、requires_review、未映射恢復資料均不套新來源初值；Column 無高程。

Waler 的圖面寬度、接觸位置調整採用寬度與設計型式寬度是三個獨立語意。圖面寬度只接受 recognition 已判定為 `unique` 的有限正值；採用寬度保存在 DXF Review contact decision；設計型式寬度取分區型式 HxB 的 B。Review 分別比較「圖面 vs. 採用」及「圖面 vs. 設計型式」，不得改比較為「採用 vs. 設計型式」。兩項結果都是 Presentation 的非阻擋核對資訊，不改材料、圖面來源、採用值、正式幾何、診斷或 Solver state。

## 設計分區與支撐型式（v1）

以下描述既有 v1 的相容資料語意；新專案採上節 v2，舊資料僅在明確整理確認後轉換。

分區身分在專案內穩定，名稱去頭尾空白後依 casefold 唯一；每區最多指定一個型式，不同區可共用型式。型式識別碼可自行設定及修改，去頭尾空白後非空、在該清冊依區分大小寫的精確字串唯一；改號一次同步全部分區引用，畫面不再要求或顯示另一個型式名稱。設定 v1 的舊 name 只保留相容資料，不作引用或合併依據。型式只集中指定支撐材料，不共用長度、柱位、Jack 或其他逐支工程設定；不同識別碼可共用同一材料。正式歸屬仍只在 Strut 的 Zoning，材料欄位是分區→型式的投影，不另存一份成員清單。

未分區或未選型式可編輯與保存，但相關支撐計算尚未準備完成。已選型式的空白材料仍用原備援。雙路兩 lane 必須同區，因而取得同型式；只移一 lane 不會自動帶動另一支，跨區問題在驗證／計算前提示，必須由使用者修正。既有方向、橫向排序、Jack 間距與高程規則維持。

來源辨識寬度來自 DXF；設計寬度是 HxB 的第二尺寸 B。只有兩值皆為可靠有限正數才比較，未取整差值 >1 mm 為非阻擋提醒，等於 1 mm 不警告。它不改來源幾何、成果合法性或千斤頂位置。缺設定區塊的 legacy 專案保留原自由 Zoning／逐支材料，沒有隱含模式轉換。
