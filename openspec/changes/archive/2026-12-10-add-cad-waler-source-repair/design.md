# Design：未解決 Waler 來源的 CAD 工程線修補

## 閱讀導航

- **P0／現在必讀**：方案摘要、決策對照、D1「subject occupancy resolver」、D2「CAD request-envelope handshake」、D3「Workflow plan／commit」、D4「baseline resolver」。
- **P1／實作前閱讀**：改 split／source identity 時讀「Source subject 狀態表」；改 rebuild／diagnostics 時讀 D5 與「Affected-member 調查」；改 persistence 時讀 D7 與「Persistence proof」。
- **P2／需要時再讀**：D6 只處理排除／復原；D8 只處理 ID、width、material 與 candidate store；Risks／Migration 在整合前核對。
- **可先跳過**：Solver、材料最佳化、CornerBrace repair 與自動 recognition tolerance；本 change 不修改其規則。

## 方案摘要

UI 仍提供同一個「從 CAD 指定工程線」入口，但不再以「目前選到一支 member」綁定下一個 TEMP event。APP 先建立一次性 request，將 request 在記憶體綁到 exact source target、Review revision 與 fingerprint；LSP 回傳 request identity 與 WCS line。使用者明確採用後，Workflow 在隔離 result 內解析唯一既有 repair-eligible Waler，或確認 exact root 沒有任何競合工程 subject，再以完整 baseline facts 建立一支 Waler。後續共用既有正式化及完整重建，最後由 commit 一次取代 live Review state。

```text
選取 repair-eligible member／合格 unresolved root
        ↓
建立 source-bound target + CAD request lease
        ↓
LSP 回傳 request_id + generation + WCS line
        ↓
驗證 request；形成短生命 draft；使用者明確採用
        ↓
Workflow plan：occupancy resolve → existing update OR staged create
        ↓
formalize → terminal topology／relations／diagnostics／ReviewItems rebuild
        ↓
integrity failure → 零副作用   rebuild 完整 → commit（可帶 current blockers）
```

## 決策對照

| Decision | 行為與理由 | Spec | Tasks |
|---|---|---|---|
| D1 subject occupancy resolver | 「無 Waler」必須是無競合 durable engineering subject，不只無 visible member | repair spec／目標資格、split 與 stale scenarios | §1、§2、Stop Gate A |
| D2 request-envelope handshake | event 必須證明屬於目前 APP session／generation；selection 不是綁定證據 | repair spec／CAD request 與 stale scenarios | §1、§7 |
| D3 Workflow plan／commit | create、update、rebuild、diagnostics 與 confirmations 一次原子提交 | repair spec／rollback、blocker scenarios | §2、§3、§4 |
| D4 baseline resolver | 只從完整 source facts 建構；缺 layer、geometry、elevation owner 等即拒絕 | repair spec／baseline completeness | §1、§2、Stop Gate A |
| D5 全體 terminal discovery | 用全部目前 Strut／Brace 對 staged contact lines 重算，不只舊 connections | repair spec／新鄰接、ambiguous、unconnected scenarios | §2、§4 |
| D6 restore 後重新開始 | excluded source 先 restore；舊 request／draft 不跨 restore | repair spec／excluded／restored scenarios | §7 |
| D7 沿用 SourceManualOverride | exact-source formalization intent 已可持久化；不新增 schema | relink spec／Resume、EXACT_MATCH、changed-content | §5、Stop Gate B |
| D8 不從人工線猜 facts | width unknown、material unspecified 可保留；line 不賦予來源或標高 authority | repair spec／width、material、elevation scenarios | §1、§2 |

## Context

動機與產品流程見 `proposal.md`。本次 Design Discovery 直接檢查了 CAD bridge、Dialog、Workflow、Waler formalization、split state／replay／recovery、source exclusion／manual replay、elevation context、candidate points、validation 與 persistence。

現況的重要限制：

- `cad_builder.lsp` 使用單一 `%TEMP%/support_distribution_uv_cad_builder_temp.json`；ADDWALER 只寫 `event_id/type/operation/coordinate_space/data`，沒有 repair target、session 或 generation。
- `TempEventWatcher.last_event_id` 只存在目前 Python instance；APP／Dialog 重啟後無法證明殘留 event 屬於哪次 request。
- 現有 member repair 已採 immutable staged result，並用 exact source + optional split subject 找唯一 member。
- `WalerSplitState.active_subjects`／`hidden_subjects` 由結構 lineage 計算；`requires_review`、`disabled` 或 replay 失敗不等於 lineage 消失。
- `SourceGeometry` 只有 role、source handle、2D points、closed、layer、entity type；它不是完整的通用 Waler constructor evidence。
- `SourceManualOverride` 已保存 exact source、WCS endpoints、geometry source、formalization intent 與 optional Waler subject。現有 saved loose-LINE replay 已有一條窄的「零 member 時建立 Waler」路徑。

