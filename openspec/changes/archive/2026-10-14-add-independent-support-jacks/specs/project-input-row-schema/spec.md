# Project schema 4 千斤頂設定欄位

## 閱讀導航

- **P0 現在必讀**：Project input 必須符合現行 table contract。
- **P1 實作前閱讀**：已載入資料不得再做 legacy migration；主規格的結構驗證必須先於 hydration、正式儲存輸出必須可原樣重新驗證。
- **P2 需要時再讀**：`../project-schema-compatibility/spec.md` 的版本標籤政策及 `../../design.md` D1／D7。Solver／DXF recognition 可先跳過。

## 規劃狀態

U1已確認採From→To同向求解gate，change為規劃就緒（已授權 apply；實作／驗證進度見 `../../tasks.md`）。此gate不屬row結構驗證，Main編輯／保存及schema4 Open可保留混合方向輸入；不新增座標mapping或自動反轉欄位。精確拒絕語意見`../support-adjacency/spec.md`方向Requirement。

## MODIFIED Requirements

### Requirement: Project input 必須符合現行 table contract

Project `input_data` SHALL 以系統目前正式的 table contract 驗證。既有必要 tables MUST 存在且為陣列；允許但非必要的現行 tables MAY 缺少；`input_data` MUST NOT 包含現行 contract 未定義的 table。每個已提供 table 的每筆 row SHALL 完整包含該 table 的正式欄位，且 MUST NOT 包含 contract 未定義的欄位。驗證 SHALL 使用同一份正式 table／column contract，不得為已知 legacy table 或 field 建立個別接受、轉換或黑名單規則。schema 4 的 Strut row SHALL 在既有其他欄位之外，以必要的 `JackCount` 及 `TargetJackRegions` 取代 `TargetJackRegion`。前者 MUST 是排除 bool 的整數 1／2，後者 MUST 是恰好相同個數的正整數 JSON 陣列；persisted canonical 序列 SHALL 是按區域編號非遞減排序且保留multiplicity的multiset，不具有永久Jack identity。重複區域合法；[4,2]與[2,4]不是不同工程設定，前者可在完整input draft驗證後正規化，loader則要求已canonical。UI使用「目標區域 1／2」而非固定Jack身份標籤。shared配置相等採canonical multiset含重複個數完全相等。任一數量／陣列型別、個數或元素不合法 SHALL 拒絕 payload，MUST NOT 以預設值補齊、捨棄多餘元素或截斷。新 row 建立時才使用 `JackCount: 1`、`TargetJackRegions: [2]`；persisted load MUST NOT 用此 default 修補舊結構。

#### Scenario: Canonical Project rows pass structure validation

- **WHEN** Project `input_data` 含所有必要 tables，且每個已提供 row 的欄位集合完全符合其現行 table contract
- **THEN** 系統 SHALL 讓該 payload 繼續進入既有 Domain 與其他 Project validation

#### Scenario: Missing current field rejects the row generically

- **WHEN** 任一 persisted Project row 缺少其現行 table contract 的必要欄位
- **THEN** 系統 SHALL 以 Project row schema mismatch 拒絕整個 payload
- **AND** 錯誤資訊 SHALL 指出 table、row及缺少欄位

#### Scenario: Unsupported field rejects the row generically

- **WHEN** 任一 persisted Project row 含有現行 table contract 未定義的欄位
- **THEN** 系統 SHALL 以 Project row schema mismatch 拒絕整個 payload
- **AND** 錯誤資訊 SHALL 指出 table、row及不支援欄位
- **AND** 系統 MUST NOT 依欄位名稱推測其歷史版本或轉換方式

#### Scenario: Unsupported input table is rejected

- **WHEN** Project `input_data` 含有現行 Project table contract 未定義的 table
- **THEN** 系統 SHALL 拒絕整個 payload並指出不支援的 table
- **AND** 系統 MUST NOT 刪除該 table 後繼續載入

#### Scenario: 新格式單 Jack 與雙 Jack rows

- **WHEN** Strut rows 分別使用 `JackCount: 1, TargetJackRegions: [2]` 及 `JackCount: 2, TargetJackRegions: [2, 4]`，且其他欄位符合現行契約
- **THEN** SHALL 進入其餘 Domain／Project validation

#### Scenario: 舊單值結構不轉換

- **WHEN** persisted Strut row 只有舊 `TargetJackRegion`，或同時含新欄位與舊欄位
- **THEN** SHALL 以 generic missing／unsupported fields 拒絕
- **AND** MUST NOT 將舊值自動包成陣列

#### Scenario: Jack 配置型別與個數錯誤

- **WHEN** count 為 bool／浮點數／字串，或區域不是 JSON 陣列、個數不符、含 bool／非正整數／非 canonical 次序
- **THEN** SHALL 拒絕整個 payload 並指出 Strut row 與欄位
- **AND** 現有 Project、results、DXF state、path 及 dirty state SHALL 保持不變

### Requirement: 已載入資料不得再做 legacy migration

通過 Project validation並完成 hydration 的 rows SHALL 已符合現行欄位契約。Application hydration、Tree refresh、Preview rendering與detail loading MUST NOT 將舊欄位轉為現行欄位，也 MUST NOT 因讀取或顯示而新增、覆寫或刪除 Project row fields。

#### Scenario: Strut consumers only use current position fields

- **WHEN** 已載入 Strut row 進入 Tree、Preview或detail loading
- **THEN** 系統 SHALL 只使用 `BeamPositions` 與 `ColumnPositions` 表達關聯位置，並以 `JackCount`／`TargetJackRegions` 表達 Jack 配置
- **AND** 操作前後的 Project rows SHALL 深度相等

#### Scenario: Repeated display is side-effect free

- **WHEN** 使用者重複刷新 Strut Tree、重畫 Preview或切換 Strut detail
- **THEN** Project row內容與dirty state SHALL 保持不變

## ADDED Requirements

### Requirement: Canonical targets 必須保留區域重複個數且不暗示永久身份

Project rows SHALL 只保存canonical target multiset，輸入順序與UI槽位 MUST NOT 代表永久實體Jack identity。local result的ordinal／piece_index屬目前ordered pieces，不在人工移動後反向改寫formal targets；跨unit只在同向gate通過後比較local actual regions，不新增欄位mapping或自動修改方向。

#### Scenario: 重複目標區域

- **WHEN** count2且canonical targets為[2,2]
- **THEN** SHALL 保存兩筆區域2，不能去重成[2]或強行改成不同區域

#### Scenario: Draft與loader正規化責任分開

- **WHEN** 完整UI draft使用[4,2]
- **THEN** SHALL 經Application確認為[2,4]一次採用；persisted非canonical[4,2] SHALL 被loader拒絕而不排序補值

