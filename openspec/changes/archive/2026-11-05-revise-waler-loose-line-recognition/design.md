# 圍令散線來源辨識設計

## 閱讀導航

| 優先序 | 段落／文件 | 用途 |
| --- | --- | --- |
| P0 現在必讀 1 | 「方案摘要」、「決策對照」、D1～D4 | 確認入口、量測及對稱／最寬決策，不必先讀生命週期細節。 |
| P0 現在必讀 2 | D5、D6 的相容性與驗證範圍 | 確認單線變更及舊 fixture／人工資料保護。 |
| P1 實作前閱讀 | [proposal.md](proposal.md)「範圍與相容性」；三份 [specs](specs/)；[tasks.md](tasks.md) 對應任務組 | 以已定案規則實作及驗證。 |
| P2 需要時再讀 | 「風險與取捨」、「部署與回復」；主規格人工正式化、來源高程、圖塊 LINE suppression | 遇到 replay／來源衝突時查閱。Solver／其他構件辨識可先跳過。 |

## 方案摘要

保留各來源的讀取與圖塊分流，在頂層圍令 LINE 進入舊一般分組／單線 fallback 前，新增一個純幾何辨識入口。它以獨立的 5／1／1 mm 及固定 250～467 mm 列舉全部主要長邊候選，對完整縱向合格長線建立最大基數一對一對稱匹配，正規化所有 maximum matchings 的工程結果，再解析全部候選的競爭；只有 winner／歧義分析後才歸屬細部。成功者一次建立共用 `WalerEnvelopeFacts`，後續量寬與 contact-face 不另寫一套。

```text
source classification / existing source protections
  --> original block analysis and duplicate LINE suppression
  --> remaining top-level Waler LINE candidates
  --> all qualified major pairs: 5 / 1 mm and fixed 250..467 mm
  --> full-span supporting lines / maximum one-to-one symmetry matching
  --> normalized matching outcomes / candidate competition sets
  --> unique symmetry winner, otherwise unique widest only if no reliable symmetry
  --> resolved ownership, then non-competing internal details
  --> shared envelope facts --> existing contact-face finalization
                         --> unresolved source / ambiguity --> Review
```

本設計符合 schema 的跨模組及相容性複雜度條件，因此建立 design artifact。

## 決策對照

| 決策 | 選擇與原因 | 規格／任務對應 |
| --- | --- | --- |
| D1 | 獨立圍令 LINE 入口，不修改所有角色共用分組 | 散線「適用範圍」；任務 1、3 |
| D2 | 固定寬度政策、完整縱向支持資格及獨立門檻 | 散線「固定合理寬度」「數值邊界」「支持主要長線」；任務 1、2 |
| D3 | 最大基數匹配及多解正規化；對稱優先；競爭先於細部吸收 | 散線「最大基數一對一匹配」「最大匹配的工程結果正規化」「對稱優先」「競爭解析先於細部吸收」；任務 2 |
| D4 | 直接形成共同 qualified envelope，不偽造端板 | 接觸面 delta；拓撲 delta；任務 3 |
| D5 | 單線列來源錯誤，保留人工／既有資料；geometry cache 使用固定政策與真正來源輸入 | 散線「單線」「生命週期」；任務 4 |
| D6 | 實圖逐來源差異報告；只能接受有規格理由的變化 | 拓撲 delta「fixtures」；任務 5 |

## 背景（Context）

問題與目標見 proposal。實際觀察到的接點如下：