## 專有名詞

- **exact root source**：`role == waler` 與完整 normalized root handles 所形成的來源身分，例如 `waler:A|B`。
- **engineering subject occupancy**：任何足以表示該 root 已有一個 Waler 工程 subject、lineage 或待處理 manual subject 的 durable state；不以目前是否 visible 判斷。
- **supporting root fact**：服務同一 pristine root 的事實，例如 active exact-root elevation assignment；它可供 baseline 使用，但不能指向 child、alias、其他 owner 或 requires-review 狀態。
- **source-bound target**：APP 內的一次修補目標，包含 role、exact source、optional member／split subject、base revision、source fingerprint 與 occupancy signature。
- **CAD request lease**：短生命、不可持久化的 request envelope；request identity 只在目前 APP session 與 generation 有效。
- **mutation integrity failure**：target／request／source／occupancy／baseline／staged rebuild 無法完整驗證；整筆拒絕。
- **current engineering blocker**：重建完整後依目前 facts 仍成立的連接或工程錯誤；提交新 state，但 `can_import == false`。

## Goals / Non-Goals

**Goals:**

- 讓 existing-member 與 pristine unresolved-root repair 共用一份 source identity、baseline、formalization、rebuild、commit 與 persistence contract。
- 對 split、hidden、orphan、manual、requires-review 與 double-Waler state 採 fail-closed eligibility。
- 讓 CAD event 可證明 request 歸屬；APP 重啟、generation 更新、selection 改變或 source state 改變不得誤採舊線。
- 只在 source facts 足以建立有效 baseline 時 source-create；所有 live mutation 由 Workflow 原子提交。

**Non-Goals:**

- 不讓 unresolved source 先成為 live provisional Waler。
- 不從人工線推斷 source handles、split subject、width、material、elevation 或 source grouping。
- 不替通用 HATCH／MLINE／INSERT 發明缺少的 transform、path order、world Z 或 envelope authority。
- 不修改 split／double-Waler 功能、automatic recognition、Solver 或 schema。

## Architecture Alignment

本 change **沿用既有 Architecture，不改 layer direction**。

| Layer／模組 | 責任 |
|---|---|
| Infrastructure／`cad_builder.lsp`、`cad_builder.py` | request/event 檔案格式、讀取、驗證、一次性 consume／reject；不解析 Review source |
| Presentation／`dxf_import/dialog.py` | 建立 request lease、顯示 source target、保存尚未採用的 WCS draft、呼叫 Workflow；不建立 Waler |
| Application workflow／`review_workflow.py` | eligibility、occupancy snapshot、plan／commit、revision／fingerprint guard、confirmations 與 Review projection |
| Pure DXF repair／`waler_engineering_line_repair.py` 與小型共用 helper | baseline descriptor 驗證、staged create／update、formalization 與 downstream rebuild |
| Existing persistence／source exclusion／recovery | capture、serialize、hydrate、same-content replay、changed-content disposition |

Dependency 維持 `Presentation → Workflow → DXF operations/models`。live single source of truth 仍是 Workflow 的 `world_result/result/problem_records/review_items/review_confirmations/revision`；CAD request 與 draft 是 operation-local intent，不能被 persistence 或 validation 當成工程 state。

## Planning Review／調查證據

### Source subject 狀態表

