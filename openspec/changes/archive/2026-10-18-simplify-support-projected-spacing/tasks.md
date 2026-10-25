# 支撐投影間距實作任務

## 閱讀導航

- **P0 現在必讀（2項）**：`proposal.md`快速摘要／不變事項、下方實作前閱讀。Checkbox 記錄本次 apply 的實作與驗證進度。
- **P1 實作前閱讀**：依下表讀所屬Decision／Requirement，先完成1再依序2～6；遇新工程衝突先回報，不自行修改規則。
- **P2 需要時再讀**：歷史v1細節只在4／5讀D5～D6；封存change不需重讀、也不可修改。

## 實作前閱讀

| Task group | 先讀文件與精確行為 |
|---|---|
| 1 基線 | proposal不變事項；design白箱對照／規格替代；三份delta的REMOVED與對應新增規則 |
| 2 幾何／local | design D1～D2；support-adjacency「群組幾何不得要求支撐縱向重疊」與方向；support-jack-configuration新local-only條款 |
| 3 配對 | design D3～D4；support-adjacency全pair／minimum／diagnostics／缺值；support-common-regions numeric及local分離 |
| 4 流程／保存 | design D4～D5；support-common-regions manual／RequiredJoints／來源／完整提交／raw／typed；正式editor／RequiredJoints／schema4契約 |
| 5 顯示／輸出 | design D6；support-jack-configuration全部Jack呈現；support-common-regions U1輸出；既有Excel／DXF主規格 |
| 6 整合 | proposal全部scope；design風險及migration；三份delta完整scenarios對照，及AGENTS的回歸／文件要求 |

## 1. 固定現行基線及相容性樣本

- [x] 1.1 在修改production前，以當下工作樹的RequiredJoints完成版捕捉ordinary／shared、count1／2及空／非空required inputs的local候選signatures／pieces／centers／regions／scores／retained order／count／cache key；連同Y1A現有local fixture核對。驗證交付可重現基線與producer來源，不改既有fixture內容來遷就新實作、不變更assets或其他dirty檔案。
- [x] 1.2 從現行真實common-regions-v1 producer捕捉含same／different saved common regions、shared、minimum ties、single unit及零Jack的保存payload測試fixture（先在隔離snapshot執行）；確認原v1 audit自洽及round-trip。保留`support_common_regions_legacy_projects.json`原4份歷史payload，不手工把舊版改標成新版本。
- [x] 1.3 建立本change scenario→測試對照，列出退役overlap／planes／strict targets／same-region skip的替代assertions，以及保留的5°／signed／tie／shared5mm／local separation／RequiredJoints／no-op。驗證沒有以刪測試、降低工程assertion或保留相反expected behavior冒充通過。

## 2. 投影frame與各支局部輸入

- [x] 2.1 在Domain `support_common_regions.py`分離`SupportLongitudinalFrame`建構與共同overlap計算，新live contract不帶overlap admission；保留既有完整群組方向／origin與axis expressions。以分離0～10000／12000～20000、endpoint-only、chain overlap及spy證明不呼叫overlap predicate，同時5°／零axis／signed／tie既有拒絕tests通過。
- [x] 2.2 保留`domain/support_adjacency.py`的unit代表點／排序／共享一unit語意；以ordinary長差>5mm可進、shared內部長差>5mm仍拒絕及row／lane重排案例驗證，不修改雙路辨識／DXF ingress。
- [x] 2.3 將`SupportJackComparisonFact`／`project_jack_fact`改為只依frame產生各member完整physical projection；不假造common_region=1。以A0+6000／B2000+4500得500、橫向6000但q相同得0、允許角度dot product、平移重排與shared不平均案例驗證。
- [x] 2.4 更新`SolverInputBuilder`的auto與`build_geometry_zone` contract，移除`_build_common_geometry`及common_regions／target_mappings／mapped_target_regions的live依賴；每支target存在性預檢只沿用`OptimizeSupportZone`自動求解pre-cache路徑，不無條件移入共用builder。驗證missing column／舊1mm chain／局部跨舊plane／ordinary targets不同可進local搜尋；無柱target2在自動cache使用前清楚拒絕，但不因此拒絕人工可解析布局的投影重算，shared基本資料驗證仍保持。
- [x] 2.5 保留shared local effective merged piles、count／canonical targets一致性、全部centers abs1e-9／rel0、own／partner RequiredJoints contexts；以第二Jack mismatch、兩lane來源／長差及三槽快照tests驗證，不建立共同boundary映射或coverage交集新gate。

## 3. 全physical pairs與全部演算法旁路

- [x] 3.1 更新`assemble_support_unit_candidates`／`_project_support_units`，取消mapped target後置filter並從本次frame建立所有facts，cache只重用local候選。驗證1.1基線候選完全相同，改世界起點但不改local key時facts確實重建、不再出COMMON_TARGET_CANDIDATE_MISMATCH。
- [x] 3.2 更新`evaluate_support_unit_pair`及`JackComparison`，全部physical Cartesian product、不分region／ordinal、不新增shared內部pair。以normal1×normal2=2、normal2×shared雙Jack=8、兩shared雙Jack=16、跨區450失敗及全部>=500通過的獨立pair identity oracle驗證。
- [x] 3.3 統一minimum／`global_spacing_status`／`global_solution_result_summary`聚合，缺值區分no_neighbor與no_actual_jack_pairs，不bridge空unit。驗證跨區最近450、shared4300／4400對4850取450、所有並列minimum、零／額外Jack及其他boundary仍有pair時的global minimum。
- [x] 3.4 將Phase2全部stages、`pair_penalty`、fallback、`_unit_pair_snapshots`及unit diagnostics接同一evaluator；移除新結果跨區skip及單一共同region欄位依賴。用`test_support_adjacency_phase2.py`、plural workflows及solver diagnostics整合驗證geometry boundaries／pair records／minimum／valid一致，region penalty固定0、不增加transition／權重。
- [x] 3.5 重用`SupportProjectionNumericPolicy`／`compare_projected_spacing`，所有新增pair保存同一次`ProjectedPredicateResult`。驗證500浮點尾差精密接受、499.9拒絕、平移重排、formatter不重判；注入unresolved證明所有stage包括fallback均abort而非skip／一般無解，無第二套epsilon。

