# Implementation verification：fix-diagnostic-inventory-export-classification

## 閱讀導航

- **P0 現在必讀（3 項）**：「結果」「Inventory 前後」「回歸與限制」。
- **P1 實作前閱讀**：[design](design.md) D1～D4 與下列 A1～A8 對照、[tasks](tasks.md)。本 change 無產品 delta。
- **P2 需要時再讀**：evidence 的 baseline／red→green logs、完整命令 JSON、[scope review](evidence/scope-review.json) 與 [最小測試 diff](evidence/test_dxf_review_items.diff)。可先跳過 raw snapshots 及歷史 90-code 追溯。

## 結果

**實作與 implementation verification 通過。** 8/8 tasks 完成、A1～A8 維護驗收完成，CRITICAL 0、WARNING 0、SUGGESTION 0，無新增 regression 或本 change Blocking。具備技術 archive 條件，但依使用者要求保持 active，**未 archive、未 sync main specs**。

Schema `spec-driven`；`.openspec.yaml` 使用 **`skip_specs: true`**。CLI instructions 明確允許無產品行為變更的 tooling maintenance 使用此選項；status 的 specs 為 `skipped`，proposal／design／tasks 為 `done`。產品 delta requirement／scenario coverage 為不適用，不以缺少 delta 假稱產品規格已新增；維護行為依 design A1～A8 驗證。

## Inventory 前後

| 指標 | Before | After |
| --- | --- | --- |
| Scanner | 107 | **106** |
| Catalogue | 106 | **106，不變** |
| Extra | `WALER_CONTACT_GEOMETRY_POLICY` | **0** |
| Missing | 0 | **0** |
| Description-source overlap | 0 | **0** |
| Preserve／formatter／fallback | 80／24／2 | **80／24／2，不變** |
| 原 inventory test | failure | **passed** |

根因是 `waler_contact_face.py` 的 `__all__` 匯出名稱字串被 lexical scanner 當成 code。Policy 本體仍為 `('planar_side_formal_topology', 1)`，不是 diagnostic；常數、imports、result default／metadata 及 cache equality 的 production source 全未修改。

[inventory-before.json](evidence/inventory-before.json)／[inventory-after.json](evidence/inventory-after.json) 保存實際數據與 after 全部 code 集合；`WALER_CONTACT_FACE_AMBIGUOUS` 仍在 inventory。

## Completeness／Correctness：A1～A8

正式測試變更只在 `tests/test_dxf_review_items.py`：新增 `_lexical_diagnostic_codes` 與 `DiagnosticInventoryScannerTests` 的 10 個測試方法，原 collector 一般分支改為呼叫 helper；新增 `patch` import 只供隔離 fixture 使用。

| 驗收 | Implementation／測試證據 | 結果 |
| --- | --- | --- |
| A1 Export-only | `test_export_only_policy_list_is_not_a_diagnostic`；`test_export_only_symbol_names_in_tuple_are_not_diagnostics` 包含 policy／telemetry／rule／feature 名稱 | PASS |
| A2 同名 export＋diagnostic | `test_same_export_and_diagnostic_text_keeps_the_diagnostic_occurrence`：positional／keyword、typed issue 轉 message、mapping keys／values、set／tuple 七種 context 保留同一文字 | PASS |
| A3 真 `_POLICY` code | `test_true_diagnostic_policy_suffix_is_collected`；未知 `UNREGISTERED_POLICY` 也保留並遭 catalogue 拒絕 | PASS |
| A4 靜態與保守邊界 | `test_unproven_export_contexts_keep_their_literals` 固定 14 種 unsupported／dynamic／nested／chained 形式，不執行或猜測 expression | PASS |
| A5 既有收集路徑 | `test_special_files_keep_producer_context_and_generated_role_codes` 以完整 collector 的三檔 fixture 驗證兩個 special-file 的 literal-only 行為、排除 catalogue／collection 自證及 11 個生成 role codes；A2 保留 typed／mapping；原 equality 保留全 106 | PASS |
| A6 未知真診斷 | `test_unknown_true_diagnostic_still_fails_catalogue_completeness` 從 code occurrence 收集新值，validator 必須拋 `ValueError` 未分類；不是 skip／xfail | PASS |
| A7 Catalogue contract | 原 inventory assertions 保持；新增 missing code、duplicate description class、missing display type／formatter 失敗 fixtures；原中文 safe fallback 及 projection 測試通過 | PASS |
| A8 Scope／產品 | 259 個相關案例通過；scope／SHA-256 證明 production、catalogue、policy、main specs、其他 change／archive 未動 | PASS |

### 支援的 `__all__` 語法

目前 repository census 共 51 處，全為 module-body `Assign/List`，見 [export-forms-before.json](evidence/export-forms-before.json)。實作支援 `ast.Module.body` 中單一 Name target 的 `__all__ = [...]`／`__all__ = (...)`，RHS 每個元素都為 string constant；只跳過該元素節點。相同文字其他 occurrence 不跳過。

不支援安全排除：annotated assignment、list／tuple concatenation、`+=`、append／extend、dynamic call／comprehension／starred／mixed elements、name reference、chained assignment、conditional block、function／class 內同名變數。這些形式依原 lexical 規則保守收集；不是默默視為安全 export，也沒有新增 AST evaluator。

