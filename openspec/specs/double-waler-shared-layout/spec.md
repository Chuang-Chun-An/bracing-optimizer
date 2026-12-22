# double-waler-shared-layout Specification

## 閱讀導航

- **P0 現在必讀**：「正式分組」「後期驗證」「連接資格」「共同排列」。
- **P1 實作前閱讀**：求解與成果旁路、雙頁籤、解除及重建 Requirements；格式另讀[Project 格式主規格](../project-schema-compatibility/spec.md)。
- **P2 需要時再讀**：材料計數／輸出、舊專案及來源生命週期；未改動的 Jack／Support 搜尋可先跳過。

## Purpose

定義兩支實體圍令如何以正式分組欄位共用相同材料排列，在允許逐支編輯的同時由主畫面與計算入口共同檢查工程資格，並確保 DXF 設定、候選採用、人工編輯、成果歷史及材料輸出不把一組拆成兩套不一致配置。

分類：共用排列、同規格、長差及雙側連接限制是本案明確新增的 Engineering Hard Constraints；UI／保存／原子性是資料契約；單支 Solver scoring／搜尋 tuning 不變。

## Requirements

### Requirement: 正式分組須保留兩支實體與個別編輯

每筆 Waler Project row SHALL 有字串 `SharedLayoutGroup`，空字串表示獨立，相同非空組號表示共用配置組；正式有效組 SHALL 恰有兩支，各支最多一組。與 Strut 同名組號 SHALL 屬不同角色命名空間，不互相合併。來源第一／第二層用途 MUST NOT 填入或推導此欄位。

Main SHALL 顯示及允許逐筆編輯分組欄位及各自既有規格；單筆套用 SHALL 不因暫時跨支不一致而強制同步另一支、拆組或禁止合法格式的輸入。全組清除前只改一支可暫成 singleton，仍可保存但須在全案驗證報錯。改組／解除／成員刪除／ID 改名 SHALL 沿原交易處理 input、成果待驗證、來源 binding 及 stale／cache，不清除無關歷史。

#### Scenario: 同號不同角色
- **WHEN** Strut 與 Waler 都使用組號 G1
- **THEN** 系統 SHALL 建立互不影響的支撐組與圍令組

#### Scenario: 單筆暫時不一致可套用
- **WHEN** 使用者只修改雙圍令其中一支的規格或分組欄位，該筆格式有效
- **THEN** 單筆 SHALL 可套用並保留另一支原值，組合問題留待全案驗證，不自動修正

### Requirement: 後期驗證須檢查有效規格長度及幾何資格

辨識／配對 MUST NOT 以規格已填或相同為先決。Main「驗證資料」及所有公開計算／候選採用入口 SHALL 使用同一組合驗證，檢查有效組恰兩支、各自可靠有效幾何／方向與對應端、相同有效中心高程、相同最終有效材料規格，以及原始幾何長度差 `abs(L1-L2) <=5.0 mm`，含恰好 5；不得使用取整後長度使超限合格。既有一般格式、材料引用、空白材料 fallback 及 RC 排除仍適用；兩支同為空白時一致性本身不新增「必須先填規格」規則。

型式若存在 SHALL 先按各自原規則解析有效規格；不同型式名稱但最終相同規格不得只因名稱不同報錯。本案不新增圍令型式系統。錯誤 SHALL 定位組號、兩支及原因，保留配對、個別設定及既有成果；無合法有效 group context 時 MUST NOT 執行部分成員求解或使用舊 cache。分組 geometry 不得藉人工填組號跨不相容高程或偽造 source facts。

方向與對應端 SHALL 由目前正式 Waler rows 驗證：兩支沿合格主軸同向，各支 own Start 為對應起端、own End 為對應尾端，member-local station 從 own Start 增加。DXF 來源反向 SHALL 已在辨識建立工程線時正規化；無 DXF 的 Main 人工組使用各自目前正式軸。兩支都反向表示仍可通過方向單項；整組可一起反向不構成幾何歧義，不要求來源能唯一證明哪側在工程上必須是尾側。真正缺乏可靠軸線／端點對應的資料仍不得猜測。

只有一支 Main 正式軸被改反而形成混向時，全案驗證 SHALL 定位組員並提示修正，共同求解及新共同候選採用 SHALL 拒絕；格式合法仍可保存。系統 MUST NOT 為了繼續計算而靜默反轉目前正式 row、stations 或舊結果。此規則不新增角度／起點錯開／世界 joint-plane 數值門檻。

