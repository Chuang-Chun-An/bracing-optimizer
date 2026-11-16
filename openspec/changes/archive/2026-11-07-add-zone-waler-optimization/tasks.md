# 圍令分區求解實作任務

## 閱讀導航

- **P0 現在必讀（3 項）**：[proposal](proposal.md)「快速摘要」「In Scope／Out of Scope」及下方「實作前閱讀」。先確認本案依賴統一設定 v2，不在本案重做分區功能。
- **P1 實作前閱讀**：只讀目前任務組對應的 design Decision／Requirement；共用護欄為 D2、D4。
- **P2 需要時再讀**：第 6 組才讀批次來源往返；第 7 組讀回歸及並行 change。DXF 辨識、托梁介面、搜尋調參可先跳過。

## 實作前閱讀

每組均以 proposal 的 scope 為界；下表連結為該組的必要讀物，不要求重讀完整依賴案。

| 任務組 | Design | Spec Requirement／驗收入口 |
|---|---|---|
| 1 範圍解析 | [D1、D6](design.md) | [分區規格](specs/zone-waler-optimization/spec.md)「批次入口必須依設定模式分流」「求解範圍必須由圍令自身歸屬決定」；依賴案 proposal 及 design D1、D4 |
| 2 工程輸入／準備 | D2 | [準備檢查](specs/main-project-validation/spec.md)；分區規格「本區輸入必須保留完整工程關係」 |
| 3 Request／引擎 | D3、D4 | 分區規格「分區求解只改變組合範圍」「採用前必須確認本次範圍仍相同」 |
| 4 UI | D1、D3 | 分區規格「批次入口必須依設定模式分流」；[採用規格](specs/global-waler-result-adoption/spec.md)「Dialog 須顯示已採用摘要且關閉不撤銷」 |
| 5 採用／失敗保護 | D4 | 分區規格「採用前必須確認本次範圍仍相同」；採用規格「合法全域結果須立即自動採用」及主規格未修改的原子性／UI 失敗條款 |
| 6 來源／保存 | D5 | 分區規格「計算來源必須區分分區與全案」 |
| 7 整合／交付 | D6、Architecture Alignment、風險 | 三份 delta 的全部 scenarios、proposal「不變事項」 |

## 1. 依賴契約與單區範圍解析

- [x] 1.1 確認 `unify-design-zones-forms-and-elevations` 已實作／驗證有效設定 v2、typed Waler assignments、共同 resolver、已知舊模式識別；以其對應測試及具體 API 對照 D6，未交付時回報依賴未滿足，不在本案補做 v2 或猜格式。
- [x] 1.2 在 Application 新增小型不可變 Waler scope 及共用解析服務（D1）；測 v2 A／B、無清冊／v1、未知／毀損設定、缺區及 RC／未完成狀態，驗證不建立第二份歸屬真相。
- [x] 1.3 建立依正式區清冊取得 counts／owned／eligible IDs 的查詢；測跨區連接、相同型式／高程不加成員、零圍令／全 RC／恰一 eligible 圍令，並驗證維持原集合相對順序、不改正式資料。

## 2. 本區 readiness 與完整工程輸入

- [x] 2.1 在 `project_solver_readiness.py`／`project_checks.py` 增加 D2 的 `WALER_ZONE` 範圍判定；擴充 `test_project_solver_readiness.py`，驗證 B 缺型式／料長不擋 A、本區一支缺準備即全區拒絕、未知型式不能略為 RC，舊 Global 仍全案檢查。
- [x] 2.2 在 `solver_input_builder.py` 提供經正式 gate 的 scoped public boundary，重用現有 target filtering 並保留完整 Project；新增對應 builder 測試，驗證同一 Waler 的完整／scoped inputs 精確一致，含區外支撐／斜撐／角撐衍生禁接點小數及材料 context。
- [x] 2.3 整合開始、cache／採用前使用同一準備報告；擴充 `test_main_project_validation.py`，驗證區外缺高程／非法引用仍全案拒絕、Qty=0 可採購、空材料型式 fallback、Single／Support gate 不變，檢查流程無正式 mutation。

## 3. 固定 request 範圍並沿用既有組合引擎

- [x] 3.1 在 `optimize_waler_global.py` 的 request/result envelope 接入 D3 的 Application scope，確保分區 caller 不可省略範圍、舊 caller 相容；擴充 `test_optimize_waler_global.py`，驗證 local optimizer／DP 只收到 expected eligible inputs，不把 zone／Project 交給 Algorithms。
- [x] 3.2 以 controlled candidate pools 驗證本區 counts、Out／尾端調整塊排除、ratio denominator、local regret 與排序；測區外已選材料改變不影響同候選下本區選擇、rank 6 可選、單支區仍用 Global profile，保留原 objective／policy。
- [x] 3.3 驗證本區任一 local 無候選、merge exception 或 cancellation 時不進入部分 DP／採用；擴充既有 cancellation 測試並確認 worker 無區外結果／cache 副作用。

## 4. 單選分區與視窗範圍文案

