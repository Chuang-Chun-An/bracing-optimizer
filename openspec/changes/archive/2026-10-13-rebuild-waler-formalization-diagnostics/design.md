# 圍令正式化診斷重建設計

## 閱讀導航

| 優先級 | 要回答的問題 | 本文件段落 | 可先跳過 |
| --- | --- | --- | --- |
| P0 現在必讀 | 現有程式實際重建哪些state、沒有重建哪些state？ | 「方案摘要」、「白箱確認」 | Persistence細節 |
| P0 現在必讀 | legacy disposition與current rebuild如何分工？ | Decision 1～3 | UI刷新細節 |
| P0 現在必讀 | 何時拒絕mutation、何時提交但保留blocker？ | Decision 4 | Resume細節 |
| P0 現在必讀 | automatic recognition可否覆寫manual result？ | Decision 5 | Fixture細節 |
| P1 實作前閱讀 | A2如何在不改automatic結果下共用terminal規則、建立Brace contact input與support normal？ | 「TD-1已決策：A2」與Decision 2 | Solver全部 |
| P2 需要時再讀 | Resume、restore與相鄰change如何相容？ | Decision 6、相容性與Persistence | 一般display文案 |

實作前另須閱讀`proposal.md`的In／Out of Scope、delta spec兩個完整Requirements及`tasks.md`。涉及overlap或recovery時才需閱讀對應主規格。

## 方案摘要

```text
DXFReviewWorkflow建立staged formalization plan
  → formalize_waler_engineering_line()驗證exact subject並建立manual authority
  → manual adapter把人工線轉為中性terminal relation input
  → 共用pure terminal relation core重建structured terminal facts
  → canonical contact-line projection供Strut／Brace finalization使用
  → 由同一terminal evidence套用unique-first並導出support normal
  → apply／共用pure operations重建幾何connection與association
  → current producers產生仍成立的member／relationship diagnostics
  → bounded legacy disposition只淘汰被manual authority取代的舊Waler outcome
  → plan以同一result投影ProblemRecords／ReviewItems／confirmations／can_import
  → integrity通過後commit；合法blocker可隨formal result提交
```

本change中的「diagnostic subject」是產生Waler envelope／contact-face outcome的exact Waler identity；「related member context」是同一訊息中提供side／terminal evidence的Strut或Brace sources。「legacy disposition」只處理舊producer outcome，不負責產生目前工程診斷。

## 決策對照

| Decision | 影響的spec Requirement／Scenario | 對應task group |
| --- | --- | --- |
| D1. Legacy disposition與current rebuild分流 | 「只解除被人工裁決取代的問題」全部scenarios | 1、3 |
| D2. A2共用pure terminal relation core＋雙adapter | 「正式化後必須原子重建下游結果」的相關構件／topology scenarios | 1、3 |
| D3. 依producer、role、exact subject與cause處置四code | 四code cause矩陣、member-role同code保留 scenarios | 1、3 |
| D4. Integrity failure與合法Review blocker分流 | 「合法blocker可隨正式線提交」、「mutation integrity失敗」scenarios | 4 |
| D5. Manual authority高於後續automatic outcome | manual replay／fresh recognition scenarios | 5 |
| D6. Workflow擁有單一staged truth且不改persistence | candidate／CAD等價、projection、resume與相鄰change scenarios | 4～6 |

## Context

動機與scope見`proposal.md`。本設計以目前production與tests為依據，不把base spec尚未實作的行為誤寫成現況。

## 白箱確認

### 現行正式化呼叫鏈

1. `formalize_waler_engineering_line()`先將exact target Waler設為`formal/manual_repair`。
2. 它呼叫`apply_candidate_point_selection()`；該函式清空並重算Strut／Brace的`from_waler`、`to_waler`、connection messages、component associations、double-support candidates及duplicate messages。
3. `apply_candidate_point_selection()`沒有清除或重建`Strut.terminal_topology_authoritative`及`Strut.terminal_topology`。
4. `replace_waler_engineering_line_diagnostics()`目前只移除`role == "waler"`、allowlisted code且整筆normalized handles完全等於target identity的訊息。
5. `initialize_waler_contact_review()`依重算後`from_waler/to_waler`與member geometry求`support_normal_world`及Brace baseline；它不建立structured terminal topology，也不重跑automatic contact-face selection。
6. `plan_waler_engineering_line_repair()`由staged result建立ProblemRecords、ReviewItems及confirmations；`commit_waler_engineering_line_repair()`以revision／fingerprint／plan等價性重驗後一次替換Workflow state。

### Structured topology的實際producer

