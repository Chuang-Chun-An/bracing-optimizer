# 圍令正式化後構件診斷重建設計

## 閱讀導航

| 優先序 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文「方案摘要」「決策對照」、D1 的兩個 member scopes、D2 的 diagnostic scope | 理解 affected 不等於完整重驗，更不等於刪除權限 |
| P0 現在必讀 2 | D3、Architecture Alignment | 確認正式資料與診斷在同一交易提交 |
| P1 實作前閱讀 | [proposal](proposal.md)「主要流程」「In Scope／Out of Scope」；[spec](specs/dxf-waler-engineering-line-repair/spec.md)新增規則與 scenarios；D4、[tasks](tasks.md) | 對照驗收與測試順序 |
| P2 需要時再讀 | 本文「相容性與遷移」「風險與取捨」；主規格的人工保存／重驗段落 | 處理重播、恢復及來源身分問題 |

本次可先跳過 Solver、材料配對與散線辨識演算法。`terminal topology` 是端點對哪支圍令的結構化判定；`verdict` 是同次判定產生的斜撐正式連接結果；`staged result` 是提交前尚未影響正式 Review 的完整結果。

## 方案摘要

沿用 `formalize_waler_engineering_line()` 的 staged rebuild，明確拆分三個 runtime scopes：AffectedMemberSet 只決定誰需重驗；ReevaluatedMemberSet 只接納已完成 current engineering assessment 的構件，包含完整但仍非法者；ReplaceableDiagnosticSet 再以唯一 ownership、可確認的 producer／family 及已被完整取代的舊工程 truth 篩選舊診斷。由完整評估一次投影目前 messages，原樣保留不可取代訊息；不是先刪碼再嘗試補錯誤。任何必要工程評估不完整即整筆 integrity failure；單純舊訊息 provenance 不唯一則保留該訊息。所有正式資料、投影、完成資格與合法重播共用同一 staged result。

## 決策對照

| Decision | 選擇與原因 | 拒絕的替代方案 | 對應 spec／task |
| --- | --- | --- | --- |
| D1 分開需要重驗與已完整重驗 | AffectedMemberSet → complete assessment → ReevaluatedMemberSet；valid 與完整 invalid 都可進入後者 | affected 直接授權刪訊息、兩端 ID 代表完整 assessment、重驗不完整仍部分提交 | 三 scope 規則；完整 valid／invalid、affected incomplete、Two IDs scenarios；tasks 2.1～2.3 |
| D2 唯一 ownership 才建立可取代診斷集合 | role＋完整來源身分＋producer／family＋current reevaluation scope，且舊 truth 已被完整取代 | code 主索引、文字／顯示 ID／handle 交集、先刪再補 | provenance／producer／role scenarios；tasks 2.4～2.7 |
| D3 沿用同一交易與重播入口 | 維持 immutable staging、revision／fingerprint guards 與同一診斷來源 | GUI 隱藏錯誤、事後刷新或保存新旗標 | 投影／再次採用／恢復／失敗 scenarios；task 3 |
| D4 用自然 DXF 錯誤做主要回歸 | 以已重現的三圍令兩支撐案例驗證完整流程，再補受控邊界 | 只注入訊息或只驗證 code 被刪除 | 支撐成功、BIM、Brace 及負向 scenarios；task 1、4 |

## 背景與現有證據

動機見 [proposal](proposal.md)「Why」。本次已檢查的現有流程如下：

- `recognition.py::_apply_terminal_resolutions()`：Strut 已有唯一 terminal evidence，但相關 Waler 沒有正式 contact resolution 或無合法有限交點時，產生 `WALER_CONTACT_FINALIZE_FAILED`；有 selected Waler source identities 的 Strut 走 `BIM_BLOCK_WALER_FINALIZE_FAILED`。Brace 的同類失敗來自 member verdict。
- `waler_engineering_line_repair.py::_rebuild_manual_terminal_state()`：以目前 canonical Waler lines 建立 topology／Brace verdict，再重建受影響構件；一般 connection codes 與 member-role `WALER_CONTACT_FACE_UNRESOLVED` 已有取代處理。
- 同函式的 `base_messages` 未排除上述兩種舊 finalization failure，因此重建後仍被帶回。現有 `_connection_messages()` 只消費 topology issues 及連接 ID 數量，不能單憑它證明所有正式接觸面／有限幾何條件成立。
- `review_workflow.py` 的 repair plan 從 staged result 建立問題與 Review items，commit 再重驗來源與版本；不是 UI 另存一份過期錯誤。
- `source_exclusion.py::replay_geometry()` 對明確正式化的人工 override 重用 `formalize_waler_engineering_line()`，因此修補應集中在共同流程。

