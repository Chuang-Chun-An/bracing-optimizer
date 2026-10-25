# DXF Waler Level Groups Specification

## 閱讀導航

- **P0 現在必讀（3 項）**：「圍令用途必須區分同一支撐層內的兩組」、「兩組必須共用既有辨識與材料規則」、「不同組的來源不得被去重合併」；不同高程的平面重疊分別保留；同高程仍須通過原幾何及工程檢核。
- **P1 實作前閱讀**：其餘六項 Requirements，依修改範圍閱讀圍令編號、案例預設、Review 清單、來源生命週期、Review state 合法用途值及正式 Project／Solver 契約。
- **P2 需要時再讀／條件式閱讀**：[HATCH RC](../dxf-rc-waler-hatch-recognition/spec.md) 的材料優先序與人工覆寫、[overlap diagnostics](../dxf-waler-overlap-diagnostics/spec.md) 的 competition；Preview 顯示與命中見 [layer visibility](../dxf-review-layer-visibility/spec.md)。
- **可先跳過**：Jack、Solver 搜尋及主畫面分組；同高程必要條件見 `../member-elevation-connections/spec.md`，組別本身不代表高程。

## Purpose

定義 DXF 匯入如何將同一開挖支撐層內上下排列的圍令保存為第一層與第二層兩組，讓使用者能指定來源、按組檢查並在暫停續作後保持分類，同時沿用既有材料與工程辨識契約，不將組別當成數值高程或新的連接條件。

術語：source usage／來源用途為 `waler`／`waler_secondary`；engineering role／工程角色兩者均為 `waler`；Waler group／圍令組別為第一層／第二層；Preview display item／顯示項目以 `waler`／`waler_secondary` 為兩個獨立 keys。九項是顯示項目數量，不是工程角色數量。

## Requirements

### Requirement: 圍令用途必須區分同一支撐層內的兩組

DXF 圖層用途選單 SHALL 提供「圍令（第一層）」及「圍令（第二層）」，並以第一層接續原本的「圍令」用途。每個來源圖層 SHALL 只有一個指定用途；同一組 SHALL 允許指定多個圖層。兩組都 SHALL 表示 Waler 工程構件，且組別 MUST NOT 表示 RC／鋼材、開挖支撐樓層、數值高程或既定的連接對象。

使用者 SHALL 能只指定第一層、只指定第二層或同時指定兩組。原有「需要圍令來源」的檢查 SHALL 使用兩組的聯集，MUST NOT 因第一層空白而拒絕已指定第二層的輸入。其他既有必要角色與完成條件 SHALL 保持不變。

#### Scenario: 同時指定兩組
- **WHEN** 使用者將不同 DXF 圖層分別指定為第一層與第二層
- **THEN** 系統 SHALL 將兩者都納入 Waler 辨識
- **AND** SHALL 保留各來源的指定組別，不依材料、圖層名稱或構件 ID 重分組

#### Scenario: 只使用第二層
- **WHEN** 使用者只指定第二層圍令來源，且其餘既有必要角色已指定
- **THEN** 系統 SHALL 通過圍令來源的必要性檢查
- **AND** MUST NOT 要求另選第一層或將第二層自動改為第一層

#### Scenario: 同組有多個來源圖層
- **WHEN** 兩個不同來源圖層都被指定為第二層
- **THEN** 兩者 SHALL 同屬第二層，並各自保持來源追溯
- **AND** 系統 MUST NOT 由圖層數量推導第三組或新的高程

### Requirement: 兩組必須共用既有辨識與材料規則

兩組 SHALL 使用既有一般 Waler 與 HATCH Waler 的對應辨識流程、完整來源範圍、寬度與 contact-face 語意。相同來源在第一層或第二層辨識時，除了組別及其顯示投影外，其來源幾何、材料自動判定與同一工程 context 下的辨識結果 SHALL 等價。既有來源專屬寬度限制、容差、拓撲補足與 blocking 行為 MUST NOT 因組別變更而放寬或收緊。

有效 HATCH SHALL 在任一組自動判定為 RC，並優先於自動寬度材料配對；非 HATCH SHALL 沿用既有材料判定。使用者 SHALL 可在既有 STEP4 材料操作中覆寫任一組的自動結果，且其保存與重播 SHALL 沿用既有驗證契約。系統 MUST NOT 依組別設定材料、鎖定材料或限制 Strut／Brace 的材料連接種類。

