# Tasks

## 實作前閱讀

- **Group 1 開始前**：讀 `proposal.md` 的「不變事項／In Scope／Out of Scope」、`design.md`「實作前白箱確認」與 Decision 1，以及 `specs/main-preview-popout/spec.md` 的「獨立預覽必須呈現目前正式內容」；確認只抽離 Presentation surface state，shared selection 使用 stable Presentation key，且不建立第二份 Project／Result truth。
- **Group 2 開始前**：讀 `design.md` Decision 3、4、5，以及 spec 的「主畫面必須提供另開預覽入口」、「兩個預覽的選取必須同步、視野必須獨立」；確認 per-surface aspect-fit home、精確 `preserve_view`、selection-only overlay 與 export-only surface contract。
- **Group 3 開始前**：讀 `design.md` Decision 2、6，以及 spec 的「獨立視窗必須採單一非模態生命週期」、「關閉與建立失敗不得影響正式狀態」；確認單例視窗與 failure cleanup。
- **Group 4 開始前**：回讀全部 spec scenarios 與 `design.md`「Architecture Alignment／Backward Compatibility」；可先跳過 DXF Review、Domain、Solver 與 persistence specs，除非實作意外觸及那些模組，此時應先停止並重新確認 scope。

## 1. 建立可重用的主畫面 Preview Surface

- [x] 1.1 在 `bracing_optimizer/presentation/` 建立 `MainPreviewSurface`，集中持有單一 Figure／Axes／Canvas／Toolbar、current／home limits、hit targets、overlay／interaction artists、toolbar navigation state、Matplotlib connection ids、Tk `after` id、`active`／failure-report flags 與 idempotent `dispose()`；以 focused unit tests 驗證兩個 surface 的 viewport／history／interaction／timer state 不共享，connection ids 可清理，且重複 dispose 不拋錯。（Decision 1、6；驗證 state inventory 與 cleanup）
- [x] 1.2 將主畫面 embedded preview 建立流程改用 `MainPreviewSurface`，保留 `self.figure`、`self.ax`、`self.canvas`、`self.preview_toolbar` 指向 embedded surface 的相容 aliases；執行既有 preview interaction 與 `tests.test_main_window_layout_smoke`，確認未開 popout 時既有全圖、選取、平移、縮放與 layout 行為不變。（Decision 1；驗證 backward compatibility）
- [x] 1.3 在 `SupportInputApp` 建立 Presentation-only stable `PreviewTargetKey` 與 project-selection scope lifecycle；key 包含 `kind`、必要 result／zoning scope、工程 identifier 及非持久化 Project scope，不含 artist／surface-local index。新增 tests 驗證跨 surface 重畫 identity 穩定、構件類型／zoning 不碰撞、New／Open／Load 清除舊 Project selection、target 消失只由 embedded canonical target set 清除一次，且 popout target miss／failure 不清 embedded 有效 selection。（Decision 1；驗證 selection identity audit）
- [x] 1.4 將 main preview drawing／result overlay／target registration helpers 改為明確接收目標 surface 或 axes，讓 embedded、popout 與 export-only target 共用同一 rendering path；新增 parity test 比較 target keys、構件計數、主要 overlay 與 shared selection highlight，並確認沒有複製工程或 Solver 判斷。（Decision 1、4、5；驗證「相同正式內容」）

## 2. 串接工具列、同步重畫與互動

