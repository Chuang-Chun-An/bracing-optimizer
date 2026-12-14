# Apply Log：stabilize-dxf-initialization-before-waler-validation

本檔收錄原本寫在 `tasks.md` 的 Apply checkpoint 紀錄，原文未改，只搬移位置；
各區段內保持原文件中的先後順序（原檔多為新紀錄在上）。目前狀態以 `tasks.md` 為準。

## 原位置：1. A：固定基線及依賴清單

2026-12-08 首次 Apply 紀錄：[依賴清單](../../../tmp/y05_init_apply_20261208/dependency-audit.md) 已完成；當時 production／tests hashes 與所引用完整階段追查一致。A1 已保存兩次正常完整 Y05 輸出及原始程式快照，但五次前測尚未完成，因此不勾選。初始化基線 76 項測試有一項既存 Y1A 失敗，重現為 26 筆角撐 `MULTIPLE_MODELS_FROM_ONE_SOURCE` critical；不是高程／分區或人工確認缺值。首次依 Apply 規則暫停於 A，當時未進 B 或修改正式程式。完整紀錄見 [本次狀態](../../../tmp/y05_init_apply_20261208/report.md)。

2026-12-08 核准 A0 後續：已接上一般 canonical 可信單位映射，保留原模板／prototype collection 分支，並更新執行期 cache policy。最近來源／activation／confirmation 共 59 tests 通過；原完整初始化測試已通過先前 line 87 的可匯入斷言，但在此前未到達的 line 97 磁碟 Resume 確認斷言失敗。唯讀追查確認 protected → legacy 重建改變 Body identity；52 支角撐／52 筆連接仍存在，52 筆角撐確認失效，代表案例原 0 mm 也未對回。此為保存／重建身分與工程投影問題，不能直接轉貼舊確認或放寬 protected authority；A0 仍未完成，B–E 未開始。依 Apply skill 暫停，待使用者確認是否納入這項額外前置修復；沒有默認擴大 scope 或接受例外。見 [恢復診斷](../../../tmp/y05_init_apply_20261208/y1a-resume-differences.json)。修正後若恢復效能前測，需重建同版本完整基線，不混入修改前兩次樣本。

2026-12-09 Planning 修訂：使用者已確認將 Beam 逐步合併的來源設定承接納入本案，以 A0c／A0d 獨立前置任務追蹤；本次只修改規劃，兩項均未實作／驗收。先前 2／21 為歷史狀態，目前為 2／23。Y1A 與角撐生命週期的後續證據見相關 change，不在此批次重判其完成度；本修訂不啟動 B–E、不解除角撐 change 的 Gate，亦不宣稱 Y05 效能完成。

2026-12-09 Beam Apply：A0c 完成，總進度 3／23，A0d 尚待完整 Y05 比較。正式修改只在 `elevation_context.py`／`recognition.py`，使用同 pass 的私有中間綁定，不保存該 key、不更動工程門檻。最終新增專項 15 tests；與來源高程組合 33 pass／0 skip，與 module boundaries 組合 28 pass／0 skip（組合有重疊，不相加）。實際七來源 probe 已合回原兩支 Beam 及保存 0 mm。廣域 197 tests 有三項 Y05 Waler ID 既存差異，停用新增 proof 的對照同樣失敗；另有 fixture／GUI skip，額外 GUI 重跑停滯後停止，均未冒充通過。明細與限制見 [Beam Apply 紀錄](../../../tmp/beam_elevation_reassembly_20261209/report.md)。不改斷言、來源素材或其他辨識流程，不以此解除其餘 Gate 或宣稱效能完成。

2026-12-09 A0d 停止點：已收齊 Y05 第三層 fresh／記憶體 Resume／磁碟 Resume，manifest 無 concurrent changes。三階段 62 Beam、76 CornerBrace／connections、264 Body，均無缺高程；正式構件、關係、catalogue、來源綁定、association、contact reviews、設定、高程及兩組 pair engineering 全部 exact，W8／W9 維持 formal／paired_face。cached 與 disk 的整份 snapshot 全部 exact，但相對 fresh 仍少 `D8E／DA9`、`106A／1085` 各三筆 Waler error 及兩筆來源 Review 列，blocking 39→33，正式 handoff 拒絕代碼也不同。原 D7 快照已存在相同六筆訊息消失；未將它們視為允許差異或追加 Waler／診斷修正。A0d 保持未勾選、總進度仍 3／23，整體還原 gate 未通過。完整差異及上下文分類見 [classification](../../../tmp/beam_elevation_reassembly_20261209/staged-matrix/classification.json)。沿用原 staged 角撐測試入口，未切產品 dispatch、不代表其他 Gate 通過，亦未做正常五次效能驗收；在此停止等待後續範圍決定。

