# 構件與全案檢查分工設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「本構件規則共用但模式分開」、D2「全案報告與操作判定分開」、D3「操作適用範圍」。
- **P1 實作前閱讀**：D4「草稿、未修改與新鮮度」及 Architecture Alignment；兩份 [delta specs](specs/) 與 tasks 第 1～3 組。
- **P2 需要時再讀**：D5「前置、相容性與旁路」、風險與遷移。可先跳過 DXF 辨識、Solver 搜尋與錯誤標色案的 ttk 細節。

## 方案摘要

沿用 Application 驗證邊界，將數字解析後可共用的本構件規則集中；編輯模式保留原可空欄位，全案模式完整重檢。唯讀協調器彙整基本報告及各範圍的準備問題，供驗證按鈕與四個自動計算入口共用。Presentation 顯示文字或選擇操作，不自行解讀工程關係。

```text
Draft --> parse + own-member checks --> existing atomic commit
Project --> basic checks --> readiness by member / zone --> report
Report --> show all findings
Report + operation / target --> allow or block --> existing final preflight
```

本案跨 Application／Presentation，多入口的行為與相容性需要決策，因此建立本 design；不引入新的架構層或依賴套件。

## 決策對照

| 決策 | 原因／取捨 | 對應規格與 tasks |
| --- | --- | --- |
| D1 共用本構件數值規則、模式分開 | 提前同一工程邊界，避免全案必填反向污染草稿 | 構件 spec「套用必須驗證最終完整草稿」；1.1～1.3 |
| D2 報告與可執行判定分開 | 基本合法不等於全部計算就緒 | 全案 spec「基本資料與求解準備分開報告」「驗證資料與計算前必須共用同一檢查報告」；2.1～2.3 |
| D3 準備問題附操作及目標範圍 | 使用者已選 A，不能用支撐缺漏阻擋圍令 | 全案 spec「計算準備問題只阻擋受影響的操作」；2.2、3.1～3.3 |
| D4 未修改不等於驗證成功；新資料重檢 | 避免舊非法資料被誤標草稿與舊報告放行 | 構件 spec「既有資料問題不得冒充未套用修改」及全案新鮮度 scenarios；1.3、3.4～3.5 |
| D5 前置 sync、保留旁路及格式 | 修改既有 capability，不建立第二套主規格；不擴及人工布局 gate | proposal Impact、tasks 0.1～0.2、4.1～4.3 |

## 背景與已查證現況

- `engineering_draft.parse_engineering_draft` 解析本筆全部欄位，但未檢查零長、ColumnPositions／BeamPositions 正負與長度範圍。Jack 與三槽斷點沿 `project_data.stage_support_*`；斷點已用新幾何的 rounded L_nom。
- `ProjectDataValidator.validate` 已檢查零長與 station 範圍，也檢查引用、幾何、高程、雙路、材料／庫存及方向。`elevation_validation.require_valid_project` 是公開 builders 的全案基本 gate，不能為 A 方案改為只驗證選取列。
- `ProjectSolverReadiness.check` 已彙整分區、geometry、target 與料長，但 `ValidationIssue` 目前只帶 severity／table／row／message／field，沒有操作範圍。不要以解析中文訊息新增 scope。
- `main.validate_data` 基本錯誤回傳 False；準備問題顯示 warning 後仍回傳 True。三個入口呼叫它，單支支撐另由 `SingleSupportInputBuilder`／`preflight_single_support` 收尾。這些流程不是四個入口已共用完整操作判定。
- `SupportInputBuilder.build_zone` 內部先全案基本 gate，再做選定分區的幾何／方向／shared 長差／unit 投影／共同 frame。`effective_support_pile_centers` 只合併有效雙路柱位；不要求 raw 柱位或 RequiredJoints 相等。
- `preflight_single_support` 的自動目標／料長／必要斷點算術只作用於目標單元，固定鄰支採既有保存布局。報告不能把鄰支的自動準備條件誤套到本次目標。
- `_member_draft_modified` 現在把 `not parsed.valid` 當成已修改；提前更多本構件檢查後，會使未動過的舊資料觸發守衛，需於同案修正。
- 已以記憶體 fixture 核對零長、柱位超長、無效引用、目標99、缺分區、反向、斷點方向、雙路 Jack 不一致及不同 own 柱位／斷點。前者部分 local 允許、基本層拒絕；目標／缺分區／混向為準備問題；合法不同 own 柱位／斷點不要求相同。本次提案不改 production 或測試檔。

## 目標與非目標

目標是把檢查時機、回傳語意與阻擋範圍收斂到可測的 Application contract。共用規則不等於兩層必須完全互斥；全案仍需要重檢本構件，以涵蓋非 Main 入口。

