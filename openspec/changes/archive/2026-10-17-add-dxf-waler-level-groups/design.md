# DXF 圍令分組設計

## 閱讀導航

| 優先級 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 | [proposal.md](proposal.md)「範圍與相容性」「限制與後續介面」 | 確認這次只建立 DXF 分組 |
| P0 現在必讀 | D1「用途與工程角色分離」、D2「共用擷取，所有 destructive source consolidation 組內隔離」 | 避免新增第二套 Waler 工程規則 |
| P0 現在必讀 | D3「保存、重播與相容性」 | 確認唯一來源及舊資料邊界 |
| P1 實作前閱讀 | D4、D5；兩份 [分組](specs/dxf-waler-level-groups/spec.md)／[顯示](specs/dxf-review-layer-visibility/spec.md) spec；[tasks.md](tasks.md) | 實作 UI、驗收與安全部署 |
| P2 需要時再讀 | 風險、Architecture Alignment；`docs/WORKFLOW.md` §5、`dxf-review-layer-visibility` 主規格 focus／工具例外 | 修改對應旁路時查閱 |

可以先跳過 Solver 搜尋、Jack、分區、中心高程及成果輸出實作；本設計不修改這些 contract。

## 方案摘要

```text
DXF layer assignment (waler / waler_secondary)
    --> semantic role: waler + source-layer group lookup
    --> group-local recognition / suppression / consolidation / deduplication
    --> one combined Waler collection + unchanged engineering finalization
    --> Review filters / nine Preview display items
    --> existing DXF state serialization; unchanged Project rows
```

「來源用途／source usage」是 `waler`／`waler_secondary`；「工程角色／engineering role」兩者都為 `waler`；「圍令組別／Waler group」是第一層／第二層；「Preview 顯示項目／display item」則以 `waler`／`waler_secondary` 為兩個獨立 display keys。用途 token 與 display key 使用相同字串不代表它們有相同 owner；前者是 Workflow 的來源分類，後者是 Presentation 的可見性偏好。組別不是工程幾何的 Z 值。

**本設計採保守邊界：跨組完全重疊仍可保留來源並分別檢視，但既有 duplicate／overlap／competition／contact-face blocker 照常有效，不能保證正式匯入。** Review 顯示必須區分來源分組成功與工程阻擋；不得建立 group-based engineering exemption。

## 決策對照

| Decision | 選擇及原因 | 拒絕的替代方案 | 對應 spec／tasks |
| --- | --- | --- | --- |
| D1 | `waler` 延續第一層，新增 `waler_secondary` 用途；工程角色仍是 `waler` | 將第二層變成全新的工程角色；全面改名既有 `waler` | 分組「圍令用途」「既有用途」；tasks 1 |
| D2 | 所有 destructive consolidation 組內執行，再聯集工程檢核；在現行 Waler model materialization 前按組排序 | 只限制 candidate dedup；改編號 lifecycle；跨組工程豁免 | 分組「共用既有辨識」「不同組來源」「圍令編號」；tasks 2 |
| D3 | 以來源圖層分類保存組別，復用 DXF state；安全重驗人工決策 | 新增 Project 欄位、Review 新版本或以材料／ID 推測組別 | 分組「生命週期」「正式契約」；tasks 3 |
| D4 | 清單 filter 與九項 Preview predicate 分離，共用組別查詢 | 清單 filter 改寫 result；以畫面可見性限制連接 | 分組「Review 清單」及顯示 delta；tasks 4～5 |
| D5 | 以行為差異測試與既有案例作 regression | 改 Solver 或放寬 blocking 以讓兩組匯入 | 全部邊界 scenarios；tasks 6 |

## 現況與限制（Context）

本 change 涉及多個 DXF 模組與保存／顯示相容性，因此建立 design.md。需求動機見 proposal 的 Why。

