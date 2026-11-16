# Implementation verification

## 閱讀導航

- P0 現在必讀（3項）：本節狀態、兩個 local gates、驗證結果。
- P1 實作前閱讀：proposal 範圍、design D1～D6、delta F1～F7、tasks。
- P2 需要時再讀：evidence/apply 的測試、量測與 scope 證據；無關 Solver／schema 可先跳過。

## 最終狀態

Implementation verification 已完成：本 change 的 F1～F7／18個 scenarios 已有實作及驗證證據，D1～D6 均遵守，20項 tasks 完成。**完整相關回歸仍有1項已存在的 diagnostic inventory failure，不能宣稱全綠或直接 archive。** 本輪不修改範圍外辨識／診斷政策，也不 sync main specs 或 archive，交使用者 review。

Task completion 表示授權的實作、量測、回歸執行、文件與驗證報告已完成；不代表自動接受這個既有 failure 或達成封存條件。

| Dimension | Status |
| --- | --- |
| Completeness | 20／20 tasks；7／7 requirements；18／18 scenarios已有證據 |
| Correctness | 本次切換／互動／Pan／工具行為符合delta；新native／GUI／coalesced cases通過 |
| Coherence | Strategy A／真實effective dirty／集中gate；Role與Elevation local gates均關閉 |
| Repository regression | 369案例中368通過、1既有failure；另外2個新增formal-coalescing案例通過 |
| OpenSpec strict validation | PASS |
| Issues | CRITICAL 0（本change未實作需求）；WARNING 1（範圍外既有回歸失敗）；SUGGESTION 0 |

## 兩個 local gates

- Role gate=closed，Strategy A 只按 scheduler 有效 dirty 省略 full-route 的舊 visibility projection。來源 native 存在但 member／label 不存在時仍保留 FULL。Waler 兩組與 non-prepared partial 的獨立案例通過。
- Elevation gate=closed，Strategy A 沿相同協調骨架，但保留自己的原高程 predicate。all／exact／unset、0 與缺值、shared-source union、qualified-source priority 及 selected／focus 的 reference 案例通過。
- 未修改 `preview_pan.py`、`preview_visibility.py` 或 `preview.py`，沒有新 filter-aware prepared truth、guard adoption 或 Selection B2 放寬。

## 最小 implementation 與責任

Production 只修改 `dxf_import/dialog.py`：

- `_request_preview_visibility_update`：Role維持COMPONENT_LAYER，Elevation維持COMPONENT_LAYER|TEMP_LINE。先mark pending，再request一次，讀**現有scheduler的實際dirty**；包含FULL才省略舊整批來源投影。未FULL保留原直接source helper／工程層刷新。沒有第二套promotion predicate。
- `_preview_visibility_pending`：只有Canvas identity與每request唯一token（generation），不保存第二份filter、eligibility、正式資料或queue。
- `_ensure_preview_visibility_current`：click／hover、pending endpoint、error-source lazy index及Pan press共用。可顯示、非drawing／closed且有必要dirty時，以原flush更新一次；不能安全更新或失敗則當次命中no-op，不以舊scene改選或修改草稿。普通非pending入口保留原行為。
- `_finish_preview_visibility_update`：只在最新token／同Canvas、有效畫面與必要圖層成功後解除pending；FULL另驗證render generation進展與正常ready coverage。一般partial補上受影響error index，candidate hits／pending維持原集合及即時計算。舊callback、render failure、hidden／無效尺寸不能認證完成。
- 必要hover只隱藏既有少量提示圖元，不改清單hover或selection／draft。Canvas replacement更新token identity；新Canvas由原FULL採用。不改原before-request的Pan interruption、guard或M2參數。

主要位置：`dialog.py:584` 初始化；`:1858` replacement；`:2051` Elevation request；`:6933`／`:6955` lazy error／endpoint入口；`:6975` click；`:7055` hover；`:7139` Pan press；`:7630` render completion；`:9128`起集中協調。行號為本次版本定位依據。

