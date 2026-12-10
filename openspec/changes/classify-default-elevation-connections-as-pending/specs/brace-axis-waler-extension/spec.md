# Spec Delta

## 閱讀導航

- **P0／現在必讀**：可靠 Brace 軸線保留與 pending 邊界。
- **P1／實作前閱讀**：[design.md](../../design.md) D2、D3，以及 pending capability delta。
- **P2／需要時再讀**：Y29 fixtures 的 B15 差異；既有 recognition outline 規則不在本次修改範圍。

## ADDED Requirements

### Requirement: 正式連接失敗不得抹除可靠 Brace 軸線資格

當 Brace 已由唯一可追溯來源取得可靠 recognition axis 時，正式 Waler 連接失敗 SHALL NOT 使該軸線在 Review eligibility 或 non-committing probe 中失去幾何資格。

此規則 MUST NOT 建立正式 From／To、採用延伸端點，或把 `selection_source` 直接改回正式成功狀態。

#### Scenario: Atomic connection 失敗但軸線可靠

- **WHEN** Brace 因另一端缺失而清除正式 From／To
- **AND** 原 recognition axis 仍有唯一來源及可靠幾何證據
- **THEN** 系統 SHALL 保留該 axis 作為 Review member eligibility 證據
- **AND** MUST NOT 將它視為已完成正式連接

### Requirement: Brace pending 必須遵守既有完整關係硬條件

Brace 的跨高程 probe SHALL 重用既有 direct、finite intersection、ambiguity、same-Waler 與 axis-extension 規則。只有完整兩端、唯一、不同 Waler 且每個必要 axis-extension `<= 600 mm` 時，才可形成 `unique_complete` probe outcome。

#### Scenario: 唯一其他高程完整成立

- **WHEN** 目前高程無法完成正式連接
- **AND** 另一既有高程的兩端各有唯一合法 Waler，且符合 `600 mm` 規則
- **THEN** probe MAY 回報 `unique_complete`
- **AND** MUST NOT 保存 Waler identities 或 adopted endpoints

#### Scenario: 任一端缺失

- **WHEN** 任一端在所有既有高程都沒有合法 Waler
- **THEN** Brace SHALL 維持 blocking connection error
- **AND** MUST NOT 顯示 pending

#### Scenario: 超過六百毫米

- **WHEN** 任一必要 axis-extension 超過 `600 mm`
- **THEN** Brace SHALL 維持 blocking error
- **AND** MUST NOT 顯示 pending

#### Scenario: 同一 Waler

- **WHEN** 兩端只會解析至同一 Waler
- **THEN** Brace SHALL 維持 same-Waler blocking error
- **AND** MUST NOT 顯示 pending

### Requirement: Waler 多解優先於 pending

任何 Brace endpoint 的 Waler 多解 SHALL 維持 blocking ambiguity，並優先於 pending presentation。

#### Scenario: 歷史 Y29_test B15 的 W18／W19 歧義

- **WHEN** `Y29_test.dxf` B15 同一端同時具有 W18 與 W19 合法候選
- **THEN** 系統 SHALL 維持 blocking ambiguity
- **AND** MUST NOT 降為 pending

#### Scenario: Y29 第一層 B15

- **WHEN** 系統評估 Y29 第一層 fixture 的 B15
- **THEN** 系統 SHALL 使用該 fixture 的實際來源與 Waler 集合
- **AND** MUST NOT 套用歷史 `Y29_test.dxf` B15 的 W18／W19 結論
