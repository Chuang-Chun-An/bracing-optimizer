# Design：主畫面預覽圖獨立視窗

## 閱讀導航

- **P0｜現在必讀**：先讀「方案摘要」、「決策對照」、「實作前白箱確認」、Decision 1 與 Decision 2；它們決定雙預覽的資料來源、selection identity、viewport 隔離與視窗生命週期。
- **P1｜實作前閱讀**：修改預覽 rendering／interaction 時讀 Decision 3、Decision 4；修改匯出時再讀 Decision 5。
- **P1｜實作前閱讀**：處理 projection error、視窗銷毀或 App 結束時讀 Decision 6 與「Risks / Trade-offs」。
- **P2｜需要時再讀**：「Migration Plan」只在實作、回滾或分段提交時使用；可先跳過 DXF Review preview、Solver／Domain 設計及 persistence schema，這些不在本 change 範圍。

## 方案摘要

`SupportInputApp` 仍從目前 Project 與 committed results 主持預覽投影及共用 selection，但把每個 Matplotlib 預覽的 figure、axes、canvas、toolbar、viewport、home limits、hit targets、navigation history 及延遲 callback 收進各自的 `MainPreviewSurface`。主畫面的 embedded surface 永遠存在；popout surface 只在單一非模態 `Toplevel` 開啟期間存在。selection-only 變更只重畫 highlight，不進入 reset-view rendering；正式內容 render 則按每個 surface 的 canvas aspect ratio 計算自己的最新 home limits。

```text
ProjectDataModel + ProjectResultModel + shared selected key
                         │
                 SupportInputApp renderer
                    ┌────┴────┐
                    ↓         ↓
            embedded surface  popout surface（可選）
            own viewport       own viewport
                    └──── selection callback ────→ Main／表格同步
```

本 change 的「surface」是單一預覽畫布及其 Presentation-only 互動狀態；「shared selection」是主畫面目前選到哪一個構件的 UI projection，不是新的工程資料。

## 決策對照

| Decision | 對應 Spec Requirement | 對應實作／驗證工作 |
|---|---|---|
| Decision 1：共用正式來源、stable selection key、分離 surface state | 「獨立預覽必須呈現目前正式內容」、「兩個預覽的選取必須同步、視野必須獨立」 | 抽出 surface state、參數化 renderer、驗證 selection identity、viewport 與 navigation 隔離 |
| Decision 2：非模態單例 `Toplevel` | 「主畫面必須提供另開預覽入口」、「獨立視窗必須採單一非模態生命週期」 | open／focus／close／reopen lifecycle 與 GUI smoke test |
| Decision 3：工具列以 optional callback 擴充 | 「主畫面必須提供另開預覽入口」 | toolbar unit／layout smoke；popout 不產生遞迴入口 |
| Decision 4：embedded-first 正式內容 render；selection-only overlay path | 「獨立預覽必須呈現目前正式內容」、「兩個預覽的選取必須同步、視野必須獨立」 | 精確驗證 `preserve_view`、aspect-fit home、selection 不改 viewport／history |
| Decision 5：短生命週期 export-only surface | 「兩個預覽的選取必須同步、視野必須獨立」中的圖片儲存情境 | main／popout 匯出後全部 live surface state 不變測試 |
| Decision 6：popout failure 隔離與單次報錯 | 「關閉與建立失敗不得影響正式狀態」 | inactive gate、late callback、一次錯誤與重新建立 tests |

## Context

動機與範圍見 `proposal.md`。目前 `_build_preview()` 建立一組 `Figure`／`Axes`／`FigureCanvasTkAgg`／`PreviewNavigationToolbar`，而 `update_preview()`、drawing helpers、selection hit testing、pan／zoom handlers 與匯出流程多數直接讀寫 `SupportInputApp` 上的 `self.ax`、`self.canvas`、`self.preview_toolbar` 與 `_preview_*` 欄位。這個結構只允許一個安全的 preview surface；把同一個 `Figure` 同時掛到兩個 Tk canvas，或在事件間切換全域欄位，都會讓 renderer、event connection 與 navigation state 互相覆寫。

`docs/ARCHITECTURE.md` 已將 viewport／selection 定義為 Presentation-owned state，並要求 Project input 與 Solver result 各自只有一個 authoritative owner。因此本設計不新增 Application、Domain、Algorithms 或 Infrastructure contract，只在 Presentation 內拆開「共用內容來源」與「每個視窗自己的顯示狀態」。

