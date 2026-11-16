# Solver 與最佳化

## 1. Purpose

本文件說明系統在既定工程規則下，如何：

- 建立 Solver input。
- 產生候選方案。
- 執行搜尋與搜尋升級。
- 計算方案分數。
- 保留具代表性的候選。
- 選擇單支或全域結果。
- 重新評估人工修改方案。
- 產生 Solver diagnostics。

本文件描述目前實際實作，不把搜尋策略或暫時參數描述成永久工程政策。

相關文件的責任如下：

- 工程實體、材料分類與合法性規則由 [DOMAIN.md](DOMAIN.md) 定義。
- Application、Algorithms、Presentation 與結果 ownership 由 [ARCHITECTURE.md](ARCHITECTURE.md) 定義。
- 本文件只說明 Solver 的搜尋、評分、候選保留及結果選擇。

本文件不是：

- 完整 Domain rule 文件。
- 架構責任文件。
- UI 操作說明。
- Python API reference。
- 未來 Solver roadmap。

---

## 2. Solver Overview

Solver 的共同資料流如下：

```mermaid
flowchart LR
    Project[ProjectDataModel]
    Builder[SolverInputBuilder]
    Input[Solver Input]
    UseCase[Optimize Use Case]
    Search[Search / Evaluation]
    Result[Solver Result]
    ResultModel[ProjectResultModel]

    Project --> Builder
    Builder --> Input
    Input --> UseCase
    UseCase --> Search
    Search --> Result
    Result --> ResultModel
```

此圖表示資料流，不表示 `SolverInputBuilder` 主動執行最佳化。

公開 builders 取得計算輸入前，會共用 `ProjectDataValidator` 的全案 gate：正式 Waler／Strut／Brace 必須有有效整數 mm 高程，指定關係須同高程且符合原幾何規則，不得有同高程 duplicate。單支重算、人工重算、cache 使用與新結果採用前也檢查目前全案資料。Application 先重建有來源的 DXF 托梁／角撐 contribution；舊未附來源的輔助 scalar 仍直接使用原值。legacy／設定 v1 的 Zoning 可混合高程；設定 v2 由分區解析共同高程，托梁獨立解析。v2 共用布局兩支必須屬同一有效非空分區，即使不同區同高程仍不合格。支撐操作 readiness 也檢查本次端點 Waler 的相符型式，不把未選型式猜成鋼材。高程只決定工程輸入資格，不修改 Algorithms 評分、權重、候選數、Beam Width、Seed 或搜尋階段。

主要 Solver 分為三條流程：

```mermaid
flowchart TB
    Project[ProjectDataModel]

    Project --> SupportBuilder[SupportInputBuilder]
    SupportBuilder --> ZoneInput[SupportZoneInput]
    ZoneInput --> SupportUseCase[OptimizeSupportZone]
    SupportUseCase --> SupportAlgorithm[Support Phase 1 / Phase 2]
    SupportAlgorithm --> GlobalSolution[GlobalSolution]

    Project --> WalerBuilder[WalerInputBuilder]
    WalerBuilder --> WalerInput[WalerProblemInput]
    WalerInput --> SingleUseCase[OptimizeWaler]
    SingleUseCase --> LocalSearch[Single Waler Search]
    LocalSearch --> LocalCandidates[Local Waler Candidates]

    LocalCandidates --> GlobalUseCase[OptimizeWalerGlobal]
    GlobalUseCase --> ExactDP[Global Exact DP]
    ExactDP --> WalerSolution[WalerGlobalSolution]

    GlobalSolution --> ProjectResults[ProjectResultModel]
    LocalCandidates --> ProjectResults
    WalerSolution --> ProjectResults
```

三條流程的責任分別為：

- Support Solver：替同一 `Zoning` 的 Struts 協調 Support material layout 與 Jack placement。
- Single Waler Solver：替一根 Waler 產生、評分並保留數個 local candidates。
- Global Waler Solver：從每根 Waler 已保留的 local candidates 中，各選一個形成全場組合。

Optimize use case 回傳 Solver result 與 diagnostics。Presentation／Application 再決定是否將結果採用至 `ProjectResultModel`。

### 2.1 Cooperative cancellation checkpoints

三種 Solver 共用 Algorithms 層的 read-only cancellation token 與 `SolverCancelled` control outcome。Application 擁有 cancellation source；Algorithms 只在 deterministic safe checkpoint 讀取 token，不理解 CAD、Dialog 或 Tkinter：

- Support：每個 config／unit 前後、Phase 1 候選批次、Phase 2 search stage 與 beam expansion 外層邊界。
- Single Waler：initial population 批次、search stage、generation 與 result／diagnostics 組裝邊界。
- Global Waler：每個 local Waler 前後與 Exact DP 每個 Waler group 外層邊界；local `OptimizeWaler` 接收同一 token。

token 未設定時只增加只讀 branch，不修改 collection、random state、排序、score、candidate count、Beam Width、search stage 或 seed。偵測取消後以 `SolverCancelled` unwind，不回傳 partial 正式結果；Presentation 將其與一般 Solver failure 分開處理。這是 CAD update 使用的合作式停止機制，不新增使用者取消按鈕、不強制終止 thread，也不等待 worker 才套用 CAD。

---

## 3. Support Solver Overview

Support Solver 分為兩個階段。

### Phase 1：單支 Strut 候選生成

每一根 Strut 分別產生合法且具有一定多樣性的 `SupportPlan` 候選。

主要工作包括：

- 建立 Steel length multiset。
- 依 JackCount 配置一或兩支 Jack 與最多一塊可選 Shim；雙 Jack 間至少一段可購買 Steel。
- 搜尋 Steel 排列順序。
- 依 Steel／RC Waler 類型產生 Jack／Shim 位置。
- 驗證 gap、joint、forbidden zone 及材料長度。
- 依 `TargetJackRegions` 篩選自動候選。
- 保留 Jack 位置及材料型態具多樣性的候選。
- 最多保留 100 個候選進入 Phase 2。

### Phase 2：同 Zoning 全域組合搜尋

Phase 2 從每個 geometry-based optimization unit 的候選中選一個 unit candidate；一般 unit 含一支 Strut，`SharedLayoutGroup` unit 含兩支 physical Struts。Phase 2 檢查：

- `SharedLayoutGroup` 是否共用相同 ordered layout。
- 幾何相鄰units的全部physical Cartesian Jack pairs沿共同支撐方向投影後是否至少相距500mm；區域不同亦比較，不加region penalty。
- 全區材料比例是否接近目標。
- 候選組合是否具有足夠搜尋穩定性。

### Application models

`SupportInputBuilder` 將 `ProjectDataModel` 轉成 `SupportConfig`，內容包括：

- Strut 總長。
- Column stations。
- Beam stations。
- `JackCount` 與 canonical `TargetJackRegions` multiset。
- `MaterialSpec`。
- 兩端 Waler 類型。
- 可購買 Steel lengths。
- `SharedLayoutGroup`。

`SupportZoneInput` 代表一個 `Zoning` 的完整求解問題。

它同時持有 Application 建立的 transient `SupportAdjacencyContract`：ordered units、代表位置、投影與 consecutive adjacency pairs。此 contract 由目前 Project geometry 即時計算，不寫回 Project，也不進入 persistence schema。

`OptimizeSupportZone` 負責：

- Phase 1 cache。
- 每根 Strut 的候選生成。
- 雙路支撐候選交集。
- Phase 2 搜尋階段。
- 搜尋升級與 diagnostics。

最終輸出為 `GlobalSolution`。`SupportPlan.jack_placements` 是全部實際 Jack 的 immutable `(piece_index, center, region_id)` facts（含零支或超額 invalid 布局），沒有 scalar fallback。完整 `validation_issues`（code／message／facts）與 `not_evaluable_checks` 同源保存；primary reason gates 只影響簡短回饋，不中止其他安全 checks。

同Zoning的所有physical From→To方向必須一致（含shared lanes）：全正／全負可用，混向在Phase1／cache前及人工adjacency rebuild時拒絕。無向5°與排序投影1mm規則保留；普通長差不限，兩端錯開、端點接觸或完全分離均不要求共同overlap。Shared內部5mm限制及精確Waler relationship保持；普通Struts不要求相同Waler IDs。

---

## 4. Support Phase 1

### 4.1 Steel multiset generation

Phase 1 先以 Dynamic Programming 建立 Steel multiset。

Multiset 只描述：

- 使用哪些 Steel lengths。
- 每個 length 使用幾支。

它不包含材料排列順序。

一個材料組合還包含：

- 依 JackCount 的一或兩支 600 mm Jack；DP 扣除 `JackCount × 600`，prescore 按全部實體 pieces 算。
- Shim：`0、100、150、200、300 mm`。
- Support gap：`0～150 mm`。

