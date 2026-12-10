# Y29 W3 lifecycle 首失敗點的靜態核對

## 閱讀導航

- **P0 現在必讀**：「實測更正與最終分類」；以下靜態分析保留為調查歷程，其初步數量已被實測取代。
- **P1 實作驗證前閱讀**：`tests/corner_brace_diagnostic_comparison.py`、`tests/test_dxf_source_exclusion.py` 的 W3 lifecycle。
- **P2 需要時再讀**：本 change `evidence/tests/full-suite-formal-summary.json` 與 B1 archive `evidence/formal-gui/full-suite-formal-environment.txt` 的相同 test block。

## 實測更正與最終分類

Tasks agent 已在相同目前工作區、test helper、asset 與正常 Tcl／Tk 環境完成完整 W3 lifecycle 的 B2-off 隔離對照。只讓 `_body_selection` 回傳未證明 unit plan，保持原 admitted hosts／Ownership 路徑、原幾何／admission／scope／policy guard；實際命中 selection-off **80 calls**。來源檔在執行期間未變更，這不是歷史 checkout。

實測為 **1 test、1 failure、0 errors、0 skipped**；完整 traceback 與本輪正常 B2-on suite **逐字相同**，均在 `assert_same_engineering_diagnostics` 第179行失敗。因此此 W3 failure 可分類為 **B：關閉 B2 選擇仍可獨立重現的非 B2 failure**。不是依相同 test ID 或 archive 的較早失敗點推定，也沒有將失敗測試改記為 passed。

完整 lifecycle ledger 記錄 **4 operations／3 captures**。初次、repeated fresh 與 restored captures 均為74支 formal；messages 為213、213、251。實際 identity 差異為 **removed 2＋added 40 roots**：`16A28E`／`16A294` 兩root移轉 producer，另38個來源增加 unresolved identity。Route／authority 實測為38個 auto-only canonical→protected legacy，加上2個 auto-only canonical→auto-only legacy。以下靜態段落的「35個新增／37個added」是當時未完整計數的估計，**由本次實測38／40取代**；原失敗 raw 記錄保持不變。

正式逐欄比較、各 root scope／owner／payload／ordering 與 count correction 見 Tasks agent 的 [comparison ledger](tests/w3-pre-b2-control-comparison.json)。原實測證據：

- [完整測試結果與原 traceback](tests/w3-pre-b2-control-summary.json)
- [隔離契約、80 calls 與 source hashes](tests/w3-pre-b2-control-isolation.json)
- [4 operations／3 captures 完整 lifecycle](tests/w3-pre-b2-control-lifecycle.json.gz)

本次更新僅把實測結論加入本 read-only artifact，沒有修改 production／tests、原 suite failure 或 control raw 紀錄，也沒有另啟測試／recognition／perf。

## 已確認事實

本輪未執行測試／recognition／perf，也未修改 production 或 tests；僅讀取 tracebacks、目前 producer 與 scope／lifecycle 呼叫路徑。

1. Archive 的相同 test 在 `initial_facts = diagnostics.capture(workflow.world_result)` 停止，原因為 `DiagnosticRecorder.capture` 未取得 structured producer subject。它尚未執行 repeated import、exclude、restore 或跨 lifecycle 診斷比較。
2. 目前 suite 已通過 initial capture、repeated exact diagnostic sequence、exclude／restore 及 W3 recovery assertions；在 `assert_same_engineering_diagnostics(unrelated_before, unrelated_after)` 的 subject-key 比較失敗。這是先前未到達的不同檢查，不能僅按相同 test ID 分成既存失敗。
3. 目前差異全是 `CORNER_BRACE_BODY_UNRESOLVED`，不是 `CORNER_BRACE_ADMISSION_STOPPED`。Removed 是 `16A28E`、`16A294` 的 activation producer；added 包含這兩個 owner 改由 recognition producer，加上 35 個雙本體 roots。這不直接指向新 typed stopped-retirement producer。
4. `DiagnosticFact.identity` 包含 code、role、**producer 函式**、owner 及 physical subject。`activate_deferred_roots` 的 `deferred` 雖被列為 owner 來源，但 `_physical` 的讀取欄位不含其 `root`，因此 subject 為 `((), None)`；`_corner_brace_candidates_from_evidence` 的 `group` 則有 root／key／layer。相同 owner 在不同 route 的 producer 移轉也會先觸發 subject mismatch；須另外比較原訊息全文與工程事實，不能把所有 37 個 added 都直接稱作新增工程問題。

