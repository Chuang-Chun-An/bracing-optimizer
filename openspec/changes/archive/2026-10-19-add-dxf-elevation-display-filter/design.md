# DXF 高程顯示篩選設計

## 閱讀導航

| 優先級 | 文件與段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文件「方案摘要」「決策對照」 | 先掌握單一正式高程來源與純畫面篩選。 |
| P0 現在必讀 2 | D1、D2、D5 | 保證不改清單、不建立第二份工程資料，且畫面與命中一致。 |
| P0 現在必讀 3 | D3、D4 | 理解來源對應及跨高程最小定位例外。 |
| P1 實作前閱讀 | D6、「Architecture Alignment」「驗證策略」；[delta spec](specs/dxf-review-layer-visibility/spec.md)；[tasks.md](tasks.md) | 接上控制、session、snapshot 更新與驗收。 |
| P2 需要時再讀 | `docs/ARCHITECTURE.md` §3.6、§6；原 visibility spec；`dxf-review-preview-error-selection` | 查舊工具／命中契約；可先跳過 Solver、材料與工程連接 change 的設計。 |

## 方案摘要

沿用 `DXFReviewWorkflow` 的唯讀 snapshot，將目前構件及合格來源候選的實際高程投影為 Preview 可見集合。高程 owner 已解析來源與 canonical assignment 的綁定，Presentation 不重做解析，只持有當次單選模式與可失效的投影。基礎內容須先通過原繪製資格，再取角色、外框及高程條件的交集；原選取／focus／工具提示獨立套用最小例外。所有圖面繪製、fit 與 hit index 共用此投影，清單不接入它。

```text
Workflow snapshot + current result + session elevation choice
    --> pure visibility projection
    --> existing render eligibility + role/source controls
    --> base drawing / labels / visible source / hit index / fit

existing selection and active tool --> minimal existing overlays
existing lists --> existing selection flow (no list changes)
```

「基礎內容」是不含選取／修補暫時提示的一般圖面；「來源對應」是目前工程構件明確持有的來源 handle／既有 provenance，不是按位置猜測的連接；「投影」是隨 snapshot 可重建的顯示資料，沒有工程寫入權。

## 決策對照

| Decision | 選擇及原因 | 拒絕的替代方案 | 對應規格／任務 |
| --- | --- | --- | --- |
| D1 | 當次型別化單選值，查目前構件與來源候選的實際 mm，沿用 owner 已解析的 reading | 用顯示文字／組歷史當工程值、漏掉來源候選或自行補零 | 單選 Requirement；tasks 1 |
| D2 | 既有 eligibility 後取顯示條件交集，參考內容豁免高程 | 修改 result 集合或沿用清單 filter | 參考內容／清單不變；tasks 2、4 |
| D3 | 優先讀明確來源候選，再以目前構件 provenance 補足來源對應；共用來源取匹配聯集 | 只索引正式構件、每圖層一個高程、另建 owner 解析器 | 工程來源 Requirement；tasks 1、2 |
| D4 | 沿既有選取與 focus，只畫最小例外；關聯另驗高程，失效 member hover 只在圖面遮蔽 | 整組關聯繼承例外、等滑鼠移動才移除 hover、修改清單 handler | 跨高程定位 Requirement；tasks 3.1、3.2 |
| D5 | 繪製與命中共用投影，透過原 scheduler 的純圖面 flags 更新 | 用 selection／hover flags 間接刷新清單、另建刷新流程 | 互動／清單不變；tasks 2、3.4、4.1 |
| D6 | 控制置於 Preview 顯示區，session-only，不改保存格式 | 寫入 Project、記住跨檔案高程 | 單選／生命週期 Requirement；tasks 2、4 |

## 背景與現況證據

需求動機見 [proposal.md](proposal.md)「Why」。已閱讀的實作提供以下整合點：