#### Scenario: 規格不同在主畫面報錯
- **WHEN** 雙圍令兩支設定不同最終材料規格
- **THEN** DXF pair 不被自動取消，Main 驗證 SHALL 報錯且計算前 gate SHALL 阻擋

#### Scenario: 長度差含等號
- **WHEN** 原始長度差為 5.0 mm 或 5.001 mm
- **THEN** 前者 SHALL 通過長差，後者 SHALL 報錯，不以 round 後相等放行

#### Scenario: 改正後可恢復
- **WHEN** 使用者修正規格／高程／組員等不一致
- **THEN** 系統 SHALL 按目前輸入重新驗證，不要求重新匯入或重建配對

#### Scenario: 正式混向提示修正而非自動翻轉
- **WHEN** 目前兩支正式 Waler rows 的 start→end 一支沿組主軸正向、另一支反向
- **THEN** Main 驗證 SHALL 顯示兩支方向不一致並要求修正，共同求解／新候選採用拒絕，不以來源正規化改回其中一支；資料仍依原格式政策可保存

#### Scenario: 整組同向反轉不另成歧義
- **WHEN** 兩支正式軸均沿相同的反向排列，且其餘幾何及組合資格成立
- **THEN** 方向單項 SHALL 通過，各支以目前正式 Start 為起端，不強制改回 WCS 正向；既有成果仍依實質輸入修改政策待驗證

### Requirement: 連接資格只允許零或一支有關係

有關係 SHALL 包含目前有效的支撐、斜撐端點引用及角撐關聯，不以 forbidden_points 是否非空代替判斷。系統 SHALL 從目前正式 Project references 及可追溯角撐 contribution 建立各支關係事實；沒有 DXF 的手動 Project 仍須可驗證，未知／失配的已知關聯不得被當作無連接。

兩支均有任一上述關係時，Main 驗證及計算前 SHALL 報錯並禁止該非法共用組求解，保留所有原連接／配對，不合併兩支避讓、不刪除或改派關係。恰一支有關係時，該支提供共用排列的連接避讓條件；另一支的真實 references SHALL 保持空。兩支均無關係時 SHALL 允許共用配置，由來源／正式幾何建立基準，不要求虛構支撐。

#### Scenario: 三種允許組合
- **WHEN** 兩支關係存在性為（有，無）、（無，有）或（無，無）
- **THEN** 連接資格 SHALL 通過；其他組合驗證仍各自適用

#### Scenario: 兩邊不同種類仍阻擋
- **WHEN** A 有支撐，B 有斜撐或角撐
- **THEN** 系統 SHALL 報雙側關係錯誤並禁止求解，不因種類不同而忽略

#### Scenario: 角撐與空禁接點
- **WHEN** B 有可追溯角撐關聯但目前未產生某個 forbidden point，且 A 有正式連接
- **THEN** B SHALL 仍算有關係，不以空禁接點陣列通過資格

### Requirement: 共同排列須同時符合兩支原評估規則

兩支 SHALL 共用同一個方向正規化後的 ordered Steel lengths、joints stations 及尾端 adjustment block；每支以自身對應起點累加，不改 Project 座標、不按長度比例縮放。各支使用自身原幾何與既有 L_nom／rounding、evaluator、材料與尾端 resolver，Gap 可不同；每支均 SHALL 滿足 `steel + canonical tail adjustment + gap = own required length` 及 `0<=gap<=150 mm`。

「自身對應起點」SHALL 是方向對齊後各支位於共同排列同一側的 own Start，各自為 member-local station 0；不是共用世界點或 group-level station 0。對應起點沿縱向錯開仍使用各自原位置，只須通過本案既有來源／方向／長差資格，不新增起點錯開上限。共同 joint station sequence 是相同 Steel 順序從各自起端累加的 local 數值，不要求 WCS 接頭切面重合；tail adjustment SHALL 在兩支各自對應尾側，其後為各自 Gap／End，MUST NOT 因來源 LINE 反向而使一支 tail 落在相反側。

