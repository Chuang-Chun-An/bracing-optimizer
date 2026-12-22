# 系統流程

## 1. Purpose

本文件說明 SupportOptimizer 在使用者發起操作後，runtime state 如何流動，以及：

- Trigger 是什麼？
- Temporary／staged state 在哪裡？
- 什麼時候 commit 成為正式狀態？
- Failure、Cancel 或 rollback 時怎麼處理？

相關文件的責任如下：

- [ARCHITECTURE.md](ARCHITECTURE.md)：Component 責任、state ownership 與 dependency direction。
- [DOMAIN.md](DOMAIN.md)：工程實體、工程限制與共同語言。
- [SOLVER.md](SOLVER.md)：候選生成、搜尋、評分與 Solver policy。
- `WORKFLOW.md`：操作發生後，runtime state 依序如何改變。

本文件以目前實作為主。尚未實作、但已由產品確認的行為會標示為 `Confirmed Desired Behavior`，不得解讀為目前 runtime 已有的功能。

### OpenSpec change 文件閱讀方式

OpenSpec change 的文件有不同責任，不應把 `proposal.md`、`design.md` 與
`spec.md` 當成同一份文件的不同版本：

| 文件 | 主要用途 | 何時閱讀 |
| --- | --- | --- |
| `proposal.md` | 用白話說明問題、目標流程、範圍與不變事項 | 判斷是否採用這個方向時先讀 |
| `design.md` | 說明技術方案、架構對齊、取捨與被拒絕的替代方案 | 準備實作，或流程仍可能調整時閱讀 |
| 相關 `spec.md` | 定義可觀察行為、工程規則、邊界與失敗語意 | 實作或修改測試前閱讀直接相關的區段 |
| `tasks.md` | 定義實作依賴順序與驗證條件 | 開始執行 change 時閱讀 |

建議順序為：

```text
proposal.md
    ↓ 確認方向
design.md
    ↓ 確認方案與取捨
相關 spec.md
    ↓ 確認精確行為與邊界
tasks.md
    ↓ 依序實作與驗證
```

不需要為了理解一個 change 而閱讀所有既有 spec。Proposal 應包含
「閱讀指引」，列出本次 change 直接相關的 capability、Requirement 或
scenario；若缺少閱讀指引，應先從 `proposal.md` 的 Modified Capabilities
與 scope 推導最小閱讀範圍。

Proposal 的開頭應先提供 30 秒摘要，至少包含：

- 現在遇到的問題。
- 改完後使用者或工程流程會看到的主要變化。
- 一段現況到目標的白話流程。
- 哪些行為維持不變。

必要的 domain term 應在第一次出現時用白話解釋。候選排序、資料欄位、
state machine、fallback 等實作細節，應留在 `design.md` 或 `spec.md`，
不要讓 proposal 成為 spec 的縮寫。

### OpenSpec artifact 的固定輸出結構

上述閱讀方式必須實際輸出在文件內，而不是只由 Agent 在對話中提醒。
未來產出的 OpenSpec 文件應遵守以下結構：

#### `proposal.md`

文件開頭依序提供：

1. `## 閱讀導航`：用表格列出 P0「現在必讀」、P1「實作前閱讀」、P2「需要時再讀」。每一列都要包含要回答的問題、文件／段落與閱讀目的。
2. `## 快速摘要`：用 3～5 點說明問題、決定、主要流程變化與不變事項。
3. `## 現況與目標`：用 Before／After 或現況／目標對照。
4. `## 主要流程`：用短流程圖或編號步驟描述使用者可理解的流程。
5. `## 不變事項`：列出本次 change 明確不會改變的行為。

之後再放 OpenSpec 標準的 `Why`、`What Changes`、`Capabilities` 與
`Impact`。若存在多份相關 spec，必須另外列出「本次先不用看」的
文件或區段；不要要求使用者閱讀整個 `openspec/specs/`。

#### `design.md`

文件開頭依序提供：

1. `## 閱讀導航`：指出哪些 Decision 是實作者現在必須理解的，哪些是只有遇到特定模組或風險時才需要閱讀。
2. `## 方案摘要`：用一段文字或流程圖把技術方案對應回 proposal 的主要流程。
3. `## 決策對照`：列出 Decision、選擇原因、被拒絕的替代方案，以及會影響哪些 spec／task。

詳細的 Architecture Alignment、state ownership、相容性、風險與
Migration Plan 放在後面，不讓讀者一開始就被實作細節淹沒。

#### `spec.md`

在 `Purpose`（新 capability）或 `## ADDED / MODIFIED Requirements`
之前提供 `## 閱讀導航`，把 Requirements 分成：

- 這次行為一定要理解的 Requirements。
- 只有修改特定模組或測試時才需要閱讀的 Requirements。
- 本次 change 不涉及、可以先跳過的 Requirements。

每個 Requirement 仍須保留完整的 SHALL／MUST 規則與 WHEN／THEN
Scenario；閱讀導航只是降低閱讀成本，不得刪除規範內容。

#### `tasks.md`

開頭提供 `## 實作前閱讀`，列出開始每個 task group 前必須閱讀的
proposal、design Decision 與 spec Requirement；每個 task 另外標示其
對應的行為或驗證條件。

如果某一份 artifact 不需要建立，應在上一層文件的閱讀導航中明確寫出
「不需要此文件」及原因，而不是讓使用者自行猜測。

### OpenSpec archive 與開發歷程

Codex 透過 `.agents/skills/openspec-archive-change/SKILL.md` 完成 archive move 後，
會呼叫專案的 development-history updater，將 archived change 的日期、名稱、路徑、
完成摘要、capability 與實際驗證狀態寫入 `docs/DEVELOPMENT_HISTORY.md`。新條目位於
「Codex／OpenSpec 封存紀錄」區塊最上方；更新器不得修改人工補充或截至
2026/09/28 早上的起始歷史。

相同 archived change 可安全重跑補寫，不會產生重複條目。若 archive 已成功但開發
歷程寫入失敗，archive 維持成功，Codex 必須回報「開發歷程待補寫」、archive 路徑、
錯誤原因與重跑方式，不得將 change 移回 active changes。

此自動更新由 Codex archive workflow 保證。直接執行原生 `openspec archive` CLI
不包含此專案 hook，也不會自動執行 Git、GPT、Copilot、LINE 或其他外部平台操作。

## 2. Workflow State Overview

### 2.1 Authoritative state

| State | Runtime owner | 意義 |
| --- | --- | --- |
| `ProjectDataModel` | Main Application session | 正式 Project input：Walers、Struts、Braces、Inventory、Material Specs |
| `ProjectResultModel` | Main Application session | 全部方案／批次、唯一選用、最新驗證、求解時間及材料 projection |
| Live DXF Review state | `DXFReviewWorkflow` | WCS result、projected result、ReviewItems、manual decisions 與 coordinate state |
| Paused DXF Review state | Main／Application session | Live session 關閉後的 serialized resume state |
| Durable DXF state | Project payload／persistence | 保存後的 workflow status、resume state 與 managed asset metadata |
| Solver snapshot／execution lifecycle | Application `SolverOperationRegistry` | 從 input snapshot 建立到 Dialog 關閉的 open／running／stale／closed state、execution identity 與 cancellation source |

Runtime-only state 包含：

- Support candidate cache。
- Single Waler Solver memory。
- Solver operation handles、execution identities 與 cancellation tokens。
- Same-session DXF `world_result` cache。
- UI selection、viewport 與 editor draft。
- `project_dirty` indicator。

這些 runtime-only state 不會當作完整 Solver cache 保存至 Project。

### 2.2 Temporary state 與 committed state

Temporary／staged state 包含：

- Solver worker 尚未完成的計算。
- Global Waler worker 中尚未形成合法 solution 的候選與診斷。
- Application service 建立、等待 Main 採用的 staged Project／result。
- Editor 中尚未通過基本格式檢查的輸入。
- Persistence 尚未替換正式檔案的 temporary output。

Committed current state 是已由 Main 採用的：

- `ProjectDataModel`。
- `ProjectResultModel`。
- Serialized paused DXF Review state。
- DXF lifecycle status。
- DXF asset metadata。

Solver operation 的 Running、temporary candidate 或 worker state，不是 `ProjectResultModel` 本身的 destructive state transition。

在新結果 commit 前，既有 committed result 保持不變。

Project load、Support／Single Waler result adoption、Material Spec 與 CAD
mutation 依序分成 `stage → commit → projection`：stage 完成所有可能失敗的
validation、copy、serialization、summary、metadata、cache 與 DXF state 建立；
commit 只做 plain reference／scalar assignments，不呼叫 property setter、Tk
variable、callback、filesystem 或 collection mutation；projection 才刷新 widgets、
Preview 與狀態顯示。

commit 後若 projection 失敗，正式 state 不 rollback。Main 設定
`projection_stale` 並阻止 Project／result／Material Spec／Solver／CAD mutation 與
save；此時主選單會在「專案」與「說明」之間暫時顯示「⚠ 重新整理畫面」，
使用者只能先執行此恢復命令。正常狀態不顯示該選單項目。只有五張輸入表、Results
Tree、材料摘要、Preview、Project／DXF／CAD status、selection 與 action state
全部成功重建才解除 guard；既有「更新圖面」與 CAD「重新顯示狀態」都不是完整
恢復入口。

### 2.3 DXF lifecycle status

| Status | 意義 |
| --- | --- |
| `NONE` | 沒有進行中的 DXF Review，也尚未完成本專案的 DXF import lifecycle |
| `REVIEW` | Review 尚未完成；Dialog 可已關閉，但 serialized resume state 仍存在 |
| `COMPLETED` | DXF Review 已完成，辨識結果已套用至 Project |

```mermaid
stateDiagram-v2
    [*] --> NONE
    NONE --> REVIEW: Start DXF Review
    REVIEW --> REVIEW: Pause / Save / Resume
    REVIEW --> COMPLETED: Complete and apply successfully
    COMPLETED --> [*]: Continue editing in Main
```

`COMPLETED` 不表示 Project input 永遠不能修改。後續 Main／CAD 修改若破壞原 DXF binding，binding 會標示為 stale。

一個 Project 只匯入一次 DXF；完成後不啟動另一份 Review，也不續作已完成 Review。首次匯入的 Append／Replace 只決定追加或取代專案既有人工／CAD 構件。

## 3. Application Startup

### Trigger

使用者啟動桌面程式。

### Flow

```text
main.py
→ 建立 Tk root
→ build_dependencies()
→ SupportInputApp
→ 初始化 Application state
→ 啟動 CAD event polling
→ Tk mainloop
```

啟動後目前 state 為：

- 空白 `ProjectDataModel` 與 `ProjectResultModel`。
- 已載入預設 Inventory 與必要 Material Specs。
- 無目前 Project path。
- `dxf_workflow_status = NONE`。
- Solver memory 與 Support candidate cache 為空。
- `project_dirty = false`。

初始化完成即成為目前 runtime state，但尚未建立磁碟 Project。初始化失敗時不會產生半完成 Project 檔案。

## 4. New / Open / Close Project

```mermaid
flowchart TD
    Trigger[New / Open / Close] --> Dirty{Project dirty?}
    Dirty -- No --> Action[執行操作]
    Dirty -- Yes --> SDC[Save / Discard / Cancel]
    SDC -- Save success --> Action
    SDC -- Save failed / Cancel --> Stay
    SDC -- Discard --> Action
```

### 4.1 New Project

| Item | Current behavior |
| --- | --- |
| Trigger | 使用者選擇建立新專案 |
| Dirty prompt | `Save / Discard / Cancel`；Save 只在回報 `saved` 後繼續 |
| Temporary state | 新的空白 model、預設 Inventory 與空 result |
| Commit | navigation guard 允許後，Main 才採用新 `ProjectDataModel`／`ProjectResultModel` |
| Side effects | 清除 Project path、DXF state、Solver caches；workflow 設為 `NONE`；刷新 UI；清除 dirty |
| Failure／Cancel | Save As 取消、Save 失敗或 Cancel 都不執行 reset；保留目前 Project、results、DXF state 與 dirty |

### 4.2 Open Project

| Item | Current behavior |
| --- | --- |
| Trigger | 使用者從「檔案 → 開啟專案…」開啟單選對話框；清單每次由 repository 現況建立，取消對話框不改變任何正式 state |
| Target validation | 沒有專案時先提示並結束；選取後先重新確認目標檔仍存在，再進入 navigation guard，因此空清單、取消或目標失效都不開啟 dirty prompt |
| Dirty prompt | `Save / Discard / Cancel`；Save 只在回報 `saved` 後繼續 |
| Temporary state | 經驗證的 payload、DXF asset report 與完整 `HydratedProject` |
| Commit | navigation guard 允許後才 load；Main 一次採用 Project input、results、DXF state 與 workflow status |
| Side effects | 以全新 runtime Solver cache references 與 `dirty=false`／空 reason 同次 commit；之後刷新 UI |
| Failure／Cancel | Save As 取消、Save 失敗、guard Cancel 或 Load failure 都不採用新 state；目前 Project 與 committed results 保留 |

正式 Windows onedir 成品的可寫 `project_cases/` 初始預置 `Y05車站第一層支撐` 與 `Y29車站第一層支撐`；每案只含 `project.json` 與 managed `source/source.dxf`。兩案由 tracked release asset 快照在 build 時逐檔建立，不從 repository root 的 runtime `project_cases/` 取材。Source run、測試環境或其他未預置案例的合法部署仍在 repository 不存在時建立空目錄。

預置案例沒有特殊 runtime 身份：Open、Save、Save As 與 Delete 都沿用一般 managed Project 行為。初始成品不含 `project.json.bak`；第一次儲存既有案例時才由 persistence 建立上一版備份。使用者刪除預置案例後，系統不在同次執行或下次啟動自動補回。

Load 會恢復 result visibility 與 paused Review state，但不恢復 runtime Solver cache。

Project schema compatibility 在 persistence boundary 先分類版本；`schema_version` 必須是排除 bool 的正整數，只有欄位不存在才視為 missing，future version 直接拒絕。目前 writer／上限為 6。明確 schema 3 先走原限定 adapter，再對 known schema 3／4／5 的合法 Waler 舊 row 補缺少的空字串 `SharedLayoutGroup`；已有合法字串保留，其他缺欄／未知欄／壞型別不修。schema 6 缺此欄或非字串拒絕；missing／1／2 仍須直接符合現行結構，不猜版本或把壞檔降級。含新版雙圍令 link／source state 卻缺正式 group 欄位時，不能藉舊版本號修補。

完成限定適配後，同一份 canonical payload 才進入嚴格 row／result hydration。必要 table 必須存在，optional table 可省略；已提供 rows 須符合現行完整欄位集合。失敗回報可辨識 table、row、field 的原因，不覆寫來源。Open 不 dirty、不搜尋、不重新辨識；明確 Save／Save As 成功才沿原備份／原子替換流程寫 6，result format 維持 1。

### 4.3 Close Application

| Item | Current behavior |
| --- | --- |
| Trigger | 使用者關閉主視窗 |
| Dirty prompt | `Save / Discard / Cancel` |
| Save | 只有 Save 回報 `saved` 才繼續關閉 |
| Close commit | 停止 CAD polling、保存 UI-only window state、結束 Tk root |
| Failure／Cancel | 不關閉；目前 Project 與 committed results 保留 |

New 與 Open 共用同一個 decision-only navigation guard。Guard 不執行 reset 或 load；只回傳 `proceed`／`cancelled`，destination-specific destructive action 維持在 guard 之後。

## 5. DXF Import and Review

### 5.1 Trigger and lifecycle

使用者選擇 DXF 匯入時：

- `NONE`：選取 DXF 並開始新 Review。
- `REVIEW`：繼續目前 Review。
- `COMPLETED`：不重新開啟 Review，提示後續應在 Main 修改。

選檔取消不修改 state。

### 5.2 Recognition and Review flow

```mermaid
flowchart LR
    File[DXF file] --> Read[Read entities<br/>OCS to WCS]
    Read --> Recognition[Recognition / Association / Validation]
    Recognition --> World[WCS world_result]
    World --> Workflow[DXFReviewWorkflow]
    Workflow --> Review[Manual review<br/>Confirmation / Exclusion]
    Review --> Coordinate[Coordinate projection]
    Coordinate --> Outcome[DXFImportDialogOutcome]
    Outcome --> Decision{Action}
    Decision -- Pause --> Serialized[Serialized Review state]
    Decision -- Complete --> Stage[Stage DXF to Project apply]
    Stage --> InitialZoning[Initial Zoning suggestion<br/>reviewed world geometry]
    InitialZoning --> Project[ProjectDataModel]
```

Live Dialog 開啟期間：

- `DXFReviewWorkflow` 擁有 WCS／projected result、problems、ReviewItems、manual decisions、confirmation、exclusion、coordinate state 與 import mode。
- `DXFImportDialog` 只擁有 selection、viewport、widget variables 與 temporary UI draft。
- Dialog 透過 snapshot 顯示 Workflow state，不直接修改正式 Review fields。

Recognition canonical geometry 維持 WCS。Local coordinate 是透過 `CoordinateSystem` 產生的 projection，不覆寫 WCS result。

Dialog 啟動完整圖層辨識時，先在 Tk 主執行緒擷取分類，背景單一 worker 執行既有 `DXFReviewWorkflow.recognize()`；進度事件經 queue 回到主執行緒。左下狀態區依序顯示固定十個粗階段、適用時的圖層名稱、已耗時及不定進度提示；`n/10` 表示流程位置，不估算時間比例或剩餘時間。角撐內部重試共用本輪最高階段與開始時間，低階段 replay 不使畫面倒退。

執行中停用 Review／Preview 及既有子編輯器操作，暫停、關閉與再次啟動均須等目前工作結束；不提供取消 worker 或部分匯入。畫面只消費 transient progress，不讀取 worker 的部分結果。成功後在主執行緒顯示第十階段並取得完整 snapshot／刷新畫面，失敗沿用既有 workflow semantics；兩者均清理動畫、timer、cursor 與操作守衛。run identity 拒絕舊事件；進度與耗時不寫入 Project／Review payload。

Dialog outcome 主要為 `pause` 或 `complete`。完成 Review 不等於 Dialog 已修改 `ProjectDataModel`；Project mutation 由 Main／Application boundary 執行。

#### DXF 圖層用途的初始預選

開啟 Dialog 時，逐圖層優先使用可合法恢復的已保存分類。沒有保存設定時，若有
適用案例對照表，就只使用表內用途，未列入圖層預設忽略，整份範本略過中文名稱
預選；沒有適用對照表的檔案才依「通用中文名稱 → 忽略」填入用途初值。
明確設定以 layer key 是否存在判定，已保存的 `ignore`／`waler_secondary` 及案例
明確的忽略都保留。來源恢復條件、
精確檔名／專案代碼選表與 case mapping 的 layer-name identity 沿用既有契約；
未知檔案不借用其他案例的特殊對照。精確檔名或專案代碼選中的範本均豁免通用預選。

通用規則以原始名稱的中文 literal substring 比對，採最左側起始 index；僅同起點
才選較長完整詞，不依關鍵字表順序或全域詞長決定。詞表及同義字集中於
`dxf_import/layer_roles.py`，不做 strip、Unicode／簡繁／全半形轉換、空白或標點
移除、英文正規化、拼字修正、模糊比對或內容分析。`ES-圍令H350x350` 可命中，
`圍 令` 不命中。同起點同長度卻對應不同用途是規則配置錯誤，明確拒絕，不新增
使用者 Review blocker 或保存狀態。

名稱命中圍令一律先選第一層，`第二層`／`L2`／數字不自動推測第二層或高程；
通用案的 `圍令背填`／`圍令標註` 仍預選第一層，不設附屬名稱黑名單。若適用
Y29 第一層案例已明確將 `ES-圍令背填` 對照為輔助線，則維持該案例用途。
預選只在初始化時使用，使用者之後改選輔助線、忽略或第二層，不會在 refresh／
重新辨識時被名稱規則覆蓋。實際辨識依目前用途執行；Pause／Resume／Save 沿用
原分類保存與來源驗證，不新增 schema、推測出處或詞表版本欄位。名稱命中不代表
構件辨識成功，也不改工程驗證或完成條件。

#### DXF 圍令第一層／第二層來源分組

