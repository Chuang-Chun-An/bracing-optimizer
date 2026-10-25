# Design

## 閱讀導航

- **現在必讀**：Decision 1「host mode／transition generation」、Decision 2「commit barrier」、Decision 3「viewport snapshot」及 Decision 6「完整 disposal」；這四項決定核心生命週期與資料流。
- **實作 renderer／selection／aliases 時閱讀**：Decision 4 與「Compatibility alias 白箱盤點」；staged target 必須明確傳入，recovery／closing 不得 fallback 至 stale alias。
- **實作 placeholder／layout 時閱讀**：Decision 5；確認 placeholder 不持有 Matplotlib 資源，且通過既有 900×600、1024×768 smoke 基準。
- **實作 failure／export 時閱讀**：Decision 7～8；確認 cleanup 順序、recovery retry 與 export-only surface 不破壞單一 interactive surface 契約。
- **需要時再讀**：Risks、Migration Plan 與 Rejected Alternatives。Domain、Solver、DXF Review 與 persistence 文件可先跳過，除非實作發現跨層依賴。

## 方案摘要

`SupportInputApp` 保留一個 persistent preview host frame，但 host 在穩定狀態只呈現下列其中一種模式：

```text
EMBEDDED_ACTIVE ──stage+commit popout──▶ POPOUT_ACTIVE
       ▲                                      │
       └────stage+commit embedded─────────────┘

任何 stage failure：rollback staged target，來源保持 active
active popout runtime failure：POPOUT 立即 inactive → snapshot → embedded fallback
fallback 也失敗：完整 cleanup → RECOVERY_PLACEHOLDER
```

`POPOUT_ACTIVE` 時，主畫面 host 只包含輕量 placeholder；embedded `MainPreviewSurface` 已先設為 inactive，再完整 dispose 並解除 Tk／Matplotlib 資源。建立下一個 surface 時允許短暫 staging，但 staged surface 不可互動、不可由 active resolver 取得，也不可接受一般正式 update。它只有在 commit barrier 證明內容對應最新 projection generation 後，才可成為 committed active surface。

## 決策對照

| Decision | 影響的 Spec Requirement／Scenario | 對應 Task |
|---|---|---|
| Decision 1：host mode、transition generation 與重入 | lifecycle、重複操作、stale callback、staging shutdown scenarios | Group 1、4 |
| Decision 2：兩階段切換與 commit barrier | first render 後 refresh／selection／targets、多次 pending refresh scenarios | Group 2 |
| Decision 3：surface-neutral snapshot 與 viewport fallback | 開啟、恢復與 recovery → embedded／popout scenarios | Group 2 |
| Decision 4：active routing、canonical selection 與 aliases | 正式刷新、selection 與 alias lifecycle scenarios | Group 3 |
| Decision 5：placeholder 是純 Tk Presentation | placeholder、recovery action 與 layout scenarios | Group 1、4 |
| Decision 6：舊 surface 必須完整 disposal | 單一 live Figure／Canvas、rollback 與 cleanup scenarios | Group 1、2 |
| Decision 7：runtime failure 的 inactive／cleanup 順序 | popout failure、double failure、late callback scenarios | Group 4 |
| Decision 8：recovery 仍使用 export-only surface 匯出 | embedded／popout／recovery export scenarios | Group 5 |

## Context

See `proposal.md` - Why。

目前白箱結構如下：

