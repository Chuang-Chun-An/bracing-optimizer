# Planning evidence／consistency review

## 閱讀導航

- **P0 現在必讀**：「結論與四項發現」「資格分類」「占用狀態表」。
- **P1 實作前閱讀**：「權限 key 與完整生命週期」「Review v2 保存證據與選擇」「一致性對照與 Stop Gates」；完整契約在 design D1～D6 及三份 delta specs。
- **P2 需要時再讀**：「執行紀錄」「一致性對照與範圍核對」。未修改的 Solver 搜尋與成果輸出可先跳過。

## 審查範圍與證據等級

本文保留 **Apply 前的 Planning Review 歷史紀錄**；其中「本輪」「尚未實作」「未勾選」描述該次審查時間點。後續使用者已核准方案 B，第 1、2 組與 Gate A 實作證據見 [stop-gate-a.md](stop-gate-a.md)，接續第 3 組證據見 [task-3-review.md](task-3-review.md)；目前進度請讀 [tasks.md](tasks.md)，不能以本文的舊 baseline 探查代替新測試。

日期：2026-11-25（Asia/Taipei）。只 review／修訂 `add-manual-double-waler-settings`，不 Apply、sync、archive 或建立第二個 change。現有工作區有他項未提交變更，本輪依目前磁碟程式審查，不把它們當本輪修改。

「現況」指已讀 production／tests 或本輪直接探查；「本案選擇」是待 Planning Review 的設計建議；「待實作證明」不能因 strict validation 通過而視為已完成。此區分適用本文所有結論。

## 結論與四項發現

| 問題 | 現況／原矛盾 | 本案選擇與理由 |
| --- | --- | --- |
| 1 設定意圖與工程資格 | Main 可保存暫時不一致，group contract 在驗證／計算檢查全部資格；原 planning 除材料外首次嚴格 gate 沒有 Domain 強制依據 | 採 B「允許失效設定」。A 身分／來源及 B 組合安全阻擋，C 可保存；同狀態不因首次／後續而有兩套資格。保留計算 Hard Constraints |
| 2 占用 | 原 planning 同時寫「可唯一解析端保留」及「orphan 不猜占」。既有支撐確實採單端保留，不能假稱已有圍令同一契約 | 圍令採完整兩端 bind 才占用；unresolved 整組無占用。把 active／invalid／unresolved／changed-content／排除／draft／quarantine 分清。這是本案明列產品選擇，不改支撐 |
| 3 借權 | 現有 source metadata 與 refresh 可表達 own face／axis、撤權及再重驗；但 resolver 不知道 current manual partner／operation，僅 metadata／suppression 不足以防錯伙伴 | 使用既有真實證據＋operation-local immutable context；新增 runtime guard，不新增持久工程 owner、假 contact 或容差。完整第三支生命週期仍須 Gate A 實作證明 |
| 4 版本／保存 | Project 層 deep-copy 可保留 JSON；Review 有 result 時 debug 重建會掉未接管新欄。只有「optional」不足以成立安全性 | 採 A 的具名 owner 擴充，保留 v2 為有條件策略；必須補新 owner 全分支往返與 unknown 鎖寫、通過 Gate B。沒有泛用未知 extension passthrough，舊 Review 編輯有資料遺失限制 |

不選嚴格建立的理由不是放寬工程：一筆格式合法的 G 意圖本來就可以在 Main 暫時不一致；非對稱的首次 UI gate 是產品選擇。只有材料晚驗在現主規格被明文強調，不能反推其他條件一律必須在 DXF 新增時阻擋。新 UI 仍不能新增不成立的來源或不安全權限。

## 現況程式與最接近測試

