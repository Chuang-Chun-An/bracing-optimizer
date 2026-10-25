# DXF 匯入預覽依中心高程篩選

## 閱讀導航

| 優先級 | 文件與段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文件「快速摘要」「現況與目標」 | 了解只看同一高程的操作。 |
| P0 現在必讀 2 | 本文件「主要流程」「不變事項」 | 確認背景保留、跨高程定位及清單完全不變。 |
| P0 現在必讀 3 | 本文件「範圍」「決策狀態」 | 區分已確認需求、規劃預設與其他 change 的邊界。 |
| P1 實作前閱讀 | [design.md](design.md) D1～D6；[delta spec](specs/dxf-review-layer-visibility/spec.md) 六項新增與一項修訂 Requirement；[tasks.md](tasks.md)「實作前閱讀」 | 依序實作資料投影、控制、命中與驗證。 |
| P2 需要時再讀 | 主規格 `dxf-review-layer-visibility` 的角色／外框、focus、命中與工作區契約；`member-center-elevations` 的數值及個別修改；`docs/ARCHITECTURE.md` §3.6、§6；本文件「目前整合基線」所指的已完成高程 delta | 查既有邊界與尚未同步的規格；本次先不用看 Solver 搜尋、材料、成果匯出與高程保存細節。 |

## 快速摘要

- 構件及合格來源候選的中心高程已可設定，並已用於工程連接判定，但 DXF 匯入預覽仍缺少按高程隔離顯示的操作。
- 僅在 DXF 匯入／Review 預覽增加單選高程控制：全部、未設定、目前構件與合格來源候選實際使用的高程；預設全部。
- 圍令、支撐、斜撐、角撐及托梁依實際中心高程篩選；中間柱、連續壁及輔助線保留，仍受原有開關控制。
- 所有清單維持原樣；從清單選到其他高程時，只暫時顯示該構件與必要問題來源，解除選取後恢復隱藏。
- 此為顯示功能，不改高程資料、辨識、工程連接、確認、阻擋條件或 Solver。

## 現況與目標

「中心高程」指專案工程基準下的構件中心高度，不是 DXF 原始 Z 或第一／第二層組別。「合格來源候選」是目前來源清冊中已成立、已有高程查詢入口的工程候選；可能被整合成同一構件或暫未形成正式構件，不是任意原始線。「合併綁定」表示來源與正式構件共用同一筆高程事實。「暫時定位」指既有選取高亮或問題來源聚焦，不是把整個高程重新開啟。

| 操作 | 現況 | 目標 |
| --- | --- | --- |
| 看同一高程 | 只有角色與兩組圍令開關，不能按實際高程隔離 | 單選例如 `-3.500 m`，五類構件只顯示該高程 |
| 保留位置參考 | 中間柱、連續壁、輔助線有原有開關 | 不受高程篩選影響，繼續依原開關顯示 |
| 查其他高程的問題 | 可從既有清單選取定位 | 清單完全不變，圖面只增加最小暫時定位提示 |
| 修改構件／來源高程 | Workflow 已會重建來源整合、工程關係、診斷與確認 | 圖面及命中改讀最新資料，清單仍沿用既有更新行為 |

## 主要流程

1. 開啟 DXF Review 預覽，高程預設「全部」，沿用原有角色與外框偏好。
2. 單選「未設定」或某個高程；圖面更新，保留目前縮放、平移、角色開關與全部清單。
3. 從原有清單選取其他高程構件或問題，僅暫時高亮該對象與必要來源，不更改高程選項。
4. 解除或切換選取後，舊定位提示消失，圖面恢復目前篩選。
5. 使用者照原有流程設定高程、修補、暫停或完成；真實高程修改仍依已成立規則重建工程關係與確認，顯示篩選只接收更新後的圖面資料。

## 不變事項

- 使用者已要求：不論既有或後續 change，清單均維持原樣。本 change 不修改任何清單的內容、欄位、排序、篩選、版面、選取、鍵盤或操作行為，也不新增清單入口。其他 change 的既有規劃不能作為改動清單的授權。
- 高程值由 Workflow snapshot 提供；不得從歷史批次組值、圖層、材料、名稱、XY 或 DXF Z 推定。
- 新建合格構件的零值沿既有初始化取得；舊檔／續作缺值仍未設定。顯示功能不補零、不替來源建立 assignment，也不自行解讀或分離合併綁定。
- 原有角色／外框顯示資格、排除、忽略、選取、候選及修補工具契約維持；高程篩選不能使不具繪製資格的來源復活。
- 高程篩選不改 Project、paused Review、dirty、問題數量、blocking、確認、幾何、連接或 Solver 輸入／成果。

