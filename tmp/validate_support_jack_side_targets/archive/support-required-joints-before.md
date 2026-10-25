# 支撐必要接點規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「主畫面每支支撐可設定三組斷點」、「Jack 側別只限制斷點所在分區」、「算術不可達的必要位置必須警告並停止自動求解」。
- **P1 實作前閱讀**：候選工作讀「必要位置必須參與候選生成」與「搜尋不能把不同構件前綴當成可替換狀態」；shared／cache／人工工作依對應 Requirements 閱讀。
- **P2 需要時再讀**：schema4 讀 `../project-input-row-schema/spec.md`；人工提交讀 `../support-editor-result-mutation/spec.md`；評估順序與分數讀 `../support-shim-joint-validation/spec.md`。設計與驗證歷程見 `../../changes/archive/2026-10-17-add-required-support-joints/`。

## Purpose

材料累積整數 mm 精確命中、同區完整 Jack 側別及 4780 等已證明算術不可達的預檢已完成實作與驗證。必要接點沿用既有 Shim 尺寸、數量、位置、禁區及 Gap 契約，不改變原有工程規則。

定義每支主畫面三組從 FromWaler 起算的一般材料斷點，以及該點所在柱間區域的 Jack 全構件側別，支援自動候選、雙路共用排列與人工共用驗證。接點、側別及既有工程限制同時成立；不強制相鄰內外交錯，並區分有限搜尋失敗與已證明衝突。

下文 [4500] 等位置清單僅表示啟用槽位的搜尋投影，並非 persisted payload；正式資料是 Project delta 的三筆位置／side 物件。空設定表示三個槽位全未啟用，不是 persisted 空陣列。

## Requirements

### Requirement: 精確位置必須採單一可辨識的數值模型

必要位置 SHALL 使用排除 bool 的整數 mm，正式 boundary SHALL 從已 normalized 完整 pieces 以整數加法建立，匹配 SHALL 使用精確整數相等。raw 幾何 L_geom 與 Solver L_nom 的既有 rounding SHALL 明確分開；正式範圍 SHALL 用 L_nom，MUST NOT 以重新 round 必要位置、float 容差、位置 bucket、Column station dedup 或幾何容差讓未命中位置通過。未 normalized 的非整數 pieces／context MUST NOT 由此功能偷偷截斷或 round；人工入口既有正規化 SHALL 保留，但 facts SHALL 指向正規化後布局。此 feature 驗收材料累積 station；物理 Gap allocation 或渲染距離 MUST NOT 取代此匹配。

#### Scenario: raw 幾何與整數 station 分開

- **WHEN** raw 軸長 10780.4、Solver 正式長 10780，必要位置 4500
- **THEN** 正式 nominal 模型 SHALL 比較完整 normalized pieces 的 boundary 與 4500，不將 0.4 mm 差額攤入位置或拿 Preview 縮放後的距離當匹配值

#### Scenario: 近鄰位置不經容差合併

- **WHEN** 同一支或 shared 兩 lane 的要求為 4500 與 4501
- **THEN** canonical 位置 SHALL 保留兩個獨立數值；只在 4500 有 boundary 不足以滿足 4501

#### Scenario: 必要位置及 direct input 不偷偷 round

- **WHEN** 必要位置是 4500.5，或非 normalized direct pieces 帶非整數長度
- **THEN** SHALL 回報輸入模型不符，不以截斷／round／isclose 變成 4500 接點；既有人工 normalizer 的原始輸入與其正式布局 SHALL 明確區分

### Requirement: 算術不可達的必要位置必須警告並停止自動求解

自動入口 SHALL 在輸入及有效材料來源驗證後、Phase 1 cache lookup／生成及 Phase 2 前，以有效可購買 Steel 料長、至多設定數量的 600 mm Jack、零或一塊合法 Shim 檢查每個必要位置的必要算術可達性。可達集合 SHALL 包含所有合法 prefix 長度；MUST NOT 用有限 candidate／beam／DP retention 截斷作不可達證明。預檢 MAY 放寬順序、placement、禁區、存量及右側構件以建立保守超集合；被此超集合排除的位置才 SHALL 視為已證明算術不可達。取消或未完成的計算 MUST NOT 視為不可達。現有 500 mm Steel 級距、Jack600 與 Shim100／150／200／300 下的 4780 mm SHALL 不通過；尺寸來源改變 SHALL 依有效集合判斷，MUST NOT 自行新增 Steel 級距規則或硬編碼所有 Project 均為 50 mm 模數。

