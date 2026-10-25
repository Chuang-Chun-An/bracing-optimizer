# 移除構件清單篩選的設計

## 閱讀導航

| 優先級 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 | 本文件「方案摘要」、D1、D2 | 分清可移除的篩選狀態與必須保留的清單／組別資訊 |
| P1 實作前閱讀 | D3、「Architecture Alignment」「風險與取捨」；[delta spec](specs/dxf-waler-level-groups/spec.md) 全部 scenarios | 避免 GUI 測試與 Preview 行為回歸 |
| P2 需要時再讀 | 「相容性與保存」「遷移與回復」 | 處理續作驗證或回復需求；本次不用讀 Solver 設計 |

## 方案摘要

沿用 `DXFImportDialog` 的既有清單投影，移除篩選選單與其專用判斷，讓一般角色列及已排除來源列都使用原「全部構件」的條件。保留組別查詢與標示所用的共用 helper，以及現有選取同步。建立這份設計是為了在刪除前明確區分篩選專用邏輯、共用組別顯示與跨功能 GUI 測試依賴，避免一併移除仍需使用的行為。

「清單投影」指把既有 ReviewItems 轉成畫面上的樹狀列，並不重新辨識構件。「canonical」指 workflow 持有的正式資料；篩選與移除篩選都不應改寫這些資料。

## 決策對照

| Decision | 選擇與原因 | 拒絕的替代方案 | 對應 spec／task |
| --- | --- | --- | --- |
| D1 | 刪除篩選專用 UI、狀態與兩處篩選呼叫，直接沿用全部清單 | 只隱藏選單卻保留可限制清單的狀態，會留下隱藏行為 | 「直接呈現完整構件清單」「已排除來源保持排除狀態且可查詢」；tasks §1 |
| D2 | 保留組別 helper、列 identity 與選取同步，沿用既有資料 owner | 刪除分組資料或重建另一份全部清單，會擴大範圍並產生資料漂移 | 待修來源、跨組診斷及選取 scenarios；tasks §1 |
| D3 | 改寫已取消功能的測試，保留高程切換的完整隔離驗證 | 刪掉整個高程 GUI 測試會失去清單、選取及工程狀態的保護 | 「清單篩選不控制預覽或完成資格」「續作直接提供完整清單」；tasks §2～§3 |

## 現況與限制（Context）

動機與產品範圍見 [proposal.md](proposal.md)「Why」「In Scope」「Out of Scope」。已觀察到：

- `dxf_import/dialog.py` 的 `_build_engineering_review()` 在 `member_frame` 第 0 列建立 Combobox，第 1 列放樹與捲軸，伸展權重目前屬第 1 列。
- `WALER_FILTER_OPTIONS`、`waler_group_filter_var` 及 `_review_item_matches_group_filter()` 為此選單服務；`_refresh_member_tree()` 在一般項目與已排除來源各呼叫一次判斷。
- `_review_item_groups()` 與 `_review_group_suffix()` 同時支援組別標示，不能連同篩選 helper 刪除。跨組診斷使用完整來源追溯集合，須保留。
- `tests/test_dxf_waler_level_groups.py` 直接呼叫篩選 helper；`tests/test_dxf_preview_elevation_gui.py` 的實際 Tk 測試直接設定並保存篩選變數。
- 目前對此識別字的程式搜尋只發現 dialog 與上述測試使用，未發現保存層引用；仍以實際序列化 payload 的回歸驗證確認相容性。

## 設計目標與非目標（Goals / Non-Goals）

目標是刪除篩選專用分支並維持原完整清單及互動契約。修改限於既有 Presentation 程式及相應測試，不建立新的清單 abstraction、快取、同步欄位或工程資料副本，也不重排既有 ReviewItems。

## 決策（Decisions）

### D1：移除控制與專用分支，回收原控制列空間

