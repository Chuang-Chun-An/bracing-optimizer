# 工程修改影響計畫與部分成果保存設計

## 閱讀導航

| 分級 | 現在要讀什麼 | 何時需要 |
| --- | --- | --- |
| P0 現在必讀 | D1 欄位矩陣與 D2 保留／清除單位 | 確定「受影響」的工程邊界 |
| P0 現在必讀 | D3 修改前確認交易 | 確保取消沒有正式副作用 |
| P0 現在必讀 | D4 單支與整體狀態 | 理解部分成果仍可用的意思 |
| P1 實作前閱讀 | D4「逐支來源標記」、D5 Editor／投影；D6 cache／operation | 處理人工來源、結果畫面或 Solver 入口前 |
| P1 實作前閱讀 | D7 persistence 與 Architecture Alignment | 寫保存與交易整合前 |
| P1 實作前閱讀 | D9 R1～R3 清單及待確認項目 | 實作 ID 轉移前必須逐項核對，不猜測未知引用 |
| P2 需要時再讀 | D8 證據與驗證、風險及部署 | 查回歸基線；其餘 Solver 搜尋細節可先跳過 |

先讀 [proposal](proposal.md) 的「逐支選取與整體評估」，精確可觀察行為見 [影響規格](specs/engineering-input-change-impact/spec.md) 與 [生命週期規格](specs/partial-result-lifecycle/spec.md)。本設計依目前工作樹的程式與測試作只讀調查；該工作樹已有其他 changes，不以 HEAD 代替現況。

## 方案摘要

Application 接受完整 proposed edit，準備 old/new dependency facts 與不可變影響計畫。計畫把「清除布局」「保留布局但撤銷整體結論」「cache／operation effects」分開。UI 顯示確切 effects，接受後以目前 state 再檢查並原子採用。ProjectResultModel 是布局、可見性、lifecycle 與 persistence projection 的唯一 owner。

```text
完整 draft → 既有解析／驗證 → no-op?
  → 只讀前後相依比較 → 準備完整 outcome／summary
  → 有成果 effects：確認或丟棄；無成果 effects：直接提交
  → stale 檢查／必要時重新確認 → 一次 commit → UI projection
```

影響計畫只是待接受的提案，不是第二個正式 model。這裡的「有效輸入」是某項布局／評估真正讀取的正規化輸入，並不表示已通過求解 gate。「整體狀態」是某次評估／搜尋證據對目前資料的適用性，不是新的工程限制。

## 決策對照

| Decision | 選擇與理由 | 拒絕的主要替代方案 | 對應規格／任務 |
| --- | --- | --- | --- |
| D1 | 先以 A＋A1 對齊明確改名身分，再比較其他有效 inputs | ID 字串改變就失效；table-wide 清除 | impact「依修改前後…」「構件重新命名…」；1.x |
| D2 | 普通單支保留；shared 依實際共同單位；直接清除受影響布局 | 全區刪除、重驗救回、保留半組 | impact「雙路…」；2.x |
| D3 | 先 stage、顯示 effects、接受後重查再 commit；ID／成果／連接／高程引用同次採用 | 先改值或只搬部分引用；cancel 時 rollback | impact「有成果…」「取消…」「確認須…」「構件重新命名…」；5.x |
| D4 | 布局、coverage、工程評估、搜尋結論及逐支來源分開；缺標記為 unknown | 用 valid 混合狀態或將無來源舊方案猜成自動 | lifecycle 前兩條與「支撐布局來源…」、global delta；2.x |
| D5 | 所有 consumers 共用適用性投影；partial Editor 只重算可用範圍 | 每個畫面自行推導或縮短 plans 當全區 | lifecycle「所有畫面…」、support editor delta；6.x |
| D6 | 接受且有成果 effects 時全 snapshot 失效／取消 running、清兩類 cache | 本輪做 scoped 取消或部分 cache 保留 | lifecycle「有成果 effects…」「兩類 runtime 快取…」；3.x |
| D7 | schema 4 選用 item lifecycle metadata，load 不重驗 | schema migration 或由 loader 補 current verdict | schema delta、lifecycle「修改與保存…」；4.x |
| D8 | 依現有特徵測試加 observable regressions | 只驗新 helper 或修改演算法使測試過 | tasks 7.x |
| D9 | 列已確認 code paths／ID 引用與待確認邊界 | 任意遞迴替換未知 JSON 或自行設計 runtime mapping | impact 改名／schema rename 往返；1.3、5.6 |

## 現況脈絡（Context）

- `ProjectService.plan_input_change()` 只接 table／field，沒有 old row／new row 或 result context；工程表與 inventory 一律要求清成果。
- `main._commit_project_field_edit()` 先改 live row，才呼叫 `_handle_input_data_changed()`；Jack 與 RequiredJoints 也有自己的完整 draft 入口。目前不能在這些入口清除前取消。
- `_invalidate_solver_state_after_input_change()` 呼叫 result model `clear()`，連全部 result_items、last_calculated_time、persisted_payload 與兩類 runtime cache 一起清。
- `SupportInputBuilder` 的 config 與 geometry adjacency 是兩層；`WalerInputBuilder.build_all()` 把連接端點及四個 brace offsets 投影成每支 forbidden_points。
- Support 一個 result item 以 Zoning 為 key 保存 GlobalSolution.plans，逐支可見性另存；Waler 以每支方案 item 保存。`stage_waler_global_result()` 將整場摘要複製到每支 `global_search_diagnostics`，沒有獨立正式全域 aggregate。
- `SolverOperationRegistry` 已有 snapshot／execution／cancellation identity，但只登記 kind，既有 `invalidate_open_and_running()` 取消全部；工程欄位修改未使用該全取消 primitive，CAD 另有全取消路徑。
- 保存驗證已允許普通部分 plans，但要求 retained shared 組含全 members、effective piles 與 placements 一致；不能只改一個 plans 清單就視為全部完成。
- 現有 SupportPlan、`serialize_support_plan()` 與 Main `_adopt_support_plan_edit()` 沒有持久化逐支人工來源；不能可靠辨認既有支撐是否曾人工修改。Waler 的 `manual_modified` 不能推導 Support 的來源。
- Main ID 欄位編輯已呼叫 `ProjectDataModel.rename_elevation_id()`；`replace_row()` 也有相同同步，`validate_member_elevations()` 會拒絕懸空引用。新交易必須保留這個已成立行為，不能只替換 row 或提前搬移 live 高程。
- R1 已確認兩個前置功能在工作樹存在；R2 現行 WalerID 編輯**沒有**同步 Strut／Brace 連接引用。A＋A1 是本 change 明確改變的行為，不是現況；逐項證據及 R3 引用清單見 D9。

既有長期文件把全案 invalidation 寫成 current truth；本 change 明確取代 Main 三類工程資訊修改這部分，不更動 Inventory／CAD／DXF／材料 definition 的現行政策，也不把長期文件提前寫成已交付。

## 目標與非目標（Goals / Non-Goals）

目標是可追溯的最小失效範圍與一致交易，而非證明所有保留布局在新 context 下重新合法。受影響布局依使用者決定直接清除，未受影響布局保留原判定；只需要標出舊整體證據不再適用，不執行自動重驗／重新組合。

不建立通用事件框架、不重構所有 mutation、不改 Solver 搜尋／scoring，不新增「使用者混選方案後必須再驗全場」的產品流程。新 lifecycle 也不取代既有 projected-spacing-v1／common-regions-v1 歷史來源分類。

