## 閱讀導航

- **必讀**：本檔唯一的 Requirement。
- **條件式閱讀**：何時會被拒絕，見 [scope delta R2](../dxf-corner-brace-normalization-scope-proof/spec.md)。
- **可先跳過**：本 capability 的其他 Requirement，全部不變。

## ADDED Requirements

### Requirement: 角撐來源因圖面隱藏而無法辨識時須說明原因

`CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED` 錯誤的原因是來源在圖面中被隱藏時，DXF Review 的說明 SHALL 以白話寫出隱藏原因與處理方式，並保留既有的來源定位。各原因的說明 SHALL 為：

| 順序 | 情況 | 說明 |
|---|---|---|
| 1 | 圖層凍結 | `角撐來源所在的圖層已凍結，因此未辨識；請在 CAD 解凍圖層後重新匯入。` |
| 2 | 圖元或上層圖塊設為隱藏 | `角撐來源含有設為隱藏的圖元，因此未辨識；請在 CAD 取消隱藏後重新匯入。` |
| 3 | 同一來源部分在關閉的圖層 | `角撐來源有一部分位於關閉的圖層，因此未辨識；請在 CAD 將相關圖層全部打開後重新匯入。` |

同一來源同時符合多種情況時，SHALL 依上表順序全部列出，MUST NOT 只顯示其中一種。隱藏原因無法判定，或錯誤另有非隱藏的阻擋原因時，SHALL 維持既有通用說明。線型不同，或因部分隱藏而產生的來源分區不同，不算另有阻擋原因。來源另有高程未設定或人工資料保護時也不算，因為它們不會造成此錯誤，並由各自的診斷呈現。

此說明 MUST NOT 顯示英文原因代碼，也 MUST NOT 改變錯誤的 code、severity、role、source handles、member IDs 或是否阻擋匯入。此 Requirement 是 Presentation 行為，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 圖層凍結

- **WHEN** 來源 `4C` 因所在圖層凍結而無法辨識
- **THEN** 問題清單與選取項目明細 SHALL 都顯示 `角撐來源所在的圖層已凍結，因此未辨識；請在 CAD 解凍圖層後重新匯入（來源 4C）。`
- **AND** 錯誤 SHALL 仍為 error 並阻擋匯入

#### Scenario: 同時凍結與設為隱藏

- **WHEN** 同一來源含有凍結圖層上的線與設為隱藏的線
- **THEN** 說明 SHALL 先寫凍結、再寫設為隱藏

#### Scenario: 圖塊內用途不一致

- **WHEN** 錯誤原因是圖塊內含有非角撐用途的圖元，而不是隱藏
- **THEN** 說明 SHALL 維持既有通用說明，MUST NOT 提到圖層凍結、關閉或隱藏

#### Scenario: 隱藏之外還有其他原因

- **WHEN** 來源同時有隱藏原因與圖塊內用途不一致
- **THEN** 說明 SHALL 維持既有通用說明，避免使用者以為打開圖層就能解決