2026-12-10 Planning 對齊：只更新兩案 design／tasks，既有勾選保持 3／23；A0b／A0c 不重做。角撐案負責共同核心、身分／人工意圖及受影響生命週期一致性，完成 D／E／F 後交回同版本證據供本案核對 A0／A0b／A0d，再建立 A1 五次正常基線並進 B–E。六筆診斷差異不是已完成的可靠 Waler 候選續接；具體診斷／操作來源契約仍待確認，不追加修法、保存失敗分組、補零或豁免 A0d。共用證據不共用完成度，程式／有效輸入改變須重驗；不另新增通用還原 tasks。（design D6.1；角撐案 5.5／6.6）

## 原位置：2. B：固定兩組及連續高程交接

2026-12-08 A0b 驗證後：新增單一 `review_design_key` 查詢，沿用當次已證明的 bindings；原分區／型式／assignment 不改，Y1A 52 支角撐的高程、待選及交接恢復。85 focused、14 GUI、44 確認／Stage E tests 通過；另一次恢復／activation／confirmation 組合 76 tests 通過。原 Y1A 完整測試仍在 line 97 確認斷言失敗：已核對的代表案例，首次 canonical 端板有限支持只有一端，protected legacy 有兩端，不能視為純識別碼／排序差異。A0b 完成、A0 未完成，總進度 2／21；依 Apply 規則停於 A，B–E 未開始。下一步需先釐清端板工程投影差異，不直接複製舊確認、改 protected authority、刪端板簽章欄位或降低原測試斷言。完整證據見 [本次紀錄 A0b](../../../tmp/y05_init_apply_20261208/report.md)。

## 2026-12-14 恢復：A0、A0d 於產品入口核對

角撐案 Stop Gate C 通過並交回同版本證據（`unify-corner-brace-recognition-across-review-lifecycle/handover-y05.md`）。A0 唯一剩餘阻擋（protected→legacy 重建改 Body identity）已由角撐案 6.1 移除：原 Y1A 完整初始化測試產品入口通過，fresh／磁碟 Resume 皆 52／52 可匯入。A0d 以原 `acceptance.py` 產品入口重跑 Y05 第三層三階段（`tmp/beam_elevation_reassembly_20261209/product-20261214/`），正式內容全 exact，唯一差異為使用者已接受的六則 Waler error／兩列 Review，計數與 staged 相同。進度 5/23；下一項 A1。

## 2026-12-14 A1 與 B1–B4

A1：`1120b3c5` 上五次串行 fresh-process Y05 全 passed、manifest 無變動、完整輸出雜湊五次相同，前測 77 tests OK。第 1–3 次與並行單元測試重疊，計時不作 E2 基準（`tmp/y05_init_apply_20261214/report.md`）。B1（`ebf221c5`）依用途兩組起始區；B3（`0fb05695`）同次晚揭露重用本次區／型式；B2（`92c52e19`）普通設定在首個 pair 投影前交接；B4（`611d3e89`）policy v3、failure injection 移至實際交接點。受影響 48 模組 568 tests：僅既存 entry GUI 失敗及負載 flaky 的 progress GUI（單獨 OK）。Y05 trace：lifecycle／prepare 3→2，完整比較只差預期設定欄位。Stop Gate A 通過；進度 10/23，下一項 C1。

## 2026-12-14 C2 與範圍修訂

C2（`58319b98`）：本體處置唯一一次 finalization 提前到首次 pair lifecycle 前，pair 準備後以 finalizer 讀取輸入守門。Y05 完整 prepare 2→0（B 前為 3），Review／World debug exact，W8／W9 contact review 不再留撤權殘留。全套件 312 模組無未解新失敗。使用者決定：缺高程時判側不放寬、不拆 refresh（C1 改為只驗證），C3／C4 證據重用減重移至後續 change；proposal／design D3 D4／double-waler delta／tasks 已同步修訂。進度 11/21。

## 2026-12-14 C1／C5、D、E

C1 以測試確認初始化判側（Y05 每個 pair 入口雙圍令 child 皆正式、無撤權）及缺高程不建立關係；C5 確認 pair transaction 程式未改且測試通過。D1–D4 新增舊 policy 分區保留、W3 排除／還原依當前關係、處置交接失敗注入測試。E1 三案例完整比較只有定義差異；E2 五輪交錯中位 258.6→117.2 s；E3 更新三份長期文件；E4 見 verification.md。21/21，Stop Gate D 通過，未 sync／archive。spec 判側句改為「沿用既有規則、不新增缺高程放寬」（原「任一缺高程不判側」與實測現況不符）。
