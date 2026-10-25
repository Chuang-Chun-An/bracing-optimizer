# 構件高程保存與重建規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「實際高程須有唯一來源」、「相同來源重建須恢復個別高程」、「完成匯入與 Project 保存須保留所有適用值」。
- **P1 實作前閱讀**：「無 replay key」、「身分碰撞」、「高程工程事實須納入確認簽章」、「整合來源須明確綁定唯一高程 owner」、「選用資料須完整驗證」、「存檔前必須驗證高程引用」、「構件生命週期」、「來源變更恢復」；操作讀 `../member-center-elevations/spec.md`；identity 證據讀 `../../changes/archive/2026-10-18-add-member-center-elevations/design.md` D4／D5。
- **P2 需要時再讀**：`../paused-dxf-review-source-relink/spec.md` 與 `../project-schema-compatibility/spec.md`；不處理 persistence 時可先跳過 JSON 格式細節。Solver／匯出可先跳過。
- **分類**：來源與高程對應為資料契約，保存與零副作用為 Product／Persistence contract，同高程工程必要條件見 `../member-elevation-connections/spec.md`。

## Purpose

定義使用者設定的構件中心高程如何在 Review 暫停、重新辨識、來源重新連結、完成匯入及 Project 保存重開之間延續，使個別例外不因畫面重建或編號改變而遺失，並讓缺少高程的既有合法 Project 維持可讀。

## Requirements

### Requirement: 實際高程須有唯一來源並與批次歷史分開

系統 SHALL 分開保存每組上次成功套用數值與每個構件的實際高程。個別修改 MUST NOT 更新組歷史或其他構件；批次數值 MUST NOT 作為自動繼承 policy。勾選、未套用草稿與視窗開啟次數 MUST NOT 成為工程持久狀態。

Live Review 的正式高程 SHALL 由 Review workflow 管理；完成匯入後，三類正式構件 SHALL 由 Project 管理實際高程，角撐／托梁 SHALL 由保存的 DXF state 承接。已完成的 DXF 匯入快照 MUST NOT 覆寫 Main 後續修改的正式高程。

#### Scenario: 個別修改與批次歷史不同

- **WHEN** 一組最後批次值為 `-3.500 m`，其中一支支撐個別改為 `-3.700 m`
- **THEN** 構件查詢 SHALL 回傳 `-3.700 m`，組輸入歷史仍為 `-3.500 m`
- **AND** 暫停、保存、續作 MUST NOT 將個別值還原成組值

#### Scenario: 完成後修改不被舊快照蓋回

- **WHEN** Main 將某 Waler 改為另一高程後保存並重新開啟
- **THEN** 實際高程 SHALL 來自保存的正式 Project 值，不從匯入歷史恢復舊值

### Requirement: 相同來源重建須恢復個別高程且不得依顯示編號猜配

同一內容 fingerprint 的 Review 暫停／續作、重新辨識、座標投影及同來源人工修補 SHALL 在來源角色、唯一實體來源 identity 及 Waler 組別仍有效時恢復全部已設定的實際高程。純顯示編號、清單順序、Preview 可見性及 collection position MUST NOT 作為高程 identity。

人工起終點、CAD 工程線、正式化圍令及人工接觸面決策的高程 SHALL 直接綁定既有 replay 重建該構件的 key：source_exclusion 的 role／正規化 handles 唯一匹配，人工角撐使用已保存 provenance 的原 repair_subject_key。系統 MUST NOT 新增身分機制，或以採用後幾何、候選點 ID、preferred display ID 取代。系統 SHALL 先重建來源及人工幾何 replay identity、恢復高程，再建立依賴高程的整合／正式關係；人工關係決策 SHALL 在高程與幾何條件俱足後重驗，MUST NOT 等破壞性整合及正式連接完成才恢復高程；同一有效決策不因自動辨識端點或正式狀態改變而失去高程。人工 subject 改變／消失時，替代或新 subject SHALL 視為新構件，高程未設定、requires_review 並阻止完成；MUST NOT 從舊值猜配。完全沒有目前構件可對應時，舊記錄 SHALL 列 disabled，保留原記錄及停用原因，MUST NOT 造假 member、讓舊值生效或單獨阻止完成；不要求額外確認或清除操作。碰撞 records 另依「身分碰撞」規則不採用、不保存，不能藉 disabled 歷史保留碰撞值。