- `DXFReviewSnapshot.elevation_values` 以 `(role, member_id)` 提供 `MemberElevation`，現在涵蓋目前構件及 `source_member_catalogue` 中的來源候選。`MemberElevations.reading()` 已透過 `source_bindings` 解析唯一 owner，並將碰撞、移組、缺值與非 active 狀態投影為不可用；顯示層不得自行重建這套規則。
- `elevation_subjects()` 會附加 `catalogue_only` subjects；Importer 以 `source:<identity>` 形式為清冊物件建立當次 ID。這是既有資料，不授權 UI 解析字串猜來源；索引需讀清冊物件的正式 role、ID 與 source handles。
- `initialize_fresh_subjects()` 只在既有全新匯入流程建立零值。續作、舊檔及 changed-source recovery 缺值不補零。Domain formatter 與 `MemberElevation.is_set` 可直接沿用，高程不在 geometry dataclass。
- `dialog.py._sync_review_workflow_state()` 採用新 snapshot 並使錯誤命中失效；現有 `_member_is_base_visible()` 只套角色，`_visible_preview_source_geometry()`／`_visible_preview_source_texts()` 處理來源開關與聚焦。
- `_eligible_preview_member_styles()` 與 `_preview_member_styles()` 已區分原繪製資格及顯示；Column 另有 section-reference 繪製路徑，必須保留其參考顯示。
- `_update_source_layer_visibility()` 目前依 Canvas 角色 tags 切 state；只改 member predicate 會遺漏來源。`ErrorSourceHitIndexStamp` 的既有 stamp 含角色／focus／result，但未含高程值及所選模式，不能只憑 result identity 判斷。
- `_has_visible_preview_content()`、`_rebuild_preview_scene()`、`_zoom_extents()` 各讀可見內容；`RenderScheduler` 的 flags 也包含清單／detail 範圍，不能為方便重建整個 UI。
- `_flush_render_updates()` 即使沒有 `TREE_SELECTION`，收到 `COMPONENT_SELECTION` 仍會呼叫 `_update_selected_member_panel(rebuild_candidates=False)` 並更新候選列；`HOVER` 會呼叫 `_sync_candidate_tree_hover()`。相對地，`COMPONENT_LAYER` 的 `_rebuild_engineering_member_layer()` 已直接重投影 selection overlay，可重用這條純圖面路徑。
- `_update_preview_selection_overlay()` 目前直接繪製 `hovered_component_id` 與 Strut／Column／Beam 的 associated overlays，未依新高程條件篩選；這兩條旁路須明確納入 D4。
- 現有 `tests/test_dxf_preview_visibility.py` 有 fake canvas、角色控制、來源篩選、focus、命中與本機偏好測試，可延伸相同測試方式。
- 高程 `_commit_elevations()` 現在會走 staged 重新辨識／關係重驗，替換 world/result、來源整合、候選、diagnostics 與確認。Dialog 的個別／批次入口會同步 snapshot；同步本身沒有保證已重建全部來源 Canvas items，不能假設換選項加 `COMPONENT_LAYER` 足夠接住真實工程改值。

2026-10-19 整合檢查：`enforce-same-elevation-connections` 41/41 tasks，尚未 archive；長期文件已更新，主高程 specs 尚待該 change 同步。詳見 proposal「目前整合基線」。已封存的單支重算、成果失效與主畫面驗證功能不改本 Preview 邊界，也不授權增加主畫面控制。

這些為本次閱讀到的現況，並非本功能已完成或既有全部測試已通過。工作樹已有其他變更；實作時須以當時版本接合，不回退或覆蓋它們。

## 設計目標與非目標

**目標**：將同一可見性判定接到既有 Preview 邊界，使篩選、來源、標籤、命中、fit 與聚焦一致，且所有清單與工程資料路徑完全不接收高程篩選參數。

**非目標**：不把大型 Dialog 重構為新框架、不增加持久化狀態、不修改 Workflow command／辨識／Domain／Solver、不重新設計清單或其事件。高程變更本身的提交、成果失效與工程關係由原功能及其他 change 負責。

## 設計決策

### D1：使用 snapshot 的有效實際值，單選值與顯示文字分開

Presentation 持有 `all`、`unset` 或 `exact(value_mm: int)` 的型別化狀態；不以任一數值當全部／未設定的 sentinel，也不以 combobox label 反向解析正式資料。小型純 helper 可置於 `dxf_import/preview_visibility.py`，輸入目前 result、唯讀 elevation map 與選值，回傳選項、member predicate 及來源索引；不依賴 Tk、不呼叫 Workflow mutation、不在 package root 增加 API。

