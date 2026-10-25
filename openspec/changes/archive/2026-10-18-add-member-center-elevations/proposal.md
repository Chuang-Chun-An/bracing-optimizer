# 構件中心高程輸入與資料延續

## 閱讀導航

| 優先級 | 要回答的問題 | 文件／段落 | 閱讀目的 |
| --- | --- | --- | --- |
| P0 現在必讀 | 使用者怎麼設定？ | 本文件「快速摘要」至「主要流程」 | 確認四組輸入、勾選覆蓋與個別修改 |
| P0 現在必讀 | 哪些地方可以修改？ | 本文件「範圍與已確認決策」 | 區分 Review 與完成匯入後的入口 |
| P0 現在必讀 | 舊 Project 與連接功能如何處理？ | 本文件「相容性與能力邊界」 | 確認未設定語意及其他 change 的介面 |
| P1 實作前閱讀 | 精確行為與資料方案？ | `design.md` D1～D6；`specs/member-center-elevations/spec.md`；`specs/member-elevation-persistence/spec.md` | 實作與測試 |
| P2 需要時再讀 | 版本與來源恢復？ | 本 change 的 `project-schema-compatibility`、`paused-dxf-review-source-relink` delta；`tasks.md` | 修改 persistence／recovery 時閱讀 |

本次先不用看 Solver 搜尋、Jack、支撐分區與成果匯出規格。圖層分組以[現行分組規格](../../specs/dxf-waler-level-groups/spec.md)的「圍令用途」「圍令編號」「來源生命週期」為準；需要追溯決策才讀[已封存提案](../archive/2026-10-17-add-dxf-waler-level-groups/proposal.md)的「限制與後續介面」，不用重新設計圖層辨識。

## 快速摘要

- 除中間柱外，圍令、支撐、斜撐、角撐、托梁都能設定「構件中心高程」：相對專案共同工程基準直接輸入的數值；不輸入高差，也不由 DXF Z 值推定。
- Review 設定列新增「高程」按鈕，開啟四列小視窗：第一層圍令／支撐／角撐、第二層圍令、斜撐、托梁。各列獨立輸入，沒有全案共用欄位；單位 m、精度 0.001 m。
- 每次開啟全部不勾選。只有勾選組別會套用，且整組覆蓋先前個別例外；未勾選不變。Review 工程資料可再個別修改。
- 完成匯入後，只在既有圍令、支撐、斜撐工程資訊提供個別欄位；不新增主畫面批次入口，也不新增角撐／托梁編輯畫面。
- 高程須延續到暫停、重新辨識、完成匯入、Project 保存與重開。符合既有格式但無高程的 Project 可開啟並顯示「未設定」，不自動補 0。
- 高程變更保留既有 Review 確認。人工構件沿用既有 replay key；無 key 的構件僅保留當次 session 高程並提示續作需重設。身分碰撞時相關高程不採用、不保存，須檢查來源後才能完成。

## 現況與目標

| 項目 | 現況 | 目標 |
| --- | --- | --- |
| 輸入 | 無使用者構件高程欄位 | Review 四組勾選套用與個別構件欄位 |
| 完成後修改 | Main 工程資訊只有既有平面資料 | 圍令／支撐／斜撐增加個別中心高程欄位 |
| 資料延續 | Project 只有三類正式構件表，其他完整構件保存在 DXF state | 三類正式高程由 Project 管理；角撐／托梁透過 DXF state 保存 |
| 舊檔 | 現行嚴格 row contract，不允許 loader 補欄位 | 以選用高程資料擴充，不放寬現行 rows 驗證 |

## 主要流程

1. 開始 DXF Review，沿用既有圖層設定及辨識；高程入口在 Review 初期即可使用，不新增首次／再次開啟向導。
2. 開啟「高程」，自行勾選要套用的組別並填入中心高程。每次開窗均不勾選，未使用的組別停用。
3. 按「套用」，先驗證全部勾選列，再一次覆蓋其目前構件；失敗或取消保留原狀。需要例外時在構件工程資料個別修改。
4. 高程尚未填齊可暫停並保存；完成匯入的高程 gate 只檢查目前所有未排除適用構件都有有效實際高程。不要求曾批次套用或存在組歷史值；全部個別設定也可完成。目前構件仍為 requires_review 的值不能視為有效實際高程；完全沒有目前構件可對應的舊記錄停用、保留原因，不單獨阻擋完成。
5. 完成匯入後，在圍令／支撐／斜撐工程資訊個別調整；保存及重新開啟維持數值與未設定狀態。一個 Project 只匯入一次 DXF，完成後不再開啟新的匯入或續作已完成 Review。首次匯入的 Append／Replace 只處理專案既有構件。

## 不變事項

圖層角色與分組、材料辨識、平面幾何與局部座標、連接候選與合法性、duplicate／overlap blocker、Solver input／搜尋／評分及成果匯出均維持原行為。填高程不會自行解除原有工程阻擋。中間柱沒有高程欄位。

## Why

同一側可能有不同中心高程的兩組圍令，僅有平面幾何不足以承載這項工程資料。需要先建立可輸入、可覆蓋且可保存的高程事實，讓後續連接 change 取得明確資料，而不是從材料或顯示分組猜測。

