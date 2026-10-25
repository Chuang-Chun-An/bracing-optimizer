# Streamlit 支撐 Demo 實作任務

## 閱讀導航／實作前閱讀

- **P0 現在必讀（3 項）**：[proposal.md](proposal.md)「不變事項／In Scope／Out of Scope」；[design.md](design.md) D1、D5、D7；[spec](specs/streamlit-support-demo/spec.md)「展示階段不得取代正式 MVP」「展示資料必須明確標示且不得混入正式成果」。先確認 A 不是正式 MVP、案例不能改、求解不能降規。
- **P1 實作前閱讀**：只讀下表當前 task group 對應的 Decision／Requirement；每個 checkbox 已附驗證方式。所有 Requirement 名稱均指向本 change 的 [streamlit-support-demo spec](specs/streamlit-support-demo/spec.md)，V1～V9 指 design「驗證條件」。切割工作先讀 D8 及「Streamlit 必須是可選且可替換的介面」「完整移除 Demo 不得影響桌面與核心」「桌面發行包必須排除 Web Demo」；對應 1.4、4.4～4.7、11.5。
- **P2 需要時再讀**：正式 loader 讀 [project-input-row-schema](../../specs/project-input-row-schema/spec.md)、[project-schema-compatibility](../../specs/project-schema-compatibility/spec.md)、[member-elevation-persistence](../../specs/member-elevation-persistence/spec.md)；操作 gate 讀 [main-project-validation](../../specs/main-project-validation/spec.md)；正式 Adapter 讀 [support-common-regions](../../specs/support-common-regions/spec.md) 的 typed projection／來源識別及 [SOLVER.md](../../../docs/SOLVER.md) §5.7、§7.3。Waler 求解、DXF Review、保存／匯出與其他 change 實作可先跳過。

| Task group | 開始前閱讀 proposal | design | spec Requirement／驗證條件 |
| --- | --- | --- | --- |
| 1：A 基線與入口準備 | Impact／不變事項 | D1、D2、D6、D8 | 展示階段不得取代正式 MVP；Web 入口必須 headless 且保持桌面相容；Streamlit 必須是可選且可替換的介面；V2、V6、V9 |
| 2：A contract 與狀態 | 主要流程／What Changes | D3、D5 | Web 顯示契約必須獨立且唯讀；只有明確提交才能啟動求解；結果必須綁定來源與執行身分；Session 與運算狀態必須隔離；V3～V5 |
| 3：A 展示 UI | What Changes／Out of Scope | D1～D3 | 展示資料必須明確標示且不得混入正式成果；Demo 不得寫入工程狀態或擴張操作範圍；V1、V2 |
| 4：A headless／桌面相容／切割 | 不變事項／Impact／切割與打包 | D2、D6、D8 | Web 入口必須 headless 且保持桌面相容；Web 顯示契約必須獨立且唯讀；Streamlit 必須是可選且可替換的介面；完整移除 Demo 不得影響桌面與核心；桌面發行包必須排除 Web Demo；V2、V6、V9 |
| 5：A 里程碑 | 快速摘要／In Scope | D1、Migration Plan、V1～V6 | 展示階段不得取代正式 MVP；來源、rerun 與隔離 Requirements |
| 6：B 已完成相容性與當次基線確認 | 既有規格與其他 change 的相容性 | D4、D7 | 正式案例必須唯讀且先驗證再建立模型（正式 preparation／canonical scenarios）；有效分區必須由既有操作範圍檢查決定；V7 |
| 7：B canonical 唯讀來源與 gate | 主要流程／不變事項 | D2、D4、D7 | 正式案例必須唯讀且先驗證再建立模型（不 hydrate raw／不丟 metadata）；有效分區必須由既有操作範圍檢查決定；結果必須綁定來源與執行身分；V7 |
| 8：B Runner／Adapter | What Changes／不變事項 | D3、D4 | 正式求解必須沿用既有 Application 與預設政策；正式配置與診斷必須忠實呈現；求解失敗與未找到合法方案必須區別；V3、V8 |
| 9：B process 與正式接線 | 主要流程／效能風險 | D5、D6、D7 | Session 與運算狀態必須隔離；長時間執行必須可觀測且能釋放資源；只有明確提交才能啟動求解；V4～V6 |
| 10：B 真實驗收 | 主要流程／In Scope／不變事項 | D7、V3～V8 | 展示階段不得取代正式 MVP；正式求解、配置、唯讀、隔離與資源 Requirements |
| 11：文件／最終回歸 | Impact／Out of Scope | D8、Single Source of Truth、V1～V9 | 全部 Requirements；確認沒有以展示取代正式驗收，B 加檔後重驗可移除性／桌面成品隔離 |

