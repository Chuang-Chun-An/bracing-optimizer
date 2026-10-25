# 獨立多 Jack 技術設計

## 閱讀導航

- **P0 現在必讀**：D1「數量與目標的單一設定來源」、D2「完整 local placements、evaluation facts、issues 與 primary reason」、D4「同向前置條件、local 同區比較與 None contract」。三項決定資料與工程語意。
- **P1 實作前閱讀**：候選工作讀 D3／D5；人工／畫面工作讀 D6；存檔／素材工作讀 D7；開始 task group 時對照 `tasks.md` 的閱讀表。
- **P2 需要時再讀**：Architecture Alignment、風險與取捨、交付與回復策略。現有 Waler optimization、DXF recognition internals 可先跳過。

## 方案摘要

**狀態：ARCHIVED（2026-10-14；五份 delta 已同步至主規格）。** 使用者已授權 apply，U1 與 A 已確認；不新增共同 longitudinal 座標／區域 mapping。實作與最終回歸已完成，證據及skip／限制見 `tasks.md`「完成驗證摘要」，同步／封存核對見「封存紀錄」。

正式 Strut row 使用 `JackCount` 與 `TargetJackRegions`；Algorithms 從實際 ordered pieces 計算每個 Jack 的 piece index、center station 與 actual region。Phase 1 依數量及完整目標篩選，Phase 2 延用既有 geometry adjacency boundaries，只建立 actual region 相同的 Jack comparisons。人工編輯與所有旁路共用此投影與比較。schema 4 只保存／載入新結構，不修補舊專案。

```text
Project JackCount + TargetJackRegions
  --> typed Strut --> zoning geometry + From→To 同向 gate --> SupportConfig
  --> DP + Steel orders + separated Jack layouts
  --> evaluate pieces --> complete JackPlacement facts
  --> target filter --> retained candidates --> shared unit facts
  --> geometry boundary --> same actual region comparisons
  --> staged GlobalSolution --> result / editor / export / schema 4
```

`JackPlacement` 是一個實體 Jack 的衍生位置 record；`boundary` 是既有幾何相鄰的兩個 optimization units，`comparison` 是 boundary 中兩支實際區域相同的 Jack。目標區域只控制自動搜尋，不控制人工合法性。

## 決策對照

| Decision | 對應 spec Requirement | Task group |
|---|---|---|
| D1 明確數量與區域陣列 | `support-jack-configuration`「支撐必須有明確的千斤頂數量及目標區域」；Project row delta | 1、5 |
| D2 local facts／issues／primary reason與tolerance | 「完整成果必須保留每支千斤頂的位置」；shared external fact delta | 2、4、6 |
| D3 DP／分離／候選多樣性 | 「兩支千斤頂之間至少隔一段合法鋼材」「候選及快取必須涵蓋全部千斤頂」；Shim／priority delta | 2、3 |
| D4 同向 gate／local 同區比較／None／shared | adjacency 的方向前置條件、spacing、shared、minimum distance、diagnostics Requirements | 1、4、5 |
| D5 評分與 signatures | 「多千斤頂評分必須延用既有構件計算」；adjacency region consistency | 2、3、4 |
| D6 共用人工／顯示／輸出 | 「人工編輯與輸出必須呈現全部千斤頂」；manual adjacency | 5、6 |
| D7 schema 4 不做 migration | 兩份 Project deltas；成果 round-trip | 1、6、7 |

## 背景（Context）

動機及使用者決策見 `proposal.md`。以下背景、白箱與行號是實作前基準，不是實作後 current code 的描述；目前狀態見 `tasks.md`。實作前已查證的限制：