## Why

已成立的中心高程資料可用來減少 DXF 圖面重疊。使用者需要在既有 Review 工作流程直接檢查同一高程構件，同時保持完整清單與位置參考。

## What Changes

- 在 Preview 顯示控制附近提供唯讀單選高程下拉選單，以整數 mm 精確篩選並以 m 顯示三位小數。
- 統一工程構件、標籤、來源外框／文字與圖面命中的高程顯示投影，保留最小 focus 及既有工具例外。
- 正式高程或目前構件集合更新時，刷新衍生選項與圖面；新增選項不由清單可見性或角色開關決定。
- 為所有清單不變、無工程副作用及新 session 預設全部增加明確驗收案例。

## 範圍

**In Scope**：DXF 匯入／Review Preview 的單選控制、實際高程查詢投影、五類構件與來源顯示、三類參考內容保留、暫時定位、點擊／hover、viewport 及相應測試。

**Out of Scope**：主畫面預覽、任何清單變更、多選或區間／容差篩選、重新設計高程輸入、三維顯示、DXF Z 推定、高程連接判定、辨識／Solver 變更、成果輸出、保存新偏好／schema migration、其他 change 或封存文件的批次修訂、大規模重構。

## Capabilities

### New Capabilities

無；沿用現有 Preview 顯示 capability。

### Modified Capabilities

- `dxf-review-layer-visibility`：新增高程單選、背景例外、來源一致性、跨高程聚焦、命中、session 生命週期及清單不變需求；以 MODIFIED 完整銜接既有工程構件／來源外框 Requirement 及 scenarios，明定適用內容另須通過高程條件，角色開關本身語意維持。

## Impact

主要影響 `dxf_import/dialog.py` 的 Preview 控制、snapshot 同步、顯示 predicate、source style、selection／hit index 與 scheduler 路徑；可抽出小型純投影 helper。沿 `DXFReviewSnapshot.elevation_values` 查詢目前構件與 `result.source_member_catalogue` 的實際 reading；來源綁定已由高程 owner 解決，不新增第二份 assignment 或綁定解析器。真實高程修改可能替換幾何、來源集合與顯示 ID，因此更新不只限於重新計算數值選項。

測試以 `test_dxf_preview_visibility.py`、`test_dxf_review_layout.py` 及必要的專用高程顯示測試為主，回歸涵蓋 Review、既有高程、工具及 subsystem boundaries。無第三方依賴、公開 API 或 persistence 格式變更。

沿用現有 Architecture；實作驗證後僅需將 Preview 顯示 state ownership 與操作補入 Architecture／Workflow。Domain 工程規則與 Solver truth 不改。本規劃不提前修改長期文件。

## 決策狀態

- **使用者已確認**：僅 DXF 匯入、單選、全部／未設定／實際高程、三類參考保留、所有清單不變、跨高程暫時定位。
- **本規劃採用的細部預設**：新 live session 重設全部，不保存高程選項；同 session 關閉再開 Preview 保留選值；既無目前構件也無合格來源候選可提供有效高程者歸未設定；共用來源按明確對應對象的有效高程聯集顯示；當前選值消失時保留該值供使用者自行切換。詳見 design D1、D3、D6。
- 無待解的產品決策；本次修訂對齊已實作的來源高程與重建流程，不擴張主畫面或清單 scope。若來源證據不足以遵守明定投影且需猜測或變更清單，須回報而非擴張 scope。

## 目前整合基線

- 2026-10-19 檢查時，`enforce-same-elevation-connections` 已完成 41/41 tasks，尚未封存；目前程式與 Domain／Architecture／Workflow 已採用同高程關係、來源清冊與明確合併綁定。本 change 的 apply 須沿用這些 owner，不再以「高程尚無工程用途」為前提。
- `member-center-elevations`／`member-elevation-persistence` 主規格仍留有前一階段限定；實作整合時一併讀已完成 change 的上述兩份 delta 與 design D1／D2，不以舊主規格撤回新行為。本次不替其他 change 做 sync 或 archive。
- `scope-engineering-result-invalidation`、`add-single-support-reoptimization`、`align-main-project-validation` 已封存。它們的成果交易、計算 gate 與主畫面操作維持；本 change 只為 DXF Preview 增加讀取與顯示投影，不重新實作其流程。