DP 的目前搜尋限制為：

- 同一材料總長最多保留 60 個 DP states。
- 最多使用 20 支 Steel pieces。
- 最多選入 100 組材料組合進一步配置。

材料組合的預排序會考慮：

- under-4000 Steel 數量。
- joint 數量。
- gap 與 80 mm 的差距。

材料組合選擇不是單純取分數前 100 名，目前策略為：

1. 先保留分數較佳的 40 組。
2. 再替不同 material style 保留代表組合。
3. 剩餘名額依分數補滿。

這是候選多樣性 Search Heuristic，不是工程合法性。

### 4.2 Steel order Beam Search

同一 Steel multiset 可能因排列不同，形成不同 cumulative joint positions。

因此 Phase 1 使用 Beam Search（束搜尋）搜尋 Steel order，而不暴力列出所有 permutation。

目前設定為：

- Beam width（束寬）：50。
- 最多輸出 50 個 Steel orders。

每一層會擴展目前 partial sequences，依搜尋優先分數排序後，只保留前 50 個 partial states。

此處的 pruning／truncation 是：

- 搜尋狀態剪枝。
- 候選截斷。
- 停止繼續探索排名較後的 partial states。

它不是鋼材裁切。Support 與 Waler 都不因束搜尋而改變標準材料長度。

Steel order 搜尋使用以下 heuristic：

| Partial sequence condition | Search penalty |
| --- | ---: |
| 第一支 Steel `< 4000 mm` | 40 |
| 目前最後一支 Steel `< 4000 mm` | 20 |
| 目前最後兩支 Steel 都 `< 4000 mm` | 10 |
| sequence 中每一支 `< 4000 mm` | 2 |

這些數值只影響 Steel order 的搜尋順序：

- 不屬於 Engineering Hard Constraint。
- 不決定方案是否合法。
- 不進入正式 `SupportPlan.score`。
- 不等同正式 Short／Mid／Long 分類。

正式 `SupportPlan.score` 對 under-4000 Steel 另有獨立的 final scoring。

### 4.3 Jack / Shim placement

每個 Steel order 產生 Jack／Shim layouts。

自動候選生成直接依 Waler 類型限制 layout，完整 layout evaluation 與人工 `SupportPlanEditing` 另共用同一 Shim validator：

- Jack 固定為 `600 mm`。
- 非零 Shim 只能為 `100、150、200、300 mm`；`0` 表示不建立 Shim piece。
- 每個 layout 只能有零塊或一塊非零 Shim。
- Steel／Steel：非零 Shim 必須與 Jack 相鄰。
- From 端為 RC：Shim 必須位於 From RC 接觸面。
- To 端為 RC：Shim 必須位於 To RC 接觸面。
- RC／RC：Shim 可以位於任一 RC 接觸面。
- Shim 為 0 時不建立實體 Shim piece。
- Waler 類型缺失、空白或無法辨識時視為 Steel。

這些 placement 是 Engineering Hard Constraint，不作為 score。候選生成先避免建立已知錯誤 layout，共用 validator 則是自動與人工路徑的正式 legality source。

RC 端的 terminal Shim 與第一段相鄰 Steel boundary，是端部 `1600 mm` exclusion 的唯一例外。例外只忽略 matching RC end zone；Column／Beam、另一端及其他 piece boundaries 仍照常檢查。

### 4.4 Single-support validation

每個完整 layout 會建立 `SupportPlan` 並驗證：

- Jack 數量必須等於 JackCount（1 或 2）；兩支間至少一段正長且可購買 Steel。
- Jack 長度必須為 `600 mm`。
- 非零 Shim 長度必須為 `100、150、200、300 mm` 之一；`0` 仍表示沒有 Shim piece。
- 非零 Shim 數量最多一塊，且 placement 必須符合兩端 Waler 類型。
- Steel length 必須存在於該 Material Spec 的可購買集合。
- Support gap 必須位於 `0～150 mm`。
- Joint 不得落入端部 exclusion。
- Joint 不得落入 Column exclusion。
- Joint 不得落入 Beam exclusion。

可解析方案（包含工程 invalid）均完整計算 joints、gap 與既有 score inputs。全部實際 Jack 各自套用 `<2500 mm` 端部 preference，每支加 5000；actual0 為0、超額逐支累加（使用者 A 決策），count mismatch 仍 invalid。其他 scoring formulas／weights 與 legacy RC legality／scoring 分離語意不變。

Reason 使用固定優先順序：Jack count、Jack size、Shim count、Shim size、Shim placement、Jack separation、gap、forbidden joint、Steel length。前四個 gate 只簡化 reason，不會中止完整 evaluation 或既有 scoring inputs；`count_forbidden_piece_joints`、invalid penalty 與 score breakdown 仍完整計算。自動候選只使用上述合法尺寸，因此候選集合、score components、total score 與排序不變；人工或直接呼叫送入錯誤尺寸時，plan 會變為 invalid，且只依既有公式加入 invalid penalty。

### 4.5 JackCount 與 TargetJackRegions

`TargetJackRegions` 是 User／Solver Preference，不是人工方案的 hard constraint。

目前自動 Phase 1 的行為是：

- 先建立並驗證完整 layout。
- 完整 local ordered placement region tuple 必須逐項等於 canonical target multiset，包含重複個數；不任意換區。
- `[2,2]` 不去重，`[2,4]` 不能只檢查第一支。
- 不符合 target region 的方案不進入 Phase 2。
- Target region 本身不加入 `SupportPlan.score`。

因此它在自動搜尋中是候選 filter，而不是工程合法性判斷。

### 4.6 Per-combination candidate retention

每一組 Steel multiset／Shim／gap 最多保留 20 個 layouts。

保留策略會嘗試涵蓋：

- 完整 Jack placement 組合的 100 mm buckets；第一支相同而第二支不同仍是不同組合。
- 各 bucket 中不含 under-4000 Steel 的代表方案。
- 不同 Steel orders。
- 不同 Jack／Shim order。
- 其餘依分數與多樣性補入。

這些限制只控制搜尋規模與候選覆蓋，不是工程規則。

### 4.7 Final Phase 1 retention

所有材料組合處理完成後，每根 Strut 最多保留 100 個候選。

目前保留順序為：

1. 每個 100 mm Jack center bucket 優先保留 2 個代表方案。
2. 每種 material style 優先保留 2 個代表方案。
3. 在容量允許時，至少保留 20 個沒有 under-4000 Steel 的候選。
4. 剩餘名額依正式單支分數補入。

最後仍會按正式 candidate sort key 排序。

`Top 100`、bucket 大小與 diversity quota 都是 Search Heuristic。

### 4.8 RequiredJoints 的受限制搜尋

普通支撐三槽皆空、shared 六槽皆空時，Phase 1 保留原有路徑與快取鍵。非空設定使用 `required_support_search.py` 的完整構件 prefix DP，再執行固定 combo 的 full-piece beam。必要交界與同區完整 Jack 側別在展開及材料組合截斷前生效，完成布局再經正式 evaluator 及全部自動 targets；不以無限制 Top N 作事後 filter。

`preflight_required_joints` 在建立算術集合前先委派 Domain 的 `validate_required_joint_target_directions`。每槽只計存在目標，inside 至少一個 t≤c、outside 至少一個 t≥c 即通過；存在目標非空且全部反向才以 `REQUIRED_JOINT_SIDE_TARGET_CONFLICT` 回報每槽一筆 facts，保留完整存在目標及重複。沒有存在目標不新增方向錯誤，仍由目標不存在 gate 拒絕。此為設定一致性，不修改 layout evaluator、score、cache identity、候選保留或搜尋政策。兩種支撐 use case 均在候選池／cache lookup 前檢查全部目標 lanes；單支不對固定鄰支新增自動 target gate。分區對方向衝突回 `validation_failed`／`PREFLIGHT`、Phase2 未執行；單支沿既有 ValueError 通道，兩者保留原成果與正式快取。

搜尋前 `preflight_required_joints` 用有效 Steel 尺寸的無界 prefix 可達超集合、至多 JackCount 支600mm Jack與最多一塊合法 Shim 檢查必要算術條件，並納入 side／target 的 prefix Jack count 界及無條件 Column／Beam 禁區。它不使用候選／beam容量作不可達證明。目前500mm料長級距下4780不可達，同區單Jack在4500以內亦不可達；4750可能由4000+600+150組成。預檢通過不保證多點完整布局有解。警告在 cache lookup／Phase1／Phase2 前停止整次操作；人工可解析 invalid 布局仍可保存。

