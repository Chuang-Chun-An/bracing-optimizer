## 閱讀導航

- **P0 現在必讀**：本文件唯一的 Requirement「既有用途與案例預設必須延續為第一層」，重點為未知檔案可使用通用名稱，但不可借用其他案例對照。
- **P1 實作前閱讀**：[中文圖層預選規格](../dxf-layer-name-preselection/spec.md) 的優先序與最左側匹配；[design.md](../../design.md) D2、D4。
- **P2 需要時再讀**：主規格 `openspec/specs/dxf-waler-level-groups/spec.md` 的用途值與來源生命週期契約。
- **可先跳過**：分組主規格中的拓撲、編號、清單顯示及下游工程處理，這些條款本次不修改。

## MODIFIED Requirements

### Requirement: 既有用途與案例預設必須延續為第一層

既有已保存的 Waler 圖層分類值及既有單一圍令來源入口 SHALL 保持第一層語意。Y1A、Y29 與 Y05 預設中原本指定為圍令的全部圖層 SHALL 改以第一層標籤呈現；Y29 的測試圖與第一層圖面預設 SHALL 同樣適用。其餘預設用途 MUST NOT 改變，第二層 MUST NOT 由材料、檔名中的「第一層」文字或新啟發式自動指定。

合法且符合既有恢復條件的已保存來源分類 SHALL 繼續優先於案例預設。未有已保存分類及適用案例明確對照的圖層，SHALL 依 `dxf-layer-name-preselection` 使用中文名稱通用預選；此規則 SHALL 同時適用未知檔案及已知案例中未列入對照的圖層。未知檔案 MUST NOT 套用其他案例的圖層對照；通用名稱命中圍令 SHALL 預選第一層，未命中 SHALL 忽略。既有案例的明確用途（含忽略）MUST NOT 被通用預選覆蓋。

#### Scenario: 四份案例映射均延續第一層

- **WHEN** 使用者首次開啟 Y1A、Y29_test、y29第一層或 Y05 對應案例圖面
- **THEN** 該案例原本全部圍令預設 SHALL 顯示為第一層，其他用途 SHALL 維持原值
- **AND** MUST NOT 預先將其中 RC 或特定鋼材圖層放入第二層

#### Scenario: 舊 Review 不會變成忽略來源

- **WHEN** 舊 Review 保存了原有 Waler 圖層分類
- **THEN** 恢復後 SHALL 顯示為第一層並繼續參與原 Waler 辨識
- **AND** MUST NOT 因沒有新的第二層資料而忽略來源、改寫 Project rows 或清除人工決策

#### Scenario: 保存的第二層優先於案例預設

- **WHEN** 使用者已將案例預設的某圍令圖層改為第二層並保存 Review
- **THEN** 續作 SHALL 使用第二層，不以該案例第一層預設覆蓋

#### Scenario: 未知檔案採用通用第一層而非其他案例對照

- **WHEN** 未知檔案沒有可恢復分類，包含 `ES-圍令背填`、`S-BEAM` 及 `無對應名稱`
- **THEN** 系統 SHALL 分別預選圍令（第一層）、忽略及忽略
- **AND** MUST NOT 套用 Y29 的背填輔助線對照或 Y05 的角撐對照

#### Scenario: 已知案例的明確用途優先於通用名稱

- **WHEN** Y29 第一層案例含既有 `ES-圍令背填` 及對照表未列入的 `新增圍令`，兩者均無已保存設定
- **THEN** 前者 SHALL 維持輔助線，後者 SHALL 依通用名稱預選圍令（第一層）