- `MainPreviewSurface` 已集中 Figure／Axes／Canvas／Toolbar、viewport／home、targets／overlay、interaction、connection／after ids、`active` 與 idempotent `dispose()`，適合作為 surface resource boundary；但現行 `dispose()` 只讓 callback 失效、取消已登記 after、disconnect／unbind 並清空部分集合，尚未釋放 Figure／Axes／Canvas／Toolbar／owner references或銷毀 Tk widget，不能直接視為本 change 所需的完整 disposal。
- `SupportInputApp` 持有 shared `PreviewTargetKey` selection、project selection scope、embedded／popout references 與 failure generation；這些仍是 Presentation state。
- `_active_preview_surfaces()` 目前可回傳 embedded 與 popout；`update_preview()` 固定 embedded-first，然後才 render popout。
- `self.figure`、`self.ax`、`self.canvas`、`self.preview_toolbar` 與舊 `_preview_*` 欄位目前是 embedded compatibility aliases。
- popout 建立目前會在 first render 前把 window／surface 放入 host references，surface 預設 `active=True`，且建立流程呼叫 `window.update_idletasks()`、`canvas.draw()`；resize／Tk／Matplotlib callback 可以在 transition 邊界被觸發，因此不能證明流程完全不可重入。
- `MainPreviewSurface.schedule_after()` 會捕捉 surface generation並檢查 `active`，但 toolbar `home()` 使用的 `after_idle()` 不在 surface `after_ids` 中；WM_DELETE_WINDOW、failure handler 與 host alias swap 也尚未受統一 transition generation保護。
- popout 初次 viewport 來自 embedded current viewport；selection 的 canonical target disappearance 目前只由 embedded render判定；popout failure 假設 embedded 已存在。
- export 已使用短生命週期 `FigureCanvasAgg` export-only `MainPreviewSurface` 並重用正式 renderer。`source_surface` 只用於 dialog parent；沒有 source 時已有 `self.root` fallback。export 使用 `preserve_view=False` 依正式 Project／Result／visibility重畫，會讀取 shared selection 但不會清除它，也不依賴 interactive viewport或toolbar history。
- 主視窗 `minsize` 以 900×600 為目標並受 monitor work area 上限限制；現行 layout smoke明確覆蓋 900×600與1024×768。預設 geometry在較小工作區可降至720×560，但目前沒有同等級的720×560 smoke assertion，本 change不擴張既有 layout contract。

因此本 change 不需要新的 rendering logic；需要的是將 host、aliases、canonical target validation 與 failure fallback 從「embedded 永遠存在」改為「committed active surface」語意。

## Goals / Non-Goals

**Goals:**

- 穩定狀態最多一個 active interactive preview surface，避免 embedded／popout 重複 render。
- 以明確狀態機管理 surface 建立、staging、commit、cleanup 與 placeholder projection。
- 切換時保留 shared selection 與來源 current viewport 所涵蓋的工程範圍，同時由目標 surface 重新計算 home limits。
- 保留既有 renderer、export-only isolation、Project／Result／dirty／persistence semantics。
- 讓建立、關閉及 runtime failure 都有原子 rollback 或可重試 fallback。

**Non-Goals:**

- 不移動 Tk canvas widget 到另一個 parent；Tk widget 不採 reparent 方案。
- 不嘗試序列化或移植 Matplotlib toolbar back／forward stack。
- 不修改 drawing content、selection identity、工程判斷或 Solver overlay。
- 不建立通用 window manager 或跨其他 preview 的大型 abstraction。

## 專有名詞與 state ownership

- **preview host**：主畫面既有 preview 區域的 persistent Tk container；負責呈現 embedded surface 或 placeholder。
- **committed active surface**：唯一可接收正式 render、selection overlay 與互動 callback 的 live `MainPreviewSurface`。
- **staged surface**：切換期間新建立、尚未接管一般 callback／update 的目標 surface；只允許初次正式 render 與驗證。
- **surface snapshot**：Presentation-only handoff value，至少包含來源 current viewport；不包含 Project／Result、artists、canvas、toolbar stack 或工程 identity。
- **last committed snapshot**：最近一個仍有效 committed surface 所留下的純值 snapshot，供 failure／recovery 在來源已無法讀取時使用；不是 live surface。
- **projection generation**：只用於判斷 staged render 是否對應最新正式 preview input／shared selection projection 的單調版本或等價 token。
- **transition generation**：每次 open、restore、failure fallback 或 recovery retry取得的單調 lifecycle token，用來拒絕 stale callback。
- **inactive**：surface 已失去 active 資格，不得再接受互動、正式 render或新 callback，但在 failure snapshot 階段可能暫時仍持有實體資源。
- **disposed**：surface 的 callbacks、references、artists、Figure／Axes／Canvas／Toolbar 與 Tk widgets 已依完整 disposal contract解除；不得再被 aliases或collections取得。
- **recovery placeholder**：active surface 無法恢復時顯示的輕量主畫面狀態，提供 retry；不是第二份 truth。

single source of truth：

- 工程內容：既有 `ProjectDataModel`／`ProjectResultModel`／結果可見狀態。
- selection：`SupportInputApp._preview_selected_key` 與 project scope。
- active surface identity：`SupportInputApp` 的 preview host mode 與單一 `_active_preview_surface` reference。
- per-surface interaction state：當下 `MainPreviewSurface`；surface dispose 後不得保留 artist、callback 或 toolbar history 作為另一份 live state。
- transition／projection generation、pending refresh、last committed snapshot：`SupportInputApp` 的 Presentation-only lifecycle metadata，不得寫入 Project／Result／persistence。

