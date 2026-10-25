# schema 3 專案相容載入任務

## 閱讀導航

- **P0 現在必讀（2 項）**：[proposal.md](proposal.md)「快速摘要／不變事項」與下方「實作前閱讀」中目前 task group 的一列。
- **P1 實作前閱讀**：只讀該列的 design Decision、delta Requirement 及相關現行模組／測試，再依編號實作。
- **P2 需要時再讀**：schema 4 retained source、DXF source repair、輸出與主規格細節依任務觸及才讀；可先跳過搜尋／評分及 Web Demo。

## 實作前閱讀

| 任務組 | Proposal | Design | Delta Requirement／最近測試 |
|---|---|---|---|
| 1 固定舊資料 | 現況與目標、已確認決定 | D1／D7 | 版本「schema 3 舊成果須完整轉入現行成果歷史」；`test_project_persistence.py`、`test_result_history_legacy_fixtures.py` |
| 2 輸入與版本 | In Scope／Out of Scope | D1／D2 | row「schema 3 輸入須按明定舊語意轉換」、版本「以版本上限…」；`test_project_persistence.py` |
| 3 成果 | 主要流程、不變事項 | D3／D7 | 版本「schema 3 舊成果…」；`test_result_history_contract.py`、`test_result_history_legacy_fixtures.py` |
| 4 整合載入 | 主要流程、Impact | D4／D5 | 版本「schema 3 缺少新 metadata…」「拒絕時…」；`test_project_service.py`、`test_project_state_transactions.py` |
| 5 保存與旁路 | 不變事項 | D6 | 版本「成功儲存…」；`test_project_persistence.py`、`test_excel_result_export.py` 及相關 DXF export 測試 |
| 6 最終驗證／文件 | 全部 P0、既有規格的明確取代 | D7、Architecture Alignment、上線與復原 | 兩份 delta 全部 scenarios；boundary／Project／history 回歸 |

以下依實際完成度勾選；每組先通過 focused tests 再往下一組。完整回歸以全部 test_*.py 的 unittest discovery 分組執行，GUI 模組維持序列；不跳過案例或降低 assertion。

## 1. 固定 schema 3 輸入與成果驗證資料

- [x] 1.1 從 Git `c95d333` 取 Y05／Y29 原 schema 3 JSON，加入 `tests/fixtures/schema3_projects/` 並在 README 記錄原路徑／commit／雜湊；驗證兩案確為舊單值 row、沒有新版欄位，不修改正式素材或 runtime `project_cases/`。（D7；版本「真正的 schema 3 舊檔」）
- [x] 1.2 依同版 serializer／既有測試模型建立固定成果 fixtures，記錄產生或逐欄對照方式；涵蓋普通／雙路支撐、柱梁 snapshot、五個圍令候選／尾端 Shim、manual／unknown、隱藏／多重勾選、零／多 Jack 與部分成果；驗證與原版輸出契約相符，不能用新版檔改標 3。（D3／D7；舊成果全部 scenarios）
- [x] 1.3 新增最接近 adapter 的 schema 3 regression 測試模組，明列各 fixture 的預期 owner／材料次序與長度／目標區域／方案數／選用或衝突／原時間；執行確認現況在已知 row／scalar 障礙失敗，保留失敗原因作基線，不放寬既有 assertions。（D7；row「舊單 Jack 目標保留」、版本「支撐與圍令布局保留」）

## 2. 版本專用 preparation 與輸入轉換

- [x] 2.1 在 Application 新增小型純 schema 3 adapter，固定原 table／row contract；實作單值 target→count 1／原 target 陣列、三個獨立空槽與共同欄位保留。用新增 focused tests 驗證合法舊案通過、深層 copy 不改原 payload、槽位不共享。（D1／D2；row「schema 3 輸入須按明定舊語意轉換」）
- [x] 2.2 實作完整較新 row 的原值保留及混合／部分新欄位拒絕；測試 count 2／重複 targets／outside 三槽不被覆蓋，以及 bool／字串／float／null／非正 target、原版缺欄及未知 table／field 的定位錯誤。（D2；row 對應 scenarios）
- [x] 2.3 在 `ProjectSerializer` 建立回傳 canonical payload 的共同 preparation 邊界，先驗版本再 dispatch，保留 `validate_for_load()` 回傳與驗證契約；測試非法／未來版本先拒絕、只有整數 3 可轉舊結構、schema 4／5 缺欄仍拒絕、missing／1／2 原相容路徑不回歸，版本 3 的完整較新歷史不重編 ID 或僅因標籤舊而降級有效 proof。（D1；版本「以版本上限…」「已是現行歷史格式不重建」）

## 3. 舊成果正規化與選用保留

