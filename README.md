# Support Distribution UV

開挖工程圍令與支撐配置、DXF 幾何匯入、材料統計及成果輸出的 Windows 桌面工具。

README 是 repository 入口與閱讀地圖。工程規則、Solver 細節、runtime workflow 與精確需求分別由專責文件維護；本文件不再逐一鏡像所有 class、function 或 call graph。

更新日期：2026-10-25

## 1. 快速開始

需求：

- Windows 10／11
- Python 3.12 以上
- Tkinter／Tcl／Tk
- `uv`

安裝並執行：

```powershell
uv sync --group dev
.\.venv\Scripts\python.exe .\main.py
```

執行全部測試：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

建立 Windows onedir 成品：

```powershell
.\.venv\Scripts\pyinstaller.exe --noconfirm --clean .\SupportSolver.spec
```

輸出位於 `dist/SupportOptimizer/`。`SupportSolver.spec` 會一併放入執行所需的 `data/`、`picture/`、`assets/dxf/`、`assets/software_history.json`、`cad_builder.lsp`、`sample_dxf/` 下固定五份使用者 DXF 素材（含 `Y05第三層支撐平面圖.dxf`），以及 `project_cases/` 下的 `Y05車站第一層支撐`、`Y29車站第一層支撐`。每個預置 Project 初始只含 `project.json` 與 `source/source.dxf`，不附 `project.json.bak`。`software_history.json` 只投影 `docs/DEVELOPMENT_HISTORY.md` 的起始歷史紀錄；正式包不附其他 Project、完整開發歷程文件、測試案例或測試 fixtures。

Repository 內可驗證上述檔案、命令與 Python dependency 設定；Windows、Tkinter、progeCAD 及 PyInstaller 成品的實際可用性仍需在目標電腦確認。

## 2. 文件與真相來源

遇到不一致時，先依資訊類型找對應 owner，不以 README 覆蓋專責文件。

| 位置 | 責任 |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Agent 工作方式、閱讀順序、架構與驗證規則 |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | 模組責任、依賴方向、state ownership 與已接受的架構例外 |
| [`docs/DOMAIN.md`](docs/DOMAIN.md) | 工程名詞、正式工程規則、Solver Preference、Temporary Heuristic 與 domain gaps |
| [`docs/SOLVER.md`](docs/SOLVER.md) | Support／Waler 搜尋、評分、候選保留、診斷與限制 |
| [`docs/WORKFLOW.md`](docs/WORKFLOW.md) | Runtime state、commit／rollback、結果生命週期、Project 與輸出流程 |
| [`openspec/specs/`](openspec/specs) | 已成立 capability 的精確 requirement 與 scenario |
| [`openspec/changes/`](openspec/changes) | 進行中 change 的 proposal、design、delta spec 與 tasks |
| [`openspec/changes/archive/`](openspec/changes/archive) | 已完成 change 的決策與驗證紀錄；不是現行行為的優先來源 |
| [`docs/DEVELOPMENT_HISTORY.md`](docs/DEVELOPMENT_HISTORY.md) | 已完成變更的歷程摘要；不作為現行規格 |

建議閱讀順序：

```text
AGENTS.md
  ↓
README.md
  ↓
docs/ARCHITECTURE.md
  ↓
依任務選讀 docs/DOMAIN.md、docs/SOLVER.md、docs/WORKFLOW.md
  ↓
相關 openspec/specs/<capability>/spec.md
  ↓
若有 active change，再讀 proposal → design → 相關 delta spec → tasks
  ↓
受影響的程式與測試
```

OpenSpec change 完成並驗證後，只有確實改變長期真相時才更新四份長期文件。Archive 保留當時的決策脈絡，不應被當成新的 active requirement。

## 3. 系統做什麼

### 3.1 圍令配置最佳化

系統依 Waler 幾何、支撐與斜撐連接位置、材料規格、可購買料長、庫存及使用者設定的短／中／長段比例，搜尋前五名合法方案。

Waler 的正式工程邊界與評分政策以 [`docs/DOMAIN.md`](docs/DOMAIN.md) 與 [`docs/SOLVER.md`](docs/SOLVER.md) 為準。自動 Solver 與人工方案編輯共用 `bracing_optimizer.algorithms.wales.evaluate_waler_plan()`，避免合法性、評分或 breakdown 出現兩套算法。

### 3.2 支撐配置最佳化

