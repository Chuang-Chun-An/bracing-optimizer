# 技術設計：模板專用安全證明，保存可靠本體與獨立性

## 閱讀導航

- **P0 現在必讀**：[proposal](proposal.md)後閱讀D1完整本體集合、D2獨立性、D3誤差資格及D5失敗分流。
- **P1 實作前閱讀**：有限來源consumer讀D4；來源檢查／人工／生命週期讀D6；所有階段驗收讀D7及[tasks](tasks.md)。
- **P2 需要時再讀／可先跳過**：未變的端板resolver、B1完整列舉及G2雙分數實作。它們保持既有契約，並非本案重新選演算法。

## 方案摘要

本案沿用DXF recognition operation及既有source／support audit邊界。保持一般完整辨識，另由模板專用入口檢查第一次完整幾何清冊，證明全部可靠本體組與獨立性／誤差資格，保存為同definition的一份完整集合。後續完整對回自己的來源及必要條件後，各組保留cuts並走當地連接，不重做已省略的本體搜尋／共同Ownership。模板證明不足只拒絕新加速，不改一般分組、排名或完整路徑結果。

本體存在、可重用資格、當地工程成立是三件不同事；同一組有Body並不保證有formal，沒有當地關係也不能刪掉可靠Body。獨立性表示來源／端部沒有跨組影響，不是首支Ownership成功或只餵一支給classifier。

```text
first complete source ledger
  --> all body units + unassigned / cross-unit evidence
  --> reliable bodies + independence + bounded geometry
  --> one operation-local definition collection

current root scope --> own supports + independent audit
  --> bind ALL units + retained source / cut witnesses
  --> validate collection applicability
       | insufficient           | applicable
       v                        v
    original full route       per-unit current relationship / gates
    once, no partial reuse       | success            | failure
                                 v                    v
                               formal              body + blocker
```

Qualification須與當地gate分開；corrupt來源／foreign owner／依賴漂移從任意階段abort，不走上圖正常miss。

## 決策對照

| Decision | 規格 | 任務 |
|---|---|---|
| D1 模板專用完整清冊／可靠集合，與一般分組分離 | 模板T1／T2／T4、G1／G2 | A2、B1–B3、C1／C3、F1／F3 |
| D2 首次獨立性與當地重綁 | 模板T8、G3、ownership前四項 | A2、B2、C1、D2 |
| D3 既有誤差的保守資格 | 模板T7 | A2／A3、B3、C1、F1–F4 |
| D4 finite sources與cuts保留 | 模板T3／T4／T8、core R5–R8、visible R4 | C2、D1／D2、E1 |
| D5 三類失敗與原子性 | 模板T2／T5、scope R5／R6 | C3、D3／D4 |
| D6 來源檢查、診斷與人工 | 模板T6、G3–G5、visible R7／R9 | E1–E4 |
| D7 正確性與效能分開驗收 | 模板T7、core R9、G5 | A1／A4、F1–F4、G1–G3 |

## 目前程式與調查限制

- corner_brace_body_selection.py 的 independent_source_component 路徑已檢查完整來源分區、local body與完整ledger對應、hull分離及跨Track依賴；但入口仍可能因全部admission失敗提前停止。principal路徑的當地admitted winner不能單獨作跨位置完整本體證明。
- corner_brace_block_body_templates.py 明確只收一個單位／retained winner；後續只建一個template Body。須擴為完整集合，不是把現有一支模板套在多本體root。
- activation仍無條件經完整finite Ownership adapter，且當地失敗可能full retry／撤銷generation；finite adapter同時包含需保留的pieces／cuts。
- recognition.py的工程線選項依boundary順序編line IDs；省略cuts已證實會改選項，因此本次保留。
- Importer._validate_one_model_per_source尚不能只靠recognition_method分辨可信單位；必要修改限當次單位證據consumer，不改其他角色多模型政策。

2026-12-06已核准將一般principal分組缺口移出本案：嚴格清冊guard會拒絕目前可正常辨識的18B0；僅用候選圖相連又無法排除細節接線A／B反例。這兩個控制用來約束模板發布，不能回寫為一般G2的新前置條件。一般缺口仍存在，後續另處理；18B0類端板假設辨別另立change，本次不新增演算法或產品規則。

Read-only結果：兩個真正獨立端板組的整組／分組outlines、支持、保留與component語意相同；實際雙本體來源的24條線／6個幾何假設可分兩組及4個cross-unit組合。兩組的全部參與子集、平移／0／37／90／180度控制保持無跨組Ownership依賴。大平移曾使supports由24變20而raw單位索引不變，證明不能複製首支支持數或IDs。

