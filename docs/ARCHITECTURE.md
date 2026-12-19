# 系統架構

## 1. Purpose and Architecture Goals

本系統是開挖工程圍令與支撐配置工具，負責建立工程資料、從 DXF 辨識及檢核幾何、執行 Support／Waler 最佳化、保存 Project 與 DXF 關聯狀態，以及匯出材料明細與配置成果。

架構的主要目標是：

- 保護工程規則與 Solver 行為的正確性。
- 讓 Presentation、Application、Domain、Algorithms、Infrastructure 與 DXF subsystem 有清楚責任。
- 讓 Project input、Solver result 與 DXF Review state 各自有唯一 owner。
- 讓主要 workflow 可以脫離 Tkinter 獨立測試。
- 防止 DXF provenance、UI state 或 persistence detail 滲入 Solver Domain。
- 在不改變既有工程行為的前提下維持可演進性。

本專案以 Clean Architecture 的依賴方向作為設計指引，但不追求形式上的完全純化。工程行為正確、責任清楚、可測試及可安全演進，優先於增加抽象層或套用 Design Pattern。

### Non-goals

- 不要求每個大型 UI 檔案都拆小。
- 不要求每個 Infrastructure component 都先定義 interface。
- 不要求所有跨層資料都轉換成獨立 DTO。
- 不為了分層而建立沒有實際責任的 wrapper。
- 不強制 DXF 子系統採用與主 Application 完全相同的目錄結構。
- 不在本文件展開工程名詞、Solver 演算法或完整 runtime 操作流程。

工程名詞與規則屬於 `DOMAIN.md`；Solver 搜尋、評分與限制細節屬於 `SOLVER.md`；完整 runtime workflow 屬於 `WORKFLOW.md`。

## 2. System Overview

```mermaid
flowchart TB
    User[使用者]

    subgraph Presentation
        Main[Main UI<br/>SupportInputApp]
        DxfDialog[DXFImportDialog]
        SolverDialogs[Solver Dialogs]
    end

    subgraph DXF_Subsystem[DXF Import & Review Subsystem]
        Review[DXFReviewWorkflow]
        Importer[DXFImporter]
        Recognition[Recognition / Validation<br/>Pure Review Operations]
        DxfModels[DXF Models / Geometry]
    end

    subgraph Application
        ProjectService[ProjectService]
        ProjectData[ProjectDataModel]
        ProjectResults[ProjectResultModel]
        Editing[SupportPlanEditing<br/>WalerPlanEditing]
        Builders[Solver Input Builders]
        SolverInput[Solver Input]
        UseCases[Optimize Use Cases]
    end

    subgraph Core
        Domain[Domain Entities<br/>Material Policies]
        Algorithms[Support / Waler<br/>Global Algorithms]
    end

    subgraph Infrastructure
        Persistence[Project Persistence<br/>Managed DXF Asset]
        Cad[CAD Event Integration]
        Export[Excel / DXF Export]
        Files[JSON / DXF / XLSX]
    end

    User --> Main
    User --> DxfDialog
    User --> SolverDialogs
    Main --> ProjectService
    Main --> ProjectData
    Main --> ProjectResults
    Main --> Editing
    Main --> DxfDialog
    Main --> Cad
    Main --> Export
    DxfDialog --> Review
    Review --> Importer
    Review --> Recognition
    Importer --> Recognition
    Recognition --> DxfModels
    ProjectData --> Builders
    Builders --> SolverInput
    SolverInput --> UseCases
    SolverDialogs --> UseCases
    Editing --> Algorithms
    UseCases --> Algorithms
    Algorithms --> Domain
    ProjectService --> Persistence
    Persistence --> Files
    Export --> Files
```

Main UI 是桌面程式的 Presentation shell。DXF Import & Review 是垂直子系統，包含自己的 Presentation、Application workflow、recognition operations 與資料模型。Application 負責 Project lifecycle、Solver input、結果生命週期及人工方案修改；Infrastructure 負責外部檔案、CAD bridge、persistence 與成果匯出。

System Overview 中的 Solver 路徑表示資料及 use-case 流程：`ProjectDataModel → Solver Input Builder → Solver Input → Optimize Use Case → Algorithms`。Builder 只負責準備輸入，不主持或主動呼叫最佳化流程。

## 3. Layers and Responsibilities

### 3.1 Presentation

Presentation 包含 `main.py`、`bracing_optimizer/presentation/`，以及 DXF 子系統中的 `dialog.py`、`preview.py` 與 `controllers.py`。

負責：

- Tkinter widgets、user interaction 與畫面更新。
- Selection、viewport、hover 與 temporary edit state。
- 顯示驗證、診斷與 Solver 結果。
- 啟動 Application use case，並採用其回傳的 staged state。
- 決定何時刷新 Treeview、Preview 與狀態訊息。

Presentation 可以保存尚未確認的 UI draft，但不應成為正式工程規則或 Solver 合法性判斷的 owner。

### 3.2 Application

Application 位於 `bracing_optimizer/application/`，負責：

- Use-case orchestration 與 Project state transition。
- 將可編輯 Project rows 轉成 Domain model。
- 建立 Solver input 並協調 Solver 搜尋流程。
- 管理 Solver result lifecycle。
- 為 Project load、result adoption、Material Spec 與 CAD mutation 建立包含
  model、metadata、cache、DXF state 與 dirty state 的 typed transaction outcome。
- 執行人工 Support／Waler 方案修改。
- 建立與 hydrate Project payload。
- 協調 persistence、DXF apply 與 DXF relink。

Application 可以依賴 Domain 與 Algorithms。目前 `ProjectService` 也直接使用部分 Infrastructure persistence implementation；這是現有接受的例外。

### 3.3 Domain

Domain 位於 `bracing_optimizer/domain/`，負責穩定的工程 entity、aggregate，以及跨 Solver 共用的材料分類與比例政策。

Domain 不依賴 Presentation、Application、Infrastructure、DXF importer 或 Tkinter。

`ProjectDataModel` 不是 Domain entity；它是 Application layer 中可編輯資料列的正式 owner。資料透過 `ProjectRowMapper` 轉成 `ProjectDomainModel` 後，才進入 typed Domain boundary。

### 3.4 Algorithms

Algorithms 位於 `bracing_optimizer/algorithms/`，負責：

- Support 候選生成與全域配置。
- Waler 候選生成、修補、評分與搜尋。
- Global Waler exact selection。
- Search policy、diagnostics 與搜尋穩定性判斷。
- 工程限制下的合法性與最佳化計算。

Algorithms 可以依賴 Domain policy，但不依賴 Application、Presentation 或 Infrastructure。輸入準備與 workflow coordination 由 Application use case 負責。

### 3.5 Infrastructure

Infrastructure 位於 `bracing_optimizer/infrastructure/`，負責：

- Project JSON validation 與 persistence。
- DXF managed-copy lifecycle 與 compatibility inspection。
- CAD TEMP event 讀取、映射與 acknowledge。
- Excel／DXF 成果匯出。
- Inventory 外部資料來源。
- 檔案系統與外部 library 整合。

Infrastructure 不定義 Support 或 Waler 的核心工程規則。

### 3.6 DXF Subsystem

`dxf_import/` 是獨立的垂直子系統，內部依賴方向為：

```text
DXF Presentation
        ↓
DXFReviewWorkflow
        ↓
Recognition / Review Pure Operations
        ↓
DXF Models / Geometry
```

- `dialog.py`：Tkinter Presentation。
- `recognition_progress.py`：session-only immutable 階段事件與 optional observer；不依賴 Tk、result 或 persistence。`recognition_progress_view.py` 只提供繁體中文顯示投影。Dialog 管理辨識 worker、queue、run identity、操作守衛及 elapsed time；worker 獨占本輪 workflow 操作，terminal event 後主執行緒才同步正式 snapshot。`DXFReviewWorkflow` 的原 prepared-copy transaction 與 canonical state ownership 維持不變。
- `preview.py`、`controllers.py`：顯示、selection 與 preview interaction。
- `preview_pan.py`：純 Presentation 的拖曳手勢、coverage facts 與唯一 prepared scene；不保存正式模型、Tk widget 或歷史 scenes。`dialog.py` 協調原生圖元／hits 同步，`preview.py::RenderScheduler` 合併最新位置、正常重畫與收尾，正常 full renderer 仍是顯示資格的依據。
  固定視域的 idle selection／pending 顯示更新可保留 base coverage；完成 overlays、hits、登記及 live 資源檢查後，只採用已驗證的 selection guard 差異。prepared overlay inventory 不作目前 Canvas ownership 的依據。失效可撤銷重用資格，但 native replacement 前仍保留當前 culling mask，避免直接 visibility 投影露出預載圖元。
