# 共同支撐方向、柱列區域與嚴格目標

**閱讀導航**

- **P0 現在必讀（4 項）**：「投影數值判定必須保留工程門檻」、「局部目標區域必須唯一對應共同區域」、「自動求解前必須驗證嚴格共同目標」、「成果比較語意必須獨立辨識」。
- **P1 實作前閱讀**：「共同位置」「正交柱列」「Shared column source 與各 lane Jack facts 必須保留來源語意」「局部資料分離」「必要接點與共同區域必須維持獨立契約」及design D0.4／D2～D4；呈現／匯出前另讀typed projection／raw保存／來源限定Requirements與D6.3～D6.4b。design D0.2及`../support-jack-configuration/spec.md`已補齊local／common跨capability邊界，實作前一併核對。
- **P2 需要時再讀**：「人工配置不得被自動目標規則限制」、shared consumers 見相鄰 capability；持久化見 design D6。可先跳過 DXF recognition、Waler Solver。

## Purpose

定義長短及兩端錯開的手動支撐群組如何建立共同縱向位置、正交柱列區域及局部目標對應，於求解前驗證嚴格目標，並區分舊 local-spacing 與新共同比較的成果來源。保留各支局部輸入／成果，不重建實體柱 identity、改寫單支避讓或以檔案版本猜測比較語意。

## ADDED Requirements

### Requirement: 投影數值判定必須保留工程門檻

Domain SHALL 以單一具名 projection numeric policy 比較共同資料，spacing 的數學条件 SHALL 為 `abs(q_a-q_b)>=500 mm`，positive overlap SHALL 為 `min(upper_i)-max(lower_i)>0`。現有 1e-9 mm numeric precision SHALL 只作精密重算觸發帶；MUST NOT 作工程門檻減免、正長的最小要求或把零變成正長，也 MUST NOT 引用 1 mm column matching tolerance。計算 SHALL 用相對 origin／相對位移與完整來源 expression；門檻附近或 roundoff bound 跨界時 SHALL 重算依賴鏈並攜帶可判定證據，不把已失準 float 轉成 Decimal 字串就當作精密來源。

spacing／overlap／共同邊界的数值 outcome SHALL 分開表達判定、raw／refined 值、error bound 及 method；完整無法判定 SHALL 為 numeric-unresolved，不能算作工程 spacing 違規、成功的無適用 pair 或以 row-order 猜測。到有界最大精度仍無法判定時 SHALL 不提交新成果或 marker，保留舊 result／cache／dirty。已證明的 spacing 等號 SHALL 接受，已證明的零 overlap SHALL 拒絕，已證明的微小正長 SHALL 不因落在觸發帶而被當成零。Diagnostics、minimum、formatter SHALL 使用同一次 predicate outcome，不重新計算 verdict。

Precision escalation SHALL NOT 因80／160／320 digits的Decimal值穩定、連續相同或formatted string相同就認證判定。Certification SHALL 具備完整source expression的exact identity，或保守interval／error bound全落在門檻確定的通過側或失敗側；仍跨spacing 500或overlap 0時 SHALL 為numeric-unresolved，spacing含等號與overlap不含等號的數學語意保持。

#### Scenario: 各精度顯示相同但誤差區間仍跨門檻

- **WHEN** 解析fixture在80／160／320 digits顯示相同距離，但保守interval仍跨500 mm且無exact identity
- **THEN** SHALL 回報NUMERIC_PROJECTION_UNRESOLVED，不把顯示穩定當證明
- **AND** SHALL 停止該次operation，保留原result／minimum／marker／cache／dirty，不提交部分值

#### Scenario: 理論五百的浮點下偏仍按精密結果判定

- **WHEN** 解析來源可證明共同距離等於500 mm，而 fast float 得到499.99999999999994
- **THEN** SHALL 進入精密重算／精確等號證明並接受該 spacing，不改 local placement
- **AND** SHALL 保留 raw 與 refined 證據，formatter 不以 raw float 再判失敗

#### Scenario: 四百九十九點九不是數值等號

- **WHEN** 可判定的共同距離是499.9 mm
- **THEN** SHALL spacing-invalid，不能因精密觸發範圍或1 mm柱列policy而接受

#### Scenario: 零與微小正 overlap 必須區分

- **WHEN** 精密 predicate 確認 overlap 是零、負值或小於1e-9 mm但嚴格為正
- **THEN** 零與負值 SHALL 拒絕；可證明的微小正長 SHALL 通過 overlap predicate
- **AND** 共享 endpoint 的兩次投影不得造出假的正 overlap

#### Scenario: 無法判定不是成功或一般工程違規

- **WHEN** 到 numeric policy 最大精度仍不能證明門檻任一側或精確等號
- **THEN** SHALL 回報 NUMERIC_PROJECTION_UNRESOLVED，不採用新評估成果／marker
- **AND** SHALL 保留正式 input／result／cache／dirty，不將此狀態填為 minimum=None 的已完成評估

#### Scenario: 表示相同幾何時平移與重排不改數值判定

- **WHEN** formal inputs 的相對幾何不變，只改 world origin、row order 或 lane order
- **THEN** spacing、overlap 及共同區域 predicates SHALL 等價
- **AND** 數值路徑 SHALL 不依絕對 world-coordinate 尺度放寬門檻；已丟失的輸入精度不得被猜補

### Requirement: 共同位置必須由現場幾何投影

系統 SHALL 在通過同組非零軸線、平行及 From→To 同向驗證後，由完整群組幾何建立 deterministic 共同縱向基準。任一普通支撐的局部 station SHALL 先依該支 From 點及其單位軸向換算現場位置，再正交投影至共同支撐方向。兩點的共同 station 差 SHALL 保留起點偏移及小角度投影效果，MUST NOT 直接使用 raw local station 差、按支撐總長比例縮放或採二維歐氏距離。

此 mapping SHALL 不修改 From／To、local stations、pieces 或 targets。Mixed From→To SHALL 沿用前置 change 的拒絕規則，不自動反轉輸入。共同原點的平移 SHALL 不影響距離、區域對應或合法性；row、ID 與 lane order SHALL 不影響工程結果。

#### Scenario: 起點錯開使局部差值與現場差值不同

- **WHEN** A From 縱向位置為 0、Jack local center 為 4000 mm，B From 為 1000 mm、Jack local center 為 3000 mm，兩支方向相同
- **THEN** 兩個共同 center SHALL 相同
- **AND** 若屬同共同區域且相鄰，其 spacing SHALL 因差值 0 mm 而失敗，不採局部 1000 mm 差值

