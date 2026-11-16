# dxf-waler-loose-line-recognition Specification

## 閱讀導航

- **P0 現在必讀**：「固定合理寬度與材料辨識分離」及「對稱優先及競爭處理」，確認固定範圍與選擇政策。
- **P1 實作前閱讀**：本檔數值邊界、完整縱向資格、最大基數匹配、工程結果正規化及先競爭後細部 Requirements；共同接觸面見 [接觸面主規格](../dxf-waler-contact-face-recognition/spec.md)。 雙圍令分支另讀[雙圍令主規格](../dxf-double-waler-recognition/spec.md)。
- **P2 需要時再讀**：本檔來源隔離、單線與生命週期條款；另查 `dxf-waler-block-line-suppression`、`member-elevation-connections`、`dxf-waler-engineering-line-repair`。支撐／斜撐辨識與 Solver 可先跳過。

## Purpose

定義頂層圍令 LINE 在缺少端部封口時，如何藉由兩端對齊、穩定間距、固定合理寬度及完整長線的對稱匹配證據建立唯一來源外緣，並使配對／競爭歧義與未配對單線可追溯地留給人工處理，與其他來源共用既有正式接觸面流程。

分類：本 capability 是 **DXF Recognition Engineering Policy**；其數值不得被當成材料 hard constraint、Solver preference 或其他構件的共用容差。

## Requirements

### Requirement: 散線適用範圍與來源隔離

既有合法來源組在局部單支配對前 SHALL 先依新雙圍令規格評估整組 ≥700 mm；成功兩子構件不再被散線路徑合成單支。新路徑不修改原分組／跨 root 借線，未消費 LINE 及非雙圍令來源仍遵守以下全部政策。原圖塊路徑保持條款不排除本案合格寬組的雙圍令入口。

系統 SHALL 僅對第一／第二層圍令用途中、不屬於 root INSERT 的獨立頂層 LINE 使用本 capability。HATCH、MLINE、獨立 POLYLINE／LWPOLYLINE、圖塊自身及其他 member roles SHALL 維持各自來源路徑。

候選 SHALL 限於同一來源圖層及相同合法圍令用途組；既有高程、獨立來源／人工資料、assembly 與一來源一模型契約 SHALL 仍限制可整合範圍。系統 MUST NOT 因新的幾何配對可成立而跨越既有禁止整合的來源邊界、把缺高程當零，或猜配保存的來源資料。已可證明分離的完整構件 MUST NOT 因鄰近長線而被合成較寬構件。

圖塊重複 LINE 略過 SHALL 先按原 capability 執行；只有其留下的 active LINE 才可進入本 capability。原始 source handles、layer、用途及 WCS 幾何 SHALL 保留；圖塊外 LINE MUST NOT 回流為圖塊證據。

#### Scenario: 沒有封口的兩條散線可一起辨識
- **WHEN** 同來源圖層、同用途且允許整合的兩條頂層 LINE 通過本 capability 的全部候選條件，但兩端沒有端板
- **THEN** 系統 SHALL 評估其來源外緣，而非只因缺封口拒絕
- **AND** MUST NOT 補造任何實體端板

#### Scenario: 不同用途或不相容高程不配對
- **WHEN** 兩線幾何符合但分屬不同圍令用途組、不同來源圖層，或被既有高程／獨立來源規則禁止整合
- **THEN** 系統 MUST NOT 將兩線組成一支圍令
- **AND** 來源及其既有問題 SHALL 保留

#### Scenario: 圖塊與特殊來源保持原路徑
- **WHEN** 同一圖面包含 root INSERT、HATCH、MLINE、POLYLINE 及 Strut LINE
- **THEN** 本 capability MUST NOT 改寫其來源辨識門檻、原始來源身分或材料資格

#### Scenario: 雙圍令限定行為
- **WHEN** 原 source assembly 自身支持唯一雙圍令
- **THEN** 系統 SHALL 在原範圍分流，不重設 grouping／單支寬度政策

### Requirement: 固定合理寬度與材料辨識分離

