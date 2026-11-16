# DXF 清單背景定位設計

## 閱讀導航

- **P0 現在必讀**：D1「由入口區分背景定位與顯示視窗」、D2「依顯示狀態以最新 selection 延後定位」；焦點保留指不奪焦點，且 hidden viewport 不是定位真相。
- **P1 實作前閱讀**：D3「以行為矩陣與真實 Windows 驗證」、本文件「Preview lifecycle／display state」「架構對齊」「相容性與移轉」；搭配 `proposal.md`「In Scope／Out of Scope」及 delta spec 全部三個 Requirements。
- **P2 需要時再讀**：本文件「風險與取捨」及既有 `tests/test_dxf_review_settings.py` 的座標設定不開預覽測試；本次可先跳過 Solver、辨識與持久化實作。

## 方案摘要

構件清單選取 → 更新既有 selection／明細 → 保留最新定位意圖 → 可顯示的 Preview 原地定位；未建立／不可顯示時不建立、不恢復、不提升，待使用者主動顯示且畫布尺寸有效後定位最新 selection。所有 selection、同步、排程及延後繪圖均不奪走既有操作焦點，也不強制清單取得焦點。主動 Preview 入口保留原流程。

viewport 指圖面顯示範圍，scheduler 指既有合併重繪排程，deferred intent 指「最新既有選取在畫布可用時應被定位」；它不是另一份待定位構件紀錄。「背景」不表示新增執行緒。

## 決策對照

| Decision | 選擇原因 | 拒絕的替代方案 | 對應規格／任務 |
| --- | --- | --- | --- |
| D1 入口分流且不得奪焦點 | 背景流程與主動圖面操作的焦點意圖不同 | 全域 focus policy、在 open 中加 component-tree 特判、提升後再搶回焦點 | 清單背景不奪焦點、操作邊界；tasks 1.1～1.3、3.1 |
| D2 依 display state 消費最新 selection | 視窗存在不代表可顯示，hidden fit 不能替代定位意圖 | 新執行緒／queue、逐選取 viewport cache、hidden bounds 作真相 | 顯示狀態與最新定位；tasks 2.1～2.3 |
| D3 狀態矩陣加 Windows 實證 | mock 只能驗呼叫與 state，不能證明 OS 前景／無閃動 | 只用 mock 或原始碼字串宣稱 GUI 修復 | 全部 Requirements；tasks 1.1～1.3、2.2～2.3、3.1～3.3 |

## 現有脈絡

動機見 `proposal.md`「Why」。讀取目前程式得到以下事實：

- `DXFImportDialog._on_member_selected()` 將正式構件交給 `_select_member(..., source="component_tree", refit=True)`；後者同步明細、重設定位範圍並要求 `RenderDirty.FULL_SCENE`，沒有直接呼叫預覽開啟。
- 同一事件對待修／已排除來源會呼叫 `_select_unresolved_review_item()`；此函式更新來源選取與明細後，無條件呼叫 `_open_preview_window()`。
- `_open_preview_window()` 對既存視窗執行 geometry 還原、`deiconify()`、`lift()`；視窗不存在則建立 Toplevel。`_hide_preview_window()` 目前使用 `iconify()`。
- `_select_unresolved_review_item()` 也被圖面錯誤來源點選共用；不能只因共享函式就把所有來源入口套成清單政策。
- `_focus_problem_record()`、`_begin_candidate_pick()`、`_locate_selected_member()` 及待排除暫存清單有既有主動顯示路徑，應保留。
- `_rebuild_preview_scene()` 遇到 canvas 尚不存在會返回；存在時由目前 selected member／focus handles 建立定位範圍。新 canvas 建立時沿用 `_draw_preview()` 排程。
- 本輪額外唯讀確認 `RenderScheduler.request()` 只合併 dirty flags，並只排一個 `after_idle(self.flush)`；`flush()` 呼叫 renderer 時不保存 member target。既有 renderer 再讀目前 selection／focus，已具備 latest-state consumption 的基礎，不需新增 generation queue 或第二套 scheduler。
- `TreeSelectionSynchronizer` 以既有 generation 抑制程式化選取事件；`tree.focus(iid)` 是 Treeview 項目 focus，不能誤當成 OS／widget keyboard focus 的證據，也不授權新增 `focus_set()`／`focus_force()`。
- `_rebuild_preview_scene()` 目前僅檢查 canvas 存在，並以 `max(canvas.winfo_width(), 100)`／高度同類處理建立 viewport；未判斷 Preview 是否可顯示。這個尺寸墊值不能證明 hidden canvas 具有有效顯示尺寸。
- `_open_preview_window()` 恢復既存視窗後直接返回；Toplevel Configure 目前只保存 geometry，canvas Configure 會排重繪，但 full scene 只有 bounds 為 `None` 時才重新 fit。因此不能假定恢復時必然重新定位：若 hidden render 已消耗 bounds invalidation，單靠之後一次重繪不足以保證用有效尺寸重建 fit。

