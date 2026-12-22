# Tasks

## 閱讀導航

- **P0 現在必讀**：第 4 組「整合與回歸驗證」與 `verification.md`「目前結論」；先看驗收是否完成，其餘可先跳過。
- **P1 實作前閱讀**：依下列 Task Group 導航閱讀對應 proposal／design／spec，不需重讀不受影響的工程規則。
- **P2 需要時再讀**：`verification.md` 的歷次測試紀錄與 `tmp/dxf_progress_apply_baseline/` 修改前快照。

### 各組實作前閱讀

- **Task Group 1 前**：讀 `proposal.md`「不變事項」、spec「辨識期間必須回報固定十個粗階段」與「進度回饋不得改變辨識成果」、`design.md` Decision 2／3／6。
- **Task Group 2 前**：讀 `docs/ARCHITECTURE.md` §7.1、`dxf_import/importer.py` 的 `_convert_with_replay_trace()`、`dxf_import/review_workflow.py` 的 `recognize()`／`_recognize_staged()`，以及 `design.md` Decision 1／3；不得重排辨識 calls。
- **Task Group 3 前**：讀 spec「執行中畫面必須持續回應」、「同一時間只能有一個完整辨識工作」與「完成或失敗必須結束執行中狀態」，以及 `design.md` Decision 1／2／4／5。
- **Task Group 4 前**：重讀全部 spec Requirements、`design.md`「Architecture Alignment」與「Risks / Trade-offs」；驗證結果等價、thread lifecycle、persistence 無變更及 OpenSpec coherence。
- **可先跳過**：Solver、Domain 工程規則、材料、Project schema 與各角色幾何 policy；若實作需要修改其中任何一項，停止並回報 scope 衝突。

## 1. 建立進度契約與純觀測測試

- [x] 1.1 在 `dxf_import` 建立固定十階段的 immutable progress contract，使 `stage_index`／`total_stages` 由唯一 sequence 推導、`layer_name` 可為 `None`；以新 `tests/test_dxf_recognition_progress.py` 驗證順序恰為 `1..10`、總數為 `10`、payload 不含 result／Tk state。（驗證：執行 `python -m unittest tests.test_dxf_recognition_progress` 通過）
- [x] 1.2 為 progress emitter 定義 optional callback／no-op 行為並隔離 observer exception，確保既有呼叫者不傳 callback 仍維持原 API 與結果。（驗證：新增 callback 缺省及 callback 拋錯測試，`tests.test_dxf_recognition_progress` 通過）
- [x] 1.3 在 Presentation 建立覆蓋全部 stage keys 的繁體中文 label projection，文字包含固定階段名稱但不產生百分比或 ETA。（驗證：測試 label key 集合與唯一 stage sequence 完全相等，並確認輸出不含 `%`／剩餘時間）

## 2. 接入 importer 與 workflow 觀測點

- [x] 2.1 在 `dxf_import/importer.py` 既有準備、六角色 loop、工程關聯與 final validation 邊界接入 stages 1～9；角色開始時先回報無圖層 detail、每個 selected layer 處理前再回報原始 layer name，且不移動或包拆任何辨識判定。（驗證：collector test 覆蓋多圖層、空角色與嚴格遞增 stage order，`tests.test_dxf_recognition_progress` 通過）
- [x] 2.2 將 optional progress callback 經 `DXFReviewWorkflow.recognize()`、prepared-copy staging 與 importer conversion 傳遞，保留 revision／fingerprint guard、atomic adoption 與既有 failure semantics。（驗證：新增 workflow callback propagation 與 recognition error regression，執行 `python -m unittest tests.test_dxf_recognition_progress tests.test_dxf_review_workflow` 通過）
- [x] 2.3 以同一小型 DXF fixture 比較有 callback 與無 callback 的完整 `world_result`、diagnostics、review items、mutation／revision 語意及保存 payload，確認差異只存在 transient events。（驗證：結果等價與 payload 無 progress fields 的回歸測試通過）

## 3. 實作 Dialog 背景執行與進度 UI

