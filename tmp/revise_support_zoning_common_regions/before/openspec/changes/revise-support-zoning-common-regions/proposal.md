# 手動支撐分組與共同柱列區域

## 閱讀導航

- **P0 現在必讀（3 項）**：本文件「快速摘要／現況與目標」；「已確認規則／本輪白箱修正」；「前置 change 與 In Scope／Out of Scope」。先跳過投影公式、快取與旁路細節。
- **P1 實作前閱讀**：`design.md` D0.4 的必要接點完成基線及 D1～D4；`specs/support-adjacency/spec.md` 的匯入、群組幾何及 spacing Requirements；`specs/support-common-regions/spec.md` 的唯一對應、嚴格目標與「必要接點與共同區域必須維持獨立契約」；`specs/support-jack-configuration/spec.md` 的 local／common 比較邊界。依 `tasks.md` 的 group 閱讀表實作。
- **P2 需要時再讀**：人工／診斷讀 design D5；持久化讀 D6；共用排列雙路支撐讀 D4。前置 `add-independent-support-jacks` 的數量、區域 multiset、人工與 schema 4 契約須在實作前完成核對。
- **可先跳過**：Waler Solver、DXF member／contact-face 辨識、材料與斷面自動設計；它們不屬於本次分組功能。

## 快速摘要

- `Zoning` 是使用者依設計圖、材料及斷面設計指定的支撐求解群組；移除 DXF 自動分組，新匯入支撐的分區留白，既有分組保留。
- 同組允許長短不同、兩端錯開；求解前確認平行、From→To 同向、可建立橫向順序，且**所有支撐有共同縱向重疊區段**。
- 中間柱與 Jack 正交投影到共同支撐方向。局部「第幾區」仍供輸入／存檔，跨支撐使用現場柱列定義的共同區域，不能直接比較局部編號或距各自起點的距離。
- 自動求解前嚴格驗證目標共同區域：Jack 數量最多的支撐須具有相同目標 multiset；少 Jack 的支撐可只參與其中部分區域。無法唯一對應就回報、不猜區。
- **共同重疊不裁切 Jack 可配置區域**；同區相鄰 Jack 的共同縱向差仍須 `>= 500 mm`。前置已完成；本輪已確認精密數值原則與shared各lane現場柱列來源，原marker／U1政策保留。本輪只修規劃文件。
- **雙路採已確認 B 方案**：仍共用一套布局、作為一個求解單位；各 lane 的每個實體 Jack 依實際位置分別對外比較，不以平均位置／單一代表區域取代。兩 lane 分屬不同共同區域本身不是拒絕原因。

## 現況與目標

名詞：局部 station 是從該支撐 From 起點量測的距離；共同 station 是其現場位置在整組共同方向的投影；共同柱列區域是相鄰正交柱列切分的區間；目標 multiset 是排序後保留重複個數的區域清單。`SharedLayoutGroup` 代表兩條共用排列的實體支撐，與單支內雙 Jack 不同。

| 面向 | Before：現行／前置 change 完成後基線 | After：本 change |
|---|---|---|
| 匯入分區 | 完成 Review 時依幾何、Waler chains 自動產生 DXF-Zn | 不辨識 Zoning；新 rows 留白，使用者依設計圖填寫 |
| 群組長度 | 任兩支長度差不得超過 5 mm | 一般支撐解除等長要求；整組必須有正長共同重疊 |
| Jack 距離 | 各自 From 起點的 local station 差 | 現場 Jack 投影至共同方向後的 station 差 |
| 區域身份 | 同向輸入的 local region_id | 正交柱列所界定的共同區域；局部編號可不同 |
| 自動目標 | 各支局部目標獨立篩選 | 先驗證唯一共同對應及整組嚴格一致性，再沿用各支局部篩選 |
| 混合數量 | 前置 change 支援 1／2 Jack | 保留；較少 Jack 可只參與部分共同目標 |
| 同為 schema 4 的成果 | 通過現行結構檢查仍無法由版本號辨識距離規則；RequiredJoints 缺欄另依既有契約拒絕 | 以既有 diagnostics 內的比較語意標記區分；無／未知標記不宣稱已按共同規則評估 |
| 必要接點 | 已完成三槽局部整數位置、同局部區域側別及逐 lane 受限制搜尋 | 完整保留；共同柱列／區域不取代必要接點的局部判斷 |

## 主要流程