#### Scenario: 起點錯開後仍保留正確間距

- **WHEN** A From 為 0、Jack local center 為 3500 mm，B From 為 4000 mm、Jack local center 為 1000 mm
- **THEN** 共同縱向差 SHALL 為 1500 mm
- **AND** 局部 centers 仍分別保留 3500、1000 mm

#### Scenario: 允許角度內的投影不是長度縮放

- **WHEN** 同組軸線方向差在既有 5° 容差內，且通過其他前置條件
- **THEN** 各 Jack SHALL 以該支實際單位軸向及 local center 換算現場位置後投影
- **AND** SHALL NOT 依長短支撐比例移動 Jack 或改其材料排列

#### Scenario: 整組平移及輸入重排

- **WHEN** 全部幾何等量平移，或同一組資料僅改 row／lane 順序
- **THEN** 共同區域對應、適用 pair set、spacing 差值及合法性 SHALL 等價

### Requirement: 正交柱列必須建立獨立的共同區域身份

系統 SHALL 由正式 column constraint及其source records建立可追溯的現場投影，以deterministic等價柱列切分共同區域；依已確認S1，shared SHALL 使用各lane的raw source station／實際axis，不從merged integer list猜lane／世界位置或在P_G上造虛擬柱列。共同區域 SHALL 由柱列邊界決定，不以支撐起終點、總長、row order 或共同重疊端點作為額外柱列邊界。等價判斷 SHALL 有具名1 mm matching policy、保留source membership、避免靠連鎖近鄰合併不同柱列；此新projection clustering SHALL NOT 取代既有local greedy integer dedup，完整邊界見design D3。

第一條柱列前與最後一條柱列後 SHALL 各有一個外側共同區域；無任何柱列 SHALL 只有一個共同區域。中心恰在共同柱列位置時 SHALL 屬柱列後區域，不以 precision 放寬該區域邊界。新增共同柱列 SHALL NOT 在未實際遇到該柱的支撐上增加 Column exclusion。

#### Scenario: 對齊柱列但局部編號不同

- **WHEN** 長支撐涵蓋 0～12000 mm 且柱位為 3000、6000、9000 mm；短支撐涵蓋 4000～10000 mm 且柱位為 6000、9000 mm
- **THEN** 共同柱列 SHALL 是現場 3000、6000、9000 mm 的三條柱列
- **AND** 長支撐局部第 2 區及短支撐局部第 1 區 SHALL 對應柱列 3000～6000 mm 的同一共同區域
- **AND** SHALL NOT 以短支撐起點 4000 mm 補造一條共同柱列

#### Scenario: 無柱與區域邊界

- **WHEN** 群組沒有任何有效 Column station
- **THEN** SHALL 建立唯一共同區域並將有效局部第 1 區對應至它
- **AND** 有柱時中心恰在任一共同柱列 SHALL 分到該柱列後的區域

#### Scenario: 缺柱不增加物理避讓

- **WHEN** 某支撐未遇到另一支撐上的中間柱，但共同模型包含該柱列
- **THEN** 共同模型 SHALL 僅供區域身份及 comparisons 使用
- **AND** 該支 local joint／Column exclusion SHALL 沿其原正式 source 檢查

#### Scenario: 鏈式柱列歧義使整組共同契約不可評估

- **WHEN** 同一Zoning的projection component為0／0.75／1.5 mm，連通但全距超過1 mm
- **THEN** SHALL 回報COMMON_COLUMN_ALIGNMENT_AMBIGUOUS，整個當次common contract為geometry-unevaluable
- **AND** SHALL NOT 拆群、選median／第一筆／nearest plane，或只略過相關targets後提交其他區域
- **AND** 自動／人工整組重算 SHALL 保留舊result／minimum／marker／cache／dirty，readonly current status不是no-applicable-pairs或target-only unresolved

### Requirement: Shared column source 與各 lane Jack facts 必須保留來源語意

Application SHALL 在round／greedy merge之前保留每筆column的member identity／input index／raw float station、rounded int station及effective int station，形成transient source ledger，結果 SHALL 與既有merged piles一致。共同column SHALL 投影各source的`P_lane(raw_station)`，MUST NOT投影`P_G(effective_station)`冒充真實柱列；既有local piles／region／避讓與persisted資料 SHALL 不改。source物理coverage SHALL 另記並沿既有input validation處理，不把仿射超coverage點宣稱為lane內實際柱、不snap或補柱。無法建立來源／axis時 SHALL 回報geometry-unevaluable，保留正式state。

Shared actual Jack SHALL 先通過既有完整layout／local center invariant，再依已確認B，對每條lane的每個正式placement使用其自身center／axis／world position各產生一份physical comparison fact，保留unit_id／member_id／piece_index與local／common資料。MUST NOT 以平均位置、第一lane或target代替actual共同位置／區域；即使對應Jack位於不同common regions，本身 SHALL NOT 拒絕assembly／人工保存。原local center不一致仍 SHALL 回報SHARED_JACK_INVARIANT_VIOLATION，不平均掩蓋。Shared仍 SHALL 是一個布局unit；外部boundary只建立一次，內部取兩側全部physical Jack同共同區域Cartesian pairs，每個physical identity pair只比較一次。shared內部兩lane SHALL 不互查一般500 mm spacing；兩份材料仍取local plans，不從comparison數量推算。

兩lane真實幾何domain SHALL 分別保留；同local station參數的共同可用範圍 SHALL 是`[0,min(L_1,L_2)]`，各lane target分別經自身axis投影此範圍，不用平均代表曲線／rounded Solver L／平均長，與column自己的source-lane domain分開。正常自動候選 SHALL 先逐lane通過既有local工程驗證再作shared交集，並逐lane核對actual common targets；B SHALL 不解除自動唯一mapping與strict gate。可解析engineering-invalid人工布局的finite station SHALL 可依明確仿射式完成comparison，保留outside-coverage fact及原工程issues，不以新range check獨自拒絕staging或當合法位置。歷史Load／view／export SHALL 不執行新的range gate。

#### Scenario: 同一現場柱列的兩個 merged boundaries 合到同一 plane

- **WHEN** A From0、raw column3000，B From100、raw column2900，local merged=[2900,3000]
- **THEN** 兩source SHALL 投影為同一現場3000 plane，兩effective boundaries透過contributors指向該plane
- **AND** 其間local target SHALL 因空區拒絕自動求解，不造2950／3050虛擬柱列或修改local merged piles

#### Scenario: 同一 merged boundary 的來源位於不同現場柱列

