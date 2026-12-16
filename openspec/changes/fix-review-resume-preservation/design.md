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

### D1：檢查碼改用「存檔正規化內容」計算，並在提交後重新記錄

- 抽出一個小函式，產生「會寫入存檔的不依賴高程來源清單」，內容沿用 `serialize_review_state` 目前的規則：`saved | formal | protected − aliases`。`serialize_review_state` 改呼叫此函式，輸出不變。
- 檢查碼中的不依賴高程來源元件：
  - 暫停端：用上述函式算出的集合。
  - 重開端驗證暫存成果時：用存檔讀回的 `_saved_elevation_independent_subjects`。存檔就是上述集合，所以兩端相同。
  - 由於 aliases 與 protected 的計算需要目前成果，重開端驗證時直接比較存檔值即可，不在驗證前重算 protection。
- 高程元件：一律使用 `MemberElevations.to_data()` 的正規化結果。暫停端使用提交後（已整理）的 `member_elevations`；重開端使用存檔讀回的值。
- 記錄時機：暫存階段仍照舊計算（保留 `test_current_context_policy_guard_can_reuse_the_same_result` 的既有語意），並在辨識或重新驗證提交、`_rebuild_derived_state` 完成後，以提交後的狀態重新記錄到 `world_result`。只在 `world_result` 原本已有檢查碼時才重記，不替沒有檢查碼的成果補上。
- 替代方案：
  - 不比對這兩個元件：會放寬保護，不採用。
  - 存檔時把檢查碼寫進存檔：改變存檔格式，不採用。
- 驗收：
  - 辨識後立即序列化並重開，成果被沿用（3B 兩個 GUI 測試）。
  - 修改高程、排除來源、人工修改或設計設定後，舊成果被捨棄（新增反向測試）。
  - `test_old_policy_guard_is_rejected...` 與既有檢查碼測試全部通過。

### D2：人工工程線重播前，存檔來源代碼必須全部存在

- 在 `resolve_source_repair_occupancy` 或重播入口檢查：目標代碼集合必須是目前來源事實的子集合。來源事實包括目前的 `source_geometry`，以及正式構件與來源清冊中完全相同來源的 handles。
- 有代碼不存在時視為衝突（reject）。重播因此列為 needs_review，不建立構件。
- 互動式修補（使用者在審查中直接指定）走同一個 occupancy，也會擋下不存在的代碼。這和既有「exact source」規則一致。
- 驗收：新欄位加上 `FFFF` 時不建立圍令，並列為 needs_review；只用存在的 handle 時照常重播。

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

- D1 重記檢查碼：若某條提交路徑的 `world_result` 其實不是在提交後狀態下的辨識結果，重記會讓不該沿用的成果被沿用。
  - 緩解：只在辨識或重新驗證提交路徑重記。
  - 驗證：新增測試，比較「沿用暫存成果」與「同一存檔重新辨識」的正式構件、連接與問題清單，兩者必須相同（Y1A、Y05 第三層）。
- D2 可能讓原本靠「多餘代碼」也能通過的舊存檔重開時變成待確認。這是規格要求的行為；全套測試與範例圖快照可以確認沒有正式範例受影響。
- D3 若有路徑在 `cad_manual` 時沒有設定選取點，會退回構件端點，與 d460ce38 之前相同。

## Migration Plan

不需要。存檔格式不變。

## Open Questions

（無）