- `dialog.py` 的 `LAYER_USE_OPTIONS`、`USE_TO_ROLE` 目前將中文用途直接映射工程角色。`PREVIEW_ROLE_ORDER` 有八項，labels 以位置切片建立；新增一項時不能繼續假設前六項是工程、後兩項是背景。
- `importer.py` 對已指定圖層依 role 聚合，HATCH 只在 `waler` 路徑處理；全部 Waler candidates 目前一起 `_deduplicate_candidates()`，其合併可能跨來源圖層。
- `SourceGeometry`、`SourceText` 與 Waler 已有 `source_layer`；`ReviewItem` 有 `source_layers`、source handles。`DXFImportResult.layer_classification` 已保存來源圖層用途；不需要新增數值高程或逐 member 持久化欄位。
- `material_recognition.py` 保護 `auto_hatch`／`manual` 材料來源，兩組都應沿用。一般來源與 HATCH 的寬度資格不同，不因本 change 統一門檻。
- `review_workflow.py` 的 `serialize_state()`、exclude／restore／replay／recovery 會傳遞圖層分類；Project persistence 將這部分視為 opaque DXF state。Project rows 受嚴格 schema 驗證，現行 Waler row 沒有分組欄位。
- 來源 identity、confirmation 及 repair 主要使用 canonical role 與 source handles。若把第二層直接擴成新工程 role，會連帶影響材料、工具、來源排除與關聯；本設計避免此擴張。

## 設計目標與非目標（Goals / Non-Goals）

目標是建立一條可查詢、可保存且沒有中文解析依賴的 DXF 分組資料路徑，同時讓既有辨識與工具把兩組都當作 Waler。全部第一層案例維持既有行為；跨組只新增必要的來源保留。

本設計不建立完整三維模型，不在 Domain／Algorithms 解讀 DXF 用途，也不在 Main 編輯／顯示組別。中心高程、工程連接過濾及 Project schema 演進由後續 change 決定，不能把此技術分組直接當作高度隔離。

## 決策（Decisions）

### D1：用途與工程角色分離

在 `dxf_import/layer_roles.py` 建立小型 pure 對照與查詢函式，集中定義：

| 來源用途值 | UI 標籤 | 工程角色 | 組別查詢值 | Preview 項目鍵 |
| --- | --- | --- | --- | --- |
| `waler` | 圍令（第一層） | `waler` | `1` | `waler` |
| `waler_secondary` | 圍令（第二層） | `waler` | `2` | `waler_secondary` |

其他用途維持現有值。`layer_classification` 保存原始用途值；只有交給既有 recognition stage 時才投影為工程角色。`selected_layers['waler']`、source counts 與正式 collection 代表兩組聯集；需要分組時由來源圖層查詢，不在 dict 中建第二份正式 Waler collection。

唯一持久真相是目前來源圖層分類。函式接收 canonical map 與來源圖層／source-layer set，回傳組別或組別集合；Waler、SourceGeometry、unresolved ReviewItem 使用同一規則。跨多組的 problem 以集合投影到兩組，不能猜一個標籤。舊 state 缺少整份分類時，只有已證明屬 Waler 的 legacy 來源可延續第一層；明確 `ignore`、其他 role 或非法用途不得被當成第一層。Importer 必須在建立任何候選前拒絕非法用途值。

保留 legacy `waler_layer` 入口為第一層，保留 `waler` role/source identity。用途選單不再顯示舊「圍令」選項，但內部既有 `waler` 不改名。第一層與第二層都是指定組別，沒有自動高度排序、預設 RC 或圖層名稱字串解析。

### D2：共用擷取，所有 destructive source consolidation 組內隔離

Importer 將兩組來源用途投影為同一 `waler` 工程角色。唯有不消除 source identity 的共用 extraction、OCS→WCS normalization 與純工程計算可以操作兩組聯集。所有會 suppression、merge、consolidate、replace、absorb、deduplicate 或 discard equivalent source 的步驟，均 SHALL 以圍令組別為隔離邊界；不可先把兩組來源合併，再只在最後 dedup 加 guard。

#### 白箱來源整合清冊

以下為現有程式的唯讀檢查結果；行號為本輪閱讀時的位置。這是本次需逐入口守住的 scope，不新增其他來源辨識方法。

