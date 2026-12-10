# dxf-waler-splitting Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「Parent 必須先通過目標局部合法性檢查」「切點必須通過長度與禁止點檢查」「切割前保護事實與切割後工程事實必須分離」。
- **P1 實作前閱讀**：操作讀「單一距離輸入切割正式圍令」；工程整合讀「Station 必須綁定量測所屬的圍令」「設定繼承與連接重建必須一致」；再切／取消讀「再次切割與取消必須遵守後做先取消」與「切割與取消必須原子提交」。
- **P2 需要時再讀**：保存／交接讀最後兩項 Requirements；另參照[雙路支撐](../dxf-double-support-recognition/spec.md)、[來源排除](../dxf-source-exclusion-workflow/spec.md)、[來源恢復](../paused-dxf-review-source-relink/spec.md)。可先跳過 Solver 搜尋／評分及雙圍令共享配置。

## Purpose

讓使用者在 DXF Review 對已具有正式接觸線的圍令，只輸入距目前起點的距離，即可分成兩支獨立圍令，並在保留來源追溯、禁止點避讓及雙路支撐資格的前提下，再次切割、逐次取消與保存續作。

## Requirements

### Requirement: 單一距離輸入切割正式圍令

系統 SHALL 在 DXF Review「修改工具」提供「切割圍令」，目標為目前唯一選取、未排除、來源可持久化且具有正式有限接觸線的 Waler，包含自動正式與人工正式化者；正式線存在本身不足以授予切割資格，仍須先通過下列 Gate 0。尚未正式化者 MUST 提示先正式化。Completed Project／Main MUST NOT 因本功能新增切割入口。

小視窗 SHALL 固定綁定開窗目標，只有一個可輸入欄位「距起點距離（mm）」與「切割／取消」；可唯讀顯示目標 ID、目前起點與長度以辨識方向。起點 SHALL 為該支目前正式線的起點，不依左右／上下重新排序。按「切割」SHALL 直接請求原子提交，不增加圖上選點、CAD 切點、拖曳、額外預覽或第二次採用確認。取消／關閉視窗 MUST 不改 state。

#### Scenario: 輸入距離直接分成兩段

- **WHEN** 使用者對 20000 mm 的正式圍令輸入 8000，所有檢查通過並按「切割」
- **THEN** SHALL 得到同向的 8000 mm、12000 mm 兩支，前段終點與後段起點為同一切點，原整支不再是正式計算構件
- **AND** 兩支 SHALL 出現在正常清單與既有 Preview，不新增採用步驟

#### Scenario: 尚未正式化或沒有唯一目標

- **WHEN** 選取待修來源、provisional Waler、其他角色、已排除來源或無法唯一識別的圍令
- **THEN** MUST 停用或拒絕切割並顯示適用原因，不用 provisional 線代替正式線

#### Scenario: 開窗後改變選取或正式資料

- **WHEN** 開窗後使用者改選另一支，或 Review revision、來源 fingerprint、目標正式線已改變
- **THEN** 切割目標 MUST 不隨選取偷換，過期提交 MUST 拒絕並要求重新開啟

### Requirement: Parent 必須先通過目標局部合法性檢查

每次新切割 SHALL 依固定順序執行 Gate 0（Parent Eligibility）、Gate 1（Pre-Split Safety）、Gate 2（Post-Split Staged Consistency）。Gate 0 SHALL 在切點長度／300 mm 比較或建立任何 children／重建後關係前，僅以命令開始時 committed Review 評估 Parent 的 target-local validity。Parent 是本次現存目標，可能本身已是子段，不能以原 root 的合法性代替。

Gate 0 SHALL 要求目標 subject 唯一、未排除、root lineage／source identity 可安全持久化，正式有限 contact line 可靠且 authority 已成立，沒有 provisional、contact unresolved 或 Waler identity ambiguity；用途／層別及目標和必要關係的適用高程符合現行契約。與目標有必要相依的 Strut／Brace／CornerBrace terminal identity、有限交點及正式 contact relationships SHALL 已完整合法；禁止點集合可完整建立，相關有效雙路可明確識別為保護 baseline，沒有使依賴不完整的 target-local integrity problem。