State identity 包含完整 ordered prefix、兩 lane validation contexts、預留 Shim／From／To 模式、pending Jack 與固定 combo 的 remaining multiset。Sum 只作容量桶，全部模式合計每桶最多既有60 states；Steel 最多20件。受限制桶含 Jack／Shim，與原 Steel-sum 桶的覆蓋不同，容量截斷不宣稱等價合併或不失解。DP 取得 witness 後沿原 prescore／多樣性 selector 保留最多100 combos，每 combo beam 預設50、完成布局保留最多20，最終最多100；witness 計入同一 beam 容量。Scoring、權重、seed、Phase2 stages與相鄰500mm規則維持。

Shared 每個 member 的搜尋保留完整 lane contexts，最多六點 transient 聯集與逐 lane side predicates。共同布局須通過兩 lane evaluator，再以目前 member 的 Gap／score 建立候選及既有 shared signature intersection。Phase1 cache key 加入 `required_joints_nominal_v1` 與兩 lane 完整條件；slot 換序語意等價可重用布局，但依目前 own slots 重建診斷及 member verdict／score。

Diagnostics 分開 identity duplicates、位置穿越／種類／側別淘汰、engineering／target pruning、DP／beam 容量截斷、完整 invalid／target mismatch、retention及shared／Phase2失敗，並保存目前槽位、側別端點／不適用 facts與規則版本。DP、combo beam及操作提交前維持 cancellation。有限搜尋找不到時明示「本輪未找到」，不宣稱無解，不放寬條件或採用部分 result／cache。

---

## 5. Support Phase 2

### 5.1 Input

Phase 2 的邏輯輸入是：

```text
Ordered unit 1 → assembled unit candidates
Ordered unit 2 → assembled unit candidates
...
Ordered unit N → assembled unit candidates
```

每個 Phase 1 candidate 已包含：

- ordered pieces。
- joints。
- gap。
- Jack center。
- Jack region。
- single-support score。
- material spec。
- shared layout group。

`SupportInputBuilder`驗證physical axes方向差≤5°及同向，再把普通midpoint或shared兩lane midpoint center投影到row direction，拒絕≤1mm排序tie。普通長短／錯開／無重疊均允許，shared內部5mm限制保留。成功後建立ordered units、consecutive pairs及共同投影frame；不建立柱列／target mappings，Project row、UI、ID或input order不作fallback。

### 5.2 SharedLayoutGroup

`SharedLayoutGroup` 代表雙路支撐。

進入全域搜尋前，`OptimizeSupportZone` 會：

1. 找出同一 group 的所有 Struts。
2. 計算各 Strut 候選的 ordered layout signature。
3. 以共同 signature 組成 unit candidates；Phase 1 完整 pieces 去重已保證每支 physical Strut 的同一 signature 至多對應一個 retained plan，此步驟不額外刪除合法 signature。

Phase 2 選擇時，同一 group 的 Struts 必須使用相同 ordered piece layout。

材料仍以兩支 Strut 分別計算，因此：

- Steel 數量計算兩次。
- Jack 數量計算兩次。
- 材料比例統計也計算兩份。

同一雙路支撐群組的兩支 Strut 彼此不套用 500 mm Jack spacing 檢查。

兩lane candidate的完整Jack piece_index／local center sequence必須一致（具名absolute tolerance 1e-9mm、rel_tol=0）；任一位置不一致回`SHARED_JACK_INVARIANT_VIOLATION`。既有merged effective piles及各lane RequiredJoints contexts只供local constraints。每lane每actual Jack按自己的From／To與local center產生獨立projection fact，不用第一lane、代表線、平均值或長度縮放；不要求共同region／boundary mapping或兩lane交集range。

### 5.3 Global Beam Search

Phase 2 依 `SupportAdjacencyContract` 的 geometry-based ordered units，逐 unit 加入候選。

每加入一個 unit 時：

1. 將目前所有 partial states 與該 unit candidates 組合。
2. 拒絕違反 shared Jack invariant 或 external adjacency Jack spacing 的組合。
3. 重新計算 partial global score。
4. 依 score 與 tie-break 排序。
5. 只保留束寬內的 partial states。

搜尋狀態剪枝只是停止探索排名較後的 partial states，不是裁切或修改任何 Steel piece。

### 5.4 Adjacent Jack spacing

Phase 2 只比較 geometry contract 中的 consecutive unit pairs。一般 Strut 使用 axis midpoint；SharedLayoutGroup 是一個 unit，使用兩 lane midpoint 的中心作代表位置。

若兩者不是同一 `SharedLayoutGroup`：

- 全部physical Cartesian pairs：投影距離`<500mm`不合法，`=500mm`接受；不以local region／target／ordinal篩選。
- region_difference／region_penalty均為0，不加跨區preference或同支Jack距離新限制。
- 無neighbor或相鄰某側零actual Jack才無pair、distance=None；不跨越空unit建鄰居。Global minimum取全部實際pair records並保留全部並列來源，不從flattened centers補算。

500 mm 比較共同縱向上的實際投影差，不直接相減 local centers。SharedLayoutGroup 每個對外 boundary 一次枚舉全部 physical pairs，內部不比較。最低距離取同一批 predicate outcomes，formatter 不重算。

數值政策由Domain `support_projection_numeric.py`持有：1e-9mm只觸發refinement，完整expression誤差界無法證明時依序Decimal80／160／320位，exact identity可直接證明；不確定則`NUMERIC_PROJECTION_UNRESOLVED`中止整次操作，沒有candidate fallback或cache adoption。Frame不執行overlap認證，local 1mm dedup／橫向tie不可挪作spacing容差。Formatter讀certified verdict，不用materialized float重新判定。

自動求解只保留每支local targets存在性及既有required preflight，再使用cache與Phase1；shared兩lane仍須相同count／canonical local targets。共同柱列、canonical planes、strict common target及候選後common filter已退役。Phase1 local scoring／候選保留／cache identity／required nominal station不變；wrapper不刪已符合local targets的候選，每次按當前frame重建全部physical projection facts，cache不存其transient值。人工geometry-only builder不套自動target存在／符合性gate；finite可解析工程invalid依既有政策確認保存。

新structured spacing status為`no_neighbor`／`no_actual_jack_pairs`／`applicable_comparisons`；沒有實際pairs時None顯示不適用。新完整producer保存projected-spacing-v1與evidence version2，minimum、全部pair outcomes及來源同次提交。歷史common-regions-v1／version1仍保留原same-common-region audit與no_common_actual_region含義，不改標新語意；legacy未重算與新完整零pair分開。No-op／唯讀／Load／Save／export不重算或升級，保存配對的UI投影由Application取得，Algorithms不讀raw marker。

### 5.5 Global score and tie-break

Phase 2 的主要 total score 為：

```text
所有 SupportPlan.score
+ Jack region penalty（本功能固定0）
+ material ratio penalty
+ material concentration penalty
```

目前 material concentration weight 為 0，因此只計算 metric，不影響排序。

主要 total score 相同時，再依下列順序 tie-break：

1. 最大單一 Steel pattern 使用次數較少者。
2. Pattern concentration 較低者。
3. Candidate index path。

Pattern diversity 目前是 tie-break，不是正式加權 score component。

### 5.6 Search stages

Phase 2 使用三個搜尋階段：

| Stage | Beam width |
| --- | ---: |
| STANDARD | 100 |
| ENHANCED | 250 |
| DEEP | 500 |

搜尋會在以下情況進入下一階段：

- 尚未找到合法全域方案。
- 合法且唯一方案少於 3 個。
- 搜尋狀態曾被剪枝，且不同束寬間的最佳分數尚未穩定。

穩定度判斷目前使用：

- 相對改善 tolerance：`0.001`。
- 分數比較 precision：6 位。
- 未發生剪枝時，對已保留的 Phase 1 candidates 而言視為已完整探索。

DEEP 是目前最大階段。達到 DEEP 不代表已證明工程問題無解。

### 5.7 GlobalSolution

`GlobalSolution` 保存：

- 選中的 `SupportPlan` 列表。
- total score。
- single-support score total。
- Jack region penalty。
- material ratio analysis／penalty。
- material concentration analysis／penalty。
- 最小相鄰 Jack distance。
- validity 與 reason。
- search diagnostics。

若 Phase 2 搜尋途中沒有任何合法 beam state，現行程式會建立 fallback：

- 各 ordered unit 選分數較低且符合 shared layout 的候選，再展開為全部 physical plans。
- 結果標記為 invalid。
- total score 加上 `5,000,000`。
- reason 說明未找到符合相鄰 Jack spacing 的完整解。

Fallback 是失敗結果的呈現方式，不是合法方案。

任一支撐有啟用 RequiredJoints 時，Application 不採用此 invalid fallback；缺單支候選、shared交集或Phase2失敗均回傳無可採用結果並丟棄整次 staged cache updates，保留操作開始時 committed state。空設定仍沿上述既有 fallback 行為。