系統先為各 Strut 產生 Steel、Jack 與 Shim 的候選排列，再考量分區、相鄰支撐與雙路支撐關係，建立全域方案。

Column 與 Beam 在 Project 中以各 Strut 上的 station 保存。雙路支撐仍是兩支實體 Strut；只有正式接受且符合工程條件的 pair 才共享 ordered pieces 與相關衍生效果。

### 3.3 DXF 匯入與 Review

`dxf_import/` 是獨立子系統，負責：

- 讀取 DXF 並將 geometry 正規化到 WCS。
- 依使用者指定的圖層角色辨識 Waler、Strut、Brace、Column、Beam 與 CornerBrace。
- 顯示 Review problems、來源 provenance 與可採用的人工決策。
- 在修改工具輸入距起點 mm 切割正式圍令，並可依後做先取消還原；檢核規則見 [`docs/DOMAIN.md` §5.1](docs/DOMAIN.md)。
- 在原來源組內辨識雙圍令，保留兩支實體；「雙路支撐／雙圍令」設定以兩個頁籤共同套用，可解除自動雙圍令配對。共用排列、個別規格與後期驗證規則見 [`docs/DOMAIN.md` §5.5](docs/DOMAIN.md)。
- 在完成前驗證 blocking problems、工程關聯及使用者確認。
- 將確認後的工程資料投影到 Current Project。

DXF Review 的精確規則分散在對應的 [`openspec/specs/`](openspec/specs) capabilities；不要只依 README 推斷辨識門檻。

### 3.4 CAD 半自動輸入

`cad_builder.lsp` 提供 progeCAD 端的點選指令。LSP 會把 UCS 選點轉為 WCS，再寫入 TEMP JSON event；`bracing_optimizer/infrastructure/cad_builder.py` 讀取並映射成 Project row，Main 再以既有 validation 與 input-change lifecycle 採用。

CAD Builder 是補充輸入方式，沒有獨立正式 GUI。Current Project 與 DXF Review 仍由主程式管理。

### 3.5 結果與輸出

程式可以：

- 單支圍令／支撐以最多五個候選及圖塊預覽選一案；每次採用累積為可切換的構件方案歷史。
- 人工編輯已產生的 Waler／Support 方案並立即重算合法性與 score。
- 在 Matplotlib preview 顯示 Project geometry 與可見 Solver results。
- 依目前可見方案產生材料統計。
- 匯出 Excel 材料明細與彙總。
- 匯出 PNG／JPEG 完整預覽。
- 匯出乾淨的 R2018 DXF 成果檔。

DWG 與 PDF 目前沒有原生輸出。

## 4. 架構概覽

```text
Presentation
  main.py + bracing_optimizer/presentation/
        │
        ▼
Application
  project workflow、editing use cases、validation、solver input、result model
        │                         │
        ▼                         ▼
Domain                       Algorithms
  engineering entities       Support / Waler optimization
  material policies          search / scoring / evaluation

Infrastructure
  project persistence、CAD、DXF result、Excel、inventory files

DXF Import Subsystem
  models、geometry、recognition、validation、workflow、dialog
```

主要依賴原則：

```text
Presentation → Application → Domain
Application  → Algorithms
Infrastructure 實作 Application／Domain 所需的外部邊界
```

Domain 與 Algorithms 不依賴 Tkinter。Infrastructure 不定義核心工程規則。DXF 子系統維持自己的 models、geometry、recognition、validation、workflow 與 dialog 邊界。

完整責任與已接受例外見 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)。

## 5. 主要資料流

### 5.1 手動輸入與求解

```text
UI table edit
  → Application validation / staged editing
  → ProjectDataModel
  → SolverInputBuilder
  → OptimizeWaler / OptimizeSupportZone
  → Algorithms
  → ProjectResultModel
  → Preview / material summary / export
```

### 5.2 DXF 匯入

```text
DXF file
  → immutable source geometry / WCS normalization
  → recognition + validation
  → DXF Review workflow
  → user confirmation / manual decisions
  → Project rows
  → Current Project
```

### 5.3 Project 儲存與開啟

```text
Current Project + results + DXF state
  → ProjectService
  → ProjectSerializer / DxfAssetManager
  → project.json + optional source/source.dxf
```

Persistence 採 temporary write、重新讀取／驗證及 atomic replace。細節見 [`docs/WORKFLOW.md`](docs/WORKFLOW.md)。