- [x] 2.1 擴充 `PreviewNavigationToolbar` 的 optional `open_window_callback`，只在 embedded toolbar 顯示「另開視窗」，且不改變「全圖／儲存」行為；以 toolbar unit test 與 900×600、1024×768 GUI smoke test 驗證三個入口可見可用，popout toolbar 不產生遞迴入口。（Decision 3；驗證「主畫面必須提供另開預覽入口」）
- [x] 2.2 將 `update_preview(preserve_view)` 改為 embedded-first 並在 popout active 時使用同一正式來源同步重畫；每次 render 依最新 content 與各 surface effective axes aspect ratio 重算 home。新增 tests 驗證 `True` 分別恢復各自 current viewport但更新 home，`False` 套用各自新 home；加入超出舊範圍的新構件後兩個 surface 都顯示完整內容，且不同 canvas 比例可有不同 xlim／ylim，測試不得要求 limits 逐值相等。（Decision 4；驗證精確 `preserve_view`）
- [x] 2.3 將 preview selection callback 集中到 `SupportInputApp` 的 shared selected key，使用 selection-only overlay path 向所有 active surfaces 更新 highlight；分別從 embedded、popout、table／既有入口觸發 tests，驗證兩個 preview 與表格／明細 selection 一致，且每個 surface 的 current viewport、home limits、zoom、toolbar navigation history 完全維持，不呼叫 `update_preview(preserve_view=False)`。（Decision 1、4；驗證 selection 不得 reset view）
- [x] 2.4 建立短生命週期 export-only surface／render target，讓 main／popout toolbar callback 只傳 dialog parent，並重用與 live surfaces 相同 renderer；新增 main／popout export tests，驗證既有倍率、PNG／JPEG、selection highlight 與訊息 contract 不變，成功、取消或失敗後所有 live surfaces 的 current／home limits、targets／overlays、interaction、pending callback、zoom／message／navigation history及正式 state 都不變。（Decision 5；驗證 export isolation）

## 3. 實作獨立視窗生命週期與失敗隔離

- [x] 3.1 在 `SupportInputApp` 實作 responsive、可調整大小且不使用 `grab_set()`／`wait_window()` 的單一 `Toplevel` open／focus／close／reopen lifecycle；初次以 embedded current viewport 為參考，依 popout 自己 aspect ratio 只擴展到至少涵蓋原可見範圍。以 lifecycle tests 驗證不同 canvas 比例時 limits 不必相等但 containment 成立、embedded viewport／home／zoom／history 不變、重複開啟只 lift/focus 同一視窗且關閉後可重建。（Decision 2；驗證初始 viewport 與單例非模態）
- [x] 3.2 將 popout 的 `WM_DELETE_WINDOW` 與主畫面 close path 接到同一 cleanup，第一步標記 surface inactive，再取消 Tk `after`、disconnect Matplotlib events 並清空 window／surface references；以 destroy tests 驗證關閉不改 Project、Result、dirty、path 或 embedded viewport，且 inactive callback 立即返回。（Decision 6；驗證關閉零副作用）
- [x] 3.3 對建立／初次 render failure 及後續 popout-only render failure 加入單一 failure token、cleanup boundary 與一次性使用者錯誤提示；以 failure-injection tests 驗證同一 lifecycle 最多報錯一次、late Tk／Matplotlib／resize／delayed redraw 不再進 renderer或重複 cleanup、partial window 清乾淨、embedded 成功 projection 保留、不設定 `projection_stale`，且 cleanup 後可建立全新 popout。（Decision 6；驗證 failure lifecycle）

## 4. 驗證、文件判定與 Review

- [x] 4.1 執行新 preview popout focused tests，以及 `tests.test_main_window_layout_smoke`、`tests.test_main_ui_layout`、`tests.test_interface_presentation`、`tests.test_main_project_editing`，確認所有 Spec scenarios 與 embedded preview regression 通過；記錄任何 display-less 環境中被 skip 的 GUI smoke case。
- [x] 4.2 執行 `tests.test_application_domain_boundaries` 與其他受影響 Presentation boundary tests，確認新元件沒有造成 Domain／Algorithms／Infrastructure 反向依賴；若 Architecture／Workflow long-term truth 未改變，明確在 review 記錄無需更新 `docs/ARCHITECTURE.md`／`docs/WORKFLOW.md`，不得為完成 task 預先改寫長期文件。
- [x] 4.3 執行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v` 完整 regression，確認無不相關失敗；若既有失敗存在，區分 baseline 與本 change 引入的 failure，不得刪除測試或降低 assertion。
- [x] 4.4 執行 `openspec validate add-detachable-main-preview --strict` 與 `$openspec-verify-change`，逐項對照 `specs/main-preview-popout/spec.md`、`design.md`、本 tasks checklist 及實際程式，確認實作完整、scope 未外溢且已知限制有回報後，再準備 archive。
