# Spec Delta

## 閱讀導航

- **P0／現在必讀**：「可靠 Review member 可進待選清單」與 Y29 B12～B19 scenarios。
- **P1／實作前閱讀**：[design.md](../../design.md) D1、D3 與 Stop Gate B。
- **P2／需要時再讀**：pending 與 Presentation delta；正式連接算法及 Solver 不在本 delta。

## ADDED Requirements

### Requirement: 設計分區待選資格必須與正式連接及 pending 分離

DXF Review SHALL 讓來源身分唯一可追溯、本體或軸線可靠，且沒有使 member 本身失效之來源／幾何錯誤的 member 出現在設計分區待選清單。

正式連接未完成、`selection_source == "unresolved"` 或未分類為 pending，MUST NOT 單獨構成排除理由。Warning MUST NOT 自動取消待選資格。

來源重複造成 member identity 不唯一、軸線失敗、不可靠本體或其他使 member 本身失效的 error／critical，SHALL 維持不可選。

#### Scenario: 可進待選但目前仍是 error

- **WHEN** member 的來源及本體／軸線可靠
- **AND** 正式連接失敗原因不符合 pending
- **THEN** member SHALL 出現在待選清單
- **AND** 顯示 SHALL 維持 error

#### Scenario: 可進待選且為 pending

- **WHEN** member 是可靠 Review member
- **AND** structured assessment 證明只有目前高程不符
- **THEN** member SHALL 出現在待選清單
- **AND** Review projection MAY 顯示 pending

#### Scenario: Member 本身不可靠

- **WHEN** 來源身分不唯一，或本體／軸線存在 completion-blocking 幾何錯誤
- **THEN** member MUST NOT 成為設計分區待選項目
- **AND** 系統 SHALL 保留原有 blocker

### Requirement: Y29 第一層 B12 至 B19 必須保留調整入口但維持 error

Y29 第一層 B12～B19 SHALL 全部出現在設計分區待選清單。它們目前 MUST NOT 分類為 pending，因現有幾何證據沒有在另一既有高程形成完整且唯一的兩端關係。

#### Scenario: B12、B18、B19

- **WHEN** 系統評估 Y29 第一層 B12、B18 或 B19
- **THEN** W6 一端成立、另一端缺失的結果 SHALL 維持 error
- **AND** 該 Brace SHALL 保留於待選清單

#### Scenario: B13 至 B17

- **WHEN** 系統評估 Y29 第一層 B13、B14、B15、B16 或 B17
- **THEN** W2 一端成立、另一端缺失的結果 SHALL 維持 error
- **AND** 該 Brace SHALL 保留於待選清單

#### Scenario: 使用者只改派部分 Brace

- **WHEN** 使用者只選取 B12、B15 與 B19 進行分區改派
- **THEN** 改派 SHALL 只變更這三支 member 的設定
- **AND** 其他 B13、B14、B16、B17、B18 的設定 MUST 保持不變
- **AND** 正式關係 SHALL 在提交後完整重算

### Requirement: 歷史 B15 歧義不得因待選資格而降級

`Y29_test.dxf` 的 B15 與 Y29 第一層 B15 SHALL 視為不同 fixture 案例。歷史 B15 的 W18／W19 歧義 SHALL 維持 error；若其來源及軸線可靠，仍 MAY 保留於設計分區待選清單。

#### Scenario: 歷史 B15 有 W18／W19 多解

- **WHEN** `Y29_test.dxf` B15 同一端存在 W18 與 W19 合法候選
- **THEN** 顯示 SHALL 維持 blocking ambiguity error
- **AND** MUST NOT 分類為 pending
- **AND** 可靠 member 的待選資格 SHALL 獨立判斷