必要相依範圍 SHALL 由 committed structured relationships、terminal evidence／competitors、constraint sources 及 exact target subject references 判定，包含明確涉及目標的 unresolved evidence；不能只收集仍有合法 edge 的構件而漏掉已記錄的局部 ambiguity，也不能以附近／同 handles／同 root 的其他子段猜依賴。不能證明必要資料完整時 MUST 拒絕並定位原因。警告、未人工確認、合法空白材料備援或未執行材料搜尋本身不構成新 gate，不能增加材料可行性或 Solver 政策限制；必要高程缺值不因「可繼承未設定」而獲豁免。

系統 MUST NOT 使用全 Review `can_import == true` 作切割前提。其他 root、無相依的 CornerBrace／Waler 問題、其他來源未確認材料或其他全案 blocker 不得單獨阻止合法目標切割。與目標無相依或本來失效的人工雙路紀錄不構成全案 gate；其問題及占用契約仍保留。

Parent 不合法時 MUST 直接拒絕，顯示「請先正式化此圍令」「相關支撐連接尚未完成」「相關斜撐關係有歧義」「禁止點資料無法完整建立」或等價可理解原因。Presentation SHALL 只顯示 Workflow／pure assessment，不能自行判合法。切割只分割原本合法的正式 Parent，不修復既有非法工程狀態、不重新選 contact face。

#### Scenario: 只有合法正式 Parent 才進入後續檢查

- **WHEN** Parent formal 且其 target-local facts、必要關係、禁止點及相關有效雙路 baseline 完整合法
- **THEN** SHALL 允許進入 Gate 1，通過後才進入 staged children 檢查，不能以 formal 旗標跳過任何一關

#### Scenario: Parent 原有問題不得靠切割修復

- **WHEN** Parent provisional，或雖有 formal 顯示線但 terminal identity／contact face 有歧義、必要 Strut／Brace／CornerBrace relation 不完整、適用高程／有限交點非法、禁止點無法建立或有其他 target-local blocker
- **THEN** MUST 在 Gate 0 拒絕、提示先修復，不建立 children 後再看原問題是否消失

#### Scenario: 無關來源有 blocker 但目標 Parent 合法

- **WHEN** 另一無關 root 存在 blocking problem，Parent 與其必要關係完整合法
- **THEN** SHALL 仍可進入後續切割檢查，MUST NOT 只因全 Review `can_import == false` 拒絕

#### Scenario: 新 child relation 不補 Parent 缺失事實

- **WHEN** 必要 Strut 在切割前未合法連到 Parent，而預期切割後可能與某 child 相交
- **THEN** MUST 在 Gate 0 依 committed relation 缺失拒絕，不能先建立該新 relation 以補足 Gate 0 或 Gate 1

### Requirement: 切點必須通過長度與禁止點檢查

Gate 0 通過後，Gate 1 SHALL 只使用 mutation 前已凍結的 Parent protection facts。距離輸入 SHALL 接受可解析的有限正數 mm，包含小數；空白、非數字、bool、NaN、無限值及非正數 MUST 拒絕。若 committed Parent 正式線長為 L、距離為 d，SHALL 要求 `0 < d < L` 且 `d >= minimum_component_length_mm`、`L - d >= minimum_component_length_mm`，沿用目前幾何設定（預設 100 mm），合法等號通過。MUST NOT 將材料最短料長 1000 mm 或 500 mm 搜尋格點當成新的切割門檻；切割成功不代表 Solver 有材料解。

