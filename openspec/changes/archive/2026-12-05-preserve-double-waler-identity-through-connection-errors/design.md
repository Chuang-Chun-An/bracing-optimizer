# Design

## 閱讀導航

- **P0 現在必讀**：D1「建立單一 pair relationship assessment」、D2「原組 proof 與完成資格分流」、D3「直接與伙伴連動錯誤投影」。
- **P1 實作前閱讀**：D4「生命週期與交易一致性」、D6「正常實圖與受控錯誤分別驗收」、Architecture Alignment，以及兩份 delta spec 的全部 scenarios。
- **P2 需要時再讀**：D5「診斷文字與 UI」、風險與 rejected alternatives；Solver 搜尋、CornerBrace recognition、persistence migration 可先跳過。

## 方案摘要

歷史案例暴露兩個流程缺口：`ProblemRecord` 只把 CornerBrace error 掛回 CornerBrace，`waler_pair_projection` 又可能以共同 `source_handles` 將 pending 擴大到整組。2026-12-05 重跑已確認正常 Y05 有 76 支正式角撐且角撐 error 為 0，W7／W8 的工程線均正式；本設計修正的是仍會出現的真實錯誤處理路徑，不要求正常 Y05 重現舊錯誤。

本方案在既有 pair assessment boundary 建立一份 immutable、subject-aware 的 relationship assessment，讓 permission qualification、pair detail 與 ReviewItem impact projection 共用。流程如下：

```text
current own source evidence + active dispositions + exact pair
                         |
                         v
             WalerPairRelationshipAssessment
             - pair identity proof
             - per-subject direct relationships
             - pair-scoped unresolved candidates
             - current blocking causes
                         |
              +----------+-----------+
              |                      |
              v                      v
       permission decision     Review problem impacts
       preserve/revoke line    direct / partner / unresolved
              |                      |
              +----------+-----------+
                         v
           final qualification + pair detail + preview
```

## 決策對照

| Decision | 影響 spec | 對應 tasks |
| --- | --- | --- |
| D1 單一 subject-aware assessment | 兩份 spec 的 single structured projection requirements | 1.1～1.5、2.1～2.3 |
| D2 原組 proof 與完成資格分流 | `dxf-double-waler-settings` 兩個 requirements | 2.1～2.5 |
| D3 直接／伙伴連動錯誤 | `dxf-review-engineering-data-presentation` requirement | 3.1～3.5 |
| D4 operation-local 重算、無持久化 | 修正後恢復、解除／改配 scenarios | 4.1～4.5 |
| D5 原因文字由 typed impact 格式化 | W7/W8 詳細資訊與非配對隔離 scenarios | 3.2～3.5 |
| D6 正常實圖與受控錯誤雙軌驗收 | 正常 Y05、落選調查、未解範圍與模板路由 scenarios | 4.4～4.5、5.2～5.4 |

## Context

動機見 [proposal.md](proposal.md)「Why」。目前關鍵 owner 與限制如下：

- `waler_pair_projection.prepare_waler_pair_settings()` 已是雙端 bind、qualification、permission 與 occupancy 的 operation-local owner；它會先在 private result 撤回舊 grant，再重建 scoped contacts。
- `double_waler_contact_refresh` 以 topology issues 的 `competing_waler_source_handles` 建立 pending roots；原同源兩 child 共用 handle 時，root-level 判斷無法區分 W7 與 W8。
- `waler_connection_facts` 已能從正式 references 與 traceable CornerBrace contributions 產生 per-Waler direct／pending facts。
- 上述正式 rows／contributions 並不涵蓋全部未正式化角撐；`constraint_sources` 的一般自動角撐也不保證有明確 `target_waler_id`，人工 repair provenance 才能另外保存精確對象。因此不能以空 target 或空 references 作完整零連接證明。
- 新的本體選擇以 `_corner_brace_body_dispositions` 區分成功單位落選與真正 blocker；`corner_brace_blocking_admissions()` 已封裝其保守過濾規則。模板重用則保存當次本體及當地關係，不能把全部舊 hypotheses 當成仍有效構件。
- `validation.build_problem_records()` 與 `build_review_items()` 採 component-oriented mapping；CornerBrace message 沒有 Waler `member_ids`，因此 Waler 不會變紅。
- `dialog._member_issue_levels()` 只消費 `ReviewItem.presentation_category`；Presentation 不應新增工程推理。
- Pair 身分、permission 與顯示都必須在 current result／revision／settings／source context 下重算，不得新增 persisted validity 或 cached partner error。

