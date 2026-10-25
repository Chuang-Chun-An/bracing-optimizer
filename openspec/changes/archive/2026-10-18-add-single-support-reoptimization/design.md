# 單支支撐重算技術設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1 輸入與選擇範圍、D2 候選管線、D5 局部／整區評估分離。這三項決定功能不會改到其他布局或原整組算法。
- **P1 實作前閱讀**：套用／背景工作讀 D3、D4；局部資料不持久化與既有保存相容性讀 D6。各 task group 的對應區段見 [tasks.md](tasks.md)「實作前閱讀」。
- **P2 需要時再讀**：「程式證據」「風險與取捨」「導入與回復」。Waler search、DXF recognition、全域精確選擇可先跳過。

## 方案摘要

主畫面「工程配置 → 支撐」工具列並列「單支支撐重算」與既有「支撐配置」，比照圍令的單根／全部入口。單支按鈕直接啟動新流程，Application 建立 immutable「目標＋全分區 geometry＋已勾來源＋最近鄰支」快照；僅對目標單位執行原 Phase1，最多 100 個候選後再做局部 spacing filter，取目標 score 最佳的五個唯一排列。Dialog 顯示候選及局部檢核；按套用後重驗 baseline、在目前 result model 副本替換目標，沿既有 transaction 採用新布局、automatic 來源、時間／dirty 及既有 lifecycle。局部檢核資料於套用或 session 結束後丟棄。

「unit」沿用單支或雙路共同布局的工程單位；「來源」是正式 result item identity 與 physical support ID，不是畫面列位置；「局部檢核」是 Dialog session 中作用鄰支 IDs、全部 pairs、minimum、no_neighbor／no_actual_jack_pairs，沒有持久化格式。既有完整分區 projected-spacing-v1 證據仍由原完整評估 producer 管理。

## 決策對照

| 決策 | 對應 requirement | 任務 |
| --- | --- | --- |
| D1 以正式勾選建立局部鄰接 | adjacency 三條；single「只重算指定支撐或完整雙路單位」 | 1、2 |
| D2 原 Phase1 後做 spacing／Top 5 | single「先保留一百候選再檢查已勾鄰支」「全部適用 Jack 配對都必須通過五百毫米」「按目標單支分數提供最多五個不同方案」 | 3 |
| D3 快照及背景生命週期 | single「方案必須先暫存預覽再明確套用」「套用前必須確認目前工程與鄰支快照」 | 4、5 |
| D4 staged replacement 與 no-op | single「採用只替換目標並更新衍生資訊」 | 4 |
| D5 各評估範圍分開 | single「局部檢核不得冒充完整分區最佳解」 | 4、6 |
| D6 局部資料不持久化及相容性 | single「局部檢核不保存且沿用既有成果保存契約」 | 4、6、7 |

表內 single 指 [單支規格](specs/single-support-reoptimization/spec.md)，adjacency 指 [鄰接增補](specs/support-adjacency/spec.md)。

## 背景與程式證據

動機與產品邊界見 [proposal.md](proposal.md)。本功能跨 Application、Presentation、保存與輸出，符合建立 design 的條件。