## 執行界線與複核紀錄

本次只完成規劃，以下全部未勾選。第 1～5 組為可獨立開發的階段 A；第 6 組重新確認外部基線，第 7～9 組建立並測試 B 的接線，第 10 組通過 D7 B3～B5 後才可認定正式 backend 可用；第 11 組完成整個 change 的驗證。不能把 D7 的最終啟用條件誤當成所有 B 程式開始前就已通過的事實。

2026-10-23 唯讀複核：目前 Y05 為 schema 4，原始 bytes SHA-256 為 `26af7b226933e10b9f1f3d04339d31a931b0444bd37d351bf7099b28f6cdc004`。`ProjectSerializer.validate_for_load()` 通過；保留 `member_elevations` 與 `engineering_constraint_sources` 的 `ProjectDataModel` 經 `check_project()` 基本錯誤／警告均為 0；當次 `DXF-Z1`～`DXF-Z4` 通過 Support-zone readiness 與公開 builder，實體支撐數依序為 3／3／9／3；`DXF-Z5` 因 From→To 方向不一致被既有 readiness 阻擋。**未執行 Solver、未量測求解效能、未驗證 Web。** 這是工作樹快照證據，不能把 hash／區名／數量硬編成產品規則，也不能視為已核准 release baseline；實作前必須重查。

舊 proposal 的「進 Design 前選基線」已由使用者分階段決定與 design 收斂；不是待選產品方向。原 design 的 Streamlit 版本／刷新 API、runtime／memory／lease 值及正式欄位映射是實作選擇或驗證證據，依第 1、6、8～10 組收斂。若發現需改產品範圍、DTO 顯示語意、工程規則、案例或其他 change，停止相關 B 工作並回報，不以預設值、migration 或更換演算法繞過。

2026-10-25 切割增補：新增 1.4、4.4～4.7、11.5 及 V9；以下仍全部未執行。移除／build 只在精確路徑核對過的隔離 workspace 演練，不刪原工作樹、不清理既有 `dist/`／`build/`、不修改核心／案例。A 先驗證已建立檔案，B 新增 Runner／Adapter／worker 後於 11.2／11.5 重驗完整矩陣；不新增 Streamlit EXE 或雲端部署。本次不一併處理先前 review 的其他正式基線／任務排序問題。

2026-10-25 相容性更新：`support-schema3-project-loading` 已[封存](../archive/2026-10-25-support-schema3-project-loading/proposal.md)，21／21 任務完成且已同步主規格；不再把 schema mismatch 當作等待中的前置依賴。正式 loader 改用 `ProjectSerializer.prepare_for_load(raw_payload)` 的回傳值，validation-only `validate_for_load()` 不提供 canonical context。Web 不自訂適配、不改素材，也不把上游完成度勾到本 tasks。

本次重新唯讀檢查同一 Y05（原始 bytes SHA-256 仍為 `26af7b226933e10b9f1f3d04339d31a931b0444bd37d351bf7099b28f6cdc004`，source schema 4）：正式 prepare 成功；以 canonical input 及 `member_elevations`／`engineering_constraint_sources`／`support_design_settings`（有提供才原值傳入）建立 model，basic errors／warnings 均為 0；`DXF-Z1`～`DXF-Z4` input build 仍通過、實體數 3／3／9／3，`DXF-Z5` 仍為方向 readiness 阻擋。原檔及原 payload 未變，未執行 Solver。這只解除載入疑慮；Runner／Adapter、Web 接線與自動化整合測試、真實合法成功、效能／隔離／打包仍未完成，47 項任務保持未勾選。

## 1. 階段 A：確認基線與 Web 入口準備

