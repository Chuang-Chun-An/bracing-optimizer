# Design：人工端點斜撐的重新連接也改用辨識規則

## 閱讀導航

- **現在必須理解**：D1（正式重新連接不再依來源分流）、D2（人工端點就是斜撐軸線）。
- **遇到特定模組再讀**：D3（套用前提醒，改 `validation.validate_candidate_point_pair` 時讀）；D4（加註與試算，改 `brace_waler_connection.py`、`elevation_connection_assessment.py` 時讀）。
- **風險**：「Risks / Trade-offs」的既有人工流程測試與套用前提醒。

## 方案摘要

```text
connect_components_to_walers（atomic、沒有 committed pair）
  所有斜撐（不再看 selection_source）
    → 上一案 _reconnect_automatic_brace（brace_reconnect_terminals 的同一判斷）
    → 失敗時：cad_manual／manual_candidate_points 保留來源；其他設為 unresolved（與現行 atomic 分支相同）
  非 atomic 呼叫者 → 舊 resolve_brace_waler_connection（不變）

validate_candidate_point_pair（Brace）
  → 用同一判斷檢查兩個候選點組成的軸線；端點不能唯一接到「接觸面已確定」的同高程 Waler 才提醒

elevation_blocked_brace_endpoints、_brace_probe
  → 所有斜撐走上一案的同一判斷（移除人工分支）
```

名詞在本 change 的意思：
- **辨識規則**：`brace_reconnect_terminals.resolve_automatic_brace`（上一案），內部是 `waler_contact_face.build_member_terminal_evidence` → `build_brace_terminal_verdicts_from_contact_lines`。proposal 的「辨識規則」。
- **人工端點斜撐**：`selection_source` 為 `cad_manual`、`manual_candidate_points`，以及圍令接觸調整平移後的 `waler_contact_adjustment`。
- **接觸面已確定**：Waler `contact_face_state == "formal"`；上一案已只讓這類 Waler 作為正式接觸線。

## 決策對照

| Decision | 影響的 spec Requirement | tasks |
|---|---|---|
| D1 正式重新連接不再依來源分流 | `brace-axis-waler-extension`「正式重新連接對所有斜撐使用與辨識相同的圍令外框端點規則」全部 scenario；「Review 與人工端點操作必須沿用同一連接語意」scenario「人工端點重播優先」 | 1.x |
| D2 人工端點就是斜撐軸線 | 同上 scenario「人工點選位置不在接觸線上」「人工點選位置離圍令 250 至 600 mm」 | 1.x |
| D3 套用前提醒用同一判斷 | 「Review 與人工端點操作必須沿用同一連接語意」scenario「套用前提醒與正式結果一致」 | 2.x |
| D4 加註與試算移除人工分支 | `member-elevation-connections`「斜撐端點只因高程不能相接時必須說明高程原因」scenario「人工端點斜撐的高程加註」 | 3.x |

## Context

- 調查：`tmp/unify-manual-brace-reconnect-rule_20261217/findings.md`、`probe_manual.py`／`probe_manual2.out`。
- 人工端點的所有入口（Review 選點、CAD 工程線、CAD 點重播、來源工程線修補）最後都經 `candidate_points.apply_candidate_point_selection` → `connect_components_to_walers(atomic_brace_connections=True)`。圍令接觸調整本身不經此函式（`waler_contact_adjustment` 自行計算斜撐平移，再 `rebuild_component_associations`，不重新連接斜撐）；平移後標為 `waler_contact_adjustment` 的斜撐，要到之後的正式重新連接（例如 `revalidate_elevation_relations(reconnect=True)`）才會用到本案規則。斜撐分支目前以 `member.selection_source in {"auto", "unresolved"}` 決定走新規則（candidate_points.py 約 979 行）。
- 舊 resolver 對人工斜撐：只量到正式線、延伸只限 `recognition_method == "manual_source_engineering_line"`、端點垂直投影、不看 `contact_face_state`。
- 套用前提醒在 `validation.validate_candidate_point_pair`（約 1855–1870 行），量端點到同高程 Waler 正式線。

## Goals / Non-Goals

**Goals**：正式重新連接、加註、試算、套用前提醒對所有斜撐使用同一判斷。

**Non-Goals**：改辨識規則或容差；支撐的人工端點；非 atomic 舊呼叫者；改名或重構上一案的模組。

## Decisions

### D1：正式重新連接不再依來源分流

`connect_components_to_walers` 在 `atomic_brace_connections` 且沒有 committed pair 時，所有斜撐都走 `_reconnect_automatic_brace`。失敗時 `selection_source` 的處理改成與現行 atomic 分支相同：`cad_manual`、`manual_candidate_points` 保留，其他設為 `unresolved`（上一案的 helper 目前一律設 `unresolved`，需加上保留人工來源）。

理由：只刪除一個分流條件，判斷仍只有 `brace_reconnect_terminals` 一處。非 atomic 呼叫者維持舊 resolver，因為它們不是正式重新連接（proposal Out of Scope）。

