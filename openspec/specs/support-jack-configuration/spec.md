# 獨立千斤頂配置規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「支撐必須有明確的千斤頂數量及目標區域」、「兩支千斤頂之間至少隔一段合法鋼材」及「自動配置只依各支局部目標而跨支撐比較不分區域」。
- **P1 實作前閱讀**：「完整成果必須保留每支千斤頂的位置」、「候選及快取必須涵蓋全部千斤頂」及「多千斤頂評分必須延用既有構件計算」。
- **P2 需要時再讀**：「人工編輯與輸出必須呈現全部千斤頂」及「目標區域 multiset 不建立永久 Jack identity」；相鄰 spacing／方向讀 `../support-adjacency/spec.md`，成果來源讀 `../support-common-regions/spec.md`，存檔讀 `../project-input-row-schema/spec.md` 與 `../project-schema-compatibility/spec.md`。Waler／DXF recognition 可先跳過。
- **規則分類**：實際數量、尺寸、Steel separation 及既有禁區是 Engineering Hard Constraints；自動 local target 符合性是自動搜尋條件、人工豁免，Jack-edge 是 Solver Preference。有限候選／diversity 是 Search Heuristics，不保證完備；canonical multiset、完整 placements 與 persistence projection 是 Implementation Detail／資料契約。

- **P1 介面實作前閱讀**：「主畫面必須以摘要提供單一千斤頂設定入口」、「設定表單必須依數量顯示完整目標欄位」、「設定互動必須保留完整套用與原正式資料」、「設定介面必須具備一致版面與鍵盤操作」。以上為 Implementation Detail／使用者介面契約，不新增工程限制。

## Purpose

讓同一支實體支撐可配置一支或兩支獨立千斤頂，明確保存數量與逐支目標區域，並使候選生成、合法性、完整位置資料、人工修改與成果輸出一致處理所有千斤頂。

## Requirements

### Requirement: 支撐必須有明確的千斤頂數量及目標區域

每支 Strut SHALL 有數量 `1` 或 `2`，以及長度相等的目標區域 canonical multiset；persisted representation SHALL 非遞減排序且保留重複個數。使用者輸入順序 MUST NOT 表示永久 Jack 身份，`[4,2]` 在完整draft驗證後可正規化為 `[2,4]`；loader要求本來canonical，不排序修補。UI SHALL 用「目標區域 1／2」表示槽位；結果中的Jack ordinal只表示當前local layout的station順序，移動可改ordinal。數量及區域編號 MUST 為真正正整數而非 bool。每個目標區域 SHALL 對應沿 From→To station、中間柱依位置排序切分的既有 Jack region，不得與 Support optimization `Zoning` 混用。設定 SHALL 支援同一 Zoning 內不同 Strut 使用不同數量／目標，雙路 group 則 SHALL 依既有同排列語意要求兩條 lane 的數量及 canonical target multiset（含multiplicity）完全一致。新建手動／DXF／CAD row SHALL 預設一支、目標區域 2，延用既有預設；增加第二支時使用者 MUST 完成第二個區域設定，系統 MUST NOT 猜測區域或自動改數量。更新不完整或不合法的設定 MUST 保留先前正式 row。

#### Scenario: 設定兩支獨立 Jack

- **WHEN** 使用者設定數量 2、目標區域 2 與 4
- **THEN** 系統 SHALL 保存兩個目標並準備兩支各 600 mm Jack 的求解輸入
- **AND** SHALL NOT 以一支 1200 mm Jack 代替

#### Scenario: 不完整或超出支援數量

- **WHEN** 數量為 0／3／bool，或數量 2 只提供一個區域，或區域含非正整數
- **THEN** 系統 MUST 拒絕採用設定並指出數量／區域問題
- **AND** 原正式 row、results、cache 與 dirty state MUST 維持不變

#### Scenario: 混合數量