散線 geometry candidate 的合理寬度 SHALL 為固定、包含等號的連續區間：`250.0 mm <= measured orthogonal width <= 467.0 mm`。系統 SHALL 使用 `WALER_LOOSE_REASONABLE_WIDTH_MIN_MM = 250.0`、`WALER_LOOSE_REASONABLE_WIDTH_MAX_MM = 467.0` 或功能等價且名稱清楚的 immutable recognition policy constants；實測值 MUST 為有限正數。

固定值的初始依據是目前材料平面寬度 300～417 mm 上下各保留 50 mm；此為政策來源說明，不是 runtime 計算。系統 MUST NOT 由 Material Specs 的 min／max、新增／刪除、空集合、RC-only、材料辨識結果或 UI margin 改變此區間、令其 unavailable，或反向改寫 geometry candidate。

固定區間只篩選幾何候選，MUST NOT 新增合法材料型號、代表已唯一配對型號，或以原材料型號 `±1.0 mm` 唯一匹配取代它。既有材料辨識、RC／HATCH 優先及人工材料流程 SHALL 保持；未唯一匹配材料 MUST NOT 反向撤銷已成立的散線 geometry envelope。既有 downstream material completion blocker 若本來適用 SHALL 仍獨立成立。外緣及量得寬度 MUST NOT 吸附、縮放或取整成材料標準值。

#### Scenario: 區間兩端均合格
- **WHEN** 候選實測寬度分別為 `250.0` 或 `467.0 mm`，其他條件成立
- **THEN** 兩者 SHALL 通過寬度篩選

#### Scenario: 區間外不能以顯示取整放行
- **WHEN** 候選寬度為 `249.999` 或 `467.001 mm`
- **THEN** 該候選 MUST 不通過寬度篩選

#### Scenario: 非標準寬度仍能辨識來源
- **WHEN** 固定區間內的唯一合格散線配對量得 `370.0 mm`，但沒有型號在原材料匹配容差內唯一符合
- **THEN** 系統 SHALL 保留 `370.0 mm` 及合格來源外緣
- **AND** MUST NOT 自動改成 350 或 400 mm，也不得僅因型號未唯一匹配而撤銷此幾何候選

#### Scenario: 空材料或只有 RC 不使幾何辨識 unavailable
- **WHEN** Material Specs 為空、只有 RC 或沒有可解析 H 型鋼 B 值，而散線通過全部幾何資格
- **THEN** 系統 SHALL 仍按固定 250～467 mm 評估 geometry candidate，不產生本 capability 的材料寬度參考缺失錯誤
- **AND** 材料型號與完成資格 SHALL 另沿既有 downstream contract 處理

#### Scenario: 新增或刪除材料不改散線幾何政策
- **WHEN** 幾何、來源資格及散線政策相同，使用者新增或刪除材料規格
- **THEN** 候選寬度區間、支持資格及 geometry envelope SHALL 不因材料清單改變
- **AND** 既有材料辨識的結果變動 SHALL 不反向重新選外緣

### Requirement: 數值邊界

對每個候選配對，系統 SHALL 在其共同長方向將起終點排序後比較縱向投影區間；起點差與終點差 MUST 分別 `<= 5.0 mm`。共同區間 MUST 為正長度，且來源線長度 SHALL 符合原一般構件最小長度。單純總長相同或中點相近 MUST NOT 代替兩端檢查。

系統 SHALL 在共同縱向區間的兩端，分別量取兩條 supporting lines 沿共同法向的橫向間距 d0、d1；候選 MUST 不交叉，且 `abs(d1 - d0) <= 1.0 mm`。這是散線的嚴格平行資格，MUST NOT 只因通過原 2° 方向初篩而放行。

對稱配對的誤差 SHALL 是一條線對 canonical symmetry axis 鏡射後，與另一條線在該候選完整 eligible principal interval 兩端的橫向偏差最大值；該值 MUST `<= 1.0 mm`。不得只比較中點、局部重疊段，或將 1 mm 解讀成對稱軸可移動 1 mm而放大成兩倍鏡射誤差。