共享端板反例能得到same_plate_multiple_hosts，但未通過獨立單位證明，不是「已證明獨立組仍須共同重算」的反例。另一方面，細節線相接的兩套本體與0.555562mm短線反例確實否定原模板資格。這些是隔離控制，不是新集合或省略路徑已實作；Stage A需固定實際版本重現及落盤。

## D1 模板專用完整清冊先於可重用本體資格

首次保留原完整canonical enumeration與完整geometry／admission ledger。模板專用證明入口須能檢查未admitted hypotheses與未歸屬來源，不能因全部admission失敗就略過純幾何清冊；一般consumer與當地admission／G2排名保持目前行為。優先沿既有independent_source_component充分證據，不新建全域拓樸框架，也不把新證明結果用來重分一般完整路徑的單位。

在模板資格內，只有同組主支持、有限範圍及替代解釋關係均可證明時，才可把多個hypotheses視為一支的候選族；share一條線、raw接觸、單一中央截面、候選相連的傳遞鏈及原principal winner都不能單獨授權重用。完整清冊另有可能成立的獨立有限本體時，須證明全部組，否則拒絕新模板，不能發布A-only集合。本案不修原principal如何把B收為落選的一般缺口，也不藉這份證明更改既有disposition。

可用既有hard gates的必要條件排除「永遠不可能admitted」對模板資格的影響：若width=w，D>=3w，而任一側visible必須>0.5(D−600)，則每側全部實際有限union皆<=0.5(3w−600)者不可能通過。此推導只作完整性證明的安全反證，保留原Body／admission真值及來源，不另設工程gate、不計gap、不用當地D／關係失敗代替它。未通過此篩查以外的候選仍須解釋，不能全部稱端板。

每組可靠Body可由純幾何唯一證據，或完整候選族與保守量測界限確定；沒有當地admission者不能猜winner。首版可採保守窄資格：扣除具有必要反證的永久不合格候選及已證明cross-unit組合後，每組恰有一個可能Body；無法證明多個候選只是同一本體時直接miss，不必在本案建立通用候選族分類器。完整路徑仍原G2排名、分數及1e-6mm精度。模板證明失敗不能變成一般工程blocker，也不能聲稱已修復一般分組缺口。

18B0調查的31個Body中，有10個未直接共用主支持、又不能只用雙側永久短反證排除的組合；部分落在端板候選輪廓內，部分跨兩端，現有證據尚非唯一通用附屬證明。視覺端板解釋不授權新增端板規則。無完整證明時保留目前完整辨識、原G2選中本體及Ownership／來源／diagnostics；這是正常新加速資格miss，不撤銷既有本體模板能力、不列為本案必修失敗。該31／10來自已捕捉WCS重建的隔離fixture，不能當本輪正式DXF或通用qualification門檻。

集合記錄全部單位與未歸屬／cross-unit來源、每組本體／selected witnesses、獨立性／誤差依據及definition generation。第一版all-or-none：任何組沒有可靠Body或證據未知，整root不發布／採用集合，不先重用A再讓B完整重找。完整raw及legacy／canonical scope route不變。

## D2 獨立性證據屬首次分析結果

先完整調查所有潛在本體組，而非只對當地成功組跑一次Ownership後說其他不存在。正式Ownership輸入仍遵守原admission與active集合；純幾何依賴調查可以覆蓋未admitted組，但不賦予它formal宿主權限。

採保守充分證據：完整有限來源分區與raw／leaf索引、各組本體與全ledger對應、無跨單位Track／未知連續依賴、來源區域分離，以及selected／same-rail continuation／cuts／contour／outline／包含／共板／互斥／循環的依賴覆蓋。Hull只作區域隔離／反證，不替代原端板polygon全長包含。

第一次可以使用完整來源圖核對證據依賴是否全落在各組／已說明的未歸屬來源，保存最小來源索引及隔離理由，不保存可搬用的polygon／graph／Ownership winner。真正獨立的集合不要求每次共同重算；有依賴、未知部分或不穩定數值邊界者保留完整路徑，不將接觸或gap變成分組工程規則。

當地資格重驗保存的來源分區、依賴覆蓋及隔離條件是否仍成立：使用自己的WCS supports、leaf bijection、effective style、正gap與既有數值規則；必要時對區域／關鍵有限關係做保守直接檢查，不能完整建contour圖來證明省略。不能唯一確認即正常miss，不改epsilon。不同owner／高程／activity或內容漂移不能沿用證據。