直接開啟／恢復／提升 Preview 的已知副作用仍只在 unresolved／excluded 來源路徑。本輪沒有執行測試或實際 GUI，也沒有新增正式構件會直接跳窗的證據；formal member 必須先重現、找到具體 callback／idle／Configure／同步副作用，才可最小修正，不得憑推測改 `_select_member()` contract。

建立本設計的原因是共享來源選取入口與延後繪圖的互動，需要先固定視窗政策，避免小修破壞問題定位或圖面選取。

## 設計目標與非目標

目標是以局部 Presentation 調整消除清單選取造成的視窗副作用，保留既有明細、定位與選取語意。非目標是新增視窗管理框架、背景執行緒、偏好開關或重構 controller／workflow。

## 決策

### D1：由入口區分背景定位與顯示視窗

背景入口限主構件清單正式 member、unresolved／待修 source 與 excluded source selection。在 `_select_unresolved_review_item()` 使用既有 `source="component_tree"` 分流，保留選取、明細、bounds invalidation 與既有排程，但不呼叫 `_open_preview_window()`。正式構件沿用 `_select_member()`，先做行為／Tk 重現，只有定位到具體副作用才改相應 callback。

主動入口包括使用者開啟 Preview、「定位至構件」、問題清單／明細定位、需要圖面的 candidate／geometry editing、待排除暫存清單及其他既有明確圖面操作。沿用它們的 `_open_preview_window()` 或正式主動顯示流程；該入口原本允許的 restore／deiconify／lift 保持不變。不得全域移除其顯示行為，也不得在 `_open_preview_window()` 加 component-tree 特判。

背景 selection callback、selection synchronization、render scheduling 及延後 idle／render callbacks 都不得主動轉移 Review／list 焦點至 Preview。清單原有 keyboard focus 時，所有相關 callbacks 完成後仍在清單；若使用者另外操作，或其他明確且非本次背景定位造成的合法 UI 行為改變 focus，則尊重該變更，不搶回清單。

禁止 Preview lift／focus、先提升 Preview 再提升 Review、對 Review／list 使用 `focus_force`、deiconify 後搶回焦點，或一般 render callback 重設 list focus。滑鼠 selection 沿原生 widget 行為，不額外補 `focus_force`；這是防止背景流程奪焦點，不是設計全域強制焦點政策。

Preview → list synchronization 沿用 `TreeSelectionSynchronizer` 去重，不拉回 Review keyboard focus，不再次進入清單 → Preview 背景選取形成循環；不改動其既有 selection identity／同步契約。

### Preview lifecycle／display state

以下是 Presentation 的顯示分類，不新增持久化狀態機或視窗操作入口；判斷須同時考慮存活視窗、實際 window state／viewability 與有效 canvas dimensions，不能只用 `preview_window is not None` 或 `winfo_exists()`。

