# 預覽與圖片驗證資訊的呈現設計

## 閱讀導航

| 分級 | 文件／段落 | 用途 |
| --- | --- | --- |
| P0 現在必讀 | 本頁「方案摘要」「決策對照」、D1～D3 | 理解互動看圖與圖片匯出的責任分離 |
| P1 實作前閱讀 | D4、「Architecture Alignment」「風險與驗證」；[規格](specs/result-validation/spec.md) R1～R4 | 實作與測試前確認狀態來源及副作用邊界 |
| P2 需要時再讀 | 「相依與相容性」「部署與回復」；[tasks.md](tasks.md) | 處理並行 change、文件與整合驗收 |

可先跳過 Solver 與 DXF recognition；工程規則沒有變更。需求動機及使用者流程見 [proposal.md](proposal.md)「Why」「主要流程」。

## 方案摘要

移除共用配置 overlay 中的驗證文字，讓 embedded（主畫面內嵌）與 popout（獨立視窗）都顯示乾淨的工程圖。原結果區底部與驗證明細仍讀正式結果，footer 保持原頁籤顯示條件。只有 `_export_preview_image()` 建立的 export-only（短生命週期圖片）surface，在 Figure 下緣畫一行「組合驗證狀態：待驗證」等當前狀態；完整配置仍由既有 renderer 產生。不加入原因摘要、範圍分類或多行排版。

## 決策對照

| Decision | 選擇與原因 | 不採用的替代方案 | 對應規格／任務 |
| --- | --- | --- | --- |
| D1 | 兩種互動預覽移除驗證文字，保留工程與材料圖形 | 極小狀態仍占圖面；僅 popout 保留則增加不必要的差異 | R3；tasks 1.1～1.3 |
| D2 | 單行圖片狀態只由匯出入口加入 | 用是否有 owner／是否 active 猜測匯出會混淆 staging | R2、R4；tasks 2.1、2.3 |
| D3 | Figure 下緣固定單行位置，必要時才小幅調整邊距 | 兩／三行原因需要排序、計數或折行截斷，價值不足 | R4；tasks 2.1～2.2 |
| D4 | 只讀正式當前驗證與既有選用，完整原因維持原入口 | 重驗、另存 verdict 或推論全案／分區成果範圍會擴張責任 | R1～R4；tasks 1.2、2.3、3.1 |

## 現況與限制（Context）

已閱讀 `docs/ARCHITECTURE.md` 的 Presentation／state ownership／Main preview surface 契約，以及 `docs/WORKFLOW.md` 的統一驗證與結果 UI 流程。

- `main.py::_draw_result_overlays()` 先在 Axes 左上角畫組合狀態及 `status_rows()` 中所有非 passed 構件，再畫 Waler／Support 材料配置。這是本案要移除的文字區塊，不能整個刪掉函式。
- `_refresh_results_tree()` 已更新 `result_validation_var`；結果區有「結果驗證」「驗證明細」，`ResultHistoryPanel` 也顯示單支狀態與原因。`_sync_results_footer()` 只在「構件總覽／計算紀錄」顯示 footer，其他頁籤隱藏；既有 layout smoke test 明確驗證這項行為。
- `_render_preview_surface()` 會建立完整工程圖、home viewport、數量框與高亮，並依目標 Axes 的 aspect ratio 適配工程範圍。
- `_export_preview_image()` 先建立 `MainPreviewSurface.create_export()`，再透過同一 renderer 畫全圖，以固定 Figure 尺寸與 `bbox_inches=None` 儲存，最後 dispose。現行基準為 16 × 10 inches、100 DPI，倍率 100／200／400／800%，最小輸出為 1600×1000；640×480 不是現有圖片選項。
- `MainPreviewSurface.interactive=False` 表示匯出用途，但實際 renderer 也接收 staging surface；不能將 active／owner／host mode 當作圖片呈現的判斷來源。
- `tests/test_main_preview_popout.py` 已有 Agg-backed surface、假的 Tk 元件及匯出成功／取消／失敗／recovery 的測試；`test_result_history_ui.py` 有完整 app 與結果頁互動測試。
- `selected_plan_ids` 與 `collect_visible_export_legality()` 已提供正式選用及逐構件狀態；Main `_visible_result_scope()` 是 UI 計數，不是全案／分區完整性的正式 scope projection。圖上另有未配置的工程幾何，不能把繪圖範圍當成成果範圍。
- 組合 reason 串接違規、無法評估與缺失訊息，沒有現成的「主要原因」排序或統一問題總數。Excel／DXF 已有各自的完整原因輸出契約。