- `review_workflow.py`：一個 live DXF Review session 的 Application workflow。
- `importer.py`：DXF reader 與 recognition pipeline adapter。
- `recognition.py`、`joist_recognition.py`、`validation.py`：辨識與驗證；
  `joist_recognition.py` 是不依賴 Importer mutable state 的 BIM Joist pure service。
- `candidate_points.py`、`support_pairing.py`：工程 review operations。
- `source_exclusion.py`、`review_confirmation.py`：Review decision persistence。
- `source_engineering_line_repair.py`：Waler／Strut／Brace 共用的 exact-source
  create／update resolver、staged full rebuild 與 atomic commit boundary；不持有 Tk state。
- `source_repair_diagnostics.py`：以 role＋exact source＋structured producer ownership
  控制人工線可取代的舊辨識診斷，不依賴訊息文字、code 前綴或 display ID。
- `corner_brace_repair.py`：STEP4 CornerBrace repair 的 pure WCS planning、reference eligibility、hard filtering 與 staged derived rebuild；automatic recognition 不依賴此模組。
- `models.py`、`geometry.py`：DXF models 與幾何操作。
- `waler_loose_line_recognition.py`：頂層圍令 LINE 的 immutable 政策、完整縱向配對、
  最大基數鏡射匹配、競爭解析及最後的細部歸屬；只依賴 DXF models／geometry。
  `waler_loose_line_adapter.py` 把已解析 outcome 轉成共同 `_Candidate`／
  `WalerEnvelopeFacts`，保留原來源、高程資格及 debug 證據。Importer 在圖塊第一輪、
  HATCH claims、duplicate-LINE suppression 後分流，失敗來源不回舊單線 fallback。
  新 provenance 的外緣直接進既有 contact-face finalization，不補造端板；其他來源與
  角色辨識維持原路徑。Workflow 只擁有 cache／replay，不重算幾何政策。

DXF 構件辨識的長期 stage dependency order 為：

```text
Waler → Strut → Brace → CornerBrace → Column → Joist
```

箭頭表示 stage ordering 與所有已完成 upstream context 的可見方向，不表示
每個 stage 只能依賴緊鄰的前一種構件，也不要求 recognizer 使用全部 upstream
context。每個 stage 維持 `member source geometry + applicable immutable upstream
engineering context → pure recognition outcome`；upstream context 可提供 span、
boundary、connection 或 support evidence，但不得取代構件自身的 source geometry。
downstream stage 不得反向修改 upstream source recognition truth，contact／endpoint／
association adjustment 則屬於辨識後的 canonical relationship/finalization。

Strut contextual recognition 由同一 root `INSERT` 的 WCS source geometry 與 immutable
formal Waler context 建立結果。Transverse center authority 依完整來源證據分層：可獨立
驗證的完整 topology boundary、whole-root component outer-envelope、最後才是 local
fragmented rail-pair fallback。Topology node clustering 與後續 axis／width 計算使用同一
endpoint tolerance 的 canonical nodes；branch／detail evidence 不得直接改寫 envelope。
同軸候選先合併 center evidence，再獨立 reconcile 有效 component envelopes；中心唯一但
外包絡不唯一時可保留 axis 並讓來源寬度保持 unknown。Waler context 只提供 longitudinal
span／boundary evidence，不取代 Strut 自身的 transverse source geometry。

目前 production 實作 `Waler → Strut` 與 Joist stage 所需的 upstream context：Importer
先完成 Waler、Strut、Brace、CornerBrace、Column 的 recognition、exclusion、deduplication
與必要 finalization，再把正式 finite Strut／Brace／Column station 凍結為 immutable
`JoistContextSnapshot`。`joist_recognition.py` 只接收一個 Beam-role root source geometry
與該 snapshot，輸出 single-axis、paired-axis、failed 或 ambiguous outcome，不回查
Importer global state。Brace、CornerBrace、Column 未來若新增自己的 contextual recognition，
仍須由各自 OpenSpec change 定義可使用的 upstream context，不得形成 circular dependency。

可靠雙 C Joist root 可以產生兩個 runtime Beam，但共享同一 root provenance 與 assembly
identity。Recognition 保留 source axes；direct crossing 或合格 Strut-face contact 只建立
relationship point／station，不修改來源軸。配對 confirmation 與 source exclusion 以 root
為原子範圍，兩個 Beam 仍各自具有可選取的 BM ID。

Recognition core 不依賴 Dialog、Preview 或 Review Workflow。

### CornerBrace scope-gated evidence 與 Review ownership

`review_workflow.py` 擁有 authority／elevation context、一次 operation 的 handoff token
與 staged transaction；`importer.py` 消費既有 scope decisions。每個 root 都經同一統一核心：
有限來源支持可證明者走 canonical，保留原 authority（protected 不因此提升為 auto-only，
採用仍受 authority／admission gates 限制）；無法證明者以具名原因 unresolved
（`CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED`）；authority 證據不完整時保留 Body 並加
`CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED` 阻擋。舊 recognizer、protected rescue 與 legacy
refinement 不在正式 call graph，只作測試 oracle；排除來源由 Importer exclusion owner 記錄，
不經辨識。無 Workflow routes 的 direct `convert()` 由 Importer-owned standalone operation 執行同一核心。
`corner_brace_visible_support.py`／`corner_brace_recognition.py`、recognition adapter
與 private `corner_brace_tolerant_support.py` adapter 由同 scope 的 exact finite support
或已證明的直接近似完整覆蓋代表，產生 immutable geometry、finite terminal／ownership、
body／relationship structured evidence；automatic recognition 不反向依賴 repair 或 Workflow。
原 ScopeDecision 不改寫；typed tolerant bundle 必須對當次 owner／context／fingerprint
重驗，有限 carrier／cut 的 consumer witnesses 回查原 coverage，不授予新的 raw authority。
無共同 owner 的 aggregate 不拆 leaf、不新增 joined owner。
`corner_brace_repair.py`、`corner_brace_elevation.py`、source-exclusion 與 Review consumers
讀取可核對的相同 structured evidence，不另立可編輯幾何 truth、猜配 target 或回灌 selection。

CornerBrace recognition 是同一次 Importer operation 內的兩階段流程。第一階段建立每個 root
自己的完整 raw source bundle 與 physical supports；一般完整路徑建立 RailTracks／provisional
Bodies，合格圖塊則把本體搜尋延後至 activation。Waler／Strut
已完成目前選定的 finite engineering lines 後，第二階段先列舉 0／1／many 關係並計算
extension、slenderness 與 visible union。只有 admitted Bodies 進 Terminal／Contour／
Ownership；stopped Bodies 的 raw lines 仍留在 source graph。Formalization 重用同一份
admission relationship，不再執行另一套 gap／coverage winner 判定。

在原 canonical scope 內，`corner_brace_body_selection.py` 只建立當次可證明的一支本體
來源範圍；原 root、authority、高程及 raw provenance 不變。`corner_brace_body_ranking.py`
依同一份 admission 的有限 span，先比較左右實際 visible unions 總長，再比較共同覆蓋。
兩階段均對全單位最大值使用 `<=1e-6 mm` 分數精度；非等價同分保持未解。
缺少分組證明維持原流程與原 blocker，不另加拒絕條件；完整 25 mm windows／pairs／
Body／admission ledger 在完整路徑不因選擇而刪減。已證明各屬不同單位的完整 rails 組合保留為
cross-unit evidence，不強塞入其中一個單位。

完整路徑的 Activation 先適配完整 admitted ledger 的 finite pieces／terminal cuts，再讓同 root 的
active winners 共同接受一次完整來源 Ownership。落選 Body 退出 host／competitor view，
其原始線仍在 source graph；真正跨組歸屬衝突仍阻擋。`corner_brace_body_disposition.py`
保存獨立 immutable 處置，前段 false admission 不改寫。只有最終 finite relationship、
正式 connection、人工重播及高程重驗完成後，成功單位的唯一歸屬落選事實才為非阻擋。
失敗時由原 structured payload 產生原 blocker，不按錯誤代碼、root 或 handles 刪訊息。
這些資料不進既有 serializer；調查可使用獨立 debug projector，runtime policy guard
使舊 cached result 重新辨識，不新增 persistence schema 或跨 operation cache。
每個原 root 共用一份 frozen 來源索引摘要，讓 operation 結束後仍可查回 physical
source、raw aliases、leaf／Block path 及原單位範圍；每個 Body 只另存原左右 selected
source IDs。摘要不保存幾何副本或 live owner，且不參與決策 equality／hash 或授權。

