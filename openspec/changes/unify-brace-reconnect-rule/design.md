# Design：斜撐重新連接改用與辨識相同的端點規則

## 閱讀導航

- **現在必須理解**：D1（重新連接改走辨識的 terminal evidence）、D2（由正式圍令重建外框）。
- **遇到特定模組再讀**：D3（結果與訊息對應，改 `connect_components_to_walers` 時讀）；D4（加註與高程待補試算共用同一規則，改 `brace_waler_connection.py`、`elevation_connection_assessment.py` 時讀）。
- **風險**：「Risks / Trade-offs」的重建外框誤差與人工斜撐範圍。

## 方案摘要

```text
connect_components_to_walers（正式重新連接，沒有 committed pair）
  斜撐 selection_source ∈ {auto, unresolved}
    → D2 由正式 Waler 重建 WalerEnvelopeFacts（中心線 ± 寬度／2；雙圍令用實體面；不可重建者用正式線）
    → D1 build_member_terminal_evidence（同高程 eligible_relation、allow_axis_extension=True）
       → build_brace_terminal_verdicts_from_contact_lines（正式接觸線）
    → D3 verdict 轉成 from/to、端點與現行訊息代碼
  其他（人工端點）斜撐 → 現行 resolve_brace_waler_connection（不變）
```

名詞在本 change 的意思：
- **terminal evidence**：辨識時「構件端點接到哪支圍令」的判斷結果（`waler_contact_face.build_member_terminal_evidence`）。proposal 的「辨識的同一套判斷」。
- **外框（envelope）**：`WalerEnvelopeFacts` 的 `outer_faces`，即圍令兩個面。proposal 的「圍令外框」。
- **正式接觸線**：Waler 正式 `start`／`end`，即朝支撐側的接觸面；斜撐正式端點取在這條線上。
- **verdict**：`BraceTerminalVerdict`，整支斜撐兩端的原子結果（resolved／unresolved 與原因代碼）。

## 決策對照

| Decision | 影響的 spec Requirement | tasks |
|---|---|---|
| D1 重新連接改用辨識的 terminal evidence | `brace-axis-waler-extension`「正式重新連接必須使用與辨識相同的圍令外框端點規則」 | 1.x |
| D2 由正式圍令重建外框 | 同上（外框來源、不可重建時退回正式線） | 1.x |
| D3 結果與訊息對應 | 同上（代碼不變）；`member-elevation-connections`「辨識與重新連接一致」 | 2.x |
| D4 加註與試算共用規則 | `member-elevation-connections`「斜撐端點只因高程不能相接時必須說明高程原因」 | 3.x |

## Context

- 調查：`tmp/unify-brace-reconnect-rule_20261217/findings.md`、`probe_rules.py`／`probe_rules.out`。
- 辨識路徑：`recognition._resolve_waler_contact_geometry` → `build_member_terminal_evidence`（外框，`_direct_terminal_candidates` 量到 `distance_segments`＝外框兩面）→ `build_brace_terminal_verdicts`。
- 重新連接：`candidate_points.connect_components_to_walers` 斜撐分支 → `resolve_brace_waler_connection`（`_direct_resolution` 只量到 Waler 正式線；延伸僅限 `selection_source == "auto"` 等，連接失敗的 `unresolved` 斜撐目前不延伸）。
- 正式 Waler 保留 `line_candidates` 的 `recognized_axis`（中心線）、一條 `recognized_boundary`（接觸面）與 `source_width`；沒有保存兩個面。y29 W6：中心線 y≈312430、接觸面 312630、寬 400。
- 既有先例：`double_waler_contact_refresh.py`（約 98–125 行）由正式 Waler 與雙圍令 metadata 重建 `WalerEnvelopeFacts` 再呼叫 `build_member_terminal_evidence`；`design_zones._geometry_qualified_contact_faces` 也以正式資料重建外框做資格判斷。

## Goals / Non-Goals

**Goals**：自動來源斜撐的重新連接與辨識得到相同兩端圍令、相同整支結果與代碼；加註與試算使用同一規則。

**Non-Goals**：改辨識規則或容差；人工端點斜撐；支撐；保存格式。

## Decisions

### D1：重新連接改走辨識的 terminal evidence

`connect_components_to_walers` 斜撐分支在沒有 committed pair、且 `selection_source ∈ {"auto", "unresolved"}` 時：

1. 以 D2 的外框、`MemberGeometryFacts("brace", handles, (start, end), allow_axis_extension=True)` 與同高程 `eligible_relation`（與現行 `eligible_walers` 相同的 `elevation_context.compatible`）呼叫 `build_member_terminal_evidence`。
2. 以 Waler 正式線作為 `CanonicalWalerContactLine`，呼叫 `build_brace_terminal_verdicts_from_contact_lines` 取得 verdict 與 `formal_axis`。

理由：辨識正是這兩步；直接重用同一函式，比在 `resolve_brace_waler_connection` 另寫「量到外框」更不會形成第二套邏輯。`allow_axis_extension=True` 與辨識相同（辨識對所有自動斜撐都允許延伸），也消除 `unresolved` 斜撐重新連接時不能延伸的差異。

人工端點斜撐（`cad_manual`、`manual_candidate_points`）維持 `resolve_brace_waler_connection`，不在本案。

### D2：由正式圍令重建外框

