# 雙圍令人工設定：實作驗收

## 閱讀導航

- **P0 現在必讀**：「驗收結論」「測試結果」「已知限制」。全部情境的詳細測試名稱可先跳過。
- **P1 實作前閱讀**：[scenario-evidence.md](scenario-evidence.md) 對照全部 45 個情境；責任與邊界見 [design.md](design.md) D1～D6。
- **P2 需要時再讀**：「範圍核對」及原始日誌；歷史門檻見 [stop-gate-a.md](stop-gate-a.md)、[stop-gate-b.md](stop-gate-b.md)、[task-6-review.md](task-6-review.md)。Solver 搜尋細節可先跳過。

## 驗收結論

2026-11-26：Task 7 已完成完整執行與原因核對。282 項相關回歸全部通過；全套 discover 為 **4,102 項、14 個失敗（8 個測試方法，其中一項含 7 個失敗子案例）、46 個略過、0 error**。本 change 的新功能／情境與兩個 Gate 證據完整，但全專案不是綠燈；未修復的既有問題逐項列於下表。不 sync／archive，不產生新的打包執行檔。

| 面向 | 目前證據 |
| --- | --- |
| Completeness | **26/26**，包括完整執行、失敗／skip 分類、長期文件與 strict validation；不是全專案全綠宣告 |
| Correctness | 10 Requirements／45 Scenarios 有實作與執行證據；相關 282 項均通過；全套另有 8 組／14 個已定位失敗，不能當全套通過 |
| Coherence | D1～D6 與 Gate A／B 維持唯一意圖 owner、共用 binder／group mapping、私有權限重驗、雙頁一次 publish 及具名保存；沒有發現本 change 內待補實作的 critical 項目 |

## 測試結果

### 相關回歸

原始日誌：`tmp/waler_pair_task7_baseline/focused.log`。**282 項、712.976 秒、OK，無 skip**。