- `recognition.py::_resolve_waler_contact_geometry()`呼叫`build_member_terminal_evidence()`，再把結果轉成`StrutTerminalTopology`。
- 同一recognition stage接著呼叫`resolve_waler_contact_faces()`及Brace terminal verdict builder，可能選automatic outer face。
- 因此不能直接在manual formalization重跑整個stage：它可能再次選face，違反manual line是canonical contact face的base spec。
- 目前沒有只接受manual contact line、重建structured topology且不執行automatic face selection的現成入口；TD-1已選A2，將由中性pure terminal relation core與automatic／manual adapters補上此入口，現況仍不得誤述為已有helper。
- `build_brace_terminal_verdicts()`除`TerminalTopologyOutcome`外，還要求`WalerContactOutcome.resolutions[*].selected_face`；manual path若沒有最小canonical contact-line projection，就只能偽造含`side_sign`的automatic resolution或無法重建Brace verdict。
- `support_side_normal()`目前只從`from_waler`／`to_waler`與member line推導方向，不消費`TerminalTopologyOutcome.evidence`，因此不能單獨承擔spec要求的unique-first evidence precedence。
- Recognition期的完整`WalerEnvelopeFacts`保留在private candidate stage，落地後的`DXFImportResult`只保有Waler目前`world_start/world_end`及line candidates；manual Review path不得從顯示label猜回envelope，也不得假設仍持有recognition-time facts。

### 四個allowlisted code的producer／cause矩陣

| Code | Producer與role | Cause | 人工正式線是否取代 |
| --- | --- | --- | --- |
| `WALER_ENVELOPE_AMBIGUOUS` | envelope extraction／`role=waler` | source同時支持多個完整envelope interpretation | 是；人工線直接成為唯一engineering／contact line，但寬度仍按既有規則處理 |
| `WALER_ENVELOPE_UNRESOLVED` | envelope extraction／`role=waler` | source無法證明唯一完整envelope | 是；只取代line/contact authority，不虛構envelope或width |
| `WALER_CONTACT_FACE_AMBIGUOUS` | contact-face resolver／`role=waler` | authoritative side evidence指向兩側，automatic face無法選定 | 是；人工線即contact face，support normal可維持unknown |
| `WALER_CONTACT_FACE_UNRESOLVED` | contact-face resolver／`role=waler` | 沒有可靠side evidence，automatic face無法選定 | 是；人工線即contact face，support normal可維持unknown |
| `WALER_CONTACT_FACE_UNRESOLVED` | terminal topology producer／`role=strut/brace` | member軸退化，或selected Waler identity無法建立provisional交點 | 否；cause屬member terminal，必須由current facts保留或重建 |

`validation.py`只做分類、格式化與Review projection，不是上述四code的工程producer。

### Manual replay現況

`replay_manual_overrides()`先取得fresh recognition result，再對具有`waler_engineering_line_formalized`意圖的exact subject呼叫同一`formalize_waler_engineering_line()`；即使fresh result已是`formal/automatic`，合法saved decision仍可用`allow_automatic_replacement=True`恢復`manual_repair`，現有tests亦鎖定此行為。若人工線本身不合法、exact subject不存在或changed-content recovery不允許轉移，decision進入`needs_review`／`disabled`；這是manual decision validation，不是automatic winner有權否決人工線。

## Goals / Non-Goals

### Goals

- 讓複合Waler contact messages可依exact subject與producer cause安全處置。
- 以人工線重建structured terminal facts、幾何connections及current diagnostics。
- 讓合法current blocker保留，但舊automatic Waler outcome不殘留。
- 維持plan／commit原子性及candidate／CAD／replay一致性。
- 鎖定manual-over-automatic authority。

### Non-Goals

- 不重設automatic contact-face precedence、terminal candidate或overlap規則。
- 不把manual formalization變成automatic recognition fallback。
- 不以完整recognition重跑或清空topology代替manual rebuild。
- 不修改diagnostic identity欄位、display formatter、persistence schema或Solver。

## Decisions

### Decision 1：Legacy disposition與current-state rebuild是兩個不同階段

Current-state rebuild先建立依人工線得到的structured topology、connections、associations及其messages。Legacy disposition只在之後處置人工路徑不會重新呼叫的舊Waler envelope/contact-face outcomes。

不得把「從舊messages刪除四code」稱為diagnostic rebuild，也不得把整份舊message集合原封不動併回結果。可由current producer重新建立的codes必須先移除舊版本再產生目前版本；不會重跑的automatic Waler outcomes才進入D3的bounded disposition。

### Decision 2：以A2共用pure terminal relation core及automatic／manual adapters

