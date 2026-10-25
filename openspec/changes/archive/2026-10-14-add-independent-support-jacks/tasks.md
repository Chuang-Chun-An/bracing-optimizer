# 獨立多 Jack 實作與驗證清單

## 閱讀導航與實作前閱讀

- **P0 現在必讀**：先讀末尾「完成驗證摘要」，其餘詳細task可先跳過；工程決策需要時回看proposal「白箱修正後的狀態」與design D4。
- **P1 實作前閱讀**：按下表只讀即將開始的group；任何production／test工作前必須完成1.0，修改Solver檔案另讀docs/SOLVER.md及相關tests。
- **P2 需要時再讀**：主規格support-editor-result-mutation、Excel／DXF exports、release-package-assets與Architecture ownership。Waler／DXF recognition internals可先跳過。

**ARCHIVED（2026-10-14；五份 delta 已同步至主規格）。** 使用者已授權 apply，U1 與 A 評分決策已確認。40／40 任務均已完成且通過指定驗證，不可把 strict planning validation 當成 implementation verification。原實作交付摘要保留當時狀態，最新同步／封存結果見末尾「封存紀錄」。

| Group | 每group開始前的proposal／design／spec閱讀 |
|---|---|
| 1 白箱基準與輸入 | proposal已確認U1／scope；design白箱、D1／D4；configuration multiset／row delta；adjacency方向gate |
| 2 Facts／validation | proposal分離規則；design D2／D3／D5；configuration separation／score；Shim priority／evaluation分層 |
| 3 Phase1 | proposal搜尋不變事項；design D1／D3／D5；configuration目標filter／單Jack等價／cache |
| 4 同向gate／Phase2 | design D4／D5；adjacency方向gate、local spacing／shared／None／diagnostics；先完成1.3 |
| 5 Manual／UI | proposal人工跨目標可合法；design D1／D2／D6；configuration identity／輸出；base editor mutation |
| 6 Persistence／export | proposal新結構不migration；design D2／D7；configuration完整位置；Project deltas；base exports／release |
| 7 最終驗證 | proposal scope／ready gate；design風險；全部delta boundary／failure scenarios及相關base diagnostics |

## 1. 白箱基準、同向 gate 與輸入 identity

- [x] 1.0 **實作啟動前的文件檢查，非未決工程選項**：重讀使用者已確認U1與D4，確認同向／全反向接受、混向拒絕、local起點／region／禁止mapping、保存Open不套gate、原5°／5 mm不變及reversal分層；執行strict validation並核對artifacts一致。若current code或需求有新衝突，停止並問使用者，不自行換成normalized mapping。（design決策紀錄、adjacency方向gate）
- [x] 1.1 在未來實作開始前重讀current code／dirty diff、記錄單Jack工程baseline；以existing tests固定pieces、valid、primary reason、既有issues語意、score components／total、deterministic retained order及count，不比較internalrepr／newcache identity；保留他人未提交修改。（configuration「單Jack Phase1回歸」）
- [x] 1.2 更新project_data／project_domain／mapper的JackCount與canonical TargetJackRegions；驗證1／2數量、positive true integers、[4,2]完整draft轉[2,4]、[2,2]multiplicity、每row獨立default及persisted非canonical拒絕；移除正式scalar target。（D1、Project row delta）
- [x] 1.3 更新project_validation／solver_input_builder傳完整multiset及shared equality；Domain geometry以原axis有向vector對common_direction的dot符號一致判定，全正／全負接受，混合以ZONING_DIRECTION_INCONSISTENT拒絕；Application在Phase1／cache前及manual adjacency入口共用gate。以builder tests驗證全physical／shared lanes、row reorder、不同Waler同向、跨Zoning、無共同region仍拒絕、single ordinary，以及failure保留input／results／cache／dirty；不在manual共用builder以自動target filter阻擋合法編輯，不改原無向5°／5 mm／1 mm測試。（D1／D4、adjacency方向gate）
- [x] 1.4 同步DXF Project row projection與CAD add新contract，geometry update保留原count／targets；以DXF row／CAD integration tests驗證canonical defaults及provenance隔離，不改recognition。（D1、Project row round-trip）