自動targets在斷點區域有m支Jack時，inside的prefix SHALL 至少含m支，outside的prefix SHALL 至多含JackCount−m支；可達超集合 SHALL 納入這些必要數量界，m=0不虛構限制。MUST NOT 將人工target preference升為hard constraint。

任一必要位置或其必要側別組合已證明不可達時 SHALL 跳警告，列出支撐、指定 mm 與適用尺寸原因，停止整次自動求解，不產生或採用部分結果／cache updates，保留此次操作開始時 committed state。MUST NOT round、刪除位置、改成鄰近位置或使用 Gap 補足。預檢通過 SHALL 僅代表必要條件成立，所有位置仍須在同一完整布局中滿足，整支最多一塊 Shim 的上限 SHALL 不因多點或雙 Jack 增加。

算術不可達與資料格式 SHALL 分開；範圍內真整數 4780 MAY 保存／恢復設定，但 SHALL 阻擋自動求解。可解析人工布局 SHALL 保留既有 engineering-invalid 確認保存契約，正式 evaluator MUST NOT 因預檢通過略過 missing／kind／其他工程 issues。

#### Scenario: 4780 警告且不進入求解

- **WHEN** 使用現有 500 mm Steel 級距、Jack600、最多一塊合法 Shim，範圍內必要位置含 4780
- **THEN** SHALL 在 Phase 1 cache lookup／生成及 Phase 2 前警告該 Strut 的 4780 mm 無法由適用尺寸精確組成，停止整次求解
- **AND** SHALL 保留此次操作開始時 committed results／cache，不自動改成 4750、4800 或其他位置

#### Scenario: 4500 接點可達但指定內側不可達

- **WHEN** 單Jack、其自動target與r4500同區、side=inside，Steel都是500倍數且Shim為既有合法尺寸
- **THEN** SHALL 依prefix必含Jack600與合法Shim的算術條件證明不可達，搜尋前指出支撐／槽位／位置／side／尺寸衝突並停止；不能改成outside或any

#### Scenario: 非 500 倍數可由 Jack 與 Shim 組成

- **WHEN** Steel4000、Jack600、Shim150、Steel5000 的排列要求 4750，Steel／Steel 端型且 Column／Beam／端部與其他配置均合法
- **THEN** 預檢 SHALL NOT 單因 4750 不是 500 倍數拒絕；正式 evaluator SHALL 以 Shim150／Steel5000 的 4750 交界精確命中
- **AND** Jack600／Shim150 的 4600 交界 SHALL 仍不符合至少一側 Steel 規則

#### Scenario: 50 倍數不是充分條件

- **WHEN** 必要位置是 50 的倍數但不在有效尺寸的 prefix 可達超集合內，或雖在集合內卻違反 placement／禁區／完整資源規則
- **THEN** 前者 SHALL 以算術不可達警告阻擋；後者 SHALL 由後續完整工程驗證或有限搜尋回報，不因模數通過宣稱有解

#### Scenario: 多點共用同一塊 Shim

- **WHEN** 多個必要位置分別通過算術預檢，但完整排列無法以整支唯一 Shim 同時滿足
- **THEN** SHALL NOT 為每點新增 Shim；有限搜尋未找到候選 SHALL 依失敗契約回報，不能把單點預檢通過當成全布局已可行

#### Scenario: 設定可保存但自動求解被阻擋

- **WHEN** 範圍內 canonical 設定為 [4780]，檔案其他欄位亦符合現行 schema contract
- **THEN** SHALL 原樣保存／恢復；自動求解 SHALL 警告並停止，MUST NOT 在load偷改成三空槽或鄰近值

