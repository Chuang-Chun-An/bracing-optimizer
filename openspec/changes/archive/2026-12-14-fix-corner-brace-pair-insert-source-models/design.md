# 設計：角撐成對圖塊的來源檢查

## 閱讀導航

- **P0 現在必讀**：「判定規則」與「為什麼只改來源檢查」。
- **P1 實作前閱讀**：「修改位置」「驗證方式」。
- **P2 需要時再讀**：「調查紀錄」（每一步的程式行號與實測值）。
- **可先跳過**：「不採用的做法」，除非想知道為什麼不改辨識流程。

## Context

辨識完成後，`DXFImporter._validate_one_model_per_source`（`dxf_import/importer.py` 約 2440 行）會檢查每個 CAD handle 產生幾個模型。角撐有兩條放行路徑：
1. 統一核心的 `_CornerBraceRecognitionOperation.independent_source_models`（`dxf_import/corner_brace_activation.py:890`）。
2. 舊的辨識方式標籤白名單。新核心產生的標籤都是 `corner_brace_visible_body_length`，不在白名單內，所以實際上只靠第 1 條。

在 canonical 非模板路徑，第 1 條要求 `route.unit_plan.proved` 且 `route.body_ranking.usable`（約 930–935 行），兩種成對圖塊都卡在這裡。

## 調查紀錄

| 案例 | 幾何塊數 | 單位證明 | 排名 | 卡住原因 |
|---|---|---|---|---|
| y29 `JIB40-2`（35 個，例 `16A269`） | 6 | 證明成功、2 單位 | 不可用：`unassigned_body_hypothesis` | 中央 4 條線（GEOMETRY 13–16）配出 4 個 Body，全部 `admitted=False`，未歸任何單位 |
| 測試人工圖塊 | 1（8 條線全連） | `single_body_unit_not_proved` | 不可用：`source_units_unproved` 等 | 兩支邊線交叉，`_independent_source_units` 要求至少 2 個幾何塊 |

兩案的候選都是 2 支、`corner_brace_body_resolution == "unique"`，各自對應到 1 個目前登錄的本體，位置與長度正確。

舊版 `ef20a1af`：y29 只有 1 支角撐、40 個 `CORNER_BRACE_BODY_UNRESOLVED`，沒有此錯誤。Y1A、Y05 第一層、Y05 第三層目前 0 個此錯誤。

## Goals / Non-Goals

**Goals**
- 兩種成對圖塊不報 `MULTIPLE_MODELS_FROM_ONE_SOURCE`。
- 真正的重複、未解的 admitted 第三支、共用來源線、Ownership 阻擋仍阻擋。

**Non-Goals**
- 不改候選、本體選擇、排名、Ownership、正式化與其他訊息。
- 不改 `unit_plan`／`body_ranking` 的意義，也不讓排名在有未歸屬本體時變成可用；排名同時影響辨識路徑，改它會動到其他圖檔。
- 不刪舊標籤白名單。

## 判定規則

在 `independent_source_models` 的 canonical 非模板分支：
1. 先走原本的已證明單位路徑。成立就照舊回傳；判定結果不變。
2. 若 `unit_plan` 未證明或 `body_ranking` 不可用，改走「完整來源共同處理」路徑，下列條件全部成立才回 `True`：
   - 前段既有檢查都已通過：route 屬於本次操作、證據有效、來源 handle 屬於該 root。
   - `route.ownership_blocked` 為假；若有 `block_source`，必須仍是目前版本。
   - 失敗原因只能是「單位證明不足」類：`body_ranking.reasons` 非空，且它與 `unit_plan.reasons` 都只含 `single_body_unit_not_proved`、`source_units_unproved`、`unassigned_body_hypothesis`。
     - 來源範圍或證明不符（例如 `original_scope_proof_mismatch`）及其他理由照舊失敗。
     - 這是實作時發現的收窄：既有測試 `test_current_scope_owner_units_and_ownership_cannot_be_bypassed` 以任意理由使單位不可用，仍須失敗。
   - `route.body_ranking` 存在，其 `scores` 涵蓋完整 geometry 的每個本體，並以 `admitted` 標示是否通過准入。
   - 每個候選的 handles 等於 root 的完整來源 handle、resolution 為 `unique`，並以既有的逐欄比對方式（`replace(body, signature=actual.signature) == actual`）在 admitted 本體中恰好對到 1 個。
   - 對到的本體集合**等於**全部 admitted 本體集合，且彼此不同：沒有多出來的 admitted 本體，也沒有兩候選對同一本體。
   - 各對到本體的原來源線（`_body_source_ids`）兩兩不重疊。
