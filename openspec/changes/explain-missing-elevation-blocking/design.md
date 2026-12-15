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

- 代碼 `ELEVATION_MISSING_ROOT_CAUSE`，severity `error`，role 留空。
- source_handles：所有列出構件的 handles；member_ids：其中屬於正式構件的 ID。
- 文字範本：
  > 有 N 個構件尚未設定有效中心高程：A（原因）、B（原因）…。缺高程時不建立連接，並可能使圖塊支撐無法決定範圍、圍令無法判側、角撐無法辨識；請先設定高程後重新辨識。

  - 超過 10 個時，只列前 10 個並寫「等 N 個」。
  - 原因文字沿用 `missing_elevations()` 既有的原因，例如「尚未指定設計分區；請至設計分區與型式設定」。
- 來源：
  - 正式構件：用 `result.elevation_context.reading(role, member)` 判斷是否有效。
  - 圖塊支撐：取 A1 判定的那些。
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
   - 實作時擇一，並確認不進入 serializer。
2. **根因提示、A2、A3**：新模組 `elevation_missing_diagnostics.py` 提供純函式 `explain_missing_elevations(result, tolerances) -> DXFImportResult`，在 `revalidate_elevation_relations` 的最後呼叫。
   - 這個函式會被直接匯入（`importer._run_standalone_operation`）、審查辨識，以及高程修改後的重新驗證共用。
   - 實作時確認高程修改路徑確實經過此函式；若沒有，在該路徑補同一個呼叫。
3. **缺高程清單**：`MemberElevations.missing()` 納入 A1 記錄的圖塊支撐（catalogue_only 主體中，被標記的那些）。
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
- **根因提示用 warning**：問題清單依嚴重度排序，warning 會排在一百多則錯誤之後，達不到「最前面」的目的。
- **把所有 catalogue_only 主體列入缺高程清單**：會把與缺高程無關的來源也報出來。
