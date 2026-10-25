# Y05 支撐分區 Streamlit Web Demo

## 閱讀導航

| 優先級 | 要回答的問題 | 文件／段落與閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 使用者能做什麼？ | 本文件「快速摘要」、「現況與目標」、「主要流程」：了解本機瀏覽器的單分區求解流程。 |
| P0 現在必讀 2 | 本次改到哪裡？ | 本文件「不變事項」、「In Scope」、「Out of Scope」：確認案例唯讀、沿用 Solver、只顯示結果的界線。 |
| P0 現在必讀 3 | 哪些正式整合條件已就緒？ | 本文件「既有規格與其他 change 的相容性」、「尚待確認與重新評估條件」：區分已完成的載入相容性、分區工程 gate 與尚未完成的 Web／Solver 驗收。 |
| P1 實作前閱讀 | 如何保護架構？ | [ARCHITECTURE.md](../../../docs/ARCHITECTURE.md) §3.1～3.5、§5、§6、§9；[design.md](design.md) D2、D5、D6 的 loader、Application 協調、session／執行隔離與 import 相容性決策。 |
| P1 切割／打包前閱讀 | 如何不帶 Web 發行或移除 Demo？ | [design.md](design.md) D8 的 ownership／移除清單及驗證矩陣；[spec](specs/streamlit-support-demo/spec.md)「Streamlit 必須是可選且可替換的介面」「完整移除 Demo 不得影響桌面與核心」「桌面發行包必須排除 Web Demo」；[tasks.md](tasks.md) 1.4、4.4～4.7、11.5。 |
| P1 實作前閱讀 | 哪些既有行為要重用？ | [support-adjacency](../../specs/support-adjacency/spec.md) 的求解前幾何驗證、geometry ordering、Phase 2 contract 與 diagnostics Requirements；[SOLVER.md](../../../docs/SOLVER.md) §3～7；[DOMAIN.md](../../../docs/DOMAIN.md) §4.1～4.8、§6.5。 |
| P1 實作前閱讀 | 如何載入與驗證唯讀素材？ | [design.md](design.md) D4 的 canonical payload 流程；[project-input-row-schema](../../specs/project-input-row-schema/spec.md) 的「結構驗證必須先於 hydration」「schema 3 輸入須按明定舊語意轉換」；[project-schema-compatibility](../../specs/project-schema-compatibility/spec.md) 的版本相容與「schema 3 缺少新 metadata 須維持原相容語意」；[release-package-assets](../../specs/release-package-assets/spec.md) 的正式素材來源。 |
| P2 需要時再讀 | 如何檢查回歸與後續依賴？ | [WORKFLOW.md](../../../docs/WORKFLOW.md) §7.1；[support-shim-joint-validation](../../specs/support-shim-joint-validation/spec.md) 的共用驗證與不改搜尋政策 Requirements；本文件相容性段落的歷史基線。既有 [spec](specs/streamlit-support-demo/spec.md) 與 [tasks.md](tasks.md) 依各自閱讀導航選讀。 |

**可先跳過**：Waler／Global Waler、DXF recognition／Review、人工成果編輯、Project Save／結果採用、Excel／DXF export 及 main-preview-popout specs；本次不改動它們。

名詞：`Zoning` 是案例內已指定、需共同協調支撐配置的求解分區；`Strut` 是一支實體支撐；`session` 是一次瀏覽器連線的操作狀態；`rerun` 是 Streamlit 因互動重新執行介面程式；`diagnostics` 是既有 Application／Solver 回傳的驗證與搜尋說明。

## 快速摘要

- 目前操作入口是 Tkinter 桌面程式；新增本機 Streamlit 入口，讓使用者選擇 Y05 的一個有效支撐分區並明確按下執行。
- 唯讀使用 `assets/project_cases/Y05車站第一層支撐/project.json`，經正式 preparation 取得 canonical payload，再重用 Project model、validator、input builder 與 Support use case；不另建案例副本或 Web 工程規則。
- 顯示分區摘要、每支支撐的材料排列與必要診斷；結果僅存在該 session，不採用至桌面 Project、不保存來源。
- 每個 session 隔離可變 Project、Solver cache 與執行狀態；rerun 不隱式重跑 Solver，執行期間避免重複提交及跨 session 干擾。
- Web 是可選附加層；未安裝 Streamlit 或依清單完整移除 Demo 後，桌面及核心仍須可用，桌面發行包不附帶 Web 模組。載入相容性已完成；Web 只沿用正式適配，不自行補值或轉換，仍須通過分區工程 gate。