各支 forbidden points／connections SHALL 依自身正式 geometry 投影及驗證，不要求兩支輸入 station 數字相同，不複製、跨支 union 或反寫對方 facts；paired_face／paired_axis 不產生假連接或假禁接點。Application pair orchestrator SHALL 在已通過方向／對應端驗證的 immutable context 中，以相同 ordered candidate 分別呼叫兩支原 evaluator；任一支不合法即不能形成合法共同候選。單支 evaluator MUST NOT 承擔 pair 方向正規化。不新增 PairLongitudinalFrame、共同 origin、第二套 station ownership 或等價 persisted frame，除本 change 原已規劃分組欄位外不擴大 row shape。

共同 Steel sequence 在兩支各自 canonical resolver 下若要求不同 tail adjustment，該共同候選 MUST NOT 當成相同完整配置，亦不得為配對強迫較短一支使用原規則不允許的 adjustment。300 mm 接頭避讓及所有既有材料合法性不變。RC 組仍不進材料求解；非法單 RC／另一鋼材先按同規格 gate 阻擋。

#### Scenario: 相同材料但 Gap 不同
- **WHEN** 兩支 nominal lengths 相差 5 mm，使用相同 Steel sequence 與 adjustment 後，各自 Gap 均合法
- **THEN** 共同排列 SHALL 合格，材料計兩份，Gap 依各支保存

#### Scenario: 尾端 resolver 不相容
- **WHEN** 同一 Steel sequence 對兩支分別只能 canonical 地得到不同 adjustment
- **THEN** 該候選 SHALL 被共同資格拒絕，不偷改 resolver 或複製錯誤 Gap

#### Scenario: 來源方向相反仍套用同一 ordered layout
- **WHEN** 兩支來源 LINE 方向相反，但辨識已將兩支工程線統一方向，當前共同候選 Steel sequence 為 `[6000,5000,4000]`
- **THEN** 兩支 SHALL 各自從對應起端按該順序累加，相同 local joints 及 canonical tail 位於對應位置；不得把其中一支反排或把 tail 移到起側

#### Scenario: 對應起點世界位置可錯開
- **WHEN** 兩支通過既有來源／方向／長差資格，但各自對應起點在縱向世界位置略有錯開
- **THEN** 系統 SHALL 保留兩支原 geometry，從各自 local station 0 套用相同排列，分別驗證 own forbidden points 及 Gap，不要求世界 joint planes 重合或另設錯開門檻

#### Scenario: 各支禁接點獨立評估
- **WHEN** A 有連接且 own forbidden point 為 5700.4 mm，B 無關係且 own forbidden points 為空，共同草案含 6000 mm 接頭
- **THEN** A SHALL 因接頭距離不足既有 300 mm 而不合法，B 仍依自身空禁接點評估；該草案不形成合法共同候選，B 的輸入不得被填入 A 的 station

### Requirement: 求解候選須以整組為計算與選擇單位

從任一組員啟動 Single Waler SHALL 載入兩支目前 context，只呈現最多五個兩支皆合法且共享排列的候選，不先把單支 Top5 截斷後宣稱沒有共同解。有關係的成員提供候選生成條件；兩支均無關係時使用可重現的幾何基準。候選須在保留的有限搜尋範圍中經兩支評估，找不到只能回報「本輪未找到共同合法方案」，不得宣稱已證明無解。

Global Waler SHALL 將每個有效雙圍令作不可拆的選擇單位，從一組候選同時選出兩支結果，材料 signature／counts／regret 與報表按實體兩支計入；不得逐支獨立 material-signature merge 後拼成不同排列。既有 objective 順序、單支 scoring、search stages／seed／budget／retention profiles 不因分組改值。一般未分組 Waler 路徑保持。

#### Scenario: 從無連接的組員啟動
- **WHEN** 使用者由無連接者開啟計算，而另一支有關係
- **THEN** 系統 SHALL 計算同一組並明示兩支 ID，兩個入口不得產生不同組合 context

#### Scenario: 全域不能拆組
- **WHEN** 逐支最佳案不同，但有其他共同合法候選
- **THEN** Global SHALL 只比較共同排列，材料數量算兩支，不各自挑最優

#### Scenario: 未找到共同候選
- **WHEN** 有限搜尋集合中沒有兩支皆合法的同排列候選
- **THEN** 系統 SHALL 回報共同候選未找到，不改正式成果、cache 或 tuning

### Requirement: 成果採用選用及人工編輯須維持整組原子性