- `support.SupportConfig` 只有單值 target，`SupportPlan`／`SupportUnitCandidate` 保存 scalar center／region；`get_jack_center()` 第一個 Jack 即回傳。
- `generate_length_combinations_dp()` 固定扣 `JACK_LENGTH`，prescore 固定加一個 piece；`generate_waler_rule_layouts()` 插入一支。多樣性 buckets、候選 diagnostics 及 `solver_search.support_solution_signature()` 仍用 scalar。
- `validate_support_layout()`／legacy scoring legality 使用 `jack_count == 1`；Shim placement helper 在非唯一 Jack 時跳過檢查。改 count gate 而不改此 helper 會漏檢。
- `evaluate_support_unit_pair()` 同時使用 scalar distance 及跨區 difference；`plan_editing.py` 的 production／legacy adapter、neighbor summaries 也消費這些值。
- `ProjectResultModel` 的 Support serializer 保留單值位置；Project persistence 以 `TABLE_COLUMNS` 嚴格驗證欄位，現行版本為 3。
- DXF exporter、preview 及材料用量主要逐 pieces 處理，已有 plural 基礎，但摘要／分析 scalar 仍須更新。
- workspace 有其他未提交變更；本 change 實作時須保留它們、以當時工作樹為準，不整包回復或改寫。

## 白箱結果與證據

| 項目 | 已查證事實與具體來源 | 對本提案的影響 |
|---|---|---|
| local center | `support.py:get_jack_center`（1515）累加 pieces；第一支 Jack 即回傳。center 沿各 Strut From→To | 新 helper 必須完整投影；不能宣稱目前已用共同 station |
| common direction | `domain/support_adjacency.py:build_axis_fact`（91）正規化無向 direction，但保留原 axis；`solver_input_builder.py:SupportAdjacencyContract`（114）只有方向、units、pairs，unit 無 station transform | common direction／橫向順序一致不代表 longitudinal frame 一致 |
| ordinary reversal | `SupportInputBuilder._build_adjacency_contract`（351）只把 midpoint 投到 row direction；configs 保留 local piles／target；`evaluate_support_unit_pair`（3069）直接比較 scalar centers | 使用者已選混合方向拒絕；既有 reversal tests 只證明 pair set／無向 directions 不變，未證明 spacing 不變 |
| shared reversal | `dxf_import.models.Strut.to_project_row(reverse=True)`（434）反轉 endpoints、Waler identities 及 L−station；`DXFImportResult.to_project_rows`（1384）只對 accepted shared group 對齊，canonical 由該 group 首個 member 決定 | group 內對齊不保證與外部普通 Strut 一致，也不能把 lane order invariant 推廣至跨 unit station |
| existing tests | `test_support_adjacency_geometry.py:test_common_direction_is_independent_of_order_and_endpoint_direction`；`test_solver_input_builder.py:test_builds_geometry_order_independent_of_rows_and_endpoints`；`test_double_support.py:test_reversed_dxf_stations_are_aligned_before_builder_union`／`test_reverse_pair_keeps_local_stations_then_project_rows_align_them` | 正規化的範圍有證據；沒有全區 normalized center／region fact 可直接重用 |
| validation | `SupportLayoutValidation`（63）已有 issues／reason_issues／gap／forbidden counts；validator（1692）完整建 issue tuple 後才投影 reason；SupportPlan 未保留該 tuple，人工前置回饋只取 reason_issues[0] | 沿用 typed issue source，擴充正式 result／diagnostic 傳遞；不新增第二套 validator |
| count-invalid | `test_plan_editing.py:test_support_editing_applies_invalid_engineering_layout_for_review`（789）保存沒有 Jack 的 pieces；editor 主規格明確可確認 engineering-invalid | placements.count 必須等於實際 Jack pieces；不要求等於 input JackCount 才能 load |
| saved sources | `project_results.py:serialize_support_plan`（107）保存 pieces／pile_centers／waler_centers／shared group，loader 保留 verdict；builder（454～553）ordinary 將 Column stations round 成整數，shared 合併並以 `SUPPORT_STATION_DEDUP_TOLERANCE_MM=1.0` 去重 | ordinary／shared 的 projection 驗證來源可明確取得；不依 stored region 修補資料 |
| numeric／None | shared assembly（817）已有 `math.isclose(rel_tol=0, abs_tol=1e-9)`；中心由整數累加得整數或半整數。result serializer（179）及 loader（230）已保留 min_jack_distance None／JSON null | 以具名 1e-9 mm 驗證儲存 projection；不是 500 mm 工程門檻 tolerance。仍需修舊 formatter 的無共同區域 fallback |
| existing diagnostics | base `support-adjacency/spec.md`（424～443）已要求 angle>5°、length>5 mm、projection<=1 mm、Phase2未執行及 shared invariant；Excel／DXF 以 committed legality 匯出；Excel 無 Jack 距離欄 | 只保留回歸，無新增 severity／文案或輸出距離欄位 |

