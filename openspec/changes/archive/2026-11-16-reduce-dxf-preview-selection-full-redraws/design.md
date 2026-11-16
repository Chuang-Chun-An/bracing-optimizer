# DXF Preview 局部刷新設計

## 閱讀導航

- **P0 現在必讀（3 項）**：方案摘要／決策對照、D1 的分類與矩陣、D3 的 B2 base reuse／guard／資源資格；可先跳過程式定位與量測實施細節。
- **P1 實作前閱讀**：D2／D4／D5、測試與驗收、Architecture Alignment；對照兩份 delta 的 R1～R6 與 tasks Phase 1／2。
- **P2 需要時再讀**：修改圖元登記時看 PreparedPanScene 保存內容與 D4；遇工具 lifecycle 看 D5 與主規格 `dxf-column-association-repair` 的 overlay requirement；量測時看 D6。前一 change 已封存，歷史證據與工程候選算法、Solver、持久化格式可先跳過。

## 方案摘要

採用 B2，保留既有正常 FULL renderer 作最終 correctness reference。合法 R1～R3 local 只改當前 overlay／hits，且 base world／culling invariants 不變時，保留同一份 PreparedPanScene base coverage。完成登記／hits／overlay 更新與必要資源資格檢查後，才採用已證明安全的 guard UI 差異。下一次 Pan 先 flush 待處理工作，直接使用仍有效的 coverage，不僅因 overlay inventory 不同而先做 FULL。

概念流程：`最新 UI 意圖 → 檢查局部條件 → 更新目前 overlays／hits／registration → 重驗 base／資源資格並採用 guard → immediate Pan 沿原 move／mask／delta → release final FULL`。無法證明安全、coverage 不足或合併真實場景更新才正常 FULL／guarded fallback；沒有額外的固定 recovery FULL。

## 決策對照

| 決策 | 選擇與原因 | 規格／任務 |
| --- | --- | --- |
| D1 操作分類 | request 與 flush 雙重檢查，dirty 本身不能證明安全 | R1～R3；tasks 1／2 |
| D2 最小更新 | 構件改選只重建其候選集合；同構件候選只改提示；保留明細去重 | R1～R3／R5；tasks 3／4／5 |
| D3 快取策略 | B2：保留 base coverage；成功 local 後有條件採用 guard／資源資格，overlay inventory 不必逐筆同步 | R4；tasks 2／3／4／6 |
| D4 hits／圖層 | 依集合維護、沿 renderer 登記與既有層序 | R5；tasks 3～6 |
| D5 工具相容 | 只縮限 idle pending；專用 repair overlay 已 local，不重寫 | R3／R5；tasks 5／6 |
| D6 驗收與停止條件 | counts 加真實 UI total，另揭露 next Pan；R1 假設錯即停止擴張 | R6；tasks 1／6／7 |

## 背景與白箱證據

動機見 [proposal.md](proposal.md)「Why」。以下檢查的是本輪開始時的 **工作樹**，包含使用者既存修改，不以 HEAD 或前一 change 的設計敘述代替 current code；本輪未執行／修改 production 或測試。時間數字是使用者提供與既存量測，並非本輪新實測，實作前仍須配對 baseline。

初次 planning 的一致性 review 曾偵測到外部操作封存前一 change 並同步 detail／Column／cursor 主規格及開發歷程。當時已重新讀取 member／Column 主規格，在本 change 的 member delta 補完整 MODIFIED detail requirement，僅將 FULL 保留條款條件化；沒有修改外部變動。這是既有規劃背景，本輪 B2 修訂不修改 main specs／archive／docs。

後續唯讀審查已確認 B1 的「overlay inventory 不同就使整體 reuse 失效」過度保守，使用者確認改採 B2。現有 `covers` 只讀 facts／ready，`visibility_changes` 只遍歷 base groups，`current_member_hits` 使用原 base／scale；Pan 依 tag move 當前圖元，每幀刪建 axis 本來就不維護完整準備清冊。記憶體內 consumer 檢查亦支持這個區分；上一輪原生 Tk 補驗因 Tcl 初始化失敗未完成，不能當成端到端 B2 已驗證。本輪只修訂規劃。

### 直接檢查的責任與位置