不改名：`resolve_automatic_brace`、`_reconnect_automatic_brace` 名稱中的 automatic 指「辨識規則」，本案只更新 docstring，避免無關的改名擴散到上一案的測試。

### D2：人工端點就是斜撐軸線

人工斜撐的 `world_start`／`world_end` 在重新連接時就是使用者的點（`apply_candidate_point_selection` 先寫入候選點，再呼叫連接）。辨識規則以這兩點連線作為斜撐軸線：
- 直接相接：端點到外框兩面 ≤ 250 mm；
- 否則沿軸線向外 ≤ 600 mm；
- 正式端點＝軸線與正式接觸線交點。

連接成功後端點寫回交點；之後再次重新連接（例如改高程）時軸線不變、端點已在接觸線上，結果穩定。

### D3：套用前提醒用同一判斷

`validate_candidate_point_pair` 對 Brace：以兩個候選點組成暫時斜撐，使用同一判斷（同高程 Waler、`formal_waler_envelope_facts`）。若某端點沒有唯一相關的 Waler，或相關 Waler 的接觸面未確定，才產生 `CANDIDATE_ENDPOINT_NOT_NEAR_WALER`；訊息文字與距離數字（端點到最近同高程 Waler 正式線）維持現行格式。支撐維持現行判斷。

理由：提醒說「套用後可能無法連接」，判斷應與套用後的正式結果一致；接觸面未確定的 Waler 套用後也接不上，所以照舊提醒。提醒只看單一端點，另一端或整支原子條件（例如同一圍令）不在提醒範圍，套用後由正式訊息說明。

### D4：加註與試算移除人工分支

`brace_waler_connection.elevation_blocked_brace_endpoints` 與 `elevation_connection_assessment._brace_probe` 移除「只有 auto／unresolved 才走新規則」的條件，所有斜撐走 `_automatic_elevation_blocked_endpoints`／`_automatic_brace_probe`。舊 resolver 只剩非 atomic 呼叫者與 `outward_waler_intersections` 等既有公開函式使用。

## Architecture Alignment

- 沿用既有 Architecture，不修改 Architecture 本身。全部在 `dxf_import/` 垂直子系統內；`candidate_points`、`validation`、`brace_waler_connection`、`elevation_connection_assessment` 以延遲 import 呼叫 `brace_reconnect_terminals`（pure），再到 `waler_contact_face`（pure recognition core）。依賴方向為 review operation／validation → pure core，沒有反向依賴。
- 不新增 abstraction；只刪分流條件、加人工來源保留、改提醒判斷。

## Single source of truth

端點判斷只有 `brace_reconnect_terminals.resolve_automatic_brace` 一處。正式重新連接、套用前提醒、高程加註、高程待補試算都呼叫它；舊 resolver 不再用於任何正式重新連接。

## Backward compatibility 與 persistence

- 不改保存格式、不新增 migration。人工端點的保存內容（世界座標點、來源）不變；重播時以新規則重新推導 Waler identity（主規格本來就要求重新推導，不沿用舊 identity）。
- 舊專案續作時，人工斜撐的正式端點可能由垂直投影點改為軸線交點（推薦點對 ≤ 1 mm，偏離圍令的點最多約 190 mm），或因延伸而由未連接變成連接，或因圍令接觸面未確定而由連接變成未連接。這些都是使用者 2026-12-17 決定的新行為。

## Risks / Trade-offs

- **既有測試依舊規則寫成**：人工斜撐相關測試（例如 `test_dxf_brace_waler_extension`、`test_dxf_review_workflow`、`test_dxf_source_engineering_line_repair`、`test_dxf_waler_contact_adjustment`、`test_dxf_source_exclusion`）可能斷言垂直投影端點、不延伸或接上接觸面未確定的圍令。處理：逐一判定是否屬於使用者三個決定涵蓋的差異；是者修改 assertion 並走 Level 2 審查；不是者暫停回報。
- **圍令接觸調整的斜撐**：平移後端點在新接觸線上，正式線已不在「中心線 ± 寬度／2」時退回只量正式線（上一案 D2 的一致性檢查），直接相接距離 0，預期結果不變；以既有 `test_dxf_waler_contact_adjustment` 驗證。
- **提醒與結果仍可能不同**：提醒只看單一端點；整支原子條件（另一端、同一圍令、交點有限性）仍可能讓套用後未連接。這與現行一致（現行提醒也只看單端），在 spec 寫明提醒是 warning。

## Rejected alternatives

- **人工斜撐只量外框、不延伸**：使用者選擇延伸與自動相同。拒絕。
- **保留垂直投影端點**：會讓斜撐角度被系統改變，且與辨識不同。使用者選擇軸線交點。拒絕。
- **人工點選可以接上接觸面未確定的圍令**：違反 DOMAIN §3.4 Hard Constraint，且使用者選擇先處理圍令。拒絕。
- **把 `resolve_automatic_brace` 等改名**：語意正確但會擴散到上一案測試與模組，屬於與需求無關的改名。只更新 docstring。