| 狀態 | 目前程式與 Tk 的具體對應 | 主清單背景選取政策 | 最終 fit 時機 |
| --- | --- | --- | --- |
| A `not-created` | 尚無存活 Preview Toplevel／canvas；失效 reference 不等於存活視窗 | 更新 selection、明細及定位意圖；不得建立 Toplevel／canvas，不呼叫 `_open_preview_window()` | 使用者主動建立，且 canvas 可顯示、尺寸有效後 |
| B `exists-but-not-displayable` | 目前 `_hide_preview_window()` 使用 `iconify()`，Tk state 為 `iconic`；若既有 Tk 狀態為 `withdrawn` 同樣處理。建立／恢復中 canvas 尚未 mapped 或尺寸無效也先視為不可完成 fit | 更新最新 selection／focus、明細及定位意圖；保持原 window state，不 deiconify／restore／lift／focus | 使用者主動顯示／恢復，或同次主動顯示的 Configure 使 canvas 有效後 |
| C `visible/displayable` | 存活 Preview 已可顯示，canvas 已映射且實際尺寸具有效顯示意義；不是被 `max(..., 100)` 墊高的數字 | 沿既有 render／viewport 原地定位最新 selection，不 lift／focus | 既有 scheduler 的有效畫布 render |

目前 Preview 沒有額外的 withdraw 按鈕，本 change 不新增它；`hidden`／`minimized` 是使用者語言，現有關閉入口實際對應 `iconic`，不能宣稱兩個不同入口已存在。C 仍可位於 Review 後方或另一螢幕，並不要求其成為前景。視窗可見但尺寸尚不可用時，不因物件存在而提早宣告 fit 完成；沿既有 Configure／render 取得有效尺寸後再定位。不新增任意最小像素門檻作為工程規則。

### D2：依顯示狀態以最新 selection 延後定位

正式構件選取以既有 `SelectionState`／selection controller 為準；來源列以既有 `selected_review_item_key`、`focus_handles` 與清空正式 selection 的路徑為準。這些最新既有狀態是 A、B、canvas dimensions 無效時的 authoritative deferred intent；`preview_view_bounds` 是可丟棄的投影，不是第二份選取或延後定位真相。

針對前述白箱已知的 displayability／fit 缺口，規劃的最小修正限既有 Presentation 繪圖與顯示生命週期：

1. selection 仍立即更新明細，並使原 bounds／fit 投影失效；A 不建立視窗，B 或無效 dimensions 不消耗這次待定位意圖為「最終 fit 已完成」。可以讓 bounds 保持 `None` 或視為 stale，無須要求 hidden canvas 先畫出正確最終 viewport。
2. 在既有 full-scene fit 路徑判斷實際可顯示狀態與有效尺寸；不可完成 fit 時保留失效語意，不以 clamp 後的寬高完成最終定位。其他 selection／detail synchronization 不因延後 fit 而延後。
3. 主動 `_open_preview_window()`／既有正式顯示流程仍可 restore／deiconify／lift。顯示／canvas 建立或有效 Configure 後，沿既有 render scheduler 補足一般性的重繪請求，使用當時最新 selection 與有效 dimensions 重建失效 fit。此接線只處理通用顯示／尺寸準備完成，不在 open 函式加入 component-tree 分支，也不另設 scheduler。

`RenderScheduler` 只合併 dirty flags，renderer 消費最新 state，故不新增 generation queue。A→B→C 中的 A／B 延後 callback 即使晚於 C 執行，也只能消費目前 C，不得恢復 A／B 的 selection、focus handles 或 viewport，不得 restore／lift Preview 或奪焦點。B 狀態不宣稱最終 viewport 已正確；恢復且 canvas 有效後只能定位 C。

不得新增 persistent pending preview member、selection queue、A／B／C 各自 cached viewport、背景執行緒或依舊選取保存的另一套定位資料。若後續白箱／行為證據發現現有 scheduler 還有其他缺口，先在 planning 記錄具體失敗點與最小修正，再決定是否需要調整，不自行擴大架構。

### D3：以行為矩陣與真實 Windows 驗證

