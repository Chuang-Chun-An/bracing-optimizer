# Tasks

## 實作前閱讀

- **P0 現在必讀**：本檔「目前狀態」、[proposal 快速摘要、主要流程與不變事項](proposal.md)、[design D1／D3／D4／D6.1](design.md)。完成度以下列勾選及實際證據為準。
- **A 基線／前置修正**：A0b／A0c 已完成；恢復本案時先讀 design D6.1，核對 A0／A0d，再做 A1；其他基線讀 design「背景與已確認證據」、D6。歷史證據與目前版本分開，不以微量測預填通過。
- **B 初始設定**：design D1／D2、[初始設定 delta](specs/dxf-review-initial-design-settings/spec.md)、[support-adjacency delta](specs/support-adjacency/spec.md)。
- **C 判側及證據**：design D3／D4、[雙圍令 delta](specs/dxf-double-waler-settings/spec.md) 三個 Requirements；主規格原組 proof、直接／伙伴及未知候選邊界。
- **D 生命週期**：design D5／D6.1、初始設定保護情境、既有來源排除／還原與 pair permission tests；共用角撐案的入口／提交後一致性證據，不重建還原框架。
- **E 驗收**：design D6、proposal「驗收與停止條件」，對照全部 delta scenarios。
- **P2 需要時再讀／可先跳過**：配對 UI、角撐本體算法、Solver 搜尋及其他 change；不在本案整理其架構。

## 目前狀態

歷次 Apply checkpoint 原文已移至 [apply-log.md](apply-log.md)；本節只記目前狀態。

- **進度**：21/21（A 全部、B1–B4 完成；C3／C4 已於 2026-12-14 移出本案）。Stop Gate A 通過；C1／C2／C5 完成，Stop Gate B 通過；D1–D4 完成，Stop Gate C 通過；E1–E4 完成，Stop Gate D 通過（效能中位 258.6→117.2 s）。未 sync／archive。
- **Stop Gate A（2026-12-14）**：B focused tests 證明未連接的可靠 Strut 也取得起始區、普通設定在首個 pair 投影前齊備、非本次來源缺值不補零、同次補齊重用本次區／型式、private staging 與失敗注入不改 live。Y05 產品 trace：lifecycle／prepare 3→2，首入口已有設定，169／107／62 不變；完整比較只差 policy 版本、guard digest 及 settings zones／assignments，Review／World debug exact（`tmp/y05_init_apply_20261214/report.md`）。剩餘兩次完整 prepare 屬 C。
- **已恢復（2026-12-14）**：角撐案 Stop Gate C 通過並交回同版本證據（[handover-y05.md](../unify-corner-brace-recognition-across-review-lifecycle/handover-y05.md)）；A0、A0d 已於產品入口核對。
- **A0 線索**：角撐案紀錄顯示原 Y1A 完整保存恢復／確認測試已重跑通過（其 apply-log D6 與 3.1 checkpoint），但須在角撐正式接線後的同版本重驗，現在不勾選。
- **A0d（2026-12-11 更新）**：`D8E／DA9`、`106A／1085` 六筆 Waler error／兩列 Review 恢復差異，使用者 2026-12-11 決定接受為已知差異、不改程式（逐線 error 與 blocking 一致，只少整組彙總；重現須補零或保存失敗分組，見角撐案 apply-log「Y05 第三層 Waler 恢復差異定位」）。1.0d 比對時此差異不算新回歸。角撐案同時確認傳統高程 W8／W9、10 支 Strut 關聯與 4 則 `BEAM_NOT_ASSOCIATED` 對應本案 A0c 兩組 Beam，由本案 1.0c／1.0d 處理。

## 1. A：固定基線及依賴清單

