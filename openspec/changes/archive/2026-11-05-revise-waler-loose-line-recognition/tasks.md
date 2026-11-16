# 圍令散線辨識實作任務

## 閱讀導航

- **P0 現在必讀**：[proposal.md](proposal.md)「快速摘要」「範圍與相容性」；本檔「實作前閱讀」及即將執行的任務組。
- **P1 實作前閱讀**：下表對應的 design Decisions 與 spec Requirements；每組通過 focused tests 後再接下一組。
- **P2 需要時再讀**：其餘任務組、來源生命週期與實圖報告。Solver、其他構件辨識及非本案 UI 可先跳過。

## 實作前閱讀

| 任務組 | Proposal／Design | Spec Requirements |
| --- | --- | --- |
| 1：政策與候選 | proposal「範圍與相容性」；design D1、D2 | 散線「適用範圍」「固定合理寬度」「數值邊界」 |
| 2：選擇規則 | proposal「主要流程」；design D2、D3 | 散線「支持主要長線」「最大基數一對一匹配」「最大匹配的工程結果正規化」「對稱優先」「競爭解析先於細部吸收」「無可靠對稱」 |
| 3：正式接入 | proposal「不變事項」；design D1、D4 | 接觸面 delta 全文；拓撲 delta 前兩項；散線「單線」「共同工程 truth」 |
| 4：Review／續作 | proposal「範圍與相容性」；design D5 | 散線「單線」「共同工程 truth」；既有人工正式化、來源隔離及 suppression 契約 |
| 5：實圖與驗證 | proposal scope；design D6、Architecture Alignment | 拓撲 delta「fixtures」；全部本案 Requirements |

## 1. 獨立政策、來源輸入與基本配對

- [x] 1.1 在 DXF recognition／models 新增 immutable 散線政策及純輸入／outcome 型別，保留 5／1／1 mm 及固定 `WALER_LOOSE_REASONABLE_WIDTH_MIN_MM=250.0`／`WALER_LOOSE_REASONABLE_WIDTH_MAX_MM=467.0` 具名常數或功能等價命名；驗證不新增 runtime material margin／Material Specs width-set input，不依賴 Tkinter、檔案或 Application workflow，且既有共用 GeometryTolerances 預設不變。（D1／D2；散線「適用範圍」「固定合理寬度」「數值邊界」）
- [x] 1.2 實作固定 250～467 mm outer-pair geometry gate；新增測試驗證 250／467 等號、249.999／467.001 不合格、材料新增／刪除／空集合／RC-only 不改幾何區間、不產生 missing-width-reference，370 mm 不被吸附；確認 ±1 mm 型號匹配仍是既有獨立 downstream 行為。（D2；散線「固定合理寬度」）
- [x] 1.3 實作方向正規化、共同縱向投影、兩端各 5 mm、共同區間間距變化 1 mm、crossing／零長／原最小長度檢查；以等號、略內、略外及等長但整段錯位測試驗證，不能用原 5% 長差放行。（D2；散線「數值邊界」）
- [x] 1.4 在純辨識入口建立合法來源範圍輸入與候選列舉，拒絕跨 layer／usage／既有獨立或不相容高程整合；新增鏈式接近反例及已證明完整構件不能跨併測試。通過新的 `test_dxf_waler_loose_line_recognition.py` focused tests 後再進第 2 組。（D1；散線「適用範圍」）

## 2. 對稱優先與唯一最寬選擇

