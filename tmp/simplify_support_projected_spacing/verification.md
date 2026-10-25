# Implementation verification: simplify-support-projected-spacing

閱讀導航：現在必讀「結論／測試結果」；實作前閱讀本 change 的 proposal、design D1～D6 及三份 delta；需要追溯時讀本目錄的 `scenario_coverage.json`、`checks.jsonl` 與各 UTF-8 test log。

## 結論

Apply 已完成。Production／tests／文件及規格對照完成，沒有尚未解決的實作缺失或新增工程決策。完整回歸 2,110 項有 1 個舊 fixture 的 Jack 索引錯誤，已修正，最後重跑整個雙路模組與成果 audit 共 57 項通過；未再次跑整套，因此不宣稱最終工作樹有一次全量全綠紀錄。另有 3 項環境／缺 fixture skip。未執行 sync／archive。

| 面向 | 檢查內容 |
|---|---|
| Completeness | 25／25 tasks；28 個 ADDED／MODIFIED requirements、143 個 scenarios 已逐條閱讀並建立具體 symbol 對照；14 個 REMOVED requirements 均有替代契約 |
| Correctness | D1～D6 與程式／測試對照完成；局部基線、完整 physical pairs、認證判定、原子提交、歷史 v1 與新 v2 分派有證據 |
| Coherence | Domain 投影／numeric、Algorithms pair evaluator、Application workflow／provenance、Presentation 顯示、Infrastructure 匯出沿原 owner；未改 Project schema／assets／主規格／archive |

## 核心實作證據

- D1：`domain/support_common_regions.py::SupportLongitudinalFrame` 僅含 origin／direction／axes；`build_longitudinal_frame()` 不再計算 overlap。`SupportInputBuilder._build_adjacency_contract()` 保留 5°、同向、橫向 tie、shared 內 5 mm。Domain 原 `support_adjacency.py` byte hash 未變。
- D2：移除 `_build_common_geometry`、common_regions／target_mappings／mapped_target_regions；auto 的局部目標存在性仍在 `OptimizeSupportZone._solve()` 的 pre-cache 路徑，manual geometry builder 不套自動 target gate。Shared 的 merged piles、count／targets／全部 centers、own／partner RequiredJoints contexts 保留。
- D3：`algorithms/support.py::evaluate_support_unit_pair()` 對兩側 comparison_facts 完整巢狀配對；只用 `compare_projected_spacing()` 認證。`JackComparison` 記兩端獨立 local_region，無 common region。Boundary／global／fallback／manual／diagnostics 均共用 evaluator；不 bridge 零 Jack unit。
- D4：`support_projection_numeric.py` byte hash 未變；500 接受、499.9 失敗、1e-9 仍只為重算 trigger。UI 的 `global_analysis()` 讀取 saved certified verdict，不由 materialized float 重新判定。Numeric unresolved 保留舊 result／cache；RequiredJoints 無完整候選 adoption guard 保留。
- D5：`complete_common_result()` 寫 `projected-spacing-v1`／evidence_version=2，audit 完整後原子替換四個 reserved keys，其餘 nested raw extensions deepcopy。`_audit_saved_evidence()` 依 marker 分派：v1 保留 saved common regions 篩選；v2 核所有實際 Jack piece identities、全積 coverage、consecutive boundaries、terminal、minimum／所有並列 minimum IDs。錯 marker／版本或不完整證據只影響 typed saved status，不改 stored 工程值，不新增 load 拒絕。
- D6：`saved_neighbor_checks()` 為重開／no-op 顯示 saved ledger，不建 frame 或重跑 evaluator。`main.py`／SupportDialog 讀 typed source、local targets／完整 pairs；Excel／DXF adapters 沿既有 provenance DTO，其 production byte hash 未變。來源不增加 invalid warning，也不取代工程 legality。

精確行號與 test symbol 見 `scenario_coverage.json`：28 條 requirements 的 143 個情境共用整合回歸，並非宣稱有 143 個獨立 test methods。該對照有實際 AST symbol／line 檢查，不是只列模組或關鍵字。

## 退役與保留的測試契約

| 退役契約 | 新 assertions／保留邊界 |
|---|---|
| 正長共同 overlap | disjoint／endpoint-only／chain 可建 frame，spy 證明不呼叫 overlap predicate；invalid axis／5°／signed／tie 保留 |
| canonical planes／1 mm column matching／strict common targets | 自己的 piles／targets 不變；missing columns／舊 chain／局部跨 plane 可進搜尋；shared count／canonical local targets 不一致仍拒絕 |
| same-region skip／ordinal zip | 2／4／8／12／16 個 identities 完整全積，跨區 450 失敗；shared 4300／4400 對 4850 取 450，不平均 |
| no_common_actual_region 新結果 | 新結果只可能 no_neighbor 或 no_actual_jack_pairs；缺值與 legacy unassessed／歷史 v1 分開 |
| 用 v1 marker 寫新結果 | 新 v2 完整 evidence；真正舊 producer v1 fixtures 透明保留，無 no-op／Save 升級 |