### Requirement: Gap 不得變成材料接點或隱含的 station 位移

S SHALL 是全部 piece 正規化長度和，g SHALL 沿既有 `L_nom−S` 與 0～150 mm 規則評估。內部 joint SHALL 只有相鄰 piece boundary，MUST NOT 納入 Gap、材料最後外端、To 端點或 Gap 區間。Gap MUST NOT 平移內部 joint 或被加入某一 Jack 的長度。From／To-terminal SHALL 先表達 pieces 序位及既有 placement 規則，MUST NOT 單憑 terminal 名稱或 Gap 註記宣稱物理 RC 接觸已證明；RC 唯一例外仍照既有 typed boundary 契約，不擴張或取消。

#### Scenario: To RC terminal Shim 與 Gap

- **WHEN** L_nom10780、S10700、Gap80，最後 piece 是 100mm Shim，前一 piece 為 Steel
- **THEN** 材料 station 的 Steel／Shimboundary SHALL 為 10600，MUST NOT 以 L_nom−100=10680 替代；種類及既有 RC 例外以此實際 boundary 評估

#### Scenario: 材料末端及 Gap 區間不是接點

- **WHEN** S10700、L_nom10780，必要位置為 10700 或 10740
- **THEN** 即使位置小於 L_nom，SHALL 回報缺少內部 joint，不以最後 piece 外端或 Gap 註記通過

#### Scenario: 顯示投影不改工程 verdict

- **WHEN** Preview 與 DXF 將同一 nominalstation 投影為不同圖面量測距離
- **THEN** 必要位置 evaluation SHALL 仍讀正式 pieces／數值模型，不由任何渲染座標反向修正 verdict；物理 Gap allocation 與距離保證不在本 feature 的驗收模型內

### Requirement: 主畫面每支支撐可設定三組斷點

主畫面 SHALL 在選取某支 Strut 後直接提供固定三欄「斷點1／2／3」，每欄兩列為「斷點位置 (mm)」及「該分區 Jack 在點以內／以外」；MUST NOT 只能在 Solver dialog 或成果 Editor 設定。未選支撐 SHALL 停用；選取切換 SHALL 載入正確支撐，不把其他支撐 draft 寫入本支。用途 SHALL 不限交維。

每個位置 SHALL 是從 own From 沿 From→To 起算的正整數 mm，正式 L 已知時 SHALL 滿足 0<r<L_nom。空位置 SHALL 表示該槽不啟用並停用其側別；runtime 清空位置 SHALL 原子清回空槽，其他槽位不移位。側別未選 SHALL 等於不限；有位置而不限 SHALL 仍要求精確材料接點。以內 SHALL 定義為 From 側，以外 SHALL 定義為 To 側，不增加另一個內側方向設定。

三組 SHALL 成對驗證後一次採用，保留槽位與 side 配對，不排序或壓縮 UI 槽位。每欄 SHALL 只收單一整數，MUST NOT 接受逗號清單；小數、bool、非數字、非正、啟用位置重複、未知 side 或超過三組 SHALL 拒絕整份 draft 並保留正式 row／result／cache／dirty。幾何未完整 MAY 保存 intrinsic 合法設定；有效 L 取得後求解／重算 SHALL 驗範圍，不刪設定或自動鏡射。

所有啟用位置與適用側別 SHALL 同時成立。每支 SHALL 自行設定；相鄰同側 MUST NOT 單因此警告或禁止求解，MUST NOT 自動分配奇偶交錯或增加交錯評分；既有相鄰 spacing 仍適用。

#### Scenario: 固定三組且不限仍須接點

- **WHEN** 使用者在主畫面替 S1 的槽1填4500、側別不選，槽2留白，槽3填10000並選以外
- **THEN** SHALL 保留三槽原位、槽1以any保存、槽2側別停用；4500及10000均須精確有接點，槽3另依其分區檢查側別
- **AND** S2 的設定 SHALL 不變，MUST NOT 把槽3移到槽2

#### Scenario: 不排序位置與側別