- [x] 1.0 A0 修復已核准的 Y1A 前置阻擋：`independent_source_models` 接受一般 canonical 流程目前可信的 unit／winner／Body 映射，不強制走模板 collection。同步測合法同來源雙角撐、同單位重複、偽造 Body、來源／scope／owner 過期及真正歧義；保留模板原檢查。驗收：原 Y1A 完整初始化測試及最近來源／activation tests 通過，52 支角撐／52 筆正式連接保留，不改 DXF／golden 或工程規則。（既有 G3；design 前置修正；證據 2026-12-14：2026-12-08 已接上一般 canonical 可信單位映射，唯一剩餘阻擋為 protected→legacy 重建改變 Body identity；角撐案 6.1（`ae0cd2cb`）移除該路徑後，原 `test_y1a_has_four_walers_fifteen_struts_and_one_normal_support_zone` 於產品入口通過；Y1A fresh 與磁碟 Resume 皆 52 支角撐／52 筆連接、可匯入；`test_corner_brace_source_models`、`exact_source_models`、`body_selection_activation`、`independent_template_activation` 於角撐案最終回歸通過）
- [x] 1.0b A0b 接上已核准的恢復身分／普通設定交接：只消費當次 producer 的一對一 CornerBrace bindings，讓高程、待選／顯示及交接查回原 assignment，不改分區或正式幾何。測缺當次證據、多解、角色錯誤、人工清空／requires_review、序列化、非角撐不變與確認仍按完整工程狀態失效。驗收：同來源恢復設定保持，無新 schema／saved cache 或 authority；原 Y1A 完整確認斷言若因真實端板投影差異仍失敗，A0 不算通過，停止回報。（design A0b）
- [x] 1.0c A0c 修正 Beam 逐筆合併的來源／高程證據承接，範圍限 `recognition.py`／`elevation_context.py` 及必要既有來源綁定接線。先重現三／四來源中間 key 問題，再補有效 0／非零高程與拒絕反例：來源缺少／改變／綁定缺失或衝突、不同 owner／高程、不可用／排除、幾何不符、人工清空／requires_review；亦測取消、過期、失敗不污染 live。驗收：完整可靠組讀回原設定，部分候選不取得獨立設定；原 axis／path 與來源門檻、其他角色及交易保持，不新增 schema／永久 alias 或第二套算法，最近來源高程及 module boundary tests 通過。（design A0c；Beam 還原 Requirement）
- [x] 1.0d A0d 在 A0c focused tests 通過後，以同版本同來源設定重跑 Y05 第三層 fresh／記憶體 Resume／磁碟 Resume，保存 manifests 及完整 World／Review／Review-state／settings／confirmation／completion 比較。驗收：兩組三／四來源 Beam 維持原完整身分與設定；逐項核對 W8／W9、contact reviews、角撐／Body／正式關係及 Project 交接效果，不只比數量、不取消 pair gate 或複製舊 grant。六筆診斷／兩列 Review 差異由角撐案 5.5 單一修正（2026-12-10 決定為恢復一致性 bug），本項引用相同版本證據與阻擋；其 F 正式接線後須有產品入口重驗，不以私有 staged 結果代替。仍有差異先回報，不自動擴修；這不是五次正常效能驗收，也不代表其他 Gate 已完成。（design A0c／D6／D6.1；Beam 還原 Requirement；證據 2026-12-14 產品入口：`tmp/beam_elevation_reassembly_20261209/product-20261214/report.md`，三階段 62 Beam／76 角撐／76 連接／264 Body，兩組三／四來源 Beam 完整，W8／W9 formal／paired_face，正式集合／設定／高程／確認／pair engineering exact；唯一差異為使用者 2026-12-11 接受的六則 Waler error／兩列 Review，與 2026-12-09 staged 計數相同，無新增訊息）
- [x] 1.1 A1 在獨立 tmp 證據目錄保存當時 source／code hashes、環境、Y05 mapping、完整 World／Review／Review-state／completion／confirmation 及正常完整前測；先跑最近初始設定與 pair 測試並記錄既存失敗。驗收：有可重現 manifest、輸出及結果，不覆寫 DXF、golden 或 saved corpus。（D6；證據 2026-12-14：`tmp/y05_init_apply_20261214/report.md`，版本 `1120b3c5`、DXF SHA-256 `92ddf8ab…6aec`；五次串行 fresh-process 全 passed、manifest 無變動、完整輸出雜湊五次相同；76 formal／76 連接／264 Body、169 普通 records、22 區、blocking 39、unconfirmed 241、缺高程空；前測 77 tests OK。wall 中位 262.6 s，但第 1–3 次與並行單元測試重疊，只第 4／5 次 220.9／218.3 s 無已知負載；E2 須前後交錯重測，不直接引用此秒數）
- [x] 1.2 A2 在當時版本追蹤 lifecycle／prepare、普通設定及本體 finalization 階段，核對 169 筆設定往返、成功／落選處置與 W8／W9 撤權原因；逐個 signature／require_current caller 列實際讀取欄位、寫入者、失效條件、owner／階段及可重用證據。驗收：完整依賴清單涵蓋 unknown target／root-only／伙伴、可變 alias、外層 baseline 與 prepared integrity；觀察計時與正常樣本分開。未能證明完整性的檢查保留原路徑。（D2–D4）

