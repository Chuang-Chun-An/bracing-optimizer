# Proposal

## 閱讀導航

- **P0 現在必讀**：本文件的「快速摘要」、「現況與目標」、「主要流程」及「In Scope／Out of Scope」，先確認產品行為是否符合「同時間只顯示一份互動預覽」。
- **P0 現在必讀**：本 change 的 `specs/main-preview-popout/spec.md`，特別是「獨立預覽必須呈現目前正式內容」與「關閉與建立失敗不得影響正式狀態」。
- **P1 實作前閱讀**：本 change 的 `design.md` Decision 1～8，以及 `tasks.md` 對應 task group；其中 commit barrier、transition generation、完整 disposal 與 recovery export 為實作前必要契約。
- **P2 需要時再讀**：`docs/ARCHITECTURE.md` 的 Presentation／State Ownership 與 `docs/WORKFLOW.md` 的 Project／Result／dirty lifecycle。DXF Review、Domain、Solver、persistence schema 與其他 capability 可先跳過。

## 快速摘要

- 現在 popout 開啟後，主畫面 embedded preview 與獨立視窗會同時存在並同步 render，畫面重複且增加 Figure／Canvas 資源占用。
- 改為「單一 active interactive preview surface」：平時顯示 embedded；popout 成功接管後，主畫面只顯示不含 Matplotlib 資源的輕量 placeholder。
- 新 surface 只有在以最新正式內容完成 render、selection／targets 與 canvas／toolbar 驗證後才能 commit；不得先顯示過期畫面再依賴後續 refresh 修正。
- 成功切換後，舊 interactive surface 必須先失去 active 資格，再完整 dispose 並解除 Tk／Matplotlib UI 資源；穩定狀態不得保留隱藏的第二份 live preview。
- Project、Result、dirty、persistence、Solver、selection truth 與圖片匯出語意不變；即使進入 recovery placeholder，仍可用既有 renderer 與短生命週期 export-only surface 匯出圖片。

## 現況與目標

| | Before | After |
|---|---|---|
| 顯示 | embedded 與 popout 同時顯示相同圖面 | 穩定狀態同時間最多一個 active interactive preview |
| 主畫面 | popout 開啟後仍保留完整 Matplotlib canvas | 顯示中性底色 placeholder 與必要操作，不保留 hidden Figure／Canvas |
| 正式內容刷新 | 先 render embedded，再 render popout | active 狀態只 render committed surface；staging 期間由 commit barrier 合併最新 refresh |
| 切換正確性 | popout 初次 render 後即可使用 | staged surface 對應最新 projection generation 且無 pending refresh 才可 commit |
| 視野 | 兩個 surface 各自維護 viewport | 切換時交接最後有效 current viewport，目標仍以最新內容重算自己的 home limits |
| 失敗復原 | popout failure 後 embedded 原本仍在 | popout 立即 inactive，安全取得 snapshot 後 stage embedded；雙重失敗進入可重試 recovery placeholder |
| 圖片匯出 | 從 interactive toolbar 建立 export-only surface | embedded、popout 與 recovery 均重用相同 export-only renderer；不建立 hidden interactive preview |

「active interactive surface」是當下唯一持有可互動 Figure／Axes／Canvas／Toolbar、接受一般互動與正式 render 的 committed preview surface。staged surface 只為原子切換短暫存在；placeholder 只是 Presentation widget；export-only surface 是短生命週期、無互動且不會被 commit 的 renderer target，三者都不是第二份正式工程 truth。

## 主要流程

```text
embedded active
  → 建立不可互動、尚未對使用者顯示的 staged popout
  → first render
  → commit barrier：吸收 pending refresh／selection，重新 render 至最新 generation
  → final validation 通過後 commit popout
  → embedded 立即 inactive、完整 dispose；主畫面顯示 placeholder
  → 只更新 popout
  → 關閉、failure fallback 或 recovery retry
  → 以相同 barrier 建立目標 surface
  → 成功後 commit；失敗則 rollback 或進入 recovery placeholder
```

每次 embedded → popout、popout → embedded、failure fallback 或 recovery retry 都有唯一且單調前進的 transition generation。只有 generation 與 host mode 同時符合預期的 callback 才能 commit、rollback、修改 aliases、顯示錯誤或 dispose 資源；stale callback 必須安全 no-op。

## 不變事項

- `ProjectDataModel`、`ProjectResultModel`、結果可見狀態與 shared Presentation selection 仍是唯一正式來源。
- 不新增或修改工程 identity；selection 仍使用既有 stable `PreviewTargetKey` 與既有清除條件。
- 不修改 Domain、Application、Algorithms、Infrastructure 或 Solver 行為。
- 不修改 Project／Result／dirty／path／persistence schema 與 transaction semantics。
- 不修改 preview drawing content、顏色、圖例、Solver overlay、圖片格式或匯出倍率。
- 圖片匯出仍使用既有 renderer 與 export-only surface；不建立第二套 drawing logic，也不需要 committed active interactive surface。
- popout 維持單一、非模態、可調整大小、可叫回且可重新開啟。

## Why