圖層用途可指定「圍令（第一層）」或「圍令（第二層）」，表示同一開挖支撐層內
上下排列的兩組來源。可只選一組或兩組並用，同組可指定多個圖層。既有 Y1A、
Y29_test、y29第一層與 Y05 圍令預設都延續第一層，已保存的合法分類優先於預設。
`Y05第三層支撐平面圖.dxf`（Y05-03 範例）以精確檔名優先使用獨立預設：
`S-COLS` 為中間柱，`S-GRID`／`S-GRID-IDEN` 為輔助線，`支撐`、`圍令`、
`角撐`、`托梁` 分別使用同名用途，`S-BEAM` 也預設為角撐，其中圍令仍為第一層分組；其餘未有保存設定的圖層預設忽略，不套用通用中文名稱預選。
因此第三層的 `0`、`I-WALL` 不沿用 Y05 第一層的連續壁預設。
組別不決定 RC／鋼材；兩組沿用既有 HATCH RC 優先序、人工材料修改與幾何門檻。

除下節的 raw LINE 重複幾何例外外，既有會消除獨立工程來源 identity 的 suppression／merge／dedup 都限於同組及原有 source
scope，並在獨立來源高程恢復後才整合。duplicate、overlap、terminal competition、
contact-face 及連接檢核只使用同有效高程的候選；不同高程的平面重疊來源分別保留。
同高程仍須通過原幾何及工程規則，不代表一定可以連接。

W* 仍在既有 Waler model materialization 階段配置，第一層先、第二層接續，組內
順序不變。沒有形成 model 的待修／failed／rejected／excluded source 不占號；
仍存在的 provisional／blocking model 會占號。無第一層 model 時第二層從 W1 開始。
改組或來源增減後，人工決策按 canonical source identity 重驗，連接按當次 ID map
重建，confirmation 按目前完整 signature 檢查，不能從舊 W* 直接搬移。Append 不重編
既有 Project IDs；原有 DXF 新 Strut rows 的 Zoning 留白契約不受分組影響。

Review 構件清單直接顯示全部構件，不提供清單篩選；原角色分類、列順序及組別
標示保留，待修來源與跨組診斷也能查詢，已排除來源仍獨立列出。Preview 的兩組
圍令各有獨立開關，共九個顯示項目，原始外框另計，摘要為 N/9。Preview 顯示控制
與問題總表等級篩選不會縮小構件清單，不改問題總數、確認或 blocking truth，
隱藏來源仍沿用既有最小 focus／工具例外。舊 `waler=False`
只關閉第一層，新第二層缺省顯示；顯示偏好仍只在本機保存。

用途 `waler`／`waler_secondary` 在既有 `layer_classification`／`layer_assignments`
中保存，Pause、cache／disk Resume、Save／rebuild 與可驗證 recovery 保留原 token。
材料用途的既有 JSON 形狀不變；目前 Project schema 6 與 Review state 2
不變。未知用途仍依分類驗證拒絕，不能靜默轉 ignore 或第一層。舊版程式讀取新 token
沒有相容保證，不提供 downgrade migration；沒有 DXF state 的 Project 不補造分組。

#### 圖塊重複 LINE 來源分流

頂層圍令 LINE 在下述圖塊重複略過及 HATCH claims 後，使用專用散線辨識：同
layer／usage／合法來源高程內先列舉所有外緣候選，依固定 `[250,467] mm` 寬度、
兩端各 `<=5 mm` 及全長間距變化 `<=1 mm` 篩選，再以全長鏡射 `<=1 mm` 的最大
基數匹配選最高支持數的唯一對稱結果；完全無可靠對稱才取唯一最寬。競爭與 pairing
歧義先阻擋，最後才吸收有直接來源連通證據的細部與端板。完整 LINE 外框仍受同一
門檻及原來源 authority 限制，其他 root／POLYLINE 的拓撲復原照舊。

成功 rails 成為共同 envelope facts，仍需既有支撐側證據才能正式選接觸面；370 mm
來源可以幾何成立但不會被吸附成材料型號。單線、共線鏈及未歸屬來源為 source-only
error，可定位／排除或修改 DXF；不建立假 W*，亦不新增 source-only 人工正式化權限。
既有有效人工正式化只對 exact source identity 重播，來源改組不猜配。

記憶體幾何 cache 比對 loose policy version、5／1／1、250／467、GeometryTolerances、
完整用途分類、來源 fingerprint、排除及原始 LINE 高程整合資格；舊 automatic LINE
cache 無標記即重建。標記與辨識時來源 context 是 runtime metadata，不寫新 schema。
材料集合不新增為幾何 identity，既有 downstream 材料重播照舊。記憶體／磁碟 Resume
依相同來源資格重建，完成 Project 的一般 Open／Save 不重辨識或修改成果。

Waler root INSERT 先只用自身 WCS 幾何完成一次原有候選／envelope 辨識，凍結
可靠有限外緣、端部及有實際來源支持的 boundary segments；各同用途 CAD layers
準備完成後才分類散線，正式流程重用圖塊結果。圖面來源本身沒有可靠唯一範圍時，
不以包圍框、材料或鄰線補外框。

獨立頂層 LINE 的固定流程為：既有來源保護 → 相同合法 Waler usage／group →
可靠 root finite envelope → 整條在實際區域內（含邊界）→ 與實際有限 boundary
segment 等價，全部成立才自動略過。完整包含只是必要條件；內部斜線、另一位置的
平行線、短子段、部分延伸線及只與虛擬端部重合的線仍走原散線流程。等價要求端點
及雙向有限覆蓋相符，允許反向與 `1e-6 mm` 數值尾差，不用 5／25／50 mm 容差
或最近距離擴張。此例外可在同用途不同 CAD layers 判斷，不跨第一／第二層。

LINE 已有獨立 member identity、binding、高程紀錄、人工線／材料／確認／排除、
保存來源或複合來源成分時，保護優先於自動略過；無效／失配／碰撞／待確認資料
也保留。高程紀錄只以存在作保護；此分類完全不讀 elevation value/status，亦
不依 material／contact face，不補高程或修改任何既有工程高程 gate／驗證順序。

自動略過不刪除原始 DXF／SourceGeometry，不加入 block source_handles、不建立
獨立 W*、候選點、連接、高程 subject、owner 或人工 excluded source。既有 debug
以 `AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY` 記錄 LINE handle／layer／usage、
matched root／實際 boundary fact、containment／equivalence outcome 及 root 是否
excluded，不新增 blocking problem 或人工 restore 操作。原圖元統計保留，只有
candidate／member 數量反映分流。

root 人工排除只停用正式工程效果，原始來源仍可證明重複幾何；已符合條件的 LINE
不因排除、材料／接觸側失敗或 root 恢復而變成替代圍令。人工正式線／材料不改
原始匹配邊界；DXF、usage 或保護事實改變後，沿原安全流程重新分類。保存續作
沿既有獨立來源清單保留舊待修來源，新增保護資料會使相衝突的略過 cache 失效；
不新增保存版本或改 completed Project 的 Open／Save lifecycle。

第三層 DAF 的局部驗收為 D8D／DA3／DA8 完整包含且等價於同一實際長邊，
D8E／DA9 保留原失敗，DAF 約 358 mm 寬度及來源軸不變。原第一層 CA2 亦是
C90 實際長邊的重複表示，因此 fresh import 會少一個獨立候選並使後續 W* 位移；
既有獨立資料仍保護，關聯以來源身分重驗，不把舊顯示號碼當永久身分。

#### DXF 構件清單背景定位

主構件清單選取正式構件、待修或已排除來源時，立即同步既有選取與明細，
但 selection callback、清單同步及延後重繪不把 Review／清單焦點轉到 Preview，
也不以強制焦點或先提升再切回補救。清單原有鍵盤焦點時可繼續方向鍵操作；
使用者另行操作或其他獨立且合法的 UI 行為改變焦點時，背景重繪不搶回焦點。

Preview 尚未建立時不因清單選取建立視窗；已隱藏／最小化時保持原狀，
可顯示且畫布尺寸有效時才原地定位。延後定位以最新 selection／source focus
為準，不以 hidden viewport 作為已完成定位的依據；主動開啟／恢復後沿既有
Map／Configure 與 render scheduler，以有效畫布尺寸定位最新選取。
現有 Preview 關閉入口實際為最小化（`iconic`），不新增隱藏入口或偏好欄位。

主動問題定位、「定位至構件」及需要圖面的候選點／幾何編輯保留既有顯示視窗
行為；圖面選取同步清單沿既有去重流程，不反向搶回 Review 焦點。
角色／高程顯示例外、工程資料、確認／排除決定與儲存契約維持不變。

#### DXF Preview 高程顯示

Preview 的「高程」唯讀單選提供全部、未設定及目前構件／合格來源候選的有效實際值，依整數 mm 精確比對、以 m 三位小數顯示。圍令、支撐、斜撐、角撐與托梁及其來源外框／文字共同篩選；中間柱、連續壁與輔助線沿原開關保留。角色開關及來源繪製資格仍同時適用。

切換只改圖面，保留 viewport、工具、選取與全部清單。既有清單選到其他高程時，只保留該構件及必要問題來源的暫時定位；其他關聯構件各自通過高程條件。正式高程修改仍由原 Workflow 重建來源、工程關係與確認，Preview 消費最新 snapshot；最後一個匹配對象消失時，當次數值選值保留，直到使用者改選。

同一 session 隱藏再開 Preview 保留選值；Pause 後不論 memory 或 disk Resume 都建立新 Dialog、預設全部。高程顯示選值不保存至偏好、paused Review 或 Project，原角色／外框偏好保存照舊。顯示篩選不改正式高程、問題 severity／blocking、完成資格或 dirty，也不影響主畫面預覽。

角色／高程切換先更新既有顯示選值與摘要，再以原 dirty 向 scheduler 排程，依正規化後的實際 pending dirty 決定刷新範圍。已含 FULL_SCENE 時，不先對即將取代的舊來源圖元整批更新 visibility；正常 FULL 的最終來源顯示、構件／命中、focus／selection／工具及 prepared coverage 仍完整建立。一般非 prepared 場景未需 FULL 時，保留既有來源直接投影及工程層更新；原始外框入口不套用這項延後政策。Role／Elevation 不新增 visibility local 路徑。

最新顯示尚未被畫面採用時，集中式 Presentation gate 使舊互動 evidence 不可使用，清除必要的 stale hover 圖形但保留 selection、清單 hover、候選與工具草稿。圖面點擊／hover、pending endpoint、錯誤來源 lazy query 及 Pan press 先經同一 gate；可安全更新時以既有 scheduler flush 最新必要畫面，再按原優先序命中。不可顯示、正在繪製、已關閉或更新失敗時，當次命中不執行，不使用舊畫面改選或修改草稿。只有相同 Canvas 與最新 request generation 成功完成必要圖層／命中／工具更新後才解除 pending；hidden／replacement 後沿原顯示流程恢復，不自行開窗或重試失敗更新。

#### DXF Preview 中鍵拖曳

正常 full renderer 完成後建立目前 scene 的 coverage。按下中鍵先以既有 scheduler 排空待處理 UI 更新，再記錄手勢起點與版本；成功的局部 selection 不新增準備 FULL／命中索引重建。移動由單一 scheduler 合併至最新位置。guard、scale 與 coverage 有效時，搬動世界圖元並在同一更新同步 viewport、顯示資格及 member／candidate／error-source hits，固定座標資訊獨立更新。coverage 不足或未知時，先在最新目標完成 guarded full，不能先顯示缺圖或等 release 補回。

角色／高程更新尚待完成時的中鍵按下，先經上述 visibility gate 完成最新必要場景，再以同次 press 開始手勢；該 filter FULL 已建立有效 coverage 時，不另加一次準備 FULL。active／final Pan 的 filter 變更仍沿原中斷、latest target 與 timer 失效規則，不能採用舊 filter guard 冒充新 coverage。

目前採 M2 每側 10% 有限 prepared margin 及 8 ms PAN timer。prepared 圖元在實際視野外維持 hidden 且不可命中；準備超過 5000 native items、四倍 adoption guard 或 mapping 無法證明時，同 callback 清除 partial scene 並回正常 renderer，這些上限不限制正常可見 DXF 內容。拖動不無條件 full，也不沿走過區域累積 scenes。

固定 viewport、正式資料／候選／資格不變且前後均 idle 時，構件改選只重建該構件候選及關聯提示，同構件候選高亮與 pending swap／restore／cancel 只刷新標記、暫時線及明細。完成後驗證 base coverage、目前登記／hits 與 live `N <= 5000`、`N <= 4 * max(N-G+V, 1)`，再採用已驗證的 UI guard 差異；`G` 是 prepared base group 圖元數，`V` 是當前視域內 group 圖元數。局部失敗由正常 FULL 修復。一般清單 refit、focus／filter／mode／data／正式工程更新仍保留完整重建。

有位移的 release 採最後位置，取消過期 PAN 並合併一次 final FULL_SCENE；無位移或重複 release 不增加收尾。場景／filter／工具／zoom／尺寸改變會使舊手勢失效；隱藏、最小化、Pause、關閉、Canvas 替換或 destroy 清除過期工作，不搶焦點或自行恢復視窗。再開依最新狀態重畫，Resume 建立新 live session，不復用舊圖元與手勢。

游標由專用父容器管理，保留正常提示；pan 可清除 stale hover，但不改 selection、工具草稿、正式 Review／Project、dirty 或清單，不觸發辨識／Solver。Tk mutation 留在主執行緒，產品不建立巢狀事件迴圈；DesignZone annotations 維持停用。產品沿用 Tk 原生 renderer，未加入影像快取、原生擴充或新 backend。

#### Waler contact-face canonical finalization

Waler、Strut 與 Brace 先各自完成 source recognition；Waler recognition 保留 source-supported provisional axis、完整 component envelope、outer faces 與 provenance，不在此階段以全域 endpoint 距離投票選接觸面。Importer 在 Column source recognition 完成後、建立 Joist context 前，使用已完成的 immutable member facts 建立 terminal-to-Waler identity，再由 provisional 交會點朝 member 本體的方向判定支撐側，選擇該側 envelope 的最外實體表面。

可靠 Waler envelope 的實體寬度，以兩條 qualified outer faces 各自中點到另一條 supporting line 的正交距離取對稱平均；一般 LINE、closed outline 與 qualified MLINE 的 candidate 寬度 gate、final envelope 及 `WalerEnvelopeFacts.source_width` 使用同一量測語意。完整 envelope 建立後，`source_width` 是 Review baseline、材料自動配對與顯示的唯一正式寬度，不在下游重算。HATCH RC 仍保留 `auto_hatch` 材料優先權；單線 Waler 仍為 unknown width。這項正交公式只用於 physical rail width 與對應最大寬度 gate；duplicate、nearby、overlap 及 finite geometry qualification 繼續使用有限線段距離，不因此放寬或改變 topology／contact-face authority。

一輪辨識先分開正式同高程 terminal topology 與可跨高程的 planar side evidence；兩者共用原有限 relation helper，planar query 不帶出正式 connection。再以判側 evidence 完成 Waler contact face，最後才建立 runtime-only Brace member verdict。唯一候選標為 `unique`，同一 ambiguity set 內的 best 與 competitors 都標為 `competing`；兩者共用同一份 provisional 交點、body direction 與來源 provenance，不另建幾何 truth。Waler 判側採 unique-first：只要有可靠 `unique` evidence 就忽略相反的 `competing` side authority並留下 warning；沒有可靠 `unique` 時才使用 `competing` evidence，同側可完成正式接觸面，兩側衝突才是 contact-face ambiguity。Brace／Strut 正式 endpoint 與 connection 始終只消費正式同高程 `unique` relations。member verdict 不回頭改變 contact-face outcome，依賴方向固定為 `terminal relations → Waler contact face → unique-only member verdict`，避免循環判定。

同一份 staged contact resolution 同時提交正式 Waler line、contextual Strut endpoint 與完整 Brace connection；CandidatePoint、association、diagnostics、CornerBrace refinement 及 Joist context 只消費已提交結果，不各自重算內外側。一般 Strut 保留既有逐端 direct relation，BIM contextual Strut 保留已選 source identity；Brace 仍使用 250 mm direct／600 mm outward-extension eligibility，但只有兩端各自唯一、連到不同 Waler、兩個 selected contact faces 都為 formal、來源軸與兩面都有合法有限交點且提交後長度合法時，才一次提交兩端 geometry 與 pair identities。任一條件失敗時整支 Brace unresolved，不保留部分正式 geometry 或 connection。若兩個 terminal relations 在數值精度內無法區分，系統回報 blocking ambiguity，不以 Waler ID、handle、幾何候選點或 collection order 打破平手。

完整 envelope 無法唯一建立、authoritative evidence set 沒有可靠方向、或同一 authority level 的可靠 evidence 同時指向兩側時，系統建立 blocking Review problem。Terminal identity ambiguity 仍是獨立的 blocking member problem，但不再單獨迫使已有一致 side evidence 的 Waler 降為 provisional。Provisional axis 只供 preview／diagnostic，不代替正式接觸面；流程不使用全域 framing centroid、row order、source entity order或最先出現的平行線強行選側。Source Exclusion／Restore、manual replay、confirmation invalidation 與 Pause／Resume 均從目前 source facts 重新建立 resolution，不保存第二份 Project／Solver schema。

#### Provisional Waler 人工正式化

當 Waler 已形成 Review member、但自動 contact-face／envelope 無法唯一提交時，STEP4
只從 DXF Review「修改工具」的「圍令正式化」進入正式採用。工具固定綁定目前選取的
repair-eligible Waler，並以互斥的「線的來源」選擇「點位清單」或「已讀取的 CAD 線」；
預設使用點位清單及目前線的起終點。只有同一 member 已由一般「從 CAD 指定工程線」
讀入完整 CAD pair 時，CAD 選項才可用，且不需要先按一般「套用選取點」。工具本身不
讀取 CAD event，只有一個「採用正式圍令」按鈕，並顯示：「此線將作為圍令接觸面
（支撐頂到的面），不是圍令中心線」。任何通過既有 candidate-line validation 的有限線
都可採用，不要求位於原 envelope 外側邊。

主 Review 與 Preview 的「選起點／選終點」「套用選取點」維持一般幾何編輯：對
provisional Waler 只更新暫定線，絕不建立 `manual_repair` authority。已是 formal／
`manual_repair` 的 Waler 執行一般套用時，在 validation 與任何 workflow mutation 前拒絕，
並提示改用「圍令正式化」；automatic formal Waler 與其他角色仍沿用一般流程。

只有按下「採用正式圍令」才依工具內來源建立 revision／fingerprint／exact source identity
綁定的 staged plan：點位清單使用 `manual_candidate_points`，CAD pair 使用 `cad_manual`。
開啟工具後若同 member 的 CAD pair 已更新，舊視窗必須以「CAD 線已更新，請重新開啟
圍令正式化」拒絕，不建立 plan，也不改變 live Review state。commit 才一次替換 WCS
result、projection、diagnostics、confirmation 與 candidate state；取消、validation 失敗、
stale plan 或 commit 失敗均保持舊正式線與完整 live state 不變。人工線成為該 Waler 唯一
正式接觸線，authority 記為 `manual_repair`。舊診斷的 disposition 與 current-state rebuild
分開處理：四種 envelope／contact-face allowlisted code 只有在 `role == "waler"`、目前 active
Waler identities 可唯一證明 subject 是此次 exact target，且原因確由人工 contact-line authority
取代時才移除；複合 handles 中的 Strut／Brace sources 可只是該 automatic producer 的 context，
不會因此強制保留。相同 code 若屬 member terminal producer，或訊息同時可歸屬多個 active
Waler，均不得猜測移除；存活訊息的 severity、code、role、文字、source handles 與 member IDs
保持不變。overlap、terminal identity、connection、association、duplicate 與長度問題則一律由
目前幾何 facts 保留或重建。寬度只沿用 recognition
已產生的正交 `WalerEnvelopeFacts.source_width`：唯一值為 `unique`，沒有可靠值為
`unknown`，不同值為 `ambiguous`；人工線本身不量測寬度，也不猜材料，人工材料選擇不受
影響。

