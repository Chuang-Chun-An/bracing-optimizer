# Spec Delta

## 閱讀導航

- **P0／必讀**：「人工圍令正式化 decision 不得跨內容靜默轉移」；本次只修改這個既有 Requirement，使 decision 的 subject 可安全對應既有 Waler 或尚未形成 member 的 exact Waler source。
- **P1／條件式閱讀**：實作 same-fingerprint Resume／`EXACT_MATCH` 時閱讀 round-trip、subject occupancy 與 replay failure scenarios；實作 changed-content recovery 時閱讀 disposition scenarios。
- **P2／可先跳過**：本 capability 的 CornerBrace、高程、切割紀錄與一般 relink requirements 未變，與本次 Waler source repair 無直接關係。

## MODIFIED Requirements

### Requirement: 人工圍令正式化 decision 不得跨內容靜默轉移

系統 SHALL 將已採用的 Waler 人工正式化視為與 Waler role、exact source identity、採用 WCS 起終點、工程線輸入來源及明確正式化意圖綁定的人工 decision。decision 的 subject MAY 是採用時已存在的 exact-source Waler，或由當時尚未形成 member 的 exact Waler source 建立的一支 Waler；member display ID 或幾何相近不得取代 exact source identity 成為 decision identity。

Paused Review 以相同 source fingerprint 恢復，或透過 `EXACT_MATCH` 重新連結來源時，系統 MUST 完整保留該 decision；恢復 live Review 後仍 MUST 依目前 validation，以 exact source 的目前狀態重建或更新一支人工 formal Waler 與 downstream state。若 exact root 目前沒有 visible member，replay只有在source baseline facts完整、exact-root elevation owner可用，且沒有hidden／split／orphan／manual／requires-review／lineage-owned或conflicting catalogue／double-Waler或其他競合engineering subject時，才 SHALL依相同的一來源一構件與staged rebuild contract重建一支；若已有唯一且可安全解析的對應Waler，replay SHALL更新該構件；任何競合subject、cardinality衝突或baseline缺口均 MUST使replay失敗並保留可處理的exact-source decision。系統不得靜默退回自動winner、建立第二支Waler、猜測child／owner或留下partial state。

候選 DXF fingerprint 不同時，compatible recovery MUST 以候選重新辨識結果為基底，且 MUST NOT 依一般 critical-member geometry matching、相同或相近位置、相同顯示 ID，或舊人工端點 replay 成功，就自動轉移人工正式化 authority。若 changed-content 候選仍存在相同 Waler role 與 exact source identity，且該 exact source 目前是可處理的 provisional Waler 或 active unresolved Waler source，舊 decision SHALL 不套用並分類為 `requires_review`；若 exact source identity 不再存在、角色改變、來源已排除或 subject 已無法定位，舊 decision SHALL 分類為 `disabled`。兩種分類均不得讓舊人工 formal line、diagnostic suppression、舊 member existence 或 downstream connections 影響 recovered engineering state。

若 changed-content 候選的同 exact source 已由目前 recognition 自動形成 formal Waler，recovered Review SHALL 使用候選自己的自動結果，舊 decision SHALL 不套用並分類為 `requires_review`。只有使用者在 recovered Review 中重新預覽、明確採用並通過目前 formalization validation 後，該 exact source 才可再次取得人工 formal authority。系統 MUST NOT 從 legacy `selection_source`、一般 manual endpoint、CAD geometry override 或舊 member 是否存在推定正式化意圖。

人工正式化decision的durable內容 SHALL只使用既有manual override欄位；CAD request／session／generation、UI draft、staged baseline snapshot與暫時member ID MUST NOT持久化成第二份authority。本change MUST保持目前project schema 6與`review_state_version == 2`相容，且不得只為source-created Waler新增schema欄位或migration。capture、serialize、parse、hydrate與replay任一步驟失敗時，系統 MUST保留原paused／recovery transaction的零副作用，不得留下partial Waler、relationships、diagnostic suppression或confirmation變更。

#### Scenario: Same-fingerprint Resume 保留人工正式化

- **WHEN** paused Review 以相同 source fingerprint 恢復，且人工正式化 decision 的 exact Waler subject 與採用線仍通過 validation
- **THEN** 系統 SHALL 恢復該人工 formal line、正式化 provenance 與由目前 result 重建的 downstream state
- **AND** MUST NOT 要求使用者只因暫停／繼續而重新採用

#### Scenario: Same-fingerprint Resume 重建來源建立型圍令

- **WHEN** paused Review 以相同 source fingerprint 恢復，且 decision 是由當時未形成 member 的 exact Waler source 採用 CAD 線而建立
- **THEN** 系統 SHALL在目前baseline與subject occupancy仍合格時，對exact source重建或更新且僅更新一支人工formal Waler
- **AND** replay MUST 使用目前 validation、staged rebuild 與 atomic commit contract

#### Scenario: Source-created decision 完整 round-trip

- **WHEN** source-created manual Waler已commit，Review被保存、序列化、解析並由新的Workflow hydrate相同fingerprint來源
- **THEN** replay SHALL恢復相同exact source、WCS line、input source、formalization intent與manual authority
- **AND** relationships、diagnostics、ReviewItems、confirmations、revision與`can_import` SHALL由目前result完整重建，不得沿用序列化的舊衍生state