`corner_brace_support_audit.py` 在第一次 consumer 使用前，獨立完整檢核每 root 的實際
raw membership、exact union／正 gap、直接代表／rank、atoms、styles、bits 與 lineage；
不回呼投影 producer 重建。Operation-owned holder 只重用同一實際 immutable bundle 的
結構事實，每次仍驗 active owner、fingerprint、context／scope／權限／高程／activity 與
依賴；逐 Body 的 selected IDs、finite pieces、cuts／witnesses 仍驗。Close／abort 清除引用。

`corner_brace_block_body_templates.py` 只在同 operation、同實際 document／definition 及
完整有效內容內重用局部本體量測。DXF 具體型別的資格轉接留在 Importer；仍限頂層 LINE、
XY 平移／Z 旋轉、正單位縮放且無 nested／array／clipping。既有單一本體模板能力保留，
另外由模板專用純幾何清冊證明全部可靠本體組、未歸屬來源、跨組獨立性與量測界限，
形成一份完整集合。此資格不依當地 admitted 數量，不回寫一般分組、排名或 Ownership。
證明不足只拒絕新的省略資格，仍保留既有可用本體模板及完整後段；一般分組缺口未修復。

後續實例須原子重綁全部組、自己的 raw／supports／完整 audit、leaf／path／有限區間及
獨立性／誤差證據。合格集合經 `_CanonicalFiniteBodies` 保留當地 finite pieces、Terminal
cuts／carrier witnesses、boundary ordering、來源選項與候選點，省略重型 graph／contour／
outline anchoring／Ownership。它沒有虛構 assessment；diagnostics 明示未執行。
`_CornerBraceTemplateGeometry` 不是完整 core，只有當次實際建立的 tracks／Bodies，
須由自己的 live holder 與 registry 註冊，不偽造排名、舊 hypotheses 或 losers。

每組仍驗當地唯一 Waler／Strut、visible union、extension、關係、人工與高程。完整適用後
的當地或晚期連接失敗保留該組 Body／blocker，不完整重找、不改選或撤銷其他獨立組。
集合採用前的正常 miss 整 root 沿目前辨識路徑處理一次，不混用部分新集合。真正來源、
bits、依賴或集合證明失效則 abort staged，保護 live state；模板的來源資格每次重驗，
不將含 live DXF 引用的 template geometry 納入 immutable root memo。原 body-only 模板
完整後段的重試政策仍保留。Close／abort 釋放 registry／live proof；不進 serializer、
不跨 operation，runtime policy guard 使舊衍生 cache 重驗。

Canonical RailTrack 先以每條 source 的兩個 world endpoints 驗證最終方向框架，再對已證明合法的
finite windows 做 maximality。舊流程已成立的合法 Track 維持原 identity；只有 first-endpoint
maximal parent 因另一端點超界而無效時，才以 private、call-local 的 finite normal-envelope
events 恢復其合法子視窗。邊界使用 binary64 直接比較：完整 endpoint spread `<=25.0 mm`
合法，`>25.0 mm` 拒絕，不加 epsilon、rounding 或 quantization。此列舉不建立 persistent、
cross-root 或 cross-operation state，也不改寫 pair／Body／Terminal／Ownership／Relationship 政策。

Waler relationship 以 operation-local finite contact position 為辨識單位。Pure recognizer
先按既有 role／usage／elevation／authority／activity scope、有限共線重疊與 supporting
direction，將同一接觸位置的 current Waler lines 組成 immutable contributor group；再以
selected physical supports 的 Waler 側有限端點選出唯一最近 position。等距的不同 positions
或不同 Strut identities 保持多解。Formalization 重新讀取 current active members 並呼叫同一
resolver；只接受相同 scope 與位置的結果，contributor A 被同位置 B 取代可通過，位置、scope
或 Strut 關係改變則維持 unresolved。Single-contributor position 才能投影既有 exact Waler
target；multi-contributor position 保留完整 runtime provenance，不任選代表 target。

Admission／stop evidence 是 immutable、operation-local 的 structured truth，包含 Body、
relationship source identities、有限交點、D、slenderness、extensions、左右 visible
intervals／lengths、threshold 與 rejection reasons。Review 與 repair 只格式化這份 evidence；
它不進 Project／Review／debug serializer，不新增 persistent 或 cross-operation cache。

Physical target projection 與 raw provenance validity 是獨立責任；人工續接需兩者及明確
relationship 唯一成立。`corner_brace_replay_trace.py` 可如實投影 protected source 的當次
raw／atomic／leaf trace，不能因此授權 canonical。Private bundle、views、operation token、
input dispositions、runtime policy/context guards 不進 Project／Review／debug serializer；
cached-result runtime guard 不被持久化。Handoff／memo 只活在當次 call／root，finally 清空
並失效，不建立 global／cross-root／cross-operation cache 或 alias registry。

`corner_brace_projection_reuse.py` 僅重用同 root 已證明 immutable 的 exact derived geometry；
typed binary64 keys 保留方向、argument order 與 signed zero，rational key 保留完整 numerator／
denominator。Dependency 或輸入契約不符時執行原 predicate；body-specific provenance 仍驗，
exceptions 不 cache。此為 implementation detail，不改 scope、union、seed、D3、selection、
terminal 或 ownership 政策。Canonical diagnostic observer 只讀隔離副本；正式工程 diagnostics
與 debug consolidation events 分離，僅省略無 consumer 的暫時 boundary output，不能刪工程證據。

前次 exact-only 優化未證明普遍加速，Y29／Y1A 曾有 review 接受的短案例約1～2秒額外
成本。本次直接近似支持的 Y05 第三層24筆 fresh-process ABBA／BAAB，完整 recognition
median 由144.159降至131.612秒（12.547秒、8.70%），6／6組較快；此為固定輸入實測，
不承諾其他圖檔固定加速。Observer成本另列，不與 seed reuse 歷史模型相加。詳見
[Stage F report](../openspec/changes/allow-tolerant-corner-brace-visible-support-equivalence/stage-f-report.md)。
Correctness、完整 provenance 與人工安全仍優先，未建立 persistent／cross-operation cache。

DXF 圍令來源分組由 `layer_roles.py` 提供 pure 用途投影與查詢：`waler` 是
第一層、`waler_secondary` 是第二層，兩者的工程角色仍是 `waler`。唯一持久
依據是 DXF state 的來源圖層分類，不在 Waler Project row、Domain 或 Solver
新增組別欄位。Importer 的 HATCH suppression、connected LINE merge、outline／
rail consolidation 與 envelope recovery 保持 layer/root scope；跨 layer candidate
dedup 再以組別隔離，之後合併為同一 engineering collection 做既有工程檢核。
組別不提供高程、材料或連接豁免。獨立來源高程先於破壞性整合恢復，僅同有效高程的獨立構件可再依原規則整合；不同高程的平面重疊不產生彼此的工程 blocker。

上述來源 scope 有一項 raw-source 辨識前例外：同合法 Waler usage 的 root
INSERT 與未具獨立／人工／保存資料的頂層 LINE，即使在不同 CAD layer，若 LINE
完整包含於 root 自身可靠有限 envelope，且與其實際有限 boundary segment
在 `1e-6 mm` 數值精度內等價，Importer 在一般 LINE merge／catalogue 前略過該
重複表示。containment 不足以略過內部其他線，5／25／50 mm 不參與等價放寬。
這是圖面來源分類，不使用 elevation value/status、material 或 contact face；
既有獨立 source／member 的整合、工程高程與 validation ordering 不變。

`waler_block_line_suppression.py` 擁有純有限區域、整條線包含及實際有限段等價
操作；虛擬端部／拓撲補線不能當實體匹配邊。Importer 在各 layer 分流前只分析
各 root 一次，凍結來源幾何事實，正式候選重用結果；外部 LINE 不加入 root
handles。被人工排除的 root 仍可提供原始幾何證據，但沒有正式 member／material／
connection／contact-face 效果；LINE 不因排除或下游失敗回流。

