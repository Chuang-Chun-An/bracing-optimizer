# Verification Report: preserve-corner-brace-waler-contact-position

## 閱讀導航

- **現在必讀（P0）**：先看「Summary」與「CRITICAL」，確認為何本 change 尚不可 archive。
- **實作前閱讀（P1）**：需要處理阻擋項目時，再讀 `tasks.md` 的6.2、6.3、7.1，以及 `gate-corner-brace-by-visible-body-length` design的D1、D4。
- **需要時再讀（P2）**：正式DXF基線、逐筆Y05位置與效能資料分別位於 `evidence/current-official-dxf-baseline.md`、`evidence/y05-contact-position-verification.json`、`evidence/contact-resolver-performance.json`。

## Summary

| Dimension | Status |
|---|---|
| Completeness | 21/24 tasks；3項仍未完成 |
| Correctness | 1/1 modified requirement已找到實作；contact-position focused tests與current-source baseline通過，但完整regression被既有pre-Ownership admission phase-order違約阻擋 |
| Coherence | D1–D7 的 private evidence、pure resolver、Admission→Formalization revalidation、保守 consumer 與 persistence boundary 均一致；未發現設計矛盾 |

## Implementation mapping

- Contact contributor／position 與 deterministic all-members grouping：`dxf_import/corner_brace_recognition.py:72`、`:619`。
- 唯一最近 Waler position 與 finite relationship：`dxf_import/corner_brace_recognition.py:748`、`:821`。
- Admission 傳入 current finite members，且 measurement view 將 operation-local admission 交給 Formalization：`dxf_import/corner_brace_activation.py:303`、`:373`。
- Formalization 使用同一 resolver 比對 saved position 與 current position；失配才產生 `current_active_relationship_changed`：`dxf_import/recognition.py:3505`。
- Runtime evidence 不進 persistence：`dxf_import/models.py:1347`、`dxf_import/importer.py:110`，並由 focused serializer test 驗證。
- Multi-contributor position 不任選第一個 Waler split target：`dxf_import/waler_split.py:258`、`dxf_import/waler_split_relations.py:99`。
- Architecture 已記錄 finite contact position、唯一最近 position 與 same-position revalidation：`docs/ARCHITECTURE.md:262`。

## CRITICAL — archive 前必須處理

1. **Task 6.2 downstream對照尚不能接受。** 相同SHA、共同76 roots的raw fragments、physical supports、tracks、pairs、raw Bodies與admission verdict已逐欄相同；但current runtime先以全部provisional Bodies建立Ownership，再由`shadow_admissions()`補量admission。例：15A5為19 provisional／6 admitted／19 Ownership Bodies。這不是spec允許的contact-position差異，也不能宣稱為H350修復。
2. **Task 6.3仍有3個OwnershipWorkflow regression。** 完整命令為158 tests／359.895 s，3 failures、12 skipped、其餘143通過。Current Y05／Y29 baseline、149-root oracle、`20DF`及mapping drift都已處理；剩下3筆最小synthetic failures一致顯示stopped Body進入Ownership，產生4筆不應存在的suppressed Bodies，或restore後structured evidence由5筆變1筆。早期直接傳入roles的一行隔離實驗雖修正兩筆suppression，卻因高程scope尚未完整而清空formal subject，已撤回。安全修正需要把晚期admission→filtered Ownership→projection整段重接，超出本change核准設計；assertions未降低。Task中的double-Waler module名稱已修正為`tests.test_double_waler_recognition`。
3. **Task 7.1的後置條件未成立。** `docs/ARCHITECTURE.md`已更新且DOMAIN／SOLVER／WORKFLOW無本change新truth，但task明定須在所有implementation與regression通過後才完成。完成6.2／6.3前不能勾選。

## WARNING

- 未發現contact-position resolver本身偏離D1–D7；目前阻擋位於它之前／周圍的既有admission→Ownership orchestration。
- Fresh Y05為60 formal H300、509 structured Bodies、60 relationship assessments、60 runtime contact positions；60/60位置證據符合核准reference。16個H350仍為completion-blocking unresolved，本change沒有新增其RailTrack／Body-selection規則。

## SUGGESTION

- 保持本change範圍，不併入H350 RailTrack／Body-selection修正。Admission／Ownership phase-order應由獨立、明確核准的修復處理，之後回來重跑Tasks 6.2／6.3。

## Final assessment

3 critical issues found. Contact-position產品邏輯與current-source baseline已閉環，但pre-Ownership admission契約目前未成立；在獨立修復並重跑剩餘regression前不可archive。
