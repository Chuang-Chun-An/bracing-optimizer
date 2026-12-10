# Design

## 閱讀導航

| 優先級 | Decision | 何時閱讀 | 對應 spec／task |
| --- | --- | --- | --- |
| P0 現在必讀 | D1：用完整 relation preservation evidence exact matching，不以 source handle 單獨配對 | 修改角撐切割保護資料或 validator 前 | Spec「共享來源的角撐必須逐筆唯一轉接」；Task 1、2 |
| P0 現在必讀 | D2：target child 由既有 `RelationTransfer` 驗證 | 修改 `rebuild_split_relations` 或 child mapping 前 | Spec「同來源雙角撐各自唯一保留」；Task 2 |
| P0 現在必讀 | D3：切割、取消、replay 共用同一 validator | 修改 transaction／replay 路徑前 | Spec「切割、取消與重播使用相同逐筆語意」；Task 2、3 |
| P1 條件式閱讀 | D4：保護事實維持 transient，不新增 persistence schema | 觸及保存、Resume 或 project schema 時 | Spec「顯示編號或集合順序不授予關係身分」；Task 3 |
| P1 條件式閱讀 | D5：沿用 exact numeric semantics，不新增 tolerance | 修改浮點比較或幾何投影時 | Spec「真實重複或遺失仍拒絕整筆 mutation」；Task 1、2 |

可以先跳過 CornerBrace recognition／repair 演算法、Solver、材料配置、UI 與 Project row schema；本設計不修改這些 owner。

## 方案摘要

現行 `ProtectedCornerRelation.corner_identity` 實際保存的是 `corner_brace:<source handles>`，只能表達來源 lineage。validator 先用這個 lineage 搜尋 staged connections，Y1A 的 CB27、CB28 因共享來源而各得到兩個候選，在檢查接點與長度前就被拒絕。

本設計把「來源相同」與「relation 被完整保存」拆開：source identity 只表示 DXF lineage；逐筆轉接則使用切割前已凍結的完整 relation preservation evidence。staged candidate 必須先在所有受保護工程欄位上完全相等，得到恰好一筆後，再由既有 `RelationTransfer` 確認它指向正確 child。這組 evidence 是 mutation 期間的 exact preservation proof，不是永久 CornerBrace identity、全系統通用 relation identity 或可脫離工程事實長期存在的 member key。

```text
Committed relation
  source lineage
  + strut identity / terminal
  + waler attachment
  + strut attachment
  + fixed length
  + strut-hole station
          |
          v
exact relation-evidence match in staged connections
          |
     +----+----+
     |         |
 exactly 1   0 or >1
     |         |
     v         v
check child   reject atomically
through RelationTransfer
```

## 決策對照

| Decision | 選擇 | 原因 | 拒絕方案 | 影響 |
| --- | --- | --- | --- | --- |
| D1 | 以完整 relation preservation evidence exact matching 建立一對一保存證明 | 現有 protection facts 已具備足以區分 Y1A siblings 的工程欄位，且不依顯示 ID／順序 | source-only matching；只用 `corner_brace_id`；nearest geometry | Spec 主 Requirement；Task 1、2 |
| D2 | 保留 `RelationTransfer` 作 old Parent → new child 的唯一 authority | child subject 是切割衍生結果，不能混入 relation evidence 猜測 | 從 attachment 最近的 child 反推；直接接受 staged `waler_id` | Spec shared-source 與 wrong-child scenarios；Task 2 |
| D3 | 改一個 pure validator，讓 split／cancel／replay 共用 | 三條路徑目前已呼叫同一函式，可避免第二套語意 | 各路徑局部修補 | Spec consistency scenario；Task 2、3 |
| D4 | protection proof 保持 transient | `ProtectedCornerRelation` 每次從 committed result 重建，沒有保存需求 | 新增 Review／Project schema 欄位 | Compatibility；Task 3 |
| D5 | 全部 relation evidence 沿用現有 exact equality | 原 validator 已用 exact values 保護這些事實，本 change 只修正候選範圍 | 新增 epsilon、rounding 或容差 | Spec no-tolerance boundary；Task 1、2 |

## Context

問題與使用者影響見 [proposal.md](proposal.md)。「逐筆角撐關係」對應 `ProtectedCornerRelation` 所凍結的一筆 committed `CornerBraceConnection` 及其來源／terminal facts；「source lineage」是 `canonical_source_identity("corner_brace", source_handles)`，只回答資料來自哪個 DXF source，不保證一個 source 只產生一支 CornerBrace。

目前資料流如下：

