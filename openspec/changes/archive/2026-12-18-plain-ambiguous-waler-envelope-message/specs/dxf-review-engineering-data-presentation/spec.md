## 閱讀導航

- **必讀**：ADDED「圍令來源可拆成多支完整圍令時說明須指出來源」。
- **條件式閱讀**：handle 顯示成 `正式 ID（handle）` 的方式，見主規格「問題說明須使用可在清單定位的代號」。
- **可先跳過**：本 capability 其他 Requirement 不變。

## ADDED Requirements

### Requirement: 圍令來源可拆成多支完整圍令時說明須指出來源

當同一個圍令來源可分離出多個完整圍令外框、無法唯一採用其中一個，而產生 `WALER_ENVELOPE_AMBIGUOUS` 錯誤時，該錯誤的說明 SHALL 寫出這個來源，並以白話說明「可拆出多支完整圍令，目前無法確定要採用哪一支」，以及請使用者檢查來源圖元。

辨識產生的原始文字 SHALL 為 `圍令來源 <handles> 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。`，其中 `<handles>` 是該訊息 `source_handles` 依原順序以 `、` 連接。DXF Review 顯示時 SHALL 依既有「問題說明須使用可在清單定位的代號」規則，把有正式 owner 的 handle 顯示為 `正式 ID（handle）`；沒有正式 owner 時 SHALL 保留 handle。

此變更 MUST NOT 改變該錯誤的 code、severity、role、source handles、member IDs、是否阻擋匯入，或任何辨識結果。只適用於「同一來源可分離出多個完整圍令構件」這個產生點；同一 code 的其他產生點文字不在此 Requirement。

此 Requirement 是 Presentation-facing 文字，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: Y29 第一層 W15

- **WHEN** 以 y29 第一層的預設圖層對照辨識，來源 `16A349` 產生此錯誤，且它是正式圍令 W15 的唯一來源
- **THEN** 問題清單中該錯誤的說明 SHALL 為 `圍令來源 W15（16A349） 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。`
- **AND** 「構件」欄 SHALL 仍為 `W15`，code 與 severity SHALL 不變

#### Scenario: 來源沒有正式圍令

- **WHEN** 產生此錯誤的來源目前沒有正式圍令擁有它
- **THEN** 說明 SHALL 保留來源 handle，不得虛構正式 ID
