# 修正圍令切割的角撐逐筆轉接判定

## 閱讀導航

| 優先級 | 現在要回答的問題 | 文件／段落 | 閱讀目的 |
| --- | --- | --- | --- |
| P0 現在必讀 | 為什麼 Y1A／W2 在 28,000 mm 無法切割？ | 本提案「快速摘要」「現況與目標」 | 確認問題是角撐身分誤判，不是 300 mm 禁止範圍 |
| P0 現在必讀 | 修正後什麼情況應放行或拒絕？ | 本提案「主要流程」「不變事項」 | 確認逐筆保護角撐關係的產品邊界 |
| P0 現在必讀 | 本次會改到哪裡？ | 本提案「In Scope」「Out of Scope」 | 避免擴張到角撐辨識、Solver 或無關重構 |
| P1 實作前閱讀 | 現行切割的精確契約是什麼？ | `openspec/specs/dxf-waler-splitting/spec.md`：「切割前保護事實與切割後工程事實必須分離」「設定繼承與連接重建必須一致」 | 對齊 Gate 2、逐筆關係保護與原子失敗語意 |
| P1 實作前閱讀 | 技術上如何證明逐筆關係被完整保存？ | 本 change 後續 `design.md`，以及 `dxf_import/waler_split.py`、`dxf_import/waler_split_relations.py` | 使用 relation preservation evidence exact matching，不以 raw source handles 單獨配對 |
| P2 需要時再讀 | 取消與重播如何共用相同保護？ | `openspec/specs/dxf-waler-splitting/spec.md`：「再次切割與取消必須遵守後做先取消」「切割紀錄必須可安全保存與重建」 | 修改共用 validator 或 replay／cancel 路徑時再讀 |

本次可以先跳過 Solver 搜尋／評分、材料比例、雙圍令共享配置、CornerBrace 辨識演算法與其他 DXF recognition specs；它們不是這個誤判的來源。

## 快速摘要

- Y1A 的 CB27、CB28 是兩支不同角撐，但共享同一個 DXF source handle；現行切割後驗證只用這個來源身分搜尋，因而每筆都找到兩個候選並誤判為無法唯一轉接。
- W2 從目前起點量測 28,000 mm 已通過長度與 300 mm 禁止點檢查；阻擋發生在 Gate 2 的角撐關係保護。
- 修正後應逐筆確認原角撐關係仍對應同一支角撐、同一支撐端、正確子圍令及相同工程接點／長度；共享 source handle 本身不得製造假歧義。
- 若角撐關係真的遺失、重複、改指或工程數值改變，仍拒絕整筆切割並保持零副作用。
- 不變更 300 mm 工程限制、角撐辨識結果、原始 DXF、Solver、UI 或 persistence schema。

## 現況與目標

| | 現況（Before） | 目標（After） |
| --- | --- | --- |
| 角撐關係保存 | 以 `corner_brace` source handle 作為主要配對條件；同一來源含兩支角撐時，CB27 與 CB28 都成為候選 | 以完整 relation preservation evidence 逐筆 exact matching；共享來源仍只表示 DXF lineage |
| Y1A／W2 28,000 mm | Gate 1 通過，Gate 2 誤報「既有有效角撐限制無法完整轉接」 | 若所有逐筆角撐關係與其他既有檢查皆成立，允許切割 |
| 真正不安全的切割 | 會被拒絕 | 繼續被拒絕；不因修正假歧義而放寬保護 |
| 失敗副作用 | 原子 rollback | 維持原子 rollback |

本提案中的「逐筆角撐關係」是指切割前已成立的一筆 CornerBrace 對 Waler／Strut terminal 的正式工程連接。完整 relation preservation evidence 由既有 source、terminal、接點、固定長度與孔位事實組成，用來證明 committed relation 在 staged state 被完整、唯一保存；它不是永久 CornerBrace identity，也不進入 persistence。

## 主要流程

```text
使用者輸入切割距離
        |
        v
Gate 0：Parent 與必要關係完整
        |
        v
Gate 1：長度與每個禁止點距離 >= 300 mm
        |
        v
建立 staged children 並重建關係
        |
        v
逐筆核對 committed CornerBrace relation
        |
        +--> 唯一且工程事實相同 --> 繼續其餘 Gate 2 檢查
        |
        +--> 遺失／重複／改指／工程事實改變 --> 拒絕整筆切割
```

Y1A／W2 的驗收基準之一是：28,000 mm 不得再只因 CB27、CB28 共享來源而被判定為角撐轉接歧義；仍須通過所有其他既有 Gate 2 檢查後才能提交。