| 已讀位置 | 本輪觀察 | 設計含意 |
| --- | --- | --- |
| `algorithms/support.py` `generate_single_support_candidates()` | 已有普通／RequiredJoints 分流、score、多樣性保留及完整 pieces 去重；尚無已勾鄰支輸入 | 重用原候選，不將新 spacing 注入生成 |
| `application/optimize_support_zone.py` Phase1／shared assembly | 協調 local cache、依目前 config clone／refresh，再組 shared signature 交集 | 提取最小可共用的 local-pool 協調，不呼叫整組 Phase2 |
| `application/solver_input_builder.py` `build_one`／geometry zone | 按 Project 建立 local config，完整 geometry contract 包含 ordered units 及 frame | 幾何取完整分區，只有目標套自動搜尋 gates；鄰支用 saved actual facts |
| `domain/support_adjacency.py`、`support_common_regions.py` | 共同方向、代表位置及世界中心投影已有正式 owner | 選擇與 predicate 重用，UI 不算距離 |
| `application/plan_editing.py` `stage_edit()` | 已有 shared 同步、no-op、單支 evaluate、完整 solution 重評；完整 assembly 不適合直接吞 partial plans | 只共用純評估／staging helpers，不把自動採用偽裝成人工修改 |
| `application/project_results.py` | 正式 result items 擁有逐支 visibility、保存投影與材料來源 | 從此解析勾選並 stage 更新，不另存一份正式方案表 |
| `main.py` `_support_plan_visible()`、`_toggle_support_plan_visibility()`、`_open_support_solver()`、`_store_support_solution()` | 逐支 visibility fallback 已成立；現行 Support success 直接取代 Zoning，沒有 Apply | 新對話框須獨立暫存，不能接整區直接覆寫 callback |
| `main.py` context toolbar 建立與 `_update_context_toolbar()` | walers actions 已並列 `waler_solver`／`waler_global_solver`，struts actions 目前只有 `support_solver`「支撐配置」 | 在工程配置支撐工具列加獨立 `single_support_solver` action；新按鈕顯示需同時確認 engineering workspace 與 struts 子頁，不只依殘留 current_table |
| `application/solver_operation_registry.py` 與 Support Dialog | opaque snapshot、execution identity、cancel token 及 stale completion 防護已存在 | 新入口註冊獨立 kind，沿同一 registry／thread bridge／close policy |
| `simplify-support-projected-spacing` archive tasks | 已 apply 並封存，25/25 完成；`algorithms/support.py:3443` 的 `evaluate_support_unit_pair()` 全積呼叫 `domain/support_projection_numeric.py:293` 的 certified predicate；`application/support_comparison.py:338` 完整 producer 寫 projected-spacing-v1／evidence version 2 | 直接重用既有 pair evaluator 與完整 producer，不新增局部持久化格式 |
| `scope-engineering-result-invalidation` archive tasks、verification 及工作樹 | 已 apply 並封存於 `archive/2026-10-18-scope-engineering-result-invalidation`，34/34。`application/result_lifecycle.py` 提供 partial／origins／applicability，`engineering_result_changes.py:35` 呼叫 rename，`member_result_rename.py:121` 有正式轉移；Main 接工程交易 | 前置完成阻擋已解除；task 1.1 在 apply 開始時核對目前整合基線，不重做 lifecycle／rename |

最新唯讀確認已讀 `tmp/scope_engineering_result_invalidation/verification.json` 與 archive tasks：26 requirements／80 scenarios 已核對，158 項 Solver 回歸、5 項實際 Tk GUI 驗收通過；全套 2,229 項為 2,220 通過、8 skip、1 個 apply 前已重現的 DXF mappingproxy deepcopy error，沒有 assertion failure。前置 implementation verification 已完成並記錄這項既有基線限制，本輪未重新執行這些 tests，不宣稱全套全綠。上述行號為觀察值，之後以函式名稱定位。

主要既有測試：`test_support_projected_spacing.py`（actual pairs／zero Jack／numeric unresolved）、`test_support_adjacency_geometry.py`（排序與角度）、`test_support_candidate_cache_key.py`（local pool identity）、`test_plan_editing.py`（shared／no-op／staging）、`test_optimize_support_zone.py`、`test_solver_input_builder.py`、`test_project_results.py`、`test_project_persistence.py`。這些是需保留的基線，不因新增入口改既有 assertions。

## 目標與非目標

目標是增加一個可 headless 測試的 Application use case，重用 Domain facts 及既有 local search，讓部分成果可補算且正式成果只在 Apply 時改變。不增加 UI 工程算法、通用搜尋框架、第二份 lifecycle 或 schema migration。

## Architecture Alignment

本設計沿用 `docs/ARCHITECTURE.md` §3～6 的責任與依賴方向；新增 use case，不改架構本身。