Role時序前後：原為truth／summary→舊sources投影→request→M2 FULL→刪除重建→最終投影；現在為truth／summary→pending→原request→讀effective dirty→full-route省略舊投影→正常FULL／hits／coverage→成功adopt。Elevation同樣協調，但保持自己的選項、all／unset／exact及TEMP_LINE，沒有共用新的eligibility判斷。

## Completeness／Correctness：需求與scenario對照

以下測試若未寫路徑，`VisibilityRefreshTests` 位於 `tests/test_dxf_preview_visibility_refresh.py`，原`ElevationPreviewTests`／`ElevationProjectionTests`位於`tests/test_dxf_preview_elevation_filter.py`；`MemberDetailRefreshTests`／`ColumnOverlayLifecycleTests`位於`tests/test_dxf_preview_interaction_refresh.py`。

| Requirement／Scenario | 實作與測試證據 |
| --- | --- |
| F1 角色開關往返／分組獨立 | `test_role_reference_preserves_selected_focus_and_tools`、`test_waler_display_groups_and_source_text_remain_independent`；原display predicate未改 |
| F1 已選構件／工具提示 | 同Role reference、`test_filter_full_rebuilds_waler_and_corner_current_tool_overlays`、Column current-choice測試；正常FULL仍投影原plan／state |
| F1 batch／no-op | `test_rapid_role_elevation_and_independent_dirty_are_coalesced`、`test_same_value_elevation_and_batch_noop_create_no_pending_work`；原batch寫完snapshot後一次callback |
| F2 all／數值／unset往返 | `test_elevation_reference_and_missing_native_members_require_full`、`test_exact_zero_and_unset_are_independent_native_memberships`、shared-source／qualified-source native測試 |
| F2 跨高程選取／關聯／hover | 原`test_cross_elevation_associations_do_not_inherit_selection_exception`、`test_hidden_selected_member_stays_selected_but_stale_hover_tooltip_disappears`，native focus／candidate reference與immediate hover測試 |
| F2 同輪真實選取／工程更新 | rapid coalesced COMPONENT_SELECTION／TREE_SELECTION；新增`MemberDetailRefreshTests.test_pending_filter_and_real_mutation_adopt_latest_snapshot_together`及繼承case；原elevation GUI清單／編輯草稿隔離 |
| F3 M2整批舊寫入消失 | `test_full_route_skips_old_visibility_but_keeps_final_projection`；Y1A before／after各32操作，pre-FULL itemconfigure 1115～1118→0，FULL仍1 |
| F3 Outline共用入口 | 原visibility的source-only／focus測試、source exclusion四個display控制、直接source投影outside-mask測試；helper本身未改 |
| F4 flush前click／hover | `test_immediate_member_click_and_hover_finish_latest_scene_first`、`test_unsafe_interactions_are_noops_and_preserve_pending_draft`、`test_candidate_and_endpoint_interaction_flush_once_before_use` |
| F4 rapid／lazy error | `test_lazy_error_query_cannot_certify_old_scene`、rapid coalescing、`test_pending_completion_cannot_clear_a_newer_request`、`test_request_during_render_keeps_pending_until_the_latest_update` |
| F5 缺native member／label | `test_pending_scene_must_not_be_treated_as_completed_membership`、多高程native membership；來源存在仍不能開Role／Elevation local |
| F5 prepared-hidden／證據不完整 | 原PreparedFactsTests／PreparedNativePanTests；direct source＋outside-mask／新FULL coverage測試，未改states／flags為filter truth |
| F5 一般non-FULL | `test_nonprepared_partial_paths_keep_direct_sources_and_candidate_hits`：Role／Elevation FULL維持0，source直接投影一次，candidate hit物件保留；正常reference等價 |
| F6 active Pan切換 | `test_active_pan_filter_keeps_latest_target_and_discards_late_timer`；原Pan stale timer／release／resize／wheel控制 |
| F6 pending filter→同次Pan press | `test_filter_pending_immediate_pan_reuses_new_coverage_and_releases_once`；Y1A四序列stage FULL=0／1／0／0／1／0；沒有extra preparation FULL |
| F6 hidden／replacement／destroy | 新native hidden／reopen／replacement、destroy／invalid-size測試；新增not-created GUI及繼承case；原focus／layout／工具lifecycle |
| F7 分層量測／reference | `performance-report.md`、matched before／after各32比較、Y1A no-focus／selected／focus／tool；synthetic非空error／多高程補驗 |
| F7 剩餘成本／限制 | 報告保留raw samples／outliers／FULL renderer／Tk drain／Pan成本；不承諾<50ms、不擴張B／C或Source Outline優化 |

