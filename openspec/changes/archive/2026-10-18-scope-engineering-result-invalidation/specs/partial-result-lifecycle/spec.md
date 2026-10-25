# 部分成果與整體狀態生命週期

## 閱讀導航

- **P0 現在必讀（3 項）**：「單支布局與整體判定分開」「缺失支撐不使其餘布局消失」「所有畫面及輸出使用同一成果狀態」。
- **P1 實作前閱讀**：來源與確認清單讀「支撐布局來源須逐支記錄且不得猜測」；快取／背景計算讀「有成果 effects 才使全部 Solver snapshot 失效」「兩類 runtime 快取只在接受成果 effects 後清空」「工程編輯與 Solver snapshot 建立須沿既有模態邊界序列化」；時間與保存讀最後一條及 ../project-schema-compatibility/spec.md。
- **P2 需要時再讀**：人工編輯見 ../support-editor-result-mutation/spec.md；圍令整體結論見 ../global-waler-result-adoption/spec.md。可先跳過搜尋演算法及同高程連接。

## Purpose

定義工程資訊修改後仍可使用的逐支成果，如何與已失效的分區工程檢核、全域搜尋結論分開呈現及保存，並確保快取、計算時間、背景求解與可見方案在同一生命週期下保持一致，避免部分成果被誤當完整解或被不必要清除。

## ADDED Requirements

### Requirement: 單支布局與整體判定分開

A＋A1 純改名僅原子轉移既有 ID 引用，SHALL 保留原 engineering／optimization applicability；同次其他欄位仍依實際 effects 判斷。系統 SHALL 分開表達單支已保存工程 verdict、成果涵蓋完整性、支撐跨構件檢核的適用性及整體搜尋結論的適用性。整體結論失效 MUST NOT 把未受影響單支改判 invalid，也 MUST NOT 保留「完整合法／搜尋穩定／目前最佳化選擇」等適用於舊輸入的宣稱。工程修改本身 MUST NOT 重新搜尋或補足缺失布局；原工程 verdict、score、diagnostics 若被保留為歷史資料 SHALL 明確標示原評估範圍，不當成目前整體判定。

#### Scenario: 工程與搜尋效果不同
- **WHEN** 只改 TargetJackRegions，完整布局仍存在且局部工程與跨支撐比較輸入均未變
- **THEN** SHALL 保留原工程判定與可適用的跨支撐檢核，只撤銷相依候選／搜尋結論，不宣稱原布局不合法

#### Scenario: 全部布局仍在但幾何比較改變
- **WHEN** 支撐平移／轉動沒有改變局部工程輸入，但改變分區比較 frame 或投影位置
- **THEN** SHALL 保留布局，撤銷舊跨支撐距離、全區 verdict 與依該輸入產生的搜尋結論；不顯示零距離或無相鄰關係代替未知

### Requirement: 缺失支撐不使其餘布局消失

一支或一個共同布局單位成果清除後，系統 SHALL 在原分區成果中保留其餘仍適用的逐支布局與可見性，列出目前分區成員中的缺失 IDs。沒有剩餘布局時 SHALL 移除空成果容器。其餘布局 SHALL 仍可預覽、統計與匯出；不得因部分失效而新增使用或匯出門檻。分區總分、全區材料比例評估、最小 Jack 距離及完整合法性 SHALL 不再作為目前完整分區結果顯示；缺失不等同工程不合法。沒有該支布局時 MUST NOT 將其左右剩餘布局自行接成新相鄰 pair。

Zoning 修改本身若沒有變更局部布局輸入，SHALL 保留並歸屬該支布局至目前分區，不改 pieces 或人工識別，原與新分區的整體範圍 SHALL 重新標記不適用；空 Zoning 的布局 SHALL 以未分區的保留成果呈現，不假裝完整分區解。

#### Scenario: S2 清除後保留 S1 與 S3
- **WHEN** Z1 目前成員 S1／S2／S3 中，只有 S2 普通支撐布局失效
- **THEN** SHALL 留下 S1／S3，顯示「缺少 S2 成果；原分區整體檢核不再適用」及搜尋狀態
- **AND** SHALL 不重驗或改寫兩者布局，不將 S1／S3 視為越過仍存在的 S2 而相鄰