切口 SHALL 適用 Engineering Hard Constraint：對命令開始時 **committed Review 已合法成立且歸屬目標 Parent** 的每個有效禁止點 parent station p，必須滿足 `abs(d - p) >= 300 mm`。d 與 p SHALL 綁定相同 Parent subject、正式線、起點及方向。距離沿目前圍令方向量測，`< 300 mm` 一律拒絕，`= 300 mm` 通過此項檢查。禁止點 SHALL 使用與正式圍令工程輸入相同的來源資格、連接投影／既有取整語意及角撐衍生偏移；不得只檢查直接 Strut 接點、漏掉正式 Brace 或適用角撐衍生點。已產生的有限 int／float 禁止點 SHALL 原精度比較，不再 round、截斷或增加避讓容差，亦不刪除有限線段外仍依既有契約有效的衍生點。

在 Parent replacement、child creation、terminal reassignment、relationship rebuild、舊 relation 移除或 candidate cleanup 前，SHALL 已取得 committed Parent formal line、Strut／formal Brace stations、CornerBrace 及其他有效衍生禁止點、各點來源 member／relationship identity 與 Parent station，並完成 Gate 1。任一保護點不足 300 mm 即直接拒絕，不進入 children 建立。

必要連接／禁止點事實缺失、歧義、非法或無法完整建立時 MUST 拒絕新切割並顯示原因，不將未建立成功的清單視為「沒有禁止點」。與目標無相依的其他構件問題不構成全案切割 gate。幾何數值精度只處理線上插值，不放寬 300 mm。

#### Scenario: 禁止點 300 mm 邊界

- **WHEN** d=6000，p 分別為 5700、5700.4、6000、6300
- **THEN** 5700 與 6300 SHALL 通過避讓，5700.4 與 6000 MUST 拒絕，不能把 5700.4 取整為 5700

#### Scenario: 檢查角撐衍生點

- **WHEN** 切口距直接支撐接點超過 300 mm，但距其有效角撐衍生禁止點不足 300 mm
- **THEN** MUST 拒絕，顯示可定位的來源構件及距離原因

#### Scenario: 最小長度等號與無材料解

- **WHEN** 一段恰為目前最小構件長度且其他條件通過
- **THEN** SHALL 允許幾何切割，後續材料計算仍使用原 Solver gate，不保證可配置
- **AND** 任一段短於該最小長度 MUST 拒絕

#### Scenario: 旋轉座標與斜向圍令

- **WHEN** 等價圍令在 WCS、已設定 local coordinate 或斜向表示下輸入相同沿線距離
- **THEN** SHALL 產生相同物理切點及避讓結果，不以畫面 X／Y 差代替沿線距離

#### Scenario: 切割不得先消除禁止點再通過

- **WHEN** committed Parent 上有效 Strut 禁止點 p=10000 mm，輸入 d=10100 mm，即使後續 child rebuild 可能使該 relation 暫時失去 target
- **THEN** MUST 因距離 100 mm 在建立 children 前拒絕，不能先讓 relation 消失再以空禁止點集合放行

### Requirement: 切割前保護事實與切割後工程事實必須分離

系統 SHALL 分開持有 immutable pre-split protection facts 與 post-split staged engineering facts，或功能等價的 typed data。前者 authority 僅來自 mutation 前 committed Review，包含 Parent subject／root lineage、正式線／起點／方向／長度、target-local validity evidence、具來源與 Parent reference 的禁止點、必要有效關係、有效雙路保護 baseline，以及 revision／fingerprint／Parent input／forbidden evidence／history signatures。它們只用於 Gate 0／Gate 1 及後續保護對照，不以 child facts 覆寫。

Gate 2 SHALL 在 Gate 0／Gate 1 通過後才建立兩個 child subjects／正式線，完整重建 child-local relations／stations／forbidden points、terminal／雙路／association／constraints、設定、高程、問題、ReviewItems 及目前確認投影。兩支 children 及其必要關係 SHALL 皆合法；每個切前必要有效關係須有唯一且語意等價的正確 child 對應，所有原有效雙路及其來源／共享效果須保留。新 child relation 只供 staged state 檢查，MUST NOT 回補 Parent 前置資格、替換 Gate 1 禁止點或將舊關係消失視為安全。

