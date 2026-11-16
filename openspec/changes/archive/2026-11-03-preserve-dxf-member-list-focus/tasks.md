# 實作任務

## 實作前閱讀

| 優先序／任務組 | 必讀文件／段落 | 完成目的 |
| --- | --- | --- |
| P0 現在必讀 | `proposal.md`「快速摘要」「In Scope／Out of Scope」；本文件「執行邊界」 | 依使用者 apply 授權，只調整本 change 範圍 |
| P1 第 1 組開始前 | `design.md` D1、D3；delta spec「清單背景定位不得奪走既有操作焦點」 | 先取得 formal member 證據，再分流來源選取 |
| P1 第 2 組開始前 | `design.md` D2、「Preview lifecycle／display state」；delta spec「Preview 顯示狀態須保留最新選取的定位意圖」 | 以 latest selection 保留 deferred intent |
| P1 第 3 組開始前 | `design.md` D3；delta spec「背景定位須維持既有操作及資料邊界」 | 驗證整體互動及資料無副作用 |
| P1 第 4 組開始前 | `proposal.md`「Impact」；`design.md`「相容性與移轉」；delta spec 全部三個 Requirements | 更新已成立流程並做最終核對 |
| P2 需要時再讀 | 主規格 `dxf-review-preview-error-selection`「圖面選取同步清單不得重複執行」、`dxf-review-layer-visibility`「跨高程定位只暫時顯示目前對象」 | 排查共享路徑回歸 |
| P2 需要時再讀 | 本文件「實作與驗證紀錄」 | 查看重現、scenario 對應及已知限制 |

Delta spec 路徑：`specs/dxf-review-member-selection/spec.md`。本次可先跳過辨識算法、Solver 與 Project schema 文件；未修改這些責任或契約。

## 執行邊界

前次規劃修正僅修改四份 planning artifacts，未實作或執行 production tests。使用者後續明確要求「請 apply」，已授權本次依下列任務實作與驗證；不執行 sync、archive 或 Git state-changing operations。規劃就緒與功能驗證結果分開記錄。

## 驗收矩陣

四種 selection 必須各自跨三種狀態驗證，不以單一來源案例替代其他分支：

| selection 操作 | C visible/displayable | B exists-but-not-displayable | A not-created |
| --- | --- | --- | --- |
| formal member 滑鼠選取 | V | D | N |
| formal member 方向鍵選取 | V | D | N |
| unresolved／待修 source 選取 | V | D | N |
| excluded source 選取 | V | D | N |

- **共同條件**：selection／source focus facts 與 details 更新；selection callback、同步、排程及全部相關 idle／render callbacks 不奪走原有 focus。list 原有 keyboard focus 且無獨立合法焦點變更時，排空 callbacks 後仍在 list，可繼續方向鍵。不得用 Preview lift／focus、Review lift／`focus_force` 或 render callback 重設 list focus 補救。
- **V**：Preview 在原處以有效畫布尺寸定位最新 selection，不 lift／focus。涵蓋 Preview 可見但在 Review 後方；有雙螢幕時補驗另一螢幕。
- **D**：逐驗實際 `iconic`（含現有「隱藏」入口）與 `withdrawn`（若可取得此既有 Tk 狀態），並涵蓋 canvas 尚無有效尺寸。window state 不改、不 deiconify／restore／lift／focus；不要求 hidden viewport 最終 fit；稍後主動顯示且尺寸有效後定位 latest selection。
- **N**：不得建立 Toplevel／canvas，不呼叫主動 open 流程；仍更新 selection／details／deferred intent，之後主動 open 且尺寸有效時定位最新 selection。以受控 GUI 初始狀態隔離既有啟動自動開啟事件，不修改正式啟動行為。

矩陣以外另驗 A→B→C（此處 A／B／C 是選取目標，非上表顯示狀態代號）：晚到 A／B callback 不恢復舊 selection、focus handles 或 viewport；hidden Preview 保持 hidden，可顯示時定位 C，稍後主動顯示也只能定位 C。不能把 hidden viewport 當作已完成定位。

## 1. 先重現焦點行為，再局部修正入口

