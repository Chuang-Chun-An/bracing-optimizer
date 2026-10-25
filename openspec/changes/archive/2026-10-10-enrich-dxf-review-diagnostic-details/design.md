# DXF Review 診斷清晰化設計

## 閱讀導航

| 優先級 | 要回答的問題 | 本文件段落 | 可先跳過 |
| --- | --- | --- | --- |
| P0 現在必讀 | 顯示資訊從哪裡來，為何不需要通用 sidecar？ | 「方案摘要」、Decision 2～4 | 先不讀逐檔位置 |
| P0 現在必讀 | 重算如何不改工程結果與人工決定？ | Decision 1、5、7 | 無 |
| P1 實作前閱讀 | 各診斷使用哪些既有資料或 helper？ | Decision 3、元件責任與資料流、實作順序 | 測試命令另見 `tasks.md` |
| P2 需要時再讀 | 90-code、相容性與回退如何處理？ | Decision 6、Persistence、Migration／Rollback | 本 change 不改 schema |

開始實作前另須閱讀 `proposal.md` 的 In Scope／Out of Scope／Apply 前提、兩份 delta spec 的全部 Requirements，以及 `tasks.md`。只有修改圍令重疊 projection 時才需讀 `openspec/specs/dxf-waler-overlap-diagnostics/spec.md`。

## Context

DXF 匯入的診斷事實由 recognition、association、repair 與 validation 產生，再由 Review UI 投影成問題清單、構件明細、辨識資料、驗證總覽及雙路支撐提示。原設計因部分資料未直接保存在 `ProblemRecord`，曾假設需要通用 `DiagnosticDisplayContext`。後續白箱查證證明，大部分資訊不是遺失，而是存在於 authoritative result、producer message，或可用既有 helper 以相同幾何與 tolerance 安全重算。

本設計因此改採「重用優先、既有 helper 唯讀重算、不可重建時保守顯示」。資料未持久化本身不構成 sidecar 理由。

## 方案摘要

```text
recognition／association／repair
  ├─ canonical ValidationMessage
  │    ├─ code、severity、role
  │    ├─ member_ids（ownership；完全凍結）
  │    └─ source_handles（source identity；完全凍結）
  ├─ authoritative result／topology／association／producer message
  │    └─ 直接建立 display facts（REUSE_EXISTING_DATA）
  └─ authoritative geometry + same tolerances + existing helper
       └─ 唯讀建立 display projection（RECOMPUTE_WITH_EXISTING_HELPER）
            ↓
shared diagnostic projection／formatter
  ├─ 只格式化 structured result，不推導幾何
  ├─ 不重新選 winner、不提交正式結果、不解讀人工決定
  └─ 資訊不足時保守顯示；不解析字串取得 identity
            ↓
問題清單／構件明細／辨識資料／驗證總覽／雙路支撐視窗
```

## 決策比較

| 方案 | 優點 | 缺點 | 結論 |
| --- | --- | --- | --- |
| A. 各 UI 入口自行替換字串或做幾何推導 | 表面修改少 | 會複製工程規則且跨畫面漂移 | 不採用 |
| B. 解析既有 message 字串取得 identity | 無需調整 producer | 字串成為脆弱 contract，無法可靠區分 owner／candidate／winner | 不採用 |
| C. 重用 authoritative data 與 producer message | 不改 identity，最貼近既有真相 | 只能呈現已保存的 current／producer facts | 採用 |
| D. 用既有 helper 與相同 context 建立唯讀 projection | 可安全取得未直接保存的幾何顯示資訊 | 必須鎖定相同 tolerance，且不能提交結果 | 採用 |
| E. 通用 `DiagnosticDisplayContext` | 可保存所有 producer-time 歷史 | lifecycle、Pause／Resume、第二份 truth 與擴張風險高 | 明確不採用 |
| F. 最小 code-specific runtime context | 可補真正不可重建的單一歷史事實 | 仍增加 lifecycle contract | 本 change 不實作；僅 legacy Strut 未來另案可評估 |

## Goals／Non-Goals

### Goals

- 讓可取得的候選、端別、暫採結果、相關構件、原因、數值與單位抵達使用者畫面。
- 讓 warning 已暫採與 blocking 未建立結果使用不同且正確的語意。
- 讓全部問題、構件明細、辨識警告、驗證總覽與雙路支撐提示使用一致繁體中文。
- 維持 diagnostic code、severity、blocking truth、訊息序列、正式 identity、accepted outcome 與匯入條件不變。

### Non-Goals

- 不重新設計診斷 code、severity、工程規則或人工決定 authority。
- 不建立通用 display sidecar、i18n framework 或 durable diagnostic schema。
- 不以 UI 字串推導或覆寫工程資料。
- 不修改任何 `ValidationMessage.source_handles`／`member_ids`，也不以它們承載候選、競爭、暫採或忽略對象。
- 不新增原流程未產生的 Corner Brace 診斷。

