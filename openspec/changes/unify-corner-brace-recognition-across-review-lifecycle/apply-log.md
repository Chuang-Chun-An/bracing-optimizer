# Apply Log：unify-corner-brace-recognition-across-review-lifecycle

本檔收錄原本寫在 `tasks.md` 的 Apply checkpoint 紀錄，原文未改，只搬移位置；
各區段內保持原文件中的先後順序（原檔多為新紀錄在上）。目前狀態以 `tasks.md` 為準。

## 原位置：Stop Gate A：來源覆蓋與工程正確性

**2026-12-10 composite來源驗收完成：13/30。** 3.2的六組實際索引、跨constituent Body／cut、原leaf／owner、saved shared owner及不同owner反例已通過；最小trace consumer修正及原RED／58 focused／105相關回歸詳見[本輪紀錄](../../../tmp/unify_corner_brace_review_lifecycle_20261210/actual-assembly-checkpoint.md)。原18個scope errors是INSERT／usage來源缺項，並非此次loose-LINE assembly；前一checkpoint的「供3.2處理」不代表已修復，錯誤仍保留供整體來源gate追蹤。下一項3.3；formal dispatch、工程數值及所有其他未勾選tasks不變，Gate A／B／C未放行。下方為歷史checkpoint。

**3.3接續定位（尚未完成）：** 相同當前Y1A／fresh有效輸入，standalone與Workflow staged完整結果皆52角撐／52連接，只有Review專用guard與156筆disposition的status／blocking不同；已定位direct尚未接到現有`finalize_result_body_dispositions`最終結果查核，其他欄位含完整source audit相同。證據`tmp/unify_corner_brace_review_lifecycle_20261210/stage-c16-direct-workflow-probe/`；未改正式入口、未刪blocking或複製確認，3.3維持未勾選，須沿既有helper完成handoff及CLI／失敗反例後再驗收。

**2026-12-10 空bundle最小防護與3.1來源對帳完成：12/30。** 已依使用者確認，只在`independent_source_models`前置條件補`route.bundle is None`即回false；不捏造proof、不授權多構件、不改原caller規則、數值或正式入口。新增兩個負例（實際protected deferred及雙None同一性陷阱），RED的2個例外保留，修正後focused 6 pass、擴大95 pass／0 skips；原Y1A disk Resume完整設定／52支／52連接斷言通過，非僅消除例外。C14實際Y05重跑的World／result／Review／state／debug／completion與C12全部exact，capture無併行改動。`y05-source-accounting-closure.json`完整串接既有Body／finite Terminal／Ownership／候選用途／catalogue／來源audit／設定／診斷證據，原65支及CB1全24原線、全部非正式來源均對帳，故3.1.3及3.1總項勾選。此不是整案或Gate A／B完成；下一項依原順序為3.2 composite來源遷移，18個scope錯誤仍保留，其他生命週期／確認／診斷與正式退役工作不豁免。詳見 [本輪完成紀錄](../../../tmp/unify_corner_brace_review_lifecycle_20261210/null-bundle-fix-checkpoint.md)；下方為歷史停止點。

**2026-12-10 來源清冊交接已釐清；擴大回歸遇到空 bundle 例外，仍為 10/30。** 全74筆清冊的舊軸線精確來自Body midline、新軸線精確來自合法關係的ordered finite intersections；原完整Body／來源集合及順序保留，不把588.65mm端點差當浮點誤差。既有builder可逐欄重現74支完整正式構件，從當前Waler／Strut及原provisional Body重算74筆完整admission／contact exact；74份source audit由原producer重建，完整raw／leaf／unit索引及selected fragments均對帳。此差異無須production修正或新增流程，首次觀察腳本輸入錯誤報告保留，改用完整bindings及正確producer stage後另報通過。擴大focused為76 tests：75 pass／0 failures／1 error／0 skips，唯一Y1A disk Resume在`independent_source_models`讀空bundle發生AttributeError；protected deferred route的bundle及input_bundle同為None，舊identity guard誤通過。依Apply skill停在真實例外，未改production／tests、未豁免或勾選3.1.3；最小下一步是缺bundle時保守回false、保留原caller規則及完整恢復assertions，再重跑。詳見 [本輪紀錄](../../../tmp/unify_corner_brace_review_lifecycle_20261210/catalogue-handoff-checkpoint.md)。正式入口與各gates未切換；下方為先前歷史證據。

**2026-12-10 設定／Review／debug 對帳及原因文字修正：仍為 10/30。** 原184筆高程及126筆分區指派全部保留原值／status／reason／區；新增11筆為9支新正式角撐及已核准2組未採用Waler候選。5,498筆非Ownership debug原來源順序不變，164筆狀態變化全屬新增9支；非角撐messages／debug完整序列exact。修正root未解訊息把零Body、無合法admission與真正多解一律寫成multiple的文字錯誤，沿用原code／severity／owner與blocking，更新私有diagnostic cache policy，無新schema。最終57 focused tests全通過、0 skips；實際C12重跑仍74角撐／74連接，與C11相比World只有5筆訊息文字與私有guard，Review／completion exact，capture無併行來源修改。詳見 [本輪紀錄](../../../tmp/unify_corner_brace_review_lifecycle_20261210/settings-review-reason-checkpoint.md) 及逐筆JSON。3.1.3仍待source catalogue的辨識軸線→正式工程線交接及派生contact／disposition完整對帳：初查兩版均74筆來源，但舊catalogue是Body軸線、新catalogue同正式工程線，最大端點差約588.65mm，未當浮點誤差／display-only放行，也尚未判定是bug。正式入口及各gates保持；下方為先前歷史證據。