## D3 保持0.5／12mm並在採用前證明資格

既有誤差是總驗收界限，不是新工程容差。首次完整清冊產生候選族及selected leaf的局部量測／來源摘要，保守涵蓋可能合法替代幾何及變換數值敏感邊界；不能只記原winner或一個「通過」布林值。已知12／24mm短線族的width範圍差約0.555562mm，建立時即不得發布這個可重用集合。

接點與D不能由width差單獨保證。當地可形成對應有限關係時，利用已保存的本體變化界限與目前有限Waler／Strut交會條件，檢查接點／D位移的保守界限；界限過大、接近不穩定交會或無充分依據時不採用集合。不得重建所有Body／重排候選或重做Ownership才量誤差。可證明的充分條件可保守，不能為命中率調大預算或換排名。

來源／幾何界限證明完成後，零／多當地關係本身依T5留本體／blocker，不以「沒法算接點誤差」偽裝資格miss觸發重找。只有實際待採用的對應有限工程幾何需通過接點／D界限；物理內容／分組／量測資格與當地工程false分開記錄。

Stage A先保存這個資格的隔離預期及負例；正式接線前須能提出足夠依據。若保守方法不能保留正常Y05的76支正式結果／關係，或需新量測／放寬容差，停止接線報具體差異，不自行改規格或預填67命中。無法證明的來源可維持完整路徑，不需擴大數學框架保證所有未知DXF。

## D4 有限來源與cuts不省略

沿用_root_support_projection及現行finite pieces／selected track對回；每root一次producer與一次獨立audit保持。把finite source／Body／cuts結果與重型classifier呼叫分離，提供一個小型私有當次結果給既有consumer，完整路徑仍接原classifier。

當地集合保存每組selected source IDs、piece／raw coverage、carrier與cuts／witness、midline／width／範圍及單位映射。只有source graph／simple polygon／contour enumeration／outline anchoring／Ownership decomposition在合格後續實例不執行。不是所有terminal相關函式calls=0，也不能改名或命中LRU冒充省略。

boundary_lines順序、line IDs及幾何、candidate points、source catalogue保持；同Body原選項不得因省略被重編碼或消失。_finite_body_trace及root／body provenance消費當地來源與已證明集合，不需要虛構EndPlateOwnershipAssessment；實際計算的cuts及完整路徑Ownership仍驗其全部來源鏈。

## D5 失敗、晚期重驗與集合原子性

| 類型 | 處理 |
|---|---|
| 正常模板資格miss | 內容／變換不支援、無完整集合、本體／獨立性／誤差證據不足、leaf／window不合格；整root按目前完整route一次，重用有效root支持／audit及既有可用本體模板。只拒絕新增省略，不改一般分組或新增工程blocker |
| 已適用本體的當地工程false | 零／多關係、visible、slenderness、extension、高程或晚期connection失敗；該組本體＋blocking evidence，無full retry、無換winner |
| Correctness failure | Corrupt來源、foreign owner、實際bits／引用不符、政策依賴漂移或非預期例外；abort staged，保留live owners及錯誤 |

完整集合先作原子重綁／資格判斷，再把各組帶入當地結果；不得採A-only而默默漏B。獨立的B當地失敗不撤掉A；但集合真來源／證明失效則撤回其相依未提交結果，不能沿用部分失效generation。

_template_finite_success、_check_template_finalization與外層restart須使用實際失敗類型，不以沒有formal或例外文字一律撤銷模板。可靠純本體有效時，建立者／目標的晚期純連接失敗不污染其他實例；明確修補／新operation另重新取得全部目前事實。

## D6 來源consumer、診斷與生命週期

Importer來源多模型檢查使用當次operation註冊的單位、candidate/body signature及原來源完整對應。同root兩個可信不同組不是重複模型，但同組兩模型、來源未知或foreign證據仍阻擋；不只把corner_brace_visible_body_length加白名單，不新建persistent alias或新owner。

Debug透過既有detail出口列集合／各組建立來源與generation、當地來源重綁／cuts、獨立性及界限摘要、工程結果與stop。重型Ownership是未執行，不是proved、零contour或複製原unproved。首次或完整路徑保存完整清冊；套用者不虛構未列舉hypotheses／rank scores。

