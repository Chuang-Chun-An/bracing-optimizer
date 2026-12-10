# Tasks

## 實作前閱讀

- **P0 現在必讀**：[proposal 快速摘要、主要流程與不變事項](proposal.md)、[design D1／D3／D4／D6.1](design.md)。本輪只對齊兩案 planning；歷史 Apply 完成度以下列勾選及實際證據為準。
- **A 基線／前置修正**：本次 Beam 工作只需先讀 design A0c 及初始設定 delta「Beam 還原須保留逐步合併的來源設定證據」，先 A0c 再 A0d；其他基線讀 design「背景與已確認證據」、D6。歷史證據與目前版本分開，不以微量測預填通過。
- **B 初始設定**：design D1／D2、[初始設定 delta](specs/dxf-review-initial-design-settings/spec.md)、[support-adjacency delta](specs/support-adjacency/spec.md)。
- **C 判側及證據**：design D3／D4、[雙圍令 delta](specs/dxf-double-waler-settings/spec.md) 三個 Requirements；主規格原組 proof、直接／伙伴及未知候選邊界。
- **D 生命週期**：design D5／D6.1、初始設定保護情境、既有來源排除／還原與 pair permission tests；共用角撐案的入口／提交後一致性證據，不重建還原框架。
- **E 驗收**：design D6、proposal「驗收與停止條件」，對照全部 delta scenarios。
- **P2 需要時再讀／可先跳過**：配對 UI、角撐本體算法、Solver 搜尋及其他 change；不在本案整理其架構。

## 1. A：固定基線及依賴清單

- [ ] 1.0 A0 修復已核准的 Y1A 前置阻擋：`independent_source_models` 接受一般 canonical 流程目前可信的 unit／winner／Body 映射，不強制走模板 collection。同步測合法同來源雙角撐、同單位重複、偽造 Body、來源／scope／owner 過期及真正歧義；保留模板原檢查。驗收：原 Y1A 完整初始化測試及最近來源／activation tests 通過，52 支角撐／52 筆正式連接保留，不改 DXF／golden 或工程規則。（既有 G3；design 前置修正）
- [x] 1.0b A0b 接上已核准的恢復身分／普通設定交接：只消費當次 producer 的一對一 CornerBrace bindings，讓高程、待選／顯示及交接查回原 assignment，不改分區或正式幾何。測缺當次證據、多解、角色錯誤、人工清空／requires_review、序列化、非角撐不變與確認仍按完整工程狀態失效。驗收：同來源恢復設定保持，無新 schema／saved cache 或 authority；原 Y1A 完整確認斷言若因真實端板投影差異仍失敗，A0 不算通過，停止回報。（design A0b）
- [x] 1.0c A0c 修正 Beam 逐筆合併的來源／高程證據承接，範圍限 `recognition.py`／`elevation_context.py` 及必要既有來源綁定接線。先重現三／四來源中間 key 問題，再補有效 0／非零高程與拒絕反例：來源缺少／改變／綁定缺失或衝突、不同 owner／高程、不可用／排除、幾何不符、人工清空／requires_review；亦測取消、過期、失敗不污染 live。驗收：完整可靠組讀回原設定，部分候選不取得獨立設定；原 axis／path 與來源門檻、其他角色及交易保持，不新增 schema／永久 alias 或第二套算法，最近來源高程及 module boundary tests 通過。（design A0c；Beam 還原 Requirement）
- [ ] 1.0d A0d 在 A0c focused tests 通過後，以同版本同來源設定重跑 Y05 第三層 fresh／記憶體 Resume／磁碟 Resume，保存 manifests 及完整 World／Review／Review-state／settings／confirmation／completion 比較。驗收：兩組三／四來源 Beam 維持原完整身分與設定；逐項核對 W8／W9、contact reviews、角撐／Body／正式關係及 Project 交接效果，不只比數量、不取消 pair gate 或複製舊 grant。六筆診斷／兩列 Review 差異由角撐案 5.5 單一追蹤，本項引用相同版本證據與阻擋；其 F 正式接線後須有產品入口重驗，不以私有 staged 結果代替。仍有差異先回報，不自動擴修；這不是五次正常效能驗收，也不代表其他 Gate 已完成。（design A0c／D6／D6.1；Beam 還原 Requirement）
- [ ] 1.1 A1 在獨立 tmp 證據目錄保存當時 source／code hashes、環境、Y05 mapping、完整 World／Review／Review-state／completion／confirmation 及正常完整前測；先跑最近初始設定與 pair 測試並記錄既存失敗。驗收：有可重現 manifest、輸出及結果，不覆寫 DXF、golden 或 saved corpus。（D6）
- [x] 1.2 A2 在當時版本追蹤 lifecycle／prepare、普通設定及本體 finalization 階段，核對 169 筆設定往返、成功／落選處置與 W8／W9 撤權原因；逐個 signature／require_current caller 列實際讀取欄位、寫入者、失效條件、owner／階段及可重用證據。驗收：完整依賴清單涵蓋 unknown target／root-only／伙伴、可變 alias、外層 baseline 與 prepared integrity；觀察計時與正常樣本分開。未能證明完整性的檢查保留原路徑。（D2–D4）

