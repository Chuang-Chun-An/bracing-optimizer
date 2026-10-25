# Spec Delta

## 閱讀導航

- **P0 現在必讀（3項）**：「共同位置必須由現場幾何投影」「局部工程資料必須與投影比較資料分離」「投影間距數值判定必須保留工程門檻」。
- **P1 實作前閱讀**：physical shared facts、必要接點、完整提交與typed狀態；`../../design.md` D1～D5。
- **P2 需要時再讀**：raw保存／U1匯出／REMOVED歷史規則；先不用研究舊canonical plane演算法。Capability名稱沿用既有路徑，新評估不建立共同區域。

## ADDED Requirements

### Requirement: 投影間距數值判定必須保留工程門檻

Engineering Hard Constraint：projected spacing SHALL 依數學式abs(q_i-q_j)>=500mm判定；500接受、499.9失敗。Implementation Detail：SHALL 沿用既有certified numeric policy，1e-9mm只作精密重算trigger，使用IEEE roundoff bounds／exact expressions與既有多精度重算，不作允許不足的工程容差，不引用1mm column matching tolerance。無共同overlap工程門檻亦不需overlap數值認證。Diagnostics及formatter SHALL 使用同一次certified結果；無法認證 SHALL 為numeric-unresolved並中止整次提交，不當pass／no-pairs或一般無解fallback。

#### Scenario: 理論500的浮點尾差

- **WHEN** 投影浮點顯示499.99999999999994而exact expression可證距離500
- **THEN** SHALL 經既有精密路徑接受並保存certified outcome；不由顯示四捨五入重新判定

#### Scenario: 確定不足不得容差放行

- **WHEN** exact projected距離499.9mm
- **THEN** SHALL 失敗，不用1mm或1e-9容許不足

#### Scenario: 平移重排保持結果

- **WHEN** 相同可表達幾何整組平移或重排rows／lanes
- **THEN** SHALL 保持pair identities與spacing verdict；不以raw world magnitude定另一epsilon

#### Scenario: 無法認證保留正式狀態

- **WHEN** 任一必要spacing經既有精密重算仍無法判定
- **THEN** SHALL 回numeric-unresolved、沒有完整新marker／minimum，不改原results／cache／dirty／path

#### Scenario: 無需認證不存在的overlap規則

- **WHEN** 有效axes的支撐完全分離或endpoint-only contact
- **THEN** SHALL 建投影並評估spacing，不呼叫共同overlap predicate作admission

### Requirement: 雙路對外投影必須保留每個實體 Jack

SharedLayoutGroup SHALL 為每lane每actual Jack保留unit／member／piece identity、local center／region、實際world center及共同方向projected center。局部merged piles及其來源不改；新比較 SHALL NOT 投影merged column到代表線、要求canonical boundary映射、合併或平均兩lane Jack位置。Local shared invariants仍須先成立；兩lane投影不同不構成新gate；只供排序的代表點不作spacing來源。既有可解析finite invalid人工center SHALL 保存coverage metadata，不裁切／移Jack或新增兩lane交集domain要求。

#### Scenario: 共用局部中心與實際投影可不同

- **WHEN** shared兩lane ordered pieces與全部local centers一致但actual world位置略不同
- **THEN** SHALL 逐lane記q並全部對外比較，不要求合成代表region

#### Scenario: 第二支不一致仍拒絕

- **WHEN** shared第一Jack local center相同而第二Jack不同
- **THEN** SHALL 回既有shared invariant failure，不平均修復

#### Scenario: 雙路雙Jack的完整coverage

- **WHEN** 兩shared units各兩lane每lane2Jack
- **THEN** SHALL 每unit有4facts、單一external boundary16pairs，內部不比、材料仍各實體計

#### Scenario: merged來源不再造成共同mapping錯誤

- **WHEN** shared merged finite boundary有多lane來源，或原共同map會一對多／空區
- **THEN** SHALL 不為新評估建立共同plane／target mapping；local merged與逐laneRequiredJoints檢查仍適用

#### Scenario: 可解析人工invalid不增加range gate

- **WHEN** 人工finite center超出自己的物理coverage且原layout可解析
- **THEN** SHALL 依既有B契約計算各lane仿射投影、標示coverage與原工程invalid，完整可評估則仍可確認保存

### Requirement: 局部工程資料必須與投影比較資料分離