## 2. Plural facts、完整 issues、primary reason 及 score inputs

**Apply 紀錄**：1.0～1.4已完成，修改前單Jack基準93 tests、輸入／CAD／DXF與boundary focused group111 tests通過。2026-10-14使用者確認A，2.5評分阻擋已關閉：count-invalid布局依actual Jack計端部分數，actual0為0、超額完整累計。更新明確新expected scores，不刪測試／降低assertions；actual恰一支的baseline仍精確保護。core 新增與既有驗證40 tests通過；單支／Shim／cache及真實Shim fixture70 tests通過，精確single候選及score基準保持。本輪核心、輸入、Phase1／2、cache、人工／UI、schema4／release assets及exports已完成近端驗證；最終全套 regression及OpenSpec implementation verification已完成，見末尾驗證摘要。

**驗證紀錄（2026-10-14）**：Phase2／人工／result／search 93 tests；存讀／Main／interface 150 tests；擴大近端／boundary183 tests均通過。最新plural workflow及兩案release load14 tests通過，含真實shared雙Jack fresh/cache hit、actual0／超額saved-invalid round-trip、atomic full draft／no-op、完整projection corruption拒絕、Save→Open→Excel四Jack→DXF四INSERT（既有symbol以piece起點插入，非center）。Constructed `16280 mm`、Steel `[4000,7000]`、count2／targets`[1,1]`：1 combination、raw18／safe-valid3／target-matched3／retained3，量測0.0087 s；搜尋上限／權重／seed不變，此案例不是大模型效能或工程無解證明。兩個tracked release snapshots為schema4，只改正式input新欄位，原本沒有Support saved plans；runtime projects與managed DXF未變更。

- [x] 2.1 增加local JackPlacement並讓SupportPlan／clone傳完整validation source；驗證每個0-based index、local center／region、zero／超額Jack的全部facts；跨unit comparison projection不覆寫persisted local metadata。（D2、configuration「完整成果位置」）
- [x] 2.2 保留既有issues／reason_issues型別，補issue必要facts與check status，穩定priority並加入invalid_jack_separation；分別測試checks執行範圍、完整structured issues、primary reason gates、same-kind排序與not-evaluable不虛構issue。（Shim evaluation／priority、D2）
- [x] 2.3 count依設定、逐支600 mm、separation僅存在正長可購買Steel；測試Jack／Jack、只隔Shim、中間不可購買Steel同時有separation／Steel issues、separation成立但boundary禁區仍invalid。（configuration separation、D3）
- [x] 2.4 更新any-Jack Shim placement但仍最多一塊，保留RC terminal／1600 inclusive／Column／Beam規則；測試第二支旁Shim、複數Shim primary reason與完整issues、不能安全檢查時not-evaluable。（Shim placement／size／priority）
- [x] 2.5 更新expected-count／separation penalty及全部actual Jack-edge，保留其他legacy score inputs分離；精確驗證0／5000／10000、零Jack為0及超額完整累計、完整joints／gap／short／Steel inputs、invalid penalty及actual恰一支baseline；以A決策更新count-invalid明確expected score，不降低assertions或調權重。（D5、configuration score）
- [x] 2.6 執行core／Shim nearest regression、test_support_shim_fixture_regression；驗證scalar primary feedback與full details同源、reason文字不被反向解析作工程truth，通過後才進下一group。（Shim共用contract）

## 3. Phase1長度、目標multiset、diversity及cache