- **WHEN** A／B From為0／100，raw columns皆3000，merged只有3000而source投影為3000／3100
- **THEN** 該boundary SHALL 對應兩個非等價planes，涉及它的自動target SHALL 無法唯一mapping而拒絕
- **AND** SHALL 不平均跨plane、選第一lane或按local值相同猜同區

#### Scenario: 只有長 lane 有柱不外插短 lane

- **WHEN** shared同station的L1=10000、L2=9998，只有長lane有raw column10000
- **THEN** SHALL 保留長lane的有效source投影，不要求短lane補柱、不在短lane的P(10000)外插柱列
- **AND** shared target coverage SHALL 截至min真實長9998；柱後target若與coverage無正長交集 SHALL 拒絕自動mapping

#### Scenario: Lane 重排不改來源或代表點

- **WHEN** 兩lane僅換row order或lane列舉順序，完整local invariant仍成立
- **THEN** source→effective→plane對應、各lane actual facts及完整physical pair set SHALL 等價；僅供橫向排序的midpoint代表點亦保持
- **AND** SHALL 不以reference lane覆寫另一lane的placement／column source

#### Scenario: 可解析人工超長布局仍按既有 invalid 契約處理

- **WHEN** 人工布局可解析、geometry／shared invariant可建立、finite actual center超出其lane coverage，且仿射comparison可完整判定
- **THEN** SHALL 保留原local engineering-invalid判定／issues及outside-coverage fact，完成實際共同comparisons，沿既有確認保存流程處理
- **AND** SHALL 不只因新增range check拒絕staging、不移動Jack或宣稱其位於lane內合法範圍
- **AND** 缺source／axis、shared invariant或數值未確定仍 SHALL 拒絕完整新評估；此scenario不允許自動合法候選越界

#### Scenario: 雙路人工對應 Jack 分屬不同共同區域仍可評估

- **WHEN** shared A／B起點投影0／100、兩者local Jack=4300，common plane4350只來自其他支撐C，C actual Jack=6300
- **THEN** A actual4300屬前區、B actual4400及C屬後區，SHALL 僅比較B↔C=1900 mm，minimum=1900
- **AND** SHALL NOT 以平均4350得到1950或因A／B跨區拒絕人工staging；其他工程檢查仍獨立套用
- **AND** 無柱A／B SHALL 不新增該plane的物理Column exclusion；自動target若跨多區仍 SHALL 按唯一mapping gate拒絕

#### Scenario: 同區實體距離不得被雙路平均值掩蓋

- **WHEN** 純comparison fixture中shared actual positions=4300／4400、plane4350、外部actual Jack=4850
- **THEN** SHALL 以後區physical pair距450判spacing失敗，不以平均4350得到500通過
- **AND** 此fixture SHALL 只驗comparison，不代替Column／joint等完整工程合法性驗證

#### Scenario: 相鄰兩個雙路單位保留全部實體配對

- **WHEN** 兩個shared units相鄰、每lane一支Jack且全部位於同共同區域
- **THEN** SHALL 只建立一個external boundary，其內含四個不同member identities的physical comparisons
- **AND** SHALL 不建立shared內部pair、不因共同位置重合丟掉member來源，lane重排不改verdict／minimum／pair identities

### Requirement: 局部目標區域必須唯一對應共同區域

自動求解前，系統 SHALL 以每支正式 local constraint source 所切分的目標區間、該支可涵蓋的軸線範圍及共同柱列，驗證每個指定 local target 唯一對應一個共同區域。不同 local region_id SHALL 允許對應同一共同區域；相同 local region_id SHALL NOT 被當成相同實體區域的證據。

有限柱邊界 SHALL 依source identity／cluster membership映射到唯一canonical plane ID，僅在derived comparison interval正式替換邊界值；原local stations／targets／piles SHALL 不變。From／To／outer coverage端點 SHALL 不snap或補造柱列。系統 SHALL 保存original／aligned bounds、shift、source及plane IDs，再與unit有效幾何範圍相交並檢查正長interior；同plane空區、顛倒或一對多 SHALL 拒絕。Actual Jack SHALL 依原q(t)分類，不因1 mm matching或target boundary對齊而移位。

目標不存在、無有效區間、或該局部目標跨越多個非等價共同區域時，系統 MUST 拒絕自動求解並指出 local target、支撐 ID 及候選共同區間；MUST NOT 自動挑選、拆分目標、重新編號、裁到全組重疊或藉有限候選的位置猜對應。此檢查 SHALL 在 Phase 1／cache 使用之前完成。

#### Scenario: 長短支撐唯一對應

- **WHEN** 長支撐的局部第 2 區為 3000～6000 mm，短支撐的局部第 1 區涵蓋 4000～6000 mm
- **THEN** 兩個 targets SHALL 唯一對應共同 3000～6000 mm 柱列區域
- **AND** SHALL 保留原 local target 編號

#### Scenario: 內部缺柱造成一對多

- **WHEN** A 柱列在 3000、6000、9000 mm，B 在自身範圍內只有 3000、9000 mm，且 B 指定該兩柱間的局部區域
- **THEN** B 的 target SHALL 被識別為跨越 3000～6000 與 6000～9000 mm 兩個共同區域
- **AND** SHALL 在求解前拒絕，不任選其中一區

#### Scenario: 同一編號實際不同區域

- **WHEN** 長短支撐都指定 local 第 2 區，但分別對應共同 3000～6000 與 6000～9000 mm
- **THEN** 系統 SHALL 保留兩個不同共同身份並送往嚴格目標一致性檢查
- **AND** SHALL NOT 因編號均為 2 而視為一致

#### Scenario: 小幅不一致柱位依來源對齊同一 plane

- **WHEN** source projections為3000.0與3000.8 mm，成分canonical plane為3000.4
- **THEN** 含該柱的finite local target boundary SHALL 依source membership對齊同一plane
- **AND** SHALL 保留原local boundary及shift，不以各自raw float把它們當不同共同邊界

#### Scenario: 對齊邊界不移動 actual Jack

- **WHEN** 某local target映至3000.4 plane後區域，而其local候選actual q=3000.2
- **THEN** SHALL 仍把actual Jack分在plane前，不snap至3000.4
- **AND** 自動 SHALL 回報／篩掉common target mismatch，manual SHALL 按actual region評估而不套target gate

#### Scenario: 兩個局部邊界映至同一 plane 是空區

- **WHEN** target的左右finite boundaries透過各自source membership映到同一canonical plane
- **THEN** SHALL 因無正長interior拒絕自動target mapping
- **AND** 不以1 mm matching policy、candidate位置或全組overlap補造寬度

### Requirement: 自動求解前必須驗證嚴格共同目標

