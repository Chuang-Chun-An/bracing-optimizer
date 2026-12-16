# 設計：重開審查時保留暫存成果與人工工程線

## 閱讀導航

- **P0 現在必讀（2 項）**：D1（檢查碼）、D3（CAD 端點）。
- **P1 實作前閱讀**：D2（來源代碼）、D4（loose-line 測試輸入）、「風險」。
- **P2 需要時再讀**：證據 `tmp/review-resume-preservation_20261216/findings.md` A、B、D 與 `probe_guard.py`、`probe_loose.py`、`probe_line*.py`、`probe_split*.py`。

## Context

- 檢查碼：`DXFReviewWorkflow._corner_brace_cache_guard`（`dxf_import/review_workflow.py` 約 692–725 行），對一組內容取 sha256。
  - 在辨識暫存階段（約 1594 行）以 `_state=state` 計算。當時 `member_elevations` 還沒有整理，`_saved_elevation_independent_subjects` 也還沒在 `_rebuild_derived_state`（約 1022–1031 行）加入正式來源。
  - 重開時 `_valid_initial_world_result`（約 622–631 行）以重開端的內容重算，不同就捨棄成果。
  - 重開端的 `_saved_elevation_independent_subjects` 來自存檔。`serialize_review_state`（約 3815–3832 行）寫入的是 `saved | formal | protected（扣除 aliases）`，所以和暫停端記憶體中的集合不同。
  - 探針實測差在 `elevations` 與 `elev_independent` 兩個元件。
- 人工工程線重播：`replay_manual_overrides` 在 `source_engineering_line_adopted is True` 時呼叫 `build_source_engineering_line_target` → `resolve_source_repair_occupancy`。occupancy 只檢查佔用衝突，不檢查目標代碼是否都存在；`source_geometry` 只用來記錄 supporting 證據。
- CAD 擷取：`capture_member_manual_override`（`dxf_import/source_exclusion.py` 約 656–680 行）在 `cad_manual` 時優先用 `selected_line`。
  - Review 的套用路徑（`add_cad_candidate_points` + `apply_candidate_point_selection`）只新增 `cad_manual_start`／`cad_manual_end` 候選點，沒有新增候選線，`selected_candidate_id` 仍是原線。
  - 只有相容 API `set_cad_engineering_line` 會加入 `cad_manual_line` 候選線。

## Goals / Non-Goals

- Goals：相同條件重開時沿用暫存成果；不存在的來源代碼不得重播；CAD 人工端點正確保存。
- Non-Goals：
  - 不放寬檢查碼的保護：任一條件改變仍須捨棄成果。
  - 不處理 findings C、E。
  - 不改存檔格式。

## Decisions

### D1：暫停端以「重開端會讀到的存檔內容」重新記錄檢查碼

- 分析：重開端驗證暫存成果時，檢查碼的內容幾乎都來自存檔：
  - 高程：存檔 `center_elevations` 正規化後的值；
  - 不依賴高程來源清單：存檔的 `elevation_independent_subjects`；
  - 存檔的 `manual_overrides` 與 `excluded_sources` 原始 row。

  暫停端卻用記憶體中尚未整理、或尚未加上存檔補充內容的值，所以兩端不對稱。
- 決策：`serialize_review_state` 產生存檔內容之後，若 `world_result` 已帶檢查碼，就用「剛產生的存檔內容」重新計算並記錄檢查碼。計算方式與重開端完全相同：同一個函式，傳入存檔內容視圖。
  - 重開端驗證（`_valid_initial_world_result`）的計算方式不變。
  - 暫存階段的計算方式也不變，保留 `test_current_context_policy_guard_can_reuse_the_same_result` 的語意。
- 為什麼在序列化時重記：暫停一定經過序列化（`dialog._pause` → `_build_review_state`），而且序列化時的狀態就是重開端會讀到的狀態。不必找出所有提交路徑，也不會漏掉高程修改等後續變更。`serialize_review_state` 本來就會更新 `review_confirmations`，在這裡更新私有快取碼符合現有慣例。
- 以原地更新私有 compare=False 欄位記錄，不換掉 `world_result` 物件（序列化不得改變 live 物件身分）。
- 設計設定組成項目由 `asdict(design.settings)` 改為 `design.to_data()`，納入 v1 `assignments`（審查 1 發現 2：原本只改指派時摘要不變）。除此之外，不新增或移除檢查碼的組成項目。暫停後存檔內容任何一項改變，重開端算出的值都會不同，暫存成果仍會被捨棄。
- 替代方案：
  - 移除不一致的組成項目：會放寬保護，不採用。
  - 把檢查碼寫進存檔：改變存檔格式，不採用。