Workflow 透過 `source_protection.py` 投影既有來源事實，優先序為獨立／人工／保存
資料、automatic block geometry suppression、loose-line recognition。高程紀錄
只以存在事實保護，不查值／狀態；失配／碰撞／待確認資料仍保護，無法安全還原的
引用會保守停用本項自動略過，原驗證仍擁有 verdict。原始幾何與非阻擋 evidence
debug 保留 LINE、usage、matched root／boundary、兩項幾何判定及 root excluded
狀態；不建立人工 exclusion、owner 或高程 subject。舊獨立待修來源沿既有
`elevation_independent_subjects` 清單保存，cache 不能保留與新恢復保護資料衝突的
略過結果；不新增 Project／Review schema 或第二份正式來源所有權。

Workflow 擁有完整用途分類、同 fingerprint cache eligibility 與第二層 confirmation
discriminator；兩組 signature 均包含高程規則版本與相關有效高程事實。Dialog 的清單 filter 和九個
Preview display items 只建立投影，使用相同 pure 組別查詢，不能改 canonical
ReviewItems、diagnostics 或完成資格。兩組的 display keys 與 source usage token
同名，但 display visibility 只保存在本機偏好，不是另一份來源分類。

## 4. Major Components and Ownership

工程資訊編輯由 Application `EngineeringInputEditing` 協調：`engineering_facts` 建立 scoped Solver input 投影、`engineering_result_changes` 改接統一歷史保留／pending 交易、`member_result_rename` 及 `engineering_dxf_binding` 依已確認 schema 原子轉移 ID 引用。Application 的 `engineering_draft.parse_engineering_draft` 解析完整工程草稿並重用既有局部規則；Main 負責 UI、確認與一次 outcome 採用，不實作 Solver 工程規則。

Application `member_input_validation` 提供編輯與全案共用的本構件長度／位置 predicate；原允許的草稿空欄與全案完整性分開。`project_checks.check_project` 產生一次性的唯讀 `ProjectCheckReport`，以 `ProjectDataValidator` 保留全案基本 gate，以 `ProjectSolverReadiness.scoped_check` 附計算種類／member ID／Zoning 的準備範圍。Main 驗證按鈕呈現全部，四個自動入口以同一報告判定自己的操作。報告不持久化、不作另一份正式 truth，不呼叫搜尋或材料算術；準備階段使用既有私有 builder 核心，公開 builders 仍保留基本 gate，不反向呼叫報告造成循環。人工布局及固定鄰支的工程語意不由自動準備報告改寫。

Presentation 的 `member_draft.EngineeringMemberEditing` 持有唯一 active `MemberDraft`：原構件身份、row／高程／來源基準、raw values、版本與未套用狀態。詳情、inline、Jack 子設定與斷點共享此 owner；三分支守衛先結束 cell 輸入，再明確套用／放棄／留在編輯。草稿不是 Project truth，不寫入 schema 或 Solver snapshot；工程解析在 Application，成果效果仍由既有 EngineeringInputEditing 交易負責。

`ProjectResultModel` 以 `ResultHistory` 擁有方案、批次、唯一選用與最新驗證，分開保存來源分數／診斷與目前工程結論。原 version 1 `lifecycle` 僅用於舊檔結構驗證與相容投影；其來源可適配，舊 aggregate／verdict 不當作目前證明。保存不猜過去次數、不呼叫 evaluator；最新 proof 過時時改為 pending。

工程交易先準備所有可失敗工作，`SolverOperationRegistry.stage_invalidation_barrier()` 再撤銷全部 current snapshot eligibility；Main 採用完整 prepared state 後才通知 listener／合作式取消 running worker。listener 例外不會阻止其他通知，也不回滾正式 state。無成果 effects 不碰 registry／cache；不引入 member scope registry、live ID alias 或 cache rekey。

| Component | Responsibility | Owns | Does not own |
| --- | --- | --- | --- |
| `SupportInputApp` | Main UI shell、畫面協調與採用 staged state | Tkinter widgets、selection、viewport、UI-only state | Solver 規則、Project schema validation、live DXF Review state |
| `DXFImportDialog` | DXF Review 畫面、preview、選取與使用者確認 | Selection、viewport、Tk variables、temporary UI draft | WCS result、ReviewItem、confirmation、exclusion |
| `DXFReviewWorkflow` | 一次 live DXF Review session 的正式 workflow | WCS result、projected result、manual replay、confirmation、exclusion | Tkinter widgets、ProjectDataModel、Solver result |
| `ProjectDataModel` | 正式可變 Project input model | Walers、Struts、Braces、Inventory、Material Specs | Solver result、DXF provenance、UI widgets |
| `ProjectResultModel` | 正式 Solver result state 與 persistence projection | Plan records、batches、selected map、current validation、求解時間及材料投影 | Solver 搜尋、Project input、UI selection |
| `ProjectService` | Project use cases 與 persistence coordination | DXF apply transition、payload、hydration、save/load/relink workflow | Tkinter interaction、Preview refresh |
| `MaterialSpecEditing` | 材料規格 definition 的 rename、Usage／delete 驗證、引用同步及 staged invalidation | Material Specs／Inventory／Waler／Strut 的單次編輯 transaction 與 structured outcome | MessageBox、Treeview、UI refresh、session cache storage |
| `SupportPlanEditing` | 人工支撐方案修改與重新評估 | Edit context、piece validation、staged solution | Editor widgets、結果 Treeview |
| `WalerPlanEditing` | 人工圍令方案修改、合法性與重算 | Waler edit validation 與 staged plan | Editor widgets、結果顯示 |
| `SupportInputBuilder` | Project geometry → Support Solver input | Input transformation 與 builder validation | Support optimization |
| `domain.support_common_regions`／`support_projection_numeric` | 共同投影frame、逐member實體Jack facts、certified spacing predicates；不含重疊／共同區域mapping | 工程規則、數值誤差界與immutable comparison facts | UI、persistence、搜尋流程 |
| `application.support_comparison` | 成果語意及保存證據的唯讀投影、完整重算 marker producer | Typed provenance／status／evidence issues、export source join contract | 載入時重算幾何、改寫已存 engineering verdict |
| `WalerInputBuilder` | Project geometry → Waler Solver input | Forbidden-point projection、inventory input preparation | Waler optimization |
| `OptimizeSupportZone` | 支撐分區最佳化 use case | Candidate-cache policy、搜尋階段、diagnostics orchestration | Tkinter、Project persistence |
| `OptimizeWaler` | 單根圍令最佳化 use case | Config、staged search、result merge、diagnostics | Tkinter、Project state |
| `OptimizeWalerGlobal` | 全場圍令候選生成與 exact selection | Local solve coordination、global candidate selection | UI apply、Project result commit |

## 5. Dependency Rules

```mermaid
flowchart TD
    Presentation --> Application
    Application --> Domain
    Application --> Algorithms
    Algorithms --> Domain
    DxfPresentation[DXF Presentation] --> DxfWorkflow[DXF Review Workflow]
    DxfWorkflow --> DxfRecognition[Recognition / Pure Operations]
    DxfRecognition --> DxfModels[DXF Models / Geometry]
    Application --> Infrastructure
    Infrastructure --> ApplicationContracts[Selected Application DTOs / Mapper]
    Presentation --> TerminalExport[Terminal Export Adapters]
    SolverPresentation[Solver-specific Presentation] -. accepted exception .-> Algorithms
```

主要規則：

- Domain 不得反向依賴 Application、Presentation 或 Infrastructure。
- Algorithms 不得依賴 Application 或 Presentation。
- Presentation 應透過 Application API 執行完整 use case。
- Main 不直接 import `bracing_optimizer.algorithms.*`。
- DXF Recognition 不得依賴 Review Workflow 或 Presentation。
- DXF Review Workflow 不得依賴 Dialog、Preview 或 Tkinter。
- Package internal helper 應由 owner module 匯入，不透過 package root 暴露。

### DXF Public API

`dxf_import` package root 只提供 Dialog／Outcome、Import Result／Error、Coordinate System／Geometry Tolerances、headless import／layer reading，以及 source fingerprint／review-state matching。Recognition、candidate point、controller、preview 與 Review operations 屬於 package internal API。

package root 以 PEP 562 延後載入公開名稱：第一次讀取名稱時才載入其 owner module。因此匯入任何 DXF 子模組（例如 `models`、`review_workflow`）不會經由 package root 載入 Dialog 或 Tkinter；`tests/test_dxf_module_boundaries.py` 以獨立程序檢查。

### Accepted Dependency Exceptions