兩組圍令 SHALL 沿用同一 `waler` 工程角色及既有來源分類；僅在已證明為 Waler 且整份分類缺少的合法 legacy 情形，才可沿用第一層語意。明確 ignore／其他用途、有分類卻無該來源用途或非法用途 MUST NOT 被高程功能改判為第一層。只有第二層也可能使用 W1，組別 MUST NOT 由 W* 號碼範圍推定。

同 fingerprint cache 的可用性 SHALL 保留既有完整來源用途比較，不能只比較投影後的工程角色；cache 含高程投影時 SHALL 與目前實際 assignments 一致，否則重建投影。高程恢復 MUST NOT 繞過現有確認簽章：既有第二層 discriminator SHALL 保留，第一層及第二層 SHALL 納入高程規則版本與有效高程，舊無高程簽章不能直接視為新規則已確認；W* 重編或其他 facts 改變使完整 signature 不符時 SHALL 重新確認，即使來源高程可安全恢復。

共享一個來源 root 的 paired Beam SHALL 以既有 assembly key／axis slot 獨立保存及恢復；同來源多個自動 CornerBrace SHALL 只以可唯一驗證的既有 body evidence discriminator 區分，人工修補者使用原 repair_subject_key。雙路支撐 SHALL 各綁自身 Strut 來源，不以配對共用 G* 或 pair 順序綁值。本 change MUST NOT 設計切段 Strut／Waler 專用 discriminator；任何構件解析出相同高程 identity 皆 SHALL 套用通用身分碰撞保護，不採第一筆、序號、近似幾何或鄰近構件猜配。

排除的 subject SHALL 保留 dormant 值且不參與套用／完成檢查；同來源同角色同組還原時，SHALL 比較 dormant 值與該組最新成功批次歷史。有歷史且兩值不同時 SHALL 保留 dormant record 並標 requires_review，MUST NOT 自動採新組值或視舊值已有效；SHALL 阻止完成，直到使用者明確個別設定或勾選覆蓋。沒有組歷史或數值相同，且其他身分條件有效時 SHALL 可恢復原值。續作缺值、移組、來源／人工 subject 改變或無法證明唯一對應者 MUST 保留有效值未設定並顯示需重設；真正首次建立且無恢復問題者 SHALL 預設零。需重設者 SHALL 保持未設定，不得從組歷史、鄰近構件或相同代號補值；舊 record SHALL 留存供檢查而非直接刪除。

人工 replay key 改變／消失與無 key 的 session 限制 SHALL 保留，不以預設零解除。高程有效值及工程關係 SHALL 依「高程工程事實須納入確認簽章」重驗；組歷史及草稿不加入簽章。

changed-fingerprint 的原始來源幾何證明只 SHALL 用於復原身分配對，MUST NOT 視為相同 fingerprint 的高程恢復。備援配對的完整來源／用途及幾何規則見`member-elevation-connections` spec「既有關係與預先計算結果也必須重驗」；舊高程、source bindings 與確認的安全狀態 SHALL 繼續依現有 changed-source 規則處理，不補零、不直接啟用舊關係。

#### Scenario: 無 cache 的磁碟續作

- **WHEN** 使用者保存 paused Review、關閉程式後重新載入並重跑辨識
- **THEN** 來源可唯一對應的組值與個別實際值 SHALL 恢復，四組勾選仍全部為 False

#### Scenario: 雙 Beam 不串值

- **WHEN** 同一 root 的兩個 Beam 分別保存 `-3.500`、`-3.600 m`，重建後顯示 ID 改變
- **THEN** 兩個實體 SHALL 各自恢復原高程，不共用第一筆或整組數值

#### Scenario: 人工正式化圍令高程跨暫停與重新辨識保留

- **WHEN** 使用者人工正式化一支來源可唯一對應的圍令、設定中心高程後暫停保存，再無 cache 續作並重新辨識，即使該來源現在可自動辨識出不同工程線
- **THEN** 系統 SHALL 先恢復原人工幾何身分與高程，再進行高程相依判定，不因自動辨識結果改變而清空
- **AND** 人工起終點／接觸面使用既有決策重建，不能藉目前自動幾何另配高程

#### Scenario: 人工 subject 改變或消失不得移轉舊高程

