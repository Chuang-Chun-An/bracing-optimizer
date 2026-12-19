# Design

## 閱讀導航

- **現在必須理解**：D1。

## 方案摘要

形狀分析只負責「原因」，辨識負責「哪個來源」，顯示沿用既有 handle→ID 投影。

## 決策對照

| Decision | spec Scenario | task |
|---|---|---|
| D1 原因與來源分開組合 | 三個情況的說明；沒有正式圍令 | 1.1～1.3 |

## D1

- `waler_contact_face.py` 的 `WalerEnvelopeOutcome.message` 改成不含主詞的白話原因，以「；請檢查來源圖元。」結尾：
  - `補上外框小缺口後有多種完整外框，無法確定要採用哪一種；請檢查來源圖元。`
  - `可組出多個互相重疊的完整外框，無法確定要採用哪一個；請檢查來源圖元。`
  - `無法組出唯一完整的圍令外框；請檢查來源圖元。`（兩處 UNRESOLVED 共用）
- `recognition.py` `_characterize_waler_candidate_envelope` 的 UNRESOLVED／AMBIGUOUS 分支輸出 `圍令來源 {、連接的 handles} {outcome.message}`，handles 與訊息 `source_handles` 同一份 `tuple(sorted(group.handles))`。上一案的「可拆出多支」分支改用同一個前綴組法，文字不變。
- 其他使用 `extract_waler_envelope_facts` 的地方（`importer.py`、`diagnostic_projection.py`）不讀 `message`，不受影響（已用 grep 確認）。

## Architecture Alignment

只改 DXF import 子系統的訊息文字，沿用既有顯示投影；不改相依方向、資料格式或 persistence。

## 被拒絕的方案

- **在形狀分析裡直接寫來源**：形狀分析雖然收得到 handles，但組句與定位是辨識訊息的責任；分開後三種原因共用同一個前綴組法，不會各寫一套。