每個 Zoning SHALL 在所有指定目標完成唯一對應後，取得 Jack 數量最大值 M。所有配置 M 個 Jack 的支撐，其 canonical 共同目標 multiset SHALL 完全相同，形成該組比較目標；其他較少 Jack 支撐的目標 SHALL 是該 multiset 的 sub-multiset，保留 multiplicity。M SHALL 沿用前置 change 支援的 1／2，不以最長支撐、第一筆 row 或大多數投票選目標。

不一致或超出可參與區域／重複個數 SHALL 在 Phase 1／cache 前拒絕自動求解。較少 Jack 的支撐 SHALL 允許缺席某一共同區域，不自動補 Jack。全組都是單 Jack 時 SHALL 對應同一共同目標區域。此規則 SHALL 不建立永久 Jack ordinal 身份，也不提高候選生成容量。

Strict gate SHALL 以assembled SupportOptimizationUnit為主體，普通一支為一unit、shared兩lane為一unit。系統 SHALL 先逐physical lane完成完整target mapping，驗證shared既有數量／local targets及完整mapped common multiset一致，再折疊為一份unit target計算M／Counter。mapping／boundary-source失敗 SHALL 優先回TARGET_COMMON_REGION_UNRESOLVED；映射唯一但shared targets不同 SHALL 回SHARED_TARGET_COMMON_REGIONS_INCONSISTENT，不能只採第一lane或降級為一般ZONING_TARGET_REGIONS_INCONSISTENT。這些為automatic-only gates。

順序 SHALL 是physical geometry／direction／overlap → source ledger／canonical planes → lane targets → shared target invariants → input units → strict unit gate → Phase 1／cache。實際Jack local invariant／common facts SHALL 在候選產生後檢查；MUST NOT 把actual placement檢查錯放在Phase 1前。人工 SHALL 不執行上述自動目標gates。

#### Scenario: 雙路兩 lane 只以一個 unit 參與嚴格目標

- **WHEN** shared兩lane完整mapped targets一致且其他gates成立
- **THEN** SHALL 使用一份unit multiset計算M／equality／sub-multiset，不按physical lanes重複參與
- **AND** row／lane重排 SHALL 不改M、verdict與diagnostic member identities

#### Scenario: 第二 lane 第二個目標映射失敗先於群組衝突

- **WHEN** shared第二lane第二個target無法唯一mapping，或映射唯一但與第一lane mapped multiset不同
- **THEN** SHALL 分別回報mapping問題或SHARED_TARGET_COMMON_REGIONS_INCONSISTENT，保留完整member／target facts
- **AND** Phase 1／cache SHALL 均未呼叫，既有state不變，不以第一lane或一般Zoning target conflict掩蓋

#### Scenario: 雙 Jack 目標一致且單 Jack 只參與一區

- **WHEN** A、B 各兩個 Jack 且共同目標為 [R2,R3]，C 一個 Jack 且共同目標為 [R2] 或 [R3]
- **THEN** SHALL 通過嚴格目標檢查
- **AND** C 缺席另一區 SHALL NOT 導致失敗或自動增加 Jack

#### Scenario: 最大數量支撐目標衝突

- **WHEN** A 的共同目標為 [R2,R3]，B 的共同目標為 [R2,R4]，兩者皆兩個 Jack
- **THEN** SHALL 拒絕求解並指出 R3／R4 不一致
- **AND** SHALL NOT 以兩區不比較為由接受設定

#### Scenario: 全單 Jack 要求同一共同區域

- **WHEN** 全組都是單 Jack，一支指定 R2、另一支指定 R3
- **THEN** SHALL 在求解前拒絕，提示共同目標不一致

#### Scenario: 重複區域保留個數

- **WHEN** 最大目標 multiset 是 [R2,R2]，較少 Jack 的支撐指定 [R2]
- **THEN** SHALL 接受其 sub-multiset
- **AND** 另一雙 Jack 的 [R2,R3] SHALL 不被當成相同目標

### Requirement: 共同重疊不得裁切 Jack 配置區域

全組共同重疊 SHALL 只作為群組幾何合法條件。自動候選 SHALL 滿足各支局部目標及其對應共同柱列區域，MUST NOT 額外要求所有 Jack 中心位於全組重疊。支撐可涵蓋同一共同區域的不同子範圍；局部目標合法候選 SHALL 不因不在另一短支撐的涵蓋範圍而遭拒。

#### Scenario: 長支撐 Jack 在共同重疊之外仍可接受

- **WHEN** 長支撐 0～12000 mm、短支撐 4000～10000 mm，目標分別為共同 3000～6000 mm 對應的 local 第 2、1 區
- **AND** 純位置 fixture 的長支撐 Jack 在 3500 mm、短支撐 Jack 在 5000 mm
- **THEN** mapping／overlap 檢查 SHALL 不因 3500 mm 位於全組重疊 4000～10000 mm 之外而拒絕該位置對應
- **AND** 同區間距 SHALL 為 1500 mm
- **AND** 此純位置 scenario SHALL NOT 宣稱完整材料 layout 已合法；原接頭／Column／Beam／Jack 避讓 SHALL 仍獨立檢查，失敗時仍為 invalid

### Requirement: 局部資料與共同比較資料必須分離

Project rows、local target multiset、ordered pieces 與正式 Jack placements SHALL 保留每支 From→To 的 station／region 定義。共同 station／region SHALL 是當前幾何的衍生 comparison 資料，MUST NOT 回寫成局部資料或加入另一份持久化區域真相。成果比較語意 marker SHALL 僅記錄評估來源，不是持久化共同區域表。新自動／人工完整評估、shared、neighbor、minimum 與 diagnostics SHALL 共用該語意；載入歷史成果 SHALL 依下面的來源辨識，不假裝已重新評估。

#### Scenario: 存檔重開保持局部語意

- **WHEN** 跨支撐共同投影完成後存檔並重新開啟同一前置 schema 4 Project
- **THEN** 原局部 targets／centers／regions／pieces SHALL 原樣保留
- **AND** 原語意 marker 的有／無及原值 SHALL 保留，Open／Save／Save As SHALL 不補新 marker
- **AND** 下次明確求解或重算 SHALL 從正式幾何衍生 facts，不以舊共同編號推回 local 資料

#### Scenario: local 快取可重用但共同位置必須重建

- **WHEN** 起點世界位置改變但 local Phase 1 inputs 相同，允許命中合法 local candidate cache
- **THEN** common comparison facts SHALL 使用新幾何重建
- **AND** SHALL NOT 沿用舊 common station／region