- [x] 2.1 實作每個 canonical axis 的完整 eligible supporting-line set、方向與 candidate principal range 兩端各 <=5 mm、正長區間及完整 principal interval 的鏡射誤差 <=1 mm；驗證完整同長內線／軸上線可支持、20 m 中間 1 m 短線不計票、5 mm 等號／任一端 5.001 mm、1／1.001 mm 及 short detail 不改 support winner，不新增 coverage percentage 或原 5% 規則。（D2；散線「支持主要長線」「數值邊界」）
- [x] 2.2 建立 distinct geometric lines 的 left-right eligible graph，實作 maximum-cardinality one-to-one matching 與 `support_count=2*matched_pair_count+eligible_axis_line_count`；驗證 duplicate handles 不增票、軸上線不再配對、-100.0／-100.7 對 99.8／100.5 的全部 eligible edges，以及對 99.0／100.5 時 greedy nearest 會錯失最大基數的反例，內部鏡射線不重套 outer-pair 250 mm 下限。（D3；散線「最大基數一對一匹配」）
- [x] 2.3 實作所有 maximum-cardinality matchings 的完整 engineering tuple normalization，涵蓋 supported-line set、outer rails、major／detail ownership、remaining principal lines 與 downstream competition；驗證 axis 0、外緣 ±175、內線 left -100.0／-100.7、right 99.8／100.5 的等價多解可合併；right 只有 100.0 的不同支持集合，以及相同支持但 ownership／competition 不同均報 `WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS` 或等價明確 code，不挑 pairing、不加 mirror-error 次排名、不降級最寬。（D3；散線「最大匹配的工程結果正規化」）
- [x] 2.4 實作同軸最外成對 rails、最高支持數選擇及完整 normalized outcome 合併；驗證 `0、12、169、181、338、350、450` 選 350 mm、支持六線優先四線，以及 `0、100、200、300、400、500` 不同軸同支持數必須 blocking ambiguity，不因更寬或材料接近度改選。（D3；散線「對稱優先」）
- [x] 2.5 建立全部 qualified major pairs／reliable symmetry hypotheses 的 competition graph／sets，再解析 winner／ambiguity，最後才做 internal-detail assignment；驗證 corridor 內的第二個有效 major candidate 不先被吸收、短線仍可能形成另一個主要候選、爭用未解留 blocker、非競爭細部／source-direct 端板在解析後歸屬且不回頭加票，禁止 winner-first／corridor-first 消耗來源。（D3；散線「競爭解析先於細部吸收」）
- [x] 2.6 實作完全無可靠對稱時唯一最寬 fallback、等寬競爭及互相獨立候選分離；驗證雙線 450 mm 無端板成功、不對稱集合取最寬、平手待處理、兩支獨立構件及爭用來源不被貪婪拆分，pairing ambiguity 不當成無 symmetry。（D3；散線「無可靠對稱」）
- [x] 2.7 對 matching 多邊／等價多解／非等價多解、支持資格、全部候選競爭及細部歸屬加入旋轉／平移、input／source handle／CAD layer／candidate permutation 及起終點反向測試；驗證 support_count、winner／ambiguity、ownership／remaining／competition facts 及所選 rails 不依 first-match／greedy／浮點偶然次序改變。第 2 組所有純規則測試通過後才接 production。（D2／D3；散線 matching／competition 契約）

## 3. Importer 與共同外緣／接觸面接入

- [x] 3.1 在目前圖塊第一輪及重複 LINE suppression 之後、舊一般 LINE 分組／fallback 前接入專用圍令散線路由，重用原來源／高程整合資格；驗證兩組圍令、圖塊 prepared result、HATCH claims 與原 suppression 不回流／不改來源集合，其他角色仍走原路徑。（D1；散線「適用範圍」）
- [x] 3.2 只將完成 matching normalization 與 competition／ownership 解析的 rails／支持主要線／合法細部／端板轉為共同 `_Candidate`／`WalerEnvelopeFacts` 並保留分類 provenance；驗證 pairing ambiguity 不先產生 formal winner、interior valid candidate 不被轉接器吞掉，無封口成功不被一般 envelope 檢查覆蓋、不補造端板。（D4；接觸面 delta；散線「共同工程 truth」「競爭解析先於細部吸收」）
- [x] 3.3 保留 topology 層對完整來源與既有較高 authority 的責任，同時禁止新散線門檻失敗後從舊 pair／單線路徑放行；驗證閉合／recovered 頂層 LINE 仍受本案候選 gate，root／POLYLINE authority 及既有 closure 邊界不變。（D1／D4；拓撲 delta）
- [x] 3.4 接入既有正交 source_width、材料唯一匹配及 unique-first contact-face finalization；驗證固定區間內 370 mm 來源可成立但不猜材料、不因未唯一匹配材料反選外緣，原 downstream material blocker 仍獨立處理，缺支撐側仍 blocked、正式接觸面與 Strut／Brace endpoints 使用同一 outcome。（D4；接觸面 delta；散線「固定合理寬度」「共同工程 truth」）
- [x] 3.5 移除本入口 `existing_centerline` 自動成功及共線鏈旁路；新增單線、未配對殘線、內部細部與端板的 source-level assertion，驗證無丟線、無假 formal Waler、無自動 exclusion。調整原單線政策測試為明確 failure assertion；其餘測試只更換前置來源資料，保留原工程 assertions。（D5／D6；散線「單線」）

## 4. Review、人工資料與 cache 相容性