## 實作前白箱確認

### A. Preview state inventory

| 分類 | 現有／預計 state | 結論 |
|---|---|---|
| `SupportInputApp` 共用 state | `walers`、`struts`、`braces`、`result_items` 是 renderer 的正式輸入；`_preview_selected_key` 是目前共用 selection；`treeviews`、`selected_strut_index`、`selected_geometry_indices`、`current_table` 是既有 table/detail selection projection | 正式輸入維持原 owner，不移入 surface。selection key 留在 Main，所有 active surfaces 只依它畫 highlight |
| `MainPreviewSurface` per-surface state | `Figure`、`Axes`、`FigureCanvasTkAgg`、canvas widget、`PreviewNavigationToolbar`、current x/y limits、`_preview_home_xlim/_ylim`、`preview_counts_text`、`_preview_selection_targets`、`_preview_selection_overlay`、`_preview_interaction_artist_states`、`CADViewInteractionController`、`_preview_pan_pixels_per_data`、`_preview_scroll_after_id`、canvas cursor、toolbar `_zoom_percent`／`_base_message`／message variable／Matplotlib navigation stack | 以上都與特定 axes、canvas 或 toolbar 綁定，MUST 每個 surface 各自持有；不得用 Main 單例欄位驅動 popout |
| Matplotlib connection／lifecycle | 現有 `_build_preview()` 對 scroll、button press、motion、button release 呼叫 `mpl_connect()`，但丟棄回傳 connection ids；現有 callback 也沒有 active guard | 新 surface MUST 保存全部 connection ids、`active` flag 與 failure-report guard，供 idempotent cleanup 與 late-callback short-circuit 使用 |
| Selection／hover／artists | 現有 main preview 有 selection target metadata 與藍色 overlay artists，沒有 hover state 或 hover artists；一般 labels、legend、counts text 會在互動期間暫時隱藏 | selection identity 共用，target metadata／overlay／暫時 artist visibility per-surface；本 change 不新增 hover 功能 |
| Export temporary state | 現有 `_export_preview_image()` 的 `scale_percent`、`file_path`、`original_size`、`original_xlim/ylim`、`export_size`、pixel dimensions 都是 local variables | 不轉成 shared state；改由短生命週期 export-only surface 承接 figure mutation |
| Preview-related caches | Main 沒有獨立 scene/render cache；target list 與 artists 是當次 projection。`solver_memory`、`support_candidate_cache` 只影響正式 workflow／overlay input，不是 preview cache | 不把 Solver caches 搬入 surface，也不為本 change 新增第二份 scene truth |
| Embedded compatibility aliases | `self.figure`、`self.ax`、`self.canvas`、`self.preview_toolbar` 是既有 Main callers／tests 使用的直接 reference | 暫時保留為 embedded surface aliases；不得拿它們指向或操作 popout。其餘 `_preview_*` state 遷入 surface，不建立雙向複製 |
| 不納入本 change | `dxf_import.dialog.DXFImportDialog` 的 `preview_window`、scene、renderer、viewport、view bounds、fit-all、render generation／revision、source-geometry signature、candidate／endpoint hit state、repair preview、visibility controls與 selection overlay；`dxf_import.preview` 的 `PreviewScene`、`PreviewRenderer`、`RenderScheduler`；Solver dialog 中的數值方案 preview | 這些是獨立 DXF／Solver presentation flows，不與 main Matplotlib preview surface 合併或重構 |

### B. `update_preview()` call-site audit

Production code 中只有 `main.py` 呼叫主畫面 `update_preview()`；DXF dialog 的 `_update_preview_*` 是另一套流程。現有 call sites 如下：

