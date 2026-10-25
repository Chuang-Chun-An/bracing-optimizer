# Project 選用高程相容性增補

## 閱讀導航

- **P0 現在必讀**：「選用高程缺少不得被視為舊結構損壞」。
- **P1 實作前閱讀**：`../../design.md` D5；`../member-elevation-persistence/spec.md`「選用高程資料」。
- **P2 需要時再讀**：主規格的版本型別、row mismatch 與成果驗證；本 delta 不修改那些政策，Solver 可先跳過。
- **分類**：Persistence compatibility contract，不是 legacy migration 或工程限制變更。

## ADDED Requirements

### Requirement: 選用高程缺少不得被視為舊結構損壞

Project SHALL 允許缺少選用的 `member_elevations` 頂層區塊；若其餘內容通過現行 schema／Domain 驗證，載入 SHALL 成功，缺少的 member 高程 SHALL 為未設定。系統 MUST NOT 為此新增 input row 必要欄位、補 0、轉換舊 row，或放寬其他版本、row shape 及成果驗證。`schema_version` SHALL 維持 4。

區塊存在時 MUST 完整驗證 `format_version: 1` 及 walers／struts／braces 三組 references 與整數 mm 值；未知格式版本、null 區塊、非法型別、未知欄位或不存在的 ID SHALL 拒絕整筆載入並保留原 state。缺少個別 map entry SHALL 表示未設定，不是錯誤。僅開啟或顯示 MUST NOT 改寫來源；實際成功儲存才可輸出目前選用資料。

#### Scenario: 現行合法檔案未含高程

- **WHEN** schema 4 或相容 missing／older label Project 未含高程區塊，其餘現行結構合法
- **THEN** 系統 SHALL 開啟，顯示未設定且不 dirty，不修改 rows 或來源檔

#### Scenario: 舊 rows 本身不合法

- **WHEN** Project 缺少高程且其 input rows 也不符合原有現行契約
- **THEN** 系統 SHALL 依既有 schema error 拒絕，不以高程相容性略過原驗證

#### Scenario: 有區塊但內容非法

- **WHEN** 區塊含 `format_version: 2`、null、浮點高程、bool 高程或未知 member 引用
- **THEN** 系統 SHALL 在 hydration 前拒絕，不刪掉區塊後部分採用

#### Scenario: 保存未設定與已設定

- **WHEN** 使用者只設定一支支撐高程並成功保存後重開
- **THEN** 該支撐 SHALL 恢復原值，其他未設定 member 仍為未設定，版本保持 4