2026-12-08 首次 Apply 紀錄：[依賴清單](../../../tmp/y05_init_apply_20261208/dependency-audit.md) 已完成；當時 production／tests hashes 與所引用完整階段追查一致。A1 已保存兩次正常完整 Y05 輸出及原始程式快照，但五次前測尚未完成，因此不勾選。初始化基線 76 項測試有一項既存 Y1A 失敗，重現為 26 筆角撐 `MULTIPLE_MODELS_FROM_ONE_SOURCE` critical；不是高程／分區或人工確認缺值。首次依 Apply 規則暫停於 A，當時未進 B 或修改正式程式。完整紀錄見 [本次狀態](../../../tmp/y05_init_apply_20261208/report.md)。

2026-12-08 核准 A0 後續：已接上一般 canonical 可信單位映射，保留原模板／prototype collection 分支，並更新執行期 cache policy。最近來源／activation／confirmation 共 59 tests 通過；原完整初始化測試已通過先前 line 87 的可匯入斷言，但在此前未到達的 line 97 磁碟 Resume 確認斷言失敗。唯讀追查確認 protected → legacy 重建改變 Body identity；52 支角撐／52 筆連接仍存在，52 筆角撐確認失效，代表案例原 0 mm 也未對回。此為保存／重建身分與工程投影問題，不能直接轉貼舊確認或放寬 protected authority；A0 仍未完成，B–E 未開始。依 Apply skill 暫停，待使用者確認是否納入這項額外前置修復；沒有默認擴大 scope 或接受例外。見 [恢復診斷](../../../tmp/y05_init_apply_20261208/y1a-resume-differences.json)。修正後若恢復效能前測，需重建同版本完整基線，不混入修改前兩次樣本。

2026-12-09 Planning 修訂：使用者已確認將 Beam 逐步合併的來源設定承接納入本案，以 A0c／A0d 獨立前置任務追蹤；本次只修改規劃，兩項均未實作／驗收。先前 2／21 為歷史狀態，目前為 2／23。Y1A 與角撐生命週期的後續證據見相關 change，不在此批次重判其完成度；本修訂不啟動 B–E、不解除角撐 change 的 Gate，亦不宣稱 Y05 效能完成。

2026-12-09 Beam Apply：A0c 完成，總進度 3／23，A0d 尚待完整 Y05 比較。正式修改只在 `elevation_context.py`／`recognition.py`，使用同 pass 的私有中間綁定，不保存該 key、不更動工程門檻。最終新增專項 15 tests；與來源高程組合 33 pass／0 skip，與 module boundaries 組合 28 pass／0 skip（組合有重疊，不相加）。實際七來源 probe 已合回原兩支 Beam 及保存 0 mm。廣域 197 tests 有三項 Y05 Waler ID 既存差異，停用新增 proof 的對照同樣失敗；另有 fixture／GUI skip，額外 GUI 重跑停滯後停止，均未冒充通過。明細與限制見 [Beam Apply 紀錄](../../../tmp/beam_elevation_reassembly_20261209/report.md)。不改斷言、來源素材或其他辨識流程，不以此解除其餘 Gate 或宣稱效能完成。