系統 SHALL 保留local ColumnPositions／effective merged piles、Jack local placements／regions、TargetJackRegions及RequiredJoints為各自原有語意；新跨unit比較只衍生actual projected facts，不建立或回寫common regions、canonical planes、mapped targets。自動候選 SHALL 只符合自身local targets；跨普通支撐target不一致、缺內部柱、1mm柱列chain或局部區跨舊共同boundary均不得形成新拒絕。Cache SHALL 只重用local候選，每次operation依當前geometry重建投影facts，不擴大local cache identity或改local搜尋／評分。

#### Scenario: Y1A局部第2區可進搜尋

- **WHEN** S13柱位約7849.94／13449.9、S14約8549.94／12749.9，各target=[2]且其他local條件有效
- **THEN** SHALL 不報unique common target失敗並可進local搜尋；選出的global方案仍須全部投影pairs>=500及其他規則

#### Scenario: 缺柱跨越舊共同區不拒絕

- **WHEN** A柱在3／6／9m，B只在3／9m且各選合法local target
- **THEN** SHALL 各自求解，不建立歧義common map或strict common multiset gate

#### Scenario: 柱列matching容差不再影響admission

- **WHEN** 不同支撐column形成舊1mm等價chain或原canonical plane會移動local boundary
- **THEN** SHALL 保留自己的local columns／region boundary，不建立common matching／snapping hard gate

#### Scenario: 同local資料移動世界geometry

- **WHEN** cache命中但group的實際From位置改變且仍符合其餘條件
- **THEN** local candidates SHALL 可沿既有key重用，但projected facts／全pairs／minimum須以本次geometry重建

#### Scenario: 普通target與雙路local target分開

- **WHEN** ordinary支撐targets各不同，或shared內部canonical local targets不同
- **THEN** ordinary SHALL 不被跨支撐target一致性拒絕；shared內部既有相同targets gate仍適用

### Requirement: 必要接點必須保持局部工程語意

Engineering Hard Constraint：RequiredJoints SHALL 保持前置正式契約，沿各支From的nominal integer position及既有any／inside／outside側別、完整三槽／空槽配對、逐lane evaluator、own／partner contexts及issue priority；不得投影／canonical snapping／依target排序或建立永久Jack identity。空／非空設定的候選生成、required_joints_nominal_v1 cache identity、geometry修改／DXF update保存設定、人工三槽stale與失敗保護 SHALL 保持。不存在完整合法candidate的既有empty fallback／adoption guard與numeric-unresolved abort SHALL 不互相替代。

#### Scenario: 接點名義位置不隨投影變動

- **WHEN** local required position6000且jack_side=inside（From側），世界投影不是6000
- **THEN** SHALL 仍以local nominal6000／inside檢查，不用q或代表plane，不新增BEFORE／AFTER輸入值

#### Scenario: 兩lane各自接點限制

- **WHEN** shared兩lane各有不同合法RequiredJoints設定與own／partner contexts
- **THEN** SHALL 各自檢查並保留兩組三槽與issue metadata；不任選lane／複製另一lane

#### Scenario: 空與非空搜尋基線不變

- **WHEN** 相同local inputs在新projection wrapper前後求候選
- **THEN** 候選pieces／centers／regions／score／retained order SHALL 相同；只取消後置common filter，不改required generation／quota

#### Scenario: 目標排序不改必要槽位

- **WHEN** targets[4,2]正規化為[2,4]而RequiredJoints有空槽及side配對
- **THEN** SHALL 原樣保留必要三槽／配對，cache等價重用仍重建當前slot facts

#### Scenario: 必要設定變動使draft過期

- **WHEN** manual draft建立後任一own／partner RequiredJoints三槽變動
- **THEN** SHALL 依既有stale拒絕、不提交新來源或覆寫原result

#### Scenario: 必要接點缺候選與數值失敗不同

- **WHEN** required搜尋沒有完整candidate，或projection無法認證
- **THEN** 前者 SHALL 沿既有empty fallback與adoption guard；後者SHALL abort保留原狀，不偽裝一般無解

#### Scenario: 載入與DXF不放寬必要欄位

- **WHEN** schema4缺必要欄位或DXF更新支撐幾何
- **THEN** 缺欄位 SHALL 仍拒絕；新row三空槽及既有row geometry更新保留設定契約維持

#### Scenario: issue與人工invalid政策不變