調查時已通過 56 項既有 repair／Workflow 測試，但它們沒有涵蓋本次自然產生的 member finalization failure。這是修補前基準，不代表本提案已實作或驗收。

## 目標與非目標

技術目標是讓受影響構件的一次完整連接評估，同時決定幾何與診斷，並具備足夠的來源證據安全取代舊訊息。重用現有 pure terminal core、Brace verdict 與 validation 語意；不得建立第二份工程判斷規則。

不將兩個代碼加入一般 `CONNECTION_VALIDATION_CODES` 後讓所有呼叫端無條件丟棄；不重寫整體辨識、不新增通用診斷框架或 persistence provenance 欄位。一般選點編輯與 Waler-role 四碼 disposition 維持原契約。

## 設計決策

### D1：AffectedMemberSet 與 ReevaluatedMemberSet 分開建立

這是三個邏輯集合或功能等價的 typed runtime scopes，不要求新增公開 class／保存模型。Member key 沿用 `(role, normalized_source_identity(member.source_handles))`；不改 member identity model。

**AffectedMemberSet（A）**：本次 exact Waler formalization 可能改變其 connection truth、因此必須重驗的 Strut／Brace。沿用 `_old_strut_mentions_target()`、舊 `from_waler`／`to_waler`、`Strut.terminal_topology` 及 `_topology_mentions_target()` 對目前 evidence／competition 的既有判定。Association 或其他 evidence 只有在既有正式 repair contract 已認定會影響 connection truth 時才沿用，不新增 affected eligibility 或自創關聯推論。A 只決定重算名單，沒有任何 old-diagnostic deletion authority。

**ReevaluatedMemberSet（R）**：A 中本次 staged rebuild 已取得完整 current engineering assessment、current connection outcome 及 current diagnostic outcome 的構件。R 必須在完成評估後才加入，不能初始化為 A；`member ∈ R` 不等於 connection valid。完整 invalid／ambiguous／blocked 仍是 R 的合法成員。

對 Strut，完整性以目前正式 contract 的全部適用 facts／helpers 為依據，表中的項目是既有規則的評估證據，不新增工程 gates：

| assessment 證據 | 已存在的 facts／helpers 與用途 |
| --- | --- |
| 唯一完整構件身分 | `normalized_source_identity()`、`Strut.source_handles` 與同角色 active member 唯一性；current identity collision 無法安全產生 outcome 屬 integrity failure |
| 目前接觸線與正式狀態 | `_world_line()`、`CanonicalWalerContactLine.selected_line`、`Waler.has_formal_contact_face`；不能以 target formal 推定另一端 formal |
| 完整端點判定 | `build_manual_member_terminal_evidence()` 的 `TerminalTopologyOutcome.evidence`／`unique_evidence`／`issues`、`StrutTerminalTopology` 的 Waler identity／reason／competition；必須有各適用端點的完整評估結果，包含明確「未連接」或「歧義」的結果 |
| 適用有限交點與幾何／長度 | 同次 terminal relation 的 `provisional_intersection`、既有 `_line_segment_intersection_point()`／finite-line 與 length validation、既有 `GeometryTolerances`；候選交點本身不是完整結果，不重新定義容差或長度 |
| 高程資格 | 目前 `elevation_context.compatible()` 及 `eligible_relation`，延用既有 gate；不能藉重驗繞過 incompatibility |
| 唯一性、競爭與 from/to | 同次 topology issues／competition 及重建後 `from_waler`／`to_waler`；ID 只是評估的一項輸出 |
| 目前 connection／diagnostic outcome | 綜合同次完整 facts 的既有 validation 分類，得到 valid 或具體 current blocker；僅 `_connection_messages()` 的 ID 數量不足以證明 assessment 完整 |

對 Brace，使用同次 `build_brace_terminal_verdicts_from_contact_lines()` 建立的完整 `BraceTerminalVerdict`：`is_resolved`、`formal_axis`、`terminal_source_handles`、`terminal_points`、`reason_codes` 與相關 current topology，涵蓋 resolved 及 failure reason。這不是重設 Brace terminal geometry、support side 或 adjustment 規則。

