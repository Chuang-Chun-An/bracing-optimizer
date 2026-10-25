# Design

## 閱讀導航

- **P0／現在必讀**：方案摘要、Decision 1（session draft）、Decision 2（單一 commit boundary）、Decision 3（取消與 stale guard）。
- **P1／實作前閱讀**：Decision 4（Waler Application staging）、Decision 5（UI projection 與錯誤處理）、Architecture Alignment。
- **P2／遇到特定風險再讀**：Risks / Trade-offs、Migration Plan。可先跳過 DXF、persistence、Solver 搜尋與評分文件，因為本設計不改那些邊界。

## 方案摘要

Editor 開啟時保留一份 capability-specific committed baseline token，使用者的每次操作只產生 session-local draft。Application 仍以既有工程規則重算 draft；Presentation 只顯示 draft 的 table、status 與 summary。按「確認」時必須取得當下完整輸入，對目前 committed result 重新 staging，再以 baseline token 做 target-scoped stale check；只有這次 staging 成功且未 stale，才可依 no-op／changed outcome 關閉或採用一次。按「取消」或視窗關閉則直接丟棄 draft。

```text
ProjectResultModel (committed result)
        │ read / semantic baseline token
        ▼
Editor session draft ── Application validation/recalculation ──► Editor summary
        │
        ├─ Confirm + current input stages + target baseline current
        │                                  ──► no-op / one adoption ──► Tree/Preview
        ├─ Confirm + current input fails ─────► keep open; no fallback commit
        └─ Cancel / X / stale ────────────────► discard; no result mutation
```

本 change 中的專有名詞：

- **committed baseline token**：Editor 開啟當下，從正式結果擷取且只涵蓋本次提交可能覆蓋之語意狀態的不可變比較值；不是整份 result 的 deep copy equality。
- **session draft**：只存在於該 Editor 視窗生命週期中的候選方案；不是可保存、可匯出或可供其他流程讀取的正式成果。
- **latest successful draft**：最近一次成功重算、只供 Editor 顯示摘要及繼續修正的 session state；不得在目前完整輸入失敗時改作確認提交來源。
- **stale**：確認時，本次 adoption 可能覆蓋的 target 語意狀態已與 committed baseline token 不同，表示舊 session 不可安全覆蓋目前成果。

## 決策對照

| Decision | 對應 spec Requirement | 對應 task |
| --- | --- | --- |
| Session draft 與正式結果隔離 | Support「人工修改只在確認後提交」；Waler「圍令編輯使用隔離的暫存草稿」 | 1.1、2.1、3.1 |
| 「確認」是唯一 commit boundary | Support「人工修改只在確認後提交」；Waler「只有確認才提交圍令修改」 | 1.2、2.2、3.2 |
| 「取消」與視窗關閉共用 discard semantics | Support no-op／取消 scenarios；Waler「取消與視窗關閉捨棄圍令草稿」 | 2.3、3.3 |
| Waler 補上 typed staged outcome | Waler「只有確認才提交圍令修改」、「草稿錯誤不得破壞可確認狀態」 | 1.1、1.3 |
| 正式 Results Tree／Preview 只在 commit 後刷新 | 兩個 capability 的 draft isolation 與 confirm scenarios | 2.2、3.2、4.1 |

## Context

動機見 `proposal.md` 的 Why。目前 Support Editor 每次操作會呼叫 `SupportPlanEditing.stage_edit()`，但隨即經 `_adopt_support_plan_edit()` 寫回正式 solution；Waler Editor 則呼叫 `_apply_waler_plan_segments()` 直接修改 result dict。兩者之後都立即更新 calculated time、dirty state、Results Tree 與 Preview。

現有 `SupportPlanEditing.stage_edit()` 已具備不修改來源 solution、shared-layout group 同步與 no-op 判定；這是可直接重用的 staging boundary。`WalerPlanEditing.recalculate()` 已集中工程重算，但尚未提供與 Support 對等的完整 staged result outcome。

架構要求 `ProjectResultModel` 是正式 Solver result 的唯一 owner；Presentation 可以持有 temporary edit state，Application 負責人工方案重算與 result transaction。設計必須維持此責任分配。

## Goals / Non-Goals

**Goals:**

- 讓兩個 Editor 在確認前完全不改正式 result state 與其 projections。
- 重用同一套 Application 工程重算，draft summary 不建立第二套合法性或 score 邏輯。
- 讓確認、no-op、取消、目前輸入錯誤與 target-scoped stale result 都具有可測試的明確 outcome。
- 讓一次確認只產生一次 calculated time／dirty／UI refresh 副作用。

**Non-Goals:**

- 不抽取通用 Editor framework，也不重構其他 Dialog。
- 不新增 Project-wide undo／redo、draft persistence 或多 Editor 協作機制。
- 不改 Support／Waler 工程規則、Solver 搜尋或評分。
- 不讓主 Preview 在確認前顯示 draft。

## Decisions

### Decision 1：Editor 持有 session-local draft 與 immutable semantic baseline token

