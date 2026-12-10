# DXF Elevation Pending Connections Specification

## 閱讀導航

- **必讀**：以下四個 Requirements 與 pending 成立條件。
- **條件式閱讀**：修改 Brace／Strut 跨高程判定、Review completion gate 或生命週期重建時閱讀。
- **可先跳過**：Presentation 與設計分區規格；Solver、Project schema 與初始高程政策不由本 capability 修改。

## Purpose

定義 DXF Review 僅在結構化幾何證據證明構件只是位於錯誤高程時，如何以不提交工程關係的 pending 狀態保留調整入口及匯入阻擋。

## Requirements

### Requirement: 系統只在結構化證據證明純粹差高程時分類為 pending

系統 SHALL 只在目前高程正式連接失敗，且另一個既有高程可使用既有 pure geometry helpers 形成完整、唯一、不同 Waler 且符合距離限制的合法關係時，將 member 的 Review assessment 分類為 `elevation_connection_pending`。

零解、多解、同一 Waler、超過 `600 mm`、來源不可靠、本體／軸線錯誤或其他 blocking error MUST NOT 分類為 pending。

#### Scenario: 另一既有高程具有唯一完整關係

- **WHEN** 可靠 Brace 在目前高程無法完成正式連接
- **AND** 另一個既有高程具有唯一完整兩端、不同 Waler 且符合 `600 mm` 規則的關係
- **AND** 不存在其他 error 或 critical
- **THEN** Review assessment SHALL 分類為 `elevation_connection_pending`
- **AND** 系統 MUST NOT 提交該關係或 host identity

#### Scenario: 只有一端或沒有解

- **WHEN** 任一既有高程都不能形成完整兩端關係
- **THEN** 系統 SHALL 保留原有 blocking error
- **AND** MUST NOT 分類為 pending

#### Scenario: 多解、同一 Waler 或超距離

- **WHEN** probe 得到多解、同一 Waler 或任一必要 axis-extension 超過 `600 mm`
- **THEN** 系統 SHALL 保留相對應的 blocking error
- **AND** MUST NOT 分類為 pending

### Requirement: Pending probe 不得建立工程關係或下游效果

Pending probe SHALL 是 non-mutating assessment，並重用正式流程既有的 pure geometry helpers。它 MUST NOT 建立 From／To、CornerBrace attachment、Candidate Point adoption、Waler forbidden point、Project row、Solver input，或保存跨高程 Waler／Strut identity。

`elevation_connection_pending` SHALL 持續阻止完成匯入。

#### Scenario: Pending member 尚未改派高程

- **WHEN** member 的 Review assessment 是 `elevation_connection_pending`
- **THEN** completion gate SHALL 維持 blocking
- **AND** Project 與 Solver 輸入 MUST 保持不變
- **AND** staged result MUST NOT 含有 probe 建立的正式關係

#### Scenario: 使用者改派高程

- **WHEN** 使用者改派選取 member 的設計分區或高程
- **THEN** 系統 SHALL 從 active sources 重新執行完整正式關係計算
- **AND** MUST NOT 直接採用先前 probe 的 host identity

### Requirement: 各角色必須有足夠結構化證據才可納入 pending

Brace MAY 在保留可靠 recognition axis 的前提下使用既有 pure resolver 判斷 pending。Strut SHALL 只在 focused tests 證明中心軸、來源、唯一跨高程關係與 non-commit 行為後納入。CornerBrace 第一版 MUST NOT 推論 pending。

#### Scenario: Strut 尚未通過 focused evidence

- **WHEN** Strut 缺少能證明唯一其他高程完整成立的 focused test evidence
- **THEN** 系統 MUST NOT 猜測該 Strut 為 pending
- **AND** SHALL 保留既有正式關係錯誤

#### Scenario: CornerBrace 正式關係失敗

- **WHEN** CornerBrace 的 Body、Waler、Strut、Terminal 或 Ownership 關係未完整成立
- **THEN** 第一版 SHALL 保留既有 error
- **AND** MUST NOT 以一般端點 probe 將其降為 pending

### Requirement: Pending assessment 必須在生命週期事件後重建

系統 SHALL 在高程改派、source exclusion／restore、manual replay、Pause／Resume 或 changed-content recovery 後，從目前 active sources 重建 assessment。序列化資料 MUST NOT 新增 pending host identity，且本變更 MUST NOT 要求 schema migration。

#### Scenario: Resume 後來源或高程已改變

- **WHEN** Review 恢復時 active sources 或高程與先前 assessment 不同
- **THEN** 系統 SHALL 重新計算 formal、pending 或 error
- **AND** MUST NOT 沿用 stale Waler／Strut identity

