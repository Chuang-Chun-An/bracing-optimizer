# 單支配置視窗的顯示調整設計

## 閱讀導航

- **P0 現在必讀**：「方案摘要」「決策對照」及 D4，先理解顯示與計算排序的界線。
- **P1 實作前閱讀**：圍令實作者讀 D1–D3、D5；支撐實作者讀 D4–D5；驗證者讀「驗證策略」。順序見 [tasks.md](tasks.md)。
- **P2 需要時再讀**：「風險與取捨」「相容與遷移」及文末證據；可先跳過其他配置視窗、全域 Solver、DXF 辨識與持久化內部細節。

## 方案摘要

圍令把既有訊息輸出改存本輪記憶體紀錄，主視窗只顯示狀態、候選、圖塊及明細；紀錄按需另開，評分拆解用既有 formatter 的可選輸出控制收合。支撐保留內部前後側與計算順序，在 Application 產生一份顯示映射，由 Presentation 同時用於上方摘要與檢核明細。兩者只改讀取及呈現，正式採用交易維持。

「內部側別」是現有 `FixedSupportNeighbor.relation`，目前直接使用「前側／後側」，會影響 pair evaluator 的 first／second；「顯示側別」是新視窗由左到右的標示，不能寫回內部側別。

## 決策對照

| 決策 | 選擇與原因 | 拒絕替代方案 | 對應規格／任務 |
| --- | --- | --- | --- |
| D1 精簡圍令主畫面 | 移除雙框與常駐 log，明細取得剩餘空間 | 保留底部 log 只縮高度，仍占一層 | 圍令「候選視窗沿用單支支撐的操作」；2.1、2.4 |
| D2 本輪紀錄單一來源 | UI queue 寫入記憶體，附屬唯讀檢視只是投影 | 隱藏 Text 當唯一來源，或開視窗才開始收集 | 圍令「執行紀錄須按需開啟且保留同輪內容」「計算狀態與重要問題須直接可見」；1.1–1.3 |
| D3 明細收合 | 原 formatter 增加預設相容選項，使用同一候選 | 複製評分公式、依中文字串切斷 formatter 輸出 | 圍令「選中方案須先呈現工程摘要再展開評分拆解」；2.2–2.3 |
| D4 顯示方向獨立 | Application 從既有 row direction 產生內部側別的顯示順序 | 翻轉 Domain row direction、重排 zone units、依 ID／X 單欄取鄰支 | 支撐 delta 三條 Requirements；3.1–3.4 |
| D5 不改採用與其他視窗 | session-only、共用元件預設相容、沿原 registry 與 bridge | 新 schema、改 cache key、重構所有 Solver dialogs | 兩份 delta 的狀態與計算不變契約；4.1–4.4 |

## 背景（Context）

動機及範圍見 [proposal.md](proposal.md)。2026-10-24 的現行程式證據：

- `WalerSolverDialog` 在雙層 LabelFrame 下呼叫 `build_candidate_panel()`，另外建立 `result_text`（height=3）；`_append_message()`、記憶載入、新一輪清除及 `TextRedirector` 都依賴這個常駐 Text。
- worker 的 logger／traceback 經 `TextRedirector` queue 寫入；完成事件／進度經 `SolverDialogThreadBridge`。直接刪除 Text 會破壞現有輸出，必須先完成 D2。
- 長度、可購買料長與請求建立的早期錯誤部分只寫 `_append_message()`，收掉 log 前須明確轉到狀態。
- `_show_candidate()` 用 `_format_plan_summary()` 取得摘要與拆解後，再附接點、尾端塊及 errors。共用 formatter 已擁有既有相容顯示邏輯，不能在 Dialog 再建立一套計分。
- `SingleSupportInputBuilder` 依 `zone.units` 位置建立兩個 `neighbors`，`check_single_support_candidate()` 依 `neighbor.relation` 選擇 evaluator 的 first／second。直接交換字串會碰到計算資料。
- 工作區 Y1A 保存案例的分區仍留白，不代表使用者目前執行中的勾選。已核算其十五支幾何：共同軸 `(0, 1)`、橫向軸 `(-1, 0)`、原順序 S15…S1；S1／S2 中點為 `(341788, -714196)`／`(351288, -714196)`。測試應在記憶體明確分區與勾選，不修改案例檔。