- 驗收：
  - 辨識後序列化、重開，暫存成果被沿用（3B 兩個 GUI 測試）。
  - 序列化後再修改存檔中的高程、人工修改或排除來源，暫存成果被捨棄（新增反向測試）。
  - 沿用的成果與同一存檔重新辨識的結果相同（新增等價測試）。
  - 既有檢查碼測試全部通過。

#補充（全套驗證後）：就地更新的檢查碼欄位以 `NOT_OPERATION_EVIDENCE` metadata 標記，雙圍令操作證據簽章（`waler_pair_permission_context._frozen`）略過它。檢查碼是衍生快取，不是審查狀態；否則設定視窗開啟期間存檔，會讓設定基準誤判為已變更。

## D2：人工工程線重播前，存檔來源代碼必須全部存在

- 在 `replay_manual_overrides` 重播存檔的採用決策（`source_engineering_line_adopted is True`）時檢查：存檔的來源代碼必須全部出現在目前的來源事實中，否則列為 needs_review，不建立構件。沒有任何來源事實時同樣列為 needs_review（fail-closed，審查 1 發現 3）。來源事實包括：
  - `source_geometry`；
  - `entity_debug` 的圖元代碼；
  - 正式構件的 handles；
  - 來源清冊的 handles。
- 不放在共用的 `resolve_source_repair_occupancy`。該函式的既有契約與測試（`test_zero_owner_creates_without_geometry_catalogue_or_elevation`、`test_catalogue_and_geometry_are_supporting_not_occupancy`）明定佔用判斷不依賴圖面幾何或清冊。互動式修補的來源一定取自目前辨識結果，不會含不存在的代碼。
- 驗收：存檔 row 的來源多一個 `FFFF` 時不建立圍令，並列為 needs_review；只用存在的 handle 時照常重播。驗收由 D4 修改後的 loose-line 測試涵蓋。

### D3：CAD 人工端點取法

`geometry_selection_source == "cad_manual"` 時依序：
1. 選取的候選線確實是 CAD 人工線（id 為 `cad_manual_line`，或來源為 `cad_temp`）：用該線。
2. `selected_start_point_id`／`selected_end_point_id` 兩點都存在：用這兩點。兩點是使用者指定的位置，不受斜撐延伸影響。
3. 都沒有時，退回 `member.world_start/end`，與 d460ce38 之前相同。

- 不再無條件採用「仍指向原線」的 `selected_line`。
- 驗收：
  - split lifecycle、block line suppression（人工工程線）兩個測試通過；
  - 斜撐延伸的既有測試不退化；
  - 新增「延伸後存的是使用者端點」的測試，若既有測試已涵蓋則引用既有測試。

### D4：loose-line 測試改經讀檔程式建立人工修改

- 舊欄位只存在於舊存檔。讀檔（`source_exclusion` 的 row 解析）已依主規格轉成新欄位；目前沒有任何程式路徑會在記憶體中產生「只有舊欄位」的物件。
- 測試改為以存檔 row（`{"role": "waler", ..., "waler_engineering_line_formalized": true}`）經解析產生 override。`FFFF` 與 ordinary 兩個變體也以 row 建立；ordinary 使用 `false`。
- 三組 assertion 不變。依 AGENTS §7.2，修改既有測試需經跨模型審查。

## Risks / Trade-offs

- D1 重記檢查碼：若記憶體中的 `world_result` 與「依存檔內容重新辨識」的結果不同（例如存檔遺漏某項影響辨識的設定），重記會讓這份成果在重開時被沿用。
  - 驗證：新增等價測試，比較「沿用暫存成果」與「同一存檔重新辨識」的正式構件、連接與問題清單，兩者必須相同。
- D2 可能讓原本靠「多餘代碼」也能通過的舊存檔重開時變成待確認。這是規格要求的行為；全套測試與範例圖快照可以確認沒有正式範例受影響。
- D3 若有路徑在 `cad_manual` 時沒有設定選取點，會退回構件端點，與 d460ce38 之前相同。

## Migration Plan

不需要。存檔格式不變。

## Open Questions

（無）
