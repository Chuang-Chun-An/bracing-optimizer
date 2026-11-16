# Y05 第三層角撐辨識診斷

來源：`assets/sample_dxf/Y05第三層支撐平面圖.dxf`。使用目前程式與預設圖層完整執行 `DXFImporter.convert`，未修改來源 DXF、辨識程式或工程門檻。這是全新匯入的重現，不是使用者目前 Review session 的快照。

## 補充核對：中央 60 個來源也各有三組本體候選

使用者指出原本只測主要對角本體不足以排除多候選問題。補充對每個來源的全部 RailTrack body hypotheses 與所有 10 個 Waler、21 個 Strut 的有限交點進行核對，結果如下：

- 60 個來源各產生 3 組 body，總計 180 組；每個來源的 body selection 都返回三組、`ambiguous=False`。程式將它們視為不共用 fragments 的唯一可分割集合，並非只留下主要對角本體。
- 每個來源的主要對角 body 寬約 300 mm，兩軌各長約 1394.5 mm。
- 另外兩個 body 分別為水平、垂直，寬約 475 mm，兩軌約長 12 mm 與 62 mm，來源是端部細節。
- 保持原暫用圍令軸線時，60 個來源各有零組合法 body／relationship。
- 固定採用前述來源外緣時，60 個來源各恰有一組合法 body／relationship；另外兩組短軌無法同時連接有限 Waler 與 Strut，沒有多組合法 relationship 的情形。
- 以相同 180 組 body 與替換後的圍令工程線，直接執行現有 `_refine_corner_brace_axis_intersections`，保留 60 個對角候選，但同時產生 **120 筆 `CORNER_BRACE_RELATIONSHIP_UNRESOLVED` error**，每個來源恰有兩筆；`multiple_hard_valid_relationships` 為零筆。

因此必須修正先前診斷容易造成的印象：**中央 60 個來源除了圍令接觸面問題，也有端板／短軌被列為額外角撐本體的問題。只修圍令不足以讓 Review 完成。** 這與另外 16 個來源的競爭型本體多解是不同的失敗路徑。

此測試固定每支圍令一條工程線，不能證明尚未成立的圍令接觸面本身已消歧；它是既有角撐本體與關聯階段的受控診斷，不是完整匯入成功紀錄。

補充證據：`uniqueness_probe.json`、`refinement_probe.json`；腳本 `../check_y05_third_corner_uniqueness.py`、`../check_y05_third_refinement.py`。

## 重現結果

- 正式圍令 10、支撐 21、角撐 0。
- `S-BEAM` 已正確分類為 `corner_brace`，圖層設定確實生效。
- `S-BEAM` modelspace 有 313 個圖元：156 LINE、143 INSERT、14 HATCH。
- 143 個 INSERT 中，76 個名稱為角撐，67 個為 `M_L-角度／角鋼拉桿-L-75x75x9`。名稱僅用於診斷分群，不能作正式辨識依據。
- 全部角撐來源診斷都來自 `S-BEAM`。

## 60 個角撐來源：圍令接觸面未成立，造成延伸與 coverage 失敗

中央上圍令來源 `1272`（W9）與下圍令來源 `12E6`（W10）均回報 `WALER_ENVELOPE_AMBIGUOUS`／`AMBIGUOUS_INNER_LINE`。來源包含多條平行外緣與內部線，尚未證明唯一完整外框，不能把目前軸線當成正式接觸面。

目前 W9 軸線 y = 8179 mm，W10 軸線 y = -23693 mm。60 個來源都能取得 300 mm 的對角本體，但在現行軸線下：

| 位置 | 來源數 | 圍令端所需延伸 | 每軌 coverage | 失敗原因 |
| --- | ---: | ---: | ---: | --- |
| 中央上方 | 30 | 649.810 mm | 57.766% | 延伸超過 600 mm |
| 中央下方 | 30 | 1235.295 mm | 46.488% | 延伸超過 600 mm，coverage 低於 50% |

正式流程先用 observed station ±600 mm 限制交點候選，所以這些來源回報 `assessment_count=0`，尚未建立正式 relationship assessment。上述數值是在診斷腳本中，另以目前結果的有限 Waler／Strut 軸線計算得出。

### 保持門檻不變的離線對照

來源幾何實際存在中央上方 y = 7972 mm、中央下方 y = -23072 mm 的有限外緣，方向朝向相關支撐。在離線副本用這兩條外緣取代暫用圍令軸線，保持 body、Strut、600 mm 延伸上限、50% coverage 下限及其他 assessment 規則不變：

- 60／60 個來源的該組 body／relationship assessment 通過。
- 圍令端延伸均約 357.068 mm，支撐端約 369.752 mm。
- 每軌 coverage 均約 65.744%。

這證明應優先修正圍令外框／接觸面辨識，而不是放寬角撐工程門檻。此對照只驗證這 60 組本體與關係的幾何資格，尚未執行正式候選唯一性、整體關聯與 Review 完成驗證，也未把外緣選擇寫入正式程式。

## 16 個角撐來源：本體多解

這 16 個來源回報 `CORNER_BRACE_BODY_UNRESOLVED`，原因為 `multiple_body_hypotheses`。圖塊包含本體、接頭、端板及細部線；目前 RailTrack 列舉會形成多組寬度合格、互相競爭的假設，無法得到唯一集合。

例如 `15A5` 的原始匯入訊息列出 13 組 body hypotheses。保留的證據中包含僅長 12 mm 的短軌與約 475 mm 間距的端部細節組合；它們不應只因寬度合格就被視為一支完整角撐。這類來源需要獨立處理本體幾何消歧，僅修正圍令不能解決目前的 body ambiguity。

## 額外來源問題

`S-BEAM` 同時放置角鋼拉桿、零散細節與其他線組。67 個角鋼拉桿來源也進入角撐辨識，例如 `20DF` 回報 body 零解。這些額外錯誤不等於又有 67 支工程角撐失敗，不能用 Review 問題列數作為真實角撐數量。

## 建議處理順序

1. 以 exact source 幾何證據修正中央兩段圍令的完整外框與接觸面辨識，避免使用未正式化軸線推導角撐關係。
2. 同時處理中央 60 個來源的端板／短軌額外 body，以及另外 16 個複雜角撐圖塊的競爭型本體消歧，補上回歸案例，維持既有寬度、延伸、coverage 與有限交點規則。
3. 釐清同圖層角鋼拉桿／細節來源的處理政策，不能只按 block 名稱自動忽略。
4. 完整重跑匯入、角撐關聯、Review 與相關既有回歸測試。

## 證據檔

- `report.json`：完整重現的訊息、body 與 assessment 清冊。
- `measurements.json`：60 組來源在目前暫用軸線下的離線測量。
- `contact_face_probe.json`：相同 60 組來源改用來源外緣的離線對照。
- `s_beam.png`：S-BEAM 來源（紅）、圍令來源（黑）、目前圍令軸線（藍）與支撐底稿（灰）。
- `../diagnose_y05_third_corner.py`、`../measure_y05_third_corner.py`、`../probe_y05_third_contact_faces.py`：重現與測量腳本。