| 程式／測試 | 本次確認的事實 |
| --- | --- |
| `preview.py:45` RenderDirty；`:91` RenderScheduler | 11 個非零 flags；before_request 在 OR 合併之前執行；idle 合併；純 PAN 使用既有 8 ms；flush 不可巢狀繪製 |
| `preview.py:196` PreviewScene；`:249` PreviewRenderer | native IDs 與 source／component／candidate／selection／temporary indexes；create 經 `_register`；清層只清該層相應索引 |
| `controllers.py` SelectionController | member 改選同時發 CANDIDATE_LAYER；候選 idle 與 pick 完成都發 CANDIDATE_SELECTION，但後者 mode 回 idle；pick begin／cancel 發 CANDIDATE_LAYER |
| `dialog.py:6397` `_select_member` | clear_problem 清 focus；同步 panel 並存單輪去重標記；refit=True 明確清 bounds 並 request FULL；一般清單 caller 在 `:6304` 傳 refit=True |
| `dialog.py:6485` `_select_candidate_point` | 可先 recenter；pick_start／pick_end 完成後回 idle，不能與 idle 純選取混為一談 |
| `dialog.py:7282` before；`:7447` flush | prepared 下 layer／selection 先升 FULL；TEMP_LINE 只在 active／final pan 視為 scene change；Pan target 由中斷與 FULL\|PAN 保留；flush FULL 優先 |
| `dialog.py:7559` 附近 rebuild；`:8100` members；`:8271` candidates | 正常 full 會預載、mask、建立 hits；base visibility 不讀 selected member；candidate 只按 selected component 及 mode 篩選，未做 viewport culling |
| `dialog.py:8460` selection／`:8610` temporary | association 線只在 selection layer；pending 線使用目前 candidate store，沒有正式 mutation；局部 selection 自行 tag_raise，但沒有完整恢復所有層序 |
| `dialog.py:6823` error stamp；`:6881` error rebuild；`:6954` endpoints | error 命中依 transform／generation／result／review／visibility；pending endpoints 即時計算，沒有獨立持久 hit collection |
| `candidate_points.py:92` store；`review_workflow.py:949` 等 | store 是 canonical lookup；可在同一物件原地 rebuild，故只比 id(store) 不足以識別資料更新；Dialog `_sync_review_workflow_state` 已中斷 Pan、清來源 hits |
| `tests/test_dxf_preview_pan.py` | `test_each_scene_dirty_invalidates_pending_pan_without_losing_other_updates` 保護 active Pan 合併；`test_idle_hover_does_not_discard_coverage_or_force_first_pan_rebuild` 保護普通 hover |
| `tests/test_dxf_preview_pan_prepared.py` | facts／mask／member hits 同 predicate、budget／ratio、direct visibility 不露預載、工具及正常 renderer 比對、失敗不安裝 partial coverage |
| `tests/test_dxf_preview_interaction_refresh.py` | mouse／list／programmatic 明細去重、hidden、coalesced rows；Column current draft／clear／replacement／apply／cancel／destroy／prepared IDs |
| `tests/test_dxf_review_layout.py`、`test_dxf_preview_visibility.py` | 清單 refit／焦點與 hidden 矩陣、CornerBrace 工具 lifecycle、顯示資格與候選例外 |
| `tests/test_dxf_input.py:2890` 附近、`:3000` 附近 | controller 的 idempotence、pending／formal 分離、candidate tree generation、scheduler reentrant 合併、清候選層保留來源／工程 IDs |

### 三類更新與最終產品判斷

| 操作 | 分類／本輪判斷 | 原因與不能略過的差異 |
| --- | --- | --- |
| canvas／programmatic member selection，refit=False，原 focus 已空且基礎資格不變 | A，可 local | member 標籤與 base member styles 不依 selected ID；association／candidate／端點是獨立提示；不需要來源或工程圖元重建 |
| 一般 member list selection | 視野改變，保留 FULL | caller 固定 refit=True；不可取消原清單定位。若未來有明確不 refit 的清單入口，才按 A 條件判斷，不能改現有入口 |
| member selection 清除非空 focus／改來源例外 | B，保留 FULL | `_select_member(clear_problem=True)` 會清 focus，來源可見性與 error hits 可能改變；focus members 亦影響工程層附加樣式 |
| hidden role／跨高程 selection highlight，無新 refit／source focus | A 的最小 overlay 可保留，但不擴張 scope | selected line 可不受 base filter；只保留現有例外，不產生基礎標籤／命中。若含來源資格改變即 B |
| 同一 member、idle、既有 CandidatePoint、無 recenter | A，可 local | 只變 selected／preview candidate 及列／detail；位置、mode 與 candidate base membership 不變 |
| pick 中點選候選後回 idle | B，保留 FULL | `_candidate_visible_in_preview` 依 valid_for 與 mode，回 idle 可能新增先前隱藏候選 |
| begin／cancel pick | B，保留 FULL | mode 轉換改 candidate display／hit eligibility；即使某個 fixture 所有點均合法，也不特例降級 |
| idle pending swap／restore／cancel | A，可 local | 正式端點不變；若操作從 pick 模式退出則轉 B，不能只看方法名 |
| candidate store 新增／移除／重算／CAD 讀取 | C，保留 FULL／失效 | 即使通知只有 CANDIDATE_LAYER，也不是選取；canonical data 可變，store identity 可不變 |
| role／elevation／source outline／focus | B，不優化 | 可改基礎顯示、來源命中或 prepared normal state |
| 正式 apply／withdraw、result／revision／coordinate／size／scale／來源變動 | C，不優化 | geometry、transform、world membership 或正式關聯真相變更 |

### Dirty → FULL_SCENE escalation matrix（所有現行 flags）

下表「原局部路徑」指 current code 的非 M2 分支，不宣稱本輪曾執行歷史版本。`SOURCE_LAYER` **不存在**，目前來源相關通知為 SOURCE_STYLE／COMPONENT_LAYER／FULL_SCENE；NONE 不會進 before hook。PAN 複合 dirty 在 hook 最前面直接返回，既有 caller 自負 FULL\|PAN 語意。

