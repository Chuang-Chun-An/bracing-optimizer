# 構件中心高程操作規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「中心高程數值必須有明確單位與未設定語意」、「四組高程視窗每次都由使用者自行勾選」、「勾選套用必須完整覆蓋目標組別」。
- **P1 實作前閱讀**：「個別修改」、「完成匯入」、「無變更與失敗」、「高程工程用途須重驗關係與相關成果」；保存讀 `../member-elevation-persistence/spec.md`。
- **P2 需要時再讀**：`../paused-dxf-review-source-relink/spec.md`／`../project-schema-compatibility/spec.md`；Solver／匯出規格可先跳過。
- **分類**：中心高程為工程資料語意；四組及欄位為 Product contract；小數精度、交易與 no-op 為資料／操作契約，同高程必要條件為 Engineering Hard Constraint，詳見 `../member-elevation-connections/spec.md`；不新增 Solver Preference。

## Purpose

定義構件中心高程的輸入語意、四組勾選覆蓋及個別修改，使使用者能從 DXF Review 初期設定工程高程、處理個別例外，並在既有主畫面以限定入口繼續編輯，避免將批次輸入誤解為永久繼承或工程連接規則。

## Requirements

### Requirement: 中心高程數值必須有明確單位與未設定語意

系統 SHALL 將高程定義為構件中心高程，以 m 輸入並固定顯示三位小數，解析度 SHALL 為 0.001 m。正值、0 及負值 SHALL 皆可設定；未設定 MUST 與真實 0.000 m 區分，顯示「未設定」且初始編輯值留白。系統 MUST NOT 從 DXF Z、材料、平面原點、構件名稱或另一組推定高程。中間柱 MUST NOT 有高程設定。

所有入口 SHALL 使用相同精度規則：可精確表示為 0.001 m 倍數的十進位值合法，超出精度的非零尾數、非有限值、布林值及非數字 MUST 被拒絕，不得靜默取整。Review／Main 個別欄位空白提交 SHALL 為 no-op，保留原值（包括未設定）及原 dirty／確認／results，不新增 dirty，MUST NOT 清除已設值。此規則不適用於已勾選批次列，該列空白仍 SHALL 拒絕整批。

#### Scenario: 個別欄位空白提交不變更

- **WHEN** 使用者在 Review 或 Main 個別高程欄位留白後提交，原值可為已設定或未設定
- **THEN** 系統 SHALL 保留原值、dirty、確認與 results，回報無變更，不因空白而清除或建立高程

#### Scenario: 正負與零都可設定

- **WHEN** 使用者分別輸入 `3.5`、`0`、`-3.5`
- **THEN** 系統 SHALL 分別保存並顯示 `3.500`、`0.000`、`-3.500 m`，零不得顯示為未設定

#### Scenario: 精度不可被靜默捨入

- **WHEN** 使用者輸入 `-3.5001`、NaN、Infinity 或非法字串
- **THEN** 系統 SHALL 拒絕輸入並保留原值
- **AND** `-3.5000` SHALL 可作為與 `-3.500` 等價的精確值接受

#### Scenario: 局部座標與中間柱

- **WHEN** 使用者切換 XY 座標系或選取中間柱
- **THEN** 既有中心高程 SHALL 不因 XY 轉換改變，中間柱 SHALL 不顯示可編輯高程

### Requirement: 四組高程視窗每次都由使用者自行勾選

DXF Review SHALL 在圖層、座標、雙路支撐同一設定區提供「高程」按鈕。視窗 SHALL 恰有「第一層圍令／支撐／角撐」、「第二層圍令」、「斜撐」、「托梁」四列，各有選取框及中心高程輸入。系統 MUST NOT 提供全案共用欄位或在圖層設定中另設高程。

每次開啟四列 SHALL 一律未勾選，MUST NOT 依首次／再次、未設定或既有例外自動勾選。已成功套用的組值 SHALL 可顯示於輸入欄位，從未套用者留白。沒有目前可設定構件的組 SHALL 停用且不要求輸入；不是以是否顯示在 Preview 決定可用性。未形成工程構件的來源 MUST NOT 為高程輸入而被造假成構件。

視窗 MUST NOT 提供「整合前來源的個別高程」區塊、來源選取清單、來源高程輸入或「套用此來源」操作，亦 MUST NOT 以停用控制項或空白占位保留該區塊。四組批次操作與套用／取消 SHALL 維持原有行為，不因存在來源清冊而增加可編輯對象。

#### Scenario: 初次與再次開啟相同

- **WHEN** 使用者首次開啟、關閉後重開或從磁碟續作再開高程視窗
- **THEN** 四列 SHALL 都不勾選，且不因首次／再次、未設定或既有例外自動勾選