以上 gate 均包含等號；不得用顯示取整、額外寬鬆 epsilon、長度百分比、共用端點／去重容差或 topology recovery 的同值 5 mm 規則放寬。整體旋轉、平移、線方向反轉、來源列舉順序 SHALL 不改變幾何等價結果。

#### Scenario: 起終點各恰好 5 mm
- **WHEN** 共同長方向上的起點差與終點差均為 `5.0 mm`，其他條件合格
- **THEN** 兩端對齊資格 SHALL 成立

#### Scenario: 任一端超過 5 mm
- **WHEN** 起點或終點差為 `5.001 mm`，即使總長相同或差值低於較長線的 5%
- **THEN** 該候選 MUST 不通過兩端資格

#### Scenario: 間距變化的等號邊界
- **WHEN** 共同區間兩端間距的差分別測為 `1.0` 與 `1.001 mm`
- **THEN** 前者 SHALL 通過平行資格，後者 MUST 不通過

#### Scenario: 鏡射誤差的等號邊界
- **WHEN** 多線對稱候選的最大鏡射偏差分別為 `1.0` 與 `1.001 mm`
- **THEN** 前者 SHALL 可作為對稱支持；後者 MUST NOT 計入該軸的對稱支持

#### Scenario: 兩端張開不以中點對稱放行
- **WHEN** 線中點看似成對，但在共同區間一端的鏡射誤差或間距變化超過界線
- **THEN** 系統 MUST 拒絕相應資格

#### Scenario: 旋轉及反向不改資格
- **WHEN** 同一組幾何整體旋轉／平移、LINE 起終點反向或來源順序置換
- **THEN** 門檻判定、支持數、選出外緣與歧義狀態 SHALL 幾何等價

### Requirement: 支持主要長線的完整縱向資格

每個 canonical symmetry-axis hypothesis SHALL 有由 candidate outer rails 確定的 canonical u-axis 及 principal longitudinal range／interval；所有 supporting major lines SHALL 使用同一參考，不得依各配對縮短參考區間以湊支持。系統 SHALL 只計入可與兩外緣表達相同主要縱向範圍的 distinct geometric major lines。

每條計票線 MUST 同時符合 applicable source／integration gates、原一般最小長度、與 candidate common longitudinal direction 相容，且按 canonical u-axis 排序後，start 與 candidate principal range 起點差 `<= 5.0 mm`、end 與其終點差 `<= 5.0 mm`，並有正長有效共同區間。其 applicable mirror relationship MUST 在完整 eligible principal interval 上以 `<= 1.0 mm` 成立；不得只因中間一小段局部對稱計一整票。

較短或局部來源線 SHALL 不增加 major-line support count；winner 確定且競爭解析後，才可依 source/detail ownership 規則評估其細部歸屬。系統 MUST NOT 新增百分比 coverage gate，或使用原 5% length rule 取代兩端各 `<= 5.0 mm`。

#### Scenario: 完整同長內線提供支持
- **WHEN** interior LINE 與 20 m outer rails 表達相同主要縱向範圍，且通過方向、兩端、鏡射及來源資格
- **THEN** 該 distinct geometric line SHALL 可參與該軸的最大匹配或軸上支持計數

#### Scenario: 中間 1 m 短線不增加長線支持
- **WHEN** outer rails 長 20 m，只有中間 1 m 的 interior LINE 恰好在局部鏡射位置
- **THEN** 該線 MUST NOT 增加 symmetry support count
- **AND** 它 SHALL 僅在 winner／競爭處理後被評估是否為可歸屬細部

#### Scenario: 支持線兩端各 5 mm 包含等號
- **WHEN** 支持線相對 candidate principal range 的 start、end 差均 `<= 5.0 mm`，其中可恰為 `5.0 mm`，其他資格成立
- **THEN** 該線 SHALL 通過縱向支持資格