- **WHEN** 同一 Zoning 中普通 Strut 分別設定一支與兩支 Jack
- **THEN** 系統 SHALL 允許此設定並逐支使用各自配置

#### Scenario: Shared group 的設定衝突

- **WHEN** 同一 SharedLayoutGroup 兩條 lane 的數量或目標區域配置不同
- **THEN** 求解輸入 MUST 明確拒絕該 group 並保留既有 committed result
- **AND** MUST NOT 任選一條 lane 的設定

### Requirement: 兩支千斤頂之間至少隔一段合法鋼材

完整 ordered layout 的 Jack 數量 SHALL 等於支撐設定，且每支 Jack SHALL 恰為 `600 mm`。兩支 Jack 中間 MUST 至少有一段正長、屬於該 Material Spec 可購買集合的 Steel piece；直接 Jack／Jack 或僅 Jack／Shim／Jack SHALL 為 engineering invalid。separation只是存在符合型別／正長／可購買尺寸的Steel，不代表這段所有接頭均合法。這項分離規則 SHALL 適用自動及人工配置；不得另加未確認的同支 Jack 中心距離門檻。全部 piece boundaries SHALL 繼續套用端部 `1600 mm`、Column `±830 mm`、Beam `±550 mm`、gap `0～150 mm` 及現有唯一 RC terminal Shim／Steel 例外。

#### Scenario: 中間有合法鋼材

- **WHEN** 兩支 600 mm Jack 中間至少有一段可用 Steel，且所有其他 hard constraints 成立
- **THEN** 該 layout SHALL 通過separation fact；整體validity仍獨立依size、Shim、gap、所有joint／Column／Beam／terminal／Steel checks判斷

#### Scenario: 直接相鄰或只隔 Shim

- **WHEN** layout 包含 Jack／Jack 或兩支 Jack 間僅有 Shim
- **THEN** layout SHALL 為 invalid 並指出兩個 Jack 間缺少鋼材

#### Scenario: 第二支 Jack 的接頭違規

- **WHEN** 第一支 Jack 相關 joints 合法，但第二支 Jack 任一 boundary 落入現有禁區
- **THEN** layout SHALL 為 invalid
- **AND** MUST NOT 因第一支合法而忽略第二支

#### Scenario: 不合法鋼材不形成合法分離

- **WHEN** 兩支 Jack 間只有不可購買的 Steel piece
- **THEN** layout SHALL 為 invalid 並完整保留分離及鋼材料長檢查事實

### Requirement: 完整成果必須保留每支千斤頂的位置

每個Support result SHALL 保留全部實體Jack的0-based piece_index、local center station、local actual region，以及完整structured validation issues／not-evaluable metadata。位置來源 SHALL 是ordered pieces與已驗證的effective input pile stations，不是stored center／region。clone、cache hit、shared assembly、signature、diagnostics、round-trip SHALL 保留完整資料；不得取第一支、平均中心或scalar fallback。無Support result的schema4 Project SHALL 仍可載入。

persisted consistency MUST 使用以下單一規則：

- placements數量恰等於實際pieces中的Jack數量；每個index是真整數而非bool、有效、指向Jack、無重複／無缺漏。工程count不等於input JackCount本身 MUST NOT 被當作結構毀損；已確認的count-invalid布局（包含0／超額Jack）SHALL 可保存及重開。
- placements SHALL 按當前local center嚴格遞增且與piece_index順序一致；equal／wrong order拒絕，不在load重排。
- center MUST finite且非bool，用pieces累積長度投影；absolute誤差 SHALL <= `SUPPORT_PLACEMENT_CENTER_ABS_TOLERANCE_MM=1e-9 mm`、relative tolerance為0。此值沿用shared center invariant數值精度，只驗證projection，不改工程500 mm門檻。
- ordinary的effective piles SHALL 由canonical input ColumnPositions沿既有round-to-int規則建立；shared SHALL 由兩lane相同已確認frame的ColumnPositions使用現有1.0 mm去重合併。stored plan.pile_centers SHALL 與effective source一致；region MUST 是非bool正整數且完全等於projected center及此source的既有公式。center tolerance不得放寬region邊界。
- support_id／shared members與input引用、source snapshot、issues型別／fixed order／finite facts SHALL 一致；projection或identity矛盾 MUST 整筆Open失敗，保留目前Project／dirty state，不丟單筆result繼續load。
- load SHALL 只檢查結構／projection，不重算valid、reason、score、breakdown或工程issues；JSON最小距離null保留None。loaded完整issue facts直接恢復，新的runtime evaluation只在明確重算時建立。

