# Design

## 閱讀導航

- **P0 現在必讀**：Decision 1「背景工作單一擁有 workflow」、Decision 2「immutable progress event 與 queue bridge」、Decision 3「十階段觀測點」及 Decision 4「run identity 與 terminal guard」。這四項共同保證 UI 可更新但不產生第二份正式結果。
- **P1 實作前閱讀**：Decision 5「UI running-state guard」與 Decision 6「相容性及測試 seam」；修改 `dxf_import/dialog.py` 或既有 GUI tests 前必讀。
- **P2 條件式閱讀**：「風險與取捨」中的 ezdxf／workflow thread ownership；只有 thread-safety 驗證失敗時才啟動替代方案評估。
- **可先跳過**：Solver、Project persistence、材料及各 DXF 幾何 policy；本 change 不修改它們。

## 方案摘要

```text
Tk main thread                         recognition worker
----------------                      ------------------
start run + disable actions
        |                                      |
        +------ immutable input / callback --->| recognize()
        |                                      | emit stage/layer events
poll queue <---------------------------- Queue-+
render stage + elapsed                         |
poll queue <----------------------- success/error terminal
stage 10 + existing UI refresh
finish run + restore guarded actions
```

「粗階段」是固定的使用者流程位置，不是工作量或時間比例。「run identity」是每次辨識的 session-only token，用來拒絕已結束或舊 run 的晚到事件；它不是 Project 或 Review identity。

## 決策對照

| Decision | 影響的 spec Requirement | 對應 task |
| --- | --- | --- |
| Decision 1：背景工作單一擁有 workflow | 執行中畫面必須持續回應；進度回饋不得改變辨識成果 | 2.1～2.3、4.2 |
| Decision 2：immutable event + `queue.Queue` | 辨識期間必須回報固定十個粗階段；執行中畫面必須持續回應 | 1.1～1.3、3.1 |
| Decision 3：在既有邊界插入觀測點 | 辨識期間必須回報固定十個粗階段；進度回饋不得改變辨識成果 | 2.1～2.3、4.1 |
| Decision 4：run identity + terminal guard | 完成或失敗必須結束執行中狀態 | 3.1～3.3、4.3 |
| Decision 5：running-state action guard | 同一時間只能有一個完整辨識工作 | 3.1、3.2、4.3 |
| Decision 6：optional callback 與 focused regression | 進度回饋不得改變辨識成果 | 1.2、4.1～4.4 |

## Context

動機與 scope 見 `proposal.md`。目前 `DXFImportDialog._convert_preview()` 只先設定 status/cursor，接著以 `after_idle` 呼叫 `_perform_conversion()`；後者在 Tk main thread 同步執行 `DXFReviewWorkflow.recognize()`、同步 workflow state 並刷新所有 view，因此辨識期間無法持續刷新 UI。

`DXFReviewWorkflow.recognize()` 已使用 prepared copy 執行完整 rebuild，通過 revision／fingerprint guard 後才將 prepared state 採回 live workflow。這是本 change 應保留的 transaction boundary。`DXFImporter._convert_with_replay_trace()` 目前依固定角色順序處理圖層，後段再建立 members、工程關聯、validation、candidate points 與 result；現有邊界足以插入唯讀 progress observations，不需拆解或重排演算法。

`docs/ARCHITECTURE.md` §7.1 指定 `DXFReviewWorkflow` 是 live Review state owner，`world_result` 是 WCS canonical result；Presentation 只負責互動與顯示。本設計不得讓 progress UI 成為第二份 result truth。

## Goals / Non-Goals

**Goals:**

- 讓耗時辨識不阻塞 Tk event loop，並安全顯示階段、圖層及 elapsed time。
- 以最小 optional contract 將 importer／workflow 的進度觀測傳至 Presentation。
- 保留 `DXFReviewWorkflow.recognize()` 的 atomic adoption、revision guard 與 failure semantics。
- 對 late event、重複啟動、關閉及 terminal cleanup 提供明確生命週期。