對 post-split current forbidden points，Gate 2 SHALL 另以實際新切口在各 child 上的端點 station／subject reference 重驗 300 mm 避讓，包含合法新 current relation 產生的新限制；它是追加的 staged consistency 檢查，不替代 Gate 1，也不把原圍令其他端點新增為切口。Pre／post 任一關不通過都 MUST 拒絕。

若 pre-split snapshot stale，系統 MUST 整批失效並依最新 committed state 重新規劃，不能局部刪除／重算少數保護點繼續使用舊 plan。Gate 2 任一必要關係無法唯一重建、連到錯 child／其他 Waler、finite intersection 不合法或其他局部必要事實失效時，MUST 丟棄完整 stage，不保留部分成功。通過 300 mm 或 Parent 原本合法都不能代替 Gate 2。

#### Scenario: Pre-split 通過但 post-split relation 不合法

- **WHEN** Parent 合法且距離通過所有 Gate 1 檢查，但某必要 Strut／Brace／CornerBrace relation 在 staged children 無法唯一重建
- **THEN** MUST 拒絕完整切割，Parent、原關係、history、設定、高程、確認及 revision 保持提交前狀態

#### Scenario: Post-split relation 消失或改指不能削弱保護

- **WHEN** staged rebuild 使一個 committed 必要 relation 消失、改指另一 Waler，或只留下另一個看似合法的新 relation
- **THEN** 原 protection facts SHALL 保持原值；MUST 依原禁止點及逐筆關係對照拒絕不安全 mutation，不能將缺少 stage relation 當沒有保護義務

#### Scenario: 保護資料改變必須整批重新規劃

- **WHEN** plan 後 committed Parent、來源、forbidden-point evidence、有效雙路 baseline 或必要相依 signature 改變
- **THEN** MUST 拒絕 stale commit，不能換掉個別點或用 staged facts 更新舊 proof

#### Scenario: Post-split 新限制仍須檢查切口

- **WHEN** Gate 1 已通過，但 Gate 2 的合法 current relation 新增禁止點，距實際新切口在該 child 的局部端點 station 不足 300 mm
- **THEN** MUST 依獨立 post-split consistency 拒絕整筆，pre-split proof 維持原值，不能以「切前沒有這個點」忽略新限制

### Requirement: Station 必須綁定量測所屬的圍令

工程 station SHALL 連同 Waler subject reference、該正式線的起點／方向或等價 line signature 表示，區分本次 Parent station、原 root station 與 child-local station，不能只以裸數字／shared handles 判斷量測基準。Gate 1 SHALL 比較相同 Parent reference 下的 d 與 committed p；Gate 2 才以各自 child reference 重建局部 station。需要跨基準時 SHALL 以實際正式線及有證據的對應換算，不把不同身分的數字直接比較。

再次切割 child 時，該 child SHALL 成為本次 Parent，重新從它的 committed line／方向建立保護 station；不能沿用祖先 root／父段 station。初次幾何未另編輯且保持同向時，後段 local station 等價於 parent station 減 d；此公式不能取代後續已編輯線的正式投影。

#### Scenario: Parent station 與 child-local station 正確轉換

- **WHEN** Parent 長 20000 mm、切點 d=8000 mm，原有效接點 p=12000 mm 位於後段
- **THEN** Gate 1 SHALL 以 Parent reference 的 8000／12000 比較，Gate 2 SHALL 建後段 child reference 的 4000 mm station，兩者不得互換

#### Scenario: 再切後段使用後段自身基準

- **WHEN** 原 root 的 12000 mm 接點已是後段 child 的 4000 mm，使用者再從該 child 起點切 d=4100 mm
- **THEN** SHALL 比較該 child-as-Parent 的 4100／4000 並因距離 100 mm 拒絕，不能拿 root 的 12000 放行

### Requirement: 原來源與子圍令必須可分別追蹤

每一支子圍令 SHALL 有可保存且不依顯示編號、集合順序或當前幾何猜測的穩定構件身分，並可追溯到原完整 Waler source identity、該次切割及父段。原始 source handles、layer、entity types 與 DXF geometry MUST 保留真實值，不加入虛構 handles 或改寫原檔。