Spec要求`Strut.terminal_topology`、Brace terminal verdict與幾何connection使用同一人工contact line。既有`apply_candidate_point_selection()`不足以完成此契約，實作不得只補diagnostic filter。

TD-1已選A2。實作 SHALL 把現有terminal relation判定抽成不依賴`WalerEnvelopeFacts`完整語意的中性pure core，並由兩個adapter提供輸入：

- **Automatic adapter**：由既有source-supported envelope／provisional facts建立中性relation geometry；抽取前後的terminal evidence、issues、排序與後續automatic face selection輸入必須observable-equivalent。
- **Manual Review adapter**：只從staged `DXFImportResult`建立中性relation geometry。Exact target以人工有限contact line作relation segment；其他active Walers使用各自目前有限`world_start/world_end` canonical line。不得解析label、從`line_candidates`猜回envelope，亦不得把人工線偽裝成envelope、虛構width或改寫source provenance。

共用core擁有terminal candidate資格、tolerances、selected identity、direct relation、unique／competing判斷與Brace axis-extension規則，並產生與目前`TerminalTopologyOutcome`／`StrutTerminalTopology`相容的evidence、issues及member diagnostics。Manual path在core之後直接把人工線視為canonical contact face，不呼叫`resolve_waler_contact_faces()`，也不得因target已formal而替competing identity選winner。

Manual Review rebuild只替換受影響member的structured facts。受影響集合由下列任一條件決定：既有topology或`from_waler`／`to_waler`引用target exact identity，或該member依既有candidate tolerance可與新人工線形成direct／Brace extension candidate。每個受影響terminal仍須對全部active Waler canonical lines執行既有competition規則；不在集合內的member topology必須byte-for-byte保留，避免因單一Waler正式化改寫不相關結果。

Brace finalization使用獨立的最小**canonical contact-line projection**，其資料只包含exact Waler identity與有限selected contact line：

- automatic path由既有`WalerContactOutcome.resolutions`投影，不改contact selection；
- manual path對target投影人工線，對其他`contact_face_state == "formal"`的Waler投影其目前canonical line；provisional Waler不建立formal contact entry；
- Brace verdict的pure core消費此projection與topology，不要求manual path偽造`side_sign`、supporting evidence或automatic `WalerContactResolution`。

Manual target的`support_normal_world`由同一份重建後terminal evidence經pure unique-first reducer產生：先使用target的可靠`UNIQUE` evidence；只有完全沒有可靠unique evidence才使用可靠`COMPETING` evidence；所選evidence的authoritative member bodies若同側則回傳該側normal，兩側衝突或無可靠evidence則回傳`None`。此reducer應抽取／重用automatic contact resolver既有side分類primitive，避免第二套方向規則。`initialize_waler_contact_review()`須接收或消費此已計算結果，manual target不得再由`from_waler`／`to_waler`另算第二份normal；其他未受影響Waler維持既有初始化行為。

此抽取是行為保持不變的內部重構，不授權修改automatic recognition規則。若characterization顯示A2無法在保持automatic observable result等價下成立，實作必須停止回報Spec／code衝突，不得自行改採獨立manual resolver。

### Decision 3：四code依producer、role、exact subject與cause處置

Disposition helper接收current staged active Walers、target exact identity與message。只有同時符合下列條件才可淘汰legacy message：

1. code是四種allowlisted code之一；
2. `role == "waler"`；
3. message可由active Waler完整identity subset唯一歸屬一支Waler；
4. 唯一subject就是target exact identity；
5. 該producer cause屬D3矩陣中被manual line取代的automatic envelope/contact outcome。

零候選、多候選、空identity、member role、非allowlisted code或cause不能證實時保留或使integrity validation失敗。不得用單一handle intersection，也不得改寫存活message的severity、code、role、text、`source_handles`或`member_ids`。

### Decision 4：Mutation integrity failure與合法Review blocker分流

以下屬mutation integrity failure，整份plan不得commit：

- target exact identity不唯一／不存在、人工線或候選輸入不合法；
- revision、fingerprint、subject或plan equivalence stale；
- A2共用core或任一adapter拋出例外、回傳結構不完整，或新topology與採用線不一致；
- ProblemRecord／ReviewItem／confirmation projection無法從同一staged result完成。

以下屬合法current Review blocker，不取消已驗證的manual formal line：

- terminal identity仍ambiguous；
- overlap competition仍成立；
- member依人工線重建後仍未連接、association失敗或其他既有工程問題；
- support normal為unknown，並在後續contact adjustment以既有code阻擋。

合法blocker隨staged result提交，使Review保留formal Waler但`can_import == false`。這不是partial failure，而是current engineering truth。