## Goals / Non-Goals

**Goals:**

- 以 child subject 而非共同 root handle 判斷關係直接影響哪支 Waler。
- 在完整原同源 proof 下，保留 pair 身分與無連接側的原組工程線，同時保留 completion／calculation blocker。
- 由同一 assessment 產生 W7 direct error、W8 partner-propagated error、pair detail 與 permission decision。
- 真正涉及兩支、只能定位 root、解除或改配時維持 fail closed。

**Non-Goals:**

- 不改 CornerBrace recognition、repair、severity 或正式 contribution admission。
- 不建立通用 relationship graph 或把任意相鄰構件都做錯誤傳播。
- 不改 Solver input、搜尋、評分或允許 blocker 未解時求解。
- 不新增 wire format、Project row、Review state 或資料庫欄位。

## Decisions

### D1：建立單一 subject-aware `WalerPairRelationshipAssessment`

在 DXF pair/application boundary 新增最小 immutable assessment（實際類名可依既有命名調整），至少包含：

- pair reference／目前 member IDs 與 child subject identities；
- `identity_proof_state`：原 assembly、兩 subjects、configured pair、policy、fingerprint／operation 是否完整；
- 每支 `direct_relationships`：formal 與 pending，保留 role、member/source key 及可追溯 target subject；
- `pair_unresolved_relationships`：候選涵蓋兩支或只能定位共同 root 的關係；
- `completion_blocked` 與具名 reasons；
- `permission_effect`：preserve original-pair grant、revoke 或 unavailable；
- `review_impacts`：direct／partner-propagated，包含 cause member、affected member、role、source key 與 severity。

assessment 由目前 result、configured pair、正式 connection facts、有效未解本體的當地 relationship evidence 與 operation scope 純推導；`waler_pair_projection` 是協調 owner，純證據 helper 可置於既有非 UI 模組，避免 refresh 反向 import 協調器形成 cycle。`waler_pair_view`、ReviewItem projection 與 permission refresh 消費同次 prepared assessment，不各自猜測。

**證據篩選及 target 邊界：**

1. 沿用 `corner_brace_blocking_admissions()` 與 current disposition，先排除已證明成功單位的非阻擋落選。不得自行用 code／root 成功旗標批次刪 blocker。
2. 正式連接從 current references／connections 取得；未正式化角撐從目前有效本體／blocking admission 的結構化 relationship candidates、修補 provenance 等取得精確 target。每筆 impact 保留 current body/unit identity、原因與 child subject 的 trace。
3. 有確定 W7 subject 且 current evidence 能排除 W8 時，才形成 W7-only 關係；候選含兩支、只有共同 root、候選覆蓋不完整或沒有 target 時保留 `unknown/pair-unresolved`，不可把沒有記到 W8 當成零連接。
4. 若 apply 時已啟用省略端部／Ownership 的模板路由，只讀該路由目前有效的本體與當地關係／來源證據；`not_run` 既不是 blocker，也不是零關係 proof。不得複製 template prototype 的 target 或要求補跑 Ownership 來滿足本 change。

**避免工程線與證據互相證明：**

先在 private prepare 撤回舊 grant，使用 current source 自身可驗證的 geometry、own face／axis 與當地 relationship facts 建立關係範圍，再依此重驗 exact 原組 grant。不能把上一輪 paired 工程線、先前吸附端點或只有該 grant 才成立的 topology 當成零連接的獨立證據。缺少此類來源證據時維持 unknown。Grant 重算後可用 immutable replace 補齊目前 line／group qualification 與 impacts，但後段結果不可回頭放寬前段 target／零連接證明。實作須以撤權前後順序與多次重算測試證明結果不靠舊 grant 自我成立，不引入未受控迭代。

理由：現行 root-level pending 與 component-only ReviewItem 是兩個不一致真相。單一 assessment 可讓「為何保留工程線」與「為何兩支仍紅」使用完全相同的 subject evidence。

拒絕方案：