#### Scenario: 第二層 HATCH 維持 RC
- **WHEN** 一個有效 HATCH 來源圖層指定為第二層，且其寬度同時可匹配鋼材
- **THEN** 自動材料 SHALL 仍為 RC，且來源 SHALL 可追溯至 HATCH
- **AND** 既有等價外框 suppression SHALL 只在原有來源範圍內作用

#### Scenario: 同組可混合材料
- **WHEN** 第一層或第二層同時包含可辨識的 RC HATCH 與一般鋼圍令來源
- **THEN** 系統 SHALL 分別沿用來源對應的材料規則
- **AND** MUST NOT 將整組強制變成單一材料

#### Scenario: 人工修改第二層材料
- **WHEN** 使用者將第二層一支圍令的自動 RC 改為合法的其他材料
- **THEN** 系統 SHALL 依既有人工材料流程採用及重驗
- **AND** 原來源的第二層組別 SHALL 保持不變

#### Scenario: 分組不改變幾何門檻
- **WHEN** 某來源因原有寬度、無效拓撲或 contact-face 證據不足而無法形成正式圍令
- **THEN** 只把來源改指定到另一組 MUST NOT 使其通過既有幾何條件
- **AND** 系統 SHALL 保留對應的 unresolved／blocking 行為

### Requirement: 不同組的來源不得被去重合併

不同組、不同來源的圍令 SHALL 保留為各自候選／正式構件或待修項目，即使平面軸線／外框在原 duplicate 容差內等價，MUST NOT 因去重合併來源或遺失一組。每支圍令 SHALL 使用共同且唯一的 Waler 識別碼，組別 MUST NOT 由識別碼推定。同組、同有效高程的重複來源 SHALL 繼續依既有規則處理，HATCH 與其合法等價 boundary evidence 語意 SHALL 保持；不同高程 SHALL 另依來源保護規則隔離。

所有會消除、吸收、替代或合併 source identity 的 destructive consolidation SHALL 同時遵守 Waler group 及有效高程邊界，包含 HATCH boundary suppression、connected LINE merge、outline／centerline／rail consolidation、envelope／topology 收斂與一般候選去重。原 source／root／layer scope MUST NOT 放寬；不能只保護最後去重。共同 extraction、geometry normalization 及不遺失來源的純計算 SHALL 可共用；來源自身非法／排除／無 model 的 rejection 與 diagnostics SHALL 維持。

合併各組工程 collection 後，duplicate、重大 overlap、terminal competition、contact-face、Strut／Brace finalization SHALL 先使用同高程必要條件，再執行原幾何／唯一性規則。分組本身 MUST NOT 豁免工程檢核或選定 winner；不同高程對象 MUST NOT 彼此製造工程 duplicate／overlap／competition blocker。缺高程 MUST NOT 猜成同高程或零；高程完整與既有適用 gates 均須通過才能匯入。

說明 SHALL 區分「來源已分別保留」與「是否通過同高程及原幾何規則」，不再宣稱未提供高程隔離，亦 MUST NOT 保證填高程就必然合法。當前仍適用的 diagnostic code、severity、identity 與 blocking SHALL 維持；關係改變的過時問題 SHALL 重新建立，不以隱藏畫面取代重驗。

#### Scenario: 平面等價但分屬兩組
- **WHEN** 兩個獨立來源平面軸線等價，分屬第一／第二層
- **THEN** SHALL 保留兩來源與組別；不同高程不互相阻擋，同高程仍執行原重複／重疊／連接檢查

#### Scenario: 同組去重維持原行為
- **WHEN** 同組同高程有原有等價外框／中心線
- **THEN** SHALL 沿原來源範圍合併與保存 provenance，組別保持，不把同一 boundary evidence 造為新構件

#### Scenario: 平面完全重疊的兩組可保留但既有 blocker 仍有效
- **WHEN** 兩組圍令 XY 完全重疊，但有效高程不同
- **THEN** SHALL 保留兩組來源、identity、組別，讓支撐／斜撐各只在自身高程找合法候選
- **AND** MUST NOT 跨組去重或保留僅由另一平面造成的工程 blockers；其他既有 blockers 仍可阻止完成

#### Scenario: 跨組等價 HATCH 不 suppression 另一組來源
- **WHEN** 第一層 LINE／outline 與第二層 HATCH 平面等價
- **THEN** HATCH SHALL 保持原 RC 自動判定，只在同組同高程且原來源 scope 合格時 suppression；第一層來源保持可追溯
- **AND** 同高程兩組仍 SHALL 接受原 duplicate／competition 驗證，不以組別豁免

