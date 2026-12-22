# CornerBrace 可見本體長度准入規劃

## 閱讀導航

| 優先 | 現在要回答的問題 | 文件／段落 |
| --- | --- | --- |
| P0 現在必讀 | 新門檻與流程改什麼？ | 本頁「快速摘要」「現況與目標」「主要流程」 |
| P0 現在必讀 | 哪些既有規則被取代、哪些維持？ | 本頁「不變事項」「In Scope」「Out of Scope」 |
| P0 現在必讀 | 精確邊界與停止語意為何？ | [specs/dxf-corner-brace-occluded-rail-recognition/spec.md](specs/dxf-corner-brace-occluded-rail-recognition/spec.md) 的 visible-length admission、唯一關係及 unresolved scenarios |
| P1 實作前閱讀 | 如何放到 Ownership 前且不遺失來源？ | [design.md](design.md) 的 D1–D7 與 [tasks.md](tasks.md) 各 Stage |
| P2 需要時再讀 | 既有 physical support、端板及修補邊界？ | 主規格 `dxf-corner-brace-visible-finite-support` R1–R6、`dxf-corner-brace-end-plate-ownership` 的完整外框／歸屬，以及 `dxf-corner-brace-repair-tool` 的 replay；可先跳過 Solver specs、其他構件辨識、finite-junction cache 與舊 change 的歷史量測 |

## 快速摘要

- CornerBrace provisional Body 先以既有 physical supports 建立；寬度合格後，必須先找到恰好一組有限 Waler／Strut 工程關係，才繼續做昂貴的 Terminal、Contour 與 Ownership。
- 以兩個有限工程交點沿 Body midline 的距離 `D` 為全長；左右任一 selected physical support 的實際可見區間聯集長度，必須嚴格大於 `0.5 × (D - 600 mm)`。
- 缺口本身不計長度，也不解釋缺口原因；端部可見線段照常計入。舊有「兩側各50%＋逐缺口occluder＋complete／occluded」不再決定 automatic eligibility。
- 不合格 Body 在前段停止，不執行其 Terminal／Contour／Ownership／完整 Relationship；原始線、來源索引及停止量測仍保留，供診斷、Preview與修補後重算。
- 寬度、slenderness、每端最多600 mm連接恢復、有限交點、高程、authority、Terminal／Ownership winner、人工決策、Review阻擋與持久化安全邊界維持。

## 現況與目標

| 項目 | Before | After |
| --- | --- | --- |
| 遮擋資格 | 兩條rail各自coverage `>=50%`；每個大gap都要finite occluder；最後分類complete／occluded | 任一側實際可見聯集長度嚴格超過扣除兩端各300 mm後中央長度的50%；不判讀gap成因 |
| 關係時機 | 先完成Terminal／Contour／Ownership及Body選擇，之後才建立Waler／Strut assessments | 每個provisional Body先做廉價有限關係探測；恰好一組才可進入下游 |
| 多關係 | unique Body可保留多組hard-valid assessments，並可產生relationship-selection repair candidates | 多組Waler／Strut關係在前段即停止；列出競爭來源但不預選，待來源／圍令修補後完整重算 |
| 不合格Body成本 | 仍可能參與contour anchoring、ownership competition及完整relationship工作 | 不再作為Body／owner／competitor進入下游；其raw source geometry仍可作其他合格Body的輪廓證據 |
| Review說明 | 依舊coverage、gap、classification說明 | 明示零關係／多關係／可見長度不足，並顯示`D`、門檻及左右可見長度 |

**Body** 在本文指由一對 selected physical rail supports 形成、尚未完成Terminal／Ownership的角撐本體假設。**可見長度** 指同一側selected physical support在Waler至Strut有限區間內的實際區間聯集；overlap只算一次、gap長度為零、端部不另扣除。

## 主要流程

1. 依既有root／scope／authority與tolerant physical-support契約完整列舉RailTracks及provisional Bodies。
2. 先套用既有Body寬度 `(250, 600] mm` hard gate。
3. 對每個Body沿midline尋找有限Waler與Strut工程交點；允許由各有限Body端點向外恢復連接，每端最多`600 mm`。
4. 只有恰好一組Waler／Strut關係才計算`D`、維持`D / width >= 3`，再計算左右可見區間聯集。
5. 任一側嚴格通過`0.5 × (D - 600 mm)`者才進入Terminal、Contour、Ownership及Body集合決議。
6. Ownership只可依既有完整來源幾何證明附屬假Body；多個合格Body仍保持unresolved，Relationship不得反選Body。
7. 最終唯一Body與唯一關係才建立formal CornerBrace及connection；任何前段或後段零解／多解都保留structured evidence並阻擋Review完成，直到使用者修補、排除來源或重算為唯一結果。

## 不變事項

- 不修改physical-support等價、root／role／usage／elevation／authority／activity邊界，也不跨正gap補線。
- 不修改寬度 `(250,600] mm`、slenderness `>=3`、有限工程交點、每端連接恢復最多`600 mm`及高程相容性。
- 公式中的`600 mm`表示預設兩端各`300 mm`；連接恢復的每端`600 mm`是另一個既有邊界，兩者不得混用。
- 不用最長Body、最長可見側、第一筆、handle、relationship score或輸入順序選winner。
- 不修改Terminal／Ownership winner政策；被前段停止的Body不參與競爭，但其原始有限線仍留在同root source graph。
- 不刪除raw provenance，不修改DXF、golden、saved corpus、Project schema、Solver或人工authority；不新增persistent或cross-operation cache。
- unresolved仍阻擋Review完成；protected／pending／excluded不會變成auto-only，人工target不猜配。