- **WHEN** 原人工修補 subject 改變／消失，原 replay key 無法對應，而辨識後有替代或新 subject
- **THEN** 新 subject SHALL 為未設定、requires_review 並阻止完成，MUST NOT 沿用舊高程，即使顯示 ID 或幾何相近
- **AND** UI SHALL 提示需重設；無可定位 subject 時 MUST NOT 造假 member 或讓舊值自動作用

#### Scenario: 人工 subject 完全消失只停用舊記錄

- **WHEN** 原人工 subject 的 replay key 已無任何對應，且沒有替代 live member
- **THEN** 系統 SHALL 將舊記錄列為 disabled，保留原記錄與「來源已不存在／無目前構件可對應」原因，MUST NOT 將該記錄計入目前構件的高程缺值或 requires_review 阻擋
- **AND** 不建立幽靈 member，不依相近來源或相同顯示 ID 搬移舊值；其他 gates 均通過時 SHALL 可完成，無須另行確認或清除舊記錄

#### Scenario: 停用記錄保存續作不再造成阻擋

- **WHEN** 已無目前構件可對應的人工高程記錄列為 disabled，使用者暫停保存後續作，而目前構件及其他完成條件不變
- **THEN** 系統 SHALL 保留停用記錄及原因，不恢復為無法處理的 requires_review，不單獨阻止完成
- **AND** 若辨識產生替代或新構件，其未設定高程 SHALL 仍依目前構件的 gate 要求明確設定，不沿用舊值

#### Scenario: 雙路支撐不串值

- **WHEN** 一對雙路 Struts 各設不同高程，重建／續作後顯示 ID、G* 或 pair 列舉順序改變，而各自來源 identity 有效
- **THEN** 每支 Strut SHALL 恢復自己的高程，不以共同配置組或第一路數值覆蓋另一支

#### Scenario: 移組或新構件

- **WHEN** 來源由第一層移到第二層，或續作／恢復產生沒有安全 assignment、需重設的替代構件
- **THEN** 該 subject SHALL 顯示未設定並阻止缺值的 Review completion，直到使用者明確設定
- **AND** 舊組值 MUST NOT 自動補入

#### Scenario: 排除後原樣還原

- **WHEN** 構件暫時排除後，以同 fingerprint／角色／identity／組別還原，且沒有組批次歷史或 dormant 值等於最新組歷史
- **THEN** 該構件 SHALL 可恢復排除前已設定高程，未被批次改動的 dormant 值不得消失

#### Scenario: 還原 dormant 值與最新組歷史不同

- **WHEN** 構件以 `-3.500 m` 排除，期間同組批次改為 `-3.600 m`，再以相同有效來源／組別還原
- **THEN** 系統 SHALL 保留其 `-3.500 m` dormant 記錄並標 requires_review，不能自動改成 `-3.600 m` 或直接完成
- **AND** 使用者明確個別設定（可再指定 `-3.500 m`）或勾選覆蓋後，才 SHALL 以該明確值解除此高程阻擋；空白 no-op 不解除

#### Scenario: 第二層使用 W1 仍屬第二層

- **WHEN** Review 只有第二層圍令，現行編號將第一支命名為 W1
- **THEN** 高程 SHALL 依來源分類套用第二層組值，不得按 W1 名稱誤套第一層／支撐／角撐組值

#### Scenario: 第一層復原使第二層重新編號

- **WHEN** 同 fingerprint 的第一層來源復原後，第二層圍令由 W2 重編為 W3，該第二層來源及組別仍有效
- **THEN** 該來源高程 SHALL 恢復到新的 W3，不移轉給現在的 W2
- **AND** 先前確認 SHALL 按目前完整 signature 重驗，不因高程保留而直接搬移

#### Scenario: 相同工程角色不代表 cache 用途相容

- **WHEN** cache 與保存狀態的 fingerprint 相同，但某來源分別指定為 `waler` 與 `waler_secondary`
- **THEN** 系統 MUST NOT 只因兩者工程角色都是 Waler 就沿用該 cache 或高程投影
- **AND** SHALL 依目前有效分類重建，按既有移組規則處理高程與確認

#### Scenario: 高程為空不改寫既有組別確認依據

- **WHEN** 第一層與第二層來源尚未設定高程，其餘確認 facts 均不變
- **THEN** SHALL 保留來源與第二層 discriminator，但不將舊 signature 視為已依高程確認；缺值阻止完成，不補零

### Requirement: 無 replay key 的構件高程僅當次 session 有效