- **WHEN** required issue或spacing不足出現在可解析人工layout
- **THEN** SHALL 依既有issue metadata／priority與人工確認政策處理；不為本change降低required assertion

## MODIFIED Requirements

### Requirement: 共同位置必須由現場幾何投影

系統 SHALL 由各實體Jack世界中心投影到同一確定性群組有向支撐方向取得q；local t對應P=From+t*u，q=(P-O)·d。Ordinary與shared各lane均使用自己的正式From／To，不以local差、總長比例、平均代表點、raw來源方向或Euclidean距離替代。起點錯開、長短不同及允許小角度 SHALL 如實反映；投影不重寫local資料或建立共同區域。

#### Scenario: 起點錯開使局部差值與現場差值不同

- **WHEN** A起點0／local4000，B起點1000／local3000且axes平行
- **THEN** 兩者q SHALL 都4000、距離0而spacing失敗，不用local差1000

#### Scenario: 起點錯開後仍保留正確間距

- **WHEN** A起點0／local3500，B起點4000／local1000且axes平行
- **THEN** SHALL 得q3500／5000、距離1500並通過spacing

#### Scenario: 允許角度內的投影不是長度縮放

- **WHEN** 兩axis不完全平行但在5°內
- **THEN** SHALL 用各自世界中心dot共同方向，不作長度比例縮放

#### Scenario: 整組平移及輸入重排

- **WHEN** 相同可表達group geometry整組平移／row或lane重排
- **THEN** SHALL 取得等價spacing／minimum／verdict，direction不依首筆row

### Requirement: 人工配置不得被自動目標規則限制

人工layout SHALL 不受自動TargetJackRegions符合性或不存在的共同target規則限制；仍依全部actual placements及當前geometry比較全部external投影pairs。可解析engineering-invalid結果的confirm／cancel／stale／no-op、RequiredJoints及shared local invariants保持；geometry／numeric不可評估不commit。已確認人工成果 SHALL 不被readonly／cache／候選／保存／export自動覆寫。

#### Scenario: 唯讀與自動候選不覆寫人工成果

- **WHEN** 檢視已確認manual result、命中cache或只產生自動候選但未完整採用
- **THEN** SHALL 保留已確認placements／comparison來源，不自動恢復local target布局

#### Scenario: 人工跨目標仍以實際區域檢查

- **WHEN** manual把Jack移出自動local target而布局可解析
- **THEN** SHALL 比較實際q的全部pairs；不符合target本身不invalid，500mm及既有local engineering仍適用

### Requirement: 成果比較語意必須獨立辨識

系統 SHALL 逐Support result以既有diagnostics內獨立marker識別legacy-or-unknown、exact common-regions-v1與exact projected-spacing-v1；marker不是Project schema／version label、合法性或本次重算證明。新全部投影評估 SHALL 使用projected-spacing-v1，不冒用common-regions-v1；v1保存來源及U1保留。無／未知／非字串marker SHALL 原樣保留，既有schema4必要欄位／結構拒絕不放寬。

#### Scenario: 舊 schema 4 無 marker

- **WHEN** 舊schema4 result沒有marker
- **THEN** SHALL 為legacy-or-unknown，不因schema4／valid／local region或minimum推成新來源

#### Scenario: 缺必要接點欄位不因歷史來源放行

- **WHEN** Project缺RequiredJoints等既有必填欄位
- **THEN** SHALL 依既有結構契約拒絕，不因legacy或v1來源放行

#### Scenario: 版本 label 不改變成果語意

- **WHEN** version label3／4／未來整數的otherwise-valid payload有相同marker
- **THEN** SHALL 來源相同；Save改label4不升級語意

#### Scenario: 未知及非字串 marker 保守處理

- **WHEN** otherwise-valid raw marker是未知字串、null、bool或其他未識別JSON值
- **THEN** SHALL 保留原值、分類legacy-or-unknown，不變工程invalid或已評估無pair

#### Scenario: 有 common marker 是已保存快照

- **WHEN** otherwise-valid result帶exact common-regions-v1且stored valid可為False
- **THEN** SHALL 辨識v1歷史快照、保留valid／reason／score，不宣稱新全pair規則已驗證或Load重算

#### Scenario: 同一 Project 有新舊成果

- **WHEN** Project含v1、v2、無marker三種Support results及Waler
- **THEN** SHALL 逐result分類，互不升級，不對Waler或無Support結果補marker