## 設計目標與界線（Goals / Non-Goals）

目標是取消圍令常駐冗餘區、保持所有重要問題可見，並讓單支支撐由左到右閱讀。顯示轉換不更改工程鄰接 owner、不增加 Domain 規則。全域 traversal、配對證據、搜尋與採用基準不在本次可修改範圍。

## Decisions

### D1：主視窗只保留一個明細捲動區

`waler_solver_dialog.py` 直接使用普通 Frame／Label 排列構件資訊、輸入條件入口及狀態，不建立兩層摘要 LabelFrame。狀態旁放「查看執行紀錄」。主體繼續使用既有五列候選、單一圖塊、明細及三個主要按鈕，配置剩餘高度給方案明細，不分配空間給 log。

`candidate_panel.py` 優先維持既有行為；若需要安插評分收合控制，只增加可選參數／插槽且預設維持單支支撐現況，不重寫所有共用元件。視窗 resize 時依可用寬度更新狀態換行，正常完成文字以一至兩行為目標，重要問題不可硬截兩行。沿現有 responsive dialog 最小尺寸，不為本功能提高最小尺寸。

拒絕分頁方案：使用者已選 B，希望直接比較候選；紀錄屬次要讀取，不占主明細頁。

實作邊界驗收發現最小尺寸展開輸入條件會擠掉方案明細，因此輸入條件保留原顯示／收合入口，展開內容放在可垂直捲動的有限高度區；高度最多為目前視窗的五分之一。此選擇只處理版面，全部設定與條件仍可捲動查看，不提高原視窗最小尺寸。

### D2：先解除紀錄與 Text 的綁定，再移除常駐區

在圍令 Dialog 內維持 session log buffer 與可選的附屬檢視 reference。所有同步訊息統一走 append 方法；worker logger／traceback 透過既有 `_post_ui()` 排入主執行緒後追加。使用既有 bridge 即可，不建立跨配置視窗的通用紀錄系統，也不更動其他 dialogs 使用的 `TextRedirector`。

主執行緒追加順序：保存文字到 buffer，若附屬檢視存在再投影同一段；未開啟或已關閉時仍保存。附屬 Text 不擁有另一份可修改資料。新計算與記憶載入沿原 reset 時點清空 buffer／已開啟檢視，避免混輪；記憶載入寫來源說明及既有診斷，不製造 worker log。重複開啟只 focus 一個子視窗；關閉再開由 buffer 完整重繪。

附屬檢視為主視窗所屬的唯讀 Toplevel，不新增獨占 grab 或阻塞 wait，沿父視窗既有 modal 範圍；關閉只釋放檢視 reference。主視窗正常關閉由原 `_on_close()` 釋放 snapshot／bridge，並銷毀子視窗與 buffer。running 時主視窗仍禁止關閉，子視窗可關閉。新訊息只在原已位於底部時自動捲動。

將全部 `_append_message()` 呼叫與 worker start／finish／記憶載入路徑列為落點盤點，早期錯誤同時更新 `summary_var`。正常進度仍經目前 execution validity gate；失效後的 log 可保留歷史，但不可覆寫失效狀態或恢復套用。既有 lease、registry、cancellation、memory cache 的生命週期不變；callback 在主視窗關閉後由原 bridge 丟棄。

拒絕把原 Text 隱藏保留：會讓不可見 widget 成為唯一紀錄 owner，仍保留其輪詢與生命週期耦合。也拒絕直接導向附屬 Text：未開啟就會遺失內容。

### D3：摘要與拆解由同一 formatter 控制輸出

在 `presentation/result_formatters.py` 的 `format_waler_score_breakdown()` 增加可選的拆解輸出參數，預設保留現有完整輸出，其他 Main／匯出相關呼叫無需更動。圍令視窗以自己的 session bool 決定是否包含評分詳細區；需求長度、總鋼材長、尾端塊、現場餘量與範圍、總分等既有摘要繼續由同一 formatter 產生，Dialog 再附實際材料順序、接點、尾端塊及 errors。