### 5.8 保存成果的評估適用性

工程輸入實質修改由 Application 統一保留全部方案、完整 actual pieces、批次與選用，並把單支及組合判定標待驗證。材料、目標、分區、雙路及高程修改均不直接刪布局或執行 evaluator。舊 GlobalSolution aggregate／diagnostics 是歷史搜尋證據，不能作為目前合法性；最新判定獨立存在 `current_validation`。

明確結果驗證使用當前輸入檢查所有歷史方案及目前完整幾何組合，不改排列、分數、求解時間或選用。缺少中間構件的勾選時不跨越比較，已可評估的其他 boundary 仍完整檢查。共同布局前提、方向或數值不能認證時列明問題，不用空比較宣稱通過。純 member 改名只轉移已知 typed references 與當前驗證身分，不呼叫 evaluator／Solver。

人工 changed edit 只評估 target／同批完整 shared 單位，確認覆寫原方案並使所涉組合待驗證，不呼叫全區比較或重新搜尋。新的單支／全區成果另增批次及方案並自動選用，原 Waler single／global／manual 與 RC 歷史均保留；全域 provenance 按批次保存，不增加搜尋階段、評分權重、Jack 限制或材料政策。

---

## 6. Support Scoring

目前所有 score weights 都是 Current Tuning Parameters。

它們是依工程直覺調整、目前可得到合理排序的預設值，不是永久固定的 Domain rule。

| Component | Classification | Purpose | Current Rule |
| --- | --- | --- | --- |
| Jack 數量 | Engineering Hard Constraint | 確保完整 Support layout | 等於 JackCount（1 或 2） |
| Jack／Shim 尺寸 | Engineering Hard Constraint | 使用既有固定尺寸 | Jack `600 mm`；非零 Shim `100／150／200／300 mm` |
| Support gap range | Engineering Hard Constraint | 限制合法餘量 | `0～150 mm` |
| Forbidden joint | Engineering Hard Constraint | 避開端部、Column、Beam | 任一違規即 invalid |
| Steel purchasable length | Engineering Hard Constraint | 禁止不存在的料長 | Steel 必須在允許集合 |
| RC／Steel Shim placement | Engineering Hard Constraint | 符合端部接觸規則 | 候選生成先避免錯誤 placement；`validate_support_layout()` 在自動完整 evaluation 與人工 `SupportPlanEditing` 正式檢查 placement，並同時檢查 Jack 數量／`600 mm`、Shim 數量／`100／150／200／300 mm`、gap、forbidden joint 與 Steel length |
| Gap preference | Solver Preference；權重為 Current Tuning Parameter | 偏好接近 80 mm | `abs(gap - 80) × 20` |
| Under-4000 penalty | Solver Preference；權重為 Current Tuning Parameter | 減少小於 4000 mm 的 Steel | 每支 `8,000` |
| Joint count | Solver Preference；權重為 Current Tuning Parameter | 減少材料接頭 | 每個 joint `1,200` |
| Jack edge preference | Solver Preference；權重為 Current Tuning Parameter | 避免 Jack 過度靠近端部 | 距任一端 `< 2500 mm` 加 `5,000` |
| TargetJackRegions | User／Solver Preference | 引導自動配置區域 | Phase 1 filter，不進 score |
| Adjacent Jack spacing | Engineering Hard Constraint | 相鄰 unit 同區 Cartesian pairs | `< 500 mm` 拒絕 |
| Jack region consistency | 不適用 | 全部physical pairs只檢查投影間距 | component固定0，不套舊3000權重 |
| Material ratio | Temporary Solver Heuristic；權重為 Current Tuning Parameter | 暫時平衡 Short／Mid／Long | L1 ratio deviation × `10,000` |
| Support ratio target | Temporary Solver Heuristic | 提供目前材料分布目標 | 預設 `38% / 40% / 22%`，可調整 |
| Material concentration | Disabled Metric | 量測單一料長集中程度 | threshold `25%`，weight `0` |
| Pattern diversity | Search tie-break | 同分時避免 pattern 過度集中 | 不加入 weighted score |
| Inventory Qty／purchase | Not implemented / Known Gap | 應偏好庫存並減少採購 | 目前不進 Support score |
| Invalid penalties | Implementation Detail | 讓 invalid plan 可診斷及排序 | 正常自動流程仍會排除 invalid plan |

Under-4000 與正式 `Short` 分類不同：

- under-4000：`L < 4000 mm` 的 Solver preference。
- Short：`4000 ≤ L < 6000 mm` 的正式材料分類。

---

## 7. Support Cache and Diagnostics

### 7.1 Phase 1 cache

Support cache 只保存 Phase 1 單支候選。

Cache key 的目的，是確認兩次候選生成是否具有相同的：

- Strut 長度與 station geometry。
- Target Jack region。
- 兩端 Waler 類型。
- 可購買 Steel／Jack／Shim 條件。
- gap 與 forbidden-zone rules。
- single-support score settings。
- DP、束搜尋及候選保留政策。
- search policy id／version。

Phase 2 專用資訊刻意不放入 Phase 1 cache key，例如：

- Global beam width。
- Material ratio weight。
- 其他只影響全域組合的條件。

Cache hit 時：

- 不重新執行該 Strut 的 Phase 1。
- 將 cached candidate 複製成目前 StrutID、MaterialSpec 與 SharedLayoutGroup。
- Phase 2 仍會重新執行。

### 7.2 Deterministic behavior

Support 搜尋目前是 deterministic：

- DP 依固定順序產生 multiset。
- Steel order 束搜尋依固定 sort key。
- Layout generation 與 candidate retention 依固定排序。
- Phase 2 束搜尋不使用隨機抽樣。

目前 policy 仍保留 Phase 1 random seed `42`，但現行主要候選路徑沒有依賴隨機順序。

### 7.3 Diagnostics

`SolverDiagnostics` 會記錄：

- 使用的搜尋階段。
- 是否找到合法方案。
- 搜尋是否升級。
- 是否達到搜尋上限。
- 結果是否穩定。
- 候選數與唯一方案數。
- 最佳分數歷史。
- 升級原因與停止原因。
- 受影響構件。
- 各階段紀錄。

主要 issue categories 包括：

- `ENGINEERING_CONSTRAINT_LIMITED`
- `CANDIDATE_INSUFFICIENT`
- `SEARCH_INSUFFICIENT`
- `SCORING_PREFERENCE`
- `NONE`

目前 diagnostics 的 `infeasibility_proven` 為 false。搜尋未找到合法方案，不等於數學上已證明無解。

---

## 8. Single Waler Solver

### 8.1 Input and configuration

`WalerInputBuilder` 將 Project Waler 轉成 `WalerProblemInput`，包含：

- WalerID。
- 起終點與總長。
- Strut／Brace connection 投影得到的 forbidden points。
- Material Spec。
- stock items。
- purchasable lengths。

Builder 仍忠實建立包含 RC 的正式 Waler input。進入 Single Waler optimization 前，Application 以正規化後的 `material_spec == RC` 排除 RC；選擇清單只提供 eligible non-RC Waler。`not RC` 不代表已證明為 Steel，既有 Project validation、材料與 purchasable-length 檢查仍照常執行。`OptimizeWaler` 也會在建立 `wales.Config` 前防禦性拒絕 RC input，因此 RC 不會進入 Waler 搜尋演算法。

對 eligible non-RC input，`OptimizeWaler` 再建立 `wales.Config`，搜尋與評分行為不變。

Application 先解析 Waler material context：Material Spec 空白時沿用既有預設料長，且每種以 `99` 支近似無限庫存；具名規格則保留使用者輸入的實際 Qty（例如 `5`），不因其不同於 `99` 而警告或改寫。庫存不足時既有的採購語意仍不變。傳入 core 時，省略 `purchasable_lengths` 才表示使用 core 預設；明確空 sequence 表示沒有任何可購買料長，不得再 fallback。

Waler 禁接點接受有限 `int／float`：既有連接投影仍依原規則取得整數 station，角撐距離加減後的浮點值（包含 `.0` 與真正小數）原值保留。Application 共用 `validate_waler_forbidden_points` 驗證，不 round、截斷、clip 或增加距離容差；有限線段外的衍生禁接點亦沿既有距離判斷。bool、字串、null、NaN 與無限值在正式 effects 前拒絕。此契約僅適用禁接點，不放寬總長、材料料長、高程、Jack 或必要斷點等整數欄位。

自動與人工 `validate／recalculate` 使用相同原值交給共用 evaluator，joint-clearance issue 的 `forbidden_point` facts 亦保留原值。例如接頭 6000 mm 到禁接點 5700.4 mm 為 299.6 mm，兩條路徑皆 invalid；5700／5700.0 的 300 mm 等號皆合法。先前人工 round 造成的合法性差異已修復；歷史保存 verdict 不在 Open／Save 時重算，只在明確重算時依原值重新評估。