#### Scenario: 第二支位置不同的成果不相等

- **WHEN** 兩個結果第一支位置相同、第二支不同
- **THEN** cache／candidate／solution signatures SHALL 識別它們的差異

#### Scenario: 雙 Jack round-trip

- **WHEN** 新格式Project保存兩支Jack的已確認result再載入
- **THEN** pieces、全部placements／issues／not-evaluable metadata、score／breakdown、valid／reason、visibility、時間及shared identity SHALL 相同

#### Scenario: 成果位置投影矛盾

- **WHEN** persisted placements的center／region／actual count與pieces／effective piles不一致
- **THEN** 載入 MUST 整筆拒絕並保留目前Project
- **AND** MUST NOT 用scalar／平均中心／first-Jack fallback

#### Scenario: 合法單 Jack 成果

- **WHEN** 一支Jack的index／center／region及其他結構一致
- **THEN** schema4 result SHALL 原樣 hydrate而不重算verdict

#### Scenario: 沒有 Support result

- **WHEN** schema4 input及其他資料合法而Support result不存在／為null
- **THEN** Project SHALL 成功載入，不要求虛構placements或result

#### Scenario: 工程 count mismatch 可重開

- **WHEN** 數量設定2，但使用者確認只含一支或零支Jack的engineering-invalid pieces，placements完整等於實際Jack集合
- **THEN** Save／Load SHALL 成功並保留既有invalid／count issue／reason／score
- **AND** 不因期待數量不符拒絕，也不自動補Jack

#### Scenario: Placements count 缺漏

- **WHEN** pieces有兩支Jack但placements只有一筆
- **THEN** SHALL 以projection consistency failure整筆拒絕Open

#### Scenario: Index 重複或指錯構件

- **WHEN** piece_index為bool、out-of-range、指向Steel／Shim、重複或缺少實際Jack index
- **THEN** SHALL 拒絕，不以相同piece內容或JSON順序修補

#### Scenario: Center 數值與等號 tolerance

- **WHEN** index／order／region一致且center absolute誤差<=1e-9 mm
- **THEN** SHALL 通過center projection檢查
- **AND** 誤差>1e-9 mm、NaN／Infinity／bool SHALL 被拒絕，不能改relative tolerance接受大station誤差

#### Scenario: Ordinary／shared 的區域資料來源

- **WHEN** 驗證ordinary或same-frame shared的persisted region
- **THEN** SHALL 分別使用input effective piles或existing dedup merged piles，並驗證saved snapshot一致
- **AND** wrong stored region或source snapshot SHALL 整筆拒絕，不由stored region推回資料

#### Scenario: Wrong placement order

- **WHEN** placements collection順序與pieces累加local center順序不同或center相等
- **THEN** SHALL 拒絕而非load排序修補

#### Scenario: 載入不重算合法性

- **WHEN** 可解析但size／Shim／joint／Steel工程違規的schema4成果通過projection結構驗證
- **THEN** SHALL 保留已保存valid／reason／score／issues及metadata，不因load啟動Solver或新verdict

### Requirement: 候選及快取必須涵蓋全部千斤頂