#### Scenario: 支持線任一端 5.001 mm 不計票
- **WHEN** supporting LINE 的 start 或 end 差為 `5.001 mm`，即使另一端與局部鏡射皆合格
- **THEN** 該線 MUST NOT 計入該軸的 support count

#### Scenario: 局部短細線不改 symmetry winner
- **WHEN** 只增加／移除不能通過完整縱向資格、也不構成其他有效主要候選的局部短細線
- **THEN** 原有 symmetry support counts 與 winner SHALL 不變
- **AND** 細部歸屬與 provenance SHALL 在競爭分析完成後另行評估

### Requirement: 對稱支持使用最大基數一對一匹配

對每個 canonical symmetry-axis hypothesis，系統 SHALL 先建立 eligible supporting-line set 並將完全重合、僅是來源重複表示的 LINE 正規化為 distinct geometric major lines，保留其全部 source handles。數值正規化後與 axis 重合的 eligible line SHALL 可單獨提供一條 axis support，且 MUST NOT 再參與 left-right matching；1 mm mirror tolerance MUST NOT 另作 axis band。其餘 eligible lines SHALL 按完整 principal interval 位於 axis 哪一側分為 left／right；跨軸且不與 axis 重合的線不得藉局部側別當單側支持。

只有左右線都通過完整 supporting-line longitudinal qualification、mirror error `<= 1.0 mm` 及其他 applicable source／integration gates 時，系統 SHALL 建立 left-right eligible edge。固定 250～467 mm 篩選的是 candidate outer-rail pair，MUST NOT 重套為每組內部鏡射 edge 的間距門檻。系統 SHALL 在完整 eligible graph 上使用 **maximum-cardinality one-to-one matching**；每條 distinct geometric line最多出現在一組 matched pair，MUST NOT 以 input order、source handle order、CAD layer iteration、candidate enumeration order、first-match、greedy nearest 或浮點偶然排序決定 matching。

支持數 SHALL 固定為 `support_count = 2 * matched_pair_count + eligible_axis_line_count`，計數對象是不同幾何主要長線，不是 raw handle、重合表示或局部 segment 數。任何等基數多解 SHALL 依下一 Requirement 比較 normalized engineering outcome，不得添加 mirror error 總和、材料接近度等隱藏偏好。

#### Scenario: 近鄰多邊仍求完整最大匹配
- **WHEN** 同一 canonical axis 0、外緣 -175／175 mm 的合格候選內，left 為 `-100.0、-100.7`、right 為 `99.8、100.5 mm`，各線皆通過完整縱向資格
- **THEN** 四條內線之間 SHALL 建立全部合格 edges，內線 matching cardinality SHALL 為 2
- **AND** 加上唯一外緣配對後 matched_pair_count SHALL 為 3、support_count SHALL 為 6；source／LINE permutation MUST NOT 改變此計數

#### Scenario: 最近配對不能犧牲最大基數
- **WHEN** 相同外緣內 left 為 `-100.0、-100.7`、right 為 `99.0、100.5 mm`，L=-100.0 可接兩個 right，而 L=-100.7 只可接 100.5
- **THEN** 系統 SHALL 使用內線兩組配對的最大匹配
- **AND** MUST NOT 因先將 -100.0 與最近的 100.5 配對而只留下內線一組匹配

#### Scenario: 軸上線不能重複計數
- **WHEN** 一條符合全部縱向及來源資格的線與 canonical axis 重合
- **THEN** 它 SHALL 增加 eligible_axis_line_count 一次
- **AND** MUST NOT 同時當成 left／right vertex 或參與另一組 pair

### Requirement: 最大匹配的工程結果正規化

對同一 canonical axis，系統 SHALL 評估所有 maximum-cardinality matchings 的 normalized engineering outcome。Normalization SHALL 比較完整的 supported distinct geometric line set、selected outer rails、major-line ownership、internal-detail ownership、remaining／unassigned principal-line set 及 downstream competition facts；raw pairing edge 的表示差異不是獨立工程事實。內部／剩餘歸屬在此是先完成全部候選與競爭分析後的結果投影，不得為正規化先消耗來源或吸收細部。

