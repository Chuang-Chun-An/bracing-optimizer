# DXF 預覽顯示控制精簡設計

## 閱讀導航

| 優先級 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 | 本文件「方案摘要」、「決策對照」、D0～D3 | 理解唯一 reset boundary、狀態來源與批次更新 |
| P1 實作前閱讀 | 「白箱生命週期證據」、「角色狀態寫入點 inventory」、D4；[delta spec](specs/dxf-review-layer-visibility/spec.md)；[tasks.md](tasks.md) | 核對寫入路徑、固定焦點順序與驗證分工 |
| P2 需要時再讀 | 「相容性與遷移」、「風險與取捨」；[現行 spec](../../../specs/dxf-review-layer-visibility/spec.md) 的聚焦、overlay、保存 requirements | 回呼或生命週期調整時核對邊界 |

可先跳過 recognition、Domain、Solver 與匯出實作；本次不修改它們。

## 方案摘要

在 `DXFImportDialog` 目前的顯示控制位置建立輕量控制列與可隱藏的內容 Frame。控制列始終存在；內容 Frame 分兩組，沿用現有八個 `BooleanVar`。摘要從八個變數計算，批次操作先更新全部變數，再呼叫一次既有可見性回呼。新 live session 必定建立新的 Dialog，因此只在 `DXFImportDialog.__init__` 初始化收合；同一 Dialog 的同步與重繪不 reset，Pause／Resume 則屬新的 live session。

本設計的「角色」是既有八種 Preview 分類；「摘要」是開啟角色數；「批次」是一次將八個角色值設定完成。「原始外框」仍對應 `show_source_var`，不算第九種角色。

## 決策對照

| 決策 | 對應 spec Requirement | 對應 tasks |
| --- | --- | --- |
| D0 Dialog 建構是唯一 reset boundary | 「顯示控制提供單行摘要與分組展開」的同步／Resume／reset scenarios | 1.1、1.3、2.3 |
| D1 同視窗面板與 value-control registry | 「顯示控制提供單行摘要與分組展開」、「各構件角色可獨立顯示或隱藏」 | 1.4 |
| D2 寫入 inventory 與統一摘要 boundary | 「摘要反映八種角色的開關狀態」 | 1.2、2.1～2.3 |
| D3 批次一次投影與 no-op | 「角色可批次顯示或隱藏」 | 3.1～3.4 |
| D4 固定焦點順序與工作區 | 「顯示控制須維持既有 Preview 視窗工作區契約」 | 4.1～4.4、5.2 |

## 背景（Context）

動機與介面示意見 [proposal.md](proposal.md)「Why」、「現況與目標」。以下為已從現有實作確認的條件：

- `_build_preview_visibility_controls()` 使用 `ttk.LabelFrame`，把外框與八種角色以 `divmod(index, 3)` 固定三排。
- `PREVIEW_ROLE_ORDER`、`PREVIEW_ROLE_LABELS` 已提供完整分類；`role_visibility_vars` 是八個 Tk 變數，`show_auxiliary_var` 是輔助線變數的 alias，不能改成獨立狀態。
- `_on_preview_visibility_changed()` 更新來源可見性與命中失效，再 request `RenderDirty.COMPONENT_LAYER`；外框目前只呼叫 `_update_source_layer_visibility()`。
- `_save_ui_state()` 保存既有角色 map、外框、geometry 與輔助線舊鍵；Preview 關閉動作為 `iconify()`，不立刻保存。
- Canvas `<Configure>` 已觸發 `_draw_preview()`，透過 scheduler 重建 scene。已有 viewport bounds 時重建流程不重新 fit。
- `tests/test_dxf_preview_visibility.py` 已測角色篩選、命中、viewport、正式資料隔離與保存，只有布局測試將固定三排當成 assertion；其 fake widgets 目前只支援少數控制操作。

### 白箱生命週期證據（2026-10-14 工作樹）