## 現況與目標

| 面向 | Before | After |
| --- | --- | --- |
| 操作入口 | 桌面 Main／Tkinter Solver Dialog | 獨立本機瀏覽器入口，不載入 `main.py`、Tkinter 或 Tk backend |
| 資料來源 | 可編輯、可保存的 runtime Project | 僅讀既有 tracked Y05 asset，使用案例已保存的分區及材料條件 |
| 求解 | 桌面流程呼叫 `OptimizeSupportZone` | Web 透過 Application 呼叫同一 use case，以既有預設求解一個分區 |
| 結果 | 可採用至 `ProjectResultModel`，影響 dirty／預覽／存檔 | 顯示 session 內的結果與診斷，與桌面 committed state 無關 |
| 執行生命週期 | 桌面 worker／Dialog 控制 | 明確執行、rerun 保持操作狀態、session 隔離及重複執行防護 |
| 安裝與交付 | 桌面既有依賴及 `main.py` 發行入口 | 桌面與 Web 入口分離，Web 依賴明確選裝；桌面打包與完整移除 Demo 都不要求改 Solver |

## 主要流程

1. 本機啟動 Streamlit，唯讀取得 Y05 原始 bytes 與 hash；以 `ProjectSerializer.prepare_for_load()` 取得完整驗證後的 canonical payload，僅用其 input 與完整 metadata 建立 `ProjectDataModel` 並由既有共用檢查驗證，不把原始 rows 直接送入 hydration。
2. 從案例現有非空 `Zoning` 中，透過 Application 與 `SupportInputBuilder` 判定有效分區；不重分組、不硬編分區名稱。驗證失敗提供原因；沒有有效分區時停用求解。
3. 使用者選擇一個有效分區並按下執行；Application 建立 `SupportZoneInput` 與 request，使用既有 Support 預設呼叫 `OptimizeSupportZone.execute()`。
4. 執行中顯示狀態並阻止重複提交；一般 rerun 不再次啟動最佳化。完成結果須與發起操作的 session／分區一致，切換分區不能把先前成果顯示成新分區結果。
5. 顯示成功摘要或失敗診斷、各支撐配置與搜尋狀態。未找到合法方案、invalid fallback 與執行例外須明確區別，不把搜尋失敗稱為已證明無解。

## 不變事項

- 沿用 `ProjectDataModel`、`ProjectDataValidator`、`SupportInputBuilder` 與 `OptimizeSupportZone`；分區、材料、工程合法性、adjacency 與診斷的真相仍由既有 Application／Domain／Algorithms 提供。
- 沿用既有 `DEFAULT_SEARCH_POLICY` 與 Support 預設比例／weight。檢查時預設比例為 `38 / 40 / 22`、`SUPPORT_MATERIAL_RATIO_WEIGHT` 為 `10_000`；Web 取用既有定義，不新增參數調整介面，不把暫時比例政策升級為 Engineering Hard Constraint。
- Scoring、Candidate Count、Beam Width、Random Seed、搜尋階段、Jack／Shim／Gap、禁區及材料政策不因本 change 改變；執行較慢也不構成放寬條件或降低搜尋預設的授權。
- 固定案例、managed DXF 與 runtime `project_cases/` 不被寫入、修復、遷移或另存；不執行帶檔案修復副作用的桌面載入流程。
- 沿用正式載入入口已核准的記憶體適配，包括明定 schema 3 的版本轉換；這不授權 Web 增加 migration、改原始 payload／檔案、猜補缺失高程，或將 schema 4／5 壞檔降級放行。載入成功與可求解分開判斷。
- 桌面操作、Tkinter public API、既有 result commit／dirty／save semantics 與 release packaging 維持。若調整 presentation import，只限 Web headless 入口所需範圍，且須保持原有 exports 與 import 用法相容。
- 既有桌面、Application 共用 use cases、Domain 與 Algorithms 不反向依賴 Demo。移除 Web 不刪正式案例、不回退工程功能、不要求還原相容的 lazy import，也不改既有桌面 release asset allowlist。

## Why

