## 閱讀導航

- **P0 現在必讀**：兩個新增 Requirement 的正文。
- **P1 實作前閱讀**：各 Scenario，尤其「連接結果已改變時不沿用舊原因」與「距離差超過判定值仍接較近者」。
- **可先跳過**：主規格其他 Requirement 本案未改。

## ADDED Requirements

### Requirement: 重新驗證必須保留具體的未連接原因

辨識完成後的關係重新驗證，以已定案連接重算訊息時，若 Strut／Brace 的已定案連接在重新驗證中沒有改變、且仍未完整連接，系統 SHALL 保留辨識當下針對該構件的具體連接原因，並 SHALL NOT 以只描述結果的籠統訊息取代或重複表達同一原因。

具體連接原因包括 `AMBIGUOUS_WALER_CONNECTION`、`AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION`、`BRACE_ONE_END_NOT_CONNECTED`、`BRACE_SAME_WALER_CONNECTION`。籠統訊息指 `STRUT_NOT_CONNECTED`、`STRUT_ONE_END_NOT_CONNECTED`、`BRACE_NOT_CONNECTED`、`BRACE_ONE_END_NOT_CONNECTED`。訊息嚴重度與阻擋條件 MUST 與辨識當下相同，不得降低。

若連接因人工修改、來源撤回或重新連接而改變，或辨識當下沒有針對該構件的具體原因，系統 SHALL 依目前結果重新產生訊息，MUST NOT 沿用過期原因。本規則屬訊息呈現，不改變任何連接結果。

#### Scenario: 支撐端點離兩支圍令一樣近
- **WHEN** 辨識時 Strut 起點對兩支圍令形成數值上等價的關係而未連接，終點唯一連接，重新驗證沒有改變其連接
- **THEN** 結果 SHALL 含該 Strut 的 error `AMBIGUOUS_WALER_CONNECTION`，指出兩支競爭圍令
- **AND** SHALL NOT 另以 `STRUT_ONE_END_NOT_CONNECTED` 表達同一原因

#### Scenario: 斜撐只有一端唯一連接
- **WHEN** 辨識時 Brace 只有一端唯一連接圍令，依既有規則整支維持未連接
- **THEN** 重新驗證後結果 SHALL 含 `BRACE_ONE_END_NOT_CONNECTED`，且 SHALL NOT 改報 `BRACE_NOT_CONNECTED`

#### Scenario: 連接結果已改變時不沿用舊原因
- **WHEN** 重新驗證因人工修改或來源撤回而改變某構件的連接
- **THEN** 系統 SHALL 依目前連接重新產生該構件的訊息，MUST NOT 保留辨識當下的具體原因

### Requirement: 重新連接遇到無法唯一區分的圍令必須與初次辨識一致

改高程後的重新連接，以及手動選取候選點後的重新連接，屬正式重新連接。正式重新連接 Strut 端點時，若在連接容差內有兩支以上相容圍令，且最近兩者距離差小於或等於 `ambiguous_connection_delta_mm`（預設 25 mm，等號屬之），系統 MUST NOT 選擇任何一支。該端點 SHALL 維持未連接，並 SHALL 產生指出競爭圍令的 error `AMBIGUOUS_WALER_CONNECTION`，與初次辨識的結果一致。系統 MUST NOT 以距離較近、編號或列順序決定 winner。

初次辨識在同一情況下的訊息 SHALL 描述為無法唯一決定連接，MUST NOT 宣稱已採用較近者。

只用於試算、不發布正式連接的檢查不屬本規則。容差與 25 mm 判定值本身不變。本規則屬 DXF Recognition Engineering Policy，不是 Solver Preference。

#### Scenario: 改高程後距離完全相同
- **WHEN** 改高程後重新連接，Strut 起點離兩支相容圍令的距離相同
- **THEN** 起點 SHALL 維持未連接，並產生 error `AMBIGUOUS_WALER_CONNECTION`，與初次辨識相同

#### Scenario: 改高程後距離差在判定值內
- **WHEN** 改高程後重新連接，Strut 起點離兩支相容圍令分別為 5 mm 與 30 mm（差 25 mm）
- **THEN** 起點 SHALL 維持未連接，並產生 error `AMBIGUOUS_WALER_CONNECTION`

#### Scenario: 距離差超過判定值仍接較近者
- **WHEN** 正式重新連接時，Strut 起點離兩支相容圍令的距離差大於 25 mm
- **THEN** 系統 SHALL 連接較近者，不產生 `AMBIGUOUS_WALER_CONNECTION`

#### Scenario: 手動選取候選點後重新連接
- **WHEN** 使用者選取候選點後系統重新連接全部構件，其中有 Strut 端點符合上述無法唯一區分條件
- **THEN** 該端點 SHALL 維持未連接並產生 error `AMBIGUOUS_WALER_CONNECTION`