## 6. 主畫面

主視窗左側有三個 workspace，右側是 Matplotlib preview，下方是隨目前區域切換的操作列。

### 6.1 工程配置

子頁籤：

- 支撐
- 圍令
- 斜撐
- DXF 匯入
- CAD 匯入

Project 的新增、開啟、儲存、另存與 DXF 重新連結由主選單及 toolbar 提供。「說明 → 軟體資訊」可隨時查看 SupportOptimizer 的版本、作者與唯讀的起始開發歷程，不需要先建立或開啟 Project。

選取支撐後，可在主畫面詳細設定直接填三組「斷點位置／Jack 側別」。位置以整數 mm 從 FromWaler 起算；「不限」仍要求該位置成為接點，「以內／以外」只限制該點所在柱間區域的完整 Jack。空位置表示未啟用。三組一次套用，Enter 套用、Esc 還原；各支自行指定，不自動要求相鄰內外交替。

### 6.2 材料設定

子頁籤：

- 材料規格
- 機料庫存

Material Spec definition 的 rename、Usage 修改與刪除由 `bracing_optimizer/application/material_spec_editing.py` staging。Application 驗證引用、同步受影響 rows 並計算 result／cache effects；Main 只負責對話、採用 staged state 與畫面更新。

### 6.3 分析結果

直接提供五個同層頁籤：「構件總覽」「計算紀錄」「材料統計」「Solver 診斷」「成果匯出」，初次進入預設構件總覽。兩個結果歷史頁共用目前組合的驗證、明細與範圍資訊。

構件總覽可逐支選用歷史方案；計算紀錄只預覽，明確按「選用此批方案」才整批切換。換頁與選取列不改配置或執行驗證；材料統計、右側正式預覽與匯出仍依目前正式選用方案。

## 7. Domain 與 Solver 規則摘要

本節只列常用入口，完整規則以 [`docs/DOMAIN.md`](docs/DOMAIN.md)、[`docs/SOLVER.md`](docs/SOLVER.md) 及相關 main spec 為準。

### 7.1 Waler

- RC Waler 保留幾何與 Support 連接語意，但不進入鋼圍令材料分段最佳化。
- Non-RC Waler 的 segment 必須符合該 Usage／Material Spec 可購買料長。
- Waler 不使用 Shim 或 adjustment block。
- 鋼材總長必須位於 `required_length - 200 mm` 到 `required_length` 的閉區間。
- 自動 Solver 與人工編輯共用 `evaluate_waler_plan()` 的 hard issues、庫存／採購資料、ratio、score 與 breakdown。

### 7.2 Support Shim 與 joint

- 每個 ordered layout 可有零塊或一塊非零 Shim；`shim = 0` 表示沒有 Shim piece。
- Steel／Steel 時，Shim 必須與唯一 Jack 相鄰。
- 一端為 RC 時，Shim 位於該 RC terminal；兩端皆 RC 時可位於任一 terminal。
- Waler 類型缺失、空白或無法辨識時，Shim 規則視為 Steel。
- Strut 兩端各 `1600 mm` 的 material-joint exclusion 只有一個例外：RC terminal Shim 與朝內第一段 Steel 的 boundary，可忽略同一 RC 端的 exclusion。
- 該例外不適用 Shim／Jack、其他 joints，也不解除 Column `±830 mm` 或 Beam `±550 mm` exclusion。

### 7.3 Material Spec、庫存與比例

- Material Spec 可留空；系統不因空白而拒絕求解。
- 預設 `data/inventory.json` 的每列 Qty 目前都是 `99`，使用者可以依實際庫存修改。
- Material Spec 空白時，系統另依該 Usage 的可用料長建立暫時 fallback，每種料長視為 `99` 根；這不等同於預設 inventory row。
- Waler 自動 Solver 與人工方案編輯都使用目前 Inventory Qty 進行庫存／採購評估。人工方案需求超過 Qty 時會顯示「庫存不足（會以購買數計入分數）」；庫存不足不會使可購買料長變成非法。
- Support 目前只使用符合 Usage／Material Spec 的 purchasable lengths；Inventory Qty 與 purchase quantity 尚未進入 Support score。
- Support 與 Waler 的 Short／Mid／Long ratio 分開設定，不共用比例；ratio 只影響 scoring 與結果排序，不是工程 hard constraint。
- 預設資料的 Qty `99`、空白 Material Spec fallback 與比例政策都是暫時執行策略；未來接上可靠庫存系統後可重新評估。