已做無檔案修改的最小重現：兩支長10000 mm、方向相反，common_direction 都為 (1,0)，local centers 2300／7700 在相同縱向位置，現有 pair evaluator 得到5400；兩柱3000／7000時 local regions為1／3。另以零Jack、gap違規、不可購買Steel輸入驗證，完整issues包含count／gap／Steel，primary reason僅count。這是現有行為重現，並非完整 regression 或 implementation verification。base `support-jack` capability 不存在；`support-jack-configuration` 是本 change 的新增規格。

## 設計目標與非目標（Goals / Non-Goals）

目標是消除會漏掉第二支 Jack 的正式資料與計算路徑，且用同一純比較 outcome 供搜尋、fallback、人工與診斷使用。沿用現有元件的責任，不為 count 1／2 建立大型策略框架。

不建立 Jack 的全域永久 ID、不把兩個 Jack 轉成兩個 Struts、不重新推論跨支撐柱 identity；不改搜尋上限或追求完備性。生產排序仍是 geometry consecutive units，不建立「某區沒有 Jack 就跨過該支撐」的新 adjacency。

## 決策（Decisions）

### D1：數量與目標的單一設定來源

`TABLE_SPECS['struts']` 的 canonical 欄位新增 `JackCount`、`TargetJackRegions` 並移除 `TargetJackRegion`。持久化範例：`JackCount: 2, TargetJackRegions: [2, 4]`。Domain `Strut`、Solver `SupportConfig` 使用 typed `jack_count: int`、`target_jack_regions: tuple[int, ...]`；Application mapper 負責 row→typed boundary。

數量僅 1／2；區域陣列長度必須相等，元素為排除 bool 的正整數。排序後的非遞減區域序列是 canonical representation，只指定區域 multiplicity，不表示永久 Jack identity；目前未新增「目標不可重複」工程限制，重複區域以 multiset multiplicity 處理，不用 set 遺失數量。region index 沿用各 Strut 的中間柱站位及 shared merged piles；D4 同向 gate 通過後，相等的 local region_id 代表本工程契約的同區比較，不新增跨 Strut 的物理柱 identity 配對，也不宣稱已推導共同世界座標。

UI 使用「目標區域 1／2」，欄位只表示 canonical multiset 的輸入槽位。

Main 以數量選單及目標區域輸入組成一個設定 draft，完整驗證後一次採用 count＋regions；不可單獨先提交 count 2 與只有一個目標的 row。使用者輸入 `[4, 2]` 可在完整 draft 驗證後由 Application 正規化為 `[2, 4]`，persisted load 則要求 canonical 資料，不排序修復。切到兩支需使用者填第二個目標；切回一支由完整設定提交，失敗／取消保留舊資料。有效變更沿既有 input invalidation 清除 results／cache；no-op 不改 dirty。

manual／DXF 新 row 預設 `1, [2]`。`dxf_import.models` 只改 Project row projection；CAD add 的 LSP payload 與 mapper 同步新 contract。CAD geometry update 不重設已存在的 count／targets。DXF Review 的 serialization version 不因 Project schema 提升而改變。

有限區域不存在（例如無柱仍預設 target 2）不使 row 欄位格式不合法；保存仍可成立，但 OptimizeSupportZone 在自動求解入口清楚回報不可達目標、保留既有成果，不靜默換區。這項 gate 不放在自動／人工共用的 build_one／build_zone 路徑，避免人工跨目標區域或不可達目標時被無關 filter 阻擋。shared group 同設定是 solver-input gate，沿既有 group validation 路徑處理。

拒絕方案：只在 Solver dialog 留 runtime 設定會使重開專案和人工重算失去條件；從第二欄空白推測數量會讓 count 不明確；同時保存 scalar target 與 plural target 會形成兩份 truth。

### D2：完整 local placements、evaluation facts、issues 與 primary reason