- [x] 1.1 先在 `tests/test_dxf_input.py`／`tests/test_dxf_review_layout.py` 為 formal member 滑鼠及方向鍵選取建立行為／真實 Tk 重現測試，排空 selection synchronization 與此次全部 idle／render callbacks，記錄是否跳窗、實際 focus 與具體呼叫；若無跳窗，保留回歸測試並明記未重現，不先改 `_select_member()` contract。（對應不奪焦點 Requirement、D1／D3、矩陣 formal 兩列）
- [x] 1.2 在 `tests/test_dxf_review_items.py` 先以 unresolved／excluded 分別重現 `_select_unresolved_review_item()` 直接呼叫 open 的已知副作用，再局部依 `source="component_tree"` 分流 `dxf_import/dialog.py`，驗證明細、source focus facts、定位意圖與排程仍更新，沒有 Preview 建立／恢復／提升／focus，非清單入口保持原行為；執行對應 focused tests。（對應不奪焦點及操作邊界 Requirements、D1、矩陣 source 兩列）
- [x] 1.3 僅在 1.1 重現 formal member 跳窗後，先定位具體 callback／idle／Configure／selection synchronization side effect 並記錄證據，再於相同 scope 最小修正，重跑重現測試確認通過；不得在 `_select_member()` 加 focus／lift workaround。未重現時，以回歸通過及 formal focus 路徑無額外 production 修正的證據結案此條件任務，不影響另有白箱證據的來源分流與 fit lifecycle 任務。（對應 formal evidence gate、D1／D3）

## 2. 依顯示狀態保留最新定位意圖

- [x] 2.1 針對 `design.md` 已記錄的 canvas 存在檢查／尺寸 clamp／bounds 提早消耗缺口，在既有 Presentation fit 與顯示／Configure 路徑最小補足 displayability 與有效 dimensions 判斷；驗證 A 不建立、B 保持原 window state 與 stale fit、C 原地定位，主動恢復後才以 latest selection 與有效尺寸重建 fit，不在 `_open_preview_window()` 加 component-tree 特判、不新增 scheduler、queue、pending member truth 或 per-selection viewport cache。（對應顯示狀態 Requirement、D2）
- [x] 2.2 在相鄰 selection／Tk GUI 測試逐格完成上表四種 selection × 三種狀態矩陣，包含 D 的實際狀態與無效 dimensions；驗證背景選取階段不呼叫 deiconify／restore／lift／focus、不以 hidden fit 作權威結果，主動開啟階段則沿用既有顯示行為且不必重選即定位最新 selection；執行第 2 組 focused tests。（對應顯示狀態全部 Scenarios、D2／D3）
- [x] 2.3 增加 formal／source 混合的 A→B→C 快速切換與晚到 A／B callback 測試，排空全部 selection／idle／render callbacks 後驗證 list selection／details／focus handles 為 C，viewport 不恢復 A／B、沒有 delayed restore／lift／focus，B 狀態保持不可顯示並在主動恢復且尺寸有效後只能定位 C；重用 `RenderScheduler` 的 latest-state consumption，不另建 generation queue。（對應 latest-wins 及 hidden viewport Scenarios、D2／D3）

## 3. 整合操作與資料邊界

- [x] 3.1 在相鄰測試逐一保護主動 Open Preview、「定位至構件」、問題清單／問題明細定位、candidate／geometry editing、待排除暫存清單與其他既有明確圖面操作，驗證原入口的恢復／提升／相應視窗行為保留；Preview click → list sync 依既有去重只處理一次，不搶 Review focus，也不回入 list → Preview 背景流程形成 loop。（對應操作邊界 Requirement、D1／D3）
- [x] 3.2 測試 list 原有 focus、原焦點在別處、選取後另有明確使用者操作或非背景流程合法改焦點三種前提，確認 callbacks 不奪焦點也不搶回 list，沒有 Review lift／`focus_force`／render focus 補救；另驗角色／高程 minimum-focus exception 保留正式 filter values，對照選取前後 confirmation、exclusion、dirty、Project／Solver data 無修改。執行對應 focused tests。（對應不奪焦點及跨篩選／資料邊界 Scenarios、D3）
- [x] 3.3 在 Windows 真實 GUI 逐驗 Preview 在 Review 後方可見、最小化、現有隱藏入口、尚未建立，配合滑鼠連續選取、方向鍵連續切換、idle 全排空後無 jump／閃動及主動 Open 正常；雙螢幕可用時補驗背景原地更新不被提升。如實記錄 hidden 與 iconic 若為同一路徑；withdrawn 無既有 UI 入口時不虛構入口。環境無法執行時明記「OS-level focus／foreground behavior 尚未驗證」，不可用 unit／mock test 代替這項證據。（對應焦點及顯示狀態契約、D3）

