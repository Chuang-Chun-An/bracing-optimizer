# 實作驗證紀錄（2026-11-05）

## 閱讀導航

| 優先序 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文「結論」「實際執行結果」 | 確認修補及測試狀態，區分首次失敗與修正後結果 |
| P0 現在必讀 2 | 本文「三個 scope 與交易邊界」 | 確認不會把 affected 直接當成刪除權限 |
| P0 現在必讀 3 | 本文「限制與範圍」 | 確認保留未知診斷、沒有改工程 gates 或保存格式 |
| P1 實作前閱讀 | [spec](specs/dxf-waler-engineering-line-repair/spec.md)、[design](design.md) D1～D4、[tasks](tasks.md) | 追查精確要求與驗收證據 |
| P2 需要時再讀 | 本文「Scenario 對照」、下列測試與 production 路徑 | 查個別案例；Solver、散線辨識與材料規格可先跳過 |

## 結論

| 維度 | 結果 |
| --- | --- |
| Completeness | 18／18 tasks 完成；1 個 MODIFIED requirement、28 個 scenarios 均有實作／測試證據 |
| Correctness | 自然 DXF 成功、完整 current-invalid、來源歸屬不明、incomplete rollback、合法 replay／Resume／restore 符合規格 |
| Coherence | 沿用 pure repair 與既有 Workflow staging／commit；無新保存模型、UI filtering 或全案刪訊息框架 |

目前沒有未解 CRITICAL、WARNING 或 Blocking。主規格尚未 sync，change 尚未 archive；本紀錄不是封存操作。

## 實際執行結果

以下命令均使用 `.\.venv\Scripts\python.exe -m unittest`：

| 執行範圍 | 結果 |
| --- | --- |
| 修補前 `tests.test_dxf_waler_engineering_line_repair.WalerEngineeringLineRepairTests.test_natural_dxf_finalization_errors_follow_current_connections` | 預期 FAIL：兩端正式連接及 geometry 已更新，但自然產生的 old finalization failure 仍存在 |
| 修補後 `tests.test_dxf_waler_engineering_line_repair` | 23 tests，OK |
| `tests.test_dxf_review_workflow.FinalizationDiagnosticWorkflowTests` | 5 tests，OK |
| 兩者合跑；包含最後加強的 S3 old message、partial outcome、invalid replay／ambiguous provenance assertions | 28 tests，OK；最後執行亦通過 |
| 任務 4.1 的六個模組，加 `tests.test_dxf_module_boundaries` 的首次合跑 | 325 tests；324 通過，唯一失敗為兩處新增測試的 package-root import，六個正式回歸模組 312 tests 均通過 |
| 修正兩處 import 為 `import dxf_import.waler_engineering_line_repair as repair` 後，完整重跑 `tests.test_dxf_module_boundaries` | 13 tests，OK；未刪除測試或降低 assertion |
| `openspec validate fix-waler-formalization-stale-member-diagnostics --strict` | PASS |
| `git diff --check -- dxf_import/waler_engineering_line_repair.py tests/test_dxf_waler_engineering_line_repair.py tests/test_dxf_review_workflow.py` | PASS；沒有 whitespace error |

首次較大範圍命令：

```powershell
.\.venv\Scripts\python.exe -m unittest tests.test_dxf_waler_engineering_line_repair tests.test_dxf_review_workflow tests.test_dxf_waler_contact_face_recognition tests.test_dxf_source_exclusion tests.test_dxf_waler_contact_adjustment tests.test_dxf_member_elevations tests.test_dxf_module_boundaries -q
```

首次 import 邊界失敗已修正並用原邊界 suite 驗證，不將首次整條命令描述成零失敗。修正後只重跑受影響的 import 邊界與聚焦 suite，沒有為同一結果反覆重跑大型 fixtures。既有 DXF fixture 複製期間的 ezdxf FIELD notices 不屬 assertion failure；本次沒有新增 skip 或未解測試失敗。

## 三個 scope 與交易邊界

實作集中在 [waler_engineering_line_repair.py](../../../dxf_import/waler_engineering_line_repair.py)：