長度組合 SHALL 扣除全部 Jack 長度；候選生成 SHALL 同時配置所有 Jack 並依正式 validator 評估。快取 identity SHALL 納入數量、完整目標區域與本次候選語意，MUST NOT 使用舊的單值 cache。雙 Jack 候選多樣性 SHALL 考慮完整位置組合，且第二支位置不同不得僅因第一支相同而合併。等價單Jack Phase1的candidate pieces、valid、primary reason、既有structured issue語意、score components／total、deterministic retained order及retained count SHALL 完全相同；internal object type、plural tuple／diagnostics、cache identity及新增signature欄位可改，只要工程結果不變。既有 DP／候選上限、Beam Width、seed、search stages 與多樣性 quota 數值 MUST 維持；診斷 SHALL 區分原始、合法、目標相符及截斷後候選，有限搜尋失敗 MUST NOT 宣稱證明工程無解。

#### Scenario: 長度扣除兩支 Jack

- **WHEN** 支撐設定數量 2
- **THEN** 材料配置 SHALL 為 Steel 總長加 `1200 mm` 加 Shim 加 gap 等於支撐總長

#### Scenario: 數量或目標改變後 cache 不命中

- **WHEN** geometry／材料相同但數量或任一目標區域不同
- **THEN** 系統 SHALL 使用不同候選 cache identity

#### Scenario: 有限候選與第二個位置

- **WHEN** 多個合法雙 Jack layouts 第一支相同但第二支位置不同
- **THEN** 候選多樣性 SHALL 區分完整位置組合並 deterministic 地依原容量限制保留
- **AND** diagnostics SHALL 能看出第二支的覆蓋與截斷

#### Scenario: 單 Jack Phase 1 回歸

- **WHEN** 等價單 Jack input、材料、search settings 與 seed 提供給新舊 Phase 1
- **THEN** candidate pieces、valid、primary reason、structured issue語意、每個score component／total、deterministic retained order及retained count SHALL 完全相同
- **AND** internalrepr／object serialization／cache schema／plural metadata MUST NOT 被要求byte-for-byte相同
- **AND** Phase 2 跨區域結果的變化 SHALL 依本次 spacing／penalty 規格單獨驗證

### Requirement: 多千斤頂評分必須延用既有構件計算

正式單支 score SHALL 保留既有 short、joint、gap 與 invalid penalty 的數值公式／權重。Joint count SHALL 計入全部實體 boundaries；端部 preference SHALL 對全部實際 Jack 分別套用既有 `2500 mm` clearance 判斷及 `5000` penalty，再累加為既有 Jack-edge breakdown component，即使actual count不符合設定亦相同。沒有Jack時此component SHALL 為0，MUST NOT 用缺值station／第一支fallback計分；超額Jack亦逐支累計。目標不符 SHALL 不增加人工 invalid penalty；既有 invalid-candidate penalty 觸發條件及 RC legality／legacy scoring 分離語意 SHALL 維持，只有 Jack count 改為符合設定且增加分離失敗的 penalty 觸發條件。實際恰一支的單 Jack score／breakdown MUST 保持相同；count-invalid布局的端部component／因此改變的total與排序明確依使用者A決策改變，不變更其他權重或將其改成合法。不得添加新 Jack 數量成本或改材料比例政策。

#### Scenario: 兩支皆觸發端部 preference

- **WHEN** 兩支 Jack 分別觸發既有端部 preference
- **THEN** Jack-edge component SHALL 為 `10000`
- **AND** 此 preference 自身 MUST NOT 使 layout invalid

#### Scenario: 僅第二支觸發端部 preference

- **WHEN** 第一支不觸發、第二支觸發
- **THEN** Jack-edge component SHALL 為 `5000`

#### Scenario: Count 或分離失敗

- **WHEN** 可解析 layout 的 count 不符合設定或缺少合法鋼材分離
- **THEN** 正式 verdict SHALL 為 invalid，且套用既有 invalid penalty
- **AND** issue reason gate MUST NOT 中止 joints、gap 或其他 breakdown 計算