## 8. Project 與資料契約

### 8.1 Current Project schema

正式 Project 使用 `schema_version: 6`，成果維持 `result.format_version: 1`。主要資料位於 `input_data`：

- `walers`
- `struts`
- `braces`
- `inventory`
- `material_specs`

每個 table 的現行 row 欄位由 `bracing_optimizer/application/project_data.py` 定義；Waler 新增字串 `SharedLayoutGroup`，與 Strut 同名組號分屬不同命名空間。雙圍令各保留一份實體成果，共同求解、採用、歷史選用及 Editor 以兩支為操作範圍，各自 Gap 可不同。成果以逐構件 `plan_records`、採用 `batches`、唯一 `selected_plan_ids` 及 `current_validation` 保存；完整 actual pieces 是排列的唯一真相。歷史來源中的柱位、共構或材料快照不必與目前輸入相同，當前合法性由結果驗證判斷。載入不執行工程重驗。

雙 Jack 間至少一段可購買 Steel。DXF 新支撐的 Zoning 留白，由使用者依設計圖指定。普通同組支撐可長短不同、兩端錯開或完全無重疊，仍須符合5°方向範圍、From→To同向與既有橫向排序。每支依自己的局部目標區域求解，不建立共同柱列／區域對應；幾何相鄰units的全部physical Jack pairs都按現場中心沿共同支撐方向的投影間距檢查≥500 mm，區域不同亦比較。完整評估只有無neighbor或某側零實際Jack才沒有適用距離。雙路仍共用局部排列，對外分別比較兩lane實際位置；人工不套自動target gate，Save／Open不重算新規則。

每次單支明確套用或全區成功採用都新增一個批次，涵蓋構件的新方案直接勾選，舊案保留。人工修改覆寫原 plan／batch，不增加歷史。結果頁提供「構件總覽」「計算紀錄」；改勾選只把組合標待驗證，實質輸入修改保留全部方案與勾選並把全部判定標待驗證。只有新成果加入及「結果驗證」按鈕執行完整驗證，包含未勾歷史與目前跨入口組合。真正刪除構件才移除其全部歷史；改名轉移引用。

Excel、DXF、圖片及材料摘要沿同一份目前選用／狀態投影。待驗證、不合法、未完成及無法驗證皆可附狀態輸出；缺少中間構件時不補材料、不跨越比較。DXF 按實際材料長度繪製，不替不合長度的排列縮放或修補。舊 projected-spacing／common-regions 證據只保留為來源，不充當目前合法性的證明。

schema 4／5 的 Strut row 另含 `RequiredJoints`，固定三筆 `{"position": null, "jack_side": "any"}` 物件；啟用位置為正整數且小於正式支撐長度，側別為 `any／inside／outside`。槽位順序及位置／側別配對原樣保存。schema 4／5 缺少此欄位仍拒絕；明確 schema 3 的原版 row 則在載入邊界轉成三個空槽，表示舊案未指定斷點。接點用 Steel／Jack／Shim 累積長度精確判斷，至少一側為 Steel；Gap 不移動接點。目前尺寸下 4780 mm 等已證明不可達位置可保存設定，但自動求解會先警告並停止。完整規格及驗證見 [add-required-support-joints](openspec/changes/archive/2026-10-17-add-required-support-joints/tasks.md)。

### 8.2 版本相容政策

- 明確整數 `schema_version: 3` 支援已知原版結構：`TargetJackRegion` 轉成單 Jack 與原目標區域陣列，建立未指定斷點的三個空槽，舊支撐／圍令全部保存方案轉入現行歷史；原材料排列、可解析來源／選用及整案原時間保留。已是完整較新結構的舊標籤檔仍可讀。
- schema 3 缺高程保持未設定；缺設計設定保持 legacy 自由 Zoning／逐支材料模式，不補零、不猜建型式。檢視、保存與依現行規則匯出可用，重新計算仍須通過原工程／高程 gate。
- 已知 schema 3／4／5 僅替合法舊 Waler row 補缺少的空 `SharedLayoutGroup`，schema 3 先走原限定轉換；current 缺欄或非字串拒絕。其他較舊或缺版本標籤維持原「內容已符合支援結構」政策；不轉換 Beam1／Column1 等未明定欄位，不修其他壞欄位或以舊版本標籤偽降版。
- 相容 schema 4 成果在記憶體轉成逐構件歷史。`retained_design_source v1` 先通過原跨容器 shared 完整性檢查，再依相同 set_id 聚為同一既有批次，不按目前分區拆批。
- 舊多選保留所有方案並標為待解衝突；使用者明確選用後解除，不代選。舊 verdict 一律待驗證，不重算或更動排列。
- Schema 5 不再寫入 retained source；`support_design_settings v1`、Review 自有清冊及原 ID 原樣保留。
- 開啟不改原檔、不因適配而 dirty；只有成功 Save／Save As 寫入 schema 6，沿原備份及交易式替換保護。
- 高於 6 的 Project 拒絕開啟。非整數、bool、null 或非正版本拒絕；壞引用、未知成果版本及非有限材料資料亦拒絕。