已出現在 Review 清單的適用 live member 若沒有可用來源 replay key（例如空 handles 且無保存的 repair_subject_key），系統 SHALL 允許當次 session 明確批次／個別設定，但 MUST NOT 新造持久身分、依顯示 ID／清單 key／index 或組歷史重綁。該值 SHALL 僅作 session 實際值，MUST NOT 序列化為 Review assignments、dormant、auxiliary 歷史、debug snapshot 或其他 Project 高程保存資料，也不得藉完成匯入把該暫存值變成可持久化值。暫停保存 SHALL 仍可成功，UI SHALL 清楚提示續作需重新設定。磁碟續作或重新辨識重建後，對應無 key member SHALL 為未設定、requires_review，未明確重設前不得完成。Main 三類正式 member 日後依正式 ID 重新明確輸入 SHALL 走原個別編輯契約，不得搬移舊無 key 暫存值。

當次有效設定 SHALL 可滿足該 member 的高程 gate，其他 gates 仍有效；空白 no-op 不解除 requires_review。此例外 MUST NOT 用於繞過有效 identity 的碰撞保護，也 MUST NOT 將 unresolved／excluded 來源造假成適用 member。

完成匯入時，無 key Beam／CornerBrace 的有效 session 高程 SHALL 不造成來源保存錯誤；系統 SHALL 在隔離的 Project 匯入投影排除這些輔助構件及其衍生限制，不改 live Review 或把自動條件轉成人工條件。相同 station 的其他可追溯來源、中間柱條件及 Append 的既有 Project rows SHALL 保留；角撐 scalar SHALL 依其餘合格來源重新選取，不以減去舊數值猜測。BIM 配對任一 slot 無來源時，整組配對的衍生效果 SHALL 不帶入，不降級為一般梁。既有完成確認 SHALL 列出未帶入的構件及高程／衍生限制；取消 SHALL 保留原 Review。此例外 MUST NOT 豁免尚未設定的 session 值、有 key 的缺值或身分碰撞。

#### Scenario: 無 key 的五類 member 可列出但不保存來源高程

- **WHEN** 記憶體結果含無 source handles 且無 repair_subject_key 的 Waler、Strut、Brace、Beam 或 CornerBrace，Review 列出該 member 並完成當次高程設定
- **THEN** 系統 SHALL 顯示只在當次 session 有效的提示；保存 MUST NOT 將該暫存值藏入 assignments、dormant、auxiliary、debug snapshot 或正式 Project 高程資料

#### Scenario: 無 key 構件續作需重設

- **WHEN** 無 key member 曾在當次 session 設高程，之後暫停保存並無 cache 續作，或重新辨識重建
- **THEN** 系統 SHALL 不搬移舊 session 高程，現有無 key member SHALL 顯示未設定／requires_review，完成 gate SHALL 阻擋並提示重設
- **AND** 使用者在當前 session 明確設定後 SHALL 可通過該高程檢查，空白提交仍不解除

#### Scenario: 無 key 輔助構件完成匯入與保存重開

- **WHEN** 無 key 托梁／角撐已明確設定當次有效高程，使用者接受列出未帶入資料的完成確認後匯入、保存或另存並重開
- **THEN** SHALL 成功完成，Project 不保存其高程、來源 contribution 或由它單獨產生的限制，也不補成人工條件；其他可追溯來源及中間柱條件 SHALL 保留
- **AND** live Review 與其 session 值 SHALL 不被匯入投影修改；暫停／磁碟續作仍遵守原本須重設的契約

### Requirement: 高程身分碰撞須全面拒絕採用與保存

系統 SHALL 在採用／恢復高程及建立序列化投影前，檢查目前全部未排除適用構件的高程 identity。兩個以上構件解析出相同有效 identity 時，相關構件的高程 SHALL 全部不採用、不保存，不論值相同或不同、不論來自批次、個別或舊 assignment。所有相關構件 SHALL 標 requires_review 並阻止完成，UI SHALL 指出相關構件及衝突來源並提示檢查來源。系統 MUST NOT first match、任意配值、增加臨時序號或以個別輸入繞過；須先修正來源使身分唯一，再明確設定。