3. 未 admitted 的本體不參與比對（使用者決定 1），它們的資料不被修改。
4. admitted 的跨單位組合（一支角撐的邊線配另一支的邊線，例如 Y1A 的 4 個）在單位已證明時由既有路徑處理為 cross-unit；單位未證明時它們沒有候選對應，依第 2 步照舊阻擋。

模板／prototype 分支不變。

## 為什麼只改來源檢查

- 兩案中角撐都已正確辨識；錯誤只來自最後這道檢查，修這裡影響範圍最小。
- 共同處理路徑本來就是規格 G3 的「在完整來源上共同處理相關 active Bodies」。它的結果已經過完整來源的 Ownership 檢查，可以信任。
- 規格 G1 要求「不得將證明不足傳回一般路徑新增 blocker」，目前的重大錯誤正是這種情況。

## 不採用的做法

- **讓排名在未歸屬本體都未 admitted 時可用**：會改變辨識路徑（排名可用時會依單位選勝者），可能動到 Y1A／Y05 的結果，超出本案範圍。
- **把 `corner_brace_visible_body_length` 加進舊標籤白名單**：違反規格「不得按 recognition_method 全面豁免」。
- **在接觸區塊內拆單位**：需要新的幾何證明，且會影響模板資格；本案只需要來源檢查的判定。

## 修改位置

- `dxf_import/corner_brace_activation.py`：`independent_source_models` 加入第 2 步的分支。可抽成同檔案內的小型私有函式，例如 `_jointly_processed_distinct_models`。
- 由 `dxf_import/corner_brace_body_selection.py` 匯入 `_body_source_ids`（同一子系統內既有私有函式，已被同層模組使用）。
- 不動 `importer.py`。

## 驗證方式

- 新單元測試：
  - y29 `JIB40-2` 一例不報此錯誤。
  - 互相碰到的成對圖塊不報此錯誤。
  - 反例仍報錯：兩候選對同一本體、偽造本體、外來 handle（既有測試）；多一個未對應的 admitted 本體；兩本體共用來源線。
- `test_dxf_input.test_corner_brace_pair_uses_original_axis_member_intersections`：只把標籤預期值改為 `corner_brace_visible_body_length`（使用者已同意），其餘檢查不變，應通過。
- 四份範例圖前後比對：`corner_braces`、`corner_brace_body_evidence`、`corner_brace_relationship_assessments`、`corner_brace_connections`、`walers`、`struts`、`braces`、`messages` 逐欄相等。唯一允許的差異是 y29 少 35 個 `MULTIPLE_MODELS_FROM_ONE_SOURCE`。
- 角撐相關測試模組，再跑全套平行測試，對照 `docs/KNOWN_FAILING_TESTS.md`。

## Risks / Trade-offs

- **風險：「互相碰到」可能掩蓋真正的跨組依賴。**
  - 緩解：要求共同處理後 admitted 本體與候選一一對應、來源線不重疊、沒有 Ownership 阻擋，任一不符都照舊阻擋。
- **風險：未 admitted 的可能本體，其實是畫得不完整的第三支角撐。**
  - 這是使用者接受的判定，依據是它沒通過角撐基本條件。
  - 它原有的准入停止訊息與 trace 保留，使用者仍看得到。