- `tasks.md`「驗收矩陣」的四種選取逐一跨 A／B／C 驗證，包含明細、selection／source focus facts、window state、原地定位或 deferred intent；B 要逐驗實際 `iconic` 與可取得的 `withdrawn`。未建立時確認沒有 Toplevel／canvas 建立。
- 於相鄰 selection 測試驗證背景路徑不呼叫 Preview open／restore／lift／focus，也不使用 Review lift／`focus_force` 或 render callback 重設 list focus。mock call assertions 可協助證明沒有這些副作用，不能單靠原始碼字串檢查或 mock 證明 OS focus。
- 真實 Tk 行為測試在 keyboard focus 原在 list 的前提下，透過滑鼠／方向鍵選取，排空 selection synchronization 與本次全部 idle／render callbacks，再確認 focus 仍在 list。另測原焦點在別處、合法後續操作改焦點不被 callback 覆蓋，以及 Preview → list 同步不反向搶 focus／循環。
- A→B→C 快速切換包含 formal／source 混合、晚到 A／B callback 及 B 恢復；驗證目前 selection／focus handles 不倒退，可顯示時 viewport 為 C，不可顯示時保留延後意圖且不 restore／lift，主動顯示後才以有效尺寸定位 C。
- Windows 真實 GUI 至少覆蓋 Review 後方可見、最小化、現有關閉入口的「隱藏」、尚未建立、滑鼠／方向鍵連續選取、idle 後無跳窗及主動 Open；有雙螢幕時補驗。`iconic` 與現有「隱藏」為同一路徑時如實記錄；withdrawn 無既有入口時只列 Tk 可測狀態，不虛構使用者操作。
- GUI 環境無法執行時明確記錄「OS-level focus／foreground behavior 尚未驗證」。單元／mock 僅證明呼叫及 selection／render state，不能替代 OS-level 前景、焦點及無閃動的實際證據。

以上是後續 apply 的測試規劃，本輪不修改 tests、不執行 production tests、GUI validation 或 implementation verification。

## 架構對齊（Architecture Alignment）

沿用 `docs/ARCHITECTURE.md` 的 Presentation ownership：`dialog.py` 決定視窗互動與重繪，`controllers.py` 管理既有 selection，`preview.py` 提供排程與繪圖工具。正式幾何／工程資料的唯一來源仍為目前 Review workflow snapshot；即時與延後定位意圖則以 D2 的既有 Presentation selection／focus state 為準，兩者責任不同，hidden viewport 不成為任何一方的真相。本次不讓 workflow、Domain 或 Algorithms 依賴 Tkinter，也不修改依賴方向。

既有角色／高程過濾、來源定位例外與問題明細均重用原 helper，沒有新增辨識、合法性或診斷邏輯。`docs/ARCHITECTURE.md`、`docs/DOMAIN.md`、`docs/SOLVER.md` 不需因本次局部互動修改更新。

## 風險與取捨

- 共享來源選取路徑可能影響圖面點選 → 僅對主構件清單入口調整，保留既有同步去重測試。
- 延後 callback 或視窗 Configure 可能在選取之後才造成跳窗 → 測試必須排空 idle 更新，再核對焦點與視窗狀態。
- hidden／iconic canvas 可能讓 bounds 提早被消耗 → 保留失效投影，在有效尺寸與 latest selection 下沿既有顯示／Configure／排程完成 fit，不把 hidden viewport 當真相。
- 作業系統前景規則無法完全用單元測試覆蓋 → GUI 測試加 Windows 實際操作，區分驗證與未驗證項目。

## 相容性與移轉

不新增 dependency、持久化欄位、schema migration 或 UI preference。Pause／Resume 繼續建立既有 session，清單背景政策每次一致生效；初次 Review 自動開預覽的行為保持原狀。發行依一般程式更新；若需回退，只撤回本次 Presentation 變更，不需轉換 Project。實作驗證後更新 `docs/WORKFLOW.md` 第 5 節，僅描述已成立行為。

本輪只更新 planning artifacts，不執行上述移轉／實作／測試與長期文件任務。產品與工程契約沒有待決問題；正式構件跳窗原因及 Windows GUI 證據尚未取得，保持為後續證據門檻，不能標成已驗證。
