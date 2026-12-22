# Tasks

## 實作前閱讀

- **P0 現在必讀**：proposal「快速摘要」與 design D6，確認正常 Y05／受控錯誤的驗收不同；本 tasks 1.1、4.4、4.5 為基線及雙軌驗收入口。
- **P1 實作前閱讀**：按下列 Task Group 對照讀取其 design Decisions、delta requirements 與直接相關模組。
- **P2 需要時再讀**：只有觸及生命週期才讀保存／恢復細節；Solver 搜尋、其他角撐 change 的效能實作及無關 persistence adapters 可先跳過。

- **Task Group 1**：先讀 [proposal.md](proposal.md)「現況與目標」、[design.md](design.md) D1、D6，以及兩份 delta spec 的 P0 requirements；再讀 `waler_pair_projection.py`、`waler_pair_models.py`、`waler_connection_facts.py`、`double_waler_contact_refresh.py`、`corner_brace_body_disposition.py` 與其 focused tests。未正式化角撐不能只看 Project contribution 的空 target。
- **Task Group 2**：先讀 [design.md](design.md) D2、D4，及 `dxf-double-waler-settings` 的「完整原同源雙圍令不得因連接側問題失去身分與工程線」全部 scenarios；若觸及 Solver safety 列表檔案，開始前另讀 `docs/SOLVER.md`，否則不得順便修改 Solver。
- **Task Group 3**：先讀 [design.md](design.md) D3、D5，及 `dxf-review-engineering-data-presentation` delta；再讀 `validation.py` 的 `build_problem_records()`／`build_review_items()`、`dialog.py` 的 member severity rendering 與現有 UI tests。
- **Task Group 4**：先讀 [design.md](design.md) D4、D6、Migration Plan，以及 source exclusion、pair remove/rebind、Pause／Resume 的直接相關測試；角撐先讀現行 body-group-selection G4、template contract。只有省略端部 change 已實作時才讀其成立版本；本 task 不替該 change 實作。可先跳過 unrelated persistence adapters。
- **Task Group 5**：回讀 proposal 的「不變事項」、兩份完整 delta spec、`docs/DOMAIN.md` 對雙圍令身分／完成資格的相關段落及本 tasks 驗證清單。

## 1. 建立 subject-aware 關係評估

- [x] 1.1 依 D6 保存 apply 當時正常 Y05 的 code／DXF hashes、層分類、辨識 policies、formal corners／connections、W7/W8 工程線及 ReviewItem 基線；另經 Workflow 現有 review inputs 及完整 `WalerPairReviewContext(revision, fingerprint, source_baseline, operation_token)` 執行 private pair assessment，記錄實際 issues／permission，不以先前正常辨識結果推定設定頁 assessment 已通過；核對預期 76 formal／76 connections 與角撐 errors 0，若資產／政策不同須明列差異。
- [x] 1.2 在 `dxf_import/waler_pair_models.py`（或既有最小 owner）定義 immutable pair relationship assessment／member impact 型別，欄位能分開表達 identity proof、目前有效本體／relationship trace、per-subject formal/pending relationships、pair-unresolved candidates、completion blocker、permission effect 與 direct／partner impacts；以型別測試驗證不可變、完整 trace key 與缺 target 不等於零連接。
- [x] 1.3 在 `dxf_import/waler_pair_projection.py` 協調 D1 的兩階段純評估：撤回舊 grant 後，使用 own source geometry、configured pair、兩 subjects、connection facts 與 current active／blocking relationship evidence 建立前段證據，再重建 grant 及後段 qualification；於 `tests/test_waler_pair_projection.py` 覆蓋精確 W7-only、W8-only、兩側 direct、root-only／缺 target、非配對 W9、stale proof，並證明不依賴上一輪 paired line 或吸附端點自我授權。
- [x] 1.4 重用 `corner_brace_body_disposition.corner_brace_blocking_admissions()` 與 current typed relationships，排除成功單位的非阻擋落選，但保留未解單位／active 本體真實 blocker；同一原因的多筆 contributions 只對 impacts 依 canonical trace 去重，保留 formal／pending 差異及原調查紀錄；focused tests 驗證落選不使正常 pair 變紅、其他同 code 真實 blocker 不被誤刪，模板缺少未執行的端部紀錄也不被誤當失敗或零連接。
- [x] 1.5 加入 boundary tests，證明純證據 helper 不反向依賴 pair 協調器形成 cycle、assessment owner 不依賴 Tkinter／Presentation／Algorithms／檔案 I/O，且不把 DXF subjects／source keys 寫入 Project rows。

## 2. 分流原組工程線與完成資格

- [x] 2.1 將 `prepare_waler_pair_settings()` 的 pending denial、scoped contacts 與 permission proof 改為消費 Task 1 assessment：完整原組 proof 成立且 current subject 證據確定 blocker 只屬 W7、排除 W8 時，重建 W8 原組 grant；以 focused tests 驗證 pair 身分與 `has_available_layout_line` 成立，並核對 `WalerPairPermissionProof.zero_pending` 的範圍與 facts signature，不把「W8 零 pending」誤寫為「全組零 pending」。
- [x] 2.2 使 W7 真實 blocker 存在時實際完成與共同計算仍失敗；以 `tests/test_double_waler_groups.py`、`tests/test_waler_pair_projection.py` 及 Workflow completion tests 驗證「grant preserved + readiness blocked」同時成立，包含 `DXFImportResult.can_import`、`DXFReviewWorkflow.completion_status()`、正式轉換／計算 gate，而非只測顏色或 assessment boolean；所需 gate 消費同份 assessment、不重複計 direct／partner impacts，且無誤導的 `WALER_PAIR_ENGINEERING_LINE`。
- [x] 2.3 在 pending 候選包含 W8、只能定位共同 root、兩側均有關係、proof stale／缺失時維持 fail closed；focused tests 驗證不宣稱 W8 零連接、不保留無法證明的 grant，既有 B／C issue 仍可定位。
- [x] 2.4 驗證跨來源 manual pair、改配第三支與解除後重建仍走既有獨立／衍生權限規則；執行 pair permission、transaction、recovery 相關測試並確認沒有把原組例外擴張至 W1/W3。
- [x] 2.5 更新 `dxf_import/waler_pair_view.py` 的 group summary／member detail：正常組顯示成功辨識，有真實 blocker 的完整原組才顯示「已辨識但共同工程資料未完成」，W8 的工程線／無直接關係依 proof 呈現；以 `tests/test_waler_pair_view.py` 同時覆蓋正常、直接／伙伴錯誤與範圍未解，不虛構連接或工程線失效。