#### Scenario: 只使用一組圍令

- **WHEN** 沒有第二層圍令構件
- **THEN** 第二層列 SHALL 停用，其他適用組可由使用者自行選取

#### Scenario: 有整合來源仍只提供四組批次設定

- **WHEN** Review 含已整合的外框／中心線來源，使用者開啟高程視窗
- **THEN** 視窗 SHALL 只提供四組批次高程及原套用／取消操作，不顯示來源區塊、來源操作或其占位
- **AND** 開啟／取消視窗 SHALL 保留構件數、來源綁定、實際高程、確認與 dirty state

### Requirement: 勾選套用必須完整覆蓋目標組別

按「套用」時，系統 SHALL 只使用已勾選列的輸入值，將每個選中組內目前未排除的全部構件設為該值，包含先前個別修改的例外。第一層圍令／支撐／角撐 SHALL 同時使用同一列數值；此為批次操作範圍，MUST NOT 成為三類永遠同高程的工程限制。

圍令套用組別 SHALL 依該構件自身來源的正式分類判定，MUST NOT 依跨組問題所引用的來源集合、清單 filter 或 Preview 可見性擴大。跨組診斷可在兩組顯示，但單一圍令 MUST NOT 因此同時被兩個組值覆蓋。目前未排除 Waler 無法唯一歸組時，非空批次命令 SHALL 拒絕整批並指出問題構件及需修正的分類，MUST NOT 略過該構件、任選第一層或以套用順序決定最後值。該 Waler 的個別高程設定亦 SHALL 先修正分類才可提交，不得以個別欄位繞過。

未勾選組的歷史組值與實際構件值 MUST 保持不變，其未提交輸入草稿 MUST NOT 生效。系統 MUST 先驗證所有已勾選列，再以單一提交採用；任一無效、空白或 stale subject／revision MUST 拒絕整批。沒有勾選 SHALL 是無變更操作。高程查詢 SHALL 以構件實際值為準，不得以歷史組值覆蓋個別結果。

#### Scenario: 只刷新斜撐

- **WHEN** 使用者只勾選斜撐並輸入 `-3.600`，其他三列也有草稿
- **THEN** 全部目前斜撐 SHALL 變為 `-3.600 m`，其他三組與其個別例外 SHALL 完全不變

#### Scenario: 相同組值仍須覆蓋個別例外

- **WHEN** 組上次套用 `-3.500`、其中一支已個別改為 `-3.700`，使用者勾選該組再套用 `-3.500`
- **THEN** 該例外 SHALL 被刷新為 `-3.500 m`，不得因組輸入值未變而略過

#### Scenario: 多組中一組無效

- **WHEN** 使用者勾選兩組，其中一列留白或格式錯誤
- **THEN** 系統 SHALL 顯示該列錯誤，兩組實際值、歷史組值、確認與 dirty state SHALL 都不變

#### Scenario: 取消與未勾選草稿

- **WHEN** 使用者取消，或只改未勾選列後按套用
- **THEN** 草稿 MUST NOT 改變任何正式高程或 dirty state

#### Scenario: 跨組問題不擴大批次對象

- **WHEN** 第一層圍令與第二層圍令發生同一筆競爭問題，該問題在兩組檢視均可找到，使用者只勾選第二層套用高程
- **THEN** 只有第二層圍令 SHALL 更新，第一層構件及該筆 canonical diagnostic SHALL 維持原狀

#### Scenario: 圍令歸組歧義使整批拒絕

- **WHEN** 目前有未排除 Waler 的來源分類無組或多組，使用者勾選一列或多列套用，其中其他列輸入有效
- **THEN** 系統 SHALL 指出該 Waler 及分類問題，全部勾選列的實際值、歷史組值、確認與 dirty SHALL 不變
- **AND** MUST NOT 靜默略過問題 Waler 或只提交其他組

#### Scenario: 個別圍令欄位不能繞過分類問題

- **WHEN** 使用者嘗試對無法唯一歸組的 Waler 個別輸入有效高程
- **THEN** 系統 SHALL 拒絕該設定並要求先修正分類，保留原資料；分類有效後才可設定

### Requirement: 個別修改只影響選定構件且入口符合階段

Review 的構件工程資料 SHALL 對 Waler（含兩組）、Strut、Brace、CornerBrace、Beam 提供「中心高程（m）」個別欄位。個別成功修改 SHALL 只更新當前唯一選定構件，不回寫歷史組值或同組其他構件；之後明確批次覆蓋仍 SHALL 蓋掉該例外。

