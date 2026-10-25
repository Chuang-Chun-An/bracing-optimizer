# enforce-same-elevation-connections 實作驗證

目前狀態：41/41；A 已實作並完成 focused／完整回歸與規格對照。本 change 無新增測試失敗；已知前置基線問題另列，不宣稱全套全綠。未封存、未同步主規格。

## 完整性

- 單一 change、同一階段；41/41 tasks，9.2、9.4 已執行完整回歸與最終審查。
- 六份 delta 共 24 個有效 requirements、79 個 scenarios；REMOVED requirements 不列為待實作需求。逐項清冊見 `spec-coverage.json`。
- 未同步主規格、未封存，未調整 Algorithms 評分或搜尋政策。

## 正確性對照

| 規格範圍 | 實作入口 | 最接近的驗證 |
| --- | --- | --- |
| 整數 mm 精確相等；Column 例外 | `domain/member_elevation.py:same_member_elevation`、`dxf_import/elevation_context.py` | `test_project_member_elevations`、`test_dxf_elevation_context`、`test_dxf_elevation_relations` |
| 來源先保留、再按高程整合；組別隔離 | `dxf_import/importer.py:convert`、`recognition.py:_deduplicate_candidates` | `test_dxf_elevation_sources`、`test_dxf_waler_level_groups` |
| canonical 與 evidence 共用 owner；明確分離、無 cache 續作 | `member_elevations.py:MemberElevations`、`elevation_context.py:ElevationContext` | `test_dxf_elevation_sources`、`test_dxf_member_elevations` |
| changed-fingerprint 原始來源幾何備援；身分與工程資格分開 | `review_recovery.py:match_critical_members`、`recovery_source_geometry.py:source_geometry_error_mm` | `OriginalSourceMatchingTests`、Waler groups 無關圖層復原／高程未啟用測試；復原及分組 57 項通過 |
| 候選、terminal／接觸側證據；既有 pair 重驗 | `waler_contact_face.py`、`candidate_points.py`、`elevation_relations.py` | `test_dxf_elevation_relations`、`test_dxf_waler_contact_face_recognition` |
| 自動重配、人工指定失效不改選 | `review_workflow.py:_commit_elevations`、`source_exclusion.py:replay_manual_overrides`、`support_pairing.py:revalidate_explicit_double_support_targets` | 自動替代圍令、人工 Corner、paired target／第三競爭者及 pending replay 測試 |
| Beam／Joist、Corner、Double Support、Column／模板例外 | `candidate_points.py`、`joist_recognition.py`、`corner_brace_repair.py`、`domain/auxiliary_constraints.py` | `test_dxf_elevation_relations`、`test_dxf_bim_joist_recognition`、`test_auxiliary_connection_geometry` |
| 高程確認簽章、雙 slots、組歷史不影響 | `review_confirmation.py:review_confirmation_signature` | `test_dxf_member_elevations`、`test_dxf_review_confirmation` |
| fresh 0；舊缺值、collision、no-key、dormant／失配不補值 | `ProjectDataModel.initialize_new_member_elevation`、`MemberElevations.initialize_fresh_subjects` | `test_project_member_elevations`、`test_member_elevation_workflows`、來源／身分測試 |
| Main 固定 ID 關係；全案 gate；混合 Zoning／shared 同高程 | `application/elevation_validation.py`、`ProjectDataValidator.validate`、公開 Support／Waler builders | `test_project_elevation_connections`、`test_elevation_calculation_gates` |
| 人工初始化／重算／Confirm；cache／worker／單支採用 | `plan_editing.py`、四個 Solver Dialog 的啟動及 adoption guard、`single_support_input.py`／`single_support_adoption.py` | `test_elevation_calculation_gates`、單支／人工編輯及 Dialog operation tests |
| 舊輔助 scalar 直接計算；新來源隨 Main truth 重建 | `engineering_constraints.py`、`engineering_constraint_projection.py`、`dxf_import/constraint_sources.py` | `test_engineering_constraint_sources`、`test_engineering_constraint_projection`、`test_dxf_constraint_sources` |
| 同次 mapping／Append、station 0、多來源、Main／CAD 寫值與清零 | `ProjectService.stage_dxf_review_apply`、`ProjectDataModel.replace_row`、`main.py:_stage_cad_event` | 正式 ID collision、shared 反向 station／Corner、CAD 同值明確寫入、pair proof host、人工 no-op 測試 |
| 正式 rename／delete／row replacement；嚴格保存 | `sync_constraint_references`、`stage_member_deletion`、`ProjectSerializer.validate_elevations` | 來源欄位／鎖定目標刪除與同名重建、Save As／非法 metadata 不覆寫既有檔案測試 |
| 局部 effects、修改前確認；取消／stale／no-op；runtime barrier | `EngineeringInputEditing.plan`、`stage_result_changes`、`main.py:_commit_engineering_row` | `test_elevation_edit_transactions`、既有 engineering transaction／cache tests |
| 改高程造成 duplicate 保留 IDs；無關布局不刪 | `domain/member_duplicates.py`、`elevation_validation.py`、有效 facts 比較 | `test_project_elevation_connections`、`test_dxf_elevation_sources` |
| 歷史成果不升級；僅實際採用範圍建立證據 | `elevation_rule_evidence.py`、Main 結果採用、`single_support_adoption.py` | `test_elevation_rule_evidence`、`test_single_support_adoption` |
| UI／材料／預覽／圖片／Excel／DXF 共用狀態；verdict 不變 | `result_lifecycle.assessment_view`、`ProjectResultModel.collect_visible_export_legality`、各 exporter | evidence round-trip、Excel／DXF、Main presentation／preview tests |