## 2. B：固定兩組及連續高程交接

- [x] 2.1 B1 修改 `initial_design_settings.py` 新來源規劃：一般四類共用 0 mm 區、第二層 Waler 為 100 mm 區、Beam 獨立；不以 `initial_support_zoning` 分群。同步測四類混合、0°／4°／8°、ordering tie、不同端點、未連接但可靠來源、單組／Beam-only，以及來源碰撞／不可靠本體、空材料及命名。驗收：兩份初始區 delta 通過，Solver 規則未改；角撐案已實作的「可靠未採用 Waler catalogue 候選取得初次設定」（該案 `specs/dxf-review-initial-design-settings` ADDED Requirement、`tests/test_waler_candidate_initial_design.py`）必須保留，改寫規劃邏輯時不得移除候選來源。（D1；證據 2026-12-14 `ebf221c5`：`initialize_design_settings` 依高程分桶、移除 `support_groups`，0 mm 名稱「一般構件分區」、100 mm「第二層圍令分區」；`InitialTwoGroupPlanningTests`／`InitialTwoGroupWorkflowTests` 測四類混合、0°／4°／8°、兩組 pair、0.5 mm tie、未連接 Strut、重排／反向、單組／Beam-only、碰撞／人工／非本次來源、保留名稱，舊邏輯下 4 項失敗；Waler catalogue 候選分支未改，`test_waler_candidate_initial_design` 通過；`initial_support_zoning` helper 及其測試保留）
- [x] 2.2 B2 在 `review_workflow.py` prepared 新來源路徑，於第一次設定相依 pair projection 前建立普通設定；核對 `waler_pair_engineering.py` 清除暫時值時已有同值普通設定。同步測入口高程、發布後無 bootstrap，以及其他 staged／exclusion caller 不改 live。驗收：不再整批失去 169 筆高程，不以缺值 fallback 0。（D2；證據 2026-12-14 `92c52e19`：`_recognize_staged` 在 `project_waler_lifecycle` 前呼叫 `_seed_initial_design_settings`；測試證明首個 pair 投影入口新來源高程全由普通設定取得（舊行為 0≠5 失敗）、非本次來源仍缺值不補零、`recognize_staged` 不改 live；Y05 實際 169 筆往返以 E1／E2 產品 trace 核對）
- [x] 2.3 B3 同次確定新增 subject 的有界補齊，重用本次配置區／型式 IDs，不保存對應。同步測晚揭露可靠 CornerBrace／Beam、新增集合及之後獨立新增來源。驗收：不重複建區／型式，不按同名或同高程合併既有人工區。（D1／D2；證據 2026-12-14 `0fb05695`：`initialization_plan` 只存在 prepared 私有副本，發布前移除；測晚揭露 CornerBrace（純函式）與 Strut（workflow，停用重用則出現第二個 0 mm 區）、之後獨立新增來源另建區、錯高程／同名不併入）
- [x] 2.4 B4 調整 `_recognize_current` 舊初始化重複步驟，保留真實新增／工程變動時的 rebuild；更新執行期 `INITIAL_DESIGN_POLICY` 與 cache tests，移動舊 failure injection 至真實交接點。驗收：rollback 斷言保留、仍有 consumer 的 helper 保留，不因補回同批設定觸發額外 prepare，不以固定入口次數取代安全性。（D2；證據 2026-12-14 `611d3e89`：policy 升 v3、舊 v2 cache 為 miss；failure injection 去除已不在路徑上的 zoning 目標、新增首個 pair 投影注入點，rollback 斷言不變；有界補齊中已交接設定不再觸發 rebuild。註：小型 fixture 原本即無補回，該測試為防回歸，不是 Y05 補回的判別證據）

