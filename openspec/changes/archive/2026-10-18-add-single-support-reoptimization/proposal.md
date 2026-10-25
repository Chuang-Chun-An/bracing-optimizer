# 單支支撐重算與五個替換方案

## 閱讀導航

| 優先級 | 文件與段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文件「快速摘要」「現況與目標」 | 了解只重算一支、其他布局固定的操作。 |
| P0 現在必讀 2 | 本文件「主要流程」「不變事項」 | 確認勾選鄰支、100 個候選後篩選與確認套用。 |
| P0 現在必讀 3 | 本文件「前置依賴與決策邊界」 | 分清新局部檢核與原整組評估，以及實作順序。 |
| P1 實作前閱讀 | [design.md](design.md) D1～D6；[單支重算規格](specs/single-support-reoptimization/spec.md)；[鄰接增補](specs/support-adjacency/spec.md) | 依輸入、候選、套用、保存及測試責任實作。 |
| P2 需要時再讀 | `docs/SOLVER.md` §3～6；`docs/WORKFLOW.md` §7～8；`scope-engineering-result-invalidation` 的 proposal 與 partial-result-lifecycle spec | 追查搜尋政策、人工編輯與部分成果整合；Waler、DXF recognition、同高程連接可先跳過。 |

## 快速摘要

- 在「工程配置 → 支撐」操作工具列，比照圍令單根／全部的並列方式，提供獨立的「單支支撐重算」與既有「支撐配置」按鈕。已有整組或保留的部分成果時，可指定一支重新搜尋，固定其他布局；雙路以兩支共同布局為替換單位。
- 只在目標目前的同一非空分區中，依幾何法向量排序，跳過沒有勾選方案的支撐，再找最近前／後鄰支；同一鄰支有多個勾選方案時先請使用者保留一個。
- 沿用原單支候選流程及每支最多 100 個的保留政策，再篩除不符合鄰支全部 Jack 投影間距 `>= 500 mm` 的組合；不擴大搜尋、不改評分，按目標單支分數提供最多 5 個不同排列。
- 先在視窗比較與預覽，明確選定後才套用；不足五個照實顯示，零個不改正式成果。套用前重新確認輸入、勾選與鄰支布局。
- 局部勾選範圍的鄰支 IDs、全部 pairs、minimum 及不適用狀態只在 Dialog 顯示，套用後丟棄，不持久化。正式採用只保存新布局、既有自動來源／計算時間及 lifecycle 狀態，標記 dirty；完整分區可評估時重算其工程摘要，不宣稱重新取得全域最佳解。

## 現況與目標

名詞：`Zoning` 是共同協調支撐的分區；`SharedLayoutGroup` 是兩支共用材料排列的雙路支撐；「勾選」指正式成果的逐支可見性；「候選」是尚未套用的材料排列；「局部檢核」只指本次目標與選定鄰支的間距。

| 項目 | Before | After |
| --- | --- | --- |
| 求解入口 | 「工程配置 → 支撐」工具列只有既有「支撐配置」按鈕，按分區一起求解 | 同一工具列並列「單支支撐重算」與「支撐配置」；單支計算完成先顯示最多五個暫存選項 |
| 既有能力 | 內部已有單支候選生成與人工布局評估 | 重用候選與工程規則，新增已勾鄰支約束及選擇套用 |
| 相鄰範圍 | 整組求解採完整分區的 consecutive units | 單支功能另以勾選集合找前／後鄰支，跨過未勾支撐 |
| 排序 | 整組總分含全區材料比例 | 目標單支正式 score；雙路仍以使用者所選支撐為排序主體 |
| 工程修改後補算 | 現行工程欄位修改會清除全案成果 | 前置成果保留功能完成後，可補回缺少的一支或雙路單位 |

## 主要流程