碰撞值 MUST NOT 輸出至 assignments、dormant、completed auxiliary 或正式 Project 映射。暫停保存 SHALL 可保留缺值／問題狀態，但 MUST NOT 保存相關數值。無有效 key 者 SHALL 採「僅當次 session」規則，不把所有空 key 當成同一有效 identity。此規則不改既有辨識／連接演算法，也不設計切段專用 discriminator。

#### Scenario: 人工構造兩個 member 具有相同高程 identity

- **WHEN** fixture 人工構造兩個不同 member 解析為同一有效高程 identity，並提供各自或舊 assignment 的高程，無論數值相同或不同
- **THEN** 兩者高程 SHALL 皆不採用、不保存，全部標 requires_review，完成 gate SHALL 阻擋並定位兩者及衝突來源
- **AND** 交換列序、顯示 ID、批次／個別輸入順序 MUST NOT 使任何一筆成為 winner

#### Scenario: 碰撞值不能藉暫停保存或個別設定繞過

- **WHEN** 使用者對 collision member 個別填值、嘗試完成，或暫停保存後續作
- **THEN** 系統 SHALL 保持身分問題的阻擋，序列化及恢復 MUST NOT 帶回任何相關高程
- **AND** 只有來源修正為唯一 identity 並明確設定後，才 SHALL 可解除該高程阻擋

### Requirement: 完成匯入與 Project 保存須保留所有適用值

完成 DXF 匯入 SHALL 以同一次正式 ID 配置的對應結果轉移圍令、支撐、斜撐的可持久化高程，MUST NOT 用座標、名稱格式或輸入順序重猜 mapping，亦不得將無 key 暫存值或碰撞值混入正式高程保存資料。首次匯入時 Append SHALL 保留既有值並將新增值綁至新 ID；Replace SHALL 淘汰被取代正式構件的舊值，再採本次新值。一個 Project SHALL 只匯入一次 DXF，完成後 MUST NOT 再開啟新的匯入或續作已完成 Review；不提供跨匯入批次歷史。

Review 暫停、完成、Save、Save As、Load SHALL 保存與恢復可持久化的組歷史、個別實際高程及未設定狀態，無 replay key 的 Review 值及 identity 碰撞值 SHALL 遵循前述不保存的限制；角撐／托梁雖無完成後編輯畫面，其可持久化值仍 MUST 隨 Project 的本次 DXF state 保留。

#### Scenario: Append 重新編號

- **WHEN** 既有 Project 已使用 `W1`，新增 Review 的 `W1` 被映射成另一正式 ID
- **THEN** 舊 `W1` 高程 SHALL 保留，新高程 SHALL 對應新 ID，不覆蓋舊 member

#### Scenario: Replace 與另存

- **WHEN** 使用者以另一份 Review Replace，再另存 Project 並重新開啟
- **THEN** 正式高程 SHALL 對應新工程構件，已取代的正式 ID 不殘留舊值，本次角撐／托梁資料 SHALL 保留

#### Scenario: 完成後不再啟動另一份匯入

- **WHEN** Project 已完成 DXF 匯入，使用者嘗試再次匯入或續作
- **THEN** 系統 SHALL 沿用既有 COMPLETED 限制拒絕操作，既有構件及高程不變

#### Scenario: 本次 auxiliary 保存

- **WHEN** 完成具有托梁／角撐高程的唯一一次 DXF 匯入，保存並重新開啟
- **THEN** 本次 auxiliary 高程 SHALL 隨 DXF state 保留，Main 不新增其編輯入口

### Requirement: 選用高程資料須完整驗證並保留舊檔缺值

Project SHALL 以選用工程資料保存三類正式構件高程，不新增既有 input rows 的必要欄位。高程區塊缺少時，通過其餘現行驗證的 Project SHALL 可開啟；其高程為未設定，MUST NOT 自動補 0、依其他欄位推算或改寫來源檔。

區塊存在時 SHALL 驗證自身格式版本、結構、數值與 member references；損壞、未知版本或無法對應的引用 MUST 在採用前拒絕整筆 Project，不丟掉高程後繼續。Read／display MUST NOT 改變 payload、dirty 或既有 input row。

#### Scenario: 沒有高程的合法 Project

- **WHEN** Project 沒有高程區塊，但其餘內容通過現行驗證
- **THEN** 系統 SHALL 成功開啟並顯示未設定，原 rows／results SHALL 不被補建或重算

#### Scenario: 損壞區塊不是未設定