| 入口與 evidence | 目前行為／可能整合內容 | 本次分組約束 |
| --- | --- | --- |
| `importer.py:1181` `_geometry_groups()`、`:1243` `_extract_entity()` | 依來源圖層、root entity 建 group；INSERT 展開 child 並保留 root handle、source_layer；來源點正規化 | 可共用 extractor，group 必須由已驗證的 source usage 決定組別；不能跨組共用會改變 ownership 的容器 |
| `importer.py:434`～`:522` HATCH scopes／`_group_is_hatch_boundary_evidence()` | 目前在每個來源圖層內收集 HATCH exterior，移除等價一般 groups，debug 改為 `boundary_evidence`；recognized／failed／ambiguous／excluded HATCH 都可 claim evidence | 保留現行 layer/source scope，且上限必須 group-local；第二層 HATCH 不能吞第一層 LINE／outline，第二層內的原 suppression 仍適用 |
| `importer.py:608`、`:1387` `_merge_related_line_groups()` | 端點相接的頂層 LINE 合併 primitives／handles／source keys；INSERT 不進此跨 root LINE merge；目前呼叫位置是逐 layer | 只接受同組輸入，維持原 layer/root 限制與 provenance；不得為兩組建立共同 connectivity component |
| `recognition.py:1025` `_candidate_from_group()`、`:618` `_outline_long_boundary_lines()` | 由單一 group 收斂 closed outline、相配中心線／平行 rails、MLINE，選擇代表候選；將多個 fragments／faces 整合成一個 source-supported candidate | 原 group 的全部來源須可追溯且同組；不能借另一組的 rails／outline／centerline 取代本組來源；不改 winner／寬度／ambiguity 門檻 |
| `recognition.py:1434` `_characterize_waler_candidate_envelope()`；`waler_topology_recovery.py:370`；`hatch_waler_recognition.py:434` | 同來源 envelope、有限 closure、segment／loop normalization 與 exterior/hole 選擇；只重建 source-local 幾何，不授權吞掉另一 source identity | 保留 source/root 或已證明同組 group scope；不因跨組等價將其他來源當成 hole、detail、closure 或可丟棄 duplicate segment |
| `importer.py:734`、`recognition.py:1553` `_deduplicate_candidates()` | 目前對所有 Waler role candidates 合併等價候選，union handles／source keys／boundaries，只留一個代表 | 拆成組內去重後再合併，不能跨組吸收或只留最高優先序來源 |
| `importer.py:483`、`:640`～`:733` 的 append／continue／exclusion 路徑 | HATCH success 才 append；一般 candidate=None、零長或過短不 append；使用者明確 excluded 來源不形成 active candidate | 不是跨組 equivalence consolidation；維持原 rejection／排除與 diagnostics，不能因另一組有等價來源就靜默 discard，或為保留來源而放寬 eligibility |
| `recognition.py:1813`～`:2095` contact resolution；`importer.py:1456` one-model-per-source | staged geometry／relations 重建及 ownership diagnostics，未發現以幾何等價刪除另一 Waler source 的步驟 | 屬合併後工程計算／驗證；保留兩組來源，不新增 group filter 或 blocker exemption |

在 source-local 純幾何中去除重複線段不等於消除獨立 source identity；前者可以沿用原演算法，後者必須 group-local。合法 HATCH suppression 仍讓同組 boundary evidence 保留 immutable source provenance，而非製造另一個正式或 unresolved Waler。材料 RC 優先序、一般／HATCH 寬度資格及 contact-face 規則全部不變。

完成 group-local recognition／suppression／consolidation／dedup 後，兩組合併為 canonical Waler engineering candidate collection，交給現有 duplicate validation、overlap diagnostics、terminal competition、contact-face 及 Strut／Brace finalization。既有 warning-only 仍只警告，既有 blocker 仍阻擋。跨組完全等價來源須保留並可分別定位，不因 validation 失敗改稱分組失敗；UI 保留原 code／severity／provenance，另說明尚未提供高程／同高程連接隔離，不宣稱已能區分工程連接。

