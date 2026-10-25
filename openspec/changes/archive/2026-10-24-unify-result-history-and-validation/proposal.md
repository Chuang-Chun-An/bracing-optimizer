# 統一成果歷史、結果驗證與雙頁籤

## 閱讀導航

| 分級 | 要回答的問題 | 文件／段落 |
|---|---|---|
| P0 現在必讀 1 | 改完後怎麼操作？ | 本頁「快速摘要」「現況與目標」「主要流程」 |
| P0 現在必讀 2 | 哪些決定已確認？ | 本頁「不變事項」「In Scope／Out of Scope」 |
| P0 現在必讀 3 | 如何接續其他工作？ | 本頁「相依與既有規格取代」 |
| P1 實作前閱讀 | 如何保存、選用與驗證？ | [design.md](design.md) D1～D5；[歷史與選用](specs/result-history-selection/spec.md)、[結果驗證](specs/result-validation/spec.md)、[圍令候選](specs/single-waler-candidate-selection/spec.md) |
| P2 需要時再讀 | 如何處理舊檔、人工編輯與匯出？ | design D6～D9；對應 schema、editor、Excel／DXF deltas；[tasks.md](tasks.md) 的實作前閱讀表 |

可先跳過 DXF 辨識演算法、GA／Beam Search 內部、評分公式及無關的工程輸入 UI。名詞：「方案」是保存的一份構件材料排列；「批次」是一次成功加入成果的計算紀錄；「勾選組合」是目前各構件選用的方案；「驗證」只檢查既有排列，不重新搜尋。

## 快速摘要

- 單支圍令沿用單支支撐的選法：最多五列候選、點列更新下方圖塊與明細、按「套用選中方案」才加入一個；未套用不改正式成果。
- 每次成功加入的單支／分區／全域方案累積保存並直接勾選，取消同構件舊方案勾選；人工修改直接覆寫該方案，不增加歷史。
- 結果頁分「構件總覽」「計算紀錄」。前者列全部構件及方案，後者追蹤每次計算與整批選用；兩頁讀同一份正式成果。
- 輸入改變保留成果並提示待驗證；新成果加入後及按「結果驗證」時，檢查全部已存方案與目前勾選組合。改勾選只提示，不自動驗證。缺少 B 不跨越比較 A、C。
- 只呈現目前合法性與原因；待驗證、未通過及未完成都可匯出並附狀態。真正刪除構件才刪除其全部歷史，不因計算順序或工程欄位修改刪除。

## 現況與目標

| 面向 | Before：已觀察現況 | After：本次目標 |
|---|---|---|
| 單支圍令 | 文字列出 Top 5 後全部自動加入、預設隱藏 | 與單支支撐一致的候選表／圖塊／明細／明確套用，只加入所選一案並勾選 |
| 多次計算 | 支撐同區、圍令 single series／global 有不同覆蓋政策 | 成功採用就新增方案及批次，原方案留下，可逐支或整批選回 |
| 工程修改 | 比較前後相依條件，清除部分布局、保留其他布局 | 統一保留排列及勾選，工程輸入實質修改後整份驗證標待更新 |
| 合法性 | 分散在 saved verdict、容器檢核與不同入口 | 統一檢查目前輸入下各方案及目前勾選組合，只顯示當前狀態與原因 |
| 結果清單 | 有成果者依圍令／支撐容器分組 | 全部構件含未完成者，另有可追蹤的計算紀錄頁 |
| 人工／刪除 | 人工已有 confirm-to-commit；刪除涉及舊清除流程 | 人工確認覆寫原方案；刪除構件原子刪掉其所有方案及批次引用 |

## 主要流程

1. 單支計算先挑選最多五個候選中的一個；分區支撐／全域圍令沿用成功自動加入，不額外增加 Apply。
2. 每次加入都新增計算批次及實際採用構件方案，自動勾選新案；其他構件不變。隨後自動執行統一結果驗證。
3. 在「構件總覽」看全部構件、保存方案數、勾選來源及狀態，選取後看歷史、圖塊與原因；在「計算紀錄」查看批次、現用數或選用該批。
4. 逐支／整批改勾選，只把組合狀態標為待驗證並顯示常駐提示。修改工程輸入則把各方案及組合驗證標為待驗證，不自動執行。
5. 按「結果驗證」，依當前輸入重新檢查全部保存方案及已勾選組合；B 無勾選方案時列未完成，不連接 A、C，也不自動補案或改勾選。
6. 可匯出目前勾選成果與當前狀態／原因；人工確認直接覆寫；刪除構件同步刪除其全部歷史。