- [x] 3.1 實作 schema 3 Support 成果純結構驗證及 normalized history 建立，保留原 pieces／score／breakdown／snapshot，僅以舊資料推導內部幾何；測試單 Jack scalar 一致、零 Jack sentinel、多 Jack 第一 Jack 語意、原 scalar 矛盾與非有限值拒絕，不製造新版工程檢核證明。（D3；版本「schema 3 舊成果須完整轉入現行成果歷史」）
- [x] 3.2 接入既有 Waler pieces／segments＋tail 及正式 owner fallback，保留完整候選／明確人工來源；測試五案保留、尾端 Shim 不變、缺 owner／未知 owner／重複 result ID 在轉 dict 前拒絕，無資料被默默略過。（D3；版本「支撐與圍令布局保留」「隱藏候選保留」「成果壞引用」）
- [x] 3.3 重用既有 legacy grouping／visibility 交集及 `legacy_selection_conflicts`，保留唯一選用、未選、來源未知與全部衝突案；用 Support 逐支旗標及重複可見 Waler 案例驗證不任選、不刪案、不重複計量，schema 4 fixture 結果不變。（D3；版本「支撐 visibility 與多重勾選」）
- [x] 3.4 保留原整案時間，批次缺值不補時間；舊布局進入 pending 且只存原計算資訊。測試原時間／score 不變、缺 issues 不冒充通過、工程無效但可解析排列可讀，並以搜尋／工程 evaluator mock 驗證零呼叫。（D3；版本「舊工程無效仍保留」「不補造檢核或來源」）

## 4. ProjectService 載入交易與缺省資料整合

- [x] 4.1 修改 `load_project()` 以同一 canonical payload 驗證及 hydrate，保留 raw 供原 legacy-no-state 判斷；必要時讓 `_payload_has_solver_result()` 辨識 normalized 歷史。測試 `LoadProjectResult.payload` 與 hydrated models 一致、scalar 不進消費端、null／空／只含 Waler／部分成果皆可載入。（D5；版本與 row 的完整載入 scenarios）
- [x] 4.2 在可能有 DXF repair 副作用前完成轉換與 staged hydration，沿原 Main 原子採用；注入轉換／成果／hydration 失敗，測試原 input、成果、cache、DXF state、path、dirty 及檔案不變，來源 inspect／repair 語意不回歸。（D5；版本「拒絕時提供可行的下一步並保留目前狀態」）
- [x] 4.3 整合 metadata 缺省與原值傳遞；測試缺高程維持未設定、缺設計設定保持 legacy 自由 Zoning／逐支材料、BeamPositions／角撐數值保留、Project 資訊與 DXF workflow／Review snapshot 不被重建，非法 metadata 仍拒絕。（D4；版本「schema 3 缺少新 metadata 須維持原相容語意」）
- [x] 4.4 用最接近的 Main／service 整合測試驗證 Open clean、重畫／detail 不改 rows、新計算缺高程仍由原 gate 阻擋且舊布局不消失；開檔不顯示額外成功確認或要求重新建案。（D4／D5；row「消費端只見現行結構」、版本「開啟與新計算分開」）

## 5. 保存往返、檔案保護與輸出旁路

- [x] 5.1 驗證 schema 3 Open→Save／Save As→schema 5 Open 往返，必要時只修改對應 canonical 保存接點；測試全部方案／選用／衝突／來源／原時間／metadata 缺省維持，schema 5 不寫 scalar，再開不增批次、不改 plan ID。（D6；版本「schema 3 保存為現行格式並重開」）
- [x] 5.2 在暫存 Project 目錄測試只 Open／檢視／匯出／Close 不改 JSON bytes、不建 Project 升版檔或備份；明確 Save 沿原備份，Save As 原檔不變；注入現有 IO failpoint 驗證 JSON／managed DXF rollback 及 path／dirty 原語意。（D6；版本「開啟並非同意覆寫」「另存及保存失敗」）
- [x] 5.3 執行已選 pending 舊成果的材料明細、Excel／DXF 輸出及預覽回歸，驗證實際排列／尾端材料與現行狀態一致、隱藏候選不重複計量、多重勾選沿現行衝突政策；搜尋／工程 evaluator mock 確認 Open／Save／輸出無暗中重算。（D3／D4／D6；成果保留與缺省語意）

## 6. 最終回歸、長期文件與驗證

- [x] 6.1 執行新增 schema 3 focused tests，以及 `test_project_persistence`、`test_project_service`、`test_project_state_transactions`、`test_result_history_contract`、`test_result_history_legacy_fixtures`、`test_project_member_elevations` 的相關測試；驗證全部通過且 schema 4／5 原可讀及原拒絕案例均保持，記錄命令／結果。（D7；兩份 delta）
- [x] 6.2 執行 `test_application_domain_boundaries`、`test_dxf_module_boundaries` 與受影響 DXF load／save、輸出回歸，再執行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；確認無新的失敗，不刪測試、不降低 assertion，若有既存失敗分開記錄而不宣稱全通過。（Architecture Alignment／D7；最終 regression）
- [x] 6.3 實作驗證成立後，更新 README 相容入口、ARCHITECTURE 的 preparation ownership 與 WORKFLOW 的 schema 3 Open／Save 流程；驗證明確區分缺高程與新計算 gate、現行寫 schema 5，不改 Domain 硬限制／Solver 文件或無關歷程。（Proposal Impact；D6／D7）
- [x] 6.4 執行 `openspec validate support-schema3-project-loading --strict --no-interactive` 及 OpenSpec implementation verification，逐條對照兩份 delta／本任務／proposal scope；輸出驗證紀錄與尚未解決事項，確認沒有越界修改，再由使用者另行決定同步／封存。（全部 Requirements；Definition of Done）