#### Scenario: 組內 LINE 與外框整合不得取用另一組證據
- **WHEN** 多組／多高程 LINE endpoints 相接或 rails／outline 等價
- **THEN** destructive merge SHALL 僅使用同組同高程且原 source／root／layer scope 允許的證據，各獨立來源可追溯

#### Scenario: 同組 HATCH boundary evidence 維持原有 suppression
- **WHEN** 同組同高程存在原規則認定的 HATCH 及等價 LINE／POLYLINE boundary，包含原會 claim evidence 的 failed／ambiguous／excluded HATCH
- **THEN** SHALL 沿原 source-local suppression 與 immutable provenance，不造額外正式／unresolved Waler，也不擴至其他組／高程

#### Scenario: 不以組別解除競爭
- **WHEN** terminal 對兩組同高程圍令皆有原規則認定的等價合法候選
- **THEN** SHALL 保留原 ambiguity／blocking，不依第一層優先、材料、清單或 Preview 選 winner

### Requirement: 圍令編號必須先第一層再第二層

W* lifecycle SHALL 維持現行契約：來源辨識／eligibility／組內整合後仍保留、並經原有接觸面處理而即將 materialize 為 Waler model 的 collection，才是編號對象；系統 SHALL 在既有 model 建立／enumeration 時配置共同且唯一的 `W1、W2、W3…`，MUST NOT 在 raw source／暫存候選階段預占號碼，亦 MUST NOT 改為只在 can_import 或 formal contact face 通過後才配置。

此 collection SHALL 先第一層再第二層，各組內保留現行排序。N SHALL 明確等於其中第一層可 materialize 物件的數量，包含仍保留的 provisional／帶 blocking diagnostics 的 Waler models；第一層 SHALL 使用 W1 至 WN，第二層 SHALL 自 W(N+1) 接續。candidate=None、rejected／failed／excluded 而未留下 Waler model 的來源及被同組整合吸收的非代表來源 SHALL 不取得獨立 W*，不計入 N；source-only unresolved SHALL 使用既有待修來源顯示與 source identity。N = 0 時第二層 SHALL 從 W1 開始。系統 MUST NOT 各組重編 W1 或因後續 blocker 釋出重排既有 model 號碼。

穩定性 SHALL 以現行排序後的 ordered candidate facts 為準，包含既有同鍵次序；當該 facts 不變，或只改跨組輸入交錯而各組 ordered facts 不變時，W* mapping SHALL 穩定。Review rows 的呈現次序改變 SHALL 不重新編號。本 change MUST NOT 擴大為任意 raw entity／layer 排列均有永久 ID 的保證，亦 MUST NOT 為此新增幾何 tie-break 或重構現行 ID lifecycle。

組別 SHALL 仍由來源用途決定，MUST NOT 由編號反推。canonical source identity SHALL 沿用工程 role＋normalized 完整 source handles；ReviewItem identity SHALL 保留現有 recognized member key／source-only key 的責任，不作永久來源替代；W* SHALL 是當次 model/display ID 與 connection reference。新增、刪除、排除或改組後，人工決策 SHALL 按 source identity 匹配重驗、confirmation SHALL 依當前完整 signature 重驗而失效者變未確認、connection reference SHALL 依當次來源關係及 ID map 重建。MUST NOT 因編號變動將舊決策／確認／連接套給另一來源，亦 MUST NOT 為保留確認而抹除現行 signature 內的 Waler ID。只有原第一層來源時 SHALL 保持既有編號結果。

完成匯入時 SHALL 按此候選順序使用既有 Project ID 分配契約。Append SHALL 保留已存在的 Project rows 及 IDs，新匯入第一層先分配可用 ID，之後才分配新匯入第二層；MUST NOT 為使全案分組連續而重編既有 Project。

#### Scenario: 第一層編完後第二層接續
- **WHEN** 辨識結果包含三支第一層及兩支第二層圍令，即使兩組在既有平面排序上交錯
- **THEN** 第一層 SHALL 使用 W1、W2、W3，第二層 SHALL 使用 W4、W5
- **AND** 兩組各自內部的來源順序 SHALL 遵守既有排序規則