**2026-12-10 候選點用途局部修正完成，整體仍 10/30。** 使用者同意後，只在既有 CandidatePointBuilder 加入同來源 proper raw subintervals 的 exact-union 用途投影，保持原中間點起／終點用途；不改計算 supports／線選項、不新增點或泛設雙端，selected rail／人工／外來來源與正 gap 反例保持。另加原派生 cache policy 版本標記，無新 schema。最終 48 focused tests 全通過、0 skips；實際 Y05 第一層 source-only staged 重跑維持74角撐／74連接，與修正前 C9 World 只有候選點 `valid_for` 及私有 guard 改變，Review exact。原65支的44點用途全部恢復且其他點用途不變；另4個新增正式角撐的變化由舊 catalogue 的原線選項、raw source 與關閉新投影的原 builder 獨立證明原可雙端，未用 handles 特判。前次只預期44點的失敗驗收保留，補獨立來源控制後另報通過，不豁免其他 World 差異。詳見 [修正／驗收紀錄](../../../tmp/unify_corner_brace_review_lifecycle_20261210/endpoint-uses-fix-checkpoint.md)。此局部差異已收，但3.1.3其餘完整 state／debug／ordering 對帳、3.5其他consumer及各gates未完成，正式入口不切換、既有public分流失敗不豁免；下方為修正前歷史證據。

**2026-12-10 Y05 工程選項完整對帳：仍為 10/30，3.1.3 停止。** 原 65 支 selected finite supports 相同；30 個既有完整 Ownership 摘要按真實 Body 支持解參照後整份相同，48 個省略如實記錄，105F 為新明確調查。非角撐 catalogue／messages 原序列 exact，7 支 Strut 的 9 個角撐長度欄由既有 helper 重算相符。44 支的兩段邊界選項變一段，其 exact finite union 相同；但各有一個候選點 `valid_for` 從雙端縮成單端（19 start-only／25 end-only），controller 確實會拒絕另一端點選，不能當 display-only 或以點數相同放行。32 個省略／12 個完整路徑都有，不能關閉模板解決。詳見 [Y05 對帳紀錄](../../../tmp/unify_corner_brace_review_lifecycle_20261210/y05-world-accounting-checkpoint.md) 及逐支 JSON。依 skill 停在此真實 consumer 差異，未改 production／tests；後續先以 focused regression 定位並局部修正既有候選用途投影，不改幾何 union／數值，不把所有點改成雙端、不按 handles 特判。其他完整 Review／state 對帳仍未收，gates 與正式入口保持。

**2026-12-10 候選／Ownership 對帳續作：仍為 10/30。** 經使用者確認，只修 test-only comparison 與負例定位，完整保留 5 個 Body 及其 admission，另核對實際 Ownership 參與者。最新 33 tests 為 32 pass／1 failure／0 errors／0 skips；新 staged fresh→Resume regression 完整投影相同，且六個舊算法接點呼叫即失敗。原 public regression 未改弱，仍揭露正式 dispatch 初辨 canonical、Resume legacy 的候選 fragments／端部差異，不能以 staged 通過豁免或提前切換正式入口。依 skill 暫停，3.1.3／gates 不勾選；後續沿原 Gate A／B→6.1 次序處理，不新增還原流程。完整證據見 [續作紀錄](../../../tmp/unify_corner_brace_review_lifecycle_20261210/apply-continue-checkpoint.md)；下列為修正前歷史 checkpoint。

**2026-12-10 3.1.3 續作 checkpoint：仍為 10/30，因 focused tests 失敗暫停。** 當前 Y05 第一層 staged operation 重跑保留原 65 支、現 74 支及 CB1 全 24 raw；74 支 finite Terminal／admission 由既有 helper 精確重算，原 65 支 selected finite supports 相同。31 root 完整 Ownership 重算相同，48 root 依既有模板省略流程未執行重型 Ownership，如實記錄而非當全量通過。完整 World／Review 對帳仍未收。Focused 18 tests 為 14 pass／1 failure／3 errors：fixture 保留 5 個 Body（1 admitted／4 rejected），但 test-only comparison 仍將全部 Body 對入只有 1 個參與者的 Ownership namespace，另三個負例仍假定只有 1 個 Body。未刪候選、放寬有限幾何斷言或修改 tests；依 skill 暫停，續作先分開完整候選／admission 與實際 Ownership 的測試對帳。詳見 [本輪 checkpoint](../../../tmp/unify_corner_brace_review_lifecycle_20261210/apply-checkpoint.md)。3.1.3 與 gates 不勾選，正式入口不切換；單次觀察計時不作效能驗收。

**2026-12-09 Apply checkpoint：未通過，暫停正式切換。** 3.1.1／3.1.2 已完成 mixed-style 接線與 focused 重驗；最新 260 tests 通過。私有實際 operation 的四份素材已產生完整快照；Y05 第一層原 65 支均保留，現 74 支，新增 9 支沿既有單側 visible-length 規則，CB1 全 24 原線均參與。Y29 aggregate authority-key abort 已修。3.1.3 的完整 Terminal／Ownership 差異及 C 其餘來源／旁路仍未全部驗收，不能以支數或 focused pass 宣稱 Gate A 通過。歷史 mixed-style 零支失敗證據保留，正式 `candidates` dispatch 未切換，無 sync／archive。

## 原位置：Stop Gate B：保護與生命週期

**2026-12-10 規劃對齊：仍為 10/30，Gate B 未通過。** 下列 D6／D7 保留為 Beam A0c 修正前的歷史 checkpoint；較新三相證據見 [Beam A0d 報告](../../../tmp/beam_elevation_reassembly_20261209/report.md)，正式集合、設定與關係已一致，但六筆錯誤及兩列 Review 差異仍未收，由 5.5 追蹤。這四條失敗 LINE 不是 4.4 的可靠 catalogue 候選，不能補零或保存失敗分組；是否分離彙整診斷與操作來源仍待產品契約確認及必要 Proposal／Specs 修訂，不在本次四文件對齊中決定。現有 staged 證據不等於產品正式接線已完成，既有勾選與所有 gates 保持。