#### Scenario: 只改 Zoning
- **WHEN** S1 從 Z1 改 Z2 或改為未分區，其局部工程及共同布局契約未變
- **THEN** SHALL 保留 S1 布局、人工來源與可見性，從舊成果歸屬移至目前分組；不保留錯誤舊分區引用，不自動補新區其餘布局


#### Scenario: S1 改派至已有完整結果的 Z2
- **WHEN** S1 由 Z1 改派至已有完整結果的 Z2，S1 局部布局輸入未變
- **THEN** SHALL 保留並移入 S1 布局與 visibility／來源，Z2 的 engineering／optimization applicability SHALL 標為不再適用，不沿用加入 S1 前的完整合法或最佳化宣稱；Z1 同樣按 membership effects 更新

### Requirement: 支撐布局來源須逐支記錄且不得猜測

系統 SHALL 為目前每個已保存的 physical Support 布局提供「自動產生」「人工修改」「來源未知」的來源投影。來源屬成果 Workflow metadata，與工程合法性、score、分區完整性及搜尋判定分開，MUST NOT 影響保留／清除資格或改變工程／材料政策。新 Support Solver 結果成功正式採用時 SHALL 將該次實際採用的各支布局標為自動產生；人工布局有實際變更並成功確認採用時 SHALL 僅將實際更新的 target／shared members 標為人工修改。標記描述目前布局最近一次正式產生／修改來源，不是永久的曾人工修改歷史。

既有來源在單純查看、取消、關閉、no-op、失敗、stale completion 或只更新衍生診斷時 MUST 保持不變。工程修改保留或搬移布局時 SHALL 保留其來源；明確 ID 改名 SHALL 只原子轉移來源 key、保留來源值，不視為新人工採用或新自動布局；來源欄位原缺省時仍缺省。清除布局時 SHALL 移除對應的 active 來源紀錄。來源缺少的舊布局 SHALL 投影為未知，MUST NOT 從布局、合法性、分數、diagnostics 或其他構件的來源推測。Open／Save／Save As MUST NOT 為此回填或升級舊來源；以後有可靠的正式採用事件時才能記錄該次來源。

#### Scenario: 新求解成功採用
- **WHEN** 新 Support 求解結果成功提交，包括相容候選 cache 命中後的正常求解採用
- **THEN** SHALL 將本次實際採用的布局逐支標為自動產生；失敗或 stale 結果不得改標目前來源

#### Scenario: 人工修改一支或 shared 單位
- **WHEN** 使用者確認有實際布局差異的 Support draft，正式更新 S1 或共同布局單位的 members
- **THEN** SHALL 僅將該次正式更新的各支標為人工修改，無關支撐原來源維持，不以 zone-level 標記取代逐支資訊

#### Scenario: 無來源的舊成果
- **WHEN** 載入相容的既有 Support 成果而沒有逐支來源 metadata
- **THEN** SHALL 保留原布局、verdict、時間及 dirty state，來源顯示未知，不猜成自動方案；單純保存亦不回填來源

#### Scenario: 布局搬移與清除
- **WHEN** S1 布局因 Zoning 改派而保留搬移，或因工程輸入改變而清除
- **THEN** 保留搬移 SHALL 原樣帶走該支來源；清除 SHALL 移除該來源 entry，不能留給其他構件使用

#### Scenario: 自動結果取代原人工布局
- **WHEN** 後續正常 Support 求解成功採用並依既有替換範圍取代原人工布局
- **THEN** SHALL 將新布局標為自動產生，不因該構件曾人工修改而永久維持人工標記

### Requirement: 所有畫面及輸出使用同一成果狀態

成果樹、逐支詳細資訊、diagnostics、材料摘要、主／獨立預覽及 Excel／DXF／圖片輸出 SHALL 從正式成果與同一生命週期狀態投影。清除方案 MUST NOT 殘留於可見性、人工 Editor、材料或預覽。保留方案的單支 verdict SHALL 沿用原值；整體失效標示 SHALL 與逐支不合法警告分開。既有逐構件唯一可見方案限制與工程 invalid 匯出規則 SHALL 維持；整體失效不新增匯出阻擋或把每支標紅。

#### Scenario: 保留的人工布局可輸出
- **WHEN** 分區只剩未受影響的可見人工布局
- **THEN** SHALL 按現有可見性產生材料及輸出，個別合法性不被整體失效覆寫；使用者在成果範圍資訊可辨認部分狀態

