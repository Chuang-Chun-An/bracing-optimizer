## 閱讀導航

- **P0 現在必讀**：結論、五檔結果及環境限制；本change未啟用正式canonical recognition。
- **P1 Review前閱讀**：implementation-verification、spec R8/R9與tasks 6–7；核心細節按B/C/D讀design。
- **P2 需要時再讀**：新boundary acceptance evidence及先前逐pair／149-root proof／原失敗logs。

## 結論

Change 2的B–D核心與剩餘正式非干擾驗收完成，26／26 tasks；停止等待review，沒有archive或建立／Apply Change 3。Canonical core只供isolated驗證，正式Importer／Workflow維持legacy，六個新入口在五檔正式recognize期間runtime calls均0。

本輪production變更0。只修改`tests/test_dxf_module_boundaries.py`的source分類／遍歷，新增`tests/test_dxf_boundary_source_scope.py`的9個filesystem controls，並更新本change進度reports。沒有改canonical core、ownership、memo/LRU、expected、golden、DXF、scope producer、人工權限、identity、schema或serializer。

## Boundary契約與解除

原test對整個repository rglob，誤把immutable tmp evidence當internal deliverable source。三份offending probes均untracked、無正式call graph／CLI／tests引用；Git另追蹤1,840份tmp baseline/probe Python，但追蹤與否不是source語意。正式tests對tmp的引用為暫存DXF/JSON output，不載入Python source；README／PyInstaller亦不交付tmp。

新test僅排除repository頂層既有artifact角色；不排除managed source內同名子目錄，仍掃描new/untracked source與其他非artifact Python。Source-entry symlinks/junctions跟隨、僅剪ancestor cycles，managed alias不能繼承target的tmp豁免。原`self.assertEqual([], offenders)`及唯一public API publisher例外不改；沒有檔名／日期／CornerBrace root／hash／import文字allowlist或mock traversal。

同一現況tree用原算法可見2,599份Python，新算法592份；移除的2,007份全部位於頂層tmp。474個正式production/tests/tools/root Python全部仍被掃描，其他118份non-artifact Python亦保留；old-retained source loss=[]。原nested .venv/build/dist等名稱不再能使managed source漏掃。

22個boundary tests全部通過、0 skip。三probe與883份歷史proof/census evidence hash全部不變；原boundary failure log保留，新gate後才從原fail-fast位置繼續，沒有重跑149-root physical proof。

## B／C／D核心證據維持

- B：原binary64 exact closed union、immutable root-local bundle及完整atomic trace；任何gap／near-collinear不近似合併，原signed zero／方向／Block path與來源順序保留。
- C：149 roots、1,411 tracks、10,071 pairs、1,702 selected-only frames、442 retained＋72新增hypotheses逐筆證據維持。390 root_track_directions prior校正保持原hash，其他oracle欄位不改；10筆root selection輸入差異未改body集合或selection結果。
- D：先前149／149完整physical proofs與全inverse audit通過；11,533原segments、6,430 pieces、966,635 source-ID references可逆。15A5為helper namespace mismatch A，96 embedded body references亦由實際selected geometry解析；沒有C/D未展開差異。
- 178D／18AF／19D4維持31／15／25 competing bodies、ownership unproved／ambiguous及0 selected語意。核心不產生正式brace／relationship或messages。
- 實際Change 1 scope proof仍67 proved／82 fallback；本輪Y05第三層fresh正式recognize重新取得同數字。歷史149 oracle不能授權remaining fallback roots。

## 五份正式DXF完整before／after

| DXF | roots | CornerBrace | body evidence | relationships | diagnostics | full payload |
|---|---:|---:|---:|---:|---:|---|
| Y29_test | 82 | 52 | 80 | 108 | 187 | exact |
| Y29_1 | 42 | 2 | 130 | 2 | 227 | exact |
| Y1A | 26 | 52 | 52 | 52 | 19 | exact |
| Y05_1 | 97 | 65 | 74 | 74 | 119 | exact |
| Y05_3 | 149 | 60 | 277 | 60 | 454 | exact |

比對不只總數或hash：runner實際比較完整content-addressed payload相等，包括所有typed binary64、source catalogue／geometry、每root candidates/ownership、provenance、ambiguity／unresolved、messages全文/owner/handles/order、derived Review state、elevation、confirmation、Review/debug serializer及deterministic ordering。Before為exact pre-Apply source snapshot建立的reference，本輪僅byte-exact複製，沒有覆寫golden。

