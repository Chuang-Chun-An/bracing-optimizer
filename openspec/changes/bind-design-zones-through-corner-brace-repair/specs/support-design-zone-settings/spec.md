## 閱讀導航

- **必讀**：ADDED「人工修補後的角撐必須保留並可調整設計分區」全部 scenario。
- **條件式閱讀**：實作舊高程模式相關部分時，對照主規格 `member-elevation-persistence`「相同來源重建須恢復個別高程且不得依顯示編號猜配」。
- **可先跳過**：本 capability 其他既有 Requirement 均不變。
- **分類**：本 Requirement 為 Product contract 與資料契約（設定如何對應到修補後的構件）；不新增 Engineering Hard Constraint、Solver Preference 或 Heuristic。

## ADDED Requirements

### Requirement: 人工修補後的角撐必須保留並可調整設計分區

第二版設計分區模式下，使用者採用角撐修補、修補目標是**已辨識且已有構件身分**的角撐時，系統 SHALL 由該修補指令產生一筆身分對應：修補前身分 → 修補後身分（修補 subject key）。分區設定 MUST NOT 因此被改寫；Review 設計清單、高程投影與材料投影 SHALL 經由此對應，以修補前身分的既有歸屬解析修補後的角撐。

對應只在下列條件全部成立時產生；任一不成立 SHALL 不產生對應，修補後的角撐依現行行為顯示需處理，MUST NOT 以顯示編號、幾何相近或第一筆猜配：
- 修補前與修補後身分都存在且不相同；
- 修補前身分目前沒有指向其他身分的對應；
- 沒有其他對應已指向修補後身分；
- 修補前與修補後身分的來源角色、正規化來源 identity 相同。

修補目標是辨識失敗來源（目前沒有正式角撐）時，系統 MUST NOT 產生對應；新建立的角撐 SHALL 與其他新構件相同，起始沒有分區。

設計分區設定 SHALL 接受角撐修補身分作為角撐構件歸屬的 key，使修補後的角撐可加入、移出或改指派分區；其他角色 MUST NOT 接受此格式，非角撐修補身分的格式驗證維持不變。

存檔後重新開啟並重播修補時，系統 SHALL 以相同條件再次產生同一筆對應，使分區、高程、材料與連接結果與存檔前相同。對應本身 MUST NOT 寫入存檔；它只由修補重播產生。

舊高程模式（非第二版）的高程搬移結果 MUST 與本 Requirement 實作前相同。

#### Scenario: 修補已辨識角撐後留在原分區

- **WHEN** 第二版模式下，角撐 CB1 屬分區 DZ1（高程 0），使用者採用 CB1 的修補候選
- **THEN** 修補後的 CB1 SHALL 屬 DZ1，Review 高程為 0，材料照 DZ1 型式
- **AND** 設計清單 MUST NOT 出現原身分的「來源失效或無法唯一對應，待處理」項目
- **AND** 分區設定中的歸屬 key SHALL 維持修補前身分

#### Scenario: 存檔重開後結果不變

- **WHEN** 上一情境修補完成後存檔、關閉並重新開啟審查（重新辨識並重播修補）
- **THEN** CB1 SHALL 仍屬 DZ1、高程 0、已連接
- **AND** MUST NOT 新增 `CORNER_BRACE_CONNECTION_INVALID`、`ELEVATION_RELATION_REQUIRES_REVIEW`，修補 MUST NOT 變成待處理的人工修改

#### Scenario: 修補後改指派到其他分區

- **WHEN** 修補後的角撐在設計分區設定中被改指派到分區 DZ2
- **THEN** 系統 SHALL 接受，該角撐高程與材料照 DZ2
- **AND** 存檔重開後 SHALL 仍屬 DZ2

#### Scenario: 由辨識失敗來源建立的新角撐

- **WHEN** 使用者對辨識失敗的角撐來源採用修補，建立新角撐
- **THEN** 系統 MUST NOT 產生身分對應，新角撐起始沒有分區
- **AND** 使用者 SHALL 可將它加入任一分區，key 為其修補身分，存檔重開後維持

#### Scenario: 對應衝突時不猜

- **WHEN** 修補前身分已有指向其他身分的對應，或另一筆對應已指向修補後身分
- **THEN** 系統 MUST NOT 產生新對應，也 MUST NOT 改寫既有對應
- **AND** 修補後的角撐 SHALL 依現行行為顯示需處理

#### Scenario: 其他角色不接受修補身分格式

- **WHEN** 分區設定中，非角撐角色的歸屬 key 使用角撐修補身分格式
- **THEN** 系統 SHALL 照舊以「Review 設定的來源身分與構件種類不符」拒絕

#### Scenario: 舊高程模式結果不變

- **WHEN** 非第二版模式下修補已有高程的角撐，並存檔重開
- **THEN** 高程記錄的搬移、恢復與需重設判斷 MUST 與本 Requirement 實作前相同