新增一個小函式（放在 `waler_contact_face.py` 或 `double_waler_contact_refresh.py` 旁，實作時依既有 import 方向決定）：

- 雙圍令（`double_waler` metadata 存在且非人工修補）：沿用 `double_waler_contact_refresh` 的 `source_axis`／`outer_faces`。
- 一般圍令：`source_width_state == "unique"`、`source_width > 0`、恰有一條 `recognized_axis`、`engineering_line_authority == "automatic"` → 外框＝中心線向兩側平移寬度／2，`provisional_axis`＝中心線。
- 其他（例如 y29 W15 只有 provisional 線、人工修補圍令）：以正式線作為唯一 `distance_segments`（與 `design_zones` 不可重建時相同），寬度 0。

實作（`dxf_import/brace_reconnect_terminals.py`）：一般圍令的兩面取「正式接觸線」與「接觸線往中心線側平移寬度」，並先檢查接觸線確為中心線 ± 寬度／2 其中一面（容差 `FACE_CONSISTENCY_TOLERANCE_MM` = 1 mm）；不符（例如接觸線在辨識後被調整）即退回只量正式線。與「中心線 ± 寬度／2」在一致時等價。函式放在新模組，由 `candidate_points`、`brace_waler_connection`、`elevation_connection_assessment` 延遲 import。

規劃時以 probe 驗證（`probe_rules.py`）：五張範例圖逐支比對，只有 y29 B21 不同，且新結果等於辨識（0 m 終點接 W6；100 m 接 W13／W9）。

### D3：結果與訊息對應

- verdict resolved：`from_waler`／`to_waler` 依 `terminal_source_handles`／`terminal_subjects` 對回 Waler ID；`start`／`end`（含 world／local）取 `formal_axis`；端點名稱依 verdict 的 terminal 名稱（axis 以 `_ordered_line` 排序，實作時需把 start／end 對回原斜撐方向）。
- verdict unresolved：與現行 atomic 分支相同（清空 from/to 與候選點推薦、`selection_source` 非人工者設 `unresolved`）；`reason_codes` 中 `BRACE_NOT_CONNECTED`／`BRACE_ONE_END_NOT_CONNECTED`／`BRACE_SAME_WALER_CONNECTION` 沿用現行訊息文字（含 member id）。
- topology issues 的 `AMBIGUOUS_WALER_CONNECTION`／`AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION` 沿用現行訊息文字與 member_ids（競爭 Waler ID 由 handles 對回）。
- `relation_kind == "axis_extension"` 的端點沿用現行 `BRACE_AXIS_EXTENDED_TO_WALER` info（延伸距離由 evidence 的交點與端點計算）。
- 訊息之後照舊經 `annotate_brace_elevation_blocks`（上一案）。

single source of truth：端點判斷只有 `build_member_terminal_evidence` 一處；重新連接、加註、試算都呼叫它，不複製規則。

### D4：加註與高程待補試算共用規則

- `brace_waler_connection.elevation_blocked_brace_endpoints`：自動來源斜撐改以 D1／D2 的同一判斷計算「同高程未相接、不分高程時唯一相接」的端點；人工斜撐維持現行 resolver。
- `elevation_connection_assessment._brace_probe`：自動來源斜撐同樣改用 D1／D2（含其 over-distance 試算的延伸上限放寬版本，實作時確認 terminal evidence 是否能以 tolerances 調整延伸上限；不能則保留現行 resolver 並在 verification 記錄原因）。

## Architecture Alignment

- 沿用既有 Architecture，不修改 Architecture 本身。全部在 `dxf_import/` 垂直子系統內：`candidate_points.py`（review operation）呼叫 `waler_contact_face.py`（pure recognition core）。依賴方向為 review operation → pure core，符合 ARCHITECTURE「downstream stage 不得反向修改 upstream source recognition truth」。
- 不新增大型 abstraction；只新增一個由正式 Waler 重建外框的小函式，並讓 `double_waler_contact_refresh` 的既有重建維持原樣（實作時若可直接共用則共用，不為此重構）。

## Backward compatibility 與 persistence

- 不改保存格式、不新增 schema migration。已保存的 committed pair 不受影響（只有沒有 committed pair 的正式重新連接改變）。
- 舊專案續作時若觸發重新連接，自動來源斜撐可能得到與以前不同但與辨識一致的結果（範例圖只有 y29 B21）。

## Risks / Trade-offs

- **重建外框與辨識外框不同**：辨識外框來自原始圖形；重建來自中心線與寬度。對非平行或特殊圖形可能有差。緩解：y29 32 支斜撐辨識與重新連接逐支比對的回歸測試；任何差異即暫停回報（proposal 尚未決定）。
- **端點方向對應錯誤**：terminal evidence 對 axis 排序；D3 必須把 start／end 對回原方向，測試涵蓋反向斜撐。
- **人工斜撐仍是現行規則**：兩套規則仍並存於人工與自動之間；這是範圍取捨，proposal 已記載。

## Rejected alternatives

- **在 `resolve_brace_waler_connection` 改成量到外框**：等於另寫一套與辨識相似的規則，競爭、雙圍令優先等細節容易不同。拒絕。
- **重新連接時重讀 DXF 原始圖形取得外框**：成本高，且 Review 中的來源排除／修補狀態要重新對應。拒絕。
- **改辨識去配合重新連接（只量接觸線）**：與使用者描述的工程流程相反（0 m 時 B21 應接 W6）。拒絕。