- `DXFImporter.convert_document()` 已接收 `material_specs`，目前在結果建立後呼叫 `recognize_result_material_specs()`；本案維持這個 downstream 材料責任，散線 geometry policy 不讀材料寬度清單。
- `_geometry_groups()` 依頂層 entity 建組並保留 root；`_merge_related_line_groups()` 對非 INSERT 的 LINE 使用端點接近連鎖分組，且具有現行來源／高程整合保護。
- 目前工作樹已有 `_prepare_waler_blocks()`／`_suppress_duplicate_block_lines()`，凍結 root 自身結果並優先處理重複 LINE；本案接在其保留來源之後。
- `_candidate_from_group()` 共用於多角色，支援平行邊及 `existing_centerline`；其長度差是 `max(50 mm, 5%)`，不是本案兩端各 5 mm。
- `_characterize_waler_candidate_envelope()`／`extract_waler_envelope_facts()` 擁有 envelope 與正交寬度事實；一般來源會檢查端部連接，僅把候選設為 parallel-pair 不足以通過正式 envelope 資格。
- `validation.build_review_items()` 可將沒有 member 的 source problems 建成 `member_id=None` ReviewItem；不需要為單線錯誤偽造 Waler。
- 專用人工正式化目前需要已有 repair-eligible Waler；來源只有錯誤項目時，可排除或修改來源後重辨識，不能宣稱既有人工工具一定可對任何孤線建立構件。
- 現有測試包含單線成功及 40 mm 外寬的頂層 LINE 外框。本案會改變其預期，不能為保持測試成功而暗中放寬新區間；非 LINE 來源則仍保留原測試語意。

現有主規格與目標有兩項明確差異：普通來源完整外框需端部證據；單一正式工程線原有自動相容性。本案用明確 scoped deltas 修改，不把新規則描述成已存在的行為。

## 目標與非目標（Goals / Non-Goals）

**目標**：規則可獨立測試、來源及失敗可追溯、順序與旋轉不影響判斷；只在已確認的新來源資格下產生與其他 Waler 共用的幾何 facts。

**非目標**：建立所有 member 的通用框架、重構 importer 全檔、重設圖塊來源資格、改人工工具 UI、將 recognition 細節帶入 Project／Solver。支撐的共用系統仍留待後續討論，不因本案函式可重用而自動接入。

## 決策（Decisions）

### D1：來源分流及候選範圍

新增 `dxf_import/waler_loose_line_recognition.py`，只接受不可變的 LINE geometry、來源識別、已允許的來源整合範圍及固定 recognition policy，回傳不可變 outcome；不把 Material Specs／其寬度 snapshot 當幾何政策輸入。Importer 負責角色／用途路由、保護資料、高程契約及結果轉接；純辨識器不讀檔、不操作 UI。

處理順序是原來源保護／原圖塊重複 LINE 略過、剩餘 active LINE 候選、既有其他來源路徑。既有獨立來源／人工 subject 不得因新幾何可成立而被自動重綁。來源整合是否允許，重用 `ElevationContext.can_consolidate()` 與既有 assembly／preserved-subject 邊界，不把 `SourceProtection` 的 suppression 保護直接等同「全部禁止工程整合」。兩者責任不同。

先以同 layer／usage／合法來源範圍建立搜尋集合；集合不是一支圍令。候選需逐對滿足門檻；不得以 A 接近 B、B 接近 C 推導 A 與 C 可跨 5 mm 或最大寬度整合。空間索引可以限制列舉成本，但不得只取最近 N 條或改 winner。固定寬度區間可限制橫向搜尋，不可變成連鎖合併半徑。major／detail 是完整候選與競爭分析的結果，不能在候選列舉前憑 corridor 位置或線長先吸收來源。

若來源自身的端板／完整拓撲可證明兩個分離構件，先保留分離範圍；其各自的頂層 LINE 候選仍須通過本案門檻。不能跨已證明的 components 找更寬外緣。未知且互相競爭的解釋則保留歧義。

拒絕方案：直接修改 `_merge_related_line_groups()` 的共用 50 mm 設定，會影響 Strut／Brace 及高程整合；使用整圖 transitive clustering 則容易跨構件吞線。

### D2：政策輸入與方向無關量測

在 DXF recognition 層建立獨立具名政策，可置於 `models.py` 的專用 immutable policy；名稱例為 `waler_loose_endpoint_alignment_mm=5.0`、`waler_loose_spacing_variation_mm=1.0`、`waler_loose_symmetry_error_mm=1.0`、`WALER_LOOSE_REASONABLE_WIDTH_MIN_MM=250.0`、`WALER_LOOSE_REASONABLE_WIDTH_MAX_MM=467.0`。不覆寫現有共用欄位，也不新增 UI 可調控制或 runtime margin。