2026-12-09 A0d 停止點：已收齊 Y05 第三層 fresh／記憶體 Resume／磁碟 Resume，manifest 無 concurrent changes。三階段 62 Beam、76 CornerBrace／connections、264 Body，均無缺高程；正式構件、關係、catalogue、來源綁定、association、contact reviews、設定、高程及兩組 pair engineering 全部 exact，W8／W9 維持 formal／paired_face。cached 與 disk 的整份 snapshot 全部 exact，但相對 fresh 仍少 `D8E／DA9`、`106A／1085` 各三筆 Waler error 及兩筆來源 Review 列，blocking 39→33，正式 handoff 拒絕代碼也不同。原 D7 快照已存在相同六筆訊息消失；未將它們視為允許差異或追加 Waler／診斷修正。A0d 保持未勾選、總進度仍 3／23，整體還原 gate 未通過。完整差異及上下文分類見 [classification](../../../tmp/beam_elevation_reassembly_20261209/staged-matrix/classification.json)。沿用原 staged 角撐測試入口，未切產品 dispatch、不代表其他 Gate 通過，亦未做正常五次效能驗收；在此停止等待後續範圍決定。

2026-12-10 Planning 對齊：只更新兩案 design／tasks，既有勾選保持 3／23；A0b／A0c 不重做。角撐案負責共同核心、身分／人工意圖及受影響生命週期一致性，完成 D／E／F 後交回同版本證據供本案核對 A0／A0b／A0d，再建立 A1 五次正常基線並進 B–E。六筆診斷差異不是已完成的可靠 Waler 候選續接；具體診斷／操作來源契約仍待確認，不追加修法、保存失敗分組、補零或豁免 A0d。共用證據不共用完成度，程式／有效輸入改變須重驗；不另新增通用還原 tasks。（design D6.1；角撐案 5.5／6.6）

## 2. B：固定兩組及連續高程交接

2026-12-08 A0b 驗證後：新增單一 `review_design_key` 查詢，沿用當次已證明的 bindings；原分區／型式／assignment 不改，Y1A 52 支角撐的高程、待選及交接恢復。85 focused、14 GUI、44 確認／Stage E tests 通過；另一次恢復／activation／confirmation 組合 76 tests 通過。原 Y1A 完整測試仍在 line 97 確認斷言失敗：已核對的代表案例，首次 canonical 端板有限支持只有一端，protected legacy 有兩端，不能視為純識別碼／排序差異。A0b 完成、A0 未完成，總進度 2／21；依 Apply 規則停於 A，B–E 未開始。下一步需先釐清端板工程投影差異，不直接複製舊確認、改 protected authority、刪端板簽章欄位或降低原測試斷言。完整證據見 [本次紀錄 A0b](../../../tmp/y05_init_apply_20261208/report.md)。

- [ ] 2.1 B1 修改 `initial_design_settings.py` 新來源規劃：一般四類共用 0 mm 區、第二層 Waler 為 100 mm 區、Beam 獨立；不以 `initial_support_zoning` 分群。同步測四類混合、0°／4°／8°、ordering tie、不同端點、未連接但可靠來源、單組／Beam-only，以及來源碰撞／不可靠本體、空材料及命名。驗收：兩份初始區 delta 通過，Solver 規則未改；角撐案已實作的「可靠未採用 Waler catalogue 候選取得初次設定」（該案 `specs/dxf-review-initial-design-settings` ADDED Requirement、`tests/test_waler_candidate_initial_design.py`）必須保留，改寫規劃邏輯時不得移除候選來源。（D1）
- [ ] 2.2 B2 在 `review_workflow.py` prepared 新來源路徑，於第一次設定相依 pair projection 前建立普通設定；核對 `waler_pair_engineering.py` 清除暫時值時已有同值普通設定。同步測入口高程、發布後無 bootstrap，以及其他 staged／exclusion caller 不改 live。驗收：不再整批失去 169 筆高程，不以缺值 fallback 0。（D2）
- [ ] 2.3 B3 同次確定新增 subject 的有界補齊，重用本次配置區／型式 IDs，不保存對應。同步測晚揭露可靠 CornerBrace／Beam、新增集合及之後獨立新增來源。驗收：不重複建區／型式，不按同名或同高程合併既有人工區。（D1／D2）
- [ ] 2.4 B4 調整 `_recognize_current` 舊初始化重複步驟，保留真實新增／工程變動時的 rebuild；更新執行期 `INITIAL_DESIGN_POLICY` 與 cache tests，移動舊 failure injection 至真實交接點。驗收：rollback 斷言保留、仍有 consumer 的 helper 保留，不因補回同批設定觸發額外 prepare，不以固定入口次數取代安全性。（D2）