#### Scenario: 只有第二層仍從 W1 開始
- **WHEN** 結果沒有第一層，而有兩支第二層圍令
- **THEN** 第二層 SHALL 使用 W1、W2，不保留空的第一層號碼區間

#### Scenario: 第一層 model 與無 model unresolved source 的占號邊界
- **WHEN** 第一層有一支具 formal contact face 的 Waler model 與一個 failed／rejected、沒有 Waler model 的 unresolved source，第二層有一支 Waler model
- **THEN** 兩個 models SHALL 分別為 W1 與 W2，unresolved source SHALL 以既有待修來源 identity 呈現且 member_id 為空
- **AND** 第二層 MUST NOT 因該 source 預占號碼而從 W3 開始，原有 blocker SHALL 仍可阻止匯入

#### Scenario: 第一層 provisional 或 blocking model 仍占號
- **WHEN** 第一層有一支 formal-contact-face model 及一支仍存在但 provisional／blocking 的 model，第二層有一支 model
- **THEN** 第一層兩個 models SHALL 占用 W1、W2，第二層 SHALL 為 W3
- **AND** 即使 can_import 為 false 也 MUST NOT 取消 provisional／blocking model 的 W* 或把其號碼改給第二層

#### Scenario: 第一層只有未形成 model 的來源
- **WHEN** 第一層來源全部 failed／rejected／excluded 且沒有保留可 materialize 的物件，第二層有一支 model
- **THEN** N SHALL 為 0，第二層 SHALL 配置 W1，第一層來源依既有待修／排除契約保留可追溯資料

#### Scenario: 呈現與輸入交錯改變但 deterministic facts 不變
- **WHEN** Review rows 或跨組 source 輸入交錯改變，但各組經現行排序所得的 ordered candidate facts（含原有同鍵次序）不變
- **THEN** 分組排序後的 source-to-W* mapping SHALL 相同
- **AND** 系統 MUST NOT 以畫面 row 次序重新配置 W* 或改變工程判定

#### Scenario: 全部第一層沿用現行編號基線
- **WHEN** 原案例全部來源均為第一層，且其現行 ordered candidates 及 source facts 不變
- **THEN** W*、source-to-model mapping 及合法 Project rows SHALL 與未新增組別前的基線等價

#### Scenario: 第一層新增來源後安全重建引用
- **WHEN** 第一層增加一支來源後重新辨識，造成第二層顯示 ID 往後移
- **THEN** 系統 SHALL 以 source identity 重驗人工決策及重建連接引用
- **AND** MUST NOT 將原編號的決策或引用直接套給現在佔用該編號的另一來源
- **AND** confirmation signature 因目前 Waler ID 或其他 facts 改變而不相符時 SHALL 失效，不自動繼承確認

#### Scenario: Append 不重編既有專案
- **WHEN** Project 已有 Waler rows，且使用者 Append 同時包含兩組圍令的合法結果
- **THEN** 既有 Project IDs SHALL 保持不變，新增 rows SHALL 依第一層在先、第二層在後的順序分配未使用 ID
- **AND** 分配仍 SHALL 符合既有 ID collision avoidance 契約

### Requirement: 既有用途與案例預設必須延續為第一層

既有已保存的 Waler 圖層分類值及既有單一圍令來源入口 SHALL 保持第一層語意。Y1A、Y29 與 Y05 預設中原本指定為圍令的全部圖層 SHALL 改以第一層標籤呈現；Y29 的測試圖與第一層圖面預設 SHALL 同樣適用。其餘預設用途 MUST NOT 改變，第二層 MUST NOT 由材料、檔名中的「第一層」文字或新啟發式自動指定。

合法已保存的來源分類 SHALL 繼續優先於案例預設；未知檔案 SHALL 沿用原本的安全預設行為，不得因本功能套用其他案例的圖層對照。

#### Scenario: 四份案例映射均延續第一層
- **WHEN** 使用者首次開啟 Y1A、Y29_test、y29第一層或 Y05 對應案例圖面
- **THEN** 該案例原本全部圍令預設 SHALL 顯示為第一層，其他用途 SHALL 維持原值
- **AND** MUST NOT 預先將其中 RC 或特定鋼材圖層放入第二層

#### Scenario: 舊 Review 不會變成忽略來源
- **WHEN** 舊 Review 保存了原有 Waler 圖層分類
- **THEN** 恢復後 SHALL 顯示為第一層並繼續參與原 Waler 辨識
- **AND** MUST NOT 因沒有新的第二層資料而忽略來源、改寫 Project rows 或清除人工決策