| Layer | 本次責任 |
| --- | --- |
| Presentation | `main.py` 入口／目標選擇、候選表格、Dialog 內預覽、Run／Apply、錯誤及 refresh；不選鄰支、不做 score 或 spacing |
| Application | 預計 `optimize_single_support.py` 管理輸入／候選協調及 session-only 局部檢核；input builder 擴充局部 request；`project_results.py` staging replacement；registry 管理 operation；重用 `support_comparison.py` 既有完整 producer |
| Domain | 重用 geometry／frame／certified numeric predicate；必要的 selected-unit selection pure helper 放在既有 adjacency owner，輸入 typed IDs／facts，不讀 visibility rows |
| Algorithms | 既有 local generator、lane evaluator、shared signatures 及 physical pair evaluator；如需提供公用 pure pair helper，只做最小提取，不改原算法 |
| Infrastructure | 沿用現有布局／lifecycle／origins 保存與既有輸出；不新增局部 schema、structural validator、rename 轉移或 Excel／DXF 局部範圍標示 |

方向保持 Presentation → Application → Algorithms／Domain；Infrastructure 僅依既有 contract。Main 不新增 algorithms import。正式 Project inputs／results 仍由既有 models 持有，候選與 baseline 是可丟棄的 session data。

## 決策

### D1：完整幾何 frame，加上獨立的已勾鄰接選擇

入口固定在「工程配置 → 支撐」主工具列，與既有整組／分區按鈕並列；不嵌入既有 Support Solver／Editor 或分析結果操作。由 Main 新 action 啟動目標選擇與新的單支 Dialog，既有 `support_solver` callback 與圍令兩個 actions 維持。新 action 的顯示須同時依目前 workspace 與支撐子頁判定，避免其他頁保留 `current_table='struts'` 時誤顯示。

先完成既有模態開啟 preflight，再由正式 Project／Result 建立 request。目標及 shared partner 由 Project relationship 決定，不從結果列表猜 partner；目前分區要有唯一可接續的正式成果容器。入口從已有成果分區列出全部目前成員，包含缺少布局者；來源容器若無法唯一定位，要求明確選來源，不默認第一筆。工程表 row selection 只可作目標選擇的 UI 提示，不取代正式分析結果的勾選狀態。

用完整 Zoning geometry 建立方向、同向檢查、representative projection order 與 frame，沿用 angle 5°、橫向 tie <=1 mm、shared own length／relationship gates；不依勾選改 frame，不重新分組。避免直接呼叫帶全組 auto target gates 的完整 `build_zone()` 使無關鄰支的舊 target 阻擋局部修正：geometry-only contract 加上目標 `build_one`／自身 target 可達性及 required preflight 即可。

Application 將所有同分區結果按 physical member 收集為已勾來源，精確重用 `_support_plan_visible()` 的 `support_visibility`／`visible` fallback 語意並集中為可測試查詢；Presentation 呼叫同一查詢，避免二套可見性。以「至少一個已勾來源」判外部 unit 活躍，排除 target 整個 unit 後找每側最近者，再檢查這兩個鄰 unit 內已勾 members 是否各唯一。較遠多選不阻擋本次。

Shared 鄰 unit 保持兩 lane 原代表位置，但只展開已勾 lanes 的 actual Jack facts；兩 lane 都勾時先驗證共同排列一致。單 lane 有勾不是單 lane 自動最佳化，也不解除 Project shared relationship。鄰支可以是 finite、可解析的人工 invalid 布局，不套自動 target；零 Jack 是無配對，壞 facts 是失敗，兩者不能混用。

替代方案：把 visibility 當成原完整 adjacency 的變動，會改全組與 partial lifecycle 規則；直接以 UI order／近距離判定會偏離現行幾何定義，均拒絕。

### D2：保留原候選管線，最後篩選並取五個