- [ ] 1.1 複核本 change、AGENTS.md、目前 `presentation/__init__.py` exports 與 `tests/test_application_domain_boundaries.py`／`tests/test_interface_presentation.py`；記錄既有失敗及本次允許修改檔案，驗證後續 diff 不覆寫其他工作。（對應：headless／桌面相容；D2、D6；V2、V6）
- [ ] 1.2 在 `pyproject.toml` 與既有 lock 宣告獨立 optional Web dependency，核對所選 Streamlit 版本的 polling／AppTest 能力；以可重現環境驗證 Web extra 可用，且不安裝 Web extra 的桌面依賴解析／匯入仍成功。依既有環境管理方式執行，不把 Web 變成桌面必裝。（對應：headless／桌面相容；D6；V6）
- [ ] 1.3 建立 D2 的薄 `streamlit_app.py`、Web package 及明確 development composition 邊界，正式 provider 先維持 unavailable；以 import smoke 與啟動檢查證明階段 A 不初始化 Project／Solver、不接桌面 bootstrap。（對應：展示階段不得取代正式 MVP；D1、D2；V2、V6）
- [ ] 1.4 依 design D8 維護實際 Demo ownership／移除清單及兩個啟動入口的交付邊界，逐一列出已建立 source、專用測試／helpers、資源、`web` extra／lock 與說明；以檔案清單／dependency review 驗證沒有把共用核心、lazy import、桌面 assets 或共享套件列為移除目標，亦未讓 package root re-export Demo。（對應：Streamlit 必須是可選且可替換的介面、完整移除 Demo 不得影響桌面與核心；D2、D8；V9）

## 2. 階段 A：穩定 View Model 與 session controller

- [ ] 2.1 在 `application/support_demo_contracts.py` 定義 D3 的 immutable DTO／ports 與必要 identity 約束；新增 `tests/test_support_demo_contracts.py`，驗證 nested collections 不可變、未評估不補零、display 不可宣告 formal verdict、正式 completion 不接受缺少必要識別。（對應：Web 顯示契約必須獨立且唯讀、來源區分；D3；V1、V3）
- [ ] 2.2 在 `application/support_demo_session.py` 實作 explicit submit、running-before-start、poll／rerun 不 start、失敗後明確 retry；以 scripted execution fake 的呼叫次數測試證明重複 click／rerun 只啟動一次、running 第二次 submit／切區被拒絕。（對應：只有明確提交才能啟動求解；D5；V4）
- [ ] 2.3 加入來源／revision／baseline／zone／run identity 核對、完成後切區清除與來源切換重建 context；以 `tests/test_support_demo_session.py` 驗證 stale／跨來源／缺識別 completion 拒收、重複 completion 最多採納一次，清理舊 operation 不傷新 run。（對應：結果必須綁定來源與執行身分；D3、D5；V1、V4）
- [ ] 2.4 為 controller 加入 session 自有依賴與釋放邊界，不使用 module singleton／跨 session cache；以兩個 controller＋獨立 fake 測試互不共享狀態、錯誤、progress 與 close，並驗證 fake 僅供測試、不由正式 composition 載入。（對應：Session 與運算狀態必須隔離；D2、D5；V2、V5）

## 3. 階段 A：展示 provider 與共同 renderer

- [ ] 3.1 在 Web `display_data.py` 程式化建立 synthetic 配置、無配置、阻擋、錯誤、執行中樣式及長文字情境，直接輸出 DTO；測試 synthetic ID、preview／未評估 verdict 與無正式 hash，並阻擋 Y05 IO、Project／SupportPlan 建立及 Solver 呼叫。（對應：展示資料必須明確標示且不得混入正式成果；D1、D3；V1、V2）
- [ ] 3.2 在 `renderers.py` 完成來源標示、摘要、逐支 ordered pieces、複數 details、diagnostics 與無資料呈現；以 renderer／UI 測試驗證每個 panel 都有展示標示、展示數值可辨識、長列表不遺漏支撐、顯示不修改輸入 DTO。（對應：Web 顯示契約必須獨立且唯讀、正式配置與診斷必須忠實呈現的形狀；D3；V1、V3）
- [ ] 3.3 在 `app.py` 接上 scenario 選擇、「載入展示畫面」、session controller 與 unavailable 正式動作；以 Streamlit UI 測試驗證未明確載入前的空狀態、互動 rerun 不求解、執行中樣式無假百分比、沒有 upload／編輯／採用／save／export 控制項。（對應：展示來源、明確提交、操作範圍；D1、D5；V1、V4）
- [ ] 3.4 建立正式失敗／blocked 快照的 renderer 測試，不把它們放入 production 展示 provider 冒充真實 Solver；驗證錯誤清楚、不殘留舊成功、不自動切 display／retry，未知欄位失敗不發布局部成果。（對應：求解失敗與未找到合法方案必須區別、不得 fallback；D1、D4；V1、V3）