## 4. 文件、回歸與完成驗證

- [x] 4.1 實作與 GUI 驗證完成後，僅在 `docs/WORKFLOW.md` 第 5 節補上主構件清單背景定位與主動定位的差異，核對文字與實際行為一致；保留檔案中使用者既有修改。（對應 proposal Impact）
- [x] 4.2 執行最終相關回歸：`.venv\Scripts\python.exe -m unittest tests.test_dxf_input tests.test_dxf_review_items tests.test_dxf_review_layout tests.test_dxf_review_settings tests.test_dxf_preview_visibility tests.test_dxf_preview_elevation_filter tests.test_dxf_preview_elevation_gui -v`；記錄通過、skip 與失敗。僅在新增影響或失敗證據要求時擴大測試。（對應全部 Requirements）
- [x] 4.3 依本次 apply 授權執行 `openspec validate preserve-dxf-member-list-focus --strict`，逐一核對三個 Requirements、全部 Scenarios 及矩陣的實作／測試／Windows GUI 證據，完成 OpenSpec implementation verification；檢查 diff 未超出 proposal scope 並回報限制。READY FOR APPLY 與 strict planning 通過均不得代替功能驗證。（對應 Definition of Done）

## 實作與驗證紀錄

日期：2026-11-02。指定七個模組共 279 項測試通過、0 skip；完整回歸以三個群組完成，執行方式及先前未成功的嘗試如下。

### 最終回歸結果

| 群組／執行方式 | 結果 |
| --- | --- |
| `.venv\Scripts\python.exe -m unittest tests.test_dxf_input tests.test_dxf_review_items -v` | 120 項通過，含兩個真實 Y29 案例；29.944 秒 |
| `tests.test_dxf_review_layout`、`tests.test_dxf_review_settings`、`tests.test_dxf_preview_visibility`、`tests.test_dxf_preview_elevation_gui` | 137 項通過，0 assertion failure、0 skip；Windows 真實 Tk 矩陣全部完成 |
| `.venv\Scripts\python.exe -m unittest discover -s tests -p test_dxf_preview_elevation_filter.py -v` | 22 項通過；0.150 秒 |

原單一七模組的 quiet 執行因長時間未回傳而中止，不列為通過。GUI 群組以逐項輸出及 `faulthandler.dump_traceback_later(60, repeat=True)` 重跑；事件處理過程較久，但最後所有 GUI 案例正常完成。該次載入高程 filter 模組時出現既有 fixture import 路徑問題：其 `import test_dxf_preview_visibility` 需要 tests discovery 的路徑環境，故該次 summary 為 138 項、1 個 loader error（其餘 137 項通過），整次命令不列為全綠。改用上列既有 discover 方式後，該模組 22 項全部通過，沒有修改 fixture import、刪除測試、降低 assertion 或忽略測試。三組合計完整覆蓋原指定七模組。

### 重現與方案證據

- 修改 production code 前，formal member 滑鼠／方向鍵的兩個真實 Tk 測試通過；處理 idle 後仍有清單 keyboard focus，未呼叫 Preview open／lift，未重現直接跳窗，因此沒有修改 `_select_member()` 的 focus contract。
- unresolved／excluded 的新測試各先重現一次 `_open_preview_window()` 呼叫，分流後 `tests.test_dxf_review_items` 的 50 項測試通過。
- 實作只在來源選取入口區分 `component_tree`；主動 `_open_preview_window()` 保留 deiconify／lift，另沿既有 scheduler 要求重繪。canvas Map／Configure 共用既有排程。
- `_preview_canvas_is_displayable()` 使用實際 canvas viewability 與既有 margin 所需的可繪範圍；不可顯示時不執行 full-scene fit，保留失效 bounds。沒有新增 pending member、selection queue、generation queue、thread、schema 或 preference。

### Scenario 對應