## 3. 將直接與伙伴錯誤投影到 Review

- [x] 3.1 建立由 Task 1 assessment 產生 transient Review problem impacts 的 adapter，使用穩定 direct／partner codes 且不加入 `DXFImportResult.messages`；以 focused tests 驗證 canonical CornerBrace error 數量、completion blockers 與序列化資料均不增加。
- [x] 3.2 擴充 `dxf_import/validation.py` 的問題／ReviewItem projection 接收 typed impacts：W7 取得 direct error、W8 取得 partner-propagated error、W9 不受影響；以 validation tests 驗證兩支 `highest_severity/presentation_category == error` 且原因與 component IDs 正確。
- [x] 3.3 讓 `dxf_import/dialog.py` 既有列表與 preview renderer 只消費更新後 ReviewItems，使 W7、W8 都用既有紅色 error style；於 `tests/test_dxf_review_layout.py` 覆蓋清單、選取、問題面板與 member issue levels，不在 Dialog 新增 pair 工程判斷。
- [x] 3.4 實作 typed impact formatter：W7 說明直接角撐／支撐／斜撐問題，W8 說明伙伴 W7 且僅在 assessment 證明時顯示「本支未發現直接連接」；`DOUBLE_WALER_RECOGNIZED` 正常 info 顯示成功辨識、不使用「無法完成檢核」泛用失敗文字；測試禁止解析中文 canonical message、顏色或共同 handle 決定原因。
- [x] 3.5 驗證真正兩側 direct／pair-unresolved 時兩支都顯示各自直接或具名歧義原因，不把任一支降為伙伴-only，也不以 `DOUBLE_WALER_RECOGNIZED` info 蓋過 error。

## 4. 生命週期與 Y05 回歸

- [x] 4.1 將 assessment／impacts 綁入既有 `WalerPairOperation`、result／settings／review-state signature 與 prepared-copy freshness；測試 stale UI cache、late failure 與 rollback 不改 live result、grant、messages、confirmation 或 revision。
- [x] 4.2 覆蓋 recognition refresh、角撐修補／高程重算、source exclusion／restore、pair remove／re-add 與改配 W9：每次從 current facts 重算，舊 partner error 與 grant 不殘留。
- [x] 4.3 覆蓋 Pause／Resume compatible replay 與 Completed Project Open／Save，驗證不持久化 assessment、impacts、顏色或 validity，且純 Open／Save 不觸發 recognition 或修改正式 rows／歷史。
- [x] 4.4 以 Task 1.1 的正常 Y05 基線驗證：保留 76 正式角撐／76 connections 及逐支來源與關係、W7 `automatic/formal`、W8 `paired_face/formal`；沒有其他相關 blocker 時兩支不新增本 change 的紅字或 pair blocker，正常 info 使用成功文字；其他來源的 errors／未確認及全案 gate 保持，不能斷言全案已可匯入，也不修改 DXF／saved corpus／golden。
- [x] 4.5 另建可追溯的最小受控錯誤 fixture，以 current active body、真實 blocking cause、精確 W7 child target／候選排除證據驗證 W7 direct 紅、W8 partner 紅、pair proof／W8 line 有效且實際 completion／共同計算 blocked，修正後兩支恢復；加成功單位落選、root-only／缺 target、W8 候選與兩側 direct 反例。按 apply 時已啟用模板路由驗當地成功／失敗，不以 patch 最後 assessment、顏色或單一 pending boolean 取代來源事實，也不代做尚未實作的端部省略 change。

## 5. 文件與最終驗證

- [x] 5.1 實作完成且行為經測試成立後，更新 `docs/DOMAIN.md` 的雙圍令段落，記錄「pair 身分／原組工程線 proof」與「目前完成／共同計算資格」的差異；確認 `docs/ARCHITECTURE.md`、`docs/SOLVER.md`、`docs/WORKFLOW.md` 無 truth 變更則不修改。
- [x] 5.2 執行 focused tests：`test_waler_pair_projection.py`、`test_waler_pair_permissions.py`、`test_waler_pair_view.py`、`test_waler_connection_facts.py`、`test_double_waler_groups.py`、Review validation／layout、body-disposition、目前模板路由與正常 Y05／受控錯誤 regressions；所有測試通過，不以刪除歷史 reference 或 assertion 降級配合新預期。
- [x] 5.3 依影響範圍執行 DXF double-Waler、CornerBrace、pair transaction／lifecycle／persistence 與 Application boundary regressions；若完整 test suite 成本可接受再執行 `python -m unittest discover -s tests -v`，並記錄任何與本 change 無關的既有失敗。
- [x] 5.4 執行 `openspec validate preserve-double-waler-identity-through-connection-errors --strict`，再以 `openspec-verify-change` 對照 proposal、兩份 delta spec、design 與 tasks，確認 W7/W8 顯示、permission、安全反例及不變事項均有實作證據。