目前成果歷史契約見 [成果歷史與驗證 change](openspec/changes/archive/2026-10-24-unify-result-history-and-validation/proposal.md)；雙圍令欄位及相容性見 [雙圍令 change](openspec/changes/archive/2026-11-06-add-double-waler-shared-layout/proposal.md)，其餘輸入仍依既有主規格與 Domain 文件。不提供通用舊 row 升級工具。

### 8.3 Project 資料夾

`project_cases/` 是應用程式的可寫使用者資料目錄。Source run 或測試環境會在需要時建立空目錄；正式 onedir 發行包則從 tracked `assets/project_cases/` 精確預置 `Y05車站第一層支撐` 與 `Y29車站第一層支撐`。兩案初始沒有 `project.json.bak`，開啟後可像一般 Project 儲存、另存或刪除；儲存既有 Project 時才由 persistence 建立 `.bak`，刪除後不會在下次啟動自動補回。

```text
project_cases/
└─ <ProjectName>/
   ├─ project.json
   ├─ project.json.bak
   └─ source/
      └─ source.dxf   # 有可管理來源時建立
```

`project.json` 是正式資料；managed DXF copy、外部 source path、fingerprint 與 workflow state 由 persistence／ProjectService 管理。

## 9. 輸出

### 9.1 Excel

Excel 只匯出目前可見且每個構件唯一的方案，包含材料明細與材料彙總。輸出先寫 temporary workbook、重新讀取驗證，再替換 destination。

### 9.2 圖片

Preview 可匯出 PNG／JPEG。輸出會重建完整圖面，不依賴目前縮放視窗的裁切範圍。

### 9.3 DXF 成果

DXF Result Export 只依 `dxf_import_state` 是否存在判斷模式：

| 模式 | 條件 | 內容 |
|---|---|---|
| `source-backed` | `dxf_import_state` 存在且不是 `None` | 使用保存的 Project → WCS metadata，輸出 Project geometry、Solver results 及可用背景 |
| `result-only` | 欄位不存在或值為 `None` | 將 Project 座標直接視為圖面座標，只輸出實際存在的 Solver result layers |

空 Mapping `{}` 或不完整 state 屬於 source-backed 座標錯誤，不會 fallback 到 result-only。

手動建立、沒有 DXF Project state 的 Project 可以輸出 result-only DXF。此模式不建立背景或 `SD_PROJECT_*` layers；檔案沒有來源圖面的定位資訊，合併到其他圖面時由使用者自行定位。

兩種模式都建立新的 R2018／毫米 DXF，不修改原始來源檔。Temporary DXF 會重新讀取並通過 audit、座標、圖層、成果數量、block 與 reference validation 後才替換 destination。

精確契約見 [`openspec/specs/dxf-result-export/spec.md`](openspec/specs/dxf-result-export/spec.md)。

## 10. Repository 結構與主要入口