- 只在 `validation.py` 把 CornerBrace error 複製到所有同 handle Waler：會再次污染兩個 child，且無法支持 permission decision。
- 在 `dialog.py` 看到 pair 後臨時改顏色：Presentation 會擁有工程規則，詳細資訊、列表與預覽容易漂移。
- 建立全域關係圖：本次只需 pair-scoped impact，範圍與風險過大。

### D2：原組身分／工程線 proof 與完成資格分流

對原同源 auto pair，permission decision 採三段式：

1. **先驗原組 proof**：assembly、兩 child subjects、configured pair、own face／axis、source fingerprint、policy、result／revision／operation context 必須全部 current。
2. **再看 subject 關係範圍**：只有 D1 證據確定 blocker 只落在 W7、能排除 W8 的 formal／pending direct relationship，且沒有 pair-unresolved candidate，W8 才可重建原組 grant；單純空引用不滿足此條件。
3. **完成資格仍失敗**：任何 W7 direct blocker 都使 pair `completion_blocked=True`，Application/Main/Solver gate 不得因 grant 保留而通過。

`has_available_layout_line` 不改定義；改的是是否有資格保留／重建原組提供的正式 `paired_face` 或 `paired_axis`。不得用 `automatic + provisional` 假裝工程線有效。

現有 `WalerPairPermissionProof.zero_pending` 與 root-level issue 判斷必須一併核對。新的 proof 必須具名說明「本 own subject 沒有 pending、伙伴有 blocker」，不能在整組仍有 pending 時把原本代表全組的布林值直接改成 true；facts signature 也必須涵蓋 D1 的有效／落選處置與精確關係範圍。

若任何 pending 候選包含 W8、只能定位共同 root、兩支都有 direct relationship、proof stale／缺失、解除或改配第三支，assessment 必須回到既有 fail-closed 路徑並撤回不再能證明的 grant。

理由：工程線是完整原組幾何 proof 的產物；W7 禁止點是否完成是目前計算資格。兩者相關但不是同一 predicate。

拒絕方案：

- 無條件保留所有 auto pair grant：來源改變或真正歧義時會錯誤授權。
- 只保留 pair label、不保留 W8 正式工程線：仍會產生目前的誤導 B issue，且無法表達完整原組仍有效。
- 允許 blocker 未解時求解：會使用不完整 forbidden points，違反既有工程安全。

### D3：Review problem impact 區分 direct 與 partner-propagated

從 D1 assessment 產生 transient problem impacts，再由既有 `ProblemRecord`／`ReviewItem` pipeline 消費：

- **direct**：affected Waler 就是 relationship target；component 顯示 W7，原因包含角色與原 source/member trace。
- **partner-propagated**：affected Waler 是目前完整 pair 的另一支；cause member 明確為 W7，文字明示 W8 無直接關係（僅在 assessment 證明為空時）。
- direct 與 propagated 都使用 `error`，沿既有 priority 使清單與 preview 標紅。
- 原 CornerBrace error 保留，不被搬移或降級；新增的是影響投影，不是第二份 canonical validation message。

建議 problem codes 使用穩定、可測試的具名值，例如：

- `WALER_DIRECT_RELATIONSHIP_BLOCKED`
- `WALER_PAIR_PARTNER_RELATIONSHIP_BLOCKED`

它們是 derived Review problems，不加入 `DXFImportResult.messages` 作第二份來源錯誤；真正 blocker 仍由 canonical source error／正式 pair qualification 擁有。必須檢查實際 `DXFImportResult.can_import`、`DXFReviewWorkflow.completion_status()` 與正式轉換／計算入口，不可只測 ReviewItem 的 error。若既有完成 adapter 尚未消費所需 qualification，由該非 UI adapter 消費同一 assessment 作實際 gate，不把兩筆 impacts 複製為兩個 canonical errors、不新增持久 blocker 狀態。Apply 驗收必須證明「工程線仍有效、兩支紅字、實際不可完成／共同計算」同時成立。

理由：使用者需要兩支都紅，但兩支的工程意義不同。derived impact 可共享既有 UI 管線而不竄改來源 error。

拒絕方案：

- 複製 canonical `ValidationMessage`：可能重複計數、重複 completion blocker 並污染保存／Resume。
- 對 pair row 單獨上紅、成員仍藍：不符合使用者從工程預覽定位 W7/W8 的需求。
- W8 顯示與 W7 完全相同文字：會誤導 W8 自己有角撐關係。