1. 在「工程配置 → 支撐」操作工具列點「單支支撐重算」，選擇目前分區的目標支撐；既有「支撐配置」按鈕維持原整組／分區操作。允許目標因前次修改而缺少成果，不要求先勾選目標。沿既有模態邊界完成待提交編輯。
2. 讀取目前正式勾選方案，建立同分區幾何排序；排除目標共同布局單位，找各側最近且有勾選成果的鄰支。若選中的鄰支有多個已勾方案，提示先保留一個，不啟動 worker。
3. 固定鄰支布局，重用目標候選生成；雙路沿既有兩支候選的共同排列交集組裝。每支最多保留 100 個後，才做本次鄰支間距篩選。
4. 全部適用 physical Jack pairs 都須通過 `>= 500 mm`；按目標 score 排序、完整排列去重，列出最多五個方案、材料／接點／Jack、分數與兩側檢核。
5. 使用者選擇並明確套用；Application 對目前輸入、鄰支與勾選快照重驗，成功才一次替換目標／雙路兩支。同一分區有多個成果容器時，先要求使用者明確選擇套用來源，不自動取第一個。取消、零方案、失敗或過期結果均保留正式成果。
6. 更新材料摘要、畫面及既有保存投影：新布局、`support_plan_origins=automatic`、計算時間、dirty，以及前置 lifecycle 的 optimization applicability 失效；完整分區依原鄰接規則重算其工程摘要，部分分區保留缺失標示，不重新最佳化其他支撐。局部檢核結果隨 Dialog session 丟棄，Save／Open／匯出不重算或補造局部檢核。

## 不變事項

既有整組求解與人工 Editor 的相鄰判定不改為勾選集合；Jack／Shim、端部／柱／托梁禁區、RequiredJoints、目標分區、材料可購買料長、投影數值政策、score／權重／seed／beam／候選保留政策均沿用。沒有鄰支只省略該側比較，不略過目標自身工程檢查。其他支撐的 pieces、來源、可見性不因本次重算變動。

新入口位於主畫面的工程配置支撐工具列，不放進既有 Support Solver／人工 Editor 或分析結果操作區；分析結果仍提供鄰支勾選狀態、正式成果顯示與後續輸出。圍令按鈕及其單根／全部求解行為維持。

## Why

整組配置完成後，局部修正不應迫使使用者重新選擇所有支撐。需要重用現有單支候選，在固定已勾鄰支的前提下提供少量可比較、可明確套用的替換方案。

## What Changes

- 在「工程配置 → 支撐」並列新增獨立單支重算按鈕，開啟單支／雙路單位的搜尋、局部鄰支篩選、前五名及預覽套用流程。
- 新增勾選集合的局部鄰接契約；局部檢核只在 Dialog 顯示，不寫入 diagnostics、metadata、保存檔或 Excel／DXF。
- 將成功採用的目標布局記為自動產生；其餘布局原樣保留，衍生整體資訊按目前完整性重建。
- 新增 Application use case、暫存對話框及相關回歸測試，不新增第三方依賴。

## 範圍

**In Scope**：同一非空 Zoning 的目標／成果容器明確選擇、目前已勾成果來源解析、最近鄰支、雙路同步、既有最多 100 個候選後篩選、目標單支分數排序與最多五個唯一排列、Dialog 局部檢核顯示、預覽／套用、stale 防護、原子成果替換、沿用前置 lifecycle 與保存投影、材料摘要一致性、必要文件與測試。

**Out of Scope**：局部檢核證據的持久化、局部 diagnostics key／格式版本／結構驗證／改名引用轉移、Excel／DXF 局部範圍標示、跨 Zoning／未分區搜尋、全新無成果專案的獨立求解產品流程、自動改工程設定或人工鎖定指定 pieces、改良／擴大搜尋、湊滿五個、整組 Top 5、改寫其他支撐布局、跨支庫存分配、全域最佳化保證、工程修改失效政策的重做、scoped registry／部分 cache 保留新政策、schema migration、DXF／Waler 改版。

## Capabilities

### New Capabilities

- `single-support-reoptimization`：單支／雙路重算、候選與排序、Dialog 局部檢核、暫存預覽、確認套用及既有成果生命週期整合。

### Modified Capabilities