### Requirement: 人工配置不得被自動目標規則限制

人工 staged 重算 SHALL 驗證群組幾何並將實際 Jack 投影至共同區域，使用相同同區 spacing；MUST NOT 將嚴格自動 target multiset 或 target 不符新增為人工 layout 的 hard constraint。人工 Jack 可跨出目標；其實際共同區域由實際位置唯一分類，不從輸入 target 猜測。無法建立可靠幾何／shared facts 時 SHALL 保留既有 committed result 並拒絕 staging。

已確認人工placements及保存verdict SHALL 不被automatic target mapping、候選／cache、背景或readonly analysis、Load／Save／Save As／export自行覆寫。明確新操作僅在完整成功提交時可取代；input正式修改仍 SHALL 沿原invalidation，不能解讀為人工結果永久鎖定。B方案的shared actual跨區 SHALL 不新增拒存條件；可完整評估的engineering-invalid結果仍依確認流程保存，幾何／source／numeric無法評估則保留舊成果且拒絕不完整staging。

#### Scenario: 唯讀與自動候選不覆寫人工成果

- **WHEN** 已有人工確認保存的layout，執行target mapping、candidate cache hit、readonly trial、Load／Save或export
- **THEN** SHALL 保留其placements、stored verdict／score／minimum、raw diagnostics及時間／dirty，不自行採用候選或升級marker
- **AND** 使用者另行修改正式input時 SHALL 仍套用既有invalidation，明確新操作須完整commit才替代成果

#### Scenario: 人工跨目標仍以實際區域檢查

- **WHEN** 人工把 Jack 移到不同於自動目標的區域，且其位置可唯一映射
- **THEN** SHALL 使用新的實際共同區域及適用 spacing 判定
- **AND** SHALL NOT 僅因 target 不符或組內自動目標設定衝突而拒絕人工配置
- **AND** 可解析但工程 spacing 不合法的結果 SHALL 沿前置 change 的 invalid 保存語意處理

### Requirement: 必要接點與共同區域必須維持獨立契約

系統 SHALL 保留已完成 add-required-support-joints 的三槽 position／jack_side、nominal 整數材料累積交界及完整 Jack 側別規則。必要位置 SHALL 從各支自身 From 起算，使用既有 effective piles 的 actual local region 判定側別適用性；MUST NOT 改用 common region／target 判斷、把 RequiredJoints 加入共同柱列 sources、將 r／pieces／start／end 吸附 canonical plane，或借 1 mm matching／投影 1e-9 觸發帶放寬整數精確命中。共同 target boundary 對齊 SHALL 只改 derived comparison interval，不改 local evaluator 的輸入。

SharedLayoutGroup SHALL 保留兩 lane 各自完整三槽及最多六個位置的 transient local 聯集，逐 lane 檢查 own side／local region、Gap、禁區、端部及 verdict／score；RequiredJoints MUST NOT 新增為兩 lane 必須相等的欄位，不要求世界接點共線，也不擴張至同 Zoning 普通支撐。B 逐 lane common facts SHALL 不取代這些工程判斷。

自動 required preflight SHALL 仍在 cache key／lookup、候選生成及 Phase 2 前執行。非空 own／shared required contexts 下，缺候選、無 shared 交集或 Phase 2 失敗 SHALL 不採可提交的無限制／invalid fallback，亦不得提交部分 staged cache updates；空設定仍保留既有分支。候選快取 SHALL 保留完整 own／partner local generation contexts 及規則版本，MUST NOT 只用必要位置聯集或共同幾何 key 取代；等價 slot 換序可重用布局，但 required facts SHALL 按當前槽位重建。World geometry 改變但完整 local 條件等價時，common facts 仍 SHALL 重新投影。

人工豁免自動 target／預檢 SHALL 不豁免必要接點的 actual-local evaluator；可完整評估的 missing／kind／side-invalid SHALL 依原確認流程保存 invalid。Own 與同步 shared partner 完整三槽仍 SHALL 納入 target-scoped stale；no-op／cancel／stale 不改原 marker／診斷。Required issues 的 codes／priority、not_evaluable checks、slot／local region／piece endpoints 來源及 required-search diagnostics SHALL 不因 comparison metadata 重建被刪除或換成 common 值。只有完整且通過既有入口 adoption guard 的新成果才可提交 common marker。

#### Scenario: 精確必要位置不借投影誤差原則

- **WHEN** 必要位置為整數 4500，材料交界在 4501，或附近共同柱列因 matching 形成非整數 canonical plane
- **THEN** 必要交界 SHALL 仍按整數累積精確相等判斷，不將 4501 或 canonical plane 當成 4500，不從 RequiredJoints 新增 plane
- **AND** 此純規則 scenario SHALL 不宣稱特定完整材料 layout 已通過其他禁區／Jack 約束

#### Scenario: 必要側別與外部比較使用不同區域

- **WHEN** required position 與實際 Jack 屬同一 local region，但被他支實體柱形成的共同 plane 分在不同 common regions
- **THEN** 已適用的 required side SHALL 仍檢查；跨 common region SHALL 不解除該 local constraint
- **AND** 反向情況（local region 不同而 common region 相同）SHALL 不新增 required side 適用性；外部 spacing 另按 actual common facts 判斷

#### Scenario: 雙路不同必要設定仍使用同一布局

- **WHEN** 已通過 shared gates 的兩 lane 各設定三個不同必要位置，且同 Zoning 有未加入此 shared 的普通支撐
- **THEN** 共用 local 排列 SHALL 同時滿足最多六個位置並逐 lane 保留 own side／Gap／issues，不因設定不同拒絕或只評第一 lane
- **AND** 原三槽不回寫聯集、不要求世界接點共線，普通支撐 SHALL 不繼承六點限制，B 外部 comparisons 仍各自投影

#### Scenario: 新共同包裝不遺失必要接點快取條件

- **WHEN** own 必要位置不變，但 partner side／正式長度／Beam／effective piles context 改變，或僅交換語意等價的 position／side 槽位
- **THEN** 前者 SHALL 不重用舊 validated candidates；後者 MAY 重用布局但 SHALL 重建當前 slot／lane facts
- **AND** cache identity SHALL 保留 required_joints_nominal_v1 與完整 local contexts，common facts 不放進 local cache 或沿用舊 world 投影

#### Scenario: 必要預檢及非空失敗仍保護正式狀態