```text
support_distribution_uv/
├─ main.py                         # Tkinter 主程式入口
├─ bracing_optimizer/
│  ├─ domain/                      # 工程 entities 與共用材料規則
│  ├─ algorithms/                  # Support／Waler Solver 與評估
│  ├─ application/                 # Use cases、validation、editing、Project/result models
│  ├─ infrastructure/              # Persistence、CAD、Excel、DXF result、inventory
│  └─ presentation/                # Widgets、dialogs、UI formatting／navigation
├─ dxf_import/                     # 獨立 DXF import／review 子系統
├─ docs/                           # 長期 Architecture／Domain／Solver／Workflow truth
├─ openspec/                       # Main specs 與 change artifacts
├─ tests/                          # unittest regression suite
├─ data/                           # 預設材料與庫存資料
├─ assets/dxf/                     # DXF output symbols
├─ assets/project_cases/           # 正式包預置的兩個 Project 快照
├─ assets/sample_dxf/              # 正式包提供的五份使用者 DXF 素材
├─ assets/software_history.json    # 起始歷史紀錄的正式包投影
├─ cad_builder.lsp                 # progeCAD 輸入端
├─ SupportSolver.spec              # PyInstaller onedir 設定
└─ pyproject.toml                  # Python 與 dependency 設定
```

常用 entry points：

| 工作 | 先讀 |
|---|---|
| Main UI／table／preview | `main.py`、`bracing_optimizer/presentation/`、`docs/ARCHITECTURE.md` |
| Project save／load | `bracing_optimizer/application/project_service.py`、`bracing_optimizer/infrastructure/project_persistence.py`、`docs/WORKFLOW.md` |
| Material Spec editing | `bracing_optimizer/application/material_spec_editing.py` |
| Solver input | `bracing_optimizer/application/solver_input_builder.py` |
| Waler optimization | `bracing_optimizer/application/optimize_waler.py`、`bracing_optimizer/algorithms/wales.py`、`docs/SOLVER.md` |
| Support optimization | `bracing_optimizer/application/optimize_support_zone.py`、`bracing_optimizer/algorithms/support.py`、`docs/SOLVER.md` |
| Manual result editing | `bracing_optimizer/application/plan_editing.py` |
| DXF import／review | `dxf_import/`、`docs/WORKFLOW.md`、相關 OpenSpec capability |
| CAD event input | `cad_builder.lsp`、`bracing_optimizer/infrastructure/cad_builder.py` |
| Excel／DXF result export | `bracing_optimizer/infrastructure/excel_result_export.py`、`dxf_result_export.py` |

查找細部 symbol 時使用 repository search，不在 README 維護完整清單：

```powershell
rg -n "def evaluate_waler_plan|class ProjectService" .
rg -n "<domain term>" docs openspec/specs tests bracing_optimizer dxf_import
```

## 11. 開發與驗證

修改前先依 [`AGENTS.md`](AGENTS.md) 閱讀相關文件。非小型工作使用：

```text
Analyze → Spec → Plan → Implement → Verify → Review
```

### 11.1 一般變更

1. 先執行最接近受影響模組的 focused tests。
2. 再依 dependency 與風險擴大 regression 範圍。
3. 不以刪除測試、降低 assertion 或忽略錯誤讓測試通過。
4. 若改變長期 Architecture、Domain、Solver 或 Workflow truth，同步更新對應專責文件。

### 11.1a 本地驗證入口

用 `tools.verify` 跑測試，並自動比對 [`docs/KNOWN_FAILING_TESTS.md`](docs/KNOWN_FAILING_TESTS.md)。只要出現清單外的失敗、多出的跳過，或模組崩潰、逾時，就判為不通過。

```powershell
python -m tools.verify --tier focused test_dxf_input test_project_service   # 指定模組
python -m tools.verify --tier boundary                                      # 架構邊界測試
python -m tools.verify --tier full --clean --change <change 名稱>            # 全套，在 HEAD 乾淨匯出目錄執行
python -m tools.verify --tier full --low-load                               # 只用 2 個 worker，不占滿電腦
python -m tools.verify --status --change <change 名稱>                       # 查詢進度或是否中斷
```

- **結束碼**：
  - `0`：通過；
  - `1`：有新失敗、新跳過或模組錯誤；
  - `2`：工具錯誤，例如參數錯誤或清單無法解析。
- **偶發失敗**：清單上「判定」為 `偶發` 的測試，平行執行失敗後會自動單獨重跑。清單外的失敗即使重跑通過，仍算新失敗。
- **狀態與結果**：寫在 `tmp/<change 名稱>/verify_last.json` 與 `verify_last.md`；未指定 `--change` 時寫在 `tmp/adhoc/`。
- **`--clean`**：只測已提交的內容，不改變 git 狀態。比對用的已知失敗清單仍取自目前的工作目錄。
- **需要前景視窗的測試**：依賴真實鍵盤焦點的測試模組，要在頂層加 `VERIFY_REQUIRES_FOREGROUND = True`。這類模組同一時間只會跑一個，其他模組照常平行。直接呼叫 `focus_get(`、`focus_force(` 或 `focus_displayof(` 卻沒加宣告的模組，會讓 `test_verify_tool` 失敗。