- **WHEN** 槽1為10000／outside，槽3為4500／inside
- **THEN** SHALL 保留原槽位配對；搜尋 MAY 推導按位置排序的條件，但 MUST NOT 把 side 配到另一個位置或回寫排序結果

#### Scenario: 不合法輸入原子拒絕

- **WHEN** 任一槽輸入4500,6000、小數、bool、零、負數、未知side，或兩個啟用槽位填相同位置
- **THEN** SHALL 指出槽位並拒絕整份 draft，其他已改欄位也 MUST NOT 部分提交

#### Scenario: 清空槽位

- **WHEN** 使用者清空原有4500／outside的槽位並套用
- **THEN** SHALL 將該槽原子改為空位置／any，其他槽位不移動、不被清除

#### Scenario: 主畫面切換支撐

- **WHEN** 未選支撐，或由 S1 切換到 S2
- **THEN** 未選時 SHALL 停用三組；選取後 SHALL 正確顯示該支保存的槽位，MUST NOT 將S1草稿套到S2

#### Scenario: 相鄰同側可自行指定

- **WHEN** 相鄰支撐都指定各自斷點以內，且各自及全域工程條件均成立
- **THEN** SHALL 允許求解及採用，不新增未交錯的warning／issue；原500 mm等規則仍 SHALL 檢查

#### Scenario: 長度變更後位置越界

- **WHEN** 已保存 r，而更新後有效 L 滿足 r>=L
- **THEN** 求解／人工重算 SHALL 回報支撐、槽位、r與L並拒絕採用；MUST NOT 刪除、round或改成L−r

### Requirement: Jack 側別只限制斷點所在分區

每個啟用 r 的適用區域 SHALL 由該支現行有效 local Column／pile stations 及既有 Jack region 分類公式推導；MUST NOT 用求解 Zoning、UI 槽位、Jack ordinal 或外部 common-region ID 代替。此規則 SHALL 不改中間柱分區與 target multiset 的既有定義。

SHALL 只對 actual local region 與該點 region 相同的全部實際 Jack 檢查側別。從完整 normalized pieces 推導 Jack 範圍[a,b]：inside SHALL 要求 b<=r，outside SHALL 要求 a>=r；any SHALL 不增加側別限制。等號 SHALL 允許端點貼齊；MUST NOT 以中心單側代替全構件、不使用容差、不要求緊接斷點、不加未確認淨距。其他工程規則仍獨立成立。

其他區域或該區沒有實際 Jack 時，此槽側別 SHALL 為not_applicable，不產生missing Jack或側別issue；必要接點仍 SHALL 存在。人工 SHALL 按actual region判斷，離開target本身仍非invalid；自動 SHALL 同時通過既有targets filter。多個Jack同區 SHALL 全部檢查；多點條件 SHALL 為AND，不可按不同Jack各自挑一點滿足。

#### Scenario: 第二區斷點而 Jack 在第一區

- **WHEN** r在第二區、side為outside，實際Jack在第一區且該點前方
- **THEN** 該Jack對此槽側別 SHALL 為不適用，顯示自然位於點以內；MUST NOT 因outside設定將其移至第二區或判side invalid
- **AND** r的精確接點及第一區其他工程規則 SHALL 仍驗證

#### Scenario: 第二區 Jack 必須完整落在指定側

- **WHEN** r=5000，Jack與r同區，side為inside
- **THEN** Jack範圍[4400,5000] SHALL 通過側別；[4500,5100]即使中心在點前亦 SHALL 不通過

#### Scenario: 點以外且可隔鋼材

- **WHEN** r=5000，Jack與r同區、side為outside，Jack起點為5000或更大，且中間可有鋼材
- **THEN** SHALL 通過側別，不要求Jack必須直接銜接r；r仍須另有合格接點

#### Scenario: 同區雙 Jack 都檢查

- **WHEN** 兩個實際Jack均在r所在區，inside條件只有其中一個滿足
- **THEN** SHALL 保留兩份檢查facts，整體side invalid，MUST NOT 只驗第一支或任挑一支

