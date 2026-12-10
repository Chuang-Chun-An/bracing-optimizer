# 圍令設定意圖、安全權限與保存設計

## 閱讀導航

- **P0 現在必讀**：D1「建立契約與占用」、D2「完整證據與借權」、D5「Review v2 保存邊界」。
- **P1 實作前閱讀**：交易讀 D3；群組顯示讀 D4；UI 讀 D6；進 Task 3／6 前必讀 tasks 的 Stop Gate A／B。
- **P2 需要時再讀**：[planning-review.md](planning-review.md) 的逐項程式證據與探查紀錄。第 1、2 組實測與目前停止點見 [stop-gate-a.md](stop-gate-a.md)；自動對稱辨識演算法、Solver 搜尋與輸出細節可先跳過。

## 方案摘要

採方案 B「允許失效設定」。Workflow 保存 source pair 的設定意圖；單一純 projection 產生來源綁定、占用與資格狀態。來源、安全權限、占用是新增門檻，長差／高程／平行／方向／材料等共同計算問題不阻止安全意圖保存。原同源兩 child 的 own face／own axis 授權獨立重驗，不能由設定存在推導。支撐與圍令仍一次提交；群組是 snapshot 投影。Review v2 必須由新 owner 明確保存新區塊及 quarantine，不能依賴 unknown-field passthrough。

## 決策對照

| Decision | 選擇與理由 | 拒絕方案 | 規格／Task |
| --- | --- | --- | --- |
| D1 | 安全意圖可保存、工程資格晚驗；完整兩端綁定才占用 | 材料例外但其他首次嚴格 gate；單端 orphan 占用 | 設定「人工新增」「占用」／1、2、3 |
| D2 | operation-local 完整證據 key，撤權後再從來源重建 | 同 root、曾配過、舊 authority 字串足以授權 | 設定「配對衍生權限」／2、Stop Gate A |
| D3 | 兩頁最終草稿、prepared-copy 一次 publish | UI 快取判定或逐頁 live mutation | 設定「雙頁草稿」／3 |
| D4 | 同 source pair mapping 供面板與匯入；G 可重排 | 持久化 G 作身分、UI 自編組 | 顯示 spec／4 |
| D5 | 具名 owner 讀寫 optional block、JSON 結構保留；v2 有條件維持 | optional 等於自動安全；只升數字就阻止舊 reader | 設定「保存與恢復」／5、Stop Gate B |
| D6 | 輕量列表與按需 assessment，套用重算 | 每次列表 render 重建全案、信任 UI cache | 設定「清單與詳細資訊」／6 |

## 背景與目標

動機見 [proposal.md](proposal.md)。本次重新檢查現行 production、tests、serializer 與 Domain／主規格，證據與實測見 [planning-review.md](planning-review.md) E1～E9。

現行 Application 的 `build_waler_group_contract` 管理組合資格；Main 單筆輸入可暫時不一致，計算／候選採用才要求完整有效。DXF 尚無任意人工圍令 API。原 design 把長差／方向／高程升成首次新增 gate 是本 planning 的產品選擇，沒有 Domain 必須如此的證據。既有支撐採較嚴新增及 orphan 單端占用，不直接複製成圍令契約。

Planning Review 已通過；第 1、2 組與 Gate A 證據見 [stop-gate-a.md](stop-gate-a.md)。後續第 3～5 組證據見 [task-3-review.md](task-3-review.md)、[task-4-review.md](task-4-review.md)、[stop-gate-b.md](stop-gate-b.md)。第 6 組 UI／面板已完成，見 [task-6-review.md](task-6-review.md)。目前 **26/26**，第 7 組完整執行、既有失敗與 scope 核對見 [verification-report.md](verification-report.md)。本作業不修改 main specs 或其他 change，不 sync／archive。

## Decisions

### D1：建立契約與單一占用 projection

