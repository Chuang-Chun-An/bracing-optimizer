# 設計：保留具體連接原因與重新連接一致

## 閱讀導航

- **P0 現在必讀**：「訊息保留規則」「重新連接規則」。
- **P1 實作前閱讀**：「修改位置」「驗證方式」。
- **P2 需要時再讀**：「調查紀錄」。
- **可先跳過**：「不採用的做法」。

## 調查紀錄

### 訊息為何變籠統

- 辨識階段由 `recognition._resolve_waler_contact_geometry`（約 2630 行）把 terminal topology issue 轉成具體訊息。
- 被判為 `waler_terminal_blocked` 的構件，不會再產生籠統訊息（`importer.py` 約 1494 行的 `blocked_connection_members`）。
- 隨後 `elevation_relations.revalidate_elevation_relations` 的處理：
  - 先刪除全部 `CONNECTION_VALIDATION_CODES` 訊息；
  - 再用已定案連接呼叫 `connect_components_to_walers`。它只知道「有連／沒連」，因此只能產生籠統訊息。
  - 斜撐在 atomic 規則下兩端都被清空，於是一端已連的斜撐變成「兩端皆未連接」。
- 呼叫點：
  - 審查辨識：`review_workflow.py` 約 1561 行，`ef20a1af` 前就如此。
  - 直接匯入：`importer._run_standalone_operation` 約 484 行，在角撐新核心快照 `d460ce38` 才加入。

| 測試 | 重新驗證前 | 重新驗證後 |
|---|---|---|
| numerically_equal（支撐） | error `AMBIGUOUS_WALER_CONNECTION` | error `STRUT_ONE_END_NOT_CONNECTED` |
| BIM 斜撐一端 | error `BRACE_ONE_END_NOT_CONNECTED` | error `BRACE_NOT_CONNECTED` |
| BIM 斜撐無圍令 | error `BRACE_NOT_CONNECTED` | 相同 |

### 重新連接為何不一致

`candidate_points.connect_components_to_walers` 的 Strut 內部 `connect()`：最近兩者差 ≤ 25 mm 時，仍回傳最近者（相同距離時依 waler id 排序），並產生 warning。

初次辨識（`waler_contact_face.py` 約 1420–1495 行）則有兩種處理，兩者都不連接，並產生 error：
- 數值相同；
- 差 ≤ 25 mm（訊息卻寫「採用距離較近者」）。

| 支撐起點 | 距離 | 初次 | `reconnect=True` 後 |
|---|---|---|---|
| (5, 5) | 5／5 | 未連 | W1（依 id） |
| (5, 8) | 5／8 | 未連 | W3 |
| (5, 30) | 5／30 | 未連 | W3 |

## 訊息保留規則

在 `revalidate_elevation_relations` 的已定案模式（`reconnect=False`）：
1. 刪除舊訊息前，先記下每個 Strut／Brace 在 `stage.messages` 中屬於 `CONNECTION_VALIDATION_CODES` 的訊息。
   - 對應方式：`role` 相同，且構件 `source_handles` 包含於訊息 `source_handles`。
   - 若構件沒有 source handles，就不對應。
2. `withdraw()` 之後，比較構件的 `(from_waler, to_waler)` 與輸入結果的值。
3. 若連接沒變、構件仍未完整連接，且步驟 1 找到至少一則**具體原因**訊息：
   - 改用辨識當下該構件的全部連接訊息，順序不變；
   - 丟棄 `connect_components_to_walers` 為該構件產生的訊息。
   - 這與辨識當下「被阻擋構件不再補籠統訊息」的行為一致。
4. 其他情況一律使用新產生的訊息。

`BRACE_AXIS_EXTENDED_TO_WALER` 仍由既有的 `retained_extension` 處理，不受影響。

`reconnect=True` 時連接會重新決定，舊原因已過期，一律使用新產生的訊息。

## 重新連接規則

`connect_components_to_walers` 新增關鍵字參數：

```python
ambiguous_strut_terminals: Literal["adopt_nearest", "unresolved"] = "adopt_nearest"
```

設為 `"unresolved"` 時，Strut 端點符合「第二近也在容差內，且與最近者的差 ≤ `ambiguous_connection_delta_mm`」就：
- 回傳 `""` 與原端點；
- 產生 error `AMBIGUOUS_WALER_CONNECTION`，訊息例如「S1 起點同時接近 W1 與 W3，無法唯一決定連接。」。既有 formatter 會補上「尚未建立正式連接」。
- 若這支支撐每個未連接的端點都已有歧義 error，就不再產生 `STRUT_ONE_END_NOT_CONNECTED`／`STRUT_NOT_CONNECTED`，與辨識當下及訊息保留規則一致（不重複表達同一原因）。阻擋由歧義 error 維持。
  - 若還有沒有歧義、單純太遠的端點，照現有規則產生籠統訊息。

啟用 `"unresolved"` 的正式路徑：
- `elevation_relations.revalidate_elevation_relations`，`reconnect=True` 時；
- `candidate_points.apply_candidate_point_selection`。

維持預設的試算路徑：`design_zones`、`beam_design_relations`、`elevation_connection_assessment`。

初次辨識文字：`waler_contact_face.py` 約 1489 行的非延伸分支，改為「構件端點同時接近多個 provisional 圍令來源，距離差在判定值內，無法唯一決定連接。」。

## 修改位置

- `dxf_import/elevation_relations.py`：訊息保留，並在 `reconnect=True` 時傳入新參數。
- `dxf_import/candidate_points.py`：新參數與 `connect()` 分支；`apply_candidate_point_selection` 傳入新參數。
- `dxf_import/waler_contact_face.py`：一句文字。

## 驗證方式

- 3 個已知失敗測試通過。
- 新增測試：
  - 訊息保留：支撐等距、斜撐一端，以及連接被撤回時改用新訊息；
  - 重新連接：(5,5)、(5,8)、(5,30) 不接且為 error，(5,31) 接較近者且無歧義訊息，初次與 `reconnect=True` 結果一致；
  - `apply_candidate_point_selection` 路徑；
  - 預設參數下舊行為不變。
- 四份範例圖：
  - 直接匯入前後比對：構件逐欄相同，只允許連接訊息改變，並逐一列出。
  - 對直接匯入結果再跑 `revalidate_elevation_relations(reconnect=True)`，比對前後：列出連接改變的支撐端點。若有改變，先回報使用者再繼續。
- 相關模組，加上乾淨目錄全套平行測試。

## 不採用的做法

- **讓重新連接改用初次辨識的 topology 引擎**：牽涉雙圍令、接觸面與證據，範圍過大。
- **直接改 `connect()` 預設行為**：會改變試算路徑（設計分區、托梁顯示），超出決定範圍。
- **在重新驗證時不刪連接訊息**：會讓連接已改變的構件保留過期原因。

## Risks / Trade-offs

- **風險：雙圍令內外兩支距離差 ≤ 25 mm 時，重新連接會變成不接。**
  - 初次辨識用 `first_double_waler_contacts` 處理雙圍令，`connect()` 沒有這段。
  - 緩解：範例圖重新連接比對會暴露此情況；若出現，先停下回報。
- **風險：訊息對應到錯的構件。**
  - 緩解：要求 role 相同且來源 handles 包含關係成立；沒有 handles 就不保留。
