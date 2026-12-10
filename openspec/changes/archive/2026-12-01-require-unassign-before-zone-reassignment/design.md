# Design

## 閱讀導航

- **P0 現在必讀**：Decision 1「候選清單只收未分區構件」、Decision 2「向右搬移重新驗證未分區狀態」、Decision 3「退出仍沿既有草稿與提交邊界」。
- **P1 實作前閱讀**：修改多類構件視窗讀 Decision 4；修改相容支撐視窗讀 Decision 5；撰寫測試讀「決策對照」與「風險／取捨」。
- **P2 需要時再讀**：只有發現 persistence 或成果生命週期受影響時才讀「相容性與 Migration Plan」；本次不需閱讀 Solver 設計。

## 方案摘要

```text
assignments（草稿單一真相）
  ├─ zone_id == current_zone → 右側「已加入本區」
  ├─ 沒有 assignment        → 左側「未分區」
  └─ zone_id == other_zone   → 兩側都不顯示

向左：current_zone → 未分區
向右：未分區 → current_zone
```

「候選」在本 change 中專指可由左側向右加入目前分區的構件；「退出」是刪除草稿中的 assignment，不刪除構件；「過期選取」是 UI 仍帶有某列 key，但目前草稿 assignment 已在其他事件中改變。

## 決策對照

| Decision | 對應 Spec | 對應 Tasks |
|---|---|---|
| Decision 1：左側只投影未分區構件 |「從其他分區批次移入」| 1.1、2.1 |
| Decision 2：向右搬移前按目前草稿重驗 |「過期或偽造選取不得直接覆寫」| 1.2、2.2 |
| Decision 3：兩步操作留在同一完整草稿 |「先退出再加入另一分區」| 1.3、2.1 |
| Decision 4：四類一般構件共用相同行為 | Requirement 主文及斜撐適用範圍 | 1.1、2.1 |
| Decision 5：相容支撐視窗同步收斂 | Requirement 的 Main／Review 一致性 | 1.4、2.3 |

## Context