## Why

現行遮擋流程為了判斷每個gap是否由有限構件遮蔽，會讓大量最後不可能成立的Body先進入Contour與Ownership；同時「兩側各50%」不符合已確認的工程判斷：矩形遮擋可能截短任一側，但只要任一外側本體線仍保留足夠長度，就有足夠證據繼續辨識。新的保守門檻把證據不足或關係不唯一的Body提早交回修補流程，降低運算量與推測複雜度。

## What Changes

- **BREAKING recognition policy**：以「任一側可見聯集長度 `> 0.5 × (D - 600 mm)`」取代automatic eligibility中的雙側coverage、逐gap occluder及complete／occluded分類。
- **BREAKING processing order**：在Terminal／Contour／Ownership前，對每個provisional Body完成唯一有限關係、extension、slenderness與visible-length admission；前段失敗Body不得進入這些下游工作。
- **BREAKING repair availability**：新前段的多關係停止不建立或預選`body_relationship_selection`候選；Review可顯示競爭來源，使用者須修補／排除來源，之後由目前active facts完整重算。既有已保存repair payload仍須保持可讀並依相容性安全重播。
- 保留Body physical supports、來源索引、有限交點候選、`D`、左右可見長度、門檻與停止原因，供diagnostics、Preview及repair replay重算；不解析message取得工程事實。
- 更新Review中文說明：區分找不到唯一關係、存在多組關係與可見長度不足；顯示工程數值及`mm`，但不推薦或預選winner。
- 以Y05第三層與Y29凍結案例驗正式結果、unresolved語意、provenance及效能；正式驗收以實作後完整pipeline實測為準，不把規劃階段的工作量模型當作KPI通過證據。

## Capabilities

### New Capabilities

無。

### Modified Capabilities

- `dxf-corner-brace-occluded-rail-recognition`：改寫本體准入、流程順序、唯一關係、visible-length、formalization與unresolved契約。
- `dxf-corner-brace-visible-finite-support`：將R3／R4中「既有coverage／gap門檻維持」改為新的selected physical-support可見聯集門檻，並維持raw provenance及gap不補線。
- `dxf-corner-brace-end-plate-ownership`：改寫相容性Requirement，使Ownership只接收已通過前段准入的Bodies；raw lines仍參與source graph，Ownership幾何與winner政策不變。
- `dxf-corner-brace-repair-tool`：定義新前段停止如何進入修補、哪些量測可顯示、不得以多關係選單繞過唯一關係，以及舊payload的相容重播。
- `dxf-review-engineering-data-presentation`：新增前段停止原因與`D`／門檻／左右可見長度的中文唯讀投影，不改diagnostic identity、owner或blocking truth。

## In Scope

- CornerBrace provisional Body的廉價有限關係探測、每端600 mm連接恢復、`D`／slenderness及可見聯集計算。
- Admission發生於Terminal／Contour／Ownership前；只有合格Body進入既有下游。
- Formal relationship改用唯一已通過的有限關係，不再以complete／occluded作formal eligibility。
- 新structured stop evidence、diagnostics、Review顯示、repair入口及same-fingerprint replay相容性。
- Y05第三層、Y29與synthetic正負邊界的correctness、ordering、provenance及stage timing驗收。

## Out of Scope

- 修改physical-support tolerant equivalence、RailTrack seed/window列舉、Body寬度／midline公式或Terminal／Ownership幾何規則。
- 新增遮擋物種類、辨識遮擋矩形、解釋gap原因或要求端板存在。
- 自動挑選多Body、多Waler或多Strut winner；以長度分數、最近距離或relationship結果反選Body。
- 改Solver、材料、Project／DXF Review persistence schema、DXF／golden／saved corpus，或建立persistent／cross-operation cache。
- 全域SourceTable／Body資料結構重設、無關cleanup、RailTrack seed reuse或其他效能方案。

## Impact

- Recognition：`dxf_import/recognition.py`的CornerBrace phase ordering及`dxf_import/corner_brace_recognition.py`的relationship qualification。
- Ownership：`dxf_import/corner_brace_end_plate_ownership.py`只處理admitted Bodies，但仍讀完整raw source graph。
- Models／conversion：structured admission／stop evidence、formal assessment選取及backward-compatible debug／Review projection。
- Repair／Review：`dxf_import/corner_brace_repair.py`、diagnostics、validation formatter、dialog／review workflow的修補可用性與中文顯示。
- Tests：focused geometry boundaries、ordering／provenance、Y05／Y29 frozen compatibility、repair replay與paired performance。
- Architecture、Solver及Project persistence不預期改變；Domain長期文件僅在實作驗證後、確有CornerBrace工程規則摘要需要同步時更新。

## 尚未決定與重新評估條件

沒有待使用者決定的產品規則。實作若發現必須新增持久欄位、無法讓舊repair payload安全重播、必須讓relationship反選Body，或正式Y05／Y29結果不符合上述預期，必須停止並回到review，不得自行放寬門檻。