兩端 ID、部分 topology、partial terminal evidence 或某個 candidate intersection 均不能單獨使 member 進入 R。「目前確定沒有合法連接／另一端 provisional」是完整 invalid outcome；「必要判定未執行／missing mandatory fact／partial 或矛盾結果／無法建立 required outcome」才是 incomplete。若需要改工程規則才能產生 outcome，回報並修訂 planning，不自行放寬。

### D2：ReplaceableDiagnosticSet 只由完整 assessment 與唯一 ownership 授權

**ReplaceableDiagnosticSet（D）** 是本次允許取代的 old diagnostic 集合。每筆必須同時滿足：

1. owner member 已在 R；僅在 A 不足。
2. 可用 role＋normalized complete member/source identity 唯一歸屬於該 member。
3. 可確認 producer／family 屬於本次 formal connection assessment，且在本案兩種 code／角色範圍內。
4. 該筆 old diagnostic 所代表的 engineering truth 已由本次 current assessment 完整取代，不只是與 target 有關。

最低必要 ownership 是 **member role＋normalized complete source/member identity＋diagnostic producer／family＋本次 complete reevaluation scope**。既有 stable member/source reference 若可解析並驗證此完整身分，優先使用；`ValidationMessage.member_ids` 只能按既有契約輔助定位／一致性檢查，不以顯示 ID 授予取代權限。

`ValidationMessage` 現有 `severity`、`code`、`message`、`role`、`source_handles`、`member_ids`，沒有 producer persistence 欄位。本案只在 runtime 依已確認的 producer contract、角色及完整來源 context 辨識 family：`recognition._apply_terminal_resolutions()` 的 Strut finalization（含 selected-source BIM 分支）、以及既有 Brace verdict 的 formal-contact finalization。Code 可協助分類已知 family，**不是 ownership identity 或主索引**；無法證明 family 或 owner 時不納入 D，不新增 provenance 欄位或重寫全域框架。

允許的 code／role 組合僅為 Strut／Brace 的 stale `WALER_CONTACT_FINALIZE_FAILED`、Strut 的 stale `BIM_BLOCK_WALER_FINALIZE_FAILED`。Waler/global 同碼、無關構件、未知碼、第三種疑似 stale code 均不納入；第三種須先回報、補 evidence 並修 planning。既有一般 connection diagnostics、member `WALER_CONTACT_FACE_UNRESOLVED` 及 Waler 四碼 legacy disposition 沿原契約，不擴大本案新增 replacement scope。

訊息有額外 Waler context 不代表不能歸屬，但必須以完整 member source identity 證明唯一 owner；不能只因某 identity 是 handle 子集合就刪除。禁止 code alone、message text、display member ID、nearest geometry、任一 source_handle intersection 或 list position 作為 replacement authority。

**Current-diagnostic replacement projection**：每個 R member 的完整 `CurrentEvaluation(member)` 是本次 connection-diagnostic truth。概念上為 `old messages + complete CurrentEvaluation → replacement projection → staged messages`：先確認 current outcomes 與 D，再一次組成「不在 D 的舊訊息原樣保留＋目前 assessment 的診斷」，不可先全域刪 code 再視情況補問題。D 中舊失敗不直接 carry forward；current valid 的對應 failure set 為空，current invalid 的對應診斷是現在真正成立的原因。其他既有 producers 仍依原 contract 運作，這個局部 projection 不正規化、重新分類或改 severity 任何 non-replaceable old message。

**工程完整性與舊訊息歸屬分開**：

| 情況 | membership 與交易結果 |
| --- | --- |
| Current assessment 完整、valid | member ∈ R；唯一可取代的舊 failure ∈ D；stale failure 消失且無該連接問題的替代 blocker |
| Current assessment 完整、invalid／blocked | member ∈ R；可取代的 stale reason ∈ D；以 current reason 取代並維持 engineering blocker／`can_import=false`；合法 manual formal line 可一起提交 |
| Current assessment 完整、某筆 old provenance／family 不唯一 | member 仍 ∈ R；該 old message ∉ D、所有欄位原樣保留；其 severity 決定是否阻擋，其他可取代訊息正常處理，不因舊訊息來源不完整而假造工程 failure |
| Current assessment incomplete | member ∈ A 但尚未 ∈ R；exception、mandatory fact 缺漏、partial／inconsistent outcome、missing complete Brace verdict 或 current identity collision 均屬 integrity failure；整筆拒絕，不能保留該 member 舊訊息卻提交其他 member 新狀態 |