### D4：每次 lifecycle 都重算，assessment 不持久化

assessment 綁定既有 `WalerPairOperation` 與 source/result/settings/review-state signature。Recognition、設計高程重算、manual repair、source exclusion／restore、pair add/remove、Pause／Resume compatible replay 後，都從目前 facts 重建。

`WalerPairPreparation` 可攜帶 assessment／impacts 作同次 private prepared output；publish 仍替換完整 staged result／projection，且 `require_current()` 驗證 signature。UI cache 若存在，必須綁同一 baseline／draft／revision，套用與完成不得信任 UI cache。

解除或改配時，舊 assessment 不得把 grant 或 propagated error 帶到第三支。No-op、failure、rollback 維持 live result、messages、confirmations、revision 與 cache 不變。

Persistence impact：無 schema migration；不序列化 assessment、impacts、顏色、validity 或 grant cache。舊保存資料由新 reader 依目前來源重算；Completed Project 的純 Open／Save 不觸發 recognition 或改正式 rows。

### D5：診斷文字只格式化 typed impact

`waler_pair_view` 與 Review problem formatter 可依 impact kind／role／cause member 產生白話文字；不得解析既有中文 message。至少呈現：

- W7 direct：`W7 的角撐關係尚未完成辨識，禁止點資料可能不完整。`
- W8 propagated：`雙圍令伙伴 W7 尚有角撐辨識問題；W8 未發現直接連接。`
- 有 blocker 的 pair summary：`已辨識為雙圍令，但共同工程資料尚未完成。`
- 無相關 blocker 的 pair summary：`已辨識為雙圍令。`；再依既有其他共同資格顯示狀態，不固定添加未完成字樣。

若 assessment 不能證明 W8 無直接關係，不得顯示「W8 未發現直接連接」作為排除證明；應顯示關係範圍待釐清的原因並走 fail-closed 狀態。`DOUBLE_WALER_RECOGNIZED` 必須格式化為成功辨識的 info 說明，不能落入「系統無法完成圍令檢核」的泛用失敗文字。

### D6：正常實圖與受控錯誤分別驗收

**已觀察基線：** 2026-12-05 相容性檢查用當時目前程式、v2 預設圖層設定重新辨識官方 Y05 第三層：76 支正式角撐、76 筆角撐連接、CornerBrace messages 為空；來源 `1272` 的 W7 為 `automatic/formal`、W8 為 `paired_face/formal`，兩支 ReviewItem 的最高嚴重度為 info。既有四個 focused test modules 共 42 tests 通過。這證明當時正常辨識與既有測試狀態，並未證明本 change 的 private pair assessment、詳細資訊、完成或 Solver 新行為已驗證；apply 必須另測。

參考固定快照為 `tmp/y05_full_profile_20261205/report.md` 與其 normal World／Review；該報告已明示早於進度回饋的並行修改，不能取代 apply 當時版本。官方 DXF 當時 SHA256 為 `92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec`。Apply 開始記錄當時實際 code／asset hashes、層分類及相關 current policies；若不同，先重新取得對照並列出差異。

驗收分為兩條，不能用其中一條代替另一條：

| 案例 | 要驗證的行為 |
| --- | --- |
| 目前正常 Y05 | 保留 76 formal corners／76 connections 與逐支來源、關係、工程線；W7/W8 不新增本 change 的紅字、誤導失敗文字或 pair blocker。其他來源的全案 error／未確認仍保留，不宣稱整案可匯入。 |
| 受控 W7-only 錯誤 | 從獨立小型 fixture 提供 current active body、真實 blocking cause 與精確 W7 subject／候選排除證據；驗證 W7 direct 紅、W8 partner 紅、原組 proof／W8 line 成立且真正 completion／calculation blocked，修正後恢復。 |
| 反例與新路由 | 成功單位落選不衍生假錯誤；root-only、W8 候選、兩側 direct、stale／changed proof 保守阻擋；若當前模板路由未執行 Ownership，其成功與當地失敗分別處理。 |

