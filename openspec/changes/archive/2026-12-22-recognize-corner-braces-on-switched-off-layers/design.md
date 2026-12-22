# Design

## 閱讀導航

- **現在必讀**：「方案摘要」、D1、D2。
- **改訊息前閱讀**：D3。
- **改測試前閱讀**：D4。
- **需要時再讀**：「不採用的做法」「風險」。

## 方案摘要

```text
每條線：記錄隱藏原因（D1）
        ↓
整個來源：全部只是「圖層關閉」→ 進入原辨識流程（D2）
          其他隱藏或混合狀態 → 拒絕，附具名原因 → 白話說明（D3）
```

「能不能看見」仍照實記錄，只改變「看不見是否一定不能辨識」。

## 決策對照

| Decision | 內容 | 對應 spec | Task |
|---|---|---|---|
| D1 | 分開記錄隱藏原因 | R2「關閉圖層」段落 | 1.1 |
| D2 | 只放行整個來源都關閉的情況 | R2 五個隱藏 Scenario | 1.2、1.3 |
| D3 | 說明寫出原因 | 角撐來源因圖面隱藏而無法辨識時須說明原因 | 2.1 |
| D4 | 更新既有測試的依據 | R2「整個來源在關閉的圖層」 | 1.3 |

## 現況

- `dxf_import/importer.py` 的 `_corner_brace_leaf_scope` 把關閉、凍結、圖元隱藏合併成一個 `visible=False`。
- `dxf_import/corner_brace_scope.py` 的 `_assess_corner_brace_scope` 只要 `visible is not True` 就加上 `visibility_unresolved`，整個來源因此被拒絕。
- `dxf_import/corner_brace_activation.py` 產生 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED`。這個代碼不在 `validation.py` 的目錄內，所以畫面顯示通用說明。
- 其他構件的辨識不讀取圖層是否關閉。

## Decisions

### D1：每條線分開記錄隱藏原因

`_CornerBraceLeafScope` 在欄位最後新增 `hidden_reasons: tuple[str, ...] = ()`，值依固定順序去重：

| 值 | 條件（檢查圖元本身與每一層圖塊） |
|---|---|
| `layer_off` | 圖元的有效圖層或任一上層圖塊的圖層關閉 |
| `layer_frozen` | 圖元的有效圖層或任一上層圖塊的圖層凍結 |
| `entity_invisible` | 圖元或任一上層圖塊設為隱藏 |

- 有效圖層使用現有的 `resolver` 結果，因此 layer 0 的繼承沿用現行解析。
- `visible` 的意義與值完全不變。
- `visible` 為 `False` 但找不到上述原因時，`hidden_reasons` 留空，仍視為無法證明。
- 這是當次辨識的內部資料，不存檔。

### D2：只有整個來源都因圖層關閉而隱藏才放行

在 `corner_brace_scope.py` 用一個具名函式判斷單條線的隱藏狀態是否可用：`visible is True`，或 `visible is False` 且 `hidden_reasons == ("layer_off",)`。不可用時照現在加上 `visibility_unresolved`。

同一來源（含多個圖元組成的組合來源）同時有可見與關閉的線時，也加上 `visibility_unresolved`。只靠現有的 `distinct_scope_partitions` 不夠，因為 `_prepare_support_input` 遇到這個原因會改走近似比對，不一定拒絕。

圖塊裁切等無法解析的情況，來自 `issues` 的 `visibility_unresolved` 照舊保留，不受本案影響。

放行後使用同一套本體、連接、高程流程，不新增分支。分組鍵仍含 `visible`，所以開著與關閉的線不會合併。

### D3：說明寫出原因

產生訊息時，若原因包含 `visibility_unresolved`，在原始訊息後附上 `hidden=<值>`；混合狀態用 `mixed_layer_off`。`validation.py` 對這個代碼只處理帶有已知 `hidden` 值的訊息，轉成 spec 規定的中文。其他原因維持目前的通用說明。

同時有多個隱藏原因時，依 spec 順序全部列出。

`distinct_scope_partitions` 與 `style_unresolved` 不算「其他原因」：前者是混合狀態必然帶出的結果，兩者單獨出現時也不會擋下來源。其餘代碼（例如 `root_or_usage_unproved`）出現時，一律維持通用說明。

代碼、嚴重度、來源、是否阻擋都不變，也不新增代碼或存檔欄位。這個代碼本來就不在診斷目錄的盤點範圍內（目錄測試沒有掃描 `corner_brace_activation.py`），本案不調整該盤點。

### D4：更新一個既有測試

`test_corner_braces_on_a_hidden_layer_are_reported_not_adopted` 檢查「圖層關閉時 0 支、82 則錯誤」，與本案決定直接衝突。改成兩個檢查：

- 圖層關閉與打開的角撐、連接、診斷完全相同。
- 圖層凍結時仍為 0 支、82 則錯誤，並維持不能匯入。

原本對「隱藏來源要回報」的保護移到凍結案例，檢查沒有放寬。依 AGENTS §7.2 先經 Codex 審查。

## Architecture Alignment

- 沿用既有 Architecture。來源事實由 `importer.py` 提供，可否辨識由 `corner_brace_scope.py` 判斷，中文說明由 `validation.py` 投影。
- 隱藏狀態只有 `_CornerBraceLeafScope` 一份，後續流程不重新讀取圖層。
- 自動辨識、重新辨識與續作都經過同一個來源讀取流程，沒有第二套規則。
- 規則分類：DXF recognition policy，不是 Engineering Hard Constraint，也不影響 Solver。

## 相容性與存檔

- 專案與暫停審查的格式不變。
- 圖面有關閉的角撐圖層時，重新辨識後會出現新的角撐；原本這些圖因錯誤而不能匯入。
- 發行包的 Y29 專案檔不修改。

## 不採用的做法

- **只改說明文字**：使用者已選擇照常辨識。
- **完全不檢查隱藏狀態**：會把凍結或單獨隱藏的線也當成角撐，超出決定範圍。
- **把關閉視為 `visible=True`**：改動最少，但會留下不實的紀錄，且無法分辨混合狀態。
- **辨識前先暫時打開圖層**：會修改讀入的圖面資料，影響其他讀取者。

## 風險

- **關閉圖層上的舊角撐一起進來**：與其他構件一致，使用者可把圖層改為忽略。
- **影響正常圖面**：以四張範例圖修改前後的辨識快照完全相同作為門檻。
- **新增欄位影響效能**：只多讀圖層狀態，實作時確認 Y05 第三層（約 1 萬條線）的辨識時間沒有明顯增加。