**Non-Goals:**

- 不把辨識核心改造成可暫停、可取消或可平行處理角色的 pipeline。
- 不建立持久化 job model、全域 task manager、一般化 event bus 或跨功能 progress framework。
- 不調整角撐、Waler、Beam 等辨識 policy，也不藉機最佳化既有熱點。
- 不保證各階段耗時相等或提供 ETA。

## Decisions

### Decision 1：背景工作期間由單一 worker 擁有 workflow 操作

Dialog 在 main thread 擷取圖層用途等 immutable 啟動輸入，進入 running state 後啟動一個 worker。worker 是該 run 期間唯一可呼叫 `DXFReviewWorkflow.recognize()` 的執行者；main thread 在收到 terminal event 前只讀 progress queue，不讀取尚在變動的 workflow projection，也不執行任何 Review mutation。

`recognize()` 仍沿用 prepared-copy transaction。worker 完成 atomic adoption 後才 enqueue success terminal event；`queue.Queue` 的 happens-before ordering 讓 main thread 在收到 success 後才呼叫既有 `_sync_review_workflow_state()` 與 view refresh。worker 不呼叫 Tk、messagebox、widget 或 renderer。

啟動 worker 前先在主執行緒執行一次 cyclic garbage collection，釋放先前已關閉而不可達的 Tk sessions，避免 allocation-heavy worker 首次觸發其 destructor。執行中用 disabled controls 與優先 bindtag 阻擋兩個 Review／Preview 視窗及既有子編輯器的操作；主要 mutation handlers 另加 defensive guard。延後 preview render 與 debug projection，完成後由既有完整 refresh 重建，避免它們並行讀取 live workflow。

**理由**：保留單一 live workflow owner 與現有 commit guard，不需複製整份 workflow/result 再由 UI 做第二次 adoption。

**Rejected alternative — 在 Tk main thread 內分段呼叫 `update()`**：容易造成 re-entrant UI mutation，且長時間單一角撐呼叫期間仍無法更新。

**Rejected alternative — worker 建立第二份完整 workflow，UI 再任意 merge**：會新增第二套 adoption／revision contract，增加 state drift 風險。

### Decision 2：以 immutable progress event 與 queue bridge 傳遞狀態

在 `dxf_import` 內定義小型 immutable progress contract，至少包含：

- `stage_id`：穩定 stage key；
- `stage_index`：由唯一固定 stage sequence 推導的 `1..10`；
- `total_stages`：由同一 sequence 推導，固定為 `10`；
- `layer_name`：目前圖層，沒有時為 `None`。

核心 event 不保存 Tk object、中文 widget text、elapsed time、result 或 mutable workflow reference。Presentation 依 `stage_id` 映射繁體中文標籤；測試必須驗證 mapping 覆蓋唯一 stage sequence，避免順序與顯示 drift。elapsed time 由 Dialog 以 main-thread monotonic clock 與 run start time 推導，不由 worker 重複保存。

worker 將 progress、success 或 error 包成帶 `run_id` 的 queue message；Dialog 透過短週期 `after()` poll 更新 widget。高頻同階段 layer events可依 queue 順序讀取並顯示最新值，但不得重排跨階段事件。

**理由**：queue 是 Python 既有 thread-safe primitive；immutable payload 降低跨 thread 共享狀態，且不需要新增 dependency。

**Rejected alternative — callback 直接設定 `StringVar`**：Tk widget／variable 不能由 worker 安全更新。

**Rejected alternative — 將進度寫進 `DXFImportResult`**：會把 transient UI state 混入 canonical result 與 persistence surface。

### Decision 3：十階段在既有工作邊界發出，不重排演算法

唯一 stage sequence 依 spec 固定。觀測點安排如下：