需要一個能在本機瀏覽器展示既有支撐最佳化的入口，讓使用者以固定工程案例理解配置結果。核心 use case 已可脫離 Tkinter 執行，新增薄介面即可展示既有能力，同時保護案例、工程規則與桌面工作流程。

## What Changes

- 新增固定 Y05、單一支撐分區的 Streamlit 操作入口及唯讀資料來源邊界。
- 由 Application 協調載入後驗證、有效分區查詢、既有預設 request 與結果／診斷投影；Streamlit 只負責互動和顯示。
- 提供分區／支撐數、合法性、總分與搜尋狀態摘要，以及逐支材料規格、依序排列的 Steel／Jack／Shim 長度、Gap、位置與必要原因資訊；以既有結果欄位為依據。
- 加入 session 隔離、rerun 行為、執行中狀態與結果對應防護；包含 Solver 目前 module-level logger／random state 的並行干擾處理，方案留待 Design。
- 新增案例唯讀、Application 重用、預設參數一致性、failure／rerun／session 隔離與 headless import 的測試；如調整 import，驗證既有 Tkinter API 相容。
- 將 Streamlit 限定為可替換 Presentation，明確列出 Demo 專用檔案、optional dependency 與移除步驟；驗證無 Web 依賴及完整移除 Demo 的隔離副本仍能執行桌面測試／打包，並檢查桌面成品不含 Streamlit 與 Demo 模組。

## In Scope

本機 Streamlit 啟動與必要依賴宣告、既有 Y05 asset 的唯讀載入與相容性檢查、有效分區選擇、單分區 Support 求解、摘要／材料配置表格／必要診斷、session 與執行隔離、架構邊界及桌面相容性測試。必要的小型 loader 與 Application 協調，以及 headless import 調整屬於此範圍；具體檔案配置由 Design 決定。

另包含 Web optional dependency、獨立本機啟動／安裝說明、Demo 移除清單，以及既有桌面 build 的不帶 Web 與移除後回歸驗證。Web 的交付入口與桌面分開，不把 Streamlit 塞入桌面成品；這不是新增 Web EXE 或雲端部署。

## Out of Scope

DXF 上傳／匯入／Review／來源修復、CAD bridge、工程資料或材料設定編輯、分區重分組、Y29 或自訂案例、Waler 最佳化、Project 儲存／另存／結果採用、人工成果編輯、Excel／DXF 匯出、完整 CAD 圖面預覽、公開雲端部署、使用者帳號／權限、Solver 規則變更、Web 新增或自行實作 schema migration、修改固定案例或其他 change 的 artifacts，以及不相關重構。重用既有正式載入邊界的記憶體適配不屬於本 change 新增 migration。

不新增 Streamlit 獨立 EXE、第二個 repository 或通用 plugin framework；不為縮小 Web 套件體積全面重整既有 CAD／DXF／Excel 依賴。本輪只更新上述規劃，實際安裝、移除演練與 build 皆留待實作驗證。

## Capabilities

### New Capabilities

- `streamlit-support-demo`：本機唯讀 Y05 單分區最佳化、沿用 Application 與預設政策、session／rerun／執行隔離、結果與診斷顯示、headless 入口與 Tkinter API 相容性，以及 Web 選裝／可移除與桌面發行隔離。

### Modified Capabilities

無。既有 `support-adjacency`、`support-shim-joint-validation`、Project schema 及 release assets 的 Requirements 均沿用；presentation import 調整是相容性實作，不構成桌面 capability 行為變更。

## Impact

- **Presentation**：新增 Web 入口；評估 `bracing_optimizer/presentation/__init__.py` 的 eager Tk imports。Web 不直接呼叫 Solver 底層 helper，不在 UI 重算合法性、分數或 adjacency。
- **Application／Infrastructure**：小型 Application 協調與資料投影；Infrastructure 負責固定 JSON 的唯讀存取，委派既有 preparation 並傳遞回傳的 canonical payload。Runner 保留其 `member_elevations`、`engineering_constraint_sources`、`support_design_settings` 等正式 context，不自行補值或丟失模式。不得使核心 use case 反向依賴 Streamlit、GUI 或檔案 adapter。
- **依賴與文件**：未來新增 Streamlit 依賴及本機啟動說明；宣告方式／版本在 Design 確定，本階段不安裝。實作驗證後才補充 Architecture 的 Web owner／session 說明與 Workflow／README 入口，Domain／Solver 政策不由本 change 改寫。
- **驗證重點**：重用 `tests/test_application_domain_boundaries.py` 的 guardrails，新增 Web 啟動時禁止 `main`／Tkinter／Tk backend 的 runtime import 驗證；Y05 直接使用正式素材，其餘錯誤測試程式化建立輸入，不保存第二份 Project fixture。
- **切割與打包**：Demo 專用模組不進入桌面 import graph／package exports。既有桌面 build 在有／無 Web extra 的環境都須排除 Web 模組與專用資源，並實測成品；完整移除測試只能在隔離副本進行，保留共用核心與所有桌面核准素材。
- **效能風險**：Y05 JSON 約 16.8 MB；正式分區求解耗時尚未量測。避免每次互動重載重算；隔離方案須兼顧 module-level 狀態與執行時間，不透過改 search budget 解決。