#### Scenario: 新投影marker不沿用舊共同語意

- **WHEN** 完整新全pair結果提交
- **THEN** SHALL 為projected-spacing-v1，不能寫common-regions-v1或只按應用版本選來源

### Requirement: 語意升級必須伴隨完整評估提交

只有完整自動求解或有實際layout修改的人工全組staged重算，使用當前完整geometry與全部actual facts完成新全pair評估，並重建一致diagnostics／minimum／score／validity後，才 SHALL 寫projected-spacing-v1及evidence v2並與新result原子提交。Marker不等於工程合法；完整可採用engineering-invalid結果亦可帶新marker。Load／Save／SaveAs／readonly trial／single-neighbor／Editor開啟取消no-op／局部或部分評估／失敗中斷stale SHALL 不改原來源／values／metadata／時間／dirty，不做layout migration。

#### Scenario: 自動完整評估提交新 marker

- **WHEN** 完整新評估通過既有adoption guard並提交
- **THEN** SHALL 同次採用新marker、v2 evidence及全部comparison-derived值；未更新Zoning保留來源

#### Scenario: 人工實際修改後全組重算

- **WHEN** legacy或v1成果有實際layout修改且人工全組評估完成後確認
- **THEN** SHALL 同次提交projected-spacing-v1與完整新值；cancel／stale／staging失敗保留原snapshot

#### Scenario: 同值確認不得作為語意升級

- **WHEN** 開啟舊Editor無真正layout修改而確認／取消／關閉
- **THEN** SHALL 按no-op原樣保留物件／來源／metadata／時間／dirty，不提交新marker

#### Scenario: 重算失敗不得補標記

- **WHEN** 保留geometry gate／local target／shared invariant失敗，或numeric unresolved／cancel／stale／只完成部分比較
- **THEN** SHALL 保留committed結果，不寫projected-spacing-v1或生成完整證據

#### Scenario: 無適用 pair 與未評估分開

- **WHEN** 完整新評估確定沒有actual comparisons
- **THEN** SHALL 同次提交新marker、minimum=None及完整零pair v2 evidence；未評估舊結果不歸此類

### Requirement: 語意 marker 必須跨保存與呈現保持來源

Marker與raw diagnostics SHALL 在clone／serialization／hydration／Save／SaveAs／reopen保留absence及原JSON值，mutable副本隔離alias；typed搜尋diagnostics normalization不得取代raw truth。只完整新評估可原子重建reserved marker、assessment、adjacency_units、adjacency_pairs，不能被舊snapshot覆蓋；其餘合法nested extensions保留。Raw容器依既有dict結構契約，不新增nested診斷schema／load拒絕；新producer數值JSON-safe無Decimal／NaN／Infinity。既有support_common_assessment下evidence_version=1只適用common-regions-v1；新projected-spacing-v1用evidence_version=2，含complete、全unit／member／actual Jack identities與投影facts、全部consecutive boundaries／terminal、完整全積pairs及certified outcome、pair count／minimum／所有並列minimum IDs。v2不依共同region分類；不得製造共同region=1。這是保存evidence，不是另一幾何truth。

#### Scenario: Save As 舊成果後仍是舊來源

- **WHEN** 未重算的legacy或v1結果Save／SaveAs後重開
- **THEN** SHALL 原樣保留marker absence／raw value及stored verdict／score／minimum，不補新marker

#### Scenario: diagnostics 正規化不丟失來源

- **WHEN** v1或v2 result經typed view、clone、serialization／reopen
- **THEN** raw marker與對應evidence版本 SHALL 不丟失／重設／互換；無marker結果仍無

#### Scenario: 舊合法判定不是新共同合法判定

- **WHEN** legacy或v1 stored valid=True且有minimum
- **THEN** SHALL 附歷史來源，新全pair current assessment unavailable；不把原值填成新minimum／validity

#### Scenario: 未知巢狀 diagnostics 不遺失也不共享 mutable alias

- **WHEN** 合法raw diagnostics含unknown nested extensions／未知marker，經clone／hydrate／view／round-trip
- **THEN** SHALL 保留JSON值及absence；修改staged nested副本不改source，typed view不丟key後回存

#### Scenario: 新評估不得被舊 snapshot 覆蓋