正式化會先捨棄受影響構件的 provisional-axis terminal relations，再以共用 pure terminal
relation core 重建；automatic adapter 仍輸入 envelope／provisional facts，Manual Review adapter
只輸入 exact target 人工有限 contact line 與其他 active Waler 的目前 canonical line，不反建
envelope、不解析 label／candidate，也不進入 automatic outer-face selection。受影響 Strut 的
structured terminal topology、Strut／Brace connection、candidate、association、Waler contact
review 與 formal Brace adjustment baseline 使用同一次 outcome；不相關 Strut topology 原樣
保留。Brace finalization 只消費 identity＋finite canonical contact line，不偽造 automatic
`side_sign`。支撐構件本體
全部位於人工線同側時，`support_normal_world` 指向該側；兩側衝突或沒有可靠構件時為
unknown。unknown 不撤銷人工正式接觸線，但後續背填／寬度調整以
`WALER_SUPPORT_SIDE_UNKNOWN` 原子阻擋；已知側的 Brace 則沿用既有剛體平移規則。

上述 rebuild 完整完成但仍得到 terminal ambiguity、overlap competition、未連接或 association
failure，屬合法 current Review blocker：manual formal line 與完整 current result仍可提交，並以
`can_import == false` 阻止完成匯入。相反地，目標／人工線不合法、stale revision／fingerprint、
resolver 例外、structured result 不完整或 staged projection 不一致屬 mutation integrity failure，
整筆拒絕且 WCS result、projection、messages、confirmation、manual authority 與 candidate store
皆維持提交前狀態。Fresh recognition 可先建立 automatic baseline；合法 saved manual decision
重驗後最後套用，automatic path 不得重新選面、否決或覆寫該人工結果。

明確 intent 以 version 2 `manual_overrides` 的 optional
`waler_engineering_line_formalized` 保存，不提升 schema version。Same-fingerprint
Pause／Resume、exact source restore 與 Source Exclusion 後復原都從 fresh recognition result
重新驗證並重播專用操作；來源被排除期間 decision 不生效。內容不同的 compatible recovery
不轉移 authority：exact Waler subject 只列 `requires_review`，來源消失、role 改變或被幾何
rebind 到另一 identity 時列 `disabled`。本流程不提供「取消人工正式化」；選錯時再次用同一
專用動作採用另一條合法線，新的 atomic decision 取代舊線。

#### 從 CAD 修補 Waler／Strut／Brace 來源

既有 repair-eligible member 與尚未建立 member 的 pristine unresolved source，共用修改工具的
「從 CAD 指定工程線」入口；畫面不要求使用者選擇建立或取代。角色由目前 Review target
決定，一個 exact source 只對應一支同角色構件：零 owner 建立、一個 exact owner 更新，部分
handle 重疊、多 owner、跨角色占用或其他不可唯一處理的狀態拒絕。CornerBrace 保留自己的
專用修補流程。來源若已排除，入口只提示先「復原此來源」；復原會從已保存的 canonical
decision 重建目前結果，但不沿用尚未採用的 runtime CAD draft，之後要再次指定必須建立新
request。

三個角色共用一份短生命、source-bound repair request lease。request 與 CAD `ADD` event 必須
逐項符合 protocol version、purpose、session nonce、request ID、generation、expected role、
目前 revision／fingerprint、exact source 與 occupancy signature；選取其他來源、切換角色、
排除／復原、關閉、取消、成功提交或建立下一代 request 都會走同一 revoke，清除舊 lease 與
CAD draft。一般未標記的 ADD／UPDATE／CANCEL event 仍由既有主 CAD 流程消費，repair 不得
收養錯誤角色、舊 generation 或其他 session 的事件。

讀到 CAD 線只建立 WCS draft，使用者確認採用後才建立 staged plan。Waler 的指定線代表
支撐接觸面；Strut 與 Brace 的指定線代表構件中心軸。來源高程、寬度或材料未知不妨礙建立
Review member，也不得補造 terminal、formal pair 或零連接結論。新構件與既有 member 走同一
common operation，依目前完整 state 重建 terminal／contact、connections、double support、
Candidate Points、associations／CornerBrace attachment、duplicates、diagnostics、ReviewItems 與
confirmations。只有由 structured producer ownership 證明已被人工線取代的舊幾何辨識診斷
可以移除；高程、材料及目前連接等新問題照重算結果保留。

完整 rebuild 後仍存在高程待確認、terminal ambiguity、overlap、unconnected、association 或
contact 問題，屬新的 current Review blocker：修補仍可提交並立即顯示可再次修改的 Review
member，但 `can_import == false`，不會轉入 Project 或 Solver。非法目標／CAD 線、stale request、
occupancy 或 baseline 改變、rebuild 例外與 staged projection 不完整則是 mutation integrity
failure，整筆回滾，不留下 partial member、ID、connection、diagnostic replacement 或
confirmation 變更。

成功採用後在既有 Review version 2 中保存 canonical intent：role、exact source 與使用者指定的
WCS endpoints；正式 Brace 即使重建後端點延伸至 Waler，仍保存原始人工軸線。runtime request、
session、generation、UI draft、baseline snapshot、暫時 ID 與 derived connections 不持久化，
Project schema 維持 6。Same-fingerprint Resume、`EXACT_MATCH` relink 與 exclusion restore 都由
同一 replay 重新解析 occupancy 並完整重建 current relations／diagnostics，不依賴舊 display ID。
changed-content 只產生 `requires_review`／`disabled` disposition，不自動轉移人工 authority。

#### 正式圍令切割與取消

Review 修改工具的「切割圍令」固定目前正式 Waler，只輸入「距起點距離（mm）」；
錯誤保留視窗與輸入，取消或關閉不改資料。入口採目標局部資格，不以全案 `can_import` 作切割 gate。
Workflow 先凍結目前 parent／必要 terminal／禁止點／有效雙路及 revision、fingerprint、輸入與歷史簽章，
通過距離及 300 mm 檢查後才建立 child UUID、重建有限關係與 child-local stations。
舊有效關係、限制與雙路須完整轉接，新切口亦須通過重建後檢查；所有投影成功才一次提交，失敗不改 live owners。
既有逐段材料、高程、適用的正式化與接觸尺寸編輯仍使用獨立 child subject；修改後重驗現存切口並以 blocker 阻止不合法 Complete。

「取消切割（最後一次）」依全 Review 成功順序 LIFO，只還原該次 frozen parent input／高程，
移除孩子專屬輸入並保留其他目前編輯。先保護當前有效 child dependencies，再重建父段；
不要求已失效 children 先通過新切割資格，也不對已移除切口施加 300 mm。
已排除／跨內容隔離的意圖可取消，取消不解除來源排除或啟用舊權限。

Pause／Save 保留 `waler_splits` v1 與既有 `center_elevations` 引用；保存前驗證結構與 owner references。
相同內容 Resume 逐操作以已驗證 prefix 作切前基準，最後恢復葉節點目前輸入；失敗保留意圖與 blocker，
失敗父段暫離正式集合而保留可取消的來源範本，不把未通過紀錄當成有效子段。
標記任一合法子段排除會明示整個原來源及全部切割段，待排除仍一次完整辨識，還原走同一 replay。
Changed-content recovery 每個 root 僅配對一次；exact root 的舊意圖 requires_review，geometry rebind 則 disabled，
候選不套用舊 children、設定或高程。Completed Open／Save 只驗證結構，不 recognition／replay／Solver。
正式交接另以 Project 的整數 XY、既有 station 與數值長度檢查現存切口，不能藉取整禁止點放行。

#### Waler 尺寸調整與 Brace baseline

一般正式 Brace 在 Waler 背填／寬度調整時，不固定單端接點，也不逐端增量修改。Review
先保存 adjustment 前的 runtime-only WCS baseline，再用兩端 final Waler finite lines 聯立求
共同平移；成功結果同時更新兩端，保持 Brace 向量、長度與角度。平行不相容、identity
或 baseline drift、退化幾何及 infinite-line 解落在 finite segment 外都產生 blocking
diagnostic，整個 Waler／Strut／Brace／CornerBrace／derived-state proposal 不提交。

背填厚度與圍令寬度不在 Review 一般工程資料內直接編輯。使用者選取具有 contact review 的正式 Waler 後，從「修改工具」開啟「圍令接觸位置調整」；專用視窗在開啟時固定該 Waler，顯示背填與寬度的圖面值／採用值，主畫面之後改選其他構件不會改變工具目標。草稿變更會撤銷舊預覽；關閉或取消會清除暫時 overlay，但不提交尺寸或幾何。預覽與套用前都重新確認固定目標仍是相同正式 Waler，套用仍由既有 workflow 從最新 live state 重建 proposal 並一次提交。

一般工程資料只顯示可靠唯一的 Waler 圖面寬度及圖面寬度對設計型式寬度的結果。修改工具另顯示圖面寬度對採用寬度，並沿用相同的未取整 `> 1 mm` 黃色提醒門檻；兩項比較都以圖面寬度為基準。缺值、非有限、非正值或來源多解時顯示無法比較，不從採用值、材料或鄰近 Waler 補造。提醒不阻擋預覽、套用、確認、完成匯入或計算，也不建立自動同步。

人工 Brace endpoint override 使用既有 version 2 `manual_overrides`，並以 optional
`geometry_coordinate_space = "baseline_wcs"` 表示同一絕對 WCS 中尚未套用 Waler adjustment
的座標，不提升 Review state 或 Project schema。使用者在已調整畫面選點時，workflow 先由
immutable baseline 與兩端 final Waler 算出目前共同平移 `t`，只保存 `clicked - t`；換算點
若不在對應 baseline Waler finite segment，整次修改原子拒絕，不 clamp、吸附或硬存。

Recognition、Source Exclusion／Restore、debug restore、Pause／Resume 與 manual replay 固定
依下列順序重建：`recognition → baseline-WCS manual geometry replay → formal baseline build →
Waler dimension replay → downstream rebuild`。舊 Brace override 若沒有座標語意標記，只在
有效共同平移為零時安全視為 baseline WCS；存在非零 adjustment 時跳過該人工 geometry 並
列入既有 `ManualReplayReport.needs_review`，可獨立重驗的 Waler 尺寸 decision 仍繼續 replay。
Project row 始終只輸出調整後的一組 Brace endpoints，runtime baseline 不成為第二份正式
geometry、Solver input 或 persistence schema。

#### BIM Block Strut／Brace role-aware recognition

一般 DXF recognition 仍是預設路徑。只有位於 Strut 或 Brace role layer、具有有效 root handle 的 root `INSERT`，才會在跨來源 geometry merge 前依自己的 role 獨立進入 BIM component-like 判定；其他 role 不進入此路徑。Nested INSERT 會遞迴展開並套用 insertion、rotation、scale 與 OCS → WCS transform；child entity 即使位於 Layer 0，role 仍由最外層 root layer 決定，provenance 則保留最外層 root handle。

特殊路徑以整個 root INSERT 的方向、完整縱向範圍、橫向寬度、fragment center alignment 與 longitudinal evidence 判斷是否能代表一支完整 Strut 或 Brace，不以單一局部平行邊或最長 LINE 強行產生構件。對齊於同一軸的多段矩形可跨越內部未顯示區域重建完整工程軸，但不得超出 terminal source evidence 外插；一個 root 即使代表一個來源範圍，也不保證一定能成功辨識。

若同一 Strut root 具有完整 closed outline／connected contour，且其他 longitudinal detail 可能使一般平行邊辨識跨輪廓配對，系統會先以 root-local topology 判定工程軸。只有同一 closed traversal 或具有實際 transverse／end-cap connection 的 rails 才可互為 companion；僅因同 root、平行、等長或間距合理不成立。幾何等價的同軸 envelopes 合併為一支 Strut，不等價的完整 axes 則成為 blocking ambiguity。`source_width` 由唯一完整 component envelope 推導，不固定為 350 mm；若軸線可靠但 envelope 寬度無法唯一判定，保留工程軸但不自動辨認材料規格。

Brace 重用同一套 pure WCS fragment／topology evidence，但使用 Brace role policy；同一 root 最多產生一支完整 Brace。明確相連、共同支持同一構件寬度的 transverse rail bands 可以收斂為同一軸；兩條不等價且各自可靠的完整軸仍是 blocking ambiguity，不會因為某一條較容易連到 Waler 就被選中。Brace recognition 只由 Brace source geometry 決定；Waler context 只在 recognition 完成後參與 connection／canonical finalization，不會改變 component-like classification、recognition winner、來源支持的軸、寬度或 root provenance。

結果依既有 Review lifecycle 處理：

- `not_applicable`：同一個未合併 root group 回到一般 recognition。
- `recognized`：只建立一個 role-correct、使用完整工程軸的 Strut 或 Brace candidate，並保留 root source identity。
- `failed`／`ambiguous`：建立 blocking recognition problem 與 unresolved ReviewItem，不回退到局部 fragment recognition。

不同 root INSERT 即使共線也不會合併。Brace whole-axis recognition 完成後，才進入有限 Waler segment 的 endpoint connection 流程：每個端點先沿用既有 `connection_tolerance_mm = 250 mm` 內的 direct 判定；只有 `selection_source == "auto"` 且該端沒有 direct candidate，才沿既有可靠 Brace 軸向外搜尋 finite Waler segment 的實際交點。direct 若有多解即為 blocking ambiguity，不得改走 extension。軸向 extension distance `<= 600 mm` 時，唯一最近交點才具備 terminal eligibility；`> 600 mm` 的交點不採用。600 mm 是 Brace 專用的 automatic connection safety boundary，不會放寬 direct 判定或其他 member role。系統亦不採用 inward、Waler 無限延長線或改變 Brace 角度的解。距離差 `<= ambiguous_connection_delta_mm` 的最近合法多解，以及兩端連到同一 Waler，均為 blocking connection error。零端或單端沒有合法關係時，仍使用既有 `BRACE_NOT_CONNECTED`／`BRACE_ONE_END_NOT_CONNECTED` diagnostics，但正式結果一律是整支 Brace unresolved。

上述 extension 只產生 terminal evidence，不反向改寫 source-supported recognition axis、辨識方法、寬度或 provenance。完整 resolved 時，兩端才一起採用 Brace 軸線與各自 Waler selected formal contact face 的有限交點；unresolved 時保留完整 source-supported axis 供 preview／evidence，但 Candidate Point 不建立 recommendation／selection，也不提交任何 Waler pair。人工 Candidate Point／CAD 工程線不會自動延伸；重播後必須依目前 active Waler sources 與相同 direct 規則重新推導 identities，不保存舊 identity，幾何點本身不能替重疊 Waler 指定 winner。Source Exclusion／Restore、recognition rebuild、confirmation invalidation 與 Pause／Resume 都重建 terminal evidence、contact faces 與 member verdict，不保存另一份持久化 Waler connection truth。

Original DXF、source geometry preview、source exclusion／restore、manual override replay、confirmation、Pause／Resume 與 `DXFImportResult → Project rows` boundary 仍沿用既有契約；BIM child metadata 不進入 `ProjectDataModel`。一般非 BIM Brace、非 HATCH Waler 與其他 role 的辨識規則維持不變。Guided Recognition 仍是未來需求。

#### BIM Joist Column-qualified terminal residual recovery

Beam-role root `INSERT` 先依既有 whole-source 強證據建立雙 C base axes；只有同一組 axes 已由 same-Strut、opposite-side、`518 ± 5 mm` spacing 與 Column midpoint `±2 mm` 唯一建立 paired relation，才會開啟 Column-qualified terminal recovery。系統從 formal Column center 沿既有 Joist 軸朝該 terminal 外側使用 signed `0～700 mm` inclusive window，重新檢查同 root、同方向且可唯一對齊既有六條 longitudinal rail bands 的短 fragments；700 mm 只限制候選 evidence，不是固定延長量，也不放寬一般 20% whole-source 門檻。

兩個 sibling envelopes 必須各自至少由兩個相異 rail bands 支持，並各自從自己的來源 evidence 決定 terminal station。兩個 stations 相差 `<= 50 mm` 只確認它們屬於同一 paired terminal event；兩條 formal axes 仍分別停在自身 source-supported endpoint，不取較外值、不平均、不互相延伸。任一 sibling 缺少 quorum 時放棄該 terminal recovery並保留 base axes；兩側各自完整但不相容，或同側存在多個完整 interpretations 時，回報 blocking ambiguity。

Preliminary relation只在 pure Joist service 內開啟 recovery，不進入 candidate、Review 或 Project。Recovery 後以 finalized axes 重新計算 finite contacts與pair relations；恢復後實際穿越 Strut 的接觸改為 direct finite crossing，不再同時保留 `endpoint_face_contact`。若 final proof單純不足，從base axes重建正式結果；若 finalized axes改指其他 Strut／Column identity、同時形成多個 identities或其他明確 context drift，回報blocking diagnostic，不提交preliminary truth。結果仍只透過既有 Beam geometry、crossings與associations傳遞，不新增Project persistence schema；一般 MLINE／closed-outline Beam與Brace-contact single Joist不進入此 recovery。

#### HATCH RC Waler recognition

位於使用者指定 Waler role 圖層的 `HATCH` 會以各自 root handle 進入 RC 圍令特殊路徑；pattern 名稱、角度、比例及 solid／patterned fill 不影響 RC 語意。Importer 從 HATCH boundary 取得 OCS → WCS 幾何，只有唯一封閉、可支持一支完整直線長條圍令的 exterior 才建立 candidate；L 形、多個不連續 exterior、曲線／無效 boundary 或多解會形成指向該 HATCH 的 blocking Review problem，不以一般外框辨識回退。此 RC 路徑不受一般構件 600 mm 最大寬度 recognition setting 限制。

HATCH candidate 保留完整中心軸、實際寬度及兩條縱向外表面，再由共用 Waler contact-face canonical finalization 產生正式工程線；HATCH RC 不受一般構件 600 mm 最大寬度 gate 限制。Base recognition material 為 `RC / auto_hatch`，優先於寬度材料對應；STEP4 人工材料修改、confirmation invalidation 與 replay 仍沿用既有 workflow，Project row 仍只使用既有 `material_spec` 欄位。

幾何等價的外框 LINE／POLYLINE 只保留為 immutable preview／diagnostic evidence，不再進入一般 Waler group merge。此 runtime claim 在 HATCH recognized、failed、ambiguous 或被排除時都會由原始 boundary 重建，因此排除 HATCH 不會讓同一外框換 identity 重新出現；無法證明等價的幾何不會被吞掉。Source Exclusion／Restore、Pause／Resume、fingerprint safety 與 completed import lifecycle 均繼續以 HATCH handle 作為 durable source identity，不新增 Project persistence schema。

#### CornerBrace 自動辨識與端板歸屬

CornerBrace 在當次 proved active auto-only root 建立 canonical exact visible finite support，
完整路徑列舉 RailTracks／body hypotheses；合格圖塊另可使用下述本體模板；無法證明完整
有限來源支持的 root 以具名原因 unresolved，不退回舊 fragments 流程。各路徑各自
以有限計算支持建立來源圖，完整保留 raw provenance，對全部本體及各端部檢查完整封閉端板外框。一般閉合輪廓不直接是
端板；必須在本體同一端與兩條 selected rails 直接相接，兩 rail 各有真正原始板外
延伸，且外框不涵蓋本體中段／整體。閉合與幾何等價只容許 `<= 1e-6 mm` 數值精度，
不使用 25／50 mm 拼縫、殘線形狀推定、缺邊補合或虛擬延長。

附屬假設的全部本體支持（含同 rail 原始延伸及直接相關競爭分解）須被端板的實際
閉合 polygon 全長解釋，不能以包圍盒或線段兩端取代。歸屬在互相影響的 component
上一起判斷；僅唯一無循環分解才取消該假設的獨立本體資格，再沿用原 body set
selection（未取得新來源單位證明的範圍）、有限 Waler／Strut assessment 及診斷。多輪廓、多宿主、獨立本體反證或
其他證據不足均保留相關原假設與既有 blocker，不讓無關 component 的歧義阻擋獨立
證明，也不限制同一 source 只能有一個真本體。

原始 LINE／fragments、source identity、occluders 及宿主 signature／rails／width／
midline 保留；診斷由篩選後集合正常產生，不事後按 source 或錯誤代碼清理。
`terminal_plate_evidence` 仍是既有端板線與端部缺口證據，新完整外框不覆寫它。
端板仍不是角撐成立的必要條件；沒有端板或外框殘缺時繼續原本體／遮蔽／工程流程。
數值與幾何證據無法排除的來源，不因端板流程而宣告成功。

端板歸屬是當前 active 原始幾何的 immutable derived evidence；記憶體 memoization
以完整 source／body 輸入為 key，輸入改變即重新計算，不保存 suppression 清單，也不
轉移人工、高程、repair 或工程關聯 authority。來源排除／還原及 Pause／Resume 沿用
既有 lifecycle，由目前幾何重建證據。既有 `EntityDebugInfo.detail` 只單向投影證據
摘要，下游不解析文字重建判斷；Project／Review schema 與原始 DXF 不變。

