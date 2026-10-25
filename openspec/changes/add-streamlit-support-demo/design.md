# Y05 支撐 Streamlit Demo 的分階段設計

## 閱讀導航

| 優先級 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文件「方案摘要」、D1「階段與來源」 | 確認展示階段只是開發里程碑，正式 MVP 仍須完成 Y05 真實求解。 |
| P0 現在必讀 2 | D2「責任與模組」、D3「Web View Model」 | 了解 UI 只讀穩定 DTO，不解讀 Jack／Joint／Zoning 內部結構。 |
| P0 現在必讀 3 | D5「執行與 session」、D7「階段 B 開啟條件」 | 了解 rerun、資料隔離及正式整合前必須通過的門檻。 |
| P1 實作前閱讀 | [proposal.md](proposal.md)「主要流程／不變事項／In Scope／Out of Scope」；[ARCHITECTURE.md](../../../docs/ARCHITECTURE.md) §3.1～3.5、§5、§6、§9；本文件「決策對照／驗證條件」；[spec](specs/streamlit-support-demo/spec.md) 與 [tasks.md](tasks.md) 的對應閱讀導航 | 確認最後驗收與 layer boundary，spec／tasks 已建立但尚未實作。 |
| P1 切割／打包前閱讀 | D8；[spec](specs/streamlit-support-demo/spec.md)「Streamlit 必須是可選且可替換的介面」「完整移除 Demo 不得影響桌面與核心」「桌面發行包必須排除 Web Demo」；[tasks.md](tasks.md) 1.4、4.4～4.7、11.5 | 區分更換 UI 與完整移除 Demo；核對 optional dependency、移除清單及桌面成品驗證。 |
| P1 階段 B 前閱讀 | D4「正式 Runner／canonical 載入與結果 Adapter」、D7；[project-input-row-schema](../../specs/project-input-row-schema/spec.md)「結構驗證必須先於 hydration」「schema 3 輸入須按明定舊語意轉換」；[project-schema-compatibility](../../specs/project-schema-compatibility/spec.md) 的版本相容及「schema 3 缺少新 metadata 須維持原相容語意」 | 只消費正式 preparation 回傳的 canonical 資料；重用核准適配，不在 Web 或 hydration 自行補值。 |
| P2 需要時再讀 | import 調整讀 D6；process／清理讀 D5；formal diagnostics 讀 [SOLVER.md](../../../docs/SOLVER.md) §3、§5.7、§7.3 與階段 B 當下已成立的 Support specs；素材 ownership 讀 [release-package-assets](../../specs/release-package-assets/spec.md)「Repository 只保留正式發行 Project 素材而不保留 regression Project case」 | 依涉及的風險選讀。階段 A 可先跳過 D4 的 Solver 欄位映射及其他 change 的內部算法。 |

Waler、DXF Review／匯入、Project Save、成果採用、人工編輯、Excel／DXF export 及完整 CAD 預覽都可先跳過。

## 方案摘要

依 2026-10-14 使用者決策，採 **A：展示介面先行；B：正式案例與 Application 求解整合後行**。兩階段共用唯讀 Web View Model 與 renderer，資料來源及動作不同：

```text
階段 A：獨立展示 scenario → DisplayDataProvider → Web View Model → Streamlit 顯示

階段 B：唯讀 Y05 原始 bytes／hash → 正式 prepare_for_load → canonical payload
        → ProjectDataModel／共用 Project 檢查 → SupportInputBuilder → OptimizeSupportZone
        → SupportResultAdapter → Web View Model → 同一 Streamlit renderer
```

展示資料是 UI 開發／測試輸入，不是 Y05 Project、副本或 Solver 輸出。正式 MVP 的驗收仍是 proposal 的「唯讀 Y05、選一個有效分區、沿用既有預設執行最佳化、顯示配置與診斷」，階段 A 完成不得標為整個 change 完成。

切割增補：Web 作為可選附加層，桌面及共用核心不依賴 Demo。D8 明確定義 Streamlit UI 可替換、完整 Demo 可移除、桌面成品不含 Web 的驗證；保留 A／B 原有驗收，不新增 Streamlit EXE 或雲端部署。

相容性更新：2026-10-25 正式 schema 3 載入適配已封存並同步主規格，原 schema mismatch 不再是前置 blocker。B 仍須完成 Runner／Adapter、真實 Solver、效能及執行隔離驗證；A／B 的來源區分與驗收條件不變。

名詞：**View Model** 是 data-only 的 Web 顯示 DTO；**Adapter** 將既有結果轉成 DTO，不重新求解；**Runner** 協調正式驗證與 use case；**run_id** 是一次明確提交的識別字；**case_revision** 是該次讀取正式 JSON bytes 的 hash，與 Project schema version 不同；**source_kind** 區分展示資料與本輪真實求解。

## 決策對照

D1～D7 保留原分階段設計及 V1～V8 對照，相關 Requirements／tasks 已建立。本次新增 D8、V9，直接對應可選、可移除及桌面打包邊界；它們是待實作契約，不是已完成的驗證。