1. 完成 DXF Review → 新支撐 `Zoning` 留白；Append 不改原 rows。
2. 使用者依設計圖填寫分組與各支局部 Jack 目標。
3. 選擇 Zoning → 先驗證幾何、建立共同方向／重疊／柱列區域。
4. 自動求解前驗證目標唯一對應與嚴格一致性；失敗顯示支撐、局部目標及衝突共同區域，不執行 Phase 1／cache／Phase 2。
5. 保留必要接點預檢在 cache／Phase 1／Phase 2 前停止已證明衝突；各支依自身長度與完整工程條件（含必要接點）產生候選 → 換算所有 Jack → 只對既有 consecutive unit pairs 的同共同區域 Jack 檢查 500 mm。
6. 新計算、人工整組重算的 comparison 結果與語意標記同次提交；舊成果只讀分類，不在 Open／Save／Save As／no-op 中重新判合法或補新標記。

## 不變事項

材料／斷面由使用者決定；不新增自動材料分類。沿用平行 `<= 5°`、transverse tie `<= 1 mm` 拒絕、前置 change 的同向 gate、Jack 數量／尺寸／分離、Shim、Gap、Column／Beam 避讓、搜尋容量／階段／seed、材料比例及現有 transaction。雙路辨識、兩 lane 共用排列及逐 lane 材料計數不變；其原有內部同形條件不因一般 Zoning 放寬而解除。繼承前置 change 的跨區不比較、region penalty 為 0、無適用距離為 None 契約。

**人工成果權限**：已確認保存的人工 layout、placements 與保存工程判定，不被 automatic target mapping、候選生成／cache hit、唯讀分析、Load／Save／Save As、export 或背景計算自行覆寫。只有使用者明確發起、通過既有 guard 且完整提交的新操作才取代成果；使用者正式修改 input 時，既有 invalidation 流程仍生效。人工不套自動目標 gate，可解析且可完整評估的 engineering-invalid layout 仍可依既有確認流程保存；缺幾何／來源、既有 shared local invariant 失敗或數值無法判定，仍拒絕不完整 staging。no-op／cancel／stale 不升級 metadata／marker。

**必要接點基線不變**：`add-required-support-joints` 已完成 apply。必要位置仍是各支 From 起算的整數 mm 材料交界，側別使用正式 effective piles 的局部區域；不吸附共同柱列、不用 1 mm matching 或投影 1e-9 觸發帶判定接點。雙路保留各自三槽，最多六個位置限制共用排列，逐 lane 保留 Gap／側別／issues。快取、預檢、失敗不採用部分成果及人工 own／partner 過期檢查一併保留，不將不同 RequiredJoints 新增為 shared 設定不一致。

## Why

支撐群組取決於設計圖及工程設計，幾何相似不足以代替分組決策。長短與端點錯開時，直接比較局部 station／區域編號會錯認 Jack 位置與區域，必須在手動群組上建立共同現場基準。

## What Changes

- **BREAKING（行為，非新增檔案版本）**：移除 DXF initial Zoning 建議及 `"DXF"` fallback；新匯入支撐需由使用者指定分區才能參與該分區求解。
- 解除一般 Zoning 的 5 mm 長度差限制，新增全組共同重疊及共同柱列區域。
- 嚴格檢查自動目標唯一對應與全組 multiset／subset；局部長支撐可使用共同重疊外、但仍在其正確目標柱列區域內的 Jack 位置。
- 替換跨 unit 比較的 station／region 解讀；自動／人工／shared／summary／diagnostics 共用 Domain 投影及區域模型，不提高搜尋上限。
- 在既有 `search_diagnostics` 中保存成果比較語意，區分舊 local-spacing／來源不明快照與新共同區域快照；不新增 Project schema 欄位、版本或局部資料 migration。
- 保留舊成果顯示與匯出，逐成果附來源限定；匯出不自動重算、不補新標記，也不把歷史判定當成新共同規則已驗證。

## 已確認規則

| 規則 | 分類／來源 |
|---|---|
| 分組由使用者依設計圖決定，DXF 不自動辨識 | 使用者確認；Product／workflow contract |
| 支撐可長短不同、端點錯開；整組必須共同重疊 | 使用者確認；Engineering 求解前置條件 |
| Jack 不必位於共同重疊，仍依各支局部目標配置 | 使用者確認；不得額外新增位置限制 |
| 跨支撐使用正交後共同位置與實體柱列區域 | 使用者確認；Engineering comparison contract |
| 目標無法唯一對應時拒絕自動求解 | 本次提案追問已確認；Engineering 求解前置條件 |
| 最大 Jack 數量者目標 multiset 相同，其餘為 sub-multiset；全單 Jack 須同區 | 本次提案追問已確認；自動求解設定契約；不新增永久 Jack 身份 |
| 500 mm 含等號，僅 geometry-adjacent 同區 pairs 比較 | 使用者確認並繼承前置 change；Engineering Hard Constraint |
| 雙路仍共用布局與一個 unit，但各 lane 實際 Jack 分別對外比較；跨共同區域本身不拒絕 | 2026-10-16 使用者明確選擇 B；取代本 change 原平均代表 Jack 方案，不改 DXF 辨識 |
| 舊成果可顯示及匯出，必須標示共同規則未重算 | 2026-10-14 使用者選擇 1；Product 呈現／匯出契約，U1 已關閉 |