#### Scenario: 保存的第二層優先於案例預設
- **WHEN** 使用者已將案例預設的某圍令圖層改為第二層並保存 Review
- **THEN** 續作 SHALL 使用第二層，不以該案例第一層預設覆蓋

### Requirement: Review 清單必須提供組別檢視

Review 構件／來源清單 SHALL 直接呈現等同原「全部構件」檢視的完整內容。系統 MUST NOT 提供「全部構件／全部圍令／圍令（第一層）／圍令（第二層）」清單篩選下拉選單、替代的構件清單篩選入口或保留其占位列，亦 MUST NOT 依圍令組別或角色縮小清單。原有角色分類、分類及項目順序、數量摘要、狀態圖示、確認標記與選取操作 SHALL 維持原「全部構件」行為；既有分類節點的展開／收合操作 SHALL 保留。

系統 SHALL 在相應清單列與選取明細中持續呈現圍令組別。正式與尚未形成正式圍令的待修來源 SHALL 都保留依已指定來源圖層判定的組別，並可直接從完整清單選取及定位。若一筆來源診斷涉及兩組，系統 SHALL 保留原可定位入口並明示涉及多組，MUST NOT 任選一組、複製 canonical problem 或為每個組別增造清單項目。

已排除來源 SHALL 繼續依既有「已排除來源」分類列出，不受圍令組別或角色的清單篩選限制，且 MUST NOT 因完整清單顯示而被恢復為正式構件。移除篩選 SHALL 保留合法的正式選取 identity 與既有選取後的明細、預覽定位及操作行為；對仍存在的選取項目，正常刷新 SHALL 維持原選取，不自動改選其他組別。

完整清單與 Preview 顯示控制 SHALL 相互獨立。Preview 的角色、圍令第一／第二層、原始外框與高程控制，以及問題總表等級篩選 SHALL 保持既有行為；切換 Preview 控制 MUST NOT 因本 change 縮小或重建構件清單。系統 MUST NOT 因移除清單篩選改寫 canonical ReviewItems、問題數量、最高等級、確認、完成資格、來源排除或正式 selection identity。問題總表 SHALL 繼續提供所有問題的入口。

新開啟與暫停後續作的 Review SHALL 均直接提供完整構件清單，不要求使用者選擇「全部構件」。既有圍令來源分類、人工決策與確認 SHALL 沿原生命週期保存及重驗；移除 UI 篩選 MUST NOT 新增保存欄位、版本變更或資料轉換。

#### Scenario: 直接呈現完整構件清單
- **WHEN** 使用者進入同時包含第一層與第二層圍令及其他角色的 Review
- **THEN** 構件檢核 SHALL 直接列出原「全部構件」下的角色分類及項目，不提供清單篩選控制或占位列
- **AND** 原有分類順序、項目順序、數量摘要、狀態圖示及確認標記 SHALL 保持，兩組圍令 SHALL 同時可供選取

#### Scenario: 第二層待修來源仍可找到
- **WHEN** 第二層圖層的來源辨識失敗而沒有正式 Waler member
- **THEN** 完整清單 SHALL 仍包含其待修來源並可定位既有錯誤，清單列與明細 SHALL 保持第二層組別資訊
- **AND** MUST NOT 因缺少正式構件而將該來源放入第一層或從清單移除

#### Scenario: 跨組診斷在兩組均可定位
- **WHEN** 一筆既有問題同時引用第一層及第二層圍令來源
- **THEN** 使用者 SHALL 能透過既有構件／待修來源或問題入口定位該診斷，並看到涉及多組的說明
- **AND** canonical problem 數量、既有清單項目 identity 與 blocking truth SHALL 維持，不按組別複製問題或項目

#### Scenario: 已排除來源保持排除狀態且可查詢
- **WHEN** Review 包含不同組別或非圍令角色的已排除來源
- **THEN** 完整清單 SHALL 依既有「已排除來源」分類呈現這些來源，並沿用原選取與復原入口
- **AND** MUST NOT 將已排除來源混入一般角色的有效構件項目或自動復原

#### Scenario: 清單刷新保留現有選取
- **WHEN** 使用者選取任一仍存在的正式構件或待修來源，之後執行正常清單刷新
- **THEN** 其正式選取 identity SHALL 保持，並沿用原明細與 Preview 定位行為
- **AND** MUST NOT 因移除分組篩選而自動改選另一支構件或另一組來源