本次 runtime 沿用現有全取消／清 cache 與 stale completion guard，補齊 D6 的入口事件序列化。Scoped cancellation、相依 scope registry、有成果 effects 後部分 cache 保留與 cache key 改版為後續 change 的 Out of Scope；純改名按 D6／D9 保留正式成果及 runtime cache，不以取消／清空替代。

## 決策（Decisions）

### D1：前後有效輸入與完整欄位矩陣

以 before／after 的 field normalization、mapper 及既有 builder 語意建立三類 facts：

1. **Layout facts**：使該支布局的工程／材料評估改變的輸入。明確重新命名經 A＋A1 原子對齊後仍是同一構件，ID 字串差異不屬 layout facts。
2. **Assessment facts**：目前分區 membership、完整 physical geometry、ordered units／pairs、共同方向及 shared contract。
3. **Search facts**：local targets、候選 policies、全域參與集合及搜尋目標；不能將 preference 升格 hard constraint。

先用關係聯集找候選範圍，再用實際值比較決定 effects，避免「有連接就清除」。對同一圍令的 point projection 保留既有有限線段／1e-6 與整數 round、set 去重；不引入新容差。Support 保留既有 nominal round、shared pile dedup 等規則。RequiredJoints 保留 canonical 三槽與 slot 診斷身分；cache 可依既有 slot-independent key 重用，不代表可保留會引用錯誤槽位的舊診斷。

| 表／欄位（涵蓋現行正式欄位） | 實際讀取／相依 | 計畫效果 |
| --- | --- | --- |
| WalerID | 同構件名稱、成果／visibility／provenance／lifecycle／高程及連接引用 | A＋A1 在同一 staged 交易轉移 D9 已確認引用，Strut／Brace FromWaler／ToWaler 舊值改新值；不視為連接變更、不清成果、不使 engineering／optimization 失效。列出引用改寫資訊，目標衝突整次拒絕 |
| Waler StartX/Y、EndX/Y | 自身 nominal 長度、forbidden projection；預覽定位 | 有效 layout 長度／禁接點改才清除自身；同值／等長且相同有效禁接點可留布局並用目前幾何定位。幾何本身不改 Strut 座標、stations 或端型，不因此清支撐 |
| Waler material_spec | eligibility、purchasable lengths、stock、local payload／score；相連 Support 的 normalize_waler_type | 清除自身材料 context 改變的方案；僅 RC／Steel 正規化端型改變才向連接支撐擴展，再作 shared closure；Steel 規格互換不假定所有支撐受影響 |
| Waler Remark | Domain 備註／顯示，builder 不使用 | 只改資料／dirty／必要顯示，不清成果與 cache |
| StrutID | 同構件名稱、plans／visibility／origins／lifecycle／診斷證據及高程引用 | A 原子轉移 D9 的已確認 member 引用；普通 unit 的 member-derived ID 同步，shared group ID 不改；布局與 Zoning 整體狀態不變，不清 partner 或 Waler 成果 |
| Strut StartX/Y、EndX/Y | nominal 長度、world axis、兩端圍令 point projection | layout 長度變才清單支；即使 nominal 長度未變，整區方向／排序／physical Jack projection 輸入改變時撤銷該區評估。比較相連 Waler old/new 禁接點 |
| Strut FromWaler、ToWaler | Support 端型；shared 精確相同 Waler pairs；指定圍令上的端點禁接點 | 同看原、新連接；普通支撐端型及其他 layout facts 相同可保留，shared pair contract 改則處理共同單位；不因不同 Waler ID 就清全區 |
| Strut material_spec | effective steel lengths、plan material context／材料摘要、shared 規格契約 | 清除材料 context 變動的單支或共同單位，Waler forbidden 不變 |
| ColumnPositions | own rounded piles；shared merged piles；actual Jack regions、issues | 比較 effective piles；改變時清除該單位。即使 raw 文本不同，effective 值相同不清。區域 frame 不採已退役共同柱列規則 |
| BeamPositions | own rounded waler_centers，接點禁區 | 比較 effective stations；改變時清本支／共同單位，不推斷其他支撐共享同 Beam ID |
| AssociatedColumnIDs、AssociatedBeamIDs | 現行 mapper／builder 未讀取，stations 才是真正工程輸入 | 不清成果；不把來源文字當柱／梁坐標更新 |
| 四個 From/ToBraceToWalerStart/EndLen | **只進 Waler forbidden_points 的 position-before／position+after**，不進 SupportConfig | 比較對應端 Waler 有效禁接點；不清自身 Support layout |
| JackCount | layout hard constraint、候選生成；shared count 相同 | 完整設定提交；count 改清本支／共同單位，兩端 Waler 不受影響 |
| TargetJackRegions | 自動候選 filter，非人工 hard constraint；shared canonical targets 相同 | 純 target 變更保留布局與適用工程判定，撤銷搜尋適用性；若有既有成果狀態失效 effects，依 D6 全取消／清兩類cache。shared targets 相等契約被破壞時屬共同契約失效，不冒稱可用 shared 單位 |
| RequiredJoints | own 完整三槽位置／side 與 slot issues；shared 兩 lane contexts | 工程或 slot 診斷來源改變清除共同單位；side-only 亦計入。不得替 partner 改資料 |
| Zoning | membership／common frame／adjacency，不進 local Phase1 key | 局部布局未變者搬到目前分區保留；原、新區整體評估與搜尋失效。不自動求解或複製布局；未分區保留容器另見 D2 |
| SharedLayoutGroup | 成員集合、merged piles、required contexts、exact relationships、兩 lane layout invariants | old/new group union 後比較契約；改變的共同單位清除，不清全部 Zoning |
| BraceID | 同構件名稱、高程與已確認引用；無 Brace solver result，Waler 禁接點不含 BraceID | A 在同一 staged 交易轉移已確認引用，不改連接、不清成果或降級整體狀態；正常 binding／dirty，目標衝突整次拒絕 |
| Brace FromWaler／ToWaler、StartX/Y／EndX/Y | 對指定圍令有限線段投影的禁接點 | 比較原、新圍令有效禁接點，沒有有效投影／集合未變者不清；Brace 不直接修改 Support stations／四距離 |

不新增 geometry recomputation：改 Waler 或 Brace 並不代表 Main 已重做 DXF crossing／推導新的 Column／Beam stations。失效計畫只反映實際已改變 facts，未來若新增 derivation 必須在同一 staged proposal 中提供其 effects。

矩陣中的 FromWaler／ToWaler 是使用者真正換連接對象的修改；A1 隨 Waler 改名的同步不走該分支。先按明確 old→new 同構件轉移已確認引用，再比較同次修改的其他欄位；純改名不改任何 applicability，改名加長度／材料等才依其他欄位判斷。引用與結果 key 衝突在 stage 前完整檢查，禁止覆寫；不對未知位置全域文字替換。

**不完整工程資料**：不能依賴 `build_all()`／`build_one()` 成功來決定一切，因它們會 eager mapping 或 strict project validation，被一個無關 invalid row／group 擋住。抽出或重用 scoped 的相同純轉換，回傳 facts 或具名 unknown cause；不在 UI 複製規則。可建立的無關 facts 仍比較，未知者只沿其明確依賴閉包失效，不能例外時 fallback 清全案。布局來源不完整／自身必要 facts 不可證明相容時清該單位並列原因；只有分區 geometry gate 失敗時保留可證明局部相同的布局、撤銷分區評估。不得因未知而假定合法。