正式限制包括：

- segment length `1000～10000 mm`。
- segment 必須存在於 purchasable length 集合。
- joint 與 forbidden point 距離至少 300 mm。
- Steel segments 後可使用零或一塊 `100／150／200／300 mm` 尾端調整塊。
- `steel total + tail adjustment + Gap = required_length`，且 `0 <= Gap <= 150 mm`。

Waler 標準鋼材料長目前以 500 mm 為級距。每個 segment 必須使用合法的 purchasable standard length，因此從 Waler 起點依序累積標準 segment 後，可能的 joint positions 自然形成 500 mm grid。

Solver 使用此材料規格所形成的離散位置建立搜尋空間。這是「由標準材料級距衍生的搜尋離散化」，不是獨立的 joint-position hard constraint，也不是任意搜尋 tuning。

Domain `waler_constraints` 共用已資格化 station／角撐偏移組合、`WALER_JOINT_CLEARANCE_MM` 與 clearance predicate。
Builder 與 DXF Review 切割各自保有原連接／高程資格；`wales.Config` 引用同一 300 mm 預設，evaluator 傳入 cfg 自訂值，
仍每個 joint 最多產生一個 clearance issue，不改 score、候選、搜尋或材料政策。

### 8.2 Steel target 與尾端解析

搜尋 Waler segmentation 前，Solver 保留既有 500 mm candidate endpoint：

```text
steel target = floor(required length / 500) × 500
```

上述 endpoint 只決定既有 Steel 搜尋空間，candidate joint grid、genes 與 candidate count 均不變。Algorithms 的 pure tail resolver 再以 required length 與實際 Steel total 推導 canonical `tail_adjustment`、Gap：

```text
shortfall = required length - steel length
if 0 <= shortfall <= 150:
    tail adjustment = 0
    gap = shortfall
else:
    tail adjustment = 能使 0 <= gap <= 150 的最小非零合法尺寸
    gap = shortfall - tail adjustment
```

合法尺寸集合為 `0／100／150／200／300 mm`，Gap 上下界均含等號。短差最大 `450 mm` 可完成；超過 `450 mm` 或沒有合法組合時產生 `steel-total-short`，Steel 高於 required length 時仍產生 `steel-total-long`。非零調整塊只在正式 pieces 的全部 Steel 後附加一筆 `("shim", length)`，不形成 joint，也不進 genes、allocation、材料分類或 score。這是 Engineering Hard Constraint，不是 GA preference。

### 8.3 Material-derived search discretization and feasible path

Waler 標準鋼材料長目前以 500 mm 為級距。

由 Waler 起點依序累積合法的標準 segment 後，可能的 joint positions 自然形成 500 mm grid。Solver 以此建立離散的 candidate joint positions，再搜尋可行分段路徑。

此 500 mm grid 的分類是：

**由標準材料級距衍生的搜尋離散化（Material-derived search discretization）**

它不是：

- 任意設定的 GA tuning。
- Beam Search 的束寬或剪枝參數。
- 一條獨立的「joint 必須位於 500 mm 倍數」Engineering Hard Constraint。

真正的工程合法性仍由以下條件決定：

- 每個 segment 位於 `1000～10000 mm`。
- 每個 segment 存在於對應 Material Spec 的 purchasable standard length 集合。
- Joint 與 forbidden point 的距離至少為 300 mm。

Solver 在上述離散搜尋空間中建立 feasible path，並使用 DFS 尋找可作為初始候選的合法分段路徑。

目前設定有最多 1,000,000 次 DFS visits 的實作上限；這是 Search Heuristic，不是工程規則。

### 8.4 Search representation and evaluation pipeline

Single Waler GA 使用「接頭位置型」染色體，不直接把 segment lengths 當成 genes。
每一個 gene 對應一個 candidate joint position：

```text
0：不選擇該接頭
1：選擇該接頭
```

固定起點 `0` 與已解析的 `steel_target_length` 不放入染色體。解碼時先取出
值為 `1` 的 candidate positions，排序並去重，再用相鄰節點差值建立
segments。解碼本身只轉換表示法，不判斷合法性。

每個 individual 的評估順序為：

```text
0/1 individual
→ decode joints and segments
→ 共用 tail resolver 解析 adjustment／Gap
→ 共用 evaluator 完整掃描 tail completion、joint clearance、segment range 與 purchasable lengths
→ exact-length inventory／purchase allocation
→ Short／Mid／Long ratio analysis
→ local score 與 diagnostics payload
```

只要有任一 hard issue，evaluator 就不執行 allocation、ratio 或 local score；automatic compatibility projector 仍套用既有 invalid penalty，因此對外排序與 payload 相容。沒有 hard issue 時才執行 exact allocation；若 allocation 防禦性失敗，同樣不產生 score components 或 local score。

明確空的 purchasable-length set 會讓每個 Steel segment 依既有 contract 產生不可購買 issue。這些 invalid candidates 仍使用相同 fitness、sort key、signature、去重與 tie-break 參與搜尋；若最後沒有合法候選，Single Waler 回報 `no_legal_solution`，Global Waler 回傳 invalid solution 與 failed-Waler diagnostics，且不進入 Exact DP。這是正常的無合法方案結果，不拋出 exception。

Hard issues 使用 runtime-only 具名 code 與結構化 facts，並以固定順序完整收集；中文訊息由 automatic／manual projector 各自產生。Issue code 不寫入 Project JSON 或 Solver result persistence。GA repair 只需要可行性布林值，因此呼叫同一 synchronous scanner、第一個 violation 即停止且不建立 issue object；正式 evaluator 則透過 issue sink 收集全部 issues。兩者共用同一組 hard-rule branches。

### 8.5 No material cutting

Waler 不允許把較長庫存料裁成較短 segment。

目前 allocation 採 exact-length matching：

- 庫存 `stock_length` 必須等於 segment length。
- 有相同長度的庫存時優先使用庫存。
- 庫存不足但該 length 可購買時，建立 `BUY-{length}` assignment。
- 不會用 9000 mm 庫存供應 8000 mm segment。

因此 `total_waste` 仍被計算及保存，但在現行 exact-length allocation 下通常為 0。

### 8.6 Feasible paths and initial population

初始個體不是任意產生 bits 後等待 repair。Solver 先建立由合法 candidate
positions 組成的有向圖；只有符合 segment range 且存在於 purchasable lengths
的兩個節點之間才建立 edge。

初始族群的建立流程為：

1. 先檢查 `0 → steel_target_length` 是否至少存在一條可行路徑。
2. 以 randomized DFS 取得不同的合法 joint sequences。
3. 將 joint sequence 轉回 0/1 individual。
4. 對初始個體再執行 repair，作為合法性與簡化保險。
5. Randomized attempts 未取得路徑時，使用 deterministic DFS fallback。

Randomization 只影響嘗試路徑與候選多樣性；所有成功路徑仍須符合相同 hard
constraints。DFS visit cap 與 randomized attempt count 都是 Search Heuristic。

### 8.7 Repair

GA individual 是 candidate joint positions 的 bit sequence。

`repair_individual()` 會嘗試：

- 移除 forbidden joints。
- 修復小於最短限制的 segments。
- 修復大於最長限制的 segments。
- 改善小於 preferred 4000 mm 的 segments。
- 在不破壞合法性的情況下減少 joints。

Repair 是搜尋工具。它不改變正式合法性規則，也不代表人工方案必須經過相同修補程序。

Repair 每次只接受重新驗證後仍合法的局部變更。若迭代上限內仍無法取得合法
individual，會放棄局部結果並重新建立一條合法路徑；這是搜尋 fallback，不是
放寬 `purchasable_lengths`、joint clearance 或 segment range。

### 8.8 Per-stage evolution

每個 GA stage 先評估初始族群，之後每一代依序執行：

```text
依 score 排序
→ 保留 elite
→ tournament selection
→ single-point crossover
→ bit-flip mutation
→ repair children
→ 評估新的 population
```

Tournament selection 必須使用與 population index 對齊的 evaluation；elite
則從依 score 排序後的 evaluation 取得。每一代的新 population 只評估一次，
並記錄最佳合法分數、合法候選數與唯一合法方案數供搜尋穩定度判斷。

### 8.9 Staged GA

Single Waler 使用 staged Genetic Algorithm。

| Stage | Generations | Population | Seed |
| --- | ---: | ---: | ---: |
| STANDARD | 10 | 120 | 42 |
| ENHANCED | 30 | 180 | 137 |
| DEEP | 60 | 240 | 271 |

共同 GA 參數為：