- **WHEN** common 前置條件已通過，但必要位置已證明不可達／位於無條件禁區，或非空 required contexts 搜尋後缺候選／無 shared 交集／Phase 2 失敗
- **THEN** 預檢失敗時 cache key／lookup、生成與 Phase 2 SHALL 未呼叫；後續搜尋失敗 SHALL 不採無限制／invalid fallback
- **AND** 兩者 SHALL 均保留操作前成果／marker／cache／dirty，不提交 staged cache updates；有限搜尋失敗不宣稱工程無解

#### Scenario: 人工 required invalid 與過期檢查仍成立

- **WHEN** 人工布局可完整評估但缺必要接點或違反 own side，或開啟後 own／同步 shared partner 的三槽 position／side／slot 改變
- **THEN** 前者 SHALL 依既有流程確認保存 invalid 並保留 local issue facts；後者 SHALL 判 draft stale，不提交新 marker
- **AND** 無關 member 的 required 設定不單獨造成 target-stale；actual common 跨區與 target 豁免均不解除 required hard constraints

#### Scenario: 新共同診斷保留必要接點診斷

- **WHEN** 完整新自動共同評估產生 adjacency metadata，或人工實際修改後產生 required local issues
- **THEN** SHALL 保留／重建當前 required codes／slot／local regions／端點；自動 required-search contexts／規則版本／counts SHALL 不被 comparison reserved-key 重建整欄刪掉
- **AND** 人工未重新搜尋的 Phase 1 診斷只作歷史來源，不宣稱已重跑；no-op／Load／Save SHALL 保留原 snapshot

#### Scenario: 空非空必要設定使用完成後基線

- **WHEN** 本 change 只新增共同比較，對必要接點完成版本的普通／shared、單／雙 Jack、空／非空必要設定比較 local Phase 1 輸出
- **THEN** pieces、local centers／regions、score／breakdown、候選順序及 retained pool SHALL 精確保持該基線，只有本 scope 共同比較可改 global 結果
- **AND** SHALL 不以較早空設定 regression fixture 代替非空設定基線、不提高搜尋容量或回復未受限制生成

### Requirement: 成果比較語意必須獨立辨識

系統 SHALL 逐 Support result item 從既有 `search_diagnostics.support_comparison_semantics` 辨識保存時的比較規則；本共同比較語意識別 SHALL 是 exact string `common-regions-v1`。Project schema version SHALL 仍沿前置 schema 4，不新增頂層欄位或必填資料形狀。完整通過前置結構／local placements 驗證的舊資料，若 marker 缺少、未知或值型別不符，SHALL 分類為 legacy-or-unknown／共同規則未重算；MUST NOT 因 marker 缺少而補值、猜 producer、改 valid／score／reason／minimum 或拒絕原本結構合法的 Project。

「完整結構」SHALL 包含必要接點 apply 後的 RequiredJoints 三槽 row contract 及既有 required issue metadata 驗證。U1 SHALL 不擴張為舊格式 migration；缺該欄位的較早 schema 4 檔案 SHALL 沿原規則 atomic 拒絕，不補三空槽、不因 legacy／common marker 放行。可載入的歷史來源 fixture SHALL 從必要接點已完成、common 未實作的 producer 取得，MUST NOT 將手工補欄的較早快照稱作未修改的歷史 producer 輸出。

共同 marker SHALL 表示「保存時使用此比較語意的快照」，不是 Load 時已重新驗證、也不保證 valid=True。schema label（含 missing／older／4）、Jack 數量、完整 placements、policy_id／version、adjacency records、phase2_executed、時間、stored validity SHALL NOT 代替 marker。原結構／引用／projection 毀損 SHALL 仍按前置契約拒絕，不能以 legacy-or-unknown 放過。

#### Scenario: 舊 schema 4 無 marker

- **WHEN** 由前置版本產生的 schema 4 Support result 無 common marker，stored valid=True 且具有完整 placements／adjacency diagnostics
- **THEN** SHALL 保留原工程資料、分數、validity 與最小距離，分類為共同規則未重算
- **AND** SHALL NOT 用 schema 4 或完整 diagnostics 宣稱新共同區域合法

#### Scenario: 缺必要接點欄位不因歷史來源放行

- **WHEN** 較早 schema 4 檔案的 Strut row 缺 RequiredJoints，無論 result marker 缺少、未知或 common
- **THEN** Open SHALL 按既有 row contract atomic 拒絕並保留現案，不補三空槽或更新 result marker
- **AND** 已有完整現行結構、僅缺 common marker 的歷史成果 SHALL 仍依 U1 顯示及附來源標示匯出

#### Scenario: 版本 label 不改變成果語意

- **WHEN** 相同 schema 4 結構的資料依前置契約以 missing、較舊或 4 的 label 成功載入
- **THEN** 相同 marker SHALL 得到相同來源分類
- **AND** Save 改寫 version label 為 4 SHALL 不升級 result 的比較語意

#### Scenario: 未知及非字串 marker 保守處理

- **WHEN** otherwise-valid result 的 marker 是未知字串、null、bool 或其他未辨識值
- **THEN** SHALL 保留 raw value，顯示來源未確認／共同規則未重算，不自動改為 common-regions-v1
- **AND** SHALL NOT 把這種來源狀態當成工程 invalid 或已驗證無適用 comparisons

#### Scenario: 有 common marker 是已保存快照

- **WHEN** otherwise-valid result 帶 exact common-regions-v1，包括 stored valid=False 的可解析工程結果
- **THEN** SHALL 辨識為已保存的共同比較快照並保留原 valid／reason／score
- **AND** SHALL NOT 因 marker 自動變 valid=True，或聲稱 Load 執行過重新評估

#### Scenario: 同一 Project 有新舊成果

- **WHEN** Z1 帶 common marker，Z2 無／未知 marker，且另有 Waler result
- **THEN** SHALL 逐 result item 分類；Z1 marker SHALL 不升級 Z2，也不套到 Waler
- **AND** 無 Support result 的 Project SHALL 不要求 marker，不補造 result

### Requirement: 語意升級必須伴隨完整評估提交

只有完整自動求解或有實際 layout 修改的人工 staged 全域重算，使用當下整組 geometry、全部 actual placements、共同 frame／regions 完成比較，並重建一致的 comparison diagnostics、minimum、全域 score／validity 後，系統 SHALL 在新 staged result 寫入 common marker，與結果原子提交。只有 producer 的已完成共同評估可生成 marker，不以執行中程式版本、保存動作或某個單支重新驗證判斷。

自動／人工 complete comparison 的工程-invalid 結果 SHALL 保留原 invalid 判定並可持有 common marker；marker 不等於方案合法。Load、Save、Save As、唯讀分析、single-neighbor 計算、Editor 開啟／取消／no-op、局部評估、失敗／中斷／stale／部分結果 SHALL NOT 改原 result marker、比較值、時間、dirty 或 persisted projection。比較規則升級 SHALL 不修改局部 placements／target 定義或做批次檔案 migration。

