# Tasks

## 實作前閱讀

- **Group 1**：讀[proposal.md](proposal.md)「不變事項／Out of Scope」、[design.md](design.md) Context與D6，以及spec R3的「無效超集合不得刪除合法子視窗」。先固定舊失敗與不可改邊界。
- **Group 2**：讀design D1–D3及spec「斜線末端使大視窗超界」「Normal windows存在多個合法解」。只改valid-window列舉與maximality順序。
- **Group 3**：讀design D4–D5及spec「25 mm等號與1 ULP邊界」「順序及方向不影響視窗集合」「Nested Block世界座標」。
- **Group 4**：讀design D6及spec「恢復Track不跳過後段規則」。Track、pair及Body變化必須逐筆歸因，不能用formal數量代替。
- **Group 5–6**：讀proposal驗收範圍、design D2效能界線／D6停止條件；B2 principal-support與Body selection仍為Out of Scope。
- **Group 7**：重新閱讀全部proposal／delta spec／design，確認長期文件與OpenSpec驗證沒有擴張scope。

## 1. 固定現況與失敗證據

- [x] 1.1 以目前正式Y05第三層資料重現181D、18AD、15A5、19D1、18B1、18AF、19D5、19D7的H1問題，保存每個root的missing outer source、第一端點span、完整endpoint span、原Tracks／pairs／Bodies及diagnostics ledger；驗證8支皆為無效超集合先刪合法子視窗，且不修改DXF、fixture或golden。
- [x] 1.2 在`tests/test_corner_brace_recognition_evidence.py`或最接近的focused module加入最小失敗案例，分別覆蓋25mm附近短平行線及約1.779°斜線末端超界；以舊實作確認合法singleton／子視窗確實遺失，再保留測試作為實作驗收。
- [x] 1.3 建立test-only小集合exhaustive oracle，依完整finite endpoint、既有方向及25mm規則列出全部inclusion-maximal valid sets；用`0／20／40`、短support與斜線案例驗證oracle，不得將power-set邏輯帶入production。

## 2. 實作完整finite window列舉

- [x] 2.1 在`dxf_import/corner_brace_recognition.py`加入private finite normal-envelope與corridor event列舉helper，使用每條source兩個world endpoints建立`[lo, hi]`，並以`lo`／`hi-25.0`事件產生去重member sets；focused tests須證明合法singleton及多member子視窗都可被列舉。
- [x] 2.2 對每個候選沿用既有eligible direction sources及deterministic representative，再以representative normal重新投影全部endpoints；只有完整spread`<=25.0 mm`者建立private valid-window record，測試證明第一端點合法但另一端超界的集合沒有validity。
- [x] 2.3 將set maximality移到valid-window records之後，且只允許同一final frame中的valid strict superset移除subset；測試驗證無效超集合不能刪合法集合、`{0,20}`與`{20,40}`同時保留、合法`{0,20}`可移除同frame的`{0}`。
- [x] 2.4 將valid maximal records接回既有`CornerBraceRailTrackEvidence`建立、identity map及sorted output；比較修改前後未受影響案例的fragments、supporting line、direction／normal、normal offsets、merged intervals及IDs，確認沒有新增public model、cache或fallback旗標。

## 3. 完成數值、順序與transform邊界

- [x] 3.1 加入`math.nextafter(25.0, 0.0)`、`25.0`及`math.nextafter(25.0, math.inf)`完整endpoint spread測試，驗證前兩者合法、後者拒絕；搜尋production diff確認未新增spread epsilon、rounding、quantization或座標量級補償。
- [x] 3.2 加入方向`2°`既有邊界、短於100mm member加入已成立seed、正反向線及source permutation測試；比較valid sets、Track identities與ordering，確認100mm seed及2°政策沒有被重新定義。
- [x] 3.3 加入旋轉、平移及nested Block transform後的world-coordinate案例，分別建立完整spread等於25mm與大於25mm的集合；驗證結果只依world finite endpoints，不依local座標、transform深度或root identity。
- [x] 3.4 對小型deterministic與固定seed隨機集合，比較production event列舉和test-only exhaustive oracle的maximal valid member sets；任何漏列或多列都須先修正，不得降低oracle assertion。

## 4. 驗證Track後段契約沒有被改寫

