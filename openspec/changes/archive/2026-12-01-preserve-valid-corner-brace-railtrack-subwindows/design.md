# Design

## 閱讀導航

- **P0 現在必讀**：D1 有限端點包絡是window validity唯一truth、D2 以事件掃描列舉valid windows、D3 只在同一合法frame內判定maximality。
- **P1 實作前閱讀**：D4 identity／provenance不變、D5精確數值邊界、D6驗證與差異ledger。
- **P2 條件式閱讀**：若效能量測顯示候選列舉退化，再讀D2的複雜度界線與Risks；若downstream結果改變，再讀D6的停止條件。B2 Body selection與principal-support設計可先跳過。

## 方案摘要

本設計不列舉所有member子集合。對每個既有方向seed，以每條finite support兩端在normal軸上的最小／最大值形成一個有限包絡，再掃描可能的`25.0 mm` corridor。只有整個包絡落在同一corridor內的member才可加入候選window；候選經既有representative direction重新驗證後，才參加maximality。

```text
eligible direction seed
  → aligned finite supports
  → 每條support的完整normal envelope [lo, hi]
  → endpoint event sweep產生corridor member sets
  → 既有representative direction + 全端點最終驗證
  → valid-window records
  → 同一final frame內的set maximality
  → 既有RailTrack evidence／identity／downstream
```

這使「第一端點看似合法、另一端超界」的window在取得遮蔽其他視窗的資格前就被拒絕，同時維持root-local、無cache及多項式列舉。

## 決策對照

| Decision | 影響的spec／task |
| --- | --- |
| D1：完整finite normal envelope是window validity唯一truth | Spec「無效超集合不得刪除合法子視窗」「斜線末端使大視窗超界」；Tasks 1、2 |
| D2：以corridor endpoint events列舉候選，不做power-set搜尋 | Spec「完整列舉」「Exact同線短support與長support」；Tasks 2、3 |
| D3：validity先於同frame maximality | Spec主規則及「Normal windows存在多個合法解」；Tasks 2、3 |
| D4：沿用既有Track evidence／provenance／identity | Spec「順序及方向不影響視窗集合」；Tasks 2、4 |
| D5：25 mm直接binary64比較，不加epsilon | Spec「25 mm等號與1 ULP邊界」「Nested Block世界座標」；Tasks 1、3 |
| D6：先focused proof，再Y05差異ledger與回歸 | Spec「恢復Track不跳過後段規則」；Tasks 4–7 |

## Context

動機及產品邊界見[proposal.md](proposal.md)。目前`build_corner_brace_rail_tracks()`對每個eligible seed執行下列順序：

1. 以seed方向找出方向差在既有門檻內的finite sources。
2. 只投影每條source的第一端點，以左界建立`<=25.0 mm`的suffix windows。
3. 先依member ID set刪除被其他window嚴格包含的windows。
4. 之後才選deterministic representative，將所有members的兩端投影到representative normal，拒絕完整spread超過25mm者。

第3步早於第4步，形成已確認的資料遺失。Y05 H1中有兩種實例：短平行線使完整binary64 spread比25mm大約`3.64e-12`至`1.09e-11 mm`；或約`1.7786°`、長約`664.3 mm`的斜線使第一端跨度仍為25mm，但另一端把完整spread擴到約`45.617 mm`。兩者都不應放寬25mm，而應讓無效超集合失去maximality資格。

現有R3已要求保留所有合法非等價windows，例如offsets `0／20／40 mm`須同時保留`{0,20}`與`{20,40}`。本change將這項契約落實到完整有限端點，不新增新的工程尺寸規則。

## Goals / Non-Goals

**Goals:**

- 完整列舉在既有方向及`25.0 mm`界線內成立的inclusion-maximal windows。
- 讓無效超集合不再消除合法singleton／子視窗。
- 維持輸入順序、線段方向及nested transform traversal的determinism。
- 維持root-local且與現行同階的多項式成本，不以power set處理遮擋或組合。
- 將新增Track及downstream差異完整歸因到valid finite window。

**Non-Goals:**

- 不判斷哪一條是角撐主外側線，也不修改Body winner。
- 不修改25mm、2°、100mm、track seam或任何Body／relationship hard gate。
- 不改raw physical-support projection、Terminal／Ownership或正式化資料模型。
- 不為調查資料建立production handle清單、fixture-specific branch或persistent cache。

## Decisions

### D1：每條member的完整finite normal envelope是validity唯一truth

在一個候選direction frame中，每條finite source都投影兩個world endpoints，建立：

```text
lo = min(dot(start, normal), dot(end, normal))
hi = max(dot(start, normal), dot(end, normal))
```