新增 typed source reference／unordered manual pair；使用 normalized handles、原用途及既有 root／child／split leaf subject，不偽造 assembly。Workflow 是 live 意圖唯一 owner；result 僅攜 immutable 投影。G 號與 W 編號皆不作永久 key。

建立資格分三層，首次與已保存設定的工程判斷相同；保留舊失效意圖不等於允許新增新的 A／B 不合法組合：

| 層 | 條件 | 新增／套用 |
| --- | --- | --- |
| A 來源 Blocking | 同一實體、非 Waler、任意文字、來源缺失／不唯一、非法 reference、隱藏 parent、已排除來源 | 拒絕新設定；原紀錄保留為來源待確認 |
| B 組合 Blocking | 被別組占用、已確定兩支均有正式關係、跨來源缺少獨立合法工程線、必須借非原證據伙伴權限 | 拒絕新設定；不生成授權 |
| C 目前資格問題 | 原長差 >5 mm、高程不相同／未定、平行或方向不合、有效材料問題、獨立工程線已成立時的 pending 關係 | 可新增／套用意圖，標待驗證，完整計算 gate 仍阻擋 |

高程缺值不補零；5 mm 含等號，不先取整；兩支空材料沿原 fallback，不無條件標失效。平行、方向等仍是正式共同計算 Hard Constraints，移動新增 UI gate 不修改它們。幾何非有限／退化或來源不支持不是 C，而是 A／B 的來源或工程線不成立。

C 不授予假 face／connection。原同源組若工程線必須依賴配對，新增時必須先通過 D2 安全授權；pending 或來源高程不可靠使 D2 不能成立時，屬 B，不以「C 可保存」繞過。跨來源且工程線獨立時，同樣 pending 可僅作 C。這是安全前提的差異，不是兩套新增方案。

全部狀態是衍生值，不持久化：

| projection 狀態 | 占用 | G 投影／工程效果 | 操作 |
| --- | --- | --- | --- |
| active | 兩支 | 同組；共同計算仍經正式入口 | 可移除 |
| invalid_but_bound | 兩支，須兩來源皆唯一 | 同組但待驗證；不得共同求解／採用新結果 | 可修正或移除 |
| unresolved_reference | 否，即使只有一端可解析也整組釋放 | 無 G、無借權、不猜目前伙伴 | 以保存 pair key 檢視／移除 |
| changed_content_requires_review | 否 | 無 G、無借權；原意圖僅供查閱 | 明確人工重建；原待確認紀錄不可靜默丟棄 |
| excluded_auto | 否 | 無自動組、不授權；可與 active manual 同時存在 | 人工新增同組 |
| draft_added | 僅最終草稿占用兩支 | 只在草稿顯示預期狀態 | 加入不改 live |
| draft_removed | 僅最終草稿釋放 | live 維持原值至套用 | 可在同草稿改配 |
| quarantined_conflict | 否 | 不按順序挑 winner、不投影半組 | 保留 raw，阻擋圍令設定修改／完成 |

`active` 是目前已通過所需共同資格的投影，不表示保證有解。`invalid_but_bound` 包含日後工程線或雙側關係失效：意圖與占用仍保留，舊配對衍生權限則按 D2 撤銷／重驗。真實獨立連接不隨失效刪除。若只是材料 C，但 D2 仍有完整且適用的來源證據，可保留原允許的 own face／axis；此權限不等於共同計算通過。不得以一般 `has_available_layout_line` 把舊 `paired_face` 誤當跨來源獨立工程線。

占用由同一純 projection 供 UI／Workflow 查詢。serializer 只保存意圖與 quarantine，不能重跑 source recognition 或自行推論占用；parse→serialize→重新 bind 的投影須一致。來源未完整綁定的紀錄不保留單端占用，與既有支撐明確不同；原未綁定 A/B 後續恢復並撞到 A/C 時轉為衝突，不自動驅逐 A/C 或選先到者。