1. `committed_split_facts()` 從 committed `DXFImportResult.corner_brace_connections` 建立 `ProtectedCornerRelation`。
2. `rebuild_split_relations()` 在 staged children 上重建 `corner_brace_connections`，並產生 Strut terminal 的 `RelationTransfer`。
3. `validate_preserved_corner_relations()` 驗證切割前 relation 是否完整轉接。
4. `plan_split()`、`plan_cancel()` 與 `replay_waler_splits()` 均使用這個 validator；失敗由既有 transaction／replay rollback 邊界處理。

現行錯誤位於第 3 步：候選只先比 CornerBrace source lineage 與 Strut source identity，尚未利用已凍結的 attachment／length／station 就要求候選數必須為一。

## Goals / Non-Goals

**Goals:**

- 讓共享 source handles 的 sibling CornerBraces 能以既有工程事實逐筆唯一轉接。
- 保持 missing、duplicate、wrong-child 與 changed-fact 的 fail-closed 行為。
- 讓新切割、取消與 same-fingerprint replay 使用同一判定。
- 保持現有原子提交、rollback 與 stale-plan protection。

**Non-Goals:**

- 建立全系統通用 CornerBrace identity framework。
- 改變 recognition、repair provenance、member display ID 或 source exclusion identity。
- 改變任何幾何 tolerance、300 mm hard constraint 或 connection reconstruction。
- 新增 persistence migration、UI 或 diagnostics 格式。

## Decisions

### D1：完整 relation preservation evidence 是 staged exact matching proof

`ProtectedCornerRelation` 應明確區分 `corner_source_identity` 與完整 relation preservation evidence。實作可將現有 `corner_identity` 重新命名為 `corner_source_identity`，並以一個 pure helper／typed key 統一產生下列 comparison tuple：

```text
corner_source_identity
strut_identity
terminal_name
waler_attachment
strut_attachment
fixed_length_mm
strut_hole_station_mm
```

committed proof 與 staged `CornerBraceConnection` 都經同一 helper 投影為相同語意。`waler_subject` 不直接放入上述 tuple，因為 Parent 在 staged state 合法地被 child 取代；它由 D2 獨立驗證。

候選數語意：

- 恰好一筆：進入 D2 target-child 驗證。
- 零筆：既有 relation 遺失或工程事實改變，拒絕。
- 多筆：staged state 存在無法證明唯一的真正 duplicate，拒絕。

這個 tuple 以可變的受保護工程事實證明 staged relation 完整保存，因此不宣稱提供獨立穩定 identity。若 fixed length、attachment 或 station 改變，exact matching 會得到零筆；此結果與 relation 完全遺失都安全拒絕，本 change 不進一步區分兩者的 diagnostics。若未來需要區分，應另案設計。

本設計不要求為 CornerBrace 新增永久 member key。`CornerBraceRepairSubjectKey` 屬 repair／replay owner，含 `target_kind` 與 repair geometry policy；把它借作一般切割 relation identity 會讓 split validator 依賴另一個 workflow，故不採用。

### D2：正確 child 仍由 `RelationTransfer` 決定

每筆 protected relation 先沿用目前條件，依 `strut_identity + terminal_name + old waler_subject` 找到唯一 `RelationTransfer`。D1 找到唯一 staged connection 後，validator 再解析其 `waler_id`，要求該 Waler 的 `waler_subject_identity()` 等於 transfer 的 `new_subject`。

這維持兩個單一責任：

- relation evidence 證明「原工程關係沒有被改寫」。
- `RelationTransfer` 證明「原 Parent terminal 被轉到正確 child」。

不得從接點距離、child list order 或 staged 顯示 ID 猜 target。

### D3：共用 validator 是唯一轉接語意 owner

`validate_preserved_corner_relations()` 保持 pure、無 mutation，並成為 shared-source CornerBrace relation preservation 的唯一 owner。`plan_split()`、`plan_cancel()` 與 `replay_waler_splits()` 不自行複製 match predicate；它們只提供各自的 frozen facts、staged result 與 transfers。

既有 rollback ownership 不變：

- 新切割／取消由 `DXFReviewWorkflow` 的 plan／commit transaction 保護 live state。
- replay 失敗回復該 operation 前狀態，將 operation 標為 `requires_review`。

### D4：不修改 persistence contract

`ProtectedCornerRelation` 是每次 mutation／replay 從目前 committed result 重新建立的 immutable proof，不進入 `WalerSplitState` schema。完整 relation evidence 只存在於 runtime typed facts，因此：

- 不修改 Review state version、`waler_splits` version、Project schema 或 Solver rows。
- 舊保存檔在 same-fingerprint replay 時自然使用新 validator。
- 不把 staged candidate 或 derived match 結果保存成第二份 truth。