只有所有 maximum-cardinality matchings 的上述 facts 完全相同時，系統 SHALL 視為一個 engineering outcome，不因配對表示不同報歧義。相同 outer rails 或相同 support_count 單獨均不足以證明等價；任一 matching 造成 supported-line set、外緣、來源／細部歸屬、剩餘候選或任何影響 formal Waler／competition 的 facts 不同時，系統 SHALL 回報 blocking **symmetry pairing ambiguity**，例如 `WALER_LOOSE_SYMMETRY_PAIRING_AMBIGUOUS` 或功能等價且原因明確的 code。

發生此 ambiguity 時，系統 MUST NOT 選第一個 maximum matching、按 handle 排序挑一個、以 mirror error 總和／材料寬度作次排名，或挑任一 pairing 繼續 formalize。它亦 MUST NOT 被當成「完全無可靠 symmetry」而啟用 unique widest fallback。數值 precision 僅正規化同一幾何事實，不擴張 locked gates 或把不同 supported-line set 當成相同。

#### Scenario: 等價 maximum matchings 不製造假歧義
- **WHEN** 外緣 -175／175、axis 0，內線為 left `-100.0、-100.7`、right `99.8、100.5 mm`，所有線縱向合格，兩種內線 perfect matching 最終支持同一六線集合，且所有外緣、ownership、剩餘及競爭 facts 相同
- **THEN** 系統 SHALL 正規化為同一 engineering outcome，不因 raw pairing 表示不同報歧義
- **AND** 任意 source／candidate 順序 SHALL 保持同一 support_count 及 outcome

#### Scenario: 等基數但支持集合不同必須歧義
- **WHEN** 同一 axis 0 及外緣 -175／175 的完整長線內，left 為 `-100.0、-100.7`、right 只有 `100.0 mm`，兩種 maximum matching 各支持不同的一條 left，其他來源 gates 合格
- **THEN** 系統 SHALL 回報 symmetry pairing ambiguity，即使 support_count 與 selected outer rails 相同
- **AND** MUST NOT 挑其中一組後把另一條 left 吸收為細部來掩蓋差異

#### Scenario: 支持集合相同但歸屬或競爭不同仍歧義
- **WHEN** maximum matchings 的支持集合相同，但 normalization 發現 major／internal-detail ownership、剩餘主要候選或 downstream competition facts 不同
- **THEN** 系統 SHALL 回報 symmetry pairing ambiguity，不以相同幾何外寬當成工程等價

### Requirement: 對稱優先及競爭處理

系統 SHALL 依完整縱向資格、maximum-cardinality matching 及 normalized engineering outcome 評估多線對稱。僅兩條外緣天然具有中間軸 MUST NOT 單獨構成可靠對稱支持；除外緣配對外，SHALL 至少有一條不同的合格主要長線支持同軸排列（位於軸上或有另一條 matched 鏡像線）。重合來源的重複表示 MUST NOT 增加支持長線數。

存在可靠多線對稱候選時，系統 SHALL 優先選可解釋最多不同主要長線的對稱軸，並使用該軸兩側符合合理寬度的最外成對來源長線。只有相同軸、相同外緣且全部 normalized engineering facts 相同的等價候選 SHALL 合併視為同一解。最高支持數同時具有多個幾何不等價的軸／外緣且無法唯一決定時，系統 MUST 回報 blocking ambiguity，MUST NOT 降級到最寬、選最接近材料標準值、按順序或來源 ID 決勝。

實際支持的 eligible major lines SHALL 依 normalized symmetry outcome 保留來源及主要線歸屬，不得先降為 internal detail 以移除競爭。其他來源的細部／剩餘歸屬 SHALL 遵守「競爭解析先於細部吸收」，MUST NOT 靜默消失。