在 `_build_engineering_review()` 移除 Combobox、變數、選單事件與選項常數；將 Treeview 及捲軸放在第 0 列，並把該列設為伸展列。不更動固定側欄寬度、詳細資訊區或其他控制。

在 `_refresh_member_tree()` 的一般角色與 excluded 分類移除 group filter predicate，保留原 role、status 判斷及迭代順序，再刪除無呼叫者的 `_review_item_matches_group_filter()`。完整清單不新增「全部構件」固定標籤或替代篩選控制。原有分類節點展開／收合保留。

### D2：組別資訊與正式選取沿用現有 owner

`review_items` 仍是 workflow snapshot 提供的清單資料來源；來源分類仍以 `result.layer_classification` 及完整 provenance 查詢，沿用 `_review_item_groups()` 與 `_review_group_suffix()`。不由新畫面順序推導組別、編號或 ProblemRecord identity。

保留 `review_item_by_tree_iid`、`member_tree_iid_by_member_id`、`selected_review_item_key` 與 `TreeSelectionSynchronizer` 的既有責任。畫面列可以重建，但正式選取 key 不變；存在的項目由原同步流程重新選中。已排除項目沿用獨立分類與來源操作，不混入一般角色項目。

### D3：以完整清單取代篩選測試前提

把 `tests/test_dxf_waler_level_groups.py` 的篩選測試改為驗證第一／第二層、其他角色、source-only 待修來源與已排除來源均可查詢，並確認多組標示、canonical items／messages、blocking 及選取仍維持。既有材料、編號與辨識 assertions 保留。

調整 `tests/test_dxf_preview_elevation_gui.py`，不再設定或讀取移除的清單篩選變數；改在完整構件樹上驗證高程切換前後的樹內容、排序、捲動、選取、hover、問題等級篩選、viewport、workflow snapshot／revision 與保存 payload 均保持。原有 idle flush 及不得呼叫工程提交的 assertions 保留。

GUI 版面驗證需確認構件樹緊接框架標題、沒有選單或空白控制列，捲軸可用，詳細資訊及確認操作仍可正常使用。

## Architecture Alignment

沿用 `docs/ARCHITECTURE.md` §3.1 的 Presentation 責任：UI 控制及清單投影由 `dxf_import/dialog.py` 處理；workflow／models 仍擁有工程與 Review 正式資料。本 change 不修改 Architecture，不新增 Domain、Algorithms、Application 或 Infrastructure 對 UI 的依賴。

所有辨識、確認與診斷保持原來源；畫面與測試不另建工程判斷。只需在實作驗證後更新 `docs/WORKFLOW.md` 的操作描述，不需修改 Domain／Solver／Architecture 文件。

## 相容性與保存

Project、paused Review payload、本機顯示偏好及版本保持原格式。不新增 migration，也不改 `waler`／`waler_secondary` 的合法性或保存方式。新開 Review、cache Resume 與磁碟重建續作均透過同一 UI 建置及完整清單投影，不新增相容分支。

## 風險與取捨（Risks / Trade-offs）

- [誤刪共用組別 helper，導致標示或來源定位消失] → 保留 helper 與多組追溯，對照待修及跨組診斷測試。
- [只移除一般角色的篩選條件，遺漏已排除來源] → 同時驗證兩個分類入口與 excluded 狀態不變。
- [GUI 測試仍引用舊變數，或為了過測試降低原隔離保證] → 改寫前提，保留全樹、選取及正式狀態比較。
- [移除選單後留下空白列或捲軸不伸展] → 同步調整 grid row／weight，執行實際 Tk 版面檢查。
- [使用者無法再只看單一圍令組別] → 這是明確的需求取捨；保留原角色分類及圍令組別標示供辨識。

## 遷移與回復（Migration Plan）

部署只需套用 UI 與測試變更，既有資料不需轉換。若必須回復，以本 change 的程式與對應測試變更為範圍恢復；不得回復或刪除其他既有工作。規格同步與封存留待後續驗證及 archive workflow，既有封存紀錄不回寫。