### D2：保留／清除單位及分區重歸屬

建立建議的 `EngineeringInputEditing` 小型 Application 服務，使用 request、immutable impact plan、prepared outcome 三種 data-only contract，不建立新 domain aggregate。effects 用精確 result identity／member identity 表達，含原因與人工修改來源；不要靠 result_id 字串 contains 判斷。Waler 沿 `waler_result_identity()` 的明確 ID 與既有 legacy fallback。

**改名分支優先**：依 A＋A1 與 D9，轉移所有已確認的結果 item key／member 引用、visibility、support_plan_origins、selection provenance、lifecycle current／retained／evaluated IDs、高程與 Waler 連接引用；保留 pieces／segments／score／verdict、marker、數值證據、原可見性及 engineering／optimization applicability。不得將純改名當成下列清除條件，也不得清掉 shared partner；只更新有明確 schema 的 typed references，不自行發明未知 mapping。無成果失效 effects 的引用轉移不彈清除確認，資訊摘要列被改寫的 input row／field／old→new。

- Waler layout facts 改變：該 Waler 的 Top5／single／global／manual／hidden 方案全部清除；不嘗試逐方案 re-evaluate。其他 Waler 的布局留下。
- 普通 Support layout facts 改變：從該分區 item 移除該 physical plan 與其 visibility。留其他 plan，不重新排列其 pieces。
- Shared：任一 lane 的必要布局 facts 改變，或群組 membership／共同工程 contract 改變，對原、新受影響單位做 closure。清除其完整 retained lanes，避免缺一 lane 的資料不能 Save／Open。有效 facts 未變不能僅因共享 group 字串就額外擴成全區。
- 只改 Zoning：ordinary local plan 不清除；在 staged result mapping 中轉移至目標區 item，保留人工來源、逐支 visibility 與 identity。若目標已有其他 plans，合併而不覆寫其他支撐。未分區使用具型別的 reserved internal key（不得與使用者 zoning 名稱碰撞），顯示「未分區的保留成果」，不是新的 Zoning 字串；serialize 保存此歸屬型別。舊／新容器若空即移除。shared 跨區不成立時依既有資料規則及共同契約處理，不偷偷移另一 lane 的 input。
- 同 nominal 長度的幾何變更：只要局部 layout facts 相同就保留原 pieces；定位依目前 input，撤銷變動的整區 assessment。這是現有布局沿現有工程模型的顯示，不是 re-layout。

被拒絕選項：整區刪除較容易但會丟無關人工成果；只刪同 ID 會保留錯誤端型／shared partner；自動重驗救回不符使用者決定；只留半組違反現行保存契約；只改 Zoning 就丟布局忽略 local input 不變的證據。

### D3：修改前確認與原子採用

沿用 `MaterialSpecEditing` 的隔離副本與 `ProjectStateMutationOutcome` 交易風格，但不改材料 definition 的政策。request 帶 expected target identity／normalized old row 與完整 new draft；plan 包含 dependency baseline、result baseline、成果 effects 與引用轉移清單，不能僅傳 table／field。此處「有成果 effects」專指刪除 committed 方案或使整體 applicability 失效；純 ID／引用／metadata key 轉移不計入此 trigger。

1. 既有 parser／local validation 在副本完成；valid/no-op 早退，無 live mutation。
2. 建立資料、result、DXF binding effects、cache replacement／操作失效計畫、material summary、persisted projection 及 dirty outcome。需要序列化／深複製的失敗皆在確認提交前處理。
3. 摘要將 removed plans（含 hidden／manual）、status-only scopes、preserved scopes 分欄；顯示原因、數量與不會自動重算。數量直接來自同一 effects，不能 UI 另計影響範圍。
4. 有 committed result deletion／applicability transition 才彈成果確認，並明示 D6 的全取消／清 cache；純改名與 Remark 不彈確認、不取消 Solver、不清 cache，引用改寫只以資訊摘要列出。
5. 接受當下重新比較相關工程、results 與引用目標。受影響人工方案新增、target 改變、清除或狀態 effects 擴大均拒絕舊 plan，重新確認。無關 visibility／其他構件的新結果從目前 state rebasing 保留；不能用確認前全案 deepcopy 覆寫較新內容。
6. 所有可失敗工作完成後，在 UI adoption 序列化邊界進行無 I/O／無 widget callback 的 plain reference commit，同時設資料、成果、metadata、cache 與 dirty。registry 資格屏障與此 commit 使用同一邊界，見 D6。token cancel／listener 通知與 UI projection 放在成功後，listener 失敗不能回滾 state。
7. projection failure 沿既有 `projection_stale` guard；從新正式 state 全面重投影恢復。

取消是丟棄提案，沒有 rollback。Enter／失焦可能造成的重入須共用 pending request identity；同一次修改最多採用一次。為 Save 而完成 active editor 時，取消影響確認代表該 edit 未提交，不可以接著保存 proposed value 或無聲忽略使用者輸入。

**ID／成果／連接／高程引用同步（A＋A1）**：對 WalerID／StrutID／BraceID 的明確改名，從目前完整 Project／Result staged 副本準備同構件轉移，沿 `replace_row()`／`rename_elevation_id()` 準備 row 與高程且只同步一次。依 D9 清單原子轉移結果及診斷／lifecycle 引用；WalerID 另把所有 Strut／Brace FromWaler／ToWaler 舊引用改為新 ID，同步 effects 記錄明確 rows／fields，不視為連接改變。純改名保留全部成果與整體 applicability。新 ID 空白、重複，或目標成果 key、高程／同 namespace 引用已被占用時整次拒絕，不覆蓋、丟棄或部分修補。現有函式只處理高程，不能宣稱它已處理全部成果／連接。

接受／直接提交前重新以目前 state staging，保留期間其他合法流程的較新資料；同構件有高程則同值轉移，未設定仍未設定，其他構件高程不動。staged rows／member_elevations／成果引用都驗證通過後一次提交；取消、stale 或 stage failure 時 ID、連接、成果、visibility、來源、provenance、lifecycle 與高程都不轉移。純改名不改時間，不取消 Solver／清 cache；同次有其他成果 effects 才走 D6。只改中心高程的獨立入口維持原成果保留政策。

### D4：逐支布局、涵蓋與整體結論的單一狀態來源

在 **result item** 增加選用 `lifecycle`（version 1）。保持 Algorithms `SupportPlan`／`GlobalSolution` 的計分 contract；不把 Application 失效狀態當成新 penalty。建議資料內容如下，正式序列化格式在 task 2／4 鎖定：

| 資料 | 語意 |
| --- | --- |
| scope kind／key、current_member_ids、retained_member_ids | 目前 input 歸屬與實際存在 plans 的涵蓋；空缺不得補假 plan |
| evaluated_member_ids／assessment source | 舊整體評估的範圍，與 current coverage 分開 |
| engineering_assessment：preserved／invalidated | 舊跨支撐檢核是否仍適用；invalidated 伴 reason codes／affected IDs |
| optimization_assessment：preserved／invalidated | 舊有限搜尋結論是否仍適用；不能稱為全工程空間最佳證明 |
| global selection provenance | 新求解的 selection identity、參與 IDs 與有效 input signature；非另一份 layout |
| support_plan_origins | Support item 中每個 retained physical StrutID 的 automatic／manual／unknown；描述目前布局最後一次正式產生／修改來源，不是完整操作歷史 |