250／467 本身就是散線 geometry candidate policy 的唯一寬度真相；300～417 mm 上下各 50 mm 只記錄初始選值依據，runtime 不由 Material Specs 推導。新增／刪除規格、空清單或 RC-only 不會改變區間或產生 unavailable-reference outcome。材料型號仍由原 downstream 路徑及其既有 cache／replay contract 決定，不增加材料 parser 或材料 snapshot 對幾何辨識的依賴。

對候選線方向正規化後，以兩者同向單位方向的角平分方向作共同 u 軸、n 作法向；此定義不依哪條線先出現，整體旋轉後仍幾何等價。方向近乎相反先反向，退化／近垂直不相容配對直接拒絕；原 2° 可作不改語意的初篩，最終資格由間距變化決定。

- 投影線端點到 u，排序為 `[s,e]`。比較 `abs(s1-s2)`、`abs(e1-e2)` 各 `<=5`，共同區間為 `[max(s1,s2), min(e1,e2)]`，須正長度。
- 在共同區間兩端，與兩條來源 supporting lines 求同 station 點，得到法向間距 d0、d1；拒絕 crossing，檢查 `abs(d1-d0)<=1`。
- 候選代表寬度仍使用已成立的 `_supporting_line_separation()` 對稱正交公式。固定 250～467 mm gate 與後續 `source_width` 消費同一值，不以斜端板長或有限 segment 距離替代；寬度 gate 只篩選 outer-rail pair，不要求內部鏡射線間距也達 250 mm。
- 每個 canonical axis／outer-rail hypothesis 固定其 u-axis 及 principal interval `I=[max(s1,s2), min(e1,e2)]`。所有額外 supporting major lines 的方向須相容、各自的 start 與 I 起點差 `<=5`、end 與 I 終點差 `<=5`，並有正長有效共同區間及原最小長度資格。不能改用各支持線的小段 overlap、80%／90% coverage 或原 5% 長度規則。
- 對稱軸平行於 u；所有 eligible edges 的 supporting-line 鏡射關係皆在完整 I 兩端檢查，法向誤差最大值 `<=1`，不因某條短線縮短 I。最多 5 mm 的端部錯位只屬資格／量測參考，不延長或改寫原始來源線。20 m 外緣中間只有 1 m 的短線不能增加 major-line support；它若符合另一個較短主要候選，仍須先參與該候選及競爭，否則也只能在 winner 後評估細部歸屬。
- 門檻比較保留未取整的實測值；數值正規化沿現有 `1e-6 mm` 的幾何等價用途，不拿它擴張 5／1／1 mm 的驗收邊界。

拒絕方案：只用中點／只比總長會漏掉兩端張開與整段錯位；用每個材料標準值的 ±1 mm 區間會違反固定寬鬆政策；材料 min／max 動態推導會使相同幾何因材料表編輯而改變來源資格。

### D3：候選對稱、支持數與最寬決策

先列舉全部 qualified major-line pair candidates；每對外緣的角平分中線提供 canonical symmetry-axis hypothesis。對每個 hypothesis 先按 D2 建立完整縱向合格的 distinct geometric supporting-line set；完全重合、只因來源重複表示的 LINE 合併計一次，所有 handles 保留 provenance。單線不能只因短或靠中心先定為細部；是否計入本 hypothesis 的長線支持與是否參與另一個主要候選是兩件事。