只改輸出組合，不新增 score 算式、不修既有 formatter 的歷史相容推導邏輯。若原可用資料不足，沿既有無法計算／無資料語意；不新增零值替代或重新求解。收合時工程問題仍完整顯示，不能跟評分算式一起收掉。

首次開啟預設收合，同一視窗切換候選保留使用者 bool；`_show_candidate()` 每次從目前 selection 取得單一 item 更新圖塊、摘要及拆解，避免保留不同候選的文字。控制本身不呼叫 optimizer／callback。

### D4：Application 提供顯示順序，內部 relation 維持原值

在 `SingleSupportInput` 增加 runtime-only 的 `neighbor_display_order`（名稱可依現有慣例調整）：內容是兩個既有內部 relation key，依畫面前側、後側順序排列。Builder 從現有 `zone.adjacency_contract.row_direction` 取得向量，使用 Domain 既有 `NUMERIC_EPSILON` 判斷正向：

- `r.x > ε`，或 `|r.x| <= ε` 且 `r.y > 0`：顯示順序為原內部前側、原內部後側。
- 其他情形：顯示順序為原內部後側、原內部前側。

數學上只是選擇 `r` 或 `-r` 的閱讀表示，不重新求共同方向、不重排工程 units、不逐個依 X 比較。向量來自已驗證的完整 geometry contract，沒有有效向量時沿既有 build failure，不猜方向。

原 `neighbors` tuple、`FixedSupportNeighbor.relation`、`SingleSupportNeighborCheck.relation` 與所有 baseline 內容保持不變；`optimize_single_support.py`、pair evaluator 不讀顯示順序，first／second identities 因而保持原樣。新增欄位有相容預設，Builder 每次明確填入；不得將它放入保存、cache key 或當成採用真相。工程 baseline 已涵蓋決定方向的幾何，採用仍依原重建結果比較，不另外維護顯示 freshness。

`SingleSupportSolverDialog` 用同一個小型呈現 helper，依 `neighbor_display_order` 讀取原 relation 對應的 neighbor／check，依序配上畫面「前側／後側」標題。上方 scope 與每個候選的 checks 都用此 helper，不能一處交換字串、另一處仍讀原 relation。原比較證據的支撐 ID／材料位置／first／second 不重排。

Y1A 的 `r=(-1,0)` 會得到「原內部後側 → 畫面前側；原內部前側 → 畫面後側」。S1 前側為無、後側為 S2；S2 在相應勾選條件下前側 S1、後側 S3。水平支撐原 `r=(0,1)` 維持下到上；斜向只翻轉整個橫向向量，保留縱向錯開的工程關係。

拒絕翻轉 Domain row direction：雖可保留 unordered pair set，卻會改全區遍歷與 pair evidence 表示，可能擴大至搜尋 tie-break、診斷與舊測試。拒絕直接改 relation：現行 evaluator 用它判斷 first／second，不是純文案欄位。拒絕 UI 自算幾何：工程 context 由 Application 提供，UI 只呈現映射。

### D5：沿用既有狀態與交易邊界

| 資料／狀態 | 唯一來源 | 本次處理 |
| --- | --- | --- |
| 圍令候選與選中案 | `current_results` 與 Treeview selection | 收合／紀錄只讀，不複製可編輯方案 |
| 計算進度／診斷 | optimizer 回傳與 execution gate | 格式化狀態與紀錄，不另判工程無解 |
| 本輪 log | 圍令 Dialog buffer | 子視窗只是唯讀投影 |
| 工程方向／鄰接 | `SupportAdjacencyContract` | 讀取向量，原內容不變 |
| 局部固定鄰支與證據 | 原 request.neighbors／candidate.checks | 顯示映射不寫回 |
| 正式成果與選用 | `ProjectResultModel` | 仍只由明確 Apply 的原交易寫入 |
| running／stale／closed | 原 registry／thread bridge | 不由 log 視窗或文字反推 |

## Architecture Alignment

本 change 沿用既有 Architecture，不新增 layer 或依賴方向。Application 已負責提供單支 session context，新增顯示方向 metadata 合於該責任；Presentation 用於顯示，不推導鄰接／重新驗證工程規則。Domain 與 Algorithms 不依賴 UI，Infrastructure 不受影響。