| Call site | `preserve_view` | 目的 | 呼叫後直接修改 preview primitives？ |
|---|---|---|---|
| `_project_all_runtime_state()` | default `False` | projection stale 後從 committed state 完整重建 UI | 否；後續只刷新 status、selection/action state 與 title |
| `__init__()` | default `False` | initial data 載入後第一次畫圖 | 否；後續啟動 CAD poll／註冊 root close |
| `_build_ui()` 的「更新圖面」command | default `False` | 使用者手動要求完整重畫 | command reference，無後置 preview mutation |
| `_reset_to_new_project()` | default `False` | New Project 後顯示空／預設完整圖面 | 否；後續刷新 DXF UI、清 dirty |
| `_project_result_adoption()` | default `False` | 採用一般 Solver result 後顯示完整結果 | 否；後續只更新 title／message |
| `_adopt_support_plan_edit()` | `True` | 人工 Support plan 變更後保留目前視野 | 否 |
| `_toggle_result_group_visibility()` support branch | `True` | 整組 Support visibility 變更 | 否 |
| `_toggle_result_group_visibility()` other branch | `True` | 其他 result group visibility 變更 | 否 |
| `_toggle_result_visibility()` | `True` | 單一 result visibility 變更 | 否 |
| `_toggle_support_plan_visibility()` | `True` | 單一 Support plan visibility 變更 | 否 |
| `_adopt_waler_plan_edit()` | `True` | 人工 Waler plan 變更後保留視野 | 否 |
| `_export_preview_image()` | default `False` | 匯出前重建完整配置圖 | **是**；接著改 figure size、`savefig()`，finally 只還原 size／xlim／ylim、draw、push toolbar history／zoom |
| `_complete_dxf_review()` success | explicit `False` | DXF complete 採用新幾何後完整 fit | 否 |
| `_complete_dxf_review()` rollback | explicit `False` | apply 失敗還原舊 Project 後完整 fit | 否 |
| `_handle_input_data_changed()` staged branch | parameter（現有 callers 皆傳 `True`） | staged input/material change 後更新內容並保留視野 | 否 |
| `_handle_input_data_changed()` normal branch | parameter（default／現有 callers 為 `True`） | cell edit、add/delete/reorder 後更新內容並保留視野 | 否 |
| `_apply_cad_event()` | explicit `False` | CAD add/update 後以新幾何完整 fit | 否；後續只更新 title/status |
| `_adopt_material_spec_edit()` | parameter（現有 callers 皆傳 `True`） | material change／result invalidation 後保留視野 | 否；後續只更新 title |
| `_apply_waler_global_result()` | default `False` | global result commit 後顯示完整結果 | 否；後續只顯示摘要與回傳 outcome |

現有 selection-only 路徑 `_sync_preview_to_geometry_selection()`、`_select_preview_target()` 只更新 `_preview_selected_key`、overlay 與 `canvas.draw_idle()`，沒有呼叫 `update_preview()`；這是正確的行為基線。多 surface 實作 MUST 保留此特性，不得因同步兩個視窗而把 selection 改成完整 render。除 export 外，也沒有 caller 在 `update_preview()` 返回後直接修改 axes、canvas、toolbar 或 limits，因此正常內容同步可以集中在新的 multi-surface renderer；export 必須另外隔離。

### C. Selection identity audit

- 現有 `_preview_selected_key` 是字串，不依賴 Matplotlib artist identity；重畫後以新 target list 的相同 key 找回構件，因此基本方向可跨 surface。
- 現有 key 已包含構件類型：`waler:<id>`、`strut:<id>`、`brace:<id>`；Beam／Column point 加入 `<strut-id>:<station>`；Jack 加入 `<zoning>:<support-id>`。`row_index` 只存在 target metadata，不是 shared identity。
- 現有 key **沒有 Project context**；New／Open／Load 若新舊 Project 恰有同 key，且 lifecycle 沒有明確清除 selection，可能把舊 selection 投影到新 Project。另有 surface target 找不到 key 時，現行 `_draw_preview_selection_highlight()` 會直接清空 Main 的 `_preview_selected_key`；若照搬到 popout，popout 的局部失敗或未完成 render 可能錯誤清除 embedded 仍有效的 selection。
- 本設計以 Presentation-only stable `PreviewTargetKey` 解決：key 至少包含 Main 維護的 project-selection scope token、`kind`、必要的 result／zoning scope 與工程 identifier；scope token 不持久化、不進入 Domain model，Project New／Open／Load 採用時更新並清除 shared selection。一般同 Project 重畫則維持 key，使 embedded 與 popout 可對應同一構件。
- 只有 `SupportInputApp` 可改變或清除 shared selection。正式內容 render 後，由成功的 embedded canonical target set 驗證 target 是否仍存在；target 消失或 visibility／Project lifecycle 明確失效時清除一次。surface 自己找不到 target 只能不畫 highlight，MUST NOT清除 shared key。popout render failure 因此不會清掉 embedded 有效 selection。