## Coherence：設計與原契約

- D1：依 node occurrence 分類；沒有單 token ignore、suffix ignore 或把 policy 加入 catalogue。
- D2：只接受目前來源所需的靜態形式，加 tuple；其餘保守邊界與 design 完全相同。
- D3：原 `_DIAGNOSTIC_PRODUCER_PATHS`、19 個 `_NON_MESSAGE_UPPERCASE_LITERALS`、`_literal_validation_message_codes`、`_importer_engineering_roles` 與原 inventory test **source segment 完全相同**，見 [unchanged-contracts.json](evidence/unchanged-contracts.json)。沒有減少或放寬 assertion。
- D4：沒有 production／catalogue／架構／工程政策改變，不需產品 spec delta 或更新長期 Architecture／Domain／Solver／Workflow truth。

AST diff 核對所有既有函式：只有 `_producer_diagnostic_codes` 改變；其他既有 helper／測試方法均未修改。Runtime catalogue 負向 fixtures 的 `patch` 有 context manager 隔離並恢復，沒有寫入 production 檔案。

## Red→Green 與 strict validation

| 階段 | 實際結果 |
| --- | --- |
| Planning strict | `openspec validate fix-diagnostic-inventory-export-classification --strict` PASS；CLI 接受 skip_specs／zero deltas；[log](evidence/planning-strict.log) |
| 原失敗重現 | 1 case、1 failure、0 errors／skipped；[baseline.log](evidence/baseline.log) |
| 抽出原語意 helper 後的新 fixtures | 5 cases、3 passed、2 export-only failures；證明會攔原誤判；[fixtures-red.log](evidence/fixtures-red.log) |
| Occurrence 分類與原 inventory | 6/6 passed；[classification-green.log](evidence/classification-green.log) |
| 保留 collection／special／dynamic 路徑 | 6/6 passed；[collection-green.log](evidence/collection-green.log) |
| 完整 scanner／catalogue fixtures＋原 inventory／safe fallback | 12/12 passed；[catalogue-green.log](evidence/catalogue-green.log) |
| Implementation strict | 同一 strict 命令 PASS；[log](evidence/implementation-strict.log) |

所有 unittest 執行皆使用 `python -B -X utf8 .../evidence/run_tests.py <group> <test names...>`。每個同名 JSON 保存完整命令、returncode、test names 與 counts；runner 亦保存測試中的 stderr／stdout。Baseline／red 失敗按真實狀態保留，沒有用它們當作最終失敗或最終成功。

## 回歸與限制

| Group | 範圍 | 最終結果 |
| --- | --- | --- |
| review-regression | 完整 `test_dxf_review_items`，含 10 個新增 scanner／catalogue 測試及既有 projection／formatter／safe fallback | **60 passed** |
| waler-regression | 完整 contact-face recognition 與 initial-design settings；含 `test_policy_cache_miss_and_equivalent_new_cache_hit` | **108 passed** |
| recognition-regression | loose-line recognition、HATCH pure recognition、Joist critical diagnostic、CornerBrace evidence | **64 passed** |
| boundary-regression | module／presentation／application-domain boundary 三組 | **27 passed** |
| 合計 | 原 249 個相鄰案例＋10 個新案例；不重複加總 focused runs | **259 passed、0 failed、0 errors、0 skipped** |

[regression-summary.json](evidence/regression-summary.json) 與各 group `.json/.log` 保存命令、範圍與結果。本次有界相關回歸全部通過，未觀察到新增 regression；沒有執行全部 repository tests，不能據此宣稱 repository 所有測試全綠。Waler fixture 中既有 ezdxf FIELD-copy 訊息亦保留於日誌，不改成測試 failure 或忽略測試。

## Scope／雜湊

[scope-review.json](evidence/scope-review.json) 核對本輪前後 **1,440 個受保護檔案**：只有 `tests/test_dxf_review_items.py` 為授權修改；新檔只位於本 maintenance change。其餘無新增／遺失／意外差異。

- 201 個 production 檔案完全未改，包括 contact-face 常數、models、importer、Workflow、recognition、Preview 及 catalogue。
- 254 個 tests 路徑中只有上述一檔改變；沒有新增其他正式 helper／fixture 檔。
- main spec 下 75 個受保護檔案、archive 下 860 個檔案完全未改；這是檔案數，不是 capability 數。
- Catalogue 仍是原 106 codes／80＋24＋2 分類，沒有登錄 policy token、修改值、刪除 export、修改 recognition、schema 或 persistence。
- 沒有 Git state-changing operations、spec sync 或 archive；使用者原有 dirty workspace 不作為本輪 diff。

## Follow-up 與 Blocking

既有 main spec 的歷史「90-code」文字與目前 runtime 106 的差異保留為文件追溯 follow-up。未修改 main spec，未增減 codes，沒有藉 maintenance 清理歷史非訊息清冊。這項已知範圍外事項不構成本 change Blocking。

原 inventory regression 已由正確的 export occurrence 分類修正；沒有新增本 change correctness regression。**具備 archive 條件，尚未 archive，等待使用者確認。**