目前使用者將預覽另開為大視窗後，主畫面仍同時保留並持續重畫相同預覽，造成視覺重複，也讓兩份 Matplotlib Figure／Canvas 同時占用資源。將預覽改為 embedded 與 popout 互斥的單一 active surface，可讓主畫面更乾淨並避免穩定狀態重複 render；明確的 commit barrier、完整 disposal 與 generation guard 則避免資源節省建立在過期畫面或不安全 callback lifecycle 上。

## What Changes

- popout 必須先以最新正式 state 完成 staged render 與 final commit validation；first render 後若正式 preview input、shared selection 或 canonical target projection 改變，必須在 commit 前合併並重新 render，直到 staged surface 對應最新 generation。
- popout 成功 commit 後，embedded SHALL 設為 inactive 後完整 dispose，並解除其 Tk／Matplotlib UI 資源；主畫面原區域改為不含工程圖面的輕量 placeholder。
- placeholder SHALL 提供叫回既有 popout、恢復 embedded 的操作；recovery placeholder 另提供重試 embedded、重新開啟 popout與圖片匯出，不得建立隱藏 preview。
- `update_preview()` 類型的正式刷新只處理 committed active surface；staging 時只標記 pending refresh，由 commit barrier 對 staged target 合併處理，不得同時 render source 與 target。
- embedded → popout 與 popout → embedded 切換時，目標 surface 依自己的 aspect ratio 至少涵蓋最後有效來源 current viewport；home limits 仍依最新內容重新計算，toolbar history 由目標 surface 重新起算。
- lifecycle command 與 callback 必須受 transition generation／host mode guard；stale callback 不得進入 renderer、覆蓋 aliases、dispose 新 surface、回退 mode 或重複顯示錯誤。
- runtime popout failure 必須先讓失敗 surface inactive，再取得 viewport snapshot並 stage embedded fallback；成功後才完整 dispose popout，雙重失敗則 cleanup 後進入 recovery placeholder。
- recovery 狀態的圖片匯出使用主視窗作 dialog parent，建立短生命週期 export-only surface；完成或失敗後完整 dispose，且不影響 selection、interactive viewport、toolbar、Project／Result／dirty／persistence。

## In Scope

- `main.py` 的 preview host、active-surface routing、staging／commit／rollback、open／close／failure lifecycle 與主畫面 placeholder projection。
- `MainPreviewSurface` 的 active／staged／disposed boundary、callback guard、完整 disposal、viewport snapshot 與 handoff。
- transition generation、pending refresh／projection generation commit barrier，以及一次性 failure reporting。
- `self.figure`／`self.ax`／`self.canvas`／toolbar 與舊 `_preview_*` compatibility aliases 在 active、staging、recovery、closing 狀態的路由。
- 圖片匯出入口在 embedded、popout 與 recovery 三種狀態的 parent／target routing。
- focused lifecycle／failure／export tests、900×600 與 1024×768 layout smoke、Presentation boundary tests及既有 preview regression。
- `main-preview-popout` capability 的 observable behavior 更新。

## Out of Scope

- 將 popout 改為模態視窗、多視窗或多螢幕記憶功能。
- 改變 `ProjectDataModel`、`ProjectResultModel`、Project／Result／dirty／path／persistence schema。
- 改變 preview drawing content、工程顏色、圖例、selection identity／正式來源／既有清除條件或 Solver overlay 規則。
- 改變圖片格式、匯出倍率或建立另一套 export renderer。
- 修改 DXF Review preview、Domain、Solver、Algorithms 或工程規則。
- 順便重構 `main.py` 內與 preview host 切換無關的歷史程式。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `main-preview-popout`：將 embedded 與 popout 同時顯示、同時 render 的契約，改為兩者互斥的單一 active interactive surface；加入 commit barrier、完整 disposal、transition generation、recovery viewport 與 recovery export 行為。

## Impact

- **Presentation code**：`main.py`、`bracing_optimizer/presentation/main_preview_surface.py`、`bracing_optimizer/presentation/widgets/preview_toolbar.py`。
- **Tests**：`tests/test_main_preview_popout.py`、`tests/test_main_window_layout_smoke.py`、`tests/test_main_ui_layout.py`、`tests/test_interface_presentation.py` 及 Presentation boundary tests。
- **Architecture**：沿用既有 Presentation ownership 與 dependency direction；transition generation、snapshot、surface references、placeholder 與 callbacks 全為 Presentation-only state，不建立新的 cross-layer dependency。
- **Compatibility**：內部 aliases 的語意從「embedded」改為「committed active surface」，recovery／closing 時明確清為 `None` 或 sentinel；沒有外部資料格式或 API migration。

## 尚未決定事項與重新評估條件

- placeholder 的精確配色、文字排版與按鈕位置屬 Implementation Choice，但必須保持輕量、不建立 Matplotlib surface，並通過既有 900×600、1024×768 layout smoke 基準。
- Figure／Canvas 的具體 backend disposal API 屬 Implementation Choice，但驗收結果必須符合完整 disposal contract：不得留下 hidden live surface、callback、artist、target、overlay、toolbar history 或指向 disposed object 的 alias。