## Decisions

### Decision 1：以 host mode、transition generation 與明確重入規則取代「embedded 永遠存在」假設

在 `SupportInputApp` 維護明確模式，至少包含：

- `EMBEDDED_ACTIVE`
- `POPOUT_STAGING`
- `POPOUT_ACTIVE`
- `EMBEDDED_STAGING`
- `RECOVERY_PLACEHOLDER`
- `CLOSING`

穩定模式為 `EMBEDDED_ACTIVE`、`POPOUT_ACTIVE` 或 `RECOVERY_PLACEHOLDER`。每次 embedded → popout、popout → embedded、failure fallback 或 recovery retry 都先遞增 host-owned `transition_generation`。staged surface、Toplevel／WM_DELETE_WINDOW、Tk after／idle、Matplotlib、resize、delayed redraw、failure handler、commit與rollback callback均捕捉自己的 transition generation、預期 mode及surface generation。

callback 只有在三項條件同時成立時才能改變 lifecycle：generation等於目前generation、host mode等於預期mode、target/source reference仍是該transition登記的物件。否則一律安全no-op，不得進入renderer、commit／rollback、修改active reference或aliases、顯示錯誤、dispose任何surface或改變placeholder。同一transition／failure generation只允許一個使用者可見錯誤。

`_active_preview_surfaces()` 應在穩定狀態回傳零或一個 surface；零只允許 `RECOVERY_PLACEHOLDER`／`CLOSING`。新增 `_resolve_active_preview_surface()` 作為一般正式 renderer、selection、interaction 與active-surface dialog parent的routing boundary；staging與export-only renderer一律接收明確target，不經此resolver。

mode command matrix：

| Mode | command／callback | 行為 |
|---|---|---|
| `POPOUT_STAGING` | 重複 open | no-op或安全叫回目前staged window；不得建立第二個popout |
| `POPOUT_STAGING` | restore embedded | 來源已是embedded；不得建立另一個embedded |
| `POPOUT_STAGING` | staged WM_DELETE_WINDOW | 取消目前staging或no-op；不得破壞active embedded |
| `POPOUT_STAGING` | `update_preview()` | 只提升projection generation／pending refresh；不得同時render source與target |
| `EMBEDDED_STAGING` | 重複restore／close | 讓既有transition完成或rollback；不得建立第二個embedded |
| `EMBEDDED_STAGING` | popout WM_DELETE_WINDOW | 不立即destroy來源popout；由既有transition決定commit或rollback |
| `EMBEDDED_STAGING` | 再次open popout | no-op；不得建立第二個popout |
| `EMBEDDED_STAGING` | refresh | 只標記pending refresh，由commit barrier處理 |
| `RECOVERY_PLACEHOLDER` | retry embedded／reopen popout | 同一時間只建立一個staged target；成功後才離開recovery，失敗則回到recovery |
| `CLOSING` | open／restore／retry／refresh／selection redraw／failure fallback／late callback | 全部no-op；不重建surface、不顯示額外preview error |
| 任一staging | main shutdown | 遞增generation並進入`CLOSING`，禁止commit，直接完整cleanup active與staged resources |

**理由**：現有 `MainPreviewSurface` 已提供正確 per-surface resource boundary，不需要再建立 manager class；把 mode 與 active reference 留在 `SupportInputApp` 可保持變更限於 Presentation。

**Rejected alternative**：只用 `pack_forget()` 隱藏 embedded。這仍保留 Figure／Canvas、callbacks 與雙 surface render，無法達成資源與單一 surface 目標。

### Decision 2：open／restore 採 stage → commit barrier → commit，禁止過期 staged surface 接管

embedded → popout：

1. 從 embedded capture `PreviewSurfaceSnapshot`。
2. 遞增transition generation，建立不可互動且尚未對使用者顯示的 staged popout；renderer必須明確接收該target，不透過active resolver。
3. 記錄render開始時的projection generation，以同一renderer完成first render、content／home計算、aspect-fit current viewport與shared selection projection。
4. 進入commit barrier：若目前projection generation不同、pending refresh存在、shared selection或canonical target input已改變，清除pending標記並以最新正式state重新render同一staged target。多次變更合併為一次必要render；render期間又發生變更則重複barrier，直到generation穩定。
5. final validation確認rendered generation等於目前generation、沒有pending refresh、target registration與selection projection屬於最新內容、canvas／toolbar ready且transition generation／mode仍有效。
6. commit：先將active reference／compatibility aliases指向popout並使其可互動，再顯示placeholder；embedded立即inactive並進入Decision 6完整disposal。
7. 若2～5失敗，只完整dispose staged popout，embedded保持active；不得先顯示placeholder或清除有效selection。