#### Scenario: 六線斷面優先於旁邊更寬配對
- **WHEN** 同長對齊長線的橫向位置是 `0、12、169、181、338、350、450 mm`，前六條唯一支持中心 `175 mm` 的多線對稱，且其餘條件合格
- **THEN** 系統 SHALL 選擇 `0～350 mm` 外緣及 350 mm 寬度
- **AND** 450 mm 線 SHALL 留供其他候選或錯誤來源處理，不因 450 mm 仍在合理區間而覆寫對稱結果

#### Scenario: 同支持數的對稱軸競爭
- **WHEN** 六條同長線的位置是 `0、100、200、300、400、500 mm`，中心 200 與 300 mm 各支持五條線、400 mm 外寬，且無其他可唯一區分的來源事實
- **THEN** 系統 MUST 保留 blocking ambiguity
- **AND** MUST NOT 同時提交兩支共用主要線段的圍令，亦不得以 500 mm 的全局外寬放行

#### Scenario: 支持數較多的軸優先
- **WHEN** 同一競爭集合中一軸支持六條不同主要長線，另一不等價軸只支持四條，且候選均符合其他資格
- **THEN** 系統 SHALL 優先採六條支持者，不因另一候選更寬而改選

#### Scenario: 重複畫線不增加票數
- **WHEN** 一候選軸的部分幾何以多個完全重合且等價的 LINE 重複表示
- **THEN** 系統 MUST NOT 因重複表示增加對稱支持數或改變 winner
- **AND** 所有來源 handles SHALL 保留追溯

### Requirement: 無可靠對稱時採唯一最寬配對

完全沒有可靠多線對稱時，系統 SHALL 在符合全部 gate 的配對中採用唯一最大實測正交寬度者；兩條有效長線即可形成此 fallback，不要求內部細部線或端板。寬度不等時 MUST NOT 為靠近標準材料尺寸而選較窄者。

相同最寬度存在不同位置或不同來源解釋且不能唯一決定時，系統 MUST 回報 blocking ambiguity。不可區分只允許既有數值正規化精度，MUST NOT 把 1 mm 對稱容差另用為寬度排名的平手帶。

相互獨立、不爭用主要來源且幾何上可唯一分離的候選 SHALL 可分別形成圍令；來源共享、實體區域重疊且無法唯一分配的候選 MUST NOT 由貪婪選取、連鎖接近或全局最寬強行合併／拆分。

#### Scenario: 只有兩條合理長邊
- **WHEN** 只有兩條同長對齊 LINE，相隔 450 mm、無端板，全部 gate 合格
- **THEN** 系統 SHALL 可選該唯一配對建立來源外緣

#### Scenario: 不對稱集合取最寬
- **WHEN** 候選集合沒有可靠多線對稱，且唯一最寬合格配對寬 450 mm，另有較窄的合格配對
- **THEN** 系統 SHALL 選 450 mm 配對，不要求精確匹配材料型號

#### Scenario: 等寬且重疊的候選不猜測
- **WHEN** 沒有可靠對稱且兩個不等價候選同為最寬、爭用主要來源而不能唯一分離
- **THEN** 系統 MUST 回報歧義，不依來源順序任選

#### Scenario: 兩組獨立圍令
- **WHEN** 兩個候選來源互不爭用且可唯一分離，每個都通過全部資格
- **THEN** 系統 SHALL 分別建立來源外緣，不要求整個圖層只有一個 winner

### Requirement: 競爭解析先於細部吸收

major line／internal detail SHALL 是 recognition outcome 中的角色，MUST NOT 僅憑位於外緣 corridor 內、比較靠中間、比較短、source order 或 drawing layer order 事先分類。一條 LINE 若符合 major candidate qualification，SHALL 先參與主要候選及 competition；不能因已暫選另一支圍令就從候選輸入移除。

系統 SHALL 依序完成：建立全部 qualified major-line pair candidates、建立全部 reliable symmetry hypotheses 及其匹配結果、建立 candidate competition graph／sets、解析唯一 winner 或 blocking ambiguity，最後才評估 internal-detail absorption。此順序是工程決策的優先契約，不限制等價的純分析實作；系統 MUST NOT 使用 winner-first greedy absorption、corridor-first swallowing 或依處理順序先消耗來源。