新增 `OptimizeSingleSupport` typed request／result／diagnostics。從 `OptimizeSupportZone` 的 local Phase1 協調提取必要小 helper（可放 Application `support_candidate_pool.py`），提供相同 policy、cache lookup、clone／required refresh、generator 參數；用前後基線證明完整 zone pipeline 輸出及 cache keys 不變。不重寫 DP／beam，也不讓 UI 直接呼叫 generator。

每 target member 依目前既有 policy 最多 100 個 retained candidates，先剔除 generator 可能回傳的 invalid fallback，shared 沿相同 ordered signature intersection 組合，形成最多 100 個 unit layouts。對 retained unit candidates 逐一投影 physical Jack facts，與 D1 固定鄰支逐 boundary 全積比較，讀既有 certified outcomes。selected graph 是獨立 typed contract，不能把非 consecutive pair 偷塞進宣稱完整 Zoning 的 adjacency contract。

間距 filter 完成後按 `(selected_physical_plan.score, full_ordered_signature)` 排序，去重取五個。selected physical lane 是使用者在入口選的目標，shared partner 僅參與共同合法性；分數差異不求和。沒有鄰支可通過外部 filter，但目標自身所有規則仍必須合法。

搜尋數量與局部檢核保存在 Dialog session：generated／retained／shared intersection／invalid／spacing rejected／unique feasible／returned counts，required 算術不可達與有限池未找到分開。每個 candidate／pair 前後保留 cancellation checkpoints；numeric unresolved 整次 abort，不當 candidate rejection。正式 cache 只重用原 local retained pools，不存已依勾選過濾的 Top 5 或局部 pairs；cache key 不增加鄰支或 visibility，命中後每次重建 session facts。正常結果採用沿既有 staged cache updates／adoption guard，失敗／取消／no-op 不寫正式 cache，不把 session diagnostics 塞進 GlobalSolution。

**R2 cache 政策**：沿前置 D6，已接受工程修改若有 committed 成果清除或整體 applicability 失效 effects，必須清空全部 Support Phase1 cache 及 Waler memory，同時失效全部 Solver；不能挑選相容 entries 保留，不能由本 Dialog 的 staged updates 補回已清空 cache。純改名／Remark／無 effects／取消／no-op 沿前置保持原 cache，不 rekey／alias。這是前置工程修改 trigger；正常 Run／Apply 使用原 Solver-result adoption，不自行把結果採用變成新的工程修改 trigger。局部 baseline 檢查不構成 scoped cache／registry 新政策。

替代方案：提前 spacing pruning、候選不足重試擴搜、取 global score，都違反已確認「先 100 再篩、按單支」；呼叫完整 zone solver 會重新選其他布局，拒絕。

### D3：Run 與 Apply 分離，baseline 涵蓋勾選鄰支

新 `single_support_solver_dialog.py` 使用既有 modal／thread bridge。Run 前完成待提交表格編輯；Jack／RequiredJoints 草稿保持既有明確套用語意，不能暗自提交。registry 新增 `SINGLE_SUPPORT` kind，沿前置 D6 的全量 `stage_invalidation_barrier()`／通知與現有 CAD stale／mutation guards、running close policy；不新增 member scope、相依 registry 或 scoped cancellation。背景 completion 只更新 Dialog draft，不接 `_store_support_solution()`。

**R2 registry 政策**：前置工程修改已接受且有成果 effects，全部 open／running snapshots 均失效，全部 running executions 合作式取消，不論是否相依本次目標。現有 Main 工程交易於 `main.py:2098` 起準備兩類空 cache，`:2122` 起設全量屏障、plain-reference commit 再 notify；`solver_operation_registry.py:158` 遍歷全部 open／running records，沒有 scoped 行為。本功能必須接入同一路徑；所有舊 candidates／局部檢核及 staged cache output 失去 Apply 資格。無 effects 修改不取消／清空，會改輸入的晚到修改沿前置模態序列化拒絕。正常 Solver-result Apply 不另定全取消 trigger。