**U2 定案：selection provenance version 1**（本 change 擬新增，不是現有 production 欄位）：放於 Waler item 的 `lifecycle.global_selection_provenance`，包含 `version: 1`、`selection_id`（一次成功全域採用產生的 UUID 字串）、`participant_ids`（該次參與的唯一 WalerID 有序清單）與 `input_signature`。同次 selection 的各 retained items 保存一致的 provenance 副本；任何正式變更與 ID 轉移都同步所有副本，不能只改可見項。

`input_signature` 採明確 JSON object，不採只有 digest 的 opaque 字串：`version: 1`、`waler_facts`（以 WalerID 為 key）、`global_ratio_targets`（short／mid／long）與 `search_policy`（實際使用的 policy id／version／cache token 的 JSON 投影）。每個 `waler_facts[WalerID]` 保存 builder／request 正規化的 `total_length`、`forbidden_points`、`material_spec`、`stock_items`、`purchasable_lengths`；它們不含 Project member 引用。stock ItemCode 與 policy id 是各自 namespace，不作 member rename。保留 producer 實際順序／數值，dict key 順序不具語意；比較使用 typed 值，序列化為 JSON-native lists／objects，不用 `repr()`、Python hash 或重新呼叫 Solver／evaluator。定位用的 start／end 世界座標不混入 Waler 的計算 signature；它們的其他影響仍由 D1 比較。

A＋A1 只轉移 `participant_ids` 的對應值與 `input_signature.waler_facts` 的對應 key，保留 participant 順序、selection_id、數值 facts、ratio、policy、rank path 與 applicability；Strut／Brace 改名不改此 Waler signature。目標 key 衝突整次拒絕。存在 provenance 時，版本、UUID／ID 型別、清單唯一性、waler_facts key 集合與 participant_ids 完全相符、同 selection 副本一致性都須驗證；已 invalidated selection 的歷史 participant 可已不在目前 input，不能強迫清掉歷史證據。缺 provenance 的舊成果仍依既有歷史 cohort 規則，不補造 signature。R3 #13 的新增 member 引用位置因此確定為以上 list 值與 map keys；其餘 facts 禁止藏 member ID 引用。

`partial`／missing IDs 由明確 current／retained sets 投影，不維護第三份 mutable plans。`preserved` 表示既有證據仍可沿用，不表示在修改時重跑或將歷史來源升級。metadata 缺省的舊檔維持 legacy/saved 行為；明確新成果採用、人工 changed commit 或工程 scope effects 才建立相應 metadata。Open／Save／顯示／no-op 不為了顯示來源而補寫 metadata。

**逐支來源標記**：`support_plan_origins` 放在 Application 擁有的 item.lifecycle version 1，避免新增 Algorithms 欄位或在 GlobalSolution 動態掛屬性。欄位不存在時 view 對各現存 plan 回傳 unknown，不能依合法性、分數、RequiredJoints、diagnostics 或 pieces 形狀猜來源。unknown 只表示無可靠紀錄，與布局的工程 verdict、保留／清除資格無關。

| 正式操作 | 來源更新 |
| --- | --- |
| 新 Support Solver 結果成功採用（包括相容候選 cache hit） | 該次實際採用的全部 plans 標 automatic；求解中、失敗或 stale completion 不改 |
| Support Editor 有實際布局變更且確認採用 | 僅該次正式更新的 target／shared members 標 manual；雙路以 `updated_support_ids` 為準，其他 plans 來源不改 |
| 人工 no-op／取消／關閉／失敗，或只重建診斷 | 全部保留原來源，不補標 manual／automatic |
| 工程修改只保留／搬移布局 | 來源原樣隨布局轉移；清除布局同時移除其 active 來源 entry |
| 舊成果沒有來源紀錄 | 顯示「來源未知」；不逆推、不當作自動；第一次有上述正式更新時只標示有可靠新紀錄者，其餘 unknown |

新增來源 map 時須完整涵蓋該 item retained plans，缺乏紀錄者明寫 unknown；這是實際 mutation 的 outcome，不是 loader migration。部分分區搬移時合併各支來源，不用單一 zone-level manual flag；未變或未參與編輯的 shared lane 也不能僅憑群組字串推導歷史來源。完整 Solver 替換人工方案後改標 automatic，因標記描述目前布局的來源，不表示該構件永遠「曾人工」。確認摘要與成果 details 共用此唯讀投影，清除清單中 unknown 方案仍列出，並清楚註記「來源未知，可能含人工修改」，不新增額外確認門檻。

**Support**：任何 plan 被移除、實際 membership 或 geometry assessment facts 改變，該區 engineering 及 optimization applicability 失效；A＋A1 純改名只轉移同構件引用，不算實際 membership 變動，狀態不變。只改 targets 而 engineering／shared contract 仍相同，engineering 保留、optimization 失效。剩餘 plan.valid／reason／score 不動。`solution.valid`、total_score、minimum、ratio penalty 與 raw search_diagnostics 可保留為舊評估的歷史欄位，但所有目前 aggregate 顯示與輸出路徑必須透過 `ProjectResultModel` 的 assessment view gate；不可拿舊 true 直接顯示「全區合法」。不將 unknown 寫成 false 或 0。

`support_comparison` 的四個 reserved comparison keys 及未知 raw extensions不因失效被改寫成新 evidence；先由 lifecycle 判別「修改前評估不再適用」，再提供歷史檢視。不能以剩餘 plans 的 audit 結果當作完整新證據，亦不能把 missing layout 說成 no-neighbor／no-actual-jacks。後續明確完整求解或完整人工重算才沿既有 producer 建立新的 assessment；partial Editor 不呼叫完整 producer。

A＋A1 對 D9 已確認 evidence 中 member／普通unit IDs 的同步是同構件標籤轉移，不是新 assessment producer；保留原 evidence版本、數值、predicate、順序、valid與 applicability。依已決 U1，歷史診斷／原始來源文字原樣保留，容許其中出現舊 ID；未知 extensions 若無法排除承載正式引用，於 staging 拒絕整次改名並列明位置，不作任意替換，也不默認它只是歷史文字。

**Global Waler**：當受影響 input／eligibility 屬於某個 selection 時，該 selection 的 optimization applicability 全部失效，但只刪 layout facts 變動的 Waler 方案。`global_selected`／`result_series` 留作來源與既有結果分組／覆蓋政策判斷；增加適用性 view，不能只讀 flag 宣稱目前最佳。舊資料無可靠 selection identity 時，將可辨識的既有 global 系列作保守同一歷史 cohort，任何 eligible set 變動撤銷其整體證明；**這只擴大狀態失效，不擴大布局清除**。不捏造彼此獨立的 batch。

逐支 visibility 仍只管可見性，不等於採用新的全區組合。任意隱藏部分布局不必 dirty engineering applicability，也不觸發新評估；顯示適用結果時應說明其原評估範圍，不宣稱目前勾選集合剛剛驗過。

### D5：人工 Editor、畫面與輸出投影

`ProjectResultModel` 新增唯讀 assessment／coverage projection，所有 Results Tree、details、diagnostic summary、material summary、preview host 與 export scope 提示共用。材料計量仍按 retained visible physical plans；同 shared 兩 lane 分別計量。既有 exporter 的單支 legality 讀 plan verdict，不用 group unavailable 改成每支 invalid。圖片／Excel／DXF 的既有內容與可見性規則不改格式；狀態在既有結果範圍資訊與詳細摘要顯示，不新增匯出阻擋／確認。

