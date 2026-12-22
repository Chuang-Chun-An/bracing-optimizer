## 閱讀導航

- **P0 現在必讀**：完成結果、等價驗證與限制。
- **P1 實作前閱讀**：spec R1–R6／design D1–D5；詳細coverage見implementation-verification。
- **P2 需要時再讀**：`tmp/corner_brace_scope_proof_apply_20261119/`的完整raw evidence與重現腳本；父canonical geometry evidence可先跳過。

## 完成結果

已依使用者Apply授權完成Change 1的scope metadata producer→carrier→evaluator接線。**所有正式CornerBrace辨識仍無條件走legacy，沒有canonical normalization。** 人工／pending／excluded／elevation權限與既有序列化維持原行為。

| 修改檔 | 實作內容 |
|---|---|
| `dxf_import/corner_brace_scope.py`（新增） | 3個私有frozen records、當次pure eligibility evaluator與具名fallback reasons；無geometry服務或cache |
| `dxf_import/importer.py` | 原展開旁附effective layer/style/visibility、leaf lineage、WCS transform/Z；metadata失敗隔離；convert只附decision，仍原candidate呼叫 |
| `dxf_import/recognition.py` | `_Primitive`／`_GeometryGroup`最後新增optional private metadata，compare/repr排除；所有recognition methods不變 |
| `dxf_import/review_workflow.py` | 既有state的唯讀context snapshot；唯一convert接點傳private keyword；無交易／Resume policy變更 |
| `tests/test_corner_brace_normalization_scope.py`（新增） | 34個scope、authority、inheritance、transform、failure isolation、order及legacy-only focused tests；既有tests/golden不改 |

Records不含live dict、entity或Workflow，不進result/debug/ReviewItem或Project/Review payload；操作結束釋放，無schema/persistence改動。

## 驗證結果

- 五份正式範例：Apply前產品快照與最終版本完整typed evidence／payload exact equivalent；包括每root candidates/messages、source/provenance、ownership、relationships、ambiguity、ordering、Review state與serializer。
- Y05第三層：149 roots、60 CornerBrace、277 body evidence、60 relationships、454 diagnostics，全等價。
- Y05第三層私有scope proof：67 proved、82 fallback；76 mixed/unsupported style roots及6個無唯一context的assembled loose groups；**149個全部legacy**。
- 469項相關regression（15 modules）無failure/error；最終focused 104項亦無failure/error，包含34個新tests。兩組各4個相同Tk tests因Tcl環境不可用skip，未當成pass。Headless人工state／exclusion／confirmation／Resume／Project serializer測試通過；GUI限制詳見verification。
- Scope guard核對3357個原檔案、AST/diff及serialization邊界；沒有超界修改。保留所有原有dirty檔案；DXF、golden、真實saved state、正式docs、父change、舊investigations未修改。
- Strict validation及implementation verification完成；21/21 tasks完成。無產品Blocking；1項GUI環境限制。

## 重現與證據索引

所有命令於repository root使用`.venv/Scripts/python.exe -B`。

1. `tmp/corner_brace_scope_proof_apply_20261119/verify_graph_samples.py before`：建立不可覆寫reference；**已存在時禁止重跑覆寫**。原模組快照在`source-before/dxf_import/`。
2. `tmp/corner_brace_scope_proof_apply_20261119/verify_graph_samples.py final-tree`：五檔完整exact比較，保存各summary及scope decision raw。
3. `tmp/corner_brace_scope_proof_apply_20261119/run_regression.py`：相關15 modules；既有完整transcript已保存，重跑時另留目錄避免取代歷史證據。
4. `tmp/corner_brace_scope_proof_apply_20261119/final_focused.py`：最終變更相鄰4 modules；完整transcript保存。
5. `tmp/corner_brace_scope_proof_apply_20261119/finish_evidence.py`：核對5 hashes、完整root count、proof/fallback census、允許method diff及最終檔案hash，產生`final-evidence-summary.json`。
6. `tmp/corner_brace_scope_proof_apply_20261119/audit.py verify`：與Apply前manifest比較，保存`scope-verification.json`／`production.diff`。
7. `openspec validate prepare-corner-brace-normalization-scope-proof --strict`：artifact strict驗證。

本次沒有performance KPI或速度結論；probe時間含完整證據編碼，不能當正常recognition benchmark。Expanded probe最初記憶體放大，改以不丟欄位的content-addressed raw graph比較；舊expanded evidence／停止記錄均保留。

## Rollback與review停止點

若review要求撤回，依Workflow private keyword／snapshot→Importer decision/carriers→leaf producer／私有module逆序撤回本change新增接線；回復Apply前3個模組snapshot並移除本change新增私有module/tests即可，不動其他原有dirty內容。此為說明，**未執行任何回復或git state操作**。沒有新持久資料，不清除或遷移人工record，也不改golden。

完成後等待使用者review；沒有archive、沒有Change 2／3、沒有D2/D3／terminal／ownership／identity／diagnostic實作，B1/B2不重開。