- [x] 3.1 DP／prescore按全部Jack length及piece count計，測試count2扣1200 mm、總長守恆及Shim／gap範圍，單Jack工程結果比對1.1；保持所有DP數值上限。（configuration候選）
- [x] 3.2 枚舉separated dual insertions與一塊Shim alternatives；以小型程式化Steel-order oracle驗證separation fact、完整layout合法性、無Jack／Jack生成及single deterministic sequence。（D3、configuration分離）
- [x] 3.3 自動target filter按local ordered placement regions與canonical multiset逐項比較，含重複個數；測試[2,4]第二支不符排除、[2,2]不去重、target不可達不換區、manual target mismatch不使invalid。（D1／D3）
- [x] 3.4 更新全部placement組合bucket／sort key／statistics與details；測試第一支同位第二支異位不合併、邊際／組合coverage與trim diagnostics；per-combo20／final100及quota不提高。（configuration cache／candidate）
- [x] 3.5 更新runtime cache identity與OptimizeSupportZone cache clone，納入count／canonical multiset／selection semantics；驗證任一target改變key不同、舊cache不命中、fresh／hit完整facts相同；internal identity改變不算單Jack工程回歸。（D3）
- [x] 3.6 執行Phase1 regression及constructed feasible dual case，記錄raw／safe-valid／target-matched／retained counts和elapsed time；精確比對1.1工程欄位，有限搜尋不足不能宣稱工程無解、不能調TopN／seed／beam。（configuration單Jack等價）

## 4. 同向gate、local station／region facts、Phase2及None

- [x] 4.1 在1.3同向gate之後讓所有pair consumers直接引用完整local placements，origin仍為各自From、同區以local actual region_id相等、不新建station／region transform。以全同向／全反向、<=5°／<=5 mm、各自不同世界原點、row／shared lane reorder、one-vs-two驗證local差與區域公式；混向拒絕且無fallback，source反向DXF members經既有Project mapping同向後接受。不將純無向endpoint reversal測試改成保證混向可求解。（D4、adjacency方向／spacing）
- [x] 4.2 shared assembly完整layout交集及全部center invariant使用具名absolute1e-9 mm、rel_tol0；測試第二支mismatch、effective merged-piles逐Jackregion、對外一次／四支材料，以及local與comparison metadata不互相污染。（D2／D4）
- [x] 4.3 實作same-physical-region Cartesian comparisons，existing adapters共用；測試499／500／501、跨區小distance可合法、不同ordinal one-vs-two、same-region四組、不跳過中間unit新增pair。（adjacency spacing）
- [x] 4.4 global min／neighbor status／fallback／summary依None contract；測試no_neighbor、no_common_actual_region、applicable_comparisons、multi-units無comparison為None，禁止flattened-center fallback、float(None)、0／Infinity替代及虛構penalty。（adjacency optional distance、D4）
- [x] 4.5 Phase2各stage、manual重算、fallback、load後明確重新比較使用同一經同向gate的adjacency／local facts；測試無跨區penalty、local invalid仍invalid、完整min及diagnostics等於實際比較集合；混向不能以None或fallback冒充成功，load本身不執行gate；不修改搜尋數值。（D4／D5）
- [x] 4.6 更新solver_search signatures與stability，第二支異位必識別差異；執行OptimizeSupportZone／search／diagnostics／cancellation regression及D4 orientation cases；新增方向issue含Zoning／Strut IDs／From→To／axis facts、統一方向指引及求解未執行，angle／length／projection diagnostics保留existing severity／文案。（configuration完整facts、adjacency方向、base diagnostics）

## 5. Manual／UI及完整issue投影

- [x] 5.1 更新plan_editing staging／recalculate／neighbor／analysis讀full facts與issues並共用方向gate；測試只改第二支、actual region決定比較、target mismatch可合法、count-invalid／same-region不足可確認保存，以及混向／geometry／shared integrity failure不能commit或猜spacing，原committed result不變。（D4／D6）
- [x] 5.2 Main提供count與「目標區域1／2」完整draft原子採用；測試[4,2]正規化、第二區未填不採用、duplicate合法、cancel／no-op保留state、成功一次invalidation／dirty，不以UI槽位暗示永久Jack身份。（D1、identity spec）
- [x] 5.3 result／editor Jack ordinal依當前local center／piece_index，目標獨立顯示multiset；detailed diagnostics讀完整issues／not-evaluable，不拆primary reason；測試移動改ordinal不改targets。（D2／D6）
- [x] 5.4 None formatter／summary按status顯示不適用；presentation tests覆蓋one／two／shared／no-common-region及多issues primary gate，不新增engineering verdict。（D4／D6）
- [x] 5.5 執行confirm／cancel／stale／no-op regressions：只改第二支是真change、改回全部pieces為no-op、shared兩lane一起提交；本change不建立永久鎖定人工成果的新policy，明確重跑Solver仍沿既有replacement流程。（base editor mutation）