Support partial Editor 保留現有 session draft 語意，另採明確 partial branch：對目標與完整 shared lanes 使用目前 config 呼叫同一 `evaluate_single_support()`；更新它們的 layout／issues，保留其餘目前 plans。不把 partial plans 傳入會把 zip 前後視為完整 units 的 `recalculate_global_solution()` fallback；不補其他支撐、不創造 spacing verdict／complete marker。完整分區才沿既有 geometry builder、unit assembly、global recalculation 與 complete evidence。新增 baseline 的必要工程 context（own／shared inputs、歸屬、身份）；無關 member 失效本身不判 target stale。

完整與 partial Editor 的 changed commit 都在 Application outcome 中依 D4 更新逐支來源，並與 layout／時間／persisted projection／dirty 同次採用；staging draft 不先改來源。來源 metadata 不納入 Solver cache key、工程評分或搜尋，不藉此改變既有覆蓋確認政策。

Waler Editor 已對必要 recalculation context 作 baseline；確認它對 retained historical global flag 的解讀不會恢復舊整體結論。新增自身布局 changed commit 後應保留／撤銷其整體來源適用性，不能將人工重算當 DP 執行。原 no-op／取消不更新 lifecycle。

### D6：有成果 effects 才全取消 Solver 與清空 cache

使用者已選保守 runtime 政策：只有「有效修改已接受，且實際刪 committed 方案或使整體 engineering／optimization applicability 失效」才使**全部** open／running snapshots stale，對 running executions 發合作式取消，並清空 Support Phase1 candidate cache 與 Waler memory。無關的 committed 布局仍依 D1／D2 保留；全取消範圍不代表全案成果全清。

沿用 `SolverOperationRegistry.invalidate_open_and_running()`（`bracing_optimizer/application/solver_operation_registry.py:126`）及既有 Main CAD 提交路徑（`main.py:8272` 呼叫處），不新增 scoped registry／dependency scope。這是重用現有 primitive，並非宣稱目前工程逐格修改已整合全取消。現行 `_invalidate_solver_state_after_input_change()`（`main.py:8001`）已有兩類 cache `.clear()`；本 change 在保留部分成果後重用清空效果，不能再呼叫清整個 result model 的部分。

**資格屏障與通知順序**：現行 primitive 在標 stale 後立即 cancel token 並呼叫 listeners，listener 例外可能向外傳遞；不能直接把它當成 D3 所需的「commit 後通知」API。實作可最小拆出無 UI 通知的全量資格屏障及待通知清單，保留原 `invalidate_open_and_running()` wrapper 對 CAD 的全取消語意。工程交易順序固定為：所有可失敗 staging 完成 → 全量資格屏障 → prepared state 的不失敗 plain-reference commit → cancellation／listener 通知及 projection。屏障與 commit 間不 yield／不跑 Tk callback；worker 只產生 operation-local staged output。通知例外在成功提交後依 projection guard 記錄，不使正式 state 半提交、不恢復舊資格，且須繼續發出其他既定取消通知。此為原有全取消 primitive 的必要交易整合，不新增 scope／cache broker。

所有可失敗 staging／summary／serialization 先完成；確認取消、失敗、stale、no-op 不對 registry／token／cache 動手。接受且有成果 effects 後，沿既有 commit 邊界失效 snapshots、提交 prepared state，再作 UI projection；合作式取消不等待 worker 結束。維持 execution identity、completion disposition 與 Main mutation guard 的既有採用條件，stale completion／progress 不得回寫 result、diagnostics、計算時間、dirty、Support cache 或 Waler memory。

**沒有成果 effects**（含有效但無既有成果可失效的修改、Remark、純改名）在正常工程編輯邊界直接提交必要資料／引用資訊，不取消任何 Solver、不清任一 cache。純改名不計為 applicability transition。U3 依既有模態操作邊界及下述事件序列化處理，不新增 live snapshot alias／重綁，也不以清空／取消繞過政策。

**U3 定案：先完成工程編輯，再建立 snapshot**。三種 Solver 及兩種選擇 Dialog 均 `grab_set()`／`wait_window()`，一般 UI 無法同時回 Main 改欄位；running close request 仍只阻擋關閉。這個事實不足以處理已排入 Tk queue 的 FocusOut。現行 Main `_open_waler_solver`／`_open_waler_global_solver`／`_open_support_solver` 在 `validate_data()`／builder 前沒有共用編輯完成流程，而表格、Strut／geometry details、高程都可在 FocusOut 提交（`main.py:1203,1402,1809,8929`）。本 change 須將三入口接到同一 preflight：先以既有提交語意完成待提交的逐格／detail／高程編輯與必要的成果確認；取消、驗證錯誤、待確認或重入時終止開啟，不建立輸入／handle／worker。RequiredJoints 的「套用斷點」及 Jack 完整設定維持明確套用語意，不因開 Solver 自動套用未確認草稿。

preflight 完成後才依目前正式資料 validate／build／register；以 pending request identity／已完成 editor baseline 保證後續重複 FocusOut 為 no-op。建立 snapshot 到選擇 Dialog／Solver 關閉期間維持原模態邊界。若內部晚到 callback 確實攜帶另一筆會改 Solver facts 或構件 ID 的修改、且沒有成果 effects，在工程修改驗證邊界拒絕該次提交、保留 draft 與正式 state，待 Solver 關閉後由使用者重新提交；不得修改現有 snapshot、設 cancel token 或清 cache。這是補齊既有 UI 不可並行編輯的事件保護，不提供新的非模態編輯功能。Remark／no-op 不改 snapshot inputs；有成果 effects 的合法已接受交易仍照上文全取消，測試可直接建立 handles 驗證，不因通常 UI 模態而省略 runtime guard。

**runtime cache 不轉移**。快取是非正式、非持久化的運算重用資料，不屬 A＋A1 的正式成果引用：舊 key／payload 原樣保留，沒有新舊 ID alias、rekey 或逐項刪除。Waler key 含自身 ID，改名後新 ID 不藉 alias 命中舊 ID entry；Support required-joint context key 含 member ID，同理按新 key 查找。普通 Support key 不含 ID，既有 `OptimizeSupportZone` 在命中後用 `clone_plan_with_support_id(..., config.support_id, material_spec=..., shared_layout_group=...)`（`:398` 起）建立當前逐支候選；必要接點既有流程另 refresh diagnostics／evaluate。重用這些既有路徑，不將 raw cached IDs 當正式引用，不保證純改名仍命中所有舊 cache。未改名 entries 的既有命中政策、完整 cache context/key 的已知限制不在本次升級，也不能拿 cache key 作 D1 工程有效性的判據。

Scoped 取消、有成果 effects 後選擇性保留 cache entries、cache key／fingerprint 升級與通用 authoritative-cache broker 均 Out of Scope，另立後續 change；本輪驗證本保守 trigger、既有 stale completion guard 與上述入口序列化。

### D7：保存格式、時間與相容性