### 11.2 Solver 變更

修改 Waler／Support 核心前先讀 [`docs/SOLVER.md`](docs/SOLVER.md) 與相關 regression tests。除非 requirement 明確要求，不自行調整 scoring、Candidate Count、Beam Width、Random Seed、搜尋階段、合法性、Jack constraint 或材料比例。

### 11.3 Architecture boundary

修改 layer responsibility 或 dependency direction 時，執行 `tests/test_application_domain_boundaries.py`，並檢查 Domain／Algorithms 沒有引入 Tkinter、Main 或 Infrastructure dependency。

### 11.4 OpenSpec

```powershell
openspec list --json
openspec validate --all --strict
```

Active change 以 proposal 定義問題與 scope、design 定義方案、delta spec 定義精確行為、tasks 定義實作與驗證。完成後先 verify，再 sync／archive；不要把未完成 change 寫成長期既定行為。

## 12. 已知維護熱點

下列項目是目前可觀察的維護風險，不代表可以在功能 change 中順便重構：

- `main.py` 仍同時承擔大型 Tkinter shell、table orchestration、preview 與多個 workflow integration；新增行為應優先放入既有 Application／Presentation boundary。
- `bracing_optimizer/algorithms/wales.py` 的 repair／search 內部仍較集中；任何拆分都必須保持 Solver regression 與 deterministic behavior。
- Results tree 同時呈現不同類型的 Waler／Support results，Presentation 仍需要多種 projection 分支。
- Solver logger 與部分 performance counters 是 process-level state；若未來允許 concurrent runs，需要另立設計。
- DXF recognition capabilities 很多，修改時應從相關 main spec 與 targeted tests 進入，避免無差別追蹤整個 subsystem。

已完成的 Waler shared evaluation、legacy schema normalization 移除、Material Spec editing Application boundary、manual Project result-only DXF 及 Support Shim 共用驗證，不再列為待重構項目。

## 13. 目前重要限制

- Material Spec 空白的每種 `99` 根只是現行 fallback，不是可靠庫存系統。
- Short／Mid／Long ratio 是可由使用者調整的排序偏好，未來若有可靠庫存系統可重新設計。
- Source-backed DXF export 仍需要完整 Project → WCS metadata；state 存在但資料不完整時會停止。
- Result-only DXF 不宣稱和任何來源圖面自動對齊。
- Project loader 不轉換 legacy row shape。
- README 提供入口與現況摘要；精確 tolerance、failure semantics 與 edge cases 必須回到專責文件及 main specs。

## 單支支撐重算

在「工程配置 → 支撐」使用獨立的「單支支撐重算」，可接續既有完整或部分分區成果。選擇目標與替換容器後，最多比較五個方案；按「套用」才更新正式布局。詳見 [操作流程](docs/WORKFLOW.md#單支支撐重算)。

## 設計分區與型式

新專案從 DXF Review 或主畫面圍令／支撐／斜撐工程資訊的「設計分區與型式」開啟同一個三頁視窗。分區頁以左右清單管理圍令、支撐、斜撐、角撐，每區設定共同中心高程及各類至多一個型式；構件型式頁集中指定種類與材料；托梁頁獨立設定型式及高程，顯示其實際跨區關聯。型式可供多區共用，千斤頂位置仍逐支設定。Review 編輯匯入草稿，Main 編輯已採用專案，完成匯入才一次交接。

新模式一般構件的材料及高程由分區統一決定，工程資訊顯示唯讀來源；未分區者保持未設定，可先保存，不能逐支覆寫。Review 不再提供獨立高程按鈕／四組視窗。第三版舊案開啟與普通保存仍保持原模式，進入新設定時才提供可取消、逐筆確認差異的整理草稿，不自動補零或分區。

支撐的程式辨識寬度與材料設計寬度分開顯示，差異超過 1 mm 為黃色提示；無可靠來源時顯示無法比較。換料及分區改派保留全部方案與勾選、標待驗證；改派不拆成果容器，舊評分不重算。材料定義支援五種類別，庫存／採購用途仍是圍令與支撐。詳見 [設定流程](docs/WORKFLOW.md#設計分區型式與高程v2)。