- **AffectedMemberSet**：沿用 `_old_strut_mentions_target()`、`_topology_mentions_target()` 等現有判定，`affected_set` 只列工作範圍。
- **ReevaluatedMemberSet**：`_assess_current_member()` 完整消費目前 topology、formal contact state、有限交點、高程及長度／connection facts；Brace 使用完整 verdict。只有完整 `_CurrentMemberAssessment` 才加入 `reevaluated`，且全部 affected members 完成前不能進入診斷 projection。完整 invalid 的 outcome 合法存在於此集合。
- **ReplaceableDiagnosticSet**：`_replaceable_member_diagnostics()` 先以 role＋normalized complete source identity 找唯一 owner，再檢查 owner ∈ reevaluated、已知 finalization producer family、完整且已知的來源 context。`member_ids` 只作輔助一致性檢查，code 只分類 family；message 位置僅在 ownership 證明後標記同一筆 occurrence，不是刪除授權。
- **Current projection**：完整 assessments 產生 current diagnostics，只有可取代的 old finalization occurrences 不 carry forward。Waler 四碼 disposition 及其他既有 producer 契約保持原樣。
- **Valid／invalid／incomplete**：valid 的對應 failure set 為空；complete-invalid 改用 current reason 並維持 blocker；incomplete、矛盾 outcome 或缺 mandatory verdict 使 pure operation 失敗，Workflow 沒有採用 staged state。Provenance 不唯一則保留 old message，不假造 engineering integrity failure。
- **同一交易**：既有 `plan_waler_engineering_line_repair()`／commit 與合法 replay 都呼叫同一 pure operation；Workflow／validation／Dialog 未新增清碼旁路。

自然 fixture 仍為 design D4 的三個封閉矩形與兩支 LINE。主要 regression 不 inject message：由 importer 產生兩筆可唯一歸屬的 Strut failure，修補前證明連接 facts 更新但錯誤 carry forward，修補後同線正式化成功且 messages／ProblemRecords／ReviewItems／`can_import` 一致。BIM／Brace 的受控前置錯誤也由既有 `_apply_terminal_resolutions()`／Brace verdict producer 產生。

## Scenario 對照

測試縮寫：

- **R**：[test_dxf_waler_engineering_line_repair.py](../../../tests/test_dxf_waler_engineering_line_repair.py)，`WalerEngineeringLineRepairTests`。
- **W**：[test_dxf_review_workflow.py](../../../tests/test_dxf_review_workflow.py)，`FinalizationDiagnosticWorkflowTests`；既有 Workflow cases 另外標明。
- **A**：[test_dxf_waler_contact_adjustment.py](../../../tests/test_dxf_waler_contact_adjustment.py)，`WalerContactAdjustmentTests`。
- **S**：[test_dxf_source_exclusion.py](../../../tests/test_dxf_source_exclusion.py)，既有人工 replay／保存／失配 cases。