### Decision 5：Manual formalization是exact subject的最高contact-line authority

只要explicit decision的exact subject、fingerprint／lifecycle及人工線validation仍有效，manual line最後套用並維持`engineering_line_authority == "manual_repair"`。後續automatic recognition可建立fresh source/member baseline，但不得：

- 為同一Waler另選envelope outer face；
- 因automatic outcome不同而否決或覆寫人工線；
- 因`support_normal_world` unknown撤銷formal contact face；
- 用manual line替terminal identity competition選winner。

Changed-content compatible recovery依base spec不轉移authority；非法或無法重驗的manual decision進入needs-review／disabled。這兩項是安全邊界，不是automatic precedence。

### Decision 6：Workflow plan擁有唯一staged truth

`plan_waler_engineering_line_repair()`須以單一`staged_world`建立projected result、ProblemRecords、ReviewItems、confirmations及completion truth。commit只在重驗成功後一次採用plan。Dialog只在commit後取得snapshot，不新增UI-side message hiding。

Candidate與CAD共用同一formalization／topology／diagnostic operation，只保留既有provenance差異。same-fingerprint Resume、exact source restore及合法manual replay也呼叫同一路徑。

## 元件責任與資料流

| 元件 | 本案責任 | 明確禁止 |
| --- | --- | --- |
| `waler_engineering_line_repair.py` | exact target validation、manual authority、bounded legacy disposition | 不自行選identity winner、不以code-only刪除 |
| A2共用pure terminal relation core | 統一terminal candidate、tolerance、selected identity、ambiguity與Brace extension規則 | 不依賴UI、不選contact face、不承載envelope／width語意 |
| Automatic adapter | 將既有envelope／provisional facts轉為中性relation input並保持observable result等價 | 不藉抽取改變automatic規則 |
| Manual Review adapter | 從staged result的current canonical lines建立受影響member的中性relation input | 不猜回envelope、不選automatic face、不改不相關topology |
| Canonical contact-line projection／Brace verdict core | 以identity＋finite contact line完成Strut／Brace terminal finalization | 不要求manual path偽造automatic resolution或side sign |
| Unique-first support-normal reducer | 由同一份terminal evidence導出manual target normal | 不從`from_waler`／`to_waler`建立第二份manual truth |
| `candidate_points.py` | 幾何connections、associations及其current messages | 不宣稱既有函式已重建structured topology |
| `review_workflow.py` | plan、projection、revalidation及atomic commit | 不局部patch live messages |
| `validation.py` | 從canonical result建立ProblemRecords／ReviewItems | 不做legacy message刪除或幾何winner推導 |
| replay／restore | fresh baseline後重用同一formalization operation | 不重播stale diagnostics、不讓automatic覆寫manual |

依賴方向維持：

```text
DXF Presentation
  → DXFReviewWorkflow
    → Waler formalization / pure terminal and candidate operations
      → DXF models / geometry
```

## Architecture Alignment

本change沿用現有Architecture。Workflow仍是live Review state owner；manual terminal resolver與diagnostic disposition必須是不依賴Tkinter的pure operation；Presentation只顯示snapshot。沒有新增第二份diagnostic truth或跨層依賴。

## Backward Compatibility與Persistence

- Review state與Project shape不變，無migration。
- Legacy一般geometry override沒有`waler_engineering_line_formalized`意圖時不得取得manual authority。
- Same-fingerprint／exact-source replay可恢復合法manual decision；changed-content recovery不轉移。
- legacy facts不足以安全重建時進入needs-review／disabled或integrity failure，不猜測清除。

## 與相鄰change的相容性

`enrich-dxf-review-diagnostic-details`凍結display change前後message identity與序列；本change改的是另一個mutation之後哪些canonical messages應存在。整合時：

- 存活message的`severity`、`code`、`role`、`source_handles`及`member_ids`不得改寫；
- formalization前後message existence可依本change改變；
- 不回退其formatter、中文display或90-code catalog；
- 不解析message字串取得subject。

## Rejected Alternatives