| 證據 | 程式／測試 | 實際支持的結論與限制 |
| --- | --- | --- |
| E1 共同資格 | `bracing_optimizer/application/waler_group_contract.py:64`（checks 約 87～126）、`project_validation.py:547` | groups 只有完整合法者；issues 含 geometry、axis、direction、length、elevation、material、pending、both-connected。這是資格查詢，不是「禁止保存所有無效 G」的 persistence gate |
| E2 Main 暫時失效 | `engineering_draft.py:34`；`tests/test_double_waler_groups.py` 的 intrinsic_draft、formal_reverse、raw_length、effective_spec tests；`docs/DOMAIN.md:431` 及主 spec「正式分組」「後期驗證」 | 輸入／歷史可保留，驗證與計算拒絕不一致；沒有 DXF manual Waler 首次嚴格建立的現成 Domain rule |
| E3 計算／採用 gate | `solver_input_builder.py:701`、`optimize_waler_pair.py:50`、`waler_solve_scope.py:79`、`double_waler_results.py:64`、同檔歷史選用 gate 約 87～103 | builder、pair context、scope、global adoption／history selection 都重讀當前 group contract；不能只靠 UI assessment 放行 |
| E4 真實關係 | `waler_connection_facts.py:35`、`tests/test_double_waler_groups.py` pending／both-connected tests | formal references 與 traceable corner contributions，pending 保留；空 forbidden points 不能證明無連接 |
| E5 原證據 | `dxf_import/double_waler_models.py:17`、`double_waler_adapter.py:23`、`waler_identity.py:60` | metadata 有 assembly／兩 child subjects／own source axis／faces／usage；assembly hash 來自真實 handles、usage、geometry。不能建立任意人工 pair metadata |
| E6 衍生權限 | `double_waler_contacts.py:62`、`double_waler_contact_refresh.py:16`、`models.py:355` 起；`tests/test_double_waler_contacts.py` | resolver 看 assembly、兩 slots、suppression；refresh 從物理來源重建，paired_axis 非 contact。metadata 可用但不足以代表目前 configured pair／revision；new context 尚未實作 |
| E7 草稿與隔離 | `review_workflow.py:1594` 起；prepared copy 約 1728～1741；`tests/test_double_waler_settings.py`、`test_dxf_manual_double_support.py` | 有共同 draft、baseline、fingerprint、prepared-copy commit 及 failure tests。shallow copy 不能代替新 mutable context 的隔離測試 |
| E8 支撐參照模式 | `support_pairing.py:45,60,83,187`；`test_dxf_manual_double_support.py:148,471` | unknown／corrupt JSON 結構可保留；現支撐 orphan 單端仍占用（test 明驗 HS1）。這不是新圍令整組 unresolved 不占用已成立的證據 |
| E9 保存 | `review_workflow.py:3155`、`models.py:1703` 起；`project_service.py:456,513`；`project_persistence.py:249,378,808` | Review 有 result 重建 debug dict，只有 owner 接回的 optional blocks 保留；Completed DTO／payload deep-copy DXF state；外層保留既有 atomic save |

工程 gate 的檔案只閱讀，沒有修改；不呼叫 Solver 搜尋來驗證文件。

## 資格分類與逐項回答（問題一）

| 分類 | 具體條件 | 建立／占用／效果 |
| --- | --- | --- |
| A 身分／來源 Blocking | 相同實體、非法 reference、任意文字／非 Waler、不存在／非唯一來源、隱藏 parent、已排除來源 | 新增拒絕；舊 unresolved 紀錄可保留／移除，不占目前構件 |
| B 組合 Blocking | 被其他設定占用、已確定兩支均有正式關係、跨來源欠獨立合法工程線、非原證據伙伴借權 | 新增拒絕，不能靠保留意圖虛構權限 |
| C 後期失效 | 獨立安全來源線已成立但長差、高程、平行／方向、材料或 pending 共同條件不合 | 可以新增／套用／Pause；完整綁定占用兩支，顯示待驗證，不得共同計算或新採用 |

補充：

1. 本輪選 B，理由見 E1／E2。Main 的失效可保存與本案意圖分層相容；不宣稱這是唯一可能產品方案。
2. 材料不一致與長差／方向等本身都不產生假 geometry，原新增時差別是 planning 選擇；本次移除該不一致。
3. 高程／pending 若牽涉原 child 借權安全，無法建立合法 own line 時屬 B；不能一概當 C。
4. 已提交後變成 B 問題（工程線失效或雙側關係等），仍保留原意圖為 invalid_but_bound，但不因此允許新增另一個同樣 B 不成立的 pair。
5. C 不合不一定能完成 DXF 匯入。原缺高程、工程線或 blocking gate 不變；可暫停保存，不能靠本 UI 繞過匯入資格。若原匯入條件都成立且只共同計算資格不符，保留 G 交 Main 驗證。
6. 真正會污染工程的是未證來源、把 stale paired line 當獨立 line、pending 視為零連接、沿用錯伙伴 grant、跳過計算／採用 gate；單純保留安全但長差／方向不合的意圖不等於這些效果。
7. `invalid_but_bound` 不產生共同計算／新結果，不刪獨立真實連接；原同組 source proof 若仍安全，材料 C 不必單獨撤掉已有 own line。own-line authority 與共同計算資格分開，不籠統說「失效完全沒有任何工程資訊」。

