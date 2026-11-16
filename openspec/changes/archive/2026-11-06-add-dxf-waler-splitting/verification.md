# Implementation verification：add-dxf-waler-splitting

## 閱讀導航

- **P0 現在必讀**：下方「驗證結果」與「已知限制與結論」。功能範圍以 [proposal.md](proposal.md) 為準。
- **P1 實作前閱讀**：[design.md](design.md) D1–D9、下方「需求與實作證據」、[tasks.md](tasks.md)。
- **P2 需要時再讀**：四份 delta specs 的完整 scenarios、本頁最後「Scenario 查核索引」；測試原始輸出見下方「測試紀錄與既有失敗基線」。

## 驗證結果

| 面向 | 結果 |
|---|---|
| Completeness | 36/36 tasks；17 requirements、60 scenarios 已逐組核對，代表性測試索引見本頁最後 |
| Correctness | 固定版本完整回歸 3144 tests：3140 通過、3 項修改前既有失敗、1 項缺 fixture 略過；無 errors。新增 49 tests 全數通過，包含原生 Tk 2 tests；架構／Waler 定向回歸 125 tests 通過 |
| Coherence | 維持 Presentation／Workflow／pure operations／Domain 邊界；Project 5、Review 2、選用 `waler_splits` 1 |

## 需求與實作證據

| Requirement | 實作與驗證 |
|---|---|
| 單一距離輸入切割正式圍令 | `waler_split_dialog.WalerSplitDialog`；Dialog 修改工具入口。`test_dxf_waler_split_gui` 以實際 Tk、正常清單與 Preview 驗證單欄、數字錯誤、雙路拒絕、取消、滑鼠命中兩個子段及 viewport 保留。 |
| Parent 先通過目標局部合法性 | `waler_split.committed_split_facts`、Workflow `waler_split_baseline`。`test_dxf_waler_split`、`test_dxf_waler_split_workflow` 驗證 provisional、terminal competitors、實際高程缺失、指紋更新在 child factory 前拒絕，無關 blocker 不變為全案 gate。 |
| 長度與禁止點 | Domain `waler_constraints`、`validate_split_distance`。數值測試含 bool、非數字、NaN／Inf、端點、100 mm 等號、小數與旋轉線；299.6／300／300.4 mm、Strut／Brace／CornerBrace、線段外偏移與原 evaluator regressions。 |
| 切前／切後事實分離 | immutable `PreSplitProtectionFacts`、`PostSplitStagedFacts`、`validate_preserved_*`。實際 Workflow 注入 relation disappearance／new constraint，驗證拒絕且 live state 不變。 |
| Station 綁定圍令 | `WalerStationRef` 帶 subject 與 line signature；canonical child relations 重新投影。真實 DXF 驗證 root 12000、cut 8000、rear child 4000，再切 4100 拒絕。 |
| 原來源與子圍令追蹤 | `waler_identity`、optional model／terminal metadata、ReviewItem、confirmation 與 elevation identity。`test_dxf_waler_split_identity` 驗證同 handles 獨立確認、改號／順序、非法 key 與 source-only 訊息。 |
| 設定繼承與有限連接重建 | `waler_split_operations`、`waler_split_relations`、現有 manual terminal core。真實 DXF／contact fixtures 驗證材料、寬度、authority、高程、調整前 baseline、尺寸不重複位移、逐段正式化、Strut／Brace／CornerBrace 與兩種 Waler usage。 |
| 再切與 LIFO 取消 | 全 Review immutable operations；`restore_last_parent`／pre-cancel facts。測試三段回復、跨 roots 的順序、保留其他 root 後續材料、移除 child 專屬設定、已失效切口取消與不復活失效連接。 |
| 原子提交 | Workflow plan／commit、完整 staged projections、單次 token、baseline signatures、adoption rollback。七種 stage failure、adoption failure、無 revision 的 evidence 修改、staged tamper 與重送均有定向測試。 |
| 安全保存與重建 | `WalerSplitState`／`validate_waler_split_references`／共用 replay adapter。拒絕未知／bool 版本、重複與未知引用、非法順序／數值；cache-only、same-fingerprint cache／disk、失敗重播保留意圖與可取消狀態均有測試。 |
| 正式交接現存段 | `to_project_rows_with_mapping`、elevation／constraint ports、ProjectService binding。Append／Replace 的 child→正式 ID、材料／高程、支撐 refs 與 RC eligibility 測試；整數 XY 後 299.6 mm 拒絕；Completed save/open 不呼叫 recognition／replay／Solver。 |
| 雙路資格區分同源子段 | `StrutTerminalTopology.waler_subject`、support pairing 的 effective subject 比較；兩路在不同 children 時不會因 raw handles 相同而通過。 |
| 切割／取消保護有效雙路 | `ProtectedDoubleSupport` 保存 source pair、origin、lane topology 與共享效果。自動／人工兩路間切點拒絕、同側成功、取消 stage 故意移除有效 pair 時拒絕；保留原身體 geometry。 |
| 原來源整組排除與還原 | `shared_handle_conflicts` 只對目前有效的合法 lineage 提供例外，pending 以 root 去重，UI 明示整組。真實 DXF 測試兩 siblings 標記只一次 recognition、還原同 IDs，以及排除期間取消不啟用來源並保留 root 人工材料。 |
| Recovery 關鍵構件唯一配對 | `_saved_members_by_role` 將 children 投影成一筆 root evidence；既有 critical matcher 保留角色、幾何容差、唯一性與不重用。三 leaves 對同一 root candidate 及既有 recovery regressions。 |
| 相同內容來源保留切割 | 共用 ordered replay，逐操作先用已驗證 prefix 與 frozen parent input，最後才投影最新 leaves。實際磁碟、cache、Save As、第二層 Tk Resume 測試保持 subjects；Exact Relink 延續既有 path-only copy 邊界。 |
| 跨內容意圖隔離 | `quarantine_waler_splits`、root matching 與 recovery planner。真實 DXF 的文字版本變更得到 requires_review，handles 改變且通過既有幾何 gate 得到 disabled；保留原 fingerprint，不套舊 children／材料／高程，取消不改候選幾何。 |