**D7 最新 checkpoint：Gate B 仍未通過，10/30。** 模板前段原以 transient CORE／TEMPLATE 身分查不到保存 physical 高程，已改為當次唯一且通過原 provenance 的 Body 精確 physical subject，僅供局部查詢，不提交 alias、不補零、不改幾何。新測試7項；模板47項及來源／人工重播51項兩組通過（有重疊），Y1A原完整確認／cached／disk／Project測試再通過；strict通過。第三層原保存資料恢復成功，9個collision標記歸零、原提交gate保留。新fresh/cached的76支角撐／76連接／264 Bodies及catalogue逐欄exact；但W8／W9恢復後formal／paired_face→provisional／automatic，工程線約移207mm，另有Beam／association／messages／completion差異，不能豁免。已因cached Gate失敗停止未完成的disk階段，未稱完整matrix通過；停止後inventory無並行修改。此處與既有`stabilize-dxf-initialization-before-waler-validation`雙圍令／初始化範圍重疊，未修改該案或擴大4.4散線修正，待確認接續順序。正式dispatch仍不切換，舊入口不退役。證據見`tmp/unify_corner_brace_review_lifecycle_20261209/stage-d7-summary.md`；下方D6等checkpoint保留為歷史。

**修正前 checkpoint（歷史失敗保留）：** Y1A 全量 fresh／確認／cached／disk 的 Review／state／completion／確認相同；Y29 工程／Review／completion 相同，runtime 與散線 debug 依賴集合差異仍逐項記錄。Y05 第一層 74 支角撐逐欄相同，但恢復後 Waler 待選來源 16→14，新增十筆未配對及十筆辨識失敗；現有原產品分流同樣重現，由新增 4.4 處理，不能忽略。Y05 第三層恢復另有 69 個角撐身分碰撞標記，prepared gate 已阻止發布，原因尚待定位，不假設與圍令相同。證據在 `tmp/unify_corner_brace_review_lifecycle_20261209/stage-d3-y1a-full-matrix/`、`stage-d3-y29-disk-matrix/`、`stage-d4-y05-first-disk-matrix/`、`stage-d4-normal-y05-control/`、`stage-d4-y05-third-collision/`。

**後續定位歷史：** 圍令最小案例確認 saved state 沒有未採用散線候選的高程／分區，不是單一 owner 欄位漏傳可解；當時先回使用者確認，未猜補零。第三層另釘出 `WalerSpanReference.waler_subject` 未供高程契約 `split_subject` 讀取，已補唯讀轉接；新增與原高程／boundary 50 tests 通過，但 `stage-d5-y05-third-span-matrix/` 重跑仍在 prepared collision gate 失敗，不能稱完整修復。`stage-d5-span-consumer/` 30 tests 中 29 pass，人工單來源圍令重播仍失敗；停用新增轉接的控制亦同，保留失敗，不降低 assertion。

**最新 checkpoint：Gate B 仍未通過。** 使用者確認候選初次分區後，4.4 已實作並通過上述新版本第一層完整matrix；原Y1A完整保存恢復／確認／Project serializer test亦於 `stage-d6-y1a-original-resume/` 重跑通過。第三層 `stage-d6-y05-third-collision/` 恢復76角撐／21支撐，但Body264→486，9個碰撞標記集中在18AF／18B1／19D2的saved／formal／catalogue身分，prepared gate仍拒絕發布。模板／工程身分續接及原人工圍令重播失敗仍須處理，E／F不預勾；不擴Waler GUI採用／編輯資格，不把source catalogue保存當正式採用。

## 2026-12-10 3.3 完成（14/30）

接手前一輪中斷的 3.3。私有 `DXFImporter._convert_with_standalone_operation` 以 Importer 自有 operation 包住 `convert()`，在同一 operation 內交給既有 `finalize_result_body_dispositions`；公開 dispatch 未切換。實際 Y1A 與 Workflow staged 只差 Workflow 專屬 review guard，52 角撐／52 連接及全部處置 exact（`tmp/unify_corner_brace_review_lifecycle_20261210/stage-c17-standalone-handoff-parity/`）。中斷時的 CLI 錯誤經原 convert 路徑對照確認為既存行為：量測 CLI 不填中心高程而被高程 gate 拒絕；測試改為如實驗證該拒絕，不補 0。相關 89 tests pass／0 skips。

## 2026-12-10 3.4 完成（15/30）

**收斂證據。** staged 路徑結構上已只走統一核心；`_activate_deferred_root` 的 legacy 分支只剩產品 `candidates` route 可達，依 D6.1 於 6.1 切換後刪除。新增 `tests/test_corner_brace_staged_protected_parity.py`：實際 Y1A 跑兩次 staged，一次 fresh、一次以全部 root 的確認紀錄造成 confirmation-only protected；去除 signature 後 Body、成員、連接、處置（status／blocking）、角撐訊息逐筆相同（52／52），CD52C `terminal_plate_evidence` 相同，finalizer 每次 operation 只呼叫 1 次且兩次停止處置計數相同。4／4 通過。

**回歸。** 全部 59 個 `tests/test_corner_brace_*.py` 加 `tests.test_application_domain_boundaries`：713 個，4 failures、2 errors、5 skips。六項都在 WIP 快照（d460ce3）就已存在（其後無產品程式改動，三個模組也是 WIP 內新增，無更早基線）。分類與處置（使用者 2026-12-10 決定）：