#### Scenario: 多點形成允許區間

- **WHEN** 同區r5000選outside、r6600選inside
- **THEN** 適用Jack SHALL 同時滿足a>=5000及b<=6600；任一失敗均不得作合法自動候選

#### Scenario: 無適用 Jack 不取消接點

- **WHEN** 某槽已填位置且選inside，但無實際Jack在其區域
- **THEN** 側別 SHALL 不適用；該位置不存在內部交界時仍 SHALL 產生missing issue

#### Scenario: 人工按實際區域

- **WHEN** 人工Jack離開其target而移到另一actual region
- **THEN** SHALL 按actual region重新判斷哪些槽側別適用，不因target不符單獨invalid；適用側別違規仍 SHALL 保留正式issue

### Requirement: 必要位置必須是至少一側鋼材的精確內部交界

每個必要位置 SHALL 精確等於完整 ordered pieces 中相鄰兩個正長構件的累積交界，且左側或右側至少一個 kind 為 Steel；這是可配置 Engineering Hard Constraint。Steel／Steel、Steel／Jack、Steel／Shim 的左右任一順序 SHALL 滿足種類條件；Jack／Shim、Jack／Jack、Shim／Shim SHALL 不滿足。起點、最後一個 piece 的外端、Gap、piece 中途及 Jack center MUST NOT 被視為必要接點。MUST NOT 使用鄰近容差或自動移位。其他工程限制仍獨立檢查，種類符合不代表整體合法。

#### Scenario: 三種含 Steel 的交界

- **WHEN** 指定位置恰有 Steel／Steel、Steel／Jack 或 Steel／Shim，包含反向排列
- **THEN** 必要接點種類檢查 SHALL 通過

#### Scenario: Jack 與 Shim 的交界不合格

- **WHEN** 指定位置恰有 Jack／Shim 交界
- **THEN** plan SHALL 為 invalid，並 SHALL 回報該位置及兩側種類

#### Scenario: 多點中只滿足部分

- **WHEN** 必要位置為 `[4500, 10000]`，排列只在 4500 mm 有合格接點
- **THEN** plan SHALL 為 invalid 並列出 10000 mm 的缺少接點問題

#### Scenario: 鄰近接點及材料外端不算

- **WHEN** 必要位置為 4500 mm，而交界在 4499 mm／4501 mm，或 4500 mm 只是最後 piece 外端
- **THEN** SHALL 回報缺少 4500 mm 接點，不得以鄰近或 Gap 補足

### Requirement: 既有整支工程限制不得被必要接點解除

必要接點 SHALL 與前置基線的 Jack 數量／尺寸／分離、Shim count／placement、Gap、可購買 Steel lengths 及全部接點禁區共同成立。MUST NOT 裁切標準材料、在必要位置新增 Gap、為各區段配置獨立 Jack／Shim，或將必要位置視為新的支撐端點。端部 1600 mm 的唯一 RC terminal Shim／Steel 例外 SHALL 原樣保留，MUST NOT 擴張至 Column／Beam。必要位置在禁區等號邊界仍 SHALL 使用既有 inclusive forbidden semantics。

#### Scenario: 指定接點落在 Column 禁區

- **WHEN** 合格種類的必要接點位於某 Column station ±830 mm（含邊界）
- **THEN** plan SHALL 仍為 invalid 並指出禁區原因，MUST NOT 因必要設定取得豁免

#### Scenario: RC 唯一端部例外

- **WHEN** 必要位置正好是 RC terminal Shim 與第一段相鄰 Steel 的交界
- **THEN** SHALL 只沿用 matching RC end-zone 例外，Column／Beam 禁區仍 SHALL 檢查

#### Scenario: 多點不產生多支支撐

- **WHEN** 一支設定兩個必要位置
- **THEN** 整支 SHALL 仍依原 JackCount、最多一塊非零 Shim 及整支 Gap 檢查，而非三個獨立子支撐

### Requirement: 必要位置必須參與候選生成