受控 fixture 不得修改官方 DXF、既有 saved corpus／golden，也不得只 patch formatter、顏色、單一 pending boolean 或最後 assessment 回傳值。應包含可由既有 pipeline 消費的來源／body／relationship facts；不要求為本 change 重新產生全部角撐 hypotheses。

`skip-corner-brace-template-outline-reanalysis` 是獨立的未完成 change，本次不實作其 shortcut。若它在 apply 前已完成，需讀其已成立 contract，使用當前有效路由驗證；若尚未完成，就以目前模板流程驗收，不能把缺少未來欄位當 blocker，亦不以本 change 測試替其他 change 宣告驗收。

## Architecture Alignment

本 change 沿用既有 Architecture，不修改 dependency direction：

```text
DXF source/topology facts
        |
        v
dxf_import pair assessment owner
        |
        +--> Application group/completion gate
        |
        +--> Review problem impact projection
                    |
                    v
              Presentation render
```

- **DXF/Infrastructure boundary**：保留 source subjects、topology、CornerBrace contribution 與 operation-local proof；不依賴 Tkinter 或 Solver。
- **Application**：既有 `waler_group_contract`／connection facts 仍擁有正式 group readiness；assessment 提供精確 pair scope，不改 Algorithms。
- **Presentation**：只消費 `ReviewItem`／typed detail，不判斷哪支是連接側或是否可保留 grant。
- **Domain/Algorithms**：無修改；300 mm、共同候選、評分與搜尋規則不變。

Single source of truth 是 D1 同次 assessment；當前 CornerBrace body disposition／relationship 仍由既有 recognition owner 提供，assessment 不建立第二份 body winner。Canonical errors 與正式 qualification 提供 blocker truth；completion adapter 與 derived Review impacts 消費相同 assessment，避免紅字與 gate 各自判斷。

Boundary tests 應確認非 UI modules 不依賴 Tk、Presentation 不匯入 recognition private helpers、DXF provenance 不進 Project rows。

## Risks / Trade-offs

- **[Risk] root-only topology issue 無法安全定位 child** → assessment 標為 pair-unresolved 並 fail closed；不得為了 Y05 放寬所有 root pending。
- **[Risk] 把成功單位的舊停止紀錄重新當錯誤** → 重用 current disposition／blocking-admission owner，增加正常實圖與落選不影響 pair 的反例測試。
- **[Risk] 把模板未執行 Ownership 當成失敗或零連接** → 區分 not-run 與當地 relationship failure，按 apply 時已啟用政策消費證據。
- **[Risk] 同一 CornerBrace error 產生多筆 contribution，Waler 問題列表爆量** → review impacts 依 `(pair, affected member, kind, role, canonical source/member key)` 去重；詳細資訊仍可列 trace，不以 display ID 去重。
- **[Risk] grant 保留被誤解為可求解** → `permission_effect` 與 `completion_blocked` 分欄，測試要求 grant preserved 且 Solver/readiness 仍 blocked。
- **[Risk] canonical error 與 derived impact 重複計數** → impacts 不加入 `DXFImportResult.messages`，問題面板可顯示影響但 completion count 仍由 canonical blockers 決定。
- **[Risk] partner error 殘留於解除／改配後** → operation signature 與 lifecycle tests 證明每次重算、不持久化、不沿用舊 partner。
- **[Trade-off] W8 顯示紅字但本身無直接錯誤** →文字與 code 明確標記 partner-propagated；這是使用者要求的整組可見性，而非虛構 direct relation。

## Migration Plan

1. 保存 apply 當時正常 Y05 與 code／source／policy 基線，再加入 typed assessment 與獨立受控 fixtures，證明 normal／direct／partner／ambiguous 與成功單位落選分類。
2. 將 permission denial／preservation 改接 assessment，跑 pair permission、transaction、recovery regressions。
3. 將 Review impacts 接入問題與 preview projection，再更新 pair detail。
4. 正常 Y05 驗證不新增 pair error 且保留來源、formal connections 與工程線；另以 D6 受控錯誤驗證兩支紅、pair 身分／W8 工程線保留、實際 completion／共同計算 blocked 及修正後恢復。
5. 執行 focused、DXF regression、Application group、boundary 與完整相關測試。

Rollback 可整體撤回 assessment consumer，因無 schema migration 或 persisted state；舊檔不需資料轉換。