- **Y05 第三層凍結基線（4 項，已修）。** 差異只有兩類：(1) `BODY-PHYSICAL-V1` signature 的 scope 段由 `"Workflow complete …snapshot"` 改為逐 root 的 `corner-brace-target-boundaries-v1` 結構；(2) 35 個候選點（舊 60 支中 28 點、新 16 支中 7 點）`valid_for` 由單端變雙端，來自同日核准的候選點用途修正。證明：關閉新規則後，509 bodies／admissions、60 formal、relationship、contact 除 scope 段外逐欄等於基線；將 scope 段換回舊格式後三個 B1 digest 與 16 支 `complete_formal_sha256` 全部重現凍結值，故無其他差異。35 點逐一依規則定義核對：均為 62 mm 已辨識邊界線（端板厚度邊）被原圖切成 50＋12 mm 兩段的接點。以機械腳本只改這兩類值更新 `tests/fixtures/corner_brace_current_y05/third-floor-baseline.json.gz` 與 `tests/corner_brace_body_selection_expected.py`（原 pprint 格式 round-trip 驗證後重生），`test_corner_brace_canonical_diagnostics` 18 個通過（5 skips）。
- **finite adapter 拒絕測試（1 項，已修）。** `_canonical_finite_bodies` 刻意只檢查 `geometry_proved`（只算幾何、不授權）；原測試只把綜合 `proved` 設 False、幾何仍為已證明，故不會拒絕。改為同時設 `geometry_reasons` 非空，保留「未證明就拒絕」原意且條件更嚴；11 個通過。
- **ownership_comparison（1 項，歸 6.1）。** 產品 dispatch 下 Resume 的 protected root 走舊算法，多出重疊 fragment（(0,0)-(0,300) 在 (0,-50)-(0,350) 內）及兩個被拒 Body 的端板證據；同檔 staged 版（強制新流程）fresh／Resume 相同且通過。正式 dispatch 切換後須通過，不得放寬。

**觀察（待 D／E）。** `_corner_brace_scope_context` 任一無法解析的確認／引用會把全域 `unknown` 設為 True，整份 Review 的角撐 authority 不完整（Y1A 52 支→0 正式）。依 design 屬保守，但影響面大，未在 3.4 修改。

**附記。** 證明過程中，另一個清理 tmp 的 session 透過 `tmp/block_body_templates/controls/*/` 內指向 repo 的 junction 誤刪 `assets/`、`picture/`；已由 git 與 `C:\archive\support_tmp_20261210.zip` 逐位元組還原（Y05 第三層 SHA-256 `92ddf8ab…` 相符）。證據：`tmp/unify_corner_brace_review_lifecycle_20261210/y05-third-floor-endpoint-uses/`（`summary.json`、`reverse_hash_check.json`、`trigger_groups.json`、更新腳本）。

## 2026-12-10 3.5 完成（16/30）

**分析。** 四類旁路在 staged 路徑皆不可達，無需改產品程式：(1) `_refine_corner_brace_axis_intersections` 只把無 Body evidence 的候選交給 `_legacy`；(2) `_CornerBraceRecognitionOperation.deduplicate` 對 canonical root 走 `_isolate_canonical_corner_candidates`，generic `_deduplicate_candidates` 只收非 canonical root；(3) Importer source catalogue 對 canonical root 改用最終 canonical 候選；而 `_stage_source_candidates` 只產生 canonical deferred 或具名 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED`（無候選）。(4) repair 的 `residual_axis_hypotheses` 是人工修復的方向假設，正式關係以與 Importer／高程重驗共用的 `build_corner_brace_connections` 驗證。剩餘可達處只在產品 `candidates` 的兩個 legacy 分支與無 routes 的直接 convert，依 D6.1 於 6.1 刪除。`classify_corner_brace_end_plates` 由 canonical Ownership 共用，屬保留的 pure helper。

**實測。** `probe_bypass_retirement.py`（`stage-c18-bypass-retirement/`）在 Y1A／Y05_1／Y29_1／Y05_3 以 staged 入口執行，舊 Body／50 mm `_terminal_plates`／legacy refinement／legacy Ownership 參照全部故障注入：舊算法 0 次呼叫；dedup 未收到非 canonical 角撐；catalogue 角撐全為 canonical 且帶 Body；每支正式角撐的 Body 均 admitted、關係 hard-valid，連接只指向正式角撐。數量 Y1A 52/52、Y05_1 74/74（含已核准新增 9 支）、Y05_3 76/76、Y29_1 75/73，與既有 checkpoint 一致。manifest 唯一變動為執行中新增的測試檔。

**測試。** 新增 `tests/test_corner_brace_bypass_retirement.py`（Y1A，4 個，約 18 秒）。反向控制：改用產品 dispatch 並使兩個 root 受保護時，fault injection 立即攔下 legacy；關閉該注入後，root／dedup／catalogue 三個斷言正確失敗。

**待追蹤。** Y29 第一層兩組 5 線 composite（CB1、CB2）admission 關係 hard-valid，但共用連接 builder 無法唯一確認接點而發 `CORNER_BRACE_CONNECTION_INVALID` warning；before 已有一支同現象（74／73），新增一支沿同現象。屬 admission 與連接 builder 判定不一致，留待 E 檢視。

## 2026-12-10 Stop Gate A 通過

A／B／C 16 項已勾選；3.5 故障注入顯示四份素材 staged 路徑不呼叫舊算法；遷移前正式角撐無消失（Y1A 52→52、Y05_1 65→74、Y05_3 76→76、Y29_1 74→75）。逐項查明的未解來源：

- Y05 第一層 18 個 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED`：S-BEAM 圖層上的「角鋼拉桿 L-75x75x9」INSERT，內部 93／97 實體在「托梁」（beam），用途不一致而拒絕，正確；非角撐、非缺轉接。（tasks 先前誤記為第三層。）
- Y05 第一層 5 個 zero-body：3 個 19–100 mm 零碎 LINE；`1041`、`105F` 為 H300 角撐區塊但只畫一側翼板線（缺 y=+150），無兩條 300 mm 平行支持。遷移前相同。
- Y29 第一層 `16A289…`：遷移前 `CORNER_BRACE_RELATIONSHIP_UNRESOLVED` error；新有限關係唯一判定（W7＋S4），成為正式角撐，但位於開挖轉角、連接 builder 無法唯一確認接點，只發 `CORNER_BRACE_CONNECTION_INVALID` warning，與遷移前已接受的 `16A28F…` 同型。**使用者 2026-12-10 接受**；轉角連接無效是否擋完成，於 E 對兩支一併決定。

