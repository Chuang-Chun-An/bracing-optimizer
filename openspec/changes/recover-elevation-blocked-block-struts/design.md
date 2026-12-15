# 設計：讓因高程而消失的圖塊支撐可以在設計分區補回

## 閱讀導航

- **P0 現在必讀**：「方案摘要」「決策對照」。
- **P1 實作前閱讀**：「待選來源的判定」「待選清單」「高程投影」「圍令判側資格」「驗證方式」。
- **P2 需要時再讀**：「調查紀錄」「Architecture Alignment」「不採用的做法」。
- **可先跳過**：前案 A2／A3 的細節。本案只改 A1 的資料來源，A2 改用共用函式，A3 不動。

## 方案摘要

辨識時多記一份「因高程而消失的圖塊支撐」清單，作為唯一真相。待選清單、高程投影、圍令資格與缺高程提示都讀這一份。

- 辨識（`importer.py`）：同高程路由失敗、而不篩高程的路由成功時，記下來源 handles；來源清冊沒有這支支撐時，補入不篩高程的範圍。
- 待選清單（`design_zones.py`）：為清單中每一支來源產生一筆可指派項目。
- 高程投影（`member_design_projection.py`）：這些來源雖然是 catalogue_only，也接受分區高程。
- 圍令資格（`design_zones._geometry_qualified_contact_faces`）：判側證據加入這些來源的範圍。
- 缺高程提示（`elevation_missing_diagnostics.py`）：改讀同一份清單；A2 改呼叫圍令資格的同一函式。

正式構件仍只由重新辨識產生，本案不改任何辨識或連接規則。

## 決策對照

| 決策 | 選擇 | 理由 |
|---|---|---|
| 判定範圍 | 同高程路由失敗、篩選移除了圍令、不篩高程可唯一決定範圍 | 涵蓋缺高程與高程不同，避免指派錯高程後再次卡住（proposal 假設） |
| 真相來源 | 辨識結果上的一個 runtime 欄位 | 不比對訊息文字；前案以訊息 handles 反推的做法改為讀欄位 |
| 範圍來源 | 先用 `source_route` 已放入清冊的範圍；沒有時才放不篩高程的範圍 | Y1A 與合成測試已有前者；Y05 沒有，需要補 |
| 待選標示 | 自身缺高程 →「待補高程」；否則 →「高程與兩側圍令不同或圍令缺高程」 | 使用者能分辨要改支撐還是圍令 |
| 圍令資格 | 判側證據加入這些範圍，只影響資格 | 正式判側由重新辨識決定 |
| 保存格式 | 不改 | 沿用分區指派與高程紀錄；身分與正式支撐相同（`strut:<handles>`） |

## 調查紀錄

- `tmp/elevation_recovery_20261215/probe_entries.txt`：LINE 支撐缺高程時已可指派。圖塊支撐自身缺高程時沒有待選項目；兩側圍令因 `WALER_CONTACT_FACE_UNRESOLVED` 不可指派。
- `tmp/elevation_recovery_20261215/probe_identity.txt`：正式支撐、清冊支撐、指派 key、高程紀錄身分都是 `strut:3B`。消失時清冊有 catalogue_only 的 subject，但沒有指派，也沒有紀錄。
- Y05 的消失支撐不在來源清冊（`source_route` 沒有候選），前案以訊息 handles 做替身。Y1A 有清冊項目。

## 待選來源的判定

位置：`importer.py` 支撐分支，現有 `_explain_elevation_blocked_strut_span` 旁。

