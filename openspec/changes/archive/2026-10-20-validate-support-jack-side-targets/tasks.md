# 斷點側別／目標區域方向驗證實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「不變事項」與下方「實作前閱讀」。以下勾選追蹤實作與驗證進度；不得把規劃文件完整當成功能完成。
- **P1 實作前閱讀**：依下表只讀目前 task group 的 [design.md](design.md) Decision 與對應 delta Requirement。
- **P2 需要時再讀**：主規格 `support-required-joints` 的人工／shared／cache 段落與 `docs/SOLVER.md` §4.8。GA、DXF、匯出與另一個 UI 美化 change 可先跳過。

## 實作前閱讀

以下 R1～R3 指 [必要接點 delta](specs/support-required-joints/spec.md) 依序三項 Requirement；V1～V3 指 [共用驗證 delta](specs/main-project-validation/spec.md) 依序三項 Requirement。代號只供導航，不取代正式規則。

使用者要求的前置 R1（與上方 Requirement 代號 R1 不同）已唯讀確認：`add-single-support-reoptimization` 已 apply 並封存，archive tasks 24/24 完成；`bracing_optimizer/application/single_support_input.py::SingleSupportInputBuilder` 及 `tests/test_optimize_single_support.py` 已存在，code path 與證據見 design「前置唯讀確認」。因此 tasks 3.3、4.3 與 6.2 的單支測試可直接排入，無需加註「前置完成後執行」。前次 artifact 修訂未執行實作測試或勾選任務；本次 apply 依下列驗證條件更新進度。

| Task group | 開始前閱讀 |
|---|---|
| §1 方向規則 | proposal「現況與目標」；design D1；R1 判定表與全部邊界情境 |
| §2 有效柱位 | proposal「不變事項」；design D2／Architecture Alignment；R1 shared／非法來源、V1 |
| §3 基本驗證及四入口 | proposal「主要流程」「Impact」；design D3／D4；V1～V3 |
| §4 自動預檢 | proposal「In Scope」；design D3；R2，`docs/SOLVER.md` §4.8；先讀現有預檢與 use case 測試 |
| §5 相容性 | proposal「不變事項」；design D4／風險；R3、V3 |
| §6 完成驗證 | proposal「Out of Scope」；design「驗證策略」；全部 R／V 及前五組完成證據 |

## 1. 建立單一純方向判定

- [x] 1.1 在 `domain/support_required_joints.py` 新增設定方向 helper 及每槽一筆的不可變 conflict facts，保留槽號及該槽全部存在目標（含重複及原項次）；驗證 R1 的槽內 OR：inside 至少一個 `t<=c`、outside 至少一個 `t>=c` 即通過，只有存在目標非空且全部反向才回錯誤；無存在目標／any／空槽不產生方向錯誤，三槽間 AND、各槽可由不同目標滿足、單 Jack 行為及柱位等號保持，Domain 不依賴 UI／Application／Algorithms（design D1）。
- [x] 1.2 在 `tests/test_support_required_joints.py` 加入 R1 判定表與 S5 21300／柱位7700、13600／5000 inside／target2 的單 Jack 回歸；明確測第2區 inside＋`[1,3]` 通過、第1區 inside＋`[2,2]` 僅一筆槽錯誤且 facts／訊息保留兩目標、outside 對稱、無存在目標 `[3]` 不報方向錯誤及只有兩區時 `[2,3]` 因第3區不計入而報槽錯誤；測不同槽由不同目標滿足及 shared 新規則，確認事實按槽穩定、不改輸入、同區精確側別／算術／禁區仍獨立檢查（design D1）。

## 2. 對齊普通與雙路的有效柱位

