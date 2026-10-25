# 工程資訊整筆套用

## 閱讀導航

| 優先級 | 要回答的問題 | 文件／段落 |
| --- | --- | --- |
| P0 現在必讀 | 改完如何操作？ | 本文件「快速摘要」「現況與目標」「主要流程」 |
| P1 實作前閱讀 | 草稿、驗證與提交如何分工？ | [design.md](design.md) D1～D5；[整筆編輯規格](specs/engineering-member-draft-editing/spec.md) 全部 Requirements；[tasks.md](tasks.md)「實作前閱讀」 |
| P2 需要時再讀 | 哪些舊行為必須同步修正？ | 本 change 的工程影響、驗證、斷點、Jack、主選單與未儲存導航 delta；主規格對應同名 Requirement |

可先跳過 Solver 搜尋／評分、DXF Review、匯出及方向對調／群組工具；欄位顏色另見 [highlight-engineering-input-errors](../highlight-engineering-input-errors/proposal.md)。草稿指畫面中尚未正式套用的輸入；「套用」更新目前專案，「儲存專案」才寫入檔案。

## 快速摘要

- 支撐、圍令、斜撐目前逐欄立即提交；交換兩端圍令會卡在中間的同端檢查，其他多欄修改可能重複影響成果。
- 改為同一筆構件的完整草稿，按「套用」才驗證並一次提交；「取消修改」恢復原正式資料。
- 一般欄位、中心高程、Jack 數量／目標及三組斷點納入同一提交。移除獨立「套用斷點」；Jack 設定子視窗只帶回父草稿。
- 切換構件、儲存、驗證及計算等操作遇到未套用草稿時，提供套用／放棄／留在編輯，不再失焦暗中提交。
- 不新增方向對調、群組修改、自動修正或工程限制；顏色提示由另一 change 處理。

雙路仍可逐筆修改：先解除其中一支或先改其 Jack 設定，允許暫時不一致；全案驗證／計算負責指出尚未完成的群組問題，不阻止繼續編輯另一支。

## 現況與目標

| 情境 | 現況 | 目標 |
| --- | --- | --- |
| S5 修改 From／To 及座標 | 每欄先與舊資料驗證並提交，交換途中可能被拒絕 | 全部改完後按套用，按最終完整草稿檢查 |
| 修改座標及必要斷點 | 座標即存、斷點另按「套用斷點」 | 同一套用一次處理，以新座標驗證新斷點 |
| 修改 Jack 或高程 | 各有提交時機 | 都先更新本構件草稿，整筆套用才改正式資料 |
| 一次修改影響既有成果 | 可能分多次確認／清除 | 依最後完整輸入彙整影響；確認期間有相關新變動仍重確認 |
| 雙路逐筆解除或修改 Jack | 現行單筆交易允許暫時不一致，之後全案檢查拒絕計算 | 整筆套用保留此界線；不新增 partner 一致性 gate，也不自動修改另一支 |
| 工程表格 inline 編輯 | 編輯結束後可能立即提交 | 輸入帶回草稿，該列顯示可見的「未套用」標記；不依賴錯誤顏色 |

## 主要流程

1. 選取一筆構件，載入正式資料建立草稿。
2. 修改所需欄位；Enter、Tab、選單選取與失焦不提交正式資料。
3. 按「套用」，解析完整輸入並檢查既有編輯層規則；錯誤保留整份草稿，先以文字指出問題。
4. 根據完整新資料建立成果影響；需要時確認，接受後原子提交。
5. 成功刷新表格、詳情及正式預覽；取消修改則放棄草稿。離開時處理未套用草稿。

## 不變事項

既有工程數值、Solver gates、搜尋／評分、成果局部清除與 cache 政策不變。編輯套用不等於通過全案求解驗證；既有可保存的未完成資料仍可保存。草稿不進檔案、不改正式預覽／成果／dirty，不新增 schema migration。

## Why

使用者需要一次完成相互關聯的工程欄位修改，而非承受逐欄中間狀態的限制。以單一構件作為提交單位，同時消除一般欄位與斷點／Jack／高程不同提交時機造成的落差。

## What Changes

### In Scope