Review 個別欄位 SHALL 固定對應目前清單中唯一選定的適用構件，MUST NOT 提供切換至整合前來源或其他來源候選的操作。使用者個別高程命令 MUST NOT 接受僅存在於來源清冊、而非目前構件的目標；收到這類目標 SHALL 拒絕並提示重新選取目前構件，在解析空白或同值為 no-op 前先確認目標資格。拒絕 SHALL 保留高程、構件及來源綁定、revision、dirty、確認與結果，不得分離或重建來源。正式構件的來源綁定 SHALL 仍指向同一筆實際高程，不得因 UI 移除而產生獨立來源值。

缺少可用 replay key 的 Review member SHALL 允許當次 session 設定，UI SHALL 明示「此構件沒有可重建的來源身分，高程僅本次有效；續作後須重新設定」。暫停續作或重新辨識重建後 SHALL 顯示未設定／requires_review 並提示重設，不能從清單 key、顯示 ID 或組歷史帶回。已有 key 但發生 identity 碰撞者 MUST NOT 以此 session 例外繞過；SHALL 先修正來源，相關高程不採用、不保存。

完成匯入後，Main SHALL 僅在既有圍令、支撐、斜撐工程資訊提供同名個別欄位，MUST NOT 新增批次高程入口、托梁／角撐工程編輯畫面。手動／CAD Project 同樣 SHALL 可在這三類欄位輸入高程，不要求 DXF state 存在。畫面顯示及選取 MUST NOT 自行修改資料。

#### Scenario: Review 個別角撐與托梁

- **WHEN** 使用者在 Review 個別修改一支角撐或一個 Beam
- **THEN** 只有該實體構件 SHALL 取得新高程，支撐、第一層圍令及同 root 的其他 Beam SHALL 保持原值

#### Scenario: 完成後只編輯正式三類

- **WHEN** 使用者完成匯入或開啟既有 Project
- **THEN** 圍令、支撐、斜撐工程資訊 SHALL 可個別編輯高程，托梁／角撐不新增完成後修改入口

#### Scenario: 無 replay key 構件顯示當次有效限制

- **WHEN** Review 清單存在無可用來源 replay key 的適用 member，使用者批次或個別設定高程
- **THEN** UI SHALL 明示只在當次 session 有效及續作需重設；續作後 SHALL 顯示未設定／requires_review
- **AND** 當次明確設定可滿足該構件高程 gate，但 MUST NOT 豁免其他完成條件或身分碰撞

#### Scenario: 個別欄位固定修改整合後構件

- **WHEN** 使用者選取由外框及中心線整合的 B5，於工程資料將中心高程設為 `-3.500 m`
- **THEN** 工程資料 SHALL 不提供來源切換；B5 及其已綁定來源 SHALL 共用新高程，其他構件及歷史組值保持不變
- **AND** 系統 SHALL 沿原高程修改契約重驗關係與確認，不新增外框或中心線構件

#### Scenario: 來源識別碼不能繞過構件編輯邊界

- **WHEN** 個別高程命令收到僅存在來源清冊的來源目標，輸入可能為新值、原值或空白
- **THEN** 系統 SHALL 拒絕並提示重新選取目前構件，保留正式狀態，不執行來源分離或辨識重建

#### Scenario: 重新選取與無效草稿不串改目標

- **WHEN** 使用者編輯構件後，目標已因重新辨識或選取而失效，再提交舊草稿
- **THEN** 系統 SHALL 依既有目標／revision 檢查拒絕，不改寫另一構件或同位置來源；有效目前構件的空白及同值提交 SHALL 繼續遵守既有 no-op 契約

### Requirement: 完成匯入須填妥高程但暫停保存不受阻擋

高程入口 SHALL 納入 Review 初期的設定流程，不新增首次專用向導、首次自動選取或辨識前的額外阻擋。完成 DXF 匯入的高程 gate SHALL 只檢查目前全部未排除適用構件有有效實際高程，MUST NOT 要求組套用歷史存在、曾執行批次或個別值與組歷史相等。目前構件缺值或仍為 requires_review 的歷史值 SHALL 阻止完成並定位需設定的構件。完全沒有目前構件可對應的舊記錄 SHALL 停用並保留原因，MUST NOT 單獨阻止完成；有替代或新構件時，其高程仍 SHALL 明確設定。

缺值 MUST NOT 阻止暫停或隨 Project 保存，無 key 與碰撞值的保存限制依 persistence spec。既有 blocking diagnostics、確認、座標等完成 gate SHALL 仍生效；高程完整不能取代它們。高程有效值及相關工程關係變更 SHALL 依高程工程簽章重驗確認；組歷史及草稿不屬確認事實。無 key 構件當次明確設定後可通過高程 gate；identity 碰撞須先修正來源，不能只重填數值。舊 completed 或手動 Project 的未設定值 MUST NOT 單獨阻止 Open／Save，但 SHALL 阻止全案驗證、所有 Solver 及人工結果重算；新建適用構件預設零，不將舊缺值補零。