- [x] 2.1 重用 `application/support_result_contract.py` 的有效柱位投影，讓驗證 context 與 `solver_input_builder.py` 使用相同 rounding／shared merge／既有容差；只作必要 delegation，驗證原 builders／result contract 的有效柱位與原基線完全一致（design D2，R1 shared）。
- [x] 2.2 建立逐列安全 context，保留非法格式／範圍與 group 原錯誤，對缺 member／非法 partner 不猜測聯集；以測試涵蓋普通列獨立、合法空柱位、缺柱 shared lane、列反序、近鄰 round 及 <=1 mm merge 邊界，並證明不呼叫 builder／readiness 造成遞迴（design D2，V1）。

## 3. 接入共用基本資料驗證及四個入口

- [x] 3.1 在 `ProjectDataValidator` 將每槽 Domain conflict 轉為 `struts`／`RequiredJoints` 的一筆 error，補列號／槽號及該槽全部存在目標區域，保留重複並按列／槽排序；擴充 `test_project_validation_rules.py`，驗證第2區 inside＋`[1,3]` 通過、第1區 inside＋`[2,2]` 單一錯誤且訊息列出「第2、2區」、無存在目標不報方向錯誤、混合 `[2,3]` 排除不存在項目後仍失敗、未指定 Zoning 仍檢查及「一列非法、另一列衝突」，不把原求解準備提示升級（design D3，V1）。
- [x] 3.2 擴充 `test_main_project_validation.py`，驗證主畫面錯誤列標記、完整錯誤訊息、無成功訊息，及 V3 的只讀已套用值／連續檢查唯讀／修正後解除；保留原一般編輯取消、stale 與明確套用草稿契約（design D3／D4）。
- [x] 3.3 以四個 Main 入口及公開 `WalerInputBuilder`／`SupportInputBuilder`／`SingleSupportInputBuilder` 的測試驗證 V2：即使選到其他構件或分區，也因同一全案 S5 錯誤在 snapshot／worker／cache 前拒絕；使用 spies 確認未開始求解，不為測試重新實作 UI 流程（design D3）。

## 4. 防止直接支撐 use case 或 warm cache 繞過

- [x] 4.1 在 `algorithms/support.py` 的必要接點預檢先委派同一方向 helper，回傳獨立設定 conflict code／facts；驗證 R2 在建立算術集合及候選池前拒絕，原4780算術與柱／托梁禁區 code、合法設定結果保持不變（design D3）。
- [x] 4.2 在 `optimize_support_zone.py` 對方向 code 投影為設定驗證失敗／PREFLIGHT／未執行 Phase2；擴充 `test_optimize_support_zone.py` 或 RequiredJointOperationTests，以直接 request、warm cache 及 shared partner-only 衝突驗證不讀候選池、不生成、不提交 cache／result（design D3，R2）。
- [x] 4.3 在 `test_optimize_single_support.py` 驗證單支預檢與 execute 同樣拒絕目標完整單位方向錯誤，指出 partner own 槽位，保持原 ValueError 通道及 fixed-neighbor 自動 target gate 範圍；cache／state 深度相等，無候選池呼叫（design D3／D4，R2）。

## 5. 驗證人工、保存與搜尋相容性

- [x] 5.1 在 `test_support_required_joints.py`／`test_plan_editing.py` 驗證 R3：純 evaluator 的跨區不適用、同區完整端點／等號及原 score 保持，Project 人工 gate 對正式設定矛盾要求先修正；方向相符時人工離開自動 target 的既有確認保存能力維持（design D1／D4）。
- [x] 5.2 擴充 `test_project_service.py`／`test_project_persistence.py` 或 RequiredJointPersistenceTests，以格式合法的矛盾設定及原成果 round-trip 驗證可 Save／Open、不改 pieces／placement／verdict／source，之後基本驗證才失敗；不新增 schema／持久化 layout issue code（design D4，R3／V3）。
- [x] 5.3 跑既有空斷點、any、方向相符、shared 候選及 Solver deterministic regression；驗證原候選集合／排序／score、cache identity 與搜尋 policy 不變，方向通過但同區算術／端點非法仍由既有規則拒絕，不降低原斷言（design D1／風險，R1／R3）。

## 6. 文件、整體回歸與完成審查