六個runtime spies皆以被呼叫就raise的guard包住五檔正式recognize：bundle、geometry、body measurement、finite ownership與兩個group core入口均0。Resume／manual／exclusion／elevation則另以既有regression與未改變的正式call graph驗證。

## Tests與環境限制

- 本輪boundary：22 tests，0 failures/errors/skips。
- 原fail-fast位置後剩餘regression：474 tests，0 failures/errors，6筆Tk環境skip記錄（含1個class setup）。
- 沿用未改hash證據：前輪66 focused全通過、原regression在boundary之前的corner/end-plate/junction-reuse/scope案例通過、149 complete physical proof及full inverse audit通過。已被本輪boundary取代的舊failure仍原樣保存，不能把重複runs相加當unique cases。
- OCS/WCS、Repair、source exclusion/restore、pending replay、elevation、confirmation、Workflow/Resume/recovery、ReviewItems/settings及Project/Review serializer suites均依原assertions執行。

以下6筆實際skip皆因Python312找不到`init.tcl`，未更改decorator或assertion；沒有把它們宣稱執行通過。完整reason在remaining-regression.json：

- `test_known_template_initialization_and_conversion_ignore_unlisted_layers (tests.test_dxf_review_workflow.DxfLayerPreselectionWorkflowTests.test_known_template_initialization_and_conversion_ignore_unlisted_layers)`
- `test_manual_choices_roundtrip_pause_json_disk_and_cached_resume (tests.test_dxf_review_workflow.DxfLayerPreselectionWorkflowTests.test_manual_choices_roundtrip_pause_json_disk_and_cached_resume)`
- `test_manual_choices_survive_actual_refresh_and_re_recognition (tests.test_dxf_review_workflow.DxfLayerPreselectionWorkflowTests.test_manual_choices_survive_actual_refresh_and_re_recognition)`
- `test_real_initialization_uses_partial_saved_legacy_and_restore_gate (tests.test_dxf_review_workflow.DxfLayerPreselectionWorkflowTests.test_real_initialization_uses_partial_saved_legacy_and_restore_gate)`
- `setUpClass (tests.test_dxf_elevation_review_refresh.ElevationReviewRefreshGuiTests)`
- `test_legacy_split_member_edit_refreshes_members_and_their_issue_tables (tests.test_dxf_elevation_review_refresh.ElevationSourceReviewRefreshGuiTests.test_legacy_split_member_edit_refreshes_members_and_their_issue_tables)`

GUI實機補驗仍是已揭露環境限制；本change沒有UI/Workflow implementation修改，相關headless state／serializer與五檔正式資料比對通過，不構成新的產品correctness blocking。

## Scope／strict／交付

最終diff僅兩份boundary tests及當前change的tasks／implementation reports；production、formal source import結構、models、scope producer、manual/pending/excluded/elevation/confirmation、serialization、全部原expected與三份歷史probe不改。正式canonical calls=0，無global/cache／feature flag／public API／schema／Change 3。

Strict validation通過；implementation verification見相鄰report與新JSON，9 requirements／31 scenarios均有逐項evidence mapping，6筆Tk限制明列。沒有新的產品政策或migration待決問題；完成後停止等待review，不archive。

## Evidence／重現與回復

本輪完整輸出：`tmp/corner_brace_boundary_acceptance_20261119/`，包含contract-review、Git及reference查詢、source inventory／coverage gate、before manifest、22-test completion、474-test完整log、五檔after summaries及before input hashes、actual scope、六個runtime guards、final scope／strict／implementation verification。

先前核心證據：`tmp/corner_brace_canonical_core_apply_20261119/`（B）、`tmp/corner_brace_canonical_core_resume_20261119/`（C及首次D stop）、`tmp/corner_brace_stage_D_proof_namespace_review_20261119/`（完整D及原boundary stop）。原ranking census與所有failure logs保持原處；上一版reports也複製為本輪before檔。

正式輸出沒有新state，無需migration。未接線core的回復仍依原D→C→B順序撤私有入口；本輪test-only traversal修正可獨立回復，不影響production。回復不覆寫其他既有dirty變動或原evidence。