## 架構、持久化與範圍核對

- Domain 共用禁止點組合、具名 clearance 與 predicate；Algorithms 僅等價委派並保留 cfg 值及每個 joint 的原 issue 次數。
- Runtime protection facts 不寫入持久化；只有操作、節點自有輸入與來源證據進 `waler_splits`，高程維持單一 `MemberElevations` owner。
- 未改 Solver scoring、權重、搜尋政策、材料限制或 Project rows shape；第一／第二層、分區與支撐型式維持原 owner。
- 以實作開始前的 `tmp/waler-split-baseline` 比對，變動限於本功能的 DXF consumers、共用 Domain／builder、Project 交接／驗證、文件與新測試；未覆寫既有未提交測試修改。
- 實作驗證階段未 sync main specs 或 archive；後續使用者授權封存後的同步結果見下方「封存核對」。未執行 Git state-changing operations。

## 測試紀錄與既有失敗基線

| 檢查 | 證據與結果 |
|---|---|
| 最終完整回歸 | `tmp/waler-split-full-final.log`：3144 tests，3140 通過、3 failures、1 skipped、0 errors。三項 failures 與修改前基線完全相同。此輪在可載入 Tcl/Tk 的本機環境執行；結束後核對全部 357 個 Python 檔案雜湊未變。 |
| 新增行為 | `tmp/waler-split-final-feature.log`：47 tests，全部通過。涵蓋幾何、identity、結構、Workflow、實際 DXF lifecycle 及 Project 交接。 |
| 架構與 Waler／Solver | `tmp/waler-split-final-boundary-solver.log`：125 tests，全部通過；命令採 tasks 10.1、10.2 的十個 suites。 |
| 相關功能廣泛回歸 | `tmp/waler-split-focused.log`：623 tests，全部通過；另有來源排除／Workflow／Project 92 tests 通過。 |
| 原生 GUI | 以實際 Tk、DXFImportDialog、清單及 Canvas 滑鼠事件跑兩項驗收，全部通過；最終完整回歸亦實際執行通過，未略過。完整回歸記錄中本功能 49 項均為 `ok`。 |
| 第一輪完整回歸 | `tmp/waler-split-full.log`：3139 tests，3 failures、14 errors、171 skipped。四個 errors 為受限環境 Tcl/Tk 載入失敗；十個 errors 為長時間測試途中程式更新，已載入舊 model 與新版 replay 混用。後者均已由固定版本的 47 項重跑通過，並啟動固定版本完整重跑，不能把本輪當作最終通過。 |
| Y05 既有失敗 | `tmp/waler-split-three-current.log`、`tmp/waler-split-three-baseline.log`：同三項測試在本次修改前備份與目前版本皆失敗，實際及預期編號差異相同，詳見下段。 |
| 靜態檢查 | 42 個本次新增／修改 Python 檔案通過語法編譯；九個新增 pure DXF 模組與共用 Domain helper 通過依賴核對；與修改前備份比對無新增行尾空白；`git diff --check` 通過。357 個 Python 檔案的固定版本 SHA-256 記錄在 `tmp/waler-split-final-test-manifest.json`。 |
| OpenSpec | `openspec validate add-dxf-waler-splitting --strict` 通過；核對 proposal scope、D1–D9、四份 delta specs、tasks 與本報告。未自動 sync main specs 或 archive。 |