涵蓋新 typed models／occupancy／qualification／permissions／Workflow／group projection／persistence／view／native Tk UI，既有 contacts／settings／state／sources／recognition／recovery／schema／groups／results／global／editing／outputs／single UI／manual-support，以及 DXF、Application、Presentation 三種 boundary tests。Y05 實際來源的兩項 acceptance 均執行通過，沒有以缺資料 skip 代替。

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_waler_pair_models tests.test_waler_pair_projection tests.test_waler_pair_permissions tests.test_waler_pair_workflow tests.test_waler_group_projection tests.test_waler_pair_persistence tests.test_waler_pair_view tests.test_manual_double_waler_ui tests.test_double_waler_contacts tests.test_double_waler_settings tests.test_double_waler_settings_ui tests.test_double_waler_state tests.test_double_waler_sources tests.test_double_waler_recognition tests.test_double_waler_recovery tests.test_double_waler_schema tests.test_double_waler_groups tests.test_double_waler_results tests.test_double_waler_global tests.test_double_waler_editing tests.test_double_waler_outputs tests.test_double_waler_y05 tests.test_double_waler_single_ui tests.test_dxf_manual_double_support tests.test_dxf_manual_double_support_ui tests.test_dxf_module_boundaries tests.test_application_domain_boundaries tests.test_presentation_module_boundaries -v
```

原生 Tk 須在可載入已安裝 Tcl runtime 的本機環境執行。PowerShell 的 stderr 重導把 unittest 正常進度包成 `NativeCommandError`，外層回傳 1，但 unittest 結尾明確為 `Ran 282 tests ... OK`，沒有 failed／error cases。完整 discover 改用 cmd 的原生重導，保留真正測試 exit code，避免此 shell 訊息混淆。

### 全專案 discover

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**4,102 項、5,125.514 秒，`FAILED (failures=14, skipped=46)`，原生程序 exit 1，0 error。** 原始日誌：`tmp/waler_pair_task7_baseline/discover.log`；結構化核對：`final-audit.json`。相關與全套集合重疊，不加總成唯一測試數；14 個失敗包含 subtests，不能直接用總數減 14 宣稱通過方法數。

46 個略過中，45 個原因涉及缺少 Y29 DXF／Project／組合 fixture，另 1 個缺少舊 source DXF fixture；各原始 reason 與數量保留於 `final-audit.json`。沒有因 Tcl／Tk 環境略過。

### WARNING：已重現的全套失敗

全套目前不是綠燈。以下保留原測試與 assertions，未更動 sample assets；重現日誌均在本輪 baseline 目錄。

| 既有測試 | 單項重現與目前差異 |
| --- | --- |
| `test_dxf_assets.DXFAssetTests.test_sample_dxf_sources_are_an_exact_readable_allowlist` | 缺 `Y29_test.dxf`，多出 `y29第一層.dxf.bak`、`第四層支撐平面圖.dxf`。`.bak` 建立於 11/20；Git 亦顯示原有 sample 刪除／修改／新增，未由本作業修復。詳 `assets-inventory.json`、`failure-reproduction.log` |
| `test_dxf_bim_block_recognition.Y05BraceCenterAuthorityRegressionTests.test_b8_rejects_local_160_width_and_uses_300_outer_envelope` | 失敗在固定端點編號：目前 `W12/W11`，預期 `W14/W13`；前面的 160／300 mm 幾何 assertions 已通過。詳 `failure-reproduction.log` |
| `test_dxf_bim_block_recognition.Y05BraceSourceCharacterizationTests.test_characterization_separates_general_pure_and_connection_outcomes` | 同樣是目前 `W12/W11` 對預期 `W14/W13`。詳 `failure-reproduction.log` |
| `test_dxf_bim_block_recognition.Y05S19WalerConstrainedRegressionTests.test_actual_d4b_characterizes_local_pair_then_imports_whole_section` | 來源軸線／寬度 assertions 通過，端點集合目前含 `W13`、預期 `W15`；另一端 `W7` 相同。詳 `failure-s19.log` |
| `test_dxf_elevation_editing_gui.MemberElevationGuiTests.test_y1a_keeps_sixteen_braces_and_shared_outline_centerline_elevations` | 原生 Tk 單項重現為來源目錄 `84 != 32`。Task 3 前 Workflow 快照亦得到 84＝32 Brace＋52 CornerBrace，Brace 數量仍為 16。詳 `failure-y1a-gui.log`、`legacy-catalogue-probe.json` |
| `test_dxf_initial_design_settings.InitialDesignWorkflowTests.test_y1a_has_four_walers_fifteen_struts_and_one_normal_support_zone` | 單項重現：disk Resume 後 52 支 CornerBrace 未確認，失敗在第 97 行；前面的 Waler／Strut 數量、初始化、同記憶體續作 assertions 已通過。Task 3 前 Workflow 快照跑原測試亦在相同行重現相同 52 支未確認，68.697 秒；該快照沒有人工 Waler command。詳 `failure-y1a-bootstrap.log`、`legacy-workflow-probe.log` |
| `test_dxf_review_workflow.DxfLayerPreselectionWorkflowTests.test_known_template_initialization_and_conversion_ignore_unlisted_layers` | 原生 Tk 單項重現：Dialog 初始化 `_initial_layer_use()` 進入 `infer_layer_usage()`，觸發原斷言 `Template must skip inference`，尚未操作配對；詳 `failure-layer-template-native.log`。Task 6 前 Dialog 快照跑原測試同樣失敗，0.251 秒，見 `legacy-dialog-probe.log` |
| `test_waler_forbidden_points.WalerForbiddenPointAdoptionTests.test_invalid_producer_adoption_preserves_all_committed_state`（7 個 subtests） | 7 種非法值皆先被拒絕，失敗在第 264 行的錯誤文字：預期 `W1 forbidden_points[0]`，目前先回報「分區圍令成果與本次完整參與集合不一致」。保留 committed=false assertion 與原文字斷言；詳 `failure-adoption.log`。Task 6 前 Main 快照亦重現相同 7 個子案例失敗，0.047 秒，見 `legacy-main-probe.log`；此路徑不經 DXF 配對 Workflow |

三項純 Importer Y05 失敗不經新人工配對 Workflow／UI。`importer.py`、`recognition.py`、`block_member_recognition.py`、`waler_identity.py` 及相關舊測試／清冊 helper 與 Task 3 前 protected hash 相同（`legacy-recognition-scope.json`）。Y1A 兩項另有舊 Workflow byte snapshot 的獨立程序對照；snapshot 只在 probe 程序載入，沒有回復 live 檔案或修改測試。這些是範圍與路徑證據，不冒稱完整舊版本全套已通過，也不以放寬 assertions 取得綠燈。

後續處理需另定 scope：清冊問題先確認應保留的 sample files；三項 Y05 固定 ID 預期須按原 source roots 核對；Y1A 來源目錄須區分 Brace 與新增 CornerBrace subjects；CornerBrace disk Resume 須追查確認簽章的前後差異；樣板問題須追查 `_initial_layer_use()` 的已知樣板判定；非法 producer 案例須核對既有參與集合 gate 與數值驗證的診斷順序。本輪沒有為了通過全套而改動這些政策、資料或 assertions。

## 需求與設計核對

[逐項證據表](scenario-evidence.md) 包含設定 29、shared-layout 8、工程資料 8 個情境，共 45 個；10 個 Requirements 均有實作及測試接點。表內 58 個不重複測試 method 均經 AST 確認存在，並逐一確認出現在本輪 282 項 focused 執行日誌；核對結果在 `scenario-execution.json`。名稱存在與實際測試通過分開確認。

最終亦逐一核對這 58 個 method 出現在完整 discover 日誌，沒有任何一項列於失敗清單；`round-final-audit.json` 同時記錄本輪 518 個保護檔案的差異僅為上述外部兩份 split 程式與開發歷史。程式／測試在完整執行前後的 521 檔清冊中沒有內容變更，例外僅為已說明的開發歷史文件。

| Decision／Gate | 驗收依據 |
| --- | --- |
| D1 | 來源 A／組合 B 拒絕，C 意圖可保存；完整綁定失效仍占兩支，partial／pending 不占，恢復衝突整區隔離 |
| D2／Gate A | 同組 auto→排除→manual→移除→第三支→回原組；exact child proof、先撤舊 grant、新 context、pending／stale 拒絕與 late failure 隔離，均有 pure 與 Workflow 測試 |
| D3 | 最終雙頁集合、完整 mutable owner graph 私有 stage、publish 前最後 baseline 檢查；任一頁失敗零部分提交、no-op 不增 revision，支撐原規則維持 |
| D4 | 面板及正式 rows 共用 source binding／保留名稱 context；W9/W10 非空同組、G1→G2 不搬設定、未提交草稿不外洩，render 不授權 |
| D5／Gate B | 有／無 result 與其他 Review 變更的明確 owner；完整 raw JSON quarantine／鎖寫、same-source／changed-content、Completed 實際 Save/Open、JSON／managed DXF failure rollback |
| D6 | 輕量清單、按需詳細評估使用同次 staged result、完整 baseline cache 失效、套用重算、自然排序與 occupied 提示、取消／X／Escape、100／125／150% 原生 Tk 操作可達 |

## 範圍核對

本輪 production code 與 tests 未由本作業修改；僅更新 `docs/WORKFLOW.md` 的「雙圍令與共同設定視窗」、`docs/ARCHITECTURE.md` 的意圖 owner 與責任，及本 change 驗收 artifact／進度。長期文件逐檔與 round-start byte snapshot 比對，沒有整理其他章節。

原 change 第 1～6 組的各輪 baseline 與 scope 見 Gate A／B、Task 3／4／6 報告；本輪未把整個 dirty workspace 的 Git diff 當作本 change 的變更。沒有修改 Domain、Algorithms、Solver 政策、自動辨識政策、完成 Project rows 或輸出格式契約，沒有 Git state-changing 操作。

本輪初始保護清冊含 518 個既有 source／tests／docs／設定檔。focused 期間觀察到非本作業變更：`dxf_import/waler_split.py`、`dxf_import/waler_split_relations.py`，並新增 `tests/test_dxf_waler_split_corner_relations.py`；已保留，未回復或納入本 change。完整 discover 開始前另建立 521 個檔案的雜湊快照 `discover-start.json`；完成後 520 個相同、無新增／刪除，唯一差異為 `docs/DEVELOPMENT_HISTORY.md` 於 13:50:20 記錄另一 change `fix-waler-split-corner-brace-transfer-identity` 的封存。該文件未由本作業編輯，已保留；完整執行期間的 production code／tests 沒有變更。focused 與 discover 不能誤稱為同一固定 source snapshot，亦不把外部封存算成本 change 的 sync／archive。

## 已知限制

- 新設定保證新 reader 讀舊檔與完整 JSON 結構往返，不保證舊程式進 Review 再存能保留新欄位；quarantine 沒有新增修檔 UI。
- G 代表目前設定投影，可能隨排序重編；正式匯入與共同計算仍須通過原 gates，不保證可求解。
- 沒有重新打包 exe；已開啟的舊程式不會自動載入修改。
- 完整 discover 有上述 8 組／14 個失敗及 46 個資料缺失略過，未修復、未隱藏；全專案尚未全綠。資料清冊、舊編號／來源目錄假設、CornerBrace 確認、樣板推論與全場成果診斷順序不是本次配對功能的修正 scope。

## 文件與最終核對

`openspec validate add-manual-double-waler-settings --strict` 通過；本 change 與兩份長期文件的 `git diff --check` 通過。長期文件對 round-start byte snapshot 為 Workflow +13／−3、Architecture +9／−0 行，新增行無 trailing whitespace。只更新已實測的新 owner、意圖、安全 Gate、來源恢復與顯示責任，沒有寫成全部工程／全套測試都通過。

implementation verification：**本 change 內 CRITICAL 0；WARNING 8 組（全套 14 個失敗），均已重現／定位並列出後續處理接點；沒有未實作的 requirement 或未對照 scenario。** 證據不足之處不以舊版本全套通過取代；全套失敗與其他作業變更如實保留。未 sync／archive，沒有新增 executable。