- [x] 6.1 功能驗證後更新 `docs/DOMAIN.md` §4.7.1、`docs/SOLVER.md` §4.8、`docs/WORKFLOW.md`「主畫面驗證與求解準備」，區分設定一致性、同區實際布局與全案 gate；對照 proposal 確認未宣稱改動搜尋、人工工程規則或 schema，Architecture 原則維持（design D4／Migration Plan，R1～R3、V1～V3）。
- [x] 6.2 執行聚焦整合回歸：`.\.venv\Scripts\python.exe -m unittest tests.test_support_required_joints tests.test_project_validation_rules tests.test_project_solver_readiness tests.test_main_project_validation tests.test_solver_input_builder tests.test_optimize_support_zone tests.test_optimize_single_support tests.test_single_support_input tests.test_plan_editing tests.test_project_service tests.test_project_persistence tests.test_optimize_waler tests.test_optimize_waler_global -v`；全部通過，失敗需定位並保留原契約，不以刪測試或降低 assertion 通過（全部 R／V）。
- [x] 6.3 執行 `tests.test_application_domain_boundaries`、`tests.test_presentation_module_boundaries`，再執行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`；記錄結果與任何既存環境限制，確認 Domain／Algorithms 未反向依賴 Application／UI，原 Solver regression 通過（Architecture Alignment，全部 R／V）。
- [x] 6.4 執行 `openspec validate validate-support-jack-side-targets --strict` 及 OpenSpec implementation verification，逐條比對 R1～R3、V1～V3、tasks 與 proposal scope；只在實作及驗證完成後勾選任務，回報剩餘限制。本任務不自動同步主規格或 archive（全部 R／V）。

## Apply 驗證記錄（2026-10-20）

- 已完成使用者決定 B：槽內至少一個存在目標符合、槽間 AND；每槽一筆 conflict facts／訊息保留全部存在目標與重複。共用基本 gate、兩種支撐自動預檢及 shared 有效柱位皆使用相同規則／投影。
- 聚焦整合：`tmp/validate_support_jack_side_targets/focused-final.log`，271 tests、0 failures／0 errors／1 skipped（Tcl 初始化環境限制）。新方向、四入口、直接 use case／warm cache、人工與實際 Save／Open 的新增測試均執行通過。
- 架構邊界：`boundaries.log`，14 tests 全部通過。純布局 evaluator、`evaluate_single_support` 與 `validate_support_layout` 的 AST 與 apply 起始版本相同；既有空設定候選及 deterministic 基線回歸通過。
- 全套：`full.log`，2,475 tests、0 failures／1 error／57 skipped。**全套不是全綠**：唯一 error 為 `test_dxf_waler_contact_adjustment.WalerContactAdjustmentTests.test_manual_endpoint_conversion_outside_baseline_is_atomic`，在 `tests/test_dxf_waler_contact_adjustment.py:908` 的 `copy.deepcopy(workflow.snapshot)` 發生 `TypeError: cannot pickle 'mappingproxy' object`。
- 基線比對：`current-dxf-failure.log` 與 `preapply-dxf-failure.log` 各重跑該測試一次，均重現同一行、同一 TypeError。後者透過獨立程序 import hook 載入本次起始快照的 production modules，不交換或改寫 live source；此為既有 DXF 問題，未擴張本 change 修復。
- 跳過原因包含無法初始化 Tcl 及缺少既有 DXF fixture；詳細原因與路徑保留在 logs 及 `verification.json`。沒有新增產品 fallback 或降低測試斷言。
- OpenSpec implementation verification 對照 6 requirements／26 scenarios 及 design D1～D4；逐項實作與測試位置見 `tmp/validate_support_jack_side_targets/verification.json`。本 change 無未實作需求或新增回歸；驗證保留上述 repository baseline error 與環境限制，不宣稱全案通過。
- 已更新 Domain／Solver／Workflow 對應段落；本次未修改 `main.py`、主規格或 archive，未執行 Git state-changing operations，也未自動封存。