Baseline 是 normalized semantic values，不用 object identity／Tk item index。包含 target／partner IDs、membership、目前 configs／materials／required slots、來源容器 ID、目標舊 layouts（含缺失）、完整 Zoning geometry、全區已勾 `(result_id, physical_id)` 集合及選中鄰支 ordered layouts。Apply 依當前正式模型重建這些值；重建失敗或不相同就提示重算。相同 baseline 才對所選 signature 重跑 own evaluator 及 scoped pairs，不採用先前失敗或另一個 candidate fallback。

同區勾選變更即使最終最近鄰不變，也按規格重算，保持 session 顯示來源一致。只有 registry 仍可採用、且未被前置全量失效政策撤銷時，無關分區或同區不相依隱藏布局的正常成果更新才不應被整個 result model deepcopy baseline 誤判，Apply 從目前 state staging 並保留較新結果；若該更新來自有成果 effects 的工程修改，仍必須全量 stale，不能用「無關分區」豁免。worker 完成後不更改正式時間、來源、dirty、cache；Apply 額外檢查 registry 仍有效及 Main adoption guard，不以 `complete_execution()` 已結束等同 request 永久可採用。

替代方案：只比 target layout 會漏掉新勾 B；以所有專案 revision 一刀切會誤擋無關分區，拒絕。

### D4：正式採用為自動結果交易，不重用人工 side effects

新增 Application staged replacement outcome，包含目前 model 副本、完整 updated IDs、summary／serialization projection、時間／dirty、compatible cache references 及 refresh 指令。共用 lane evaluator、normalizer／shared assembly 與既有 transaction adopter，不直接呼叫會標人工來源的 Editor callback。先驗證 no-op；目標／shared 全部 normalized pieces 及有效 inputs 未變、baseline 未過期時，直接關閉而不升級 metadata。

Changed commit 只替換目標／完整 partner，在其目前分區成果容器中補回缺失 plan，按完整幾何定位而非 append 順序做工程評估。其他 members、其他 result items、手動來源與 visibility 從目前 state 原樣帶入；既有目標勾選沿用，新插入 member 預設 True。自動來源與計算時間只記 changed adoption。commit 僅交換 prepared plain references／scalars；UI refresh 在其後，失敗走 projection-stale guard，不回滾已採用模型。

第一次顯示／Run／切換候選／取消／零結果都不 staging 正式 mutation，不補回被清除的舊資料。Apply 後結束該 session，未選四個丟棄。rollback 只在 commit 前丟棄 staged outcome；正式 state 若已改，遵守既有 projection repair。

### D5：Dialog 局部檢核與完整分區衍生評估各自有範圍

本次 scoped pairs 只表達 target 與最近已勾 units。即使 scope 中沒有 pair，仍不能宣稱整區無鄰支；Dialog 清楚列出作用 IDs 及 no_neighbor／no_actual_jack_pairs。

Changed Apply 撤銷原 zone optimization applicability；完整 layout set 與 geometry 可用時，以原 `SupportPlanEditing.recalculate_global_solution()` 類純評估及 full unit assembly 重算 total score、全區材料比例、原 consecutive spacing／minimum。此過程不重評無關單支 saved verdict、不選別的 pieces、不改本次 Top 5 排序；完整工程 summary 可以 invalid，而本次 scoped verdict 仍 valid。只有真的完整重評才呼叫 `complete_common_result()` 生成完整 marker。若仍缺少布局，用前置 partial lifecycle branch，不把 plans zip 自動連成全區 adjacency，不生成全區 minimum／valid／total 作當前完整評估。

分區 geometry 無法評估時前置輸入已拒絕；Apply 期間發生變更按 D3 stale，不假裝重評成功。其餘原本人工 invalid 的無關布局仍可保留，單支重算不充當清理工具。局部 IDs／pairs／minimum／不適用狀態只在 Dialog；成果詳細資訊與材料摘要從既有 lifecycle 顯示完整／搜尋狀態，必要時說明局部檢核未保存，不能在套用後顯示成目前已保存的局部通過。Excel／DXF 維持既有完整工程值及來源投影，不追加局部範圍。