- **WHEN** automatic finalization或manual full recalculation成功
- **THEN** SHALL 同次替換reserved comparison keys與新marker／v2；不合併回舊同區skip／minimum，no-op／cancel／部分評估不執行

#### Scenario: 新證據完整列出跨區pair

- **WHEN** 新評估兩側各有actual Jack但local regions不同
- **THEN** v2 evidence SHALL 有該pair及認證結果，不以region skip替代，也不加虛構共同region

#### Scenario: 歷史v1 raw證據透明保存

- **WHEN** v1 evidence含共同region與no_common_actual_region
- **THEN** SHALL 原樣保留其舊意義；不得按新全部pairs重寫版本／minimum

### Requirement: 成果比較狀態必須使用 typed 唯讀投影

Application SHALL 提供逐result的typed semantics、saved-assessment、evidence issues及另附current assessment，與engineering valid／reason分開。無／未知marker saved=unassessed；兩種exact marker依各自版本核saved identity／coverage／terminal／pair count／minimum／全部並列來源。v1依保存共同regions篩pair；v2依全部相鄰actual facts全積，不能少跨區pair。完整finite minimum與pairs一致才saved applicable-comparisons，完整零pair及None才saved no-applicable-pairs。缺／錯版本／矛盾 SHALL saved-assessment-inconsistent且semantics保持原已識別類型；保留raw及stored工程值，不新增Load／Save拒絕、不修補／重算／降legacy。Audit只查保存自洽，不投影目前geometry或重跑Solver。新current只由明確本次計算產生，區分applicable-comparisons、no-applicable-pairs、geometry-unevaluable、numeric-unresolved；失敗兩類沒有完成verdict／minimum。v1與legacy若未明確trial則新current unavailable；無Support result無此view，不套Waler。

#### Scenario: 同為 null minimum 的新舊成果狀態不同

- **WHEN** 無marker歷史及帶完整一致零pair evidence的v1／v2結果同為minimum=None
- **THEN** 前者 SHALL unassessed，後者依對應版本為saved no-applicable-pairs，不宣稱Load／view重算

#### Scenario: 有 common marker 但沒有完整保存證據

- **WHEN** exact marker缺assessment／配錯或未知evidence版本／缺boundary或actual Jack coverage
- **THEN** SHALL saved-assessment-inconsistent並保留semantics／raw／stored工程值；不以finite／None直接判成功

#### Scenario: 保存 minimum 與 comparison evidence 矛盾

- **WHEN** minimum=None但有pairs、finite卻無pairs、minimum值或並列來源與records矛盾
- **THEN** SHALL typed evidence issue，不當no-applicable-pairs；round-trip／export保留snapshot及來源

#### Scenario: 試算失敗不改保存來源

- **WHEN** v1／v2／legacy readonly trial遇geometry-unevaluable或numeric-unresolved
- **THEN** current SHALL 指該次失敗，saved semantics／verdict／minimum不變，不換成no-pairs或改engineering bool

#### Scenario: v1與v2使用各自pair完整性

- **WHEN** v1證據正確排除不同saved共同region的pair；相同缺pair形狀用於v2
- **THEN** v1 SHALL 按原版本保持自洽，v2 SHALL 因缺全積pair而inconsistent；不得互套audit

#### Scenario: 錯版本不靠猜測修復

- **WHEN** common-regions-v1帶evidence_version2，或projected-spacing-v1帶version1
- **THEN** SHALL 保留marker且saved inconsistent，不猜測轉換或新增schema拒絕

#### Scenario: v2 no-pairs不能用區號不同解釋

- **WHEN** v2相鄰兩unit各有至少1actual Jack卻聲稱完整零pairs
- **THEN** SHALL inconsistent；新完整零pairs只能由沒有neighbor／某側零actual Jack形成

### Requirement: 舊成果顯示與匯出必須附來源限定