已證明的 canonical automatic 來源單位改依本體實際可見支持完整度選擇：先比較左右
有限 union 總長，再比較共同覆蓋，各階段使用相對全單位最大值 `<=1e-6 mm` 的同分
集合。每單位至多一個 active winner；同分保持未解，不依最多 Body 數量或顯示編號
取勝。原 root 仍是 scope 容器；多單位 winners 一起接受完整來源 Ownership，真實
共板、互斥支持及循環仍阻擋，落選所用來源線也保留。分組缺證者維持原路徑。

完整路徑與 fallback 的候選及 admission ledger 不刪除。Review 在最終 finite relationship、connection、
人工重播與高程重驗之後，才將成功單位中唯一歸屬的落選／停止紀錄設為非阻擋；
原停止理由、owner、handles、分數與 winner 對應可經獨立 debug projector 調查。
Operation 結束後仍保留共用的唯讀來源索引摘要，可由左右 selected source IDs 查回
raw aliases、leaf／Block path；此摘要只供調查，不參與選擇、blocker 或保存格式。
失敗、未知或真正跨組衝突仍保留 blocker，不試次名。人工 target 依既有 raw／physical
identity 重驗，不能以新 CB 顯示編號猜配。Runtime policy guard 使舊 cache 重驗；
不新增 saved schema、持久單位或跨 operation cache。前一輪僅改本體選擇的完整 wall time
效能結論仍為 inconclusive，不與後續優化相加或改稱其已有加速。

同一次 operation 的每 root 支持先獨立完整 audit 一次，後續只重用已驗證的 immutable
結構事實，仍保留 live 權限／context 與逐 Body finite witness 重驗。支援的同定義頂層
LINE 圖塊等 Waler／Strut 就緒後依原遍歷序位處理。首次完整路徑另以純幾何清冊檢查
全部可靠本體組與未歸屬／跨組證據、獨立性及誤差資格，成功時發布完整有序集合；某組
當地連接失敗不等於本體不存在，不能只存當地成功組。一般分組／排名保持，不修已知缺口。

後續整份重綁自己的 raw／supports、所有組、來源及獨立性／界限，保留當地 finite pieces、
Terminal cuts／carrier witnesses、boundary ordering、工程線選項、候選點及 catalogue。
合格集合不重搜本體、不重排，也不重建重型 graph／contour／outline anchoring／Ownership；
debug 明示未執行並列 prototype／generation、各組來源、cuts、界限與當地停止原因。
不複製首支 Ownership、不捏造未列舉 hypotheses、分數或 losers。

每組仍以自己的有限資料計算 visible union、唯一當地關係／接點／D，重驗每端 extension、
正式 connection、人工與高程。採用前的正常資格 miss 整 root 沿目前路徑處理一次，保留
既有可用 body-only 模板及完整後段；不部分採新集合、不新增工程 blocker。完整適用後
的當地或晚期關係失敗保留該組 Body／blocking evidence，不完整重找、不換 winner，
不撤銷其他獨立組。真正來源／證明／依賴失效則 abort staged，保護 live state；含 live
DXF 引用的模板來源資格每次重驗。既有 body-only 完整後段的重試政策保持。
Close／abort 釋放 template／audit／live 引用，runtime guard 隔離舊衍生 cache，不新增
保存格式或 persistent alias。完整 wall 收益依固定環境兩模式各 warm-up 與至少五次
交錯 fresh-process 的完整 World／Review 量測，profiling 另跑；不把省略的局部秒數、
root 比例或歷史收益相加，波動不足以支持結論時仍為 inconclusive。

STEP4 提供明確觸發的 CornerBrace repair，處理 BIM 遮擋後只剩局部殘線、或自動辨識已有正式角撐但軸線不正確的情況。此工具不放寬 automatic recognizer，並依 evidence 分成兩種模式：`reference_template` 由 compatible automatic-primary template 轉移局部配置；`body_relationship_selection` 則以已唯一辨識的 body 與候選工程關係建立修補，不使用 template。

兩種模式都必須保存 exact target 與 relationship identity、先 Preview，再由使用者明確 Apply 才原子更新 Review state。候選 eligibility、hard validation、provenance 與 replay 的精確規則以 [`dxf-corner-brace-repair-tool` main spec](../openspec/specs/dxf-corner-brace-repair-tool/spec.md) 為準；本 Workflow 只摘要操作與 state lifecycle，不另建 acceptance rules。

已套用 repair 會以 optional payload 保存於既有 version 2 `manual_overrides`，不提升 Review state version，並依 `selection_mode` 保存及重驗各模式所需 evidence。Same-fingerprint Pause／Resume 不得靜默切換模式、改選 template 或改選 target relationship；任一必要 evidence 無法重建時只回報 needs-review。內容不同的 compatible recovery 不轉移 repair geometry 或 selection decision：exact role/source subject 保留為 `requires_review`，來源消失或 role 改變則為 `disabled`，兩者都不能成為後續 repair reference。Cancel、關閉 Preview、stale plan 或 commit failure 均不修改 live Review truth。

`reference_template`在same-fingerprint replay重新定位selected、primary與manual-secondary references時，以`(reference_class, CornerBraceRepairSubjectKey)`要求目前eligible evidence恰好一筆且整組一對一對齊；recognition產生的`CB*`顯示ID只供呈現、diagnostic與audit，不是工程identity。零筆、多筆、duplicate saved key或class不符一律安全拒絕，不用舊顯示ID、距離、順序或first match補值。成功後candidate與新provenance使用目前references，再重驗template局部尺寸、geometry、唯一connection、eligibility、target Waler／Strut canonical source identities與candidate validation。Legacy adopted-line replay共用同一reference matcher，但仍使用保存的world line，不重新ranking或改選template。

CornerBrace confirmation key仍是role與normalized source handles；signature只對CornerBrace排除top-level member ID、nested repair-reference member ID、preferred display ID及其audit digest等純display metadata，source、geometry、repair／relationship evidence、warnings與problems仍必須影響signature。其他role的confirmation語意不變。Preferred repaired CornerBrace ID繼續作staged replay的命名衝突guard：不得改套或轉移占用該ID的構件；重新辨識使編號位移時，若其餘重播條件成立且adopted line逐位元重現，repair以不衝突的新ID commit，原input維持pending並列`needs_review`（`preferred_display_id_changed`），不得靜默接受新ID。保存的unresolved修補來源若已由統一核心自動辨識，以unresolved形式穩定主體證明同一來源後人工優先重播。上述行為不新增Review state或Project schema；changed-content compatible recovery邊界維持不變。

#### CornerBrace visible-support 分流與人工 evidence lifecycle

Workflow 擁有當次 authority context 與 staged transaction；Importer 只消費已證明的 scope。
每個 root 都經統一核心：finite input 可完整追溯者走 canonical，保留原 authority；proof
缺失／矛盾／非唯一或 unsupported input 以具名原因 unresolved，authority 不明者保留 Body
並加 blocking `CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED`。沒有 legacy 退路。
同 layer、兩個 None、幾何重合或歷史67/82 snapshot 都不能替代 proof；無完整 Workflow
context 的直接 Importer caller 由 Importer-owned standalone operation 走同一核心。body evidence 與人工 authority
不因 trace-only evidence 可取得而升權，excluded source 不因仍有重疊 geometry 被復活。
保存的角撐高程紀錄若目前無任何 subject（例如高程清除後無唯一 Body），保留原紀錄並列入
缺高程複查，不視為兩構件身分碰撞而中止 Resume。

設計分區第二版下，修補已辨識角撐時，修補指令產生「原身分 → 修補後身分」的高程來源綁定，
修好的角撐經此沿用原分區歸屬（分區設定不改寫）；同一支角撐再次修補時，既有別名改指向
最新身分，不形成鏈結。綁定沿用既有 `center_elevations.source_bindings` 保存，Resume
重播修補時再產生同一筆。辨識失敗來源建立的新角撐不產生綁定，起始沒有分區。

Body-selection 的 legacy target 只在同 root／scope／authority、body role、exact selected
finite supports、完整 raw／atomic／leaf provenance 與明確 Waler／Strut target 都唯一一對一
時續接。Physical equality 與 trace validity 分別驗證；computed IDs、fragment multiplicity
不作人工 identity 或 authority。Reference-template 仍依前述專屬 saved-side contract 由原
subject／template／reference／adopted line／數值與當次 trace 唯一重建，不要求不存在的
saved body，不改選 template。Missing、ambiguous、多對一、一對多或 trace 不完整均保留
原 record、reference、數值及 pending／excluded intent，要求 review 並阻擋受影響 subject
的 automatic 採用／完成；其他唯一 subject 不受影響，不用 nearest、display ID 或 first-match。
Restore 必須使用新 operation 的 current views 重驗；source restore 本身不把 pending 洗成 active。

當次 root 的直接近似支持 proof 完整且 active auto-only 時，recognition 從新 physical
supports 完整重算 automatic bodies、terminal／ownership、relationships、工程線點選項
與 diagnostics；不要求舊 automatic 候選有 counterpart，也不補回舊 windows。此重算
不刪原始來源，不搬移人工／高程 owner。Protected／pending／excluded、未吸收 scope
或 composite 仍整組 legacy；沒有唯一 current raw／leaf／authority、body role、明確
relationship 與有效 fingerprint 時，保留原人工／高程資料並 requires-review，阻止
automatic 覆蓋及完成。Operation witnesses 僅供本次使用，不持久化 alias 或新增 schema。

CornerBrace elevation bindings 沿既有 `source_elevation_bindings` producer→
`MemberElevations.reconcile` consumer 接合；只有當次完整 trace 與唯一 owner／relationship
可證明時才能轉換 owner。未能轉換仍保留原高程 value、status 與 legacy trace，不移除或
降權。Confirmation 另依目前完整 geometry／高程／relationship／工程問題簽章重驗，
不能只因 physical target key 相同沿用；純 display metadata 的既有處理與其他 roles 不變。

Same-fingerprint cached result 仍須符合當前政策、tolerances、authority／elevation context
與有效 private guard；stale 或無 guard cache 拒絕，再隔離 rebuild／manual replay。
Physical equality 不能繞過 fingerprint／changed-content recovery；Completed Project Open／
Save 不重新辨識。Bundle、raw／current views、operation token、disposition 與 guard 不進
Project／Review／debug serializer，無 persistent alias、cache、schema 或新欄位。

正常與失敗離開皆清空 operation-local handoff／memo 並使 token 失效。Canonical union、
frame、coverage、terminal、ownership correctness failure 或非預期 exception 必須丟棄
整份 staged result；不得以 legacy 成功掩蓋，也不得先採用部分 root。Live Review／Project、
revision、manual／pending／excluded／elevation／confirmation 保留原狀。

Formal diagnostic producer 分清真正工程 duplicate 與非正式 unresolved candidate
consolidation；canonical 保留全部非等價 body／ownership 競爭證據。Fallback 只可依完整
structured evidence 決定候選 consolidation 是否生成正式 duplicate warning，不改其原
geometry、body、selection、ownership、relationship、BODY_UNRESOLVED 或 warning owner／
相對順序。Debug events 沿既有出口有限投影，下游不解析 debug 字串推導工程判斷。

#### Staged Source Exclusion 的 transaction 與 projection lifecycle

使用者從主視窗「修改工具 → 來源」或 Preview「目前選取」逐筆標記／取消待排除來源；兩個入口共用 `DXFReviewWorkflow` 擁有的同一份 immutable pending draft。單筆排除也必須先標記，再按一次「重新辨識並套用（N）」，沒有立即排除入口。paired BIM Joist 等 source-atomic assembly 仍依 canonical source identity 合併成一筆 decision，不拆成半套來源。

Pending draft 只保存本次尚未提交的 normalized `ExcludedSource` intent、base revision、source fingerprint 與 generation，不改正式 result、problems、ReviewItems、confirmations、revision 或 Project dirty state，也不執行 recognition／manual replay。Draft active 期間可繼續 selection、inspection、filter、zoom 與 pan；會改寫 Review truth 的 coordinate、layer recognition、manual repair、confirmation、restore、Pause 與 Complete 等操作由同一 action gate 阻擋，Dialog 按鈕停用並提示「請先套用或捨棄待排除來源」。關閉視窗必須明確選擇捨棄後才沿用既有 close path。

使用者套用時，Workflow 將目前 committed exclusions 與整份 pending draft 正規化成單一 final candidate set，建立一份完整 `SourceExclusionPlan`：只重新執行一次 importer／recognition，依現有順序 replay 全部 Waler、材料、工程線與 CornerBrace 人工決策，再建立 final problems、ReviewItems、revalidated confirmations、獨立 `CandidatePointStore` 與 UI-neutral mutation effects。Aggregate impact 只呈現這份 final plan 的合併結果，不顯示逐筆中間模型；取消 impact 會失效該 plan 但保留 draft，讓使用者取消個別項目後重新建立 plan。Plan 綁定 base revision、fingerprint、draft generation、pending identities 與單次 token；mark、unmark、revision 或 source 改變後不能提交舊 plan。

CornerBrace replay 保持逐筆 sequential 與 secondary-reference deferred pass。效能優化只存在於單次 `plan_corner_brace_repair()`：候選 connection 只對 temporary CornerBrace 建立，duplicate 使用相同 predicate 與既有 CornerBraces 逐一比較；Waler／Strut lookup、template、relationship frame 與方向／anchor index 也只在該次 call 內存活。所有候選、eligibility、ranking、diagnostics、provenance 與 replay outcome 必須和舊 full-field validation oracle 等價；不跨 repair 共用 projection、cache 或 outcome。

Commit 先重驗 revision、fingerprint、draft generation、pending identities、token 與 plan invariants，再用整份預建物件作 reference／scalar state swap並只增加一次 revision；成功後以 plain assignment 清空 draft。live assignment 後不執行可能失敗的 derived rebuild，非預期 assignment 例外以提交前 snapshot rollback並保留 draft供重試。持久化仍只寫既有 normalized committed excluded sources、manual decisions 與 confirmations，不保存 pending draft、plan、render effects、candidate store 或 debug cache。

Mark／unmark 只更新兩個入口、主視窗待排除清單與橘色 pending source overlay，不移除 formal member 或重建 hit index。成功 commit 後，Dialog 清除 pending overlay／count，並將 mutation effects 映射為正式 excluded source-style、engineering member、candidate、selection 與 detail dirty layers。source geometry signature、scene revision、handle index及 viewport dependency 都安全時，只以 `PreviewScene.source_handle_items` 更新 changed handles並重建必要 derived layers；任一條件無法證明時改走 full-scene fallback。兩條路徑都保留仍有效的 viewport，並使舊 revision／generation 的 source hit index失效；不存在的 selection／focus不得繼續命中。

Developer debug JSON 是以 workflow revision 為 key 的 Presentation-only lazy cache。Panel 隱藏時一般 commit只標 dirty，不呼叫 `to_debug_dict()`、`json.dumps()`或 widget insert；開啟／刷新時才由目前 committed snapshot產生，完成後再核對 revision。序列化或 widget 更新失敗只留下可重試的 Presentation error，不 rollback 已提交的工程 state。本流程不引入 geometry extraction cache、background worker或新的 persistence schema。

#### 雙路支撐正式設定與人工新增

「雙路支撐設定」呈現第一支撐、第二支撐、來源、狀態四欄，只列已唯一成立的自動設定及人工定義（含失效／來源缺失）。完整自動候選圖保留在問題資訊，不再以接受／不接受清單操作。有多個 partner、端點圍令待確認或 Waler pair 不同的候選，不會因舊 auto=true 而成為正式設定。

使用者按「人工新增」，在小視窗以兩個可搜尋下拉選單選擇既有 Strut；已占用的支撐不可加入，搜尋其 ID 會顯示原 partner。Workflow 依目前草稿檢查完整且唯一的來源、可靠軸線、有效相同整數 mm 高程、exact Waler pair 及既有 Domain 5°／5 mm 軸線條件。自動間距、2°、重疊率與自動長差門檻只作提醒。反向工程線仍依既有 canonical direction 規則比較。

小視窗「加入」只新增外層草稿，標示人工／待套用；小視窗取消只丟該次輸入，外層取消／X 關閉子窗並丟整批。移除或排除與新增共用同一 revision 草稿，可先釋出 S1/S2 再新增 S1/S3。套用時重新解析來源、檢查最終占用與新增資格，在隔離 state 完成下游及確認重建後一次提交；stale 要求重開，失敗保留草稿與原正式狀態，no-op 不增 revision。待來源排除尚未提交時，沿用既有 action gate。

人工列使用「移除人工配對」，自動列使用「排除自動配對」。移除已提交人工定義或排除自動設定都使用既有 source pair → auto=false；新加未提交即移除只撤銷新增。同組若要重建，使用人工新增，來源記為人工；auto=false 不阻擋人工定義。舊 auto explicit 決策若已失效，可由全部問題清單的「取消原自動配對指定」解除。

Canonical 工程線、Waler 接觸面、高程、來源排除／復原與重新辨識後，都以同一 source pair 重驗人工設定。失效人工保留原因及可識別來源的占用，撤回 SharedLayoutGroup／共享柱效果，並阻擋完成匯入；可暫停保存，修復原來源後恢復，不改選第三支。Column 各 lane 站位、Beam 各自交點、兩份材料及原 Application 完成交接時機維持既有契約。

`manual_double_support_pairs` 可選 v1 區塊只保存 `first_source_handles`／`second_source_handles`，定義存在即為設定，不保存接受旗標或派生 validity。Review version 2 與人工定義 v1 維持；Project 統一寫 schema 6，舊 auto bool 保留相容。未知格式、損壞紀錄及重複占用不任選 winner，也不靜默刪掉原資料。相同 fingerprint 續作依來源重驗；changed-content compatible recovery 將舊人工定義保存為 `manual_double_support_pairs_requires_review` 供檢視，產生 requires_review 摘要，不帶入新內容的設定／占用／效果。Completed Project Open／Save 只往返資料，不重辨識或重算正式 rows。

#### 雙圍令與共同設定視窗

「雙路支撐／雙圍令」提供「支撐」「圍令」兩頁籤。支撐保留原四欄、人工新增、移除／排除及較嚴新增與單端占用契約；圍令四欄顯示兩支、來源與狀態，提供「人工新增」「移除人工配對／排除自動配對」與預設收合的「詳細資訊」。人工新增以可搜尋選單選兩支既有、來源完整唯一的 Waler，包含不同 root 或同 parent 不同 child／現存 split leaf；任意文字、同一實體、隱藏 parent 或已排除來源不能建立設定，不新增幾何。

圍令新增分三層：A 來源不成立，或 B 被別組占用、雙側已確定都有正式關係、缺獨立合法工程線或必須向錯誤伙伴借權時拒絕；僅 C 長差、高程、平行／方向、材料或獨立線上的 pending 共同資格問題時，可保存意圖並標待驗證。設定存在不等於可計算，不補零、不反轉線、不刪連接、不強制同步材料。原 Review 完成匯入及 Main 共同計算 gate 維持；不能匯入仍可 Pause。

兩來源完整綁定的失效圍令設定仍占用兩支。任一端 unresolved 則整組不占用，可按保存來源 key 移除；changed-content 待確認紀錄及普通 auto exclusion 也不占用。來源恢復後若 A/B 與 A/C 都完整綁定，整個區塊隔離，不依順序挑 winner。先在草稿移除舊組後可評估新組，套用仍重驗最終完整集合。

兩頁共用同一 revision／已驗證 source fingerprint／完整來源與設定 baseline 草稿。切頁與子窗加入不改 live state；套用前一起重驗，在完整隔離 state 撤回舊配對權限、重建工程事實與確認，最後檢查 baseline 相符才一次 publish。任一頁失敗／stale 不提交任一頁；取消、X、Escape 丟棄對應草稿，不回滾其他正式變更。最終意圖回到 baseline 為 no-op、不增 revision。小視窗及 100／125／150% DPI 保留可達的操作區與捲動表格。

排除自動或移除 committed manual 後，保留兩支實體、各自材料、來源、真實獨立連接及既有成果，兩支當前分組清空並保留普通 auto exclusion；重新辨識／Resume 不自動配回。新草稿新增後移除只撤新增，不加排除。復原需「人工新增」同組，auto exclusion 保留、不阻擋 manual；原同源兩 child 的 `paired_face`／`paired_axis` 只能從目前完整證據重新授權。證明綁原 assembly、兩 subjects、各自 face／axis、terminal／side 或零 pending 關係、設定簽章、fingerprint、result／revision／operation 與原政策容差。改配第三支先撤舊 grant，各自有獨立合法工程線才可建立；配置軸不是實體 contact。