沿用既有 typed `SupportLayoutValidation`／`SupportValidationIssue`，增加小型 immutable `JackPlacement(piece_index, center, region_id)`。piece_index 是 ordered pieces 的0-based index。center由local From→To累積長度計算，region由同frame的effective piles套用既有公式。placements按local center嚴格遞增，index無缺漏／重複；正長pieces使center不會相等，equal center屬projection矛盾，不能用JSON collection order解決。跨unit comparisons 在 D4 同向 gate 通過後直接引用 local placements，不建立另一套 normalized station／region truth。

一次evaluation保存三層資料：

1. **Evaluation facts**：完整placements、joints、gap、forbidden／legacy scoring counts、Steel lengths／short count、Jack-edge／其他score inputs及check-statuses。所有安全可執行檢查繼續；前置count不符而無法適用的Shim placement、實際不是兩支Jack的separation等標`not_evaluable`；沒有Shim的placement標`not_applicable`。parse／非正長piece仍拒絕，不虛構pass／fail。
2. **Structured issues**：延用`issues`，穩定順序為count、Jack size、Shim count、Shim size、Shim placement、separation、gap、forbidden joint、Steel length。安全可判定的問題全保留；同kind多筆issue按length／piece_index排序，boundary hits按index排序。只在既有issue型別補必要facts（expected／actual_count、piece_index、length、joint station／zone），不另造第二套issue source。not-evaluable不生成猜測issue。
3. **Primary reason**：延用`reason_issues`及`reason`，早期gate只壓制顯示；詳細資訊讀完整issues／statuses，不反向拆reason字串推論違規，不在formatter重作工程判斷。

SupportPlan傳遞完整validation；人工前置回饋仍可讀第一個reason issue，Solver／manual／diagnostics讀同一集合。runtime facts保留原score inputs／breakdown與legacy scoring分離，不因新增資料型別改分數。schema4保存`validation_issues: [{code,message,facts}, ...]`與`not_evaluable_checks: [check_code,...]`，維持原valid／reason／score／breakdown，沒有另一個persisted verdict。不保存重複score inputs；load直接恢復既存issues及not-evaluable資訊，不假造其他check已執行，完整evaluation只在明確重算時建立。

persisted issue metadata驗證已知code、固定順序、必要facts的正確型別／index及finite數值，不重新工程evaluation去補issues或更改reason。有效及invalid布局都保存實際完整placements。

具名`SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM=1e-9`，來源是現有shared invariant的`abs_tol=1e-9, rel_tol=0`。以`abs(stored-projected)<=1e-9 mm`檢查projection，等號接受；不是500 mm工程門檻容差，不重用DXF0.1 mm或geometry1／5 mm。整數pieces的center為可精確表示的整數／半整數，正常JSON round-trip無需放寬。

拒絕方案：只保留primary reason會丟完整issue；新的通用diagnostic framework不必要；代表中心、平行centers／regions或讓exporter獨自計第二支會產生不一致truth。

### D3：完整生成分離雙 Jack，維持原搜尋容量

DP 扣除 `config.jack_count * JACK_LENGTH`，prescore 的 piece count 用 actual count，仍用原 joint／short／gap 公式及所有 DP 上限。Steel order beam、數值 tuning 與 cancellation 不改。

對每個既有 retained Steel order：

1. 單 Jack 使用原 deterministic layout 枚舉順序，保護等價單 Jack Phase 1。
2. 雙 Jack 枚舉兩個不同 Steel insertion boundaries，boundary 之間至少一段正長、可購買 Steel；separation成立不代表這段鋼材的所有boundaries已通過禁區；兩個 Jack 皆為 600 mm，不枚舉相同 boundary 的 Jack／Jack。
3. Steel／Steel 的唯一 Shim 可在任一 Jack 前／後鄰接；RC 時唯一 Shim 仍置於相應 terminal，兩端 RC 仍有兩個 terminal alternatives。沒有 Shim 時不建立 piece。
4. 完整 validator 獨立檢查 count／size、Shim、Jack separation、全部 joints／gap／Steel；separation只表示兩支間存在合格型別／尺寸的Steel，不豁免任何接頭檢查。兩支之間只有不合法 Steel 仍 invalid；RC 例外不擴張。
5. 從local placements依center順序取出的actual region序列，須與排序後target multiset逐項相等（含重複個數），完整符合才可進入候選保留。