## 既有規格與其他 change 的相容性

本提案沒有刻意修改既有主規格。Web 唯讀的是 tracked release asset，`release-package-assets` 中桌面 runtime 預置 Project 仍可編輯／保存的要求保持；Web session 展示也不取代桌面 Support success callback 的 result commit。

初提案的 schema mismatch 是歷史背景，不再是當前固定 blocker。[add-independent-support-jacks](../archive/2026-10-14-add-independent-support-jacks/proposal.md)、[revise-support-zoning-common-regions](../archive/2026-10-17-revise-support-zoning-common-regions/proposal.md)、[add-required-support-joints](../archive/2026-10-17-add-required-support-joints/proposal.md) 均已有封存紀錄；精確工程與結果語意仍以現行主規格為準，不以舊設計推定當前契約。

2026-10-25，[support-schema3-project-loading](../archive/2026-10-25-support-schema3-project-loading/proposal.md) 已封存，21／21 任務完成，相關 Project 相容主規格已同步。正式 `ProjectSerializer.prepare_for_load(raw_payload)` 在獨立資料中完成已核准版本適配及現行結構驗證，回傳 canonical payload 且不改原始資料。`validate_for_load()` 仍維持 validation-only 回傳契約，不能只呼叫它就把未準備的 raw payload 當成 canonical 載入。

本次唯讀複核的正式 Y05 仍為 schema 4，無須 schema 3 row 轉換；prepare、基本驗證及四個分區 input build 通過，詳 [tasks.md](tasks.md) 的複核紀錄。`DXF-Z5` 是方向一致性的 readiness 阻擋，不是載入格式錯誤。這些證據解除原載入相容性疑慮，不代表正式 Web、真實 Solver 合法成功、效能或並行隔離已驗收；本 Demo 仍只提供固定 Y05，不新增自訂舊案上傳。

## 尚待確認與重新評估條件

| 項目 | 狀態與下一步 |
| --- | --- |
| U1：採用哪一個完整 Project／Solver 基線？ | **產品方向已確認，載入相容性依賴已完成**：維持 A／B 分階段，以當前已驗證的正式契約整合，不切回舊 Solver、不再等待 schema mismatch 修復。正式整合時仍記錄 baseline、原始 asset hash、canonical context、有效分區及既有預設；不重做上游適配、不改素材。 |
| 分區有效性與素材可用性 | 不以固定名稱數量或非空欄位代替驗證；所選基線須具有至少一個通過既有驗證、可建立 input 的 Y05 分區。若素材不相容或無有效分區，停止求解並回報，不能擅自編輯／拆分案例或放寬 Domain Rule。 |
| Session／並行與長時間執行方案 | **Implementation Choice，留待 Design**：評估同步執行、排程序列化或獨立 worker，保證無跨 session 可變狀態與 logger／random 干擾。是否需要取消／逾時操作與可接受等待時間，須以實際分區量測再決定，不先承諾秒數。 |
| Rerun 與顯示細節 | 明確按下執行、避免重複啟動與錯置結果是已確認方向；詳細 state／failure semantics 在後續 spec 收斂，表格排版與 progress 呈現留待 Design。 |

目前 proposal、design、specs、tasks 均已建立，implementation 尚未執行。原載入相容性前置依賴已解除，正式整合仍依 design D7 與 tasks 第 6 組記錄當次基線；不得把上游相容性完成當成 Web 任務或 Solver 驗收完成。若需修改 assets、新增版本適配、調整 Solver 或擴充圖面／部署範圍，須先重新確認 scope，不能當作本提案的隱含實作工作。
