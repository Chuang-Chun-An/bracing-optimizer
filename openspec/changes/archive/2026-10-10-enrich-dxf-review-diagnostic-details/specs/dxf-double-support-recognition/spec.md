# DXF 雙路支撐辨識增量規格

## 閱讀導航

| 優先級 | 要回答的問題 | 本文件段落 | 可先跳過 |
| --- | --- | --- | --- |
| P0 現在必讀 | 雙路支撐警告要讓使用者看到什麼？ | 「雙路支撐警告必須使用可理解的中文定位資訊」 | 無 |
| P0 現在必讀 | 中文顯示可以改變候選或診斷 identity 嗎？ | 同一 Requirement 的「顯示前後 identity 不變」Scenario | 無 |
| P1 實作前閱讀 | 雙路支撐資格與 accepted outcome 是否改變？ | 主規格 `openspec/specs/dxf-double-support-recognition/spec.md` 的辨識與確認 requirements | 本 change 不修改資格規則 |
| P2 需要時再讀 | 一般 DXF Review 診斷如何投影？ | `../dxf-review-engineering-data-presentation/spec.md` | 只有共用顯示元件時需要 |

本文件只補強雙路支撐視窗的狀態、警告摘要與詳細原因文字；候選資格、端點判定、圍令連接及使用者確認結果維持不變。

## ADDED Requirements

### Requirement: 雙路支撐警告必須使用可理解的中文定位資訊

系統 SHALL 以繁體中文顯示雙路支撐候選的狀態、警告摘要與詳細原因。端別 SHALL 顯示為「起點」或「終點」；相關支撐與圍令 SHALL 使用既有 candidate outcome／qualification issue 中的正式 ID，且在需要定位而正式 ID 不足時使用該 issue 已保存的來源 identity。使用者可見文字 MUST NOT 直接顯示 diagnostic code、`start`、`end` 或其他內部 reason token。此顯示轉換不得改變候選狀態、資格、accepted outcome、使用者確認資料，或任何相關診斷的 `source_handles`／`member_ids`。

#### Scenario: 待確認圍令候選顯示中文端別與定位資訊

- **GIVEN** 一組雙路支撐候選因某一端的圍令連接需要確認而處於待確認狀態
- **WHEN** 系統顯示候選狀態、摘要與詳細原因
- **THEN** 畫面 SHALL 以「起點」或「終點」指出需要確認的端別
- **AND** 畫面 SHALL 顯示相關支撐與候選圍令的正式 ID 或來源 handle
- **AND** 畫面 MUST NOT 顯示 `start`、`end` 或 raw diagnostic code

#### Scenario: 不合格候選顯示白話原因但不改變資格

- **GIVEN** 一組雙路支撐候選依既有規則判定為不合格
- **WHEN** 系統顯示該候選的警告摘要與詳細原因
- **THEN** 畫面 SHALL 以繁體中文說明不合格原因及可取得的構件定位資訊
- **AND** 畫面 MUST NOT 直接顯示內部 reason token 或 diagnostic code
- **AND** 中文投影 MUST NOT 改變該候選的不合格狀態

#### Scenario: 已符合資格但仍有非阻擋提醒

- **GIVEN** 一組雙路支撐候選符合資格且另有非阻擋提醒
- **WHEN** 系統顯示狀態與提醒
- **THEN** 畫面 SHALL 區分「符合資格」與提醒內容
- **AND** 提醒 SHALL 以中文指出需檢查的端別或構件
- **AND** 畫面 MUST NOT 因存在提醒而把候選顯示為不合格

#### Scenario: 未知內部原因使用安全中文 fallback

- **GIVEN** 雙路支撐候選包含目前顯示 catalog 未知的內部原因值
- **WHEN** 系統顯示警告摘要或詳細原因
- **THEN** 畫面 SHALL 顯示一般性的中文檢查提示
- **AND** 畫面 MUST NOT 顯示原始原因值

#### Scenario: 顯示前後 identity 與候選結果完全不變

- **GIVEN** 一組雙路支撐候選具有狀態、qualification issues、候選圍令來源與相關 DXF 診斷
- **WHEN** 系統建立中文狀態、摘要與詳細原因
- **THEN** 候選的 eligibility、qualification status、accepted outcome 及使用者確認資料 SHALL 完全不變
- **AND** qualification issue 已保存的 member／competing source identities SHALL 完全不變
- **AND** 所有相關診斷的 `source_handles` 與 `member_ids` SHALL 逐筆完全不變
- **AND** 顯示層 MUST NOT 把候選圍令或支撐回寫到診斷 identity 欄位
