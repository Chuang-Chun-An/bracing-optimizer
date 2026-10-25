# 實作驗證：fix-waler-forbidden-point-consistency

## 閱讀導航

- **P0 現在必讀**：「驗證摘要」「限制與評估」：完成範圍與未執行的GUI證據。
- **P1 實作前／Review前閱讀**：「Requirement 與 Scenario 對照」「設計一致性」：核對程式與測試位置；本文件為驗證紀錄，不新增實作要求。
- **P2 需要時再讀**：「執行證據」及相應log；可先跳過完整歷史變更與其他change。

## 驗證摘要

日期：2026-10-23（Asia/Taipei）。依使用者明確指定的 apply 指令完成此 change；B1 的授權依據記於 tasks.md，未重複詢問，未修改300mm工程門檻。

| 維度 | 狀態 |
| --- | --- |
| Completeness | 15／15 tasks；4份delta、6個requirements、21個scenarios均有實作／測試證據 |
| Correctness | 專項17個tests通過；最終22個modules執行367項，361通過、6略過、0 failure／error |
| Coherence | D1～D6遵循既有分層、交易、cache失效與歷史成果保存政策 |
| Solver相容性 | 修改前快照與現行版本，以seed42／43、Single／Global保留模式比較4組，候選結果與分數歷程完全相等 |
| OpenSpec | `openspec validate fix-waler-forbidden-point-consistency --strict` 通過 |

## Requirement 與 Scenario 對照

測試主檔為 [test_waler_forbidden_points.py](../../../tests/test_waler_forbidden_points.py)；以下測試名皆在該檔，除另行註明。scope涵蓋四處修復與共用persistence驗證，沒有啟動其他change。

| Requirement／Scenario | 實作與驗收證據 |
| --- | --- |
| 禁接點數值不得遺失精度：整數加減浮點、真正小數 | `solver_input_builder.py:validate_waler_forbidden_points`／public builder；`test_public_builder_preserves_float_values_and_project`、`test_automatic_validate_recalculate_share_exact_boundary_and_facts` |
| 同requirement：非法值拒絕、原狀態保留 | `OptimizeWaler._build_config`、Editor、`global_provenance`／`validate_lifecycles`共用helper；`test_invalid_point_is_rejected_before_search_without_input_effects`、`test_invalid_manual_points_never_change_committed_context`、`test_invalid_producer_adoption_preserves_all_committed_state`、`test_failed_real_open_keeps_current_project_result_cache_path_and_dirty` |
| 同requirement：有限線段外位置 | 無新增clamp／範圍拒絕；`test_finite_values_preserve_order_multiplicity_precision_and_range`亦覆蓋大整數、型別、順序、重複數值保留 |
| 不同禁接點不得誤用快取：差異與等值表示 | `optimize_waler.py:build_cache_key`保留原數值；`test_keys_preserve_fractional_difference_and_isolate_old_namespace`、`test_real_dialog_memory_lookup_only_prompts_for_same_numeric_context`使用真Dialog memory查找 |
| 同requirement：舊鍵／失效操作 | CACHE_SCHEMA更新為`waler_forbidden_point_precision_v3`；上述鍵測試加既有`test_solver_dialog_operation_gate`的stale completion／採用後寫memory測試，未修改guard |
| 自動與人工共用評估：合法／不合法plan | `plan_editing.py:recalculate/validate`傳原值；`test_automatic_validate_recalculate_share_exact_boundary_and_facts`比較整個core result；既有characterization測試與`test_integer_and_integral_float_plans_keep_exact_core_results`驗證allocation／metrics／score精確相等 |
| 同requirement：B1與等號兩側 | joint6000對5699.6／5700／5700.0／5700.4／6299.6／6300／6300.4依序T／T／T／F／F／T／T；`wales._waler_issue`只保留forbidden_point原值，不改core branch |
| 同requirement：歷史成果只在重算時改判 | `test_serializer_keeps_integer_legacy_missing_source_and_saved_verdict`阻擋任何Evaluator／Solver呼叫、保留人工saved verdict；人工重算矩陣驗證原值；既有`test_plan_editing`覆蓋no-op、取消與invalid policy |
| 全域來源採用：正式builder的`.0`、真正小數 | `global_provenance`複製驗證後原值，staging維持原子；`test_builder_global_selection_adoption_save_reopen_preserve_sources`用真builder、evaluator、全域Exact DP、Main採用及實際temp Project保存重開；只stub local search輸出 |
| 同requirement：非法來源拒絕且識別欄位 | `test_invalid_producer_adoption_preserves_all_committed_state`逐一測bool／字串／null／NaN／Inf；error標示W1與forbidden_points[index]，state全保留。副本不一致由來源驗證負例及既有lifecycle tests涵蓋 |
| 全域來源往返：浮點來源 | 上述真save／open測試保留全部provenance、數值／型別／順序／selection_id與結果metadata；`test_rename_transfers_all_source_copies_without_changing_numeric_facts`補純rename全部副本 |
| 同requirement：舊整數／缺省來源 | `test_serializer_keeps_integer_legacy_missing_source_and_saved_verdict`覆蓋整數、非整數與缺省來源，JSON往返不補造、不重算 |
| 同requirement：非法值／其他型別矛盾 | `test_serializer_rejects_bad_values_and_does_not_relax_other_fields`覆蓋禁接點非法值、total_length／purchasable_lengths、schema／source version、JackCount浮點及副本不一致；真失敗Open保留Project／result／cache／path／dirty |
| 編輯基準：小數改變、等值表示 | `plan_editing.py:semantic_baseline`無round；`test_baseline_distinguishes_fractional_change_and_ignores_equal_representation` |
| 同requirement：確認拒絕舊draft、no-op與無關metadata | `test_main_confirmation_boundary_rejects_old_draft_and_preserves_new_state`跑真Main staging邊界；`test_main_noop_ignores_unrelated_metadata_and_invalid_baseline_never_matches`及既有Editor tests；保留現有模態／交易guard |