成功 staging 時 R 必須涵蓋全部 A；集合可能有相同成員，但語意與授權仍不同，不能省略完整性檢查。這不新增 partial-commit policy。

```text
target Waler 在 staged result 採用人工正式線
  → derive AffectedMemberSet
  → 對每個 affected member 做 complete current reevaluation
      incomplete → integrity failure → 整筆保留 committed state
      complete   → 加入 ReevaluatedMemberSet（valid 或 invalid）
                 → 決定 current outcome
                 → 唯一 owner／producer-family／被完整取代的 old truth
                 → 建立 ReplaceableDiagnosticSet
                 → current-diagnostic replacement projection
  → 全部必要 assessment／既有 guards 完成 → 原子提交同一 staged result
```

拒絕 `if member in affected_members: remove_old_finalize_failure`、只刪碼與只看 ID 的方案，因為它們把重驗義務錯當成刪除權限。

### D3：Workflow 與合法重播共用 staged result

`DXFReviewWorkflow` 仍擁有唯一 live WCS result、projected result、problem records、review items 與 confirmations。Pure repair operation 回傳 immutable result，plan 完成全部投影後才由既有 commit guards 一次採用。

- `validation.py` 僅將目前 messages 投影成 ProblemRecords；`dialog.py` 只刷新結果，不依代碼過濾或自行判定完成資格。
- 點位與 CAD 路徑、對 manual Waler 再次採用、人工決策 replay、same-fingerprint Resume、exact source restore 均使用同一重建診斷語意。
- 完整 current-invalid 屬合法 Review blocker，可隨人工正式線提交並保留目前理由；affected member 的 incomplete assessment、例外、來源／版本失配屬 integrity failure，整筆保留舊 Waler、connections、structured topology、messages、ProblemRecords、ReviewItems、人工決策、確認及候選點。不准 S1／S2 新結果配 S3 舊結果部分提交。
- 完整 assessment 但某筆 old diagnostic provenance 不唯一時，保留該訊息原 severity／code／message／role／sources／member references，不影響其餘唯一可取代診斷的 projection；保留訊息的既有 Review semantics 決定 `can_import`。
- 舊檔只記錄一般人工選點、來源改變／失配或 lifecycle 不合法時，不新增正式化權限或清除問題。

拒絕 UI 隱藏舊訊息的方案：底層 `can_import` 仍可能為 false，且 Resume／restore 會再次顯示。亦不新增「已處理」保存旗標，以免形成第二份診斷 truth。

### D4：回歸使用自然 DXF 前置狀態並驗證負向案例

主要 acceptance fixture 在測試內以既有 `ezdxf` 產生，不新增使用者資產：

| 幾何 | 座標（mm；測試資料，非工程門檻） |
| --- | --- |
| 中間圍令矩形 | X：0～4000；Y：0～350 |
| 上方圍令矩形 | X：0～4000；Y：3000～3350 |
| 下方圍令矩形 | X：0～4000；Y：-3000～-2650 |
| 上方支撐軸 | (1000,175) → (1000,3175) |
| 下方支撐軸 | (2000,-2825) → (2000,175) |
| 人工採用線 | (0,175) → (4000,175) |

兩個 CAD 圖層分別指派 Waler 與 Strut，用封閉矩形走既有辨識，避免依賴 active 散線 change。前置必須證明中間 Waler provisional、兩支 Strut 的 finalization failure 真正由 `_apply_terminal_resolutions()` 產生，且各可由 role＋完整 source identity 唯一歸屬。修補前重現應另外對照：正式化後 connection facts／structured topology 已更新、兩支 member assessment 的既有合法條件成立，但同一 producer 的 old diagnostic 被 carry forward。不能只比對錯誤文字或只注入訊息。

修補後 acceptance 應證明兩支 Strut 完整進入 R、只有符合 D 四條件的 old failures 由 current valid outcome 的空 failure set 取代；Waler=`formal/manual_repair`、兩端各自連接不同正式圍令、topology 與 ProblemRecords／ReviewItems 同步，無其他 blockers 時 `can_import=true`。採用線與暫定線相同仍須成功，support normal 可保持 unknown，原背填／調整規則不變。