## 占用狀態表（問題二）

| 狀態 | 是否占用 | G／借權 | 顯示／移除 |
| --- | --- | --- | --- |
| active | 兩支 | 有 G；權限另驗 | 已設定，可移除 |
| invalid_but_bound | 兩支，兩來源都唯一 | 有 G／不可共同求解；grant 另按 proof 撤回或保留 | 已設定但共同配置待驗證／目前失效，可移除 |
| unresolved_reference | 否，包括只有一端可解析 | 不猜 G、無 pair grant | 來源待確認，按保存 key 移除 |
| changed_content_requires_review | 否 | 無 G／grant | 來源待確認，選目前兩支明確重建；原紀錄須明確消解 |
| excluded_auto | 否 | 無 auto 組；不壓掉 manual | 自動已排除，可人工新增同組 |
| draft_added | 草稿內兩支 | 只預覽，不改 live | 待套用 |
| draft_removed | 草稿內釋放 | live 至提交前維持 | 待套用，可同草稿改配 |
| quarantined_conflict | 否 | block 無 pair effects，不自動 fallback | 保留 raw／診斷，鎖圍令修改及靜默 Complete |

採整組 bind 是為避免只看到 A 就把來源意義未明的 A/B 當目前正式占用；使用者本輪已明列 unresolved 不猜占任何目前實體的驗收要求。此選擇取代原 design 的「可識別端保留」；原支撐單端政策不改。當 unresolved 的 B 回來與現 A/C 衝突，重新 projection 必須 quarantine，不任選先到者。

未知／corrupt／conflict 保守鎖整份圍令 block，不做只清壞 entries 的部分提交。其他 Review 或支撐頁在 raw 不變時可照常原子套用／保存；完整資料不明就不完成匯入。serializer 不重新做 runtime 占用，使用同一意圖資料並由 binder 在目前來源下投影；不可把 derived state 另存為第三 truth。

## 權限 key 與完整生命週期（問題三）

operation-local key：

`(source_fingerprint, source_geometry/policy/tolerances signature, auto_assembly, parent_handles, usage, (child_A_subject, child_B_subject), evidence_type, own_faces/axes, current_terminal_or_zero_pending_proof, configured_source_pair, origin, manual/exclusion/source_availability_signature, result_snapshot/facts_signature, review_revision, operation_token)`

paired_face 還需 owner 當前唯一 terminal／side normal／partner own face；paired_axis 必須無有效且無 pending 關係。既有 metadata 提供原幾何證據，result／Workflow 提供 operation facts；不缺新的持久 source 欄位，但缺「精確目前設定＋context」的 runtime 檢查。用 private projection 即可設計，不需 joined owner。若實作時發現既有 facts 無法重建某 proof，Stop Gate A 要求停止列出實際缺資料，不自行補造。

| 生命週期 | 現況可證明／本案必要結果 |
| --- | --- |
| W1/W2 auto | 現測一支 automatic、另一支 paired_face；兩 child 身分保留 |
| 排除 W1/W2 | 現測 near 獨立 face 保留，far grant 撤回而 unavailable |
| 同組人工重建 | 原證據恢復 primitive 在 private copy 可重驗出 paired_face；正式 manual API 尚不存在，需新 configured-pair guard |
| 再移除 W1/W2 | 現 private primitive 可再次撤權；新操作須保留普通 exclusion |
| W1/W3 | 現 API 未實作，不能聲稱已通過；規格結果為先撤 W2 grant，兩支獨立合法才可新增，否則 B 拒絕 |
| 再回 W1/W2 | 先移除其他占用，對新 context 全重驗；舊 token 無效 |
| failure／rollback | 現 tests 有 prepared-copy failure 基線；新 grant 及 cache 的晚期失敗隔離仍需 Gate A／Task 3 實測 |