不因目標錯誤把人工 plan 判 invalid；target filter 的 diagnostics 與工程 issues 分開。validator 的早期 reason gates 只控制 reason，所有 legacy scoring inputs 繼續計算。Jack separation issue 放在 Shim placement 後、gap 前。

雙位置 identity／bucket key 使用全序列 `(region_id, floor(center / 100))` 的 tuple；單 Jack 延用原 bucket key 與排序。候選排序仍先看正式 score，位置 tie-break 使用全部 placements，不能只看第一支。保留原 per-combo 20、final 100、各 bucket／material style quota 數值及搜尋 policy；combo bucket 保證受容量限制，不能暗示每個組合一定有兩個代表。

cache key 納入 count、完整 targets、projection／candidate selection 語意版本；提升 runtime cache schema／selection identifier 以使舊 cache 無效，不提高 search-policy 數值或持久化 policy 版本。更新 unique-center 診斷為完整 placement combinations，並附逐 region／Jack 的邊際覆蓋；raw、合法、target matched、trimmed 仍各自記錄。

拒絕方案：先產生所有 permutations 的成本太高；只對第一支做 diversity 會讓第二支不可協調；直接增加 TopN 或束寬超出本次已確認 scope。

### D4：同向前置條件、local 同區比較與 None contract

**U1已關閉：先拒絕求解，待使用者統一 From→To。** 此為新增 Engineering 求解前置條件，而非將現有 common_direction 宣稱為 normalized station。檢查同一 Zoning 全部 physical Struts，包含每條 shared lane，與是否有共同 Jack region 無關；單一普通 Strut 自然通過，單一 shared unit 仍須檢查兩條 lane。不同 Zoning 各自檢查，不要求全專案同方向。

沿用 Domain geometry／Application input boundary：在有效非零 axes 及既有無向 angle／length 驗證成立時，取各原 axis 的有向單位向量 `(To-From)/length`，與既有 deterministic common_direction 做 dot product；全組 dot 的符號相同即同向（全正或全負均接受），符號混合即拒絕。這是判定技術方案，不新增角度門檻；既有 `<=5°`／`<=5 mm` 規則與數值容差不變，且有效近似平行 axes 不會出現 dot=0 的歧義。不能用 Waler ID 的文字排序、第一筆 row 或第一條 lane 決定應朝哪一邊。

初次／再次自動求解在 Phase1 候選生成或 cache 使用前執行同向 gate；人工 staged 全域重算、neighbor／analysis 重建 adjacency 時共用同一 gate。失敗使用既有 structured geometry issue 路徑，新增具名 `ZONING_DIRECTION_INCONSISTENT`，附 Zoning、deterministic 排序的涉及 Strut IDs、各自 From／To Waler IDs 與原 axis 方向，提示「請統一此 Zoning 支撐的 From→To 方向後再求解」，明示求解／Phase2 未執行。不產生 fallback result、不 commit draft、不改 input／results／cache／DXF／path／dirty；單獨分析不輸出猜測 spacing。既有 angle／length／tie issues 不改 severity 或文案。

系統不替使用者反轉 endpoints、Waler identities、Column／Beam stations、targets 或 pieces，也不新增方向修正 UI。Main 編輯／保存與 schema4 Open 不套用此求解 gate，仍可保留待修正的混合方向輸入；明確 input 修正仍循既有 invalidation 流程。DXF 的既有 shared 內部 canonical endpoint mapping 不改；檢查以其投影後的正式 Project axes 為準，不把來源反向辨識直接當失敗。

同向 gate 通過後，comparison origin 仍是每支支撐自己的 From 起點，actual region 仍從該方向的 local 中間柱順序定義；普通用自己的 piles、shared 用既有 merged piles。以相等 local region_id 形成同區 comparisons；不新增物理柱配對、共同原點、`L-center`／cosine 投影、縮放或二維距離。允許的小角度／長度差沿既有 local 語意，不強求各 From 在同一世界座標。全組一起反轉仍通過方向 gate，但不承諾未同步修改 local 輸入／pieces 時 spacing／region 結果不變。