Support Editor 開啟時保留 committed solution reference，並由 Application 語意建立只涵蓋 target Support，或雙路支撐恰好兩支 members 的 group identity、member identities 與正規化 ordered pieces 的 baseline token。Waler Editor 保留 target result identity、committed ordered segments及該 target 重算會使用的 material spec、required length／geometry、forbidden points、piece-length limits、joint clearance、ratio targets與相關 inventory signature等 semantic context token。表格操作只更新區域變數中的 latest successful draft 與輸入 rows／segments，不能寫回 `result_items`。

Support 每次預覽重算仍呼叫 `SupportPlanEditing.stage_edit()`，但不呼叫 adoption helper。Waler 每次預覽重算呼叫 Application staging API，Editor summary 直接讀 staged outcome，不再從 `self.result_items[result_id]` 讀「最新正式結果」。

baseline token 的正規化與語意欄位選擇由 capability-specific Application helper 提供；Presentation 不自行複製工程規則。calculated time、visibility、Results Tree／Preview state、persisted projection identity，以及可由 staging 重建的 diagnostics、score、legality或 assignments不進入 stale token。

**理由**：符合 Architecture 已允許 Presentation 持有 temporary UI draft，同時讓工程計算與 stale 語意仍由 Application 負責。draft 的生命週期與 Dialog 相同，不形成第二份 durable truth；semantic token也避免無關 metadata 造成 false stale。

**Rejected alternative**：先改正式 `ProjectResultModel`，取消時再用 deep copy 還原。此方案會讓 Preview、dirty、calculated time、persisted projection 及其他 observer 在 session 中看到非正式狀態，也難以可靠回滾 UI refresh failure，因此拒絕。

### Decision 2：「確認」執行 commit-time revalidation 與單次採用

確認處理依序：

1. 結束尚在 focus 中的 cell editor，取得目前完整 rows／segments；輸入錯誤時拒絕確認並留在 Editor。
2. 重新取得同一 target 的目前 committed result；target 已移除、類型／identity 不符時視為 stale，拒絕覆蓋並提示重新開啟 Editor。
3. 以目前 committed result 及確認當下的完整輸入重新呼叫 Application staging，避免提交只為畫面顯示而保留的過期衍生物。若解析、輸入限制或 staging 失敗，顯示錯誤、保持 Editor 開啟且不提交；不得改採 latest successful draft。
4. 比較目前 target semantic state 與開啟時 baseline token；只有本次 adoption 可能覆蓋的語意狀態不同才視為 stale。stale 時拒絕覆蓋並提示重新開啟 Editor。
5. 未 stale 時，另以確認當下輸入對目前 committed editable configuration做 semantic no-op 判定；no-op 直接關閉，不觸發正式副作用。
6. staged outcome 有變更時，只呼叫一次 adoption helper；成功後刷新 Results Tree／Preview並關閉 Editor。

Support 的 commit-time staging 會再次套用既有 shared-layout group 與全域分析。Waler 的 commit-time staging會再次重算 joints、合法性、庫存與 score。這不是執行 Solver 搜尋，而是重用既有人工編輯計算。

**理由**：確認當下重新驗證可縮短 preview 與 commit 之間的漂移風險，且把正式 mutation 壓縮成一個明確 boundary。

**Rejected alternative**：確認時直接採用先前 preview draft，或在目前輸入失敗時 fallback 到 latest successful draft。兩者都可能提交使用者按下確認時已不再成立的內容，因此拒絕。

### Decision 3：取消、視窗關閉與 stale 都不需要 rollback

「取消」按鈕與 `WM_DELETE_WINDOW` 綁定同一個 discard handler。因 session 中從未改寫正式 result，handler 只需關閉 Editor並釋放 draft；不得呼叫 `_mark_results_updated()`、正式 refresh 或任何還原 mutation。

stale confirm 同樣不寫正式 state。系統保留較新的 committed result並顯示警告；舊 draft 不得覆蓋它。stale 判定比較開啟時與確認時的 capability-specific semantic token，涵蓋 in-place 與 reference replacement 兩種既有 mutation 方式，但不比較整份 Support solution或完整 Waler result。

Support stale scope 是單一 target；若 target 屬於 shared-layout group，依正式雙路支撐 contract擴為恰好兩支會被同一次 staging同步的 members。其他 Support 的變更不構成 stale，因 commit-time staging以目前 committed solution為來源，會保留它們。Waler stale scope只涵蓋同一 result identity 的 editable configuration與必要 recalculation context；其他 Waler或 visibility等 metadata變更不構成 stale。

stale comparison 與 no-op comparison使用不同目的與規則：stale 防止舊 session覆蓋較新的 target state；no-op只判斷確認當下的人工輸入是否真的改變目前 committed editable configuration，不得共用完整 object equality。

**理由**：discard 比 rollback 更可靠，也符合「ProjectResultModel 是唯一正式 truth」。

**Rejected alternative**：只比較 Python object identity。Waler 既有流程可能 in-place 修改 dict，identity 不變但內容已變，無法防止 lost update。

### Decision 4：WalerPlanEditing 新增與 Support 對等的 staged outcome

