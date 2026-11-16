# 暫停分區標註的接入方案

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「在繪圖入口停止接入」、D2「略過標註專用 fit」、D3「保留核心與清理生命週期」。
- **P1 實作前閱讀**：D4「分開驗證產品停用與保留核心」、Architecture Alignment、風險與相容性；對照 [delta spec](specs/design-zone-preview-annotations/spec.md) S1～S4 及 [tasks.md](tasks.md)。
- **P2 需要時再讀／可先跳過**：原分群與排版算法、Solver 搜尋及工程規則不需重讀；只有修改 surface 清理時再查 `main-preview-popout` 的對應生命週期條款。

## 方案摘要

在 Main 與 DXF Dialog 的 Presentation 接入點停止要求分區 facts、分塊、排版及繪製，並略過標註專用額外 fit。保留原先畫構件／成果與內容 fit 的路徑；既有標註欄位或圖層只負責安全清理。保留的核心可以在獨立測試中直接呼叫，產品入口不再使用它，也不新增開關或保存狀態。

本案的「核心」包括兩個幾何 projection、共用幾何分塊／排版函式及兩種 renderer；「接入點」是 Main／DXF Dialog 將這些函式加入正常預覽流程的位置；「專用 fit」指幾何 fit 之後為標註文字與外側範圍線再增加視野的步驟。

## 決策對照

| 決策 | 選擇與理由 | 拒絕方案 | 對應規格／任務 |
| --- | --- | --- | --- |
| D1 | 從兩個繪圖入口停止接入，全部產品路徑一致 | 只隱藏文字、只停用一個入口、按字串刪圖元 | S1／S3；tasks 1、2 |
| D2 | 保留正常內容 fit，略過標註額外 fit | 只把線條隱藏而保留大片留白 | S2；tasks 1、2 |
| D3 | 核心及必要清理欄位保留，沒有 runtime 開關 | 刪除核心、增加 feature flag／schema | S3／S4；tasks 1～3 |
| D4 | 更新產品整合契約，保留獨立核心測試並目視驗收 | 刪測試或讓產品繼續繪製以滿足舊 assertion | S1～S4；tasks 3、4 |

## 現況與限制

動機與已確認範圍見 [proposal.md](proposal.md)「Why」「In Scope」。已讀現行 Architecture／Workflow 與標註 capability；本設計因同時涉及 Canvas、Matplotlib、圖片匯出及視野，保留獨立 design artifact。

目前可定位的接入：

- `main.py::_render_preview_surface()`：先繪構件與成果，呼叫 `project_zone_geometry()`，把其點加入 `all_x/all_y`，最後呼叫 `install_main_zone_annotations()`。圖片使用同一 renderer。
- `zone_annotation_matplotlib.py::install_main_zone_annotations()`：安裝 artist，必要時以文字量測額外更新 `content_viewport` 與 home。
- `dxf_import/dialog.py::_rebuild_preview_scene()`：初次／全圖時在幾何 fit 之後呼叫 `fit_canvas_annotation_viewport()`。
- DXF `_rebuild_zone_annotation_layer()` 被完整 scene、局部刷新及 viewport 相關路徑呼叫，先經 `_zone_annotation_world_blocks()` 取 facts／分塊，再交 Canvas adapter。
- `PreviewScene.zone_annotation_items` 與 `MainPreviewSurface.zone_annotation_artist` 是顯示資源引用；現有 layer／surface cleanup 已能處理它們。

## 目標與非目標

設計目標是從入口阻止正常預覽執行標註核心，且讓初始／全圖／匯出範圍只取決於正常繪製內容。清理必須可重複執行，不改命中與正式 state，也不增加辨識、Solver 或額外 UI 刷新。

本案不改核心函式的分群、45°、平均方向、別區中斷、padding 常數或 renderer 的獨立能力；不為未來恢復設計新的抽象層。既有標註問題保留為未來重新設計背景。

## 決策

### D1 在繪圖入口停止接入

Main `_render_preview_surface()` 不再為標註呼叫 `project_zone_geometry()` 或安裝 `ZoneAnnotationArtist`。既有 embedded、staged popout、恢復 embedded、export-only／recovery 匯出皆經此路徑，因此不用各加一個顯示政策。

DXF `_rebuild_zone_annotation_layer()` 保留為清理用入口：清空分區 layer、失效標註 facts／blocks／layouts 等顯示快取後返回，不呼叫 `_zone_annotation_world_blocks()` 或 Canvas adapter。這能讓既有 scheduler／dirty 分派維持形狀，避免為停用功能擴大修改刷新機制。無 renderer／disposed 的情況沿既有安全 guard 處理。

保留的 `_zone_annotation_world_blocks()`、projection 與 renderer 不由正常產品路徑觸發；不將解析正式分區的 resolver 改成回傳空資料，也不停止設計分區管理交易。不得根據「支撐分區1」等字串找文字並刪除，因為來源圖面可有相同字串。

### D2 略過標註專用 fit

Main 去除標註專用 facts 加點與 installer 的額外 fit，保留原構件、既有角撐繪製、成果等內容的 `all_x/all_y` 收集、一般 padding、`aspect_fit_viewport()`、home 與 preserve-view 路徑。不得刪除實際繪製幾何的邊界貢獻。

DXF 去除標註專用 `annotation_fit` 判斷與 `fit_canvas_annotation_viewport()` 呼叫；原 `padded_bounds()`、focus／全圖選擇、`preview_view_bounds` 與 viewport fit 保留。沒有可繪內容時沿原 fallback，不為了移除空白另訂 padding 或比例。