一個window只有在所有members的`max(hi) - min(lo) <= 25.0 mm`時合法。第一端點、線段中點、平均offset或bbox近似都不能替代這個判斷。這個envelope只服務當次window列舉，不寫入public model或persistence。

現有direction alignment、eligible seed及代表方向選擇仍執行。候選member set在既有representative選出後，必須以representative normal重新計算全部endpoint offsets；只有這次最終驗證通過才建立`ValidWindowRecord`。因此seed frame只負責完整列舉候選，正式validity仍由既有track frame證明，不形成第二份truth。

被拒絕的替代方案是沿用第一端點作初選、只把maximality移到目前`offsets`檢查之後。它能修正部分斜線案例，卻仍可能沒有產生合法singleton／子集合，例如某source的第一端點恰好把另一member納入、使目前window list中根本不存在singleton。

### D2：以25mm corridor endpoint events列舉候選member sets

對每個既有eligible seed及其aligned sources，將D1的`[lo, hi]`視為必須完整容納於寬度25mm corridor的interval。實作建立有限事件集合：每個member的`lo`及`hi - 25.0`。對每個canonical排序後的事件`a`，形成：

```text
members(a) = {source | source.lo >= a and source.hi <= a + 25.0}
```

空集合忽略，member ID set重複者去重。所有合法inclusion-maximal集合都可由某個邊界事件表示：corridor在不改變包含集合時可平移到至少一個member endpoint觸及左界或右界。這避免列舉`2^n`子集合，也不需要以「遮擋」或gap model推測成員。

每個eligible source仍會依現有外層流程成為seed，因此若某個合法集合只在其最終representative frame中成立，該frame仍會進入事件列舉。候選集合接著走D1的既有representative選擇及全端點final validation；不合格集合立即丟棄，不能參與D3。

成本在每個seed下為事件排序`O(n log n)`加上最多`2n`個corridor membership scans `O(n²)`；沿用現有每個eligible seed的外層列舉後，最壞階與目前逐seed建窗／驗證相同，不建立root間cache。若實測某root的source數使簡單scan成為瓶頸，可在不改contract的情況下改用two-pointer／indexed events，但不預先增加資料結構。

### D3：先收集valid windows，再在同一final frame內判定set maximality

每個通過D1 final validation的候選保存private、immutable的：

- canonical final direction／normal frame key；
- ordered member IDs；
- 全endpoint最小／最大offset；
- 既有representative source及建立Track所需facts。

Maximality只比較final frame key相同且方向hypothesis相容的valid records。若A的member set是B的嚴格子集合，且B已在相同final frame完整通過，A才可移除。失敗、未驗證或不同final frame的B不得刪A。`{0,20}`與`{20,40}`互不包含，因此都保留；`{0}`若存在合法`{0,20}`且同frame，仍按既有規則移除。

完成maximality後才建`CornerBraceRailTrackEvidence`。跨seed產生的相同member＋direction facts依既有identity去重，最後沿用既有sorted ordering。這讓valid-window records成為window legality的single source of truth，Track constructor不再重做另一套maximality。

### D4：Track evidence、identity及provenance contract不變

本change不新增public dataclass欄位。保留的window繼續以既有方式建立fragments、supporting line、canonical direction／normal、normal offsets及merged intervals；每筆fragment仍保存source handle、finite line及interval，canonical／tolerant support上游provenance不變。

Track identity仍由既有deterministic payload產生；實作不得加入「由fallback恢復」旗標、Y05 handle或事件anchor。Diagnostics及downstream只能看見正常RailTrack與其完整source evidence，不得依新增原因給它優先權。若需要驗證列舉過程，僅可在test helper或operation-local instrumentation輸出valid／invalid ledger，不得新增persistent/debug registry。

### D5：25mm邊界不使用新epsilon

Full-endpoint spread的合法判斷保持直接`<= tolerances.collinear_tolerance_mm`。`25.0`合法，`math.nextafter(25.0, math.inf)`不合法；不使用目前direction comparison中的其他既有epsilon來修補spread，也不round到顯示精度。

Nested Block只提供轉換後world endpoints。Window logic不回到local座標、不按座標量級調整門檻，也不以transform lineage授權額外誤差。測試須同時涵蓋原點附近的synthetic case與Y05大世界座標，證明結果由world binary64 facts決定。

### D6：新增差異必須逐層歸因，不能以formal數量代替

驗證依下列順序建立evidence：