- **BREAKING（操作契約）**：Main 三類工程資料由逐欄立即提交改為整筆套用；表格欄位編輯也進同一構件草稿，不能繞過。
- 統一詳情套用／取消修改、待套用狀態及離開守衛；整合斷點與 Jack 子視窗。
- 完整草稿編輯驗證、同一 baseline／stale 檢查，以及既有 Application 交易的一次採用。
- 保留雙路逐筆解除／修改的編輯容許；原雙路相關成果沿修改前後的 shared closure 納入影響，不替另一支修改工程欄位。明確改 ID 則沿既有身份與引用同步政策，同次更新 Strut／Brace 的 FromWaler／ToWaler 等已確認引用，不屬禁止的隱含修改。
- 表格本列可見的未套用標記，及草稿守衛 Enter 預設「套用後繼續」、Esc「留在編輯」。
- 針對 S5 手動交換兩端、跨欄失敗、取消、no-op、外部更新與各操作入口增加驗證任務。

### Out of Scope

- 方向對調按鈕、自動鏡射 station／side、群組／跨列批次修改、ID 對調工具、Undo／Redo。
- 欄位錯誤顏色與結構化錯誤定位（另案）；DXF Review、CAD 事件自身流程、材料／庫存編輯與成果 Editor 改版。
- 修改 Domain Rule、放寬合法性、重構 Solver、改檔案格式或把求解準備條件升級為套用 gate。

## Capabilities

### New Capabilities

- `engineering-member-draft-editing`：Main 單筆構件草稿、明確整筆套用及離開處理。

### Modified Capabilities

- `engineering-input-change-impact`：完整構件（含高程、Jack、斷點）作為一次影響確認與提交單位。
- `main-project-validation`：驗證／求解前先處理整筆草稿，取代自動完成一般欄位。
- `support-required-joints`：保留固定三槽，移除獨立提交並納入整筆套用。
- `support-jack-configuration`：摘要區分草稿／正式值，設定子視窗只帶回草稿、不提交 Project。
- `main-window-project-controls`：Save／Save As 的選單與快捷鍵共用整筆草稿處理，工程inline不再自動逐欄提交。
- `unsaved-changes-navigation-guard`：clean Project的直接導航只在未套用工程草稿已處理後成立，保留既有dirty守衛。

## Impact

- 主要程式：`main.py` 的 detail、inline、Jack／斷點／高程及 save／validate／solver／navigation 入口；`application/engineering_input_editing.py`、`project_data.py` 與必要的共用草稿驗證元件。
- 既有測試：`test_main_project_editing.py`、`test_engineering_edit_gui.py`、`test_support_jack_settings_gui.py`、`test_main_project_validation.py`、`test_project_navigation_guard.py`、工程交易與 boundary tests。
- 沿用 Architecture 分層；Workflow truth 會改變，實作驗證後再更新 `docs/WORKFLOW.md` 與必要的 state ownership 說明。Domain／Solver truth 不變。
- 依賴順序：先完成本案，再完成錯誤提示案。既有 `validate-support-jack-side-targets` 的規則與已實作成果保留；它的「讀取已套用值」仍成立，但本案明確取代舊收尾方式。
- **前置唯讀確認（2026-10-20）**：`polish-support-jack-settings`（14/14）、`scope-engineering-result-invalidation`（34/34）、`enforce-same-elevation-connections`（41/41）均有 apply／archive／sync 證據；`validate-support-jack-side-targets` 已 apply（17/17），但仍在 active changes，未 archive／sync，其六項新增 Requirement 尚未進目前主規格。詳細證據與九項 MODIFIED 標題逐條核對見 design「R1 前置與主規格唯讀確認」。
- **實作與封存順序**：先完成 `validate-support-jack-side-targets` 的主規格同步／驗證，再依該案既有流程 archive（其紀錄有既存 DXF baseline error，需依原驗證政策處理，不能宣稱全綠）；重跑本案 tasks §0 確認四項前置均 apply／archive／sync，未完成即停止本案 production／tests 實作。之後才 apply 本案，完成驗證後同步本案主規格，再另行 archive；錯誤提示案接在整筆套用完成後。本次只記錄順序，不替前置同步或封存。
- **R2 實測範圍**：合法雙路 S2a／S2b 初始皆 `1/[2]` 且有四個有效 local regions；單改 S2a 為 `2/[2,4]`、只改其柱位、只改其必要斷點，現有 local staging、完整工程 staging 及模擬接受確認的 `_commit_engineering_row` 均成功，partner 輸入不變，兩支舊支撐成果納入影響。Jack 不一致由全案驗證與計算入口拒絕，第二支改成相同設定後解除；因此本案不新增「移除既有 partner 檢查」的程式工作，也不移除求解層 gate。記憶體實測與 code path 見 design「R2 雙路單筆修改唯讀確認」。
- 本次只產出 proposal／design／delta specs／tasks，不實作。需求無待決問題；若實作遇到既有 contract 無法支援整筆高程＋欄位提交，回報具體衝突，不改規則遷就。