## 設計目標與非目標（Goals / Non-Goals）

目標是把驗證資訊從工程座標層移開，重用既有結果資料及匯出路徑，讓圖片只保留判讀狀態所需的一行文字。這是 Presentation 顯示調整；不建立原因摘要、scope classifier、問題計數、文字量測／折行／截斷系統、新事件系統或 renderer framework，也不清理既有大型 Main 類別。

## 設計決策（Decisions）

### D1：互動預覽完全移除驗證提示

從 `_draw_result_overlays()` 移除目前 `current_validation`／`status_rows()` 的驗證文字繪製區塊及只供該區塊使用的 import。原本依 result visibility 畫材料排列的迴圈保留，其他工程標籤、數量框、legend、高亮與互動沿用原流程。Jack 位置與部分材料文字也可能是棕色系，不能按顏色刪除；未來分區名稱／範圍線同屬必須保留的工程標註。

不加 popout footer、toolbar badge、tooltip、顯示開關或多螢幕判定。主畫面結果區底部就是操作時的驗證狀態入口；popout 啟用時主畫面仍可操作，沿用既有 footer 顯示與刷新。不改 footer 的預設空專案文字或跨頁籤顯示策略。切到其他頁籤時須回原結果頁查看判定，一般 popout 截圖也可能沒有驗證上下文；這是已接受的看圖／查判定分工，不保證 footer 隨時可見。

替代方案：兩種預覽保留極小狀態雖有提醒作用，仍重複結果區資訊並占圖面；只在 popout 保留會增加兩種 surface 的顯示差異。依本次雙螢幕看圖情境，選擇兩者都移除。

### D2：只在圖片匯出路徑加入單行狀態

保留同一 `_render_preview_surface()` 畫工程內容，不複製繪圖流程。圖片呈現採以下順序：

1. 在既有儲存選擇完成後建立 export-only surface。
2. 使用 export Figure 下緣的固定單行位置；若需調整 Axes 邊距，先完成小幅固定調整，再讓 renderer 依最終 aspect ratio 適配全圖。
3. 以目前正式資料 render 完整配置，沿用可見方案與有效選取規則。
4. 在 Figure 座標畫單行狀態，再依既有 figsize、DPI、倍率及 `bbox_inches=None` 儲存。
5. 成功或失敗皆由原 `finally` dispose，不 commit 匯出 surface。

優先用 Main 中小型私有方法或匯出入口的單行繪製實作，不因這行文字建立排版模組、renderer framework 或擴充 surface host state machine。

替代方案：在共用 renderer 內以 `owner is None` 或 active host 判斷是否畫狀態，會把 staged／測試／recovery 情境混在一起；由唯一匯出入口明確呼叫較容易驗證。

### D3：固定單行文字，不做原因排版

有勾選成果時只顯示「組合驗證狀態：<既有狀態標籤>」，例如「組合驗證狀態：待驗證」。使用 `status_text()` 的既有名稱，包含 failed 的「不合法」，不另改狀態文案。無勾選成果時在同一位置顯示「無勾選配置成果」，依據 D4 的正式選用資料，不以空集合推導通過。

文字在 Figure 下緣、工程 Axes 與座標標籤之外，用固定位置、字級與必要的小幅邊距安排，沿用既有中文字型。若調整 Axes，須在 render 前完成，以免事後縮圖破壞等比例適配。具名常數僅限必要位置、字級及邊距，不新增行數、折行或截斷配置；單行文字不進入工程 `all_x/all_y`、home viewport、selection targets 或 hit testing。

不放原因、問題數、逐構件清單、全案／分區成果範圍或明細入口提示。圖片收件者未必能開啟原 Project；「完整原因請見程式驗證明細」不提供可用資訊，不值得占位。需要診斷時沿既有完整介面／詳細輸出，不假設圖片必然隨附那些檔案。

不採「狀態＋一行主要原因」：沒有既成主要原因順位或跨違規／缺失／無法評估的問題總數。也不採三行摘要：需要原因量測、折行與省略規則，仍無法完整診斷。固定狀態字串長度可預期，無須通用文字排版系統；測試中的 bounding box 檢查只做驗收，不變成 production 文字量測邏輯。

最終像素尺寸繼續由既有基準 figsize × 倍率 × DPI 決定；不加高畫布，不改為 `bbox_inches='tight'`。優先利用既有下緣空間，只有必要才小幅縮減工程區；仍須保留完整範圍。精確字級、位置與可讀性由針對性測試及 PNG／JPEG 目視驗收確認。

### D4：維持同一當前狀態與既有副作用邊界

