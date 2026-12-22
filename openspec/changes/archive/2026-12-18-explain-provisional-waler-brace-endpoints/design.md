# Design：斜撐碰到接觸面未確定圍令時的說明訊息

## 閱讀導航

- **現在必讀**：「方案摘要」、D1（說明的唯一判斷來源）、D2（何時補發未連接訊息）。
- **遇到特定模組再讀**：
  - D3：改加註文字（`candidate_points` 的加註函式）時讀；
  - D4：改套用前提醒（`validation.validate_candidate_point_pair`）時讀；
  - D5：改 `waler_contact_face.BraceTerminalVerdict` 或 `recognition._apply_terminal_resolutions` 時讀。
- **風險**：「Risks / Trade-offs」的端點數計法改變、設計分區分類。

名詞對應 proposal：
- 「接觸面未確定」＝ Waler `contact_face_state != "formal"`。
- 「加註」＝ 附在 `BRACE_NOT_CONNECTED`／`BRACE_ONE_END_NOT_CONNECTED` 句尾的括號說明。
- 「同一判斷」＝ `brace_reconnect_terminals.resolve_automatic_brace`，即上兩案統一的辨識端點規則。

## 方案摘要

```text
同一判斷 resolve_automatic_brace（同高程、不分高程各一次）
  └─ 端點阻擋原因 brace_endpoint_blockers（D1）
        每端：碰到哪支 Waler、是否高程不同、是否接觸面未確定
        ├─ 加註 brace_connection_note（D3）── 辨識後、正式重新連接後都用（有無高程資料皆執行）
        ├─ 未連接代碼的端點數 = 接到正式接觸面的端點數（D2）
        └─ 套用前提醒文字（D4）
辨識：BraceTerminalVerdict 記下哪幾端接觸面未確定（D5），補發 NOT／ONE_END
```

## 決策對照

| Decision | 影響的 spec Requirement | Tasks |
|---|---|---|
| D1 阻擋原因只由同一判斷產生 | brace-axis ADDED「斜撐只因端點碰到接觸面未確定…」；member-elevation ADDED「斜撐端點因高程或接觸面未確定…」 | 1.1 |
| D2 端點數只算正式接觸面 | brace-axis ADDED（代碼選擇、scenario「人工點選一端碰到…」「兩端都碰到…」） | 2.1、3.1 |
| D3 加註文字與執行位置 | member-elevation ADDED（scenario「高程不同且接觸面未確定時兩個原因都寫」）；brace-axis ADDED「辨識與重新連接一致」 | 1.2、2.2 |
| D4 套用前提醒依原因 | brace-axis MODIFIED「Review 與人工端點操作…」scenario「套用前提醒說明接觸面未確定」「…競爭」 | 4.1 |
| D5 辨識判定記下接觸面未確定的端 | brace-axis ADDED「辨識與重新連接一致」 | 3.1 |

## Context

- 現況與證據：`tmp/explain-provisional-waler-brace-endpoints_20261218/findings.md`。
- 正式重新連接 `candidate_points._reconnect_automatic_brace` 的端點數用 `len(result.endpoints)`，包含接觸面未確定的端，所以 Y05 B5 點 W9 時 count = 2 卻沒有可對應的訊息。
- 辨識 `recognition._apply_terminal_resolutions` 只把 NOT／ONE_END／SAME／FINALIZE_FAILED 對應成訊息，`WALER_CONTACT_FACE_UNRESOLVED` 被略過；而 verdict 的 `reason_codes` 是集合，無法得知幾端未確定。
- 加註 `annotate_brace_elevation_blocks` 只在有 `elevation_context` 時執行：`connect_components_to_walers` 以 `if elevation_context is not None` 包住；`revalidate_elevation_relations` 在 context 為 None 時提早返回。
- 上一案 `_automatic_elevation_blocked_endpoints` 已用「同高程一次、不分高程一次」的同一判斷找出因高程被擋的端，並排除接觸面未確定的 Waler。

## Goals / Non-Goals

- Goals：說明文字與代碼只由同一判斷推出；辨識與重新連接一致；有無高程資料都能說明接觸面原因。
- Non-Goals：不改哪支 Waler 是端點、不改連接結果與容差、不新增訊息代碼、不改圍令訊息、不改 Strut。

## Decisions

### D1：阻擋原因只由同一判斷產生

把 `_automatic_elevation_blocked_endpoints` 擴充成 `brace_endpoint_blockers(brace, walers, compatible, tolerances)`，回傳每個未正式接上的端點 `(name, waler, elevation_blocked, contact_unresolved)`：

- 同高程結果中該端唯一關係的 Waler 接觸面未確定 → `contact_unresolved=True`，`elevation_blocked=False`；
- 同高程無關係，但不分高程時唯一碰到一支被高程擋下的 Waler → `elevation_blocked=True`，`contact_unresolved` 依該 Waler 狀態。

`elevation_blocked_brace_endpoints` 保留，改為只回傳 `elevation_blocked and not contact_unresolved` 的端點，既有呼叫者語意不變。這樣說明只來自 `resolve_automatic_brace`，不建立第二套判斷。