#### Scenario: 自動完整評估提交新 marker

- **WHEN** 完整共同評估結果通過既有 adoption guard 並提交
- **THEN** 新 result 的 common marker、全部 comparison-derived values 及 diagnostics SHALL 同次採用
- **AND** 未被此操作更新的其他 Zoning results SHALL 保留各自來源

#### Scenario: 人工實際修改後全組重算

- **WHEN** 舊成果有實際 layout 修改，人工對整組 facts 完成共同評估且使用者確認成功
- **THEN** SHALL 提交新的比較來源與完整重算值，不只覆寫 marker 或保留舊 local pair records
- **AND** 取消／stale／任一 staging 失敗 SHALL 保留原舊成果及其 marker

#### Scenario: 同值確認不得作為語意升級

- **WHEN** 使用者開啟舊成果 Editor，沒有真正 layout 修改而確認、取消或關閉
- **THEN** SHALL 依正式 no-op 契約原樣保留 result／metadata／時間／dirty
- **AND** 即使唯讀分析可試算共同位置，也 SHALL NOT 提交 common marker

#### Scenario: 重算失敗不得補標記

- **WHEN** 共同幾何／目標 gate／shared invariant 失敗，或 worker 中斷、cancel、stale，或只完成部分比較
- **THEN** 原 committed result SHALL 保留，SHALL NOT 宣稱已依 common-regions-v1 完成評估

#### Scenario: 無適用 pair 與未評估分開

- **WHEN** 完整共同評估確定沒有適用 comparisons
- **THEN** SHALL 同次提交common marker、minimum=None及完整零適用pair的comparison evidence，表示比較已完成但無適用pair
- **AND** 尚未共同重算的舊 result SHALL 不被歸入這個已完成狀態

### Requirement: 語意 marker 必須跨保存與呈現保持來源

marker 與 raw diagnostics SHALL 在 clone、serialization、hydration、Save／Save As 及後續 reopen 保留；缺少 key SHALL 仍缺少，未知原值 SHALL 不被替換。只有上項評估提交允許更新 marker。對 diagnostics 的 typed normalization SHALL NOT 遺失來源後又用當前程式預設補回 common。

Raw邊界 SHALL 是前置contract已要求的object；其他合法JSON extension keys及巢狀值 SHALL 保留並在mutable clone／hydrate／adoption時隔離alias，不新增nested診斷schema限制。Typed SolverDiagnostics的from_dict／to_dict SHALL 只作搜尋view，不回存raw metadata。完整新評估 SHALL 重建comparison-derived keys後寫reserved marker；舊snapshot SHALL NOT 蓋回新來源。容器毀損仍按既有結構拒絕，不因marker未知而接受非dict；新producer的roundoff metadata SHALL JSON-safe，不存Decimal物件／NaN／Infinity。

新producer SHALL 在既有raw diagnostics內以`support_common_assessment`保存D6.3最小evidence：版本／complete、完整unit/member及physical Jack identities與saved regions、全部consecutive boundary records／terminal statuses、完整適用physical pairs及已認證distance／outcome、適用pair count、minimum值與來源pair IDs。此為可選diagnostic extension的保存快照，不是Project schema／共同幾何truth；舊資料缺失／未知／矛盾 SHALL 原樣保存，不因新typed audit增加Load／Save拒絕或migration。完整新評估 SHALL 原子替換此comparison-derived evidence，其他未知合法JSON extensions仍透明保留。

對legacy-or-unknown，在沒有本次明確trial／evaluation時，current common validity／minimum／records SHALL 是unavailable；stored validity／score／minimum可作歷史值呈現，但 MUST 附來源限定，不能覆寫工程validity或當成current common verdict。明確readonly trial產生的current assessment SHALL 與saved snapshot分開，不寫marker或改saved status。UI／summary SHALL 區分「未重算」與「完整common評估後不適用」。依U1歷史成果 SHALL 可顯示及附來源標示匯出；歷史輸出 SHALL NOT 宣稱已按新規則驗證。

#### Scenario: Save As 舊成果後仍是舊來源

- **WHEN** 沒有明確重算的舊 result 執行 Save／Save As 後重開
- **THEN** marker absence／raw value、stored verdict／score／minimum SHALL 原樣保留
- **AND** SHALL NOT 因新程式寫檔或 version label 變 4 而補 common marker

#### Scenario: diagnostics 正規化不丟失來源

- **WHEN** 已保存 common marker 的成果經 UI typed view、clone、serialization 與 reopen
- **THEN** persisted raw marker SHALL 不被濾掉、重設或從另一 result 複製
- **AND** 舊成果原本無 marker SHALL 不因相同 view 流程取得新 marker

#### Scenario: 舊合法判定不是新共同合法判定

- **WHEN** legacy-or-unknown result 的 stored valid=True 且有數字 minimum
- **THEN** SHALL 明確顯示該值是歷史判定，current common assessment 尚未完成
- **AND** SHALL 不把舊 minimum 填入新 common minimum、不將舊 valid 當新規則已驗證

#### Scenario: 未知巢狀 diagnostics 不遺失也不共享 mutable alias

- **WHEN** 合法 raw diagnostics 包含 unknown nested extension keys／未知 marker 值，經 clone、hydrate、view、Save／reopen
- **THEN** SHALL 保留原 JSON 值及 marker 有／無；改動 staged 副本 SHALL 不改 source snapshot
- **AND** typed diagnostics view SHALL 不把未知 key 丟掉後回存

#### Scenario: 新評估不得被舊 snapshot 覆蓋

- **WHEN** automatic finalization 或 manual full recalculation 重建比較 metadata
- **THEN** SHALL 同次提交新 comparison values 與 marker，舊 local pair records 不被合併回來
- **AND** no-op／cancel／部分評估 SHALL 不執行這個升級 merge

### Requirement: 成果比較狀態必須使用 typed 唯讀投影

Application SHALL 逐result item提供typed semantics／saved-assessment／current-assessment及typed evidence issues，與engineering valid／reason分開。無／未知marker的saved status SHALL 為unassessed，不因minimum=None或看似common evidence改類；exact marker SHALL 核對D6.3 producer evidence的型別／identity／完整coverage／terminal statuses／minimum一致性。finite minimum與完整適用pairs一致才為saved applicable-comparisons，None與完整零適用pair evidence一致才為saved no-applicable-pairs。