| Flag | request owner／操作 | 原局部路徑／非 M2 | 目前 M2 升級與保護原因 | 本輪 FULL 或 local／最小更新與下一次 Pan |
| --- | --- | --- | --- | --- |
| FULL_SCENE | `_draw_preview`、refit、focus、coordinate、result refresh、Map／Configure、tool apply；release FULL\|PAN | `_rebuild_preview_scene` 重建全部 | 本來即 FULL；保護 viewport、world/source/candidate membership、IDs／hits／層序 | 保留；重建後才安裝新 coverage／guard |
| SOURCE_STYLE | `_source_exclusion_render_dirty`、`_refresh_pending_source_visuals`；來源排除／待排除樣式 | 依 handles 刪畫 source／text，重投 visibility 及 error hits；helper 自己也有 M2 FULL 防線 | 是；來源 native IDs、normal state、source visibility、culling mappings 可能變 | 不放開；沿原 FULL／一般路徑。前面 local 保留 coverage 不代表來源變動可穿過 guard |
| COMPONENT_LAYER | role／elevation、source exclusion effects、candidate 正式 apply、formalize／result 更新 | 刪畫工程層、member hits、selection；helper 亦有 M2 FULL 防線 | 是；工程 IDs、culling group、member hits、資格／樣式 | 不放開；與任何 local 合併時由 FULL 優先 |
| CANDIDATE_LAYER | `select_component`、pick begin／cancel、CAD 新候選、正式 result refresh | 重建目前 component 的 candidate layer／candidate hits；必要時重建 candidate tree | 是；舊 candidate IDs 與 prepared item inventory 失配；也可能改候選資格 | 僅 R1 的穩定正式資料＋idle member 改選可 local；換該構件候選層／hits，檢查 live 資源資格後保留 base coverage。其餘模式／data／未知 caller 保留 FULL |
| COMPONENT_SELECTION | `select_component`、`synchronize_formal_member`、source effects、formalize | 更新 selection／association，保留或補必要完整 panel | 是；selection native state／association ID、prepared guard 及 index 可能 stale；不代表 member geometry 必變 | 僅 R1 local；改 selection／association／端點與 UI，保留 member／error hits，成功後採用 guard、保留 base coverage。正式同步與 focus 改變不降級 |
| CANDIDATE_SELECTION | select／preview candidate、pending swap／restore／cancel、pick、formal synchronization | selection marker、候選 rows／detail、必要 TEMP_LINE | 是；native overlay state／ID、selection guard、可能 eligibility | 僅 R2／R3 local；保留 base coverage、目前 candidate hits 並有條件採用 guard。mode／data／recenter／正式 mutation 保留 FULL |
| TEMP_LINE | controller candidate hover／pick／pending／selection，常與其他 flags 合併 | 更新待套用線 coords／state | **單獨不因 prepared 升 FULL**；active／final Pan 時中斷，已有位移則加 FULL\|PAN；保護 tool overlay／最新 target | idle 原路徑保留；R3 合併 selection dirty 才有 FULL 改善。合法 R1～R3 local 依 B2 保留 base coverage；普通 hover 不新增失效 |
| HOVER | controller hover component／candidate | 更新 hover／tooltip、候選 tree hover／必要 detail | 不升；active Pan 將 HOVER 移除。既有 unculled overlay 不改 world culling | 保留原行為、原 coverage；不能為統一策略使每次 hover 的下一次 Pan 都 FULL |
| DETAIL_PANEL | controller／material UI refresh／pending 事件 | 更新 candidate detail／action；部分 caller 已同步完整 panel | 不升；不改 Canvas membership 或 prepared facts | 保留；不失效 Pan，也不吞掉真實內容變更 |
| TREE_SELECTION | controller selection、source effects／formalize | 同步 trees，使用 delayed-event 去重 | 不升；UI-only | 保留；不失效 Pan、不轉移焦點 |
| PAN | `_drag_canvas_pan`、release／active dirty 中斷合併 | `_apply_preview_pan` 移動畫面／hits／axis 或請求 FULL | hook 直接返回；guard／coverage／force_full 決定 | 算法／8 ms／release 不改；pending local 先完成，B2 成立直接重用，只有必要失敗才 fallback |

升級原本主要保護 prepared mappings／native IDs 與資格；z-order 與 tool 顯示是 FULL 順便恢復的 correctness，本輪須顯式維持，不能把所有升級都解讀成 world geometry 改變。工具的直接 draw／clear 不經 hook，見 D5。

### PreparedPanScene 實際保存與不保存的資料

| 欄位／映射 | 目前保存的內容 | local 風險與 B2 的處理 |
| --- | --- | --- |
| `item_ids` | FULL 準備時所有 native IDs，包含不裁切 overlays／axis | local 刪建可使 overlay／axis 部分過時；不作當前完整 inventory 或資源證明，也不是 Pan move 清單；不完整同步 |
| `states`／`applied_states` | finish 時 native normal state，及最近 mask 已套用 state | overlay entries 可不同；base groups 所引用 entries 必須有效。visibility_changes 僅處理 base IDs，不使用 stale overlay entries |
| `facts`／`groups`／`flags` | normal renderer observe 的 bounds／prepared 命中、culled-layer items、member component set、目前 viewport mask flags | 合法 A 不改 culled 三層，繼續作下一次 Pan coverage／mask authority，保留 ready；未知差異 fallback |
| `member_hits`／`base`／`scale` | 準備區 member 螢幕線段、基準視野及 scale | 保留並沿既有 mask／delta 更新；不改原 base／scale、不重建原 prepared hit geometry |
| `has_prepared_error_hits` | 是否需在 mask 改變時重建 error hits 的證據；不是 error hit 集合 | local 保留當前 error hit stamp，正式／visibility 改變仍失效 |
| component mapping | groups.components 與 group.items 的 culling 對應 | 不是完整 PreviewScene.item_to_component；A 不動工程層 |
| candidate／overlay／source mapping | **沒有獨立語意 mapping**；只有 item_ids／states，來源 IDs 附於 culling groups | canonical source handles、candidate reverse index、overlay keys 都在 PreviewScene；不可杜撰一份 prepared candidate store |

## 目標與設計邊界

只移除 R1～R3 的不必要 FULL，讓風險集中於可測的顯示更新。重用既有函式，不新增 dirty enum、通用場景圖、renderer execution mode 或多歷史 scene。完整 renderer 及既有 visibility predicate 持續為顯示正確性依據。所有 Tk 操作在主執行緒；production 不呼叫 `root.update()` 或建立巢狀事件迴圈。

## 決策

### D1：只有完整操作能證明 local

新增 dialog 私有、輕量的「上次已完成顯示條件」記錄，用來比較當前結果與畫面，不複製正式資料或第二份 selection truth。至少包含 Canvas／result identity、workflow revision、snapshot／candidate-data 採用代次、已採用 bounds／transform／size／scale、role／source／elevation signature、focus handles／focus members、已畫 component ID／mode、目前 component candidate tuple identity。tuple 是 canonical store 的 immutable points 投影，不 deep copy 全場。`_sync_review_workflow_state`／`_refresh_result_views`、candidate data 採用／重建路徑主動使記錄失效，**即使 revision 或 store identity 剛好未變**；純 UI selection 不呼叫這些路徑。