**匹配 graph**：數值正規化後與 canonical axis 重合的 eligible line 進 axis-line set，不參與 left-right graph；1 mm 是鏡射誤差，不另建立 axis band。其餘線依完整 I 內側別分 left／right，跨軸但不重合者不充當單側支持。只有雙方均有完整縱向資格、完整 I 的 mirror error `<=1.0 mm`、且 source／integration gates 相容，才建立 eligible edge。求完整 graph 的 **maximum-cardinality one-to-one matching**，不採 first-match 或 greedy nearest；計算支持數固定為 `2 * matched_pair_count + eligible_axis_line_count`。兩外緣加至少一條額外合格軸上線，或兩組 matched pairs 才有 reliable multi-line symmetry；兩線只走最寬 tier。

**同基數多解**：不能只取得任意一個 maximum matching 就繼續。對同一 canonical axis 的所有 maximum matchings，正規化並比較以下 engineering tuple：supported distinct geometric line set、selected outer rails、major-line ownership、internal-detail ownership、remaining／unassigned principal-line set、downstream competition facts。這些是只讀的完整候選／競爭解析結果投影，不是提前吸收來源；raw pairing edges 本身不列入 tuple。所有 tuple 相同才合併為同一 engineering outcome；任一欄不同就回傳 `WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS`，即使 cardinality 或外緣相同。不得加上總 mirror error 最小、closest material、來源排序或浮點偶然次序作 tie-break，也不得將 pairing ambiguity 當成沒有 symmetry 而降到最寬。

外緣仍取同軸、固定寬度內的最外成對 rails，並以其 canonical 中軸及完整 I 重驗資格；同一組外緣只是正規化必要條件之一，不能取代上述完整 tuple 比較。不同初始 hypothesis 可在所有工程 facts 相同時合併。最高支持數只有一個 normalized engineering outcome 時選它；不同軸同支持數仍 ambiguous。完全無 reliable symmetry 時才取唯一最大實測正交寬度；最寬平手不同位置且無法分離則 ambiguous，排名等價只用數值精度，不新增 1 mm 平手帶。

**competition 必須先於 detail absorption**：先建立全部主要配對、全部 reliable symmetry hypotheses／matching outcomes、candidate competition graph／sets，再解析 winner／ambiguity，最後才決定細部歸屬。爭用主要來源或實體範圍重疊而無法唯一分配的候選保持在 competition set；不同、可唯一分離的集合可各自產生一支圍令。未完成競爭分析不能以暫時 winner、corridor 位置、較短或來源順序先消耗任何 LINE。

最終來源角色至少區分 outer rails、normalized symmetry outcome 實際支持的 eligible major lines、source-direct evidence 連接兩側的 end plate／detail，以及不再參與其他 valid／competing major candidate 且符合既有 ownership 規則的其他 interior source。前三者仍須保留正確 provenance／競爭事實；不能把 supported major lines 先降為 detail 來隱藏競爭。外側／未歸屬線留給其他獨立候選或錯誤來源。無法唯一分配就保留 blocker，不用 Strut 端點反向決勝。

**計算策略**：實作可使用任何能求完整 maximum cardinality 並證明所有 normalized maximum outcomes 是否等價的方法，不必暴力列舉每種 pairing；但不能只抽樣、只看第一個 matching 或以候選數上限省略可能改變 ownership 的解。matching 的表示可以不同，support_count 與工程結果必須 deterministic。

驗收樣例固定 axis 0、外緣 -175／175 mm，內線 `left=-100.0,-100.7`、`right=99.8,100.5`：全部內線皆有四條 eligible edges，內線最大匹配為兩組；若全部 engineering tuple 相同則合併，總支持數六。改為 right 只有 `100.0` 時，最大匹配支持不同 left set，即使外緣相同也須 pairing ambiguity。另以 right=`99.0,100.5` 驗證 greedy nearest 會錯失 cardinality 的反例。每個樣例的線皆須先通過 D2 的完整縱向資格。

拒絕方案：全局 min/max、每對平行線都當可靠對稱、只驗中點／局部 coverage、任意 maximum matching、最小 mirror-error 次排名、winner-first greedy absorption 都不能滿足本契約。

### D4：共同外緣 facts 與拓撲責任

