# Proposal

## 閱讀導航

- **P0 現在必讀（3 項）**：本文件「快速摘要」「現況與目標」「In Scope／Out of Scope」；[既有分區規格](../../specs/support-design-zone-settings/spec.md) 的「支撐歸屬必須在同頁左右清單編輯」；本 change 的 delta spec「跨區改派必須先退出原分區」。
- **P1 實作前閱讀**：`design.md` 的 Decision 1「候選清單只收未分區構件」、Decision 2「向右搬移重新驗證未分區狀態」與 Decision 3「退出仍沿既有草稿與提交邊界」；`tasks.md` 對應的 UI 與 focused tests。
- **P2 需要時再讀**：若修改提交或成果狀態，才讀既有規格「設定必須以完整草稿一次套用」及「材料變更必須同步既有成果」。本次可先跳過 Solver、寬度比較、型式改號、首次匯入交接與保存 schema 章節。

## 快速摘要

- 現況允許已屬 A 區的構件，在 B 區左側直接按「→」改派，容易被理解成同時加入兩區。
- 改為兩步驟：先在 A 區按「←」退出，成為未分區；再切到 B 區按「→」加入。
- B 區的可加入清單不再列出 A 區構件；搜尋也不能把其他分區構件帶回候選清單。
- 規則適用 Main 與 DXF Review 的圍令、支撐、斜撐、角撐；不改變每個一般構件至多歸屬一區的資料契約。
- 不修改 Solver、成果保留／pending 政策、雙路 partner 規則或 persistence schema。

## 現況與目標

「退出」指把構件的草稿歸屬清空，使其成為未分區；不是刪除構件或解除雙路身分。

| | Before | After |
|---|---|---|
| 其他分區構件 | 顯示在目前分區左側 | 不顯示在目前分區的可加入清單 |
| 跨區操作 | 在目標區直接按「→」即可改派 | 必須先回原區按「←」，再到目標區按「→」 |
| 草稿歸屬 | 可由 A 直接覆寫為 B | 使用者操作必須經過 A → 未分區 → B |
| 單一歸屬 | 最終 state 至多一區 | 維持不變 |

## 主要流程

```text
A 區「已加入本區」選取構件
  → 按「←」退出 A 區
  → 構件成為未分區
  → 切換 B 區
  → 在「未分區」候選中選取構件
  → 按「→」加入 B 區
```

若使用者尚未退出 A 區，B 區不提供該構件作為可加入候選，因此不會發生直接覆寫歸屬。

## 不變事項

- Domain 最終設定仍以 `(role, member_id)` 保證每個一般構件至多一個分區歸屬。
- 左右箭頭仍只修改明確選取的構件；搜尋、切區、切種類本身不搬移構件。
- 退出不刪除幾何、構件、SharedLayoutGroup、partner、歷史成果或選用；成果仍沿既有 pending 政策。
- 不改 Solver scoring、候選生成、合法性、Jack、材料比例或任何搜尋參數。
- 不新增保存欄位、schema migration 或跨 owner 同步；Main 與 Live Review 維持各自草稿與提交邊界。

## Why

目前「未加入本區」包含其他分區構件，並允許在目標分區直接改派；雖然資料不會形成雙重歸屬，但操作容易讓使用者誤認為同一構件可加入多區。要求先退出原分區，可讓跨區變更成為清楚、可觀察的兩步驟操作。

## What Changes

- **BREAKING**：移除從其他分區直接加入目前分區的操作；既有一步改派改為先退出、再加入。
- 左側可加入清單只顯示目前未分區且具加入資格的同類構件，不顯示其他分區構件。
- 向右搬移只接受搬移當下仍未分區的明確選取構件；過期或偽造的別區選取不得覆寫原歸屬。
- 向左退出後，構件立即在同一完整草稿中成為未分區，之後才可於其他分區加入。
- Main 與 DXF Review 的共用多類構件介面，以及仍使用既有支撐專用對話框的相容入口，採用相同操作規則。
- 更新兩個設定對話框的 focused GUI 測試，涵蓋斜撐與其他一般構件、搜尋、多選及過期選取。

## In Scope

- v2「設計分區與型式」中圍令、支撐、斜撐、角撐的左右清單與箭頭操作。
- Main 與 DXF Review 草稿內的分區退出、候選顯示及加入資格。
- 防止 UI 事件或過期選取直接把別區 assignment 覆寫為目前分區。
- 與新操作相關的焦點接續、搜尋及多選測試調整。

## Out of Scope

- legacy 模式的自由 `Zoning` 文字編輯或既有單筆資料編輯契約。
- 改變「每個構件至多一區」的 Domain 資料模型或 persistence 格式。
- 新增跨區確認對話框、拖放操作、批次跨區精靈或 undo history。
- 自動搬移雙路 partner、解除配對、改 SharedLayoutGroup 或更改跨區驗證。
- Solver、成果內容、材料解析、高程規則及 DXF 辨識邏輯。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `support-design-zone-settings`：將一般構件的跨區直接改派改為「先退出原分區，再加入目標分區」，並限制左側候選與向右搬移只接受未分區構件。

## Impact

- **Presentation**：`bracing_optimizer/presentation/dialogs/member_design_settings_dialog.py` 與 `support_design_settings_dialog.py` 的候選清單及搬移 guard。
- **Domain/Application**：不修改工程規則、交易流程或 persistence；正式 assignment 仍是單一真相。
- **Tests**：集中修改 `tests/test_member_design_settings_gui.py` 與 `tests/test_support_design_settings_gui.py`，另跑最接近的既有分區 regression。
- **Architecture**：沿用既有 Presentation → Domain/Application dependency，不改 Architecture truth。
- **Domain**：單一歸屬 truth 不變；改變的是使用者可執行的 workflow，不是工程合法性定義。
- **Solver**：無影響，不需閱讀或修改 `docs/SOLVER.md` 與 Solver regression。
- **Workflow**：使用者可見的草稿搬移流程改為兩步驟；完整草稿、原子提交、取消與 pending 行為不變。本 change 不修改長期 `docs/WORKFLOW.md`。

## 尚未決定的事項

無產品層級未決事項。按鈕停用或提示文字的具體呈現屬 Implementation Choice，但不得讓其他分區構件重新成為可直接加入的候選；若實作發現 Main 與 Review 並未共用相同搬移 contract，需重新評估共用 guard 的放置位置，不得放寬本 proposal 的兩步驟行為。