popout → embedded：

1. 從 popout capture snapshot，但先不 destroy popout。
2. 在main preview host建立尚未mount為active projection的staged embedded，以相同commit barrier渲染最新正式內容並套用handoff viewport／selection。
3. commit：active reference／aliases指向embedded，移除placeholder，再將popout設為inactive並完整dispose／destroy window。
4. 若staging或final validation失敗，完整dispose staged embedded、保留popout active，取消這次close／restore。

staged surface以`active=False`或等價不可互動狀態建立，但需要獨立的staging render permission；不得為了讓現行renderer通過`active`檢查而先把它視為committed。commit barrier是唯一能把staged target轉為active的入口。selection canonical validation在final render完成後、commit boundary內使用最新target set；過期staged target set與來源surface都不得清除selection。

commit後才到達的refresh才交由active-surface scheduler coalesce。不得設計成「先commit，再用pending refresh補畫」，因為那會讓過期target、selection或home limits短暫成為正式projection。

**理由**：正常 close 也可能因 Tk／Matplotlib 建立失敗；先銷毀來源會造成無預覽 dead end。現行open流程又會執行`update_idletasks()`與draw並建立callback，無法證明transition完全不可重入，因此必須以projection generation與final validation建立可驗證commit boundary。

**Rejected alternative**：先 dispose 來源再建立目標。資源峰值更低，但任何 creation failure 都會讓主畫面失去可用 preview，與 failure contract 衝突。

### Decision 3：snapshot 只交接 current viewport；home 重算，recovery 使用明確 fallback

`PreviewSurfaceSnapshot` 是immutable Presentation-only value，保存來源current x/y limits與snapshot validity／來源generation等簡單metadata；必要時可保存使用者可見zoom message的display value供transition測試，但不保存home limits、artists、Axes、Canvas、hit targets、selection overlay、toolbar stack或工程identity，也不得寫入Project／Result／persistence。

目標初次 render 的順序：

1. 使用最新正式內容計算目標自己的 content bounds 與 aspect-fit home limits。
2. 對來源 current viewport 做目標 canvas aspect-fit，只擴展、不裁切來源可見範圍。
3. 將該結果設為 current viewport。
4. toolbar history 清空並以該 current viewport `push_current()` 一次。

有效committed surface在完成正式render、viewport interaction或切換前capture後，可更新`last_committed_snapshot`。surface一旦disposed，任何retry都不得再從該surface、compatibility alias或舊generation callback讀viewport。

一般surface切換優先使用切換當下來源snapshot。若進入`RECOVERY_PLACEHOLDER`，retry viewport來源依序為：

1. 最後一份有效`last_committed_snapshot`。
2. snapshot不存在或無效時，使用目標surface依最新rendering content計算的新home limits。
3. 沒有可繪內容時，使用renderer既有safe empty-preview viewport／home behavior。

不論current viewport來源為何，目標home limits一律由最新rendering content與目標canvas aspect ratio重新計算；transferred current viewport只作初始參考，並以目標比例只擴展、不裁切。`preserve_view=True／False`在切換完成後仍依active surface現有契約運作。

**理由**：home 代表最新完整內容，不能跨 canvas 複製；Matplotlib navigation stack 綁定 surface，不應攜帶 artist／axes identity。保留可見範圍並重啟 history 是明確且可測試的產品語意。

**Rejected alternative**：複製 toolbar internal stack。這依賴 Matplotlib backend 私有結構，且可能攜帶已銷毀 Axes reference。

### Decision 4：compatibility aliases 與 canonical selection validation 都跟隨 committed active surface

`self.figure`、`self.ax`、`self.canvas`、`self.preview_toolbar`、`self.preview_interaction` 與舊 `_preview_*` aliases 在每次 commit 後重新綁定 committed active surface；dispose 前先完成 alias swap，避免 late synchronous code 看見 disposed object。`RECOVERY_PLACEHOLDER` 時 aliases 清為明確 sentinel／`None`，所有 preview entry points 必須先經 resolver，不得 fallback 到 stale embedded alias。