### D. Export flow audit

現有匯出會 snapshot live embedded figure 的 size／xlim／ylim，接著呼叫 default `update_preview()`：此呼叫會取消 delayed scroll redraw、結束 interaction／pan、清空並重建 axes、targets、overlay、home limits 與 counts artist，最後 `push_current()`。匯出再改 figure size 並 `savefig()`；`finally` 只還原 size、xlim／ylim並再次 push history／更新 zoom，沒有還原舊 home limits、toolbar navigation stack、pending callback、interaction artist state、target／overlay object set 或 toolbar message。

因此現有流程雖可把畫面 limits 拉回去，仍大量修改 live interaction surface，無法僅靠把 `self.figure` 改成 `source_surface.figure` 就可靠隔離。Decision 5 改採短生命週期 export-only surface／render target：它必須重用同一 renderer 與 shared selection key，在指定 export size／DPI 下計算最新完整 home limits並輸出，完成後整體丟棄；source surface 只提供 dialog parent，不被 render 或改寫。這不是第二套 drawing 邏輯。

## Goals / Non-Goals

**Goals:**

- 讓 embedded 與 popout 預覽使用同一套 rendering 與 interaction 行為，不複製工程判斷。
- 讓 shared selection 維持一致，同時隔離兩個 surface 的 viewport、toolbar history 與 callback。
- 保留 `SupportInputApp` 既有 embedded preview attributes 的相容性，縮小無關測試與呼叫端變動。
- 使 popout 建立、刷新或銷毀失敗不破壞主畫面與正式 state。

**Non-Goals:**

- 不把整個 `SupportInputApp` 或所有 drawing helpers 重寫成新的 application service。
- 不建立 framework-neutral scene graph、跨 process viewer 或多 popout window manager。
- 不保存視窗 geometry，不修改 Project payload，也不調整 DXF Review 的 preview implementation。

## Decisions

### Decision 1：共用正式來源、stable selection key、分離 `MainPreviewSurface` state

在 `bracing_optimizer/presentation/` 下建立小型的 main-preview surface 元件。每個 surface 持有：

- `Figure`、`Axes`、`FigureCanvasTkAgg` 與 `PreviewNavigationToolbar`；
- 自己的 `CADViewInteractionController`、依該 surface canvas／axes aspect ratio 計算的 home limits、current limits 與 toolbar navigation stack；
- 自己的 hit targets、selection overlay artists、interaction artist visibility、pan scale、scroll `after` id 與 Matplotlib connection ids；
- owner widget、Matplotlib connection ids、`active`／failure-report flags 與 `dispose()` lifecycle。

`SupportInputApp` 繼續擁有 `walers`、`struts`、`braces`、`result_items` 及 shared selection。shared selection 使用 Presentation-only stable `PreviewTargetKey`，至少包含 project-selection scope token、`kind`、必要的 result／zoning scope 與工程 identifier；它不得包含 artist reference 或 surface-local row index，也不得進入 Project／Domain／persistence。Project New／Open／Load 時更新 scope 並清除 selection，避免相同構件 ID 跨 Project 誤配。

Main 以 `_render_preview_surface(surface, preserve_view)` 把相同正式資料投影到指定 surface。現有 result overlay 與 angle-brace drawing helpers 改為明確接收 surface／axes，而不是暗中假設唯一的 `self.ax`。surface 的 selection callback 只把 stable key 與 target metadata 交回 Main；Main 沿用既有表格／分頁同步後，走 selection-only overlay path 要求所有 active surfaces 更新 highlight。surface 找不到 key 時只是不畫 highlight，不得自行清除 Main selection；只有成功完成 embedded canonical render 後，Main 才可判定 target 已消失並清除一次。

為降低 brownfield 影響，`self.figure`、`self.ax`、`self.canvas`、`self.preview_toolbar` 等既有 attributes 暫時保留為 embedded surface 的 aliases；新程式不得用這些 aliases 操作 popout。其餘 `_preview_*` per-surface state 移入 surface，不在 Main 與 surface 間雙向複製。這是相容層，不是第二份 state。

**Alternatives considered:**