#### W* ID lifecycle 的白箱結論與 ordering 位置

| 階段／物件 | current code／tests evidence | W* 行為 |
| --- | --- | --- |
| 失敗／排除／沒有保留下來的候選 | `importer.py:445`～`:493`、`:640`～`:733`；`tests/test_dxf_hatch_waler_recognition.py:984` | HATCH failed／ambiguous、一般 candidate=None、一般零長／過短或明確 excluded 而未進 collection，不配置 W*；同組吸收成代表者的來源沒有獨立號碼 |
| 已留在 `candidates_by_role['waler']` 的候選 | `importer.py:734`～`:777`；`recognition.py:1434` 的 envelope blocker 只回報 message、`:1813` staged finalization 保留 Waler collection | 即使 contact face provisional、帶 blocker 或全案 can_import=False，仍會 materialize 成 Waler model 並配置 W*；不能把「unresolved」一詞一律解讀為不占號 |
| Waler model materialization | `importer.py:777` 對 collection `enumerate(..., 1)`，`:1589` `_make_waler()` 使用 `f'W{index}'` | 不是收集 raw source 時編號，也不是通過 can_import 後才編；本 change 只在此 enumerate 前作 stable group ordering |
| Review 投影 | `validation.py:1241`～`:1298`；`tests/test_dxf_review_items.py:1003`、`:1046` | 有 model 的 item 使用 `member:waler:<W*>`／status recognized（仍可能有 error）；無 model 的 unresolved 使用 `source:<role>:<handles>`、`待修-<handle>`、member_id=None，不新增 W* |
| 帶 competition 的 model 仍存在 | `tests/test_dxf_waler_contact_face_recognition.py:2463` | Waler models 仍可有 formal face，但 can_import=False；blocking 不會自動撤銷／釋出 W* |
| Project rows／Append | `models.py:1324`～`:1361`；`tests/test_dxf_input.py:2149` | 先驗 can_import，再為 `self.walers` 配置不撞既有 rows 的 IDs，依當次 id_map 重映射連接；不重編既有 Project IDs |

保持此 lifecycle，對即將由 `_make_waler()` materialize 的既有 collection 作 stable partition：第一層在前、第二層在後，保留各組內原先順序。N 是其中第一層的 Waler-model candidates 數量，包含仍存在的 provisional／blocking candidates，不是 raw source 數、所有暫存候選數或已 formal-contact-face 數。第一層有一支 model、一個沒有 model 的 unresolved source，第二層有一支 model時為 W1／待修來源／W2；若第一層另有一支 provisional model，則它也占號，第二層由 W3 接續。第一層沒有可 materialize 物件（即使仍有 failed sources），第二層從 W1 開始。

目前 `_deduplicate_candidates()` 依 method priority／confidence 穩定排序，同鍵仍受既有輸入次序影響；`layer_names` 亦沿用 DXF layer table 次序。現有 HATCH permutation 測試（`:1126`、`:1199`）比較 source-owned 幾何／材料／問題，不保證所有 raw entity permutations 的 source→W* map 都不變。本 change 不新增幾何排序／tie-break，也不重構 Waler identity：穩定性驗收是既有排序後 ordered candidate facts 相同（含原有同鍵次序），或只改跨組交錯、不改各組 ordered facts時，group ordering／W* mapping 必須相同；Review rows 重新排列也不能重新編號。不能把單純幾何相同擴大成任意原始次序均有永久 ID。

canonical source identity 是 role＋normalized 完整 handles，保留既有定義且兩組工程 role 均為 `waler`；組別另由 source usage 判定。ReviewItem key 只是目前投影索引，recognized key 含 W* 而可隨重編變更，不可當作永久 source key。W* 是目前 model/display ID 及當次 connection reference。新增／移除／改組後，manual override 依 source identity 匹配重驗；connection 由目前來源關係及當次 ID map 重建；confirmation 依當前 signature 重驗，不符合即未確認，不能依舊 W* 搬移。現行 Waler signature 包含 model ID（`review_confirmation.py:151`～`:154`、`:242`），所以單純重編也可能使確認失效；本 change 不為了保留確認而改造成 ID-insensitive signature。Append 只替新 rows 按組分配可用 ID，不重編既有 rows。