正式 renderer 對 committed active surface 完成 target registration 後，該次 target set 即為 selection canonical validation source；不再固定由 embedded 判定 target disappearance。staged render 不得清除 shared selection，只有 commit 後的新 active canonical target set 可驗證並清除失效 target。table／preview selection change 只 redraw committed active surface，不建立另一 surface，也不 reset viewport。

`update_preview(preserve_view)` 改為：

- 有 committed active surface：只 render 該 surface。
- staging 中：提升projection generation並設定pending refresh，不render source＋target兩次；由Decision 2 commit barrier在commit前更新staged target。
- recovery placeholder：保留 latest formal state，不建立隱藏 surface；由 retry action 進入 staging。
- closing：no-op。

#### Compatibility alias 白箱盤點與分類

| 分類 | 現行symbol／call-site群組 | 本change契約 |
|---|---|---|
| 1. 必須有committed active surface | `self.figure`、`self.ax`、`self.canvas`、`self.preview_toolbar`、`self.preview_interaction`；`_capture_preview_home_view`、`_get_preview_zoom_percent`、hit test、pan／zoom／home與interactive draw | 先經`_resolve_active_preview_surface()`；若使用者直接觸發且無active surface，顯示可理解訊息，不讀stale alias |
| 2. 無active時安全no-op | selection overlay redraw、toolbar message、recovery／closing的一般refresh與late interaction callback | 保留shared selection／formal state，但不建立surface、不進renderer、不讀`self.ax`／`self.canvas` |
| 3. staging專用 | `_render_preview_surface`、`_register_preview_segment`、`_register_preview_point`、result overlay與drawing helpers | 必須明確接收staged target與有效transition generation；不得透過active resolver或alias取得target |
| 4. host-specific | `_embedded_preview_surface`、`_preview_popout_surface`、`_preview_popout_window`、persistent host、placeholder與window protocol | 只供factory／mode／window ownership；不得被一般renderer當作fallback active reference |
| 5. shutdown／cleanup | `_close_preview_popout`、failure handler、main close、surface `dispose()`、after／connection／binding ids | 依generation與mode判斷ownership；只cleanup自己登記的source／target，不得碰新generation surface |
| 6. export-only | `_export_preview_image`、`MainPreviewSurface.create_export`、explicit export render與savefig | 不依賴committed active interactive surface；source只決定dialog parent，無source時使用root |

舊surface-local compatibility欄位包括`_preview_home_xlim`、`_preview_home_ylim`、`_preview_selection_targets`、`_preview_selection_overlay`、`_preview_interaction_artist_states`、`_preview_pan_pixels_per_data`與`_preview_scroll_after_id`；它們不得在recovery／closing保留disposed物件。`_preview_selected_key`與`_preview_project_scope`則是`SupportInputApp`共用selection state，不屬於surface alias，仍由既有project切換與target disappearance規則清除。

現行direct `draw_idle()`、`get_xlim()/get_ylim()`、`set_xlim()/set_ylim()`、toolbar `update()/push_current()/home`分布於home／zoom helpers、interaction handlers、scroll／resize delayed callbacks、surface render與viewport handoff。實作時每個call site必須落入上表其中一類；一般入口不得使用「explicit surface為None時改讀`self.ax`」作recovery fallback。drawing helpers中`ax=None → self.ax`的compatibility fallback只允許committed active path；staging與export一律明確傳入target axes。

**理由**：現有 drawing／interaction call sites 已大量透過 aliases；讓 aliases 跟隨 active surface可降低一次性重構範圍，同時避免 stale reference。

**Rejected alternative**：保留 aliases 永遠指向 embedded headless Figure。這會維持第二份 Matplotlib state，且 canonical targets 仍可能與 popout drift。

### Decision 5：主畫面 placeholder 使用 persistent host frame 的純 Tk projection

`_build_preview()` 建立 persistent host frame，embedded canvas／toolbar 或 placeholder 都是其可替換 children。placeholder 只包含背景、短狀態文字與兩個 command：

- 叫回獨立預覽：deiconify／lift／focus 現有 popout。
- 恢復主畫面預覽：觸發 Decision 2 的 popout → embedded transition。

`RECOVERY_PLACEHOLDER` 使用相同 frame，但文字改為預覽暫時不可用，command 提供重試 embedded、重新開啟 popout及圖片匯出。兩種retry共用Decision 1的single transition gate，同一時間只能建立一個staged target；placeholder不持有Figure、Axes、Canvas、Toolbar、selection overlay或hit targets。

