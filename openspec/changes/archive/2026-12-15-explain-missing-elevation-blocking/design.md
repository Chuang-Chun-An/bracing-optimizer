# 設計：缺高程時在問題清單說明根本原因

## 閱讀導航

- **P0 現在必讀**：「根因提示」「加註規則 A1–A3」。
- **P1 實作前閱讀**：「接線位置」「驗證方式」。
- **P2 需要時再讀**：「調查紀錄」。
- **可先跳過**：「不採用的做法」。

## 調查紀錄

探針腳本：`tmp/missing_elevation_side_20261215/probe_y05.py`，在 Y05 第三層以 `_new_source_values` 移除初始高程。

| 情況 | 缺高程清單 | 支撐 | 圍令判側 | 角撐連接 | 主要錯誤 |
|---|---|---|---|---|---|
| 高程齊全 | 0 | 21／21 連接 | 8 formal、2 provisional | 76 | 原有錯誤 |
| 只缺支撐 | **0** | 0（全部消失） | 10 provisional | 0 | BIM 範圍 21、圍令判側 10、角撐 76、中間柱 72 |
| 只缺圍令 | 10 | 0 | 10 provisional | 0 | 同上 |
| 全缺 | 72 | 0 | 10 provisional | 0 | 同上 |

- 一般線段支撐的合成圖（`tests/test_dxf_initial_design_settings.two_level_source`）在三種缺高程情況下，4 支圍令都判出 formal 側別，支撐不連接。
- 圖塊支撐的範圍由 `importer.py`（約 960 行）決定：`waler_context` 先以 `elevation_context.compatible("strut", group, "waler", reference)` 篩選，再交給 `_route_component_like_strut_block`。缺高程時沒有參考圍令，回傳 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`。同一位置會用不帶圍令的路由保留來源清冊候選。
- `MemberElevations.missing()` 排除 `catalogue_only` 主體，所以消失的支撐不會出現在缺高程清單。
- `dialog.py`（約 10059 行）只在按匯入、而且 `can_import` 時才顯示缺高程提醒。
- 問題清單依嚴重度排序（`validation.py` 約 1230 行，排序穩定）。所以只有錯誤等級，而且放在訊息最前面，才會排在最前。

## 根因提示

- 代碼 `ELEVATION_MISSING_ROOT_CAUSE`，role 留空。
- severity：以「不計根因提示時」的 `can_import` 決定；原本已不能匯入時為 `critical`，否則為 `warning`（使用者 2026-12-15 決定，不改變能不能匯入）。
  - `can_import` 除了錯誤訊息，也會被待處理人工修改與雙圍令關係擋住；只看訊息會在這些情況排到第二（Codex 審查 review_1 指出）。
  - 已有錯誤時本來就不能匯入，用 `critical` 只提高排序。
  - 只缺高程時，原本可以匯入並跳出缺高程提醒；用 `warning` 才不會改成停用匯入。
  - 缺高程時常同時出現「圖層沒有可匯入的工程構件」等 critical 訊息，所以用 `error` 會排在它們後面（實作前以合成圖確認，2026-12-15）。
- source_handles 與 member_ids 一律留空，構件只寫在文字中。
  - 實作時發現：若帶構件 handles，問題清單會把根因提示當成每個構件自己的問題，使那些構件在設計分區畫面變成「不可指派」，等於改了規則（2026-12-15）。
  - 問題清單排序不受影響：根因提示仍是第一則。
- 文字範本：
  > 有 N 個構件尚未設定有效中心高程：A（原因）、B（原因）…。缺高程時不建立連接，並可能使圖塊支撐無法決定範圍、圍令無法判側、角撐無法辨識；請先設定高程後重新辨識。

  - 超過 10 個時，只列前 10 個並寫「等 N 個」。
  - 原因文字使用 `ElevationContext.reading()` 的原因；結尾固定提示「請至設計分區與型式設定」。
  - `missing_elevations()` 依設計分區產生的詳細原因屬於 Review 狀態，重新驗證時拿不到，所以不使用。
- 來源：
  - 正式構件：用 `result.elevation_context.reading(role, member)` 判斷是否有效。
  - 圖塊支撐：取 A1 判定、而且自身缺有效高程的那些。
    - 判斷時不採計初始化暫存值（`initial_source_values`）。這些暫存值只交給設計分區清單中的構件；消失的圖塊支撐不在清單中，初始化結束後就沒有高程。若採計，根因提示會與缺高程清單不一致（實作時以合成圖確認，2026-12-15）。
    - 因此「只缺圍令」的新圖，消失的圖塊支撐也會列為缺高程。
- 放在 `result.messages` 最前面。重新計算前，先移除舊的根因提示，確保結果冪等。

## 加註規則 A1–A3

加註文字固定為「（與缺中心高程有關：請先設定高程後重新辨識。）」，接在原訊息後面。重新計算前先去除舊的加註，確保結果冪等。

### A1 圖塊支撐範圍

位置：`importer.py` 圖塊支撐路由。

條件，以下全部成立：
1. 篩選後的路由回傳 `BIM_BLOCK_WALER_SPAN_INCOMPLETE`；
2. 用未篩選的 `waler_context` 再跑一次同一路由，可以成功決定範圍；
3. 支撐來源本身，或「被篩掉而且未篩選路由用到的圍令」之中，至少一個缺有效高程。

成立時：
- 為該訊息加註；
- 把這支支撐記為「因缺高程無法決定範圍」，提供根因提示與 A2 使用。記錄方式見「接線位置」。
- 未篩選路由的結果只用來判斷，丟棄，不成為候選。

### A2 圍令判側

針對 `WALER_CONTACT_FACE_UNRESOLVED`，以下任一成立就加註：
1. 圍令自身缺有效高程；
2. 用 A1 記錄的支撐的未篩選軸線，以既有 `build_member_terminal_evidence`（不帶 eligible_relation）與 `resolve_waler_contact_faces`，對該圍令能得到唯一側別。

條件 2 只用來判斷。結果丟棄，不寫回任何 Waler、接觸面或 From／To。

### A3 構件自身缺高程

角色為 waler、strut、brace、corner_brace 或 beam 的錯誤訊息，若其 member_ids 或來源 handles 對應的構件自身缺有效高程，就加註。

- 以下情況不加註：
  - 根因提示本身；
  - 原文已直接說明高程的訊息，例如 `ELEVATION_RELATION_REQUIRES_REVIEW`；
  - 中間柱，因為沒有高程。
- 角撐的來源清冊項目若自身缺高程，同樣加註。

## 接線位置

1. **A1**：在 `importer.py` 判定，並在該訊息加註。
   - 「因缺高程無法決定範圍」的支撐清單需要傳到後段。不新增保存欄位，有兩種做法：
     - 由加註過的 `BIM_BLOCK_WALER_SPAN_INCOMPLETE` 訊息帶出來源 handles；
     - 在 result 的非比較、非序列化欄位（`compare=False`、`repr=False`，比照 `waler_loose_source_context`）傳遞軸線。
   - 採用前者：由加註過的訊息帶出來源 handles。訊息本來就會序列化，不新增欄位。
   - 來源清冊有這支支撐時用清冊項目；沒有時改用只帶 handles 的替身。
     - Y05 第三層的圖塊支撐需要圍令才能決定整體範圍，所以清冊裡沒有它們（實作時確認，2026-12-15）。
     - 替身沒有軸線，所以不提供 A2 的判側證據；這時圍令判側錯誤只在圍令自身缺高程時加註。
2. **根因提示、A2、A3**：新模組 `elevation_missing_diagnostics.py` 提供純函式 `explain_missing_elevations(result, tolerances) -> DXFImportResult`，在 `revalidate_elevation_relations` 的最後呼叫。
   - 這個函式會被直接匯入（`importer._run_standalone_operation`）、審查辨識，以及高程修改後的重新驗證共用。
   - 實作時確認高程修改路徑確實經過此函式；若沒有，在該路徑補同一個呼叫。
   - 實作時發現：審查流程在重新驗證之後，還會由圍令生命週期與關聯重建重新產生部分訊息（例如雙圍令子構件的判側錯誤）。
     因此在 `DXFReviewWorkflow._rebuild_derived_state` 產生最終 world_result 後再呼叫一次；函式冪等，訊息沒變時保留原物件。
3. **缺高程清單**：在 Review 的 `missing_elevations()` 補上 A1 記錄、而且自身缺有效高程的圖塊支撐，顯示為「支撐來源 <handle>」。
   - 不改 `MemberElevations` 的主體清單。這些支撐多半沒有清冊項目，無法成為主體；改主體會牽動高程紀錄的對應與衝突判斷。
   - 其他 catalogue_only 主體維持排除，避免把不相關的來源也報為缺高程。

## 驗證方式

- 合成圖：
  - 圖塊支撐只缺支撐高程、只缺圍令高程、全缺、齊全，共四種；
  - 檢查根因提示、A1–A3 加註、缺高程清單；
  - 檢查錯誤代碼、嚴重度與數量不變。
- Y05 第三層：用探針的三種缺高程情況，檢查根因提示列出的構件與加註數量。
- 4 份範例圖：在高程齊全時，比對完整輸出與改前逐位元相同。
- 冪等：同一結果重算兩次，訊息相同；補齊高程後，提示與加註消失。
- 依 AGENTS §8 執行 focused 與全套 clean 驗證。

## 不採用的做法

- **把連帶錯誤收合到根因提示底下**：使用者決定保留全部。
- **根因提示一律用 warning 或 error**：問題清單依嚴重度排序，warning 會排在一百多則錯誤之後；error 會排在同時出現的 critical 訊息之後，都達不到「最前面」的目的。
- **根因提示一律用 critical**：只缺高程時會把原本可匯入的情況改成停用匯入，屬於規則變更；全套驗收也顯示它會遮住既有的托梁來源保護。使用者 2026-12-15 決定不採用。
- **把所有 catalogue_only 主體列入缺高程清單**：會把與缺高程無關的來源也報出來。