有啟用斷點時，自動 Phase 1 SHALL 在材料組合／排列被保留或截斷之前使用位置、種類及所有適用側別條件，引導產生完整構件排列；MUST NOT 只對原本無限制的最終 Top N 清單做事後過濾。搜尋 SHALL 使用包括全部 Jack 與 Shim 的實際累積長度，並在接受候選前以共用工程評估再次檢查所有必要接點及同區Jack全範圍側別。每個進入 Phase 2 的候選 MUST 同時滿足必要接點、適用側別、其他合法性及前置自動目標條件。

#### Scenario: Jack 位於必要位置之前

- **WHEN** 候選中的 Jack 或 Shim 位於必要接點以前
- **THEN** 必要位置 SHALL 依完整構件累積計算，不得只使用 Steel 長度和

#### Scenario: 可行配置原本不在無限制 Top N

- **WHEN** 小型可列舉案例存在符合必要接點的合法配置，而該配置不在無限制搜尋的最終 Top N
- **THEN** 受限制搜尋 SHALL 在生成中使用必要條件，而非直接從無限制 Top N 得到空集合
- **AND** 所選測試案例在既有容量內 SHALL 能產生符合條件的候選

#### Scenario: Jack／Shim assembly 的中間交界

- **WHEN** 必要位置等於 Jack／Shim assembly 內部的 Jack／Shim 交界
- **THEN** 該排列 SHALL 不因 assembly 的總長恰好可達而被當成合格候選

#### Scenario: 側別在搜尋截斷前生效

- **WHEN** 單支有inside或outside設定，且符合側別的排列不在無限制Top N內
- **THEN** SHALL 在生成Jack／assembly時使用region與完整端點剪枝，不只對最終保留候選filter；代表性小案例在既有容量內 SHALL 找到符合條件候選

### Requirement: 雙路支撐必須同時滿足兩支設定

SharedLayoutGroup SHALL 保留各member原始三槽位置／side，不要求兩份設定相等。每lane最多三點只限制輸入，兩lane位置聯集最多六點，SHALL NOT 截回三點。側別 SHALL 逐lane保留r／side／cut_region，不扁平化位置聯集或任選代表lane。只有正式 group gates 成立，且兩 lane 對相同 ordered pieces 使用相同 local 累積 boundary 函數（各自 From=0、相同單位、無 lane-specific Gap offset／縮放）時，才 SHALL 用兩份位置聯集限制共同排列；MUST NOT 把 same direction 或 recognition candidate 當成世界原點相同的證明，也 MUST NOT 宣稱聯集保證世界接點共線。

共同候選 SHALL 逐 lane 驗證 own側別／適用regions、全部長度／Gap、Column／Beam、端部、材料及 Jack／自動目標條件，並保留各自 verdict／score／issues；MUST NOT 只評代表 lane 後 clone 結果。相同 layout 不要求 Gap 相等，MUST NOT 因聯集新增精確等長／共原點 gate。人工 SHALL 逐 member 評估 own 位置與共用 layout 不變式。有效聯集及搜尋 context MUST NOT 回寫 rows，MUST NOT 擴張到同 Zoning 的普通支撐。若 boundary 函數不同，SHALL 拒絕直接 union shortcut，不能丟掉其中一 lane 限制或自行猜 mapping。

#### Scenario: 雙路兩支設定不同

- **WHEN** 同 group 的 S1 設 `[4500]`、S2 設 `[10000]`
- **THEN** 自動共用排列 SHALL 同時在兩位置具有合格接點，rows SHALL 仍分別保存原設定

#### Scenario: 一條 lane 未設定

- **WHEN** 同 group 一支必要位置為空，另一支非空
- **THEN** 共用搜尋 SHALL 套用非空設定；空設定不得取消另一支的要求

#### Scenario: 共用排列但 Gap 不同

- **WHEN** 相同 pieces 總長 S=10700，兩 lane 正式長度分別 10780 及 10784，其他規則皆通過
- **THEN** SHALL 分別評估 Gap80／84 及其分數，不能從第一 lane 複製 Gap／verdict，亦不得只因 Gap 不同拒絕

#### Scenario: Partner 禁區只讓其中一條 lane 失敗