## Coherence：design／scope review

- D1：Role／Elevation各自A，未新增visibility local執行路徑；V3／unknown仍由正常FULL處理。
- D2：讀原RenderScheduler.dirty，實際在request返回前完成before-request normalization；未複製M2 promotion，也未一律FULL。測試替身缺少可證FULL時只保守保留直接projection，不用它省略工作。
- D3：一個集中gate、request token＋Canvas identity；所有指定Canvas evidence入口共用。沒有root.update／update_idletasks／worker Tk mutation、新視窗流程或結果queue。
- D4：base members與selected／focus／error／candidate／pending身分分開；純filter不清候選或草稿。原優先序、兩組Waler、source union／priority、reference及association規則保留。
- D5：`preview.py`／`preview_pan.py`／`preview_visibility.py`與Apply前hash完全相同；10%／5000／4x／8ms、mask／guard、release、B2／z-order／cursor與dormant DesignZone保持。
- D6：匹配fixture／版本hash、低干擾與診斷分開、正常reference及raw samples、native create／delete與hits／失效分開，沒有用FULL=0宣稱效能成功。
- `docs/WORKFLOW.md`只增補角色／高程刷新時序及Pan press邊界；Architecture／Domain／Solver文件未改。沒有新增架構／工程規則、dependency、schema或persistence欄位。

Scope hash：[scope-review.json](evidence/apply/scope-review.json)。1325個原受保護檔案中，僅4個授權檔案修改；新增1個授權測試檔案，無意外新增／修改／遺失。main specs、其他active／archive changes及三個preview contract模組不變。與Apply前的最小production差異見 [dialog.py.diff](evidence/apply/dialog.py.diff)，避免把使用者原有未提交修改誤算為本輪內容。

## 測試與驗證結果

| 階段 | 結果／證據 |
| --- | --- |
| Phase1 production前基線 | 58 tests OK；`phase1-corrected.log`；Y1A32操作另存before |
| Phase2集中gate／去重／控制 | 73 tests OK；`phase2-controls.log`；先保留`phase2-red.log`證明新測試會攔舊行為 |
| Phase3／4獨立gates | 48 tests OK；`phases3-4-corrected.log` |
| Phase5 native／既有工具與B2 | 原102 tests僅新浮點fixture比較需修正；原viewport浮點容差修正後新增22 tests OK；所有失敗日誌保留，未降低既有assertion |
| 新增lifecycle／formal補驗 | 27 tests OK（`lifecycle-corrected.log`）；另2個formal coalescing cases OK（`coalesced-formal.log`） |
| 最終完整相關回歸 | `final-regression-corrected.log`：369 tests，368通過、1 failure，無error；涵蓋visibility／elevation GUI／Pan／prepared／invariants／local／interaction／layout／review-items／三組boundary及source-display |
| 正常FULL reference | matched before／after各32／32通過；Pan四序列在sustained及release後比較通過 |
| OpenSpec | `openspec validate optimize-dxf-preview-visibility-refresh --strict` PASS；apply進度20／20；沒有sync／archive |

最終369案例的模組載入後才補上formal-coalescing method，因此另外單獨跑2個新案例，合計371個case execution中370通過、1既有failure；不把前面多次重跑重複加總成測試覆蓋。每份log對應JSON保存命令與真實returncode，未使用skip／xfail／刪測試來隱藏失敗。

## Issues

### CRITICAL

本change無缺少的requirement／scenario實作或未完成的授權工作；未發現本次引入的regression。

### WARNING W1：既有 diagnostic inventory 回歸失敗，封存前需處理