相同原來源的兩段 SHALL 可分別選取、確認、保存設定及被 Strut／Brace 精確引用。原來源身分不能代替子構件身分授予相同 topology；原父段與目前現存子段 MUST NOT 同時進正式計算。切點相接本身 MUST NOT 使辨識合併、去重或恢復流程把兩段重新合成一支。

#### Scenario: 相同 handles 的兩段各自確認

- **WHEN** 兩段追溯至相同真實來源，使用者只確認前段
- **THEN** 只有前段取得目前有效確認，後段 MUST 不因共享來源而被確認

#### Scenario: 改號與辨識順序變動

- **WHEN** 同 fingerprint 重新建立結果時顯示 ID 或來源遍歷順序改變
- **THEN** 兩段的設定、確認與連接 SHALL 仍對應同一穩定子構件，不能套至另一段

### Requirement: 設定繼承與連接重建必須一致

切割成功時，兩段 SHALL 初始繼承已通過 Gate 0 父段的材料選擇及其人工／自動來源、有效實際中心高程、圍令第一／第二層用途、來源寬度事實、背填／採用寬度設定及正式線 authority；不得以組歷史補高程、重新猜材料或重新自動選接觸面。若目前契約要求的高程未設定，SHALL 在 Gate 0 拒絕，不能先切再補值。既有缺值／失效紀錄仍依保存與取消契約處理，不自動啟用。後續既有適用的材料／高程／正式線與尺寸操作 SHALL 以子構件為對象處理，不因共享 handles 修改 sibling 或原隱藏父段；所有既存切口與工程關係須重驗，不能保留過期有效結論。

Strut、formal Brace、CornerBrace 與限制來源 SHALL 依目前有限正式線與實際子構件身分重建對應；支撐／斜撐實體幾何不能只為切割而被移動、拉伸或換側。必要唯一連接若不能保留 MUST 拒絕新切割。分段後 station SHALL 從各自起點取得，相關角撐長度不得原值硬拷至兩段；禁止點也須各自依有效來源重新投影。支撐既有設計分區／型式／材料與雙路定義不自動改派。

切割只處理選取的一支；第一／第二層的另一支不自動跟切。RC 等既有正式 Waler 亦按相同幾何與工程檢查處理，後續 RC 不進材料搜尋的政策維持。

#### Scenario: 已人工正式化且有尺寸設定

- **WHEN** 父段使用已採用人工正式線、背填及寬度，且切割通過
- **THEN** SHALL 在目前已採用接觸線上分段，兩段初始繼承設定，續作時不得重複套位移

#### Scenario: 接點重對應但不改支撐分區

- **WHEN** 20000 mm 圍令在 8000 mm 處切割，原 12000 mm station 的有效接點位於後段
- **THEN** SHALL 指向後段並取得等價 4000 mm station，支撐實體端點、來源、分區與型式維持

#### Scenario: 只有選取的一層被切割

- **WHEN** 第一／第二層平面相近，使用者只切第一層目標
- **THEN** SHALL 只替換該目標，第二層的身分、幾何、設定及確認維持適用原狀

#### Scenario: 後續修改使既存切口不再合法

- **WHEN** 切割後既有合法修改命令改變高程、接點或尺寸，使某既存切口不符合目前禁止點／連接條件
- **THEN** SHALL 依該命令原子契約拒絕，或保留修改並建立明確 blocking problem；MUST NOT 把舊切口視為已通過目前檢查
- **AND** 完成匯入 MUST 在該問題修復或相關切割取消前受阻

### Requirement: 再次切割與取消必須遵守後做先取消

使用者 SHALL 可選取任一現存子段再次切割，距離相對該段目前起點，每次從該 child-as-Parent 的 committed state 重新執行 Gate 0／Gate 1／Gate 2。成功切割 SHALL 形成全 Review 有序紀錄；失敗／取消輸入不入紀錄。