條件與前案 A1 相同，但不要求「支撐或被移除的圍令缺高程」：
1. `block_route.candidate is None`，訊息含 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`；
2. `len(same_elevation_walers) < len(waler_context)`；
3. `_route_component_like_strut_block(group, tolerances, waler_context=全部圍令).candidate` 存在。

成立時：
- 把來源 handles 加入 `DXFImportResult.elevation_blocked_strut_sources: tuple[tuple[str, ...], ...]`。此欄位用 `field(default=(), repr=False, compare=False)`，與 `waler_loose_source_context` 相同，不影響快照與比較。
- `source_route.candidate is None` 時，把不篩高程的候選加入 `source_catalogue_candidates['strut']`。
- A1 加註維持原條件：只有缺高程時才加註，高程不同不加註。

`_explain_elevation_blocked_strut_span` 改為回傳 `(messages, blocked)`，避免同一個不篩高程路由算兩次。

Review 修改後重建的結果也要保留此欄位：所有以 `replace(result, ...)` 衍生的結果會自動帶上；重新辨識則重新計算。實作時以測試確認 `revalidate_elevation_relations` 與 Review 重建後欄位仍在。

## 待選清單

位置：`design_zones.member_design_entries`，在正式構件迴圈之後。

對欄位中每一組 handles：
- 在 `result.source_member_catalogue` 找唯一的支撐項目（handles 排序後相等），不唯一就跳過；
- key = `review_design_key(settings, 'strut', elevation_identity('strut', item), bindings)`，為 `None` 或已在 `seen` 就跳過；
- 產生 `ReviewDesignEntry(key, "", item.source_width, True, <標示>, assignments.get(key), 'strut')`；
- 標示依 `ElevationContext` 讀到的支撐高程是否 `is_set` 決定。

member_id 留空，與「來源失效」項目一致；對話框顯示 `member.reason or shared_group`，所以標示會出現。若顯示需要名稱，對話框改用「支撐來源 <handles>」；實作時確認現有顯示，必要時只在 presentation 補字串，不改資格規則。

## 高程投影

位置：`member_design_projection.review_design_elevations`。

目前 catalogue_only 只投影圍令。改為：catalogue_only 的支撐，若 handles 在欄位中，也投影。其餘規則（擁有者不同不覆寫、非 active 紀錄不被洗掉、key 無法唯一對應時標記 requires_review）照舊。

## 圍令判側資格

位置：`design_zones._geometry_qualified_contact_faces(result, tolerances)`。

`members` 目前只取正式支撐與斜撐。加入欄位中每一支來源在清冊中的範圍（role 為 `strut`）。函式只回傳可判側的圍令身分，不發布接觸面、連接或高程。

前案 A2（`_side_provable_walers`）做的是同一件事。改為呼叫此函式：
- 消除兩套邏輯；
- 需確認 A2 目前的比對單位（圍令 handles）與此函式回傳的身分可以互換。不能互換時，抽出共用的內部函式，兩邊各自轉換輸出。

## 缺高程提示

- `elevation_blocked_source_struts` 改讀欄位與清冊；欄位有、清冊沒有的情況不應再出現，保留以訊息 handles 做替身的退路作為保險，並以測試覆蓋。
- `missing_blocked_struts` 仍只列自身缺高程者（以 `initial_source_values=()` 判斷）。
- Review 的 `missing_elevations()` 照舊加入這些支撐。待選清單出現後，使用者有地方可以補。

## Architecture Alignment

- 全部改動在 `dxf_import/`（DXF 匯入子系統）。辨識、設計分區資格、投影、診斷各留在原模組。
- 不碰 domain、algorithms、Solver、application workflow。
- 唯一真相：`elevation_blocked_strut_sources`。其他模組只讀，不重算。
- 保存：不新增欄位。指派以既有身分保存；重開後重新辨識，欄位重新產生。

## 風險

- **跨層支撐**：若一張圖在高程完整時也有支撐符合判定（例如刻意穿過其他層圍令），它會出現在待選清單。依 proposal 的重新評估條件，基準快照時檢查四張範例圖；有就暫停回報。
- **欄位遺失**：某條重建路徑若重新建構 `DXFImportResult` 而非 `replace`，欄位會變空，項目從清單消失。以 Review 流程測試覆蓋。
- **身分碰撞**：同一 handles 同時有正式支撐與消失紀錄時，以正式支撐為準（`seen` 先記正式構件）。

## 驗證方式

- 合成 BIM 測試（沿用前案 `tests/test_missing_elevation_root_cause.py` 的建構方式）：支撐缺高程、圍令缺高程、兩者都缺、高程不同、不篩高程也決定不了，各自檢查待選項目、資格與標示。
- 補回流程：指派正確高程 → 提交 → 重新辨識成正式支撐，指派保留；指派錯高程 → 仍在清單。
- 圍令資格：消失支撐提供判側後可指派；正式判側欄位不變。
- Y1A：`test_legacy_source_pairs_survive_unset_pause_assignment_clear_and_resume` 恢復為「可以補回」，缺高程清單為空。此為修改既有 assertion，依 AGENTS §7.2 先做跨模型審查。
- 快照：Y05 第一、三層、Y1A、y29、第四層以原始高程辨識，訊息與構件與本案前相同；同時列出欄位內容，確認為空。
- focused → boundary → full clean。

## 不採用的做法

- **「恢復初始高程」按鈕**：只解決高程被清除的情況，不解決指派錯高程後卡住；使用者選擇列入清單。
- **自動從圍令借高程**：會把未經使用者確認的值當作設計高程，違反「不猜值」。
- **以加註訊息當真相**：前案的替身做法依賴訊息文字與 handles，無法表示高程不同的情況，也容易與訊息重建順序耦合。
- **讓消失支撐直接成為正式構件**：違反「不藉填高程建立假的正式構件」，正式化仍交給重新辨識。