exact marker但evidence缺失／未知版本／矛盾 SHALL 為saved-assessment-inconsistent，semantics仍為common-regions-v1；SHALL 保留raw marker、diagnostics、result valid／reason／score／minimum，不重算、不補值、不降格為legacy、不當engineering-invalid，也不新增Load／Save拒絕條件。唯讀audit SHALL 只核保存資料自洽，不投影當前geometry、重跑Solver或宣稱工程已驗證。Current assessment SHALL 只由本次明確計算產生，區分applicable-comparisons、no-applicable-pairs、geometry-unevaluable、numeric-unresolved；後兩者 SHALL 不產生已完成common verdict／minimum。無Support result SHALL 返回沒有此view，不套用Waler。

#### Scenario: 同為 null minimum 的新舊成果狀態不同

- **WHEN** 無marker舊成果及帶完整一致零適用pair evidence的exact common marker成果都保存minimum=None
- **THEN** 前者 saved status SHALL 為 unassessed，後者 SHALL 為 saved no-applicable-pairs
- **AND** 兩者 SHALL 都不宣稱本次 Load／view 重新計算

#### Scenario: 有 common marker 但沒有完整保存證據

- **WHEN** exact marker成果的support_common_assessment缺失、未知版本或缺少boundary／physical Jack coverage
- **THEN** SHALL 為saved-assessment-inconsistent，不能僅憑finite／None minimum分類為成功評估
- **AND** Load／view／round-trip SHALL 保留原marker、nested raw diagnostics與所有保存工程值，不重算／補值／新增工程invalid

#### Scenario: 保存 minimum 與 comparison evidence 矛盾

- **WHEN** exact marker成果minimum=None但evidence含適用pair，或finite minimum卻無適用pair／與minimum來源record不一致
- **THEN** SHALL 以typed evidence issue顯示saved-assessment-inconsistent，不將矛盾當no-applicable-pairs
- **AND** Save／reopen／export SHALL 保留原snapshot並附來源限定，不修補marker或minimum

#### Scenario: 試算失敗不改保存來源

- **WHEN** 已保存 common 或歷史快照的 readonly trial 發生 geometry-unevaluable 或 numeric-unresolved
- **THEN** current outcome SHALL 指出該次不可評估狀態，saved semantics／verdict／minimum SHALL 保持原值
- **AND** SHALL 不把失敗換成 no-applicable-pairs 或改工程 bool

### Requirement: 舊成果顯示與匯出必須附來源限定

系統 SHALL 保留legacy-or-unknown committed Support result的顯示與匯出，不以未共同重算為由阻擋或新增確認流程。Application SHALL 逐result item提供唯讀來源投影給UI／summary／Excel／DXF。legacy-or-unknown SHALL 標示「舊語意／來源未確認；共同規則未重算」；exact marker且saved evidence一致的成果 SHALL 標示「共同區域比較（已保存判定）」；saved-assessment-inconsistent SHALL 標示「共同區域語意；保存評估證據不足或矛盾」，仍可依U1匯出，不改工程警示。標示 SHALL 不表示本次重新驗證。Excel材料明細 SHALL 在獨立「比較語意」欄對應各筆成果；DXF SHALL 對每個可見支撐提供來源文字，shared兩個實體member皆可追溯。歷史工程值若呈現 SHALL 同時附來源限定。

來源標示 SHALL 與工程合法性／不合法原因及 DXF 工程警示分開，不因 legacy 分類改寫其 bool／reason。顯示及匯出 SHALL 不觸發重算、不補 marker、不修改 committed comparisons／metadata／時間／dirty，不新增 Project schema 欄位。無 Support result 的其他輸出 SHALL 不被套上 Support 語意標示。

來源投影 SHALL 由 Application 以既有 result/member identity／visibility 提供；export adapters SHALL 不讀 marker 或另判工程合法性。Excel SHALL 在原12欄後附來源欄並維持原合法性正規化、材料筆數／數量與彙總。DXF 來源文字 SHALL 是 SD_RESULT_SUPPORT 上獨立可驗證的 result annotation，不使用 invalid warning layer／role／style，不新增 Project／background layer或改 dimension／Jack／warning 計數；兩模式與shared逐member來源均適用。字型、anchor、identity、文字與數量的磁碟重讀驗證 SHALL 在既有 audit／原子替換前完成。來源標示失敗 SHALL 保留目的檔及正式狀態。

#### Scenario: 舊合法成果附限定匯出

- **WHEN** stored valid=True 的 legacy-or-unknown 成果匯出至 Excel 或 DXF
- **THEN** SHALL 成功輸出原布局與歷史判定，附共同規則未重算的來源標示
- **AND** SHALL 不要求先重算或新增確認，不將該成果宣稱為新共同規則已驗證

#### Scenario: 舊不合法成果保留工程警示與來源

- **WHEN** stored valid=False 的 legacy-or-unknown committed result 被匯出
- **THEN** SHALL 沿用既有允許匯出政策，保留原不合法原因及工程警示
- **AND** SHALL 另附來源限定，不將歷史來源本身當作新增工程不合法原因

#### Scenario: 新舊成果混合輸出逐成果標示

- **WHEN** 同一輸出包含有 exact common marker 與無 marker 的不同 Zoning 成果
- **THEN** Excel 每筆明細及 DXF 每個可見支撐 SHALL 對應各自成果來源
- **AND** SHALL 不以 Project 或整份輸出的新語意標題取代舊成果限定

#### Scenario: 匯出不升級來源或改變正式狀態

- **WHEN** 舊成果被檢視或匯出，無論匯出成功或失敗
- **THEN** marker absence／raw value、stored verdict／score／minimum／comparisons 及 metadata／時間／dirty SHALL 不變
- **AND** SHALL 不觸發 Solver，也不將輸出標示回寫為 Project schema 欄位

#### Scenario: 合法歷史成果來源標示不是 invalid warning

- **WHEN** 既有工程合法性投影為合法的歷史 Support 被匯出 DXF
- **THEN** SHALL 產生 result source annotation，但不因 legacy 建立 SD_WARNING_INVALID_RESULT／SD_WARNING_CJK
- **AND** dimension／Jack 計數與工程警示數 SHALL 不因來源文字而增加

#### Scenario: 來源標示重讀失敗保留目的檔

- **WHEN** Excel來源欄或DXF來源文字的 identity／內容／數量／style／anchor 重讀驗證失敗
- **THEN** SHALL 不原子替換正式目的檔，既有檔案與Project state維持原狀
- **AND** 不新增阻擋歷史成果的確認流程；這是既有輸出驗證失敗語意