#### Scenario: 舊 diagnostics 與距離
- **WHEN** 原完整分區評估不再適用
- **THEN** SHALL 不把原最小距離、總分、完整 comparison evidence 或搜尋穩定訊息當成目前結果；如查看舊資料，SHALL 標成修改前歷史評估

### Requirement: 有成果 effects 才使全部 Solver snapshot 失效

工程修改有效、已接受，且實際清除 committed 方案或使已保存整體 engineering／optimization applicability 失效時，系統 SHALL 使全部 open／running Solver snapshots 失效，對全部 running executions 發出既有合作式取消；MUST NOT 依是否相依選擇性保留 snapshot。正式布局清除範圍仍 SHALL 按有效相依判斷，不因全取消而擴為全案清除。所有晚到 progress／completion／diagnostics／計算時間／dirty／memory／candidate cache 回寫 SHALL 沿現有 execution identity、stale completion disposition 與 mutation guard 拒絕，不恢復已清除成果。

SHALL 在所有可失敗 staging 完成後才設資格屏障，並在同一無 Tk callback／無 yield 的 adoption 邊界提交 prepared state，再發 token／listener 通知。通知例外 MUST NOT 中斷既定的其他取消通知、造成部分 Project 提交或恢復舊 operation 資格；SHALL 依既有 projection guard 處理已提交後的顯示錯誤。

沒有上述成果 effects 的修改（包括 Remark、純改名、no-op、取消、無效輸入及沒有既有成果可失效的修改）MUST NOT 取消或撤銷 Solver。純改名不算 applicability 失效。此保守 trigger SHALL 不被改為 scoped cancellation；工程編輯與 snapshot 建立 SHALL 按下述既有模態邊界序列化，不新增 live ID mapping，也不默許不相容的舊結果採用。

#### Scenario: 修改 W1 有成果 effects 時全部 Solver 失效
- **WHEN** 使用者接受 W1 修改，實際清除其成果或撤銷某整體判定，而 Z2 Support 也正在執行
- **THEN** SHALL 使全部 open snapshots stale，取消 W1／其他 Waler 及 Z2 的 running executions；無關 committed Z2 布局仍依相依規則保留

#### Scenario: 全取消後成功 callback 晚到
- **WHEN** snapshot 已失效，worker 之後回傳 valid 結果、diagnostics 或 cache updates
- **THEN** SHALL 丟棄其正式副作用，不補回成果，不更新時間、dirty 或兩類 cache

#### Scenario: 取消通知的 listener 失敗
- **WHEN** 有成果 effects 的交易完成資格屏障及正式提交，某個 listener 在取消通知期間拋出例外
- **THEN** SHALL 保留一致的新 Project／成果／cache state、全部舊快照仍不可採用，繼續其他既定通知並依 projection guard 處理顯示失敗，不回復舊資料或部分提交

#### Scenario: 純改名或 Remark
- **WHEN** 純改名只轉移同構件引用，或只改 Remark，沒有方案清除／applicability 失效
- **THEN** SHALL 不取消或撤銷任何 Solver，不彈成果清除確認

#### Scenario: 取消或無變更
- **WHEN** 修改取消、無效、no-op 或 staging 失敗
- **THEN** SHALL 保留全部 Solver operation 資格，不設定 cancellation token

### Requirement: 兩類 runtime 快取只在接受成果 effects 後清空

只有有效工程修改已接受且有 committed 成果清除／整體 applicability 失效 effects 時，系統 SHALL 同時清空全部 Support Phase1 candidate cache 與 Waler memory，MUST NOT 只清受影響 ID 或保留其他相容 entries。沒有這些成果 effects（包括純改名、Remark、no-op、取消及無既有成果可失效的修改）MUST NOT 清任一 cache。SHALL 沿既有 stale completion guard 阻止已取消 worker 補回 cache；本次 MUST NOT 為部分保留 cache 改搜尋 key、參數、scoring 或新增通用 cache broker。

#### Scenario: 有成果 effects 清空兩類快取
- **WHEN** 修改已接受且會移除 S1 方案或使 Z1／全域圍令整體判定失效
- **THEN** SHALL 清空兩類 cache，包括無關 ID 的 entries；仍有效 committed 布局不因清 cache 消失