### D2：完整證據 key 與 operation-local 權限

現有 `DoubleWalerMember` 有 assembly、parent handles、slot、source_axis、outer_faces、usage；subject 由 assembly＋slot 決定。`DXFImportResult` 有 fingerprint、目前工程事實、geometry policy／tolerances，Workflow 有 revision。這些足以組成 operation-local 證據；Planning Review 時舊 resolver 僅看 assembly／slots／suppression。第 2 組已新增 scoped port 與 configured pair／revision／fingerprint guards；自動辨識預設路徑仍維持舊契約。

新增 immutable runtime proof／grant context，不建立新的 durable owner 或 source evidence，不增加 `DoubleWalerMember` 持久欄位。完整 key 至少包含：

1. 已驗證原 auto assembly identity、真實 parent handles 與 usage。
2. 原 child A／B 的完整 subjects 與 slot 對應；目前 source references 的 exact unordered pair。
3. evidence type：paired_face 或 paired_axis。
4. 各 child 原 outer_faces／source_axis、方向及 policy／tolerance signature；paired_face 另含目前唯一 owner terminal／side normal／選中 own face；paired_axis 必須證明零有效且零 pending 關係。
5. 目前 configured pair identity、origin、完整 manual／auto exclusion 意圖簽章（含 legacy suppression）、來源可用／排除狀態。
6. source fingerprint 必須是目前重驗過的值；result snapshot／工程事實簽章、Workflow revision、operation token。值相同但 context 不同也不得沿用舊 grant。

若 fingerprint 或證據不足，不使用 legacy path fallback 來授新權。顯示 ID、幾何接近、同 parent、metadata 曾有伙伴、舊 authority 字串都不足。parent＋兩 child 證據本身仍由原 recognizer／validator 擁有，不增加 joined owner。

評估順序：解析來源與最終設定 → 撤回 staged result 所有舊 pair-derived authority → 從原 physical facts／目前正式及 pending 關係計算獨立結果 → 僅對 exact 原 A/B 且當前設定成立者執行既有 face／axis 解析 → 產生帶 context 的 private grant／outcome → 重新做完整工程 assessment。材料等 C 不能擴張 grant；高程／pending 若使來源權限不適用就不授權。

不要清除 live suppression 或偽造 accepted 來「恢復」；由 effective configured-pair context 決定 manual 原組可重驗，auto suppression 繼續限制自動正式化。跨來源的兩條線必須在撤回舊 grant 後仍各自合法；原 paired_axis 雖可排料，仍不是獨立 contact evidence。

完整反例鏈：

| 操作 | 必要結果 |
| --- | --- |
| W1/W2 原 auto | 只有原證據允許的 own face／axis；無假連接 |
| 排除 W1/W2 | 設定撤回；舊 pair grant 失效，獨立權限保留 |
| 人工重建 W1/W2 | 只有完整 exact proof 及目前 context 通過才重新授權 |
| 再移除 W1/W2 | 留普通 auto exclusion；撤回 grant |
| 新增 W1/W3 | W1、W3 各自獨立合法才可設定；不得讀 W2 grant。若 W1 仍需 W2 借權則拒絕 |
| 再回 W1/W2 | 先移除其他占用，重驗新 fingerprint／facts／revision，不能復用上次 token |

Planning Review 時的私有探查只證明既有 primitive。後續第 2 組實作已由 focused integration tests 證明 pure prepare 的完整 W1/W2→排除→manual 重建→移除→W1/W3→回原組與失敗隔離；這不是 Workflow 新增／提交 API 的端到端驗收。實測與負例見 [stop-gate-a.md](stop-gate-a.md)。

### D3：最終草稿及 prepared-copy commit

延伸 `DoubleSupportSettingsDraft` 的意圖與完整 baseline；依最終草稿計算占用，先移除 invalid A/B 再新增 A/C 可暫時成立，套用重新 bind。A／B 失敗拒絕新增，C 仍可提交。支撐保留原資格／占用契約，不因圍令方案 B 變更支撐行為。