#### Scenario: Zero visible member 但 hidden parent 存在

- **WHEN** same-fingerprint或`EXACT_MATCH` replay找不到visible Waler，但exact root仍有hidden split parent
- **THEN** replay MUST NOT建立root Waler，並 SHALL將decision保留為需要處理的exact-source subject
- **AND** split lineage、elevation state與candidate result MUST保持current semantics

#### Scenario: Orphan 或 invalid manual subject 阻止 replay create

- **WHEN** exact root仍有missing／orphan split lineage、invalid manual override、requires-review或quarantined subject
- **THEN** replay MUST失敗且不得以saved line建立替代root Waler
- **AND** recovery summary SHALL提供可定位的needs-review／disabled disposition，不得猜測owner

#### Scenario: Exact Match Relink 保留人工正式化

- **WHEN** paused Review 透過 `EXACT_MATCH` 候選重新連結來源
- **THEN** 人工圍令正式化 decision SHALL 與其他既有 Review state 一起完整保留
- **AND** Relink MUST NOT 新增只因該 decision 而產生的 `requires_review` entry

#### Scenario: Changed-content 中 exact provisional subject 仍存在

- **WHEN** compatible recovery 的候選內容不同，但相同 Waler role 與 exact source identity 的可處理 provisional Waler 仍存在
- **THEN** 系統 SHALL 不套用舊人工 formal line，將 decision 分類為 `requires_review`
- **AND** recovered Review SHALL 顯示 candidate-based provisional state，等待使用者重新採用

#### Scenario: Changed-content 中 exact unresolved source 仍存在

- **WHEN** compatible recovery 的候選內容不同，但相同 Waler role 與 exact source identity 仍是 active、未排除且目前可定位的 unresolved source
- **THEN** 系統 SHALL 不重建舊人工 Waler，將 decision 分類為 `requires_review`
- **AND** recovered Review SHALL 顯示 candidate-based unresolved source，等待使用者重新指定並採用 CAD 線

#### Scenario: Changed-content 中 exact subject 不再存在

- **WHEN** compatible recovery 的候選內容不同，且人工正式化 decision 的 exact source identity 不再存在、角色改變、來源已排除或無法定位可處理 subject
- **THEN** 系統 SHALL 不套用舊 decision 並將其分類為 `disabled`
- **AND** geometry-only rebind MUST NOT 把人工 authority 或舊 member existence 轉移至另一支 Waler

#### Scenario: Changed-content 候選已自動 formal

- **WHEN** compatible recovery 的候選內容不同，且同 exact source 的候選 Waler 已可由目前 recognition 自動形成 formal contact line
- **THEN** recovered Review SHALL 使用候選自己的自動 formal result
- **AND** 舊人工正式化 decision SHALL 不套用並分類為 `requires_review`，直到使用者決定是否仍需人工覆寫

#### Scenario: Legacy 一般人工幾何沒有正式化意圖

- **WHEN** paused state 只有一般 `manual_candidate_points` 或 `cad_manual` geometry selection，沒有人工圍令正式化 decision
- **THEN** Resume 或 Relink MUST 保持既有 geometry replay contract
- **AND** MUST NOT 因 geometry replay 成功而清除 envelope／contact-face blocker、升級 provisional Waler 或從 unresolved source 建立 Waler

#### Scenario: Replay 發現同來源多支圍令

- **WHEN** same-fingerprint Resume 或 `EXACT_MATCH` replay 發現 decision 的 exact source 對應多支 Waler
- **THEN** replay MUST 失敗並保持恢復交易的零副作用
- **AND** 系統 MUST NOT 猜測 member、合併構件或把 decision 套用至其中一支

#### Scenario: Replay baseline 或 elevation facts 不完整

- **WHEN** same-fingerprint或`EXACT_MATCH` replay的exact source缺少必要baseline facts，或elevation owner／group缺失、不唯一或不可用
- **THEN** replay MUST保持source unresolved並將decision標示為需要重新檢查
- **AND** MUST NOT使用人工line、implicit 0、歷史group值或constructor預設補足facts

#### Scenario: Replay failure 不留下 partial state

- **WHEN** source-created decision replay在member allocation、formalization、affected rebuild、diagnostic projection或commit任一步驟失敗
- **THEN** recovered live Review MUST保留失敗前完整candidate-based state
- **AND** MUST NOT留下partial Waler、已消耗ID、舊diagnostic suppression、部分connections或confirmation invalidation

#### Scenario: CAD request state 不持久化

- **WHEN** Review在有active或已完成CAD repair request後保存並重新開啟
- **THEN** request identity、session nonce、generation與未採用draft MUST NOT恢復
- **AND** 只有commit後captured的manual formalization decision可依本Requirement replay

#### Scenario: 現有 schema 版本保持相容

- **WHEN** source-created manual formalization decision被保存與重新載入
- **THEN** project SHALL維持目前schema version 6且Review state SHALL維持version 2
- **AND** decision MUST使用既有欄位完成round-trip，不得要求migration