五類適用構件由實際 result collections 列舉，來源候選另由同一 result 的 `source_member_catalogue` 列舉；都依明確 `(role, id)` 查 snapshot。選項使用目前未排除、適用對象的有效值去重；不能因 catalogue-only subject 尚無正式 member 就丟棄其值，也不能將 owner 與 alias 計為兩份獨立 assignment。只有 `is_set` 的值屬數值選項，其餘屬未設定。新建零值、來源碰撞／恢復及合併綁定全照既有正式 reading；顯示層不初始化、不解綁、不恢復舊值、不從原始 records 讀取待確認數字。歷史組值只留給既有高程輸入功能。

數值選項從小到大排序且去重；全部、未設定固定存在。當前 exact 選值已無匹配時，將該選值保留為單一當次項目，直到使用者另選；不把它當作構件值或寫回 metadata。拒絕消失時自動改全部，避免畫面突然混入其他高程。

### D2：保留 result／清單，只縮小 Preview 基礎內容

基礎工程 member 的 predicate 為：原 eligibility AND role visible AND elevation match。Column 不套 elevation match；diaphragm wall／auxiliary 來源亦豁免高程，仍由原角色／外框資格決定。標籤、error 色彩及焦點之外的工程樣式必須取同一集合。

不得為篩選建立被裁切的 `DXFImportResult`、改 ReviewItems、改確認、重新辨識或把篩選傳入 tree adapter。清單的建構、資料來源、欄位、篩選、排序、版面、selection handler、鍵盤／scroll 路徑均不改；既有工程命令導致的刷新照原流程，只有 Preview 增加讀取最新 snapshot 的投影。高程選單是 Preview 控制，不是清單新增篩選。

原角色「全部顯示／隱藏」只改九個開關；`N/9` 繼續只計角色值。篩選回呼不得呼叫批次角色操作、清單刷新或取消工具。

既有「工程構件與來源外框使用一致的角色篩選」Requirement 及其完整 scenarios 同步列於 delta 的 MODIFIED 區段：角色、外框是基礎顯示的必要條件，五類適用內容還須通過高程；「全部」則保持原效果。六項 ADDED Requirements 定義新行為細節，兩者共同構成 apply／後續 spec sync 的契約，不依新增文字默示覆蓋舊 scenario。

### D3：來源用目前 provenance 建立多值索引

按目前 result 的明確 provenance 建立來源顯示索引：先使用 `source_member_catalogue` 的 `(role, source_member.id, source_handles)` 對應，並從 snapshot 取得已由正式 owner 解析的 reading。某來源已有這種對應時，它的無效 reading 必須維持未設定，不能另向包含更多 handles 的 canonical member 借值。沒有清冊對應的來源，才用目前 member 的明確 `source_handles`／既有 geometry、text provenance 補足。重用既有 normalize／role classification；來源 eligibility 與兩組圍令 display key 仍沿原 owner，不依名稱、ID 字串格式、圖層高程或 XY 鄰近查找。

單一不可分割來源明確對應多個適用對象（例如 paired Beam slots）時，對該對應集合取匹配聯集，來源只繪製一次，member 軸線仍各自篩選。只存在於清冊但已有有效 reading 的工程候選，仍可在具體高程下按原資格顯示來源幾何；不能只因不在正式 member collection 就視為未知。既無清冊也無目前 member 能提供有效對應的來源，才依未設定／原 focus 規則處理。

已整合來源與 canonical member 的共值、明確來源改值後的分離，都是 `MemberElevations`／Workflow 的既有行為。helper 不遍歷 `source_elevation_bindings` 來推導自己的 assignment，不用 source handles 包含關係自建 alias，也不複製 canonical 值到 constituent。只消費最新 snapshot 的 resolved readings 與最新 result provenance；每次來源分離／重新整合後整批失效舊索引，避免 ID 重用或 owner 改變時套到舊值。