以下保留 apply 前規劃階段 code／test 的靜態讀取證據，不是已執行新介面的測試結果；行號為當時位置，函式名稱為持續定位入口。實作後的位置與驗證結果見 [verification.md](../../../../tmp/compact_dxf_preview_visibility/verification.md)。

| 行為／入口 | 現行證據與結論 |
| --- | --- |
| 開啟一般 Review | [main.py:7474](../../../../main.py) `_run_dxf_review_dialog()` 在 7489 每次直接 `DXFImportDialog(...).show()`，沒有 Dialog cache 或重新安裝 session 的分支；`_import_dxf_file()` 在 7459 呼叫它 |
| 其他正式 Dialog 入口 | [main.py:3112](../../../../main.py) `_relink_dxf()` 的非 exact 相容性檢查在 3141 也新建 Dialog，`allow_pause=False`；正式 runtime 搜尋只找到這兩處 `DXFImportDialog(...)` 建構 |
| 安裝新的 live Workflow | [dialog.py:524](../../../../dxf_import/dialog.py) `DXFImportDialog.__init__` 唯一一次把新建的 `DXFReviewWorkflow` 指派至 `self.review_workflow`；[review_workflow.py:234](../../../../dxf_import/review_workflow.py) 建立新 workflow state。沒有跨 live session 重用同一 Dialog 的正式入口 |
| 同一 Preview 隱藏／重開 | [dialog.py:1909](../../../../dxf_import/dialog.py) `_hide_preview_window()` 只記錄 geometry 並 `iconify()`；1765 `_open_preview_window()` 對仍存在的視窗 `deiconify()`、`lift()` 後 return，不重新建置控制區。它們屬同一 Dialog／Workflow |
| 同一 session 同步／重畫 | [dialog.py:785](../../../../dxf_import/dialog.py) `_sync_review_workflow_state()` 只讀取現有 workflow 的 snapshot 並沿用既有控制／命中刷新；8165 `_sync_tree_selections_from_state()`、6824 `_draw_preview()` 不安裝新 workflow。2305 `_restore_memory_review()` 亦只對建構時已有 workflow 套用座標及刷新；2317 `_convert_preview()` 是同一 workflow 的辨識操作，不是新 session boundary |
| Pause 結束 live session | [dialog.py:8276](../../../../dxf_import/dialog.py) `_pause()` 建立 review state、沿用 `_save_ui_state()`，最後在 8292 `window.destroy()`；2293 `show()` 返回 outcome，不回傳或保存 Dialog |
| Resume 建立新 session | [main.py:7649](../../../../main.py) `_continue_dxf_import()` 僅選擇要傳入的 `initial_world_result`，7677 再呼叫 `_run_dxf_review_dialog(..., resume_review=True)`。相同 fingerprint 的 cache 是 result seed，不是 Dialog 或 live Workflow |
| 同 fingerprint 與 disk Resume 測試 | [test_dxf_review_workflow.py:724](../../../../tests/test_dxf_review_workflow.py) `test_same_session_resume_passes_current_world_result` patch 新 Dialog 的 constructor，確認 resume flag 與 cached result；757 `test_disk_resume_rebuild_path_does_not_pass_derived_result` 同樣經 constructor，傳入 None。測試名稱的 same-session 指 Main 的記憶體 cache，不能解讀為重用 live Dialog |
| 隱藏與保存邊界測試 | [test_dxf_preview_visibility.py:580](../../../../tests/test_dxf_preview_visibility.py) `test_hiding_preview_keeps_runtime_preferences_without_writing` 確認 iconify 且不保存；600 `test_role_visibility_does_not_enter_serialized_review_state` 確認正式 state 不含顯示 map。新 expanded 狀態、重畫與 reset 測試尚待實作 |

### 角色狀態寫入點 inventory