## Helper 與 source snapshot

本 apply 前固定 manifest 中 `tests/corner_brace_diagnostic_comparison.py` 是 9503 bytes，SHA256 為 `c1cc9fc65bce1e70317982dc641d0fa49adfdf0ef11f4a826bc7df745fa959df`；目前檔案相同，本 apply 未修改這份 helper。W3 lifecycle test 也不在本次允許改動清單。

Archive 可讀資料提供失敗 traceback，未找到對應 helper 的 source hash 或完整源碼 snapshot。因此 archive 與目前 helper／工作區版本可能不同，不能假定 source 與 instrumentation 完全相同。可用於本次歸因的是同目前工作區、相同 helper／asset／test 下的 B2-on／off 隔離對照。

## Policy guard 與真正重建路徑

W3 test 建立的兩個 fresh `DXFReviewWorkflow` 沒有傳入 `initial_world_result`。Exclude 及 restore 皆走：

`plan_source_exclusion_for_item → plan_source_exclusion_change → _recognize_staged(normalized_exclusions, capture_manual_overrides(...), layer_roles=...)`。

此路徑在 `review_workflow.py:3330` **直接呼叫 staged recognition**，不是經 `_valid_initial_world_result` 的 warm-cache 接受／拒絕決定是否重建。`_recognize_staged` 每次建立新的 Replay／Recognition operation。即使 recognition policy tuple suffix 未改，這個來源異動流程仍會重建。

重建的 state 會 reconcile 目前 World、高程來源及 preservation，並將目前 formal／pending／manual／excluded／elevation references 送入 `_corner_brace_scope_context`；該函式可把 root 標為 protected，繼而保留 legacy route。這是本次應觀察的實際 scope 路徑。新版 policy tuple 參與 cache digest，但不直接生成 Body unresolved、變更 source identity 或解除 authority。

若仍需控制 cache 因果，應只觀察 `_valid_initial_world_result` 的實際呼叫與傳入值、接受／拒絕理由，以及 staged 呼叫實參；不要只替換 policy suffix，然後將 rebuilt 次數差當成 B2 證據。G4 來源 audit 的新 metadata 不參與 guard／blocking，Recorder 亦不讀它。

## B2-off 對照要點

使用同一目前 asset、完整 W3 lifecycle test、目前 helper、相同 interpreter／GUI 環境與同一 source snapshot。保留現有 scope／policy guard 與人工／高程 guards，只隔離 B2 分組／ranking／selected active view 的使用；不要只執行 fresh import，或在 archive 的較早失敗點停止。

按 initial／excluded／restored 三階段保存：

- 35 個雙本體 roots 及 `16A28E`／`16A294` 的 route、authority、protected references、scope reasons、unit-plan／ranking 是否 usable。
- 原訊息全文、code、owner、handles、producer、physical subject、原 relative ordering，以及對應正式本體／關係／admission 事實。
- Constructor 是否實際檢查非空 cache；exclude／restore 的 `_recognize_staged` exclusions、manual overrides、高程／preserved references。

若 B2-off 在相同 lifecycle 產生相同 added／removed identities 與訊息／工程事實，才可據此將新到達的失敗歸為本 change 以外；若 B2-off 通過或其 35 個新增問題不相同，須視為待查 B2 差異，不能以「fresh Y29 74 支不變」或相同 test ID 排除。

四 asset fresh acceptance 已證明 Y29 World／Review 工程結果及原診斷保持，僅私有 guard 政策值不同；它沒有涵蓋這份 W3 restore lifecycle，不能取代上述 control。本靜態審查尚不作最終 A／B 失敗分類。