## Decisions

### Decision 1：保留 canonical 診斷真相，display recomputation 不得改變結果

`ValidationMessage` 的 code、severity、role、blocking truth、`member_ids`、`source_handles` 與既有 accepted outcome 仍是唯一工程真相。顯示用重算只能回傳 immutable structured projection，不得重新選 winner、寫回 formal／provisional state、改變 source exclusion、重播 repair、覆蓋人工決定或影響匯入 gating。

人工正式化與人工確認具有最高 authority。current-fact recomputation 只能描述現有狀態，不能宣稱與既有人工結果競爭，也不能把目前幾何推回成過去 producer 當時的歷史。

### Decision 2：`source_handles` 與 `member_ids` 是 identity contract，不是顯示 payload

- `source_handles`：來源 identity、exact match、來源排除與 unresolved grouping；不得加入候選、競爭、暫採或忽略構件。
- `member_ids`：ProblemRecord／ReviewItem 的正式 ownership；不得為了顯示其他構件而增刪。

本 change 前後每筆診斷的 `(severity, code, role, source_handles, member_ids)` 及訊息序列必須完全相同。

#### 現有使用位置與改動風險

| Contract | 程式位置 | 現行用途 | 加入候選的風險 |
| --- | --- | --- | --- |
| 圍令人工正式化 exact-identity allowlist | `dxf_import/waler_engineering_line_repair.py:20-26`、`:78-99` | 以 code 與完全相等的 source identity 移除被人工決策取代的 blocker | exact match 失敗，舊 blocker 殘留 |
| 正式圍令 exact replacement | `dxf_import/waler_engineering_line_repair.py:56-67` | 以 normalized Waler sources 找唯一 formalization target | 破壞唯一來源語意 |
| ProblemRecord ownership resolution | `dxf_import/validation.py:836-927` | `member_ids` 不足時以 sources 回填 owner，並保存來源 | 造成多 owner、錯 owner或無法回填 |
| ReviewItem mapping／unresolved grouping | `dxf_import/validation.py:979-1059` | 依 owner 掛 formal item，或依 sources 建／抑制 unresolved item | 錯誤合併、抑制或 ghost row |
| 描述正式 ID 替換 allowlist | `dxf_import/validation.py:504-567` | 只替換 message 明確攜帶的 structured handles | 擴大可替換 identity，混淆 owner 與 candidate |
| source exclusion／shared-owner conflict | `dxf_import/source_exclusion.py:44-64`、`:422-438`、`:665-688` | 建 canonical identity、找共享來源衝突與 ExcludedSource | 候選可能被一併排除或形成假衝突 |
| pending exclusion／mutation identity | `dxf_import/review_workflow.py:1404-1410`、`:1577-1593`、`:1729-1733` | 判斷 pending intent、差異與 exclusion plan | 同一問題被視為不同 intent |
| confirmation identity／signature | `dxf_import/review_confirmation.py:65-95`、`:175-253` | 以 source identity 找正式 member；signature 含 member、problem 與 message | 確認錯誤失效或錯誤保留 |

### Decision 3：逐類資料來源採 REUSE 或既有 helper 重算

| 顯示需求 | producer 原本知道 | 完成後可用資料／helper | 分類與限制 |
| --- | --- | --- | --- |
| Authoritative Strut terminal 與 competing Walers | terminal、候選 Waler、距離、projection、side、ambiguity | `Strut.terminal_topology`；`waler_contact_face.py::_direct_terminal_candidates()`、`build_member_terminal_evidence()`；`recognition.py::_resolve_waler_contact_geometry()` | terminal／competitor identity 為 **REUSE_EXISTING_DATA**；距離／projection 為 **RECOMPUTE_WITH_EXISTING_HELPER**，同 tolerance、無 winner commit |
| Legacy Strut candidate／adopted Waler | `candidate_points.py::connect_components_to_walers()` 的 local ranking 與 adopted result | final `from_waler`／`to_waler` 與既有 producer message可取得 candidate／adopted identity；exact terminal 與歷史 ranking 不一定保留 | identity 為 **REUSE_EXISTING_DATA**；exact terminal／historical distance ranking 不可重建時保守顯示，本 change 不建 context |
| 中間柱多解 | Column、候選 Supports、距離與 selected relation | `column_association_options()`、`ambiguous_column_repair_options()`、`plan_column_association_repair()` 以正式幾何重建 options | **RECOMPUTE_WITH_EXISTING_HELPER**；不得把 options 寫回正式 association |
| Waler adopted／ignored evidence | unique／ignored sources、precedence、contact-side competition | `WalerContactIssue` 產生的既有 producer message；正式 Waler 的 contact face／engineering-line authority | message、current contact face／authority 為 **REUSE_EXISTING_DATA**；不解析 message 取得 identity，不重跑歷史選擇 |
| Current active overlap projection | active envelope、overlap、terminal evidence | `extract_waler_envelope_facts()`、`build_member_terminal_evidence()`、`resolve_waler_contact_faces()`、`find_significant_waler_overlaps()`、`find_waler_overlap_competitions()` | **RECOMPUTE_WITH_EXISTING_HELPER**；只描述 current active facts，人工結果優先 |
| Corner Brace initial failure reason | qualified pairs、runner-up delta、構件長度、hole station、fixed length | `waler_contact_adjustment.py::build_corner_brace_connections(result, tolerances)` 的既有 initial evaluation | 五種均 **RECOMPUTE_WITH_EXISTING_HELPER**；抽出 typed evaluation 給 formatter，不複製幾何 |