本輪使用 `rg --no-ignore` 搜尋現行 runtime Python 的 `role_visibility_vars`、`show_auxiliary_var`、`role_visibility`、`show_auxiliary`，並讀取對應 BooleanVar 建構、`.set()`、checkbox binding 及 alias 使用。正式 runtime 命中均在 `dxf_import/dialog.py`；沒有發現其他正式程式式角色 setter。`tmp/bundle_seeded_release_*/` 的舊包副本不是目前 runtime，不能將其獨立 auxiliary 變數當作現行寫入點。下表區分現行與本提案新增路徑。

| 分類 | 位置／狀態 | 寫入與統一 boundary |
| --- | --- | --- |
| 1 本機偏好初始化 | 現行 `_load_ui_state()` 432、`_sanitize_role_visibility()` 441、`__init__` 614～621 | load 只讀 JSON；sanitize 在局部 map 寫入完整八角色，未知鍵忽略、無效值各自 fallback；最後一次安裝全部八個 BooleanVar。D2 初始化完成後由完整 snapshot 刷新摘要，沒有八次 callback |
| 2 單一角色 UI 切換 | 現行 `_build_preview_visibility_controls()` 1874～1905 | Tk Checkbutton 隱式寫入綁定的角色 BooleanVar，command 為 `_on_preview_visibility_changed()`；D2 將摘要刷新置於同一回呼 boundary，再投影一次 |
| 3 批次角色切換 | 目前不存在，D3 要新增 | 統一批次 helper 在 UI thread 寫完八值，最終 snapshot 刷新摘要，有差異才投影一次；不得迴圈 invoke 或逐值 render |
| 4 compatibility alias | 現行 `__init__` 623 | `show_auxiliary_var is role_visibility_vars['auxiliary']`；alias assignment 沒有另寫角色值。`_role_visibility_snapshot()` 4597 的 legacy fallback 是只讀；不得新增 alias `.set()` 繞過 D2／D3 boundary |
| 5 Review lifecycle 初始化 | 現行 `DXFImportDialog.__init__`；D0 新增 expanded 初始化 | 新 Dialog 以分類 1 恢復角色，`show_source_var` 在 611～613 獨立恢復外框。D0 只初始化 expanded=False，不再次把角色設為全開、改外框或清除摘要 |
| 6 test-only setup／直接 set | `test_dxf_preview_visibility.py` 153、265、295、589、602 建 fake map，157／269 綁 alias；346／347／433／468／523／567／655 直接或經迴圈 `.set()` | 為 render／hit／保存測試安排 fixture，非正式 UI 寫入；需測摘要時在 fixture 完整後呼叫摘要 boundary，不把 test-only setup 誤作 runtime 的新入口 |
| 6 test-only legacy setup／純參數 | `test_dxf_input.py:2408` 與 `test_dxf_review_items.py:1209` 建 legacy fake alias；input 724／733／743、source_exclusion 1861 傳 legacy `show_auxiliary`；visibility 166／185／216／242 測 sanitize／局部 map | 僅支援既有 helper 的 fallback／projection 測試，不建立第二份正式角色狀態；保留這些相容性測試 |
| 7 不得直接寫入，須走統一 helper | 現行正式 runtime 未發現；約束本次新增與後續程式式角色更新 | 禁止直接改 `role_visibility_vars[...]`、替換局部角色變數、或 `show_auxiliary_var.set()` 後漏刷新摘要；程式式更新用 D2／D3 contract，checkbox 自身寫入則走分類 2 |
| 只讀／非寫入點 | `_role_visibility_snapshot()` 4597；source helpers 4633／4665；hit stamp 6485；draw／member／hover 6783、6939、7137、7457；source visibility 8123 | 讀取 snapshot 或 sanitize 局部輸入，不寫 Tk 角色變數；Canvas rebuild 不得反向改角色 |
| 保存輸出／非寫入點 | `_save_ui_state()` 904～911 | 讀取最終 snapshot，保存 `role_visibility` 及 legacy `show_auxiliary` mirror；既有保存時機不變，批次最終值也會在此寫入 |

