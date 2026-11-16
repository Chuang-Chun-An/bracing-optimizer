# 正式封存：fix-diagnostic-inventory-export-classification

## 閱讀導航

- **P0 現在必讀（3 項）**：「封存結果」「封存結論」「支援邊界」。
- **P1 實作前閱讀**：[design](design.md) D1～D4 與 [verification](verification.md) A1～A8；本 change 已結束，沒有新的實作授權。
- **P2 需要時再讀**：[封存後檢查](evidence/archive/post-archive-checks.json)、[baseline 指紋](evidence/archive/formal-baseline.json)、原始 regression／red→green evidence。可先跳過歷史 probe 與 before snapshots。

## 封存結果

- 日期：**2026-11-16（Asia/Taipei）**。
- Archive：`openspec/changes/archive/2026-11-16-fix-diagnostic-inventory-export-classification/`。
- Schema：`spec-driven`，原 metadata 的 **`skip_specs: true` 完整保留**。
- **8/8 tasks、A1～A8 維護驗收完整**，implementation verification 通過，無本 change Blocking。
- 無產品 delta，**完全沒有 main spec sync**，沒有新增或修改產品 requirements，也沒有將測試 helper 行為寫成產品 capability。
- 原 41 個 Planning／metadata／verification／測試 evidence 檔案全部以相同 SHA-256 保存；active change 路徑已移除。
- 開發歷程 updater 回報 `updated`，只新增一筆 managed archive entry，其他歷史文字保留。

原 `verification.md`／`verification-checks.json` 的「尚未 archive」是 implementation 完成時等待使用者確認的歷史狀態，保留原件不回寫；使用者已在本次明確核准 archive，最新封存狀態以本文及 archive checks 為準。

## 封存結論

1. `WALER_CONTACT_GEOMETRY_POLICY` 是 **cache-compatibility policy signature**，值仍為 `('planar_side_formal_topology', 1)`，不是 diagnostic code。
2. Scanner 原本誤收的是 `waler_contact_face.py` 的 `__all__` 中 **export-symbol-name literal**，不是上述 tuple 值。
3. 修正依 **AST occurrence context**，排除可證明的 export-name occurrence。
4. **不是排除特定 token**，沒有從最終集合扣掉該常數名稱或新增單 token ignore。
5. **不是使用 `*_POLICY` suffix ignore**，沒有依 policy／telemetry／rule／feature 字尾判斷。
6. 同名真正 diagnostic occurrence 出現在 producer／typed issue／mapping／collection 時，仍會收集。
7. 未知真正 diagnostic 仍會觸發 inventory completeness failure；負向 fixture 必須觀察到錯誤才通過，沒有 skip／xfail 或放寬 assertion。
8. Diagnostic catalogue 繼續維持 **106 codes**；preserve／formatter／fallback 為 **80／24／2**，完全未改。
9. Inventory 由 **107 修正為 106**，原誤判 failure 已由正確分類修正。
10. **extra = 0、missing = 0、classification overlap = 0**。

現有 19 項 `_NON_MESSAGE_UPPERCASE_LITERALS` 原樣保留，沒有清理或重分類；原 inventory test 的 source segment 與嚴格 assertions 亦完整保留。

## 支援邊界

只明確支援：**module-level、單一 target、純字串 list／tuple assignment 的 `__all__`**，即 module body 直接包含的單 target `ast.Assign`，RHS 每個元素都是 string constant。只跳過該 export-name 節點，同文字的其他節點仍走原收集。

以下未被當成已支援的安全排除形式：

- annotated assignment；
- concatenation；
- `+=`；
- `append`／`extend`；
- dynamic call／comprehension、mixed／starred；
- indirect reference；
- nested／conditional／chained assignment。

遇到無法靜態證明的形式，繼續採原 lexical 規則保守掃描，不猜測、不執行 expression，不宣稱全面 producer-context 分析或新增 AST framework。這與原 design 及 14 種保守邊界 fixtures 一致，archive 沒有擴大支援宣稱。

## 保留的實作及測試契約