- Crossover rate：`0.85`
- Mutation rate：`0.08`
- Elite size：`8`
- Tournament size：`4`

每一階段使用自己的固定 seed，重新建立族群並執行搜尋，不是從上一階段族群接續演化。

固定 seed 使相同輸入及相同版本下的搜尋較可重現，但 GA 本身仍屬啟發式搜尋。

### 8.10 Search escalation

每個階段會檢查：

- 是否有合法方案。
- 合法方案是否至少 3 個。
- 合法且唯一方案是否至少 3 個。
- 最後 5 代最佳分數是否穩定。
- 相對改善是否低於 `0.001`。

條件不足時進入下一階段。

DEEP 完成後即停止；即使結果仍未穩定，也不再擴大搜尋。

### 8.11 Candidate merge

`OptimizeWaler` 有兩個明確的候選保留 profile；它們只控制已評估候選的保留範圍，
不改變 GA 的生成、工程合法性、allocation、local scoring、stage 預算或 seed。

- `SINGLE_TOP_5` 是預設值。每個已執行 stage 最多輸出 5 個 local candidates；跨
  stage 合併後最終仍最多保留 5 個。
- `GLOBAL_FINAL_POPULATION` 由 Global Waler 或雙圍令 orchestration 明確選用。每個已執行
  stage 會保留該 stage **最終 population** 中所有合法、完整 solution-signature
  unique candidates；GA 過程中較早世代已被淘汰的方案不會保留。跨 stage 合併不套用
  固定 Top N。

兩個 profile 都以完整 Waler solution signature 去重；signature 包含 ordered segments、
joints、canonical `tail_adjustment` 與 Gap。相同 signature
保留較低 score，再依 score 與 deterministic signature 排序。Single 對外 rank 仍為
`1～5`；Global 跨 stage 排名可能大於 5。

Single Waler runtime cache key 以 `waler_forbidden_point_precision_v3` 作為 schema marker，隔離舊有損禁接點鍵與舊 adjustment 結果。禁接點以驗證後原數值排序 tuple 辨識，不再 `int(point)`；5700 與 5700.4 不同鍵，5700 與 5700.0 為同值。其他既有幾何、材料、ratio 與搜尋 policy token components 不變；原有 clear-cache、operation eligibility 與 stale 保護維持。這不提升 Project persistence schema，也不增加其他材料／庫存 key context。

---

### 8.12 雙圍令候選協調

Application 的 `waler_group_contract` 從目前正式 rows 與 `WalerConnectionFacts` 檢查完整組合資格；`build_waler_pair_input` 凍結兩支 own inputs、方向、端點、規格及關係。`OptimizeWalerPair` 以有連接者為候選基準；兩側無連接時用 nominal length 較短者，等價時依穩定 ID 包裝，不藉此改方向。

基準支委派原 `OptimizeWaler`，使用既有 `GLOBAL_FINAL_POPULATION`，所有已保留 ordered candidates 分別送入兩支原 `evaluate_waler_plan`。各自 forbidden points、required length、allocation 與 score 不變；兩支都合法且 canonical tail 一致才保留。Single 在共同評估後最多顯示五案，不先截斷單支 Top 5。未找到只表示本輪未找到共同合法方案，不證明無解；原 stages、seeds、budget、retention 數值與 scoring 不變。

各支從目前正式 Start 累加相同 Steel／local joints，尾塊在各自 End 側，其後為 own Gap；縱向起點錯開不搬動 geometry、不新增錯開門檻。沒有 persisted pair frame 或共同世界 station origin。Single cache 包含兩支完整 snapshot，伙伴條件或 Main 正式方向修改會使舊候選失效。

## 9. Waler Scoring

Single Waler 使用 additive weighted score，分數越低越好。

所有數值權重都是 Current Tuning Parameters。

| Component | Classification | Purpose | Current Rule |
| --- | --- | --- | --- |
| Segment legality | Engineering Hard Constraint | 確保標準材料可施工 | `1000～10000 mm` 且在 purchasable set |
| Forbidden-point clearance | Engineering Hard Constraint | 避開 Strut／Brace connection | 距離 `< 300 mm` invalid |
| Tail completion | Engineering Hard Constraint | 以 Steel、單一尾端調整塊與 Gap 完成需求長度 | `steel + adjustment + Gap = required`；Gap `0～150 mm`，最大短差 `450 mm` |
| Purchase quantity | Solver Preference；權重為 Current Tuning Parameter | 優先使用現有庫存 | 每支購買料 `100,000` |
| Material ratio | Temporary Solver Heuristic；權重為 Current Tuning Parameter | 平衡 Short／Mid／Long | L1 deviation × `100,000` |
| Waler ratio target | Temporary Solver Heuristic | 暫時避免偏向單一料長區間 | 預設 `20% / 50% / 30%`，可調整 |
| Under-4000 pieces | Solver Preference；權重為 Current Tuning Parameter | 減少小於 4000 mm 的 segments | 每段 `100,000` |
| Stock groups | Solver Preference；權重為 Current Tuning Parameter | 減少庫存／購買群組切換 | 每群組 `5,000` |
| Length spread | Solver Preference；權重為 Current Tuning Parameter | 減少最大與最小使用料長差距 | `max(length) - min(length)` |
| Joint count | Solver Preference；權重為 Current Tuning Parameter | 減少接頭 | 每個 joint `1,000` |
| Waste | Disabled Metric | 保留配置資訊 | 有計算但目前不進 score |

公式為：

```text
score
= purchase quantity × 100000
+ material ratio penalty
+ under-4000 count × 100000
+ distinct stock groups × 5000
+ length spread
+ joint count × 1000
```

### Stock group

`distinct_groups` 表示使用的庫存／購買群組數，不等於 distinct material lengths。

例如：

- Inventory ItemCode `W-6000` 有 2 支時，展開成 `W-6000#1`、`W-6000#2`。
- 兩支仍屬於同一 `stock_group = W-6000`。
- 購買的同長度材料使用 `stock_group = A{length}`。
- 不同 ItemCode 即使長度相同，仍可能是不同 stock groups。

因此文件與 UI 不應把 `distinct_groups` 簡化成「料長種類數」。

---

## 10. Global Waler Solver

批次入口依正式設定模式分流：統一設定 v2 一次單選一個 DesignZone，只搜尋該區正式
`waler` 歸屬中的 eligible non-RC 圍令；未轉換舊模式維持全部圍令。分區由共用設定
resolver 解析，不從連接支撐、材料、同高程或 DXF 層別推算。Application 的 scoped
builder 保留完整 Project 工程關係，只限定建立哪些圍令輸入，因此區外有效連接的
禁接點仍保留。既有全案基本工程 gate 不縮小，準備檢查才限定本次集合。

分區 counts、短／中／長比例與既有 Exact DP objective 僅累計本次參與者，不納入
區外已選成果。比例仍是偏好，不是工程硬限制；候選保留、排序及搜尋 policy 不變，
單區恰一支也沿用 Global profile。雙圍令必須整組在本次集合內，跨區不得偷加 partner
或拆開求解。各支仍讀原庫存 snapshot，不新增區內／跨區共享扣除。

### 10.1 Local candidate generation

`OptimizeWalerGlobal` 先排除 RC inputs，再對每根 eligible non-RC Waler 執行 `OptimizeWaler`。全 RC input 會在 Application boundary 回傳無可計算對象，不建立 local optimizer，也不進入 Exact DP。

每根 eligible non-RC Waler 必須具有合法的第一名 local candidate，否則全域流程失敗。

Global 明確以 `GLOBAL_FINAL_POPULATION` 呼叫同一個 `OptimizeWaler`。每支 Waler 仍各自
執行一次完整 local search，不依幾何或輸入等價性共用結果，也不建立跨 Waler cache。
每個已執行 stage 只收集 final population，跨 stage 依完整 solution signature union
並重新排定 deterministic local rank，因此送往材料 signature 合併前可有超過 5 個候選。

### 10.2 Material signature

每個 local candidate 會分析：

- Short count。
- Mid count。
- Long count。
- Out count。
- Out material 距正式分類範圍的總距離。

Material signature 為：

```text
(short_count, mid_count, long_count, out_count, out_distance_mm)
```

同一根 Waler 中，具有相同 material signature 的 candidates 會合併。

不同 material signature 全部保留，不另加固定 Top N、beam pruning 或 state truncation。
因此完成此合併後，Global candidate group 仍可能包含 rank 6 以上候選。

代表候選依序偏好：

1. 較低 local regret。
2. Candidate rank 1。
3. 較低 candidate rank。

### 10.3 Local regret

Local regret 表示：

```text
candidate local score - 該 Waler 的 rank 1 local score
```

它量化為了全場材料協調，某根 Waler 放棄自己 local 最佳方案所付出的代價。

