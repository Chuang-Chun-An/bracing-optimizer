# 圍令禁接點數值一致性實作任務

## 實作前閱讀

| 組別 | 現在必讀 | 實作前閱讀 | 需要時再讀／可先跳過 |
| --- | --- | --- | --- |
| 0 | [proposal](proposal.md)「不變事項」「差異決策與證據界線」 | 主 `waler-plan-evaluation`「既有路徑差異必須先報告並決策」；design D6 | 可先跳過 Solver 搜尋內部 |
| 1 | design D1；[評估 delta](specs/waler-plan-evaluation/spec.md)「禁接點數值不得在流程間遺失精度」 | `docs/SOLVER.md` §8；相關 builder 測試 | Domain 整數欄位僅回歸時閱讀 |
| 2 | design D2；評估 delta「自動與人工流程使用共用核心評估」 | `test_waler_plan_evaluation_characterization`、`test_plan_editing` | 可先跳過候選 pool／尾端完整歷史 |
| 3 | design D3；[Editor delta](specs/waler-editor-result-mutation/spec.md) | 主 Editor spec 的確認、stale、no-op | GUI guard 細節在交易測試需要時讀 |
| 4 | design D4；評估 delta「禁接點不同的求解請求不得誤用相同快取」 | `docs/SOLVER.md`、`test_optimize_waler`、Single Dialog memory flow | 不處理其他 cache context 改版 |
| 5 | design D5；[採用 delta](specs/global-waler-result-adoption/spec.md)、[保存 delta](specs/project-schema-compatibility/spec.md) | `project_results`、`result_lifecycle`、serializer及往返測試 | rename／副本測試需要時讀舊 D4 |
| 6 | design D6／Architecture Alignment；四份 delta scenarios | 下列最終驗證命令與 `docs/WORKFLOW.md` | 其他無關主 spec 不須通讀 |

本次只建立任務，所有 checkbox 保持未完成。組0是實作前的既有工程差異確認條件，不是本輪規劃尚缺的文件；不可因CLI顯示artifacts ready就宣稱已獲實作授權。

## 0. 確認已列明的人工判定差異

- [x] 0.1 對照 proposal B1 與使用者後續指示，確認是否已明確接受「人工重算使用原禁接點，299.6 mm 判 invalid」。若尚未確認，引用主 `waler-plan-evaluation` 的差異決策 requirement，僅停在此 gate；已有確認則不重複詢問。驗證：記錄實際確認依據，不把 propose 或 CLI ready 當確認。

## 1. 建立保留精度的禁接點契約

- [x] 1.1 在現有 Application input contract 旁實作 D1 的純驗證入口並更新 `WalerProblemInput`／`wales.Config` 禁接點型別標註；保留 builder 的投影、sorted／set、加減與數值。驗證：新增正式 public builder tests，500整數角撐產生`.0`、500.25產生非整數，值與順序不變；不可引入 Algorithms → Application 依賴。（評估 delta「禁接點數值不得在流程間遺失精度」）
- [x] 1.2 補齊 D1 負例與狀態保留測試，逐項覆蓋 bool、字串、null、NaN、正負無限值；另測有限負位置／超長位置不被clip，5700／5700.0等值。驗證：相關入口在正式effects前拒絕非法值，原成果／cache／時間／dirty不變，其他整數欄位沒有被放寬。（同 requirement）

## 2. 統一人工與自動評估輸入

- [x] 2.1 移除 `WalerPlanEditing.recalculate`／`validate` 對禁接點的round，重用D1並傳原值給既有evaluator；不改總長、segments、clearance或料長正規化。驗證：B1同一plan在自動、人工validate、人工recalculate全部invalid，issue code與原禁接點facts一致，invalid不執行allocation／local score。（評估 delta「自動與人工流程使用共用核心評估」）
- [x] 2.2 增補等號／兩側矩陣與相容性測試：joint6000對5699.6／5700／5700.0／5700.4／6299.6／6300／6300.4，結果須為T／T／T／F／F／T／T；整數及未受影響合法plan的allocation、components、score exact equality。驗證：現有人工invalid確認、取消、no-op與歷史Open／Save不重算測試保持通過。（同 requirement、design D2）

## 3. 修正編輯基準精度