移除 committed manual 留普通 auto exclusion；移除尚未提交新增只撤銷新增。排除只限制 auto，不占用或擋同組 manual；新增再移除回 baseline 必須 no-op。source stale、revision／settings baseline 改變一律拒絕；即使 UI cache 顯示可加入，套用仍從當前資料重算。

沿用 prepared-copy publish 邊界，但 `copy.copy(self)` 本身不是深層隔離保證。所有會被新路徑修改的 mutable owner（設定 raw/quarantine、確認 map、candidate store、來源／高程／設計輸入、衍生權限 cache）必須各自 private staged 或 immutable；operation proof 只附新 outcome，不回填舊 result。freshness 再確認成功後一次 swap；任何 assessment／refresh／重建／publish 前晚期失敗均不得改 live 或污染 importer/cache。Stop Gate A 先證明純 private prepare 失敗隔離，Task 3 再驗 Workflow 的真實 late commit failure。

### D4：群組投影與工程資料

從 `DXFImportResult.to_project_rows()` 的分組分配抽出小型純 helper，供正式轉換與面板使用同一當前 source→member／G mapping 及 ID／保留名稱 context。完整綁定且不衝突的 active／invalid_but_bound 都可有 G；未綁定／changed-content／quarantine 不猜組號。

Task 4 已實作 `project_row_context()` 與 `project_waler_groups()`，沿用單一 `bind_waler_pair_sources()`／assessment 的來源 binder。Workflow 及 prepared-copy 將 immutable 意圖輸入帶到 result；不帶 G、有效性或權限 cache，也不由 debug serializer 寫出第二個區塊。群組 helper 只綁來源，不執行資格 assessment／contact refresh；其結果不宣稱具共同計算資格。保存／requires_review owner 的 hydration 仍由 Task 5 接線，面板由 Task 6.4 使用 helper。

G 僅是 snapshot 編號。新增排序更前的 pair 可令舊 G1 變 G2；意圖、占用、伙伴、排除與 proof 必須仍綁原 source pair。測排序重排及正式 rows 一致。單支 `Waler.to_project_row()` 不擁有可變 group；不改 Main 已完成 rows。

可保存失效意圖不等於可完成匯入：原 Review 分區／高程、工程線、blocking problems 與人工確認 gate 不變。若因缺高程或工程線不能匯入，仍可 Pause／保存設定；若所有原匯入條件通過而只有共同計算 C 不符，正式轉換保留 G，Main 明確報錯。禁止靜默拆組後算單支或採用舊 cache。

### D5：Review v2 的具名選用區塊與資料保留

採方案 A 的「具名 owner 擴充」：沿現有 `manual_double_support_pairs` 等 v2 子區塊模式增加 `double_waler_settings`（format_version 1、manual_pairs、excluded_auto_pairs）。不是宣稱 v2 有任意未知欄位的通用 passthrough。

程式證據：`ProjectSerializer.prepare_for_load`／ProjectService 對 DXF state 保留 JSON 結構；Review `serialize_review_state` 在有 result 時從 `to_debug_dict()` 重建，僅再寫入已接管的區塊。本輪探查未知新區塊在此分支消失。既有人工支撐 owner 可 parse／serialize 保留 unknown／corrupt 結構，且使用 Review v2；測試證明具名擴充可行，但不能代替新 owner 的驗收。

新 owner 必須覆蓋：初次 hydration、有 result／無 result 序列化、其他 Review 修改後保存、same-fingerprint、source 排除／還原、recovery planner fresh candidate state、Pause／Complete outcome 及 Project payload 往返。沒有區塊就是空人工／新排除意圖；legacy `double_waler_state.suppressed_assemblies` 保留並與新排除聯集。新操作只寫新 owner，不雙寫同義決策；manual 原組 grant 可以成立但 auto exclusion 保留。