#### Scenario: 沒有 Jack 不虛構端部懲罰

- **WHEN** 設定1或2，但可解析人工layout沒有Jack並明確重算
- **THEN** jack_edge_penalty SHALL 為0，count issue與invalid verdict仍成立
- **AND** 不採用舊缺值-1造成的5000分；已存成果在load時仍保留saved分數

#### Scenario: 超額 Jack 端部分數完整累計

- **WHEN** actual Jack數量超過設定且layout可解析
- **THEN** SHALL 逐支計全部actual Jack的端部preference，不能只取第一支
- **AND** layout仍count-invalid，其他scoring formulas與weights不變

### Requirement: 人工編輯與輸出必須呈現全部千斤頂

輸入畫面 SHALL 區分每支JackCount、canonical local target槽位與Zoning。結果／人工editor／Solver summary SHALL 列全部Jack local位置／actual local region、獨立target multiset及全部相鄰actual投影comparisons；區域不同不是不適用。人工editor SHALL 重用正式validator／pair evaluator並維持draft／confirm／cancel／stale／no-op及可解析engineering-invalid保存。預覽／Excel／材料／DXF SHALL 按實體pieces完整呈現，shared每lane各計一份，來源標示不取代工程警示。

#### Scenario: 雙路雙 Jack 材料與符號

- **WHEN** shared兩lane各2Jack且結果可見
- **THEN** 材料／Excel SHALL 計4Jack，DXF4個正確定位Jack reference；不只計unit一份

#### Scenario: 只改第二支的人工確認

- **WHEN** 只改第二Jack後確認，完整staging且未stale
- **THEN** SHALL 視為真正變更，重算全部actual投影pairs／score／diagnostics再提交；取消或改回全部原pieces仍按cancel／no-op

#### Scenario: Engineering-invalid 結果仍可匯出

- **WHEN** 使用者確認可解析但工程invalid的雙Jack並匯出
- **THEN** SHALL 完整呈現全部pieces與invalid reason／warning及來源，不為匯出重跑Solver或改verdict

### Requirement: 目標區域 multiset 不建立永久 Jack identity

TargetJackRegions SHALL 保留multiplicity與canonical排序，槽位不識別永久實體Jack。Shared兩lane仍須相同canonical local target multiset；result piece_index只識別當前ordered collection。不再建立共同target multiset或永久common Jack／target identity，不反轉或回寫local targets／placements。跨unit SHALL 使用全部actual physical投影pairs，不以local region相等／ordinal配對。人工移動後用全部actual位置重建比較，不重寫formal targets。RequiredJoints沿原三槽position／side與空槽identity，不隨target排序／壓縮；cache等價reuse仍重建當前slot facts。

#### Scenario: 輸入順序正規化與 persisted 拒絕

- **WHEN** 完整合法draft輸入targets[4,2]
- **THEN** SHALL 一次canonical採用[2,4]；persisted loader遇[4,2]仍拒絕而不修復排序

#### Scenario: 重複區域

- **WHEN** count2 targets=[2,2]
- **THEN** SHALL 保留兩個local2目標，各Jack在local2且隔合法Steel；不建或去重common target multiset

#### Scenario: 人工移動改變 ordinal

- **WHEN** 人工移動pieces改變Jack順序／piece_index
- **THEN** ordinal SHALL 隨當前local station順序，formal target multiset不改

#### Scenario: 共同對應不建立永久 Jack 身份

- **WHEN** local targets[2,2]或人工移Jack跨越原共同boundary
- **THEN** SHALL 保留local targets／placements，以全部投影facts比較，不建common mapping／永久Jack identity，不用fact數改每laneJackCount

#### Scenario: 目標排序不重排必要接點槽位