- 同一個 `Figure` 建立兩個 Tk canvas：Matplotlib figure 的 canvas 與 event lifecycle 不適合兩個同時互動的 host，容易讓 draw、toolbar 與 callback 指向錯誤視窗，因此拒絕。
- 關閉主畫面 embedded canvas並把 widget「搬到」`Toplevel`：Tk widget 不能安全 reparent，也會使主畫面在 popout 期間失去預覽，不符合 Spec。
- 為 popout 複製整套 `update_preview()`：短期簡單，但後續 drawing／result visibility 修正會形成兩套邏輯與 drift，因此拒絕。
- 先建立完整 framework-neutral scene graph：長期可能有價值，但超出本功能所需，會把大量既有 drawing code 一併重寫，因此拒絕。

### Decision 2：由 Main 管理單一非模態 `Toplevel`

`SupportInputApp` 保存 nullable 的 popout window 與 surface reference。open command 先檢查既有 window 是否仍有效：有效時執行 `deiconify()`、`lift()` 與 focus；無效時清理 stale reference 後建立新 `Toplevel`。視窗不呼叫 `grab_set()` 或 `wait_window()`，因此不阻擋主畫面。

新視窗使用既有 responsive-window helper 設定較大的 preferred size 與合理 minimum size，且以 root 為 owner。第一次 render 先取得 embedded surface 開啟當下的 current data bounds，待 popout canvas／axes 取得有效大小後，以 popout 自己的 effective axes aspect ratio 對該 bounds 做「只擴展、不裁切」的 aspect fit；結果至少涵蓋 embedded 原本可見範圍，但 limits 不必逐值相同。這個初始化不得寫回 embedded 的 current limits、home limits、zoom 或 navigation stack，之後兩者 viewport 互不影響。

`WM_DELETE_WINDOW` 統一走 `_close_preview_popout()`，先將 surface 標記 inactive，再 dispose surface、destroy window 並清空 references；主視窗既有 close path 亦呼叫同一清理入口。

**Alternative considered:** 每次按鈕都建立新視窗。這會造成內容、selection 與 callback fan-out，增加資源與一致性風險，也不符合單例 Requirement，因此拒絕。

### Decision 3：以 optional callback 擴充既有 toolbar

`PreviewNavigationToolbar` 新增 optional `open_window_callback`。只有 embedded surface 傳入 callback 時，toolbar 才建立文字清楚的「另開視窗」按鈕；popout toolbar 不傳入 callback，因此只保留既有「全圖」與「儲存」，不會產生遞迴 popout 入口。

按鈕由 toolbar 自己管理 layout，但 command 只回呼 Main 的 window lifecycle，不持有 Project 或 popup state。既有 `toolitems` 的「全圖」、「儲存」順序與行為維持不變，且 layout smoke test 覆蓋 900×600 與 1024×768。

**Alternative considered:** 把按鈕放進下方 context toolbar。該 toolbar 會依工作區切換且不是 Preview navigation 的固定操作區，使用者較難理解按鈕作用對象，因此拒絕。

### Decision 4：embedded-first 正式內容 render；selection-only overlay path

`update_preview(preserve_view=False)` 保持既有正式內容 render 入口，但內部流程改為：

1. 先對 embedded surface capture 自己的 current viewport（只在 `preserve_view=True` 使用），再以最新正式資料 render；依最新 rendering content bounds 與 embedded effective axes aspect ratio 計算、保存新的 home limits。
2. 由 embedded surface 成功產生的 canonical target set 驗證 shared stable key；target 已不存在時只由 Main 清除一次 selection。
3. 若 popout active，再對 popout capture 自己的 current viewport（只在 `preserve_view=True` 使用），以同一正式資料 render，並依 popout 自己的 aspect ratio 計算新的 home limits。
4. `preserve_view=True`：每個 surface 套回各自 capture 的 current viewport，但 home limits 保持此次最新計算值；`preserve_view=False`：每個 surface 把 current viewport 設為自己的新 home limits。任何情況都不得把刷新前舊 home limits當作新內容的 fit-all。
5. 最後在所有 active surfaces 依 shared selected key 繪製 overlay，並依各自 current／home limits 更新 zoom；不同 canvas aspect ratio 導致 xlim／ylim 不同是預期行為。