| Decision | 選擇與原因 | 對應 proposal／驗證 |
| --- | --- | --- |
| D1 | 明確區分展示與正式來源，A 不替代正式驗收 | [主要流程](proposal.md#主要流程)、[In Scope](proposal.md#in-scope)；V1、V8 |
| D2 | data-only contract、Application 協調、Infrastructure 讀檔，UI 只顯示 | [What Changes](proposal.md#what-changes)、[Impact](proposal.md#impact)；V2 |
| D3 | immutable collection DTO、複數配置 details、來源與結果 identity | [What Changes](proposal.md#what-changes)、[不變事項](proposal.md#不變事項)；V1、V3 |
| D4 | 只以正式 preparation 回傳值建立完整 context；正式結果由 Adapter 投影，無 Web 自訂適配／scalar fallback／重算 | [spec](specs/streamlit-support-demo/spec.md)「正式案例必須唯讀且先驗證再建立模型」「有效分區必須由既有操作範圍檢查決定」；[tasks.md](tasks.md) 6.1～6.2、7.1～7.4；V3、V7、V8 |
| D5 | 明確 start、session 自有 controller、每次 solve 隔離 process | [主要流程](proposal.md#主要流程)、[尚待確認與重新評估條件](proposal.md#尚待確認與重新評估條件)；V4、V5 |
| D6 | Web 專用 composition、Tk exports lazy import 保持 identity | [不變事項](proposal.md#不變事項)、[Impact](proposal.md#impact)；V6 |
| D7 | 載入相容性已就緒，B 仍依當次正式契約、Y05 工程 gate 及整合證據啟用，不自行補值／修改素材 | [既有規格與其他 change 的相容性](proposal.md#既有規格與其他-change-的相容性)；V7、V8 |
| D8 | Web 為可選附加層，以精確移除清單及獨立交付邊界避免反向耦合；拒絕共用啟動器及把 Web 打入桌面 | [spec](specs/streamlit-support-demo/spec.md)「Streamlit 必須是可選且可替換的介面」「完整移除 Demo 不得影響桌面與核心」「桌面發行包必須排除 Web Demo」；[tasks.md](tasks.md) 1.4、4.4～4.7、11.5；V9 |

## 背景與設計界線（Context／Goals／Non-Goals）

動機與最終範圍見 proposal；本文件新增的是使用者授權的分階段開發方式，不降低最終驗收。Proposal 的 U1 在此收斂為：A 不綁 Project 基線；B 使用相關變更完成、驗證後的正式契約，不選舊版 Solver 路徑繞過依賴。

Repository 是持續變動的 working tree。[雙 Jack](../archive/2026-10-14-add-independent-support-jacks/proposal.md)、[共同投影前置變更](../archive/2026-10-17-revise-support-zoning-common-regions/proposal.md)、[必要接點](../archive/2026-10-17-add-required-support-joints/proposal.md) 與 [schema 3 相容性](../archive/2026-10-25-support-schema3-project-loading/proposal.md) 已有封存紀錄；後者 21／21 任務完成且相關主規格已同步。舊 schema mismatch 描述只作歷史背景，不再要求等待上游修復。當前 Y05 的 preparation／基本驗證與四區 input build 已通過，但仍不能據此認定 B 的 Solver／Web、效能及並行驗收完成，詳細複核值見 tasks。

實際可重用入口為 `ProjectSerializer.prepare_for_load()`、`ProjectDataModel.from_case_data()`、`check_project()`（沿用 `ProjectDataValidator`）、`SupportInputBuilder.build_zone()` 及 `OptimizeSupportZone.execute()`。後者同步回傳 solution／diagnostics／candidate cache updates，並設定 `support` 的 module-level logger 及 random seed；session dict 分開並不等於 Solver process 狀態已隔離。

目標是讓 A 的 UI／contract 穩定且不 import 不穩定核心，並讓 B 只在 Runner／Adapter 實作處吸收內部契約變動。非目標包括重寫 Solver、擴充 Domain Rule、建立通用 plugin／job platform、將任何展示 schema 變成 Project schema，或新增 cloud、export、成果採用能力。

## 架構對齊（Architecture Alignment）

沿用既有分層與依賴方向；新增第二種 Presentation 與其小型 Application 邊界，不改 Domain／Algorithms 責任。展示 DTO 可放 Application，但只依賴標準函式庫，不能因供 UI 使用而 import Streamlit。

| Component／layer | 責任與 owner | 不負責 |
| --- | --- | --- |
| Streamlit UI／Presentation | widgets、資料來源標示、分區／展示 scenario 選擇、按鈕、rerun 顯示；session 中保存 controller 與快照 | 讀 Project rows、組 SupportConfig、工程驗證、計分、區域／接點推導 |
| Web contract／Application | immutable DTO、catalog／request／progress／completion 型別及 identity | Tk、Streamlit、JSON 檔案、Solver helper |
| DisplayDataProvider／Web 開發支援 | 程式化建立明確 synthetic DTO，供開發與 UI 測試 | Y05 讀檔、Project hydration、Solver 呼叫、證明工程合法性 |
| Application Runner／Application | 借由注入的唯讀來源取得已驗證 payload，建立 model、查有效分區、取預設值、呼叫 use case、處理結果 | Streamlit widgets、process API、其他 change 的規則實作、Project commit |
| SupportResultAdapter／Application | 正式 output／diagnostics → Web DTO，保留 verdict／精度／多筆資料 | 修改 input、重跑 evaluator、偵測猜測舊欄位、計算共同區域 |
| ReadOnlyY05Repository／Infrastructure | 固定 path allowlist、UTF-8 讀取、原始 bytes hash、委派正式 preparation 並傳遞驗證後的 canonical snapshot | 自訂 schema 適配、`load_project()` 修復／copy、Save、DXF import、runtime seed |
| Execution adapter／Infrastructure | 注入 Application port 的 process／message transport 與資源釋放 | 新 Solver 政策、共享 Project／候選 cache、跨 session job registry |

依賴：UI → Application contract／controller；Runner → Domain／Algorithms；Infrastructure → Application ports；Web composition root 注入具體 adapter。DisplayDataProvider 只 import Web contract。既有 `ProjectService` 的 Infrastructure exception 不擴散到新的 Runner，尤其不沿用其 `repair=True` 載入路徑。

## 設計決策

### D1：階段與來源必須可識別

**階段 A 可獨立實作**：Streamlit 頁面、immutable DTO、共同 renderer、展示 provider、session controller 與可注入的 execution port／測試替身、空狀態／阻擋／錯誤／長列表呈現、來源及 identity 防護、headless import 與 Tk export 相容性。A 不讀取正式案例，不列出「已驗證 Y05 分區」，也不提供可用的正式 Solver 按鈕。

以 development-only 入口參數明確啟用展示 provider，不用 UI 的任意 bool 把資料改標成正式來源。顯示「**介面展示資料，未執行最佳化**」，在摘要、配置表與診斷 panel 各自保留標示，避免截取局部畫面後誤認。scenario IDs 使用 `display-zone-a` 等 synthetic ID，不抄寫正式 Y05 rows；按鈕命名「載入展示畫面」，正式「執行最佳化」處於未串接／不可用狀態。

展示情境包含完整配置表、沒有配置、載入錯誤、執行中樣式、診斷樣式及長文字。它們直接建立 DTO，不為滿足目前 Jack／Joint 規則而產生假 `SupportPlan`；虛構數值只能標為展示數值。執行中畫面是樣式展示，不能顯示假的已完成百分比或宣稱 Solver 正在運算。資料不存成第二份 `project.json` 或 packaged release asset。

**階段 B** 的 `source_kind="solver"` 只由完整正式 Runner 路徑建立。正式入口不載入展示 provider；validation／Adapter／worker 失敗不切回展示資料。由開發配置切換來源時建立新 controller，清除舊 catalog、selection、completion 與 pending identity，不能改寫既有快照的來源旗標。

替代方案：把展示 `SupportPlan` 當正式結果、遇到失敗自動用假資料 fallback，會混淆結果真相並耦合未穩定模型，因此拒絕。用暫時改寫 Y05 讓 A 可跑，違反案例唯讀與其他 change ownership，因此拒絕。

### D2：模組與邊界

建議未來檔案配置如下；這是設計配置，本輪不建立任何程式檔。

```text
streamlit_app.py                                  # 薄入口
bracing_optimizer/presentation/streamlit_demo/
  app.py                                         # widgets／rerun projection
  renderers.py                                   # 只消費 DTO
  display_data.py                                # synthetic UI scenarios
  composition.py                                 # 明確選擇 display／formal dependencies
bracing_optimizer/application/
  support_demo_contracts.py                       # stable DTO／ports
  support_demo_session.py                         # execution identity／狀態 controller
  support_demo_runner.py                          # 階段 B：既有 use case 協調
  support_demo_result_adapter.py                  # 階段 B：正式結果投影
bracing_optimizer/infrastructure/
  support_demo_case_repository.py                 # 階段 B：唯讀 Y05
  support_demo_execution.py                       # 階段 B：isolated process
```

A 只實作前三類共用 Presentation／contract／controller 與展示 provider，不實作 mock Y05Repository 或假 Runner。Runner 不經桌面 `bootstrap.build_dependencies()`，以免帶入 CAD／export 等多餘依賴。port 使用小型 `Protocol` 或等價可注入 callable，不新增大型抽象 framework。

Streamlit UI 不 import `support`、`solver_input_builder`、`project_data` 或不穩定 Domain models；正式 composition 才載入 B dependencies。Application 外部邊界回傳 DTO／immutable bytes，不讓 raw Project、Solver candidates 或實體 dataclass 洩漏至 UI。資料型別缺欄不靠 `getattr(..., 0)` 或 scalar compatibility 分支湊成成果。

以上 Demo 專用 Application／Infrastructure 檔案雖不依賴 Streamlit，仍不屬桌面必要功能；D8 明列其 ownership，既有模組及 package roots 不 re-export 或 import 它們。初版沿用此具名檔案配置與精確移除清單，不為「一鍵刪資料夾」重新搬動既有分層。

### D3：Web View Model 建議結構

採 frozen dataclass＋tuple collections（或等價的深度 immutable 型別）。`frozen=True` 包含 list／dict 並不足以保證深度唯讀，因此 nested collection 不保留核心物件 reference。下列為建議 contract，不是 Project schema，也不是已實作 API。

| DTO | 主要欄位 | 語意 |
| --- | --- | --- |
| `SourceVM` | `source_kind: display\|solver`、`source_label: str`、`case_id: str`、`case_revision: str\|None`、`baseline_id: str\|None`、`view_model_version: int` | 來源是 mandatory metadata；展示沒有假的 asset hash／Solver baseline |
| `ZoneOptionVM` | `zone_id: str`、`label: str`、`support_count: int\|None`、`selectable: bool`、`diagnostics: tuple[DiagnosticVM, ...]` | UI 只按 Application 的 selectable 決定，不解析分區名稱或 geometry |
| `CatalogVM` | `source: SourceVM`、`zones: tuple[ZoneOptionVM, ...]`、`diagnostics`、`can_run_solver: bool` | `display` 一律不能啟動正式求解；正式也須通過 D7 |
| `DemoRunRequest` | `run_id`、`case_id`、`case_revision`、`zone_id`、`baseline_id` | 由 session controller 建立；不接受 Jack／Joint／ratio／beam 等 UI 調參 |
| `RunSnapshotVM` | `source`、`run_id: str\|None`、`zone_id: str\|None`、`status`、`progress: ProgressVM\|None`、`result: ResultVM\|None`、`diagnostics` | status 為 `idle／running／preview_ready／completed／failed／blocked`；preview_ready 不等於求解完成 |
| `ProgressVM` | `stage_label`、`message`、`member_id: str\|None`、`elapsed_seconds: float\|None` | 真實 progress 取自回報；沒有可證明比例時用 indeterminate indicator |
| `ResultVM` | `source`、`run_id: str\|None`、`zone_id`、`outcome`、`summary: SummaryVM`、`supports: tuple[SupportRowVM, ...]`、`diagnostics` | outcome 為 `preview／legal_solution／no_legal_solution`；例外與 schema mismatch 放 failed／blocked，不偽裝成 Solver verdict |
| `SummaryVM` | `support_count`、`valid: bool\|None`、`total_score: float\|None`、`search_status_label`、`result_is_stable: bool\|None`、`search_limit_reached: bool\|None`、`elapsed_seconds` | `None` 表示未評估／無資料，不轉成 0 或 True |
| `SupportRowVM` | `member_id`、`material_spec_label`、`pieces: tuple[PieceVM, ...]`、`gap_mm: float\|None`、`score: float\|None`、`valid: bool\|None`、`details: tuple[DetailVM, ...]`、`diagnostics` | 一列一支實體 Strut；shared lane 不被 UI 合併或漏算 |
| `PieceVM` | `sequence_no: int`、`kind_label: str`、`length_mm: float` | 保留配置順序；序號只是此方案的構件序號，非永久 Jack ID |
| `DetailVM` | `label: str`、`value: str` | Adapter 給出「自起點位置」「共同區域」等已標清語意的唯讀文字，可複數；UI 不重建 region／joint／station |
| `DiagnosticVM` | `severity: info\|warning\|error`、`category_label`、`message`、`member_ids: tuple[str, ...]` | 內部 issue code／facts 由 Adapter 或現有 projector 解讀，不讓 renderer 維護工程 code table |

根 catalog／snapshot／result 的 `source` 必須一致；controller 拒絕混合來源、不同 case revision 或不符 run identity 的 completion。正式 result 的 summary 與 rows 來自同一次求解，不能拼接展示與正式 row。UI 只做數字格式、單位、排序／展開投影，不重算 score、有效性或工程統計。正式 completion 的 run_id、case_revision 與 baseline_id 必須完整，不能以 None 通過 identity 核對。

展示 `valid／result_is_stable／search_limit_reached` 使用 `None`，`outcome="preview"`；虛構 score／Gap 等欄位若非空須顯示「展示數值」，不出現正式「已找到合法方案」結論。需要檢查 valid／invalid badge 時使用 renderer 的測試替身與明確展示樣式標籤，不讓展示 provider 設 `legal_solution`。

`view_model_version` 只版本化 Web contract，既有 `schema_version` 不因本 change 提升。正式 baseline API 的改動先吸收在 D4；若連顯示語意都變動才討論 DTO 版本，不讓 UI 同時支援多份不一致的核心格式。

### D4：階段 B Runner、canonical 載入與正式結果 Adapter

唯讀 repository 在固定 Y05 allowlist 下取得原始 immutable JSON bytes 與 hash，解析後呼叫 `ProjectSerializer.prepare_for_load(raw_payload)`。**必須使用其回傳的 canonical payload**：正式 preparation 先驗版本、只委派已核准的版本適配，再驗證完整支援結構及 metadata；失敗整案拒絕，不建立可求解 model。`validate_for_load()` 會委派同一邊界但仍回傳 `None`，不能只驗證 raw 後繼續 hydrate raw。Web 不重寫 schema 3 adapter、不自行補槽／猜高程，也不把 schema 4／5 壞檔降級或改標為 3。

原始 bytes 僅作唯讀來源與 revision 證據；prepared 資料是後續 hydration／驗證／input build 的唯一輸入。跨 port 提供深度 immutable snapshot（canonical bytes 或等價 DTO），Runner／worker 只還原各自獨立 context，不把可變 dict、raw rows 或 Project 洩漏到 UI。`case_revision` 始終是**原始 asset bytes** 的 hash，不以 canonical 重序列化 bytes 計算，也不將 canonical payload 另存回檔案。canonical snapshot 與正式 baseline 一併綁定 request，不能在 start 時改讀另一版本。

Runner 僅以 canonical 的 `input_data` 呼叫 `ProjectDataModel.from_case_data()`，完整傳入同一 canonical payload 的 `member_elevations`、`engineering_constraint_sources`、`support_design_settings`。缺少選用 metadata 沿既有相容語意；存在但非法／null 等情形由正式契約判定，不能丟區塊後降為 legacy。已存在的設計設定不得省略，否則會遺失材料投影／型式 readiness。schema 3 缺高程可通過 persisted 載入但仍保持未設定，計算前依原基本／高程 gate 阻擋，不補零或借用歷史成果解鎖。

Runner 從 canonical model 既有非空 `Zoning` 列舉選項，使用 `check_project()`／`CalculationOperation.SUPPORT_ZONE` 的共用報告判定適用 blockers，再以公開 `SupportInputBuilder.build_zone()` 驗證可選分區。全案 basic error 阻擋全部求解、一般 warning 不阻擋、readiness 只阻擋受影響操作／分區；不在 UI 另訂判斷。失敗分區顯示原因但不可求解；完全沒有有效分區則 blocked，不自動重分組／反轉／改目標。可建立 input 不代表保證有合法 Solver 解。

執行時核對 request 的 case revision、zone 及 baseline，使用已準備的同一 canonical snapshot，重新執行必要共用檢查／builder，再從既有 Support defaults 建立 `OptimizeSupportZoneRequest`。維持既有 search policy、比例與 weight；不可從展示 fixture 或 Web 常數抄寫。每次 operation 建立自己的候選 cache，初版不跨 operation 重用，candidate cache updates 也不採用至桌面／Project。冷 cache 是效能取捨，不是改搜尋規則。

正式 preparation 對舊保存成果的既有結構適配可以執行，但 Demo 不採用其成果歷史、dirty／保存狀態或舊 verdict；只展示本輪 use case 的 output。載入與既有相容適配本身不執行搜尋或工程 evaluator，Demo 也不藉此把舊成果當成本輪成功。

建議內部 Adapter 入口為 `to_result_view(operation_result, validated_context) -> ResultVM`；UI 不可呼叫它。`validated_context` 包含本輪 source／run／zone／baseline 及需要的唯讀 input 對應，不帶 Streamlit session／widgets。

| 正式來源 | Web 投影 | 禁止的處理 |
| --- | --- | --- |
| `OptimizeSupportZoneResult.solution`／diagnostics | summary、outcome、status 與必要 warnings | `solution is not None` 就當成功；搜尋未找到就宣稱證明無解 |
| 全部 physical `solution.plans` | 全部 SupportRowVM；保留每支 identity、score、valid、pieces | shared group 只顯示一 lane、依 UI 順序推導工程相鄰關係 |
| ordered pieces | 逐段 PieceVM，實際順序不變 | 略過 Jack／Shim、裁切或填補缺料、修改 Gap |
| 正式 plural placements／joint facts／已成立比較語意 | 複數 DetailVM，清楚標 local／common／材料累積等來源語意 | 只取第一支 Jack、用 scalar fallback、由名稱／schema label 猜區域語意 |
| 正式 validation issues／not-evaluable／search diagnostics | DiagnosticVM、未評估狀態及必要說明 | 自行判工程合法、無資料轉「通過」、隱藏 invalid fallback |

Adapter 不呼叫 evaluator、材料比例分析或其他 scoring helper 再算一遍。必要接點與共同區域的精確欄位映射在其正式 API 成立後鎖定；目前不宣稱它們已有 public helper。若必要正式資訊不存在或語意來源未知，回報 `adapter_contract_mismatch`／未評估說明，不能補 0、猜位置或輸出虛構合法結果。

`valid=False` 的實際 fallback 可展示配置供診斷，但 outcome 為 `no_legal_solution` 且醒目標示，不代表 MVP 成功案例。schema／讀檔／執行例外及 Adapter failure 各自保留原因，無局部 ResultVM；renderer 不吞錯並顯示「完成」。本 Demo 只展示本輪 operation output，不採用或重算 Y05 中歷史保存的結果。

### D5：session、rerun 與 execution 隔離

Controller 是該 session 執行狀態的唯一 owner。Streamlit `session_state` 保存它與 immutable 顯示 snapshot；不能把 Project、Runner、controller、候選 cache、worker handle 或 mutable DTO 放入跨 session `cache_resource`／module singleton。初版也不使用跨 session 結果 cache；唯讀 fixture 每次建立獨立 DTO。

正式 execution port 建議為 `start(request) -> RunSnapshotVM`、`poll(run_id) -> RunSnapshotVM`、`close() -> None`；catalog 由 `prepare_case() -> CatalogVM` 提供。Controller 以 `(source_kind, case_revision, baseline_id, zone_id, run_id)` 綁定 completion。展示 provider 使用 `load_preview(scenario_id)`，只產生 preview_ready；A 的 scripted execution fake 用於 controller 測試，不能冒充 Application Runner。

| 操作 | Controller 行為 |
| --- | --- |
| 初始／一般 rerun | 恢復既有 state，更新顯示或 poll；不在頁面頂層、自動 callback 或 polling 中再次 start |
| 明確執行 | 先標記 running 與新的 run_id，再啟動一次；running 的重複提交拒絕 |
| Running 時改分區 | UI 停用選擇；若非 UI 路徑仍送出，controller 拒絕，不重新綁定執行中 request |
| 完成後改分區 | 清除目前顯示結果與錯誤，再進 idle；不把舊成果改標成新分區 |
| Completion 不符 identity | 丟棄並清理該 operation，不更新當前 ResultVM；同一 completion 只處理一次 |
| 完成／失敗 | 返回完整新快照；失敗不填展示資料，不自動 retry；使用者可明確重新執行 |
| Session 釋放 | 關閉該 session transport／worker；未完成輸出不存檔或交給下一個 session |

B 的預設隔離方案採 **每次求解獨立 spawn process**，由 Infrastructure 實作 execution port；每個 session 最多一個在跑的 operation，不共用含 Project、cache、logger、random state 的 process。process 內呼叫同一 `OptimizeSupportZone`，回傳 by-value progress／ResultVM，worker 不呼叫 Streamlit、不 import Web app 或 `main.py`。Application 不 import multiprocessing；composition 供應 adapter，worker entrypoint 位於 headless module，避免 Windows spawn 再次執行 UI。

選擇 process 是因既有 logger／random 為 module-level，單靠 session dict 或每個 session 的 thread lock 無法防止兩個 session 互相干擾。初版不建跨 session mutable executor／job registry，也不修改 Solver 為 thread-safe。正式 process 的 startup、message polling、異常退出、join 與 orphan 清理必須通過 V5 後才可啟用 B。

Polling 只讀 progress／completion，實作採所選 Streamlit 版本支援的週期刷新；不使用無限 busy loop，無進度比例時不用假百分比。UI disconnect 的清理不能只假設 Streamlit 一定提供關閉 callback，execution adapter 需有 owner heartbeat／lease 與失聯釋放策略。具體 interval／期限依效能量測決定；逾時或失聯不得採用 partial result。

替代方案：同步 Solver 跑在 UI thread 會阻塞 rerun 且未解決跨 session global state；各 session background thread 仍共享核心狀態；server-wide lock 需共享執行協調且容易卡住所有使用者。三者不作 B 的預設。若 process 資源不符本機限制，停止 B 啟用並重新評估 execution adapter，不能偷偷換成共享 threads 或降低 Beam Width。

### D6：headless import 與 Tkinter API 相容

目前 `bracing_optimizer/presentation/__init__.py` eager import Tk dialogs／toolbar，連讀取子 package 都會執行父 package。A 若採 D2 目錄，需最小限度改成明確 export mapping 的 lazy resolution，例如 module-level `__getattr__`；保留 `__all__`、原名稱、`from bracing_optimizer import presentation`、`from ...presentation import SupportSolverDialog` 等既有用法。

首次使用 desktop export 才載入原 owner module，快取相同 class／function object，禁止新 wrapper class、搬動 dialog 或讓 API identity 改變。已存在的 `main`／`presentation` re-export identity tests 保留；Web import 不觸碰任一 desktop export，因此不載入 Tkinter、TkAgg 或 `main`。Desktop entry 也不因 import presentation root 而新增對 Streamlit 的依賴。

Web 使用獨立 composition，不沿用桌面 `bootstrap`。A 啟動測試進一步阻擋 Solver／Project 核心 imports，證明 UI 可在不穩定資料結構之外開發；B 可以 import核心但仍禁止 Tk／`main`。最小 UI 使用 Streamlit table／文字，無需借用 Matplotlib Tk preview。

Streamlit 未在目前 `pyproject.toml` 宣告。未來以 optional Web dependency 宣告及可重現版本／lock 更新支援本機入口，不要求桌面 default path 安裝 Web 套件；選定版本後驗證 polling／test API。這些都是未來實作，本輪不安裝或修改 dependency files。

### D7：階段 B 的基線就緒狀態與開啟條件

| Gate | 已就緒／仍須驗證的內容 | 不允許的替代方式 |
| --- | --- | --- |
| B1：正式契約 | schema 3 相容性已完成、封存並同步；不再等待舊 mismatch 修復。整合時核對正式 preparation／schema 5／input／結果主規格及當次 baseline，沿用已完成上游契約 | Web 自訂適配、以封存歷史設計代替現行主規格、改其他 change |
| B2：正式案例 | 本次 Y05 schema 4 的 prepare／basic 與 Z1～Z4 input build 已通過，Z5 仍因方向 readiness 阻擋。正式 Runner 仍須在同一 source hash／canonical context 重現 gate，並保留至少一可選區；既有唯讀複核不代替 Web integration tests | Web 自動補 `RequiredJoints`／高程、改 schema label、丟 metadata、重分區、修素材或把 Z5 readiness 說成格式錯誤 |
| B3：結果轉換 | 正式 Adapter 可保留全部 pieces／plural facts／issue／比較語意，來源與 verdict 同一次求解且 V3 通過 | 揀第一支 Jack、fixture 補結果、UI 自行映射共同區域 |
| B4：執行可用性 | 固定正式分區以既有預設量測時間／memory，process、polling、session cleanup 與並行隔離驗證通過 | 改 scoring／search budget／seed、宣稱未量測的秒數保證 |
| B5：正式 MVP | 真正呼叫既有 use case，呈現可追溯的合法成果及 failure diagnostics，V8 通過 | 以 A 的展示成功作為正式求解驗收或 archive 依據 |

Gate 以實際 contract／案例證據判斷，不只看 CLI artifacts done 或 schema_version。hash／baseline 改變即使數字版本相同也重新 prepare，舊 catalog 不直接拿來 start。Gate 未滿足時正式 backend 顯示 blocked，展示能力只留在明確 development mode；不把展示模式稱為已可用的正式 Y05 Demo。

### D8：可選安裝、可移除與桌面打包邊界

**目標及切割方式**：共用 repository 與既有核心，不共用啟動器、不複製 Solver／Project case。只更換 Streamlit 時可保留 framework-independent Demo Runner／contract／Adapter；整個 Demo 移除時則連同其專用 Application／Infrastructure 模組退出，但既有桌面與核心不用改。D6 的相容 lazy exports 是共用 import 機制，不是 Demo 專用模組，移除 Demo 不須還原它。

**依賴及啟動**：未來在 `pyproject.toml` 的 `[project.optional-dependencies]` 明確宣告 `web` extra，Streamlit 及純 Web 所需套件不進預設 dependencies 或桌面預設安裝路徑。桌面仍以 `main.py`／`SupportSolver.spec` 啟動及 build；Web 以 `streamlit_app.py` 與明確選裝指令啟動，缺少 Web 套件只提供安裝指引，不自動安裝、開 Tk 或呼叫 Solver。現有 CAD／DXF／Excel 等 base dependencies 不在此次全面拆分，因此「可選 Web」不等於已提供最小化 Web distribution。

Streamlit imports 僅留在 Web Presentation，Application DTO／controller／Runner／Adapter 及 process worker 不 import Streamlit 或 Web Presentation。既有桌面、共用 Application、Domain、Algorithms、Infrastructure 與 package `__init__.py` 不依賴 Demo 模組；只有 Web composition 可以注入專用 dependencies。不在 `main.py` 加 Web 模式分支，也不新增需先探測 Demo 是否存在的桌面 fallback。

**Demo ownership／移除清單**（實作後逐一補上實際新增路徑，不能把 prefix 當刪除指令）：

| 類別 | 明確擁有範圍 | 更換 Streamlit UI／完整移除 Demo |
| --- | --- | --- |
| Web Presentation | `streamlit_app.py`；`bracing_optimizer/presentation/streamlit_demo/` 內本 change 建立的檔案 | 更換 UI 可替換此層；完整移除時移除 |
| Framework-independent Demo Application | `application/support_demo_contracts.py`、`support_demo_session.py`、`support_demo_runner.py`、`support_demo_result_adapter.py`（皆位於 `bracing_optimizer/` 下） | 更換 UI 時保留；完整移除時移除，不改既有 use cases |
| Demo Infrastructure | `infrastructure/support_demo_case_repository.py`、`support_demo_execution.py`（位於 `bracing_optimizer/` 下） | 更換 UI 時可沿用；完整移除時移除 |
| 開發／交付附屬物 | 本 change 的 `tests/test_support_demo_*.py` 對應實際清單、專用 test helpers／synthetic fixtures、Web 啟動／移除說明、optional `web` 宣告及其 lock metadata | 依操作移除對應附屬物，重新產生 lock；不刪其他功能也使用的套件 |
| **不是移除目標** | 既有 Project model／validator／builder／`OptimizeSupportZone`、Domain／Algorithms、桌面模組與 public API、D6 lazy import、正式 Y05／Y29 及 managed DXF、桌面 build／release assets、既有桌面 tests | 全部保留；OpenSpec 規格與歷程不屬 runtime 刪除清單 |

初版以此清單界定專用檔案，不要求新子 package／新 repository。新增 helper、套件或資源須同步補清單及測試分類；generic boundary tests 不得在 module-level 匯入 Demo。移除演練依**經核對的精確相對路徑**操作隔離副本，不能在使用者 working tree 刪除、使用廣泛 glob 清理，或建立額外 tracked Project fixture；正式素材維持既有來源，不更改內容及 allowlist。

**桌面 build**：桌面入口不引用 Web，`SupportSolver.spec` 不收集 Demo modules／Streamlit／專用展示資料／Web 啟動器，不使用會把整個 package 額外掃入的收集方式。若 build 工具仍因 hook／分析納入，可在桌面專用 build 設定明確排除，不能靠刪核心或改桌面 API 過關。驗證須檢查 module archive／build analysis 清單及成品資源，再以不依賴 repository 的成品啟動測試核對；只看 source import 或 `pip` 套件清單不足。

| 驗證 context | 必須證明 | 階段 |
| --- | --- | --- |
| 未選裝 `web`，Demo source 仍在 | 桌面既有 imports／啟動／相關 tests／build 成功，不 import Streamlit 或 Demo；Web 缺依賴有明確指引 | A 起 |
| 已選裝 `web`，Demo source 仍在 | 桌面成品仍不含 Streamlit、Demo modules／專用資源，既有桌面資產完整 | A 起 |
| 隔離副本完整移除 Demo，未安裝 `web` | 不改桌面／核心 source 及既有桌面 assertions，仍可執行相關 tests、build、成品啟動；正式案例未改 | A 已建立範圍先驗證，B 新增檔案後重驗 |
| 僅撤下 Streamlit Presentation／阻擋其 imports | 已建立的 framework-independent Demo contract／Runner／Adapter 可由測試呼叫，不要求改 Solver／Domain；不宣稱已實作另一套 UI | A contract；B Runner／Adapter |

新增 `tests/test_support_demo_distribution.py` 或等價具名測試保存移除／build matrix 的可重跑程序與證據。真實 build 在隔離 build workspace 執行，不清理／覆寫使用者現有 `dist/`、`build/` 或 working tree；未完成 Windows build／成品 smoke 時列為尚未驗證，不以 import guard 代替。正式結案須完成相關驗證，而非假設 optional extra 已足夠。

**拒絕的替代方案**：只把 Streamlit 放 optional group、但讓桌面或 package root 匯入 Demo，不能保證 source／成品可切割；只刪 Web 資料夾會留下專用 Runner／worker／測試引用；另複製 Solver 或 Y05 會製造雙份 truth。三者均不採用。本次不建立 Streamlit 獨立 EXE、通用 plugin framework、最小依賴 Web wheel 或雲端交付流程。

## Single Source of Truth 與相容性

固定 input truth 為唯讀 Y05 bytes；該 operation 的 mutable ProjectDataModel／cache 只在其獨立 context 中存在；Solver result truth 為同一次 `OptimizeSupportZoneResult`；View Model 是不反向更新來源的 immutable projection；controller 是 session execution lifecycle 唯一 owner。展示 DTO 是另一種明確來源，沒有 Project／Solver truth 權限。

本 change 不提升 Project schema、不寫入結果、`calculated_time`／dirty、不呼叫 `ProjectResultModel.store_item()` 或 adoption callback。DTO version／run identity 均為 Web runtime metadata，不加到 project.json。展示切正式不需資料 migration，必須丟棄展示快照後建立正式 catalog。跨頁面摘要、配置與 diagnostics 由同一 ResultVM 顯示，不建立第二套 rules。

Desktop exports 只做 D6 的相容性處理，原既有桌面流程維持。實作驗證後才補長期 Architecture 的 Web／session owner 與 Workflow 入口，不把未完成的正式整合預寫成已成立行為。

## 分階段接線與回退（Migration Plan）

A 先建立 D2 的穩定 contract／renderer／controller／display provider，development composition 明確選展示入口；只有通過展示、headless 與桌面相容驗證，才認定 A 完成。後續仍須先補齊經審查的 spec／tasks，依專案流程開始實作；本文件不是開始 apply 的授權。

B 在 D7 通過後實作以下接線，UI 不因核心欄位變動重新解析資料：

| 介面位置 | A | B 要新增／接上的實作 |
| --- | --- | --- |
| Composition | DisplayDataProvider，正式 execution unavailable | 注入唯讀 Y05Repository、Application Runner、SupportResultAdapter、process adapter |
| Catalog source | synthetic ZoneOptionVM | `prepare_case()` 的嚴格驗證 catalog；不硬編正式區名 |
| Action handler | `load_preview(scenario_id)` | 明確執行建立 DemoRunRequest → `start()`；poll 不重提 request |
| Completion／progress producer | fixture snapshot／test fake | worker 真實事件及 Adapter ResultVM，回傳相同身份欄位 |
| Renderer／DTO | source-aware shared renderer | 保持核心欄位無關；只有 Adapter 對新增正式 details 的標籤負責 |
| Tests | synthetic UI／session／imports | 增加正式 output mapping、Y05 integration、process 及效能證據 |

B 整合失敗時停用正式 backend，保留 A 作開發用途，正式入口顯示 unavailable／原因；不自動切成展示成果。無 persistence 寫入，因此不用 rollback Y05。若 D6 的 API 測試失敗，須修正最小 import 改動，不以搬動或重構整個桌面層處理。

## 驗證條件

此處描述後續測試應證明的契約，不是 tasks artifact，也不代表本輪已執行測試。

| ID | 階段 | 必須證明 |
| --- | --- | --- |
| V1 | A／B | 展示各 panel 都標示來源、不能產生 formal outcome；正式 validation／worker／Adapter failure 不回填展示資料；來源混合拒絕 |
| V2 | A／B | UI／renderer 只依賴 Web DTO，contract／controller 不 import Streamlit／Tk／核心規則；既有 Domain／Algorithms guardrails 維持 |
| V3 | A 形狀；B 數值 | DTO 深度 immutable；Adapter 保留所有實體 members、順序、數值、verdict、plural details／必要 issues，不重算／scalar fallback；未知正式 contract 明確失敗 |
| V4 | A／B | 多次 rerun／重複 click 只 start 一次；切區清除舊結果；stale／不同 identity／重複 completion 不錯置來源 |
| V5 | A controller fake；B process | 兩個 session 的 models／caches／controller／worker 不共享，執行訊息與 random 不串流；錯誤退出、失聯、cleanup 無 partial completion 或 orphan |
| V6 | A／B | 在隔離 interpreter 阻擋 `main`／Tk／Tk backend 仍可 import Web；A 額外阻擋 Solver；desktop 原 exports、object identity、既有入口相容；desktop 無 Streamlit 強制依賴 |
| V7 | B | 正式 preparation 回傳的 canonical 資料是唯一 hydration 來源；核准 schema 3 適配不改 raw／檔案，未支援結構及 schema 4／5 缺欄仍拒絕；完整 metadata／共用 Project／builder gate 維持，缺高程不補零；source hash 取原始 bytes；完整操作前後 JSON／managed DXF 不變且無新旁檔 |
| V8 | B，最終驗收 | 核准 Y05 有效分區真實呼叫 `OptimizeSupportZone`、預設來源一致、摘要／配置／診斷對應真 output，至少一合法成功路徑；A fixture／scripted fake 不計入，效能與隔離有實測證據 |
| V9 | A 基礎；B 重驗 | Streamlit 可選；桌面／共用核心無 Demo 反向依賴；更換 UI 不需改核心；隔離副本完整移除後桌面 tests／build／成品 smoke 仍成功；有／無 Web extra 的桌面成品皆排除 Streamlit／Demo modules／專用資源，既有 release assets 保留；原始 working tree 不受演練影響 |

## 風險與取捨（Risks／Trade-offs）

- **契約／素材繼續變動** → A 不 import核心；B gate 核對完整基線、bytes hash 及正式 Adapter 契約，不綁死現在的 schema 數字或區名。
- **View Model 過度貼近 Jack／Joint internals** → ordered PieceVM＋複數 DetailVM，Adapter 是唯一映射 owner；工程 facts 及 comparisons 不流入 renderer。
- **stage A 被誤認為可求解** → development-only mode、來源 mandatory、各 panel標示、禁用 formal action、preview_ready／preview outcome 不算正式完成。
- **spawn startup 與每次冷 cache 增加等待／memory** → B 實測、只一 operation／session、bounded progress transport；先重現正確性再評估 session 內 cache reuse，絕不跨 session 分享候選。
- **UI 斷線留下 worker／多個 session 消耗資源** → B 啟用前驗證 owner lease、cleanup、同時負載；本機容量不夠時回報 busy／不可用，不共享 Solver process 或調低搜尋規則。
- **無百分比／不承諾逾時秒數** → 真實階段訊息與 elapsed time；缺未知時間不補假值，效能限制需實際量測再訂。
- **父 package eager import 或 spawn 載入 desktop** → lazy export 與獨立 worker module；V6 在 fresh interpreter 驗證 transitive imports，不只查字串。
- **選裝依賴仍被桌面 build 打入／移除清單漏檔** → D8 以有／無 Web extra 的真實成品檢查及隔離副本移除驗證，B 加檔後重驗 V9；不以「同 repository」或「已 optional」推論自動隔離。

## 未決事項與就緒狀態（Open Questions）

產品方向已依本次指示確定，不再要求先挑舊版／新版 Solver。下列是可在既定邊界下收斂的實作值或外部依賴證據，不阻擋 A 的 contract／UI 設計：

1. B 最終執行的 `baseline_id`、Y05 原始 bytes hash、可用分區與正式結果的精確 mapping：相容性已完成，不再等上游 schema 修復；以當次 canonical context／現行主規格記錄，Adapter 映射仍須 integration tests。既有四區 input build 證據不保證合法 Solver 解。若正式資訊不足以完成原 MVP，停止 B 並回報，不降低驗收。
2. Streamlit 版本、支援的 polling／UI test mechanism 與刷新間隔：於 dependency 實作前驗證；只改 Presentation 及 execution transport，不重定義 rerun 契約。
3. 實際分區 runtime、peak memory、可承受 session 負載、lease／失聯清理期限：B 的效能／process gate 實測決定。目前不承諾硬逾時、取消按鈕或具體 SLA；若需要新增使用者操作，再先收斂其產品行為。
4. 正式 results 的詳細 diagnostics／位置標籤及長表格呈現：以已成立語意和必要診斷投影；不為展示便利自行制定共同區域或接點規則。

**狀態**：proposal、design、specs、tasks 已建立，D8／V9 切割條件維持；本次更新已完成的載入相容性與 D4 canonical 流程，不代表 A／B 已實作、移除／打包已測試，或正式 MVP 可驗收。正式 Runner／Adapter、Solver 合法成功、效能及隔離仍待實作驗證；本輪不修改程式、素材、主規格或其他 change。