沿原 consecutive boundaries，所有同區跨 unit Jack 做 Cartesian 比較，不按 ordinal 配對，不同區不比較。comparison records 含雙方 unit／local piece identity、local center／region 及真實 station 差；Phase2、manual、fallback、minimum、diagnostics 共用經 gate 的同一 adjacency／unit facts，不建立 comparison station／region mapping，也不改 physical pair set。

boundary outcome為comparisons、跨區skipped identities、`distance: float | None`、valid、region_penalty。<500失敗、=500接受；無適用comparison時valid=true、distance=None，不代表個別plan合法。global min只取適用comparisons，無任何comparison為None。禁止現有`print_global_summary`在None時以flattened centers排序補出distance。

跨層：runtime=float|None；JSON=finite非負number|null；loader保留null。UI顯示「不適用」，formatter不呼叫float(None)，score／sorting不把None當0或Infinity。structured neighbor status分`no_neighbor`、`no_common_actual_region`、`applicable_comparisons`。Excel目前無Jack-distance欄位，本change不新增該欄；既有projection若表達缺值，寫blank（None），不能0。DXF不新增虛構distance標註，只畫實際pieces／gap。

shared assembly仍用完整layout交集，全部local centers以D2 absolute tolerance一致；effective merged piles逐Jack算region。第二支mismatch回報invariant；組內spacing豁免不豁免方向gate，對外一份facts、material逐lane。測試須覆蓋全正／全負接受、混合方向拒絕、row／shared lane reorder不改判定、不同Waler同向接受、跨Zoning不同向、無共同region仍拒絕混向、既有reversed DXF member投影後同向接受、manual／neighbor／load後重算套gate及local metadata不被暗改。

拒絕方案：自動建立共同station／區域mapping會改比較起點與區域契約，使用者已選擇先拒絕；只在formatter換算會讓Solver與旁路不一致；以shared group首lane或Waler ID訂強制正向會讓row順序或名稱影響工程合法性。

### D5：評分、方案簽章與同區語意一致

單支：short／gap／joint／invalid 公式與權重維持；joint 按全部 pieces boundaries 計數，DP prescore 同樣按 count。Jack-edge component 累加每個實體 Jack 的原判斷（center `< 2500` 或 `> total_length - 2500`），每支觸發加 5000；同一 Jack 不因同時接近兩端重複加。實際恰一支的單 Jack components 與排序保持相同。2026-10-14 使用者確認 A：actual 0 時端部分數為 0，不以缺值 -1 虛構端部位置；actual 超額也計全部實體 Jack，不採舊 first-Jack score。這是 count-invalid 人工布局的明確 score 適用變更，不改 count issue／invalid verdict、其他 formulas 或 weights。已保存成果不在 load 改分，只在明確 evaluation／recalculation 套新規則。

invalid 判斷要認識 expected count 與 separation，不能保留隱藏的 `jack_count == 1` scoring gate 將合法兩支加 invalid penalty；原 RC joint legality／legacy scoring count 分離路徑維持，新增 hard separation issue 使用既有 invalid-candidate 公式。

跨 unit：不同區不比較，actual 同區差為 0，因此 `jack_region_penalty = 0`；保留名稱、summary 欄位及權重常數供既有 API projection 使用，不新增 replacement score。這是明確的 preference 適用範圍變更，可能改 global ranking，單 Jack 跨區亦會改變。材料比例、concentration／pattern tie-break 維持。

`solver_search.support_solution_signature()` 納入全部 placement identity／station／actual regions 及完整 pieces；第二個位置改變必須影響 uniqueness／stability，不提高 Beam Width 或降低 regression assertions 以維持表面穩定。

### D6：人工、顯示與輸出都消費完整 facts

SupportPlanEditing 的 count-aware validator、stage_edit、shared synchronization、recalculate_global_solution、neighbor check 及 analyze_plan 使用 D2／D4。輸入改數量仍走 Project input invalidation，result editor 不透過增加／刪除 Jack 暗改正式數量設定；count mismatch 保留 engineering-invalid 語意。