## 4. 階段 A：headless import、桌面相容與切割驗證

- [ ] 4.1 對 `presentation/__init__.py` 做必要的最小 lazy export mapping，不搬動既有 dialogs、不建立 wrapper；擴充既有 interface tests，驗證完整 `__all__`、原匯入方式、各 export 與 owner object identity，重複存取仍相同。（對應：Web 入口必須 headless 且保持桌面相容；D6；V6）
- [ ] 4.2 新增 `tests/test_support_demo_boundaries.py` 與 fresh-interpreter runtime import guard：阻擋 main／Tkinter／TkAgg，A 額外阻擋 Project／Solver 核心，並驗證桌面 path 在阻擋 Streamlit 時仍可匯入；不能只用字串搜尋證明。（對應：headless／桌面相容、UI 核心邊界；D2、D6；V2、V6）
- [ ] 4.3 擴充 architecture boundary tests，檢查 UI／renderer 不解析核心、Application DTO／controller 不依賴 Web／process／Infrastructure，Domain／Algorithms 無反向 UI 依賴；執行 `test_application_domain_boundaries` 與相關 `test_interface_presentation`／桌面 smoke，保留既有 assertions。（對應：Web 顯示契約必須獨立且唯讀、桌面相容；D2、D6；V2、V6）
- [ ] 4.4 擴充 `tests/test_support_demo_boundaries.py`：阻擋 Streamlit／Web Presentation 時，已建立的 Demo contract／controller 測試仍可執行；桌面及共用核心在阻擋整個 Demo imports 時仍正常，Web 缺依賴有指引且不自動安裝／啟動 Tk／求解。驗證 framework-neutral 邊界，不建立另一套 UI；B 完成後納入 Runner／Adapter／worker。（對應：Streamlit 必須是可選且可替換的介面；D8；V9）
- [ ] 4.5 在不含 Web extra 的隔離環境，以既有 `SupportSolver.spec` 執行桌面真實 build、相關既有 tests 與成品啟動；於 `tests/test_support_demo_distribution.py` 或等價程序檢查 build analysis／module archive／resources 不含 Streamlit、Demo modules、啟動器及展示資源，同時核對正式 release assets allowlist。記錄命令／環境／結果，不能只以 import 成功或套件清單代替。（對應：桌面發行包必須排除 Web Demo；D8；V9）
- [ ] 4.6 在已選裝 Web extra、Demo source 存在的另一隔離 build 環境重做 4.5 的內容及成品 smoke；若工具自動收集 Web，僅於桌面 build 設定做必要明確排除，驗證有／無 extra 的成品皆維持相同排除／保留邊界，且未改 Solver／桌面 public API。（對應：桌面發行包必須排除 Web Demo；D8；V9）
- [ ] 4.7 建立由副本外測試 harness 驅動的完整移除演練：在核對絕對路徑位於專用隔離 workspace 後，依精確清單移除 Demo source／附屬物／Web 宣告並更新副本 lock，使用無 Web 專用依賴的環境執行既有桌面相關 tests、build 及成品 smoke。驗證無原 repository／editable install／PYTHONPATH 洩漏、無需改桌面或核心 source／assertions、原工作樹與案例 bytes 未變；保留失敗證據，不以廣泛 glob 刪檔、skip 或 core stub 過關。（對應：完整移除 Demo 不得影響桌面與核心、桌面發行包必須排除 Web Demo；D8；V9）

## 5. 階段 A：獨立里程碑驗證

- [ ] 5.1 執行第 2～4 組測試及階段 A Web UI integration，涵蓋展示來源、未評估、重複 rerun、切 scenario、兩個 session fake 及失敗畫面；交付測試命令與結果，所有顯示都不得被視為真實最佳化。（對應：展示階段不得取代正式 MVP；D1；V1～V6 的 A 範圍）
- [ ] 5.2 在 README／使用說明新增 development-only 展示啟動方式與「未串接正式求解」限制；從非 repository cwd 啟動檢查薄入口不依賴個人絕對路徑，並以 UI smoke 對照文件。（對應：展示來源、headless、範圍；D1、D2、D6；V1、V6）
- [ ] 5.3 Review 階段 A diff，確認沒有更動 Y05、Domain／Solver 規則、其他 Change 或桌面流程；記錄 A 完成但 B／正式 MVP 仍未完成，驗證本 tasks 第 6～11 組不能因 A 通過而提前勾選。（對應：展示階段不得取代正式 MVP、Demo 不得寫入工程狀態或擴張操作範圍；D7；V7、V8）