審查紀錄：`tmp/unify_corner_brace_review_lifecycle_20261210/gate-a-review.md`、`gate-a-y05_1-unresolved.json`。

## 2026-12-10 4.1 完成（17/30）

WIP 內已實作 `_physical_source_scope_identity`：scope 段只含實際來源（root／handles／owner／leaf 的圖層、用途、角色、可見、z）與外來人工目標，bookkeeping 類保護紀錄（elevation_record、confirmation、saved_reference 等）與自身 manual／excluded 意圖不進 key；adoption 與 manual／elevation mapping 仍由當次 authority 查核，非以新 hash 授權。既有 focused 測試涵蓋標籤不變、外來 owner／人工目標區分、unknown authority 不能映射、兩個合法單位互斥、偽造 Body 拒絕，均在 713 回歸中通過。本輪補實際資料證據：Y1A fresh 與全部確認後 protected 的 Body／admission／formal signature 完全相同且唯一（parity 測試新增第 5 項，5/5 通過）；Y05_3 完整路徑 602 Body／admission、76 formal signature 全唯一。D7 的 9 個身分碰撞已於前次 checkpoint 歸零；第三層恢復的 W8／W9、Beam 等差異屬 5.5。

## 2026-12-10 4.2 完成（18/30）

**分析。** replay trace／elevation binding producer、`review_design_key`、`review_design_elevations` 與原分區／型式／高程 resolver 已在 WIP 接通，相關 focused 測試（design owner、elevation restore／transition、replay trace、template elevation lifecycle，共 81 項）全數通過。缺的是「入口提交後」的一致性證據。

**實測。** `tmp/unify_corner_brace_review_lifecycle_20261210/probe_elevation_consistency.py`（`stage-d42-elevation-consistency-effective/`）以 staged 入口（舊 recognizer 故障注入）在 Y1A／Y05_1／Y29_1／Y05_3 跑 fresh→cached→disk。每階段對全部角撐／圍令／支撐比對 Workflow 的 `_elevation_state()`（reconcile＋設計分區投影）與 World `elevation_context.reading` 的有效值及 requires_review：0 差異、0 缺值；每條正式角撐連接的三構件 `same_member_elevation` 成立；以 Body signature 對應的角撐 Resume 後有效值不變。數量 Y1A 52/52、Y05_1 74/74、Y29_1 75/73、Y05_3 76/76。無差異，未改產品程式、未加 finalizer／schema。

fresh 確認時無法確認的項目（Y05_1 22、Y29_1 36、Y05_3 26）為 Waler／Beam／Brace 既存問題，以及 Y29 的 CB13／CB56／CB73（對應已延到 E 的轉角連接判定），與高程無關。manifest 唯一變動為執行中修改的測試檔。

**測試。** `test_corner_brace_design_owner.Y1ADesignOwnerResumeTests` 對 fresh 與 disk Resume 加入同一核對（resolver 對 World context、連接三構件同高程、同設計 key 的有效值不變）。反向控制：World 角撐讀值偏移 1 mm 時該測試失敗。另觀察到產品 dispatch 下 Resume 的 protected root 仍走舊分支，Body signature 為舊雜湊格式（與 ownership_comparison 同因，歸 6.1），因此該測試以設計 key 而非 signature 對應。

## 2026-12-10 4.3 進行中（傳統高程模式完成；設計模式待決）

**分析。** 合成 focused 測試（template replay、body-selection activation、replay trace、repair 等 135 項）已涵蓋 4.3 驗收清單，但實際資料端到端失敗：staged 入口在 Y1A／Y05_1／Y29_1 commit 一筆 reference-template 修補後，cached／disk Resume 全部變 pending（三份素材皆無 body_relationship_selection 候選）。逐關定位出兩個本案範圍內的原因：

1. **修補引用改變被引用 root 的實體身分。** `_corner_brace_scope_context` 把修補的 subject／template 引用以 `repair_reference`／`saved_repair_reference` 掛在被引用 root 上，值即該 root 自身 key；`_physical_source_scope_identity` 只排除 `manual_or_pending`／`excluded`／`pending_exclusion` 的自身意圖，於是存檔後被引用 root 的 scope 段多出目標邊界、身分改變，原高程／設計 owner 對不到，連接消失，template reference 不再 eligible（`saved_candidate_unavailable`）。修正：這兩種 kind 指向自身 root 時同列自身意圖（`_OWN_SOURCE_INTENT_KINDS`）；指向外來 root 仍為邊界，既有兩個外來邊界測試不變。
2. **重播把耐久高程導向空的修補前 owner。** `apply_corner_brace_repair` 為初次採用把新 key 綁到舊 key owner；但 Resume 時 commit 已把紀錄搬到修補 key 並存檔，舊 key 無紀錄，綁定反使修補後角撐無高程、`connection_requires_review`。修正：新 key 已有自身紀錄或綁定時不再重導；初次採用行為不變。