Application owns lifecycle，`serialize_result_item()`／`deserialize_result_item()` 明確往返，不依 dynamic attributes 碰巧留存。schema 4、input rows 及既有 placement／issues 驗證不變；`ProjectSerializer` 加選用 lifecycle version／型別／reference／scope consistency 驗證。允許空 Zoning retained container 與 ordinary partial scope，但 shared 仍完整；有效 piles／RequiredJoints slot facts 不能因 partial 被豁免。

新 metadata存在時驗證 current IDs 對 input 歸屬、retained IDs 對 plans、evaluated IDs為明確歷史範圍；歷史 evaluated ID可以已不在目前 input，但不得被當 current member／source。invalidated 可保存原 aggregate 數值作歷史，UI view 不可當目前值。未知版本／矛盾狀態整筆拒絕 Open，沿現有 transaction保留原 state。無 metadata 相容舊檔不補造／不 re-evaluate／不升級比較 marker。舊程式可能忽略新欄位並失去失效說明，不承諾降版往返；不提供 migration。

`support_plan_origins` 是 lifecycle version 1 的選用 map：存在時 key 集合須恰好等於該 Support item 的 retained plan IDs，value 只接受 automatic／manual／unknown；型別錯誤、缺漏／額外來源引用、非法值均整筆拒絕。lifecycle 或此欄位缺少時只作 unknown 唯讀投影，Save／Save As 不自動補值；已存在 map 則原樣往返。高程引用沿既有 `member_elevations` 選用頂層格式保存，不重複放進 lifecycle、不改其版本或驗證，不執行高程連接。

影響交易只重建 `persisted_payload`，不呼叫會更新時間的 `mark_updated()`；`to_payload()` 不再以 now 填補原缺值。尚有任一成果保留原 `last_calculated_time`，無成果則 None；不能稱為全部目前輸入已算完。既有真正 Solver success 或人工 changed commit 的時間政策保持。runtime cache／registry／pending plan 仍不持久化。

### D8：實作證據與測試基線

| 已讀現有實作 | 觀察與相關測試 |
| --- | --- |
| `project_data.TABLE_SPECS`、`project_mapper.ProjectRowMapper` | 三表欄位 contract；Associated IDs 不進 Strut Domain；`test_solver_input_builder` |
| `solver_input_builder.SupportInputBuilder._build_configs/_build_adjacency_contract` | rounded／shared piles、required contexts、整區 common geometry；`test_double_support`、`test_support_projected_spacing` |
| `WalerInputBuilder.build_all/add_projected_point` | strut 四 offsets 與 brace endpoint projection／set 去重；`test_builds_all_walers_and_projects_forbidden_points` |
| `project_service.plan_input_change`、Main 工程欄位／Jack／RequiredJoints 入口 | table-wide invalidation；`test_main_project_editing.test_waler_steel_rc_transitions_clear_results_and_runtime_caches` 是需要依新規格更新的舊行為測試 |
| `project_results` 的 clear／store／serialize／stage global／single | Support 保存以 zone，Waler 各方案並存／global 診斷複製；`test_project_results`、`test_project_state_transactions` |
| `plan_editing.SupportPlanEditing.stage_edit/recalculate_global_solution` | 一支改可保留其餘，但目前完整 assembly／zip fallback不能直接用在 partial；`test_plan_editing` 的 no-op／shared／geometry regressions |
| `SupportPlan`、`serialize_support_plan()`、Main `_adopt_support_plan_edit()` | 現有支撐沒有持久化逐支人工來源；需新增 Application metadata，舊成果只能標 unknown，不能從 Waler manual_modified 推論 |
| Main `_commit_project_field_edit()`、`ProjectDataModel.replace_row/rename_elevation_id()`、`member_elevations.validate_member_elevations()` | 三類工程 ID 已同步自身高程引用；`test_project_member_elevations.test_explicit_rename_delete_reuse_and_reorder` 與懸空引用拒絕測試是必須保留的基線 |
| `support_result_contract.validate_support_result_contract/effective_support_pile_centers` | source、effective piles、actual placements、required slot issue、shared members 必須一致；`test_project_persistence`、`test_support_plural_workflows` |
| `support_comparison` | reserved keys 只由完整 producer替換、歷史來源不能靜默升級；`test_support_comparison_provenance` |
| `support.build_support_candidate_cache_key`、`OptimizeWaler.build_cache_key` | cache 語意不同；`test_support_candidate_cache_key` |
| `solver_operation_registry`、Main 三 Solver 入口與 Dialog 回呼 | registry 現有 identity／cancel／adoption guard，缺 scope；`test_solver_operation_registry`、`test_cad_builder_integration` |

規劃時已執行：`.venv/Scripts/python.exe -m unittest tests.test_solver_input_builder tests.test_project_results tests.test_solver_operation_registry tests.test_main_project_editing -q`，**67 tests 通過**。這只證明當時現行行為基線，不代表本提案已實作／測試；其他已讀 tests 未在本輪全部執行。驗證矩陣及新測試順序見 tasks。

最後 apply 就緒複查另執行：`.venv/Scripts/python.exe -B -m unittest tests.test_solver_operation_registry tests.test_solver_dialog_close_policy tests.test_main_project_editing -q`，**53 tests 通過**。這是現行 registry／close／editing 的行為基線；新 provenance、preflight、晚到 callback、通知順序與改名 cache 場景尚未實作，仍按 tasks 驗證，不將 53 tests 當作本 change 已完成。

## 架構對齊（Architecture Alignment）

沿用既有 Architecture，不改依賴方向：Presentation → Application → Domain／Algorithms；Infrastructure 實作保存 contract。新工程修改 service 管 staged facts／effects／outcome；Main 管 dialog／event routing／reference adoption；ProjectResultModel 管布局、可見性、lifecycle、summary／export projection。Registry 管 runtime execution資格，cache session owner 管受控 updates。沒有另一個全域可變 dependency graph 或 result database。

重用 geometry／material normalization、Support evaluator、Waler builder 和既有 transaction outcome；必要小型 scoped adapter放 Application，不能 UI 重寫 rule。Domain 不依賴 UI／persistence；Algorithms不讀 Project rows／dialog。更新長期 Architecture 只記服務與狀態責任，不把 accepted debt 拉入重構。

## 風險與取捨（Risks / Trade-offs）

- [遺漏 consumer 直接讀舊 GlobalSolution.valid／total_score] → 搜尋所有直接讀取路徑，測試 tree／details／Editor／summary／preview／export 與保存重開，強制 current assessment view gate。
- [修改資料仍不完整，builder eager failure 擴散] → D1 scoped facts；僅對可識別 dependency closure處理 unknown，保留無關結果。
- [同區 geometry共同方向來自全部成員] → 任一 axis／membership改變都使整區比較失效，不只撤銷原鄰居邊；仍不清所有布局。
- [Zoning搬移／shared reference出錯] → 確認包含前後 scope；正式保存驗證作為 staging check，不以修改 row 後才發現無法存檔。
- [只有半組或 stale RequiredJoints issues] → shared closure與來源 snapshot一致性測試，不放寬 loader。
- [標記失效被誤認成工程 invalid] → UI列出缺失 IDs與具體「原檢核不再適用」，逐支 legality分開；不新增export門檻。
- [舊全域選擇缺batch identity] → 保守撤銷整體來源判定，但保留其他單支；新producer建立明確provenance。
- [有成果 effects 後 worker 晚到] → D6 全取消／清 cache，沿現有 stale completion guard 阻止回寫；不做 scoped broker。
- [舊人工支撐無法回溯辨認] → D4 明示 unknown，不依布局猜測；以後僅正式採用事件更新逐支來源，清除摘要仍完整列出未知者。
- [只改 ID 或只搬部分引用造成 state 不一致] → D3／D9 清單在同一副本逐項轉移並檢查衝突；取消與失敗全部不採用。