選定構件來源 SHALL 至少明確區分 selected outer rails、normalized symmetry outcome 實際支持的 eligible major lines、有 source-direct evidence 連接兩側的 end plate／detail，以及經競爭分析後不再參與其他 valid／competing major candidate、並符合既有 detail ownership 規則的其他 interior source。僅位於 corridor 內不足以構成最後一類資格。

interior LINE 同時是另一個有效 major candidate 的證據時，MUST 保留在 competition set，直到競爭唯一解決或回報 blocking ambiguity；在此之前 MUST NOT 被吸收為 detail。較短來源雖不符合某長構件的 symmetry 支持資格，若符合另一個主要候選的資格仍 SHALL 先參與該候選。無法唯一分配來源的 ambiguity MUST NOT 以清除／吸收內線解除。

#### Scenario: corridor 內的第二支 rail 先參與競爭
- **WHEN** 一條 interior LINE 位於某候選外緣 corridor 內，同時可與其他線形成另一個 qualified major candidate
- **THEN** 系統 SHALL 先將其保留在全部候選與競爭分析中
- **AND** MUST NOT 因先處理第一個候選就把該線當 detail 消耗

#### Scenario: 競爭未唯一解決不得吞掉來源
- **WHEN** 兩個有效候選共用 interior major-line evidence，且依完整 matching／ranking 契約仍不能唯一分配
- **THEN** 系統 SHALL 保留 blocking ambiguity 與該來源
- **AND** MUST NOT 以 detail assignment 隱藏候選或先建立 formal winner

#### Scenario: 不競爭的局部細部在 winner 後歸屬
- **WHEN** winner 與競爭已唯一解析，局部 interior source 不再參與任何其他 valid／competing major candidate，且符合既有 detail ownership 證據
- **THEN** 該來源 SHALL 可歸屬為 internal detail 並保留 provenance
- **AND** MUST NOT 回頭增加 symmetry support count

#### Scenario: 較短仍可能是另一個主要候選
- **WHEN** 一條線相對 20 m 圍令太短，不能提供其對稱支持，但自身與其他線形成合格的較短主要候選
- **THEN** 系統 SHALL 先分析該較短候選及其 competition，而非僅因短或位於 corridor 內就歸為 detail

### Requirement: 單線與剩餘來源不得自動正式化

新辨識及重辨識時，未能形成有效配對的頂層圍令 LINE SHALL 保留 blocking error 與來源幾何，MUST NOT 經單線 `existing_centerline`、候選去重、一般 fallback、確認動作或預覽選取自動成立正式圍令。多段共線但仍無第二側外緣的來源 SHALL 亦不得藉合併成單工程線規避。

系統 SHALL 在全部主要候選／matching／competition 解析後，依「競爭解析先於細部吸收」將可歸屬的內部細部及有直接來源連接證據的端板保留為構件來源，不將合法端板誤列孤線。僅因位置在外緣內部或附近不足以吞掉其他來源；無法歸屬的殘線 SHALL 另列錯誤，MUST NOT 自動刪除 DXF、排除來源或把其來源身份移給已選構件。

使用者 SHALL 可沿既有來源排除流程處理錯誤，或修改原始來源後重新辨識。只有已符合既有專用人工正式化資格的 exact Review member，才可由原工具採用人工工程線；本 capability MUST NOT 偽造正式 member 或擴大人工工具權限以消除錯誤。

#### Scenario: 獨立單線列錯誤
- **WHEN** 來源只有一條未排除圍令 LINE
- **THEN** 系統 SHALL 顯示可定位的錯誤來源並阻止未處理來源完成匯入
- **AND** MUST NOT 建立 automatic formal 單線 Waler

#### Scenario: 配對後剩餘線不變成另一支
- **WHEN** 一組長線成功配對但外側另有未歸屬單線
- **THEN** 已選構件 SHALL 保留，剩餘單線 SHALL 另留錯誤來源
- **AND** MUST NOT 靜默吞線或將剩餘線自動正式化