依賴維持 `Presentation → Application → Domain／Algorithms`。共用 formatter 既有少數 Algorithms 常數依賴不擴大成新工程規則；本次不整理該既有例外。長期文件只在實作驗證後補充 Workflow 的顯示行為，無新的 Domain／Solver truth。

## 驗證策略

- 圍令：既有 `test_result_history_ui.py` 的真實 Tk 候選／套用及小尺寸案例；新增紀錄延後開啟、關閉再開、即時累積、捲動、記憶載入、錯誤／失效與父視窗釋放案例。formatter 測試驗證預設完整輸出維持、收合仍保留全部工程問題。
- 支撐：`test_single_support_input.py` 驗證原 neighbors／baseline 不變但顯示映射正確；`test_single_support_dialog.py` 驗證 header／checks 同側及兩候選切換。使用固定候選池在 `test_optimize_single_support.py` 比較完整 evidence、score、counts，不只比 unordered pair set。
- Y1A：使用正式 DXF 的既有匯入測試入口與 `test_initial_single_support_y1a.py`，在記憶體明確指定同區及成果勾選。輕量 deterministic fixture 使用已核對的 S1–S3 座標；真實素材再檢查十五支原順序與 S1／S2 顯示，fixture 欠缺時明確 skip，不宣稱實測成功。
- 幾何邊界：水平、垂直、兩種斜向、`r.x` 在 ±ε 及兩側、全組端點反轉、row reorder、shared、未勾與零 Jack；原幾何非法仍拒絕。
- 最後跑 operation gate、close policy、adoption、adjacency geometry／Phase2、solver input、application boundary 與相關 Solver regression；完整 suite 若有既有失敗分別記錄，不降低 assertion。

## 風險與取捨（Risks / Trade-offs）

- 只移除 Text 會切斷 logger → 先完成 buffer／bridge 落點與 focused tests，再改 layout。
- 新舊前後側字串混用會交換 evaluator 入參 → 保留原 relation；只有 Presentation 讀取明確的顯示順序，回歸比較有序配對 identities。
- 非正交圖面「左到右」仍須沿原橫向軸理解 → proposal／spec 明定世界座標及斜向邊界，不採 X 單欄排序。
- 長錯誤或高 DPI 仍需較多空間 → 狀態可換行、明細伸縮，最小尺寸與 Windows 縮放做視覺驗收，不硬截訊息。
- 子視窗重複 grab／after 存活造成卡住 → 不開獨立 grab／poller，沿父 bridge 更新，close/reopen 與父 destroy 測試。
- 既有工作區正被其他功能修改 → 實作前重讀當時相關檔案，只改本 change 所列區域；若契約已有變化先修訂規劃，不覆蓋他人工作。

## 相容與遷移（Migration Plan）

不遷移資料、不改 schema／cache key、不修改既有案例及 DXF。新顯示每次建立 session 時由當前幾何產生；舊成果按原 loader 讀取。共用 formatter 新選項與候選面板可選插槽預設維持舊呼叫。回退只需回退本次 UI／session 顯示程式，不還原 Project 或 cache。

## 證據入口

- `bracing_optimizer/presentation/dialogs/waler_solver_dialog.py`：建窗、早期錯誤、worker logger、記憶、`_show_candidate()`。
- `bracing_optimizer/presentation/dialogs/solver_dialog_base.py`：queue bridge 與舊 TextRedirector；只重用 bridge，不順便重構其他 caller。
- `bracing_optimizer/presentation/result_formatters.py`：既有完整評分顯示與無法計算路徑。
- `bracing_optimizer/application/single_support_input.py`、`optimize_single_support.py`：固定鄰支、baseline 與 relation 影響 evaluator 入參。
- `bracing_optimizer/domain/support_adjacency.py`：原 row direction 與零值容差；本次不修改。
- `docs/ARCHITECTURE.md`「單支支撐重算的責任分工」、`docs/DOMAIN.md` 分區幾何／局部鄰接、`docs/SOLVER.md` Phase2／single-member sections、`docs/WORKFLOW.md`「單支支撐重算」。
