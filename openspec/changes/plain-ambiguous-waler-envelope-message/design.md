# Design

## 閱讀導航

- **現在必須理解**：D1。
- **需要時再讀**：被拒絕的方案。

## 方案摘要

只改產生點文字，讓文字帶出來源 handle；把 handle 換成正式 ID 的工作交給既有顯示投影 `_format_problem_description`，因此不需要新的顯示邏輯。

## 決策對照

| Decision | spec Scenario | task |
|---|---|---|
| D1 在產生點寫入 handle，顯示沿用既有投影 | Y29 第一層 W15；來源沒有正式圍令 | 1.1、1.2 |

## D1

- `dxf_import/recognition.py` `_characterize_waler_candidate_envelope` 中 `len(outcome.facts) != 1` 分支的文字改為 `圍令來源 {、連接的 handles} 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。`；handles 用該訊息同一份 `tuple(sorted(group.handles))`。
- 這個 code 已屬於 `PRESERVE_MESSAGE_CODES`，審查視窗會顯示原始文字，再由 `_format_problem_description` 把訊息 `source_handles` 中有正式 owner 的 handle 換成 `W15（16A349）`。`WALER_TOPOLOGY_RECOVERED`（「圍令來源 W2（19C7DB） 已以有限外框缺口復原…」）已是同樣做法。
- 在辨識階段寫正式 ID 不可行：此時圍令尚未編號。
- 單一事實來源：handle 只取自訊息自己的 `source_handles`，不另外查詢。

## Architecture Alignment

只改 DXF import 子系統的辨識訊息文字，沿用既有顯示投影；不改相依方向、資料格式或 persistence。已存檔的審查狀態若保存舊文字，重新辨識後會換成新文字；不需要相容處理。

## 被拒絕的方案

- **把 code 改為專用 formatter**：要把 code 從保留原文分類移到 formatter 分類，並處理另外兩種產生點文字，範圍較大；目前不需要。
- **在顯示時把 W15 加到句首**：會建立第二套「找 owner」邏輯，與既有投影重複。