- Solver-specific Dialog 與 formatter 仍讀取少數 Algorithms constants、diagnostics 與顯示用 helper。
- `ProjectService` 直接依賴目前唯一的 persistence implementation。
- 部分 Infrastructure adapter 使用 Application DTO 或 mapper。
- Main 可以直接呼叫 terminal Excel／DXF export adapter。
- DXF Dialog 在子系統內直接建立 `DXFImporter` 與 `DXFReviewWorkflow`。
- `project_persistence` 開檔檢查 `dxf_import_state` 時，在函式內延後匯入 `dxf_import` 的 `design_zones`、`double_waler_persistence`、`member_design_projection`、`member_elevations`、`waler_split_persistence`。
- `cad_builder` 匯入 `dxf_import.models.GeometryTolerances`；`dxf_import.dialog` 也在方法內延後匯入 `cad_builder`，兩者互相依賴（不形成模組載入時的循環）。

這些例外不代表可以任意新增跨層依賴。

## 6. State Ownership

同一份正式 state 應只有一個 authoritative owner。Presentation 可以保存 draft、projection 或 selection，但不應維護第二份正式 truth。

| State | Authoritative owner | Presentation 可持有的內容 |
| --- | --- | --- |
| Project input | `ProjectDataModel` | Treeview projection、cell editor draft |
| 正式 Waler／Strut／Brace 高程 | `ProjectDataModel.member_elevations` | Main 單一構件整筆 MemberDraft（含中心高程） |
| Live Review 高程與四組歷史 | `DXFReviewWorkflow.member_elevations` | Snapshot 高程／組可用性、四列未勾選草稿與個別欄位 |
| Solver result | `ProjectResultModel` | Tree selection、顯示文字、選用 action 的 UI 投影；正式 selected map 由 Application 擁有 |
| Live DXF Review session | `DXFReviewWorkflow` | Read-only snapshot、selection 與 UI draft |
| DXF Preview 高程顯示選值 | Live `DXFImportDialog` Presentation | 全部／未設定／整數 mm 單選；僅當次 session，非工程 assignment |
| DXF Preview viewport | Live Dialog 的 `CADViewport` | gesture 只保留最新待套用目標；Canvas 與三類 hits 為同次更新的投影 |
| DXF Preview pan／prepared scene | Live `DXFImportDialog` Presentation | 唯一可丟棄的手勢／coverage／圖元映射；重建、失效、替換及 session 結束釋放，不寫 Project、paused Review 或偏好 |
| DXF WCS canonical result | `DXFReviewWorkflow.world_result` | Read-only snapshot |
| DXF active projected result | `DXFReviewWorkflow.result` | Read-only snapshot |
| DXF problems／ReviewItems | `DXFReviewWorkflow` | Treeview projection、目前選取項目 |
| DXF confirmation／exclusion／manual replay | `DXFReviewWorkflow` | 操作狀態與 staged impact 顯示 |
| DXF CAD 來源工程線 canonical decision | `DXFReviewWorkflow`／serialized Review state | Dialog 只持有單一 active target、request lease 與可丟棄 CAD draft；request／generation 不持久化 |
| DXF 人工雙路配對定義、舊 auto decisions | `DXFReviewWorkflow` | `DoubleSupportSettingsDraft`；四欄已設定關係與 assessment 投影 |
| DXF 圍令 manual／auto exclusion／來源待確認意圖 | `DXFReviewWorkflow.waler_pair_settings`／`waler_pending_settings` | 共用兩頁草稿、唯讀 source binding／occupancy／assessment；G 與 grant 均非持久 owner |
| DXF coordinate origin | `DXFReviewWorkflow` | 座標設定視窗的 temporary draft |
| Main preview selection | `SupportInputApp` Presentation projection | Stable `PreviewTargetKey`；不保存 artist identity |
| Main preview surface／viewport／hover | committed `MainPreviewSurface` | 每個 surface 自有 viewport、home、toolbar history、callbacks 與 artists |
| v2 分區標註核心（目前停用接入） | Project／Review 各自的正式 DesignZone assignments 與 geometry | 保留唯讀 projection／幾何與 renderer 核心；正常預覽與圖片不產生標註，不保存顯示設定或位置 |
| Paused serialized DXF resume state | Main／Application session（live session 已關閉） | 狀態與繼續 Review 操作的 UI projection |
| Durable DXF Review state | Project payload／persistence boundary | 載入後交給 Application session；恢復 live session 時交給 Workflow |
| Solver runtime cache | Main application session | Solver Dialog 可詢問是否載入相同條件結果 |
| Solver snapshot／execution lifecycle | Application `SolverOperationRegistry` | Dialog 只保存 opaque handle、目前 execution 與 button／close projection |

DXF Dialog 透過 immutable `DXFReviewSnapshot` 取得 Workflow projection。Workflow command 成功後，Dialog 重新取得 snapshot 並刷新畫面，不直接修改正式 Review fields。

v2 分區標註目前暫停接入：DXF Review、Main embedded／popout 及 PNG／JPEG 完整配置圖皆不產生區名、範圍線或端點短記號，也不執行標註專用 facts、分塊、文字量測、排版或額外 fit。沒有顯示開關、持久化偏好或自動恢復條件；實際內容的 padding、比例與 viewport 契約維持。

原有 Application／DXF 的 `design_zone_annotation_projection`、共用 `presentation/design_zone_annotations.py` 與 Matplotlib／Canvas renderer 核心及其獨立測試保留，維持 `Presentation → Application／Domain`。原 45° 分群、A／B／A 分段及排版算法未修改，也不參與工程連接、Solver 或計算資格。Review 的標註刷新入口只清理 `zone_annotations` layer 與顯示快取；Main 重建時釋放舊 artist 並清空 surface 引用，原 layer registration／surface disposal 能力保留。正式分區清冊、指派、型式、高程及工程用途仍由 Project／Review 各自 owner 管理，純顯示清理不回寫資料或 dirty。

雙路支撐的人工定義、自動候選圖與當前有效關係分開處理。`support_pairing.py` 接收 result 上的 immutable source-pair definitions／auto compatibility context，產生完整候選圖、正式設定列及供下游使用的有效候選 adapter；純函式不讀取 Workflow 或 Dialog。`double_support_settings.py` 透過 Dialog 注入的 Tk／ttk 與 Workflow commands 呈現主視窗和新增小視窗，不判斷工程資格。Tkinter import 仍集中在 Dialog。

設定套用先在隔離 Workflow copy 重建 association、問題、ReviewItems 與 confirmation signatures，全部成功才一次換入正式欄位並遞增 revision。人工失效定義仍屬設定，由目前可唯一辨識的來源保留占用；候選邊本身不占用。Persistence 只保存 v1 兩支完整來源定義，當前 validity、量測與 UI 草稿不作權威保存；無法解析的原資料以隔離診斷保留。

`preview_visibility.py` 只讀目前 result provenance 與 snapshot 已解析的有效高程，派生選項、構件與來源顯示索引；不解析 owner 綁定、不補零、不回寫。高程切換僅更新 Preview 工程層、來源 state 與必要 overlay，不刷新清單或工程資訊面板。正式資料重建後由 snapshot 同步安排必要的 Preview 完整投影；選值不進本機偏好、paused Review 或 Project。

Live Review session 存在時，authoritative state 始終屬於 `DXFReviewWorkflow`。Review 暫停且 Dialog 關閉後，Main／Application session 接手 serialized resume state；專案儲存後，durable state 位於 Project payload 與 persistence boundary。再次繼續 Review 時，新的 `DXFReviewWorkflow` 驗證並恢復該狀態，重新成為 live state owner。

Project load 時，`ProjectService` 先建立完整 `HydratedProject`，Main 再一次採用 Project input、result、DXF state 與 workflow status。

中心高程 parser／formatter／具單位查詢值及整數 mm 完全相等必要條件在 Domain `member_elevation.py`。Review 的純分組、來源身分與恢復由 `dxf_import/member_elevations.py` 處理，Dialog 不持有第二份正式 assignment。Importer 的來源清冊與 `elevation_context.py` 在整合、候選及證據判定前供應有效高程；已證明的來源→canonical 綁定共用同一筆 assignment。使用者個別高程命令只接受目前唯一的適用構件，Dialog 不提供整合前來源編輯或來源候選切換；舊版已分離來源及其高程仍按原契約恢復，不因入口移除被合併或清除。辨識用途分組沿用圍令第一／第二層，不新增其他構件層別。人工身分沿用既有 replay key；雙 Beam 使用 assembly／axis slot，身分碰撞拒絕採用／保存，無 key 值僅 session 有效。關係重驗由 `elevation_relations.py` 投影；confirmation signature 保留原事實並加入規則版本、高程及所有 Beam slots，不含組歷史或草稿。