純 outcome 至少包含 status、已選有限 rails、eligible supporting-line set／完整縱向量測、matched_pair_count／axis-line count／support_count、canonical axis、normalized engineering tuple、主要／細部／剩餘原始 handles、代表寬度與失敗 evidence。只有 competition 及 ownership 解析後才由小型 adapter 建 `_Candidate`／`WalerEnvelopeFacts`；pairing ambiguity 不可先產生 formal winner。成功方法／provenance 可標記 `loose_line_symmetry` 或 `loose_line_widest`。不對所有角色擴大 `qualified_exterior_faces` 的使用權；只讓已由專用 recognizer 通過 gate 的 outcome 提供此資格。

`_characterize_waler_candidate_envelope()` 必須接受已證明的散線 facts，而不是再用舊「無端板即 unresolved」覆蓋；之後量寬、接觸面、Strut／Brace endpoints 及 diagnostics 使用同一 facts。正式接觸面仍是 member-facing outer rail，對稱／中間軸僅是 provisional geometry。無封口結果不含虛擬端板，也不能向前影響已完成的圖塊 duplicate-LINE suppression。

對頂層 LINE，新資格是各種舊自動 fallback 的前置邊界；完整 closed／合法 topology evidence仍保留來源分離及 tier authority，不能以新局部候選覆蓋高層 ambiguity。已通過本案門檻而僅缺封口時，不呼叫 topology recovery 製造端板，直接用新 provenance 進共同 envelope contract。root／POLYLINE 的原復原規則及 closure 5 mm 完全不變。

source_width 的唯一真相是共同 envelope facts；材料唯一匹配的唯一真相是既有 `recognize_result_material_specs()`；正式幾何唯一真相是現行 finalization／合法人工正式化 outcome。禁止另外保存一份「材料推定外緣」或由 UI 重算外緣。

### D5：來源錯誤、人工操作及相容性

本入口對失敗來源回傳 source error，而不是給 `_candidate_from_group()` 再嘗試 `existing_centerline`。連成一段的共線鏈但沒有第二側亦同。Importer 以現有 recognition failure／engineering-line failure 通路建立 source-level problem，新增精確原因如 missing partner、endpoint mismatch、spacing drift、symmetry pairing ambiguity 或其他 competition ambiguity；不新增材料參考缺失錯誤。重用 `build_problem_records()`／`build_review_items()` 及來源幾何定位；不偽造正式 W*。

只對既有人工正式化可識別的 exact identity 重播其 decision；其原權限、原子提交及 diagnostic disposition 不變。取消自動單線不刪除既有 manual authority，也不賦予任意 source-only item 人工正式化資格。使用者可以排除來源或修改 DXF 後重新辨識；未解錯誤持續阻擋完成。

Workflow 的 loose-line geometry cache eligibility 使用 recognition policy／version、5／1／1 mm、固定 250／467 mm 及其他真正影響 source eligibility／geometry outcome 的既有輸入；可使用原 signature／cache metadata 通路，無標記的舊 automatic cache 視為不相容。不得新增 normalized Material Specs width set／snapshot 或 runtime margin 到 geometry policy／cache identity，也不因材料集合變動本身另建必然使 geometry candidate 失效的契約。Material Specs 對既有 downstream material recognition 的 cache／replay 影響照舊，本案不新增第二套材料失效政策。不能只因 fingerprint 相同就重用已取消的單線結果。需要重建時依現行 identity 及 confirmation 契約處理：相同 exact identity 的有效人工資料保留，改變的來源集合留待確認，不能按 W* 名稱、座標或最大重疊猜配。

同時已有多份獨立高程／人工 subject 的 LINE 依既有 source integration contract 保留或報衝突，不創建新 identity 系統。完成 Project 的 Open／Save 不重辨識、不改 rows／results；只有明確執行辨識時套用新政策。既有 Review／Project schema 版本不變。

### D6：驗證與實圖差異分類