- **WHEN** local targets從[4,2]正規化為[2,4]而RequiredJoints三槽未排序
- **THEN** SHALL 保留必要position／side／空槽配對；不按target ordinal重排／複製required facts，等價cache仍重建slot identity

### Requirement: 自動配置只依各支局部目標而跨支撐比較不分區域

Engineering Hard Constraint：自動候選 SHALL 具有設定的JackCount，全部local actual regions的multiset符合該支自己的canonical TargetJackRegions。目標須存在於既有local effective piles切分的範圍；不存在 SHALL 提供明確local輸入錯誤並在local生成／cache使用前拒絕。Ordinary跨支撐 SHALL 不要求JackCount、targets或任何共同區域相同；不得因missing column、多共同boundary、column chain或目標無唯一共同mapping拒絕或後置filter。Shared內部既有相同count／canonical local targets、共用ordered pieces／全部local centers及local merged piles條件 SHALL 保持。所有跨unit比較 SHALL 使用actual projected全部Cartesian pairs，不依target／local region／ordinal。人工可離開自動targets但仍檢查全部actual spacing及原工程規則；geometry／numeric不可評估保留舊結果。

#### Scenario: 單Jack局部目標獨立

- **WHEN** A的target=[1]、B=[3]，各target存在且local候選符合
- **THEN** SHALL 可進全域搜尋；全部actual投影pair仍須>=500，不要求跨支撐同區

#### Scenario: 不同count可以相鄰

- **WHEN** A count2 targets=[1,3]、B count1 target=[2]且各自local有效
- **THEN** SHALL 各自生成並比較2actual pairs，不做strict max-count subset或ordinal配對

#### Scenario: 重複local targets仍約束全部Jack

- **WHEN** count2 targets=[2,2]
- **THEN** SHALL 兩Jack各在local2並符合既有中隔Steel；重複個數不去重，不轉common multiset

#### Scenario: 不存在的local目標仍拒絕

- **WHEN** 支撐沒有柱卻設定target=[2]
- **THEN** SHALL 在local搜尋／cache使用前以目標不存在拒絕，不能因取消common gate就忽略local輸入錯誤

#### Scenario: Y1A兩支都選第2區

- **WHEN** S13／S14各自local2存在但原共同柱列映射不唯一
- **THEN** SHALL 可進各自local搜尋，再以actual centers全pairs決定spacing；不承諾其他工程條件必有解

#### Scenario: 取消後置共同目標filter

- **WHEN** local候選已符合自己的target，但原共同map會一對多或共同actual multiset不同
- **THEN** SHALL 保留該local候選供新投影assembly，不以COMMON_TARGET_CANDIDATE_MISMATCH丟棄

#### Scenario: shared局部要求保留

- **WHEN** shared兩lane count或canonical local targets不同
- **THEN** SHALL 按既有shared輸入契約拒絕，不把ordinary獨立目標擴張成shared可不一致

#### Scenario: 人工跨local目標仍比較

- **WHEN** 人工移Jack至自己的target外且layout可解析
- **THEN** SHALL 不因target本身invalid，仍比較全部actual投影pairs；不足500按可解析engineering-invalid確認流程

#### Scenario: 失敗不提交部分新成果

- **WHEN** local target錯誤、保留geometry／shared gate失敗或數值無法認證
- **THEN** SHALL 保留舊result／來源，不改input或提交僅marker的半成品

### Requirement: 主畫面必須以摘要提供單一千斤頂設定入口
支撐詳情 SHALL 將原兩個數值按鈕整合為「千斤頂配置」區塊，包含目前構件草稿數量及完整目標區域的唯讀摘要，以及一個「設定…」按鈕。摘要 MUST 依目前構件草稿顯示全部目標且保留重複次數；與正式值不同時 SHALL 明示「尚未套用」，MUST NOT 宣稱草稿已套用；無修改時草稿與正式值相同；Zoning SHALL 維持獨立欄位。未選取有效支撐時 SHALL 清除前一支撐摘要並停用設定入口。原支撐表格數量／目標欄位的雙擊設定入口 SHALL 保留並導向同一構件草稿並開啟相同表單，不得繞過父層套用。