動機見 [proposal.md](proposal.md#why)。目前兩個設定對話框都以 `assignments` 草稿字典投影左右清單：右側判斷 `zone_id == current_zone`，左側則接收所有「不在目前區」的 eligible 構件；`move_right()` 最終直接執行 `assignments[key] = current_zone`，因此可一步覆寫別區歸屬。

既有 Domain `MemberDesignSettings` 已以 `(role, member_id)` 唯一性保證正式設定不會同時存在兩個分區 assignment。這次改的是 Presentation 草稿操作契約，不是 Domain 工程合法性，也不需要 Solver 或 persistence 變更。

## Goals / Non-Goals

**Goals:**

- 讓 UI 可加入候選與使用者看到的「未分區」語意一致。
- 任何向右操作都不能把別區 assignment 直接覆寫。
- Main、DXF Review、多類構件與相容支撐入口採相同行為。
- 保留完整草稿、原子提交、取消、pending 與焦點接續語意。

**Non-Goals:**

- 不禁止最終形成跨區 SharedLayoutGroup；只要求單支搬移經過未分區。
- 不把操作順序寫入持久化資料，也不建立 audit log／undo stack。
- 不在 Domain 禁止 Application 以完整設定交易改變歸屬；Domain 仍只驗證最終 state。
- 不調整 legacy 單筆 `Zoning` 編輯、Solver 或 DXF recognition。

## Decisions

### Decision 1：候選清單只收未分區構件

左右清單應直接從同一份 `assignments` 草稿投影：右側收目前區、左側只收沒有 assignment 的 eligible 構件；屬其他區者不出現在任一側。搜尋必須在投影後的集合內過濾，不能先搜尋全構件再繞過歸屬條件。

這使畫面本身表達「先退出」規則，並避免用警告文字補救一個仍可直接操作的入口。

**Rejected alternative：** 左側仍列其他區，但停用列或按下時提示。拒絕原因是 ttk Treeview 的逐列停用需要額外 UI 狀態，仍保留「好像可以加入」的混淆，而且搜尋／鍵盤事件較容易形成旁路。

### Decision 2：向右搬移重新驗證未分區狀態

清單過濾不是唯一防線。`move_right` 的共同搬移路徑必須在寫入前，依目前 `assignments` 草稿逐一確認 key 沒有 assignment。只有仍未分區的選取者可以寫入 `current_zone`；已屬任何區的 key 保留原值。

批次中若混有有效與失效 key，採逐構件處理：有效未分區構件正常加入，失效構件保持原歸屬。這延續既有「只修改明確且具資格選取者」語意，也避免因單一過期 key 回滾使用者同批有效選取。UI 可顯示簡短原因，但不得改變處理結果。

**Rejected alternative：** 只靠 `_refresh_members()` 隱藏其他區。拒絕原因是測試、事件排序或未來呼叫者仍可能把過期 key 傳入搬移方法，直接覆寫風險未消失。

### Decision 3：退出仍沿既有完整草稿與提交邊界

向左操作沿用刪除草稿 assignment 的做法；退出 A、切換 B、加入 B 都只更新同一個對話框草稿。使用者按確定時仍提交最終完整 `MemberDesignSettings`，取消則丟棄全部步驟。Application 不需要接收中間的未分區 commit，正式 Project／Review 也不會短暫暴露中間狀態。

因此「必須先退出」是可觀察的 UI 操作順序，而不是要求正式 persistence 保存一次未分區版本。

**Rejected alternative：** 每次退出立即提交，再開啟目標區加入。拒絕原因是破壞既有原子草稿與取消契約，並會額外觸發 pending／dirty 變化。

### Decision 4：四類一般構件共用草稿規則

多類構件視窗的 `member.role` 只決定當前種類與顯示，候選／搬移判斷不依 role 建立分支。因此圍令、支撐、斜撐、角撐共享相同未分區條件，斜撐不建立特例。

`assignments` 是 single source of truth；不得另建 `available_members` mutable cache，避免切區、搜尋或切種類後與草稿 drift。清單每次由 `members + assignments + current_zone + eligible + search` 重新投影。

### Decision 5：相容支撐視窗採相同 guard

現有 `support_design_settings_dialog.py` 仍有自己的清單投影與搬移實作。為避免兩入口行為不同，應同步套用「左側只收未分區」與「向右前重驗」兩項規則。若實作時可在不擴大 scope 的前提下抽出小型 pure helper，可共用候選判斷；不得為本 change 重構完整 dialog hierarchy。

**Rejected alternative：** 只改多類構件視窗。拒絕原因是相容入口仍可能直接跨區，形成第二套 workflow truth。

## Architecture Alignment

本 change 沿用既有 Architecture，不修改 layer responsibility：

```text
Presentation dialog
  → 編輯獨立 MemberDesignSettings 草稿
  → Application 既有 submit transaction
  → Domain 驗證最終單一歸屬
```

- **Presentation（受影響）**：決定清單可見性、處理箭頭事件、阻止過期 UI 選取覆寫。
- **Application（不預期修改）**：維持完整草稿提交、baseline／stale guard 與 owner transaction。
- **Domain（不修改 contract）**：`MemberDesignSettings.assignments` 仍是正式單一歸屬真相。
- **Algorithms／Infrastructure（不受影響）**：不改 Solver、DXF、保存格式或 migration。

dependency direction 維持 Presentation → Application／Domain；Presentation 不推導工程合法性，只執行已確認的互動規則。

## 相容性與 Persistence Impact

- 已保存 Project／paused Review 不需 migration；載入後既有 assignment 原樣保留。
- 使用者開啟設定時，其他區構件不再出現在目前區左側，但仍可在其原區右側退出。
- 正式 payload、`format_version` 與 assignment schema 均不變，不新增 migration 或 round-trip 實作工作。

## 風險／取捨

- **[使用者找不到其他區構件]** → 左側欄名改為「未分區」，右側仍顯示目前區；構件可在原區找到並退出，測試覆蓋切區流程。
- **[只隱藏但事件仍可覆寫]** → Decision 2 在 mutation 前重驗目前草稿，不依 Treeview 可見狀態。
- **[兩個 dialog 行為漂移]** → 同步修改與對稱測試；若抽 helper，只限純候選／guard 邏輯。
- **[批次部分成功造成困惑]** → 保留有效選取的既有批次效率；focused test 明確驗證有效與失效 key 的結果。
- **[焦點接續 regression]** → 接續仍以來源當前可見順序計算；其他區被排除後，以新的可見集合更新既有測試期望。

## Migration Plan

1. 先以 focused tests 固定多類構件與相容支撐入口的新候選集合、兩步搬移及 guard。
2. 修改清單投影與向右 mutation guard，不變更 submit／Domain／persistence。
3. 執行兩組 GUI tests、最接近的分區 regression 與 OpenSpec 驗證。

## Open Questions

無。提示採 inline error、狀態列或不額外顯示，屬不改變規格與 task breakdown 的 Implementation Choice。