不建立通用規則引擎、不重整全部 validators、不變更 Solver search 或 persistence，不新增每次按鍵的全案診斷。材料算術可達性、實際布局 legality 及鄰支間距仍留在原 preflight／運算階段；「共用檢查」指本案列出的輸入與準備規則，不保證計算有解。

## 設計決策

### D1 本構件規則共用但模式分開

在 Application 建立小型純函式（可於 `member_input_validation.py`，名稱為 Implementation Choice）接收已解析本筆欄位，回傳本筆可確定問題。`engineering_draft.py` 與 `project_validation.py` 共用座標長度、Column／Beam 正負與範圍的 predicate；原已共用的 Jack／RequiredJoints／高程 Domain helper 繼續使用。不把 `ProjectDataValidator.validate` 直接拿來驗證 staged 全案作為套用 gate。

| 項目 | 編輯模式 | 全案模式 |
| --- | --- | --- |
| 四座標、長度 | 保留原允許的未改空欄；齊全有效則 L>0 | 四座標必要、有效且 L>0 |
| Column／Beam | 格式、p>=0；可知 L>0 時 p<=L | 同規則；缺幾何另回報原錯誤 |
| RequiredJoints | 三槽、正整數、重複、0<r<round(L) | 同一既有 Domain helper；來源安全才做方向 |
| 位置重複 | 保留輸入，不新增 local gate | 維持 warning |
| ID | 既有改名唯一性、引用同步安全 | 所有列空白／重複檢查 |
| 引用／高程關係／材料表／雙路／分區 | 不作套用 gate | 基本關係或準備層按既有分類執行 |

長度無法解析時不使用 baseline 幾何、不假設為零；負 station 本身已可判定。位置 p 的上限比較用現行實數幾何 L；必要斷點用既有 nominal rounding，不改精度或 station 表示。編輯只補部分資料仍可提交，但非 no-op 的本筆已有明確矛盾值需要同筆修正。Rejected：只檢查被改欄位，會在縮短時漏掉未改的柱位／斷點；把所有欄位必填又會封死漸進補完。

### D2 全案報告與操作判定分開

保留 `ProjectValidationReport.valid` 為基本合法性。新增向後相容的 Application 報告封裝（例如 `ProjectCheckReport`），內含基本報告與具型別 scope 的準備 findings；`basic_valid` 與 `can_execute(operation, target)` 不共用單一 bool。準備 finding 保留原 `ValidationIssue` 定位與訊息，另附 stable member ID／zone／operation family；基本 error 的 scope 固定全案，一般 warning 不產生阻擋 scope。

協調器先做基本驗證，基本不合法時不執行依賴合法來源的準備建立。基本合法再分構件／分區做準備檢查；每一區失敗各自回報，不用單次 exception 吃掉其他區的結果。同一來源不重複包裝成多個不同 verdict；需要多列定位仍保留各列資訊。

明確驗證取得全案報告，只作文字呈現；計算拿同一規則生成的當前報告與操作範圍判定。不得讓 `validate_data()` 的舊 bool 同時代表「有無基本錯誤」與「特定操作可啟動」。可保留舊 bool 介面供相容，但四入口改用明確結果。具體顏色及多欄／槽位標色留給下一案。

Rejected：改所有 readiness 為 error 會違反 A 且新增保存／編輯壓力；只改 UI 提示則仍有入口各自判斷而漂移。

### D3 操作適用範圍

| 準備來源 | 應阻擋範圍 | 不應單獨阻擋 |
| --- | --- | --- |
| S5 缺 Zoning | 該支撐的自動計算 | 圍令、其他合法分區 |
| S5 目標超出有效 local regions | 目標包含 S5 的單元與分區自動計算 | 圍令；其他單元僅以 S5 為固定鄰支時 |
| Z1 幾何／From→To／unit 投影／shared 長差 | 依賴 Z1 幾何的支撐計算 | 圍令、Z2 |
| S5 指定材料無料長 | 搜尋 S5 所在目標單元或其整個分區 | 圍令、僅固定鄰支引用 S5 的其他目標 |
| W2 指定材料無料長 | 單支 W2、包含 W2 的全部圍令 | 單支 W1、支撐計算 |
| 任一基本 error | 四種自動計算全部 | 無局部豁免 |

四操作 context：single_waler 選定 ID；global_waler 本次所有 non-RC 參與 ID；single_support 目標 ID 解析出的完整單元、所屬 Zoning 及既有鄰支依賴；support_zone 選定 Zoning 全部單元。不要把原始字串列號當成穩定身份，使用新鮮 snapshot 中的 ID 映射到呈現列。

既有 `ProjectSolverReadiness`、builders 和材料 lookup 重用 predicate。shared 柱位聯集／own RequiredJoints 保留；自動目標只套需要搜尋的單元。一次檢查完整 Z1 的幾何資格，不代表把 Z1 所有固定鄰支的自動目標問題都升級為 single_support 阻擋。