#### Scenario: 單支與雙支摘要

- **WHEN** 選取支撐的設定分別為 `1 / [2]`、`2 / [2,4]`、`2 / [2,2]`
- **THEN** 摘要 SHALL 分別顯示「1 支 · 目標第 2 區」、「2 支 · 目標第 2、4 區」、「2 支 · 目標第 2、2 區」
- **AND** 每個狀態 SHALL 只有一個明確的「設定…」按鈕，不另以原始陣列值作為詳情區按鈕文字

#### Scenario: 切換或清除選取

- **WHEN** 使用者從支撐 A 切換至 B，或清除有效支撐選取
- **THEN** SHALL 先完成A的整筆草稿離開處理，再載入B的乾淨草稿摘要，或顯示「尚未選取支撐」並停用「設定…」
- **AND** MUST NOT 留下 A 的配置摘要或可操作入口

#### Scenario: 從表格開啟

- **WHEN** 使用者雙擊支撐表格的千斤頂數量或目標區域儲存格
- **THEN** SHALL 開啟與「設定…」相同的完整設定表單，並載入該列支撐目前父草稿設定；其他列草稿須先處理，不覆蓋尚未套用的Jack修改

### Requirement: 設定表單必須依數量顯示完整目標欄位
設定表單 SHALL 以「千斤頂設定」為標題並顯示所編輯支撐編號，提供「1 支／2 支」互斥單選及左對齊的「目標區域 1／2」正整數輸入欄。數量 = 1 時第二組標籤與輸入欄 SHALL 隱藏且不佔表單列；數量 = 2 時兩組 SHALL 顯示且皆為必填。首次從一支增加至兩支且本次草稿無既有第二值時，第二值 MUST 留空，不複製第一值或猜測目標。欄位 SHALL 沿用正整數輸入，不新增依幾何限制的選項範圍或擅自改寫使用者值。

#### Scenario: 開啟單支與雙支設定

- **WHEN** 開啟父草稿數量 = 1 或 = 2 的支撐設定
- **THEN** SHALL 分別顯示一組或兩組目標欄位，且載入目前父草稿值
- **AND** 數量 = 1 時 MUST NOT 顯示停用的第二欄或留下其空白列

#### Scenario: 增加第二支仍需填寫目標

- **WHEN** 正式數量 = 1，本次首次選擇「2 支」後未填第二個目標即完成設定
- **THEN** SHALL 顯示第二組空欄並提示「請填寫目標區域 2。」
- **AND** MUST 保留正式數量、全部目標、成果、快取與 dirty state

#### Scenario: 同一彈窗往返切換數量

- **WHEN** 本次已有使用者輸入或正式載入的第二個值，使用者由 2 切為 1 再切回 2
- **THEN** SHALL 還原本次草稿第二值，切換本身 MUST NOT 提交資料
- **AND** 若最終以 1 支完成設定，帶回父草稿的資料 SHALL 只包含第一個目標；再次開啟後選 2 支 SHALL 從空白第二值開始

上述完成設定 SHALL 只更新父草稿，MUST NOT 提交Project；子表單初值 SHALL 讀目前父草稿。

### Requirement: 設定互動必須保留完整套用與原正式資料

數量與目前所需全部目標 SHALL 只在明確「完成設定」時一起驗證並帶回父層整筆工程草稿，MUST NOT 直接提交Project。數量切換、輸入、Tab或失焦 MUST NOT 單獨提交。說明 SHALL 為「可填寫相同區域，完成設定時依區域編號排序；整筆套用後才更新專案。」並保留槽位不建立永久Jack身份的語意。輸入錯誤、父草稿目標／相關版本過期或支撐不存在 SHALL 拒絕帶回、顯示原因並保留正式資料；輸入錯誤 SHALL 保留子草稿。合法正規化後無變更 SHALL 關閉；真正變更只更新父草稿，關閉子視窗並刷新明示尚未套用的摘要。成果影響確認與正式採用 SHALL 統一在父層整筆套用，確認取消 SHALL 保留全部父草稿。