authoritative Strut 的正式 topology 由 `recognition.py::_resolve_waler_contact_geometry()` 建立，轉成 `models.py::StrutTerminalTopology`，並由 importer 建立 Strut 時保留。歧義 blocking 路徑不得因 display recomputation 選出 winner。

Corner Brace helper 的五個 initial failure variants 為：無合格配對、runner-up 落在 ambiguity delta 內、選中 Strut／Waler 零長度、hole station 超界、fixed length 非有限或小於等於零。它們目前是 structured branch facts，但未形成 reason enum；實作應從既有 helper 抽出 typed evaluation，再由原 helper與 formatter 共用。`plan_waler_contact_adjustment()` 另有同 code 的 unbound nearby、relation 缺失、baseline drift、adjusted hole overflow 等 producer 情境；這些不得被誤套成五種 initial reasons，應保留 producer message或走安全 fallback。

### Decision 4：禁止通用 `DiagnosticDisplayContext`；只有 legacy Strut 可另案評估 code-specific context

本 change 不新增 `DiagnosticDisplayContext`、不新增跨 recognition pipeline 的 display sidecar，也不把 display payload 放入 `DXFImportResult`、Project、Pause state、export 或 confirmation signature。

目前真正可能不可重建的 producer-time facts 只有：

- legacy Strut 的 exact terminal；
- legacy Strut producer-time historical distance ranking。

本 change 對這兩項採保守顯示。若未來產品明確要求一定呈現，須另立 change，證明無既有資料／helper 可用，並把 runtime-only context 限定於該 legacy diagnostic code 與必要欄位；不得藉此建立通用容器。

### Decision 5：安全重算條件是硬性 contract

任何 RECOMPUTE 項目都必須同時符合：

- 呼叫既有 recognition／application helper；formatter 不自行推導幾何或複製 tolerance。
- 使用原辨識有效的 authoritative geometry、immutable context 與相同 effective `GeometryTolerances`。
- 結果是 display-only projection，不改 `source_handles`、`member_ids`、owner、exclusion、confirmation identity、formal／provisional state或人工決定。
- 不重新選 winner、不採用新正式結果、不新增診斷。
- 對相同輸入 deterministic；測試以原 helper／producer outcome 對照。
- 若相同 context 不可得，退回保守中文，不以近似重算冒充歷史事實。

### Decision 6：共用 projection 與既有 90-code 分類保持一致

`DXF_REVIEW_DIAGNOSTIC_CODES` 仍為 90 個，三個 description-source 分類互斥且完整。本案 code-level 影響：

| Diagnostic code | 現行分類 | 本案動作 |
| --- | --- | --- |
| `AMBIGUOUS_WALER_CONNECTION` | FORMATTER | 分類不變；讀 authoritative topology／既有 legacy facts，必要距離由既有 helper 投影 |
| `AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION` | FORMATTER | 分類不變；只使用既有 structured facts，缺失時安全 fallback |
| `AMBIGUOUS_COMPONENT_ASSOCIATION` | FORMATTER | 分類不變；用既有 Column helpers 重建候選顯示 |
| `WALER_COMPETING_SIDE_EVIDENCE_IGNORED` | FORMATTER | 分類不變；重用 producer message 與 current authority，不解析 identity |
| `CORNER_BRACE_CONNECTION_INVALID` | PRESERVE | 移至 FORMATTER；只對既有診斷消費 typed initial evaluation，其他同 code variants fallback，不新增診斷 |
| `CANDIDATE_ENDPOINT_NOT_NEAR_WALER` | PRESERVE | 分類不變；producer 文字補 `mm` |
| `DUPLICATED_COMPONENT` | PRESERVE | problem formatter 不變；recognition-warning token catalog 顯示中文 |
| `BEAM_NOT_ASSOCIATED` | PRESERVE | formatter 不變；overview 讀 canonical warning severity |
| `WALER_TOPOLOGY_RECOVERED` | PRESERVE | 分類與 producer message 均不變；只納入現行 catalog 基線 |
| `WALER_MANUAL_REPAIR_PRESERVED_AUTO_RECOGNIZABLE` | PRESERVE | 分類與 producer message 均不變；只納入現行 catalog 基線 |