系統 SHALL 沿U1允許legacy／v1／v2 committed Support results顯示與匯出，不要求先重算或新增確認。Application逐result／member提供typed來源，UI／Excel／DXF不解析raw marker也不重算。Legacy label保持「舊語意／來源未確認；共同規則未重算」，v1一致／不一致保持「共同區域比較（已保存判定）」／「共同區域語意；保存評估證據不足或矛盾」；新v2一致／不一致為「投影間距比較（不分區域；已保存判定）」／「投影間距語意；保存評估證據不足或矛盾」。歷史值 SHALL 附來源，不宣稱新全pair規則已驗證或本次Load／export重算；UI對v1／legacy另明示新投影間距規則未重算。來源與工程validity／reason／warning分離，不因來源新增invalid。Excel沿原12欄後獨立「比較語意」欄，保留合法性正規化／materials筆數數量彙總；DXF沿既有SD_RESULT_SUPPORT獨立source annotation、每visible physical member含shared，保留style／anchor／identity／內容／數量重讀audit、兩輸出模式及原子replace；不建立invalid warning、Project／background層或改dimension／Jack／warning計數。輸出失敗保留目的檔／Project狀態，無Support result不套標示。

#### Scenario: 舊合法成果附限定匯出

- **WHEN** stored valid=True的legacy或v1結果匯出Excel／DXF
- **THEN** SHALL 輸出原布局／工程值及各自來源，不要求先重算／確認、不聲稱新全pair驗證

#### Scenario: 舊不合法成果保留工程警示與來源

- **WHEN** stored valid=False的歷史結果匯出
- **THEN** SHALL 保留原invalid reason／工程警示，另附來源而不把歷史來源當新增不合法原因

#### Scenario: 新舊成果混合輸出逐成果標示

- **WHEN** 同一輸出混有legacy、common-regions-v1及projected-spacing-v1
- **THEN** 每筆Excel明細與每visible DXF member SHALL 對應自己的來源，shared逐lane，不用整份新語意標題蓋過歷史

#### Scenario: 匯出不升級來源或改變正式狀態

- **WHEN** 結果檢視／匯出成功或失敗
- **THEN** raw marker／stored verdict／score／minimum／comparisons／metadata／時間／dirty SHALL 不變，不觸發Solver或回寫schema欄位

#### Scenario: 合法歷史成果來源標示不是 invalid warning

- **WHEN** 工程合法歷史Support匯出DXF
- **THEN** SHALL 產source annotation而不因來源建SD_WARNING_INVALID_RESULT／SD_WARNING_CJK，不增加dimension／Jack／warning counts

#### Scenario: 來源標示重讀失敗保留目的檔

- **WHEN** Excel來源欄或DXF來源的identity／文字／數量／style／anchor重讀驗證失敗
- **THEN** SHALL 不原子替換目的檔，保留原檔及Project state，不新增歷史確認流程

## REMOVED Requirements

### Requirement: 投影數值判定必須保留工程門檻

**Reason**: 舊條款同時要求positive overlap；新規則只保留spacing認證。

**Migration**: 改用「投影間距數值判定必須保留工程門檻」，舊overlap結果不自動重判。

### Requirement: 正交柱列必須建立獨立的共同區域身份

**Reason**: 新比較不需要共同柱列身份或1mm等價柱列。

**Migration**: 局部柱位原樣保留；新live流程不建立canonical planes／不套column chain gate。

### Requirement: Shared column source 與各 lane Jack facts 必須保留來源語意

**Reason**: 不再需要合併柱位的現場共同plane來源映射。

**Migration**: 由「雙路對外投影必須保留每個實體 Jack」取代；既有local merged piles／provenance不改。

### Requirement: 局部目標區域必須唯一對應共同區域

**Reason**: 使用者取消local target唯一對應共同區域的要求。

**Migration**: 每支只須符合自己的local targets；missing column／多共同區／空mapping不再是新拒絕條件。

### Requirement: 自動求解前必須驗證嚴格共同目標

**Reason**: 使用者取消同組strict common target multiset。

**Migration**: 普通支撐可不同JackCount／local targets；shared內部既有相同canonical local targets要求保持。

### Requirement: 共同重疊不得裁切 Jack 配置區域

**Reason**: 不再有共同重疊範圍，因此無裁切／mapping使用邊界。

**Migration**: 各支依原local domain生成；比較直接使用actual Jack投影，不新增交集range gate。

### Requirement: 局部資料與共同比較資料必須分離

**Reason**: 舊條款要求另外維護共同區域身份。

**Migration**: 改用「局部工程資料必須與投影比較資料分離」，保留local truth但刪去新live共同region。

### Requirement: 必要接點與共同區域必須維持獨立契約

**Reason**: 共同區域功能退役，需要明確保留已完成的RequiredJoints契約。

**Migration**: 由「必要接點必須保持局部工程語意」取代，不回退前置必要接點規則。

