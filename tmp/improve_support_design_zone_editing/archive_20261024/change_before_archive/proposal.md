# 改善設計分區的型式編號與連續搬移操作

## 閱讀導航

| 層級 | 要回答的問題 | 文件／段落與目的 |
|---|---|---|
| P0 現在必讀 1 | 使用者會看到什麼改變？ | 本頁「快速摘要」「現況與目標」；先確認兩項操作改善。 |
| P0 現在必讀 2 | 編號撞號與搬到最後一筆怎麼辦？ | 本頁「主要流程」；確認拒絕撞號與接續選取方式。 |
| P0 現在必讀 3 | 這次做到哪裡？ | 本頁「In Scope／Out of Scope」「前置關係」；確認沒有擴大工程規則或舊檔轉換。 |
| P1 實作前閱讀 | 怎麼改且如何驗收？ | [design.md](design.md) D1～D5、[設定規格](specs/support-design-zone-settings/spec.md) 的自訂識別碼、左右清單接續選取與首次匯入條款，以及 [tasks.md](tasks.md)。 |
| P2 需要時再讀 | 原管理功能如何提交、保存？ | [原分區提案](../add-support-design-zones-and-forms/proposal.md) 的入口／清冊、[設定主規格](../../specs/support-design-zone-settings/spec.md) 的最新成果政策，以及 [成果歷史封存提案](../archive/2026-10-24-unify-result-history-and-validation/proposal.md)「相依與既有規格取代」；追查驗證時讀其 design D4／D7／D8。舊立即材料重驗及拆分容器設計已被取代，不作本次基準。 |

## 快速摘要

- 支撐型式改為讓使用者自行設定、修改識別碼，例如 `ST-A`，畫面不再要求或顯示另一個型式名稱；材料規格仍可留白。
- 修改型式識別碼會一併更新所有引用它的分區；純改號保留全部方案、批次、勾選、目前驗證狀態及 cache，不要求重新驗證。
- 左側 S1 搬到右側後，自動選取左側 S2 並把操作焦點回到左清單；反向搬移同理。尾端改選上一筆，空清單不選取。
- 使用者已確認：附加匯入遇到型式識別碼撞號，整筆停止並提示回 Review 修改，不自動改掉自訂編號。
- Main 與 DXF Review 共用相同行為，沿用現行 schema 5 與設定 v1。真實換料／改派仍保留方案並標待驗證，不立即重驗或拆分成果；不更動 Solver 或工程限制。

## 現況與目標

「型式識別碼」是分區引用支撐型式的編號；「來源清單」是這次箭頭操作搬出支撐的一側；「附加匯入」是第一次完成 DXF Review 時，把資料加入已有工程的 Project。

| 操作 | Before：目前程式 | After：目標 |
|---|---|---|
| 設定型式 | 系統產生 T01 等編號，只能編輯名稱 | 可自行編輯識別碼，畫面移除型式名稱欄位與名稱文字 |
| 修改已使用型式的編號 | 尚無操作入口 | 同一草稿更新型式及所有分區引用，確定後一次提交 |
| 純型式改號的成果影響 | 檢查時以完整清冊改號實測，現行流程會把已通過的驗證改為 pending | 證明只有編號及引用改變後，保留目前判定與驗證有效性；原本待驗證者仍待驗證 |
| 左右搬移支撐 | 搬走的列消失，來源清單沒有接續選取 | 選取接續列、捲動至可見並把焦點回來源清單 |
| 附加匯入型式撞號 | 自動配新編號 | 停止交接、列出衝突，回 Review 修改後重試 |

## 主要流程

1. 從 Main 或 Review 開啟「設計分區與型式」，在型式頁新增或選取型式，填自訂識別碼及材料，不必再填名稱。
2. 編號驗證成功後更新草稿及分區引用；空白或重複編號顯示原因並保留輸入供修正，不部分改動引用。
3. 在分區頁選左側 S1、按向右，S1 加入右側，左側 S2 自動選取且取得操作焦點。向左亦在右側接續選取。
4. 多選以來源清單原可見順序中第一個被搬走的位置為接續位置：優先選其後尚存列；沒有後續列改選前一列；清單空就清除選取。
5. 按確定才沿入口原交易提交，取消丟棄草稿。附加匯入撞型式編號時整筆停止，回 Review 改編號後重試；取代匯入沿原完整取代流程。

## 不變事項