列表與工程資料只做輕量來源投影，不刷新接觸或呼叫 Solver；詳細資訊按需使用同次私有 preparation 的工程事實，cache 綁完整 baseline 與草稿，加入／套用仍重算。工程資料群組、origin、partner、status 讀已提交 snapshot，未套用草稿不外洩。群組與正式匯入共用 source mapping 及保留名稱 context；完整綁定但 C 失效仍顯示 G，unresolved／待確認／隔離不猜 G 或伙伴。G 只屬當次 snapshot，排序可重排，不作持久 identity。

`double_waler_settings` format 1 明確保存兩支完整 source references 的 manual／auto exclusion 意圖；Workflow 在有／無 result 兩條序列化分支都寫回具名 owner，不保存 occupancy、validity、G 或 grant。原 `double_waler_state` v1 與 legacy suppression 保留；Project schema 6、Review 2、成果格式 1 不變。未知版本、損壞或完整綁定衝突保留整段原 JSON 結構和值、鎖住全部圍令設定修改並阻擋 Complete；僅支撐或其他 Review 變更可在 raw 不變時提交及 Save，不部分清洗。

same-fingerprint 以目前雙端唯一來源重綁；changed-content 人工意圖另存 `double_waler_settings_requires_review`，無占用／G／grant。明確重建須選目前兩支重過 A／B，成功同次處理舊待確認紀錄，或按保存 key 移除；一般新增不默認消解。自動來源恢復仍須原 parent／兩 child 一對一證明。Completed Project Open／Save 保留正式 rows、metadata 與歷史，不重辨識、刷新 pair 或重建 G，存檔沿原 JSON／managed DXF 原子交易。相容承諾限新 reader 讀舊檔及新區塊結構往返；舊程式進 Review 再存可能丟失新區塊，不承諾安全編輯。

### 5.3 Pause

| Item | Behavior |
| --- | --- |
| Trigger | 使用者暫停或關閉尚未完成的 Review 視窗 |
| Temporary state | Live `DXFReviewWorkflow` |
| Validation | Pause 不要求 Review 已完整通過；但 pending source exclusions 必須先套用或明確捨棄 |
| Commit | 驗證 source fingerprint，保存 serialized state 與 same-session cache，workflow 設為 `REVIEW` |
| Side effects | 標記 dirty，關閉 live Review session |
| Persistence | Paused Review 可隨 Project 保存 |

### 5.4 Resume

```mermaid
flowchart TD
    Resume[Continue DXF Review] --> Source{Source available?}
    Source -- No --> Relink[提供 REVIEW 專用 Source Recovery]
    Source -- Yes --> Fingerprint{Fingerprint matches?}
    Fingerprint -- No --> Relink
    Relink --> Exact{候選 SHA-256 完全相同?}
    Exact -- No --> Recover[隔離重新辨識與安全重綁]
    Exact -- Yes --> Update[只更新 source reference]
    Update --> Cache
    Recover --> Compatible{可建立 compatible recovery?}
    Compatible -- No --> Preserve[保留原 paused state]
    Compatible -- Yes --> Summary[顯示 preserved / requires review / disabled]
    Summary --> Accept{使用者明確接受?}
    Accept -- No --> Preserve
    Accept -- Yes --> Adopt[原子採用 candidate source / state / cache]
    Adopt --> Dialog
    Fingerprint -- Yes --> Cache{Compatible same-session world_result?}
    Cache -- Yes --> Restore[Restore from cached result]
    Cache -- No --> Recognize[Run recognition again]
    Recognize --> Replay[Replay saved review decisions]
    Restore --> Dialog[Open Review Dialog]
    Replay --> Dialog
```

Resume source 可來自 managed DXF 或 saved original path。

同一執行階段若 fingerprint、cached `world_result` 與 layer classification 相符，可重用 WCS result。重新啟動後則重新 recognition，再 replay serialized decisions。

重新 recognition 的 Resume 會依上述固定順序與目前 canonical facts 重算 Brace；因此結果
可能不同於舊版曾採用的單端移動、旋轉或伸縮位置。現階段不新增專用 Resume UI 提示；
無法安全 replay 的舊人工 Brace endpoints 透過既有 `needs_review` 摘要回報。

來源不存在或 fingerprint 不符時，使用者可進入 REVIEW 專用 Source Recovery。候選檔可解析且 SHA-256 與 saved `source_fingerprint` 完全相同時，維持原有快速路徑：只更新 source reference，不執行重新辨識或額外確認，維持 `REVIEW` 並接回既有 Resume path。

候選內容不同時，系統在隔離的 candidate workflow 重新辨識，以同角色、一對一、geometry tolerance 與 handle/layer evidence 安全配對 Waler／Strut／Brace，再選擇性 replay Review settings、人工修改、雙路支撐 decision 與 confirmation。舊 candidate、association 與 validation 不會直接複製；衍生資料一律從候選來源重建。

Compatible recovery 先顯示互斥的 `preserved`／`requires_review`／`disabled` 摘要，只有使用者明確接受後才原子採用 candidate source reference、serialized Review state 與 same-session `world_result` cache。拒絕、關閉、歧義、不相容、驗證失敗或 commit-time revalidation 失敗時：

- 不開啟候選 Review，也不完成 DXF import。
- Project input、committed Solver results、dirty state 與原 paused Review 不變。
- 不留下 candidate source、state 或 cache 的部分採用狀態。
- 可重試選擇其他候選，或取消後繼續停留在 paused Review。

#### 構件中心高程設定與重建

Review 設定列的「高程」開啟四列小視窗：第一層圍令／支撐／角撐、第二層圍令、斜撐、托梁。每次開窗一律不勾選；歷史組值只供顯示，未形成目前構件的組停用。只有勾選列提交，先驗證整批，再覆蓋該組目前全部構件及個別例外。五類角色可在工程資料個別修改，欄位固定對應目前選定構件；高程視窗不提供「整合前來源的個別高程」，工程資料也不提供來源候選切換。個別命令會先驗證目前構件資格，再解析高程；僅存在來源清冊的目標連空白或同值提交也拒絕，保留 revision、值、綁定與確認。Column 無欄位。個別空白是 no-op，批次勾選列空白則拒絕整批，不提供清回未設定命令。

高程單位 m、顯示三位小數，共用精確 parser，超出 1 mm 的非零尾數不取整。legacy／v1 新建合格構件預設 0 mm；v2 新 DXF 初值與集中設定見下方 v2 節。舊檔、續作缺值及失配不補零。暫停及 Project 保存允許缺值；完成匯入檢查全部目前未排除適用構件都有有效實際高程，不要求曾執行批次。高程修改在副本重建來源整合、關係、diagnostics 與確認簽章後一次採用；自動關係可重配，人工指定對象失效時保留決策、撤回效果並待確認，不改選其他對象。

相同來源續作先重建並 replay 人工決策，再按既有來源／repair key 恢復高程，不按顯示 ID 或相似幾何猜配。來源清冊、owner 綁定及舊版已分離來源高程繼續保存與恢復，移除編輯入口不遷移或清除資料；已恢復的目前構件仍可個別編輯。需分組的圍令沿用圖層分類的第一／第二層；其他類型不新增層別，不將任意不同 CAD 圖層視為隔離組或數值高程。排除值 dormant 保留；還原與最新組歷史不同時 requires_review，明確個別重設或勾選覆蓋才解除。消失且無目前構件對應的記錄 disabled、保留原因，不單獨阻擋完成；舊檔／續作無有效 assignment 或來源失配的 subject 必須重設，不以新建初值補救。身分碰撞相關值不採用、不保存並阻止完成；無 key 值只在當次有效，UI 提示續作需重設。來源內容改變的 compatible recovery 只保留供檢視的舊記錄，列為 requires_review／disabled，不轉移其效果。

完成後 Main 只在圍令／支撐／斜撐工程資訊提供個別中心高程，不提供托梁／角撐高程編輯。高程 edit 經既有工程修改交易，保留 FromWaler／ToWaler、重建已追蹤的輔助條件，依舊／新有效工程事實提出局部成果 effects，確認後原子採用。有成果 effects 才全 snapshots stale、取消 running workers 並清兩類 cache；無 effects 保留成果／cache，仍沿既有 snapshot 序列化。純高程不使 DXF／XY binding stale。

無來源 key 的托梁／角撐若已設定當次有效高程，完成確認會列出不帶入的高程及衍生限制。Application 取得 DXF 提供的獨立匯入投影後才配置正式 IDs：排除這些輔助構件、重建其餘來源的 station／角撐條件，不改 live Review、不轉成人工條件，也不影響中間柱與 Append 既有資料。BIM 配對不帶入不完整來源的整組效果。有 key 的缺值／碰撞及未設定的 session 高程仍拒絕；Save／Load 不會恢復被排除的條件。

Save 前先將 active 工程 editor 收回整筆草稿，明確選擇套用／放棄／留在編輯；套用成功或放棄後，再驗證正式高程、已提供的來源與成果證據 metadata；不合法時拒絕且保留舊檔、備份、DXF asset 及記憶體資料。Save／Save As／Load 保留未設定，不重算限制或成果。舊檔無正式高程可開、存、檢視及匯出，須由使用者填值後才能通過全案計算 gate。舊非空 BeamPositions／四個角撐長度沒有來源時直接沿原規則計算，不要求補來源或輔助高程。

歷史布局沒有 `elevation_rule_evidence` 時，保留原分數、verdict、可見性及時間，另顯示「尚未依高程規則驗證」。成功的新計算／人工重算僅為實際採用的布局或 shared lanes 記錄證據；no-op、失敗、stale、Open／Save／單純 validate 均不升級。詳細資訊、材料明細、結果區及 Excel／DXF 沿既有契約呈現同一正式狀態；主／獨立預覽不重複驗證文字，圖片只附當前組合狀態，不增加歷史成果匯出確認。

### 5.5 Apply DXF to Project

完成 outcome 進入 Application staging 後，先以最終 reviewed Waler／Strut world geometry建立 initial Zoning suggestion，再經 `DXFImportResult.to_project_rows()`。圖層辨識、Review polling、人工確認途中與 Pause 都不執行分組。

Initial grouping 使用 continuous Waler chain topology 與 deterministic transverse geometry 建立連續群組；missing／ambiguous topology 才使用保守的空間相鄰 fallback。已確認的 DXF double-support pair 是一個 ordering unit，兩 lane 取得相同初始 Zoning。這是新 rows 的 suggestion，不是後續 authoritative state。

雙路支撐 Review 先以可靠、具來源支持的 Strut WCS 軸線建立完整幾何候選圖，再以同一次辨識產生的 structured terminal facts 分類為 `eligible`、`pending_waler` 或 `incompatible_waler`。`pending_waler` 會留在雙路設定中作為警告，讓使用者先處理端點圍令歧義；只有 `eligible` 且已接受的 pair 才能共享 Column／Beam association、建立 `SharedLayoutGroup`、合併 initial Zoning ordering unit 或進入 Project／Solver。任何 endpoint、Waler contact、來源排除或重新辨識造成 canonical Review state 改變時，都必須從目前 finalized axes 與 terminal facts 重建候選、量測、狀態與 one-to-one ambiguity；暫定狀態不持久化，也不得被誤存成 explicit rejection。

中間柱關聯修補是 STEP4「修改工具」中的獨立人工判定流程。使用者須先在 Review 清單或圖面選取一支目前有效的正式 Column，工具才會出現；開啟後只顯示並固定該 Column，不提供全案柱清單。選取 Strut、Brace、Waler、其他角色、未形成正式 Column 的待修來源或清除選取時，工具不啟用。每次 Review selection 改變都會重評入口，但已開啟 Preview 不會切換 subject，提交仍由既有 stale-plan validation 決定。只有同一 Column 對兩支非共享 Strut 形成明確距離歧義，且來源身分唯一時才提供選項；第三支同樣接近或正式雙路共享不得任選兩支。預覽顯示兩支有限軸距離及各自 station，不修改 WCS result 或 revision。套用時重驗 revision、fingerprint、目前 geometry 與候選來源後原子提交；人工單選完整取代該柱的自動最近 association，雙選則在兩支各自軸線產生禁止點，但不建立 SharedLayoutGroup 或改變雙路資格。有效決策只解除該柱的距離歧義 warning，並保留資訊性的人工 provenance；再次選取已修 Column 可查看目前決策並撤銷。撤銷會依目前 geometry 重建自動最近關聯與原歧義警告；正式 Column 仍存在的失效決策可開啟並顯示既有 `requires_review` 原因，不套用舊 station。決策對應 Column 已不存在時不建立虛構工具 subject，但既有 Review 問題清單仍保留 `requires_review` 診斷。無關的 Waler、雙路及 source identity 問題仍在。Review state version 2 可保存此人工決策；same-fingerprint 續作重驗後才生效，changed-content compatible recovery 僅列為需重新檢查，不轉移其效果。

正式 Project rows 為 Walers、Struts 與 Braces。Columns、Beams、Corner Braces 及 DXF provenance 不直接成為獨立 Project rows；Project 所需衍生資訊由正式 member fields 承接。

`Replace` 取代原工程幾何並保留 Inventory／Material Specs，對本次 rows 配置 deterministic initial Zoning。`Append` 保留既有 rows 及其 Zoning，只替新 rows 配置不與既有名稱衝突的初始值。進入 Main 後，使用者可自由修改及保存 Zoning；系統不重新執行 DXF grouping。

Application staging 產生：

- 新的 `ProjectDataModel`。
- 空的 `ProjectResultModel`。
- Solver cache clearing instructions。
- `COMPLETED` lifecycle transition。

Commit flow：

```text
stage Project / result
→ snapshot previous state
→ adopt staged state
→ clear results and caches
→ refresh UI / Preview
→ workflow = COMPLETED
→ clear live Review session
→ dirty
```

Failure semantics：

- Staging 失敗不修改 Project。
- Adoption 例外時恢復先前 Project、results 與 caches。
- Apply 失敗不轉為 `COMPLETED`。
- Review state 維持 `REVIEW`，可供檢查或重試。

## 6. Project Editing and Invalidation

```mermaid
flowchart LR
    Edit[User edit] --> Draft[One member draft / unapplied row marker]
    Draft --> Apply[Explicit Apply]
    Apply --> Validate[Parse complete draft / validate final own input]
    Validate -->|Invalid| Keep[Keep formal state and editable draft]
    Validate -->|Valid change| Plan[Stage input / dependency facts / result effects]
    Plan --> ResultCheck{Committed result effects?}
    ResultCheck -- Yes --> Confirm[Confirm actual deletions and applicability changes]
    Confirm -- Cancel --> Keep
    Confirm -- Accept --> Rebase[Re-stage current state / reconfirm changed effects]
    Rebase --> Barrier[Revoke all Solver snapshots]
    Barrier --> Commit[Commit prepared Project / results / caches / DXF / dirty]
    ResultCheck -- No --> Commit
    Commit --> Notify[Notify stale dialogs and cancel running workers]
    Notify --> Refresh[Refresh UI / Preview]
```

#### 主畫面驗證與求解準備

獨立「驗證資料」與四個 Solver 入口先將 active 工程 cell 收回同一筆草稿；一般欄位、中心高程、Jack 及 RequiredJoints 不分開自動提交。未套用草稿共用「套用後繼續／放棄修改後繼續／留在編輯」守衛：套用須完整驗證與既有成果影響確認成功，放棄才使用目前正式值，留在編輯則停止。取消確認、非法、stale 或正在提交時皆停止，不對舊值顯示剛輸入資料已通過。

正式 Waler／Strut／Brace 全案均檢查有效整數 mm、高程相等的既有指定引用及同高程 duplicate；SharedLayoutGroup 兩支須同高程，同一 Zoning 可含不同高程，只要各自引用正確。公開 Support／Waler builders、單支重算、人工 Editor 初始化／重算／Confirm、cache 使用及新結果採用前共用完整 gate，不以 selected member 或 scoped zone 避開無關缺值。Column 與舊未附來源輔助 scalar 不新增高程限制。

基本資料驗證包含雙路支撐的相同 JackCount／完整 canonical TargetJackRegions，
以及庫存料長正整數 mm／數量非負整數。基本錯誤仍定位並回傳失敗。

共用 `ProjectDataValidator` 另檢查斷點側別與目標區域的設定一致性：每個 inside／outside 槽只計存在目標，至少一個位於指定側即通過，全部存在目標反向才報該支撐列／`RequiredJoints`／槽號的一筆基本錯誤；訊息列出全部存在目標區域並保留重複。三槽各自判定且為 AND。不存在目標不新增方向錯誤，沿原求解準備提示及自動拒絕。只讀合法可判定的來源，普通支撐獨立；shared 必須保留兩 lane 的有效柱位聯集，不以缺失 partner 的 own 柱位猜測。

單支／全部圍令及單支／分區支撐的四個 Project 入口與公開 builders 都沿既有全案基本 gate 使用此規則，即使選到其他構件或分區也不能繞過。四入口共用 Application 全案報告，單支支撐另保留 `SingleSupportInputBuilder` 與既有 preflight。未套用的 Jack／RequiredJoints 草稿不參與；檢查失敗不改正式 rows、成果、cache、dirty、時間或 visibility。原有人工基本 gate 也須先修正設定；Save／Open 不新增此 gate，舊檔與歷史布局不重算、不改判。

`check_project`／`ProjectCheckReport` 將基本合法性與操作可執行性分開。基本合法後，`ProjectSolverReadiness.scoped_check` 唯讀彙整未分區、既有分區幾何／方向、無法對應的 local target region 與指定規格無料長；每項附有計算種類、構件或分區範圍，訊息列出受影響操作，不以基本通過暗示全部計算就緒。全案驗證與四入口讀相同報告規則；準備提示不改基本合法性，也不新增 Save gate。

基本 error 仍阻擋全部計算，一般 warning 不阻擋；準備問題只阻擋受影響操作。S5 缺分區、目標不存在或支撐材料無料長不阻擋圍令；W2 無料長不阻擋 W1 或支撐，但包含 W2 的全部圍令不得靜默跳過它。Z1 幾何問題阻擋依賴 Z1 的支撐計算，不阻擋 Z2。單支支撐自動條件涵蓋目標 shared 單元，固定已保存鄰支不另套其自動目標／可採購料長 gate，原實際布局與鄰支資格仍驗證。RC 排除、空白規格 fallback、Qty 零仍可採購維持。

選定操作目標、確認後重讀目前資料並判定，在可執行 snapshot／worker／候選 cache 使用前阻擋。圍令選取或確認期間輸入變更須重新開啟，不用舊輸入啟動。公開 builder 保留全案基本 gate；運算仍執行原 preflight／材料算術／布局與鄰支檢查，報告通過不保證有解。

檢查本身不搜尋、不改 dirty、成果、快取或歷史合法性；使用者明確採用的草稿變更
仍沿原輸入修改生命週期。空 Project 顯示尚無可求解構件，不宣稱已具備求解條件。

### 6.0 工程資訊整筆套用

圍令、支撐與斜撐同時只保有一筆工程草稿。詳情與表格 inline 共用該草稿，Enter、Tab、失焦及選單選取皆不提交；正式表格、預覽與材料統計仍讀正式資料。草稿列的順序欄持續顯示「未套用」，套用成功、no-op 或取消修改後清除，失敗保留。草稿本身不改 project dirty。

「套用」先解析完整新輸入，再沿既有工程交易一次採用 row、高程及成果效果；無外部相關變動時只出現一次成果影響確認。草稿記住建立時的 row／高程／來源基準，同一構件在 CAD 等流程變更後拒絕過時套用；無關 visibility／結果更新沿原 rebase 保留。取消修改重新載入目前正式值，不回滾外部更新。提交後顯示失敗保留完整新 state，設 projection_stale。

本構件四座標皆有效時，單筆套用要求長度 L>0；柱位與托梁數字 p>=0，L 可知時要求 p<=L，含0與L且允許小數。必要斷點仍使用既有 rounded L_nom 的嚴格 0<r<L_nom。長度或上游格式無法判定時不回用舊幾何、不猜越界；原允許的未改空欄仍可逐步補完。全案重用同一數值 predicate 並完整檢查缺漏，不能假定舊檔或其他入口都經過套用。跨構件引用、材料表、雙路、分區與目標方向仍不成為單筆 gate。