| 狀態 | Durable owner／identity | 是否佔用 exact root | Source-create | Member repair | Resolver／恢復方式 |
|---|---|---:|---|---|---|
| Pristine unresolved root | active source ReviewItem + complete root facts，無其他 owner | 否 | **可**，但須 baseline／elevation 完整 | 不適用 | exact root eligibility service |
| Hidden parent | split operation 的 target subject、`hidden_subjects`、node input | 是 | **拒絕** | hidden 時不可由 root 操作 | 先用既有 split cancel／restore；再重新計算 eligibility |
| Visible split parent | member + root／node subject | 是 | **拒絕** | 只依既有 member eligibility | member ID + exact split subject |
| Split child／leaf | child member、operation children、`active_subjects` | 是 | **拒絕**，即使只有一個 child | **可**，沿用既有 split-member repair | member ID + child subject |
| Cancelled split（已完整清除） | operation、child input、hidden／active subject 均已移除 | 視其他 state | 僅在 occupancy 重算為零時可 | 視目前 member | cancel commit 後建立新 plan；舊 plan stale |
| Missing／orphan child | operation／node input／catalogue 有 lineage，但 current member 缺失 | 是 | **拒絕** | 不猜 member | 完成 recovery 或安全 cancel；不可把 root 當新來源 |
| Existing provisional Waler | exact source + optional subject member | 是 | 不走 source-create | **可**，依既有 repair eligibility | exact member resolver |
| Existing automatic formal Waler | exact source member | 是 | **拒絕** | 互動 repair 依既有 eligibility；saved replay 另有受控 replacement | 不把 automatic member 當 unresolved source |
| Existing manual formal Waler | exact source + manual authority member | 是 | **拒絕** | **可**，更新同 member | exact member resolver |
| Invalid manual subject | pending／parsed override 無唯一 current target | 是 | **拒絕** | 不猜 target | 保留 needs-review／由使用者取消或重新處理 |
| Requires-review subject | split、manual、elevation或 recovery decision | 是或有競合 authority | **拒絕** | 只對仍唯一可定位 member 開既有工具 | 先解決 requires-review；不得用 create 洗掉狀態 |
| Excluded source | `ExcludedSource` exact root | 是（dormant） | **拒絕** | 不可 | 先 commit restore；restore 不建立 Waler |
| Restored source | exclusion 已移除，recognition／lineage／manual／elevation 重算 | 重新判斷 | 只有重新判定 pristine 才可 | 視 current member | 舊 request／plan 一律 stale，重新選取 |
| Quarantined／conflicting | changed-content quarantine、重複 source、cardinality collision | 是／不唯一 | **拒絕** | 不猜 target | recovery disposition 或明確清理衝突 |
| Qualified source catalogue geometry | 無formal owner的qualified geometry alternative | 否，屬baseline supporting fact | 可供resolver取facts；仍須通過其他gates | 不適用 | entry本身不建立authority或member |
| Lineage-owned／conflicting catalogue record | failed parent、orphan lineage或與其他owner衝突的template | 是 | **拒絕** | 僅由對應recovery使用 | 不可把lineage record當成pristine source |
| Double-Waler subject | pair metadata／paired child／layout axis | 是 | **拒絕** | 沿用 double-Waler 既有入口 | 不以 root source-create 覆蓋 pair |
| Exact-root active elevation fact | 同一 pristine root 的 supporting fact | 否，但為 baseline 必要 authority | 可供建立 | 視 member | owner、group、status 必須唯一且 active |
| Child／alias／requires-review elevation owner | 非 root 或非 active owner | 是競合／不完整 | **拒絕** | 視既有 member | 不把 0 或歷史 group 值當 fallback |

**結論：** unresolved-source create 的「零支」是零個競合 Waler engineering subject，而不是零個 visible member。ReviewItem 只提供入口投影，不能單獨證明 pristine root；resolver 必須同時檢查 members、split roots／operations／node inputs／active／hidden subjects、source catalogue的fact／owner分類、pending manual overrides、exclusion、recovery／quarantine、double-Waler與elevation ownership。

### CAD bridge 現況與缺口

現行 event 只有 `event_id`、`type`、`operation`、`coordinate_space`、optional update `target_id` 與 `data`。ADDWALER 沒有 `target_id`；單一 TEMP 檔可跨 Dialog／APP restart 留存；watcher 的 `last_event_id` 不持久。故「目前 selection + 下一個 Waler event」不是 target binding。

採用的 repair request envelope：

| 欄位 | Owner | 用途 |
|---|---|---|
| `protocol_version` | APP／LSP | 拒絕不相容格式 |
| `purpose=dxf_waler_repair` | APP／LSP | 與主畫面 add／update／cancel channel 分流 |
| `session_nonce` | APP | APP restart 後舊 request 無效 |
| `request_id` | APP | 對應記憶體內唯一 source-bound target |
| `generation` | APP | 同一 UI session 只接受最新 request |
| `expected_type=waler` | APP／LSP | role gate；event type 仍須再次驗證 |
| `event_id` | LSP | one-slot event consume identity；不取代 request identity |
| normalized WCS endpoints hash | Python | adoption snapshot／payload identity；不宣告 source membership |