#### Scenario: 高程未填齊先暫停

- **WHEN** Review 仍有構件未設定高程，使用者暫停並保存
- **THEN** 系統 SHALL 保留缺值並允許保存，續作後仍能定位缺值

#### Scenario: 完成前缺值檢查

- **WHEN** 使用者嘗試完成匯入，而仍有未排除適用構件缺值，或還原構件的 dormant 值仍須 review
- **THEN** 系統 SHALL 留在 Review，保留已設值及 Project，並提示缺值位置

#### Scenario: 全部個別設定從未批次仍可完成

- **WHEN** 使用者從未執行任何批次套用，但已個別設定所有未排除適用構件，且其他既有完成 gate 均通過
- **THEN** 系統 SHALL 允許完成匯入，四組歷史值皆未設定 MUST NOT 成為阻擋理由

#### Scenario: 消失構件的停用歷史不阻擋完成

- **WHEN** 目前所有未排除適用構件已有有效實際高程，其他完成 gate 均通過，但仍保留完全無目前構件可對應的 disabled 舊記錄
- **THEN** 系統 SHALL 允許完成並保留舊記錄及停用原因，不要求使用者設定不存在的構件或另行確認／清除

#### Scenario: 高程齊全仍有幾何阻擋

- **WHEN** 全部高程已設定但仍有同高程下仍成立的 overlap 或 connection blocker
- **THEN** 系統 SHALL 繼續阻止完成，仍適用的 diagnostics 不得被消除；僅由不同高程造成的問題 SHALL 依目前高程重建

### Requirement: 無變更與失敗不得破壞目前正式狀態

所有高程修改 SHALL 採驗證／stage／commit／projection。實際值、歷史組值及 review 狀態皆無變更時 SHALL 保持 dirty、確認及 results；任一正式狀態變更 SHALL 標記需保存，並對實際受影響構件提供 changed-subject 資訊。明確有效設定可解除 requires_review，即使重新指定原數值；空白個別提交 SHALL 仍為 no-op，不解除 review。取消、無效或 stale request MUST 保留原資料。已 commit 後 projection 失敗 SHALL 沿既有 projection-stale 恢復契約，不回復已提交的部分值。

#### Scenario: 真正無變更的批次套用

- **WHEN** 勾選組的每個實際值及歷史組值都已等於指定值，且沒有需要解除的 requires_review 狀態
- **THEN** 系統 SHALL 回報無變更，不新增 dirty 或使確認失效

#### Scenario: 舊選取已失效

- **WHEN** 個別編輯草稿建立後，subject／revision 已改變
- **THEN** 系統 SHALL 拒絕提交，不將草稿套用至同位置或同顯示代號的新構件

### Requirement: 高程工程用途須重驗關係與相關成果

系統 SHALL 將有效整數 mm 高程納入工程必要條件、候選、關聯、重複／重疊與工程確認簽章；同高程不保證可連接，不新增材料／組別配對限制或三維軸線。批次與個別修改 SHALL 重驗實際受影響關係、限制與確認，paired Beam assembly 亦同。組歷史、勾選與未提交草稿 MUST NOT 單獨使確認失效。

Main 高程 edit SHALL 接入有效相依分析及修改前成果 effects 確認，不一律保留結果或清全案。取消／無效／stale／no-op SHALL 保留全部正式狀態。純高程修改 SHALL 保留 DXF source 與 XY binding；cache／Solver effects SHALL 只在接受且有 committed 成果 effects 時沿前置政策發生。輸出 SHALL 使用共同結果狀態投影呈現歷史高程未驗證狀態，不改材料或搜尋政策。

跨組說明 SHALL 反映已提供高程必要條件；不同高程不再彼此造成工程 duplicate／overlap／competition，相同高程仍依原規則檢查。MUST NOT 繼續宣稱未提供高程隔離，或宣稱填高程必然合法。仍適用問題的 identity／severity／blocking SHALL 維持，過時問題 SHALL 依當前事實重建，不以 UI 隱藏取代重驗。

#### Scenario: 修改高程重驗關係
- **WHEN** 批次或個別高程修改使既有工程關係失效
- **THEN** SHALL 重驗確認、撤銷失效效果；Main 保留指定 IDs，成果 effects 在採用前依實際範圍確認

#### Scenario: 跨組說明跟隨當前事實
- **WHEN** 兩組圍令已設定不同高程但平面重疊
- **THEN** SHALL 保留來源、不顯示僅由跨高程造成的工程競爭；同高程競爭仍依原規則，不依組別選 winner