**實測。** `probe_manual_replay.py`（`stage-d43-manual-replay*`）：傳統高程模式 staged 入口，Y1A CB1、Y1A CB5、Y05_1 CB1 修補後 cached／disk Resume 皆重播成功，採用線逐位元相同、連接存在、pending 0，Y1A 存檔往返完全相同；commit 後 Workflow 與 World 高程一致。Y29_1 CB3 範本重建本身成功，但因下述 5.5 問題顯示編號前移，以 `preferred_display_id_changed` 要求複查。Y1A 產品 dispatch 仍失敗（protected root 走舊 recognizer，歸 6.1）。

**新發現。** (a) Y29 組合角撐 staged＋傳統高程 Resume 75→73（`distinct_scope_partitions`），產品 dispatch 一致、設計模式不受影響，歸 5.5。(b) `test_dxf_source_exclusion` Y29 W3 排除／還原測試既存失敗（還原本輪修改仍失敗），與 ownership_comparison 同因，歸 6.1。(c) 設計分區 v2 下修補後角撐無法取得高程（見 tasks 狀態「4.3 待使用者決策」），既存，產品 dispatch 同樣失敗。

**測試。** `test_corner_brace_stable_source_identity` 新增 2 項（自身 root 的 live／saved 修補引用不改 key、外來 root 仍區分；以實際 `_corner_brace_scope_context` 產生的 repair_reference 驗證）；`test_dxf_member_elevations.ElevationReplayTests` 新增 replay 耐久 key 測試（初次採用仍沿用原 owner）。反向控制：分別撤回兩項修正時新測試失敗（後者 `-3500 != None`）。回歸：角撐全部 709 項僅既知 ownership_comparison 失敗；修補／重播／高程／來源排除相關 376 項僅既存 W3 失敗。

## 2026-12-11 4.3 完成（19/30）

使用者決定：設計分區 v2 下人工角撐修補的高程延續（修補 key 與原設計 assignment 對不上、namespace 拒絕指派、commit 後 Review／World 不一致、重開後重播 requires-review）屬既存問題，另開 change 處理，本案不修改；目前行為維持 fail-safe。4.3 以傳統高程模式的實際資料證據（見前一節）與合成 focused 測試完成。

## 2026-12-11 5.1 完成（20/30）

**根因。** 傳統高程模式存檔後，每個角撐 root 有正式 `BODY-PHYSICAL-V1` 與 catalogue `CORE-BODY`／`TEMPLATE-BODY` 兩筆同 source_identity 紀錄。Resume 時 `_corner_brace_scope_context` 要求 assembly 紀錄唯一，否則不證明 elevation owner → tolerant bundle 缺 owner／status → `_block_body_source` 無 support evidence → 全部模板 route 關閉，部分角撐改走完整核心後落入不同結果（Y05_3＋CB10 修補：76→71 正式、42 連接）。

**修正。** `review_workflow._corner_brace_scope_context`：單一 handle、assembly owner 即本身 identity、全部紀錄 status 相同時，以本身為 owner 並記錄 `exact source` proof；不挑選任一筆數值，status 不一致仍 unknown，跨 root 組合（Y29 composite）不涵蓋，仍歸 5.5。

**驗證。** Y05_3 傳統高程＋CB10 修補 Resume：route／正式 0 變化（8 prototype／67 template／1 fallback，76/76），修補重播；Y05_3 設計模式、Y1A 0 變化；4.2 一致性 0 差異；Y1A CB5 修補重播逐位元相同。新增 `TemplateProtectionLifecycleTests.test_confirmed_disk_resume_keeps_template_routes_and_formal_geometry`（撤回修正即失敗）與 stable_source_identity 雙紀錄 owner 測試（含 status 不同反例）。模板相關 59 項 pass；回歸 899 項僅既知 ownership_comparison／W3（6.1）。

## 2026-12-11 5.2 完成（21/30）

**未改產品程式。** 以 staged 入口對四素材做模板／完整 oracle 對帳（probe 初稿由 Codex 撰寫並執行，經審查後改為 staged 入口重跑；產品 dispatch 下 Y05_1 多數 root 仍走舊算法而無 admission 可比），全部正式角撐在 T7 界限內，raw／sources／診斷逐 root 相同；kernel calls 見 tasks 5.2。生命週期 probe（四素材 × 兩種高程模式）角撐工程內容逐欄 exact，唯一差異為 Y05_1 未正式 root `1041` 私有 route 標籤（已分類）。

**新觀察歸 5.5。** Y05 第三層傳統高程 Resume 後 W8／W9 工程線改變、確認保留 26→74 未確認；Y29 組合角撐 Resume 退化重現（既知）。

## 2026-12-11 5.3 完成（22/30）

**未改產品程式，補測試。** 以情境對照（Codex 初稿、逐項核對）確認既有 freshness／abort／retry 覆蓋，補 cache guard 其餘 6 項輸入及修補 plan 後高程／目標來源 1 ULP／宿主變動。初稿「宿主變動必須拒絕」的測試失敗，查明 candidate 不依宿主位置、commit 以目前 World 重新規劃並重建連接，改為驗證「採用結果等同在目前宿主上重做」；原「改 CB71 formal 起點」測試改錯對象（stale 檢查以來源幾何為準），改為改目標來源 1 ULP。cached World 只在同行程存活，不需升 policy。回歸 946 項僅既知 2 項（6.1）。

## 2026-12-11 5.4 完成（23/30）

**未改產品程式。** Y1A 52 支逐身分 18 欄對帳（Codex 撰寫執行、我抽查非空後採用）兩模式 fresh／cached／disk 全 0 差異。真實反例以實體確認身分比對：高程改值撤銷全部 52 支、排除 S2 只撤其上 4 支、未變 Resume 全保留、DXF 變動直接拒絕續接；初版以顯示編號比對誤判（重新編號），已更正。原 Y1A 完整初始化確認斷言 staged 通過、產品 dispatch 仍失敗，列入 6.1 已知未過清單。