- [x] 4.1 在 `main.py` 按正式設定模式投影「分區圍令配置／全部圍令配置」並保留單支入口；擴充 `test_single_support_dialog.py` 的按鈕契約與模式測試，驗證 v2 明確轉換成功才切入口、取消轉換保留舊模式。
- [x] 4.2 新增或重用單選視窗，按 D1 顯示正式區名、數量與未完成原因，選完再建立有效 scoped request；測取消／無分區／零圍令／全 RC 不開 worker、不分配 executable snapshot、不改成果／時間／dirty／cache，不提供全選／多區或逐支任選。
- [x] 4.3 在 `waler_global_solver_dialog.py` 及進度／成功 callback 接入同一 scope 顯示；擴充 `test_waler_global_reliability.py`，驗證區名、實際參與數、「本區材料比例目標」「分區結果已採用」、失敗文案與舊全場文案各正確，20／50／30 預設及輸入檢查不變。
- [x] 4.4 驗證換區需重新開視窗、running 禁止關閉、完成可關閉且不撤銷採用、worker start failure 恢復正常關閉；沿既有 Dialog reliability 測試確認無模態／registry／thread bridge 回歸。

## 5. 完整參與集合與原子採用

- [x] 5.1 在 Application 採用邊界加入 D4 guard，以目前正式 Project 重建 scope／inputs；擴充 `test_waler_global_apply.py`，測區刪除、成員增減／改派、RC 切換、材料／禁接點變更、registry stale／CAD guard，驗證整份拒絕且無部分新案。
- [x] 5.2 在 `ProjectResultModel.stage_waler_global_result()` 接入不可由輸出自定義的 expected scope，核對候選、local records、provenance 與完整 eligible 集合；測少支、多支、重複 ID、區外支及缺 record 拒絕，輸入 model 不變。
- [x] 5.3 以 A／B 區混合 single／global／manual／RC／Support 歷史驗證只新增一個 A 批次、只切換 A eligible 新案、其餘排列與選用保留；重送同 event 不增批次或重驗，自動統一驗證仍只排程一次。
- [x] 5.4 延伸 staging／commit failure、invalid／missing solution 與 post-commit refresh failure 測試；驗證提交前失敗保留成果／時間／dirty／cache，提交後 UI 失敗保留批次且啟用 projection stale。
- [x] 5.5 若雙圍令共用功能已成立，依 D6 加整組在區內成功、不可拆單元跨區拒絕的整合測試；驗證不跨區加 partner、不拆案／解除配對、不變更其工程契約。尚未成立時記錄不適用，使用最小 scope 契約 fixture 驗證不接受範圍外輸出。

## 6. 計算來源投影與保存往返

- [x] 6.1 在 `result_history.py`／`project_results.py` 沿 D5 寫入選用的分區來源快照，驗證版本／mode／非空區名；擴充結果歷史 contract 測試，驗證缺省舊批次可讀、未知或 malformed 新標記拒絕、不新增 batch source／schema 版本。
- [x] 6.2 在 `result_history_panel.py` 及來源摘要使用同一來源投影，測分區批次與舊全案批次可區分、改區名／改派後保留計算時名稱而現行歸屬仍取 resolver，不猜補缺省來源、不用歷史來源當目前合法證明。
- [x] 6.3 擴充 `test_waler_global_persistence.py` 及歷史往返案例，驗證 Save／Open 保留標記、participants、rank 6、pieces、歷史與選用，不執行搜尋／驗證；預覽、材料摘要及輸出繼續只使用正式勾選方案。

## 7. 整合回歸、文件與 OpenSpec 驗證

- [x] 7.1 執行本案新增 scope／builder／UI 測試及 `tests.test_optimize_waler_global`、`tests.test_waler_global`、`tests.test_waler_global_apply`、`tests.test_waler_global_reliability`、`tests.test_waler_global_persistence`、`tests.test_project_solver_readiness`、`tests.test_main_project_validation`，確認各組 focused checks 通過。
- [x] 7.2 執行 `tests.test_application_domain_boundaries`、`tests.test_presentation_module_boundaries`、`tests.test_solver_operation_registry` 及受影響的 result-history／result-validation／單支／RC 回歸；若兩個 DXF 並行案已合入，驗證其正式 IDs／不可拆契約無回歸，不擴張本案 scope。
- [x] 7.3 實作驗證後局部更新 `docs/WORKFLOW.md` 入口／新舊模式／採用範圍及 `docs/SOLVER.md` Global input scope／比例說明；核對 proposal 不變事項，只有確有新 Architecture／Domain 長期決策時才更新其 owner，不把未實作提案寫成事實。
- [x] 7.4 執行最終 regression：`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；將新失敗與可重現既有失敗分清，不刪測試或降低 assertion，記錄實際命令、結果與未解問題。
- [x] 7.5 執行 `openspec validate add-zone-waler-optimization --strict` 及 OpenSpec implementation verification，逐條對照三份 spec scenarios、tasks 與 proposal scope；交付 review 結果並明列依賴狀態／限制，未驗證前不 archive。