Editor 僅有 temporary draft，confirm 重新以當下完整 input staging。只改第二支屬真正變更；改回完整 pieces 為 no-op；stale、cancel 與 shared 兩 members 範圍維持。適用同區不足仍可確認保存 invalid；geometry／shared integrity gate 失敗拒絕 staging，不能混同。

Main用「目標區域 1／2」顯示multiset槽位；result／editor的「Jack 1／2」只表示目前local布局的station ordinal，不是永久材料身份，移動後可改ordinal，pieces index仍指當前ordered collection。顯示全部center／actual region及獨立的target multiset；pair details 顯示哪兩支／哪一區／距離，跨區顯示不適用。所有 None-distance formatter 需處理有鄰居但無共同區域，避免 `float(None)` 或把 None 當 0。主 preview 的 piece rendering 延用；表格／提示需更新 count／region 名稱。

material usage、Excel 及 DXF 已逐 piece 的邊界保留，新增驗證第二支符號座標／數量、四支 shared 計量、invalid-warning 與 visible-plan 唯一性。DXF 仍用兩個 600 mm symbol，不拉伸單一符號；temporary validation／atomic destination replace 保持。

### D7：schema4 projection consistency與engineering-invalid保存

input使用D1 canonical count／targets。Support result保留pieces、joints、gap、score、breakdown、valid、reason、pile_centers、waler_centers、shared group，增加D2的jack_placements／validation_issues／not_evaluable_checks，移除scalar center／region。無Support result沿用`ProjectResultModel.to_payload()->None`，合法no-result Project可load，僅在result存在時驗證下表。

| 項目 | 唯一規則 |
|---|---|
| actual count | placements數量等於實際pieces中Jack數量，包含0／超額Jack的已保存engineering-invalid布局；不因與input JackCount不同本身拒絕load或改verdict |
| piece_index | 排除bool的真整數、0<=index<len(pieces)、指向jack、無重複／無缺漏；不以相同piece內容代替index |
| order | 按pieces累加的local center嚴格遞增；wrong order／equal center拒絕，不在load排序修復 |
| center | finite number且非bool；重投影pieces，以D2 absolute1e-9 mm／rel_tol0驗證；stored center只是被驗證projection |
| ordinary source | 對應canonical input Strut.ColumnPositions按現有round-to-int規則得到effective piles；stored pile_centers是被驗證snapshot |
| shared source | 兩lane ColumnPositions沿既有shared Project local frame round／排序／用既有1.0 mm門檻去重合併；兩plan snapshots都等於此merged source；不在load新增方向轉換或全Zoning同向gate |
| region | 非bool正整數，完全等於projected local center＋已驗證effective piles的既有region分類；stored region不反向修補center／piles，center tolerance不放寬region邊界 |
| input引用／snapshot | support_id唯一指到現行Strut、shared identity／members與effective piles一致；孤立result或snapshot矛盾整筆Open拒絕，不部分丟result |
| metadata | issues／not-evaluable序列型別及穩定order合法；不重新工程判斷增刪issues |
| minimum | 有限非負float或null；null保持None，不在load重跑Phase2、改0或補距離 |

count mismatch是engineering constraint，在正式manual evaluation時產生invalid及count issue，確認保存後仍可重開。不可購買Steel、700 mm Jack、複數Shim、gap／joint違規也維持可保存invalid語意。loader只檢查structure及projection一致性，不重新計算valid／reason／score，也不僅因count mismatch拒絕Project。placements缺漏、錯誤index／center／region／order、input引用或geometry snapshot矛盾則完整Open失敗，保留目前input／results／DXF／path／dirty state；不partial-load、不scalar fallback。

Application提供小型effective-piles投影與core placement helper給persistence boundary重用；不呼叫完整Solver／完整geometry-adjacency gate去否決已保存invalid Project。無result依input schema／Domain現行規則驗證。新issue metadata直接hydrate，不由load造新issues或偷改verdict。

版本用詞是「不支援schema3資料結構／不做legacy structure migration」。missing／小於4label僅在內容本來完整符合schema4時可load，這是version-label compatibility。改標4不能修補舊結構；大於4拒絕；成功Save／SaveAs寫4，僅Open／Close不改來源檔，temp／bak／rollback維持。