記錄只在成功的正常 FULL、合法既有 Pan 採用或 local flush 後更新；hidden、失敗、replacement、正式同步不認證完成。它用來證明 base invariants 仍成立，不是另一份正式 truth。成功 local 完成 overlays／hits／registration 及必要資源檢查後，才按 D3 採用 `_pan_guard` 中允許的 UI 差異；這不代表認證完整 overlay prepared inventory。不能在 press 無條件改 guard，也不能刪除 selection／mode guard。私有記錄的 tuple／dataclass 布局是實作選擇，不新增公開 contract。

request hook 先保留所有原 FULL 與 active／final Pan 規則；只有已知 R1／R2／R3 的狀態差異且穩定條件成立，才略過 M2 強制升級，並保留原 coverage。flush 在排程 coalescing 後再次判斷；任何 FULL／SOURCE_STYLE／COMPONENT_LAYER、模式變更、未證明的 CANDIDATE_LAYER／data 更新、revision／focus／view 改變優先保留必要 FULL。前次 local 已採用 guard 不授權下一次任意 dirty，仍須逐次驗證。

member selection 並非無條件 display-only：`_member_is_base_visible` 不讀 selected ID，labels 也不變，但 focus 清除、full fit 的 focus_points／candidate bounds 會變。本輪 **只容許不需 fit、focus 不變**的子集；既有最低聚焦 overlay 不新增來源、label 或 member hits。對「已建立但從未完成 FULL」及 unknown dirty caller 保守 FULL。

### D2：按差異重用既有 renderer

R1：沿 `_rebuild_candidate_overlay` 替換所選構件的 candidate items／reverse index／candidate hits，必要時 CandidateTreeAdapter 重建該構件清單；`_update_preview_selection_overlay(update_associations=True)` 替換 association；`_update_temporary_line_overlay` 同步 pending。來源／工程層及 error hits 不動。保留 `_select_member` 同步明細及 `_selection_detail_refreshed` 的同輪去重，不再次解決上一輪 detail duplicate 問題。

R2：同一 component／idle／candidate tuple 不變時只更新 selected／preview candidate markers、rows／detail／tree 及必要 temporary line，不重建 candidate layer。pick 中選點後回 idle 為 B，必須恢復完整合法候選集合。

R3：操作前後 idle 的 pending swap／restore／cancel，更新必要 markers／line／candidate detail，pending endpoints 仍即時計算。只發 TEMP_LINE 的普通 hover 本來不 FULL，保留原 fast path 與 coverage，不為追求整齊而全部失效。

局部同輪已有 selected member panel 同步時仍更新候選 rows／detail，不能因完整 panel 被抑制而保留舊 pending。直接 controller 呼叫而未同步 panel 的情況沿原 flush 補刷新。

另有一項不能忽略的 FULL 派生顯示：`_rebuild_preview_scene_contents` 的 all_points／focus_points 包含所選構件候選及最小選取點，會影響 full_content_bounds，再影響 `preview_zoom_factor`，即使目前 viewport／scale 不變。R1 要以同一套既有內容範圍計算取得正確縮放讀值（必要時只抽出該小段計算供 full／local 共用），更新角落資訊／axis 對應項目；不重建 source／engineering 圖元或 hits，也不另造較簡化的範圍算法。空內容提示 `_pan_projection_is_empty` 同步採用相同結果。這項掃描／UI 更新計入 total，不因零 FULL 而省略。R2／R3 mode 與候選集合不變時無須重算內容範圍。

### D3：採 B2，保留仍有效的 base coverage

| 策略 | Correctness 與維護 | First Pan／FULL 成本 | 決定 |
| --- | --- | --- | --- |
| B1：每次 local 都使整體 reuse 失效 | 透過正常 FULL 重新取得證據；仍須維護遮罩及 pending 工作 | 下一次 press 固定一次 FULL，有位移 release 再一次 | 拒絕作正常路徑；沒有 base fact 迫使所有合法 local 都重建 |
| B2：base coverage 重用、overlay 用目前 owner | 保留 base facts；只採用已證明安全的 guard 差異及資源資格；不維護第二套 overlay truth | coverage／資源成立時 press 0 FULL，release 1 FULL | 使用者已確認採用 |
| A：完整同步 PreparedPanScene inventory | 要追蹤候選／選取／關聯／temporary／axis 的全部刪建及 state，維護面較大 | 也可省 press FULL，但比 B2 多完整同步成本 | 拒絕，現有 Pan consumer 不需要這套逐筆 overlay 真相 |

#### D3.1：兩種權限及白箱依據

**Base coverage reusable** 表示既有 `facts`、source／auxiliary／engineering culled groups、目前 `flags`、prepared `member_hits`、原 `base`／`scale`、`has_prepared_error_hits` 及 base states 仍對應同一正式結果／geometry／顯示資格與已採用 viewport／transform。合法 R1～R3 不改這些 facts，保留 `ready`、原基準及唯一 scene，繼續作下一次 Pan coverage authority；新目標仍由原 `covers(actual)` 判斷，不代表可無限制平移。

**Overlay inventory** 是 FULL 準備當時的 candidate、candidate highlight、selection、association、temporary 及 coordinate-axis／fixed presentation items 的 native IDs／state 快照。local 後 `item_ids`、`states`、`applied_states` 的 overlay 部分可以與目前圖元不同；這個差異本身不使 base coverage 失效。base groups 所引用的 IDs／states 必須保持有效，不能一併視為可過時。

白箱依據：`covers` 只讀 `facts/ready`；`visibility_changes` 只遍歷 `groups[].items`；`current_member_hits` 使用 groups／flags／原 base／scale；`outside_items` 只讀 base groups。現有 `_apply_preview_pan` 使用 `canvas.move("!coordinate_axis", dx, dy)`，不逐筆 move prepared `item_ids`。目前 Canvas 上登記及 tag 正確的新 candidate／selection／association／temporary world overlays 自然跟隨，axis／固定資訊依原 D4 路徑更新。Pan 每幀刪建 axis 已會使完整 inventory 過時，並非因此就失去 base reuse。