本輪未把 clearing suppression 當新功能方案；探查僅用它測現有證據 primitive。正式設計保留 auto exclusion，由 manual effective pair context 重驗。不得在 assessment 改 live suppression、metadata 或 result。

## Review v2 保存證據與選擇（問題四）

1. **是否已有 optional 模式？** 有具名 owner 模式（manual support、double source state、split 等），沒有「任意未知 root key 必定往返」契約。選 A 僅指沿此模式新增明確 owner。
2. **缺新 block？** 目標為空意圖；現人工支撐的 missing parser 及 test 有同模式證據，新 parser 仍待 Task 1／5 實作。
3. **未知版本？** 必須保留完整 JSON block，不保證原 bytes。既有支撐 `json.dumps/loads` 為結構保留；新程式必須以 raw lock 阻部分覆寫。
4. **其他 Review 修改後保存？** 現有新 block 會掉，已實測。新 owner 要在所有 serialize 分支接回，Gate B 才能判定安全。
5. **損壞單筆？** 保留整個 block，標 entries 原位置與原因，不把可解析半份回寫。不可默丟壞資料。
6. **A/B、A/C？** 保留全部 definitions；目前 binder 確認完整綁定衝突後 quarantine，不按排序挑 winner。serializer 不獨立用 handles 猜當前 bind。
7. **Completed Open／Save？** 本輪以 recognition／pair refresh 被 patch 成 throw 的 probe 驗證 hydrate＋payload build 不呼叫兩者，rows 與新 marker JSON 都保留。正式存檔交易由既有 atomic tests 支持；新設定的全流程 fixture 仍需 Task 5。
8. **atomic failure？** 本輪兩個既有檔案回滾測試通過，無需新 transaction。
9. **舊程式再存？** 未進 Review 的 Completed 路徑目前可結構保留；進 Review 有 result 再保存會刪新 key。不保證舊程式可安全編輯新 Review。外層 v2 數字本身也沒有可靠 future-version 阻擋，僅改 2→3 不能解決舊 reader 行為。

結論：可以規劃維持 v2，安全來自「新 owner 明確保留＋鎖寫＋測試」，不是 optional 或版本數字。新 owner 尚未完成，不能回報目前已具新區塊安全保留功能。若 Gate B 無法證明，停止提出安全版本／容器替代方案；本輪沒有證據要求新增一般 migration 或改 Project schema。

## 執行紀錄

### 80 項既有測試