| 證據 | 保留狀態 |
| --- | --- |
| Export-only policy／telemetry／rule／feature | 兩個 list／tuple fixtures 與 red→green logs 完整保留 |
| 同名 export＋真正 diagnostic | 七種 positional／keyword、typed issue、mapping keys／values、set／tuple contexts 保留 |
| 真 `_POLICY` diagnostic | `ACTUAL_POLICY` 仍收集 |
| 未知 diagnostic 仍失敗 | `UNREGISTERED_POLICY` 仍收集並由 catalogue completeness 拒絕 |
| 其他既有收集路徑 | Typed issue／mapping／collection、11 個動態 engineering-role codes、兩個 special-file producer-context 分支保留 |
| Catalogue contract | Inventory = Catalogue = 106；互斥分類、缺碼／額外碼／重複分類、display type／formatter 及中文 safe fallback 不變 |
| Waler policy cache | Signature、imports、default／metadata、cache hit／miss 的 production source 與測試證據不變 |

完整 A1～A8 對照仍在 [verification.md](verification.md)；fixture 方法與實作在完成時的原測試檔，封存本輪沒有再修改測試。

## 最終 Regression 紀錄

| Group | 已保存的 implementation 結果 |
| --- | --- |
| Review items／projection／catalogue／formatter | **60 passed** |
| Waler contact／initial design，含 cache hit／miss | **108 passed** |
| Recognition diagnostics | **64 passed** |
| Boundary tests | **27 passed** |
| 較廣相關回歸合計 | **259 passed、0 failed、0 errors、0 skipped** |

[regression-summary.json](evidence/regression-summary.json) 及四組 `.log/.json` 原樣保留。封存前確認受測測試檔 SHA-256、production 及其他受保護檔案與已完成 implementation 相符；本輪只執行 archive／靜態驗證，**沒有重跑產品測試**。259 是本 change 的有界相關回歸，不作整個 repository 測試全綠的宣告。

## Archive 驗證

| 檢查 | 結果 |
| --- | --- |
| 封存前 strict | `openspec validate fix-diagnostic-inventory-export-classification --strict` 再次通過；[log](evidence/archive/change-strict-before-archive.log) |
| Archive 命令 | `openspec archive fix-diagnostic-inventory-export-classification --skip-specs --yes --json` 成功，`specsUpdated: false`；[原始結果](evidence/archive/archive-operation.json) |
| 封存後 archived tasks | `openspec validate --archived --strict --json`：**122/122 通過**，包含本 archive；此 CLI 檢查 archived tasks 完整性；[結果](evidence/archive/archived-tasks-validation.json) |
| 結構／metadata | 日期路徑正確、active 路徑移除、metadata／skip_specs／tasks／verification／evidence 齊全；沒有 specs delta 目錄 |
| 原件完整性 | 原 41 個檔案 SHA-256 全部相同，包括剛 strict-validated 的 Planning／metadata、8/8 tasks 及 verification |
| Production | **201 個檔案雜湊未變**，包含 contact-face 常數、models、importer、review_workflow、recognition、Preview、schema／persistence 相關 source |
| Catalogue | `dxf_import/validation.py` 雜湊未變，catalogue 106 codes 不變 |
| Tests | **254 個 tests 路徑未再修改**；既有 19 項非訊息分類未改 |
| Main specs／既有 archives | main spec 下 75 個檔案、既有 archive 下 860 個檔案雜湊未變；完全沒有 main spec sync |
| Diff | 1,440 個受保護檔案只有 development history 的一筆授權 managed entry 新增；另為本 change 移動及新封存紀錄／證據，**無非預期 diff** |

詳見 [pre-archive-checks.json](evidence/archive/pre-archive-checks.json)、[post-archive-checks.json](evidence/archive/post-archive-checks.json) 及 [history-update.json](evidence/archive/history-update.json)。

## Follow-up

> Main spec 的歷史 90-code 文字與目前 runtime catalogue 106 codes 存在數字差異，需另行追溯文件歷程；不影響本次 export-context scanner 修正，也未在本 change 處理。

本次未修改該 main spec、增減 catalogue code 或自行建立後續 change。

## 正式 Baseline

已建立本 maintenance change 的已驗證封存 baseline，指紋見 [formal-baseline.json](evidence/archive/formal-baseline.json)：完成狀態、原始證據、code／tests／catalogue 與文件雜湊可追溯，沒有本輪非預期差異。使用者 workspace 原有未提交變更完整保留；baseline 範圍限本 change，不等同 Git 工作目錄沒有既有變更。

本 change 到此停止，不建立或 apply 其他 change。