- [x] 3.1 在 `dxf_import/dialog.py` 將產品辨識入口改為單一 worker + `queue.Queue` bridge：main thread 擷取 immutable input、建立 run identity、輪詢 progress／terminal messages，worker 只呼叫 workflow 且不接觸 Tk。（驗證：GUI test 記錄所有 widget／messagebox／view refresh 僅由 main thread 執行，並驗證重複啟動只建立一個 worker）
- [x] 3.2 在既有 footer 增加緊湊的不定 `ttk.Progressbar` 與階段／圖層／已耗時顯示；elapsed 由 main-thread monotonic start time 持續更新，stage 10 在成功後、完整 view refresh 前顯示，且 UI 不呈現百分比或 ETA。（驗證：以可控制 worker 的 GUI test 推進 stage、停留超過一秒、完成 stage 10，確認 status、elapsed、progressbar start/stop 與 refresh order）
- [x] 3.3 集中實作 running-state guard：停用圖層設定、重新辨識、apply、pause/cancel 與其他 Review mutation入口；WM close 或 handler 直接呼叫在執行中均保留視窗並提示等待，不建立 cancellation semantics。（驗證：逐一觸發 widget 與 defensive handler tests，確認沒有第二 worker、沒有 workflow mutation、沒有關閉）
- [x] 3.4 集中成功／錯誤 terminal cleanup，使用 run identity 與 terminal flag 忽略 late／foreign／destroyed-window events；錯誤只在 main thread 沿用既有 `DXFImportError`／unexpected error 呈現及 workflow failure state。（驗證：success、known error、unexpected error、late progress、duplicate terminal 及 destroyed-window tests 全部通過）
- [x] 3.5 更新既有直接呼叫 `_perform_conversion()` 的 focused GUI tests，改用 deterministic worker／queue wait seam，不使用任意 sleep，也不為測試保留產品 main-thread 阻塞路徑。（驗證：`python -m unittest tests.test_dxf_review_workflow tests.test_member_design_preview_gui tests.test_dxf_review_settings` 通過）

## 4. 整合與回歸驗證

- [x] 4.1 執行 progress contract 與 DXF Review focused suite：`python -m unittest tests.test_dxf_recognition_progress tests.test_dxf_review_workflow tests.test_member_design_preview_gui tests.test_dxf_review_settings`；修正範圍內 regression，但不得調整辨識 policy 或降低 assertion。（驗證：命令零失敗）
- [x] 4.2 使用至少一份正式快速範例走完整背景 thread path，與同步無 callback baseline 比較正式 result／diagnostics／review state，並檢查 Pause／Resume payload 無 progress、elapsed、run identity 或 worker fields。（驗證：fixture regression 與 payload assertion 通過）
- [x] 4.3 以 Y05 第三層範例做一次人工 smoke test，確認長時間停留 `辨識角撐｜圖層：角撐` 時視窗仍可重繪、elapsed 持續增加、沒有 `50%`／ETA，最終成功進入 stage 10 並建立 Review。（驗證：在 change verification 記錄實際觀察結果；若 fixture 不可用則明確回報，不能以假資料宣稱完成。圖層名稱依目前官方範例，`S-BEAM` 現為連續壁，不改其用途。）
- [x] 4.4 依影響範圍擴大執行 DXF Review／import regression，至少涵蓋首次辨識、重新辨識、錯誤、resume 與現有 confirmation invalidation；若專案完整 suite 可在可接受時間內執行，再跑 `python -m unittest discover -s tests`。（驗證：列出執行命令、通過數及任何既有／未執行限制）
- [x] 4.5 執行 `openspec validate add-dxf-recognition-progress-feedback --strict`，逐項對照五個 spec Requirements 與 tasks 完成證據，確認未修改 Architecture、Domain、Solver、persistence 或辨識規則；若實作事實迫使其中任一 truth 改變，停止並先更新 change artifacts，不可直接擴大 code scope。（驗證：strict validation 通過且 implementation verification 無未解決差異）