## 不變事項

工程硬限制維持：相鄰實體 Jack 投影間距 `>= 500 mm`（499.9 失敗、500 通過）、同區方向／排序與雙路契約、接點／料長／Shim／高程規則皆不放寬。TargetJackRegions 等搜尋偏好不得升級成工程硬限制。驗證不代表重新最佳化，不改評分、候選數、Beam Width、Seed 或搜尋階段，不自動更換材料排列／調整塊。既有原子提交、取消、stale completion、CAD ACK、projection guard 及檔案失敗保護保持。

## Why

多個計算入口會重疊涵蓋同一構件，目前覆蓋及清除規則使使用者難以追蹤方案，也無法直接確認混合勾選後的組合。以保存歷史和統一當前驗證取代逐欄清除，可讓操作順序不再決定成果是否被保留或被誤判為整區合法。

## What Changes

### In Scope

- 上述候選介面、雙頁籤、逐構件方案／批次／唯一勾選、人工覆寫、刪除與改名引用一致性。
- **BREAKING（成果政策）**：以保留方案＋待驗證取代工程／材料／高程／分區等輸入修改後的布局清除及破壞性覆蓋；適用所有可開啟專案，不依設計分區 v1 與否維持兩套清除規則。
- 統一驗證的觸發、完整性、目前輸入與選用版本檢查、目前狀態／全部原因、無法評估與不合法的區分。
- Excel、DXF、圖片及主／獨立預覽共用狀態，允許可解析的待驗證／不合法／不完整成果輸出；結構損壞與不可定位仍失敗。
- 成果格式及舊相容專案的載入適配、保存往返、批次引用與驗證 freshness。必要格式版本見 design D7，舊檔不重跑搜尋、不猜造已遺失計算歷史。

### Out of Scope

- 新的全專案支撐搜尋入口、跨 Zoning 的 Jack 比較、全域共享庫存扣用、搜尋／評分及工程規則改動。
- 自動修復／重排、不合法自動取消勾選、人工修改另存版本、儲存或展示歷次合法性判定、工程輸入歷史回復。
- DXF recognition／Review 重設計、分區與型式管理本身、Web Demo、無關重構及主規格提前同步。

## Capabilities

### New Capabilities

- `single-waler-candidate-selection`：沿用單支支撐候選互動、圖塊及明確選一案套用。
- `result-history-selection`：逐構件歷史、批次、雙頁籤、唯一勾選、自動選用與人工覆寫。
- `result-validation`：目前各方案／勾選組合兩層驗證、觸發與 freshness、狀態及缺失語意。
- `support-design-zone-settings`：目前主規格尚無此 capability；補入已實作設定流程的成果政策取代契約，保留原設定 UI／resolver／匯入責任，不重做設定管理。

### Modified Capabilities

- `engineering-input-change-impact`：保留並標待驗證，取代相依清除；刪除才移除歷史，改名轉移。
- `partial-result-lifecycle`：目前單支與組合狀態、缺失、runtime 作廢與時間語意。
- `global-waler-result-adoption`：自動加入新批次並勾選、保留舊案，取代覆蓋與 RC 歷史清除。
- `rc-waler-optimization-exclusion`：保留 RC 變更前的歷史但不送入搜尋，當前配置資格由驗證回報。
- `single-support-reoptimization`：採用追加歷史且直接勾選，取消依舊容器覆寫的保存限制。
- `support-editor-result-mutation`、`waler-editor-result-mutation`：確認覆寫同一 plan identity，不新增版本，組合待驗證。
- `project-schema-compatibility`：保存歷史、批次、選用及當前驗證；工程 context 過時不當作結構損壞；讀取 schema 4 的 `retained_design_source` v1 並依 `set_id` 合併為既有成果批次，schema 5 不再寫該欄位。
- `member-elevation-connections`：高程修改保留方案並標待驗證；允許專用結果驗證回報可評估範圍，不放寬搜尋／人工編輯的全案 gate。
- `excel-result-export`、`dxf-result-export`：輸出當前狀態與原因，不因缺少新驗證而沿用舊綠燈或阻擋可解析成果。