## 交付與回復（Migration Plan）

依 tasks逐步建立contract／effects、partial狀態、確認入口、consumers、registry／cache與persistence，最後focused及regression驗證。只有實作與驗證完成後更新長期文件及同步main specs；本輪只產出change artifacts，不做apply／sync／archive。

無資料migration、無schema bump。若需回復實作版本，使用者須以已保存的原檔／backup處理；不以舊程式覆存新partial檔宣稱語意可完整保留。不新增自動清除或轉換工具。

## 後續重評條件

產品政策 A＋A1 與保守 runtime trigger 已確定。D9 U1～U3 的規劃邊界已關閉：未知正式引用拒絕改名、D4 明確 provenance 格式、D6 模態入口序列化及 cache 原樣保留。它們仍須依 tasks 實作與驗證，不能把 format validation 當實作測試；不自行設計未知 mapping。其餘 metadata 命名與 reserved container 編碼可在 task 2／4 決定，但不能改變此處行為。若需非模態並行編輯、live ID 重綁、重驗救回、重算整區或同高程連接，先更新規格，不在 apply 擴張。

### D9：唯讀確認 R1～R3、ID 轉移清單與待確認項目

以下為工作樹的只讀盤點；「已存在」與「本 change 擬新增」分開。未執行 apply；最後就緒複查的 53 tests 記於 D8，任務完成與 code path 是證據，不等於重驗所有前置功能。

#### R1：前置 changes 與 producer

| 項目 | 已確認現況 | Code path／證據 |
| --- | --- | --- |
| add-member-center-elevations | 已 apply，32/32 tasks 勾選；本輪唯讀檢查期間由 active 移入 archive，最終狀態已封存。既有驗證記錄含 Tk smoke 因 init.tcl skipped | `openspec/changes/archive/2026-10-18-add-member-center-elevations/tasks.md`；`main.py:1846` 高程修改；`bracing_optimizer/application/project_data.py:369` replace_row、`:392` rename_elevation_id；`application/member_elevations.py:20` validator |
| simplify-support-projected-spacing | 已 apply 並封存，archive 25/25 tasks 勾選 | `openspec/changes/archive/2026-10-18-simplify-support-projected-spacing/tasks.md`；本輪不修改 archive |
| projected-spacing-v1 producer | 工作樹存在；完整 evidence_version 2 producer | `bracing_optimizer/application/support_comparison.py:20` marker、`:328` complete_common_result、`:352` 寫 marker；自動 `optimize_support_zone.py:641`、人工 `plan_editing.py:502` 呼叫 |

#### R2：目前 WalerID 連接引用行為

Main `_commit_project_field_edit()`（`main.py:2051`）只作本欄位驗證（`_validate_geometry_detail_value()`，`:1631` 檢查 ID 空白／重複）、`:2086` 高程 rename，再寫 row／呼叫 `_handle_input_data_changed()`；沒有遍歷 Strut／Brace 改寫 FromWaler／ToWaler。`ProjectDataModel.replace_row()`／`rename_elevation_id()` 也只搬高程。

因此**現行編輯後可暫留懸空連接**；不是完整驗證認可。`ProjectDataValidator.validate()`（`application/project_validation.py:223` Strut、`:386` Brace）會將不存在的 Waler 引用列 error，Main `validate_data()`（`main.py:9286`）使用該 validator，Solver 入口先驗資料。`ProjectDomainModel.validation_issues()`（`domain/project_domain.py:100` 起）沒有一般 FromWaler／ToWaler 存在性檢查；`ProjectService.build_project_payload()`（`application/project_service.py:401`）及 `ProjectSerializer.validate()`（`infrastructure/project_persistence.py:326` 起）不等同 Main 的完整 validator，所以一般懸空 Waler 引用未被這些保存／Domain checks 全面禁止。A1 明確改變此現況，不能聲稱既有 rename 已提供引用連動。

#### R3：已確認 ID-bearing 位置與轉移清單

以 `(構件種類, old ID, new ID)` 的明確命名空間處理，下表是 typed references 的核對清單，不能做任意字串 replace。Zoning、SharedLayoutGroup、stock ItemCode、piece_index、candidate rank、selection identity 本身不是被改名的 member ID，維持值與順序；普通 adjacency unit 的 member-derived identity 則跟隨同構件轉移。原數值、搜尋順序、valid／score、marker 與 applicability 都不重算。

