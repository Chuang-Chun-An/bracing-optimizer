# 分區高程來源與輔助設定保存

## 閱讀導航

- **P0 現在必讀（2 項）**：「實際高程須有唯一來源並與批次歷史分開」「完成匯入與 Project 保存須保留所有適用值」。
- **P1 實作前閱讀**：「選用高程資料須完整驗證並保留舊檔缺值」「構件生命週期須避免遺失或錯誤繼承」；來源恢復沿本檔 其餘 requirements。
- **P2 需要時再讀**：[格式相容](../project-schema-compatibility/spec.md)、原 source replay／碰撞規格；可先跳過匯出及 Solver 搜尋。
- **分類**：真相來源／身分／原子保存為資料契約，不改幾何容差或 Solver policy。

## Purpose

定義使用者設定的構件中心高程如何在 Review 暫停、重新辨識、來源重新連結、完成匯入及 Project 保存重開之間延續，使個別例外不因畫面重建或編號改變而遺失，並讓缺少高程的既有合法 Project 維持可讀。

## Requirements

### Requirement: 實際高程須有唯一來源並與批次歷史分開

v2 一般構件的權威高程 SHALL 是其唯一分區值，托梁的權威高程 SHALL 是其獨立設定值；未指派或來源未設定即未設定，不讀歷史批次值或殘留個別值 fallback。既有三類 Project 高程 map、Review elevation context 及限制來源內高程 SHALL 僅作同次交易產生且可驗證的解析投影，不接受獨立寫入。所有 consumers SHALL 使用共同有效解析語意，保存時須驗證投影一致性，不以舊 snapshot 覆寫。

Live Review 設定由 Review 擁有；完成匯入後 Project SHALL 擁有全部正式設定，含輔助構件身分及型式／高程，不以 completed DXF state 作目前真相。legacy／v1 未轉換前仍以原個別實際值為準，組歷史只回填舊介面，不自動繼承。舊值不得因新程式載入被零或歷史組值覆蓋。

#### Scenario: Main 高程不被歷史蓋回
- **WHEN** Main 已將 A 區或 Beam1 改高程並保存重開，completed Review 仍有舊值
- **THEN** SHALL 使用 Project 現設定，衍生投影與之相符，不搬回舊值

#### Scenario: 同一構件兩份值衝突
- **WHEN** v2 A 區高程 -3500 mm，但保存的 S1 投影或來源高程 -3700 mm
- **THEN** SHALL 在採用／保存前整筆拒絕漂移，不任選某份資料或靜默丟投影

#### Scenario: 個別修改與批次歷史不同
- **WHEN** 尚未轉換的舊模式已保存組歷史 -3.500 m、個別支撐 -3.700 m
- **THEN** SHALL 恢復個別 -3.700，組歷史保持 -3.500，不因開啟／續作蓋回；v2 明確轉換後改由分區來源解析

#### Scenario: 完成後修改不被舊快照蓋回
- **WHEN** Main 透過 v2 分區或舊模式個別入口修改 Waler 高程，保存再開啟
- **THEN** SHALL 取得 Project 當前模式的正式值，不由 completed DXF 歷史覆蓋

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

v2 正式匯入 SHALL 使用同一次構件 ID／來源身分 mapping 轉移四類分區歸屬、托梁獨立設定、輔助清冊及各必要衍生高程；不得用顯示 ID、座標、名稱或順序重猜。附加保留既有值並重映新增身分；取代只淘汰被取代的正式設定及投影。Review 暫停、Save／Save As／Load SHALL 保存未完成設定及可靠來源歸屬，無 replay key 或碰撞資料沿原不保存保護；不因新設定清冊豁免。

托梁／角撐完成後 SHALL 由 Project 最小設定清冊承接，既有 DXF snapshot 留作歷史，Main 可改設定但不回開 completed Review。單一 Project 只完成一次 DXF 匯入，不新增第二次匯入或跨批歷史。舊模式原實際高程與本次 DXF state 保存能力維持，不自動轉換。

#### Scenario: 輔助設定往返
- **WHEN** Beam1 關聯兩區、CornerBrace1 歸屬 A，完成匯入後保存並重開
- **THEN** SHALL 恢復唯一身分及設定，Main 可編輯，關聯清單由當前工程事實重建而非手動分區副本

#### Scenario: 附加重新編號與取代
- **WHEN** 新 Review ID 與 Project 撞號，或執行首次取代
- **THEN** SHALL 依同次 mapping 保留／淘汰正確資料，不將新值覆蓋同名舊構件，不再啟動第二次 DXF 匯入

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
- **WHEN** v2 完成唯一一次 DXF 匯入並保存重開，含可靠托梁／角撐來源
- **THEN** SHALL 由 Project 輔助身分與新設定恢復並在同窗可維護，DXF state 留作歷史；未轉換舊模式仍保留原 DXF state 資料與入口範圍

### Requirement: 選用高程資料須完整驗證並保留舊檔缺值

舊格式或未轉換模式缺少高程資料 SHALL 仍可在其餘結構驗證通過後開啟，保持未設定、不補零、不猜值、不因顯示 dirty。已存在高程區塊的格式版本、值與引用 SHALL 完整驗證，非法型別／未知版本／無效 ID 整筆拒絕，不能丟區塊後繼續。

v2 SHALL 容許合法未設定的分區／托梁高程並允許保存，但不容許錯誤引用／角色／投影；三類 row shape 不因高程新增必要欄位。新格式設定與輔助資料的版本需求依相容規格。Open／Save 不執行工程驗證或搜尋，不能把舊成果標成已依新高程驗證。