草稿有錯與草稿有修改分開：舊正式資料即使零長或越界，未修改時不新增未套用標記或守衛，也可保存原資料；全案仍報錯。真的修改本筆時須同筆修正所有可判定的內部矛盾；取消後可離開，no-op 不產生正式副作用且不宣稱工程驗證已通過。

雙路可逐支解除群組或修改 Jack／柱位／斷點；編輯層只檢查本構件完整輸入。共同契約暫時不一致仍可套用，由既有全案驗證／計算阻擋，另一支工程欄位不自動修改；全部成果與勾選保留，統一標待驗證。手動修改方向不鏡射 station、目標或 side。明確 ID 改名沿原引用同步政策，Waler 改名仍同次更新 Strut／Brace 的 FromWaler／ToWaler。

切換構件／工程頁籤、增刪／排序、DXF 採用及 Save／Save As／驗證／計算／關閉前皆經同一草稿守衛。預設 Enter 為「套用後繼續」，Esc 為「留在編輯」；Jack 子視窗未完成時須先完成或取消。New／Open 在草稿處理後接既有 dirty 守衛，Open 先固定有效目標；取消目標不動草稿。套用不代表檔案已儲存，後續 Save 失敗或 Save As 取消不回滾已套用資料。材料／庫存等非工程 inline 維持既有完成流程。

#### 工程輸入問題定位與標示

整筆套用失敗時，Main 讀取 `ParsedEngineeringDraft.issues` 的欄位／槽位位置；原 `errors` 文字與拒絕條件保留。「驗證資料」與計算前讀取原 `ProjectCheckReport`，以同份基本／準備問題投影正式欄位，準備問題保留操作與構件／分區範圍。紅色表示既有 error，琥珀色表示 warning／計算準備；欄位旁色條、可捲動文字與構件列標記共同呈現。Jack 摘要／設定入口及子表單、斷點原槽號／side 使用同樣來源，不解析中文訊息猜位置；窄欄或放大字體時 Jack 摘要與設定按鈕上下排列以保持可讀。

草稿問題與已套用資料問題分開；已顯示的草稿問題在失焦／選單完成／Jack 完成設定後，以原本構件 parser 重檢，只撤下已解決項目。正式關聯的依據與草稿不同時，顯示尚待正式檢查，不把草稿送入全案 gate；取消恢復目前正式問題，成功套用／外部更新後重新取得正式報告。切換、改名、刪除或列號重用時依構件身份與快照撤下過期投影，保留其他仍有效的問題及無關 row tags／selection。

問題投影只改 Presentation 暫存，不提交草稿、不改 rows／成果／快取／dirty／歷史合法性，不保存進 Project。未修改的舊非法資料不因此新增未套用標記或守衛，no-op 不代表驗證通過；全案基本錯誤、一般警告及操作適用的準備 gate 均維持原分工。實際計算仍重讀正式資料與最終 preflight，不用顯示報告快取放行。

### 6.1 Current invalidation rules

| Change | Solver result / cache | DXF binding | Other |
| --- | --- | --- | --- |
| Waler／Strut／Brace engineering field | 全部方案與勾選保留、全部驗證 pending；有成果 effects 時全取消 Solver 並清兩類 runtime cache | Geometry binding field 變更時 stale | 一般修改不彈清成果確認；接受後 dirty |
| 明確 member ID 改名 | 同構件成果、visibility、來源、診斷及 lifecycle 引用原子轉移；不重算、不失效、不清 cache | 已確認 Project binding 同步；source identity 原樣 | Waler 改名同步 Strut／Brace 兩端引用及自身高程；無其他 effects 不彈清除確認 |
| Remark／無成果 effects 的修改 | 保留；不取消 Solver、不清 cache | 依既有 geometry binding fields | 實際修改才 dirty；無變更不提交 |
| Inventory | 全部成果保留＋pending，清兩類 runtime cache | 不變 | 更新材料摘要、dirty |
| Material Spec definition | 全部成果保留＋pending，清兩類 runtime cache | 不變 | dirty |
| 被引用的 Spec rename | 確認同步 references 後保留全部成果＋pending，清兩類 runtime cache | 不因名稱本身 stale | dirty |
| Invalid field input | 保留 | 不變 | 保留舊值，不 commit |

工程資訊修改不重新求解、不立即重驗、不改寫人工 pieces；全部歷史與勾選保留並標待驗證。Zoning 改派只改目前歸屬投影，不搬移或拆分成果資料。庫存、材料定義、CAD 與新增工程列使用同一成果政策；真正刪除構件才移除該構件全部歷史並修正批次引用。首次 DXF 匯入的附加／取代交接仍維持原交易。

Application 先建立完整 staged Project／Result／DXF outcome；確認取消、stale 或 staging 失敗均不提交、不改 dirty。真正刪除的確認期間重讀目前 state：無關選用／結果更新合併保留，待刪構件新增或改過布局則必須重新確認。採用前先撤銷 snapshot eligibility，plain-reference commit 後才通知所有 listener；通知／UI 失敗保留完整新 state 並設 projection_stale。

支撐詳情的「千斤頂配置」摘要顯示母草稿的數量與全部目標，含重複目標；變動時明示尚未套用。「設定…」及表格數量／目標欄雙擊開啟同一設定子視窗，初值取母草稿。一支只顯示第一目標，切換兩支才顯示第二目標；首次增加第二支須自行填寫，同次往返保留輸入。「完成設定」或目標欄內 Enter 驗證完整數量／目標並 canonicalize，只帶回母草稿；子視窗取消、Esc 或關閉只放棄本次子設定，不丟母草稿的其他修改。只有母層整筆套用才更新 Project、成果與正式表格。

支撐詳情直接提供三欄兩列的斷點位置／Jack側別，共用同一筆工程草稿，沒有獨立「套用斷點」按鈕。清空位置同步將 side 清為 any、停用空槽側別；Enter／失焦只更新草稿，Esc 放棄整筆修改。Application 完整解析同次新座標、高程、Jack 及三槽，斷點範圍使用新 L_nom；上游無法解析時不猜長度。格式／範圍錯誤保留整筆可修正輸入，任一有效欄位也不提前提交；未知長度仍沿既有容許逐步補完。

Material Spec definition 的 rename、Usage edit 與 delete 使用 Application staging：Main 將目前 row identity 與 proposed value 交給 `MaterialSpecEditing`，Application 在完整保留 persisted 及 runtime-only state 的 `ProjectDataModel` deep copy 上驗證並修改。被引用的 rename 第一次回傳 reference summary 要求既有確認；使用者接受後，Main 以相同 expected identity 與 reference summary 第二次呼叫，Application 重新驗證後才產生 staged Project／result state。取消、驗證失敗、stale request 或 staging exception 均保留原 Project、results 與 caches。

Main 成功採用 staged models 時，先建立 replacement cache references，並把 Project、results、caches 與 dirty state 同次 commit；之後才更新材料摘要與 UI。所有有效 definition 修改皆保留 result／選用並標 pending，同時清除兩類 runtime cache、標記 dirty。stage failure 保留全部舊 state；commit 後的 UI projection failure 保留完整新 state 並設定 `projection_stale`。此流程不改 DXF binding、材料政策、Solver 規則或 Project schema。

## 7. Solver Operations

本章只描述 operation flow；搜尋與評分詳見 `SOLVER.md`。

共同原則：計算尚未成功 commit 前，既有 `ProjectResultModel` 不變。

Main 在 input builder 成功建立 snapshot 時立即登記 operation handle，Dialog 不會在 Run 時重複登記。Run 只會為仍為 open 的 handle 建立 execution identity；worker、progress 與 completion callback 都攜帶同一 execution。正式 result、diagnostics、calculated time、dirty、Support candidate cache 與 Single Waler memory 必須同時通過 registry 的 `adoptable` disposition及 Main 既有 `_ensure_mutation_allowed()` guard，才可提交。

有效 CAD mutation 使 open／running handles stale；open Dialog 立即停用 Run，running worker 在安全 checkpoint 合作式停止，completion 只 cleanup。stale Dialog 顯示「請關閉後重新開啟 Solver」、保持 Run disabled且不自動重跑。Single／Global Waler 的 busy lease 在舊 worker `finally` 前保持占用；重新開啟時顯示「前一次計算正在停止，請稍後再試」。一般 running close request 仍只阻擋關閉，不設定 cancellation token。

ACK unresolved 不阻止開啟 Dialog或按 Run；這類新 operation 在 registry 仍可為 adoptable，但 completion 會被既有 mutation guard擋下，顯示「計算完成，但CAD ACK尚未完成，結果未採用」。此時不寫入任何正式 output，Run 依既有行為恢復可用，也不自動重跑。

### 7.1 Support Optimization

| Item | Current behavior |
| --- | --- |
| Trigger | 使用者選擇 `Zoning` 並啟動 Support Solver |
| Input | `SupportInputBuilder` 先驗證目前 Project Zoning geometry，再建立含 geometry-based adjacency contract 的 `SupportZoneInput` |
| Temporary state | Background worker 中的 candidates、diagnostics、`GlobalSolution` |
| Commit | Success callback 立即新增一次分區批次及各構件方案；沒有 Apply |
| Selection | 新案直接選用，同構件舊案保留；成功加入後排程一次結果驗證 |
| Side effects | 更新 calculated time、dirty、Result Tree、Preview |
| Failure | 不更新 result；舊 result 保留；原本無 result 時仍為 No Result |
| Current close | Solver running 時拒絕關閉；success／failure UI handling 完成後恢復可關閉；close request 不取消 worker |

Zoning geometry validation 只發生在求解前。若方向差、長度差或 projection tie 無效，系統不進入 Phase 2、不修改使用者 Zoning，也不覆寫既有 committed result。Main 的欄位編輯與保存不套用這些 Solver tolerances。

### 7.2 Single Waler Optimization

| Item | Current behavior |
| --- | --- |
| Trigger | 使用者從 eligible non-RC Waler 中選擇一根並啟動 Single Waler Solver |
| Input | `WalerInputBuilder` 建立全部正式 Waler inputs；Application 排除 RC 後提供選擇 |
| Precheck | 沒有 non-RC Waler 時不開 Dialog；檢查既有 Material Spec／purchasable lengths |
| Temporary state | Background worker／Dialog 中最多前五名 local candidates |
| Commit | 最多五個候選供預覽；明確按「套用選中方案」才新增一案及批次 |
| History | 保留同 Waler 全部舊案；相同採用 event 重送不重複加入 |
| Selection | 新案直接選用，成功加入後排程一次結果驗證 |
| Side effects | 更新 calculated time、dirty、Result Tree、Preview |
| Failure | 不更新 result；舊 result 保留 |
| Current close | Solver running 時拒絕關閉；success／failure UI handling 完成後恢復可關閉；close request 不取消 worker 或提前釋放 busy guard |

Single Waler memory 還須比對完整有效 input context（含材料及庫存）；比較禁接點時保留完整數值；5700 與 5700.4 不得視為相同請求，5700 與 5700.0 則為同值。新 cache namespace `waler_forbidden_point_precision_v3` 不命中舊截斷鍵，既有模態、operation eligibility、stale completion 與工程修改清快取政策不變。

### 7.3 Global Waler Optimization

| Item | Current behavior |
| --- | --- |
| Trigger | v2 使用者按「分區圍令配置」單選一區；未轉換舊模式保留「全部圍令配置」 |
| Input | v2 僅所選正式區歸屬的 eligible non-RC `WalerProblemInput`；舊模式為全案；完整 Project 關係仍建立有效限制，RC 不進搜尋 |
| Precheck | 沒有 non-RC Waler 時不開 Dialog；missing inventory 檢查只涵蓋 non-RC solve scope；歷史保留，不要求覆蓋確認 |
| Temporary state | Background worker 中的 local candidates、diagnostics 與尚未提交的 global solution |
| Commit | Solver 回傳合法 solution 後，Dialog 的 UI-thread completion callback 立即呼叫既有 atomic apply 流程；沒有 Apply |
| History / selection | 新增本次批次，直接選用涵蓋的 non-RC 新案；全部舊案及 RC 歷史保留，隨後排程一次結果驗證 |
| Side effects | 更新 calculated time、dirty、Result Tree、Preview |
| Solver failure | Temporary operation 結束；舊 result 保留 |
| Invalid／missing solution | 不啟動 apply；舊 result 保留 |
| Commit failure | 原 result state 保留 |
| UI failure after commit | 已加入的批次、方案及選用不回滾，只回報 refresh 問題 |
| Current close | 計算中禁止關閉；成功採用後關閉只關閉結果視窗，不撤銷成果 |

分區選單顯示區名、圍令數、non-RC 數及未完成設定；取消、無分區、空區／全 RC 不建立
可執行 snapshot 或 worker。缺型式／料長的本區成員不被略過；區外只有材料準備問題
不阻擋本區，缺高程等原全案基本錯誤仍阻擋。開始後固定區身分、成員／RC 資格及完整
工程／材料 inputs；採用前重建並比對，晚到、缺成員或夾帶區外成員時整次拒絕。

成功只新增本次集合的一個批次、選用新案，其他區排列／選用與全部歷史保留。統一結果
驗證仍排程一次，可更新全案當前判定。分區批次沿用 `global-waler` source，在既有
provenance 保存 `waler_solve_scope` version 1 與 `zone_name_at_calculation`；這是歷史顯示
快照，不作現行歸屬引用、不因改區名／改派而改寫。舊批次缺省沿原來源顯示，不猜補。

Global Waler staging 與 Project serializer 共用來源驗證：舊 schema 4／provenance version 1 及新批次來源的禁接點接受有限整數及浮點數，保留 producer 原值、順序與全部 selection 副本一致性，不因 `.0` 拒絕、不新增 migration。非法禁接點在 staging／Open 採用前拒絕，維持原子失敗保留；其他版本、整數欄位與結構檢查不放寬。Save／Open 不補造缺省來源、不呼叫 Solver／evaluator，也不改判歷史成果。

## 8. Manual Result Editing

Support／Waler 人工編輯採 session draft 與明確確認的 transaction boundary：

```text
Current Result
→ open Editor and capture target semantic baseline
→ user edit
→ Application service stages and recalculates session draft
→ Editor table / status / summary updated; formal projections unchanged
→ Confirm re-stages current complete input against current committed result
→ target stale check
→ no-op closes without mutation, or changed outcome is adopted once
→ 同一 plan identity 覆寫／manual_modified_at／dirty／Results 與 Preview 更新，求解時間不變
```

### 8.1 Support editing

`SupportPlanEditing` 驗證 piece input，changed draft 只依目前輸入評估 target／同批可識別的完整 shared 單位，不執行全套組合比較。確認覆寫原 plan identity、標 manual；所涉目前組合標 pending。人工不套自動 target gate。No-op 保留原成果與來源；目前相鄰 physical Jack Cartesian comparisons 由明確結果驗證更新，歷史配對不當作當前結論。

- 新增、刪除、移動、類型或長度修改只更新 Editor draft，不更新正式 result 或主 Preview。
- 確認當下無法形成合法輸入格式或 staging 失敗時不 commit，Editor 保持開啟，也不採用先前 successful draft。
- 可形成方案但工程檢查為 invalid 時，invalid result 仍正式保留供修正。
- `TargetJackRegions`是保留重複的local target multiset，人工可離開目標區；明確結果驗證檢查全部相鄰 actual physical Cartesian pairs 的 500mm，local／歷史共同 region 不篩選。數量及完整目標仍在Main一次套用。
- 每個實際 Jack 保留 piece_index／local center／region，完整 issues 與 not-evaluable metadata 供詳細診斷。只改第二支也需完整 staging／confirm；沒有適用距離為 None，顯示不適用。
- 人工重建 adjacency 與求解共用 From→To 同向 gate；混向不 commit。Save／Open 不套方向 gate 或重新評分。
- schema 4／5 row 仍為 JackCount／TargetJackRegions。舊成果先核對保存來源的 placements／issues 結構；schema 5 保存 actual pieces，當前 placements 由目前輸入推導。載入不評估工程 legality。舊 scalar 結構不可透過改 label 載入，須重建專案。
- schema 4／5 的 row 另含恰三筆 RequiredJoints；null／any 是空槽，啟用槽保存整數 position 與 any／inside／outside。缺欄、未知欄、錯誤槽位型別／配對、重複位置及越界不修復或轉換。4780等算術不可達但格式／範圍合法的設定可原樣保存；算術 gate 只阻擋自動求解。新增 missing／kind／side issues 從 core 投影，人工可確認保存 invalid；load只核對slot／position／side／region／實際piece端點來源，不重判verdict／score。
- shared-layout group 的 baseline 與 no-op 涵蓋正式雙路兩支 members；無關 Support 的較新結果不造成 stale，確認時以 current committed solution重新 staging並保留。
- changed confirmation 只採用一次，更新人工修改時間、dirty、Result Tree 與 Preview；批次及最後求解時間維持。

自動搜尋的歷史 diagnostics 可保存 `support_comparison_semantics=projected-spacing-v1` 與既有 `support_common_assessment` 內 version2 證據：全部units／physical facts／consecutive boundaries、全Cartesian pair outcomes、count／minimum及全部並列minimum identities。完整可採用結果才原子替換4個reserved comparison keys；其他未知raw JSON extensions深複製保留，typed SolverDiagnostics不回存覆蓋raw。Load／Save／SaveAs／顯示／匯出／取消／no-op不重判或補marker。

Application依marker及evidence版本分派：common-regions-v1／version1仍以其保存共同region篩pair核對；projected-spacing-v1／version2核對完整全積；legacy／unknown為unassessed。已識別marker卻缺／錯版本／矛盾為saved-assessment-inconsistent，不修補、改工程bool或新增load拒絕。這些只作歷史來源解讀；當前 assessment 由統一結果驗證保存於 current_validation，geometry／numeric 失敗不變成 no-pairs。舊檔適配為 pending，保存 min／verdict 不能直接冒充當前全 pair 判定。

Excel 材料明細沿用前14欄，另加單支狀態、組合狀態與原因共17欄；目前來源按批次顯示，舊比較語意不當作當前合法性。DXF 支撐來源為 `SD_RESULT_SUPPORT` 上獨立 CJK MTEXT，XDATA role=`strut`、item_type=`support_semantics`；獨立 expected-source reread validator 在交易式覆寫前檢查。來源不是工程 warning，不增加材料、Jack 或 dimension 計數。兩種匯出只消費 Application typed provenance。

### 8.2 Waler editing

`WalerPlanEditing.stage_edit()` 以 result deep copy依新 segments重建 joints、驗證合法性／庫存並重算 score，回傳 typed staged outcome。

- Editor summary讀取 staged outcome；確認前不改原 result、`manual_modified`或主 Preview。
- 確認會以 current committed result及當下 Project context重新 staging，再檢查 result identity、ordered segments與必要 recalculation context是否 stale。
- 只有 changed confirmation才一次替換原 result並標記 `manual_modified`；相同 ordered segments是 no-op。
- Invalid state 或 purchase warning 可以保存。
- changed confirmation 更新人工修改時間、dirty、Result Tree 與 Preview；批次與最後求解時間不變。

人工重算保留禁接點小數後交給共用 evaluator，距離小於 300 mm 不合法、等於 300 mm 合法，不先四捨五入。人工 invalid 草稿仍依既有明確確認政策保存；取消與 no-op 不重新判定已保存布局。

### 8.3 Confirm、Cancel、stale 與 no-op

Support／Waler Editor 提供「確認」與「取消」。右上角關閉與取消共用 discard semantics：只丟棄 session draft，不修改或回滾任何 committed state；若 Editor 開啟期間其他正式流程已提交較新結果，取消仍保留該較新結果。

確認時若 target已移除，或 capability-specific semantic baseline已不同，系統拒絕舊 draft並提示重新開啟 Editor。Support baseline涵蓋 target或正式雙路 group兩支 members的 identities、group identity、ordered pieces及完整三槽position／side／slot；side-only或partner變更皆拒絕舊draft，無關支撐的設定不單獨使target stale。Waler baseline只涵蓋 result identity、ordered segments與 staging必要 context。visibility、calculated time及可重建衍生欄位不會單獨造成 stale。

Waler baseline 的禁接點採原數值比較，不以 round／int／顯示字串壓掉小數差異；5700→5700.4 使基準失配，5700→5700.0 不會單獨造成 stale。這是確認邊界保護，不新增可繞過模態或其他工程修改 guard 的並行流程。