- **WHEN** 聯集位置已全部滿足，但共同 layout 某接點在 partner 的 Beam／端部禁區
- **THEN** 自動共同候選 SHALL 不被當成兩 lane 合法，且 diagnostics SHALL 指明實際違規 lane

#### Scenario: local 聯集不是世界共線

- **WHEN** 已通過正式 group gates 的兩 lane 原點或方向在既有允許範圍內不同，且使用相同 localboundary 函數
- **THEN** 必要位置 SHALL 各自從自身 From 檢查，不把 rawlocal 位置誤當共同世界 station，也不新增共原點限制

#### Scenario: 雙路六點及側別保留歸屬

- **WHEN** 兩lane各啟用三個互異位置，並有各自side設定
- **THEN** 共同搜尋 SHALL 套用最多六個位置及兩lane全部適用side，不截斷位置或複製代表lane的side verdict；rows各保留自己的三槽

#### Scenario: Shared 側別衝突

- **WHEN** 相同共用排列無法同時滿足兩lane的適用側別
- **THEN** SHALL 依已證明衝突或搜尋候選不足回報，不自動改side、解除shared或新增相鄰交錯規則

### Requirement: 自動人工與診斷共用必要接點驗證

相同pieces、完整三槽side設定及有效regions經自動核心評估、人工 staged recalculation 或 diagnostics SHALL 得到相同必要接點 facts／issues。完整 issues SHALL 列出每個缺少位置、種類不符及適用Jack側別不符；接點issues先按位置，side issues後按位置／slot／piece_index穩定排序；primary reason 的早期 gate MUST NOT 丟棄完整 issues。缺少接點 SHALL 與已有交界但無 Steel 分開辨識。Presentation MUST NOT 另計累積長度或以中文訊息解析判定。可解析的人工違規排列 SHALL 保留工程 invalid 並沿既有確認保存；parse／設定結構失敗 SHALL 拒絕 staging。

#### Scenario: 同一排列的自動人工結果

- **WHEN** 自動及人工評估相同完整排列與 `[4500, 10000]`
- **THEN** SHALL 產生相同位置 facts、必要接點 issues 及工程 verdict

#### Scenario: 早期問題與多個缺少位置同時存在

- **WHEN** 排列有高優先 Jack count 問題，且缺少兩個必要接點
- **THEN** primary reason SHALL 沿既有 gate 顯示 count；完整 issues SHALL 仍包含按位置排序的兩筆缺少問題

### Requirement: 必要接點必須影響候選快取且不改寫輸入

候選 cache identity SHALL 包含成對位置／side、推導cut_region及有效region來源、數值／Gap／側別規則版本與兩lane全部generation contexts；MUST NOT 只加位置聯集。僅side改變、Column改變使cut_region不同、partner修改任一條件均 SHALL 使相應validated候選失效。UI槽位重排但有效成對語意相同 MAY 共用搜尋布局，但回傳facts SHALL 按當前slot／lane重建，不clone舊issue身份。cache hit／miss SHALL 保持同一deterministic結果。正式三槽實際改變 SHALL 沿input lifecycle使成果失效；完整相同draft的no-op SHALL 保留dirty／時間／成果。

#### Scenario: 快取分離與等價輸入

- **WHEN** 同一位置分別為any／inside／outside，或僅把兩組位置連同side一起交換UI槽位
- **THEN** 不同side SHALL 區別候選identity；配對語意等價的槽位重排 MAY 重用搜尋布局，但 SHALL 保留當前槽位及issues歸屬

#### Scenario: shared partner 設定更新

- **WHEN** S1 原設定不變，而 partner 從空改成 `[10000]`
- **THEN** 共用搜尋 SHALL 不沿用未含 10000 mm 要求的 cached candidates

#### Scenario: 聯集相同但 Partner 長度或禁區改變

- **WHEN** own／effective 必要位置不變，但 partner 的正式長度或 Beam／Column／端部 context 改變
- **THEN** SHALL 不重用先前共同布局的 validated 候選；不能只憑 effective 位置相等判 cache hit