因此不新增兩個正式權限欄位也可實現 B2；不新增 scene graph、move subsystem、第二種 renderer execution mode 或 temporary overlay model，也不向 PreparedPanScene 增加 candidate／selection／association 語意 mapping，不完整同步三份 inventory。

#### D3.2：成功 local 後才採用 guard

1. request 時辨識 R1／R2／R3 候選操作，保留原 coverage；不因合法 overlay 差異呼叫會清 coverage 的一般 interrupt。合併 FULL、Class B／C、active／待收尾 Pan 仍先走原中斷／fallback。
2. flush 執行前後核對 D1 的 base invariants：result／revision／candidate data 採用代次、來源／工程 geometry／IDs／groups、role／source／elevation／focus、Canvas／bounds／transform／scale 均須穩定。候選資料重建即使 store identity 相同也不得採用。
3. 完成目前 overlay／hits／PreviewScene 正反索引與層序，並完成 D3.3 必要資源資格檢查後，才更新 local 完成記錄、採用 `_pan_guard` 中本 change 允許的 member／candidate／pending UI 差異。其他 guard 欄位不得因這次採用而放寬；工具 guard 差異未證明屬該合法操作時亦 fallback。
4. 保留 `_preview_pan_scene_guard` 的 selection／mode 防禦；不得全域移除欄位，也不能在 `_start_canvas_pan` 無條件把 guard 改為最新值。mode transition、focus／visibility、candidate data／正式 mutation 或 partial local 不能藉 guard refresh 通過。
5. `_start_canvas_pan` 在 begin 前先用既有 scheduler flush 最新工作，不建立巢狀事件迴圈。local 已成功採用且 coverage／資源成立便 begin 原手勢，不額外 FULL；若同輪已由 zoom／formal mutation／其他正常 FULL 接手，不再安排 recovery FULL。
6. `_apply_preview_pan` 沿原 target coverage、mask、world-tag move、目前 hit delta、axis 及 release final FULL。普通 hover 不新增準備或失效成本；原本 unavailable／M1 fallback 仍用自己的 coverage 規則，不假造 PreparedPanScene。

#### D3.3：以 live Canvas 做最小資源資格檢查

R1 A→B 的候選數量、關聯或必要 axis items 可能增加；舊 `item_ids` 不能證明 local 後資源資格。任何可能增加 native items 的 local，在認證 B2 reuse 前，以 `len(canvas.find_all())` 等目前 live Canvas 計數及既有 base groups 作最小必要檢查。已證明不增 item 且 base 不變者可沿用有效資格，不必為 marker 移動全量同步 inventory。

沿現有 `finish` 的採用時計數口徑：令 `N` 為目前 live native 數、`G` 為全部 base group items 數、`V` 為這些 groups 依已採用 viewport 正常 predicate 可見的 items 數；`normal_count = N - G + V`。非裁切 overlays 即使 state=hidden 仍按現有 unculled 計數方式計入，不能改用「只算可見 Canvas」美化 ratio。

只有 base group membership／registration 可證明完整、所有引用仍對應目前 Canvas，且 `N <= 5000` 及 `N <= 4 * max(normal_count, 1)` 才成立；等號允許，`N > 5000` 或 `N > 4 * max(normal_count, 1)` 拒絕。未知計數、登記不完整、budget／ratio 不符均不得採用 B2，沿原安全 FULL／一般場景 fallback；不將 prepared 限制擴成普通非 prepared 畫面的全域 item 上限。

檢查只使用 live 計數與現有 base groups，不同步所有 overlay IDs／states、不建立 per-overlay mappings、不改 10%／5000／4x 或原採用時計數語意，也不新增每 motion 的 ratio 政策。失效／未知資源資格不得沿用上次成功結果；私有旗標或計數的實作布局留實作時選擇。

#### D3.4：Mask、fallback 與最小接點

Candidate／selection／association／temporary 及 axis 不屬 `CULLED_LAYERS`；不以 stale overlay inventory 影響 base mask。保留 `facts/covers`、`groups/flags`、`current_member_hits`、`outside_items` 作權威。若實作發現某 local overlay 實際進入 base culled groups，該操作不得直接 B2 放行，停止或 fallback；不能擴充 PreparedPanScene 語意來掩蓋它。

任何 base mismatch、source／focus／visibility、candidate data／mode／world geometry／viewport／scale 改變、coverage 不足、resource qualification 失敗、stale registration 或 local partial/failure，均沿原正常 FULL／guarded fallback。不能證明時不採用新 guard；畫面外預載項目不得外露或可 hit，直到正常 renderer 替換前仍保留已採用畫面的 mask 保護。hide／destroy／replacement 清理或釋放舊場景，不復用舊 IDs／callbacks。

上述真實失敗／變動可撤銷 reuse 資格，但不得在尚未實際替換 native scene 時，讓取消 Pan／snapshot 同步或後續 queued dirty 提早丟失當前 mask、使直接來源 state 投影顯露預載圖元。若暫留該份 mask，它只保護已採用畫面的隱藏狀態，不能認證已改變 base 的新 Pan target；不新增歷史 scene 或第二套 mask model。這個失敗分支與正常合法 local 保留可重用 coverage 明確區分。

最小 production 接點為 `_before_preview_render_request`（合法 local 保留 coverage）、`_flush_render_updates`（成功後驗證及 guard 採用）、`_start_canvas_pan`（先完成 pending，無固定 FULL）與必要的 live 資源檢查 helper。現有 candidate／selection／temporary 函式負責當前投影，`_apply_preview_pan`／`_finish_preview_pan_preparation`／mask consumers 優先保持原流程；不得在 local 後對舊 prepared 重新呼叫 `finish` 或補齊所有 inventory。這些是未來實作接點，本輪未修改 production。