| # | Spec scenario | 主要證據 |
| --- | --- | --- |
| 1 | 相關構件依人工正式線重建 | R `test_manual_formalization_rebuilds_affected_topology_and_preserves_unrelated` |
| 2 | Structured terminal topology不得沿用舊provisional facts | 同上；自然 fixture 的正式 geometry／topology assertions |
| 3 | 診斷與 Review projection 使用重建結果 | W `test_point_cad_and_readoption_commit_the_same_current_diagnostics`；目前 ProblemRecords／ReviewItems equality |
| 4 | 候選點與 CAD 正式化使用相同重建契約 | R `test_candidate_and_cad_lines_share_formalization_semantics`；W 同上 |
| 5 | 構件同側時取得支撐側 | A `test_manual_contact_line_rebuilds_same_side_or_unknown_support_normal` |
| 6 | 兩側衝突時支撐側 unknown但正式化成立 | 自然 fixture；A `test_unknown_manual_support_side_blocks_adjustment_without_mutation` |
| 7 | 無構件證據時支撐側 unknown但正式化成立 | A `test_manual_contact_line_rebuilds_same_side_or_unknown_support_normal`；既有空構件 repair cases |
| 8 | 人工正式化後調整背填並剛體平移 Brace | A `test_manual_formalization_rebuilds_brace_baseline_and_keeps_rigid_translation` |
| 9 | 重建產生新的連接問題 | R `test_complete_invalid_replaces_old_reason_and_keeps_manual_waler` |
| 10 | 合法Review blocker可隨人工正式線提交 | W `test_complete_invalid_and_ambiguous_old_provenance_commit_atomically` |
| 11 | Manual replay 亦不得恢復舊診斷 | W `test_replay_resume_and_exact_source_restore_use_current_assessment` |
| 12 | Fresh automatic recognition後人工結果仍具最高權限 | S `test_saved_manual_repair_overrides_fresh_topology_recovery_with_review_hint`；既有 capture/replay cases |
| 13 | Automatic outcome不得以support side unknown撤銷人工線 | 自然 fixture 的 authority／normal／adjustment assertions；A unknown-side case |
| 14 | 提交過程失敗 | W `test_stale_commit_and_projection_failure_leave_complete_old_state`；既有 revision／fingerprint guard cases |
| 15 | 支撐連接恢復後舊正式連接錯誤消失 | R `test_natural_dxf_finalization_errors_follow_current_connections` |
| 16 | BIM 支撐正式連接恢復後取代舊失敗 | R `test_producer_strut_bim_and_brace_failures_are_replaced`，actual BIM producer branch |
| 17 | 斜撐正式連接恢復後取代舊失敗 | R 同上，actual Brace verdict／producer branch |
| 18 | 目前仍有連接問題時繼續阻擋 | R complete-invalid／elevation-incompatible／finite-line-outside-member cases |
| 19 | 無關或無法唯一歸屬的失敗不得被清除 | R `test_nonreplaceable_finalization_messages_preserve_every_field`、`test_full_normalized_source_and_known_context_required` |
| 20 | 點位與 CAD 及再次採用具有相同診斷結果 | W `test_point_cad_and_readoption_commit_the_same_current_diagnostics` |
| 21 | 續作及同來源還原不得帶回舊正式連接失敗 | W replay/resume/restore case；W complete-invalid／ambiguous provenance 的 replay assertions；S invalid-saved／legacy-authority cases |
| 22 | 診斷重建失敗不得留下半套狀態 | W `test_incomplete_third_member_rolls_back_every_committed_field` |
| 23 | Affected 但未完成重驗不得清舊診斷 | 同上：S1／S2 完整，S3 None／exception／wrong key／missing diagnostics，明確保留 S3 old failure |
| 24 | 完整重驗但目前仍非法會更新理由 | R complete-invalid case；W invalid commit／replay case |
| 25 | 完整成功才真正沒有 current blocker | 自然 fixture；R producer-success cases |
| 26 | Diagnostic provenance 不唯一時不猜測刪除 | R nonreplaceable case；W ambiguous-provenance commit／replay case |
| 27 | 同碼但 producer／role 不同不得取代 | R nonreplaceable case 的 Waler/global／unknown-context／unknown-family／other-member cases |
| 28 | Two IDs are not complete assessment | R complete-invalid 的 other-end provisional 與 short-length cases 均明確保有兩個 ID 但仍 blocking；W incomplete-outcome case |

## 範圍審閱與長期文件

本次 production 修改只有 `dxf_import/waler_engineering_line_repair.py`，另新增上述兩個既有 test modules 的測試與此 change 的任務／驗證紀錄。保留工作樹原有的散線等修改，未更動其實作或其他 active changes。

`docs/WORKFLOW.md` 已規定同次 current rebuild、保留真正 blocker、integrity failure 原子拒絕與人工 authority 優先；本次只是補足既有契約的實作與驗收，不需要更新長期文件。Architecture／Domain／Solver 規則、工程數值門檻、member identity model、Project／Review schema、原始 DXF、一般選點、Waler 四碼 disposition 均未修改，沒有新增 handled flag／diagnostic persistence。

## 限制與範圍

- Legacy 訊息若無法唯一證明完整來源 owner 或 known producer context，仍會原樣保留，可能繼續阻擋匯入；這是本案規格要求，不以猜配方式清除。
- 驗證包含 headless importer、Workflow、Review 投影、保存恢復與相關 fixtures；未執行桌面 GUI 人工點擊驗收。
- 僅執行相關回歸與邊界 suites，沒有宣稱全 repository test discovery 通過。沒有未解工程或規格矛盾。