- **任一handle相交就刪除**：會誤清多Waler／member問題。
- **只擴大filter、不重建topology**：仍留下formal geometry與stale structured facts兩套truth。
- **只清空`terminal_topology`**：丟失authoritative／ambiguous facts，不是重建。
- **重跑完整`DXFImporter.convert()`或`_resolve_waler_contact_geometry()`整段**：可能重新選automatic face及改變不相關recognition結果。
- **A1：直接在`build_member_terminal_evidence()`加入manual line override**：既有邏輯分別使用outer faces計距離、provisional axis求交點，局部override容易混用新舊幾何並把manual特例散入automatic path。
- **B：另建獨立manual-contact resolver**：隔離性較高，但會複製或漂移selected identity、tolerance、ambiguity及Brace extension規則；若characterization推翻A2，須回到Design重新決策而非靜默採用B。
- **由`line_candidates`顯示label重建`WalerEnvelopeFacts`**：落地模型沒有完整recognition-time envelope contract，label亦非工程identity；manual Review只使用current canonical lines，不反推不存在的facts。
- **為manual path偽造`WalerContactResolution.side_sign`**：Brace只需要identity與selected face，偽造automatic side outcome會混淆contact selection與terminal finalization責任。
- **manual support normal沿用`support_side_normal()`**：該函式依connection欄位而非unique／competing evidence分組，無法證明符合spec的unique-first precedence。
- **由Dialog隱藏warning**：畫面與`can_import`形成兩套truth。
- **改寫`source_handles`／`member_ids`**：破壞identity、ownership、exclusion與confirmation contract。

## Risks / Trade-offs

- **[Risk] A2抽取改變automatic recognition既有結果。** → 實作前先鎖定automatic characterization baseline，抽取後逐筆比較evidence、issues、排序與contact input；不等價即停止。
- **[Risk] 中性input仍暗藏envelope語意，迫使manual line偽裝成envelope。** → core只接受terminal relation所需幾何／identity，envelope、width與contact-face selection留在adapter外。
- **[Risk] Manual Review因缺少private envelope facts而猜測來源。** → adapter只使用staged Waler current canonical line，受影響集合外topology原樣保留，不解析label或反建envelope。
- **[Risk] Brace verdict或support normal建立第二套contact truth。** → Brace消費canonical contact-line projection；manual normal只由同一topology evidence reducer產生並注入Review初始化。
- **[Risk] 同code不同producer被誤清。** → producer／role／cause矩陣與member-role regression共同鎖定。
- **[Risk] 合法blocker被當作transaction failure。** → 分別測試commit成功但`can_import == false`與integrity exception零mutation。
- **[Risk] Fresh recognition覆寫manual line。** → replay ordering與automatic-formal baseline regression鎖定manual最後套用。
- **[Risk] Y29 fresh W5已automatic formal。** → 使用受控stale composite前置狀態，另鎖定fresh automatic結果不變。

## TD-1已決策：A2中性terminal relation core

Maintainer已確認採用A2；方案選擇不再是Apply blocker。實作前的安全閘門改為證明此設計可在automatic observable result等價下成立：

```text
WalerEnvelopeFacts／provisional facts
  → automatic adapter
  → neutral terminal relation input
                         \
                          → shared pure terminal relation core
                         /
manual formal contact line
  → manual adapter
  → neutral terminal relation input
```

中性input只描述terminal判定所需的exact Waler identity、有限relation geometry及必要provenance，不攜帶「人工線已證明完整envelope／width」的錯誤語意。Shared core不選contact face；automatic path可在core後沿用既有`resolve_waler_contact_faces()`，manual path則直接採用人工線。

Manual Review adapter不重建或保存完整envelope；它以current canonical Waler lines評估受影響member，並保留不相關topology。Shared topology outcome接著同時餵給canonical contact-line projection／Brace verdict與unique-first support-normal reducer，使topology、formal terminal points及normal共享同一份evidence truth。

Characterization至少鎖定：Strut selected identity、direct ambiguity、Brace axis extension、member-role`WALER_CONTACT_FACE_UNRESOLVED`、manual line與finite segment交點、不相關Waler stability、automatic input順序反轉時的既有determinism、Brace在manual contact line上的兩端交點，以及unique優先於conflicting competing evidence的support normal。若任何automatic baseline無法保持等價，停止implementation並把證據帶回本Design；不得擴張Requirement或自行切換B。

## Migration Plan

1. 先完成A2 automatic baseline、Manual Review canonical-line adapter、Brace contact projection及unique-first normal contract characterization，不修改production behavior；方案本身不再重選。
2. 加入四code producer/cause與legacy composite message failing tests。
3. 抽出中性pure terminal relation core及automatic adapter，證明automatic observable result等價；再加入Manual Review adapter、canonical contact-line projection與unique-first normal reducer，接入structured topology、Brace verdict及connection／association rebuild。
4. 實作bounded legacy disposition及Workflow projection／failure分流。
5. 驗證candidate／CAD、manual replay／restore、Y29與相鄰display change。
6. implementation完成後才更新`docs/WORKFLOW.md`並執行完整驗證。

Rollback撤回A2共用core／adapters、bounded disposition及相關tests／文件即可；無資料migration。
