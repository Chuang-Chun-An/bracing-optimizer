## 閱讀導航

- **必讀**：ADDED「連接失敗的可靠斜撐仍須加入初始分區」。
- **可先跳過**：本 capability 其他 Requirement 不變；本條是主規格「初始分區與空材料型式必須成為一般設定」（membership 不依正式連接成功）的明確化。
- **分類**：Product contract；不新增 Engineering Hard Constraint。

## ADDED Requirements

### Requirement: 連接失敗的可靠斜撐仍須加入初始分區

全新 v2 Review 初始化時，來源用途為斜撐、來源身分唯一且屬本次新來源的可靠 Brace，SHALL 依其初始高程加入相應初始分區，不論其正式連接是否成功。系統 MUST NOT 只因 Brace 為 `selection_source == "unresolved"`（未解斜撐）而排除；人工來源（`cad_manual`、`manual_candidate_points` 等非 `auto`／`unresolved` 值）仍 SHALL 依原規則排除。其餘初始化資格（來源唯一、屬新來源、可讀初始高程、不覆蓋既有設定）不變。

#### Scenario: 未解斜撐加入 0 mm 初始區
- **WHEN** 全新 v2 Review 的 y29第一層有 32 支連接失敗的斜撐，初始高程皆為 0 mm
- **THEN** 32 支斜撐 SHALL 加入 0 mm 初始分區，使用斜撐型式，Review 高程為 0
- **AND** MUST NOT 再因斜撐缺高程產生 `ELEVATION_MISSING_ROOT_CAUSE`

#### Scenario: 人工斜撐不由初始化指派
- **WHEN** 斜撐的 `selection_source` 是人工來源
- **THEN** 初始化 SHALL 照原規則不指派它

#### Scenario: 既有設定不被覆蓋
- **WHEN** 續作或已有分區設定的來源中，斜撐已有歸屬或已被使用者移出分區
- **THEN** 初始化 MUST NOT 改變該斜撐的歸屬