Task 5 已接線：Workflow 的 `waler_pair_settings` 擁有主區塊；changed-content 的原始設定另以同格式 `double_waler_settings_requires_review` 保存於 `waler_pending_settings`，標記哪些人工紀錄尚未明確重建。這是來源待確認輸入，不保存有效性、占用或 grant。fresh candidate 在第一次 recognize 前就帶入待確認狀態，避免中途 auto fallback；正式 G 與授權仍由目前雙端來源重算。明確 rebuild API 接受舊保存 pair 與目前 typed pair，兩頁同次重驗／提交，成功才移除對應 pending 記錄；一般新增不能默認消解它。只有 pending 區塊的已知人工紀錄也保留為 inactive owner 並可按 key 移除。

`double_waler_persistence` 的既有驗證入口已延伸 parse 新區塊及 pending 區塊，ProjectSerializer 沿原入口驗證，不在保存時執行 source binder。quarantine 由 Workflow 在 runtime 產生阻擋完成的明確診斷；僅支撐／其他 Review 修改可保持原 raw 保存。關聯重建消費 scoped contacts，避免 legacy refresh 再授權已排除的組；split／cancel 的 prepared projection 也重驗，不將隱藏 parent 配對搬給 leaf。

保留單位為完整 JSON 結構和值，不承諾原 bytes、空白、鍵順序或數字字面格式。Project 本來會 JSON decode／encode；需 byte-for-byte 時保留原檔／備份，不在本案建立原始 bytes owner。

| 異常 | 保留與效果 | 允許操作 |
| --- | --- | --- |
| unknown format／結構無法解析 | 整個 block deep-copy raw quarantine；無占用、無新 pair grant／G | 拒絕所有圍令設定變更；其他頁／Review 可修改並原樣保存；阻止 Complete 靜默丟失 |
| corrupt entry | 保留整個 block（含合法 entries）及 entry 位置／原因，不提交可疑部分 | 同上，不以部分重建覆寫；需明確修復後重開設定 |
| A/B、A/C 皆完整綁定造成衝突 | 保留全部原 definitions，不挑 winner；本 block quarantine、無占用／pair effects | 同上；獨立真實幾何／連接不刪除 |
| unresolved／changed-content record | 可解析原意圖持續保存，但無當前占用／G／grant | 可按保存 key 移除或明確重建 |

quarantine 不占用，不代表可忽略而開 auto fallback：異常 block 的圍令 pair 投影／新借權須暫停，避免未知 manual 被 auto 取代；source recognition facts 與真實獨立連接仍保留。僅支撐變更的共同草稿若圍令 raw／baseline 完全不變，可原子提交並保留 raw；任何會重寫該 block 的圍令變更拒絕。此保守 whole-block 策略避免推測 corrupt entry 涉及哪些實體，不增加修檔 UI。

same-fingerprint unresolved 是整組不綁定；changed-content 手工意圖一律進 requires_review 保存、不授權／占用。明確重建需選目前兩支重新過 A／B，原待確認紀錄以同次操作明確消解；不按 W ID 或近鄰搬移。既有 auto assembly＋兩 child recovery 不改。serializer 不執行 runtime occupancy 判定；source 衝突由單一 binder 產生，無法 bind 時不以 raw 重複 handles 自行宣布占用。

Task 5 的新 owner 與實際存檔測試已支持維持 Project schema 6、Review 外層 2、成果格式 1；分支證據見 [stop-gate-b.md](stop-gate-b.md)。Stop Gate B 已通過；日後若新 reader 任一路徑不能保留資料，仍須停止提出最小安全替代／版本策略，不繞過。現行 reader 沒有以 review_state_version 拒絕未來版本的可靠 gate，單獨改數字也不能保護舊 reader。