驗收以相同內容／畫布／DPI 的正常 fit 為基準，並比較只有分區名稱長度或不改變繪製內容的歸屬變更：home／全圖範圍應等價。不能直接把舊「包含標註」的 limits 當成新正確值；preserve-view 與 surface 切換仍保留使用者原有 current viewport，只有初始／全圖依新 home 顯示。

### D3 保留核心與清理生命週期

保留下列模組與既有 callable contract：

- `bracing_optimizer/application/design_zone_annotation_projection.py`
- `dxf_import/design_zone_annotation_projection.py`
- `bracing_optimizer/presentation/design_zone_annotations.py`
- `bracing_optimizer/presentation/zone_annotation_matplotlib.py`
- `dxf_import/zone_annotation_rendering.py`

Main 在既有重建清理階段安全釋放舊 zone artist、移除仍掛在 axes 的 artist 並清空 surface 引用；`ax.clear()` 不能取代引用清理。dispose、interaction cleanup 與 preview target 索引仍沿原責任，不建立新 callback。DXF 只清 `zone_annotations` layer 與標註快取，不能 clear 整個 scene、工程命中或目前選取。

`MainPreviewSurface`／`PreviewScene` 的欄位、layer registration 與 disposal 能力保留，不藉本案清理未使用程式。沒有 UI／環境變數／隱藏偏好開關，也沒有復活的定時條件；日後恢復需新需求與驗收，不能承諾直接重新接線就能解決原排版問題。

### D4 分開驗證產品停用與保留核心

保留 `tests/test_design_zone_annotations.py` 的 projection／幾何／排版測試，確保保留核心仍可獨立使用。若保留 renderer 需要直接測試，將既有直接呼叫測試明確留在核心層，不將它當成產品必須啟用的要求。

更新 `test_main_design_zone_annotations.py`、`test_dxf_design_zone_annotations.py` 中要求產品自動出現 A／B／A 標註的 assertions，使其驗證 S1～S4：圖元為零、fit 無額外留白、保留核心沒有經產品路徑呼叫、原圖元及 state 不受影響。以 spy／會拋錯的核心 mock 證明正常產品路徑略過標註計算，同時以實際圖元與 viewport 驗證結果；不只測 mock call count。

Main 覆蓋 embedded／popout／恢復、PNG／JPEG、recovery 匯出、home／preserve-view；Review 覆蓋完整與局部刷新、角色／高程篩選、zoom／重開／Resume。植入殘留專用圖元驗證清理不影響其他 layer／artist／hit targets。正式資料快照與既有保存往返測試證明資料未因純顯示操作變動。

實際目視 Y1A Review、Main 內嵌／獨立視窗及兩種匯出圖片，確認重複區名與大斜線消失、原構件／編號／來源文字及成果仍在。合成有同名來源文字的案例避免誤刪。只在實作後將驗收結果寫入紀錄，不以本 planning 通過推論功能完成。

## 架構對齊（Architecture Alignment）

沿用既有架構。實作變動集中在 Presentation：`main.py`、DXF Dialog 及必要的顯示清理。Application／DXF projection 核心保留，不新增反向依賴；維持 `Presentation → Application／Domain` 及 DXF 自有 workflow 邊界。

正式歸屬的 single source of truth 仍是 Project／Live Review 各自的 `MemberDesignSettings`；顯示停用沒有第二份指派或持久化旗標。Domain、Algorithms、Infrastructure schema、Solver input、人工編輯、diagnostics、summary 及工程 resolver 不變。核心模組的存在不代表產品仍會自動繪製。

## 風險與取捨

- [漏掉局部刷新，標註重新出現] → DXF 清理用入口統一返回，Main 共用 renderer 不接 installer，以不同生命週期整合測試防漏。
- [只停畫但留白未消失] → 兩 renderer 分別驗證正常內容 fit、長區名不影響 limits，並目視全圖。
- [清理過廣導致來源文字、角撐幾何或選取消失] → 只按專用 layer／artist 身分清理，保留實際內容的 bounds 與 hit index。
- [保留程式被誤認為仍提供功能] → 文件標示停用接入、獨立核心與未修復限制；不新增讓使用者自行啟用的入口。
- [測試仍要求舊產品行為] → 按 delta 明確更新整合契約，保留核心測試與原有非標註保護，不能用 skip 或減弱無關 assertions 通過。

## 相容性與導入

不新增 dependency、schema、保存欄位或資料遷移。既有專案可直接開啟，Review 暫停資料與來源保持原值。純顯示清理不標 dirty、不失效成果／cache；真實改名／改派仍由原交易管理其應有影響。

依 tasks 完成停用與驗證後，再更新 `docs/ARCHITECTURE.md` 的 ownership／標註段落及 `docs/WORKFLOW.md`「v2 分區預覽標註」現況，標示核心保留、正常入口停用。主規格的導言／閱讀導航在後續正式 sync 時與 S1～S4 一併保持一致；本 planning 不預先改寫現行真相。

部署不需使用者調整檔案。若日後決定恢復，另行提出 change 並處理原設計限制；本案不自動回復、不執行 Git rollback，也不在實作階段自行延伸成算法修正。

## 決策狀態

沒有待決產品問題。具體清理程式寫法可沿現有 helper 選擇，但不得改變 D1～D4、S1～S4 或本案 scope。