確認當下的完整輸入會重新 staging；成功後再與 current committed editable configuration比較 no-op。no-op、取消與關閉不更新 calculated time、persisted projection、dirty reason、Results Tree或 Preview。正式 commit後若 projection refresh失敗，已提交工程 state不 rollback，並沿用 `projection_stale` guard。

## 9. Result Lifecycle

使用者按「結果驗證」時，先沿既有工程編輯流程完成表格編輯及詳細設定草稿，再建立目前輸入快照；取消、非法輸入或編輯交易尚未完成時不啟動驗證。新成果採用後的自動驗證直接使用已提交資料，不額外處理尚未提交的草稿。

### 9.1 Solver operation 不先破壞 committed result

```mermaid
flowchart LR
    Previous[Previous committed result<br/>empty or existing]
    Previous --> Operation[Solver operation<br/>temporary running state]
    Operation -->|Success| Commit[Solver-specific commit<br/>replace or add]
    Commit --> New[New committed ProjectResultModel]
    Operation -->|Failure / close / discard before commit| Unchanged[Previous committed result unchanged]
```

`Running` 是 operation state，不是 `ProjectResultModel` state。

因此：

- Solver 開始時不先清除舊 result。
- Solver failure 不清除舊 result。
- CAD mutation 先到時，stale completion 不採用 result、diagnostics 或 runtime cache；completion 先 commit 時，後續 CAD input 修改保留該 result、標 pending 並清除 runtime cache。
- Support／Single 在 running 時會拒絕關閉；Solver failure 或 completion callback 未成功 commit 時，舊 result 保留。
- Global Waler failure／invalid solution／staging failure／commit failure 時，包含 historical RC result 在內的舊 result 全部保留。
- 原本沒有 result 時，failure／discard 後才仍是 No Result。

### 9.2 Committed result lifecycle

```mermaid
stateDiagram-v2
    [*] --> EmptyHistory
    EmptyHistory --> Pending: Successful adoption appends and selects
    Pending --> Pending: Input change or selection change retains plans
    Pending --> CurrentVerdict: Explicit validation or validation after adoption
    CurrentVerdict --> Pending: Input change or selection change
    CurrentVerdict --> Pending: Manual confirmation overwrites same plan
    CurrentVerdict --> Pending: New adoption appends and selects
    CurrentVerdict --> CurrentVerdict: Cancel or no-op preserves state
    Pending --> EmptyHistory: Delete last owner with plans
    CurrentVerdict --> EmptyHistory: Delete last owner with plans
```

### 9.3 Adoption and visibility

| Solver | Temporary output | Commit timing |
| --- | --- | --- |
| Support | Worker callback result | 完成後立即 |
| Single Waler | Dialog Top 5 候選 | 明確套用所選一案後新增批次並選用 |
| Global Waler | Worker callback global solution | 合法 solution 完成後立即新增批次並選用；全部舊案與 RC 歷史保留 |

唯一 selected map 是 durable result state，控制 Preview／export 使用範圍。切換選用會 dirty、只讓組合 pending；不修改 Project input，不啟動 Solver 或完整驗證。

Result 不反向修改 Project geometry；人工結果編輯也不把材料排列寫回 Waler／Strut input rows。

Main 工程資訊修改沿 §6 統一保留全部歷史與選用、標 pending。成功計算另增 automatic 方案，不覆蓋舊 manual 案；批次保存一次來源與原時間，不複製 global provenance 到每個方案。人工覆寫與結果驗證不更新最後求解時間，Save／Open 不補造時間。真正刪除最後一個有成果構件後才沒有方案。

四個 Main Solver 入口先處理整筆工程草稿的明確套用／放棄／留在編輯，再 validate／build／register，不對一般欄位、高程、Jack 或 RequiredJoints 各自自動提交。既有模態視窗與 running close 政策不變。內部晚到的不同輸入／ID 修改若無成果 effects 且仍有 current snapshot，保留草稿並拒絕提交，待關閉後重試；不重綁 snapshot 或 cache。純改名後 Waler／必要接點 ID key 自然 miss；普通 Support 沿原 clone 路徑使用新 ID，cache 本身不 rekey。

## 10. CAD Event Workflow

### 10.1 Trigger

Main 在 CAD import enabled 且 DXF Dialog 未開啟時，定期檢查單一 TEMP JSON event。DXF Dialog 開啟期間 Main polling 暫停，CAD update event 保留給 Main。

### 10.2 Transaction

```mermaid
flowchart TD
    Event[CAD event] --> Validate[Validate event and WCS contract]
    Validate --> Map[Map WCS to Project coordinates]
    Map --> StageRow[Stage add or update row]
    StageRow --> StageDxf[Stage binding sync or stale state]
    StageDxf --> Invalidate[Invalidate open / running Solver snapshots<br/>Cancel running executions]
    Invalidate --> Commit[Commit Project row + DXF state]
    Commit --> Ack[ACK event]
    Ack --> Post[Project committed state to UI]
    Validate -->|Failure| Retain[Retain event]
    Map -->|Failure| Retain
    Ack -->|Failure| Unresolved[Keep mutation<br/>Stop monitor / block save]
```

### 10.3 Staging and commit

CAD event 使用 WCS；mapper 依 Project `CoordinateSystem` 轉成 Project coordinates。

- Add 建立新 row。
- Update 在 target 原索引 replace，不新增第二筆。
- Binding 可以唯一、安全同步且 compatibility 通過時，採用 staged binding。
- Binding 無法可靠同步時，Project change 仍可成功，但標示 stale。

Project row、result invalidation、cache invalidation、DXF state 與 dirty outcome 先以 plain references commit，再 ACK event。確定為有效且非 no-op 的 add／update 後、正式 commit 前，Main 先使所有已登記且尚未關閉的 Solver snapshots stale，並只對 running executions設定 cancellation token；不等待 worker結束。ACK filesystem operation 失敗時不 rollback 已提交 mutation；Main 記錄 unresolved event ID、停止 CAD polling、阻止 save並保留 event。相同 event ID 再次出現時不得重複套用。使用者以「重新處理待確認事件」完成 ACK或以 `SUPCLEAR` 明確處理 pending event 後，仍須在必要時完成完整重新投影，才恢復 monitor 與 save。已 stale 的 Solver operation及已設定的 cancellation token不會因 ACK failure恢復。

ACK 成功後才進行 Tree selection、Preview 與狀態訊息等 UI projection；projection 失敗保留 mutation 並啟用 `projection_stale` guard。

### 10.4 Invalid and cancel events

Invalid event 不 ACK，Project／results 不變，event 保留供修正或 `SUPCLEAR`。

Cancel event 驗證後 ACK，Project 不變。

幾何 no-op update 直接 ACK。Invalid、cancel與 no-op 都不接觸 Solver registry，不停用尚未執行 Dialog 的 Run，也不取消 running worker。

## 11. Export

Export 是 terminal output，不修改 Project input／results，也不改變 dirty。

| Export | Input | Commit point | Failure／Cancel |
| --- | --- | --- | --- |
| Excel | Visible Waler／Support plans、材料明細與摘要 | Temporary workbook 驗證後替換 destination | 不取代既有目的檔；Project state 不變 |
| DXF Result | Visible plans；source-backed 使用 current Project geometry、Project → WCS metadata、可用 background；result-only 使用 Project identity 座標 | Temporary DXF 重讀與驗證後替換 destination | 不取代目的檔；必要時保留 diagnostic temp；Project state 不變 |
| Preview Image | 目前完整 Preview 與輸出倍率 | Image 寫出成功 | 恢復 figure／viewport；Project state 不變 |

同一 member 有多個 visible plans 時，Excel／DXF Result Export 會拒絕匯出。

已 committed 的 invalid、pending、not_evaluable 或 incomplete 成果都可附目前狀態匯出，不新增確認或阻擋。`ProjectResultModel` 先從 committed payload 建立逐構件、唯讀的 export legality projection；Excel 與 DXF exporter 只呈現這份 projection，不重新執行 Solver 或工程合法性判斷。Excel 材料明細在既有欄位後加入「是否合法」與「不合法原因」，同一構件的每筆材料列使用相同狀態。DXF 對每個 invalid member 在紅色 `SD_WARNING_INVALID_RESULT` 圖層建立一筆鄰近 MTEXT，並以引用新細明體的 `SD_WARNING_CJK` 文字樣式保存繁體中文警告；雙路支撐的兩支實體 Strut 分別標示。另在 `SD_RESULT_VALIDATION_STATUS` 放目前組合摘要、缺失及非通過構件原因；pending 不建立 invalid 紅色警告。兩種輸出仍先重讀驗證 temporary file，驗證成功後才替換 destination。

DXF Result Export 建立乾淨的新 DXF，不修改原始 DXF。模式只依 `dxf_import_state` 是否存在判定，不依 `dxf_workflow_status`：欄位不存在或值為 `None` 的手動 Project 使用 result-only，把 Project 座標直接視為 WCS，只建立實際有結果的成果圖層，不輸出背景或 `SD_PROJECT_*`；state 存在時使用 source-backed，沿用既有背景、Project geometry 與圖層行為。空 Mapping `{}` 或其他不完整 state 回報座標錯誤，不 fallback。Binding stale 目前不直接阻止 source-backed export，但必須有足夠的 Project → WCS metadata。

## 12. Save / Load Persistence

### 12.1 Payload and flow

Project payload 包含：

- `ProjectDataModel`。
- `ProjectResultModel`：Project schema 6 沿用 result format 1，保存全部方案、批次、選用與最新驗證；空歷史亦可保存。雙圍令以 versioned 共同候選 link 追查兩筆方案，同批採用／選用／Editor 原子處理，舊無 link 歷史保留而不猜配。
- DXF workflow status。
- Serialized DXF Review／import state。
- DXF asset metadata。
- Project information。

Paused `REVIEW` 是可保存的合法 Project state。

```mermaid
flowchart LR
    Data[ProjectDataModel] --> Build[Build payload]
    Results[ProjectResultModel] --> Build
    Dxf[DXF lifecycle / review state] --> Build
    Asset[DXF asset metadata] --> Build
    Build --> Validate[Validate]
    Validate --> Temp[Write temporary JSON / DXF]
    Temp --> Verify[Re-read and verify]
    Verify --> Replace[Replace official files]
    Replace --> Clean[Update runtime metadata<br/>Clear dirty]

    Json[project.json] --> Load[Prepare and validate canonical payload]
    Load --> Hydrate[HydratedProject]
    Hydrate --> Inspect[Inspect managed DXF]
    Managed[source/source.dxf] --> Inspect
    Inspect --> Adopt[Main adopts all state]
```

### 12.2 Save

Temporary JSON／DXF 驗證後才替換正式檔案。

Save 成功後更新 Project path、DXF asset metadata 與 persisted result projection，並清除 dirty。

Presentation 儲存流程以明確 outcome 區分 `saved`、`cancelled` 與 `failed`。未命名 Project 沿用 Save As；取消名稱輸入、無效名稱或拒絕覆蓋都是 `cancelled`，不會被當成儲存成功。

若既有 DXF asset 的 active source 不可用，Save As 會被拒絕，避免建立缺少 managed DXF 的新專案。

Save 失敗時不清除 dirty；既有正式 Project／managed DXF 保留或恢復。

Project JSON 的 persistence 行為維持 `.tmp` 寫入與驗證、atomic replace 及
`.bak` 備份。`.rollback` 只屬於 managed DXF：舊 managed DXF 成功復原後可
清除；若復原失敗，typed `ProjectPersistenceError` 會帶出 recovery file 與
managed DXF 的絕對路徑，且 `finally` 不刪除 recovery file。下一次 save 若在
目標位置發現既有 `.rollback`，會在建立任何 temp、替換 JSON／DXF 或改變
runtime dirty state 前拒絕，避免覆蓋第一次事故的救援檔。

### 12.3 Load

明確 schema 3 先在隔離副本驗證已知舊 table／row／成果結構：單值 Jack target 轉為數量 1 與原區域陣列，原版未提供的指定斷點成為三個空槽，全部已保存支撐／圍令方案轉入現行 result format 1 的成果歷史。只推導原 pieces／原 snapshot 的內部幾何，不搜尋、不依目前工程條件重驗。唯一舊勾選沿用；多重舊勾選保留全部方案與現有衝突狀態，不代選。原整案時間保留，未知來源／批次時間不補造，舊成果當前驗證 pending。

缺高程仍未設定、缺設計設定仍是 legacy 模式；不補零、不建型式、不改既有 Zoning／材料／輔助位置。存在的非法 metadata 或原版必要結構損壞整筆拒絕，不能丟單筆後開案。已是完整較新表示的版本 3 沿原結構／freshness 規則，現行歷史不重編 ID。schema 4／5 缺必要欄位仍拒絕，其他舊版本／缺版本不新增結構轉換。

轉換與完整 staged hydration 在具檔案副作用的 DXF repair 前完成；同一份 canonical payload 用於驗證與採用。Open 不覆寫原 JSON、不因適配 dirty，也不新增確認流程。明確 Save／Save As 才依原備份／原子替換交易寫 schema 6；新計算仍須通過原高程與工程 gate。

Load 先建立完整 `HydratedProject`、DXF report、path、全新 cache references、
`dirty=false` 與空 dirty reason，再由 Main 一次採用所有正式 state。

Load failure 不取代目前 Project 或 committed results。

若採用後的 UI projection 失敗，完整的新 Project 仍是正式 state 且維持 clean；
Main 設定 `projection_stale`，直到完整重新投影成功。

## 13. DXF Relink

### 13.1 Current workflow

非 REVIEW 狀態下，使用者選擇 candidate DXF：

- Exact fingerprint match 可直接採用新 source link。
- 無法 exact match 時，開啟不可 Pause 的 Review／compatibility flow。
- Accepted relink 保留 Project input、Solver results 與人工修改，更新 DXF state 並 dirty。
- Rejected／Cancelled relink 不修改目前 state。
- Save 後才更新 managed copy。

### 13.2 REVIEW Source Recovery

`dxf_workflow_status = REVIEW` 使用專用的 paused Review recovery contract，與 completed Project Relink 分離：

- Exact Match：候選 DXF 的 SHA-256 與 paused Review fingerprint 完全相同時，選檔即授權更新 source reference，不執行 planner、summary 或第二次確認，並保留既有 Review decisions 與 compatible same-session cache。
- Compatible Source：fingerprint 不同時，在隔離 workflow 重新辨識與安全 rebind；先顯示 `preserved`／`requires_review`／`disabled` 摘要，明確接受後才採用 recovered state。
- 高程待確認使正式工程線改變時，可用完整原始來源幾何證明復原配對：同角色、完整相同來源集合、來源圖層／用途組別及所有幾何段皆通過原 recovery 容差，且 member 配對唯一。缺段、增段、非法／超容差幾何或多解不啟用備援。這只證明來源身分；舊高程仍待明確重設，確認與人工指定關係仍須重驗，不補零或恢復連接效果。
- Candidate recognition 與 recovery summary 都不是 durable truth；正式 truth 仍是採用後的 source metadata 與 version 2 serialized Review state。same-session `world_result` 只作為相符 fingerprint/layer state 下的 runtime cache。
- 採用是原子操作，涵蓋 candidate source reference、recovered state、runtime cache、asset/recovery report 與 dirty state；任一步驟失敗便完整 rollback。
- Recovery 本身不建立或取代 managed DXF；下一次 Save 才更新 managed copy。
- 拒絕、取消、不相容、驗證失敗、候選檔改變或 paused Review base state 改變都不修改目前 state；使用者可重試或維持 paused Review。

## 14. Dirty and Transaction Summary

### 14.1 Dirty behavior

| Operation | Dirty behavior |
| --- | --- |
| Project input edit／add／delete | 設為 dirty |
| Inventory／Material Spec edit | 設為 dirty |
| DXF Review pause／complete | 設為 dirty |
| Support／Single result commit | 設為 dirty |
| Global Waler successful auto-commit | 設為 dirty |
| Global Waler solver／staging／commit failure | 不變 |
| Manual result edit changed confirmation／invalid result retained | 設為 dirty |
| Manual editor draft／no-op／Cancel／stale rejection | 不變 |
| Result visibility toggle | 設為 dirty |
| Accepted Relink | 設為 dirty |
| CAD add／update | 設為 dirty |
| CAD cancel event | 不變 |
| Solver failure／discard before commit | 不變 |
| Excel／DXF／image export | 不變 |
| Successful Save | 清除 dirty |
| Successful Open／New reset | 清除 dirty |

Support／Waler editor draft與 no-op初始化不會修改 result、calculated time、persisted projection或 dirty state；只有 changed confirmation依 manual edit commit規則設為 dirty。

### 14.2 Commit／rollback summary

| Operation | Temporary state | Commit point | Failure／Cancel |
| --- | --- | --- | --- |
| Open | `HydratedProject` | Main 採用完整 state | 保留目前 Project／results |
| DXF Review | Live Workflow | Pause 保存 state；Complete 進入 apply | 未保存 outcome 時不改 Project |
| DXF Apply | Staged Project／result | Main 採用並完成 transition | 恢復 Project／results／cache；維持 REVIEW |
| Support Solver | Worker result | Success callback | 舊 result 保留 |
| Single Waler | Dialog Top 5 候選 | 明確套用所選一案 | 舊 result 保留 |
| Global Waler | Worker global solution／staged result mapping | Valid completion callback 立即 atomic commit | Solver／staging／commit failure 時舊 result 保留；refresh failure 不回滾已提交成果 |
| Manual edit | Editor session draft／commit-time staged outcome | Confirm當下輸入重新 staging、未 stale且 changed後一次採用 | 格式／staging失敗、stale、no-op或Cancel不更新；成功 staging的 invalid result可確認保存 |
| CAD add／update | Staged row／DXF state | Solver snapshots失效後 commit row／DXF state／result與cache invalidation／dirty，再 ACK | ACK 失敗保留 committed mutation並進入既有 unresolved guard；不 rollback |
| Export | Temporary output | Validated file replace | 不取代 destination |
| Save | Temporary JSON／DXF | Official files replace | 正式檔案保留或恢復；dirty 保留 |
| Relink | Candidate／compatibility state | Accepted state adopted | Rejected／cancelled 不修改 state |

Manual editor 的「取消」與視窗關閉只 discard session draft，不 rollback較新的 committed state。

Global Waler result commit、CAD ACK 或 export file replace 後若只有 UI message／refresh 失敗，已完成的正式 commit 不會因 UI failure 自動回滾。

## 15. Current Behavior vs Confirmed Desired Behavior

| Topic | Current Behavior | Confirmed Desired Behavior | Classification |
| --- | --- | --- | --- |
| Paused Review Source Recovery | Exact Match 維持直接恢復；內容不同來源可隔離重新辨識、安全 rebind、摘要確認後原子採用 | 已完成 Exact 與 compatible recovery，後續只依實際案例校正辨識品質 | Implemented |
| Solver Dialog close | Support／Single／Global 在 running 時都拒絕關閉；success／failure UI handling 完成後恢復可關閉 | 已統一三種 Dialog 的 running-state close policy，且不提供 worker cancellation | Implemented |
| Support editor no-op | 正規化後 layout 未變時不採用、不更新時間且不 dirty；shared-layout group 以所有受影響 members 判定 | 無實際修改時不 mutation | Implemented |
| Manual result editor confirmation | Support／Waler修改只更新 session draft；Confirm重新 staging及 stale/no-op檢查後一次採用，Cancel／視窗關閉零正式 mutation | 使用者可安全試排，只有明確確認才修改正式成果 | Implemented |
| Guided DXF Member Recognition | 自動辨識無法唯一可靠判定構件時，目前沒有以人工粗略輔助線引導重新辨識的 workflow | 在 automatic recognition 與 BIM Block recognition 皆無法可靠判定後，可由使用者提供非正式輔助線，引導系統從原始 DXF source geometry 推導 Strut／Brace 正式工程線 | Future Requirement / Not Implemented |

Manual Support／Waler editing 的 confirm-to-commit與 discard semantics 已實作，不再是 Gap。

## 16. Known Workflow Gaps

Known Gap 不等同於自動 roadmap；後續修改仍需獨立 Feature Spec 與測試。

### Completed — Paused Review content-changed source recovery

OpenSpec change `recover-paused-dxf-review-compatible-source` 已完成內容不同來源的 candidate recognition、同角色 geometry-gated member matching、選擇性 Review decision replay、互斥 recovery summary 與明確接受後的原子採用。Exact Match 仍使用原快速路徑；所有拒絕或失敗路徑維持零副作用。此能力不再列為 workflow gap。

