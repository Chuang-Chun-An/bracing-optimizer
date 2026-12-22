# 實作驗證紀錄

## 閱讀導航

- **P0 現在必讀**：「目前結論」與「最終驗證摘要」；這兩節決定本 change 能否宣告全部完成。
- **P1 實作前／Review 時閱讀**：「行為與證據對照」及「驗證命令」；對照 spec 的五個 Requirements。
- **P2 需要時再讀**：`tmp/dxf_progress_apply_baseline/` 修改前快照與 `tmp/dxf_progress_smoke_result.json` 的逐次狀態紀錄。Solver／幾何辨識 policy 可先跳過。

## 目前結論

已實作固定十階段、角色圖層細節、不定動畫與 elapsed time；完整辨識改由單一背景 worker 執行，queue 將結果與進度交回 Tk 主執行緒。內部模板重試保留 stage high-water mark 與同一開始時間。正常完成、錯誤、thread start failure、forced destroy 與 late events 皆有針對性測試。

本輪未修改辨識演算法、候選、工程規則或 persistence schema。以開始實作前的 working-tree 快照比較受影響 source；保留先前未提交修改。`docs/ARCHITECTURE.md` 與 `docs/WORKFLOW.md` 僅補上已驗證的 runtime 協調與 ownership 說明。

2026-12-05 繼續驗證後，原 focused-suite fixture 失敗與視窗擷取障礙均已解除。五個 Requirements 與十三個 Scenarios 均已對照程式、測試及實際視窗觀察；實作可完成並準備封存，但本輪不自動封存。

## 已解除的驗證障礙與保留限制

1. **已修正過期的測試 fixture**：範本預選測試原期待 `Y29_test.dxf` 略過 inference，但該 legacy 檔名已移出預設 mapping。修改前 Dialog 快照也在初始化重現同一失敗。後續將測試檔名改為現行受支援的 `Y05_DXF_PATH.name`；保留全部 assertions 與禁止 inference 的 guard，不修改產品預選規則。單獨測試通過後，task 4.1 的完整命令亦零失敗。
2. **已完成視覺檢查**：前輪曾兩次 `Computer Use app approval timed out`，本輪初次擷取回報 `foreground window did not report a process id`。重新選取唯一 Y05 視窗並啟用後已成功擷取與檢視；詳見「Y05 實際視窗驗收」。目前官方第三層角撐圖層是「角撐」，`S-BEAM` 為連續壁；task 4.3 僅修正過期的 fixture 名稱，不變更分類規則或驗收行為。
3. **保留限制**：全案 unittest discovery 未執行；本 change 採 focused suite、架構邊界與 DXF workflow regression。兩項依 `Y29_DXF_PATH` fixture 不存在而跳過的既有測試，不列為通過。全 worktree `git diff --check` 遇到非本次修改 DXF 的既有 trailing whitespace 及暫存路徑讀取權限問題；本次受影響的 tracked source／tests／docs 定向檢查通過，沒有整理或刪除其他修改。

## 行為與證據對照

| Spec Requirement | 實作與驗證證據 |
| --- | --- |
| 固定十個粗階段 | `recognition_progress.py` 唯一 stage sequence、`recognition_progress_view.py` 全部 label mapping；同步 collector 驗證 stages 1～9，Dialog 在 terminal success 後顯示第十階段。多圖層、空角色與重試皆有測試。 |
| 執行中畫面持續回應 | 真實 Tk test 用 gate worker 驗證 stage／elapsed 更新；最終 Y05 執行記錄 227 次主執行緒 heartbeat、最長相鄰 gap 1.797 秒、完整結果建立、零 callback errors；實際截圖亦顯示 elapsed 與動畫變化。這是 responsiveness smoke，不是性能 benchmark。 |
| 一個完整辨識工作 | 重複啟動保留原 run/start；disabled controls、優先 bindtag、WM close guard 與主要 command defensive guard；worker 不接觸 Tk。 |
| 成功／失敗收尾 | 測試 known/unexpected errors、thread start failure、forced destroy、舊 progress／terminal；error messagebox 前動畫／running 已結束，所有 view refresh／messagebox 由主執行緒執行。 |
| 結果與保存不變 | 小型 DXF 比較完整 result／review items／mutation／revision／serialized state；observer failure 不改結果。官方 Y1A 的背景與同步完整比對另列於最終測試紀錄。 |

## 驗證命令

- `.venv/Scripts/python.exe -m unittest tests.test_dxf_recognition_progress tests.test_dxf_recognition_progress_gui tests.test_dxf_module_boundaries tests.test_dxf_review_settings`：42 tests，全部通過（正式 Y1A integration test 加入前的這一輪）。
- `.venv/Scripts/python.exe -m unittest tests.test_dxf_review_workflow tests.test_member_design_preview_gui tests.test_dxf_review_settings`：76 tests，73 通過、2 skipped、1 既有失敗；沒有新增 GUI／worker regression。先前由同步改背景造成的 Resume test 等待差異，已改用 Tk event-loop wait helper，未降低 assertions。
- 修改前 Dialog 快照重現上述單一範本預選測試：1 test，同一初始化失敗。命令使用 `importlib.util.spec_from_file_location` 將快照載為 `dxf_import.dialog`，未覆寫產品 source。
- `.venv/Scripts/python.exe tmp/dxf_progress_smoke.py`：官方 Y05 第三層實際可見 Tk window，自動化事件記錄於 `tmp/dxf_progress_smoke_result.json`；計時約 130.125 秒（同時存在其他回歸負載，不作效能比較）。結果 Waler 10、Strut 21、Brace 0、Column 72、Beam 62、CornerBrace 76；`running=false`、動畫已隱藏、callback errors 為空，最後先呈現 `10/10` 再回到原工程檢核狀態。工程檢核的 39 項 blocking 提醒沿既有規則顯示，辨識成功不代表可直接完成工程匯入。