Waler span context、terminal relations、contact-face、Strut／Brace finalization、Column／Beam／CornerBrace 與 Project mapping 仍使用同一份合併 collection；維持已完成共同區域 change 的 DXF 新 Strut rows Zoning 留白契約，不恢復 initial Zoning 入口。不得新增 group filter、替工程規則加例外，或讓 Preview 的一組關閉後從工程 context 消失。

`validate_duplicate_engineering_members()` 與既有 overlap／competition 仍運作。跨組保留候選不代表幾何一定合法；若兩支平面等價觸發原有 duplicate blocker，先保留可定位的兩組來源及錯誤，後續高程 change 再明確決定其工程語意。這是本 change 已明列的限制，不以降低 severity 解決。

### D3：DXF state 延續及人工決策重驗

`DXFReviewWorkflow` 維持 authoritative owner。辨識提交與 snapshot 建立時，`workflow.layer_roles` 及 `result.layer_classification` 必須來自同一份已驗證 staged 分類；不能讓 GUI variables 成為另一份正式真相。此處只補充分組的同步與驗證，不重構整個 Review transaction。

既有 `layer_classification`／`layer_assignments` 保存 `waler` 或 `waler_secondary`；`to_debug_dict()`、`serialize_state()`、same-session cache eligibility、disk rebuild、completed DXF state 與 recovery candidate 都保留原用途。`SourceGeometry.role`、`ReviewItem.role`、`ExcludedSource.role`、manual override identity 仍為 `waler`，讓既有工具與材料流程適用兩組。

#### Review state value-space compatibility

維持 Project schema 4、Review state version 2，是因為原有 map／assignment records／JSON 欄位形狀沒有改變，只將 `waler_secondary` 加入 layer-classification 的合法 source-usage value space，不是宣稱新版 token 可被舊程式理解。`review_workflow.py:320`、`:1937` 與 `review_recovery_planner.py:65`、`:511` 已以既有 map／list 保存讀取 classification；必須在這些入口完整保留 token。

- 新版讀取 legacy `waler` 仍為第一層；新版含 `waler_secondary` 的 serialize／deserialize／Save／Pause／cache Resume／disk rebuild／recovery 全程保留原值。
- 不為向舊版相容而降為 `waler`、`ignore`、unknown、刪掉分類或移到本機 preference；不新增 downgrade migration。
- version 2 不代表任意 token 合法。依 `importer.py:333`～`:347` 的明確 allowed-value validation，真正未知／非法值維持既有拒絕行為與原 state；不得把 typo 或未來未知值猜成第二層。
- `dialog.py:380` 的舊 label fallback 不是 data migration。需新增新 token 的明確用途映射，不能讓它在 UI fallback 變「忽略」後再保存成 ignore。對真正非法值不藉 UI fallback 合法化。
- cache 可用性須驗證原始 source usage classification，不能只比較投影後 engineering role；否則兩組都變 `waler` 會錯用舊組別 cache。
- recovery 沿用原 isolation／acceptance contract，candidate state 必須保留可驗證的第二層 token；拒絕、無法驗證或非法分類時保留舊 committed state，不靠 token 降級湊出相容。
- 沒有 DXF state 的 Project 不新增 grouping／分類／default state；舊程式讀新 token 不屬於本 change 的 backward-reader 保證。

以上是既有結構的 value-space 擴充，不改 source identity、Project row shape 或版本，也不執行現有專案的 schema migration。

白箱已確認 `review_confirmation_signature()` 的現有 payload 為 role、members、coordinate_system、waler_contact_review 與 problems，沒有獨立來源用途值；同一 source_layer 改組且其他 facts 相同時，不能假設現有 payload 已涵蓋組別。確認 signature 必須新增有效組別判別，同時維持未變更第一層 legacy signature 相容：第一層沿用原 payload 不增加資料，第二層加入穩定的組別 discriminator。此 discriminator 不取代現有 member／ID／geometry／problems 依據，不建立另一份確認真相。不能因新增第一層預設欄位使舊第一層整批失效，也不能因第二層與第一層工程 role 相同而重用確認。