## 4. 自動／人工提交與新舊來源

- [x] 4.1 更新`OptimizeSupportZone`的新frame preflight／assembly／finalization，移除strict common target與common projection mismatch流程；RequiredJoints預檢、cache updates staged adoption及缺候選guard不變。用local target／geometry／required／numeric各失敗點驗證原result／cache／dirty／path保留，Phase2內numeric失敗的phase2_executed事實正確。
- [x] 4.2 更新`SupportPlanEditing` changed全組重算／neighbor／analysis，完整actual投影pairs及工程invalid確認政策；no-op不建新frame／來源。驗證只移第二Jack、跨local target、finite outside own coverage、shared mismatch、numeric unresolved、confirm／cancel／stale（含own／partner RequiredJoints三槽）及原物件／metadata／時間／dirty保護。
- [x] 4.3 在`application/support_comparison.py`新增projected-spacing-v1語意及既有assessment key內evidence_version2 producer，完整評估才原子替換4 reserved keys。用auto、changed manual、可採用invalid／零pair以及部分結果／no-op負例驗證，不在Save／view補marker、不把舊snapshot蓋回。
- [x] 4.4 核對`GlobalSolution.search_diagnostics` clone、`SolverDiagnostics.from_dict()/to_dict()`唯讀邊界、ProjectResult serialization/hydration與persistence，保留raw absence／未知JSON nested extensions並deepcopy隔離；以三來源mixed Project的SaveAs／reopen／mutable alias／unknown marker／JSON-safe metadata tests驗證，不改schema或增加nested load validator。
- [x] 4.5 為`support_comparison_view`／saved evidence audit加入marker+evidence版本分派：v1保留原same-common-region audit，v2核全Cartesian coverage。以1.2真實v1 fixtures、獨立新v2 facts，以及錯版本／漏跨區pair／重複pair／非consecutive邊／zero-excess coverage／min tie缺漏負例驗證typed saved／current狀態分離；不改stored engineering bool或觸發重算。

## 5. UI／Excel／DXF

- [x] 5.1 更新Main analysis、SupportDialog資訊與summary文字：保留local targets／全部Jack facts，呈現全pair投影間距，不再對新結果顯示共同target mapping／跨區不適用。以新不同區pair、v1歷史、legacy、無neighbor、零Jack、不可評估trial案例驗證來源／saved值／current值不混淆，UI不另算geometry／numeric。
- [x] 5.2 由既有typed `ExportSupportProvenance`供Excel第13比較語意欄，保留三來源各自labels、`MaterialDetailRow`及`ExportLegality`分離。以mixed results／shared每lane、engineering-invalid及原12欄／筆數／材料總量／磁碟重讀失敗案例驗證，adapter不讀marker、不重算／寫Project。
- [x] 5.3 沿既有DXF source annotation／style／identity及兩種模式輸出新來源labels，保持`collect_visible_export_legality()`工程bool／warning契約。以mixed來源／shared逐member、合法歷史不新增invalid warning、Jack／dimension／warning counts不變，以及source內容／數量／style／anchor重讀失敗保留目的檔測試驗證。

## 6. 真實資料、回歸及文件收尾

- [x] 6.1 更新Y1A S13／S14及全15支group回歸：取代舊TARGET_COMMON_REGION_UNRESOLVED預期，證明先進各自local搜尋；以獨立現場projection全pair oracle檢查實際global結果／失敗原因。保留local baseline assertions，不把declared station舊global score當新規則正確性證明；交付可重現Y1A分析。
- [x] 6.2 執行最接近變更的Domain／builder／adjacency／Phase2／numeric／RequiredJoints／editor／provenance／persistence／exports tests，再跑Solver regression及architecture boundary tests，最後依README以`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`跑完整回歸。記錄命令、數量／skip、所有fail／error及修正後範圍；未完整重跑須如實說明，不能稱全綠。
- [x] 6.3 實作驗證後才更新README與`docs/DOMAIN.md`、`docs/SOLVER.md`、`docs/WORKFLOW.md`的已成立分區／投影／來源規則，`docs/ARCHITECTURE.md`只更新實際改變的owner／contract說明。核對文件不再把共同重疊／mapping／same-region skip寫成current hard constraints，歷史v1說明清楚保留、不改archive／assets／schema。
- [x] 6.4 對照全部delta scenarios、proposal scope及design決策完成OpenSpec implementation verification，再執行`openspec validate simplify-support-projected-spacing --strict`與diff scope review，交付尚未解決事項／已知限制／測試證據。確認新live paths無common mapping／same-region filter殘留，歷史v1 reader仍完整；不自行sync／archive或整理既有dirty work。