home calculation 的 content bounds 包含本次可見的圍令、支撐、斜撐、角撐、Beam／Column／Jack points 與 Solver result engineering geometry；不以 title、legend、labels、selection stroke 等 screen-space decoration 擴張工程範圍。計算必須使用每個 surface 實際可繪製 axes 的 aspect ratio，採「擴展不足的軸、不裁掉 content」的 fit；新增構件落在舊範圍外時，`preserve_view=False` 的兩個 surfaces 都必須顯示它。這個順序讓 embedded preview 保持主畫面 projection 的必要部分，而 popout 是額外 projection。selection identity 只在 Main 保存；surface target collections 只是當次 artist hit-test projection，不是另一份工程 truth。

單純 selection 改變不得呼叫 `update_preview(preserve_view=False)`。Main 提供獨立 `_apply_preview_selection(key)`／`_redraw_preview_selection_overlays()` 類型的 selection-only path：更新 shared key、table/detail projection、每個 surface 的 overlay 與 message，必要時只做 `draw_idle()`。這條 path 不 clear axes、不重算 home、不 push／reset toolbar navigation，不取消 pan／scroll interaction，也不改 current limits 或 zoom。若 Matplotlib artist lifecycle 迫使某個 surface 重建 artists，必須先 snapshot 並完整還原該 surface 的 current viewport、home limits、zoom 與 navigation stack；不可退回 reset-view render。

### Decision 5：以短生命週期 export-only surface 隔離匯出

toolbar 的 export callback 帶入來源 surface 只用來決定 dialog parent；它不得對來源或另一個 live surface 呼叫完整 render。匯出建立短生命週期 export-only surface／render target，使用同一 `_render_preview_surface()` drawing path、目前正式資料與 shared selection key，在 export size／DPI 下計算自己的最新完整 home limits並輸出，完成或失敗後整體 dispose／丟棄。

export-only surface 不加入 active interactive surfaces，不參與 shared selection callback、toolbar history、pan／zoom 或 popout lifecycle，也不得建立第二套 drawing logic。它可以使用非互動 canvas／最小 render adapter，但必須滿足 shared renderer 所需的 axes 與 target／overlay container contract。匯出倍率、檔案對話框、PNG／JPEG 支援、selection highlight 語意與成功／失敗訊息沿用既有 contract。popup 觸發時，以 popup window 作為 dialog parent，避免對話框落在大圖視窗後方。

**Alternatives considered:**

- 直接參數化現有 export 讓它修改 source surface：現行流程的 `update_preview()` 會重建 axes／targets／overlays／home、取消 delayed redraw、結束 interaction 並 push navigation history，而 `finally` 只還原 size 與 x/y limits；可靠 snapshot／restore 的範圍過大且易漏，因此拒絕。
- 為匯出複製 drawing code：會形成第二套 renderer 與行為 drift，因此拒絕。

### Decision 6：popout failure 與主 projection 隔離

open path 將 window／surface 建立與初次 render 包在一個 failure lifecycle；任一步失敗都先以 atomic gate 將 surface 標記 inactive，再 dispose 已建立資源、destroy partial window、清空 references，並以 root 為 parent 顯示一次錯誤。同一 lifecycle 以 `error_reported`／failure token 保證最多顯示一次錯誤。後續 `update_preview()` 若 embedded render 成功而 popout render 失敗，Main 保留成功的主 projection，將該 popout 標記 inactive、關閉／清理並回報一次錯誤，不把這個 optional surface failure 轉成 `projection_stale`。

surface `dispose()` 必須 idempotent：進入 cleanup 的第一步就是把 `active=False`，之後才取消仍存在的 Tk `after` callback、結束 pan、恢復或捨棄暫時 artist state、`mpl_disconnect` 所有 connection ids。所有 Tk／Matplotlib／resize／delayed redraw callback 與 renderer entry point 都先檢查 `active` 及 generation／failure token；inactive 或 stale generation 立即返回，不得再次 render、cleanup 或顯示錯誤。cleanup 完成後 Main 清除舊 references，下一次 open 建立全新 surface／failure token。主視窗關閉時先走同一 close path dispose popout，再進入 root destroy。

**Alternative considered:** 讓 popout render exception 直接沿 `update_preview()` 往外拋。這會把輔助視窗失敗誤判為整個主畫面 projection 失敗，甚至鎖住後續 mutation，因此拒絕。

## Architecture Alignment

本 change **沿用既有 Architecture，不修改 Architecture 本身**。