#### Scenario: 無成果 effects 快取完全保留
- **WHEN** 純改名、Remark、no-op、取消或沒有 committed 成果 effects 的修改發生
- **THEN** SHALL 保留兩類 cache 原 key／原值，不以改名或沒有目前成果為由清空、逐項刪除、rekey 或建立 ID alias；正式成果仍按 A＋A1 轉移

#### Scenario: 改名後按既有 key 與候選投影求解
- **WHEN** 純改名完成且原 Dialog 已關閉，使用者以目前 ID 重新開啟 Solver
- **THEN** SHALL 建立目前輸入並按既有 key 查 cache；含舊 ID 的 Waler memory／required-joint entry 不經 alias 命中，普通 Support 若命中原無 ID 的 key，SHALL 沿既有 clone 路徑產生目前 support_id／material_spec／shared_layout_group 的候選，必要接點沿既有 refresh；不得因 raw cache 含舊 ID 而產出舊正式引用

### Requirement: 工程編輯與 Solver snapshot 建立須沿既有模態邊界序列化

三種 Main Solver 入口 SHALL 在資料驗證、builder 及 snapshot registration 前，先依既有提交語意完成待提交的表格、geometry／Strut detail 與高程編輯及必要的成果確認。取消、驗證失敗、待確認或重入時 SHALL 終止開啟，MUST NOT 建立新 snapshot 或 worker。Jack／RequiredJoints 明確套用的完整 draft MUST NOT 因開啟 Solver 而被靜默套用。SHALL 保留既有模態視窗及 running close policy，不新增計算中返回 Main 修改的功能。

preflight 完成後 SHALL 僅以目前正式資料建立 snapshot；重複 FocusOut SHALL 依同一 request identity／editor baseline 成為 no-op。Solver 模態期間若內部晚到 callback 仍提出另一筆會改 Solver inputs 或 member ID、但沒有成果 effects 的修改，SHALL 在修改驗證邊界拒絕該次提交，保留 draft 及原正式資料、成果、cache、dirty 與 operation；待視窗關閉後由使用者重新提交。MUST NOT 以取消 worker、清 cache 或 rebind snapshot 作替代。有成果 effects 的合法已接受交易仍 SHALL 遵守本 capability 全取消規則；CAD mutation SHALL 維持其既有獨立政策。

#### Scenario: 逐格改名後立即開啟 Solver
- **WHEN** S1→S1A 尚待失焦提交，使用者啟動 Solver
- **THEN** SHALL 先完成 A＋A1 原子改名，再以 S1A 建立輸入／handle；後續重複 FocusOut 不再次提交，成果與兩類 cache 按純改名政策保留

#### Scenario: 工程修改確認取消時不開啟 Solver
- **WHEN** 開啟 Solver 前的編輯完成流程需要成果確認，而使用者取消
- **THEN** SHALL 保留原正式資料及成果，維持未提交編輯，不建立新 snapshot／worker，不清 cache

#### Scenario: 沒有成果時仍先提交工程輸入
- **WHEN** 沒有 committed 成果，使用者修改長度後立即開啟 Solver
- **THEN** SHALL 先提交修改，再建立新長度的 snapshot，不建立舊長度 worker，不因沒有成果而取消 Solver 或清 cache

#### Scenario: 模態期間晚到的另一筆改名
- **WHEN** Solver 已持有 snapshot，內部晚到 callback 提出另一筆無成果 effects 的 ID 改名或有效輸入變更
- **THEN** SHALL 拒絕該次提交、保留 draft 與全部正式 state，不彈成果清除確認、不取消 Solver、不清 cache，不以舊結果回寫已改名的資料；視窗關閉後才可重新提交該修改

### Requirement: 修改與保存不偽造計算時間

工程資訊修改、失效確認、狀態降級、Save／Open 及 UI refresh MUST NOT 將現在時間填成新的 Solver 計算時間。仍有成果時 SHALL 保留原 last_calculated_time 並清楚視為最近一次計算記錄，不代表全部現存輸入已求解；全部成果清除時 SHALL 清為無計算時間。缺少原時間時 SHALL 維持缺值，不在序列化時補現在時間。後續實際成功的求解或既有人工布局 changed commit SHALL 沿其既有時間政策更新。

#### Scenario: 部分失效後保存重開
- **WHEN** 清除部分方案後儲存並重新開啟
- **THEN** SHALL 保留原最近計算時間及部分／失效狀態，不改成修改、儲存或開啟時間，不復活已清除成果