「取消切割」SHALL 只撤回全 Review 最後一次尚未撤回的成功切割，無紀錄時停用或 no-op；不提供任意合併、跨過後續紀錄取消早期切割或 redo。取消 SHALL 移除該次兩個子段及其專屬後續修改、恢復該次切割前父段的正式線及自有設定，再依目前其他來源重建連接與限制。與該次父子段無關的材料、高程、來源、分區及其他修改 MUST 保留，不用整個 Review 舊 snapshot 覆蓋。確認 SHALL 重新驗證，不因還原父段自動恢復舊確認。

若原來源目前已排除或舊切割處於隔離／待確認狀態，取消只移除最後切割意圖及其專屬子資料，不解除來源排除或啟用舊權限。取消同樣須原子提交並保護當前有效雙路，前置檢查使用下述 pre-cancel facts。

取消 active 切割前，SHALL 先凍結 committed child subject／line references、目前有效 child relationships、有效雙路／來源／共享效果、constraint／forbidden-point implications 與 other-source dependencies，然後才建立 restored-parent stage。每個當前有效必要關係 SHALL 唯一安全轉接至恢復父段；不能因 child target 消失、relation 掉落或新 relation 取代而取消保護義務。恢復後必要有限交點／限制／雙路一致性失敗時 MUST 整筆拒絕。

取消移除切口，不對已不存在的切口另套一次 300 mm gate，也不要求待撤回 children 已通過「新切割 Parent Eligibility」；原本失效的切割須可作為修復撤回。但當前有效關係／雙路仍受保護，不能把失效資料當有效權限或把有效 child dependency 靜默丟棄。此規則亦不增加任意 merge。

#### Scenario: 三段逐次回復

- **WHEN** 20000 先切為 8000+12000，再將後段切為 5000+7000，連續取消兩次
- **THEN** SHALL 依序恢復為 8000+12000、20000，各次僅影響對應父子段

#### Scenario: 不同原來源共用成功順序

- **WHEN** 先切 A 再切 B，使用者執行一次取消
- **THEN** SHALL 先取消 B，不能因目前選取 A 而跳過 B

#### Scenario: 保留其他來源後來的編輯

- **WHEN** A 被切割後，使用者修改來源 B 的材料，再取消 A 最後一次切割
- **THEN** SHALL 恢復 A 父段並保留 B 的新材料；A 被移除子段的專屬修改不轉移至父段

#### Scenario: Cancel 不得先消除 child dependency 再放行

- **WHEN** committed child 有有效 Strut／Brace／CornerBrace target 或其他來源依賴，而恢復 frozen Parent 後該有效關係無法唯一成立
- **THEN** MUST 依取消前保護事實拒絕，保留 children、history 及全部 state，不能因 child 不存在而忽略該依賴

#### Scenario: 已失效切割可安全撤回

- **WHEN** 最後切割已有 blocking problem，但取消可安全保留所有當前有效關係／雙路並恢復合法父段
- **THEN** SHALL 允許撤回，不要求先讓 children 通過新切割 Gate 0，也不恢復舊 confirmation

### Requirement: 切割與取消必須原子提交

系統 SHALL 以開窗／命令時的 Review revision、來源 fingerprint、目標穩定身分、正式線與切割紀錄為基準。新切割 plan SHALL 保存 Parent eligibility assessment、immutable pre-split protection facts、Parent input／forbidden-point evidence／history signatures 及有效雙路 baseline，依 Gate 0→Gate 1→Gate 2 順序驗證；取消 plan SHALL 保存對應 pre-cancel protection facts 與 restored-parent staged consistency。它們是本次 mutation 的暫時 proof，不增加 schema 或以持久化舊 proof 代替目前驗證。

在隔離狀態完成全部驗證、子段／父段建立、連接、雙路、限制、高程、座標投影、問題、確認及選取候選資料後，commit SHALL 再確認全部 baseline、source／target／必要相依 signatures 未 stale，才一次提交並增加一次 revision；不從 stage 反向更新保護 snapshot。按鈕重送或同一成功命令重放 MUST NOT 重複切割／取消。

