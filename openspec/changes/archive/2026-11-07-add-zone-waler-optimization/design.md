# 圍令分區求解的實作設計

## 閱讀導航

- **P0 現在必讀（3 項）**：D1「單一分區來源與模式分流」、D2「完整 Project 的 scoped 輸入」、D4「固定範圍與原子採用」。可先跳過歷史顯示與保存欄位。
- **P1 實作前閱讀**：UI／use case 讀 D3；結果／persistence 讀 D5；所有人先確認 D6 的依賴順序。任務入口見 [tasks.md](tasks.md)。
- **P2 需要時再讀**：依賴案 design D1、D4 及本頁「風險」「交付與回復」。DXF 辨識、托梁設定 UI、GA 及評分實作可先跳過。

## 方案摘要

新增一個小型 Application 範圍解析邊界，把正式分區解析成可追蹤的本次參與集合，交給現有多支圍令 use case。分區只決定搜尋對象；完整 Project 繼續供工程 gate、連接與禁接點使用。

```text
Project settings v2 --> resolve one zone --> owned / eligible Waler IDs
                                                   |
complete Project --> basic gate --> scoped readiness + Waler inputs
                                                   |
                                     existing Global candidate + DP
                                                   |
current Project + frozen scope --> guard --> stage one batch --> commit
                                                   |
                                     existing result validation
```

`scope` 是本次操作的範圍快照；不是新分區清冊。`Global` 是既有候選組合器，輸入可以是一區。舊模式不解析圍令分區，仍使用全案範圍。

## 決策對照

| Decision | 規格 Requirement | 任務組 |
|---|---|---|
| D1 模式／歸屬 | [分區規格](specs/zone-waler-optimization/spec.md)「批次入口必須依設定模式分流」「求解範圍必須由圍令自身歸屬決定」 | 1、4 |
| D2 工程 context／準備 | [分區規格](specs/zone-waler-optimization/spec.md)「本區輸入必須保留完整工程關係」；[準備檢查](specs/main-project-validation/spec.md) | 2 |
| D3 引擎／UI | [分區規格](specs/zone-waler-optimization/spec.md)「分區求解只改變組合範圍」；[採用規格](specs/global-waler-result-adoption/spec.md)「Dialog 須顯示已採用摘要且關閉不撤銷」 | 3、4 |
| D4 範圍 guard／提交 | [分區規格](specs/zone-waler-optimization/spec.md)「採用前必須確認本次範圍仍相同」；[採用規格](specs/global-waler-result-adoption/spec.md)「合法全域結果須立即自動採用」 | 3、5 |
| D5 來源／保存 | [分區規格](specs/zone-waler-optimization/spec.md)「計算來源必須區分分區與全案」 | 5、6 |
| D6 依賴／驗證 | proposal「Impact」「重新評估條件」及全部 scopes scenarios | 1、7 |

## 現況與限制（Context）

產品動機見 [proposal.md](proposal.md)。本次已讀取目前實作與對應測試，確認：

- `main.py:_open_waler_global_solver()` 先 `build_all()`、排除 RC，再以 `GLOBAL_WALER` 檢查全案準備；Dialog、summary 及進度有「全部／全場」固定文案。
- `project_checks.ProjectCheckReport.blockers()` 對 `GLOBAL_WALER` 固定用全部 `waler_ids`；`ScopedReadinessIssue` 已有 member／operation 範圍，適合加局部操作，不必建另一套驗證。
- `WalerInputBuilder._build_prepared()` 已接受 `target_ids`，但 public boundary 只有 `build_all()`。其後仍遍歷完整 Domain Struts／Braces 並重用禁接點 helper，能保留區外有效關係；不能把 private helper 當不經 gate 的 UI 入口。
- `OptimizeWalerGlobalRequest` 已接收明確 `waler_inputs` tuple 與比例，因此搜尋不必知道 Project 設計分區。各支 Global retention 與 DP 已由 `test_optimize_waler_global.py`、`test_waler_global.py` 覆蓋。
- `ProjectResultModel.stage_waler_global_result()` 驗證 selected IDs 唯一，但未核對它們等於呼叫時預期的完整集合。它已從結果複本 staging、以 `global-waler` 新增一個歷史批次、保留其他成果。
- `CalculationBatch.provenance` 是 JSON object，既有 `global_selection` 驗證 participant IDs 與 waler facts 一致；可加選用的批次來源說明，無須新增 batch source enum 或升結果版本。`result_history_panel.py` 目前用固定 `SOURCE_LABELS`。
- 統一分區 v2 目前為提案，尚不能宣稱本程式已具有圍令 assignments。依賴案提供 resolver 及 typed identity；本案不重新實作它。