#### Scenario: 既有端板不誤列孤線
- **WHEN** 合格長邊配對有直接連接兩側的來源端板
- **THEN** 端板 SHALL 保留為構件來源細節，不另建立單線錯誤或另一支圍令
- **AND** 不得因此放寬長邊配對的數值 gate

#### Scenario: 排除錯誤來源後重建
- **WHEN** 使用者依原流程明確排除未配對來源
- **THEN** 系統 SHALL 重建 active candidates、Review 問題與完成資格
- **AND** 原始 DXF 及其他未解決問題 SHALL 保持

### Requirement: 新來源外緣使用共同工程 truth 與生命週期

成功結果 SHALL 保留 exact source handles、兩側有限實體長邊、內部細部、暫定軸、代表正交寬度及選擇理由；失敗／競爭結果 SHALL 保留相關來源、候選幾何、實測門檻及可理解原因。對稱 evidence SHALL 能追溯 eligible supporting-line set、maximum matching cardinality、eligible axis lines、support_count 及 normalized ownership／remaining／competition facts。Review／debug SHALL 可區分對稱成功、最寬 fallback、symmetry pairing ambiguity、不同軸對稱競爭、等寬競爭、單線及數值資格失敗。

成功散線來源外緣 SHALL 進入既有共同 contact-face／unique-first finalization。對稱軸或配對中線 MUST NOT 直接作為正式圍令接觸面；來源成功不豁免側向證據、連接、重疊、材料確認、高程或其他完成 gate。沒有封口的辨識 MUST NOT 產生虛擬端板供其他來源略過使用。

來源排除／恢復、原始幾何或其他真正影響來源資格／geometry outcome 的輸入改變時 SHALL 重新評估受影響的候選與確認資格。同 fingerprint 的 loose-line geometry candidate cache SHALL 僅在 recognition policy／version、5／1／1 mm、固定 250／467 mm 與其他相關來源／幾何輸入一致時重用。Material Specs width set、runtime margin 或其 snapshot MUST NOT 作為本 capability 新增的 geometry policy／cache identity，材料集合變動本身 MUST NOT 必然使散線 geometry candidate 失效；既有 downstream material recognition 的 cache／replay 契約 SHALL 保持，不新增第二套材料失效政策。

有效人工 decision SHALL 按原 identity／fingerprint 契約優先；新的來源集合不相符時 SHALL 待確認而不猜配舊資料。已完成 Project 開啟／保存 SHALL 不因本 capability 重辨識或改寫 rows，Project／Review schema SHALL 維持。

#### Scenario: 成功外緣不代表可直接匯入
- **WHEN** 散線已選出唯一外緣，但沒有可靠支撐側證據
- **THEN** 系統 SHALL 保留來源成功 facts 並產生原 contact-face unresolved blocker
- **AND** MUST NOT 以對稱軸替代正式接觸面

#### Scenario: 政策變更不重用過時候選
- **WHEN** saved Review 的來源 fingerprint 相同，但散線辨識政策／version、5／1／1 mm 或固定 250／467 mm 政策與 cache 不同
- **THEN** 系統 SHALL 重辨識並依目前結果重驗人工 replay／confirmation
- **AND** MUST NOT 直接恢復舊 automatic 單線成功結果

#### Scenario: 材料集合改變不新增幾何 cache 失效
- **WHEN** source geometry、來源資格及固定散線 recognition policy 相同，僅 Material Specs 改變
- **THEN** 本 capability SHALL 不因寬度清單 snapshot 不同而另行使 geometry candidate cache 失效
- **AND** material recognition 及其必要的既有 cache／replay 更新 SHALL 沿原 contract，MUST NOT 反向改變散線外緣

#### Scenario: 已完成人工資料不因開檔改寫
- **WHEN** 使用者開啟或保存既有 completed Project，或同 identity 的有效人工正式化可合法重播
- **THEN** 系統 SHALL 維持其原完成／人工資料契約
- **AND** MUST NOT 僅因散線自動政策變更刪除既有正式 rows 或人工 authority