## 最終檢查

- 官方 Y1A 單獨比對重跑：1 test，45.234 秒，通過；背景與同步的完整 `world_result`、Review items、revision、serialized state 相等，Dialog state 不新增 progress／elapsed／run identity／worker 欄位。測試兩側使用相同的全部圖層分類（包含 `ignore`）。
- Application／confirmation／recovery 與進度共 91 tests 的初輪：90 通過，新增的官方 fixture test 因兩側測試輸入一份 sparse、一份完整分類而失敗；修正測試輸入後，以上單獨重跑通過。沒有調整產品分類或降低 assertions。
- `openspec validate add-dxf-recognition-progress-feedback --strict`：通過；本次 tracked 檔案的定向 `git diff --check -- <affected paths>` 無 whitespace error。全 worktree 檢查的既有 DXF／暫存路徑限制另列於上節。
- 最終命令 `.venv/Scripts/python.exe -m unittest tests.test_dxf_recognition_progress tests.test_dxf_recognition_progress_gui tests.test_dxf_review_application tests.test_dxf_review_confirmation tests.test_dxf_review_recovery tests.test_dxf_module_boundaries`：104 tests，73.145 秒，全部通過。此命令包含官方 Y1A 完整比對、新 GUI lifecycle、application、confirmation、recovery 與 DXF module boundary；不包含上節已單獨列出的既有範本預選失敗。
- 上輪停止時 tasks 為 13/16；以下續驗證解除剩餘差異，歷次失敗紀錄保留，不將先前 failure 改寫成成功。

## Y05 實際視窗驗收（2026-12-05）

以 `tmp/dxf_progress_smoke.py` 開啟正式 `Y05第三層支撐平面圖.dxf`、使用 v2 workflow，未替換辨識函式。Computer Use 重新選取唯一視窗後，直接檢視下列畫面：

- `5/10 辨識角撐｜圖層：角撐｜已耗時 00:18`：footer 文字完整、活動提示可見、上方設定與下方操作呈停用狀態；沒有百分比或 ETA。
- `7/10 辨識托梁｜已耗時 00:49` 與同階段 `01:27`：已耗時增加、綠色動畫區位置改變，畫面持續重繪，並未發布部分檢核清單。
- 完成後實際畫面：構件檢核樹已建立，設定及暫停操作恢復，進度動畫消失，狀態回到既有工程檢核提醒（39 errors／40 warnings）；完成匯入依既有 blocking 規則維持停用。

同次事件紀錄補足快速階段與精確終端順序：角撐階段從 `00:03` 更新至 `00:43`，托梁從 `00:44` 至 `01:51`，`10/10 建立檢核畫面` 於 `02:07`、之後才顯示穩定檢核狀態。Stage 10 依事件紀錄與 GUI 測試確認，未宣稱人工擷取到該瞬間。總耗時 130.172 秒，227 次 heartbeat、max gap 1.797 秒；Waler 10／Strut 21／Brace 0／Column 72／Beam 62／CornerBrace 76；`running=false`、`animation_hidden=true`、零 callback errors。原始記錄為 `tmp/dxf_progress_smoke_result.json`。

## 最終驗證摘要

| 維度 | 結論 |
| --- | --- |
| Completeness | 16/16 tasks；5/5 Requirements 已有實作；13/13 Scenarios 有測試或正式視窗證據。 |
| Correctness | 固定十階段、UI 持續更新、單一工作守衛、成功／錯誤清理、結果與保存等價全部對照通過。 |
| Coherence | 符合六項 Design decisions；queue／Tk 留在 Dialog，workflow transaction 與核心辨識順序不變；未改 Domain、Solver 或 persistence contract。 |

續驗證命令與結果：

- 單一範本預選測試：1 test，2.683 秒，通過；只修正不再適用的檔名 fixture，未降低 assertion。
- `.venv/Scripts/python.exe -m unittest tests.test_dxf_recognition_progress tests.test_dxf_review_workflow tests.test_member_design_preview_gui tests.test_dxf_review_settings`：84 tests，190.048 秒，82 通過、2 skipped、零 failures／errors。兩個 skipped 為缺少 legacy Y29 fixture 的 exclusion／restore／resume 測試；其餘同類行為另有 focused regression，並未將 skip 列為通過。
- 前述 104-test lifecycle／application／confirmation／recovery／boundary 命令通過；續驗證只修正既有測試 fixture 名稱，未再更動產品程式。
- Spec 對照：階段順序／多圖層／空角色由 `tests/test_dxf_recognition_progress.py:41`、`:101`、`:109` 覆蓋；重試由 `:69`、`:124` 覆蓋；無百分比與慢階段回饋由實際視窗及 `tests/test_dxf_recognition_progress_gui.py:55` 覆蓋；單一工作、關閉、無部分結果、成功由同一 GUI test 覆蓋；失敗／晚到由 `:114`、`:141`、`:149` 覆蓋；結果／保存等價由核心 `:41`、`:90` 及官方 GUI fixture `:170` 覆蓋。
- 修改前 source 快照逐項 diff：importer／workflow 僅加 optional observer 與既有重試的進度 high-water mark；沒有搬動辨識呼叫、工程判定或 adoption boundary。Dialog 僅增加本次 UI lifecycle。既有其他 worktree 修改全部保留。

CRITICAL：0。WARNING：0。SUGGESTION：0。保留限制已明列且不影響本 change 的驗收範圍。所有本 change 檢查通過，可準備封存；尚未執行 archive 或 commit。
