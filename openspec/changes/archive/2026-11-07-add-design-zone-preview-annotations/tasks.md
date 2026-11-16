# 分區預覽標註實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「快速摘要」「In Scope／Out of Scope」「相依與決策狀態」；本頁「實作前閱讀」；第 1 組 1.1 前置相依。可先跳過 renderer 細節。
- **P1 實作前閱讀**：依下表讀該 task group 對應 design／spec；任務內的 R 編號均指 [標註規格](specs/design-zone-preview-annotations/spec.md)。
- **P2 需要時再讀**：第 4 組回歸命令、design「風險與取捨」、既有 Preview／boundary tests。Solver regression 不屬本次行為變更的預設驗證；若需修改 Solver，應先停止並重審 scope。

## 實作前閱讀

| Task group | Proposal | Design | Spec／既有契約 |
| --- | --- | --- | --- |
| 1 資料與分塊 | 相依、範圍、不變事項 | D1～D2 | R1～R2、R4、R6；上游統一設定已實作的 resolver／typed mapping |
| 2 自動排版 | 主要流程、幾何估算說明 | D3 | R3～R4、R6 |
| 3 兩入口 | 現況與目標、ownership | D4～D5 | R1、R4～R7；Review 可見性與 Main surface 契約 |
| 4 驗證與交付 | 全部 scope 及相依 | D6、架構對齊、部署 | R1～R7；本頁回歸清單 |

依 1 → 2 → 3 → 4 執行；每組 focused tests 通過後再往下。任務勾選代表實作及該項驗證都完成，規劃階段一律保留未勾選。

## 1. 正式資料投影與世界座標分塊

- [x] 1.1 確認 `unify-design-zones-forms-and-elevations` 已實作並通過其設定／來源映射／輔助構件相關驗證，記錄當前 v2 resolver、typed assignments 及幾何對應入口；驗證 Main／Review 均能提供同一快照的正式歸屬與幾何，缺少時回報前置相依，不在本案實作上游功能。（D1；R1）
- [x] 1.2 新增小型共用 Presentation 顯示值及已鎖定 45° 顯示契約，沿已成立 contract 建立 Main／Review 中性幾何 facts 的唯讀 adapter，僅在需要時新增 Application／DXF 投影檔；測試覆蓋正確區名、typed key 碰撞、無分區／空區、legacy／v1 略過、失效來源及非有限幾何，確認完整正式 facts 與 base visibility 分開、annotation input 不含 SharedLayoutGroup／Solver unit，且 Application 不 import Presentation。（D1；R1、R5、R6）
- [x] 1.3 建立兩入口等價資料 fixture，驗證各 owner 獨立、未完成型式／材料不新增 gate、來源重新編號不按同名 ID 配對，且資料投影前後正式設定／結果／dirty 快照一致。（D1；R1、R5～R6）
- [x] 1.4 實作正式 DesignZone 的純幾何角度掃描、無向方向群及完整幾何位置排序／別區中斷，typed key 不作 grouping authority；在 `tests/test_design_zone_annotations.py` 驗證 0°／45° 同群、0°／46° 兩群、10°／170° 無向差 20° 同群、0°／40°／80° 不 chain merge，以及 A／A／B／B／A／A 產生兩 A 一 B；B 因角色或高程隱藏後仍保留兩 A，未分區構件不冒充正式別區中斷。（D2；R2、R4）
- [x] 1.5 實作成群後等權 axial circular mean 的代表軸及最小幾何退路，驗證 0°／20°／40° 代表軸約 20°、170°／10° 接近同一 0°／180° 軸，並確認代表軸不回改 membership／A／B／A；保留空白不拆、無 Strut 的合用 fallback 及單支／零跨度範圍測試，A 區 0／5000／60000／65000 mm 仍為一塊，同區長 Waler 有無不改結果。不得加入距離拆分、跨角色吸收或雙路專用分群。（D2；R2～R3、R6）
- [x] 1.6 驗證合法 member ID rename、typed key permutation、input／row／source reorder、line start／end reversal 均保持等價幾何群、block membership、A／B／A 分段及 representative axis，成員識別可相應更新；UI zoom／DPI／viewport size／文字碰撞不改 membership，Main／Review 等價 facts 得到相同 blocks。保留 owner／zone 不混用及高程篩選不消除別區中斷檢查；本組契約測試及 Application／Domain、DXF boundary tests 通過後再進第 2 組，不新增距離 heuristic 測試。（D1～D2；R1～R4、R6）

## 2. 外側範圍線與文字自動排版

- [x] 2.1 實作接收 drawable rectangle、transform、障礙與文字度量的純排版核心，輸出範圍線、短記號、中央文字及可閱讀角度；測試橫向、直向、斜向、單支與長中文名稱的有限座標、正確起訖與完整文字。（D3；R3）
- [x] 2.2 實作固定側／lane 候選及確定性避讓順序，幾何、既有文字、其他區名及圖例均可作障礙；測試有空位時避開碰撞、無空位時固定最小遮擋退路，以及保留全部區塊名稱而不合併或刪除。（D3；R3、R6）
- [x] 2.3 實作 DPI／文字度量 adapter 契約及有界兩階段全圖留白，區分初次／全圖 fit 與 preserve-view 重排；測試反覆全圖的視野穩定、100%／150% 度量、最小畫布、縮放不縮小字級及 preserve-view 不自動 fit。（D3；R3～R4）
- [x] 2.4 執行本組純排版與第 1 組測試，驗證沒有 UI 套件／Solver 依賴、無隨機分塊及排版、輸入快照不被修改；全部通過再接兩入口。（D2～D3；R2～R3、R6）