single source of truth 仍為 `ProjectResultModel.current_validation`，狀態名稱沿 `application/result_status.py`。圖片在本次匯出時讀正式狀態，不另存副本供下次使用，也不從已移除的 Matplotlib artist、footer 的「驗證中／執行失敗」文字或舊 saved valid 反解判定。相容舊成果沿既有載入與 freshness 流程；沒有可靠當前證明時只可待驗證。

是否有勾選成果只讀既有正式選用關係；不新增範圍快取／分類，也不拿 Main 的數量框、目前視野或高亮當成果範圍。`combination.scopes` 是驗證輸出，pending 時不作新的範圍證明。

結果區底部、清單與驗證明細沿用既有刷新、驗證入口及 freshness；不修改 evaluator、pending policy、搜尋或採用。圖片不呈現原因不代表刪改正式 reasons／issues，也不改結果選用、pieces、dirty 或求解時間。

## Architecture Alignment

沿用既有架構，不新增層級或依賴方向。Presentation 的 `main.py` 負責移除驗證文字與 export Figure 的單行顯示；`MainPreviewSurface` 繼續只負責 surface 資源及視野。Application 保有正式結果與驗證語意；Domain、Algorithms、Infrastructure 的工程／保存／Excel／DXF 契約不變。

資料流為 Presentation → Application 只讀結果投影；不加入 Domain → UI 或 Algorithms → UI 依賴。完整驗證明細仍由既有 Application projection 提供，不在 Presentation 重算 Jack、間距或合法性。

## 風險與驗證（Risks / Trade-offs）

- [刪文字時連材料 overlay 一起刪除] → 兩種預覽測試同時檢查無驗證文字及原有材料／ID／數量框／高亮仍在，不只檢查字串消失。
- [單行文字與工程圖／座標標籤重疊] → 測試以 Agg render 檢查文字在 Figure 內且與 Axes、座標標籤及標題分離，驗證最長既有狀態標籤、空資料與既有最小／其他支援倍率；不在 production 新增量測／折行邏輯。
- [長原因或大量問題使圖片再次膨脹] → 測試相同狀態搭配不同原因長度與問題數時，圖片仍只有同一行狀態，不出現原因或明細提示。
- [更改 export layout 污染 active preview] → 沿用短生命週期 surface，回歸成功／取消／失敗及 recovery 路徑，對照前後 viewport、home、倍率、selection、正式結果及 dirty。
- [誤以為 footer 在任何頁籤都可見] → 沿用並回歸兩個結果頁顯示、其他頁隱藏的既有策略；popout 開啟期間可回結果頁查看，不新增 UI。
- [必要邊距調整影響完整配置] → 維持像素契約與內容範圍，目視確認 PNG／JPEG 可讀，不以裁掉幾何或增高圖片解決。

先跑 `test_main_preview_popout`、單行狀態相關測試與 `test_result_history_ui`，再回歸驗證入口、驗證結果、主畫面 layout 與 CAD 互動。若實際變更涉及模組邊界，再執行既有 boundary tests；本設計不預設新增模組。最後做 OpenSpec implementation verification，將實際命令、結果及目視範圍寫入驗證紀錄，不以規格驗證代替程式測試。

## 相依與相容性

- 不改 persistence、Project schema 或本機偏好，舊專案沿原載入及 freshness 流程。
- 對既有 `result-validation` 的「只呈現目前狀態與完整原因」「所有輸出使用同一當前驗證投影」以完整 MODIFIED delta 明訂圖片／互動預覽例外，完整資訊介面及詳細輸出保留原契約。R3、R4 補明互動及圖片行為，不修改 `main-preview-popout` 的 host 契約。
- `add-design-zone-preview-annotations` 是另一項規劃，可能共用 renderer；不以其完成為前置。分區標註與材料圖形留在 drawing，驗證資訊在結果區／圖片圖框外，不為驗證文字增加分區標註避讓規則。
- 工作區已有其他未提交修改；本輪只修訂本 change 的既有 planning artifacts，實作時保持變更範圍，不覆寫其他工作。

## 部署與回復（Migration Plan）

無資料遷移。實作、針對性測試與視覺驗收通過後，只更新 `docs/WORKFLOW.md` 的預覽／圖片資訊位置；若確實新增長期 Presentation 責任說明，再小幅更新 `docs/ARCHITECTURE.md`。不提前將長期文件寫成已實作。

若需回復本顯示調整，回復本案的 UI／排版修改即可，無需改寫專案檔或重新計算。沒有尚待使用者決定的行為問題；字級與間距為上述限制內的實作選擇。