- [x] 4.1 建立Track→pair→raw Body focused案例，證明恢復Track只增加既有gates可觀察的hypothesis，width、coverage、visible-length、relationship及Body selection仍按原規則執行；不得為恢復Track增加優先權。
- [x] 4.2 比較修改前後未受影響roots的physical supports、Tracks、pairs、raw／structured Bodies、Terminal inputs、Ownership inputs／winner、relationships及diagnostics；除合法window恢復造成的automatic差異外必須逐欄相同。
- [x] 4.3 執行focused suites：`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_recognition_evidence tests.test_corner_brace_canonical_core tests.test_corner_brace_visible_support_geometry tests.test_corner_brace_visible_body_admission -v`，所有失敗須定位到本change或已保存的前置基線，不得刪測試或降低assertion。

## 5. Y05 H1與全檔差異驗收

- [x] 5.1 重跑8個H1 roots，逐筆證明原missing outer source出現在完整endpoint spread`<=25.0 mm`的RailTrack，兩側outer Tracks可形成約350mm的pair／Body evidence；保存Track IDs、member sources、full-endpoint proof及downstream結果，不要求B1把Body選成formal。
- [x] 5.2 對16個H350 roots建立修改前後ledger，列出全部新增／移除Tracks、pairs、raw Bodies、structured evidence、admission、Terminal、Ownership、selected／formal／unresolved及diagnostics；每個新增Track都須有valid finite-window proof，每個消失項都須有明確等價或拒絕原因。
- [x] 5.3 對Y05第三層全部CornerBrace roots比較同一層級證據，確認沒有完整spread`>25.0 mm`的members被合併、沒有原合法Track消失、raw provenance及diagnostic owner／handles／ordering保留；任何需要principal-support或selection新規則才能解釋的差異保持unresolved並留給B2。
- [x] 5.4 驗證既有60支H300 formal CornerBraces的Body signature、centerline、width、Terminal、Ownership、Waler／Strut relationship及formal identity不變；若新增合法hypothesis使正式結果改變，先逐root判定是否暴露既有多解，不能用H300／H350或handle特例壓回舊結果。

## 6. Scope、回歸與效能驗收

- [x] 6.1 回歸manual／elevation／protected／pending／excluded、source exclusion／restore、compound／多Body roots及Y29 CornerBrace fixtures，驗證route、authority、人工target、persistence及completion blocker政策不變。
- [x] 6.2 量測修改前後每seed的sources、events、candidate member sets、valid records及RailTracks，證明production每seed候選不超過`2n`個event sets再去重，且沒有power-set、全圖scan、persistent cache或cross-operation state。
- [x] 6.3 以相同process、warm-up及至少5次量測比較Y05完整recognition與RailTrack／pair／Body各stage時間，分開回報builder額外成本及新增合法hypotheses造成的downstream成本；若中位數退化超出量測雜訊，定位具體root與stage後停止宣稱效能通過，不以刪合法候選換速度。
- [x] 6.4 執行CornerBrace相關擴大回歸及boundary tests：`.\.venv\Scripts\python.exe -m unittest tests.test_corner_brace_tolerant_support tests.test_corner_brace_review_compatibility tests.test_dxf_corner_brace_occluded_recognition tests.test_dxf_corner_brace_end_plate_ownership tests.test_corner_brace_canonical_diagnostics tests.test_dxf_module_boundaries -v`；確認tolerant support、Terminal／Ownership、diagnostics及架構邊界未被B1改變。
- [x] 6.5 執行完整test suite：`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`，保存結果並確認沒有本change新增失敗；若working tree既有失敗，須以實作前同指令基線逐項證明無關，不能直接忽略。

## 7. 長期文件與OpenSpec最終驗證

- [x] 7.1 在implementation與回歸完成後，只更新`docs/ARCHITECTURE.md`中CornerBrace canonical RailTrack的長期描述，記錄完整finite endpoint validity先於maximality；確認`docs/DOMAIN.md`、`docs/SOLVER.md`及`docs/WORKFLOW.md`沒有本change新增truth而不修改。
- [x] 7.2 執行`openspec validate preserve-valid-corner-brace-railtrack-subwindows --type change --strict`，逐項對照proposal In／Out of Scope、design D1–D6與delta spec全部scenarios；確認沒有B2 Body selection、25mm epsilon、schema、DXF／golden／corpus或Solver變更。
- [x] 7.3 使用`$openspec-verify-change`完成implementation verification，核對所有tasks、focused／full regression、Y05 H1與全檔ledger、效能資料及Architecture更新；任何漏列valid window、超界合併、未解正式差異或未定位效能退化都必須保持change未完成，不得直接archive。