來源幾何、文字、diagnostic drawing、可見來源查詢、source-style 切換及錯誤 hit index 全部使用此索引與相同 predicate。不得只改 draw-time 過濾而讓 Canvas tag visibility 把非匹配外框再次開啟。無直接且有效來源對應的證據留在未設定／原 focus，不為它建立工程假資料。

### D4：使用既有 selection／focus／工具投影顯示最小例外

不改清單的選取流程、狀態同步或定位入口。在 Preview selection overlay 處，讓仍具 eligibility 的選定 member 即使不匹配高程也可被高亮；問題來源只採現有 `focus_handles`，不把問題所有引用對象或同高程其他 member 加入基礎集合。解除／切換後照原 overlay 清理流程重投影。

`_update_preview_selection_overlay()` 的 `associated::` overlays 不繼承選定構件的跨高程例外。關聯 Beam／Strut 等適用對象須各自通過高程 predicate，才沿原角色、render eligibility 與工具契約顯示；中間柱依原無高程參考規則。切到「全部」時不改原關聯顯示行為。高程切換須清除上一輪 associated items 再按當次條件重建，不只處理 selected-component 線。

構件 hover 不是 focus 例外。在純 Preview overlay 投影中，若 `hovered_component_id` 目前不符合基礎可見性，對 hover line 與 component tooltip 一律使用「沒有可見 hover 對象」，立即隱藏它們；不得只清 hit index 後等下一個 mouse-motion event。此處遮蔽輸出，不修改清單 hover／選取，也不經 selection controller 發出清單同步。若它同時是選定構件，仍可保留合法 selected overlay。候選點 tooltip／工具提示沿既有 active-tool 契約，不因移除構件 hover 被取消。

既有工具已合法提供的候選、起終點與修補暫時線，繼續使用原工具 eligibility、命中身分及優先序；不要以高程篩選改候選清單或取消工具。overlay 不寫回選值、角色或高程；不讓 excluded／ignore／其他不具繪製資格內容藉 focus 復活。選取不自動改選高程，原定位操作如原先有明確定位／fit 需求則維持該操作契約。

### D5：同一顯示投影驅動重繪、命中及 fit

純高程顯示切換採用以下固定路徑，不另建 scheduler 或修改清單事件：

1. 更新當次型別化選值，使 visibility projection 與錯誤來源 hit index 失效，透過共用 predicate 更新來源 Canvas state。
2. 若目前工程幾何與來源 scene 仍對應同一正式 snapshot，沿原 scheduler 合併 `RenderDirty.COMPONENT_LAYER` 與有需要的 `TEMP_LINE`。工程層重建本來就會呼叫 `_update_preview_selection_overlay(update_associations=True)`，因此選取、關聯與遮蔽後的 member hover 可在這裡一起刷新，無需發送 selection／hover 事件。真實工程修改已使來源或幾何 scene 過期時，改走下述完整 Preview 投影，不對舊 Canvas items 只切 state。
3. 高程回呼本身不得送 `COMPONENT_SELECTION`、`CANDIDATE_SELECTION`、`HOVER`、`CANDIDATE_LAYER`、`TREE_SELECTION` 或 `DETAIL_PANEL`；也不得直接呼叫其清單／面板副作用。初始化時尚無 renderer／transform，只更新選值與投影，由原初次 render 讀取它，不藉此重建清單。
4. 一般切換保留 viewport bounds，不觸發 fit。若同一 idle flush 原先另有真實選取／工程操作的 flags，仍照原流程處理，不清除或吞掉它們；驗證比較高程更新所增加的副作用，不能為了得到零回呼而阻止真實操作。

原輸入欄位的 FocusOut 若因使用者先前編輯而觸發既有工程提交，屬於上述獨立真實操作，照原流程處理。高程篩選不新增 flush-editor／commit 呼叫，也不攔截或延後原 FocusOut；負向驗證要區分純顯示回呼與既有工程操作，避免改變原編輯行為。

這條路徑不需要更改 `RenderDirty` 的既有意義，也不需要新旗標。apply 若發現當時程式已有不同的安全純圖面路徑，可沿用等效實作，但必須滿足相同可觀察行為與以下明確負向驗證。