| # | 已確認位置（含保存投影） | Code path 與 A＋A1 核對要求 |
| --- | --- | --- |
| 1 | `input_data.walers[].WalerID`／`struts[].StrutID`／`braces[].BraceID`、`member_elevations.<table>[ID]` | `application/project_data.py:369,392`；只改該構件與其自身高程 key，無高程不補值 |
| 2 | Strut／Brace `FromWaler`／`ToWaler` | `application/project_data.py:52,100` row contract、`solver_input_builder.py:692,704` 消費處；A1 改完全部舊 Waler 引用，列 row／field 於摘要，不當連接改變 |
| 3 | Waler `result_items` dict key；payload `best_solution.result_items[].id`；`result.waler_id` | `application/project_results.py:103,170,267,364,493`；現行 ID 形式 `<W>-方案N`／`<W>-單支方案N`；按既有身份解析及 suffix／series 轉移並查衝突，不能 contains replace。Support item key 是 Zoning，不隨 Strut 改名 |
| 4 | Waler item `visible`、`manual_modified`、`global_selected`／`result_series` 與 selected_plan | `project_results.py:458,547`；key／member 引用轉移時保留整個方案及 flags，不重設 visibility／人工標記；方案 payload 的未知擴充另列 U1 |
| 5 | Support `GlobalSolution.plans[].support_id`；`item.support_visibility[StrutID]` | `project_results.py:117,142,170,221,700`；plans 與 visibility key 同步，pieces／joints／placements 及 origin值不變；shared_layout_group 不是 StrutID，不能一起改 |
| 6 | raw `search_diagnostics.affected_component_ids[]`、`component_candidate_counts` 的 member keys | `algorithms/solver_search.py:102` SolverDiagnostics 欄位、`application/optimize_support_zone.py:854,860`；依 solver kind／producer 已知 member namespace 轉移；count／順序不重新評分 |
| 7 | `validation_issues[]` 的 `member_ids`、`unit_ids`、`support_id`；`facts.support_id`、`targets[].support_id`；方向／圍令 pair tuple 的 member／Waler 位置 | `solver_input_builder.py:51` to_diagnostics、`optimize_support_zone.py:228,235,255,462,774`；`member_directions`／`member_waler_pairs` 按 producer tuple schema，不能更改方向與數值；free text／未知 facts見 U1 |
| 8 | 必要接點診斷 `validation_issues[code=REQUIRED_JOINT_PHASE1_DIAGNOSTICS]` 的 `support_id`、`contexts[].support_id`、`side_evaluations[].support_id` | `optimize_support_zone.py:799`；`algorithms/required_support_search.py:237,245` 建 contexts／evaluations；slot／position／side／pieces 原樣，不 re-evaluate |
| 9 | raw `adjacency_units[]` 的 `unit_id`、`member_ids[]`、`jack_placements[].unit_id/member_id` | `algorithms/support.py:3627`；`domain/support_common_regions.py:119` fact serializer；區分普通 member-derived unit 與 shared group ID |
| 10 | raw `adjacency_pairs[]` 及 `support_common_assessment.boundary_records[]` 的 first／second_unit_id、first／second_member_ids、first／second_jack_placements、`comparisons[].first_member_id/second_member_id` | `algorithms/support.py:3601` _unit_pair_snapshots；`:307` 比較 model；不改 spacing數值／predicate／valid |
| 11 | `support_common_assessment.unit_records[].unit_id/member_ids`、`jack_facts[].unit_id/member_id`；`minimum_pair_ids[][]` 的 `(unit_id, member_id, piece_index)` | `application/support_comparison.py:117,328,340,343`、`domain/support_common_regions.py:119`；所有 duplicate evidence copies一致轉移，不重跑 complete_common_result、不升級 v1／v2 marker |
| 12 | 各 Waler 複製的 `global_search_diagnostics`：`raw_candidate_counts_by_waler`／`retained_candidate_counts_by_waler` keys、`changed_waler_ids`／`failed_waler_ids` lists、`solution_summary.changed_waler_ids` | `algorithms/waler_global.py:104,125`；`project_results.py:405,477`；全部 copies同次轉移，保留 objective／rank path與順序；messages見 U1 |
| 13 | 本 change 新增 `lifecycle.support_plan_origins[StrutID]`、current_member_ids／retained_member_ids／evaluated_member_ids、affected member引用；`lifecycle.global_selection_provenance.participant_ids[]` 及 `.input_signature.waler_facts[WalerID]` | `application/result_lifecycle.py`／`project_results.py:stage_waler_global_result` 實作 D4 的 version 1 格式，`member_result_rename.py` 處理轉移。以上 key／list 引用照 A轉移，同 selection 所有副本同步，source值／selection_id／facts／順序及 applicability不變；signature 內其餘欄位不含 member 引用 |
| 14 | runtime `_adjacency_units`／SupportUnitCandidate 的 plans／member_ids／unit_id／comparison facts、longitudinal frame.axes[].member_id | `algorithms/support.py:287,954,3920,3989`／`application/plan_editing.py:690`；`domain/support_common_regions.py:27,104`。不是另一份正式結果；不能留與已改名 plans互相矛盾的衍生引用；live snapshot 的採用方式見 U3 |
| 15 | Results Tree group／plan iid、Editor baseline、MaterialDetailRow／ExportLegality／ExportSupportProvenance 的 result_id／member_id | `main.py:5423,5431` iid、`plan_editing.py:107,129` baseline、`project_results.py:26,44,759`／`support_comparison.py` export projection；畫面／匯出由新正式 state 重建，既有 editor draft依stale規則拒絕，不把 draft搬回正式state |
| 16 | DXF debug `converted.struts[]／braces[].project_id` 的正式 Project binding；shared placement diagnostics 的 `reference_member_id` | `infrastructure/cad_builder.py:_locate_dxf_linear_binding`、`stage_strut_update`／`stage_brace_update` 消費 project_id；`algorithms/support.py` shared placement snapshot producer 產生 reference_member_id。已依 producer 確認 schema，由 Application adapter 隨改名轉移並查目標衝突；DXF 原始 `id`／source identity／歷史文字原樣保存 |

補充 runtime references：Single Waler memory key 含 `request.input.waler_id`（`application/optimize_waler.py:92`），memory payload保存 config／diagnostics；Support 必要接點 cache context key **也含 support_id**（`algorithms/required_support_search.py:20`），不能再籠統宣稱 Phase1 key一律不含ID。Solver Dialog開啟時捕捉 WalerProblemInput／SupportZoneInput、callbacks與原ID，registry `_SnapshotRecord`（`solver_operation_registry.py:73`）只存kind與execution、沒有可重綁的member scope。D6 已明定先提交編輯再建立 snapshot、既有模態期間保護晚到修改，runtime cache 原樣保留並按既有 key／clone 路徑使用；不設計 runtime alias／cache rekey mapping。

Material summary本身按材料聚合，不是member-key權威；由改名後正式成果重建。DXF原始來源／Review保存記錄、人工說明文字不是可直接視為Project member ID的任意同名字串，本次不能對其做全文替換；與正式binding的對應若不明確列U1。高程同一member ID同步已在#1，不能誤轉移其他source identity。

#### U1～U3 規劃結論（不得自行設計未知 mapping）

- **U1 已決：正式引用轉移，歷史文字保留，未知正式引用阻擋改名**。`reason`、`main_issue_message`、`escalation_reasons`、Global `messages` 等歷史診斷文字及 DXF 原始來源文字原樣保存，允許其中出現舊 ID；這不代表舊 ID 仍是目前正式引用。已確認 typed Project references 全部按 R3 原子轉移。raw diagnostics／selected_plan 的未知 JSON extension keys／values、歷史 v1 額外欄位或正式 DXF binding 若無法確認用途且不能排除承載正式引用，staging SHALL 拒絕該次改名、列明位置，原 state 全部保留；不得默認為歷史內容、遞迴替換或略過。已確認無 member 引用的擴充原值保留。新增正式引用須先補明確 schema／adapter 及轉移清單；此拒絕屬修改驗證失敗，不彈成果清除確認、不取消 Solver、不清 cache。
- **U2 已定型：version 1 的 typed provenance**：D4 明定 `global_selection_provenance` 及 JSON object `input_signature`，不新增 opaque digest；member 引用只存在 participant_ids 與 waler_facts keys，已補 R3 #13。純改名同步所有副本，不改 selection identity／facts／順序／applicability，不呼叫 Solver／evaluator；保存驗證型別、key集合與副本一致性。格式屬技術設計，不要求使用者再選編碼。
- **U3 已釐清：既有模態邊界、入口序列化、cache 不轉移**：三種 Solver 均 `grab_set()`（`support_solver_dialog.py:137`、`waler_solver_dialog.py:124`、`waler_global_solver_dialog.py:105`）；selection Dialog 亦模態（`selection_dialogs.py:15,59`）。一般操作不能回 Main 改資料，但 Main 目前先 build 後才進 nested window，且 FocusOut 可延後提交，不能僅靠模態就宣稱安全。D6／task 3.2、5.5 補齊先完成既有提交與確認、再 build／register 的契約；晚到且會改 input／ID 的無成果 effects 修改在驗證邊界拒絕，保持原 snapshot、資料與 cache。沒有合法並行的手動修改就不需要 live ID mapping；CAD 是獨立入口，繼續沿其既有全取消政策。runtime cache 不屬正式成果引用：含ID的舊 key不 rekey／alias，普通 Support 的既有 clone 路徑以當前 ID 產生候選（`optimize_support_zone.py:398` 起），必要接點仍走既有 refresh。既有完整 cache context/key 限制維持 Out of Scope。

U1～U3 的規劃缺口均已有可實作契約，沒有剩餘產品選項待使用者決定；未知正式引用依 U1 拒絕，不能擅自猜 mapping。此結論表示可進入 apply，不表示功能已實作；provenance、preflight／晚到 callback 保護與 cache rename 場景仍須完成 tasks 的新測試。若實作發現正常 UI 存在不能依 D6 序列化的路徑，先回報證據與更新 artifacts，不默許舊結果採用，也不暗中加入取消或 live alias。