## 6. 階段 B：沿用已完成相容性並確認當次正式基線

- [ ] 6.1 沿用已完成且同步的 schema 3 相容性，以及當時正式的設計分區、結果歷史、雙 Jack／RequiredJoints／投影比較主規格，核對 `prepare_for_load()` 與既有 use-case API；在 design D4／D7 記錄正式 baseline 與映射，不等待／重做上游 Change、不改其他 artifacts，驗證沒有把歷史 common-region 語意當現行全 pair 投影。（對應：正式案例驗證、忠實呈現；D4、D7 B1；V3、V7）
- [ ] 6.2 對當時核准的 Y05 原始 bytes 取 hash，以 `prepare_for_load()` 回傳的 canonical payload 建立完整 metadata context，再執行 `check_project()` 與 `SupportInputBuilder().build_zone(model, zone)`；交付原始 hash／baseline／canonical 來源／各區 readiness 與 input build 證據，不以固定區名作規則。既有複核已通過四區，但正式 Runner 必須重現；若工程 gate 失敗回報具體原因，不說成 schema mismatch、不改案例或放寬規則。（對應：正式案例必須唯讀且先驗證再建立模型、有效分區；D7 B2；V7）
- [ ] 6.3 核對正式 diagnostics／plural facts／typed comparison 是否足以完成原 MVP，將 precise mapping 與 baseline identity 來源記入 design；以欄位對照及小型公開契約測試確認可轉換，必要資訊缺失時停下回報，不建立猜測兼容分支。（對應：正式配置與診斷必須忠實呈現；D3、D4、D7 B3；V3）

## 7. 階段 B：canonical 唯讀來源、完整 context 與操作 gate

- [ ] 7.1 在 `infrastructure/support_demo_case_repository.py` 實作固定 Y05 allowlist、路徑定位、原始 bytes snapshot／hash，委派 `ProjectSerializer.prepare_for_load()` 並透過 immutable snapshot 傳遞其 canonical 回傳值，不呼叫 `load_project(repair=True)`。新增 repository tests，驗證合法 schema 3 沿既有適配、schema 4／5 缺欄／非法 metadata 拒絕、任意路徑拒絕、失敗在 hydration 前停止；raw payload／檔案不變，無 Web 自訂轉換／修復／asset copy。schema 3 測試重用既有核准測試資料或程式化小型模型，不新增 Project 副本或 Web 上傳功能。（對應：正式案例必須唯讀且先驗證再建立模型；D2、D4；V7）
- [ ] 7.2 在 `application/support_demo_runner.py` 只接收 canonical snapshot，以其中 `input_data` 呼叫 `ProjectDataModel.from_case_data()`，完整傳入其 `member_elevations`／`engineering_constraint_sources`／`support_design_settings`；以 raw 與 prepared rows 不同的替身及參數捕捉測試證明 hydration 只用 prepare 回傳值，僅執行 validation-only API 不足以繼續。涵蓋 metadata 缺省／存在／非法、設計設定未選型式仍保留 readiness、缺高程不補零，不能漏傳設定切回 legacy；不採用舊歷史成果作本輪 completion。（對應：canonical／完整 context 與 UI 邊界；D2、D4；V2、V7）
- [ ] 7.3 用 `check_project()`／`CalculationOperation.SUPPORT_ZONE` 與公開 `SupportInputBuilder.build_zone()` 產生 catalog 及提交前閘門；新增 `tests/test_support_demo_runner.py`，涵蓋全案 basic error 阻擋、warning 不阻擋、其他區／僅 Waler readiness 不阻擋本區、本區無效／無有效區／偽造區號拒絕，以及已支援案例 persisted 載入成功但缺高程仍阻擋求解。驗證不以相容成功解鎖工程 gate，未通過前不 spawn／建候選 cache。（對應：有效分區必須由既有操作範圍檢查決定、載入不等於可求解；D4；V7）
- [ ] 7.4 綁定 catalog／request 的同一 canonical snapshot、原始 asset bytes hash 與正式 baseline；測試 canonical 重序列化不改 source revision、原檔 bytes 真正改變即失效、相同 schema 但新 revision／baseline、stale catalog 或 source 不符均拒絕或重新 prepare，確保 start 不另讀其他版本或 hydrate raw。（對應：結果必須綁定來源與執行身分、canonical 唯一輸入；D3～D5；V4、V7）