## 不變事項

- 切點與每個有效禁止點仍須相距至少 300 mm；`< 300 mm` 拒絕，`= 300 mm` 通過此項檢查。
- 切割後每一筆必要 Strut、Brace、CornerBrace 與有效雙路支撐仍須完整保留。
- 不以顯示順序、集合順序或「附近看起來像」作為安全配對依據。
- 不修改原始 DXF source handles，不合併 CB27／CB28，也不重新執行或放寬 CornerBrace recognition。
- 切割與取消仍採原子提交；驗證失敗時 Parent、關係、history、設定、高程、確認與 revision 保持原狀。

## Why

現行 Gate 2 把 CornerBrace 的來源身分誤當成足以唯一辨識構件的身分；當一個 DXF 來源合法產生兩支角撐時，安全切割會被系統性拒絕。Y1A／W2 的 28,000 mm 案例已證明禁止點避讓合格且原角撐工程事實可保留，因此需要修正逐筆轉接判定。

## What Changes

- 角撐切割保護事實與 staged 關係核對 SHALL 使用能區分同來源內不同 CornerBrace relation 的完整 relation preservation evidence 進行 exact matching。
- 同一 source handle 對應多支角撐時，系統 SHALL 對每筆 committed relation 找到其唯一、語意等價的 staged relation，而不是把同來源的 sibling 全部視為同一候選。
- 核對 SHALL 同時保護原 CornerBrace、Strut terminal、目標 Waler child、接點、固定長度與孔位 station 等既有工程事實。
- 切割、取消與 replay 若共用同一角撐關係 validator，SHALL 採一致的一對一語意，避免 session、取消或重開後出現不同結果。
- 新增共享 source handle 的雙角撐回歸案例，並以 Y1A／W2 28,000 mm 覆蓋實際問題；同時保留真正遺失、重複、改指與數值變更的拒絕案例。

## Scope

### In Scope

- `dxf-waler-splitting` Gate 2 的 CornerBrace relation 一對一保護語意。
- 建立或沿用可逐筆區分同來源 sibling CornerBrace 的 transient relation preservation evidence；不建立永久 member key。
- 新切割、取消與 replay 共用路徑的相容性驗證。
- Y1A／W2 28,000 mm 與合成共享來源角撐案例的 focused regression。

### Out of Scope

- 調整 300 mm 禁止切割範圍、最小構件長度或任何 Domain engineering boundary。
- 修改 CornerBrace 幾何辨識、修復工具、命名方式或 CB 編號分配。
- 修改 Strut／Brace／雙路支撐規則、Solver scoring、材料政策或搜尋參數。
- 修改 UI 操作、DXF／Project persistence schema 或完成匯入 row contract。
- 清理其他 identity technical debt 或重構整個 DXF 關係模型。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-waler-splitting`：明確要求 Gate 2 在多支 CornerBrace 共享相同 raw source handles 時，仍須逐筆保護並唯一核對 committed relation；只有真實關係不唯一或工程事實改變才拒絕。

## Impact

- **預期受影響程式**：`dxf_import/waler_split.py` 的切割前角撐保護事實，以及 `dxf_import/waler_split_relations.py` 的 staged relation 核對；若共用 contract 需要傳遞穩定證據，會連帶檢查 `waler_split_transaction.py` 與 `waler_split_replay.py`，但不改其 transaction ownership。
- **預期受影響測試**：圍令切割 geometry／workflow／lifecycle／replay 測試，以及一個從 Y1A 實際資料重現 W2 的 focused regression。
- **API／資料相容性**：不預期修改公開 UI、Project rows、Review persistence schema 或外部 dependency。切割保護事實是 mutation 期間的暫時 proof；若 design 發現必須持久化新身分，須先回到 proposal 重新評估 scope。
- **Architecture／Domain／Solver truth**：不改 Architecture dependency direction、Domain 的 300 mm hard constraint 或 Solver truth。這是既有 workflow contract 的明確化與實作修正；完成後若長期文件原敘述仍正確，不更新長期文件。

## 已確認的實作邊界

- 使用既有 committed connection facts 建立 transient relation preservation evidence，不依賴 CB 顯示 ID、集合順序或 proximity fallback。
- 若 staged 受保護工程事實改變，exact matching 可以得到零 candidate；它與 relation 遺失都安全拒絕，本 change 不要求進一步區分 diagnostics。
- Y1A／W2 28,000 mm 已以相同資料模型確認完整 evidence 可逐筆唯一配對，且沒有第二個 Gate 2 blocker。
