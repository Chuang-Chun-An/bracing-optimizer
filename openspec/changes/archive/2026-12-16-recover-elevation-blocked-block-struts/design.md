# 設計：高程只影響相接，不讓圖塊支撐因高程而消失

## 閱讀導航

- **P0 現在必讀**：「方案摘要」「決策對照」。
- **P1 實作前閱讀**：「範圍的備援規則」「選定圍令只因高程不能相接」「前案提示的收斂」「驗證方式」。
- **P2 需要時再讀**：「可行性試驗」「Architecture Alignment」「不採用的做法」。
- **可先跳過**：判側演算法、連接演算法本身。本案只改圖塊支撐範圍的輸入，以及一則錯誤的發出條件。

## 方案摘要

三處修改：
1. **範圍備援**（`importer.py`）：圖塊支撐先用同高程圍令決定範圍；因高程篩選而不完整時，改用全部圍令再決定一次，能唯一決定就採用。
2. **選定圍令只因高程不能相接**（`waler_contact_face.py`）：支撐範圍所選的圍令若只因高程不同而不在可相接集合中，不再報「無法建立交點」，交給既有的「未連接」錯誤表達。
3. **前案提示收斂**（`elevation_missing_diagnostics.py`、`review_workflow.py`、`importer.py`）：支撐不再因高程消失，前案為它設計的 A1 加註、A2 借用判側、清冊替身與缺高程清單補列都不會再發生，一併移除。A3 與根因提示保留。

之後這種支撐與一般線段支撐走同一條路：正式構件、未連接、可加入設計分區、補對高程後相接。設計分區、高程投影、判側都不需要特別處理。

## 決策對照

| 決策 | 選擇 | 理由 |
|---|---|---|
| 範圍規則 | 同高程優先，不完整且有圍令被篩掉時改用全部圍令 | 高程完整的圖結果不變；只在原本會消失的情況生效 |
| 備援失敗 | 保留同高程結果與訊息 | 多解時不亂選，維持原有唯一性政策 |
| 相接 | 不變，仍只接同高程 | 使用者原則：高程只影響相接 |
| 「無法建立交點」錯誤 | 只因高程不在可相接集合時不發 | 這不是幾何問題；保留會讓支撐被判為幾何阻擋而不能加入分區 |
| 前案 A1／A2／替身 | 移除 | 情況已不會發生，保留只是無用程式碼與規格 |
| 保存格式 | 不改 | 身分仍以來源 handles 決定 |

## 可行性試驗

`tmp/recover-elevation-blocked-block-struts/probe_fallback.py`、`probe_recover.py`（以 monkeypatch 近似新規則，合成 BIM 圖，支撐與圍令都缺高程）：

- 只做範圍備援：支撐出現、兩側圍令判側為 formal 且可指派；但支撐帶有 strut 角色的 `WALER_CONTACT_FACE_UNRESOLVED`（「已選定的圍令來源無法與構件軸線建立 provisional 交點」），不屬連接類問題，所以不能加入分區。
- 再把該錯誤視為連接類：支撐可指派；指派到 500 mm（圍令 0 mm）→ 仍顯示、未連接、仍可改；改為 0 mm → `S1` 連接 `W1`／`W2`。

結論：方案可行，但必須處理第 2 項。

## 範圍的備援規則

位置：`importer.py` 支撐分支（現有 `_explain_elevation_blocked_strut_span` 所在處）。

```
filtered = route(group, waler_context=same_elevation_walers)
if (filtered.candidate is None
        and SPAN_INCOMPLETE in filtered.messages
        and len(same_elevation_walers) < len(waler_context)):
    unfiltered = route(group, waler_context=waler_context)
    if unfiltered.candidate is not None:
        return unfiltered        # 候選與訊息都用這一次
return filtered
```

- 函式改名為 `_route_block_strut_with_elevation_fallback`，取代 `_explain_elevation_blocked_strut_span`；不再加註。
- 不依支撐或圍令是否缺高程分支：缺高程與高程不同一律適用（使用者原則）。
- `source_route`（無圍令情境，供來源清冊）不變。

## 選定圍令只因高程不能相接

位置：`waler_contact_face.py` 正式 terminal topology（約第 1340–1380 行）。

目前：`eligible_walers` 依 `eligible_relation`（同高程）篩選，`member.selected_waler_source_handles` 中的身分若不在 `walers_by_identity` 就報 `WALER_CONTACT_FACE_UNRESOLVED`。

改為：
- 身分在全部 `walers` 中存在、只是被 `eligible_relation` 排除 → 不報錯、不建立 terminal，這一端未連接，由既有 `STRUT_NOT_CONNECTED`／`STRUT_ONE_END_NOT_CONNECTED` 表達；
- 身分在全部 `walers` 中也找不到，或找到但交點真的無法建立 → 照舊報錯。只有被排除的圍令以同一交點函式確認交點成立時，才略過錯誤（Codex review 1 指出初版未確認交點）。