layout smoke沿用現行明確基準，驗證900×600與1024×768下狀態與command可見且不擠壓主action row；無display環境的skip只記錄為未取得GUI執行證據，不得當作通過。主視窗預設geometry在小工作區可能低至720×560，但現有測試未把它建立為同等layout acceptance，本change不自行擴張。精確色彩與spacing沿用現有ttk theme，屬Implementation Choice。

**理由**：persistent host 避免重建主 layout／PanedWindow，且可以明確證明 placeholder 資源集合不包含 Matplotlib surface。

### Decision 6：inactive 與 disposed 是兩個不同階段；成功commit後舊surface必須完整disposal

`active=False`只代表surface立即失去interaction／render資格，不代表資源已釋放。完整disposal是idempotent resource boundary，順序為：

1. 先設為inactive並遞增surface generation，使新callback無法登記、既有guarded callback失效。
2. 取消surface與toolbar所屬的Tk after／after_idle callbacks。
3. 結束pan／scroll interaction，disconnect全部Matplotlib connection ids，解除Tk bindings與resize／delayed redraw。
4. 清除interaction artist visibility state、selection overlay、hit targets、counts artist與toolbar navigation history。
5. 解除toolbar、interaction、owner、Figure、Axes與Canvas之間的references，使用backend適合的方式dispose drawing resources。
6. 銷毀或解除該surface的Tk canvas／toolbar widgets；popout另destroy其Toplevel。
7. 從active reference、host-specific surface collection與所有compatibility aliases移除。

成功commit時，source在alias swap後立即執行完整disposal；不得只`pack_forget()`或保留hidden Figure／Canvas／inactive `MainPreviewSurface`。rollback只完整dispose staged target，原source保持active。staging的短暫雙資源峰值是原子rollback的必要成本，但staged target不接受一般互動或update，穩定狀態與placeholder均不得留下第二份live interactive resource。

現行`MainPreviewSurface.dispose()`已涵蓋部分1～4，但尚未完整涵蓋toolbar idle callback、Figure／Axes／Canvas／owner reference與Tk widget disposal；這是本change內的明確實作gap，而不是允許只停用的例外。

### Decision 7：runtime popout failure 先inactive並取snapshot，再決定實體cleanup

active popout render failure的固定順序：

1. 驗證callback generation／mode；若已stale則no-op。
2. 立即使popout inactive、停止一般互動／正式render／新callback，並開始新的failure／transition generation。
3. 從仍可安全讀取的popout capture current viewport snapshot；若讀取失敗，使用last committed snapshot。
4. 保持popout非active，在main host stage embedded fallback，使用Decision 2 commit barrier與Decision 3 viewport fallback。
5. fallback成功：先commit embedded並綁定aliases，再完整dispose popout與Toplevel。
6. fallback失敗：完整dispose staged embedded與inactive popout，清空active aliases，進入`RECOVERY_PLACEHOLDER`。
7. 每個failure generation最多顯示一次錯誤；late callback不得進renderer、重複cleanup、dispose新surface或回退mode。

不能在步驟3前無條件destroy popout，否則會失去handoff所需viewport；也不能等fallback結束才把popout標成inactive，否則失敗surface仍可能接收interaction／refresh。主視窗close走`CLOSING`專用路徑：遞增generation、禁止commit與fallback，直接完整dispose active／staged resources，因已銷毀widget產生的late error不得顯示。

### Decision 8：recovery仍允許圖片匯出，export-only surface不需要active interactive surface

白箱證據顯示`_export_preview_image()`只把source surface用於dialog parent；實際繪圖會建立`MainPreviewSurface.create_export()`所回傳的`FigureCanvasAgg` surface，呼叫同一renderer並使用`preserve_view=False`計算export自己的完整home。正式內容來自目前Project／Result／result visibility；shared selection可被讀取並畫入export，但`clear_missing=False`語意不會清除它。export不讀interactive viewport、home、toolbar stack或artists，且已有`finally: dispose()`邊界。

因此採用優先方案：