子表單及父層單筆套用 SHALL 只依本構件完整Jack輸入的既有編輯規則驗證，MUST NOT 因雙路partner暫時仍為不同JackCount／TargetJackRegions而拒絕。既有全案驗證與計算仍 SHALL 在兩lane不一致時拒絕計算，不自動同步另一lane。

#### Scenario: 重複與反序目標
- **WHEN** 完成兩支目標[2,2]或[4,2]
- **THEN** SHALL 帶回父草稿[2,2]或[2,4]並保留重複；若等於父草稿原值 SHALL 為子表單no-op，不清除父草稿其他變更
- **AND** 正式資料、成果、cache與project dirty SHALL 不變

#### Scenario: 非法輸入可在原表單修正
- **WHEN** 必要目標為空白、0、負數、小數或非數字後按完成設定
- **THEN** SHALL 拒絕帶回並指出對應欄位，保留子草稿；父草稿原設定及正式state不變

#### Scenario: 取消成果影響確認
- **WHEN** Jack設定已帶回父草稿，之後父層套用的成果確認被取消
- **THEN** SHALL 保留原正式state及全部父草稿，可繼續編輯或取消，MUST NOT 先提交Jack

#### Scenario: 草稿過期或支撐消失
- **WHEN** 子視窗開啟後原構件、父草稿目標或相關版本已變更，再按完成設定
- **THEN** SHALL 拒絕帶回並提示重新開啟，不覆寫目前Project或另一筆草稿

#### Scenario: 取消或關閉設定
- **WHEN** 使用者點取消、按Esc或關閉子視窗
- **THEN** SHALL 只放棄本次子視窗變更，保留父草稿原Jack值、座標及斷點等其他輸入，正式state不變

### Requirement: 設定介面必須具備一致版面與鍵盤操作
表單 SHALL 將標籤放在欄位左側，目標欄位維持相同寬度，說明採次要文字層級；「取消」與「完成設定」置於右下，完成設定為主要操作並有可見焦點／預設操作辨識。錯誤 SHALL 按需顯示並可換行，初始空錯誤列 MUST NOT 留下大塊空白。主畫面摘要及彈窗在 Windows 100%／150% 顯示縮放下 SHALL 可完整閱讀及操作，長支撐編號與錯誤訊息 MUST 可換行或透過視窗調整完整檢視，不遮蔽按鈕。Tab SHALL 可依序到達可用控制項且跳過隱藏第二欄；目標欄位內 Enter SHALL 等同完成設定，Esc SHALL 取消；取消按鈕的鍵盤啟動 MUST NOT 被全域 Enter 處理誤轉成完成設定。

#### Scenario: 鍵盤完成設定

- **WHEN** 使用者以 Tab、方向鍵／空白鍵選數量，並在目標欄位內按 Enter
- **THEN** SHALL 依可見控制項順序完成操作並執行與「完成設定」相同的完整驗證
- **AND** 數量 = 1 時隱藏第二欄 MUST NOT 接受焦點

#### Scenario: 縮放與長訊息

- **WHEN** 在 Windows 100%／150% 顯示縮放下開啟單支／雙支設定，顯示長支撐編號及驗證錯誤
- **THEN** SHALL 保持欄位對齊、文字可閱讀及取消／完成設定按鈕可操作，不重疊或裁切必要內容
- **AND** 無錯誤的單支初始表單 SHALL 沒有第二欄或固定的大塊錯誤空白區

完成設定及目標欄Enter SHALL 只帶回父草稿，不以任何鍵盤路徑跳過父層整筆套用提交Project。