判側查詢不帶 `eligible_relation`，不受影響。實作時確認沒有其他呼叫端依賴此錯誤；以測試覆蓋同高程時此錯誤仍照舊出現。

## 前案提示的收斂

- `importer.py`：移除 A1 加註。
- `elevation_missing_diagnostics.py`：
  - 移除 `is_elevation_blocked_span`、`elevation_blocked_source_struts`、`elevation_blocked_strut_label`、`missing_blocked_struts`、`_side_provable_walers`，以及根因提示中列入清冊支撐的部分；
  - 圍令 `WALER_CONTACT_FACE_UNRESOLVED` 在圍令自身缺高程時加註，這原屬 A2 條件 1，本質是 A3，保留；
  - `_strip` 保留，舊狀態中殘留的加註文字重算時會清掉。
- `review_workflow.missing_elevations()`：移除補列消失支撐；這些支撐現在是正式構件，已在主體清單中。
- `_rebuild_derived_state` 的第二次 `explain_missing_elevations` 呼叫保留（A3 與根因提示仍需要）。

A3 定義（沿用前案）：角色為 waler、strut、brace、corner_brace 或 beam 的錯誤，若其 member_ids 或來源 handles 對應的構件自身缺有效高程，就加註；根因提示本身、原文已說明高程的訊息與中間柱不加註。

## Architecture Alignment

- 改動都在 `dxf_import/`：辨識（importer）、接觸面拓樸（waler_contact_face）、診斷（elevation_missing_diagnostics）、Review 流程。
- 不碰 domain、algorithms、Solver、application。`waler_contact_face.py` 不在 AGENTS §6 Solver 清單。
- 同高程相接仍由既有單一判斷（`ElevationContext.compatible`）決定；本案只在範圍路由多跑一次不篩選的同一函式。
- 保存：不新增欄位。
- `docs/DOMAIN.md`：在「Waler 平面判側可使用其他高程…」一段補上圖塊支撐範圍的備援規則。

## 風險

- **範例圖結果改變**：高程完整時同高程範圍本來就能決定，預期不變。基準快照檢查四張範例圖；有差異就暫停回報（proposal 重新評估條件）。
- **錯誤條件放寬過頭**：第 2 項若誤把真正的幾何失敗也略過，會讓壞支撐可指派。以測試區分「只因高程被排除」與「全部圍令中也找不到」。
- **角撐的連帶效果**（實作時發現，Codex review 1）：過去清除分區高程時，圖塊支撐消失，依附它的角撐本體也一併消失。現在支撐保留，角撐本體也保留，只在同高程時相接。這是「高程只影響相接」的直接結果，角撐核心規則未改。既有測試 `test_y1a_resume_keeps_corner_brace_records_without_current_body_for_review` 依賴「角撐本體消失」來製造「保存紀錄沒有目前擁有者」的情境；該測試改為在測試期間以舊的「只用同高程範圍」路由重現此情境，原有斷言不變。新行為由 `Y1AClearedZoneTests` 驗證。
- **前案測試**：`test_missing_elevation_root_cause` 中 A1／A2 的測試以「支撐消失」為前提，需要改寫斷言；`test_dxf_unassigned_source_deduplication` 的 Y1A 測試恢復為可補回。修改既有 assertion 前依 AGENTS §7.2 做跨模型審查。

## 驗證方式

- 新測試（合成 BIM 圖）：支撐缺高程、圍令缺高程、兩者都缺、高程不同 → 支撐為正式、未連接、問題只屬連接類、可加入分區；圍令可判側、可指派。
- 補回流程：指派正確高程 → 相接；錯誤高程 → 仍顯示、未連接、可改。
- 備援失敗：用全部圍令仍多解 → 維持 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`，不建立支撐。
- 同高程時 `WALER_CONTACT_FACE_UNRESOLVED`（真正交點失敗）照舊。
- Y1A：清除 → 重開 → 全部指派後 15 支相接，缺高程清單為空。
- 快照：Y05 第一、三層、Y1A、y29、第四層以原始高程辨識，與基準相同。
- focused → boundary → full clean。

## 不採用的做法

- **列入分區清單但不正式化**（本案原規劃）：需要另一份消失支撐清單、特別的分區項目、高程投影與判側補丁，且與「高程只影響相接」的原則不符。
- **一律用全部圍令決定範圍**：上下層重疊的圖在高程完整時也可能變成多解，改變現有結果。
- **把該錯誤加入連接類清單**（試驗用的近似做法）：會把真正的交點失敗也當成可修正，放寬幾何阻擋。
- **自動從圍令借高程**：把未經確認的值當設計高程，違反「不猜值」。