上述 inventory 已覆蓋正式角色值寫入、相容性與 test-only 路徑；外框 `.set()`、layer classification 及其他 Tk 變數不是角色 map 的寫入，不能併入 N。

## 目標與非目標（Goals / Non-Goals）

目標是局部替換控制區，保留渲染與 workflow boundary，用小型輔助函式處理摘要與批次。非目標包括新的通用 accordion framework、狀態 store、渲染架構或 widget 主題系統。完整產品範圍見 proposal。

## 決策（Decisions）

### D0：`DXFImportDialog.__init__` 是唯一初始化收合邊界

每個 live Review session 都建立新的 Dialog／Workflow，包括 same-fingerprint cache Resume 與 disk Resume。新 session 已安裝至 Dialog 的正式入口就是 `__init__` 中 `self.review_workflow = DXFReviewWorkflow(...)`；不新增 reset hook 至 snapshot sync 或 Workflow。

- 只在 `__init__` 的 UI state 初始化區、第一次 `_open_preview_window` 排程前，把 `preview_visibility_expanded` 初始化為 False。body 初次建置直接採未 mapped 狀態，按鈕初始文字為收合提示；不藉由使用者 toggle／collapse callback 模擬 reset。
- reset 僅為 expanded 初始化，不能呼叫 visibility callback、invalidate hit index、request render、fit、dirty 或偏好保存，不能修改八角色、外框與摘要來源。完整 Dialog 原有的 snapshot sync、首次 scene projection、Resume recognition 與保存流程各自沿用，不能將它們原有副作用誤算為 reset 本身。
- `_hide_preview_window()`／`_open_preview_window()` 的 iconify／deiconify、`_sync_review_workflow_state()`、selection sync、snapshot revision 與 canvas rebuild 均不 reset。重新辨識或 `_restore_memory_review()` 仍在同一個已建構 workflow 上，也不 reset。
- Pause 銷毀舊 Dialog並於原保存時機保存最終角色與外框；Resume 建立新 Dialog 預設收合，依保存成功的本機偏好恢復八角色與外框，摘要從恢復後 snapshot 計算。保存失敗仍沿用既有安全 fallback，不新增保證。
- expanded 不寫入 paused Review、Project 或本機偏好。若未來發現正式路徑跨 session 重用 Dialog，需重新確認此設計，不能自行把 reset 移到同步回呼。

### D1：用同視窗 Frame 展開，不增加浮出視窗

- 將既有 LabelFrame 改為一般 `ttk.Frame`，內含一行 header 與可用 `grid_remove()` 收合的 body；同一個 container 內一致使用 grid。
- Header 包含文字按鈕、摘要 Label 與外框 Checkbutton。按鈕文字帶方向符號，不能只有圖示；body 使用文字組名、細 Separator、留白與勾選框。
- 工程構件維持既有六種順序，以三欄兩排呈現；背景參考兩項同列。外框完整說明使用可換行 Label；批次按鈕同列。
- `preview_visibility_controls` 定義為 **canonical visibility value controls registry**，不是全部顯示控制 widgets 的 registry。它只登記 `show_source` 外框 Checkbutton 與八個 role Checkbuttons，順序維持 `('show_source', *PREVIEW_ROLE_ORDER)`；各 widget 綁定唯一既有變數。
- Toggle button、summary label、全部顯示／隱藏 buttons、group labels、separator、外框說明文字都不進入該 registry，可用個別 widget reference 管理。body 若重新建置仍依 D0 現有 expanded 值映射，不 reset 或建立第二組角色值。

拒絕 alternatives：浮出面板增加離焦、關閉與遮擋圖面處理；單純把九項改成一排會在 640 寬度不足；改成圖示按鈕會降低工程名稱辨識。

### D2：摘要從既有變數推導，展開狀態不保存