## 設計目標與邊界（Goals / Non-Goals）

目標是讓 UI 選區、readiness、builder、worker 及採用 guard 使用同一份解析範圍，避免「只改按鈕」後仍全案檢查／採用。非目標是重寫 Solver／歷史系統、增加 Domain row 欄位，或建立第二套分區判斷。

## 決策（Decisions）

### D1. 單一分區來源與模式分流

由 Application 的小型範圍服務（例如 `waler_solve_scope.py`）解析已驗證 Project 設定。v2 只接受正式 zone ID，透過依賴案 resolver 取得 `role=waler` 歸屬。型式、材料／RC 判定必須用共同有效值；未知型式保留成 readiness 問題。`mode=design-zone` 使用區 ID 作執行期 identity，區名僅顯示；`mode=project` 專供原舊模式全案入口。無清冊／v1 的已知舊模式與錯誤／未知版本分開。

不可變 scope 記錄 mode、選區 ID／顯示名、依原 Project 順序的 owned IDs、已確認 eligible／RC 分類與必要設定狀態。完整工程 input baseline 直接用 request 的 `waler_inputs`，不再維護第二份可變輸入。共同解析服務供選單預覽及正式建立 request 使用，正式建立時重新解析，不能信任畫面上較早的 counts。

新模式按鈕由現行設定模式投影；明確完成 v2 轉換後即切換入口，取消轉換不切換。單選列出正式區名與 counts／未完成狀態，不自動挑區開 worker；無區提示設定。選了零圍令／全 RC，提示後回到選擇，不建立 executable snapshot。

**替代方案**：從 `FromWaler`／`ToWaler` 或支撐 Zoning 推分區，會使跨區共用圍令有多個 owner；每支 Waler 加新 Zoning 欄則與 v2 assignments 漂移。兩者拒絕。

### D2. 完整 Project 的 scoped 輸入與共同 readiness

在 `CalculationOperation` 增加 `WALER_ZONE`，加入既有 Waler operations family。`ProjectCheckReport` 以選定正式區的 eligible IDs 計算此操作的 blockers；舊 `GLOBAL_WALER` 仍全案、Single 不變。缺型式尚不能確認 RC 者也須列入本區設定準備檢查。所有材料／型式問題用結構化 members／operation 標籤，不以文字過濾。

擴充 `WalerInputBuilder` public scoped boundary（例如 `build_zone(project_data, zone_id)`），依序使用共同 resolver、原全案基本 gate、本次 readiness，再呼叫已存在的 target filtering；不要直接對 reduced Project 呼叫 `build_all()`。內部完整 Domain／constraint sources 保留，只過濾建立哪支 Waler input，全部有效 Strut／Brace 關係照常參與投影。區外缺料長不應因 eager 全案建輸入先失敗；區外基本錯誤仍依原 gate 阻擋。

開始、cache 使用及採用前使用相同 scope-aware eligibility。沿用原 materials fallback、Qty=0、禁接點實數精度與高程／來源資格；不複製 300 mm 或材料合法性判斷到 UI。

**替代方案**：只在 `build_all()` 結果後過濾可能太晚，已經被區外 readiness 阻擋；先刪掉區外 rows 則遺失合法禁接點及全案工程錯誤。兩者拒絕。

### D3. 沿用多支引擎及可識別的視窗範圍

擴充現有 Application request/result envelope，帶 optional immutable scope；舊全案 caller 缺省仍為原 project 路徑。分區 caller 必須帶有效 scope，不能省略後繞過範圍比對。scope 僅屬 Application，不傳給 `algorithms/waler_global.py`。