三項既有失敗均位於 `tests/test_dxf_bim_block_recognition.py`，保留原 assertion，不在本 change 修改辨識／編號政策：

- `Y05BraceCenterAuthorityRegressionTests.test_b8_rejects_local_160_width_and_uses_300_outer_envelope`：實際 `W12/W11`，預期 `W14/W13`。
- `Y05BraceSourceCharacterizationTests.test_characterization_separates_general_pure_and_connection_outcomes`：實際 `W12/W11`，預期 `W14/W13`。
- `Y05S19WalerConstrainedRegressionTests.test_actual_d4b_characterizes_local_pair_then_imports_whole_section`：實際 `{W7, W13}`，預期 `{W7, W15}`。

基線重跑把 `dxf_import`／`bracing_optimizer` 載入路徑指向 `tmp/waler-split-baseline`，測試與真實 DXF assets 仍使用原工作區；輸出包含實際 baseline models 路徑，可核對沒有把本次程式誤當基線。

## 已知限制與結論

- **CRITICAL：0**。本 change 無未完成任務、未實作需求或已知新增 regression；正常清單與 Preview 的原生 GUI 驗收已實際通過。
- **WARNING：既有 Y05 回歸失敗 3 項**。完整回歸不是全綠；上方列出的三個 assertion 在修改前備份及最終版本差異相同。應在對應辨識 change 核對 fixture 與圍令編號預期，本 change 未改 assertion 或辨識政策。
- **驗證限制：缺 fixture 略過 1 項**。`tests.test_dxf_saveas_minimal_repro.DXFSaveasMinimalReproTests.test_compare_source_saveas_dimension_block_and_full_export` 缺少其專用 DXF fixture；補回該測試宣告的檔案後可單獨重跑。此項不屬新增切割驗收，不得計為通過。

本 change 的實作與驗證已完成。上述既有失敗及限制持續保留，不因封存改列為測試通過。

## 封存核對

- 使用者於 2026-11-06 明確要求 archive；artifacts 4/4、tasks 36/36 完成。
- 四份 delta specs 已同步至 main specs：新增 `dxf-waler-splitting`，更新雙路支撐、來源排除、paused Review 來源恢復；新增 16 項、修改 1 項 requirement。
- 全部 17 項 requirements／60 個 delta scenarios 比對一致；原有未涉及條文與既有配對情境保留，新 capability 的 Purpose 沿用已驗證提案內容。
- `openspec validate --specs --strict`：65 passed、0 failed；封存前 change strict validation 通過。
- 封存名稱：`2026-11-06-add-dxf-waler-splitting`。本頁測試證據連結已調整至 archive 目錄深度；本輪只同步／封存文件，未重跑或宣稱修復前述三項既有 Y05 失敗。

## Scenario 查核索引（P2）

每列連結一項規格情境及其代表性測試；同一測試可能涵蓋多個情境。此索引搭配上方需求／程式證據及整組相關回歸判讀，不表示每個情境都有獨立測試；沿用的來源匹配、失效人工雙路占用及 Exact Relink 契約也列出原測試。

### dxf-double-support-recognition