### D5：數值與身分比較維持 fail-closed

attachment、fixed length 與 station 沿用現有 exact equality；本 change 不引入 rounding、epsilon 或 tolerance。source handles 仍使用現有 canonical normalization，Strut 與 Waler subject 仍由各自既有 identity helper 決定。

若未來 recognition 合法改變這些 derived facts，既有 stale／replay requires-review 機制應處理，不在本 change 以 fuzzy matching 自動接受。

## Architecture Alignment

本 change 沿用既有 Architecture，不修改 layer 或 dependency direction。

| Layer／subsystem | 責任 | 本次影響 |
| --- | --- | --- |
| DXF import pure facts | 從 committed result 凍結切割前工程事實 | `waler_split.py` 明確表示 source lineage 與 relation evidence |
| DXF relation validation | 比對 staged relations 並 fail closed | `waler_split_relations.py` 修正一對一配對 |
| DXF workflow transaction | plan／commit／rollback owner | 不改 ownership，只消費修正後 validator |
| Domain | 300 mm 與 connection station 規則 | 無修改 |
| Algorithms／Solver | 搜尋、評分、材料配置 | 無修改 |
| Presentation／Infrastructure persistence | UI、保存與 Project rows | 無修改 |

依賴仍是 DXF workflow／validator 使用 DXF models 與 Domain pure constraint；Domain、Algorithms 不依賴 DXF 或 UI。

## Single Source of Truth

- committed `DXFImportResult.corner_brace_connections` 是建立 pre-split relation evidence 的唯一 authority。
- staged `DXFImportResult.corner_brace_connections` 是 Gate 2 current facts 的唯一 authority。
- `RelationTransfer` 是 Parent terminal 到 child subject 的唯一 mapping authority。
- validator 只比較上述 frozen／staged facts，不回寫 protection snapshot，也不保存 derived match。

因此不會出現兩份互相競爭的 identity truth：source identity 只作 tuple 的一部分與 lineage，完整 tuple 只授予本次 mutation 的逐筆 preservation equivalence，不形成持久化 identity。

## Backward Compatibility and Persistence

- 既有沒有共享 CornerBrace source 的切割，comparison tuple 仍只會得到原本唯一候選，行為不變。
- 既有真正 missing／duplicate／changed-fact 案例仍拒絕。
- same-fingerprint saved split 不需 migration；重播使用目前 committed facts 與新 validator。
- 不新增或移除 serialized field，不提升 schema version。

## Rejected Alternatives

### 使用 `corner_brace_id`

顯示 ID 在重新辨識或來源遍歷順序改變後未被規格保證穩定，不能作 replay-safe identity。

### 只要 source 相同就任選第一筆

依賴集合順序，會把 CB27 的 protection 錯套到 CB28，破壞 fail-closed 契約。

### 使用最近接點或新增 tolerance

proximity fallback 會改變既有 exact engineering semantics，並可能接受真正改變的接點；本案沒有調整 tolerance 的需求。

### 重用 `CornerBraceRepairSubjectKey`

它屬 repair workflow，含 repair-specific geometry policy 與 target kind。切割 relation 已有足夠 facts，跨 owner 重用會增加不必要耦合。

### 新增持久化 CornerBrace UUID

會擴大到 recognition、persistence、migration 與 completed project compatibility；目前 transient relation evidence 足以解決問題。

## Risks / Trade-offs

- [兩筆 CornerBrace relations 的完整 evidence 真的完全相同] -> 視為無法證明一對一的真歧義並拒絕；不得任選一筆。
- [某條路徑自行複製 predicate 而產生 drift] -> 所有 split／cancel／replay 測試直接走共用 validator，不在 adapter 加特例。
- [Y1A regression 每次完整 recognition 成本較高] -> 合成 fixture 覆蓋完整錯誤矩陣；實際 Y1A 測試沿用 sample asset 的 skip gate，集中一次 recognition 並只驗證關鍵 W2 流程。
- [修正假歧義後暴露另一個合法 Gate 2 blocker] -> 測試分別斷言「shared-source 不再是拒絕原因」與最終結果；若另一 blocker 屬既有規格，停止並另案評估，不放寬本 change。

## Migration Plan

1. 先加入合成共享來源 relation tests，固定目前誤判與 fail-closed cases。
2. 修改 transient proof naming／helper 與共用 validator。
3. 驗證新切割、取消、same-fingerprint replay，再執行 Y1A／W2 28,000 mm regression。
4. 執行完整 Waler split regression 與 OpenSpec verification。

沒有資料 migration 或部署轉換。若需 rollback，只回退本次 validator／transient proof 變更；既有保存檔與 schema 不需回復處理。