**Stop Gate A：初始化交接**

進入 C 前，B focused tests 須證明：可靠構件不依正式連接才能取得初始設定；普通設定在相依投影前齊備；真實缺值不補零；同次補齊不重建同組；private staging 不修改 live。失敗不能以 cheap gate 或刪測試繞過。

## 3. C：判側分工及 operation-local 證據減重

- [ ] 3.1 C1 在既有 recognition／contact refresh 邊界區分 side evidence 與正式採用，重用 lower pure geometry helpers，避免把會改端點／From／To 的整段 refresh 提前。同步測無分區／角撐未完成仍可可靠判側，真正幾何矛盾仍診斷。驗收：側別不產生零關係 proof、grant、正式 From／To、attachment、adoption、forbidden point 或 Project／Solver 效果。（D3；判側 Requirement）
- [ ] 3.2 C2 調整本體有效處置與正式 pair 評估交接，使正常 Y05 不因未完成處置先撤回 W8／W9 再恢復。同步用真實 workflow 測成功 winner／非阻擋 loser、有效未解、伙伴候選、root-only／unknown target 及晚期關係變動。驗收：不重複執行非冪等 finalizer、不預設候選成功，正常關係保持，直接／伙伴真正 blocker 仍阻擋。（D2／D3）
- [ ] 3.3 C3 依 A2 在現有 pair operation／scope 建立最小 typed 必要依賴及真正隔離固定的內容證據，僅供本次 operation；不建立通用 cache／owner。同步測兩 child、assembly／usage、原 own axes／faces、terminal／side、policy／tolerance／設定／高程變動、nested mutation 及 binary64 的 1 ULP。驗收：證據完整、修改即失效，不以 frozen／shallow copy／ID／token 代替內容。（D4；證據重用 Requirement）
- [ ] 3.4 C4 只替換已證明重複的內部 full-World signature／scope 檢查，讓固定證據在同 operation 交接重用；依賴真的改變即重建。同步測多階段 private 變更、原公開 mutable-World caller stale 拒絕與未知範圍擴張。驗收：相同完整輸入不反覆展開全案，真實變動仍攔截；交付前後 caller 次數及成本，不跨 operation cache。（D4）
- [ ] 3.5 C5 保留 `pair_settings_transaction` 完整 workflow／live owner baseline、發布前 freshness 與完整 prepared-result integrity。同步測不改 revision 的 live nested settings／evidence 修改、prepared layer／assessment／relationship 修改、abort／retry、來源／scope／authority 過期。驗收：拒絕過期採用、原 live／Project／確認／cache 不變，重試新 token、不沿用舊 grant；不能為速度縮成 pair-only baseline。（D4）

**Stop Gate B：判側及證據安全**

進入 D 前，C focused tests 須證明判側不是零關係或正式權限；本體處置不製造假 blocker；有效未知／伙伴候選仍 fail closed；全部必要依賴、可變內容、1 ULP、prepared 結果及提交目前性受保護。不能證明的重用保留原安全路徑並回報，不以通用 cache、縮減證據或復原無 settings 早退繼續。

## 4. D：來源、權限及當前還原語意