- `role_visibility_vars` 與 `show_source_var` 為可見性唯一來源。摘要以 `_role_visibility_snapshot()` 依 canonical 八角色計數，寫入一個衍生 `StringVar`，不另存可見角色集合或數量。
- 統一摘要 boundary 是一個僅從八角色 snapshot 推導文字的小型 helper；StringVar／文字是衍生輸出，不是 truth，不可反向控制角色或保存第二份 count／visible-role 集合。
- **初始化／偏好恢復**：`__init__` sanitize 完整八角色 map，一次建立／安裝全部 BooleanVar 與 auxiliary alias；八值全部可用後刷新摘要，再讓既有初始化流程投影。不得模擬八次 checkbox 點擊、逐值 callback，亦不新增立即保存。若六角色開啟，第一個可見摘要即為 6/8；legacy auxiliary fallback 已納入最終八值。
- **單項 UI 切換**：checkbox 先更新對應 BooleanVar，`_on_preview_visibility_changed()` 再從完整 snapshot 刷新摘要，最後執行一次既有來源更新／member render request。
- **程式式／批次更新**：所有本次新增的正式角色寫入都走 D3 批次 helper；寫值後的摘要刷新仍走同一 helper。不要掛 variable trace 逐值投影，也不在寫值中呼叫 `update()`／`update_idletasks()` 或讓 UI 顯示中間狀態。
- **只讀操作**：外框、focus、selection、candidate、temporary overlay、canvas rebuild 不修改角色 map，也不計入摘要。snapshot sync 不重建或重載角色變數；新 Review 收合初始化不清除已恢復的角色與摘要。
- 外框沿用來源樣式回呼，不改角色值；其開關不需要改摘要數量。
- 展開狀態依 D0 只保存在 Dialog。既有 `_save_ui_state()` payload 不增欄位，`show_auxiliary_var` alias 維持原樣；批次最終 map 仍在完成／Pause／cancel 等原保存時機寫入，批次 callback 本身不保存。

拒絕 alternatives：保存第二份角色 list／count 易與變數不同步；跨執行保存展開狀態增加資料與失敗處理，不符合本次範圍。

### D3：批次先設定八個角色，再更新一次來源與 member 投影

- 新增小型批次方法，接受目標布林值；先比對目前完整 snapshot。**batch no-op** 可呼叫純摘要 helper 修正文字，但必須立即返回：不呼叫 `_on_preview_visibility_changed()`／`_update_source_layer_visibility()`、不 invalidate hit index、不 request render、不改 viewport、外框或角色偏好、不寫檔。
- 有差異時先寫完八個 BooleanVar，再呼叫一次 `_on_preview_visibility_changed()`；此 boundary 先從最終 snapshot 更新摘要，再執行一次既有 visibility projection。callback 不得看到逐值切換的中間 map。
- 更新後沿用 `_update_source_layer_visibility()` 失效 source hit index，並由既有 scheduler 處理 member layer。不要用八次 Checkbutton invoke 模擬批次，也不呼叫 recognize、Review mutation、fit 或清除 selection。
- 保留既有 eligibility、focus exception、overlay 與 hit target 的投影實作，禁止在批次 callback 複製一套顯示規則。

拒絕 alternatives：迴圈 invoke 會多次來源掃描且產生中間狀態；直接操作 canvas tags 會繞過既有命中與聚焦處理。

### D4：沿用 resize 契約，驗證鍵盤與 640×480

收合操作順序固定如下；Tk keyboard focus 和工程 `focus_handles`／focus exception 是不同概念：

1. 讀取目前 `focus_get()` widget。
2. 判定 focus 是 body 本身或其 descendant；不要只比對 checkbox 或 registry。
3. 若在 body 內，**先** `focus_set()` 至顯示項目 toggle button。
4. **再** `grid_remove()` 隱藏 body，使 children 未 mapped 並離開原生 Tk Tab traversal。
5. 設定 `preview_visibility_expanded=False`。
6. 更新 toggle 的文字與收合提示。
7. 不改角色、外框、selection、active tool、工程 focus exception 或 viewport。
8. 布局造成的 Canvas Configure 事件只交給既有 scheduler；toggle 本身不 request render 或 fit。