分區名稱及穩定分區 ID、成員資格與搜尋範圍、明確多選搬移、雙路不自動帶走另一支、材料來源及寬度比較不變。以 `unify-result-history-and-validation` 已實作的成果歷史／pending 流程為基準：真實工程／材料／歸屬修改保留全部方案與勾選，只標待驗證，不恢復舊立即材料重驗、容器拆分或 legacy 清除政策。所有工程限制、Solver 搜尋／評分／參數、Project schema 5、成果歷史 format_version 1 及設定 format_version 1 不變；缺設定區塊的 legacy 不自動建立分區清冊，舊 schema 的讀取適配沿現行政策。型式舊名稱保留為相容資料，不再作使用者欄位，細節見 design D1。

## Why

目前型式編號無法對應使用者自己的設計編碼，另外填名稱增加負擔。左右搬移後又要重新點回來源清單，讓逐支分區操作中斷；兩者都可在既有共用編輯器內改善。

## What Changes

### In Scope

- 新增／修改型式的自訂識別碼、唯一性驗證、引用同步與取消／失敗保護。
- 純改號的完整工程等價檢查、有效驗證證據轉接及 cache 保留；同次真實工程修改仍走統一 pending，不能只跳過 dirty 或 cache 判斷而留下失效驗證。
- 移除管理視窗、Main 型式欄位及 Review 工程資訊中的型式名稱顯示；保留識別碼與材料資訊。
- 雙向箭頭成功搬移後的選取、鍵盤焦點、可見位置與詳細資訊一致性，涵蓋多選、搜尋、尾端與空清單。
- **BREAKING（匯入操作政策）**：附加匯入的型式 ID 碰撞由自動改號改為整筆拒絕；不影響舊檔讀取。內部分區 ID 碰撞仍沿原映射。
- schema 5／設定 v1 往返、舊 schema 相容讀取與 Main／Review 整合回歸；不改持久化結構。

### Out of Scope

- 刪除舊檔名稱欄位、schema migration、legacy 轉換或新的型式代碼欄位。
- 改分區識別碼編輯方式、清單排序、拖放、批次匯入型式或自動合併撞號型式。
- 工程規則、成果演算法、Solver 調參、材料／庫存政策及新增匯出欄位。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `support-design-zone-settings`：沿用前置 change 的完整 capability path，補充可編輯型式識別碼、無名稱的顯示、來源清單連續操作，以及附加匯入撞號拒絕。

## Impact

- Presentation：共用 `support_design_settings_dialog.py`、`main.py` 型式顯示、`dxf_import/dialog.py` 型式顯示。
- Domain／Application：提供純型式改號與引用同步，沿 `support_design_editing.py` → `support_design_result_changes.py` → `history_input_changes.py` 提交；補齊純改號的完整等價與現有驗證 proof 轉接，保留 `result_validation.py` 的 freshness／stale 防護；調整 `support_design_import.py` 型式碰撞政策。
- Persistence：維持 schema 5、成果歷史 v1、設定 v1 與必填 name 相容欄位，不改 loader 接受範圍；舊 schema 4 含歷史改號資料仍按現行 adapter 讀取，不寫回舊格式或新增 retained source。
- 測試：設定、驗證 proof／freshness、history input changes、runtime cache、GUI、Main／Review、附加／取代與 schema 5／舊檔往返，另跑既有 boundary tests。
- 長期文件：實作驗證後局部更新 WORKFLOW／DOMAIN 的使用者識別與撞號流程；架構 ownership 與 Solver truth 不變，無新 dependency。

## 前置關係與待確認事項

2026-10-24 更新結束前查核：`add-support-design-zones-and-forms` 已 44/44 完成，仍在 active changes、未同步／封存；成果歷史 change 已 50/50 完成且封存至 `archive/2026-10-24-unify-result-history-and-validation`，其成果政策已同步 main。`support-design-zone-settings` 主規格目前有「設定必須以完整草稿一次套用」「材料變更必須同步既有成果」「專案模式必須以設定區塊明確分流」三條，尚缺本 delta 三個 MODIFIED 所對應的原分區條款。現行程式已為 schema 5，這些功能不用重做；原分區的成果 effects 以已成立的主規格為準。

本 change 的實作不必等待原分區封存。同步／封存前須以目前 main 中已成立的成果政策為基準，補齊原分區完整 capability 的未同步條款；與現有主規格同標題者保留／合併較新的成果歷史契約，不能讓較舊 ADDED 覆蓋它們；最後套入本 change 的自訂碼／接續選取／撞號拒絕 delta 並逐條驗證 main specs。同步另循對應流程，本次不修改其他 change、不直接寫 main specs，也不為了通過驗證把缺少基準的 MODIFIED 假改成新 capability。

產品決策已關閉：型式撞號拒絕已由使用者確認。小型實作選擇：識別碼沿既有 trim 後區分大小寫比較；新增型式可保留可覆寫的建議編號；既有名稱只作相容保存。若要刪除保存欄位、改成大小寫不敏感或自動合併型式，必須重新調整本提案，不能在實作時默改。