- `support-adjacency`：增補只供單支重算使用的「先取已勾集合，再找最近鄰支」契約；原完整分區 adjacency 與人工規則維持。

## Impact

Application 預計新增 `optimize_single_support.py`，在 `solver_input_builder.py`、`project_results.py` 與 `solver_operation_registry.py` 銜接現有 contracts；Algorithms 重用 certified pair evaluator、`support.py`／`required_support_search.py`／shared assembly；Presentation 新增對話框並接入 `main.py`。完整分區重評重用既有 `support_comparison.py` producer；局部資料只留 session。保存沿既有 lifecycle／origins 投影，不新增 schema／metadata、局部 validator、rename mapper 或 Excel／DXF 欄位／文字標記。

沿用既有分層，新增 use case ownership；預期在實作驗證後更新 Architecture、Domain 的局部相鄰適用範圍、Solver 的單支流程與限制、Workflow 的預覽採用。規劃期間不改這些長期文件。

## 前置依賴與決策邊界

- **實作前置一**：[simplify-support-projected-spacing](../archive/2026-10-18-simplify-support-projected-spacing/tasks.md) 已 apply 並封存，25/25 任務完成；工作樹有 `support.evaluate_support_unit_pair()`、`support_projection_numeric.compare_projected_spacing()` 與 `support_comparison.complete_common_result()`／`projected-spacing-v1`。本輪只唯讀確認程式與任務紀錄，未重跑其測試；後續 task 1.1 仍須核對整合基線未退化。
- **實作前置二**：[scope-engineering-result-invalidation](../archive/2026-10-18-scope-engineering-result-invalidation/tasks.md) 已 apply 並封存，34/34 任務完成。工作樹的 `result_lifecycle.py`、`engineering_result_changes.stage_result_changes()`、`member_result_rename.rename_result_items()` 與 Main 已提供 partial／applicability／origins／rename／全取消與清 cache 整合。已讀 `tmp/scope_engineering_result_invalidation/verification.json`：26 requirements／80 scenarios 已核對，158 項 Solver 回歸及 5 項實際 Tk GUI 驗收通過；全套 2,229 項有 2,220 通過、8 skip、1 個已於 apply 前重現的 DXF mappingproxy deepcopy error，不能稱全套全綠。前置完成阻擋已解除，apply 時依 task 1.1 核對目前整合基線；不在本 change 順帶修復該既有 DXF 問題。
- **Runtime 對齊**：沿前置 D6，工程修改已接受且有成果清除／整體 applicability 失效 effects 時，全數 open／running snapshots 失效、取消全部 running workers、清空 Support Phase1 cache 與 Waler memory；不新增 scoped 取消、相依 registry 或有 effects 後部分 cache 保留。沒有成果 effects 的修改不取消／清空，依既有模態入口序列化防止舊輸入回寫。正常 Solver 結果採用不自行新增工程修改觸發條件。
- **已確認**：未勾即排除並可跨越；鄰支多選先要求唯一；先 100 再篩；雙路同步；按目標單支 score；最多五個；先預覽後套用。候選不足不擴搜、不宣稱工程無解。
- **沿用範圍**：同一非空 Zoning；單支操作不重新定義完整分區的工程相鄰。雙路單位代表位置仍由兩 lane 幾何決定，只有已勾 physical lanes 提供外部固定 Jack facts；目標本身兩 lane 均須計算、替換。
- **使用者決定 A**：局部檢核證據不保存，套用後丟棄；不新增局部 metadata／版本、rename typed references 或匯出局部範圍。保留既有完整工程摘要與 lifecycle，與局部 session 資料分離。
- **重新評估條件**：若需要持久化局部檢核證據、重開後恢復局部鄰支／pairs、匯出局部範圍、跨區、未分區獨立求解、五個方案全數正式保存、同一支多個已勾方案共同限制，或將勾選規則套到整組求解，須先更新本提案及規格。前置 lifecycle／runtime contract 有變時，重核 D2～D6，不自行建立平行 metadata 或 scoped runtime 系統。
