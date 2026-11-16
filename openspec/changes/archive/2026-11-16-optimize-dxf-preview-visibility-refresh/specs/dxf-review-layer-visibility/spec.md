# 角色／高程刷新 Delta

## 閱讀導航

- **P0 現在必讀（3 項）**：F1／F2「切換結果等價」視為一項、F3「完整更新前避免重複修改」、F4「等待期間不使用舊命中」。
- **P1 實作前閱讀**：F5「局部資格」與 F6「Pan／生命週期」；[design.md](../../design.md) D1～D5 與 [tasks.md](../../tasks.md) Phase 1～5。
- **P2 需要時再讀**：效能驗收時讀 F7 與 [量測證據](../../evidence/analysis.md)「量測」；既有 main spec 的「工程來源須使用可追溯的高程顯示投影」「選取與錯誤定位可保留最小聚焦提示」「跨高程定位只暫時顯示目前對象」。
- 可先跳過：main spec 的展開布局／尺寸／偏好詳細 scenarios、辨識、Solver、schema。本文是既有 capability 的 **ADDED** 刷新要求，不替換其既有資格及例外。

F1～F7 為本文件的引用代號；Class V1／V2／V3 是不同的局部資格分類。本 delta 全部屬於 Presentation 效能／互動一致性；快取、計數及排程方式是 Implementation Detail，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

## ADDED Requirements

### Requirement: 角色切換後的畫面及互動須等價於正常完整更新

F1：角色的單次或有差異批次切換完成後，系統 SHALL 使來源幾何／文字、工程構件／標籤／樣式、實際命中、合法 selection／focus、候選點、pending 端點及 active-tool 提示，與相同正式資料、角色／外框／高程、viewport／scale、選取及工具狀態下的正常完整更新等價。兩組圍令 SHALL 仍各自受原 display key 控制。角色摘要 SHALL 即時反映最終開關 snapshot，不從實際圖元反推。

系統 SHALL 保留目前選取、合法最小 focus、工具與草稿、清單、viewport／zoom 及原正式資料隔離；MUST NOT 因刷新策略擴大 focus-only 內容為一般 base content 或新增命中身分。已隱藏且無原合法例外的內容 SHALL 不可點擊或 hover。既有 batch no-op SHALL 不新增 render／命中失效或偏好保存。

#### Scenario: 角色開關往返與分組獨立

- **WHEN** 使用者關閉再開啟任一工程或來源型角色，或僅切換第一／第二層圍令其中一組
- **THEN** 每次完成更新的圖面與合法命中 SHALL 等價於相同條件的正常完整更新，其他開關與高程選值不變
- **AND** viewport、選取、草稿、清單、正式工程與 dirty SHALL 保持原契約

#### Scenario: 關閉已選構件角色仍保留必要工具提示

- **WHEN** 已選構件有合法候選、pending 或修補提示，使用者關閉其角色
- **THEN** SHALL 僅保留既有 selection／工具授權的提示及相應互動，不顯示其他同角色 base content
- **AND** 暫時提示 MUST NOT 進入正式 member 或 error-source 命中集合

#### Scenario: 批次切換與無差異重複操作

- **WHEN** 使用者操作全部隱藏／全部顯示，或重複已達成的批次值
- **THEN** 有差異時 SHALL 以完整最終 snapshot 完成一次合併顯示更新，不逐角色呈現中間狀態；無差異時 SHALL 維持既有 no-op
- **AND** 原始外框、高程、偏好保存時機與清單 SHALL 保持原契約

### Requirement: 高程切換後的畫面及互動須等價於正常完整更新

F2：切換全部、未設定或實際高程後，系統 SHALL 使 F1 所列圖面、命中及提示與同條件正常完整更新等價。適用角色及來源 SHALL 使用既有當前高程投影；整數 mm 精確相等、真實零值與未設定區別、共用來源匹配聯集、合格來源候選優先及參考內容例外 SHALL 維持。

切換 SHALL 保留原選取與 active tool、viewport／zoom、角色／外框值及清單全部狀態；不得提交工程編輯、辨識或重建清單／候選列／明細。非選定關聯構件 SHALL 各自通過原高程資格，不繼承選定對象的例外；失去資格的 hover 提示 SHALL 在這次圖面更新移除。相同選值 SHALL 維持既有 no-op，最後一個匹配對象消失後仍保留當次選值。

#### Scenario: 全部數值及未設定往返

- **WHEN** 使用者依序選全部、有效數值、另一有效數值、未設定再回全部
- **THEN** 每次完成後的構件／來源／文字／命中 SHALL 與相同 filter 的正常完整更新等價，參考內容沿原開關
- **AND** 零值、缺值、共用來源及來源候選 SHALL 沿原高程語意，選值本身不改工程資料

#### Scenario: 跨高程選取與關聯提示

- **WHEN** 所選構件或必要問題來源不匹配新高程，且關聯構件位於其他高程
- **THEN** SHALL 保留該選定對象或問題來源的最小合法提示；其他關聯對象須依自身資格顯示
- **AND** 不符合條件的 hover SHALL 消失，不清除清單選取、工具、pending 或候選合法互動