## 設計一致性

- D1：小型Application helper只驗證有限int／float，不round／clip／排序／去重；builder原sorted／set保留，演算法不反向依賴Application。
- D2：人工validate／recalculate與自動傳入同一數值，core距離公式、allocation、score及搜尋政策未改。
- 實作前查讀發現`_waler_issue`也會int轉換scalar；已在design D2補充原因，僅保留forbidden_point facts原值，符合原delta要求，不擴張工程規則。
- D3／D4：只修基準及禁接點key精度，保留其他context、順序／排序語意、policy token與清快取政策；舊cache namespace無fallback。
- D5：schema4／provenance v1 shape與缺省規則不變；來源validator仍驗證其他欄位與全部副本。
- D6：正式tests不依賴tmp或使用者專案；比較／快取測試不移除guard、不宣稱已重現正常UI的過時覆寫或錯誤命中。
- `docs/SOLVER.md`與`docs/WORKFLOW.md`已更新成立的數值／cache／Editor／保存行為。無Architecture／Domain rule改動，無不相關重構或Git state-changing operation。

## 執行證據

- [最終測試摘要](../../../tmp/fix_waler_forbidden_point_consistency/final-regression.json)：22個modules、367 tests、361 pass、6 skip、0 failure／error。
- [最終測試log](../../../tmp/fix_waler_forbidden_point_consistency/final-regression.log)：包含既有故障注入測試預期輸出的exception logs，結尾為成功。
- [固定seed精確比對](../../../tmp/fix_waler_forbidden_point_consistency/seeded-regression.json)：對照本次修改前快照；測試用小型GA預算，不改production tuning。
- [本次差異](../../../tmp/fix_waler_forbidden_point_consistency/implementation.diff)：只比較本次實作前快照與目前受影響source／docs，避免把工作區既有未提交修改歸入本change。另新增專項tests並更新既有cache namespace assertion。

## 限制與評估

**CRITICAL：0。** 未發現缺少的實作、未完成task或未涵蓋的delta scenario。

**WARNING：1（環境驗證限制）。** `test_engineering_edit_gui`的6項實際Tk測試因無法載入`init.tcl`略過；即使該檔案存在，當前測試runtime仍無法初始化Tk。建議在可啟動實際Tk的Windows環境執行 `python -m unittest tests.test_engineering_edit_gui -v`，不可將目前交易邊界單元測試冒充實際GUI驗收。

**SUGGESTION：0。** 不因本修復加入額外架構或功能。

初次apply未執行完整Y1A全案GA；使用者後續要求的實際重跑已完成，見下方補充。尚未重新建置exe或執行實際GUI驗收，未修改使用者歷史Project。本change可供review／後續封存，GUI略過限制須隨紀錄保留；本次不自動sync主spec、archive、commit或部署。

## 補充：Y1A 原始 DXF 完整重跑

2026-10-23，依使用者明確要求「用DXF重跑」，以repository的`Y1A擋土支撐簡化版.dxf`、原預設圖層辨識、全新DXF預設高程、`data/inventory.json`與20／50／30比例執行實際production搜尋，沒有mock Solver、減少預算、共用單支搜尋或修改seed。原有非阻擋warnings與未人工確認狀態保留，沒有手動改工程幾何或為了通過而放寬gate。

- 輸入：4支H350x350圍令，長度22200／95600／95600／22200mm；15支支撐、16支斜撐。W2／W3各含26個浮點禁接點。
- 搜尋：690個單支候選、514個材料signature代表，Exact DP完成；全域選中rank為1／8／8／8，全部合法。
- 成果：短／中／長為7／17／10支，比例20.59%／50.00%／29.41%，Out為0。逐支人工validate、真staging、完整來源驗證與實際保存重開皆通過，結果與輸入數值一致。
- 重現修復：對同一份實際成果，修改前快照validator仍拋出`waler_facts 長度／禁接點型別錯誤`；修復後validator通過。原始DXF SHA-256保持不變。
- 腳本初期曾有保存介面與方法名疏漏，已修正並以完整搜尋重跑；最終成功執行約466秒，不將失敗腳本當成產品缺陷或未跑完的驗證。
- [可從主程式專案清單開啟的重跑專案](../../../project_cases/Y1A圍令重跑驗證_20261023/project.json)（新資料夾，未覆寫既有專案）。
- [實際結果報告](../../../tmp/rerun_y1a_waler_20261023/result_report.json)、[輸入與設定](../../../tmp/rerun_y1a_waler_20261023/input_report.json)、[搜尋log](../../../tmp/rerun_y1a_waler_20261023/solver.log)；同資料夾保留真實local／global候選快照。