隔離的高程切換完成 idle flush 後，測試須觀察 `_rebuild_candidate_tree()`、`_update_candidate_tree_rows()`、`_sync_tree_selections_from_state()`、`_sync_candidate_tree_hover()`、`_update_selected_member_panel()`、`_update_candidate_detail_panel()` 均無新增呼叫；清單內容、hover tags、selection、scroll 與布局不變。另以合併真實選取事件的案例驗證該事件照原流程處理一次。不能只斷言未送 `TREE_SELECTION` 或單一 tree-rebuild spy 為零。

`ErrorSourceHitIndexStamp` 或相同快取判斷須包含高程模式／exact 值及實際高程投影版本。revision 可作失效依據，但目前構件、來源清冊、geometry／text 及其對應同樣須納入；不能因 display ID 或某個 result identity 沿用就套舊 reading。來源索引為衍生快取，以 snapshot／result 更新失效，不保存或獨立修補。

`_has_visible_preview_content()`、fit extents、工程 hit lines、錯誤 source hit index 及 hover 都讀相同可見集合；focus 的錯誤來源按既有契約可命中，temporary overlay 不升格為正式命中。沒有可見內容時保留空畫面與 viewport，不把它視為 Review 失敗。

高程設定／來源排除／repair／重新辨識等原命令提交後，從 snapshot 同步處更新選項與投影。新資料可能新增／拆分來源、改變端點或使舊 member 消失；需使 source items、標籤、overlay 與命中共同失效，保留當次高程選值並重新繪製最新資料。必要時只請求 `FULL_SCENE` 的 Preview render；不為了刷新圖面呼叫會重建問題／構件清單並重設 focus 的 `_refresh_result_views()`，也不替原工程流程多送候選樹／selection flags。

工程命令原本已安排完整 Preview render 時，沿原 scheduler 合併一次即可；個別或批次入口若只同步 snapshot，也由這個純顯示整合點安排需要的 Preview 投影。原工程命令自己的清單、選取、候選及確認更新照原流程，不由篩選代為重做或阻擋。取消／失敗仍讀原 snapshot，不改顯示選值或工程交易；不猜配來源分離前後的 display ID，也不為維持舊畫面撤回合法的關係／確認變更。

### D6：保持既有控制列，另加精簡高程列；新 session 預設全部

既有單行「顯示項目／N/9／原始外框」完整保留；在同一控制區相鄰的獨立精簡列放「高程」及唯讀 combobox，收合角色面板時仍可操作。避免在 `640×480` 強塞同一行而裁切或提高最小尺寸。使用原生 Tab／combobox 鍵盤行為，不新增全域 Escape／Return／Space binding。

新 Dialog 初始化全部；Preview iconify／deiconify、重繪、同 session snapshot 更新保留當次值。Pause 結束 live session，Resume 即使使用同 fingerprint cache 仍建立新 Dialog 並預設全部。高程 filter 不加入 `_collect_ui_state`、本機 preference、paused payload 或 Project；原角色／外框偏好與保存時機照舊。

本決策包含 proposal 中列明的規劃預設；選單的精確欄寬可在既有最小工作區實測後調整，不改單選、可操作性與預設語意。

## Architecture Alignment

沿用現有架構與依賴方向：DXF Presentation 讀 `DXFReviewSnapshot` 及 Domain `MemberElevation`／formatter；可選的純 Preview helper 只處理顯示投影。Workflow 保有高程正式 truth，Domain 不依賴 UI，Algorithms／Application／Infrastructure 不新增篩選責任。

| 資料 | 唯一 owner | 本功能可保存的投影 |
| --- | --- | --- |
| 實際高程、requires_review、來源／canonical 綁定、目前工程與來源清冊 | `DXFReviewWorkflow`／既有 `MemberElevations` | snapshot 已解析的唯讀 readings 與 result provenance |
| 高程單選 | live Dialog Presentation | 當次模式／exact mm |
| 選項、來源高程索引、可見集合 | 由 snapshot 派生 | 可失效快取，絕不回寫工程資料 |
| 清單及其選取流程 | 既有 owner | 不新增 state 或行為 |