## 本輪白箱修正（2026-10-14）

「舊 schema 4 result 如何辨識」是成立的缺口。`schema_version` 只分類結構版本；前置正式契約允許 schema 4 結構完整、但版本 label 缺少或較舊的檔案載入，並規定 Load 不重算 valid／reason／score。不能用 schema label、Jack 數量、placements、時間、policy_id 或 adjacency diagnostics 猜測比較語意。

本提案採獨立比較語意標記；只有本次共同比較完整完成並隨結果提交時才產生新標記。舊／未知成果保留其原布局、valid、分數、最小距離及 diagnostics，另顯示「共同規則尚未重新評估」，不以原 `valid=True` 當成新規則已驗證。這是成果來源與 lifecycle 契約，具體 namespace／正規化防護見 design D6。

**U1 已確認（2026-10-14，使用者選擇 1）**：保留舊成果顯示與附來源標示匯出，不要求先重算，也不新增確認流程。舊／未知成果標示「舊語意／來源未確認；共同規則未重算」，原 valid／reason／分數／最小距離仍屬歷史判定；不得據此宣稱新共同規則已驗證。來源標示逐成果提供給 UI、Excel 與 DXF，具體呈現見 design D6.4。

**現行載入邊界（2026-10-17）**：U1 適用於通過當前完整結構檢查的歷史成果，不是舊 input 格式 migration。必要接點 apply 後，schema 4 row 必須已有完整 `RequiredJoints`；缺欄檔案仍拒絕，不能因 legacy marker 分類補上三空槽或放行。未共同重算的歷史 fixture 應從必要接點完成、共同區域尚未實作的 producer 取得；不改寫較早封存成果假冒原始歷史快照。

**本輪核心收斂**：意見成立。現有1e-9只用於特定幾何／placement predicates，不是共同投影comparator；使用者已確認借用此精度作精密重算觸發，不減免500 mm或正長門檻。柱列1 mm matching與局部整數去重不是同一演算法，finite boundary依source identity正式對齊canonical plane，不能移動actual Jack。Shared已確認採各lane來源的現場柱列；local merged piles不改，空區／boundary一對多拒絕自動target。各lane物理coverage、同station代表曲線有效範圍與Solver rounded長度分開，正常候選仍逐支驗證；不為人工超長特例新增range hard constraint，保留既有invalid保存與明示仿射comparison。Raw diagnostics避開typed normalization回存；typed view區分歷史未評估／saved無適用pair／本次無法評估。Excel／DXF來源標示沿既有輸出及原子驗證機制延伸，不改工程正規化、材料統計或警示計數。函式、欄位及僅讀test source證據見design白箱表；詳細方案見D2.1／D3／D4／D6.3～D6.4b。

## 前置 change 與 In Scope／Out of Scope

**2026-10-16 規劃補漏**：已補入 `support-adjacency` 的兩個完整 MODIFIED requirements：「同一 Zoning 的 From→To 必須同向才可求解」與「沒有適用同區距離必須以單一缺值契約表示」，保留原有全部 scenarios。方向 gate 不再夾帶一般5 mm長差限制；距離適用性／minimum 改用 actual common region／共同 station，保留 None、歷史未評估與數值不可判定的差別。這是既定規則的 delta 補齊，不新增產品或工程決策；sync 時須以明示 delta 更新，不能只靠本提案敘述宣告取代舊主規格。

**2026-10-16 B 方案與契約收斂**：Shared 逐 lane 完成 target mapping，驗證 shared 目標一致後只以一個 unit 參與嚴格目標檢查；actual placements 在候選生成後逐 lane 投影。每個 external boundary 僅建立一次，內含兩側全部 physical Jack 的同共同區域 Cartesian pairs，各 physical pair 只算一次；minimum 取全部適用實際距離。不新增 `SHARED_JACK_COMMON_REGION_INCONSISTENT` gate，不以同區合併或平均值作 fallback。柱列 chained ambiguity 使整個當次 Zoning 評估不可完成；Decimal 顯示穩定不是認證。exact marker 的 saved status 另核對完整 comparison evidence，缺失／矛盾顯示「保存評估證據不足或矛盾」，保留 raw 快照及 U1 匯出權限。

**跨 capability delta 已補齊（2026-10-17）**：使用者已明確同意新增第六份規劃文件 `specs/support-jack-configuration/spec.md`。此 delta 完整修改「自動配置逐支符合目標而人工配置使用實際區域」「目標區域 multiset 不建立永久 Jack identity」，保留原有7個scenarios，補入5個共同比較／B／automatic gate／身份案例，明確替換跨 unit local-region 比較與禁止共同映射的舊文字。local 設定／保存、方向 gate、人工豁免與原工程規則不變；主規格尚未同步且本輪未修改。design D0.2 的缺件與檔案範圍問題已關閉，需核對三份delta模擬merge及strict planning結果後判斷規劃就緒。