規劃輪次未更新assets；已授權的apply按task6.6準備兩個tracked schema4案例並驗證可開，不從runtime project_cases取材，不提供runtime migration。

## Architecture Alignment

本方案沿用Architecture依賴方向；新增有向一致性規則由Domain geometry持有，Application input／manual boundary協調gate，Presentation只顯示正式issue，不自行比較或反轉方向。

| 層／邊界 | 本次責任 |
|---|---|
| Domain | typed Strut count／targets、純幾何有向一致性規則；不依賴 GUI／Algorithms 實作 |
| Application | canonical row／mapper／設定及 shared validation、solver input、manual staging、results owner／projection |
| Algorithms | pieces→facts、count-aware validator、DP／layouts／retention、same-region comparisons、score／signature |
| Presentation | 設定 draft、逐 Jack 顯示、啟動／採用 Application outcome；不複製 region 或 spacing rule |
| Infrastructure | schema／results structure validation、JSON／CAD／Excel／DXF adapters；不定義 core placement rule |
| DXF 子系統 | to_project_rows 的新 canonical defaults；不改 recognition、review facts 或 provenance |

`Presentation → Application → Domain / Algorithms` 維持。ProjectDataModel、ProjectResultModel 為正式 input／result owner；placements／comparisons 是短期或隨結果保存的一致投影。不新增 UI state 作為第二份工程 truth。

## 風險與取捨（Risks / Trade-offs）

- 雙 insertion 的組合約從 O(n) 增到 O(n²) → 沿用有限 Steel orders／候選容量，complete generation 保持 cancellation checkpoint；記錄 counts／elapsed time，必要調參先提決策。
- 組合 buckets 可能壓縮個別 Jack 的邊際覆蓋 → diagnostics 同時列組合與逐區覆蓋，用 constructed feasible case 驗證第二支可協調；不宣稱 Top100 完備。
- None distance 進入舊 numeric UI／fallback → 以無共同區域、混合數量、人工同區兩支的端到端測試覆蓋。
- 中間柱區域編號沿用 local／shared merged piles → 不新建物理柱對映，若實務案例需要同號不同柱的辨別，屬重新評估條件。
- global scores 因跨區 penalty 範圍改變 → 回歸區分單 Jack Phase1 保持、Phase2 刻意變更，不強求舊 global score 完全相等。
- 不相容 schema → 開啟舊檔清楚提示重建，正式素材及測試同版本更新；不使用load defaults掩蓋。
- 大量既有未提交變更 → 開始每 task group 前讀受影響 current code／diff，只修改本 change 範圍。

## 交付與回復策略（Migration Plan）

無使用者舊檔 migration。待實作完成並通過 task-group tests、final regression、boundary tests、OpenSpec implementation verification 後交付 schema4 版本及新正式案例。舊版程式不能讀新格式；若使用者選擇回用舊版，需使用自行保存的舊版 Project／重新建立舊格式，不用新版檔反向轉換。本 change 不自動刪檔或回復 workspace。

## 決策紀錄與就緒狀態

U1已依使用者「先拒絕求解，待使用者統一」關閉，採D4同向前置條件。base「The feature does not reinterpret Jack station」的禁止canonical transform保留；無向幾何對endpoint reversal不敏感也保留，但只反轉部分Project axes現在會失敗於新增有向gate。這兩層不能混稱為「反轉不影響能否求解」。

**ARCHIVED（2026-10-14；主規格已同步）**；沒有待實作者自行選定的核心工程分支。multiset、typed validation／reason分層、projection tolerance、None及local比較契約保持。使用者已授權apply，近端tests與assets驗證成立；40／40 tasks與最終驗證證據見tasks「完成驗證摘要」。strict與CLI4/4done不是implementation correctness證明。

angle／length／projection-tie／Phase2未執行診斷維持base contract；僅新增方向不一致的具體issue與修正指引，不建立新的通用framework或全面改既有文案。未來若要自動統一方向、共同世界原點、跨Strut柱identity mapping或放寬長短支撐限制，需另向使用者提案，不包含於此決策。