改用途成功後，重新辨識並重驗受影響來源／依賴的人工決策及確認；被移組來源至少要重新確認。純 label 改名、filter 或 visibility 不走此 mutation。未成功提交的改用途維持原 result、classification 與 confirmation。

Changed-fingerprint recovery 仍經 `review_recovery_planner.py` 的隔離辨識與既有使用者接受流程。比對分類時須區分來源用途與工程角色：角色相同不能忽略第一層／第二層變更；不能盲目將 saved classification 套給不相容來源。分類消失、變更或無法驗證時，依原 recovery 規則標示 requires-review／disabled，不能移轉舊確認。既有安全性 spec 不變。

不新增 Waler row、Domain entity 或 Solver DTO 欄位，不改 `schema_version: 4` 或 `review_state_version: 2`。分組可在專案附帶的 DXF state 中延續；完成匯入後的 Main Waler 表沒有新的組別欄位。未來高程 change 應透過來源分組查詢接續，不能解析 Remark、中文標籤或 Waler ID；若需要正式 Project metadata，另提契約。

### D4：Review filter 與 Preview 顯示投影

清單保留全部構件／全部圍令的檢視，新增第一層／第二層 filter 及列／選取明細標籤。既有 status／severity filter 與組別 filter 取交集，只改 rows projection，不刪除 canonical ReviewItems。unresolved item 使用 `source_layers`／source provenance 查組別；跨組 diagnostics 出現在兩組相關檢視但不複製 ProblemRecord。問題總表保持全案入口。

Preview 顯示分類固定為：`waler`、`waler_secondary`、`strut`、`brace`、`column`、`beam`、`corner_brace`、`continuous_wall`、`auxiliary`。原始外框另計，不納入九項；value controls 共十個。改用明確的顯示項目表及工程／背景分組，不讓 `zip(...[:8])`、前六項切片或 role prefix 產生錯誤分類。

`_member_is_base_visible()`、來源幾何／文字 predicate、source-layer items、diagnostic drawing、fit bounds、正式 member hit lines 與 error-source index 必須共用 group-to-display-key。先套既有 render eligibility，再套 group 開關與外框條件；未符合 focus／工具例外的隱藏來源不能命中。跨組問題被選取時，既有最小 `focus_handles` 例外仍可繪製，不能因組別開關抑制錯誤定位，也不能開啟整組。清單 filter 不更改開關。

保留單行收合入口、九項 `N/9` 摘要、批次一次 projection、viewport／Tab／Escape 與 focus／overlay 契約。640×480 下展開區可換列；不提升最小尺寸或改用新的視窗尺寸狀態。summary 從完整九項 snapshot 推導，不保存第二份可見數量。

本機 preference 保留 `role_visibility.waler` 的第一層原值，新 `waler_secondary` 無值時為 True。沿用既有逐鍵 bool sanitize、auxiliary legacy fallback 及生命周期保存，unknown key 忽略。第一層原本 False 不能讓新增第二層也隱藏。展開狀態、summary 及顯示偏好不進入 Project／paused Review payload。

### D5：驗證順序與工程邊界

先規劃最小 synthetic fixtures，分別覆蓋共用 extraction、每一個 group-local destructive 入口及聯集工程 validation；特別驗證跨組 LINE／outline 對等價 HATCH 不被 suppression、同組 evidence 仍可被 claim。完全重疊 fixture 的成功條件是來源及組別不遺失且可定位、原 diagnostics／severity／blocking 保留，不能以能否匯入作分組成功的判準。

W* regression 使用白箱定義的 materialization collection，覆蓋第一層 model＋無 model unresolved＋第二層 model、另有 provisional／blocking model、所有第一層 sources 都 rejected／excluded、all-first baseline、目前 deterministic ordered facts 不變的 row／source order 變化、重新編號後 replay／signature／connection、Append 舊 IDs 不變。不新增另一個 candidate 預占號碼或通過 can_import 才編號的階段。