## 3. 接入 Review 與 Main 預覽

- [x] 3.1 在 `dxf_import/preview.py` 的 layer／scene 管理與 `dialog.py` 繪製路徑新增非互動 `zone_annotations`，提供 Canvas 文字度量及角度轉換；以 Canvas fake 驗證圖元產生、獨立清除、完整重建及不進 component／candidate／error-source 命中索引。（D4；R1、R3、R6）
- [x] 3.2 將 Review 標註接入設定提交、snapshot 重建、角色／高程／來源外框變更與 geometry 更新；新增 `tests/test_dxf_design_zone_annotations.py` 驗證舊標註移除、基礎不可見區塊不顯示、focus 例外不恢復整區、無副作用及無額外清單刷新。（D4；R1、R4～R6）
- [x] 3.3 驗證 Review 預覽隱藏重開、Pause／Resume、失效來源及 late callback，不改視野／選取／工具、確認及完成 gate；執行既有 visibility／elevation filter／layout／Review design zones 回歸，確認沒有因新圖層殘留 stale 圖元。（D4；R4～R7）
- [x] 3.4 在 `main.py` `_render_preview_surface()` 與 `MainPreviewSurface` 接入 Matplotlib 標註、文字度量及清除，沿正式設定／幾何／刪除／Project 切換後投影更新；新增 `tests/test_main_design_zone_annotations.py` 驗證最新區名與範圍、取消／失敗草稿不更新，以及不增加 selection targets。（D5；R1、R3、R5～R6）
- [x] 3.5 沿 active／staging／generation／dispose 契約處理 Main embedded／popout／resize／互動後排版；測試切換、rollback、shutdown 與舊 callback 不殘留 artists 或更新錯誤 surface，保留 viewport／toolbar／shared selection。（D5；R4～R7）
- [x] 3.6 驗證 Main export-only surface 的 PNG／JPEG 含最新標註並按輸出尺寸排版，完成／取消／失敗後釋放資源；執行既有 popout 及 CAD interaction 回歸，確認 active 視野、正式資料、dirty、結果／cache 及既有匯出選項不變。（D5；R6～R7）

## 4. 整合驗證、目視驗收與文件

- [x] 4.1 對等價 Main／Review 正式 facts 比對區名、區塊成員及世界範圍；執行下方 focused／boundary／既有 Preview 最終回歸清單並記錄命令及結果，確認只有 scope 內模組變更，無既有 assertion 被降低。（D6；R1～R7）
- [x] 4.2 依 design D6 完成 Canvas／Matplotlib 實際目視驗收，保留截圖及版本／尺寸／DPI：橫直向、多區、A／B／A、同區大空白只標一次、45° 邊界、長中文、640×480、embedded／popout 與 PNG／JPEG；記錄密集排版已知限制，確認正常案例完整顯示且範圍可辨。（D3、D6；R2～R4、R7）
- [x] 4.3 實作驗證完成後，只更新 `docs/ARCHITECTURE.md` 的 Preview 投影 ownership 及 `docs/WORKFLOW.md` 的正式設定後標註流程；檢查描述與實作一致，沒有新增 Domain／Solver 工程規則或提前宣稱上游以外功能成立。（D6、架構對齊；R5～R6）
- [x] 4.4 執行 `openspec validate add-design-zone-preview-annotations --strict`，再使用 `openspec-verify-change` 對照 proposal scope、R1～R7 全部 scenarios、design 與 tasks；產出實作驗證紀錄並列出未解限制，只有驗證完成的項目才勾選，不在此任務自動 archive。（D6；R1～R7）

### 最終回歸清單

使用專案 Python：`.\.venv\Scripts\python.exe -m unittest`，依下列模組執行；名稱以目前專案已存在檔案為準，新增模組為本案預定交付。

- 新增：`tests.test_design_zone_annotations`、`tests.test_dxf_design_zone_annotations`、`tests.test_main_design_zone_annotations`。
- 既有顯示與設定：`tests.test_dxf_preview_visibility`、`tests.test_dxf_preview_elevation_filter`、`tests.test_dxf_review_layout`、`tests.test_dxf_review_design_zones`、`tests.test_main_preview_popout`、`tests.test_cad_view_interaction`、`tests.test_support_design_settings`。
- 分層：`tests.test_application_domain_boundaries`、`tests.test_dxf_module_boundaries`、`tests.test_presentation_module_boundaries`。
- GUI 及 DPI：`tests.test_dxf_preview_elevation_gui`、`tests.test_support_design_settings_gui` 及 4.2 的實際視覺驗收；無 GUI 環境造成的 skip 必須明列，不能以 skip 代表視覺通過。

若上游 change 提供新的 resolver／typed mapping focused tests，1.1 先記錄並使用該已成立清單；不得在此改寫上游規格或把尚缺的上游功能當本案測試 workaround。