## 8. 階段 B：重用 use case 與正式結果 Adapter

- [ ] 8.1 由 Runner 使用正式 Support defaults 建立 `OptimizeSupportZoneRequest` 並呼叫 `OptimizeSupportZone.execute()`，每次 fresh cache、捨棄 cache updates、不採用成果；以 use-case spy 驗證 input／參數來源、呼叫次數、無 Web 調參與無桌面 callback，並保留既有 use-case regression。（對應：正式求解必須沿用既有 Application 與預設政策；D4；V7、V8）
- [ ] 8.2 在 `application/support_demo_result_adapter.py` 實作正式 result＋validated context → immutable ResultVM；新增 `tests/test_support_demo_result_adapter.py`，用程式化小型正式結果驗證全部 physical members、shared lanes、ordered pieces、Gap／score／valid、複數 Jack／Joint details 與 comparison provenance 精度不變，禁止 evaluator／scoring 重算。（對應：正式配置與診斷必須忠實呈現；D3、D4；V3）
- [ ] 8.3 完成 no-legal、invalid fallback、required-joint 無 solution、projection numeric not-evaluable、例外與 adapter_contract_mismatch 的語意投影；以針對各正式 diagnostics 的測試驗證不宣稱證明無解、不補零／scalar fallback、不發布局部結果、未評估不轉合法。（對應：求解失敗與未找到合法方案必須區別、忠實呈現；D4；V1、V3）
- [ ] 8.4 測試 Adapter 不改原 result／model、不讀取 Y05 保存歷史成果作 completion，且正式 ResultVM 的 source／run／zone／revision／baseline 一致；未知必要契約直接失敗並保留原因，沒有 display fallback。（對應：唯讀、執行身分與來源隔離；D3、D4；V1、V3、V7）

## 9. 階段 B：獨立 process、進度與正式 UI 接線

- [ ] 9.1 在 `infrastructure/support_demo_execution.py` 實作每次 operation 獨立 spawn worker 與 session 自有 execution adapter，worker 僅透過 headless Runner 呼叫既有 use case、以 by-value 訊息返回；以 Windows spawn integration 驗證沒有 main／Tk／Web import、module singleton executor 或共享候選 cache。（對應：Session 與運算狀態必須隔離、headless；D5、D6；V5、V6）
- [ ] 9.2 實作 bounded progress／completion transport、所選 Streamlit 支援的週期 polling 與 elapsed 顯示；以 transport／UI 測試驗證大量進度不無界堆積、不 busy loop、不假百分比，多次刷新不再次 start，terminal event 不遺失。（對應：長時間執行必須可觀測且能釋放資源、明確提交；D5；V4、V5）
- [ ] 9.3 實作正常／啟動失敗／worker crash 的 close／join／transport 清理，以及 owner heartbeat／lease；以 fake clock 和真實短命 process 測試驗證期限後回收、不留 orphan、不發布 partial output，不依賴必定存在的 disconnect callback。（對應：長時間執行必須可觀測且能釋放資源；D5；V5）
- [ ] 9.4 將正式 composition 注入唯讀 repository／Runner／Adapter／execution adapter，UI 接上 catalog、明確 start／poll；以 UI integration 驗證正式預設入口不載入展示 provider、running 停用切區、失敗不 retry／fallback、來源切換重建 controller、stale completion 不誤套。（對應：來源區別、rerun 與執行身分；D1、D5；V1、V4）
- [ ] 9.5 新增 `tests/test_support_demo_execution.py` 的兩 session 並行 integration：用可觀測的獨立 worker context 檢查不同 PID、Project／cache／logger／random／訊息不串流，一方 close／crash 不影響另一方；補正式入口 fresh-interpreter guard 並在可用 Linux 環境驗證 headless spawn smoke，環境不可用時明列未驗證，不宣稱可雲端部署。（對應：隔離、headless；D5、D6；V5、V6）