## 2026-12-11 5.5 進行中：Y29 組合角撐 Resume 退化修正

**根因。** 傳統高程存檔對 joined 組合來源也保存正式＋catalogue 兩筆紀錄；Resume 時 constituent root 的 assembly owner 不唯一 → owner 未證明 → joined 確認引用造成的 `partition_nonunique` 不解除，且 `corner_brace_assembly` 要求恰一筆紀錄 → `distinct_scope_partitions`，75→73。

**修正與規則衝突處理。** 初版比照 5.1 只要求狀態一致，與既有測試 `test_multiple_saved_body_owners_or_partial_owner_is_not_chosen_by_order`（同來源兩筆不同數值不得按順序選 owner）衝突；未改該測試，改為要求數值與狀態皆一致才由來源本身擁有，並把 5.1 單一 handle 路徑同步收窄（5.1 自寫測試改為一致數值＋不一致反例）。先以真實素材確認兩筆紀錄恆一致（預設與改群組高程後）。驗證見 tasks 狀態。

## 2026-12-11 5.5 進行中：使用者決策兩項

**CONNECTION_INVALID（Y29 第一層轉角兩組 composite）。** 使用者決定維持 warning，不擋完成；不改診斷等級，無程式變更。

**全域 unknown authority 收窄到相關 root。** 使用者決定採用收窄。`review_workflow._corner_brace_scope_context`：corner 引用的來源都存在於 modelspace 但全不在 CornerBrace layer → 忽略；部分觸及 → 只把被觸及 root 標為不完整（`complete=False`、authority／target proof 空），其餘 root 照常；無法解碼、handle 不在 modelspace、保存 repair payload 損壞或保存狀態不對應來源 → 維持全域不完整。下游 `corner_brace_scope`／activation／assembly 皆逐 context 判斷（assembly 取成員 `all(complete)`），無全域短路。證據：`tmp/unify_corner_brace_review_lifecycle_20261210/probe_global_unknown.py`，Y29_1 確認全部後把 `ES_角撐400` 改為其他用途，同 session 與 disk Resume 由 0 支變為 `ES_角撐` 2 支，角撐診斷與 fresh 該 layer 相同。測試：`test_corner_brace_normalization_scope` 新增無觸及／部分觸及／不存在來源三案例。scope spec R4 新增規則段與 Scenario，design D1 補決策與取捨。

## 2026-12-11 5.5 進行中：Y05 第三層 Waler 恢復差異定位

**調查。** Codex 以 `tmp/unify_corner_brace_review_lifecycle_20261210/stage-e55-y05-waler/probe_waler.py` 跑設計／傳統高程兩模式 fresh→確認→cached／disk Resume（`report.md`），Claude 逐項對照程式碼核實：第一個不同的輸入是 `ElevationContext`。Fresh 時 `D8E、DA9、106A、1085` 取初始暫時 0 mm（設計模式 `_initial_design_values`，傳統模式 `fresh=True`）；Resume 時它們不是正式構件、無保存紀錄，且已列入 `_initial_design_seen_sources`，`reading` 回傳未設定，`can_consolidate` 為 False，不組成完整來源組。

**決定（使用者 2026-12-11）。** 每條線在 fresh／Resume 都有逐線 error，blocking 一致；差異只有整組彙總 6 則與 2 列 Review。重現須補零或保存失敗分組，與 2026-12-10 決定衝突，使用者決定接受差異、不改程式。

**轉出。** 傳統高程 W8／W9 工程線、10 支 Strut 關聯與 4 則 `BEAM_NOT_ASSOCIATED`，對應初始化案 design A0c 已查明的兩組 Beam 中間 key 問題，屬該案 1.0c／1.0d，本案不修。

## 2026-12-12 5.5 完成、Stop Gate B 通過

**矩陣。** Codex 以 `tmp/unify_corner_brace_review_lifecycle_20261210/stage-e55-matrix/probe_matrix.py` 跑四素材設計模式 staged 入口（`report.md`、四案 JSON），Claude 抽查並補 `split_p2.py`（分離 Resume 與排除效應）、`p4_product.py`（產品 dispatch 對照）。普通重建、同值設定提交、cached／disk Resume 工程相等（Y05_3 僅已接受差異）。Completed 開存僅 Y1A 可完成：重開／存檔 0 次辨識、exact。排除／還原時角撐 Body／formal／connections 在 Y1A、Y05_1、Y29_1 兩種排除皆相等且用當前 host；Y05_3 排除角撐亦相等。新增 `tests/test_corner_brace_synthetic_lifecycle.py`：LINE／LWPOLYLINE／POLYLINE／INSERT／nested／旋轉鏡像 INSERT 七類 cached／disk Resume 一致。人工保護由既有 replay trace／repair／elevation restore 測試覆蓋（2026-12-11 回歸 913 項通過，僅既知 1 項）。

**既有缺陷（使用者決定另開 change）。** 排除採用路徑跳過衍生投影致設計材料來源遺失；設計模式改檔恢復 `INCOMPATIBLE_SOURCE`。兩項產品 dispatch 下相同，非本案退化。Y05_3 Waler `DD3` 還原後接觸面退化屬 Waler 範圍。

**Gate B 判斷。** 原人工決策、分區／高程、同版本確認、全部來源與 blocker 保留由 5.1–5.5 與 4.x 證據覆蓋；未發現本案造成的既有合法結果退化，故通過，例外如上。

## 2026-12-13 F 6.1 完成：正式入口切到統一核心

**切換。** `_CornerBraceRecognitionOperation.candidates()` 一律經 `_stage_source_candidates`，移除 `_legacy` 參數與 `_CornerBraceLegacyAdmissionComputation`；未知 authority 補 `CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED`。direct `convert()` 無 routes 時委派 `_convert_with_standalone_operation`，與 Workflow 同走 `revalidate_elevation_relations`。舊 recognizer 函式只留作測試 oracle；`tests/test_corner_brace_legacy_retirement.py` 以 AST 清查、故障注入與 direct 契約鎖定。