**Stop Gate A：初始化交接**

進入 C 前，B focused tests 須證明：可靠構件不依正式連接才能取得初始設定；普通設定在相依投影前齊備；真實缺值不補零；同次補齊不重建同組；private staging 不修改 live。失敗不能以 cheap gate 或刪測試繞過。

## 3. C：判側分工及 operation-local 證據減重

- [x] 3.1 C1（2026-12-14 範圍修訂：只驗證，不改判側程式）以測試確認初始化流程在第一次 pair 評估前已可靠判側（雙圍令 child 已有正式接觸面、無撤權），且未新增缺高程判側放寬、不產生零關係 proof、grant、正式 From／To、attachment、adoption、forbidden point 或 Project／Solver 效果；真正幾何矛盾仍診斷（沿用既有 contact face 測試）。缺高程判側及 refresh 拆分另案。（D3；判側 Requirement；證據 2026-12-14：`test_waler_pair_current_y05` 每個 pair lifecycle 入口四個雙圍令 child 皆已正式接觸面、無撤權／blocked，W8 無角撐正式連接；`test_missing_ordinary_value_is_never_filled_with_zero` 缺 Strut 高程時無 From／To 並有 `STRUT_NOT_CONNECTED`；判側／contact face 程式未改，既有 contact face 測試於全套件通過）
- [x] 3.2 C2 調整本體有效處置與正式 pair 評估交接，使正常 Y05 不因未完成處置先撤回 W8／W9 再恢復。同步用真實 workflow 測成功 winner／非阻擋 loser、有效未解、伙伴候選、root-only／unknown target 及晚期關係變動。驗收：不重複執行非冪等 finalizer、不預設候選成功，正常關係保持，直接／伙伴真正 blocker 仍阻擋。（D2／D3；證據 2026-12-14 `58319b98`：finalizer 移到首次 `project_waler_lifecycle` 前仍只一次，pair 準備後以 finalizer 讀取輸入相等守門、不等整筆拒絕；`test_dxf_body_disposition_handover`（順序、晚期變動 fail closed＋重試）、`test_waler_pair_current_y05`（每個 lifecycle 入口無撤權／無 blocked、四個雙圍令 child 正式且 contact review 保留 support normal）；原 order-pinned 晚期失敗測試改驗一次決定、失敗不發布、重試重新決定。Y05 trace：完整 prepare 2→0，Review／World debug exact，W8／W9 contact review 不再有撤權殘留（`tmp/y05_init_apply_20261214/trace-C2`）。全套件 312 模組：新失敗只有已修正的 module boundary import 與負載 flaky progress GUI（單獨 OK））
- **C3／C4 已移出本案（2026-12-14 使用者決定）**：原「在 pair operation 內建立 typed 內容證據」及「替換重複 full-World signature 檢查」改由後續 change 處理；設計輸入見 design D4 與 A2 依賴清單。理由：C2 後正常 Y05 初始化不再進入完整 prepare（3→0），只剩人工 pair 設定流程受益，風險較高。
- [x] 3.5 C5（範圍修訂：本案未改這些檢查，只確認保持）保留 `pair_settings_transaction` 完整 workflow／live owner baseline、發布前 freshness 與完整 prepared-result integrity。同步測不改 revision 的 live nested settings／evidence 修改、prepared layer／assessment／relationship 修改、abort／retry、來源／scope／authority 過期。驗收：拒絕過期採用、原 live／Project／確認／cache 不變，重試新 token、不沿用舊 grant；不能為速度縮成 pair-only baseline。（D4；證據 2026-12-14：本案 commits 未修改 `pair_settings_transaction.py`／`waler_pair_projection.py`／`waler_pair_permission_context.py`；`test_waler_pair_permissions`、`test_waler_pair_projection`、`test_waler_pair_workflow`、`test_waler_pair_persistence` 於 C2 後全套件通過）

