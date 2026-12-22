# Tasks

## 實作前閱讀

| Task group | 必讀內容 | 要確認的行為／決策 |
| --- | --- | --- |
| 1. 回歸案例 | `proposal.md`「現況與目標」；delta spec「共享來源的角撐必須逐筆唯一轉接」；design D1、D5 | shared source 不是歧義，完整 evidence 證明一對一保存；數值仍 exact |
| 2. 核心修正 | design D1、D2、D3；主規格「切割前保護事實與切割後工程事實必須分離」 | protection facts 不被 stage 覆寫，target child 仍由 `RelationTransfer` 決定 |
| 3. Workflow 相容性 | delta spec 的 replay／cancel scenario；design D3、D4 | split、cancel、replay 共用 validator，不新增 persistence truth |
| 4. 最終驗證 | proposal「不變事項」「Out of Scope」；全部 delta spec scenarios | 300 mm、原子 rollback、schema 與無關模組維持不變 |

## 1. 建立共享來源角撐回歸案例

- [x] 1.1 在 `tests/test_dxf_waler_split_lifecycle.py` 或一個專責小型測試模組建立忠實重現 Y1A failure shape 的合成 fixture：兩筆 CornerBrace relations 共享 raw source handles、canonical CornerBrace source identity、Strut identity、terminal 與 old Waler subject，但具有不同 Waler attachment、Strut attachment、fixed length 與 strut-hole station；驗證切割前 `required_corners` 保留兩筆 distinct relations，且 fixture 不以 display ID、list／set／insertion order、nearest geometry、proximity fallback 或新 tolerance 取得唯一性。
- [x] 1.2 為 shared-source fixture 加入成功與 reversed／shuffled staged connection order 案例，以及真正遺失、完整 evidence 重複、wrong-child、Waler attachment、Strut attachment、fixed length、strut-hole station 改變的拒絕案例；changed fact 得到零 exact candidate 即符合預期，不要求與 missing 使用不同 diagnostics。驗證失敗後 live workflow、history 與 revision 零副作用；執行 `.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_split_lifecycle -v` 確認現行誤判與既有 fail-closed 邊界。

## 2. 修正逐筆 relation evidence 與共用 validator

- [x] 2.1 在 `dxf_import/waler_split.py` 讓 `ProtectedCornerRelation` 明確表達 `corner_source_identity`，並建立只使用既有 source、Strut terminal、attachments、fixed length 與 strut-hole station 的 pure relation-evidence projection；驗證 typed facts 不包含 display ID、list index、rounding 或新 tolerance。
- [x] 2.2 在 `dxf_import/waler_split_relations.py` 以完整 relation evidence 篩選 staged `CornerBraceConnection`，要求每筆 committed relation 恰好一個候選，再用既有 `RelationTransfer` 驗證正確 child；驗證零筆／多筆／錯 child／changed fact 仍丟出拒絕且不修改 stage。
- [x] 2.3 執行 `.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_split tests.test_dxf_waler_split_lifecycle tests.test_dxf_waler_split_workflow -v`，確認 shared-source 成功案例與既有禁止點、角撐、雙路及 rollback 測試全部通過。

## 3. 驗證切割、取消、重播與實際 Y1A

- [x] 3.1 補齊新切割、最後切割取消與 same-fingerprint replay 對 shared-source CornerBrace relations 的 workflow tests，確認三條路徑呼叫同一 `validate_preserved_corner_relations()` 語意，且保存資料不新增 relation key 或 schema 欄位；執行對應 lifecycle／project tests 驗證。
- [x] 3.2 新增以 `assets/sample_dxf/Y1A擋土支撐簡化版.dxf` 為來源、沿用既有 `skipUnless` asset gate 且集中一次 recognition 的 focused regression，對 W2 輸入 28000 mm，確認不再因 CB27／CB28 共享 source handles 而拒絕，並在其餘 Gate 2 均合法時成功建立兩個 children。
- [x] 3.3 在 Y1A regression 另外斷言 28000 mm 的 Gate 1 仍使用原 300 mm 規則、原始 DXF 未被寫入且 CornerBrace connection facts 完整保留；執行新增測試模組並記錄實際耗時與結果。

## 4. 最終回歸與 OpenSpec 驗證

- [x] 4.1 執行所有圍令切割回歸：`.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_split tests.test_dxf_waler_split_workflow tests.test_dxf_waler_split_lifecycle tests.test_dxf_waler_split_identity tests.test_dxf_waler_split_state tests.test_dxf_waler_split_project -v`，確認無切割、取消、replay、identity 或 persistence regression。
- [x] 4.2 執行受影響的 CornerBrace／DXF module boundary focused tests，確認本 change 未改 recognition、repair owner 或 dependency direction；若測試發現需修改這些 out-of-scope owner，停止並回報而不擴張實作。
- [x] 4.3 執行 `openspec validate fix-waler-split-corner-brace-transfer-identity --strict` 與 OpenSpec implementation verification，逐一對照 delta spec 五個 scenarios，確認 proposal、spec、design、tasks 與實作一致。
- [x] 4.4 檢查最終 diff，確認沒有 UI、Solver、Domain 300 mm、Project／Review schema 或無關 cleanup；由於長期 Architecture／Domain／Solver／Workflow truth 預期不變，驗證不需更新長期文件，若實作證據推翻此前提則先停止並回到 proposal／design 重新評估。