`tests/test_dxf_review_items.py:345` 的 `test_diagnostic_code_inventory_has_one_explicit_description_source` 失敗。`_producer_diagnostic_codes()` 掃描大寫字串，額外包含 `WALER_CONTACT_GEOMETRY_POLICY`；該名稱位於`dxf_import/waler_contact_face.py:52`的policy常數及`:2015`的export清單，catalogue未包含它。

[diagnostic-baseline-check.json](evidence/apply/diagnostic-baseline-check.json) 驗證測試、catalogue及其全部producer來源，均與**本輪Apply修改前manifest**的SHA256相同；dialog.py不在該test的producer paths。這是已存在的static inventory不一致，與本次visibility改動無關。沒有為通過測試修改recognition、policy、diagnostic catalogue或assertion。

建議以獨立且明確授權的diagnostic inventory工作修正來源清冊／非訊息常數分類，再重跑這項測試及相關catalogue檢查；不能在本change偷偷增加ignore或把policy常數當真正診斷碼。此failure未被接受為封存例外。

### SUGGESTION

無。

## Blocking與archive判斷

本change產品行為與Strategy A無新增Blocking，實作驗證涵蓋全部F1～F7。Repository regression的W1仍未解決，因此**目前不宣告具備全綠archive條件**；需修復或由使用者明確決定其處理後再進入封存review。即使後續核准archive，也仍需按專案流程同步delta main specs及驗證；本輪沒有執行這些動作。

## 使用者30項回報索引

| 項次 | 內容 | 結論 |
| --- | --- | --- |
| 1 | Phase1 baseline | 新契約58 tests；fresh Y1A32操作、matched before32操作 |
| 2 | 最小implementation | production僅dialog.py，原renderer／scheduler／projection／Pan模組不變 |
| 3 | visibility gate | 私有集中式，僅pending Canvas／request token |
| 4 | effective dirty | 原request一次後讀scheduler.dirty；已FULL才skip舊helper |
| 5 | Role時序 | truth→pending→原dirty→FULL分流→正常render→adopt |
| 6 | Elevation時序 | 同協調，保留自己的projection／options與TEMP_LINE |
| 7 | pre-FULL writes | 1115～1118→0 |
| 8 | FULL次數 | 每次正常純full-route仍1 |
| 9 | Member hits | pending拒用；新FULL／partial重新建立 |
| 10 | Error hits | request立即失效，lazy query須經gate；正常最終rebuild保留 |
| 11 | Candidate／pending | request不清空或重算；保留原資格／IDs與即時計算 |
| 12 | stale click／hover | 先flush最新scene或安全no-op；失敗不改selection／draft |
| 13 | rapid changes | 只採用最新token，其他dirty保留，舊callback不能清新pending |
| 14 | focus | 最小source／selected／工具例外保留，非選定association各自匹配 |
| 15 | non-FULL | 原partial維持0 FULL、source direct一次；Outline／exclusion控制不變 |
| 16 | active／immediate Pan | 最新target保留；同press採用filter FULL，無額外preparation；release仍1 |
| 17 | lifecycle | not-created／hidden／size／replacement／destroy／failure不認證stale scene |
| 18 | production檔案 | `dxf_import/dialog.py` |
| 19 | tests | 新增visibility_refresh；修改elevation_filter測試fixture與interaction_refresh回歸案例 |
| 20 | Role效能 | median raw total198.98→139.57 ms，單批觀察下降29.9% |
| 21 | Elevation效能 | median raw total211.11→156.53 ms，單批觀察下降25.9% |
| 22 | focused tests | 各phase近端測試OK，詳見上表 |
| 23 | regression | 369中368通過、1既有failure；補充2通過，不宣稱全綠 |
| 24 | strict validation | PASS |
| 25 | implementation verification | 7 requirements／18 scenarios covered；0 missing-behavior CRITICAL、1 baseline WARNING |
| 26 | Role local gate | closed |
| 27 | Elevation local gate | closed |
| 28 | 新增regression | 未發現；W1以before hash證明既存，未隱藏 |
| 29 | Blocking | 產品無新增；repo baseline failure阻止全綠封存宣告 |
| 30 | archive條件 | 尚需處理W1及使用者review；未自動archive／sync |
