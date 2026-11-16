# dxf-waler-level-groups 行為變更

## 閱讀導航

- **P0 現在必讀**：第二層 100 mm 只作初值，來源材料判讀與空白設計材料分離。
- **P1 實作前閱讀**：本檔全部修改條款及 scenarios；初始化總則見 [初始設定規格](../dxf-review-initial-design-settings/spec.md)，技術方案見 [design.md](../../design.md)。
- **P2 需要時再讀**：main spec 的其他既有 Requirements；本次不涉及的 Solver 評分、搜尋與輸出可先跳過。

## MODIFIED Requirements

### Requirement: 圍令用途必須區分同一支撐層內的兩組

DXF 圖層用途選單 SHALL 提供「圍令（第一層）」及「圍令（第二層）」，並以第一層接續原本的「圍令」用途。每個來源圖層 SHALL 只有一個指定用途；同一組 SHALL 允許指定多個圖層。兩組都 SHALL 表示 Waler 工程構件，且組別 MUST NOT 表示 RC／鋼材、開挖支撐樓層或既定連接對象。只有全新 v2 DXF 初始化 SHALL 按明確用途，給第一層 0 mm、第二層 100 mm；初始化後有效高程完全由使用者的分區設定決定，不永久鎖定組別與高程。

使用者 SHALL 能只指定第一層、只指定第二層或同時指定兩組。原有「需要圍令來源」的檢查 SHALL 使用兩組的聯集，MUST NOT 因第一層空白而拒絕已指定第二層的輸入。其他既有必要角色與完成條件 SHALL 保持不變。

#### Scenario: 同時指定兩組
- **WHEN** 使用者將不同 DXF 圖層分別指定為第一層與第二層
- **THEN** 系統 SHALL 將兩者都納入 Waler 辨識
- **AND** SHALL 保留各來源的指定組別，不依材料、圖層名稱或構件 ID 重分組

#### Scenario: 只使用第二層
- **WHEN** 使用者只指定第二層圍令來源，且其餘既有必要角色已指定
- **THEN** 系統 SHALL 通過圍令來源的必要性檢查
- **AND** MUST NOT 要求另選第一層或將第二層自動改為第一層

#### Scenario: 同組有多個來源圖層
- **WHEN** 兩個不同來源圖層都被指定為第二層
- **THEN** 兩者 SHALL 同屬第二層，並各自保持來源追溯
- **AND** 系統 MUST NOT 由圖層數量推導第三組或新的高程

#### Scenario: 第二層初值與後續改派
- **WHEN** 新 v2 第二層圍令先取得 100 mm，使用者之後將其改派至 0 mm 或 -3500 mm 的分區並重辨識
- **THEN** SHALL 保留新分區高程，仍屬第二層來源，不自動補回 100 或因來源用途禁止連接


### Requirement: 兩組必須共用既有辨識與材料規則

兩組 SHALL 使用既有一般 Waler 與 HATCH Waler 的對應辨識流程、完整來源範圍、寬度與 contact-face 語意。相同來源在第一層或第二層辨識時，除了組別及其顯示投影外，其來源幾何、來源材料判讀與同一工程 context 下的辨識結果 SHALL 等價。全新 v2 的 0／100 初始值只影響正式高程資格，不修改幾何門檻。既有來源專屬寬度限制、容差、拓撲補足與 blocking 行為 MUST NOT 因組別變更而放寬或收緊。

有效 HATCH SHALL 在任一組的來源材料判讀中判定為 RC，並優先於來源寬度材料配對；非 HATCH SHALL 沿用既有來源材料判讀。legacy／v1 SHALL 保留原 STEP4 材料修改及保存重播。v2 的實際設計材料 SHALL 仍由分區型式提供；新初始化型式材料為空白，不以來源判讀自動選 RC／鋼材，後續由使用者在正常型式設定決定。系統 MUST NOT 依組別設定材料、鎖定材料或限制 Strut／Brace 的材料連接種類。

#### Scenario: 第二層 HATCH 維持 RC
- **WHEN** 一個有效 HATCH 來源圖層指定為第二層，且其寬度同時可匹配鋼材
- **THEN** 來源材料判讀 SHALL 仍為 RC，但 v2 新型式設計材料保持空白，且來源 SHALL 可追溯至 HATCH
- **AND** 既有等價外框 suppression SHALL 只在原有來源範圍內作用

#### Scenario: 同組可混合材料
- **WHEN** 第一層或第二層同時包含可辨識的 RC HATCH 與一般鋼圍令來源
- **THEN** 系統 SHALL 分別沿用來源對應的材料規則
- **AND** MUST NOT 將整組強制變成單一材料

#### Scenario: 人工修改第二層材料
- **WHEN** 使用者將第二層一支圍令的原材料改為合法的其他材料（legacy／v1 用原材料入口，v2 用正常型式設定）
- **THEN** 系統 SHALL 依既有人工材料流程採用及重驗
- **AND** 原來源的第二層組別 SHALL 保持不變

#### Scenario: 分組不改變幾何門檻
- **WHEN** 某來源因原有寬度、無效拓撲或 contact-face 證據不足而無法形成正式圍令
- **THEN** 只把來源改指定到另一組 MUST NOT 使其通過既有幾何條件
- **AND** 系統 SHALL 保留對應的 unresolved／blocking 行為

### Requirement: 分組不得改寫正式 Project 與 Solver 契約

本功能 SHALL 透過既有 DXF state 保存來源分組，並供後續功能從該 state 查詢。Project／Review state 版本及正式 input rows SHALL 維持現行契約；系統 MUST NOT 新增來源分組專用 Project 欄位、Domain 分組實體、Solver input 欄位或 schema migration；0／100 初值 SHALL 使用現有分區高程／托梁設定，不建立第二份來源高程 authority。完成 Review 後，兩組 SHALL 都透過既有 Waler row 映射匯入；沒有 DXF state 的手動／CAD Project SHALL 不因本功能被拒絕或被補造分組資料。

對只有原第一層來源的案例，來源幾何、來源材料判讀、構件命名與 identity SHALL 保持等價；全新 v2 的一般設定輸出依初始化規格變更，legacy／v1 保持原輸出。正式關係 SHALL 依現有有效高程規則，不以來源組別永久排除或強制連接；不新增成果匯出分組。

#### Scenario: 分組隨 DXF state 保存但不增加輸入欄位
- **WHEN** 使用者完成合法兩組 Review 並保存 Project
- **THEN** DXF state SHALL 保留來源分類，Waler input rows SHALL 仍符合現行 row schema
- **AND** Project schema_version 與 Review state version SHALL 維持原值

#### Scenario: 手動專案保持可用
- **WHEN** 使用者開啟沒有 DXF state 且符合現行 schema 的 Project
- **THEN** 系統 SHALL 沿用既有載入與編輯行為，不要求組別欄位或執行 migration

#### Scenario: 原案例結果不因改名而改變
- **WHEN** 原本只有單一圍令用途的有效來源使用第一層預設重新辨識
- **THEN** 來源幾何、來源材料判讀、來源身份及構件編號 SHALL 等價，v2 Project rows 取得本次初始設定，其餘沿原契約
- **AND** 除本 change 明定的初始設定與跨高程判側政策外，MUST NOT 改其他工程規則