兩個前置均已完成並封存：`simplify-support-projected-spacing` 25/25，提供 certified pairs／完整 marker；`scope-engineering-result-invalidation` 34/34，提供已驗證的布局保存單位、來源、applicability、rename 及全取消／清 cache。前置完成阻擋已解除，可開始本 change 的 apply；task 1.1 仍先核對目前整合基線及已知 DXF baseline error，不順帶修復或重做前置。

### D6：局部檢核只留 Dialog，不新增持久化資料

使用者已決定 A：作用鄰支 IDs、全部 pair outcomes、minimum、no_neighbor／no_actual_jack_pairs，以及本輪篩選數量只在 Dialog session 顯示。Application 回傳 typed session data 供 Dialog 使用；Apply 成功或 session 丟棄時全部釋放，不寫入 GlobalSolution diagnostics、result metadata、persisted projection 或輸出。不要把 session report 複製到正式 outcome；不新增局部 key、format version、structural validation、rename typed references 或 Excel／DXF 局部標示。

Changed Apply 的正式內容只有新布局、既有 `lifecycle.support_plan_origins` 對實際更新者記 `automatic`、計算時間、dirty 與前置 lifecycle 的 optimization applicability 失效。dirty 沿既有 runtime／save semantics，不新增持久化 dirty 欄位；原 visibility 與其他布局照 D4 保留。完整分區可評估時，D5 可沿既有 producer 重算及保存完整工程摘要／projected-spacing-v1；partial 使用既有不適用狀態。這不是保存本次勾選局部範圍。

沿用 schema 4 的既有布局、origins、lifecycle 與完整工程摘要序列化。Save／Open／匯出不重跑 Solver／局部 pair evaluator、不填局部欄位、不恢復未採用候選；舊檔沒有本次資料時原樣保持，不新增 schema／metadata 或 migration。改名沿已存在的前置正式引用轉移；本 change 不增加局部引用 mapper。Excel／DXF 的欄位、來源文字、唯一可見方案與工程合法性輸出契約維持，沒有局部範圍標示。

替代方案：持久化局部比較報告、五個候選全存為正式結果或新增局部匯出標記，均超出使用者決定 A；若日後需要，先修訂 proposal／specs，不在實作順便加入。

## 風險與取捨

- [最多 100 個後篩選會漏掉池外可行布局] → 已確認接受；顯示有限搜尋 counts，不擴大政策或宣稱無解。
- [單支局部通過、整區因未勾布局而 invalid] → D5 分開狀態與範圍，套用不偷偷強制所有隱藏布局符合。
- [新舊入口 local helper 提取改變候選順序] → 先鎖現有 fixture 的完整 candidate signature／score／cache keys，再比較 shared／required 路徑；不改 thresholds。
- [Dialog 局部資料誤入保存或匯出] → D6 session-only outcome 邊界與 payload 負例驗證；完整工程摘要仍只由既有 producer 產生。
- [後續工作樹變更使前置整合退化] → Task 1 先核對已完成前置的 contracts 與驗證紀錄；只有實際缺少所需 contract／發現新增相依回歸時才停止，不再以過時的 2/34 任務狀態阻擋。

## 導入與回復

先核對已完成的投影間距基線、完成前置成果保留及其驗證，再依 tasks 實作：headless contracts／算法協調 → staged adoption → Dialog → 既有保存相容性驗證。只新增可選入口，不自動改既有成果。發布保持 schema 4；移除入口可停止新操作，已採用布局仍為普通 SupportPlan，沒有新局部 metadata 需要降版或遷移。

## 待決事項

沒有尚待使用者決定的產品選項。class／helper 的精確名稱及 Dialog 表格欄寬是 implementation choice，可在不改上述 contracts 下調整；若前置已核准 lifecycle 結構與本設計不一致，先修訂 D4～D6 及對應 tasks，不自行建立平行系統。