Local regret 不等於原始 local score 總和。

### 10.4 Exact DP scope

Global Waler Solver 使用 deterministic Exact DP。

此處的 Exact 表示：

> 在每根 Waler 已保留且完成 material-signature merge 的 local candidate 集合中，精確選出全域 objective 最佳的組合。

它不表示：

- 列出所有可能 Waler segmentations。
- 對所有 joint combinations 做 exhaustive search。
- 取代前段 GA 的啟發式候選生成。
- 證明未保留候選中不存在更佳 segmentation。

因此完整流程是：

```text
GA 產生有限 local candidates
→ 已執行 stages 的 final-population union
→ material-signature merge
→ 在保留候選集合內 Exact DP
```

### 10.5 DP state merge

DP state 記錄累積的：

```text
(short_count, mid_count, long_count, out_count)
```

若多條 partial paths 到達相同 state，只保留依下列順序較佳者：

1. Out distance 較小。
2. Local regret 較小。
3. 改用非 rank 1 的 Waler 數較少。
4. Candidate rank path 較小。

這是 `exact_duplicate_state_merge`，不是束寬截斷。

### 10.6 Global objective

最終 objective 使用 lexicographic ordering：

1. `total_out`
2. `total_out_distance_mm`
3. Short／Mid／Long ratio deviation
4. `total_local_regret`
5. `changed_waler_count`
6. Candidate rank path

Lexicographic 表示前一項優先級高於後面所有項目，不是將它們乘上權重後相加。

Out materials 不納入 Short／Mid／Long 比例的 denominator。

### 10.7 Inventory limitation

Global Waler Solver 目前沒有 shared inventory depletion。

每根 Waler 的 local solve 都看到相同的 Project inventory snapshot，因此：

- Local candidate 會計算自身庫存與採購。
- Global selection 不會在選完 W1 後，扣除庫存再計算 W2。
- 全場組合可能重複使用同一份庫存可用量假設。

未分組 Exact DP 仍依既有 `waler_order` 逐支擴展。雙圍令先建立完整共同候選，再以 `SharedWalerCandidateOptions` 作不可拆單位，完成整組 material-signature merge 後擴展；counts、regret 與 changed count 加總兩個實體，rank path 保留原 physical `waler_order`。state、duplicate-state merge 與最終 lexicographic objective 順序不變，不逐支混搭，也不額外乘二。

Diagnostics 會記錄：

```text
shared_inventory_optimized = false
```

---

## 11. Manual Editing

### 11.1 SupportPlanEditing

人工修改 Support pieces 時，`SupportPlanEditing` 會先驗證：

- Piece type 是否為 Steel／Shim／Jack。
- Piece length 是否為正數。
- Jack 是否符合 JackCount，且雙 Jack 有正長可購買 Steel 分離。
- Jack length 是否為 600 mm。
- Steel length 是否在允許集合。
- Shim length 是否為允許尺寸。
- 每個 layout 是否只有零塊或一塊非零 Shim。
- Shim placement 是否符合兩端 normalized Waler 類型；缺失、空白或未知類型視為 Steel。

接著 `evaluate_single_support()` 重新計算：

- joints。
- gap。
- Jack center。
- Jack region。
- forbidden-zone violations。
- single-support score。
- validity 與 reason。

`evaluate_single_support()` 同時套用 RC terminal Shim／第一段 Steel 的唯一 `1600 mm` 例外，且不豁免 Column／Beam。人工編輯與自動 Solver 共用同一 validator 與 deterministic reason priority；可解析但違規的 draft 仍可由使用者明確確認，覆寫原方案供後續修正；取消與 no-op 不提交。

人工 Editor 只評估 target／完整可識別的 shared draft。確認後保留 plan／batch／選用，組合標待驗證，不呼叫 `recalculate_global_solution`，不重建鄰支評分或重新搜尋。只有成功加入新計算成果與「結果驗證」按鈕執行完整結果驗證；工程修改與改勾選不自動重算。

統一驗證依目前完整 Project 幾何與唯一選用比較全部 physical Jack pairs，沿既有共同方向、5°、signed ordering 與 >=500 mm 規則；缺少中間成員不 bridge。全部未勾歷史也各自檢查目前條件，數值或必要相依未知不假定距離為零或通過。它不改排列、來源分數、搜尋權重、Top 100、beam、seed、target 偏好或材料比例政策。`TargetJackRegions` 仍不是人工 hard constraint。

下列自動搜尋條件不應成為人工方案合法性：

- DP state cap。
- Beam width。
- Candidate Top 100。
- Jack bucket quota。
- Steel order 40／20／10／2 heuristic。
- Candidate rank。

已保存的舊結果在 Project load 時不自動重新驗證；明確結果驗證或目前 Editor draft 評估才使用當前規則；載入的舊 verdict 不當作目前合法性。

### 11.2 WalerPlanEditing

人工修改 Waler segments 後會重新建立 joints，並驗證：

- Steel segments 是否可由同一 tail resolver 解析為合法 adjustment 與 `0～150 mm` Gap。
- Segment 是否位於 `1000～10000 mm`。
- Segment 是否存在於 purchasable length 集合。
- Joint 是否避開 forbidden point 300 mm。
- exact-length allocation 是否可建立。

`WalerPlanEditing` 與 automatic Solver 呼叫相同的 Algorithms evaluator，並使用同一份 resolved context 與庫存資料。庫存 Qty 不足不使方案 invalid；若 length 可購買，會顯示採購警告並將購買數量納入 score。空白 Material Spec 仍沿用既有 Usage fallback。

合法人工 Waler 方案會取得與自動 Solver 完全相同的 canonical adjustment、Gap、pieces、local score components、運算順序與數值型別。人工顯示 projector 依固定順序呈現 core 收集的全部 issues；最新 issues 與當前判定由 schema 5 current_validation 保存。舊檔讀取只保留可靠可解析的完整 actual pieces／尾塊並標 pending；統一結果驗證固定原尾塊與 Steel 順序，只回報目前 Gap／尺寸問題，不偷偷換塊。只有使用者明確人工修改配置或另算新案才重新套用原 tail resolver。

下列搜尋資訊不影響人工合法性：

- GA 是否曾產生此方案。
- GA seed。
- Population／generation。
- Repair 是否曾走到此方案。
- Candidate rank。
- Global Waler local regret。

---

雙圍令 Editor 由 `double_waler_editing` 對同批次、同 link 的兩筆歷史建立共同 draft 與 stale baseline；各支依自己的當前 inputs 呼叫原重算流程。確認原子覆寫兩筆、保留 plan／batch／選用，不增批次；可處理 invalid draft 仍可保存並標未通過，但不能繞過正式混向或不完整 group gate。取消、no-op 或伙伴 stale 都不提交。完整結果驗證只檢查原 pieces，發現舊兩支不一致時報錯，不改排或猜配。

## 12. Solver Models

| Model | Meaning | Produced By | Consumed By |
| --- | --- | --- | --- |
| `SupportConfig` | 單支 Strut 的 Support 求解設定 | `SupportInputBuilder` | Support Phase 1 |
| `SupportPlan` | 一個 ordered Support piece layout 及其合法性與分數 | `evaluate_single_support()`／Phase 1 | Phase 2、人工編輯、結果顯示 |
| `SupportOptimizationUnit` | 一支 Strut 或一個 SharedLayoutGroup 的 Application grouping | `SupportZoneInput.units` | `OptimizeSupportZone` |
| `SupportAdjacencyContract` | 由 Project geometry 衍生的 ordered units 與 consecutive pairs | `SupportInputBuilder` | `OptimizeSupportZone`、`SupportPlanEditing` |
| `SupportUnitCandidate` | 一個 Phase 2 unit 的共同 Jack facts與一或兩個 physical plans | `OptimizeSupportZone`／unit assembly | Support Phase 2 |
| `SupportZoneInput` | 一個 Zoning 的完整 Support problem | `SupportInputBuilder` | `OptimizeSupportZone` |
| `GlobalSolution` | 一個 Zoning 的全域 Support 結果 | Support Phase 2 | `ProjectResultModel`、人工編輯、顯示／匯出 |
| `WalerProblemInput` | 單根 Waler 的幾何、禁止點、材料與庫存輸入 | `WalerInputBuilder` | `OptimizeWaler`／`OptimizeWalerGlobal` |
| Local Waler candidate | 一個 Waler segmentation、allocation、score 與 diagnostics payload | `wales.evolve()`／`OptimizeWaler` | 單根結果、Global Waler Solver |
| `WalerGlobalCandidate` | 加入材料分類、rank 與 local regret 的 local candidate | `build_global_candidate()` | Global Exact DP |
| `WalerGlobalSolution` | 每根 Waler 各選一個候選的全場結果 | `solve_global_waler_candidates()` | `ProjectResultModel`、顯示／匯出 |
| `SolverDiagnostics` | Support 或 Single Waler 搜尋狀態、升級原因與品質診斷 | Optimize use cases | Presentation、結果紀錄 |
| `WalerGlobalDiagnostics` | Global DP state、merge、objective 與限制資訊 | Global Waler Solver | Presentation、結果紀錄 |