## What Changes

- 新增中心高程值、四組選取套用、Review 個別編輯、完成條件與 Main 三類構件個別編輯。
- 取消討論早期的全案共用值、持續繼承預設、保留個別例外及首次自動勾選方案；批次高程是明確覆蓋操作。
- 新增選用 Project 高程資料及 Review 高程決策保存／重建；不變更既有 `input_data` row shape，不提供舊結構 migration。
- 新增供後續功能查詢的具單位高程與變更資訊，不在本 change 計算連接。
- 配合高程輸入功能調整既有跨組問題提示，明示「可設定中心高程，尚未依高程區分連接對象」，保留原 diagnostics 與 blocking；避免仍顯示容易誤解的「尚未提供高程」。

## 範圍與已確認決策

**In Scope**：Review 高程小視窗、四組套用、五類工程角色（圍令含兩組）的 Review 個別編輯、Main 圍令／支撐／斜撐個別編輯、完整生命週期保存、缺值與舊 Project 語意、必要 Application／DXF 純服務及測試。

**Out of Scope**：多次 DXF 匯入及跨匯入批次高程封存、中間柱高程、全案共用欄位、Main 批次高程視窗、完成後角撐／托梁編輯、不提供將高程清回未設定的命令、圖層辨識演算法、同高程連接／容差／重疊豁免、三維軸線、工程基準轉換、Solver 或匯出改版。

第一層圍令／支撐／角撐共用的是一次批次輸入；個別例外仍合法，不新增三者永遠相等的工程限制。第二層不強制數值高低順序，不由組別決定 RC／Steel。

## 相容性與能力邊界

- `add-dxf-waler-level-groups` 已完成 apply、同步主規格，並封存於 `../archive/2026-10-17-add-dxf-waler-level-groups/`。本次沿用已交付的 `dxf_import.layer_roles.waler_groups()` 與現行來源分類，不再等待或重做圖層分組。兩個來源用途的工程角色仍同為 `waler`，顯示分組與跨組診斷不可替代實際構件分組。
- 新 Project 高程採選用頂層資料；缺少此區塊代表未設定，不代表 loader 修補舊 row。`schema_version: 4`、`review_state_version: 2` 與原 row 驗證維持。
- 「舊 Project 可開啟」限仍符合既有結構／Domain 驗證的檔案；不承諾能開啟其他已不相容舊結構。舊版程式可能忽略並丟失新選用資料，不承諾降版往返。
- 保存既有高程不等於連接已依高程重算；本次提供查詢與修改通知介面，後續 change 才決定工程用途及 invalidation。
- 精確數值驗證、重建後新構件缺值、來源變更恢復等小型邊界以本提案設計選擇列於 design；不是額外已由使用者逐項確認的工程規則。

## 已確認的身分與確認邊界

唯讀白箱結果與實際 code path 見 `design.md` D4（W1／W2／W4）、D5（W3）。高程不納入 confirmation signature，因本 change 尚無高程工程用途，缺值由完成 gate 管理；後續高程連接 change 才決定是否納入。既有第二層 discriminator 與第一層 legacy signature 維持。

人工構件直接綁定既有 replay 重建它的 key，不新增身分機制。人工 subject 改變／消失時不繼承舊高程；有替代或新 subject 時，該構件為未設定、requires_review 並阻止完成。完全沒有目前構件可對應時，舊記錄列為 disabled，保留原記錄與停用原因，不轉給其他構件，也不單獨阻擋完成；不新增使用者確認或清除操作。Review 投影容許無來源 key 的 member（一般 DXF／修補建立路徑則有 key），該類高程只在當次 session 有效，續作後須重設並提示。任何兩個以上構件解析成相同高程 identity，相關值皆不採用、不保存，標 requires_review、阻止完成並提示檢查來源；不為切段構件另設 discriminator，也不 first match 或任意配值。

原三項規劃問題已依上述決策關閉，無剩餘待確認項目。Apply 時已再次確認一個 Project 只匯入一次 DXF，取消原多批 Append 保存設計，保留既有 COMPLETED 單向限制。

## Capabilities

### New Capabilities

- `member-center-elevations`：數值語意、四組 UI、勾選覆蓋、個別修改與 Review 完成條件。
- `member-elevation-persistence`：Review 決策、Project 高程、ID 映射及資料生命週期。

### Modified Capabilities

- `project-schema-compatibility`：明確允許選用高程區塊缺少，存在時完整驗證；保留其餘格式政策。
- `paused-dxf-review-source-relink`：高程在 exact-source 與 changed-content recovery 的保留／需重設語意。

## Impact

主要涉及 `dxf_import/dialog.py`、`models.py`、`review_workflow.py`、來源恢復與確認投影，新增小型高程純服務；Application 的 `project_data.py`、`project_service.py`、高程編輯服務與 lifecycle staging；`main.py` 的三類工程資訊；`project_persistence.py` 的選用資料驗證。不新增第三方依賴。

沿用既有 state ownership 及依賴方向，新增工程資料而非重構架構。實作驗證後更新 Domain 的中心高程名詞、Architecture 的保存責任及 Workflow 的輸入／續作流程；本次規劃不提前修改長期文件，也不修改 Solver 規則。
