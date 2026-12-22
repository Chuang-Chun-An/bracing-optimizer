# dxf-corner-brace-canonical-finite-support-core 差異規格

## 閱讀導航

- **P0 現在必讀**：R11 本文與三個情境。
- **P1 實作前閱讀**：`design.md`「改寫項目 W1–W4」。
- **P2 需要時再讀**：主規格 R1（同 root 重用與不得跨 operation cache）、R9（驗收）。
- **可先跳過**：主規格其他 Requirement；本差異不修改它們。

## ADDED Requirements

### Requirement: R11 效能改寫必須結果等價且保留全部檢查

角撐有限支持核心、支持稽核、不可變檢查與端板來源圖的效能改寫 SHALL 只改變計算方式，不改變任何輸出。對相同輸入，改寫後 SHALL 產生與改寫前完全相同的值：支持、alias、稽核結果、例外型別、來源圖節點／邊／輪廓與不安全節點，以及其後的辨識結果、訊息與序列化內容。

改寫 MUST NOT 刪除、略過或放寬既有檢查，包含：
- 獨立稽核；
- 不可變值遞迴檢查；
- 交點 memo 的依賴與輸入檢查；
- operation、fingerprint 與 context 驗證。

預先排除 SHALL 只用於可證明不可能成立的配對：
- 範圍框預篩的安全距離 MUST 以具名常數表示；
- 該距離 MUST 大於既有幾何精度加上浮點誤差。

改寫 MUST NOT 依圖名、圖塊名、構件數、座標範圍或特定範例圖的特徵分支。新增常數 MUST 寫明其所依據的既有規則，MUST NOT 依量測結果調整。效能驗收 SHALL 涵蓋全部 assets 範例圖；任何一份變慢超過 5% 都 SHALL 視為未通過。

改寫產生的中間值 SHALL 只存在於單次函式呼叫內。唯一例外是依 Python 型別對應的 dataclass 欄位名稱表：它只描述程式結構，不含任何辨識證據。改寫 MUST NOT 新增跨呼叫、跨 root 或跨 operation 的證據 cache。

#### Scenario: 合成輸入改寫前後相同

- **WHEN** 以涵蓋重疊、反向重複、共線、相距遠及剛好在精度邊界的合成線段，分別執行改寫前的參考寫法與改寫後的寫法
- **THEN** 兩者的支持、稽核結果、來源圖與例外 SHALL 完全相同

#### Scenario: 隨機輸入改寫前後相同

- **WHEN** 以固定種子隨機產生數千組線段，包含重疊、相接、精度與 margin 邊界附近、極遠、極短及大座標，分別執行改寫前後的寫法
- **THEN** 每一組輸出與例外 SHALL 完全相同

#### Scenario: 範例圖辨識結果不變且不變慢

- **WHEN** 以改寫前後的程式分別辨識 `assets/sample_dxf/` 的全部範例圖
- **THEN** 構件、角撐本體、連接、訊息、診斷與序列化內容 SHALL 逐項相同
- **AND** 每一份的中位數辨識時間 SHALL 不比改寫前慢超過 5%

#### Scenario: 遭竄改的資料仍被拒絕

- **WHEN** 不可變紀錄的欄位被替換成 list 等可變值，或其子類別包含可變值
- **THEN** 不可變檢查 SHALL 與改寫前一樣拋出 TypeError，稽核 SHALL 一樣回傳 False