- **WHEN** 已提供區塊含未知版本、bool／float／非有限值或不存在的正式 member ID
- **THEN** 系統 SHALL 拒絕整筆載入，保留目前 Project、results、DXF state、path 與 dirty

### Requirement: 構件生命週期須避免遺失或錯誤繼承

建立新 Project SHALL 清除高程；manual／CAD 新增的正式構件 SHALL 初始為真實 0 mm；全新 DXF 匯入首次建立的適用構件亦 SHALL 預設零。載入／續作舊資料及不可靠來源恢復 MUST NOT 套用新建預設。同一正式 member 的一般幾何 update SHALL 保留既有高程；Main 明確 ID rename SHALL 在相同交易搬移該 member 的 metadata，非法或重複 ID SHALL 整次拒絕；delete SHALL 同時移除其引用，後續重用同 ID 的新構件 MUST NOT 繼承。row move SHALL 依 ID 保留高程。整表／單 row 替換、property setters、New／Load、DXF Replace／Append 等所有入口 SHALL 同步其已明確識別的 member／metadata，MUST NOT 依 row index 或相似幾何猜測身分。材料編輯、結果採用及其他無關 staged transaction SHALL 保留高程；原入口盤點見[高程輸入封存設計 D5 W3](../../changes/archive/2026-10-18-add-member-center-elevations/design.md)，新建與恢復的差異見[封存設計 D1](../../changes/archive/2026-10-19-enforce-same-elevation-connections/design.md)。

#### Scenario: Main 修改正式 ID

- **WHEN** 使用者將一個已設高程的正式 member ID 合法改名，隨後保存重開
- **THEN** 原高程 SHALL 跟隨同一 member 到新 ID，舊 ID map entry SHALL 不殘留
- **AND** 非法或重複 ID rename SHALL 保留原 row／metadata，不部分搬移

#### Scenario: 表格移動與明確替換

- **WHEN** Waler／Strut／Brace rows 移動順序，或由已提供明確身分 mapping 的 replace_table／replace_row 交易更新
- **THEN** 高程 SHALL 依已知 member 身分同步，不依目前列序繼承；無法驗證的引用不得藉替換自動清洗

#### Scenario: CAD 更新與新增

- **WHEN** CAD 更新同一支支撐的平面端點，之後新增另一支支撐
- **THEN** 原支撐 SHALL 保留高程，新支撐 SHALL 為新建預設零；不得由 CAD Z 或附近支撐補值

#### Scenario: 刪除後重用代號

- **WHEN** 已有高程的 member 被刪除，之後新 member 使用相同顯示 ID
- **THEN** 新 member SHALL 為新建預設零，舊 metadata 不得殘留並套用

#### Scenario: 無關 transaction 保留資料

- **WHEN** Material Spec staging、Solver result adoption、Save As 或 UI refresh 成功
- **THEN** 既有高程 SHALL 深度相等，失敗時亦不得留下部分新 metadata

#### Scenario: 各種 Solver 結果採用不改工程高程

- **WHEN** 單一支撐、單一圍令、全域圍令 Solver 結果被採用，或支撐／圍令人工結果方案被採用
- **THEN** 三類 input rows／IDs 及工程高程 SHALL 保留，結果更新不得重建或清空高程 metadata

#### Scenario: 舊缺值與真正新建分開
- **WHEN** 載入缺高程的舊 Project 後，明確新增一支 Strut
- **THEN** 舊構件 SHALL 仍缺值，新支撐 SHALL 為零，不因初始化 defaults 填滿舊表

### Requirement: 存檔前必須驗證高程引用且不得自動刪除

Save／Save As SHALL 在完成 active-editor 提交後、任何 Project／backup／managed DXF 寫入前，驗證高程 metadata 的每個引用唯一對應現有同類有效 member ID。不存在、錯表或歧義引用 SHALL 拒絕整次存檔並指出 role／ID，MUST NOT 自動刪除 records、重新配對或忽略錯誤後保存。拒絕 SHALL 保留驗證當下的記憶體資料、dirty、既有檔案、備份與 managed DXF。正常編輯交易（例如明確刪 row）應同步 metadata，不能以存檔清理取代。

#### Scenario: 遺留引用使 Save 與 Save As 失敗