| Layer | 影響 | Dependency direction |
|---|---|---|
| Presentation | 新增 surface state、toolbar callback、`Toplevel` lifecycle 與同步 projection | `main.py` 使用 `bracing_optimizer.presentation` 元件；元件只透過 callbacks 回到 Main |
| Application | 無 contract 或 state 變更 | Presentation 仍只讀取／採用既有 Application-owned Project／Result state |
| Domain／Algorithms | 無變更 | 不新增 Tkinter／Matplotlib dependency，不修改工程規則或 Solver |
| Infrastructure | 無變更 | 圖片匯出仍沿用既有 terminal UI flow，不新增 persistence schema |

Single source of truth 如下：Project input 仍由 `ProjectDataModel` 擁有，committed result 仍由 `ProjectResultModel` 擁有，shared preview selection 由 `SupportInputApp` 擁有；每個 `MainPreviewSurface` 只擁有自己的 viewport、artist、hit-test 與 callback state。render 每次從正式來源重建，surface 之間不互相複製工程資料，因此不會形成 drift。

## Backward Compatibility / Persistence Impact

- `update_preview()` 的呼叫方式維持相容；本 change 把既有隱含語意精確化為：每次正式 render 都更新各自 home，`True` 只恢復各自 current viewport，`False` 套用各自的新 home。既有 Main attributes 指向 embedded surface 的 alias 保留。
- 未開啟 popout 時，行為與資源模型應等同目前單一預覽；只多一個 toolbar button。
- 不修改 Project JSON、DXF state、result serialization、設定檔或圖片輸出格式，沒有 schema migration。
- 不新增第三方 dependency；沿用 Tkinter、Matplotlib 及既有 interaction controller。

## Risks / Trade-offs

- **[Risk] 同一份複雜圖面需要繪製兩次，更新成本增加** → 只在 popout 有效時繪製第二次；沿用互動期間隱藏高成本 artists 與延遲 scroll redraw，並以 focused interaction test 觀察卡頓。
- **[Risk] 將既有 `self.ax` drawing helpers 參數化時漏掉某個 overlay 或 hit target** → 先建立 embedded parity tests，再逐 helper 改為明確 surface／axes 參數；比較兩個 surface 的 target keys、counts 與主要 artist 類型。
- **[Risk] 相同 content 在不同 canvas 比例下錯用相同 limits，造成裁切或大量空白** → home 與 popout 初始 viewport 都使用 per-surface effective axes aspect-fit helper，測試只要求涵蓋相同範圍，不要求 limits 逐值相等。
- **[Risk] selection overlay 更新不小心 push／reset navigation history** → selection-only path 禁止呼叫 full renderer，測試在 embedded、popout、table 三個入口前後比較 current limits、home、zoom 與 navigation stack snapshot。
- **[Risk] 視窗關閉後 Tk／Matplotlib callback 晚到** → surface 集中保存 connection ids 與 `after` id，`dispose()` idempotent 並在 callback 入口檢查 active state。
- **[Risk] export-only surface 與 live renderer contract 漂移** → export target 使用同一 renderer protocol 與 parity test，不允許另建 export drawing helpers；它只省略互動 toolbar／callbacks。
- **[Trade-off] 保留 embedded aliases 會留下少量舊介面** → 這是避免無關 caller churn 的相容策略；本 change 不順帶清除，未來只有在 Main preview 完整模組化需求成立時再評估。
- **[Trade-off] 不保存視窗大小與位置** → 避免新增 preference persistence 與多螢幕修復規則；本次每次開啟使用 responsive default。

## Migration Plan

1. 先加入 `MainPreviewSurface`、stable `PreviewTargetKey` 與 toolbar optional callback，以 embedded surface 跑過既有 preview tests，確認單 surface parity與 Project transition selection cleanup。
2. 將 rendering／interaction helpers 參數化並保留 embedded aliases；完成 per-surface aspect-fit home、精確 `preserve_view` 與 selection-only overlay path 後先做 focused regression。
3. 加入單例 `Toplevel` lifecycle、初始 viewport containment、同步 render、single-error inactive cleanup 與 late-callback guards。
4. 加入重用同一 renderer 的 export-only surface，驗證匯出不改任一 live surface state。
5. 執行 focused tests、主視窗 GUI smoke、Presentation／architecture boundary tests，再執行完整 unittest regression。

本變更沒有資料 migration。若需回滾，可移除 popout lifecycle 與 toolbar callback，讓 embedded `MainPreviewSurface` 繼續承接原有單一預覽；Project files 與 results 無需轉換。