Manual／reference-template／selection／adopted geometry／高程／confirmation／Resume／Recovery僅依真實原來源、角色、有限支持及目前明確relationship唯一續接，無映射保留requires-review；不得用模板首支、ordinal、最近點或顯示ID。Runtime policy guard更新以隔離舊派生cache，close／abort釋放root／集合／證據；模板與live proof不進serializer，不加schema／通用SourceTable。

## D7 正確性、效能與目前證據對帳

Stage A重新固定Git／dirty hash、當前DXF／assets、mapping、Python／OS／真Tk及完整baseline。最後一次重跑的雙圍令BM1來源高程錯誤與並行改動不能當完整通過；不在本change修其工程邏輯或繞過失敗。如目前已修正，保存新snapshot完整重跑的證據，不沿用失敗紀錄冒充新結果。

驗收依T7總界限同時對當前baseline及完整oracle核對各組物理支持、可靠本體、formal及關係、cuts／選項、來源權限、messages全文／owner／handles／ordering、World／Review。相同本體只省略重型分析時，正式資料應逐欄相同；新增資格miss／多組新命中另逐筆列明，人工保護及真blocker不享容差。

Stage A已保存目前完整baseline及完整builder oracle，A1–A4狀態保持完成；本次planning修訂不重寫其reference、expected或原始差異。後續整合須將證據對映到縮減範圍。18B0類miss另比較新省略啟用／停用兩模式，確認走目前完整後段、一般選擇與輸出一致；完整builder oracle僅作T7另一個比較基準，不藉正常miss強迫切成禁用既有本體模板的oracle模式。A／B控制驗模板清冊完整或明確拒絕，不要求本案修一般分組。

必要控制包含：A／B完整分組與四種當地成功組合、細節接線兩本體、無admission的可靠Body／不可靠Body、未歸屬來源、cross-unit pairs、獨立真端板／共享端板／共用支持／循環、全部active子集、原圖塊兩實例旋轉／大平移、25mm／0.5mm／12mm等號及上下1ULP、正gap、短線超界、來源多模型檢查、late failure／abort／人工／Resume。低階控制不能提升產品authority或宣稱整份DXF已可匯入。

兩模式各1 warm-up+至少5組交錯fresh-process正常完整wall，profiling另跑。分別量第一次分組／獨立性／界限額外成本、後續綁定／cuts／當地重驗及實際省掉的graph／contour／Ownership，記root／組calls／inclusive／self及包含關係。支持audit仍保留；不把約26秒或以前收益相加。完整workflow／GUI或matched正確性未過不宣稱效能完成；無穩定wall證據保持inconclusive。

## Architecture Alignment、相容性與導入

沿用DXF models／geometry／recognition／validation／controller責任。Importer提供實際DXF內容與LINE來源，recognition私有模組持有當次集合／證據，Workflow仍負責交易／高程／人工；Domain／Algorithms不依賴DXF或GUI。實際raw/support/audit是來源truth，集合只引用不可變本體與證據，正式及debug共享同份當地事實，不建立第二套winner。

本次只改模板recognition policy／evidence contract，不改一般分組、層級、public API或persistence schema。必要可拆窄小私有helper，不建泛用拓樸／pipeline framework。先A固定預期，再B模板專用證明及集合、C重綁資格、D省略與失敗、Econsumer／人工、F端到端與效能、G驗證及長期文件；每組緊接focused tests。回退須同步回退私有policy並重建派生結果，保留人工state。

## 風險與未採方案

- **只看首次成功winner漏B**：完整清冊覆蓋未admitted與未歸屬來源；未知則不發布集合。
- **把分組當獨立**：保存實際支持／端部依賴與保守隔離證明；共享／未知仍完整處理。
- **跨位置改選超界**：首次界限摘要及當地必要條件；0.555562mm反例不得發布，不加epsilon／預算。
- **省掉cuts改人工選項**：保留當地adapter／cuts／ordering及完整consumer比較。
- **資格越查越慢**：只用充分證明及摘要重綁；不逐root重建完整清冊／graph來量省略資格，額外成本納入wall。
- **擴scope為一般分組修補**：本案僅驗模板完整性／獨立性，原principal缺口與18B0類端板辨別留後續獨立change；G2選擇行為、resolver及25mm不變，不能以新guard使18B0既有formal失效，也不強求所有未知來源命中。

不採：每INSERT強留一支、A-only模板、所有單組都跳過Ownership、所有多組都反覆共同重算、複製首支正式連接或Ownership winner、逐支完整oracle驗命中、全面放行同handle多模型、放寬0.5mm以收超界、改資料或借別支scope。無待決工程政策；若需上述變更，提出實際案例停止相應接線。