舊程式在未進 Review 的 Completed Open／Save，現有 deep-copy 路徑可保留未識別結構；一旦進 Review 有 result 再保存，會刪除未接管 block。因此不保證舊程式能安全編輯新 Review，不以 Project schema 6 可讀當作保證。新程式讀未知 block 必須原樣保留並鎖寫；completed Open／Save 不跑 recognition／pair refresh／建組，正式 rows 與歷史不被 metadata 反寫。外層既有 tmp／backup／atomic replace／managed DXF rollback 保持，不另實作存檔交易。

### D6：輕量列表、按需詳細資訊與一致文字

列表 projection 只提供 pair、origin、occupancy、current status、partner；不要每個 render 呼叫全案重建。詳細 assessment 可按 draft revision、source baseline、result revision／snapshot 與設定簽章快取，任一變更失效；套用從目前 live 重算，不信 cache。

UI 至少區分「已設定」「已設定但共同配置待驗證」「目前失效」「來源待確認」「未配對」「自動已排除」，origin 與工程狀態分欄／摘要表達，不把「設定不存在」叫失效。移除 manual 後只剩 auto exclusion，必須顯示「自動配對目前已排除，可人工新增同組重建」。unknown／conflict 可檢視原因，不提供偷偷 accepted 或丟 raw 的操作。保留原 editor／支撐頁，不全面重構。

Task 6 已接入 `waler_pair_view`／`waler_settings_page`，圍令列表只綁來源；未做詳細評估的已設定列保守標待驗證。詳細資訊使用同一次 disposable preparation 的 projection 與 staged result，不能把仍有舊 partner grant 的 live 工程線當作草稿排除後結果。UI cache 僅保留這次唯讀評估，完整 Workflow baseline／draft 改變即失效；套用仍走原子 Workflow 重驗。Main 供應既有 rows 命名 context，面板與正式匯入共用 G mapping，匯入方式變更時刷新。原支撐頁在需要時切回才刷新，圍令 render 不觸發其全案重建。

## Architecture Alignment

沿用 Presentation → Workflow／Application → Domain 的既有依賴。DXF models 擁有真實來源證據，Workflow 擁有人工意圖；runtime permission context／occupancy 都是操作投影，沒有第三個工程 truth。Application 的 contract／正式計算 gates 不因新 UI 重新定義。serializer 管結構保留，不進 Solver。無新 joined owner、Domain 規則或容差。

## 風險與取捨

- 允許失效設定可能被誤認可算 → 明示 C 狀態；保留原 import gates 與共同計算 gate。
- orphan 不占用使日後來源恢復可能衝突 → 原意圖保留，重新 bind 時 quarantine，不能任選 winner。
- 同 root 借權與 stale authority 混淆 → 完整 proof key、先撤權再重建；Gate A 必測第三支。
- Review debug 重建會掉 unknown 欄 → 新 owner 覆蓋所有分支，Gate B 實測；不宣稱泛用擴充。
- whole-block quarantine 降低可編輯性 → 其他 Review／支撐操作與原樣 Save 可行；不犧牲 raw 完整性。
- G 重排造成誤綁 → 只用 source pair identity；source mapping／匯入共用。

## 相容、驗證與停止條件

Planning Review 的 80 項基線測試及兩組記憶體探查只證明當時既有行為，見 planning-review。第 1～3 組的新 manual APIs、proof context、occupancy projection 與 Workflow 交易現已有獨立實測；v2 owner 往返仍須 Task 5 與 Gate B 驗證。

Task 2 後 Stop Gate A、Task 5 後 Stop Gate B 都是實際實作證據門檻；文件 strict validation 不能當通過。證據缺失需新工程權限、Domain 規則或外層版本策略時停止回報。第 1～7 組共 26 項 checkbox 已完成，Gate A／B 已通過；本 change 情境有實測證據，全套仍有 14 個已定位失敗與 46 個資料缺失略過，詳最終驗收報告。方案 B 已獲核准，沒有新增產品政策決策。