Application `member_elevations.py` 負責三類正式 metadata 驗證與完整 model staging。DXF 的同次 row conversion 同時回傳來源 member→正式 ID mapping；`ProjectService` 透過 DXF port 採用可持久化值，不自行猜來源。JSON 使用 schema 5／Review 2、既有 TABLE_SPECS／row shape；選用頂層 `member_elevations` 與 Review `center_elevations` 各為 format version 1。正式 metadata 引用必須唯一有效，Save／Save As 在任何 Project、backup、DXF asset 寫入前驗證，非法引用拒絕保存且不自動刪除。角撐／托梁的可編輯高程由本次 DXF state 保存，重建所需固定來源快照另存於 Project 限制來源 metadata；Project 不開放第二次 DXF 匯入，無跨匯入批次歷史。

`engineering_constraints.py` 管理選用 typed `engineering_constraint_sources` v1；DXF port 使用同次正式 mapping 保存固定輔助幾何與來源高程，`engineering_constraint_projection.py` 只以當前 Main rows／IDs／高程重建已記錄的 contribution，不重開 completed Review。Main 舊 scalar 缺來源不設 blocker；Main／CAD 明確寫值與清零同步取代該欄來源。共用輔助幾何及 duplicate comparator 在 Domain，Application 不依賴 DXF importer。

`ProjectDataValidator` 是全案計算 gate；公開 builders、人工重算與當前資料 adoption guard 共用它。`engineering_facts.py` 的私有局部投影攜帶高程及來源 context，供工程修改比較有效資格，不執行全案 gate 或搜尋。成果的選用 `elevation_rule_evidence` v1 由 Application 在成功採用的實體布局範圍建立，保存規則版本、正式引用及有效輸入簽章；UI／Excel／DXF 共用未驗證狀態，不把序列化當成新工程檢核。

Material Spec definition 編輯時，`MaterialSpecEditing` 以完整 deep copy 建立短期 staged `ProjectDataModel`，包含不進入 Project JSON 的 runtime-only attributes；它不透過 persistence projection 重建 model。成功 outcome 同時提供 staged `ProjectResultModel` 與 cache／refresh effects，Main 只進行一次採用及 UI projection。staged models 在採用前不是第二份 authoritative truth，失敗或取消後即丟棄。

Main preview host 在穩定狀態最多只有一個 committed active interactive surface：啟動時為 embedded，另開視窗成功後為 popout，主畫面改用不含 Matplotlib 資源的純 Tk placeholder。surface 切換採 stage／render／generation barrier／commit；staged target 不進入一般 active routing。commit 後舊 surface 立即失效並完整釋放 Figure、Canvas、toolbar、Tk／Matplotlib callbacks 與 widget。正式 Project／Result 仍是 renderer 唯一資料來源；短生命週期 export-only surface 重用同一 renderer，但不會 commit 或成為 active surface。

Main 採用 transaction outcome 時，commit boundary 只替換 plain runtime
references 與 scalar metadata；property setter、Tk variable、callback、collection
mutation、filesystem 與 UI refresh 都不在 commit 內。UI projection 失敗不回復已
commit 的正式 state，而是由 Presentation 的 `projection_stale` guard 鎖住後續
mutation，直到使用者執行「重新整理全部畫面」且五張輸入表、Results Tree、材料
摘要、Preview、Project／DXF／CAD status、selection 與 action state 全部成功重建。

Changed-fingerprint Review 復原的 member 配對由 `review_recovery.py` 管理；純 `recovery_source_geometry.py` 只以完整相同來源集合、來源圖層／用途及逐段原始 WCS 幾何提供備援證明，沿用原 matching 容差、唯一性及候選不重用契約。證明不寫入 workflow、不搬高程或採用關係；舊高程／綁定／確認仍依 changed-source 規則重驗，候選完整 state 只在原接受交易中採用。既有 SourceGeometry 已保存必要證據，不增加 persistence 格式。

## 7. Major Data Flows

### 7.1 DXF Import and Review

```mermaid
flowchart LR
    File[DXF File] --> Read[Read entities<br/>OCS to WCS]
    Read --> Recognition[Recognition / Association / Validation]
    Recognition --> World[WCS DXFImportResult]
    World --> Review[DXFReviewWorkflow]
    Review --> Manual[Manual modification<br/>Confirmation / Exclusion]
    Manual --> Projection[World or Local projection]
    Projection --> Outcome[DXFImportDialogOutcome]
    Outcome --> Rows[Project rows]
    Rows --> Project[ProjectDataModel]
```

`world_result` 是 WCS canonical result。Local coordinate 不覆寫 WCS，而是由 `CoordinateSystem` 產生 derived `result`。

完成 Review 後，`DXFImportResult.to_project_rows()` 將 active coordinates 轉成 Project rows。只有正式 Waler、Strut 與 Brace rows 進入 `ProjectDataModel`；DXF source handle、layer、recognition metadata、Column、Beam 與 CornerBrace 詳細資料保留在 DXF state。

圍令切割以 `waler_identity.WalerSubjectKey` 區分工程子段，真實 handles 與 root source identity 保留來源用途。
`WalerSplitState` 保存全 Review 有序操作與節點自有輸入；`DXFReviewWorkflow` 是唯一 live owner，
`DXFImportResult.waler_splits` 是其不可變投影。高程仍由 `MemberElevations` 擁有，隱藏父段的紀錄保留 dormant。
切割前的 immutable protection facts 與切割後 staged facts 分開；pure operations／canonical terminal core 負責幾何與證據，
transaction adapter 在所有投影完成後才採用。取消保護當前有效依賴，沒有全案 snapshot undo。
同指紋的 recognition／disk Resume／來源還原共用 `waler_split_replay`；不同內容僅按 root 配對並隔離舊切割。
Review 2 選用 `waler_splits` v1，Project schema 5 與 Solver rows 不變；正式集合與同次 ID mapping 只含現存葉節點。
禁止點組合及 300 mm predicate 由 Domain `waler_constraints` 共用，DXF 不依賴 Algorithms。

### 7.2 Solver

```mermaid
flowchart LR
    Project[ProjectDataModel] --> Builder[SupportInputBuilder<br/>WalerInputBuilder]
    Builder --> Input[Solver Input]
    Input --> UseCase[Optimize Use Case]
    UseCase --> Algorithm[Support / Waler / Global Algorithm]
    Algorithm --> Result[Solver Result]
    Result --> ResultModel[ProjectResultModel]
    ResultModel --> Output[Preview / Material Summary / Export]
```

Support Solver 以 Zoning 為 use-case boundary。Single Waler Solver 以一根獨立 Waler 或完整雙圍令建立候選。Global Waler Solver 先取得獨立候選／不可拆的共同候選，再作 exact global selection。Solver Dialog 負責背景執行與顯示，不自行實作搜尋流程。

雙圍令的 owner 分工如下：`dxf_import/double_waler_recognition.py` 在原 source scope 內產生 immutable 對稱／子 envelope facts；adapter 負責 prepared-root 與合法 LINE assembly 接點。`double_waler_models` 保存真實 parent、兩 child subject 與解除意圖，不建立人工切割操作。`double_waler_contacts`／`double_waler_contact_refresh` 管理真實 terminal、伙伴 own face 與只供排料的 own axis；formal contact 與 layout permission 分開查詢。

`waler_group_contract`／`waler_connection_facts` 是 Application 的正式 row 組合驗證與關係投影 owner；`optimize_waler_pair` 包裝當前 immutable inputs，委派既有搜尋及 evaluator。Algorithms 的 `SharedWalerCandidateOptions` 只表示已評估的不可拆兩 plan，不讀 DXF／Project／GUI。`double_waler_results`／`double_waler_editing` 負責採用、歷史選用及 Editor 原子 staging；歷史只存 versioned 共同候選 link，正式 rows 仍是目前分組唯一 truth，沒有另存 station frame。

DXF 設定兩頁籤共用既有 Workflow revision draft，一次提交。`double_waler_persistence` 與 `double_waler_recovery` 驗證巢狀 v1 source state，parent 與兩 child 都須一對一匹配；來源失配時保留原資料並要求確認，不用 parent 證據代替 child 幾何。Project schema 6 的限定空欄 adapter 在原 schema 3 adapter 之後、現行 hydration 之前執行；result format 維持 1。