- [x] 4.1 以既有 ValidationMessage／ProblemRecord／ReviewItem／debug 通路呈現對稱成功、最寬、symmetry pairing ambiguity、不同軸／等寬競爭及各門檻失敗；保留 eligible graph／完整縱向量測、maximum cardinality、axis-line count、normalized ownership／remaining／competition evidence，驗證 source-only item 可定位／排除且未解 error 阻擋完成，不新增材料參考缺失錯誤或 UI 幾何演算法。（D5；散線「共同工程 truth」「單線」）
- [x] 4.2 驗證排除／還原造成候選、殘線、contact face 與確認狀態重建；測試內部線不能在重建後各自變成圍令，suppressed duplicate LINE 不回流，其他 source problems 不被順便清除。（D1／D5；散線「生命週期」）
- [x] 4.3 將 loose-line recognition policy／version、5／1／1 mm、固定 250／467 mm 及真正影響來源／幾何的既有輸入納入原 geometry cache eligibility；驗證同 fingerprint 舊 automatic 單線或舊政策 cache 不直接重用、Material Specs width set／snapshot／runtime margin 不作本 capability 新增 cache identity，材料清單變動本身不另使幾何 cache 必然失效；既有 downstream material cache／replay contract 照舊，記憶體與磁碟 Resume outcome 等價且不新增保存版本。（D5；散線「生命週期」）
- [x] 4.4 驗證有效人工正式化、來源排除、獨立高程／待確認及 exact identity 不相符的 replay 行為；人工權限不擴大、不猜配新 subject，已完成 Project Open／Save 不重辨識、不改正式 rows／成果。（D5；既有人工正式化與新相容性規格）
- [x] 4.5 執行本組相關 `test_dxf_review_workflow.py`、`test_dxf_source_exclusion.py`、`test_dxf_waler_engineering_line_repair.py`、`test_dxf_waler_block_line_suppression.py` focused tests；驗證本案接入與舊來源保護契約一致，失敗先定位再修正，不能略過 assertions。（D5／D6）

## 5. 實圖、文件與完成驗證

- [x] 5.1 使用 `tests/sample_dxf_assets.py` 的五份固定圖面建立 exact-source before／after characterization artifact；逐項記錄原／新 subject handles、狀態、外緣、固定 250～467 mm、5／1／1 mm 與完整縱向實測、maximum matching cardinality／support_count、normalized ownership／remaining／competition facts、最寬理由及 downstream 影響；單線／40 mm LINE 等政策差異需有明確規格理由。（D6；拓撲 delta「fixtures」）
- [x] 5.2 驗證非 LINE 來源的 source facts、root／POLYLINE 原拓撲 outcomes、Y05 第三層 suppression 及各圖未涉本案問題保持；只調整能由新 spec 證明的預期差異。出現無法歸因、資料遺失或需額外規則時停止整合並回報，不重錄整份 baseline。（D6；拓撲 delta「fixtures」）
- [x] 5.3 完成實作與驗證後，更新 `docs/ARCHITECTURE.md` 的新來源模組責任、`docs/WORKFLOW.md` 的新分流／單線錯誤／cache，及 `docs/DOMAIN.md` 中確實新增的 DXF recognition policy；驗證文件將 5／1／1 mm 與共用容差、Solver hard rules 分開，不把規劃當現況。`docs/SOLVER.md` 不因本案變更。（D6；Architecture Alignment）
- [x] 5.4 執行新純辨識測試及 `test_dxf_input.py`、`test_dxf_waler_contact_face_recognition.py`、`test_dxf_waler_topology_recovery.py`、`test_dxf_material_recognition.py`，再執行 DXF boundary tests（`test_dxf_module_boundaries.py`）；驗證所有本案行為與其他角色隔離，記錄完整命令及結果。（D6；全部規格）
- [x] 5.5 執行 `.venv\Scripts\python.exe -m unittest discover -s tests -v` 作 final regression；驗證本案沒有新增 failure，既有環境／工作樹問題需獨立列明與提供 baseline 證據，不刪測試、不降 assertion、不以忽略錯誤宣稱通過。（D6；proposal scope）
- [x] 5.6 執行 OpenSpec implementation verification，逐項對照三份 delta、proposal scope 及所有 tasks，並執行 `openspec validate revise-waler-loose-line-recognition --strict`；驗證實作／文件／測試一致、無越界或未解事項，再由後續使用者指示決定 archive，不在本案自動歸檔。（全部規格；Definition of Done）