APP request map 保存 exact source、optional member／split subject、base revision、source fingerprint、occupancy signature。LSP 只讀取固定 envelope 並把 request fields 複製到 event；它不需要理解 source handles。Python 只有在 request 仍 active、generation 最新、event role／purpose 正確且 current target snapshot 未失效時才形成 draft。

Tagged stale repair event 可依 exact `event_id` 安全 reject／consume並顯示原因，避免永久阻塞 one-slot bridge；update、cancel、未標 repair purpose 的 event 仍保留給既有主畫面 consumer。APP 關閉、選取改變、restore／exclusion、revision／fingerprint／occupancy 改變或新 request 建立，都撤銷舊 request 與 draft。

### Baseline Waler facts 矩陣

| Fact | Automatic recognition | Saved loose-LINE replay | Existing member repair | Proposed source-create |
|---|---|---|---|---|
| Exact source／role | recognition candidate | override + exact LINE geometry | existing member | target + occupancy resolver，必須完整一致 |
| Layer／entity types | candidate facts | 一個 layer、全為 top-level `LINE` | preserve member | baseline descriptor 必填；不得只信 ReviewItem |
| Geometry／order／transform／world Z | importer-specific recognition evidence | exact 2D LINE source + saved WCS line | preserve member facts | 只有 resolver 可證明所需 facts 才合格；缺 transform／path／Z／order 時拒絕 |
| Elevation owner／status | recognition context | 目前 replay 未完整證明 source-create elevation lifecycle | preserve／reconcile | exact root owner／group 唯一且 active；不得使用歷史值或 ongoing Review 的 implicit 0 |
| Formal line | automatic candidate | saved WCS endpoints | new adopted endpoints | adopted CAD WCS endpoints |
| Authority／contact state | automatic／provisional／formal | manual_repair／formal | change to manual_repair／formal | manual_repair／formal only after staged validation |
| Width／width state | recognition evidence | `0.0`／`unknown` | preserve；非 unique auto material 可清空 | preserve proven source width；否則 `unknown`，不可猜 |
| Material | recognition／width policy | blank／unspecified | preserve manual；清除不再有依據的 auto-width material | proven source fact only；否則 blank |
| Split／double subject | recognition state | none | preserve exact subject | 必須是 pristine root；不得建立 split／double subject |
| Member ID | recognition allocation | smallest free `W<n>` | preserve ID | staged smallest free `W<n>` over all current IDs；commit 前不消耗 live ID |
| Candidate points | builder／recognition | formalization adds adopted pair | formalization + affected rebuild | formalization 建立 target pair；commit 後 store 從所有 members 重建 |
| Persistence | captured if manual input | `SourceManualOverride` | `SourceManualOverride` | 同一 fields；不得新增 second truth |

`SourceGeometry` 本身不包含通用 constructor 所需的 transform、block path、source order、world Z 或 envelope authority。現有 narrow replay 只安全處理 exact、同 layer、top-level LINE 且具有 `WALER_LOOSE_*` current error 的來源。因此實作必須先建立 baseline descriptor／eligibility matrix；能完整證明的 source kind 才開放。無法證明時回報缺少的 fact 並保持 unresolved，不以通用 `Waler(...)` 預設值掩蓋缺口。

Width unknown 與 material unspecified 是已存在、可表示的 current state，不是自動的 mutation integrity failure；是否形成 Review blocker依既有 validation。Elevation owner、source identity、有效 WCS line 與 staged rebuild completeness 則是 source-create integrity 前置條件。

### Affected-member discovery 調查

現有 `_rebuild_manual_terminal_state` 的實際輸入是：

1. `baseline` 的**全部** Strut／Brace 轉成 member facts，且不重用舊 provisional Waler identities。
2. `staged.walers` 的**全部** current canonical contact lines。
3. 目前 elevation compatibility gate。

它以新 topology evidence／issues 是否提到 target，加上舊正式 connection 是否提到 target，建立 affected set。因此 source-created Waler staged 後，可以發現原本 unconnected、但新線附近的 Strut／Brace，也可辨識 unique／ambiguous／unconnected outcome；不需要先有舊 connection。