## 6. Placement consistency、schema4、round-trip及export

- [x] 6.1 project_results序列化完整placements／validation_issues／not_evaluable_checks、既有verdict與metadata；測試一／雙／零／超額Jack已確認invalid結果、第二支差異、visibility、shared facts全部round-trip。（D2／D7）
- [x] 6.2 persistence／ProjectService schema4只驗structure／projection；測試actual placements count=actual Jack pieces、duplicate／bool／out-of-range／non-Jack index、wrong order／equal centers、center<=／>1e-9 absolute tolerance、finite數值及wrong region；input count mismatch本身不可拒絕已保存invalid。（configuration完整位置、D7）
- [x] 6.3 ordinary有效piles從input round-to-int source、shared從existing1.0 mm dedup merged source驗證snapshot／region；不由stored region倒推、不呼叫Solver或full adjacency／方向gate；測試source矛盾整筆Open失敗、no-result Project可開、invalid size／Steel／Shim結果可開，以及結構正確的混向Project可Save／Open但明確重算拒絕且不改loaded verdict。（D4／D7）
- [x] 6.4 驗證missing／older／4 label但完整新結構可開、future／bad version／legacy scalar／只改label拒絕，成功Save／SaveAs寫4、Open／Close不改檔；null minimum恢復None，不重算valid／reason／score或issues，不partial採用。（Project compatibility delta）
- [x] 6.5 驗證material／preview／Excel／DXF逐piece consumers、ordinary兩Jack與shared四Jack數量／symbol station、invalid warnings／visible唯一性、temp驗證與目的檔保護；Excel不加distance欄，缺值blank，DXF無虛構距離。（configuration輸出、base exports）
- [x] 6.6 **已授權apply階段**準備兩個tracked schema4 release案例以維持既有package requirement，驗證allowlist／可load／無tracked fixture副本、不改runtime project_cases；原規劃輪次未改assets，本次已依授權準備快照。（base release-package-assets）
- [x] 6.7 執行save／reopen／manual edit／再次same-region比較／export端到端；工程count-invalid仍可重開，結構錯誤保留當前Project／results／path／dirty，loaded primary／完整issues與metadata不重新判定。（D2／D4／D7）

## 7. Scope regression、文件及驗證

- [x] 7.1 future實作成立後更新Domain／Solver／Workflow及README對應truth，schema3只指舊結構而非舊label；Architecture僅在ownership真變時更新，保留本次閱讀導航與U1決策紀錄。（proposal Impact）
- [x] 7.2 執行existing boundary tests與angle／length／projection-tie／shared diagnostic regressions，確認其為base既有contract，不新增framework／severity／全面文案；保留station與schema boundary的全部scenarios。（Architecture／adjacency base）
- [x] 7.3 執行final unittest discover，精確檢查工程單Jack Phase1等價與Phase2刻意變更，記錄性能counts；不刪tests／降低assertions／調搜尋上限。（全部delta）
- [x] 7.4 實作完成後做OpenSpec implementation verification並對照proposal／design／specs／tasks；原規劃輪次只執行strict validation，現在按apply授權核對實作。執行`openspec validate add-independent-support-jacks --strict`；U1依使用者決策已關閉，strict通過只證明規劃結構，不證明功能完成。（Definition of Done）
- [x] 7.5 future交付報告包含真實tests／數值tolerance來源／frame與region決策／counts／已知限制及schema4；不自動commit、sync、archive，也不因所有artifacts存在宣稱已實作完成。（proposal scope／readiness）

## 完成驗證摘要（2026-10-14）