#### Scenario: 清單篩選不控制預覽或完成資格
- **WHEN** 使用者隱藏第二層 Preview、切換高程或切換問題總表的等級篩選
- **THEN** 各控制 SHALL 繼續執行原有顯示／問題查詢行為，構件清單 SHALL 仍提供原「全部構件」的完整內容
- **AND** 第二層若有 blocking problem，Review SHALL 仍受阻擋，不因顯示控制改變確認或完成資格

#### Scenario: 續作直接提供完整清單
- **WHEN** 使用者暫停後從記憶體 cache 或保存的 Review state 續作
- **THEN** 構件清單 SHALL 直接提供完整內容，不出現清單篩選選單
- **AND** 原來源分類、人工決策及確認 SHALL 沿原契約保存與重驗，不新增欄位、版本或轉換程序

### Requirement: DXF 分組必須隨來源生命週期保存及重驗

來源圖層與組別的指定 SHALL 在 fresh recognition、座標投影、人工工程線／材料修改、來源排除與復原、同 fingerprint 暫停續作、隨 Project 保存及重新開啟時保留。實際重建 SHALL 以當前來源分類為準，不以材料、顯示控制或過時 UI state 推測組別。排除來源 SHALL 保留其分類，復原後 SHALL 回到目前指定組別。

合法舊第一層資料在幾何、材料及其他確認依據都未變時，SHALL 保持既有人工決策與確認相容性。來源由一組改為另一組 SHALL 重建相關 Review 投影及重驗人工決策，並 SHALL 使該來源與實際受影響的已確認狀態失效；MUST NOT 僅因 handle 相同就沿用原組別的確認。改用途失敗、取消或非法分類 SHALL 保留修改前的 committed state。

來源 fingerprint 不同的 recovery SHALL 沿用既有隔離驗證及人工接受流程。重綁必須考慮來源分類及組別，MUST NOT 靜默移轉分類、確認或人工幾何；無法驗證的決策 SHALL 依現行規則列為需重查或停用。

#### Scenario: 暫停保存後重建第二層
- **WHEN** 第二層 Review 隨 Project 保存，之後無記憶體 cache 而從磁碟續作
- **THEN** 重新辨識 SHALL 恢復第二層來源分類，且人工材料與工程線 SHALL 依既有規則重驗重播
- **AND** source provenance、座標投影與可查詢的組別 SHALL 一致

#### Scenario: 排除後復原保持組別
- **WHEN** 使用者排除再復原第二層來源
- **THEN** 該來源 SHALL 仍以目前第二層指定重新辨識
- **AND** 第一層來源 MUST NOT 被誤排除或充當替代來源

#### Scenario: 改組重驗確認
- **WHEN** 使用者將已確認來源的圖層由第一層改為第二層並成功重新辨識
- **THEN** 該來源 SHALL 反映新組別，且先前對該來源的確認 SHALL 失效
- **AND** 其他人工決策與受影響來源 SHALL 按目前 facts 重驗，不能從顯示位置搬移

#### Scenario: 舊第一層原樣續作
- **WHEN** 舊第一層 Review 的來源與其他確認依據均未改變
- **THEN** 新標籤 SHALL 不造成大批確認失效或人工決策遺失
- **AND** Project input、既有成果及 dirty state SHALL 依原有續作契約處理

### Requirement: 既有 Review state 結構必須保留第二層合法用途值

系統 SHALL 維持現行 Project schema version 與 Review state version。維持版本的理由 SHALL 是 JSON 保存形狀不變，只擴充 layer-classification value space 的合法 source usage token `waler_secondary`；MUST NOT 解讀為允許任意 token 或保證舊程式可讀新值。舊 `waler` SHALL 在新版維持第一層，`waler_secondary` SHALL 在新版 serialize／deserialize／Save／Pause／same-fingerprint cache Resume／disk rebuild／recovery round-trip 原值保留。

系統 MUST NOT 為向舊版相容而將第二層降為 `waler`、`ignore`、unknown、刪除或只存在本機 UI preference。真正未知／非法 token SHALL 依既有 classification validation 拒絕並保留原 committed state，MUST NOT 因 version 相同、拼字近似或工程角色投影均為 Waler 而視為合法第二層。新版 UI label 對照及 cache eligibility SHALL 完整辨認新 source usage，不能透過 fallback 或角色正規化丟失組別。