### D4：命中、登記及圖層順序

| 集合 | R1 member 改選 | R2 候選高亮 | R3 idle pending | B／C 或 full |
| --- | --- | --- | --- | --- |
| member hit lines | 保留座標／資格／身分 | 保留 | 保留 | 正常 renderer／Pan 依 predicate 更新 |
| candidate hit points | 只替換新 component 的合法集合 | 保留 | 保留 | mode／store 改變時重建，hidden／removed 不留 hit |
| error-source hit lines／stamp | focus／view／review 不變才保留 | 保留 | 保留 | 對應資格／transform 改變即失效並依原時機重建 |
| pending endpoint hits | 依新 member／pending 即時計算 | 依現狀即時計算 | 用最新 pending 即時計算 | 解析不存在／不合法點不產生 stale target |
| tool-specific hits | 目前三種專用 repair overlay 沒有獨立 hit collection，不新增 | 同左 | 同左 | 既有明確工具入口與優先序照常 |

後續 Pan 更新的是目前實際 hit collections。mask 不變時 member hits 沿原 delta；mask 改變時先由原 prepared groups／member_hits 取得可見集合，再沿 delta 更新。candidate hits 使用 R1 已替換或 R2 已保留的目前集合；error lines 沿原 M1 delta，mask 改變且 `has_prepared_error_hits` 成立才走原 error index 重建。pending endpoints 用目前 state 與 transform 即時計算。stale overlay inventory 本身不構成全場 hits rebuild 理由。

不得為計數而把 pending endpoint 即時計算誤報為全場 rebuild；不得以 stale 版本 stamp 掩蓋座標未更新。候選點超出 viewport 可仍是未做 culling 的原生圖元，但原生裁切以外不能在畫布可操作範圍產生錯誤命中；隱藏／invalid_for 的候選點必須移出顯示與 hits。

所有新增 item 走 PreviewRenderer，清理同步 native／PreviewScene 正向及反向索引。candidate 層用現有 delete_layer，association 依 overlay_key 移除，不刪整層 temporary。沿現有 `PreviewRenderer.LAYERS` 順序 raise：source → auxiliary → engineering → zone（仍空）→ candidate → selection → temporary → coordinate_axis。局部更新在必要新增／刪除後恢復此順序，修正單獨 tag_raise(selection) 可能壓過 temporary／axis 的差異；不只驗 tag 存在，也用 native stacking／正常 reference 比較重疊畫面。

Pan 維持 `canvas.move("!coordinate_axis", dx, dy)`，移動目前符合 world-tag contract 的圖元，不查 prepared overlay inventory。local 新建的 world overlays 必須有正確既有 layer／tags／registration，不能誤標成固定 axis；coordinate-axis／fixed presentation 仍沿原 axis 重畫及資訊更新，不建立新 move subsystem。

pending line 目前用 temporary_line_items 第一筆的既有契約；不得把 Column／Waler／CornerBrace items 清空後錯認為 pending line。若測試顯示新路徑破壞此契約，只做必要的明確 pending item reference 修正，不重寫全部 overlay ownership。

### D5：逐工具判斷與 Column 硬邊界

| 工具／操作 | 現況與本輪決定 |
| --- | --- |
| endpoint edit／candidate pick begin、Esc cancel、pick 選點完成 | mode 改 candidate eligibility，仍 FULL；已有 pending 草稿及新點選來源語意照常 |
| idle endpoint swap／restore／cancel pending | 納入 R3 local；apply 仍正式 mutation／FULL；從 pick 退出不符合 R3 |
| temporary line／association overlay | 納入 R1～R3 的必要更新；普通 hover 原已 local；不能新增正式命中 |
| Waler adjustment preview／變更數值／clear | `_draw_waler_adjustment_overlay`／clear 已直接局部；非 hook 升 FULL 根因。本輪不改 policy，檢查其與 selection／full／Pan 相容；apply 仍 Workflow＋完整更新 |
| Column repair begin／choice／cancel | refresh／draw／clear 已直接局部，不經 RenderDirty hook。保留 current choice、選項唯讀語意與既有清理；不拿它宣稱本次 FULL 1→0；apply／withdraw 仍 FULL |
| CornerBrace repair begin／candidate change／cancel | draw／clear 已直接局部；保持原 plan／candidate 與明確 apply；apply 重建 derived truth，仍 FULL。非本次優化對象 |
| source／error focus | 會改 focus handles、來源繪製／hits 與定位，仍 FULL，不能歸入普通 member selection |

Column 相容性逐項：`column_repair_plan` 固定 subject，`column_repair_choice_var` 是 active draft 唯一顯示來源，requires_review 繼續用既有 disabled 正式選項。局部 member 改選不能更換 active tool subject。FULL 清 scene 後清工具 ID reference，再按當前 choice 重畫並加入新 prepared IDs；clear 同步 native／temporary list／reverse indexes、重複安全且不傷其他工具。hide／unmap 清圖保留 draft；reopen 透過正常 FULL 恢復；replacement 切換前清舊 references，禁止不同 Canvas 數字 ID 碰撞。cancel／close／成功 apply／withdraw／destroy 清 plan／choice／IDs，不復活。只有原 Workflow commit／withdraw 入口可改正式資料，顯示更新不重規劃或提交。

### D6：驗收、失敗與停止條件

Phase 1 先用現有產品驗證 matrix；focused contract tests 包含獨立 normal reference 的畫面／native state／stacking／各類 hits／detail 等價，再逐類放開，不能先把 flags 一次全移出 prepared_changes。