**route 斷言遷移。** Codex 兩批（`stage-f61-route-migration/report.md`、`report2.md`）由 Claude 逐檔審核：只改 route 標籤與舊算法期望，工程／來源／人工／原子性 assertions 保留；`test_dxf_corner_brace_occluded_recognition` 改為統一核心實際的 visible-body 結果並逐支核對連接。

**使用者決策（2026-12-13）。** 成對 INSERT critical、Waler 歧義與 BIM BRACE_ONE_END 具體訊息：另開 change，4 項測試保留失敗。Y05 人工修補來源現多由統一核心自動辨識且編號位移：人工優先、以新 ID 套用並 `needs_review`（`preferred_display_id_changed`）；規格衝突決定修改規格（delta spec `specs/dxf-corner-brace-repair-tool/spec.md`）。實作：`replay_manual_overrides` 以 unresolved 形式穩定主體對應已辨識來源；移除 preferred ID 預先衝突拒絕，改為 commit 後比對 ID。新增兩個 unit tests；Y05 三個 fixture 測試改以來源 handle／身分斷言（S14 排除的 4 支角撐以連到 `strut:D1A` 認定）。

**回歸。** 309 模組平行執行（6 workers），與 HEAD `ef20a1af` 基線比對：新增失敗僅上述 4 項及 `test_dxf_review_layout.test_displayable_preview_matrix`、`test_dxf_recognition_progress_gui.test_worker_queue_stage_elapsed_and_action_guards`（平行負載下計時失敗，單獨執行皆 OK）。`test_dxf_source_exclusion_fixture_regression` 單獨執行 5 項（2 skip）通過。原 6.1 既知三項（ownership_comparison、W3、Y1A 初始化）通過。

**切換暴露的 Resume 中止（已修正）。** `test_member_design_preview_gui` Y1A 卡在錯誤對話框：清除設計分區 B 高程後 52 支角撐皆 `zero_finite_relationships` 而無唯一 Body；舊 recognizer 仍把這些來源放入 catalogue，保存的 26 筆角撐高程紀錄有 owner；統一核心對 unresolved root 不產 catalogue，紀錄無 owner，`reconcile` 依既有規則保留並列入 `collisions`，但 `recognize()` 對任何 collision 中止整個 Resume（`DXF 來源身分碰撞`）。既有設計（`missing()`、`to_data` 保留角撐紀錄、`test_source_without_any_current_body_keeps_both_records_for_review`）是保留供複查，非兩構件碰撞（主規格 `member-elevation-persistence` 的碰撞 Requirement 指兩構件解析同一 identity）。修正：`MemberElevations.unowned_corner_brace_records()`；`recognize()` 只對其餘 collision 中止（`test_exact_subject_collision_rejects_entire_private_publication` 仍通過）；design 模式 `missing_elevations` 對無 subject 項目保留原因（原 `next()` StopIteration）。新增 `test_dxf_initial_design_settings` Y1A 測試，反向控制（停用修正）以身分碰撞失敗。

**既有限制（非本案，待另開）。** 同一 session 清除再恢復分區 B 高程，正式角撐 52→28（HEAD 相同）：無 Body 時無 owner 的紀錄無法回到該角撐，而 Body 選擇又需要高程關係。Resume 後結果與同 session 相同。

## 2026-12-13 F 6.2 完成：route 斷言最終清查

route 斷言只剩 canonical／unresolved 與 Importer 排除 owner 的 legacy 紀錄；舊 recognizer 函式在測試中只作 guard 或單元 oracle。metadata 故障具名缺項／abort／live 保護由既有測試覆蓋（見 tasks 6.2）。驗收群組 74 模組平行全過；順帶修正本案 3.5 新增測試違反 module boundary（package root import），`test_dxf_module_boundaries` 由既存失敗轉為通過。無刪測試或降低 assertion。

## 2026-12-14 F 6.3／6.4 完成

**6.3。** 最終完整回歸 311 模組 4599 tests 與 HEAD 基線比對，只多使用者決定另開的 4 項；平行負載下的 GUI 計時／鍵盤失敗單獨執行皆通過。效能以 fresh-process 交錯 3 輪量測（`stage-f63-performance/report.md`）：正式角撐 Y05_1 65→74、Y29_1 74→75 為產品入口改走統一核心的預期結果；calls 相同的素材中位數仍慢 15–23%，原因未查，列為後續 profiling，不在本案宣稱或處理。

**6.4。** 長期文件（Architecture／Workflow／Domain §4.9）改述單一統一核心、身分與保護規則；數值與 Solver 政策未動。main spec `dxf-corner-brace-normalization-scope-proof` 的 Purpose 敘述留作 sync 時交接。

## 2026-12-14 F 6.5／6.6 完成、Stop Gate C 通過

**6.5。** `verification.md` 對七份 delta spec 逐 Requirement 列實作與測試；一致性檢查發現 repair delta S14 Scenario 以顯示編號及 `W13` 描述（`W13` 與 HEAD 前測試 `W11` 原已不一致），改以修補來源 handle／source identity 描述。部分 Scenario 標題沿用歷史 legacy 名稱但內文已禁止舊算法，保留以利追溯。

**6.6。** `handover-y05.md` 交還 Y05 效能案：版本 commit、四素材 SHA-256、A0（原 Y1A 完整測試於產品入口通過）、A0b 未退化、A0d 已接受差異在產品入口未擴大、W3 public fixture 通過；舊版前測不可混用，Y05 案須於同版本重建五次基線。未修改該案檔案。

**Gate C。** 通過。本案未 sync／archive，待使用者決定。