8 組局部基線涵蓋普通／shared × count 1／2 × 空／非空 RequiredJoints，對完整 plans／pieces／centers／regions／scores／order／cache key 作等值比對。13 個關鍵 local generation／validation／scoring／cache 函式與修改前 AST 完全相同，見 `local_function_ast_audit.json`。

6 份 v1 fixtures 由修改前隔離 snapshot 的真正 producer 產生，含同區、不同區、shared 並列 minimum、single unit、zero Jack，另含工程合法案例；沒有以新 producer 製造再改標 v1。既有三份 baseline／legacy fixture byte hash 均未改。

## Y1A

`SupportShimRealFixtureRegressionTests.test_y1a_actual_group_solves_local_targets_and_all_physical_projected_pairs()` 對 15 支真實群組完整求解，S13／S14 仍各選局部第 2 區，方案合法且 Phase2 已執行。獨立 oracle 使用 Y1A 垂直軸的 world Y＋local center，直接核 14 個相鄰 physical pairs、minimum、全數 >=500，包含 S13／S14，不呼叫 production projection／pair evaluator。

另一個 test 保留原 declared-station local cache／global baseline，其分數不拿來證明新現場投影規則。

## 測試結果

所有命令使用 `.venv/Scripts/python.exe -m unittest`；`run_checks.py` 只負責 UTF-8 log 與 exit code 留存，完整參數見 `checks.jsonl`。各組有重複，不相加宣稱獨立測試數。

| Log | 結果 |
|---|---|
| group4.log | 163 tests OK；auto／manual／raw persistence／provenance |
| group5.log | 122 tests OK；UI／diagnostics／Excel／DXF |
| saved_views.log | 105 tests OK；重開／no-op saved pairs 與來源 |
| y1a_and_common.log | 29 tests OK；含兩個 Y1A 實際／保留基線回歸 |
| support_regression.log | 253 tests OK，1 skipped；Domain／builder／Phase2／RequiredJoints／local scoring／cache／architecture boundaries |
| audit_final.log | 85 tests OK；最終 v2 true-int／完整 coverage、六份 v1、raw／exports |
| double_support_solver.log | 12 tests OK；完整回歸發現舊 fixture Jack index 指向 Steel，修正為真正 Jack piece index，保留原 shared intersection assertions |
| full.log | 2,110 tests，1,043.077 s：2,106 pass／3 skipped／1 error。唯一 error 為上述舊 shared fixture，已修正；保留原始失敗 log |
| final_failure_recheck.log | 全量結束後，整個 tests.test_double_support 與新成果 audit 共 57 tests OK，62.788 s；無 fail／error／skip |

已定位並修正的早期 focused fail／error 全留在 `checks.jsonl`，不是略過或刪測試。全量 run 在最後 v2 audit 型別檢查與 shared fixture 修正前載入 modules；兩項最後修改分別以 audit_final／final_failure_recheck 重新驗證，沒有再次全量重跑。

三個原條件 skip：`DXFSaveasMinimalReproTests.test_compare_source_saveas_dimension_block_and_full_export` 缺 repository 既有 `source_配置標註.dxf` fixture；`MainWindowLayoutSmokeTests.test_supported_window_sizes_keep_workspace_and_retained_toolbars_visible` 與 `RequiredJointMainSettingsTests.test_three_columns_two_rows_atomic_apply_and_selection` 因此 Python 環境缺可用 init.tcl 無法開啟 Tk。沒有新增 skip 或為本 change 放寬 assertion。

## 範圍與已知限制

以開始前 777 份既有檔案 SHA256 為基準，25 份檔案有本次 scope 修改、無既有檔案消失，見 `changed_since_start.json`。8 個 production files；其餘為直接相關 tests／fixture 說明、README／4 份 docs 與本 change tasks／必要側別名稱修正。新增為一份 test module、兩份 producer fixtures 與本目錄驗證證據。

- Domain numeric、adjacency、support_result_contract、ProjectResultModel、persistence、Excel／DXF production adapters、assets／release、已同步主規格及 prior archives 沒有本次修改；既有 dirty work 保留。
- Delta RequiredJoints 的 BEFORE／AFTER 拼寫修正為既有正式 any／inside／outside，並明寫不新增輸入值；僅糾正名稱，不變更工程規則或增加決策。
- 不恢復原始 float 輸入本已遺失的幾何精度；沿用原 numeric-unresolved 邊界。
- 新全積規則可能改變 global winner／score，局部候選基線保持；歷史結果仍保留原來源，不自動重算。

## 最終評估

CRITICAL：無。WARNING：三個上述環境／fixture skip，以及修正後未再全量重跑的驗證限制；最後相關 57 項與 v2 audit 85 項均通過。SUGGESTION：無另加本 scope 以外待辦。`openspec validate simplify-support-projected-spacing --strict` 通過；範圍 hash／AST audit 通過。Apply 完成，無需新增使用者決策；尚未 sync 或 archive。