---

## 13. Search Heuristic vs Solver Preference

### Engineering Hard Constraint

不符合即不得視為合法工程方案。

專案例子：

- Support gap `0～150 mm`。
- Support joint 避開端部、Column、Beam。
- 幾何相鄰units的全部physical Jack Cartesian投影間距至少500mm，不分區域。
- 同一Zoning physical Struts方向差`<=5°`、From→To同向；不要求重疊，shared內部長差`<=5mm`、不同unit projection不得有`<=1mm` tie。
- SharedLayoutGroup 使用相同 ordered layout。
- Waler joint clearance 至少 300 mm。
- Waler segment 屬於 `1000～10000 mm` 且可購買。
- Waler 以 Steel、零或一塊合法尾端調整塊及 `0～150 mm` Gap 精確完成 required length；短差超過 `450 mm` 無解。

### Solver Preference

在多個合法方案中影響排序或自動候選選擇，但不是人工合法性。

專案例子：

- Support gap 接近 80 mm。
- 減少 under-4000 pieces。
- 減少 joints。
- 避免 Jack 過度靠近端部。
- TargetJackRegions。
- 相鄰 Jack region consistency。
- 優先使用 Waler 現有庫存。

### Current Tuning Parameter

目前用來讓合法方案得到合理排序的數值，可依結果品質重新調整。

專案例子：

- Support under-4000 weight `8,000`。
- Support joint weight `1,200`。
- Support gap deviation weight `20`。
- Jack edge penalty `5,000`。
- Jack region difference舊權重`3,000`保留常數，現行全pair投影比較不使用它，component固定0。
- Support material ratio weight `10,000`。
- Waler purchase weight `100,000`。
- Waler stock-group weight `5,000`。

這些數值不是固定 Engineering Policy。

### Temporary Solver Heuristic

目前在模型尚未成熟時使用，未來可以被重新設計或取代。

專案例子：

- Support Short／Mid／Long target `38 / 40 / 22`。
- Waler Short／Mid／Long target `20 / 50 / 30`。

兩者都可由使用者調整，不是永久材料政策。

### Search Heuristic

只控制搜尋範圍、速度、多樣性或升級條件。

專案例子：

- Support DP 每個總長最多 60 states。
- Support Steel order 束寬 50。
- Steel order 40／20／10／2 penalties。
- 每根 Strut Top 100 candidates。
- Phase 2 束寬 100／250／500。
- Jack bucket／material style diversity quota。
- Waler GA population、generation、mutation、crossover 與 seeds。
- Waler 每根 Top 5 local candidates。

Search Heuristic 不應用來判定人工方案 invalid。

### Material-derived search discretization

由正式材料規格自然形成的有限搜尋空間，不是任意搜尋 tuning，也不是額外的工程限制。

專案例子：

- Waler 標準鋼材料長目前以 500 mm 為級距。
- 合法 standard segments 從 Waler 起點累積後，joint candidates 自然形成 500 mm grid。
- Solver 使用此 grid 建立 candidate joint positions。

工程合法性仍由 segment range、purchasable standard length 與 forbidden-point clearance 決定。

### Implementation Detail

負責讓程式結果可重現、可快取或可傳遞，但沒有直接工程語意。

專案例子：

- Cache schema／selection version。
- Candidate payload 使用 dictionary。
- Score comparison precision。
- Signature rounding。
- Diagnostics field naming。
- Fixed deterministic tie-break path。

---

## 14. Known Gap 與已確認的暫時 Solver 政策

Known Gap 表示已知 Domain 與目前實作之間仍有差異，不代表必須立即修改。已確認的暫時政策是目前刻意保留的求解行為，只有在所列外部條件成立時才重新評估。

### Gap 1 — Support inventory scoring

- Domain：庫存不足仍可採購，但 Solver 應偏好現有庫存並減少採購。
- Current：Support Solver 使用 purchasable lengths 判斷合法性，但 Inventory Qty／purchase quantity 尚未進入 score。
- Waler Solver 已具有 local inventory／purchase scoring。

### 已確認暫時政策 1 — Empty Material Spec fallback

- Product decision：Material Spec 可以留空，不因空白而拒絕求解。
- Current：Material Spec 空白時，以 Usage 下料長及每種 99 根近似無限庫存；有提供 Material Spec 與 Inventory Qty 時，沿用使用者目前輸入值與既有評估流程。
- Classification：Implementation Fallback，不是工程規則。未來接上可靠庫存更新系統時再重新評估。

### 已確認暫時政策 2 — Material ratio targets

- Current：Support 預設使用 `38 / 40 / 22`，Waler 預設使用 `20 / 50 / 30`；兩者各自由使用者調整，不共用 target。
- Classification：Temporary Solver Heuristic。
- Ratio 只影響 scoring 與結果排序，不決定工程合法性；未來可由成熟的庫存／採購模型取代。

### Resolved — Manual Support Shim placement validation（原 Gap 4）

- Domain：零塊或一塊非零 Shim、RC／Steel placement 與 RC terminal Shim／第一段 Steel 唯一例外均為正式 hard constraint。
- Automatic Solver：候選生成與完整 evaluation 使用相同 Waler normalization／Shim legality contract。
- Manual Editing：`SupportPlanEditing` 消費 `evaluate_single_support()` 的共用 verdict；可解析的違規排列保存為 invalid。
- Diagnostics：Jack／Shim count gate 只控制 reason；既有 scoring、penalty、score breakdown 與 candidate ordering 不變。
- Compatibility：舊結果 load 時不重驗，下次重算才套用新規則。

---

## 15. Out of Scope

本文件不展開：

- Tkinter layout、Dialog 與按鈕操作。
- Project save／load 與 persistence schema。
- DXF recognition、ReviewItem 或 coordinate workflow。
- Application／Infrastructure dependency details。
- 完整 Domain rule 的由來與工程論證。
- 未經確認的 Solver roadmap。
- 每個 Python function 的逐行行為。

需要調整 Engineering Hard Constraint 時，應先更新 Domain 規格。

需要調整 score weight、beam width、candidate count、GA stage 或 random seed 時，應視為 Solver policy change，先確認需求、測試與結果影響。

## 單支支撐重算

`OptimizeSingleSupport` 使用原 Phase 1、相同 cache key／seed／權重／材料多樣性及 RequiredJoints own-context，每支最多保留 100 個候選。保留後剔除自身不合法方案，雙路再取兩 lane 完整 ordered signature 交集，最後篩除不符合已勾鄰支全部投影配對的方案。不將外部 spacing 注入 DP／beam，不擴搜補足五名，不執行 Phase 2。

合法方案按所選 physical lane 的原單支 score、完整 ordered signature 排序並去重，最多輸出五名；同材料但順序不同可分別保留。零至四名照實呈現，原布局可入選，原布局採用為 no-op。Numeric unresolved 中止整輪，取消／錯誤／未採用不寫入正式 cache。僅 changed Apply 採用原 local pool staged cache，不 cache 本輪 spacing 篩後前五名。

完整分區 Apply 後只重算衍生工程摘要，不搜尋或改排其他支撐；部分成果保留 applicability 失效。既有整組搜尋穩定／最優判定失效，局部報告不保存。

## 設計清冊與 Solver 輸入

有效 v1 的 `SupportInputBuilder`／Project 準備報告以同一 resolver 取得分區、型式與材料；未分區、未選型式只阻擋依賴該支撐／分區的操作，已選型式但材料空白仍沿原料長備援，非空無料長沿原 gate。其他區未準備不擋本區或 Waler。legacy 使用原自由 Zoning／逐支材料，不新增型式 gate。

型式只影響材料投影，不將分區或型式當成千斤頂位置，也不新增跨區相鄰比較或高程限制。方向 5°、排序 1 mm、Jack 投影間距 500 mm、seed、權重、候選數、beam、Phase 1／2 與 cache key／clone 語意維持。來源寬度／設計寬度差異 >1 mm 只屬 UI 提醒，不能進入 Solver verdict。

v1 設定換料的保存成果處理由 Application 呼叫既有 layout validator 取得材料 issues，保留其他既有問題與原排列／評分／時間，不呼叫 evaluator／搜尋。失效的分區整體評估、diagnostics 與保存分數不代表已對新材料完成計算；材料問題修復也不復活舊最佳化宣稱。這個窄例外不適用 legacy 換料或同次幾何／Jack／共同布局變動。