圍令人工設定由 `waler_pair_models` 保存 typed unordered source pairs，身分沿既有 handles／usage／root、child 或 split leaf subject，不用 W 編號或 G，也不新增 assembly／joined owner。`waler_pair_projection` 是目前雙端綁定與占用的唯一來源：完整綁定的失效意圖仍占兩支，任一端 unresolved／changed-content 不占用；完整衝突整區 quarantine、不挑 winner。工程 assessment 透過 `waler_pair_engineering` 使用既有 Application group／connection facts 與有效設計，不在 Presentation 複製工程規則。A／B 安全門檻與 C 可保存意圖分開，正式匯入／Solver gate 不變。

`waler_pair_permission_context` 只提供 operation-local immutable proof；scoped contacts 在 private prepare 先撤舊 grant，再依 exact 原 assembly／兩 subjects／own evidence、目前關係／設定／fingerprint／result／revision／政策重驗。意圖、同 root 或舊 authority 字串不能授權第三支。`pair_settings_transaction` 隔離完整 mutable owner graph 及 importer 能力，兩頁最後重驗後一次 publish；`waler_pair_lifecycle` 在辨識／Review 重建／來源恢復沿同一流程撤權重算，association 消費已解析 contacts，避免 legacy refresh 復活舊權限。失敗不改 live owners 或 cache。

`double_waler_persistence` 明確讀寫具名 `double_waler_settings` 與 `double_waler_settings_requires_review` format 1；Workflow 有／無 result、Pause／recovery 都接 owner，result 只攜 immutable 意圖 snapshot，debug serializer 不建立另一份設定。unknown／corrupt／conflict 保留整段 JSON，鎖圍令修改與 Complete，原 raw 不變時仍容許支撐／其他 Review 與 Save；serializer 不判 runtime 占用。Project schema 6／Review 2／result 1 維持，Completed Open／Save 不重建正式 rows／歷史，沿原 atomic save。新 reader 往返保證不延伸為舊程式安全編輯新 Review。

`project_row_context`／`waler_group_projection` 共用正式轉換與工程面板的命名、保留名稱及 source→member／G mapping，G 只屬當前 snapshot。`waler_pair_view`／`waler_settings_page` 透過原 editor 呈現搜尋新增、origin 對應移除及按需詳細資訊；Tk／ttk 由 Dialog 注入。列表與面板只綁來源，詳細資訊使用同次 private preparation 的 staged result，短期 cache 綁完整 baseline／draft；套用不信 UI cache。支撐原新增、占用與下游效果契約維持。

Main 在 Solver input snapshot 建立後立即向 Application `SolverOperationRegistry` 登記；Dialog 啟動 worker 時再建立 execution identity 與 read-only cancellation token。有效且非 no-op 的 CAD add／update 在正式 Project mutation 前使所有 open／running handles stale，並只對 running execution 發出合作式取消。Dialog completion 必須同時通過 registry disposition 與 Main 既有 mutation guard，才可採用 result、diagnostics、calculated time、Support candidate cache 或 Single Waler memory。registry 是 runtime-only lifecycle truth，不複製 `ProjectDataModel` 或 `ProjectResultModel`。

### 7.3 Persistence

```mermaid
flowchart LR
    Data[ProjectDataModel] --> Service[ProjectService]
    Results[ProjectResultModel] --> Service
    DxfState[DXF State] --> Service
    Asset[DXF Asset Metadata] --> Service
    Service --> Persistence[Project Persistence]
    Persistence --> Json[project.json]
    Persistence --> Managed[source/source.dxf]
    Json --> Load[ProjectService.load_project]
    Load --> Prepared[Prepare and validate canonical payload]
    Prepared --> Hydrated[HydratedProject]
    Hydrated --> Inspect[Inspect managed DXF]
    Managed --> Inspect
    Inspect --> Main[SupportInputApp adopts state]
```

Save 時，`ProjectService` 建立正式 payload；Persistence 驗證 schema 與 Domain rows，並以 staged files 保存 JSON 與 managed DXF。驗證成功後才替換正式檔案。Project JSON 維持 `.tmp`、atomic replace 與 `.bak`；managed DXF rollback 成功後清除 `.rollback`，rollback 失敗則保留該 recovery artifact 並回報絕對路徑。下一次 save 若發現既有 `.rollback`，會在建立 temp 或替換檔案前拒絕。

Load 時，`ProjectSerializer.prepare_for_load()` 先檢查版本，只有明確 schema 3 委派 Application 的純資料 `schema3_project_adapter.py` 轉換已知舊 rows／scalar 成果，再完整驗證現行表示；`validate_for_load()` 委派同一入口並維持原回傳契約。adapter 不讀檔、不依賴 Infrastructure／UI、不執行搜尋或工程 evaluator。schema 4／5 不使用這個補值例外。

`ProjectService` 用同一份 canonical payload 建立 `ProjectDataModel`、單一 `ResultHistory` 與 DXF lifecycle state，完成 staged hydration 後才進行既有 managed DXF inspection／repair，最後由 Main 一次採用並刷新 UI。raw JSON 不被改寫或成為另一份可編輯工程真相；舊計算資訊只作歷史來源，不能反向覆蓋目前工程輸入。開啟不 dirty，明確保存仍寫 schema 5。

## 8. Accepted Architecture Debt

| Accepted debt | 接受原因 | 重新評估時機 |
| --- | --- | --- |
| Solver Presentation 仍有少數 Algorithms dependency | 目前主要用於預設值、diagnostics、cache metadata 與顯示，不取代 Solver use case | Solver UI 開始自行判斷合法性、重算工程分數，或 Solver 規則頻繁造成 UI 漂移 |
| CAD event transaction 仍在 Main | Mapper 已封裝幾何映射，現有 typed transaction、ACK unresolved guard 與投影恢復有整合測試；再拆會同時影響 ACK、binding、monitor 與 save guard | 增加更多 CAD update 類型，或 Main 對 CAD application rules 的理解持續增加 |
| Application／Infrastructure 未完全 Dependency Inversion | 目前只有一套 project persistence 與 export implementation，額外 port 的收益有限 | 需要替換 persistence backend、headless service 或第二種 adapter |
| `DXFImporter.convert()` 同時主持 reader 與 recognition pipeline | 兩者共享 DXF document、tolerance 與 source provenance，現有責任仍具 cohesive 性 | 需要多種 reader、串流辨識或獨立 recognition service |
| `DXFImportResult.to_project_rows()` 知道 Project row contract | 它是明確的 DXF → Project boundary，且 metadata isolation 有測試 | Project schema 大幅變更、出現第二種 consumer，或 conversion 開始依賴 Main |
| Main 直接呼叫 terminal export adapter | Export 是使用者觸發的終端 I/O，Main 負責檔案對話框與結果提示 | 需要批次、CLI、server-side export 或多個 Presentation client |
| Main／Dialog 檔案仍較大 | 大部分剩餘內容是 cohesive UI layout、rendering 與 interaction | 出現難以獨立測試的完整 workflow、頻繁修改衝突，或同一 state 出現多個 owner |

Accepted debt 不是自動待辦清單。只有在觸發條件出現、責任開始混淆或變更風險提高時，才重新評估。

## 9. Architecture Guardrails

Architecture tests 用來防止未來開發，尤其 AI-assisted development，不小心破壞 dependency boundary。

目前測試保護：

- `main.py` 不直接 import `bracing_optimizer.algorithms.*`。
- Domain 不依賴 Application、Algorithms implementation、Presentation 或 Infrastructure。
- Algorithms 不依賴 Application 或 Presentation。
- Solver core 與 use cases 不依賴外部 adapter。
- Infrastructure 不依賴 GUI layer。
- Presentation modules 不反向 import Main。
- DXF package root 只公開核准的 public API，repository internal code 從 owner module 匯入。
- DXF private helper 不從 package root export。
- DXF 非 UI modules 不依賴 Tkinter。
- DXF Recognition core 不依賴 Review 或 Presentation。
- `DXFReviewWorkflow` 不直接或間接依賴 Dialog、Controller 或 Preview。
- Dialog 不保存第二份 Workflow-owned Review fields。
- DXF provenance metadata 不進入 Project／Solver rows。
- Project UI 將 DXF apply、payload、hydration、persistence 與 result staging 委派給 Application components。
- Manual Support plan editing 不在 Main 複製 Solver 工程規則。