量測沿既有 Y1A fixture 與真實 Tk UI：固定 fixture hash、工作樹版本、畫布大小、bounds／scale、role／source／elevation、selected component／candidate／pending，before／after 對照 total（handler＋同步 UI＋render／Tk drain）、FULL count、按層 native create/delete、overlay updates 及分集合 hit rebuild counts。member／candidate／R3 分開，清單 refit／pick mode 作仍 FULL 控制；同時量 local-only A→B→C 與 selection→immediate Pan→release，candidate 亦同。記 live native 數、資源資格／fallback 原因，不能只看舊 prepared item count。現有 diagnostics 不足的計數可用測試／量測 wrapper，production diagnostics 只補必要欄位，不建立 benchmark framework，不把 handler 排程或 root.update 的測試 drain 時間宣稱為螢幕 FPS。

成功條件：適用選取當下 FULL 1→0、source／engineering native create/delete=0、final screen／hits／detail 等價、正式資料不變。B2 正常 immediate Pan 於 press 前準備 FULL=0，coverage 充分的 sustained Pan 沿現有 M2，release FULL=1；總流程 FULL=1，不將選取成本固定移至 press。無任意 <50 ms 承諾；press／first applied frame／持續段／release 各自記錄時間及 count，coverage／resource／guard fallback 另列且不得從報告刪除。

下列期望不計初始場景，假設已成功 local、resource／guard 成立且拖曳目標 coverage 充分；是未來驗收契約，不是本輪量測結果：

| 工作流 | 預期完成 FULL 次數 | 來源 |
| --- | --- | --- |
| member A→B→C | 0 | 合法 local-only |
| member selection→Pan→release | 1 | 原 release final FULL；press 0、coverage 充分的持續段 0 |
| candidate P1→P2→P3 | 0 | 合法 local-only |
| candidate selection→Pan→release | 1 | 同上，只有原 release final FULL |
| local selection→一次 zoom | 1 | zoom 的原 FULL，不加 recovery FULL |
| local selection→一次正式 mutation 更新 | 1 | 正式更新的原 FULL，不加 recovery FULL |

coverage 跨界或資格失敗造成的必要 FULL／重建 attempts 必須另外報告次數及時間，不強行維持上表正常樣本的 count。

失敗處理：local gate／base invariant 無證據、focus／visibility／candidate data／mode／world geometry／viewport／scale 改變、resource 失敗、registration／base mask 不一致或合併真實變動 → 原正常 FULL／guarded fallback，不以 guard refresh 放行；新 target coverage 不足沿原 recenter。local／必要準備途中失敗 → 不更新完成記錄、不採用新 guard／partial coverage，清理該次不完整 references，由正常 FULL 恢復索引與 hits。不可顯示則保留最新 UI 意圖、延後 Map；Canvas 已銷毀不再呼叫。正常 FULL 也失敗則安全結束互動、保留正式 state 並沿既有錯誤路徑處理，不無限重試、不留可命中的部分 scene。不新增 transaction renderer，也不把僅 overlay inventory 不同誤判為 base 失效。

若 R1 的來源／工程 membership 或 focus 假設被 focused tests 推翻，停止後續 candidate／tool 縮限，回到使用者 review；不放寬規格、改工程規則或為維持 throughput 引入 A framework。

## Architecture Alignment

沿用 `docs/ARCHITECTURE.md` §3.1／3.6／state ownership 與 `docs/WORKFLOW.md` §5.2 的既有架構，不改 Architecture 本身。DXF Presentation（dialog／preview／preview_pan／controllers）擁有 selection／viewport、可丟棄 scene／mask、排程與命中投影；`DXFReviewWorkflow` 擁有正式 result／revision／repair decisions，CandidatePointStore 是 lookup 真相；Domain／Algorithms 不依賴 UI。

資料 owner 不變：SelectionState 是 selection／pending 意圖、Column choice 是該工具 draft；PreviewScene 與既有 runtime owners 索引目前 overlays；local 完成記錄只記成功採用條件，guard 按 D3 採用已證明安全的 UI 差異。PreparedPanScene 主要負責 base coverage／mask／member hit facts，不成為目前所有 native overlay 的逐筆真相。診斷／量測只觀測相同路徑，不建立另一套 eligibility 或跳過明細。recognition、validation、Solver、手動工程編輯與 persistence contracts 不變，無新增正式 owner 或第二套 overlay model。

## 風險與取捨

- local overlay inventory 過時被誤當成 base 失效 → B2 保留仍有效的 facts／groups／flags／base states；不清 coverage，測直接 visibility 投影、正常 immediate Pan 及正常 FULL reference 等價。
- store 原地更新而 identity 不變 → snapshot／candidate 採用主動失效，flush 重驗，不只比 store id。
- guard 被無條件更新掩蓋 B／C 變動 → 成功 local 後重驗 base、registration／hits／資源資格才採用允許的 UI 值；保留 selection／mode guard，press 不重設它。
- pending local 與第一步 Pan 競爭 → begin 前先 flush，符合 B2 直接重用，不在 motion guard mismatch 後讓使用者重按。
- 新 member 候選較多使舊 inventory 低估資源 → live N／既有 groups 重驗 5000／4x，等號與超界皆測，未知或失敗保守 fallback。
- 只量 selection 隱藏 fallback／Pan 成本 → R6 分列 local-only、immediate Pan 及所有 fallback；不宣稱全部工具／所有 member selection 都加速。
- partial update／stale IDs／層序 → 完成記錄只在成功後採用；native reference 與 lifecycle contract tests，失敗走正常 FULL。
- 目前主規格的 detail requirement 寫保留 selection FULL → 本次 member delta 以完整 MODIFIED requirement 將此條件化，保留原五個 scenarios 與全部去重行為；Column 主規格不變。只寫新 delta，不改 main specs／前一 archive，避免把兩條衝突規則留給 implementation 自行決定。

## 測試與驗收

實作時先最接近測試，再相鄰回歸；本輪僅規劃，不執行測試或產生實作。