同一 `OptimizeWalerGlobal` 對 scoped inputs 執行原 `GLOBAL_FINAL_POPULATION`、material-signature merge、Exact DP；保留原輸入順序在子集合的相對順序。counts／ratio 與 regret 自然只來自本次 inputs，沒有全案已選成果 baseline、額外庫存扣抵或跨區 cache。

擴充 `WalerGlobalSolverDialog` 的 scope 顯示資料，區名、數量、比例框、開始按鈕、進度、失敗及完成摘要全部從同一範圍說明產生；新模式使用「本區材料比例目標」「分區結果已採用」。避免只改 window title 而成功訊息仍寫全部。比例繼續使用現有預設 20／50／30 與輸入驗證，本案不保存每區比例設定。區在 Dialog 建立前選好，換區必須關閉後重新選；running close policy 不變。

單支圍令的 Top 5／採用／memory 全部保留；單區恰一支仍用 Global profile，不改 Single profile。原 Waler guard 及 registry `SolverKind.GLOBAL_WALER` 可共用，沒有新增執行緒或另一個 Solver 類別。

**替代方案**：複製 Global engine／Dialog 為另一套會讓候選、關閉／取消保護及文案漂移，無須為這個入口另開搜尋實作。

### D4. 固定範圍與原子採用

開始前固定 scope＋request input tuple＋比例；completion 前由 Application 以目前完整 Project 重新解析同一區。比對區仍存在、owned 集合／RC 分類／eligible 集合及有效工程／材料 inputs；比例及 policy 沿本次 request。此 guard 同時補上現有 staging 未核對「預期完整集合」的缺口，使用於開始、正式 staging 及提交前最後一次檢查。

回傳 `selected_candidates`、local records、global provenance participants 及預期 eligible IDs 必須一致，每支恰一案。scope 由 request 固定並由同一 use case 回傳，不能以 worker 輸出的 IDs 反過來定義期待集合。任何缺支／區外支／已改派／RC變動／輸入改變都拒絕整次。原 registry cancellation、CAD ACK、modal mutation barrier 不變，不新增 selective cancellation 或 live ID mapping；工程 effects 已使 operation stale 時無條件拒絕。純改名沿既有規則處理，scope 顯示名不同不作新的工程變動判斷。

通過後仍由 `stage_waler_global_result()` 的複本產出一個歷史批次，交既有 runtime outcome 原子提交。只選用本次 participants 新案；所有舊案、RC、其他區及 Support 保持。提交前失敗不更新成果、時間、dirty、cache；event 重送沿既有 idempotence，不重驗。commit 後 UI 失敗保留已採用結果並標 projection stale。自動統一結果驗證仍排程一次，它可改全案判定但不更動區外排列／選用。

**替代方案**：按輸出有幾支就採幾支會把不完整結果當整區成功；只靠原 snapshot registry 不能表達預期完整 participant set，因此保留 registry 再加 scope guard。

### D5. 批次來源與格式相容

沿用 batch `source=global-waler`、結果 format 1、selection provenance version 1 及依賴案交付的 Project schema；本案不升版。分區新批次在現有 provenance object 加選用欄位：

```text
waler_solve_scope:
  version: 1
  mode: design-zone
  zone_name_at_calculation: <non-empty string>
```

這是計算時顯示快照，刻意不保存另一份 assignment／live zone 引用或重複 participant IDs。實際 participants 唯一讀既有 `global_selection.participant_ids` 及 plan records；執行期 zone ID 留在 operation scope，不作未來解析歸屬的持久資料。改區名／刪區不改此歷史字串，無需為歷史標籤建立引用遷移或 cascading delete。

`CalculationBatch` 對存在的新標記驗證版本、mode 及非空字串；不合法者不能用缺省降級。舊批次缺省維持原行為，不補造區名、不猜範圍。Save／Open 原樣往返標記、rank 6 以上、pieces、選用與既有來源，禁止在讀檔時求解／重驗補來源。