選取目標以前可做基本 gate；取得目標後再做明確操作判定，並且在 worker／可執行 snapshot／候選快取使用以前完成。若現有 UI 在選取前就登記 handle，調整為只在需要的時點建立；取消不得殘留 handle，不改 registry／running-close 契約。全部圍令缺料長不得偷偷縮減參與集合。

### D4 草稿、未修改與新鮮度

`MemberDraft` 的 modification 判斷獨立於 validation verdict：保存初始顯示／raw 基準，或比較正規化可比較欄位並保留非法文字差異，不能僅憑 parser errors 視為有修改。純表示差異沿既有 no-op 語意；實際無變更不新增成果效果。取消後重建目前正式基準，舊問題仍由全案指出。這是提前檢查的必要相容性修正，不是新增 Undo。

既有守衛、Enter 套用／Esc 留在編輯、Jack 子表單與 pending flag 保留。合法套用造成既有成果 effects 與報告唯讀分開。Modal 選取／確認可能允許外部 callback，故最後執行判定讀最新 state／operation handle；不保存可跨 mutation 重用的成功 verdict。計算 Run、結果採用及公開 builder 原有 stale／全案基本保護不移除。

### D5 前置、相容性與旁路

1. `engineering-member-draft-editing` 尚未在主規格，先完成前置整筆套用案的 sync／validate，再核對 MODIFIED 標題；未完成則停止本案實作，不在 apply 本案時自動同步他案。本次規劃以其已實作 delta 為明示前置。
2. `main-project-validation` 的 MODIFIED「基本資料與求解準備分開報告」目前已存在。既有全案基本方向 error 仍阻擋全部四入口，人工結果編輯及公開 builder 的基本 gate 不變。
3. 不新增 JSON／Project schema、migration 或持久化報告。舊檔仍可載入、保存、檢視及匯出原成果；新 local gate 只影響非 no-op 的整筆提交，不能擴為 load/save 基本工程 gate。
4. `highlight-engineering-input-errors` 尚未實作。本案只需基本文字報告與型別化操作範圍，避免解析中文；保留既有 issue 建構相容。標色案實作前另行核對它與本案當時已成立的 contract，本次不修改該案。
5. CAD／DXF 自身的 mutation policy、人工布局的目標不屬 hard constraint、固定鄰支與歷史 verdict 均維持。必要斷點材料算術 preflight 不移到驗證按鈕，也不繞過執行端的既有拒絕。

## Architecture Alignment

沿用既有架構，非架構改版。Presentation → Application → Domain／Algorithms；Application 小型報告協調器不得依賴 Tk／DXF importer／Infrastructure。Domain helpers 保持 pure；Algorithms 不讀 UI／Project rows。既有 `project_solver_readiness` 使用 builder 的 dependency 需拆成「基本 gate → 準備核心 → builder」可單向呼叫的內部邊界，避免新協調器再由 builder 呼回自己造成遞迴；不擴大為整包重構。

唯一正式真相仍是 `ProjectDataModel`。`MemberDraft` 是未提交輸入，report 是一次唯讀衍生結果，不是另一份工程 state；`ProjectResultModel` 和 registry 的 owner 不變。實作驗證後在 `docs/WORKFLOW.md` 說明新流程，必要時在 `docs/ARCHITECTURE.md` 補充報告 owner；不把提案當已成立行為。

## 風險與取捨

- 新 local 檢查使舊矛盾列不能只改備註 → proposal 與 spec 明示需同筆修正；仍可取消、切換與保存原正式資料，GUI 需測防循環。
- scope 過寬會破壞 A，過窄可能漏掉 shared／分區幾何 → 用四入口 × 基本／準備 × 目標／非目標測試矩陣，固定鄰支另測。
- 共用報告若反向呼叫公開 builder，可能重複驗證或循環 → 以既有私有準備核心建立單向呼叫，boundary tests 檢查責任。
- 操作選取後資料又改變 → 重新判定目前資料並沿 registry stale guard；不快取成功報告。
- 報告只檢查輸入與準備，不做材料算術搜尋 → 文字明示不保證有解，保留執行端 preflight。

## 遷移與驗證安排

前置 sync → 本構件共用規則與漸進／no-op 測試 → 操作報告與 scope 矩陣 → 四入口與公開 builder 回歸 → 真 Tk 草稿／報告文字驗收 → 必要長期文件 → strict validation／implementation verification。回復本次實作只涉及檢查與 UI flow，不需資料回滾／migration，不回滾已保存工程輸入或歷史成果。

## 尚未決定事項

無待決產品行為；A 方案已由使用者明確選定。報告型別名稱及文字區塊排版屬可在 spec 邊界內決定的 Implementation Choice。
