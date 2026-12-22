## 閱讀導航

- **必讀**：MODIFIED「圍令來源可拆成多支完整圍令時說明須指出來源」。
- **可先跳過**：本 capability 其他 Requirement 不變。

## MODIFIED Requirements

### Requirement: 圍令來源可拆成多支完整圍令時說明須指出來源

由圍令外框分析產生的 `WALER_ENVELOPE_AMBIGUOUS` 與 `WALER_ENVELOPE_UNRESOLVED` 錯誤，說明 SHALL 寫出產生錯誤的來源，以白話說明原因，並以「請檢查來源圖元」結尾。原始文字 SHALL 為 `圍令來源 <handles> <原因>`，其中 `<handles>` 是該訊息 `source_handles` 依原順序以 `、` 連接，`<原因>` 依情況為：

| 情況 | `<原因>` |
|---|---|
| 同一來源可分離出多個完整圍令外框 | `可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。` |
| 補外框小缺口有多種完整外框 | `補上外框小缺口後有多種完整外框，無法確定要採用哪一種；請檢查來源圖元。` |
| 可組出多個互相重疊的完整外框 | `可組出多個互相重疊的完整外框，無法確定要採用哪一個；請檢查來源圖元。` |
| 組不出唯一完整外框 | `無法組出唯一完整的圍令外框；請檢查來源圖元。` |

DXF Review 顯示時 SHALL 依既有「問題說明須使用可在清單定位的代號」規則，把有正式 owner 的 handle 顯示為 `正式 ID（handle）`；沒有正式 owner 時 SHALL 保留 handle。

此變更 MUST NOT 改變這些錯誤的 code、severity、role、source handles、member IDs、是否阻擋匯入，或任何辨識結果。HATCH 填充圍令的錯誤不在此 Requirement。

此 Requirement 是 Presentation-facing 文字，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: Y29 第一層 W15

- **WHEN** 以 y29 第一層的預設圖層對照辨識，來源 `16A349` 產生「可分離出多個完整圍令外框」錯誤，且它是正式圍令 W15 的唯一來源
- **THEN** 問題清單中該錯誤的說明 SHALL 為 `圍令來源 W15（16A349） 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。`
- **AND** 「構件」欄 SHALL 仍為 `W15`，code 與 severity SHALL 不變

#### Scenario: 互相重疊的完整外框

- **WHEN** 一個圍令來源可組出多個互相重疊的完整外框
- **THEN** 錯誤 SHALL 為 `WALER_ENVELOPE_AMBIGUOUS`，說明為 `圍令來源 <handles> 可組出多個互相重疊的完整外框，無法確定要採用哪一個；請檢查來源圖元。`

#### Scenario: 組不出完整外框

- **WHEN** 一個圍令來源組不出唯一完整的外框
- **THEN** 錯誤 SHALL 為 `WALER_ENVELOPE_UNRESOLVED`，說明為 `圍令來源 <handles> 無法組出唯一完整的圍令外框；請檢查來源圖元。`

#### Scenario: 來源沒有正式圍令

- **WHEN** 產生上述錯誤的來源目前沒有正式圍令擁有它
- **THEN** 說明 SHALL 保留來源 handle，不得虛構正式 ID