#### Scenario: 未完成 v2 與損壞不同
- **WHEN** v2 分區高程為合法未設定值，另一檔案卻有 float／bool 高程或未知 member reference
- **THEN** 前者 SHALL 可保存／載入並待設定，後者整筆拒絕，兩者都不補零或重算

#### Scenario: 沒有高程的合法 Project
- **WHEN** Project 沒有高程區塊，但其餘內容通過現行驗證
- **THEN** 系統 SHALL 成功開啟並顯示未設定，原 rows／results SHALL 不被補建或重算

#### Scenario: 損壞區塊不是未設定
- **WHEN** 已提供區塊含未知版本、bool／float／非有限值或不存在的正式 member ID
- **THEN** 系統 SHALL 拒絕整筆載入，保留目前 Project、results、DXF state、path 與 dirty

### Requirement: 構件生命週期須避免遺失或錯誤繼承

新 Project SHALL 清除原設定／高程，v2 manual／CAD／全新 DXF 新建一般構件 SHALL 未分區且高程未設定，明確取代新模式的新建預設零；舊模式仍維持原新建零與舊載入／續作不補零的區別。幾何更新 SHALL 保留同身分歸屬／高程，row move 依 ID 同步，不依 row index 或相似幾何繼承。整表／單筆替換、property setters、New／Load、DXF Replace／Append 及 staged transaction SHALL 同步可證明的 member mapping，不能藉替換自動清洗引用。

重新命名 SHALL 原子同步 typed 歸屬、輔助引用、來源投影及既有結果身分，非法／重複 ID 整次拒絕；刪除沿原明確交易解除設定引用與衍生記錄，不能留下未知引用。重用相同顯示 ID 不繼承舊 metadata，v2 仍未設定，舊模式按原新建預設。單純移出分區不等於刪除構件或來源。仍被引用的分區／型式不可單獨刪除；同次先解除／改派才可刪。空區與未用型式可保留。材料定義、各種 Solver／人工成果採用、Save As／純 refresh 等無關交易 SHALL 保留完整設定與高程，不重建或清空 input metadata。

Review 相同來源 replay、changed-content 恢復、人工排除／還原 SHALL 沿既有身分證明及 requires_review 規則，分區設定不取消恢復確認。新辨識來源不得只因顯示編號相同繼承舊歸屬。若存在正式切割子構件身分，SHALL 使用實際子身分，不把共有 handle 當相同構件；切割／取消設定遷移依該功能自己的既定契約，不在本案新增切割。

#### Scenario: 移出與刪除不同
- **WHEN** W1 移出 A 區，之後使用既有明確操作刪除 W1
- **THEN** 移出 SHALL 保留 W1／來源並待設定；刪除才原子解除正式引用，兩者都不遺留非法高程 map

#### Scenario: 來源同名不繼承
- **WHEN** 不同來源新構件顯示與原構件相同編號
- **THEN** SHALL 不取得原分區或托梁設定，舊來源依原恢復流程待處理

#### Scenario: 改名、排序與無關結果採用
- **WHEN** 已分區構件合法改 ID、移動 row，之後採用自動／人工結果或 Save As
- **THEN** 設定／高程 SHALL 跟隨同身分並保留，非法改號不部分搬移；結果採用不修改輸入高程

#### Scenario: Main 修改正式 ID
- **WHEN** 使用者將一個已設高程的正式 member ID 合法改名，隨後保存重開
- **THEN** 原高程 SHALL 跟隨同一 member 到新 ID，舊 ID map entry SHALL 不殘留
- **AND** 非法或重複 ID rename SHALL 保留原 row／metadata，不部分搬移

#### Scenario: 表格移動與明確替換
- **WHEN** Waler／Strut／Brace rows 移動順序，或由已提供明確身分 mapping 的 replace_table／replace_row 交易更新
- **THEN** 高程 SHALL 依已知 member 身分同步，不依目前列序繼承；無法驗證的引用不得藉替換自動清洗

#### Scenario: CAD 更新與新增
- **WHEN** CAD 更新同一支支撐平面端點，之後新增另一支
- **THEN** 原支撐 SHALL 保留其設定／高程；v2 新支撐未分區且高程未設定，舊模式沿原新建零，不從 CAD Z 或鄰支補值

#### Scenario: 刪除後重用代號
- **WHEN** 已設高程的構件刪除後，新構件使用相同顯示 ID
- **THEN** SHALL 不繼承舊身分／metadata；v2 新構件未分區且高程未設定，舊模式按原新建預設

#### Scenario: 無關 transaction 保留資料
- **WHEN** Material Spec staging、Solver result adoption、Save As 或 UI refresh 成功
- **THEN** 既有高程 SHALL 深度相等，失敗時亦不得留下部分新 metadata

#### Scenario: 各種 Solver 結果採用不改工程高程
- **WHEN** 單一支撐、單一圍令、全域圍令 Solver 結果被採用，或支撐／圍令人工結果方案被採用
- **THEN** 三類 input rows／IDs 及工程高程 SHALL 保留，結果更新不得重建或清空高程 metadata

#### Scenario: 舊缺值與真正新建分開
- **WHEN** 載入舊缺高程 Project 後新增 Strut，或明確轉換 v2 後再新增
- **THEN** 舊缺值 SHALL 不補零；未轉換模式新建沿原預設，v2 新建未分區且未設定，不讓 defaults 填滿舊表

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