其次驗證 default mappings、Review filter、confirmation、exclusion／restore、disk/cache resume、來源 recovery、opaque persistence。最後驗證九項 UI、summary、命中及 640×480／1100×800 真實 Tk 工作區。不能只測 labels 存在，必須證明兩組相互獨立且 canonical truth 不變。

最接近的既有測試包括 `test_dxf_input`、`test_dxf_hatch_waler_recognition`、`test_dxf_material_recognition`、`test_dxf_review_items`、`test_dxf_review_settings`、`test_dxf_review_confirmation`、`test_dxf_review_workflow`、`test_dxf_source_exclusion`、`test_dxf_preview_visibility`、`test_dxf_review_layout`、`test_project_persistence` 及 boundary tests。具體分批命令在 tasks 內列出；後續只有出現新失敗／疑慮才重複擴大檢查。

## Architecture Alignment

本 change 沿用既有架構，不改依賴方向：

- `models.py`／`layer_roles.py`：immutable DXF 資料及 pure 用途／組別查詢，不依賴 GUI 或 Infrastructure。
- `importer.py`／`recognition.py`：辨識適配與組內去重；既有工程 finalization 不解讀 UI 標籤。
- `review_workflow.py`／confirmation／recovery：來源分類、重播、狀態重建與提交，持續不依賴 dialog／preview。
- `dialog.py`／`preview.py`／controllers：清單與圖面投影、顯示偏好、命中及 selection，不自行建立工程連接或材料規則。
- Project persistence：以既有 opaque DXF payload 保存，不定義分組工程語意。Application／Domain／Algorithms 不新增對 DXF Presentation 的依賴。

## 風險與取捨（Risks / Trade-offs）

| 風險 | 處理 |
| --- | --- |
| 第二層 token 被當成未知工程 role | 入口先驗證用途，再投影 canonical role；以 second-only 與 HATCH 測試覆蓋 |
| candidate dedup 之前已遺失跨組來源 | 逐一守住 HATCH suppression、LINE merge、outline／candidate consolidation、envelope scope 及 final dedup；合併後原 blocker 仍有效 |
| source 與 member 在不同 predicate 下顯示錯組 | 共用來源分類查詢，覆蓋 formal／unresolved／HATCH／focus／hit index |
| 新摘要與舊八角色偏好不一致 | 完整九項 sanitize 後更新；覆蓋 9/9、7/9、8/9、0/9 及 batch no-op |
| 誤以為分組已解決重疊連接 | proposal、spec、測試及交付報告均保留高程未實作及原 blocker 限制 |
| 既有工作樹已有其他功能修改 | 實作僅變更本 change 範圍，對照當前 contract；不得覆寫無關 schema／Solver 工作 |

## 部署與相容性（Migration Plan）

沒有 Project row migration 或 state version 升級。先加入用途查詢與雙組辨識，再接保存／重播，最後接 UI；全部完成並通過 tasks 的 checks 後才交付。只開啟舊專案不改來源檔或 dirty state。

舊版程式不保證能理解新 `waler_secondary` 用途；有第二層指定的 Review 應使用支援此功能的版本續作。若部署回退，保留原檔備份並使用未含第二層的既有專案，不能自動把第二層降為 ignore 或偷偷併入第一層。本 change 不建立另存舊格式或 downgrade migration 工具。

## 待決事項（Open Questions）

目前沒有必須延後的產品決策。來源分類 token、保存位置、第二層缺省顯示及不改 Project rows 均為本提案明列的設計選擇；若審閱要求不同，須先更新 proposal／spec／tasks，再實作。

規劃修訂階段只修 planning artifacts，經 strict validation 與唯讀 consistency review 後，以 proposal 的 Planning status 標示 READY FOR APPLY。該狀態不表示實作完成；後續使用者授權的 apply 進度與驗證證據見 tasks.md。