#### Scenario: 同輪另有真實選取或工程更新

- **WHEN** 高程顯示變更與真實清單選取、編輯離焦提交或正式資料更新合併
- **THEN** SHALL 保留該獨立操作本來的更新一次，採用最新資料與顯示選值
- **AND** 純高程刷新 MUST NOT 額外增加清單／明細更新、吞掉正式操作或重播舊資料

### Requirement: 已決定完整更新時須避免無貢獻的舊場景整批修改

F3：Role／Elevation 操作已確定需要完整更新時，系統 MUST NOT 在刪除重建之前，對即將取代的舊場景執行不影響最終結果的整批 visibility mutation、重建命中或圖層更新。正常完整 renderer 對新場景的必要工作 SHALL 保留；不能藉刪除最終資格投影、工具重建或遮罩改善計數。

F4 所需的最小立即互動失效、過期 hover 清理、排程與既有 Pan 中斷 SHALL 允許；若最小必要的立即隱藏可證明是防止錯誤互動所需，SHALL 只影響該必要範圍，不以安全理由恢復整批舊場景改寫。尚未確定需完整更新的既有外框／其他共用來源路徑 SHALL 維持原資格及刷新行為。

#### Scenario: 可顯示的 M2 場景切換角色或高程

- **WHEN** 一次角色或高程操作已確定由完整更新採用最終顯示條件
- **THEN** 舊場景無貢獻的整批 visibility 寫入 SHALL 消失，新場景 SHALL 由正常完整更新正確建立
- **AND** 純切換在沒有其他獨立更新／失敗時 SHALL 只完成一次必要 FULL，不先重建局部層再 FULL

#### Scenario: 共用外框入口不被錯誤延後

- **WHEN** 使用者只切換原始外框，未進行本次 Role／Elevation 完整更新
- **THEN** 來源顯示、focus 及命中 SHALL 保持既有行為
- **AND** MUST NOT 套用「稍後 FULL 會修復」的假設遺漏該入口本來的更新

### Requirement: 顯示更新等待期間不得消費過期互動投影

F4：最新 Role／Elevation 意圖與已顯示場景尚未一致時，點擊、hover、候選／pending 端點互動及錯誤來源查詢 SHALL 不得使用 stale scene／hit evidence。更新前的舊完整畫面可暫時保留，但 SHALL 不可藉舊目標修改選取或草稿。

若在更新完成前接收圖面互動，系統 SHALL 先沿既有排程同步完成最新必要畫面再依原優先序處理該次互動；若當下不可顯示、正在繪製、已銷毀或無法安全完成，SHALL 安全忽略本次圖面命中並保留 selection／工具／草稿，不以舊資料繼續。錯誤來源的延遲查詢 MUST NOT 在此期間把新 filter 配舊圖面重新認證為有效。

快速連續切換 SHALL 只採用最新意圖，不要求逐一畫出中間狀態；其他獨立 dirty 工作 SHALL 保留。系統 MUST NOT 假設 idle 排程在下一次輸入前必定執行，亦 MUST NOT 建立巢狀 UI 事件迴圈。

#### Scenario: flush 前立即點擊或 hover

- **WHEN** 關閉角色或切到不匹配高程後，完整更新尚未執行，使用者操作原目標位置
- **THEN** SHALL 先完成最新畫面再判斷，或在不能安全完成時不執行該次命中
- **AND** 舊 member／error／candidate／endpoint 資料 MUST NOT 造成錯誤選取、hover 或 pending 修改

#### Scenario: 連續切換並查詢錯誤來源

- **WHEN** 同輪依序改變 Role／Elevation，期間有錯誤來源查詢或其他真實選取更新
- **THEN** 最終畫面 SHALL 使用最新意圖，失效查詢不得提前認證舊畫面，其他必要更新不得遺失
- **AND** 不新增逐中間 filter 的整批舊場景寫入或多次恢復 FULL

### Requirement: 局部顯示刷新須有獨立且完整的資格證明

F5：任何 Role 或 Elevation 的局部刷新 SHALL 分別證明最終可繪製內容的 native coverage、membership、filter eligibility、focus／selected exceptions、合法 hits 及目前 viewport 遮罩完整。僅 existing item、dirty flag 或可用平移 coverage MUST NOT 作為充分證明。

Class V1 是已存在且只須 state／hits／必要提示更新的內容；Class V2 是已準備但目前被視域或 filter 隱藏的內容，另須證明正確 base state、合法 hit geometry 及重算資格；Class V3 是缺少 native item／facts／hit evidence 或 membership 改變的內容，SHALL 完整更新／guarded fallback。Role 證明 SHALL 不授權 Elevation，反之亦然。

本次 Role 與 Elevation 在原本需完整更新的場景 SHALL 保留完整更新；未需 FULL 的既有一般場景來源／工程層刷新 SHALL 維持，不得為了統一路徑新增不必要 FULL。MUST NOT 把既有 selection 的局部重用資格直接擴張到 filter 變更。將來若新增 visibility local，SHALL 先完成該類操作的獨立規格／設計／驗證決策；本 delta 不要求實作該新路徑。