另外以最小受控 fixtures 覆蓋 BIM selected-source producer 與 Brace finalization、未完成另一端、同碼其他角色／來源、空／複合 ambiguous source、重播及例外原子性。BIM case 應讓 recognition producer 產生對應失敗，不只手動注入代碼；若 fixture 建置遇到與本案無關的辨識限制，記錄前置證據並回報，不修改辨識規則來配合測試。

負向矩陣必須區分：完整 current-invalid 以新理由取代 stale reason；完整 assessment＋ambiguous old provenance 原樣保留訊息；S1／S2 完整而 S3 incomplete 的整筆 rollback；兩個 ID 非空但適用 gates 未成立仍非法；同碼但 role／producer-family 不符不取代。既有 replay／Resume／restore 一併驗證，不改自然 DXF 主要 acceptance。

## Architecture Alignment

本案沿用既有 Architecture。

| 邊界 | 本次責任 | 不承擔的責任 |
| --- | --- | --- |
| `models`／`geometry`／`waler_contact_face` | 既有 immutable facts、pure terminal／verdict 與幾何合法性 | UI、保存或任意來源修復 |
| `waler_engineering_line_repair` | 受影響構件目前 outcome、局部訊息取代與 immutable result | 全案辨識重寫或 GUI |
| `review_workflow` | staged plan、版本／來源重驗、正式 state ownership 與 commit | 複製工程規則 |
| `source_exclusion`／既有恢復路徑 | 以合法人工決策呼叫共用 repair operation | 保存第二份成功旗標 |
| `validation`／`dialog` | 目前結果的問題投影與顯示 | 過濾真實錯誤、放寬完成資格 |

依賴沿用 Workflow／replay → pure repair → terminal facts／geometry／models。Domain、Algorithms 不新增 GUI／Infrastructure 依賴。若實作真的調整模組責任，另執行 `tests.test_dxf_module_boundaries`；無需因診斷修補重構分層。

## 風險與取捨

- **Affected 誤當刪除權限** → 分別建立 A、R、D；affected 不授權刪除，incomplete assessment 整筆 rollback。
- **保留過期理由或誤放行** → 完整 valid 與完整 invalid 都進入 R，以 current diagnostic projection 取代 stale reason；測試另一端 provisional 與兩端 ID 已有值的反例。
- **刪到其他構件／全案故障** → role＋唯一完整來源身分＋producer／family＋complete reevaluation scope 共同限定 D；舊 provenance 不明保留各欄位，工程重建不完整才整筆拒絕。
- **BIM／Brace 類似代碼但不同來源原因** → 直接使用其 producer／verdict 結果，測試原因仍成立與已改變兩種情境。
- **只在 live 操作修好，恢復後回歸** → 將修補置於共用 pure operation，覆蓋 replay、Resume、restore。
- **既有工作樹及 active 散線 change 影響基準** → 不覆寫其他修改；natural fixture 使用封閉外框。若現有測試已有無關失敗，列明前置狀態，不改 assertion 掩蓋。

## 相容性與遷移

不新增 schema、檔案格式或依賴，不需要資料遷移。既有 Review 在下一次合法正式化／人工決策重播時依目前結果重建診斷；已完成 Project 不自動重新辨識或改寫。Changed-content recovery、排除的 dormant decision 及 needs-review／disabled 行為沿原契約。

交付順序為測試前置與修補、整合／重播驗證、相關回歸及 OpenSpec verification。若需撤回，回復本次局部程式修改即可，沒有資料轉換需要回滾；不撤回使用者或其他 change 的修改。

## 尚未決定事項

無產品或工程行為待決。Helper 命名與局部 runtime outcome 的具體表示方式屬實作選擇，不得改變上述來源、正式幾何與原子提交契約。

## Planning contract 審閱界線

本輪僅進行 planning 修訂、strict validation 與唯讀 consistency review。D4 及 tasks 的 production tests、例外注入與 implementation verification 均為後續 apply 的驗收計畫，本輪不執行。Manual authority、fresh automatic 不覆蓋合法人工線、support side unknown、unique-first、Brace rigid translation、既有所有工程 gates、一般選點、散線辨識、Waler 四碼 disposition、保存格式與 Solver 均為 LOCKED；本案沒有重新設計這些契約。