### Requirement: 搜尋不能把不同構件前綴當成可替換狀態

受限制搜尋 SHALL 保留會影響未來合法性、正式 score、Jack 位置／region、多樣性及共同 layoutwitness 的前綴差異。相同 sum、last kind、已用數量、remainingmultiset 或必要位置進度 MUST NOT 單獨作為等價／支配證明。完全相同 orderedprefix 在不同 validationcontext 或 terminal 續接模式下也 SHALL 分開。容量截斷 SHALL 明確屬有限搜尋 heuristic，MUST NOT 被描述成不失解的等價合併；必要位置待下一 piece 確認與已滿足的狀態 MUST NOT 混同。

#### Scenario: 同總長與資源但 Jack 位置不同

- **WHEN** 前綴分別為 Steel5000／Jack600／Steel6000 與 Steel6000／Jack600／Steel5000，皆 sum11600、lastSteel 且資源相同
- **THEN** SHALL 保留為不同可探索狀態；Jack center5300／6300 不得被其中一個代表取代

#### Scenario: 相同前綴但 terminal 選擇不同

- **WHEN** prefix 相同，但一個 state 預留 FromRC Shim 模式，另一個預留 ToRC Shim 模式，或剩餘資源／validationcontext 不同
- **THEN** SHALL 分開其未來 continuations，不能只以 prefix 文字相同去重

#### Scenario: 相同 anchor 長度但尚待下一構件

- **WHEN** 一個 prefix 末端恰好位於必要位置，尚無右側 piece
- **THEN** SHALL 保留 pendingboundary，不當成已滿足接點或可完成候選

### Requirement: 失敗不得放寬條件或採用部分成果

已證明的算術不可達及無條件成立的 Column／Beam 禁區衝突 SHALL 在自動搜尋前回報位置、支撐及原因；端部衝突 SHALL 保留 RC 例外的可能性，不得以一律禁止預檢誤拒絕。有限搜尋未找到候選 SHALL 明示「本輪未找到符合必要接點的候選」與適用條件，MUST NOT 宣稱已證明無解。缺單支候選、無 shared 交集或 Phase 2 失敗 SHALL 不採用部分 result／cache updates，保留求解前 committed state；MUST NOT 自動移位、刪位置、換目標或放寬工程規則。diagnostics SHALL 區分設定／已證明算術或禁區衝突、位置穿越／種類淘汰、工程 invalid、目標不符、容量截斷及全域失敗。

#### Scenario: 有限搜尋失敗

- **WHEN** 必要位置格式合法、必要算術預檢通過且無已證明禁區衝突，但本輪候選為空
- **THEN** SHALL 回報搜尋未找到，保留原成果，MUST NOT 自動重跑無限制搜尋作為可採用 fallback

#### Scenario: 搜尋取消

- **WHEN** 受限制搜尋收到 cancellation
- **THEN** SHALL 沿既有取消契約退出，不提交部分候選 cache 或正式結果

### Requirement: 空設定及既有搜尋政策維持

普通支撐三槽皆未啟用、或shared兩支六槽皆未啟用時，Phase 1 SHALL 保留前置基線的候選集合、順序、score／breakdown 及 deterministic 結果（exact equality）。有設定時 SHALL 沿用正式 scoring／權重、材料比例、候選／DP／Beam 上限、seed、search stages 及 Jack／adjacency 規則；只有必要條件引導及其合法候選集合 MAY 改變。搜尋仍是有限搜尋，不承諾任意多點有解、找到全部合法排列或全局最佳。

#### Scenario: 未設定回歸

- **WHEN** 前置基線的單 Jack／雙 Jack、普通／shared 案例新增三個未啟用槽位
- **THEN** 候選 pieces、排序、分數、breakdown 及全域結果 SHALL 與基線完全相等

#### Scenario: 同一合法排列的評分

- **WHEN** 同一排列在空設定及其已滿足的非空必要位置下評估
- **THEN** 正式 score 及各 component SHALL 完全相等，不新增必要接點獎勵／懲罰