**Stop Gate B：判側及證據安全**

進入 D 前，C focused tests 須證明判側不是零關係或正式權限；本體處置不製造假 blocker；有效未知／伙伴候選仍 fail closed；全部必要依賴、可變內容、1 ULP、prepared 結果及提交目前性受保護（本案未減少任何既有檢查）。不以通用 cache、縮減證據或復原無 settings 早退繼續。

## 4. D：來源、權限及當前還原語意

- [x] 4.1 D1 跑初始設定與 workflow 生命週期回歸，補人工高程／分區、刻意清空、Pause／Resume、既有 22 區、exclude／restore、changed-content recovery、Append／Replace、completed Open／Save。沿用角撐案的相同有效 inputs／cache hit-miss 及提交後有效 resolver 一致性對照，初始化／pair 改變後重跑受影響部分；changed-content 仍驗原重新匹配，completed 只驗不重辨識。驗收：既有資料及缺值優先，只有確定新來源套初值，無 schema migration／重分區或 stale identity。（D5／D6.1；證據 2026-12-14：新增 `test_saved_split_zones_under_old_policy_resume_without_regrouping`（舊 policy v2 cache miss 重建，保存的逐支撐分區原樣保留、不併入 0 mm 起始區）；人工高程／分區／名稱、刻意清空、Pause／Resume、exclude／restore、Append／Replace、changed-content 及 Completed 開存由既有 `test_dxf_initial_design_settings`、`test_dxf_initial_zoning`、`test_member_design_roundtrip`、`test_dxf_source_exclusion`、`test_dxf_review_workflow` 等覆蓋，C2 後全套件通過）
- [x] 4.2 D2 跑 pair permission／projection／relationship-errors，涵蓋 W7-only blocker、W8 可能涉入、同原組人工恢復、跨來源／改配第三支、exclusion／occupancy 及 stale authority。驗收：原組身分及已證明工程線保留，完成／共同計算仍阻擋；新 pair 不借舊權，info 藍色及其他顯示政策未改。（D3–D5；雙圍令全部情境；證據 2026-12-14：C2 後全套件 `test_waler_pair_relationship_errors` 11、`test_waler_pair_permissions` 13、`test_waler_pair_projection` 15、`test_waler_pair_workflow`、`test_waler_pair_persistence`、`test_waler_pair_view`、`test_dxf_source_exclusion` 81 皆通過；本案未改 pair 權限／顯示程式）
- [x] 4.3 D3 用 public Workflow fixture 補「排除 W3、修改仍存在角撐、再還原 W3」可連及不可連測試，可與角撐案 5.5 共用同版本 fixture／完整對照，不各造一套還原；本案改變初始化／pair 時序後仍須重跑。驗收：W3 自身來源／幾何合格即可還原，再依當前角撐重算；不要求歷史關係相同、不復活 host／attachment／grant、不套初始兩區。獨立既存失敗先分類，不擴成還原重設計。（D5／D6.1；證據 2026-12-14：新增 `tests/test_dxf_waler_restore_current_relations.py`（Y1A v2）：排除再還原 W3 回到原來源／幾何，26＋26 連接依當前關係重算、設定不變不套初始區；將一支 W3 角撐改到 −500 mm 後排除／還原 W3，該角撐保持 −500 mm、不復活 W3 連接，51 連接。Y1A 排除 W3 時全部角撐暫不存在，故「修改」在排除前進行）
- [x] 4.4 D4 在普通設定準備後、本體處置交接、pair 準備後及 publish 前注入 failure／abort／來源或 revision 過期。驗收：完整 live World／settings／confirmations／revision／Current Project／必要 owner-cache 保持原狀，重試不重複資料、不復用舊 proof；最近 source exclusion 及 pair workflow tests 通過。（D2–D5；證據 2026-12-14：`test_failure_at_each_private_stage_keeps_all_live_truth` 注入點為普通設定建立、本體處置 finalization、首個 pair lifecycle、設計材料投影，皆保持 live World／settings／revision 並可重試；`test_pair_preparation_changing_finalized_facts_fails_closed`、`test_stale_private_initialization_does_not_publish`、`test_fingerprint_changed_during_private_stage_does_not_publish` 涵蓋晚期變動與來源／revision 過期）