展開順序固定為：`body.grid()` 恢復原布局 → `preview_visibility_expanded=True` → 更新 toggle 文字。不得主動把焦點移到第一個角色或其他 body control；使用者之後按 Tab 才依原生 ttk 路徑進入 controls。

安全與 binding 邊界：`focus_get()` 為 None 時跳過轉移；查詢焦點／parent／widget 存活狀態或移焦時若因已銷毀 widget、失效路徑而產生 TclError／widget lookup error，安全跳過失效 focus 的查詢或轉移，仍可對存活 body 完成收合，不把這種生命週期競態拋給使用者。若 focus 原在原始外框、Canvas 或其他外部 widget，不呼叫 focus_set、不搶焦點。

新控制區不綁 Escape，不新增全域 Space／Return binding；toggle 使用原生 ttk.Button class 的標準鍵盤行為，checkbox 沿用原生 ttk.Checkbutton。Escape 繼續由既有 Preview／Canvas／Review binding 呼叫 `_cancel_active_pick()`；展開／收合不呼叫它、不取消 active tool。標準可啟動按鍵依 Windows Tk class binding 實測，不用自訂全域 binding 補齊。

- Toggle body 的映射，不清空 `preview_view_bounds` 或設置 `preview_fit_all`。Canvas 尺寸改變由既有 Configure → scheduler 流程處理，不新增 resize 引擎。
- 收合只釋放 body 空間，header 保持單行。三欄、合理字距與可換行說明，使用實際 Tk requested size 在最小視窗驗證；既有 toolbar、selection、座標與 canvas 都保持可操作。
- 焦點轉移順序及 mapped 狀態依上述固定操作，自動測試用 ordered call evidence，不能只測最後 focus 結果。
- 不攔截 Preview 已綁定的 Escape 取消工具。最小尺寸與 geometry constants 原樣保留。
- 自動測試驗證 focus 先轉移再隱藏、None／destroyed 安全、mapping／expanded／文字一致、外部焦點不動、無新增 Escape／全域按鍵 binding，以及 selection／active tool／viewport／Review truth 不變。真實 Tab 路徑、鍵盤 class binding、字型裁切與 DPI 必須另以 Windows Tk smoke check 驗證，無法執行時不得記為通過。

## Architecture Alignment

沿用 [ARCHITECTURE.md](../../../../docs/ARCHITECTURE.md) §3.6 及 §5 的 ownership：所有新 state 與操作位於 DXF Presentation `dialog.py`，`DXFReviewWorkflow` 仍擁有 Review 真相，既有 preview renderer 與 scheduler 仍處理投影。不增加 Application、Domain、Algorithms 或 Infrastructure 責任，也不修改依賴方向。

## 風險與取捨（Risks / Trade-offs）

- 面板展開會減少 canvas 高度 → 預設收合；在 640×480 及 Windows 100%／125%／150% 縮放檢查裁切、可操作圖面與收合高度改善。若不符，先調整本控制區的字距／排版；涉及改方案須回報。
- Canvas resize 可使目前畫面比例改變 → 保留既有 bounds 與 resize 行為；測試不 reset／fit，避免宣稱像素比例完全不變。
- 「已顯示」可能被理解為實際構件數 → 固定分母 8，proposal 與 spec 明確定義為角色開關；聚焦例外不更動摘要。
- 全部顯示與既有「顯示全部」範圍操作相似 → 批次按鈕置於角色面板，callback 明確不 fit；回歸測試驗證 bounds。
- 原有 fake widgets 不足以測新布局 → 僅擴充所需 mapping、focus、Label／Button 操作；保留既有工程投影 assertions，布局測試改為新行為契約。