### Completed — Solver Dialog close semantics

Support、Single Waler 與 Global Waler 現在都以各 Dialog 的本地 running state 作為唯一 close gate。running 時的 close request 不會 destroy Dialog、關閉 UI callback bridge、修改 result／operation state或取消 worker；既有 success／failure UI handling 完成或 worker 啟動失敗後，Dialog 恢復正常可關閉。

### Completed — Support editor no-op mutation

OpenSpec change `support-editor-no-op` 已將 no-op 判定放在 Application staging 的 deep copy 與工程重算之前，並由明確的 `changed` outcome 控制 Main adoption。後續 change `confirm-manual-result-edits` 將 Support與Waler Editor統一為 session draft、Confirm重新 staging與 target-scoped stale/no-op guard；初始化、暫存修改、取消、視窗關閉及 no-op均不修改 committed result、calculated time、persisted projection、dirty或正式結果畫面，successful invalid result仍可在確認後保留。此項不再列為 workflow gap。

### Gap 4 — Guided DXF Member Recognition

**Future Requirement / Not Implemented**

當 automatic recognition 與 BIM Block recognition 都無法唯一可靠判定構件時，未來可提供人工 Guided Recognition，預計先支援 Strut／Brace：

- 使用者在 DXF Review Preview 畫一條粗略輔助線，只提供預期構件的位置、方向與大致範圍。
- 輔助線不是正式工程中心線，不得直接建立 Project component。
- 系統仍必須從原始 DXF source geometry 推導正式工程線；沒有可靠來源幾何時，不得為了符合人工標記而製造構件。
- 此 workflow 位於正常 automatic recognition 與 BIM Block recognition 仍無法可靠判定之後，不取代前兩者。
- 本需求不屬於目前的 `block-member-recognition` change；後續實作前仍需另立 Feature Spec／OpenSpec change 與測試。

## 17. Current Workflow / Technical Limitations

Technical Limitation 不自動轉成 roadmap。

### Limitation 1 — CAD post-ACK rollback boundary

ACK 前可恢復 Project row 與 DXF state。ACK 成功後 event 已移除；後續 invalidation、dirty 或 UI refresh 若失敗，不能以同一 event 安全重播完整 transaction。

### Limitation 2 — Source-backed Project → WCS metadata dependency

Source-backed DXF Result Export 的 Project → WCS information 仍來自 DXF import state；state 存在但 metadata 不完整時會停止，不猜測或降級。完全沒有 DXF state 的手動 Project 不受此限制，改以 result-only identity 座標輸出，且不宣稱與任何來源圖面對齊。

### Limitation 3 — Single-slot CAD event transport

CAD bridge 一次只保存一個 event。Invalid event 會保留並可能阻擋後續 event，直到修正或執行 `SUPCLEAR`；這不代表必須立即重構 transport。

## 18. Major Runtime Diagrams

本文件保留九組主要 runtime 圖：

1. DXF lifecycle status。
2. New／Open／Close dirty handling。
3. DXF Import／Review。
4. Paused Review resume。
5. Project editing and invalidation。
6. Solver operation commit semantics。
7. Committed result lifecycle。
8. CAD event transaction。
9. Project persistence。

流程圖聚焦 temporary state、commit 與 rollback，不重複 Architecture dependency inventory。

## 19. Out of Scope

本文件不展開：

- Support／Waler Solver 搜尋與 score 細節。
- 工程限制的由來與工程論證。
- Tkinter widget layout。
- Package dependency 與 architecture guardrails。
- Project JSON 完整 schema reference。
- DXF recognition 個別圖元規則。
- 未確認的 UI redesign 或 future roadmap。

工程規則以 `DOMAIN.md` 為準；搜尋與評分以 `SOLVER.md` 為準；責任與 state ownership 以 `ARCHITECTURE.md` 為準。

## 單支支撐重算

主畫面配置按鈕統一採用「範圍＋構件＋配置」命名。v1 支撐頁由左至右為「設計分區與型式」「單支支撐配置」「分區支撐配置」，legacy 隱藏第一個入口；圍令頁由左至右為「單支圍令配置」「全部圍令配置」。

v2 圍令頁保留單支入口，批次按鈕改為「分區圍令配置」，一次明確選一區；舊模式及取消轉換不切換批次語意。詳細範圍與保存契約見 §7.3。

1. 支撐已指定非空分區且通過既有 gate 後，選擇目標；首次與重算共用流程，不要求選擇替換容器。
2. 單支圍令／支撐共用候選列表 → 單一圖塊 → 明細 → 開始計算／套用／取消的面板。最多五個現有排序候選，首列預選；Run、記憶載入及預覽不提交正式成果。
3. 單支支撐依目前已勾的作用鄰支做原局部篩選；舊檔有多選衝突須先明確選一案。雙路目標一次處理兩個 physical lanes。
4. 明確 Apply 一案才新增一個批次及目標方案，全部新案直接勾選，其他歷史保留。另一次事件即使排列相同也累積，同一 callback 重送不重複加入。全區成功採用沿相同追加 API。
5. 成功加入後排程一次「結果驗證」，檢查全部歷史與當前完整組合；切換勾選、整批選用及工程修改只標 pending，不啟動完整驗證。必要時按按鈕更新；結果頁的驗證明細列所有問題、缺失與實體 Jack 配對位置。
6. Apply 前重查工程與必要 target／neighbor baseline、operation／mutation guard。輸入、目前作用鄰支或目標已變則拒絕；僅新增未勾歷史不充當工程修改。取消、零候選、失敗及 stale completion 不改正式 state 或 cache。

單支圍令視窗直接呈現簡短計算狀態，不再包雙層摘要框或常駐底部執行紀錄。候選列表、選中圖塊與方案明細仍依序顯示；評分拆解預設收合，工程長度、餘量、接點與問題仍常駐，切案同步更新。輸入條件可展開／收合，展開區在有限高度內捲動，保留候選與操作空間。

「查看執行紀錄」開啟本輪的附屬唯讀視窗；未開啟時仍累積訊息，關閉再開保留同輪內容，開始另一輪或載入相同條件記憶時重設。關閉紀錄不停止計算，父視窗關閉才釋放紀錄；紀錄不保存至 Project 或正式 cache。錯誤、未找到方案、搜尋限制及候選失效直接顯示在主狀態，不需要先開紀錄。記憶載入會標明來源，不虛構過去的搜尋過程。

單支支撐的鄰支摘要與局部檢核明細統一以世界座標由左至右閱讀，前側為閱讀順序較小的一側，後側為較大的一側；橫向軸無可辨識的 X 分量時由下往上。斜向支撐沿原橫向軸取朝 X 增加的一向，不以 X 單欄重新排序。例如 Y1A 的 S1 在最左側、S2 在右側且已勾時，S1 顯示前側無鄰支、後側 S2。這只轉換 session 的顯示標示；完整工程排序、最近已勾鄰支選擇、比較配對 first／second、數值證據與 Solver 候選／分數保持原有契約。

分析結果直接提供「構件總覽」「計算紀錄」「材料統計」「Solver 診斷」「成果匯出」五個同層頁籤，不再經過「配置結果」中間層。新視窗預設構件總覽；手動離開再返回保留原分析頁，明確跳轉結果則直接進入構件總覽。

構件總覽列全部正式 Waler／Strut，含無方案、無勾選及 RC 不適用；計算紀錄列現存涵蓋數與目前使用數，停用逐支勾選，明確按「選用此批方案」才整批切換。兩頁共用正式成果、結果驗證／驗證明細及範圍資訊，正式刷新同步更新兩頁；各自保留有效查看位置，換 Project 或清空時清除查看狀態。點列、換頁、歷史圖塊預覽不切換選用、不啟動完整驗證；材料與右側正式預覽仍依正式選用。人工確認覆寫原方案與批次、不增加計算次數；真正刪除構件才刪其全部歷史並修剪空批次，保留尚存的 shared partner。

主畫面與獨立預覽只呈現工程幾何、配置材料與工程標註，不在圖內或視窗內重複顯示組合驗證狀態、原因及逐構件問題清單。料長、接點、Jack 位置、構件 ID、數量框及有效選取高亮保留；分區名稱／範圍線同屬工程標註。結果區 footer 維持只在「構件總覽／計算紀錄」顯示，其他頁籤隱藏；查看判定與完整原因時回這兩頁或開「驗證明細」，不因另開預覽新增提示。

PNG／JPEG 圖片使用短生命週期 export-only surface 重新繪製完整配置圖，在 Figure 下緣、工程圖框外附一行「組合驗證狀態：<既有狀態標籤>」。狀態只讀 `ProjectResultModel.current_validation`；無勾選配置成果時依正式選用資料顯示「無勾選配置成果」。不附原因摘要、問題數、成果範圍分類或程式明細入口提示，完整原因仍由既有結果明細及 Excel／DXF 承擔。圖片沿用 1600×1000 基準、100／200／400／800% 倍率及完整工程範圍；單行文字使用既有下緣空間，不縮小工程 Axes，不觸發驗證或搜尋，也不改目前互動預覽的視野、選取、正式成果或 dirty state。

實質輸入修改保留全部方案與選用並標待驗證，原 Solver 全量失效／合作取消與兩類 cache 清除仍保留。純備註、正規化 no-op 與同構件改名不使驗證過時；未知引用格式仍拒絕改名。一般修改不再彈成果清除確認，整筆草稿三選及真正刪除確認維持。儲存、重開、預覽、匯出不重算；known 舊格式只在記憶體限定適配，成功保存寫 schema 6。

## 設計分區、型式與高程（v2）

新專案使用 settings v2。DXF Review 及 Main 圍令／支撐／斜撐上下文提供同一三頁視窗：分區頁管理四類一般構件、共同中心高程與四槽型式；型式頁依種類管理材料；托梁頁獨立管理型式／高程及唯讀實際關聯。型式不收納構件，托梁不加入分區搬移清單。一般構件的材料／高程只顯示解析後的來源，不保留個別覆寫；未分區者可建立單構件分區。

Main 由完整 baseline 準備 Project／rows／高程／輔助來源與 results 的同一份私有候選；Review 由 revision／fingerprint 準備自己的來源設定、辨識重建、人工 replay 與確認。整窗確定成功才一次採用；取消、stale、非法資料、重建失敗都不部分提交。未套用三頁草稿不影響正式 Preview 高程。Main 單筆支撐分區下拉也走同一 typed assignment 交易，幾何草稿與分區變更同次採用。

Main／CAD 新建及已有未分區不補零；全新 v2 DXF 的確定新來源先在私有 stage 取得 0／第二層圍令 100 mm，再產生普通分區、空材料型式與托梁獨立設定。缺設定可保存／Pause，所有計算仍受原全案有效高程 gate。Review 完成匯入要求目前未排除一般構件的分區高程及托梁獨立高程齊全，型式可以尚未選擇，人工確認與幾何阻擋維持原規則。缺設定／高程失配可回共用設定修正，幾何歧義、未正式化、來源碰撞與排除不能靠指派繞過。獨立「高程」按鈕及四組視窗已移除。

同高程不同區可依原幾何連接，共用 Waler 保有唯一 owner，Beam 不隨服務區自動改值。SharedLayoutGroup 只搬明確所選的一支，保留 partner／group／pair origin；暫時跨區可提交保存，雙路計算資格在兩支回到同一有效非空區後按目前資料重驗。換料／改高程／改派保留全部成果、批次、選用及原時間並 pending，不在設定提交時計算或執行 evaluator。純型式改號保留原有效 proof 的條件沿既有規則。

legacy／v1 普通 Open／Save 不啟用 v2，也不替無高程的第三版舊案補零。從 Main 開新設定才準備可取消的整理草稿，原 Zoning／材料及可靠舊高程列入候選；混料／混高程與非空資料差異須明確處理、確認，無高程可維持空白。若有 paused Review，兩份獨立草稿一併確認後由外層交易一次採用；completed Review 不反向覆寫 Main。

schema 6 保存 settings v2、auxiliary registry v1 與 sources v2；三類 input row 及結果格式不因本功能新增欄位，Review 外層仍為 2。全部可靠正式 Beam／CornerBrace 都有來源對映，不依有效 station 或成果存在才保存。舊無來源 scalar 不猜建構件；自動 contribution 只按目前權威高程與原幾何重建，人工取代仍保留。

Preview 高程篩選只讀目前分區／托梁的解析值及明確來源 owner，不讀四組歷史，不為顯示補零。同高程跨區只出現一個數值選項；未設定與真實零值分開。修改後來源外框、標籤與命中同步更新，同 session 保留篩選及視野，新 Resume 預設全部；篩選不寫入 Project／Review／本機偏好或標 dirty。原始重複圖元沿既有幾何規則準備共同來源 owner，來源 alias 不升格為獨立構件；無高程 Pause／Resume 不將外框與中心線再拆開。

### v2 DXF 初始設定與續作

Review 將新來源初值、辨識、人工 replay、普通設定投影與派生關係在副本準備，後出現的可靠輔助 subject 僅做有界單調補齊；revision／fingerprint 仍相符才一次發布。失敗、取消或過期不留部分設定。bootstrap 不持久化為第二份高程權威。一般 0 mm、第二層圍令 100 mm 可分開，型式材料保持空白，來源判讀／寬度另列工程資訊，不強制開窗或新增預設警告。

初始分區只依來源用途分兩組（2026-12-14 起，policy v3）：第一層圍令、Strut、Brace、CornerBrace 共用一個 0 mm 起始區，第二層圍令一個 100 mm 起始區，只建立有成員的區；Beam 維持獨立設定。不依 Waler pair、方向、排序、長度或正式連接分群，同區不代表已合法成組，求解仍驗原規則。初始化不修復 pair 或放寬工程資格。

交接順序：私有 prepared 副本在第一次依設定的雙圍令 pair 投影前就建立普通設定，避免暫時高程被清掉後再補回同批構件；角撐本體處置（winner／loser）也在第一次 pair 評估前一次完成，pair 準備不得改寫處置所讀的連接與身分，否則整筆不發布。同次晚揭露的可靠構件重用本次的起始區與型式（只存在私有副本、不保存）；之後另次新增的來源另建區，不依同名或同高程併入既有區。已接受資料、刻意清空、舊 paused 缺值、requires_review、來源改內容未映射及 split／double 精確子身分均保護。重新辨識不重分既有構件；新 live 來源可獨立補齊。

快取檢查包含目前辨識政策、用途、來源、高程與人工決策；舊政策重建而非復活舊設定。same-fingerprint Resume 由普通設定恢復；changed-content recovery 不猜補值。自動型式／區名避開只讀 Project 保留清冊，自訂碰撞沿原交接規則整筆拒絕；Append 保留既有清冊，Replace 使用本次清冊。completed Project Open／Save 不重新初始化，schema／Review version 不變。

同根來源的多個角撐以既有 body／repair subject 各自確認，不用顯示編號分別。真正 subject 碰撞不可任選；舊 root 確認只在目前恰一個相符角撐且原簽章完全匹配時續用，不能擴散到 siblings。重排／改號及 same-fingerprint Resume 保留有效確認；工程內容變動或無精確子對應的 recovery 仍需重驗。

### v2 分區預覽標註

目前暫停分區標註：DXF Review、Main embedded／popout 及 PNG／JPEG 完整配置圖不產生自動區名、範圍線或端點短記號。標註 projection、分塊、排版與 renderer 核心保留，正常繪圖入口略過它們；沒有開關、顯示偏好或自動恢復條件。構件、編號、尺寸、來源文字、圖例、選取與成果依原條件顯示，不按文字內容刪除同名來源文字。

初次、全圖、Main home 重建與圖片匯出沿正常內容 fit，保留一般 padding、等比例顯示及空畫面 fallback，不為標註再量測文字或增加留白。preserve-view、surface 切換與視野轉移契約維持，不因清理標註強制重設 current viewport。分區改名／改派、幾何或來源更新、篩選、focus、pan／zoom／resize、重開、Project 切換及 Pause／Resume 都不恢復標註；舊事件仍沿既有 generation／disposed guards 處理。

Main 在原繪圖重建階段清理舊標註 artist／引用；Review 標註刷新只清專用 layer 與顯示快取，保留工程圖層與命中。正式分區設定仍可編輯、提交、保存、恢復及供計算使用；工程命令沿原交易產生應有影響，純預覽／匯出／顯示清理不改成果、驗證、dirty、Solver cache、Review 問題與確認。沒有 schema／資料遷移，DXF／Excel 輸出維持既有流程。

## 設計分區與型式（v1）

以下保留 v1 相容資料及既有 Review adapter 語意；Main 進入新設定使用上節明確整理流程。

所有新專案含手動建立都初始化空 v1，保存後不因清冊為空而省略。舊檔缺區塊時保持 legacy，不補型式或轉換材料；Main 隱藏管理入口，Review 新入口停用並說明原因，原編輯／匯入照常。存在但為 null、未知版本或矛盾引用的新區塊在採用前拒絕。

Main 開啟管理前先完成既有整筆構件草稿的套用／放棄／留在此處守衛，開啟的 Solver 須先關閉。共用視窗含設計分區與型式兩頁，分區頁直接左右清單多選與箭頭改派；取消不提交。Main 提交只改 Project，沿 baseline 重驗、全 snapshot barrier／合作取消／兩類 cache 與正式 state commit；提交後畫面失敗沿既有 projection guard。Review 提交只改當次 Review revision，不碰 Project、成果或人工確認。

型式頁直接編輯識別碼，材料可留白，不另填名稱；Main／Review 的型式欄位及選單只顯示識別碼與相關材料。空白或重複碼保留輸入並提示，不部分更新引用，也不藉切頁、切列或箭頭略過錯誤。改號與全部引用同次提交；只改編號且完整工程條件相同時，保留全部方案、批次、勾選、目前有效驗證與兩類 cache，不重新驗證。有效舊 proof 轉接到新設定，原因及驗證／計算時間不變；原 pending／證據過期不恢復綠燈。改號改回且無其他差異為 no-op，同次真實換料／改派仍走統一 pending。

箭頭成功搬移後，依目前搜尋下來源可見順序，從第一個搬出位置接續選其後尚存列，沒有後續列則選前一列；鍵盤焦點回來源並捲至該列，詳細／寬度資訊同步。來源搬空時清選取、列焦點與詳細資訊；目的側不自動選搬入列。無選取、拒絕、搜尋及切區本身不自動搬移，雙路仍只移明確所選成員。

Review 只有正式辨識、唯一來源且本構件無 error／critical 的 Strut 可新加入，warning 或尚未人工確認不影響。失去資格的既有指派保留於右清單待處理，可移出；匯入交接前須修復或移除，不默默遺失。Main 沒有 DXF 辨識資格 gate，手動／CAD 新構件材料與歸屬留白，可透過管理視窗或正式分區下拉指定。v1 型式／材料欄位唯讀，千斤頂仍逐支設定。

DXF Review 的程式辨識寬度保留來源值；工程面板與共用視窗由型式材料推導設計寬度及黃色差值提示。Main 只讀明確且仍有效的 Project→DXF binding，無來源顯示無法比較。寬差 >1 mm 不阻擋確認、匯入或計算，也不更動成果／cache；其他原 gate 照常。

完成首次附加匯入時保留 Project 既有清冊／人工支撐；型式識別碼碰撞會列出全部衝突並整筆停止，提示回 Review 改碼後重試，即使同材料亦不合併或自動改號。未撞號的自訂型式碼原樣保留；內部分區 ID 仍先保留本批未撞號者，再替碰撞者配新號並同步正式歸屬。分區名稱 trim／casefold 重複同樣整筆停止，回 Review 改名重試。取代匯入採用完整 Review 清冊與構件，含清除未使用舊清冊，不因被取代的舊型式同碼而拒絕。兩者保留材料定義／庫存，成果沿現行整批匯入交易。Review 歷史仍保存自己的 ID，Save／Open 不再映射或雙向同步；已完成歷史改號的舊資料仍按既有 adapter 載入。

v1 與 legacy 的成果政策一致：換料保留全部 actual pieces、方案與勾選，標 pending，材料料長及 Steel 分離問題由統一結果驗證回報。分區改名依穩定 ID 轉移目前歸屬及驗證引用；改派只投影目前分區，不拆容器或寫 retained source。雙路暫時跨區仍保留歷史，計算 gate 維持；長度、柱位、端型、Jack 或 shared 變更同樣保留並待驗證。設定清冊、resolver、匯入交接與 Review 隔離不變。