- embedded／popout active時，toolbar入口與dialog parent維持既有行為。
- `RECOVERY_PLACEHOLDER`提供主畫面圖片匯出入口，dialog／message parent使用`self.root`。
- export renderer明確接收export-only target，不走active resolver；`interactive=False`且永不commit，所以不計入active interactive surface。
- export完成、取消或失敗後依Decision 6完整dispose export-only surface。
- export不得建立hidden embedded／popout，不得修改shared selection、last committed snapshot、interactive viewport／toolbar、Project／Result／dirty／persistence。

**Rejected alternative**：recovery禁止匯出。現行renderer沒有必須依賴active interactive surface的技術限制，禁止匯出會是不必要的新使用者限制，並與Proposal「匯出語意不變」衝突。

## Architecture Alignment

本 change **沿用既有 Architecture，不修改 layer direction**：

```text
Presentation (main.py / MainPreviewSurface / toolbar / Tk placeholder)
    ↓ reads
Application-owned Project / Result contracts
    ↓
Domain / Algorithms
```

- 新 mode、transition／projection generation、pending refresh、snapshot、placeholder、surface references、callback ids 與 viewport 都是 Presentation-only state。
- Domain／Algorithms／Infrastructure 不依賴 preview host；不新增反向依賴。
- Project／Result models 仍是 renderer 的正式內容來源，不把 surface snapshot 寫入 project persistence。
- renderer 繼續呼叫既有 projection／drawing helpers，不複製工程判斷。

長期 Architecture／Workflow truth 預期不變；implementation verification 應再次檢查。只有發現 docs 現況明確宣告「embedded 永遠存在」或「兩個 preview 必須同時 active」時才更新對應長期文件。

## Backward Compatibility / Persistence Impact

- Project files、schema version、Result ids、dirty state、save/load、DXF context 全部不變，無 migration。
- 使用者可見變更是 popout 開啟時主畫面不再顯示第二份工程圖，而以 placeholder 取代；返回 embedded 時 toolbar history 重新起算；recovery placeholder仍可匯出圖片。
- `self.figure`／`self.ax`／`self.canvas`／`self.preview_toolbar` 保留為內部 compatibility aliases，但語意從「embedded」改為「committed active surface」。測試不得再假設 popout active 時 aliases 指向 embedded。
- recovery／closing時compatibility aliases清為`None`或明確sentinel；一般入口必須經active resolver，不能回退至disposed embedded reference。
- 既有未開 popout 的操作、toolbar 順序與 export contract保持不變。

## Risks / Trade-offs

- **[Risk] 切換期間收到同步refresh，造成staged target過期** → projection generation與pending refresh由commit barrier在commit前合併；不允許先commit再補畫。
- **[Risk] legacy callback捕捉舊surface reference** → callback同時檢查host transition generation、mode與surface generation；完整dispose取消after／idle、disconnect mpl、unbind Tk；測試注入late events。
- **[Risk] alias swap漏掉部分舊路徑** → 已依Decision 4六類盤點；實作時逐一移除`None → self.ax`式stale fallback並用call-site測試驗證。
- **[Risk] 正常關閉 popout 時 embedded creation 失敗** → 保留 popout active並取消 close；不接受無 preview 的成功狀態。
- **[Risk] runtime popout failure與embedded fallback雙重失敗** → failure surface先inactive，snapshot後完整cleanup；recovery placeholder保留正式state、viewport snapshot、retry與export，不標記projection stale。
- **[Trade-off] surface 切換有短暫雙資源峰值** → 僅限 stage → commit transition；換取原子 rollback。穩定狀態仍只有一個 interactive surface。
- **[Trade-off] toolbar back／forward history不跨 surface** → 明確以轉移後 current viewport 為新 history 起點，避免 backend-private state與已銷毀 Axes reference。

## Migration Plan

1. 先加入host mode、transition／projection generation、last committed snapshot與active resolver，以tests固定mode／alias／stale callback contract。
2. 完成`MainPreviewSurface`完整disposal boundary與explicit staged／export render target，先驗證callback、widget與Figure／Canvas資源能被清除。
3. 建立placeholder projection與staged embedded／popout factories。
4. 將open／restore改為stage → commit barrier → commit，加入viewport handoff與selection canonical validation。
5. 將所有render、selection、interaction、export、close／failure入口依Decision 4分類切換；移除穩定狀態雙render與stale alias fallback。
6. 完成runtime failure、recovery retry／export與shutdown，執行focused lifecycle／failure／layout tests、Presentation boundary tests及完整regression。

Rollback 可回復本 change 的 Presentation commits 與主 spec delta；沒有資料 migration或持久化 rollback。