Single 套用、Global 採用、歷史方案選用及 Waler Editor 確認 SHALL 以當前組中兩支為完整 staging／stale／commit scope。相同共同候選須一次建立兩筆實體方案及同一次批次／採用事件；不可只更新或勾選半組。舊歷史保留，人工編輯不另增加批次，取消／無差異 no-op／任一端 staging 或 stale 失敗不提交任何一支；可處理的 invalid 人工 draft 仍依原保存政策保留並標 invalid，不宣稱已通過求解資格。

共用關係、兩支幾何／規格／連接或 selected／edited plan 改變都 SHALL 使舊 group context 失效，禁接點小數不得遺失。輸入改變仍保留全部成果及勾選並標待驗證；自動產生或切換新共同成果前才要求當前共同資格。舊成果兩支已不同時 SHALL 顯示組合不一致，不能自選他案或改寫歷史以修復。

當前 context fingerprint／採用 freshness SHALL 包含組員、目前正式方向與起終端對應、各支 geometry／length／有效規格／關係／own forbidden points，候選另檢查其 ordered layout；不新增 persisted pair-frame version。Main 正式 start/end 變更 SHALL 沿既有 input-change lifecycle 保留歷史及選用、標 pending 並使舊候選／cache／Editor baseline stale；重新讀目前 rows，不鏡射舊結果。來源表示反向的 fresh recognition 正規化不等同於 Main 正式方向修改。

#### Scenario: 套用一案新增兩份實體結果
- **WHEN** 使用者明確套用一個合法共同候選
- **THEN** 系統 SHALL 一次保存並選用兩支對應方案，批次只新增一次，既有舊案保留

#### Scenario: 伙伴輸入變更
- **WHEN** 計算／編輯後另一支的必要 context 已變
- **THEN** 舊候選／草稿 SHALL 拒絕整組提交，不覆寫任一較新結果

#### Scenario: 歷史切換不允許半組
- **WHEN** 使用者選用某支的配對歷史方案
- **THEN** 系統 SHALL 原子選用同一次共同候選對應的另一支；對應缺失則明示原因而不猜配

#### Scenario: Main 正式反向保留歷史並使舊 context 失效
- **WHEN** 使用者透過 Main 正式工程編輯交換其中一支 Waler 的 start/end
- **THEN** 系統 SHALL 保留兩支歷史及選用並標待驗證，使舊共同候選／cache／Editor context stale；混向依組合方向 gate 提示修正，MUST NOT 鏡射舊 stations／pieces／joints／tail 後宣稱仍有效

### Requirement: DXF 設定須以支撐與圍令雙頁籤管理

原「雙路支撐」按鈕及設定視窗 SHALL 使用「雙路支撐／雙圍令」入口，提供「支撐」「圍令」兩頁籤。支撐頁 SHALL 保留目前四欄清單、人工新增／移除、排除、自動唯一性、占用、失效恢復及草稿契約；不得把圍令條件套到支撐。

圍令頁 SHALL 顯示第一圍令、第二圍令、來源及狀態，提供「人工新增」「移除人工配對／排除自動配對」「詳細資訊」，遵循 `dxf-double-waler-settings` 的新增、來源占用與人工重建契約。人工新增可選兩支原本未自動配對的既有圍令，不建立新構件。幾何／人工設定存在與可求解狀態 SHALL 分開呈現，規格不一致不在該階段強制修正；關係失效仍可查明原因。兩頁籤 SHALL 共用一個 staged settings transaction，切頁不提交，套用前重驗 revision／fingerprint／來源與完整草稿，兩頁一起成功才一次提交。取消／X／Escape 丟棄本視窗草稿、不回滾期間其他正式變更。

圍令人工新增 SHALL 統一採安全意圖可保存的契約：A 來源、B 占用／組合安全不成立時拒絕；僅 C 長差、高程、平行／方向、材料等共同資格問題時 SHALL 允許新增與套用，明示已設定但共同配置待驗證。不得把既有共同計算 Hard Constraints 自動升成首次新增 UI gate；既有支撐較嚴的新增／單端占用契約不變。保留失效意圖不授予工程線或連接，正式匯入及計算入口維持原 gate。

#### Scenario: 切頁保留未套用變更

- **WHEN** 支撐頁已改草稿，再切到圍令頁新增、移除或排除配對
- **THEN** 兩頁變更 SHALL 均留在草稿，live Review 不變；套用時一次提交