實作限制：baseline 必須保持 pre-create 的 Strut／Brace 集合，staged 必須包含新 target；不得把 affected discovery 簡化成搜尋 `from_waler/to_waler`。每個 affected member 必須有唯一 current assessment；缺 verdict、identity collision 或部分重驗皆屬 integrity failure。完成後才替換 scoped diagnostics、重建 component associations、double-support candidates、CornerBrace attachments、duplicate diagnostics、candidate points 與 associations。

### Mutation integrity failure 與 current blocker

| 類型 | 例子 | 結果 |
|---|---|---|
| Mutation integrity failure | stale request／generation、revision／fingerprint／occupancy 改變、source facts 不完整、elevation owner 不唯一、line 無效、member cardinality 衝突、affected assessment 缺漏、例外、staged equality 不符 | 拒絕；live member、ID、decision、confirmations、diagnostics、revision 全部不變 |
| Current engineering blocker | unconnected、terminal ambiguity、overlap、association ambiguity、contact review、目前 validation 產生的其他 error | 提交完整新 Waler 與新 Review state；`can_import == false` |

不得以「還有 error」判定交易失敗，也不得以隱藏 error 換取 commit。

### Persistence proof

目前 code evidence：

- `SourceManualOverride` 已保存 role、exact source、display ID、geometry source、WCS endpoints、formalization flag 與 optional Waler subject。
- parser 只有在 role=Waler、manual geometry source、endpoints 完整時接受 formalization flag；一般 `cad_manual`／`manual_candidate_points` 不會自動升級 authority。
- capture 可從 manual formal Waler 產生 root override；same-fingerprint replay 可對 narrow loose-LINE 的零 member狀態建立一支 Waler，再呼叫同一 formalization rebuild。
- changed-content recovery 已將 exact manual formalization 設為 `requires_review`／`disabled`，不直接 replay。
- 既有 mapping round-trip、member capture/replay 與 narrow loose-LINE direct replay 測試通過。

尚未證明的完整鏈：

```text
unresolved source → CAD adoption → staged create → commit
→ capture override → project serialize → parse／hydrate
→ same-fingerprint replay → complete rebuild
→ same exact-source manual Waler + current relationships／diagnostics／ReviewItems
```

這條鏈是 Stop Gate B。現行 project schema 為 6、Review state version 為 2；既有欄位足以表達決策，所以本 change 不新增欄位、不升版。若實作發現必須持久化 request、generation、baseline snapshot 或其他新 authority，必須停止 Apply 並回到 Planning Review，不得順便改 schema。

## Decisions

### D1. 使用完整 subject occupancy resolver

source-create eligibility 由 pure resolver 回傳結構化結果：exact root、current engineering subjects、supporting root facts、conflicts、eligible flag、reason 與 occupancy signature。signature 必須涵蓋會改變 create／update 語意的 split、manual、catalogue、exclusion、recovery、double-Waler 與 elevation ownership state。

既有 member repair 仍使用 member ID + exact source + optional split subject。unresolved root 路徑只有在競合 subject 數為零時成立；plan 後若新增 split child、恢復 hidden parent或出現任何占用，commit 判 stale，使用者必須重開工具。

**Rejected：**只計算 `result.walers`。這會把 hidden parent、orphan lineage 與 requires-review intent 誤當可重建 root。

### D2. 使用 request-envelope handshake 綁定 CAD event

APP 以獨立 request envelope 與記憶體 target map 建立 repair lease；LSP 將 opaque request identity 複製到 event。binding key 為 `session_nonce + request_id + generation + purpose + role`；exact source、base revision、fingerprint 與 occupancy signature由 APP map 持有。event payload hash只識別採用的 CAD pair，不提供 source membership authority。

Dialog 不再以 current selection 認領沒有 request identity 的 ADDWALER event。舊 event、另一來源 event、錯誤 role、update、cancel與已撤銷 request均不形成 draft或改 live state。

**Rejected：**沿用 `event_id + current selection`。`event_id` 只防目前 watcher 重複，不能跨 restart 證明 target。

**Rejected：**以 geometry proximity 綁來源。相近線可能屬於不同 root，且無法防止 stale event。

### D3. Workflow plan／commit 是唯一交易邊界

plan 保存 target、adopted CAD pair identity、base revision／fingerprint／occupancy signature，以及完整 staged world/result/problem records/ReviewItems/confirmations。plan 不改 live candidate store、member ID allocator、diagnostics 或 revision。