待來源排除草稿非空時，切割與取消 SHALL 沿既有 mutation gate 拒絕，提示先套用或捨棄。Stale、非法輸入、工程拒絕、rebuild 例外及 commit 失敗 MUST 保留或恢復完整提交前狀態，包含切割紀錄、結果、設定、確認、候選資料與 revision。成功後正常清單與 Preview SHALL 使用同一 committed 結果；畫面刷新不得成為另一份工程 truth。

#### Scenario: 雙路或重建失敗零副作用

- **WHEN** 新切割或取消因雙路保護、必要連接重建失敗或 staged projection 例外被拒絕
- **THEN** 父子段、紀錄、高程、材料、工程關係、確認及 revision MUST 完整保持原值

#### Scenario: 待排除期間不能切割

- **WHEN** 已有未套用來源排除標記，使用者嘗試切割或取消
- **THEN** SHALL 拒絕，既有正式 state 與待排除草稿均不變

#### Scenario: 同一提交不重複執行

- **WHEN** 同一個已成功切割的 callback 或命令 token 再次送達
- **THEN** MUST 不新增第二筆紀錄或再切一次

### Requirement: 切割紀錄必須可安全保存與重建

保存 SHALL 包含有版本的切割意圖、有序父子身分、切割基準及取消所需的父段自有輸入；不把 derived problems、候選、pair validity 或整份舊 Review 當第二份權威。舊檔缺區塊 SHALL 等同沒有切割，不重寫原 rows 或憑幾何推測歷史。已提供而版本未知、身分重複、父子鏈循環、切割順序或值型別非法者 MUST 明確拒絕安全恢復／保存，不刪掉切割資料假裝成功。

Same-fingerprint cache／disk Resume、Save／Open 與來源還原 SHALL 依同一重播順序恢復相同現存段、身分、設定及取消順序。高程 SHALL 由同一正式 owner 保存，兩段可獨立設定，不能以原來源一筆高程覆蓋兩段；組歷史不當預設值。結構合法但工程事實已不合法時 SHALL 保留可追溯切割意圖及 blocking problem，不偷偷合併回原圍令或讓完成匯入忽略失敗紀錄。來源內容不同的處理依來源恢復 delta。

#### Scenario: Disk Resume 與目前 session 等價

- **WHEN** 三段及其中一段個別材料／高程已保存，清除記憶 cache 後以相同 DXF 恢復
- **THEN** SHALL 恢復相同三段身分、設定、連接與後做先取消順序，不依目前顯示編號套值

#### Scenario: 新區塊缺省與毀損

- **WHEN** 舊 Review 沒有切割區塊，或提供的區塊有循環／重複身分／未知版本
- **THEN** 前者 SHALL 沿舊行為恢復；後者 MUST 報錯並保留原已保存資料，不能靜默當成沒有切割

### Requirement: 完成匯入只交接目前現存段

完成 DXF Review 時 SHALL 只將目前有效現存圍令段轉成獨立 Project Waler rows，父段不重複交接。Strut／Brace 引用、各段高程及工程限制來源 SHALL 使用同次正式 ID mapping，一次採用，不能以共享 raw handles 猜對象。Waler／Strut／Brace 既有 row shape 與 Solver DTO 不新增 DXF lineage 欄位；來源及取消紀錄仍屬 DXF state。

Project schema 5 與 Review 頂層 version 2 SHALL 維持，新增 Review 選用切割區塊有自身版本。Completed Project 的 Open／Save／Save As SHALL 只驗證並保留資料，不重播切割、重新辨識、改寫現有 rows 或重新計算成果；Main 不提供取消 Review 切割。

#### Scenario: 附加匯入重新配置正式 ID

- **WHEN** 現存兩段匯入已有 WalerID 的 Project，需要配置新 ID
- **THEN** SHALL 建立兩個唯一 rows，將所有接點、高程與限制來源對應到同次新 ID，原父段不入 rows

#### Scenario: Completed 保存不重建