- **Completeness**：40／40 tasks；五份delta的32 Requirements及153 Scenarios已逐檔核對實作／既有或新增coverage，不以planning strict取代功能驗證。核心數量／multiset、separation、完整facts／issues、同向gate、同區Cartesian spacing／None、manual transaction、schema4／release及exports均有對應實作。
- **Correctness**：最後一次 `.venv/Scripts/python.exe -B -m unittest discover -s tests -v` 共1959 tests，1504.298 s，exit0、零failures、skipped2。最後型別／finite防護與逐槽位target diagnostics分別再跑97及58項focused tests，均通過；97項是在全套結束後複測，包含新增global saved-verdict不得coerce／缺欄位不得補值檢查。單Jack工程hash／score／retained order及真實Shim fixture回歸通過；count-invalid端部分數按A明確改expected，不降assertions。
- **Coherence**：D1～D7與各layer責任一致；新Application `support_result_contract.py` 只驗已存結構／source projection，Source piles union與Solver builder共用；不呼叫full evaluation／同向Solver gate。全部placement／比較／詳細issue來自core，沒有第一支fallback或第二套UI工程規則。舊白箱行號標為實作前證據；README指向未sync的delta，避免將舊主規格當成schema4說明。
- **Evidence**：`tests/test_support_jack_configuration.py`（core／orientation／Cartesian／oracle）；`tests/test_support_plural_workflows.py`（real fresh/cache、target拒絕、metadata／projection、Save→Open→Excel／DXF、no-op／stale-safe analysis）；既有 `test_support_waler_type_rules`、`test_support_shim_fixture_regression`、`test_support_candidate_cache_key`、`test_plan_editing`、`test_solver_input_builder`、CAD／DXF／persistence／presentation／boundary及cancellation回歸。
- **Static checks**：`openspec validate add-independent-support-jacks --strict` 通過；`git diff --check` 無whitespace errors。沒有新增dependency／一般diagnostic framework／runtime migration tool，不變更其他active change；原dirty worktree保留。
- **Known verification limits**：缺少optional `source_配置標註.dxf` 的SaveAs regression跳過；Tk smoke因找不到可用init.tcl跳過，真實視窗外觀未在此環境實測。這兩個skip未刪除或弱化；其餘headless presentation／實際DXF export與四Jack材料、位置驗證均通過。
- **Known product limits**：1／2設定、不支援自動選數量或多塊Shim；有限Steel-order／20-per-combo／100-final搜尋不保證完備，不以候選不足宣稱工程無解。0.0087 s只代表前述小型dual案例；未量測大型雙Jack工程模型。仍使用各自From的local station與同號local region，不做共同世界origin或物理柱mapping；混向與既有超長差gate保持拒絕。
- **Delivery**：A已採用，actual0端部分數0、超額完整逐支累計，count不符仍invalid，其他weights不變；舊單值結構須重建專案。兩個正式release快照schema4可load，runtime projects及DXF未修改。未自動commit、sync或archive。

## 封存紀錄（2026-10-14）

- 使用者明確選擇「同步主規格並驗證後封存，同時更新開發歷程」。完成狀態重新核對為 artifacts 4／4 done、tasks 40／40 complete。
- 五份 delta 已同步：新增 support-jack-configuration 主規格，更新 project-input-row-schema、project-schema-compatibility、support-adjacency 與 support-shim-joint-validation；13 ADDED、19 MODIFIED、1 RENAMED（rename 同時包含於 MODIFIED），沒有 REMOVED。
- 全部 32 Requirements／153 Scenarios 與 delta 相符；未涉及的既有 Requirements／Scenarios 保留，更名後舊標題不存在；主規格只有單一 Requirements section，無 delta operation headers。
- `openspec validate --specs --strict`：43 passed、0 failed；封存前 `openspec validate add-independent-support-jacks --strict` 通過。README 改指向已同步主規格及封存紀錄。
- 已移至 `openspec/changes/archive/2026-10-14-add-independent-support-jacks/`，`.openspec.yaml` SHA256 前後相同，active source 已不存在。這輪只處理規格同步與封存文件，不更動實作、重跑全套測試或進行 Git commit；原實作測試及兩項 skip 見上方完成驗證摘要。