Architecture tests 保護責任與依賴方向，不保證所有檔案都小，也不要求所有實作符合形式上的完全 Dependency Inversion。

新增跨層依賴前，應先確認：

1. 新依賴是否讓外層取得不應擁有的工程規則。
2. 是否建立第二份正式 state。
3. 是否繞過既有 Application use case。
4. 是否讓 Domain 或 Algorithms 知道 GUI／檔案格式。
5. 是否需要新增 architecture test 防止 boundary 回退。

## 單支支撐重算的責任分工

`single_support_input.py` 建立獨立 session 輸入、辨識正式已勾來源與最近作用鄰支；共同方向與完整幾何排序沿用 `SupportInputBuilder`。`support_candidate_pool.py` 抽出原分區 Phase 1 的 cache／生成協調，供 `OptimizeSupportZone` 與 `OptimizeSingleSupport` 共用，沒有新增搜尋政策。

`optimize_single_support.py` 只生成目標完整單位並呼叫既有 certified pair evaluator。`single_support_adoption.py` 重建語意 baseline、重新驗證候選，在目前正式 state 的副本準備新的逐構件方案、批次、選用、時間及保存投影。Main 將結果與 staged cache 一次提交，再刷新畫面；提交後 projection 失敗維持新 state 與既有 guard。

`SingleSupportSolverDialog` 沿用 thread bridge 與 `SolverOperationRegistry` 的 `single_support` kind。Run 不提交成果或 cache，Apply 才採用；工程修改有成果 effects 時仍全取消、兩類 cache 全清空，沒有 scoped registry。局部搜尋配對資料只存在 Dialog session；正式採用轉入共用 schema 5 歷史，再排程一次完整結果驗證。

## 設計分區與型式的 ownership

`domain/member_design.py` 定義 v2 不可變型式、四槽分區、typed assignments、托梁設定及純 resolver；`domain/support_design.py` 保留 v1 相容。`domain/section_width.py` 提供 H 斷面寬度與 1 mm 非阻擋比較。`ProjectDataModel.support_design_settings` 擁有已採用清冊；v2 的 typed assignments 為歸屬真相，row Zoning／材料、高程 map 及來源高程均為同次產生的相容投影，v1 保留原 row 歸屬。`DXFReviewWorkflow.support_design_state` 另擁有 source-bound Live Review 設定，與 Main 不互相同步。

中立的 `SupportDesignSettingsDialog` 接收 immutable context 與提交 callback，v2 使用 `MemberDesignSettingsDialog` 三頁草稿，Main／Review adapters 各自提供五類成員與資格。Main 使用正式 rows 及輔助設定清冊；Review 使用 DXF-owned 唯一來源與正式幾何，缺分區／高程可回設定修正，幾何／來源 blockers 不能繞過，不要求先人工確認。共用元件不讀取 importer 或另一個 owner。

`application/member_design_projection.py` 負責完整引用、材料用途及 canonical 投影驗證；`auxiliary_design_members.py` 保存 Beam／CornerBrace 最小身分，以來源 key 與 sources v2 一對一。`engineering_constraint_projection.py` 仍以原純工程 predicates 重建有效 contribution；`beam_design_relations.py` 只產生唯讀關聯。Application 不依賴 DXF model，正式交接由 `member_design_port.py` 與一次性 role mapping 連接兩個 owner。

v2 Review 的來源準備以既有幾何條件辨別重複圖元，不向高程查詢提供臨時零值；既有高程紀錄、獨立來源與不可用來源仍走原護欄。來源 alias 不保存為第二個獨立構件，正式 owner 的完整 handles 仍保護原圖元。工程連接始終要求有效同高程。此設定只在來源準備 context 生效，不發布為工程資格。

`design_conversion.py` 以獨立 Application 草稿保留舊材料／高程並列差異，既有 paused Review 由 DXF-owned adapter 另行準備；Main 最後一次採用兩份設定，取消／stale／失敗不改正式 owner。schema 6 承載 settings v2／auxiliary v1／sources v2，Review 外層 2 與結果格式 1 不變；保存只驗證投影，不觸發辨識、求解或驗證成果。

`support_design_editing.py` 準備完整 Project 交易並比較 baseline；`support_design_result_changes.py`、工程編輯、材料定義與 CAD adapter 都改接 `history_input_changes.py` 的保留／pending 交易。換料不立即重驗 issue，改派不拆容器。正式提交保留 registry barrier、合作取消、兩類 cache 清除與 projection guard；一般修改不再要求清成果確認。`support_design_import.py` 的設定清冊、resolver、寬度比較、首次匯入 mapping 與 Review ownership 維持原責任。

型式改號的不可變轉換及引用同步由 `domain/support_design.rename_support_form` 提供；共用 Dialog 先驗完整草稿，再採用改號結果。Application 的 `support_design_result_changes.py` 僅在完整清冊替換及全部工程語意皆等價時，將仍有效的 ResultHistory 驗證 proof 轉接至新設定，沿共用歷史交易提交；全域 semantic input、proof 格式及規則版本不變。這不呼叫 evaluator、不修改唯讀 result_items 或新增批次，原 pending／過期證據不會因此通過；真實材料／歸屬變更仍統一 pending。GUI 的接續選取、焦點、捲動與寬度面板只屬 Presentation。

Project schema 5 保留選用 top-level `support_design_settings` v1，缺省保持 legacy。schema 4 的 retained source 只由舊格式 contract／讀取 adapter 處理；相同 set_id 跨分區轉為同一批次，schema 5 不寫回該欄位，也不以它決定目前 shared 合法性。

## 方案歷史及目前驗證的 ownership

`ProjectResultModel` 擁有一份 `ResultHistory`：不可變的 `PlanRecord` 完整排列、`CalculationBatch` 來源、每構件唯一選用與最新驗證。相容 `result_items` 是可複製、與正式模型隔離的唯讀投影；所有修改須回到 staged Application API，不可改投影充當提交。

`result_validation.py` 負責不可變 snapshot、適用簽章及原子發布；`result_validation_context.py` 建立攜帶必要高程／來源相依的目前工程投影；`result_validation_engineering.py` 重用 Domain／Algorithms 的固定排列 predicate。完整幾何先建鄰接，再套目前選用，缺失中間成員不 bridge。舊 worker 在 input／layout／selection／rule signature 改變時丟棄，不自動重跑。

`manual_result_history.py` 保留同案人工覆寫與必要 shared 原子性；Editor 僅評估 draft 單支，不自動重算組合。`result_status.py` 供雙頁籤、主／popout renderer、材料摘要及 exporters 使用同一目前狀態。保存與匯出只做結構驗證及投影，不呼叫工程 evaluator。Infrastructure 維持暫存、重讀驗證、atomic replace 與 rollback，Domain／Algorithms 不依賴 GUI 或檔案。

### v2 DXF 初始設定責任

`initial_design_settings.py` 是 source-bound 純規劃服務，只為確定新來源提供暫時的 0／100 mm context 與正常設定；membership 只依高程分桶（0 mm 一般四類、100 mm 第二層圍令），`initialization_plan` 回傳本次新建區／型式供同次補齊重用。`initial_support_zoning.py` 已不在初始化路徑上（保留 helper 與其測試供其他 consumer），不新增 Domain grouping authority 或距離政策。`DXFReviewWorkflow` 擁有私有 stage、來源生命周期、bounded 補齊與 revision／fingerprint publish：`_seed_initial_design_settings` 在 `_recognize_staged` 的第一次 `project_waler_lifecycle` 前執行，角撐 `finalize_result_body_dispositions` 也移到該處之前且仍只一次，`_body_disposition_inputs` 守門 pair 準備未改寫其輸入。成功後仍只有普通 MemberDesignSettings／Beam setting truth。Main／Dialog 僅提供只讀保留名稱及既有呈現，不複製幾何規則。

`WalerPlanarSideEvidence` 與正式 terminal topology 為不同 outcomes。跨高程 query 共用有限幾何 helper，但只進入接觸側解析；From／To、端點、forbidden points、association 仍消費同高程正式事實。來源材料量測在設計投影前保存運行期間的唯讀 facts，未新增 Project 設計材料權威或 wire version。

ReviewItem 的角撐確認 subject 是既有 body／repair identity 的運行期間投影；confirmation map 格式不變。獨立確認不依賴顯示編號，既有 source exclusion 仍按根來源處理，不能混用確認與排除身分。