## 一致性

Domain 提供精確高程條件與共用純幾何，Application 管理 Project 來源投影、gate、effects 與成果證據；DXF 維持來源辨識與 Review 狀態 owner。私有局部 facts 不走全案 gate；公開計算與人工重算不得先裁切原 Project。Main 高程共用前置修改交易，不使 DXF fingerprint／XY binding stale。

## 實際接續狀態與寫入入口（R1／R2 複核）

- R1：`2026-10-18-scope-engineering-result-invalidation`、`2026-10-18-add-single-support-reoptimization` 均已在 archive；共用交易入口是 `main.py:_commit_engineering_row → EngineeringInputEditing.prepare → stage_result_changes`。單支入口為 `main.py:_open_single_support_solver`，其 `SingleSupportInputBuilder.build` 第 87～88 行先驗原完整 Project，`stage_single_support_adoption` 再透過同一 builder 重驗後採用。
- R2 DXF：`DXFImportResult.to_project_rows_with_mapping → ProjectService.stage_dxf_review_apply`，同次 `project_constraint_sources` port 使用正式 ID mapping（service 第 349～355 行），Application 純投影 materialize BeamPositions／四個角撐長度。
- R2 Main：`main.py:_commit_strut_detail_field → _commit_engineering_row`；`ProjectDataModel.replace_row` 第 405～407 行以 `mark_constraint_fields_manual` 同步人工條件，等值 no-op 不造來源。
- R2 CAD：`main.py:_stage_cad_event` 第 8440～8447 行明確同步 BeamPositions，幾何／指定圍令變動時一併同步四長度清零，再 `rebuild_traced_constraints`；保留既有 ACK／失效政策。

## 已知驗證界線

- 前置完整回歸已有 `test_manual_endpoint_conversion_outside_baseline_is_atomic` 的 mappingproxy deepcopy error；本次須依實際完整日誌確認，不宣稱全綠，也不順便修改該基線問題。
- Y1A 真實 DXF 有 L1 鋼圍令與 RC 圍令等圖層，但沒有可採用的使用者雙層高程設定；圖層名稱／DXF Z 不作工程高程證明。見 `y1a-evidence.json`。合成上層 RC 圍令／斜撐、下層鋼圍令／支撐案例已通過。
- 首輪完整回歸：2,371 項，2,248 通過／22 skip／24 failure／77 error，1,217.006 秒；尚非全綠。已補齊舊 planar 測試的明確高程、完整幾何與材料定義，保留原結果斷言；後續 372 項回歸通過（1 skip），Y1A Solver 與 Zoning 共 17 項通過，Y29 中間柱續作及來源／關聯 27 項通過，來源排除 22 項與斜撐重驗 11 項通過。完整結果以 `verification.json` 及日誌為準。
- 架構邊界、來源限制、局部失效交易、單支重算、保存及輸出共 225 項整合測試通過（13 skip），129.634 秒；見 `boundary-integration-final.log`。
- 來源 owner 的後續修正：被淘汰的中間候選若無目前 subject／assignment，不能持續擁有合格來源；避免孤立 alias 阻止新來源設定及續作。新增一項直接回歸，相關來源／context／關聯／高程輸入 58 項通過，見 `source-owner-regression-final.log`。
- 角撐局部／完整候選檢查共用高程預覽 context，局部 duplicate 同樣按有效高程過濾；幾何預覽不建立 assignment 或採用關係。新增續作／不同平面 duplicate 的差分測試，相關 87 項通過，見 `corner-preview-parity-final-2.log`。Y29 實際排除／續作 2 項通過，見 `y29-source-replay-final.log`。
- Y05 三個完整來源排除／托梁／人工角撐實際案例全部通過，485.624 秒；fixture 明確提供各正式／合格來源及舊人工修補的使用者高程，原驗證斷言保留，見 `y05-source-replay-6.log`。
- 最新來源 owner 修正後再驗 HATCH 與 Y29 C25 續作，共 25 項通過，35.927 秒；見 `hatch-c25-final.log`。
- **任務完成**：9.2／9.4 已完成；沒有未決產品選擇或本 change 新增測試失敗。
- **已決策及驗證**：使用者於 2026-10-19 選 A；完整相同來源集合、角色／來源圖層／用途與逐段幾何證明可供復原配對，沿既有 tolerance／ambiguity／不重用候選；舊高程、確認及人工關係不因此啟用。新增 helper、來源位移／缺段／非法／移組／多解與實際無關圖層測試通過，未放寬容差。主規格未直接修改，以同一 change 增補 paused recovery delta。
- `openspec validate enforce-same-elevation-connections --strict` 已通過；完成後 CLI 已確認 41/41、`all_done`。保留已知基線問題，未執行 archive／主規格同步。

## 最後驗證結果

全套 2384 項：2361 通過、22 skip、0 failure、1 error，含 discovery 共 2612.499 秒。命令等價 README 的 `python -B -m unittest discover -s tests -v`，UTF-8 完整日誌及逐筆錯誤見 `full-regression-final.log`／`full-regression-final.json`。

| 維度 | 結果 |
| --- | --- |
| 完整性 | 41/41 tasks、24 requirements、79 scenarios |
| 正確性 | 規則與分組測試對照完成，來源配對不恢復工程效果 |
| 一致性 | 單一 change／同一階段，層次 ownership 與原交易契約維持，未調整 Solver 搜尋／評分 |

Critical：無本 change 未完成項目。Warning：前置 mappingproxy deepcopy 基線錯誤仍存在；另有 Y1A 實際雙高程資料未提供的驗證界線，維持誠實紀錄，不以合成案例冒充。