在 Application layer 為 Waler 人工編輯加入小型 typed outcome，至少包含 `changed`、staged result 與 staged plan。staging API 接收 current result 與 segments，使用既有 `recalculate()` 建立 plan，並在 result deep copy 上設定 `selected_plan`、`ratio_targets`、`manual_modified` 及既有 legacy-key cleanup；來源 result 不得被修改。

`changed` 以正規化後的 ordered segments 相對 current committed plan 判定。相同 segments 為 no-op，不因重算衍生欄位或既有 `manual_modified` 狀態而假造修改。

**理由**：把 result transformation 與 no-op contract 放在 Application，Presentation 只控制何時 stage／adopt；並讓 Support、Waler 的 transaction shape一致而不建立大型共用 abstraction。

**Rejected alternative**：在 Main 中 deep-copy result 並拼裝欄位。這會讓 Presentation 繼續擁有 Application result contract，且測試只能依賴 GUI method source，故拒絕。

### Decision 5：draft diagnostics 只投影到 Editor，正式 UI 在 commit 後刷新

Support summary 使用 staged `plan`、`solution`、`neighbor_checks` 與 `analysis`；Waler summary改為明確接受 staged result／plan，不從正式 `result_items` 回讀。工程 invalid 的成功 staged draft仍可顯示並在確認後採用；無法解析或 staging exception 則顯示錯誤並保留上一個 successful draft供顯示及繼續修正，但 Confirm handler只能提交確認當下完整輸入重新 staging所得的 outcome。

確認前不刷新 Results Tree 或主 Preview。成功 commit 後沿用既有 `_mark_results_updated()` 與 refresh 順序；若正式 commit 後 UI projection 失敗，依現有 Architecture 的 `projection_stale` policy處理，不把已提交結果 rollback。

**理由**：draft 與 committed projection視覺上保持一致的 ownership boundary，同時不複製工程診斷邏輯。

**Rejected alternative**：主 Preview 暫時顯示 draft。現有 Preview 直接讀正式 results，若為本功能插入 draft overlay 會擴大 state routing 與測試範圍；本次先採 Editor 內摘要。

## Architecture Alignment

本 change **沿用既有 Architecture，不修改 Architecture 本身**。

| Layer | 責任變化 | Dependency direction |
| --- | --- | --- |
| Presentation (`main.py`) | 持有 session draft、綁定確認／取消、在 commit 後刷新 UI | Presentation → Application |
| Application (`plan_editing.py`) | Support 延用 staging；Waler 補上 typed staged result 與 no-op 判定 | Application → Domain／Algorithms（沿用既有重算依賴） |
| `ProjectResultModel` | 繼續擁有唯一正式 result state；只在確認後由 Main adoption 更新 | 不新增反向依賴 |
| Domain／Algorithms／Infrastructure | 無責任與 contract 變更 | 不變 |

draft 與 baseline 都是 Presentation session state，不持久化、不提供給 Export 或 Solver。正式 result 的 single source of truth 仍是 `ProjectResultModel`；Application staged outcome 在採用前只是短期 transaction value，取消後即丟棄，因此不會與正式 state 長期 drift。

## Backward Compatibility / Persistence

- Project JSON schema、serialized result shape 與既有 saved projects 均不變。
- `manual_modified` 仍只在真正採用 Waler 人工修改時設定；本次只改設定時點。
- 不新增 migration；舊專案載入後的 committed result直接成為 Editor baseline。
- Excel／DXF export只讀 committed result，因此自然不會輸出未確認 draft。

## Risks / Trade-offs

- **[Risk] semantic baseline token 遺漏真正會被 adoption 覆蓋的 target state** → token由各 capability的 Application helper建立，測試 target in-place／reference replacement、雙路 partner、Waler recalculation context及無關 metadata，禁止 Presentation自行挑欄位或退回完整 object equality。
- **[Risk] Waler summary 誤讀正式 result，畫面看似沒有暫存更新** → summary helper改為必須接收 staged outcome，測試確認操作時正式 model 未變但摘要使用 draft。
- **[Risk] 使用者連按「確認」造成重複 commit** → confirm handler開始後立即停用 action buttons，成功 commit後關閉 Editor；mutation guard仍在 adoption boundary 執行。
- **[Trade-off] 確認前主 Preview 不顯示 draft** → 以 Editor 內完整 status／summary 提供回饋，換取正式 state 與 projection 清楚隔離。
- **[Risk] cell editor 尚未失焦就按確認** → confirm handler先完成或驗證目前 cell edit；失敗時不關閉、不提交。
- **[Risk] latest successful draft 被誤當 fallback** → session state分開保存 current input validity與 latest successful draft；confirm測試強制目前輸入失敗時保持開啟且 adoption helper零呼叫。

## Migration Plan

1. 先新增 Application staging與 focused tests，維持現有公開重算能力相容。
2. 切換 Support Editor 為 draft／confirm／cancel，再切換 Waler Editor。
3. 執行 UI boundary、Application staging、Project result／navigation regression tests。
4. 驗證完成後更新 `docs/WORKFLOW.md` 的 Manual Result Editing、committed result lifecycle、dirty及 commit／rollback summary。

若需回退，只回退 Editor transaction與新增 Waler staging入口；沒有資料 migration或持久化清理工作。