catalog completeness test 必須斷言只有 `CORNER_BRACE_CONNECTION_INVALID` 發生分類移動，其餘 89 codes 不變，且所有 formatter／中文類型完整。

### Decision 7：受控中文投影與測試順序

右側辨識 warning 與雙路支撐原因使用明確中文 catalog；未知 token 使用不回顯原值的安全 fallback。端別顯示「起點／終點」，欄名顯示「類型」，overview 使用 canonical severity。

測試依序鎖定：

1. 全量 message identity 與序列不變。
2. REUSE 資料可直接投影；RECOMPUTE helper 與 producer／既有結果 deterministic 一致。
3. recomputation 無 mutation，人工決定最高 authority。
4. 90-code catalog、中文、單位、fallback 與跨畫面一致。
5. `can_import`、eligibility、accepted outcome、confirmation 與 exclusion 不變。

## 元件責任與資料流

| 元件 | 本案責任 | 明確禁止 |
| --- | --- | --- |
| recognition／application helpers | 接受既有 authoritative geometry 與 tolerance，回傳 immutable display projection；必要時抽出可共用 typed evaluation | 不為顯示提交 winner、formal relation或新診斷 |
| `dxf_import/validation.py` | 建立中文類型、說明、建議與 severity projection；維護 90-code catalog | 不做幾何推導、不解析 message 取得 identity |
| `dxf_import/dialog.py` | 顯示 projection、翻譯受控 token、修正欄名 | 不複製 recognition／repair 邏輯 |
| Waler producer | 保留 adopted／ignored message 的使用者可理解證據 | 不把 evidence 塞入 identity 欄位 |
| Corner Brace evaluation | 從既有 helper 抽出五種 typed initial result供原流程與顯示共用 | 不因 display 呼叫新增或重排 messages |
| tests | 鎖定 identity、determinism、non-mutation、authority 與 catalog | 不更新 golden snapshot 掩蓋 identity 漂移 |

## Architecture Alignment

沿用 `Recognition／Review operations → DXFReviewWorkflow → Presentation`。幾何與工程判斷留在 DXF recognition／application helper；validation 只組裝 projection，Dialog 只顯示。沒有新的跨層 sidecar、persistence 或第二份 truth。

## Persistence 與相容性

不新增、刪除或改名 durable 欄位，不修改 `ValidationMessage.source_handles`／`member_ids`。已儲存或 resumed state 使用現有資料與可取得的有效 tolerance；不足時顯示保守中文。任何需要 durable shape 的發現都超出本設計授權。

## Risks／Trade-offs

- **current-fact 重算不等於 historical replay。** 只將 current active overlap 用於當前顯示；legacy 歷史 ranking 不猜測。
- **同 code 有多個 producer。** Corner Brace formatter 必須辨識 typed initial evaluation 是否適用；不適用時保留 producer message／fallback。
- **呼叫 helper 可能意外 mutate。** 以 deep snapshot／等價 contract test 鎖定 result、人工決定與訊息序列。
- **文案變更可能影響 confirmation signature。** identity 不變之外，需用既有 confirmation round-trip 測試確認行為符合現行 message-based signature contract，不偷偷改 identity 規則。
- **文案較長。** 可在版面換行，但不能省略必要定位資訊。

## 實作順序

1. 建立完整訊息序列與 identity baseline，以及 90-code class baseline。
2. 先實作 REUSE 路徑：Strut topology／legacy facts、Waler producer message與 current authority。
3. 在 recognition／application 層以既有 helper 建立 Column、authoritative Strut、current overlap 的 immutable display projection。
4. 從既有 Corner Brace helper 抽出 typed initial evaluation；只補強已存在診斷。
5. 更新共用 formatter、單位、中文 token、欄名、severity 與雙路支撐投影。
6. 執行 focused、boundary、完整回歸與 OpenSpec strict validation。

## Migration／Rollback

無 schema migration。回退時可撤回 formatter／producer wording／display projector；canonical messages 的 identity 與正式工程結果未改，不需資料轉換。不得藉 rollback 清理既有 identity。

## Apply readiness

通用 sidecar gate 已解除，本 change 可進入 apply，但 apply 不包含任何通用或 code-specific context。若 implementation 無法以相同 helper／tolerance deterministic 取得某項顯示資訊，該項退回安全 fallback並回報；不得自行擴張 scope。
