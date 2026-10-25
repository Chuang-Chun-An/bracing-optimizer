# highlight-engineering-input-errors 實作核對

## 閱讀導航

- P0 現在必讀：下方「結果」「已接受的視覺驗收限制」。
- P1 實作前閱讀：change 的 proposal／design／六項 delta Requirements 與 tasks；本紀錄不取代它們。
- P2 需要時再讀：下方需求對照、測試命令與同目錄 PNG／visual_review.json。可跳過測試專案建立及原始備份。

## 結果

2026-10-22 完成程式與規劃核對。沿原驗證結果增加位置，不新增工程規則、提交 gate 或 Project 欄位。四個已完成 change 的整筆交易、雙路逐筆修改、操作 scope 與 no-op 政策保持。完成後保留 active change，不自動 sync／archive 或 commit。

## 需求與決策對照

| Requirement | 實作證據 | 驗證證據 |
| --- | --- | --- |
| E1 欄位／區塊定位 | InputIssueLocation；草稿 issues；原 validator 失敗點附位置；原 RequiredJoints／Jack ValueError 的相容子類附槽位 | test_engineering_input_locations 的數字、零長、位置範圍、兩端及原槽號；GUI 三種構件、unknown fallback、其他列 |
| E2 分級與文字 | InputProblem 保留原 issue 與 scoped operations／member_ids／zoning；紅色與琥珀色、可捲動問題區、原生主題色條 | GUI 同欄多原因／error 優先、readonly 保持、目標提示不標 Zoning；原操作可執行矩陣不變 |
| E3 草稿／正式資料 | 草稿由原 parser 取得；正式由 check_project 取得，投影不授權計算；不同草稿事實顯示尚待正式檢查 | GUI 草稿 abc、正式關聯 pending／取消恢復、雙路既有逐筆套用回歸、千斤頂只回母草稿 |
| E4 關聯位置 | From／To 雙欄、指定端 XY、高程引用兩端、partner 兩列、方向 conflict 原 slot／side／Jack 目標 | 原槽 3 不壓縮、兩端關聯、多列 partner；Jack 子視窗繼承正式問題並保留影響範圍 |
| E5 標記生命週期 | 資料快照與 active draft 身份／version；完成事件合併重檢、外部更新重取正式報告、只清自有 tags | 修一欄留其他問題、晚到 idle、改名／刪列重用、其他構件問題保留、隱藏目標清錯、開啟子表單時外部變動撤標 |
| E6 唯讀／相容 | 原 errors/message/valid/order 保留；locations 不影響舊 issue equality；投影資料不進 persistence | 狀態 snapshot 深度相等、舊非法值不成未套用、no-op／取消；基本／準備 gates、Domain 及邊界回歸 |

D1：公開報告原五欄相容，草稿 errors 仍為 plain str tuple；不解析中文推導位置。D2：欄位 registry 與主題色條；窄版 Jack 摘要改上下排列。D3：不同資料版本不共用投影，草稿不執行全案 gate。D4：文字可捲動、保留 readonly／disabled；實際影像已逐張檢視。

## 測試與命令

本機測試程序使用下列環境變數；僅套用於程序，沒有修改系統設定。sandbox 內的 init.tcl 失敗不當作 GUI 通過；真 Tk 測試在已確認可用的本機執行環境完成。

```powershell
$env:TCL_LIBRARY = 'C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tcl8.6'
$env:TK_LIBRARY = 'C:/Users/ChunAn/AppData/Local/Programs/Python/Python312/tcl/tk8.6'
```

- 原／新相容性：對修改前備份的 ProjectDataValidator／parse_engineering_draft 與新版本比較8組輸入；public severity/table/row/message/field、valid、順序、草稿 row/elevation/errors 均一致，正式資料不變。
- 定位單元測試8項通過；先前最接近的既有回歸105項通過、1項 GUI 在sandbox跳過，後續對應真 Tk suite 已在本機實際執行。
- 主回歸150項全部通過，含真 Tk，無skip：

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_engineering_input_locations tests.test_engineering_input_problems_gui tests.test_project_validation_rules tests.test_main_project_validation tests.test_validation_levels tests.test_validation_levels_gui tests.test_validation_operation_entries tests.test_engineering_member_draft tests.test_engineering_member_draft_gui tests.test_engineering_member_draft_navigation tests.test_engineering_member_draft_transactions tests.test_engineering_edit_gui tests.test_support_jack_settings_gui tests.test_application_domain_boundaries tests.test_presentation_module_boundaries
```

- 追加136項中135項通過；發現一項 Jack 子視窗沒有保留 readiness 的分類，修正後該項與方向／子設定測試2項重跑通過。包含以下 suites；Domain／Solver 原基線及高程 gates 沒有未解決失敗：

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_engineering_input_problems_gui tests.test_support_jack_settings_gui tests.test_support_jack_configuration tests.test_support_required_joints tests.test_project_solver_readiness tests.test_project_elevation_connections -v
```

- 放大字體後改善窄版摘要，針對 narrow detail、long identity／errors、readiness scope 三項 GUI 測試重跑通過；重新產生全部8張視覺證據。
- 最後針對「正常完成子設定不冒充 stale」、外部變更、canonical no-op 三項 GUI 測試通過。新加測試總計25項（8項 Application、17項真 Tk），上述相關 suites 及新增案例均已執行，沒有未解決失敗。
- compileall、針對本案檔案的 git diff --check、OpenSpec strict validation 均通過。沒有用刪除／忽略 assertions 讓測試通過。

## 已接受的視覺驗收限制

使用者已明確選擇：「接受比例截圖驗收，記錄原生 DPI 限制」。Windows 只有一個1920×1080、120 DPI（125%）螢幕；未切換全域縮放，未驗收原生100%／150%或跨螢幕 DPI。本次接受 `vista` 原生主題、Tk scaling=96/72及144/72的實際視窗繪製內容；這是已確認的驗收例外，不聲稱等同原生 DPI 切換。

`visual_review.py` 使用記憶體 fixture 與該測試視窗的 PrintWindow 繪製內容。檢視紅色 Entry／readonly Combobox、琥珀色 Jack 摘要與設定入口、原槽位、正常 disabled side、長中文與多原因可捲動閱讀、套用／取消可達、修正後零殘留標記。未修改 Y05／Y29 專案或使用者資料。

- [100% 草稿上半部](draft-100-top.png)、[100% 草稿下半部](draft-100-bottom.png)
- [150% 草稿上半部](draft-150-top.png)、[150% 草稿下半部](draft-150-bottom.png)
- [100% 準備／警告](warning-100.png)、[150% 準備／警告](warning-150.png)
- [100% Jack 子表單](jack-100.png)、[150% Jack 子表單](jack-150.png)
- [執行環境與恢復結果](visual_review.json)

## Scope review

Application 提供可選位置與唯讀問題投影；Presentation 負責顏色、文字與快照失效；Domain 僅補原錯誤的結構化位置，不改限制。未修改 Solver 搜尋／scoring／候選數／Beam Width／Seed、資料格式、歷史成果或全域主題；未增加自動修正、群組操作、方向對調、DXF Review 標色或匯出功能。docs/WORKFLOW.md 僅補實際已完成的問題呈現流程。工作區原有修改保持，未執行 Git state-changing 操作。