| 階段 | 主要觀測邊界 |
| --- | --- |
| 1 準備來源與圖層 | 進入 importer conversion 並完成分類驗證前後的既有準備區 |
| 2～7 六種工程角色 | 進入既有 `engineering_roles` 對應角色及每個 selected layer 時 |
| 8 建立工程關聯 | 進入既有 members materialization／connection／association 後段前 |
| 9 驗證辨識結果 | 進入既有 final validation、result build 及 workflow derived-state rebuild 邊界 |
| 10 建立檢核畫面 | success terminal 到達 main thread 後、執行既有 snapshot/view refresh 前 |

角色 loop 的內部順序保持現況。若部分 validation 現況與 association 相鄰或交錯，階段名稱只描述目前主要粗工作，不授權搬動 validation call。對沒有 selected layers 的角色仍發出該 stage，但不發虛構 layer detail。

現有 `_CornerBraceTemplateRetry` 可在同一 staging operation 內重跑 importer。整輪辨識共用一個 reporter，保留最高階段；重試清除舊圖層細節，低於最高階段的 replay observations 不再對外發布。此時保留的是整輪尚未完成的檢查階段，直到重試追上並前進；不重設 run identity 或 elapsed start time，不改原本重試條件或判定。同步 collector 與 GUI 測試皆需覆蓋此情況。

progress callback 必須 optional 且預設為 no-op；沒有 callback 的所有既有呼叫路徑維持原同步 API 與結果。任何 callback failure 都不得改變辨識結果；實作應使用受控 emitter，將 observer failure 隔離或明確測試為不影響核心工作。

**理由**：使用者需要定位而非 profiler 級計量；既有實測顯示多數檔案在數十秒內完成，細拆慢速角撐不值得在第一版擴大演算法風險。

**Rejected alternative — 按來源數計百分比**：INSERT 展開量與演算法複雜度差異大，來源數不是可靠工作量。

**Rejected alternative — 深入角撐 cycle／端板子階段**：會擴大跨模組觀測面，且只服務單一慢速熱點。

### Decision 4：每次辨識用 run identity 與 terminal state 阻擋晚到事件

Dialog 產生單調 run identity，並保存 `running`／`terminal` transient state。queue message 的 `run_id` 不等於 current run、current run 已 terminal、或 widget 已 destroyed 時，main thread 直接忽略。terminal event 只接受一次；成功先顯示 stage 10，再於下一個 idle turn 執行既有完整 UI refresh，讓 stage 10 有機會繪製。成功／錯誤 finalize 都集中停止 progressbar、取消 poll／elapsed callbacks、恢復 cursor 並依既有穩定 state 更新按鈕。

錯誤物件只由 worker 傳回 main thread；既有 `DXFImportError` 與 unexpected error 文案、messagebox 及 workflow failure semantics仍由 main thread 處理。不得因 progress layer 自行清空或恢復 `world_result`。

**理由**：Tk `after()` 與 thread completion 可能在視窗生命週期邊界交錯；generation guard 可避免 stale completion 覆寫新狀態。

### Decision 5：running state 禁止會產生並行 mutation 或關閉的動作

Dialog 進入 running state 後，停用圖層設定／再次辨識、完成匯入、暫停／取消以及其他會變更 Review workflow 的入口；WM close handler 在 running 時保留視窗並顯示等待提示。這不是 cooperative cancellation，也不向 worker 發取消 token。辨識 terminal finalize 後，按鈕狀態由既有 validation／refresh 邏輯重新計算，不以 progress 文案判斷可用性。

**理由**：本 change 不定義 partial rollback 或 cancellation；禁止並行操作是維持單一 workflow owner 的必要條件。

### Decision 6：保留無 callback 路徑並建立 deterministic test seam

`DXFReviewWorkflow.recognize()`、內部 staging 與 importer conversion 的 progress 參數保持 optional。核心 unit tests可注入 collector 同步驗證 stage sequence／layer details；Dialog tests使用可控制的 worker／queue seam 等待 terminal event，不以任意 sleep 判定完成。