`result_history_panel.py` 與相關摘要以單一 Application／presenter 來源投影顯示「分區圍令／計算時區名」，沒有標記則沿 `SOURCE_LABELS`。目前構件歸屬仍只從設定 resolver 顯示；人工 Editor、材料摘要、預覽及匯出仍用正式 selected plans，不重算第二套分區合法性。

**替代方案**：新設 batch source／結果版本或將 zone_id 寫入嚴格既有 `waler_facts` 會增加不必要格式變動；用當前 assignments 猜歷史區名在改派後會說錯來源，因此採選用快照欄。

### D6. 依賴順序及並行 change 的界線

1. 先由 `unify-design-zones-forms-and-elevations` 實作並驗證設定 v2／typed assignments／共同 resolver／舊模式識別。本案 tasks 首項檢查這些具體 contract，不在本案代做分區功能。
2. 再實作本案。依賴案 `main-project-validation` 的「全部圍令」在舊模式保留；新模式由本案 ADDED 條款明確收窄，不刪依賴案原本的全案基本 gate 或改 Support 規則。本案同步 specs 時保留依賴案已成立的其他條款。
3. `add-dxf-waler-splitting` 若先完成，只用其已交付正式 child IDs 與設定繼承；不得讀 Review 切割紀錄當求解分區。
4. `add-double-waler-shared-layout` 若先完成，使用其已成立不可拆選擇／採用契約。不可拆單元完全在本區時照原契約算；若跨區，停止本次本區操作並定位衝突，不偷加區外 partner、不強迫搬移、不解除配對。本案不修改該 change 規格或發明新共用工程規則。

若依賴案最終 format／API 不同，先更新本案 planning 的對接方式而非寫一份 v2 替代模型；外部行為仍為一次一區。沒有待產品選擇的 open questions。

## Architecture Alignment

沿用現有 Architecture，沒有新增跨層依賴：Presentation 只單選／顯示／啟動；Application 解 scope、檢查 eligibility、建立 inputs、管理快照及原子採用；Domain 提供依賴案已成立設定解析與原工程規則；Algorithms 接既有有限 Waler inputs，不讀 UI／Project／DXF；Infrastructure 僅往返既有 payload 中的批次來源。

單一真相依次為 Project settings v2 的 assignments、request 的有效 input tuple、ResultHistory 的 plans／selected／batches、統一目前 validation。Scope 是操作快照、zone name 是歷史字串，均不可反寫正式歸屬。既有手動編輯與材料／輸出旁路不新增工程判斷。實作需跑 Application／Presentation boundaries。

## 風險與取捨（Risks / Trade-offs）

- **區外準備問題被 eager builder 擴大** → public scoped boundary 先解析範圍，保留全案 basic gate，只對目標建材料輸入；測 B 缺料長、A 可算。
- **限制範圍時遺失區外禁接點** → 保留完整 Project 的 relation traversal，以同一 W1 在完整／scoped 的 forbidden points 精確相等作驗收。
- **只驗回傳自身一致卻漏整區成員** → expected eligible set 來自 request scope，不以 solution 自證完整。
- **「其他區不變」被誤解為禁止全案結果驗證** → 明確保留自動驗證，限制的是排列／選用／計算批次，不是當前 verdict。
- **依賴案與並行共用配置仍在變動** → 依 D6 有序交付；不在本案猜格式、擴區或鬆工程契約。
- **小區較難貼近比例目標** → 保留為軟性偏好及既有 objective，不新增比例硬門檻；庫存限制如實顯示。

## 交付與回復（Migration Plan）

本案無 migration。先交付依賴案，再接本區入口與範圍護欄；保留舊模式 fixture 回歸。已存在的批次沒有新 scope 標記仍可讀，新標記置於既有可往返 provenance object。若回退此功能，保留既有資料與已採用批次，不能以刪分區／刪歷史作回復；任何程式回退仍須使用支援依賴案 Project schema 的版本。

本次僅建立 planning artifacts。實作與測試完成後才更新 `docs/WORKFLOW.md` 的入口／採用範圍與 `docs/SOLVER.md` 的 Global input scope；Domain 規則與 Architecture 方向未變不需重寫。