- R1：A→B／same／rapid A→B→C，canvas／list refit control／programmatic，hidden／not-created，selection 後 Pan／full／replacement；比較 source／member IDs、candidate hits、角落縮放資訊及最終 detail，包含遠端候選點改變正常內容範圍的案例。
- R2／R3：同構件 idle 既有點、高亮、pending swap／restore／cancel；pick begin／cancel／complete、候選移除／原地 store rebuild／recenter 保留 FULL，hidden／invalid_for 點不可 hit。
- R4：local 前後 base prepared facts／groups／flags／base／scale／member hits 等價、overlay IDs 可變且由 tag move、完成或未 flush 即 Pan 無額外 FULL、release 仍一次；ready／unavailable、live budget／ratio 等號與超界、unknown registration、coverage 不足、guard mismatch、一般 hover、active／final 合併，皆比正常 FULL。local→zoom／formal mutation 不加 recovery FULL；resize／replacement／hide／destroy 保留原 lifecycle。
- R5：Column current draft／requires_review／clear twice／other overlays／apply／withdraw／cancel；Waler／CornerBrace 既有 begin／option／move／cancel／apply／full／Pan／reopen／destroy 相容。option 與 move 只測各工具實際有的 UI 操作，不新建工具能力。
- 既有 suites：`test_dxf_input` 的 controller／scheduler／layer tests、`test_dxf_preview_interaction_refresh`、`test_dxf_preview_pan`、`test_dxf_preview_pan_prepared`、`test_dxf_preview_pan_gui`、`test_dxf_preview_pan_invariants`、`test_dxf_review_layout`、`test_dxf_preview_visibility`、`test_dxf_preview_elevation_filter`／`gui`、`test_dxf_review_workflow`、`test_dxf_waler_contact_adjustment`、`test_dxf_corner_brace_repair`、`test_dxf_module_boundaries`。正式隔離測試重用真實 Workflow serialization，不能只用空 mock。

## 相容性、遷移與回退

無 API／檔案格式／schema／persistence migration，不保存 local stamp／prepared mask 到偏好、Project 或 paused Review，不跨 live session 復用。預期 production modules 見 proposal Impact；不改 candidate／recognition／Solver 工程核心。實作回退只撤本 change 的局部放行，恢復保守 escalation，不覆蓋使用者既存修改。未改長期正式 truth；實作後僅如有需要記錄顯示快取說明。

## 尚未決定事項

無產品 Blocking，使用者已確認 B2。私有完成記錄、guard 採用及最小資源檢查 helper 的名稱／資料容器留實作時選擇，不影響 R1～R6 或 D3 決策。端到端 native UI／實機時間及操作頻率仍待未來 implementation verification，不把唯讀 consumer 分析視為已完成產品驗收；本輪 planning 修訂完成後停止。

## z-order attribution and refinement（2026-11-16 implementation note）

使用者於 B2 apply 與唯讀歸因後授權本項收尾；以上 planning 歷史與原始 B2 數字保留。R2／R3 已通過既有 local 分類，且 selection／temporary helper 只改現有圖元的 coords／state／文字時，保留既有 native stacking，不再全層 raise。僅由當次 flush 傳入選項，不保存 z-order cache。`_ensure_preview_overlay_items` 回報該次是否補建；補建、association 更新、其他 caller 或不明結果仍完整 restore。R1 candidate replacement、Canvas replacement、FULL／fallback 沿原排序路徑。

不改 D3 的 qualification／registration／reverse indexes／live count／5000／4x／guard adoption／stamp／coverage／mask，也不改候選資格或 release final FULL。先驗 native stacking（含重疊、repair 與其他 temporary items）、hits、immediate Pan 及結構控制，再依相同 Y1A 條件三輪配對重測；correctness 失敗只撤此次小修，保留 B2。驗證與新數字另記 verification，不改寫歷史證據；完成後不再擴張優化。

## B2 Planning consistency review（2026-11-15）

- proposal／D3／R4／R6／tasks 統一為 B2：成功 local、base／guard／資源資格成立且 target coverage 充分時，press 前不額外 FULL，release 保留一次；不再要求合法 local 後固定 next-press FULL。
- base authority 與 overlay inventory 權限分開；允許 overlay IDs／state 不同，不完整同步 inventory、不增加語意 mappings／scene graph／renderer mode；Strategy A 仍拒絕。
- 全部 11 個 dirty flags 的目標處理已同步；Class B／C、list refit、pick mode／candidate data／focus／visibility／formal mutation 保留 FULL／安全 fallback。
- guard 僅在 local 成功且 base／hits／registration／資源檢查完成後採用允許的 UI 差異；不刪 selection／mode guard、不在 press 無條件刷新。
- 10%／5000／4x／8 ms／release 不變；live N 與現有 base groups 的採用時計數可核對，不能用 stale item_ids 證明資源資格。
- member→candidate→idle pending sequential gate、R1 假設不成立停止、Column lifecycle、full_content_bounds／角落資訊與正常 FULL correctness reference 全部保留。
- 兩個 capability／兩份 delta 路徑一致；6 個 ADDED、1 個完整 MODIFIED requirement，共 42 個 scenarios；既有 detail 的五個 scenarios 保留，R1 適用條件不變，member delta 只同步 immediate-Pan 交叉契約。
- `openspec validate reduce-dxf-preview-selection-full-redraws --strict` 通過，4/4 planning artifacts 齊全；文件連結可解析，24 個 implementation tasks 全部未勾選。這些是 planning 檢查，不代表 implementation／native UI 已驗收。
- 本輪只修訂 proposal、design、local-refresh delta、member delta 的必要交叉引用與 tasks；前後檔案雜湊比對範圍與結果另見本輪回報。不 apply、不執行 implementation tasks，不修改 production／tests／main specs／其他 changes／archive／docs。