| Scenario | Evidence |
|---|---|
| [兩支支撐連到不同子段](specs/dxf-double-support-recognition/spec.md#L15) | [test_dxf_waler_split_workflow.py:105](../../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [兩支都連到同一子段](specs/dxf-double-support-recognition/spec.md#L20) | [test_dxf_waler_split_workflow.py:105](../../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [切點在有效雙路兩接點之間](specs/dxf-double-support-recognition/spec.md#L35) | [test_dxf_waler_split_workflow.py:105](../../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [自動與人工同樣受到保護](specs/dxf-double-support-recognition/spec.md#L40) | [test_dxf_waler_split_workflow.py:105](../../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [兩支留在同側可保留配對](specs/dxf-double-support-recognition/spec.md#L45) | [test_dxf_waler_split_workflow.py:105](../../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [無關既有失效紀錄](specs/dxf-double-support-recognition/spec.md#L50) | [test_dxf_manual_double_support.py:380](../../../../tests/test_dxf_manual_double_support.py#L380) |
| [Pair 同名不能掩蓋錯 child topology](specs/dxf-double-support-recognition/spec.md#L55) | [test_dxf_waler_split_workflow.py:105](../../../../tests/test_dxf_waler_split_workflow.py#L105) |
| [取消不能以 child pair 消失免除保護](specs/dxf-double-support-recognition/spec.md#L60) | [test_dxf_waler_split_workflow.py:126](../../../../tests/test_dxf_waler_split_workflow.py#L126) |

### dxf-source-exclusion-workflow

| Scenario | Evidence |
|---|---|
| [標記任一子段會排除全部同源段](specs/dxf-source-exclusion-workflow/spec.md#L19) | [test_dxf_waler_split_lifecycle.py:102](../../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [同源 siblings 標記去重](specs/dxf-source-exclusion-workflow/spec.md#L24) | [test_dxf_waler_split_lifecycle.py:102](../../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [相同 handles 沒有血緣證明](specs/dxf-source-exclusion-workflow/spec.md#L29) | [test_dxf_source_exclusion.py:362](../../../../tests/test_dxf_source_exclusion.py#L362) |
| [還原重播但不重新合併](specs/dxf-source-exclusion-workflow/spec.md#L34) | [test_dxf_waler_split_lifecycle.py:102](../../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [排除期間取消切割不還原來源](specs/dxf-source-exclusion-workflow/spec.md#L39) | [test_dxf_waler_split_lifecycle.py:182](../../../../tests/test_dxf_waler_split_lifecycle.py#L182) |

### dxf-waler-splitting

| Scenario | Evidence |
|---|---|
| [輸入距離直接分成兩段](specs/dxf-waler-splitting/spec.md#L21) | [test_dxf_waler_split_workflow.py:140](../../../../tests/test_dxf_waler_split_workflow.py#L140) |
| [尚未正式化或沒有唯一目標](specs/dxf-waler-splitting/spec.md#L27) | [test_dxf_waler_split.py:71](../../../../tests/test_dxf_waler_split.py#L71) |
| [開窗後改變選取或正式資料](specs/dxf-waler-splitting/spec.md#L32) | [test_dxf_waler_split_workflow.py:165](../../../../tests/test_dxf_waler_split_workflow.py#L165) |
| [只有合法正式 Parent 才進入後續檢查](specs/dxf-waler-splitting/spec.md#L49) | [test_dxf_waler_split.py:27](../../../../tests/test_dxf_waler_split.py#L27) |
| [Parent 原有問題不得靠切割修復](specs/dxf-waler-splitting/spec.md#L54) | [test_dxf_waler_split.py:71](../../../../tests/test_dxf_waler_split.py#L71) |
| [無關來源有 blocker 但目標 Parent 合法](specs/dxf-waler-splitting/spec.md#L59) | [test_dxf_waler_split.py:71](../../../../tests/test_dxf_waler_split.py#L71) |
| [新 child relation 不補 Parent 缺失事實](specs/dxf-waler-splitting/spec.md#L64) | [test_dxf_waler_split.py:71](../../../../tests/test_dxf_waler_split.py#L71) |
| [禁止點 300 mm 邊界](specs/dxf-waler-splitting/spec.md#L79) | [test_dxf_waler_split.py:37](../../../../tests/test_dxf_waler_split.py#L37) |
| [檢查角撐衍生點](specs/dxf-waler-splitting/spec.md#L84) | [test_dxf_waler_split_lifecycle.py:64](../../../../tests/test_dxf_waler_split_lifecycle.py#L64) |
| [最小長度等號與無材料解](specs/dxf-waler-splitting/spec.md#L89) | [test_dxf_waler_split.py:27](../../../../tests/test_dxf_waler_split.py#L27) |
| [旋轉座標與斜向圍令](specs/dxf-waler-splitting/spec.md#L95) | [test_dxf_waler_split.py:92](../../../../tests/test_dxf_waler_split.py#L92) |
| [切割不得先消除禁止點再通過](specs/dxf-waler-splitting/spec.md#L100) | [test_dxf_waler_split_lifecycle.py:214](../../../../tests/test_dxf_waler_split_lifecycle.py#L214) |
| [Pre-split 通過但 post-split relation 不合法](specs/dxf-waler-splitting/spec.md#L115) | [test_dxf_waler_split_lifecycle.py:198](../../../../tests/test_dxf_waler_split_lifecycle.py#L198) |
| [Post-split relation 消失或改指不能削弱保護](specs/dxf-waler-splitting/spec.md#L120) | [test_dxf_waler_split_lifecycle.py:198](../../../../tests/test_dxf_waler_split_lifecycle.py#L198) |
| [保護資料改變必須整批重新規劃](specs/dxf-waler-splitting/spec.md#L125) | [test_dxf_waler_split_workflow.py:45](../../../../tests/test_dxf_waler_split_workflow.py#L45) |
| [Post-split 新限制仍須檢查切口](specs/dxf-waler-splitting/spec.md#L130) | [test_dxf_waler_split_lifecycle.py:198](../../../../tests/test_dxf_waler_split_lifecycle.py#L198) |
| [Parent station 與 child-local station 正確轉換](specs/dxf-waler-splitting/spec.md#L141) | [test_dxf_waler_split_lifecycle.py:148](../../../../tests/test_dxf_waler_split_lifecycle.py#L148) |
| [再切後段使用後段自身基準](specs/dxf-waler-splitting/spec.md#L146) | [test_dxf_waler_split_lifecycle.py:148](../../../../tests/test_dxf_waler_split_lifecycle.py#L148) |
| [相同 handles 的兩段各自確認](specs/dxf-waler-splitting/spec.md#L157) | [test_dxf_waler_split_identity.py:37](../../../../tests/test_dxf_waler_split_identity.py#L37) |
| [改號與辨識順序變動](specs/dxf-waler-splitting/spec.md#L162) | [test_dxf_waler_split_identity.py:25](../../../../tests/test_dxf_waler_split_identity.py#L25) |
| [已人工正式化且有尺寸設定](specs/dxf-waler-splitting/spec.md#L175) | [test_dxf_waler_split_lifecycle.py:26](../../../../tests/test_dxf_waler_split_lifecycle.py#L26) |
| [接點重對應但不改支撐分區](specs/dxf-waler-splitting/spec.md#L180) | [test_dxf_waler_split_project.py:71](../../../../tests/test_dxf_waler_split_project.py#L71) |
| [只有選取的一層被切割](specs/dxf-waler-splitting/spec.md#L185) | [test_dxf_waler_split_lifecycle.py:85](../../../../tests/test_dxf_waler_split_lifecycle.py#L85) |
| [後續修改使既存切口不再合法](specs/dxf-waler-splitting/spec.md#L190) | [test_dxf_waler_split_lifecycle.py:169](../../../../tests/test_dxf_waler_split_lifecycle.py#L169) |
| [三段逐次回復](specs/dxf-waler-splitting/spec.md#L208) | [test_dxf_waler_split_workflow.py:140](../../../../tests/test_dxf_waler_split_workflow.py#L140) |
| [不同原來源共用成功順序](specs/dxf-waler-splitting/spec.md#L213) | [test_dxf_waler_split_lifecycle.py:234](../../../../tests/test_dxf_waler_split_lifecycle.py#L234) |
| [保留其他來源後來的編輯](specs/dxf-waler-splitting/spec.md#L218) | [test_dxf_waler_split_lifecycle.py:234](../../../../tests/test_dxf_waler_split_lifecycle.py#L234) |
| [Cancel 不得先消除 child dependency 再放行](specs/dxf-waler-splitting/spec.md#L223) | [test_dxf_waler_split_workflow.py:126](../../../../tests/test_dxf_waler_split_workflow.py#L126) |
| [已失效切割可安全撤回](specs/dxf-waler-splitting/spec.md#L228) | [test_dxf_waler_split_lifecycle.py:158](../../../../tests/test_dxf_waler_split_lifecycle.py#L158) |
| [雙路或重建失敗零副作用](specs/dxf-waler-splitting/spec.md#L241) | [test_dxf_waler_split_workflow.py:58](../../../../tests/test_dxf_waler_split_workflow.py#L58) |
| [待排除期間不能切割](specs/dxf-waler-splitting/spec.md#L246) | [test_dxf_waler_split_lifecycle.py:102](../../../../tests/test_dxf_waler_split_lifecycle.py#L102) |
| [同一提交不重複執行](specs/dxf-waler-splitting/spec.md#L251) | [test_dxf_waler_split_workflow.py:140](../../../../tests/test_dxf_waler_split_workflow.py#L140) |
| [Disk Resume 與目前 session 等價](specs/dxf-waler-splitting/spec.md#L262) | [test_dxf_waler_split_workflow.py:75](../../../../tests/test_dxf_waler_split_workflow.py#L75) |
| [新區塊缺省與毀損](specs/dxf-waler-splitting/spec.md#L267) | [test_dxf_waler_split_state.py:47](../../../../tests/test_dxf_waler_split_state.py#L47) |
| [附加匯入重新配置正式 ID](specs/dxf-waler-splitting/spec.md#L278) | [test_dxf_waler_split_project.py:71](../../../../tests/test_dxf_waler_split_project.py#L71) |
| [Completed 保存不重建](specs/dxf-waler-splitting/spec.md#L283) | [test_dxf_waler_split_project.py:123](../../../../tests/test_dxf_waler_split_project.py#L123) |

### paused-dxf-review-source-relink

| Scenario | Evidence |
|---|---|
| [Handle 改變但幾何唯一對應](specs/paused-dxf-review-source-relink/spec.md#L17) | [test_dxf_review_recovery.py:277](../../../../tests/test_dxf_review_recovery.py#L277) |
| [候選增加關鍵構件](specs/paused-dxf-review-source-relink/spec.md#L22) | [test_dxf_review_recovery.py:355](../../../../tests/test_dxf_review_recovery.py#L355) |
| [既有關鍵構件缺少配對](specs/paused-dxf-review-source-relink/spec.md#L27) | [test_dxf_review_recovery.py:320](../../../../tests/test_dxf_review_recovery.py#L320) |
| [既有關鍵構件配對歧義](specs/paused-dxf-review-source-relink/spec.md#L32) | [test_dxf_review_recovery.py:337](../../../../tests/test_dxf_review_recovery.py#L337) |
| [合法切割血緣使用一個 root 配對](specs/paused-dxf-review-source-relink/spec.md#L37) | [test_dxf_waler_split_lifecycle.py:223](../../../../tests/test_dxf_waler_split_lifecycle.py#L223) |
| [改路徑但內容相同](specs/paused-dxf-review-source-relink/spec.md#L49) | [test_project_service.py:426](../../../../tests/test_project_service.py#L426) |
| [無 cache 恢復](specs/paused-dxf-review-source-relink/spec.md#L54) | [test_dxf_waler_split_workflow.py:75](../../../../tests/test_dxf_waler_split_workflow.py#L75) |
| [人工三段不是三個原始 critical sources](specs/paused-dxf-review-source-relink/spec.md#L67) | [test_dxf_waler_split_lifecycle.py:223](../../../../tests/test_dxf_waler_split_lifecycle.py#L223) |
| [相同 exact subject 但內容不同](specs/paused-dxf-review-source-relink/spec.md#L73) | [test_dxf_waler_split_lifecycle.py:280](../../../../tests/test_dxf_waler_split_lifecycle.py#L280) |
| [原來源只能幾何重配](specs/paused-dxf-review-source-relink/spec.md#L78) | [test_dxf_waler_split_lifecycle.py:246](../../../../tests/test_dxf_waler_split_lifecycle.py#L246) |
| [原來源本身配對歧義](specs/paused-dxf-review-source-relink/spec.md#L83) | [test_dxf_review_recovery.py:442](../../../../tests/test_dxf_review_recovery.py#L442) |