- **WHEN** 已完成 Project 保留 DXF 切割歷史，使用者只開啟或保存
- **THEN** SHALL 原樣保留目前工程 rows／成果，不呼叫切割 replay、recognition 或 Solver

### Requirement: 共享來源的角撐必須逐筆唯一轉接

當同一個真實 DXF source identity 合法產生多支 CornerBrace 時，系統 SHALL 將 source identity 視為來源追溯證據，不得將它單獨視為 CornerBrace 構件身分或正式關係身分。Gate 2 SHALL 對切割前每一筆 committed CornerBrace relation，依不受顯示 ID 或集合順序影響的完整 relation preservation evidence，在 staged children 中 exact matching 到恰好一筆語意等價關係。此 evidence 是 transient preservation proof，不是永久 relation key，也不進入 persistence。

逐筆工程證據 SHALL 保護原 CornerBrace source、Strut source 與 terminal、正確 Waler child，以及既有 Waler attachment、Strut attachment、fixed length 與 strut-hole station；既有數值比較語意 MUST 保持不變，不得因本 requirement 新增 rounding、容差或 proximity fallback。多筆 relation 共享 source identity 本身 MUST NOT 構成歧義；若任一 committed relation 缺少、出現多筆語意等價候選、改指錯誤 child，或任一受保護工程事實改變，系統 MUST 拒絕完整 mutation，並保留提交前 Parent、children／history、關係、設定、高程、確認及 revision。

#### Scenario: 同來源雙角撐各自唯一保留

- **WHEN** 一個 Parent Waler 上有兩筆有效 CornerBrace relations，兩支 CornerBrace 共享同一 source identity，但各自具有不同且完整的逐筆工程證據，且切點通過 Gate 0、Gate 1 與其餘 Gate 2 檢查
- **THEN** 系統 SHALL 將兩筆 relation 各自唯一轉接到正確 Waler child
- **AND** MUST NOT 只因兩支 CornerBrace 共享 source identity 而回報「既有有效角撐限制無法完整轉接」或拒絕切割

#### Scenario: Y1A W2 的 28000 mm 不受共享來源假歧義阻擋

- **WHEN** 使用 Y1A 既有工程資料對 W2 從目前起點輸入 28000 mm，該距離已通過長度與所有 committed 禁止點避讓，而 CB27、CB28 等 sibling CornerBrace relations 可依逐筆工程證據各自唯一保留
- **THEN** 系統 SHALL 允許流程繼續完成其餘 Gate 2 檢查
- **AND** MUST NOT 只因 sibling CornerBraces 共享 raw source handles 而拒絕切割

#### Scenario: 真實重複或遺失仍拒絕整筆 mutation

- **WHEN** 任一 committed CornerBrace relation 在 staged state 中沒有完整 evidence 相同的候選，或有兩筆以上完整 evidence 相同的候選，或其目標 child 與切割前轉接 authority 不一致；受保護接點、fixed length 或 strut-hole station 改變時可表現為零候選，且不要求與 relation 完全遺失使用不同 diagnostics
- **THEN** 系統 MUST 拒絕完整 mutation
- **AND** Parent、既有關係、history、設定、高程、確認及 revision MUST 保持提交前狀態

#### Scenario: 顯示編號或集合順序不授予關係身分

- **WHEN** same-fingerprint 重建使 CornerBrace 顯示 ID 或來源遍歷順序改變，但每筆 committed relation 的來源與工程證據仍可唯一對應
- **THEN** 系統 SHALL 恢復相同逐筆關係與切割結果
- **AND** MUST NOT 依顯示 ID、list index 或最近距離猜測對應關係

#### Scenario: 切割、取消與重播使用相同逐筆語意

- **WHEN** 相同的共享來源 CornerBrace relations 分別經過新切割、最後切割取消或 same-fingerprint replay
- **THEN** 三條路徑 SHALL 使用相同的逐筆唯一轉接與受保護工程事實語意
- **AND** 任一路徑都 MUST NOT 以 raw source identity 單獨取代 CornerBrace relation identity