## Impact

主要影響 `ProjectResultModel`、`plan_editing.py`、`single_support_adoption.py`、`engineering_input_editing.py`／`engineering_result_changes.py`、`ProjectService`、`support_result_contract.py`、保存及輸出 adapter，以及 Main Results Tree／勾選／採用與三類 Solver Dialog。Application 新增成果驗證協調，共用既有 Domain／Algorithms evaluator；Presentation 不複製工程規則。Project schema 升為 5 以避免舊程式忽略新歷史，仍可載入結構相容舊檔；詳 design D7。

沿用既有 layer 方向，改變 Workflow／成果 persistence truth，不改 Domain 硬限制及 Solver 搜尋政策。實作驗證後才更新 README、ARCHITECTURE、WORKFLOW、SOLVER 的受影響段落。

## 相依與既有規格取代

- `fix-waler-forbidden-point-consistency` 已完成 15/15；本次保留其有限小數禁接點、300 mm 距離一致性及版本化 provenance，不重新整數化。
- 首次單支支撐已存在於目前 source／主規格，不再依過去 active change 狀態假設它尚未實作。
- **已實作基線**：`add-support-design-zones-and-forms` 已實作，唯讀查核時 tasks 為 44/44；它仍在 active changes，未找到 archive，也尚未把新增條款同步到主規格。不能把「已實作」誤寫成「已 archive／sync」；逐條來源及主規格狀態列於 design D8 的 R1 表。本次不修改或代為封存／同步該 change。
- **明確取代成果政策**：取代已實作的換料同步後立即重驗材料 issues、分區改派拆分成果容器、以 `retained_design_source` v1 維持拆分容器／shared 關聯，以及 legacy 換料清除分流。全部方案與勾選保留、工程條件改變只標 pending；料長及雙 Jack Steel 分離問題由統一結果驗證回報，改派分區不搬動／拆分方案資料。
- **保持設定功能**：原設定清冊與 `support_design_settings` v1、Review／Main 入口、左右清單、寬度比較、`resolve_design`／材料 resolver、正式匯入的附加／取代交接及 Project／Review state 隔離不變。只把它們既有交易的成果 effects 改接本次統一 API，不把 UI 模式的 v1／legacy 分流取消。
- **既有保存資料**：schema 4 若含 `support_design_settings` v1／`retained_design_source` v1 必須可按原結構載入；同一 `set_id` 的拆分容器轉成同一既有成果批次中的逐構件方案，不同 set 不混合。schema 5 原樣保留設定區塊但不再寫 `retained_design_source`。目前已找到會產生此類 payload 的 Python 測試 fixture，須用於舊檔適配回歸，不能假設尚無此類資料。
- **Delta 操作依實際基線**：已在主規格的三條衝突 Requirement 用 MODIFIED；其餘八條只在已實作 change 的 delta，尚未成為主規格條款，故在本 change 用 ADDED 宣告取代後契約並附 Reason／Migration，不對不存在的主規格使用虛假的 MODIFIED／REMOVED。這是文件基線差異，不是把實作取代留給將來決定。
- 原 `engineering-input-change-impact` 的相依清除、Global RC cleanup、Single Waler 全五案自動入庫、single-support 同容器替換與 visibility 沿用、schema 4 禁止 context 過時成果的規則，均由本次對應 delta 明確取代；不是宣稱現有工程限制錯誤。

## 已確認決定與重新評估條件

產品決定已在對話確認，無待選 UI 政策。雙頁籤的具體尺寸／色彩是實作選擇，design 提供文字草圖。若無法用既有 evaluator 在不改排列下驗證、舊檔來源不能可靠對應或需要修改硬限制，須回到本 change 說明差異；不得以清除成果或自動修復迴避。