## 10. 階段 B：真實 Y05 驗收與啟用證據

- [ ] 10.1 建立 opt-in 真實 Y05 integration，以動態通過 gate 的分區真實執行既有預設、cold cache use case，至少取得一個合法成功並核對 UI summary／全部配置／diagnostics 與原 output；記錄命令、hash、baseline、policy identity／參數、區號及結果，fake／input build 不計入；無合法成功則回報 gate 未過，不改素材／Solver。（對應：展示階段不得取代正式 MVP、正式求解與忠實呈現；D7 B5；V8）
- [ ] 10.2 以同一正式基線量測 spawn startup、cold solve runtime、peak memory、兩 session 並行與 owner 失聯清理；將本機容量、poll／lease 設定依據與限制寫入 design／驗收紀錄，超出能力則阻擋正式啟用，不偷偷共用 worker 或調低搜尋。（對應：長時間執行必須可觀測且能釋放資源、隔離；D7 B4；V5、V8）
- [ ] 10.3 執行正式 blocked／無合法方案／invalid fallback／數值不可評估／worker 失敗／Adapter mismatch 顯示測試；錯誤可由小型測試輸入或 fault injection 製造，但不得改正式 Y05 或稱為真實 Y05 成功證據；驗證所有失敗原因與狀態不混淆。（對應：求解失敗與未找到合法方案必須區別；D4；V1、V3、V8）
- [ ] 10.4 對完整載入、求解、rerun、切區、失敗及 session 釋放前後比對 Y05／managed DXF bytes hash、來源目錄清單與既有 committed state；確認無 Project copy／旁檔／dirty／保存 metadata／adoption 寫入，並檢查 UI 沒有範圍外動作。（對應：Demo 不得寫入工程狀態或擴張操作範圍；D4、Single Source of Truth；V7）

## 11. 文件、最終回歸與 OpenSpec implementation verification

- [ ] 11.1 完成正式驗證後更新 README 與必要 Architecture／Workflow 段落，區分展示／正式啟動方式、optional extra、session owner、唯讀及本機限制，補上 D8 最終實際移除清單及桌面／Web 分開的安裝交付指令；核對文件指令與 UI smoke，僅把已驗證行為寫為既定事實，不改 Domain／Solver 規則文件以宣稱新規則。（對應：全部產品邊界及切割 Requirements；D2、D5、D6、D8；V1、V2、V6、V9）
- [ ] 11.2 執行所有新增 focused tests、Application／Domain boundary、presentation API／桌面 workflow、Project persistence／validation／builder、OptimizeSupportZone 與 Support Solver 相關 regression，再依影響擴大 unittest suite；B 全部專用檔案加入後重跑 4.4～4.7 的 framework-neutral／有無 extra／完整移除／真實成品矩陣。逐項記錄命令與結果，分開標示 opt-in 真實測試，無 Solver／正式 integration 或打包證據不得僅以快速測試結束。（對應：全部 Requirements；V1～V9）
- [ ] 11.3 依 `openspec-verify-change` 逐項對照本 spec Scenarios、design V1～V9、proposal scope 及完成任務；交付遺漏／衝突 review，確認正式合法成功、預設一致、唯讀、session 隔離、桌面相容、完整可移除及桌面成品隔離均有實測證據，未過 gate 不勾完成／不 archive。（對應：展示階段不得取代正式 MVP、切割 Requirements；D7、D8；V1～V9）
- [ ] 11.4 執行 `openspec validate add-streamlit-support-demo --type change --strict`、文件連結及 diff review；驗證沒有不相關修改、未覆寫使用者工作、未修改其他 Change／assets／工程規則，列出仍未解限制，待實作與驗證真正完成後才進行後續 sync／archive。（對應：全部範圍與相容性要求；V1～V9）
- [ ] 11.5 最終核對 D8 移除清單與實際檔案／依賴、4.4～4.7 及 11.2 的 B 重驗證據均一致；交付可重跑命令、清單及桌面成品排除檢查結果，確認未誤刪共享依賴／正式案例、沒有原工作樹變動，也沒有把 Streamlit EXE／雲端交付寫成已支援。任一 build／smoke 未完成即明列未驗證，不宣稱可移除或打包驗收完成。（對應：三項切割 Requirements；D8；V9）