替代方案：在各呼叫處各自檢查 `contact_face_state`。拒絕，因為會形成多份判斷，容易和正式結果不一致。

### D2：端點數只算接到正式接觸面的端點

`_reconnect_automatic_brace` 失敗分支的 `count` 改為「`result.endpoints` 中 Waler 接觸面為 formal 的端點數」。count < 2 時照既有規則發 NOT／ONE_END，文字不變；SAME_WALER、方向競爭、`blocked` 等既有跳過條件不變。兩端都是正式接觸面而交點失敗時，仍發 `WALER_CONTACT_FINALIZE_FAILED`。

替代方案：新增代碼 `BRACE_WALER_CONTACT_FACE_UNRESOLVED`。拒絕，因為 Review 分類、阻擋判斷、設計分區、高程試算都以既有兩個代碼為準，新代碼要改多處清單（使用者也選擇「照一般未連接方式報錯」）。

### D3：加註文字與執行位置

- `brace_elevation_note` 擴充為 `brace_connection_note`。依 D1 結果分組產生括號說明，各組以「；」連接：
  - 只高程不同：維持現有格式；
  - 只接觸面未確定：「{端點}碰到 {W}，但 {W} 接觸面未確定」；同組多端時寫「但接觸面未確定」；
  - 兩者皆是：「{端點}碰到 {W}，但高程不同：斜撐 …、圍令 …，且 {W} 接觸面未確定」。
- 移除舊加註用的 `_ELEVATION_NOTE_PATTERN` 擴大為能辨認新格式，重複驗證時仍能重建出同一結果。高程缺值的後綴（`MISSING_ELEVATION_SUFFIX`）順序不變。
- 執行位置不新增：
  - `connect_components_to_walers` 改為不論有無 `elevation_context` 都加註（沒有高程資料時視為全部相容，只會出現接觸面原因）；
  - `revalidate_elevation_relations` 在 context 為 None 的提早返回路徑，也對保留的辨識訊息加註。

### D4：套用前提醒依原因

`validation._brace_endpoints_connectable` 擴充為回傳每端的狀態：可接、接觸面未確定（附 Waler ID）、競爭（附 Waler ID 清單），或無關係。

- 可接：不提醒；
- 接觸面未確定、競爭：使用 spec 規定的文字；
- 無關係：沿用距離文字。

代碼仍為 `CANDIDATE_ENDPOINT_NOT_NEAR_WALER`，因為 `apply_candidate_point_selection` 的過濾清單與 Review 分類都依此代碼。

### D5：辨識判定記下接觸面未確定的端

`BraceTerminalVerdict` 新增執行期欄位 `contact_unresolved_terminals: tuple[str, ...]`（預設空值，不持久化），在 `build_brace_terminal_verdicts_from_contact_lines` 加入 `WALER_CONTACT_FACE_UNRESOLVED` 時記錄端點名。

`recognition._apply_terminal_resolutions` 遇到這個原因、且沒有 NOT／ONE_END／SAME 時，以 `2 - len(contact_unresolved_terminals)` 決定發 NOT 或 ONE_END，文字沿用辨識既有句型。加註由 D3 的辨識後加註步驟補上，與重新連接共用同一函式。

替代方案：辨識後再用 `resolve_automatic_brace` 補發訊息。拒絕，因為會讓辨識的未連接訊息有兩個產生來源。

## Architecture Alignment

- 沿用既有 Architecture，全部在 `dxf_import/` 子系統內：
  - recognition 核心 `waler_contact_face`、`recognition`；
  - 連接與加註 `candidate_points`、`brace_waler_connection`、`brace_reconnect_terminals`、`elevation_relations`；
  - 套用前驗證 `validation`。
- 依賴方向不變。`validation` 已延遲匯入 `brace_reconnect_terminals`。不涉及 Presentation、Application、Domain、Solver。
- Single source of truth：端點與原因只來自 `resolve_automatic_brace`（辨識端 D5 來自同一 terminal core 的 verdict）。加註可重建，不保存。
- 相容性：`BraceTerminalVerdict` 新欄位只在執行期使用、有預設值；訊息不持久化為新格式。Project schema、DXF、golden 不變。

## Risks / Trade-offs

- [端點數計法改變] 原本「一端接到接觸面未確定、另一端無關係」會報 ONE_END，改後為 NOT。→ 範例圖沒有這種情況（`probe_impact.out`）；以合成測試鎖定，並寫入 verification。
- [設計分區分類] 新增的斜撐錯誤若沒有高程試算結果，會走 `design_zones` 的舊判斷，可能被當成「改設定可修復」。現在同一支斜撐完全沒有錯誤，同樣是可指派，所以不會更糟。→ 以測試確認分區可指派狀態不變；若變了，依 proposal 暫停。
- [加註重建] 新舊格式並存時，重複驗證可能疊加加註。→ 擴大比對 pattern，並加 idempotent 測試。
- [能否匯入] 新錯誤與圍令既有錯誤同時存在，blocking 數會增加，但能否匯入不變。→ 範例圖快照比對 `can_import`。

## Migration Plan

無資料遷移。回復方式為 revert 本 change 的 commit。

## Open Questions

無。
