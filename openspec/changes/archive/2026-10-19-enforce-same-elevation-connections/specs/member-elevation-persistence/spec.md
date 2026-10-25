# 高程工程用途增補

## 閱讀導航

- **P0 現在必讀（3 項）**：「相同來源重建須恢復個別高程且不得依顯示編號猜配」「構件生命週期須避免遺失或錯誤繼承」「高程工程事實須納入確認簽章」。
- **P1 實作前閱讀**：../../design.md D1～D4、D7；../member-elevation-connections/spec.md 的早期隔離與歷史成果。
- **P2 需要時再讀**：原 capability 的無 key、collision、dormant 及來源恢復細節；不處理輸入時可先跳過四組 UI 細節。
- **分類**：工程用途及 Workflow／資料契約。

## MODIFIED Requirements

### Requirement: 相同來源重建須恢復個別高程且不得依顯示編號猜配

同一內容 fingerprint 的 Review 暫停／續作、重新辨識、座標投影及同來源人工修補 SHALL 在來源角色、唯一實體來源 identity 及 Waler 組別仍有效時恢復全部已設定的實際高程。純顯示編號、清單順序、Preview 可見性及 collection position MUST NOT 作為高程 identity。

人工起終點、CAD 工程線、正式化圍令及人工接觸面決策的高程 SHALL 直接綁定既有 replay 重建該構件的 key：source_exclusion 的 role／正規化 handles 唯一匹配，人工角撐使用已保存 provenance 的原 repair_subject_key。系統 MUST NOT 新增身分機制，或以採用後幾何、候選點 ID、preferred display ID 取代。系統 SHALL 先重建來源及人工幾何 replay identity、恢復高程，再建立依賴高程的整合／正式關係；人工關係決策 SHALL 在高程與幾何條件俱足後重驗，MUST NOT 等破壞性整合及正式連接完成才恢復高程；同一有效決策不因自動辨識端點或正式狀態改變而失去高程。人工 subject 改變／消失時，替代或新 subject SHALL 視為新構件，高程未設定、requires_review 並阻止完成；MUST NOT 從舊值猜配。完全沒有目前構件可對應時，舊記錄 SHALL 列 disabled，保留原記錄及停用原因，MUST NOT 造假 member、讓舊值生效或單獨阻止完成；不要求額外確認或清除操作。碰撞 records 另依「身分碰撞」規則不採用、不保存，不能藉 disabled 歷史保留碰撞值。

兩組圍令 SHALL 沿用同一 `waler` 工程角色及既有來源分類；僅在已證明為 Waler 且整份分類缺少的合法 legacy 情形，才可沿用第一層語意。明確 ignore／其他用途、有分類卻無該來源用途或非法用途 MUST NOT 被高程功能改判為第一層。只有第二層也可能使用 W1，組別 MUST NOT 由 W* 號碼範圍推定。

同 fingerprint cache 的可用性 SHALL 保留既有完整來源用途比較，不能只比較投影後的工程角色；cache 含高程投影時 SHALL 與目前實際 assignments 一致，否則重建投影。高程恢復 MUST NOT 繞過現有確認簽章：既有第二層 discriminator SHALL 保留，第一層及第二層 SHALL 納入高程規則版本與有效高程，舊無高程簽章不能直接視為新規則已確認；W* 重編或其他 facts 改變使完整 signature 不符時 SHALL 重新確認，即使來源高程可安全恢復。

共享一個來源 root 的 paired Beam SHALL 以既有 assembly key／axis slot 獨立保存及恢復；同來源多個自動 CornerBrace SHALL 只以可唯一驗證的既有 body evidence discriminator 區分，人工修補者使用原 repair_subject_key。雙路支撐 SHALL 各綁自身 Strut 來源，不以配對共用 G* 或 pair 順序綁值。本 change MUST NOT 設計切段 Strut／Waler 專用 discriminator；任何構件解析出相同高程 identity 皆 SHALL 套用通用身分碰撞保護，不採第一筆、序號、近似幾何或鄰近構件猜配。

排除的 subject SHALL 保留 dormant 值且不參與套用／完成檢查；同來源同角色同組還原時，SHALL 比較 dormant 值與該組最新成功批次歷史。有歷史且兩值不同時 SHALL 保留 dormant record 並標 requires_review，MUST NOT 自動採新組值或視舊值已有效；SHALL 阻止完成，直到使用者明確個別設定或勾選覆蓋。沒有組歷史或數值相同，且其他身分條件有效時 SHALL 可恢復原值。續作缺值、移組、來源／人工 subject 改變或無法證明唯一對應者 MUST 保留有效值未設定並顯示需重設；真正首次建立且無恢復問題者 SHALL 預設零。需重設者 SHALL 保持未設定，不得從組歷史、鄰近構件或相同代號補值；舊 record SHALL 留存供檢查而非直接刪除。

人工 replay key 改變／消失與無 key 的 session 限制 SHALL 保留，不以預設零解除。高程有效值及工程關係 SHALL 依「高程工程事實須納入確認簽章」重驗；組歷史及草稿不加入簽章。

changed-fingerprint 的原始來源幾何證明只 SHALL 用於復原身分配對，MUST NOT 視為相同 fingerprint 的高程恢復。備援配對的完整來源／用途及幾何規則見本 change 連接 spec「既有關係與預先計算結果也必須重驗」；舊高程、source bindings 與確認的安全狀態 SHALL 繼續依現有 changed-source 規則處理，不補零、不直接啟用舊關係。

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

### Requirement: 構件生命週期須避免遺失或錯誤繼承

建立新 Project SHALL 清除高程；manual／CAD 新增的正式構件 SHALL 初始為真實 0 mm；全新 DXF 匯入首次建立的適用構件亦 SHALL 預設零。載入／續作舊資料及不可靠來源恢復 MUST NOT 套用新建預設。同一正式 member 的一般幾何 update SHALL 保留既有高程；Main 明確 ID rename SHALL 在相同交易搬移該 member 的 metadata，非法或重複 ID SHALL 整次拒絕；delete SHALL 同時移除其引用，後續重用同 ID 的新構件 MUST NOT 繼承。row move SHALL 依 ID 保留高程。整表／單 row 替換、property setters、New／Load、DXF Replace／Append 等所有入口 SHALL 同步其已明確識別的 member／metadata，MUST NOT 依 row index 或相似幾何猜測身分。材料編輯、結果採用及其他無關 staged transaction SHALL 保留高程；原入口盤點見封存 add-member-center-elevations/design.md D5 W3，新建與恢復的差異見本 change design D1。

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

## REMOVED Requirements

### Requirement: 高程變更不影響確認簽章及既有確認

**Reason**: 高程現在具有工程用途，原簽章不能證明已依新規則確認。
**Migration**: 改用下列高程工程簽章；原決策紀錄保留，舊簽章不得自動升級。

## ADDED Requirements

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