#### Scenario: 關閉後重新顯示缺少 native member 的角色

- **WHEN** 新 filter 需要的構件或標籤未在既有場景建立，即使對應來源外框已存在
- **THEN** SHALL 視為缺少完整證據並執行必要完整更新，不呈現缺圖結果
- **AND** 不得只把來源設 normal 並宣稱整個角色已刷新

#### Scenario: prepared 圖元存在但 state 或 hits 不完整

- **WHEN** 視野外或 filter-hidden items 已存在，但原 prepared states、資格或 hit geometry 無法證明適用於新 filter
- **THEN** SHALL 保留完整更新，不把此 Class V2 當成已通過 local
- **AND** prepared 外部項目 SHALL 持續 hidden 且不可 hit，直到合法完整新場景採用

#### Scenario: 一般場景本來不需要 FULL

- **WHEN** 既有一般場景的角色或高程切換只需來源投影及工程層更新，沒有其他必要 FULL
- **THEN** SHALL 保留其既有更新範圍及完整資格，不為套用 Strategy A 而強制新增 FULL
- **AND** 等待期間的互動仍 SHALL 遵守 F4，不把保留舊路徑解讀為可使用 stale hits

### Requirement: 角色高程刷新須保留 Pan 及生命週期邊界

F6：Role／Elevation 變更 SHALL 沿既有規則中斷舊 Pan，使過期 timer／coverage／guard 失效並保留最新合法目標；不得以舊 mask 或舊 filter 完成後續移動。必要完整更新完成後的新 Pan SHALL 使用最新有效場景；既有 selection／candidate／pending B2 local 的 guard、資源資格及 immediate Pan 契約 SHALL 保留。

Preview 未建立、hidden／unmapped、尺寸無效、Canvas replacement、Review 結束或 destroy 時，SHALL 安全延後／清理，不能自動建立、恢復、提升或搶焦點。未成功完成的場景 MUST NOT 被認證為可互動或可重用；可恢復時沿正常 renderer 完成，無法恢復則安全停止，不無限重試。DesignZone annotation SHALL 維持停用及原清理契約。

#### Scenario: active Pan 中連續切換

- **WHEN** 尚有 pending motion／release，使用者變更角色或高程
- **THEN** SHALL 合併最新合法目標與 filter 完成必要更新，舊 timer／重複 release 不得覆寫或多加 FULL
- **AND** 有位移的 release final FULL、無位移不額外收尾與既有參數 SHALL 維持

#### Scenario: filter 待完成時立即開始下一次 Pan

- **WHEN** filter 完整更新仍待處理，使用者按下中鍵
- **THEN** SHALL 先完成最新必要畫面並以同次按下開始原手勢，不重用舊 filter coverage
- **AND** 完成 filter FULL 後，在資格與目標 coverage 成立時不再新增準備 FULL；有位移 release 仍按原規則收尾

#### Scenario: 隱藏重開或 Canvas 被取代

- **WHEN** 連續切換期間 Preview 隱藏、尺寸無效、Canvas 被取代或銷毀
- **THEN** SHALL 清除過期互動／callbacks，之後沿既有顯示入口以最新狀態重建，不使用舊 IDs
- **AND** 不自行開窗／搶焦點，不丟合法 selection／工具草稿，也不恢復停用標註

### Requirement: 角色高程效能驗收須揭露完整切換成本

F7：驗收 SHALL 分別對 Role A→B→A 與 Elevation 全部→實際高程→全部，保存同 fixture、版本、畫布、bounds／scale、filter、focus、selection／tool 的 before／after 配對樣本。SHALL 分列 handler、完整 renderer、相關 Tk 排空、total、FULL 次數、完整更新前 visibility 寫入、來源幾何／文字與工程 create／delete、member／error／candidate 命中重建次數、最終畫面／selection／focus／tool 及正式資料等價。

採 Strategy A 時，SHALL 消除 F3 定義的整批舊場景寫入並保留正確 FULL；其餘不可省成本 SHALL 如實保留，不宣稱 FULL=0 或固定低於 50 ms。候選／pending 不受純 filter 改變資格時 MUST NOT 為立即失效一律重建全部命中；正常 FULL 本來需要的最終重建不在此禁止之列。安全立即失效與最終 rebuild SHALL 分開計數。

#### Scenario: 分層樣本與正常完整畫面比較

- **WHEN** 驗收角色及高程切換
- **THEN** SHALL 涵蓋 no focus、focus source、selected member、unresolved source 與 pending／tool；fixture 不支援者須記錄限制並以代表性 fixture 補驗
- **AND** SHALL 核對來源／member／文字／hits／工具及 selection／focus 保留，不能只用 FULL 次數或 handler 排程時間宣稱成功

#### Scenario: 去重成功但總延遲仍有限

- **WHEN** 舊場景整批 visibility 寫入已消除，而 FULL renderer 或 Tk 排空仍占主要耗時
- **THEN** 報告 SHALL 如實列出剩餘延遲及採樣限制
- **AND** MUST NOT 隱藏 fallback／失敗成本、混用歷史 audit 數字，或擅自擴張 renderer／Pan／Source Outline 的優化範圍