不新增公開 API、geometry field、Project／Review schema、第三方依賴或 persistence migration。同高程工程用途現已實作；本功能消費其 reading，不複製 `ElevationContext`／`same_member_elevation` 等連接規則或重新辨識。特別是 `ElevationContext.fresh` 的補零只服務原新建工程流程，不得作為 UI 查詢缺值的 fallback。「篩選沒有工程副作用」與「修改正式高程會依既有規則重驗關係與確認」必須分開。

## 風險與取捨

- [共用來源可能同時涵蓋兩個高程] → 對不可分割來源採聯集，軸線仍分開；測試 paired Beam，禁止按第一筆給來源單值。
- [requires_review 舊值及消失選值] → 舊值歸未設定，當前 exact 可保留零匹配；不補值、不自動改全部。
- [只查正式構件會漏掉清冊來源，另解 owner 又可能產生兩份真相] → 查最新 snapshot 的來源 reading，保留 alias／owner 單一 assignment，對來源分離與 ID 重用做回歸。
- [真實高程改值重建了來源，舊 Canvas 只有 state 更新] → snapshot 採用後依 scene 版本安排必要完整 Preview 投影，測試舊來源圖元／命中清除，不借道清單 refresh。
- [只修改 draw predicate 會留下來源、關聯提示或 stale hover／hit] → 在來源 Canvas state、associated overlay、固定滑鼠的 member hover／tooltip、stamp 與 fit 加交叉測試。
- [selection／hover flags 間接更新候選列或清單高亮] → 依 D5 只送純圖面 flags，對六個清單／面板回呼分別驗證零新增呼叫，另驗證與真實事件合併時不阻止其原流程。
- [同時進行的 change 改動 Dialog] → apply 前重新讀當時整合點，保留其他變更，不把清單改動帶入本次工作。
- [參考內容保留使畫面仍有背景] → 這是使用者已確認需求，沿原開關控制，不另加背景模式。

## 驗證策略

純投影測試涵蓋 mm 精確相等、新建真實零與舊檔／續作缺值、requires_review、個別例外、角色互不影響、來源聯集、catalogue-only 有效來源及真正無對應來源。沿 `test_dxf_elevation_sources.py` 的 canonical 改值／明確分離 fixture 驗證已解析的 source reading，不在測試中捏造另一份 assignment。fake canvas／scheduler 測試交叉驗證 draw／source style／labels／hit／hover／fit，以及 focus 生命週期。

特別捕捉切換前後全部清單的 rows／values／order／filter／scroll／selection／hover tags／布局狀態；按 D5 六個具名 callback 驗證隔離高程更新沒有副作用，另驗真實 selection 合併仍正常。對工程 snapshot、confirmation、問題 severity／blocking、完成資格、dirty 與保存 payload 做前後比對，避免只測回呼是否被叫到。

overlay 驗證至少包含：選定支撐所關聯的其他高程 Beam 不被帶出、中間柱參考保留、解除選取後舊關聯清除，以及滑鼠完全不移動時被新篩選隱藏的 member hover line／tooltip 當次消失。將角色／外框開啟但高程不匹配的案例同時對照 MODIFIED Requirement，並以「全部」證明原角色顯示契約不退化。

真實工程改值的整合測試另確認幾何、來源清冊、ID、關係或確認依原規則更新後，Preview 不留舊圖元／索引，filter 選值仍在。這些工程變更不列為 filter 的零副作用失敗；零副作用比較須隔離單純高程顯示切換。對 no-op、失敗或 changed-source recovery 則確認不由顯示投影初始化或恢復高程。

實際 Tk 工作區確認 `640×480` 收合／展開與 Tab、Preview 隱藏再開、Pause／Resume；記錄可重現證據。先 focused visibility／高程測試，再 Review／工具／boundary／Main preview regression。只建立規劃時不把這些實作測試宣稱為已通過。

## 遷移與回復

無資料遷移。採用後舊 Project／本機偏好維持原格式，新 session 從全部開始。回復此功能只移除 Preview filter 及其純投影接線，工程資料、既有清單與偏好不需修復。