**Stop Gate C：工程及生命週期**

進入 E 前，D tests 須證明直接／伙伴 blocker、完整原組 proof、人工設定、來源隔離、當前還原及失敗回滾均保持。不以早期判側、正式引用為空、顏色或文字決定工程資格。

## 5. E：完整結果、效能及交付

- [x] 5.1 E1 對同版本 Y05、Y1A 及第二層 Waler focused case 比較完整 World／Review／Review-state／completion／confirmation，附逐路徑允許差異表及中間判側交接對照。驗收：只有初始設定及直接投影有明定差異，正常正式角撐／Body／關係／工程線／contact reviews 保持；未知候選及真正 blocker 無退化、無跨高程正式連接或額外 Project／Solver 效果。不得只驗數量或略過整塊資料。（D6；證據 2026-12-14：`tmp/y05_init_apply_20261214/report.md` E1 節；Y05／Y1A／第二層圍令案例 Review exact，World 只差 policy／guard／路徑，Review-state 只差初始分區，Y05 另有 W8／W9 撤權殘留消失；允許差異表見該節）
- [x] 5.2 E2 同機串行 fresh-process 各五次正常完整前後量測，涵蓋 DXF read 至 World／Review／completion；另跑 prepare／signature 歸因。交付全部樣本、中位、環境與版本、實際輸入變更、caller 次數及簽章總成本。驗收：完整輸出通過且有可重現整體改善；無改善或波動無法判定就列效能未完成，不以少一次 prepare／微量測／歷史秒數結案。（D6；證據 2026-12-14：五輪交錯 fresh-process，前 `1120b3c5` 中位 258.6 s、後 `cd695ed2` 中位 117.2 s（−54.7%），每輪皆較快、全 passed、manifest 無變動、雜湊穩定；完整 prepare 3→0。C3／C4 移出，無簽章減重可報）
- [x] 5.3 E3 功能、工程及效能證據齊備後，僅更新受影響的 `docs/ARCHITECTURE.md`／`WORKFLOW.md` 及 `docs/DOMAIN.md` 初始政策。驗收：描述兩組、連續交接、判側與正式關係分工及 operation-local 證據保護；不改 Solver 政策或宣稱未證實成效。（Architecture Alignment；證據 2026-12-14：`docs/ARCHITECTURE.md` v2 初始設定責任、`docs/WORKFLOW.md` v2 初始設定與續作、`docs/DOMAIN.md` 初始分區段落改為兩組政策與交接順序；operation-local 證據保護未實作故不描述）
- [x] 5.4 E4 跑相關初始設定／GUI projection、pending connections、pair、source exclusion／還原及 module boundary tests，依影響完成 final regression 與 OpenSpec implementation verification。驗收：全部 delta 有實作／測試證據、無未解 regression 或無關修改，工程及效能狀態分開回報；未經另行要求不 sync／archive。（D6；證據 2026-12-14：[verification.md](verification.md)；C2 後全套件 312 模組無未解新失敗，其後僅測試／文件變動，最終 focused 94 OK）

**Stop Gate D：完整正確性與效能**

E1 不通過不得宣稱加速可採用。E2 無明確整體改善不得宣稱本案已解決 Y05 效能問題；功能完成不代表效能完成。若剩餘問題需新工程政策或全域框架，停止並回報，不能臨時擴大 scope。