以下 GUI 測試均位於 `tests/test_dxf_review_layout.py` 的 `DxfMemberSelectionFocusGuiTests`，使用實際 Windows Tk，非 mock widget：

| Spec scenarios | 測試／證據 |
| --- | --- |
| formal 滑鼠、方向鍵及 idle 後焦點 | `test_formal_mouse_selection_and_idle_preserve_original_keyboard_focus`、`test_formal_direction_key_and_idle_preserve_original_keyboard_focus` |
| 待修來源、已排除來源不奪焦點 | `test_displayable_preview_matrix`；來源選取 unit test 分別檢查兩種 status |
| 原焦點在別處、合法後續操作改焦點 | `test_background_callbacks_respect_other_and_subsequently_changed_focus` |
| 不可顯示四種選取、尚未建立、可顯示原地定位 | `test_iconified_preview_matrix`、`test_withdrawn_preview_matrix`、`test_not_created_preview_matrix`、`test_displayable_preview_matrix` |
| hidden viewport 非定位真相、無效尺寸 | `test_unusable_dimensions_do_not_consume_latest_positioning_intent`；矩陣確認開啟後的範圍與實際 canvas dimensions |
| A→B→C 與晚到 callback | `test_late_renders_consume_latest_formal_and_source_selection`，驗證 source focus handles、目前列、bounds 及稍後恢復 |
| 主動問題／構件定位、candidate／geometry edit | `test_active_locate_problem_and_candidate_edit_keep_preview_display_behavior`；既有修補與待排除暫存清單測試保持不變 |
| Preview→list 不搶回焦點、不形成循環 | `test_preview_click_sync_keeps_canvas_focus_and_does_not_loop`，formal／unresolved 各只執行一次選取；既有 source 同步去重 unit test |
| 角色／高程例外與資料邊界 | `test_background_location_keeps_role_elevation_and_formal_data_unchanged`；矩陣逐次比對完整 serialized Review payload 與 workflow snapshot 內容 |

### Windows GUI 實際操作

- 使用 computer-use 的實際滑鼠點選 W1、待修來源與已排除來源，以及方向鍵切換 W2；Review 保持前景、清單持續接收鍵盤，沒有觀察到跳窗／閃動。
- 從標題列最小化，以及用既有關閉入口隱藏 Preview 後選取其他列，執行期紀錄均為 `PREVIEW iconic`、`BOUNDS None`、focus 在主構件 Treeview。
- 主動恢復 Preview 後畫面顯示最後選取的已排除 S1 幾何及對應標示；未重播先前待修來源。
- 尚未建立、withdrawn、無效尺寸及快速切換由上述真實 Tk 測試驗證；矩陣同時比對 Windows `GetForegroundWindow()`，確認背景選取前後的 OS 前景視窗相同。
- GUI 測試因沙箱 Tcl 初始化限制，在沙箱外的同一 `.venv` 執行。實際環境只有一個螢幕（`SM_CMONITORS = 1`），雙螢幕情境未驗證；未以 mock 取代 OS-level 證據。

### OpenSpec implementation verification

| 維度 | 核對結果 |
| --- | --- |
| Completeness | 三個 Requirements 與全部 15 個 Scenarios 均有上述實作／測試／GUI 證據；12 個任務的完成條件均已核對 |
| Correctness | 背景來源入口不開啟 Preview；未建立／不可顯示時保留最新 selection 與失效投影；可顯示時原地定位；反向同步與主動入口分別保留既有行為 |
| Coherence | 沿用 D1 入口分流、D2 latest-state scheduler／有效尺寸、D3 真實 Tk＋OS 操作證據；沒有 focus workaround、新定位資料來源或跨層依賴 |

程式變更限 `dxf_import/dialog.py`，測試變更限 `tests/test_dxf_review_items.py` 與 `tests/test_dxf_review_layout.py`；長期文件只補上 `docs/WORKFLOW.md` 的背景定位區段。原有 README、importer、DXF assets／fixtures、主規格及其他 active changes 的修改均保留，未納入本次變更。未修改 Project／Review schema、preference、Solver 或 Domain。

CRITICAL：無。已知限制：本機單螢幕，雙螢幕實機情境未驗證；原 dotted-module 高程 filter 測試需依上述 discover 方式載入既有 fixtures。沒有待決產品或工程規則問題；不執行 sync／archive。