#### Scenario: 任一頁失敗

- **WHEN** 套用時任一頁來源 stale 或重建失敗
- **THEN** 兩頁 SHALL 均不提交，原 Review、確認、Project 與 dirty 保留

#### Scenario: 自動與人工有不同移除標籤

- **WHEN** 選取圍令頁自動列或人工列
- **THEN** 操作 SHALL 分別顯示「排除自動配對」或「移除人工配對」，可展開詳細資訊，排除後可透過人工新增同組重建

#### Scenario: 只含共同資格問題仍可保存意圖

- **WHEN** 兩支來源、安全工程線及占用成立，只有長差／高程／方向等 C 問題
- **THEN** SHALL 允許兩頁草稿一次套用並標待驗證，不修改原值或繞過正式匯入／共同計算 gate

### Requirement: 解除只移除共用關係並重驗衍生權限

解除 SHALL 清除兩支對應分組及共同配置強制關係，保留兩個已證明的構件、來源幾何、各自材料及歷史，不立即自動恢復同一來源配對。已有獨立權限的工程線及連接 SHALL 保留；借用配對才成立的 face／配置軸 SHALL 從目前來源與獨立關係重驗，必要時回報待處理，不能保證無連接者解除後仍可獨立正式化。

若 Main 只編輯一支組號，SHALL 依逐筆編輯契約留待全案檢查，不默改另一支。DXF 頁籤的移除人工設定／排除自動設定 SHALL 以兩支為同一次操作，依 `dxf-double-waler-settings` 保存普通自動排除意圖，並允許人工新增同組重建；原同源兩子構件只能按目前可驗證證據恢復既有配對衍生權限，不把跨來源人工設定當成自動幾何證據。解除或失效不得刪除原成果，組合標待驗證，新的獨立計算再依個別資格。

原同源借權 SHALL 精確綁定原 assembly、兩 child subjects、原 face／axis／evidence type、目前 configured pair、source fingerprint、exclusion／manual 狀態及目前 result／revision／operation context。解除或改配 SHALL 撤銷舊 pair grant；不能只因相同 root、曾配過、metadata 或舊 authority 保留權限。unresolved_reference、changed-content requires_review 及 quarantine SHALL 無占用或新借權；完整綁定失效意圖仍占用兩支並依完整 proof 重新評估獨立／衍生工程線。

#### Scenario: 自動關係被解除

- **WHEN** 使用者在圍令頁排除並套用自動配對
- **THEN** 兩支 SHALL 保留，兩支分組清空，相同來源重建不立即配回，借用權限重新驗證

#### Scenario: 解除不等於刪除實體

- **WHEN** 兩支已有配置歷史後解除
- **THEN** 系統 SHALL 保留兩份歷史及來源，不合併成一支或刪除沒有連接者

#### Scenario: 明確人工重建可重新取得原組權限

- **WHEN** 原自動同源組已排除，使用者人工新增同一組且目前 A／B 安全條件與來源權限證明通過
- **AND** 原 assembly、兩 child、目前 configured pair 與完整 operation proof 相符
- **THEN** SHALL 建立人工設定並重驗原組允許的衍生權限，不自動復活自動設定或複製真實連接

#### Scenario: 移除後改配第三支不沿用舊授權

- **WHEN** W1/W2 人工恢復後移除，再新增 W1/W3
- **THEN** SHALL 撤銷 W2 相關配對衍生權限；兩支各有獨立合法工程線才可建立新意圖，不能把 W2 的 face／axis／連接轉給 W3

### Requirement: 材料計數預覽與輸出須保留兩支實體

材料統計、全域比例 counts、庫存／採購既有呈現、Excel／DXF／圖像輸出及預覽 SHALL 使用兩份實體結果與各自位置，不因共用排列只算一份，也不得先算兩份再額外乘二。各支 Gap／來源位置保持，組合非法或待驗證仍按既有可匯出成果狀態政策呈現。組別與配對來源可追查，但原始 DXF 細部及子構件 key MUST NOT 滲入 Solver 核心。

#### Scenario: 相同三段材料
- **WHEN** 兩支共同排列各有三段 Steel
- **THEN** 材料表 SHALL 計六段、預覽／DXF 各在兩支位置畫三段，不能計三段或十二段