**硬性實作依賴已滿足（2026-10-14）**：`add-independent-support-jacks` 已完成實作驗證、同步五份主規格並封存；證據見 `../archive/2026-10-14-add-independent-support-jacks/tasks.md` 的「完成驗證摘要／封存紀錄」。前置已實作 `JackCount`／`TargetJackRegions`／完整 placements／schema 4，保留 local station 並未新增共同 mapping。本提案是其後續、有明確 scope 的規則變更，不回寫或混合修改前置 artifacts。實作開始時仍須核對當下工作樹及正式契約，保留既有未提交修改。

**目前實作基線補充（2026-10-17）**：`add-required-support-joints` 已完成 29／29 tasks，既有驗證紀錄為 2017 tests 通過、1 skip，且在本次檢查期間由其他流程完成四份主規格同步與封存；見 `../archive/2026-10-17-add-required-support-joints/tasks.md`「Apply 驗證報告」「Sync／Archive 紀錄」。當下以現行 code、相關 tests、長期文件及已同步的 project-input-row-schema／support-required-joints／support-editor-result-mutation／support-shim-joint-validation 一起核對，封存 delta 供追溯。本輪只將這份已成立基線納入六份規劃文件，不修改該 change、archive 或主規格，也不執行同步／封存。具體函式、欄位及測試證據見 design D0.4。

**In Scope**：DXF 新 rows 分區留白、Main 的手動 Zoning 保留與未分組提示；一般群組幾何、共同位置／柱列區域及自動目標檢查；自動／人工／shared pair consumers 與診斷整合；schema 4 成果的比較語意辨識、無自動升級 round-trip、顯示及匯出來源標示與提交原子性；相關測試與驗證後長期文件更新。

**Out of Scope**：雙 Jack 候選生成與 schema 4 實作、改其他 active change、額外 schema／migration、材料或斷面設計、Waler Solver、DXF 雙路／member 辨識、Column identity 重建、添加不存在的 Column 避讓、強制 Jack 位於共同重疊、解除 From→To 同向 gate、三個以上 Jack、搜尋調參或不相關重構。

## Capabilities

### New Capabilities

- `support-common-regions`：共同 longitudinal frame、正交柱列、局部區域唯一對應、嚴格共同目標、局部 metadata 分離及成果比較語意辨識；不取代前置 change 的單支 Jack 設定／生成 capability。

### Modified Capabilities

- `support-adjacency`：移除初始自動 Zoning、改匯入預設、放寬一般長度限制並驗證共同重疊，將 spacing／人工／diagnostics 改為共同位置與區域；歷史值不得冒充新 minimum／合法性。
- `support-jack-configuration`：以兩項完整MODIFIED requirements將跨unit local-region敘述替換為共同actual comparison，local目標／placements／身份與人工保存契約不變；對應delta已補入本change。

## Impact

- Domain：`support_adjacency.py` 的幾何驗證；新增小型 pure common-region helper，統一投影、柱列及映射真相。
- Application：`project_service.py`、`solver_input_builder.py`、`optimize_support_zone.py`、`plan_editing.py`、`project_results.py`；Presentation 顯示未分組、局部／共同對應及成果語意來源。DXF：`models.py`、`initial_zoning.py` 的 production 分組入口退出。
- Algorithms：`support.py` 的 plural unit facts／pair evaluator 消費共同 comparison facts；local Phase 1、local placements、score components 不因 mapping 被改寫。
- Persistence：沿用前置 schema 4 的既有 diagnostics 容器；不存權威共同區域表。Load 只辨識來源，不重判舊成果；Save／Save As 不新增 common 標記。Application 提供唯讀來源投影給 Excel／DXF；匯出附標示且不改成果或 Project schema。
- 沿用 Architecture；驗證後更新 Domain／Solver／Workflow 的真相，Architecture 只補確實改變的 owner 描述。
- **決策狀態**：原分組需求、marker、U1、數值原則、S1現場column來源及雙路B已確認，沒有需重訂的工程誤差值；S2新增人工range拒絕維持撤除。D0.2缺件已關閉；本次補入D0.4必要接點完成且已同步封存的基線及介接規則，更新後完整文件／模擬merge／strict planning檢查通過，三份delta共173個scenarios、50個實作checkbox未勾選。無待決工程／產品或檔案範圍選項，READY FOR APPLY僅表示規劃就緒。本輪只修本change六份planning artifacts，不修改程式／tests／主規格／前置或archive／schema／assets，不執行apply／implementation verification／sync／archive。