commit 重新取得 current resolver 結果，重驗 request adoption、revision、fingerprint、source、subject／member cardinality、excluded state、line、baseline descriptor與 staged equality。全部成立才一次取代 live state、重建 candidate store、更新 revision並計算 confirmation invalidation。

**Rejected：**先插入 Waler 再逐步 rebuild。中途失敗會留下正式 member 與舊關係混合。

### D4. 共用 baseline descriptor 與 staged member factory

從 saved loose replay 抽出小型共用 helper，但不把 loose-LINE 條件假定為所有 source。helper 接受已驗證 descriptor，負責 member ID、source metadata、unknown／proven width、material、authority baseline與 staged insertion；interactive create與same-fingerprint replay使用同一 helper。

source-create 只建立 pristine root、無 split／double subject的一支 baseline Waler。人工 authority在正式化 validation成功後才成立。ID 取目前全部工程 member ID 中最小未使用 `W<n>`，只存在 staged result；rollback不消耗 live ID。

### D5. 共用正式化與全體 terminal rebuild

staged target 建立後呼叫既有 `formalize_waler_engineering_line` semantic core。若現行 API 把「必須先有 eligible member」與 rebuild 綁死，只拆出最小 pure core；不得複製 validation或另寫 source-create connection algorithm。

affected discovery 保持「全部 baseline Strut／Brace × 全部 staged contact lines」。對 target 的新 unique、ambiguous與unconnected關係都必須重新評估。只有完整 current assessments可授權 diagnostics replacement與 downstream projection。

### D6. Exclusion／restore 重新建立 target

excluded source不建立 request。restore完成後，recognition、split lineage、manual decisions與elevation ownership都可能改變，因此任何舊 request／draft／plan失效；使用者重新選取後才可建立新的 source-bound target。restore本身不建立 member。

### D7. 沿用 SourceManualOverride，request 不持久化

commit後由 live manual formal Waler capture既有 override fields。request/session/generation、UI draft、baseline snapshot與member ID不是durable decision，不寫入 review state。same-fingerprint與`EXACT_MATCH`以current source facts重新解析；changed-content不套用舊line，只產生`requires_review`／`disabled`。

### D8. 人工線不建立其他工程 authority

adopted line只決定formal engineering／contact line與candidate provenance。source width若無唯一證據維持`unknown`；material無證據維持unspecified；elevation必須由current exact-root owner提供。新 Waler建立後candidate store從committed members重建，不以synthetic source owner污染member-based index。

## Backward Compatibility

- 一般主畫面 ADD／UPDATE／CANCEL event 保留既有 contract；只有`purpose=dxf_waler_repair`事件套用request驗證。
- 既有 member-based Waler point-list／CAD repair與split-member resolver保持行為；新增測試防止source path改變它們。
- 舊 review state沒有新欄位；一般 geometry override不會取得formalization intent。
- changed-content policy維持fail-safe，不因source-create能力而自動復活舊member。

## Risks / Trade-offs

- **[LSP request檔殘留]** → session nonce、purpose與active request map使舊檔無法取得authority；tagged stale event按exact event ID安全reject／consume。
- **[過度寬鬆source facts建立無效Waler]** → baseline descriptor採allowlist／completeness gate；先證明source kind，再開放。
- **[過度保守occupancy阻擋可修來源]** → resolver回傳具體owner與resume action；不以create洗掉requires-review狀態。
- **[create後漏掉新鄰接member]** →沿用all-members topology discovery，Stop Gate A以unconnected／unique／ambiguous fixtures證明。
- **[persistence partial replay]** → Stop Gate B要求完整save／hydrate／replay鏈與零partial-state失敗測試。
- **[shared workspace drift]** →只修改本change既有五份artifact；Apply前重新核對實作基線。

## Migration Plan

1. 先實作resolver、request contract、baseline descriptor與pure staged core；不接UI。
2. 通過Stop Gate A後完成diagnostics／confirmation與persistence；通過Stop Gate B。
3. 最後接Dialog共同入口與LSP request envelope，執行focused及expanded regression。
4. persistence無migration；若出現必須新增durable field的證據，停止並回Planning Review。
5. rollback可移除新UI eligibility與repair request path；既有state因未升schema仍可由舊路徑讀取。

## Open Questions

無會改變spec、approach或tasks的未決問題。實作只能在baseline completeness matrix內逐一證明可支援的source kind；不能把未證明source kind視為implementation自行選擇。