- [ ] 4.1 D1 跑初始設定與 workflow 生命週期回歸，補人工高程／分區、刻意清空、Pause／Resume、既有 22 區、exclude／restore、changed-content recovery、Append／Replace、completed Open／Save。沿用角撐案的相同有效 inputs／cache hit-miss 及提交後有效 resolver 一致性對照，初始化／pair 改變後重跑受影響部分；changed-content 仍驗原重新匹配，completed 只驗不重辨識。驗收：既有資料及缺值優先，只有確定新來源套初值，無 schema migration／重分區或 stale identity。（D5／D6.1）
- [ ] 4.2 D2 跑 pair permission／projection／relationship-errors，涵蓋 W7-only blocker、W8 可能涉入、同原組人工恢復、跨來源／改配第三支、exclusion／occupancy 及 stale authority。驗收：原組身分及已證明工程線保留，完成／共同計算仍阻擋；新 pair 不借舊權，info 藍色及其他顯示政策未改。（D3–D5；雙圍令全部情境）
- [ ] 4.3 D3 用 public Workflow fixture 補「排除 W3、修改仍存在角撐、再還原 W3」可連及不可連測試，可與角撐案 5.5 共用同版本 fixture／完整對照，不各造一套還原；本案改變初始化／pair 時序後仍須重跑。驗收：W3 自身來源／幾何合格即可還原，再依當前角撐重算；不要求歷史關係相同、不復活 host／attachment／grant、不套初始兩區。獨立既存失敗先分類，不擴成還原重設計。（D5／D6.1）
- [ ] 4.4 D4 在普通設定準備後、本體處置交接、pair 準備後及 publish 前注入 failure／abort／來源或 revision 過期。驗收：完整 live World／settings／confirmations／revision／Current Project／必要 owner-cache 保持原狀，重試不重複資料、不復用舊 proof；最近 source exclusion 及 pair workflow tests 通過。（D2–D5）

**Stop Gate C：工程及生命週期**

進入 E 前，D tests 須證明直接／伙伴 blocker、完整原組 proof、人工設定、來源隔離、當前還原及失敗回滾均保持。不以早期判側、正式引用為空、顏色或文字決定工程資格。

## 5. E：完整結果、效能及交付

- [ ] 5.1 E1 對同版本 Y05、Y1A 及第二層 Waler focused case 比較完整 World／Review／Review-state／completion／confirmation，附逐路徑允許差異表及中間判側交接對照。驗收：只有初始設定及直接投影有明定差異，正常正式角撐／Body／關係／工程線／contact reviews 保持；未知候選及真正 blocker 無退化、無跨高程正式連接或額外 Project／Solver 效果。不得只驗數量或略過整塊資料。（D6）
- [ ] 5.2 E2 同機串行 fresh-process 各五次正常完整前後量測，涵蓋 DXF read 至 World／Review／completion；另跑 prepare／signature 歸因。交付全部樣本、中位、環境與版本、實際輸入變更、caller 次數及簽章總成本。驗收：完整輸出通過且有可重現整體改善；無改善或波動無法判定就列效能未完成，不以少一次 prepare／微量測／歷史秒數結案。（D6）
- [ ] 5.3 E3 功能、工程及效能證據齊備後，僅更新受影響的 `docs/ARCHITECTURE.md`／`WORKFLOW.md` 及 `docs/DOMAIN.md` 初始政策。驗收：描述兩組、連續交接、判側與正式關係分工及 operation-local 證據保護；不改 Solver 政策或宣稱未證實成效。（Architecture Alignment）
- [ ] 5.4 E4 跑相關初始設定／GUI projection、pending connections、pair、source exclusion／還原及 module boundary tests，依影響完成 final regression 與 OpenSpec implementation verification。驗收：全部 delta 有實作／測試證據、無未解 regression 或無關修改，工程及效能狀態分開回報；未經另行要求不 sync／archive。（D6）

**Stop Gate D：完整正確性與效能**

E1 不通過不得宣稱加速可採用。E2 無明確整體改善不得宣稱本案已解決 Y05 效能問題；功能完成不代表效能完成。若剩餘問題需新工程政策或全域框架，停止並回報，不能臨時擴大 scope。