- **WHEN** 記憶體高程仍引用不存在的 Waler／Strut／Brace ID、錯表 ID 或無法唯一對應的重複 ID，使用者 Save 或 Save As
- **THEN** 系統 SHALL 在檔案／DXF asset 寫入前拒絕並指出問題引用，保留原 metadata 及 dirty，不建立新存檔、不改舊檔／備份／managed DXF
- **AND** MUST NOT 刪掉問題高程後假裝存檔成功

### Requirement: 來源變更恢復不得靜默移轉高程

Exact-content Relink SHALL 完整保留高程資料；changed-content recovery SHALL 以候選工程資料為基底，不自動移轉舊實際高程。可定位舊 subject 或可供重新使用的組輸入 SHALL 列為 requires_review，不存在／無法定位者 SHALL 列為 disabled；未被重新明確套用的值 MUST NOT 具工程效果。Recovery 摘要與原子採用 SHALL 沿用既有契約。

#### Scenario: 相同來源換路徑

- **WHEN** Review 來源路徑改變但內容 fingerprint 相同
- **THEN** 高程與個別例外 SHALL 原樣保留，不新增只因換路徑產生的高程重設要求

#### Scenario: 內容不同但幾何相近

- **WHEN** compatible recovery 找到同角色近似幾何或相同顯示 ID
- **THEN** 系統 MUST NOT 因此移轉舊高程；使用者 SHALL 可看見需重設原因，並在 recovered Review 明確設定

### Requirement: 整合來源須明確綁定唯一高程 owner

系統 SHALL 在實際整合時記錄來源及接觸面 evidence key 到 canonical assignment 的唯一綁定，MUST NOT 依座標、顯示 ID、順序或 handles 子集合猜配。綁定者 SHALL 共用 owner 的有效高程及安全狀態，不保存第二筆有效數值。選用 `source_bindings` v1 SHALL 嚴格驗證版本、來源唯一性、角色／組別與 assignment 引用，拒絕循環、鏈結或矛盾數值；來源變動、碰撞及移組保護 SHALL 保留。

使用者明確修改合格來源候選時，系統 SHALL 原子分離已證明的選取來源與剩餘來源並重建工程關係；空白或數值相同 no-op MUST NOT 分離。舊檔無綁定時 MUST NOT 自動分拆集合 assignment。

#### Scenario: 正式構件與接觸面證據共用高程
- **WHEN** 來源 A、B 經既有規則整合為 A|B，使用者將正式構件改為 -1000 mm
- **THEN** 正式構件、來源 A 的 envelope 及 terminal evidence SHALL 讀到同一 -1000 mm，不得保留來源舊零值作為有效證據

#### Scenario: 明確來源分離可無 cache 續作
- **WHEN** 使用者明確選取已綁定的合格來源 A 改為不同高程，保存後無 cache 續作
- **THEN** A 與已證明的剩餘來源 SHALL 各保留設定值及來源身分，不誤合併，也不從舊集合 key 猜配新 subject

### Requirement: 高程工程事實須納入確認簽章

工程確認 SHALL 包含高程規則版本、被確認構件的有效整數 mm 高程與實際參與關係的相關高程／資格；有效值或工程關係證據改變 SHALL 重驗受影響確認。paired Beam 共用 assembly SHALL 包含各實體 slot 的有效高程，不以第一支代表全部。其他既有幾何／材料／ID facts 與第二層 `waler_groups` discriminator SHALL 保留，MUST NOT 建立忽略原依據的捷徑。

組歷史、勾選、草稿及純 UI 狀態 MUST NOT 加入簽章。缺值／requires_review SHALL 保持獨立完成 gate，不冒充有效工程值；明確設定解除 requires_review，即使數值相同，SHALL 重建當前資格。原決策紀錄 SHALL 留存，失效不直接刪除或自動選替代。舊無高程簽章 MUST NOT 視為新規則已確認。

#### Scenario: paired Beam 一個 slot 改高程
- **WHEN** 已確認 assembly 的任一實體 Beam 高程改變
- **THEN** SHALL 重驗 assembly 確認及受影響關係，不保留原簽章冒充新平面已確認

#### Scenario: 只有組歷史更新
- **WHEN** 實際高程與工程關係皆不變，只有成功批次歷史改變
- **THEN** SHALL 保存歷史而不單獨撤銷確認

#### Scenario: 舊簽章續作
- **WHEN** paused Review 只有未含高程工程事實的舊簽章
- **THEN** SHALL 保留來源／決策並依當前高程重新檢查，要求適用的新工程確認，不靜默升級