- [x] 3.1 在 `semantic_baseline` 保留原數值tuple並沿用既有target/context比較；補 `semantic_baseline_matches` tests。驗證：5700→5700.4失配，5700→5700.0相符，visibility／時間／無關成果變更不新增stale。（Editor delta「圍令編輯基準須辨識禁接點實際數值改變」）
- [x] 3.2 在既有Main確認交易測試供給已變更的target context，驗證舊draft拒絕且較新result／時間／dirty保留；維持原UI模態與工程修改guard，取消／no-op不新增effects。驗證：不得藉移除guard製造可達性，測試說明這是確認邊界回歸。（同 requirement、design D3／D6）

## 4. 修正單支快取鍵

- [x] 4.1 `OptimizeWaler.build_cache_key` 以D1原值排序tuple替代int截斷，更新 `CACHE_SCHEMA` namespace，保持其他key components。驗證：5700與5700.4鍵不相同，5700與5700.0相同，舊v2鍵不命中；既有policy token與整數請求回歸通過。（評估 delta「禁接點不同的求解請求不得誤用相同快取」）
- [x] 4.2 補實際memory查找／採用測試，以A新鍵放入結果後，B不得提示或取得「相同條件」結果；保留所有adoption／stale guards。驗證：已有清快取及stale completion tests仍通過，不宣稱一般工程修改一定保留entry。（同 requirement、design D4／D6）

## 5. 修正全域來源採用與保存

- [x] 5.1 `global_provenance`／`validate_lifecycles`沿D1保留及驗證禁接點；必要時附圍令ID與欄位index診斷，不放寬其他欄位。驗證：正式builder輸入加可採用candidate可完成staging／commit；`.0`與4500.25均成功；任一非法來源整次拒絕，無部分更新，版本／participants／副本負例仍拒絕。（採用 delta全文、design D5）
- [x] 5.2 用實際serializer驗證schema4／provenance v1的Save／Open往返；補整數舊來源、真小數、多副本、純rename數值保留及無來源舊成果。驗證：數值／順序／selection_id／layout／saved verdict不變，Solver／evaluator不被呼叫，非法型別／副本矛盾拒絕整筆Open並保留目前state。（保存 delta全文）

## 6. 整合驗證與文件收斂

- [x] 6.1 將四組最小案例的必要fixture與assertions納入 `tests/`，串接真public builder、全域協調／採用及serializer；只stub耗時search輸出，不mock evaluator合法性。驗證：測試不依賴tmp／使用者Project，並分別標示已重現的判定、比較／鍵漏洞與尚未證明的UI可達性。（design D6、四份delta）
- [x] 6.2 執行最終相關回歸：下列測試命令與現有固定seed Waler／Global Solver regression；只在新失敗或新變更需要時擴大。驗證：記錄passed／skipped／failed與既有失敗，integer candidate ordering／score、retention、seed、stale／cache與boundary tests不變，不降低assertion。（四份delta、Solver safety）
- [x] 6.3 完成後更新 `docs/SOLVER.md` 的禁接點／cache／人工評估說明與 `docs/WORKFLOW.md` 的基準／來源保存流程；不把規劃寫成已完成。驗證：仍明列300mm門檻、無schema migration／歷史重驗；確認Architecture／Domain規則未變，無需順便重構或改寫。（proposal Impact、design Architecture Alignment）
- [x] 6.4 逐條對照proposal scope、四份delta scenarios、design決策與任務執行OpenSpec implementation verification，並跑 `openspec validate fix-waler-forbidden-point-consistency --strict`。驗證：交付實際證據與已知限制，無未授權scope；未要求時不sync／archive／部署。（四份delta、Definition of Done）

## 最終相關回歸命令

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest tests.test_solver_input_builder tests.test_optimize_waler tests.test_optimize_waler_global tests.test_waler_plan_evaluator tests.test_waler_plan_evaluation_characterization tests.test_plan_editing tests.test_waler_global_apply tests.test_waler_global_persistence tests.test_waler_global_reliability tests.test_engineering_result_lifecycle tests.test_engineering_edit_transactions tests.test_project_persistence tests.test_solver_dialog_operation_gate tests.test_solver_dialog_close_policy tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -q
openspec validate fix-waler-forbidden-point-consistency --strict
```

新增的專項tests若另開module，加入上述實際驗證清單；只有行為證據通過才勾選對應tasks，artifacts齊備不代表功能完成。

## 實作確認紀錄

2026-10-23：使用者在審閱四項具體案例及本 change 提案後，明確指定 `$openspec-apply-change fix-waler-forbidden-point-consistency`，授權依本提案實作；B1 使用原禁接點值、299.6 mm invalid／300 mm valid 隨指定 change 一併採用。既有工程門檻未改，不另重複詢問。