實際命令（2026-11-25）：

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_double_waler_groups tests.test_double_waler_contacts tests.test_double_waler_settings tests.test_double_waler_schema tests.test_dxf_manual_double_support tests.test_project_persistence.ProjectPersistenceTests.test_source_exclusion_state_round_trips_without_schema_change_or_dxf_write tests.test_project_persistence.ProjectPersistenceTests.test_json_failure_after_dxf_replace_rolls_back_both_files tests.test_project_persistence.ProjectPersistenceTests.test_json_staging_failure_never_replaces_the_managed_copy tests.test_project_service.ProjectServiceTests.test_hydrate_project_builds_models_without_aliasing_payload -v
```

結果：`Ran 80 tests in 2.437s / OK`。全部是現有 tests，沒有新增／修改測試；不代表新 manual Waler 已實作或 Stop Gate 已通過。

### Probe P1：未知區塊及 Completed 邊界

用 `tests.test_dxf_manual_double_support.drawing/workflow` 建立 private fixture，fingerprint 設 64 個 A，serialize 後加：

```json
{"double_waler_settings":{"format_version":99,"manual_pairs":[null,{"opaque":["keep",{"x":1.25}]}],"excluded_auto_pairs":[]}}
```

以同 fingerprint、`initial_world_result=result`、`resume_review=True` 新建現行 Workflow；確認 initial_state 仍有 marker，再 serialize。結果：

```text
current_review_v2_unknown_block_retained_after_result_rebuild= False
completed_hydrate_and_payload_keep_unknown_json_structure_and_rows= True
json_byte_format_preservation_guaranteed= False
```

Completed probe 用現有 `payload(state)` 改 schema=6、workflow=COMPLETED，依序 prepare_for_load→hydrate_project→build_project_payload；期間 patch `DXFImporter.convert` 與 `refresh_double_waler_contacts` 成 AssertionError，沒有被觸發。比對 marker 的 JSON 結構及 input_data 完全相等。這不是對未實作的新 parser 的測試，也不是完整 GUI Open／Save。

### Probe P2：原 child 權限 primitive

沿 `DoubleWalerParentLifecycleTests` 原 fixture，先 deepcopy live，僅對 `dataclasses.replace` 的 private result 使用現有 refresh：

```text
auto:                     [(0, automatic, True), (1, paired_face, True)]
excluded:                 [(0, automatic, True), (1, automatic, False)]
private_evidence_restore: [(0, automatic, True), (1, paired_face, True)]
removed_again:            [(0, automatic, True), (1, automatic, False)]
live_unchanged=True
manual_W1_W3_api_exists=False
complete_manual_lifecycle_NOT_proven=True
```

每列為 slot／authority／has_available_layout_line。恢復 primitive 只是 private state 暫不 suppressed 再重驗，原 live 完全不變、subjects 相同；正式方案不能靠清除 auto exclusion 授權，須接 D2 新 context。fixture temporary files 依現有 cleanup 清除，未改 production／tests。

## 一致性對照與 Stop Gates

| 原缺口 | 本次修訂 | 必要驗收 |
| --- | --- | --- |
| 首次 strict 除材料例外 | proposal、design D1、設定／shared-layout delta 統一 B | 同 C 首次與後續意圖可保存；正式計算仍拒絕 |
| orphan 單端描述不一 | 完整 occupancy table，兩端 bind 才占用 | invalid A/B 阻 A/C；unresolved 全不占；來源恢復衝突無 winner |
| 借權只說「原來源」 | 完整 proof key、撤權順序、第三支反例 | Task 2 後 Gate A；Task 3 補真正 late commit failure |
| v2 optional 當安全 | explicit owner、raw whole-block quarantine、舊 reader 限制 | Task 5 後 Gate B |
| G 當穩定編號風險 | 顯示 delta 與 D4 明訂 snapshot 可重排 | 新增較早 pair 後 G 變，source pair 不變 |
| 任務無硬停止邊界 | tasks 新增 Gate A／B 與對應 evidence 任務 | 未有實際證據不得進後組，所有 checkbox 未勾選 |

Stop Gate A：原 child 同組恢復／跨來源不借權／第三支無殘留／assessment 唯讀／private late failure 隔離／無新容差、假 contact 或 joined owner。未通過不進 Task 3。

Stop Gate B：舊 Review 可讀、新 block 全分支往返、unknown 結構保留及鎖寫、corrupt／conflict 無半組、changed-content 無效果、Completed 不重建、atomic save、維持 v2 的實際 serializer 證據。未通過不進 Task 6。

本輪修改：proposal、design、三份 delta specs、tasks，以及新增本 planning-review。全部是同一 change 的 planning。

檢查結果：`openspec validate add-manual-double-waler-settings --strict` 通過，所有 26 個 implementation checkbox 均為未勾選。另以檔案內容雜湊核對本 change 以外 1,644 個受版本控制檔案（排除 tmp、assets、picture、project_cases），修改前後 digest 相同：`cde4bc0fe5d1ba9d8a9da8e32f8111f8c51a7b0d2791c0e00d87f034c5e6fcf2`。production、tests、main specs、長期 docs 與其他 tracked change 沒有本輪內容變更；既有工作區變更保留。所有寫入命令均只指向本 change 的七份 Markdown；未執行 Apply／sync／archive 或 Git state-changing 操作。

## Planning readiness

四項問題已有明確 review 建議，沒有需要現在中斷詢問的產品問題；方案 B 及整組 unresolved 不占用以本文明列，等 Planning Review，不宣稱使用者已核准新契約。

規劃文件已可供 Planning Review，結構上可支援日後從 Task 1 開始實作；本輪依使用者要求停在 review，沒有 Apply 授權。Planning Review 通過後可開始受 Gate 限制的實作，Gate A／B 是進 Task 3／6 的條件，不是開始 Task 1 前必須完成的新功能證明。兩 Gate 尚未通過，不能宣稱已可無限制 Apply 或交付功能。strict validation 只檢查文件結構，不能替代工程驗證。