1. **Pure window tests**：exact 25、上下1 ULP、斜線末端超界、合法singleton／子視窗、短support、reverse／permutation及`0／20／40`多視窗。
2. **Nested transform tests**：local geometry經旋轉／平移／nested transform後，以world endpoints驗證合法與超界集合。
3. **Track→Body focused tests**：新增Track必須保有原fragments及deterministic identity；恢復Track後仍由原pair／Body gates決定。
4. **Y05 H1 ledger**：181D、18AD、15A5、19D1、18B1、18AF、19D5、19D7逐筆證明缺失outer source進入合法Track，並可形成預期約350mm Body evidence；不要求該Body在B1被選為formal。
5. **Y05全檔差異**：列出所有新增／移除Tracks、pairs、raw Bodies、structured evidence、diagnostics及formal results。每個新增Track須有`<=25mm`完整endpoint proof；任何原合法Track消失或超界members被合併都視為失敗。
6. **回歸**：60支既有H300 formal結果、其relationships、manual／elevation／protected／pending／excluded、compound roots、Y29及CornerBrace focused suites。

若恢復Track改變H1之外的automatic candidates，不能因數量不同直接失敗或直接接受；須逐筆證明是先前遺失的合法window。若正式結果改變，必須確認差異只來自新增合法候選經既有後段規則自然產生；若需要改selection／ownership才能合理化，停止B1並交由B2或其他change。

## Architecture Alignment

本change沿用既有Architecture，不修改layer或dependency direction：

- `dxf_import/corner_brace_recognition.py`繼續擁有pure RailTrack geometry列舉；private envelope／valid-window records留在recognition operation內。
- `dxf_import/models.py`的tolerances及public evidence contract不需改動；`25.0 mm`仍由既有具名設定提供。
- Importer／Review workflow只消費recognition outcome，不參與window列舉、maximality或winner選擇。
- Terminal、Ownership、relationship、repair及Presentation沿用既有structured evidence，不建立第二套validity邏輯。

依賴方向維持`DXF workflow → recognition pure operations → models/geometry`。沒有Domain→Infrastructure、Algorithms→UI或持久層反向依賴。這是CornerBrace recognition Implementation Detail對既有R3契約的修正，不新增Solver Preference或材料Engineering Hard Constraint。

## Risks / Trade-offs

- **[Risk] event anchors漏掉合法最大集合** → 以interval corridor性質建立focused proof及小規模exhaustive oracle test，只在tests對有限member數比對所有subsets；production不做power-set。
- **[Risk] 不同seed frames產生重複Tracks** → 先以member set＋final geometry dedupe valid records，再沿用既有Track identity map及sorted output。
- **[Risk] 跨frame maximality誤刪不同方向hypothesis** → 只允許相同final frame且superset本身valid時suppress subset。
- **[Risk] 新增合法候選放大pairs／Bodies成本** → 量測各root的Track、pair、Body與stage時間；不以提前Body selection處理，超出可接受成本時回報具體root再另行決策。
- **[Risk] 大世界座標的1 ULP被誤當epsilon問題** → 明確保留binary64 strict boundary，以nested transform fixture及Y05實際端點驗證。
- **[Risk] B1被用來修H3** → acceptance只要求候選完整性；count-first／principal-support問題保持B2範圍。

## Rejected Alternatives

- **在25mm加epsilon**：會把真正超界window變合法，且違反已成立的exact pass／nextafter fail邊界。
- **大window失敗時只保留seed singleton**：會漏掉合法的多member子視窗，也使結果依seed選擇。
- **遞迴列舉所有subsets**：容易形成指數成本，與使用者希望控制辨識複雜度的方向衝突。
- **只交換現有maximality與final check順序**：目前window generator本身可能沒有產生所需子視窗，不能完整解決問題。
- **先挑最長或outer source**：把B2 Body角色提前寫進RailTrack，會遺失其他合法hypotheses。
- **依Y05 handles補Track**：不可泛化，且破壞source-independent recognition contract。

## Migration Plan

1. 先建立test-only exhaustive oracle及pure boundary tests，固定valid-window contract。
2. 在既有RailTrack builder內加入private envelope／event enumeration及valid record，尚不改downstream models。
3. 將maximality移到valid records之後，沿用既有Track construction／identity並執行focused tests。
4. 建立Y05 H1與全檔差異ledger，逐筆審核新增Track及downstream變化。
5. 完成H300、Y29、scope／manual／elevation及CornerBrace regression後，才將task標記完成。
6. 驗證完成時依實際長期truth更新`docs/ARCHITECTURE.md`的canonical RailTrack描述；不預先修改Domain／Solver／Workflow文件。

Rollback只需恢復原RailTrack window列舉函式；沒有資料migration、schema或saved payload需要回復。若任何必要修正超出R3或需要B2規則，保持change未完成並回報，不在B1擴張scope。