## 相容性與遷移（Migration Plan）

無資料 migration 或新 dependency。原有 role_visibility、show_source、show_auxiliary 及 geometry preference 繼續讀寫，失敗 fallback 與 lifecycle 維持原樣。新展開狀態不進入 UI preference、Project 或 paused Review。回復舊 UI 可回復本次 Presentation 修改，無需回轉資料。

沒有待決的產品行為；margin、字型與 Separator 樣式可在實作時依 Tk 驗證調整。長期 Architecture、Domain、Solver 與正式 Workflow truth 不變，預設不改這些文件；若實作需要改責任或 persistence，已超出本提案，須先回報並重新評估。

## 本輪 planning 一致性確認

下表確認的是白箱證據與四份文件的契約對齊，**不是 implementation verification 或已執行的新 UI 測試**。新功能的自動測試、Windows Tk smoke check 均在 tasks 中保持未完成。

| 檢查項 | 本輪確認／後續驗證定位 |
| --- | --- |
| 1 同一 Review 隱藏／重開保留 expanded | D0 的 iconify／deiconify 證據；spec 對應 scenario；task 2.3 |
| 2 下一個 Review 唯一收合入口 | 新 Dialog 的 `__init__`，D0；task 1.3，不放在 sync／render |
| 3 Pause／Resume 行為 | 舊 Dialog destroy，cache／disk Resume 均新建；D0、task 2.3 |
| 4 Reset 不影響其他值或新增 render／保存 | D0 standalone reset 契約、spec reset scenario、task 1.3；既有初始化投影另行沿用 |
| 5 所有正式角色寫入點 | inventory 列出初始化、checkbox、alias、新增 batch 及 test-only／只讀對照；task 1.2 |
| 6 摘要只由完整 snapshot 推導 | D2 唯一摘要 helper，StringVar 非 truth；task 2.1 |
| 7 Preference restore 的初次摘要 | spec 6/8 scenario；task 2.1 |
| 8 Legacy auxiliary fallback 摘要 | spec 7/8 與合法 map 優先 scenarios；task 2.1 |
| 9 Batch 全值完成再投影一次 | D3、spec batch 契約；task 3.1 |
| 10 Batch no-op 不 invalidate／render | D3 立即返回、spec stale 摘要 scenario；task 3.2 |
| 11 Batch 最終值在原時機保存 | D2、spec Pause 保存 scenario；task 3.3 |
| 12 收合前先移 body 內焦點 | D4 固定順序，ordered-call test；task 4.1 |
| 13 外部 focus 不搶 | D4 外框／Canvas 邊界；tasks 4.1、5.2 |
| 14 Hidden controls 不在 Tab | body grid_remove 使 children 未 mapped；fake 僅驗狀態，真實連續 Tab 留待 5.2 |
| 15 Escape 不變 | D4 不加新 binding，保留既有 `_cancel_active_pick()`；tasks 4.3、5.2 |
| 16 Toggle 不取消 active tool | D4、spec tool scenario；tasks 4.3、5.2 |
| 17 Registry 只登記九個值控制 | D1 精確列 inclusion／exclusion；task 1.4 |
| 18 尺寸／DPI 不靠 fake 宣稱通過 | task 5.2 的真實 Tk 矩陣與未執行不得通過規則；本輪未執行 |
| 19 四份 planning artifacts 一致 | Proposal session 定義、D0～D4、spec scenarios、tasks 群組一一對齊 |
| 20 不擴到 renderer／Workflow／persistence | Architecture Alignment 與 task 5.4；正式 projection／ownership／資料格式維持原契約 |

本輪不需額外產品決策；實作 readiness 以已確認的 reset boundary、完整角色寫入 inventory、上述契約與 strict validation 為依據。READY FOR IMPLEMENTATION 僅表示規劃可交給後續實作，不能解讀為新 UI 已完成或真實 Tk 驗證已通過。