沒有 DXF state 的 Project SHALL 不被補造 grouping；舊版程式不認得新值 SHALL 不屬本 change 的 backward-reader 保證，MUST NOT 新增 downgrade migration。Recovery SHALL 仍先依原安全契約隔離重驗、由使用者接受才採用，不能為 round-trip 而跳過來源證據或靜默降級 token。

#### Scenario: Legacy state 的 waler 保持第一層
- **WHEN** 新版載入合法 legacy state，其中圍令用途只有 `waler`
- **THEN** 該來源 SHALL 仍為第一層，不新增第二層或變成 ignore，版本 SHALL 不變

#### Scenario: 新用途 serialize deserialize 原值保留
- **WHEN** 合法 state 含 `waler_secondary`，經新版序列化、保存、讀取及重新建立 result
- **THEN** layer classification／assignments 中的用途 SHALL 原值為 `waler_secondary`，工程 role SHALL 仍為 `waler`
- **AND** MUST NOT 降回第一層、unknown、ignore 或刪除，Project／Review state version SHALL 不變

#### Scenario: Pause 後從磁碟 Resume 保留第二層
- **WHEN** 第二層 Review Pause 並保存，程式重新啟動後從磁碟 Resume／rebuild
- **THEN** 第二層 source usage SHALL 全程保留，重建後來源及組別 SHALL 一致

#### Scenario: Same fingerprint cache Resume 保留第二層
- **WHEN** cache 的 source fingerprint 及完整 source usage classification 與 saved state 相符
- **THEN** cache Resume SHALL 保留第二層，MUST NOT 只以投影後工程 role 相同而接受另一組的 cache

#### Scenario: 相同 state version 不使非法用途合法
- **WHEN** state 使用現行 Review state version，但含不在合法 value space 的未知／非法 classification token
- **THEN** 系統 SHALL 沿用既有分類驗證拒絕，保留原 committed state
- **AND** MUST NOT 將該 token 猜作第二層或先轉 ignore 再保存

#### Scenario: Save rebuild recovery 不降級新用途
- **WHEN** 可驗證的第二層來源經 Save／rebuild，或經既有隔離檢核並接受的 recovery
- **THEN** 新版 SHALL 保留第二層 token 及來源組別；無法驗證時 SHALL 按原 recovery 契約處理而非降級分類
- **AND** MUST NOT 為向舊版相容而新增 migration 或修改任一版本號

#### Scenario: 無 DXF state 不補造 grouping
- **WHEN** 合法 Project 沒有 DXF state
- **THEN** 開啟、保存或主畫面使用 SHALL 不建立虛構來源分組或 layer classification

### Requirement: 分組不得改寫正式 Project 與 Solver 契約

本功能 SHALL 透過既有 DXF state 保存來源分組，並供後續功能從該 state 查詢。Project／Review state 版本及正式 input rows SHALL 維持現行契約；系統 MUST NOT 新增高程、分組 Project 欄位、Domain 分組實體、Solver input 欄位或 schema migration。完成 Review 後，兩組 SHALL 都透過既有 Waler row 映射匯入；沒有 DXF state 的手動／CAD Project SHALL 不因本功能被拒絕或被補造分組資料。

對只有原第一層來源的案例，辨識、材料、構件命名及下游 row 輸出 SHALL 保持既有等價結果。系統 MUST NOT 在本功能中實作高程比較、依組別排除連接、主畫面分組編輯或成果匯出分組。

#### Scenario: 分組隨 DXF state 保存但不增加輸入欄位
- **WHEN** 使用者完成合法兩組 Review 並保存 Project
- **THEN** DXF state SHALL 保留來源分類，Waler input rows SHALL 仍符合現行 row schema
- **AND** Project schema_version 與 Review state version SHALL 維持原值

#### Scenario: 手動專案保持可用
- **WHEN** 使用者開啟沒有 DXF state 且符合現行 schema 的 Project
- **THEN** 系統 SHALL 沿用既有載入與編輯行為，不要求組別欄位或執行 migration

#### Scenario: 原案例結果不因改名而改變
- **WHEN** 原本只有單一圍令用途的有效來源使用第一層預設重新辨識
- **THEN** 幾何、材料、來源身份、構件編號及 Project row 內容 SHALL 與原行為等價
- **AND** 除用途標籤與顯示分類外，MUST NOT 出現新的工程規則