結果等價測試以相同 fixture 比較正式 result、diagnostics、review state 與 revision semantics；不把 elapsed time、thread scheduling 或 progressbar動畫 frame 寫入 snapshot expectation。

既有直接呼叫 `_perform_conversion()` 的 GUI tests可改用明確的同步 test helper 或等待 queue drain，但產品入口必須走背景路徑。不得為保留 private test call 而讓正式 UI 回到 main-thread 長時間同步執行。

## Architecture Alignment

本 change **沿用既有 Architecture，不修改 Architecture 本身**。

- **Presentation (`dxf_import/dialog.py`)**：擁有 worker lifecycle、run identity、queue polling、繁體中文文字、elapsed time、progressbar 與 action guards。
- **DXF workflow (`dxf_import/review_workflow.py`)**：維持 live Review transaction owner；只接受 optional observer 並傳遞至既有 conversion／rebuild boundary。
- **DXF infrastructure／recognition (`dxf_import/importer.py` 及小型 progress contract)**：在既有順序發出 immutable stage/layer observations，不讀 UI、不保存 run state。
- **Domain／Algorithms／Application／Persistence**：不受影響。

Dependency direction 維持 `Presentation -> DXF workflow -> DXF importer/recognition`。核心只依賴 callback contract，不依賴 Presentation；thread queue 與 Tk display adapter 留在 Dialog。`DXFReviewWorkflow.world_result` 仍是 canonical recognition truth，固定 stage sequence 是 progress contract 的 single source of truth，Dialog 僅將 stage key 投影成文字。

## Backward Compatibility and Persistence Impact

- progress callback 為 optional，既有非 Dialog 呼叫者與同步 tests不需提供。
- 不新增或修改 Project schema、Review state version、DXF result fields、JSON、Excel、CAD 或 Solver contract。
- 進度、elapsed、run identity、queue 與 worker reference 都是 Dialog session-only state。
- 成功／失敗後的 workflow revision、confirmation invalidation、current result 及 error handling沿用現況。

## Risks / Trade-offs

- **[ezdxf document 或 workflow object 有隱含 thread affinity]** -> worker 在整個 run 期間單一擁有這些物件；先以正式 fixtures 執行 thread-path regression。若仍證實不安全，停止實作並重新評估可安全 isolate 的 worker-owned document/workflow boundary，不以跨 thread 同時存取硬解。
- **[Dialog 仍有未列入的 mutation入口]** -> 建立集中 `_recognition_running` guard，測試圖層設定、apply、pause及 WM close；各 handler仍做 defensive guard，不只依賴 disabled widget。
- **[stage 8/9 與既有交錯工作不能精確一刀切]** -> 名稱維持粗階段語意，只插 observation，不移動 calls；等價 regression 是 gate。
- **[快速檔案的 thread overhead 大於 UX收益]** -> worker／queue 為輕量標準庫元件；所有完整辨識一致走同路徑，避免以檔案大小建立不可靠分流。
- **[daemon worker 在異常視窗 teardown 後仍完成]** -> 正常 running 狀態阻擋關閉，run identity／destroy guard丟棄 late UI event；worker 不持有 Tk reference。是否設 daemon依既有程式結束政策決定，但不得以 daemon 取代 transaction cleanup。
- **[observer callback 自身失敗影響辨識]** -> emitter boundary隔離 observer exception並加入 focused test；進度是非權威旁路。

## Migration Plan

1. 先加入 optional progress contract 與同步 collector tests，確認無 callback 結果不變。
2. 在既有 importer／workflow 邊界加入 1～9 階段觀測點並完成結果等價測試。
3. 將產品 Dialog 入口切到單一 worker + queue bridge，再加入 stage 10、elapsed與 running guards。
4. 執行 focused GUI／workflow tests與正式 DXF fixture regression；確認無 persistence diff。
5. 若 UI integration 發生回歸，可回退 Dialog 的 worker adapter與 progress observations；因沒有 schema migration，無資料回滾步驟。