後續 apply 階段新增純幾何測試，使用來源排序／反向／旋轉／平移不變性及 5／1／1 mm 的等號、略內、略外案例。覆蓋完整長線／20 m 中間 1 m 短線、support 端點 5／5.001 mm、maximum-cardinality 多邊匹配、等價多解／不同支持或 ownership 的歧義、六線加旁線、不同軸競爭、唯一最寬／平手、兩支獨立、competition-before-detail、鏈式反例及單線／殘線／端板。固定 250／467 的等號、區間外及材料新增／刪除／空集合／RC-only 都須驗證幾何政策不變；不因本輪 planning 收斂實際執行這些 production tests。

測試接觸面與生命週期，不只測 winner：新來源成功但支撐側未知仍阻擋；材料 370 mm 來源成立但型號不自動亂配；source handles／內部細部／未配對殘線皆存在；人工排除／還原／Pause Resume／舊 cache 及有效 manual replay 正確。

使用 `tests/sample_dxf_assets.py` 五份固定實圖建立逐 exact-source before／after 報告。分類：新合格無封口 LINE、舊單線改錯誤、新 gate 拒絕、對稱／最寬改選、來源整合映射變動、純下游連接影響、不應變動來源。所有預期差異必須有新 spec 規則與實測 evidence，不能以最終 member count 相同當通過。非 LINE、原圖塊 suppression、原拓撲算法或 unrelated geometry 的額外變化須停止回報。

既有 `test_existing_centerline_waler_is_preserved` 對新 top-level LINE 的成功預期改成明確 failure assertion；其他測試若以單線 Waler 作前置資料但目的不是單線政策，改用有效寬度雙外緣或明確合法人工 fixture，保留原來要測的 connection／Review assertion。不能刪測試、略過或降低原工程 assertion。

## Architecture Alignment

本案沿用現有架構。純辨識模組屬 DXF recognition，資料型別與政策屬 DXF models，基礎投影可重用 geometry；Importer 擁有 source routing 與 adapter，Workflow 擁有 staged state／cache／manual replay，Presentation 只顯示既有 problem／ReviewItem。

依賴保持 `Presentation → Workflow → Importer → pure recognition → models/geometry`；散線 geometry recognizer 不因本案新增對材料 parser／Material Specs 的依賴，也不反向依賴 GUI／application workflow／Infrastructure。原 downstream 材料辨識及其既有依賴維持。Algorithms、SolverInputBuilder 與 ProjectDataModel 不解讀新 provenance。

## 風險與取捨（Risks / Trade-offs）

- **固定寬鬆區間可能接受實際不相關但同長的線** → 完整縱向支持、最大基數匹配／多解正規化、對稱優先、來源隔離及競爭先於細部吸收；承認幾何證據的上限，不增加未確認的材料厚度規則。
- **新門檻使舊圖／單線示意圖增加錯誤** → 明列 breaking change，逐來源報告；保留人工排除與既有人工正式化，不暗設回退開關。
- **斜端或長度不同的真實圍令不能過 5 mm** → 按已確認政策留待人工；不借 5%／50 mm 放寬。其他來源路徑不受影響。
- **大量同長散線造成候選數增加** → 同 layer／usage／合法來源與縱向範圍索引縮小搜尋；不得以 beam width、random seed 或近鄰數量截斷語意。
- **重新分組改變 replay identity** → 保留 exact handles 映射與原保護邊界；不猜配，必要時待確認。
- **工作樹已有其他變更** → 以目前內容作 baseline，實作限對應接點；不得 reset、覆寫或清理其他變更。

## 部署與回復（Migration Plan）

規劃階段只新增此 change artifacts。後續實作先通過純規則測試，再接 production routing，最後做五份實圖、來源生命週期及 boundary regression。無新 schema／依賴，不執行 Project migration；已完成檔案保持可讀寫。

部署後重新辨識依新政策生成 outcome，舊 automatic cache 不兼容；有效人工 state 沿原契約重驗。若需回復程式版本，只回復本案實作及其 runtime cache 政策，不改原始 DXF、不逆向改寫使用者 Project。沒有未決產品問題；資料結構命名及索引實作可在不改此設計語意下調整。
