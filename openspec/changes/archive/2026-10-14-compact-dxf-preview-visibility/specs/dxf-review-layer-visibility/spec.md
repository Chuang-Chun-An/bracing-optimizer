# DXF 預覽顯示控制精簡 Delta Spec

## 閱讀導航

- **P0 現在必讀／必讀**：「顯示控制提供單行摘要與分組展開」、「摘要反映八種角色的開關狀態」、「角色可批次顯示或隱藏」；定義新介面與操作。
- **P1 實作前閱讀／必讀**：本文件兩個 MODIFIED Requirements；[design.md](../../design.md) 白箱生命週期證據、角色寫入 inventory、D0～D4；[tasks.md](../../tasks.md) 對應群組。
- **P2 需要時再讀／條件式閱讀**：[現行 spec](../../../../../specs/dxf-review-layer-visibility/spec.md) 的「顯示偏好須向後相容」、「選取與錯誤定位可保留最小聚焦提示」、「Candidate／temporary overlay 只保留既有工具語意」，在修改保存或回呼時閱讀。
- **可先跳過**：其他 DXF recognition、材料、Solver、Project schema 與匯出 specs。

所有新增或修改條款皆為 Presentation 行為；不是 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。既有 render eligibility、聚焦例外、命中規則、Review 真相與偏好保存 requirements 仍適用。

## ADDED Requirements

### Requirement: 顯示控制提供單行摘要與分組展開

DXF Review Preview SHALL 提供一行顯示控制，包含具文字名稱及展開／收合提示的「顯示項目」按鈕、角色摘要與獨立的「原始外框」開關。新 Review 首次開啟 Preview 時面板 SHALL 預設收合；收合狀態 SHALL 隱藏八個角色控制與批次按鈕，且 MUST NOT 改變角色值、外框值或圖面顯示內容。

使用者展開後 SHALL 在同一 Preview 視窗內看到「工程構件」的圍令、支撐、斜撐、中間柱、托梁、角撐，以及「背景參考」的連續壁與輔助線。角色 SHALL 保留文字名稱；系統 MUST NOT 依目前構件數量省略任一角色。面板 SHALL 提供「原始外框：疊加工程構件的 DXF 來源外框。」用途說明。「原始外框」SHALL 保留既有「疊加工程原始外框」的完整語意。

展開／收合 MUST NOT 改變正式 Review 資料、selection、active tool 或問題狀態，也 MUST NOT 清空既有 viewport bounds 或主動 fit 圖面。Canvas 因布局變更需要重繪時 SHALL 沿用既有 resize 行為，不另行重設縮放或平移。

本 Requirement 的「新的 Review」SHALL 指新建立 Dialog／Workflow 的 live Review session，不以 DXF 檔案名稱、fingerprint、snapshot revision 或記憶體 result cache 判定。同一 live session 的 Preview iconify／deiconify、重新繪圖、selection 同步與 snapshot 更新 SHALL 保留當次展開或收合狀態，MUST NOT 被當作新 session 而 reset。

Pause SHALL 沿用既有關閉 live session 的行為；Resume（包括 same-fingerprint cache Resume 及 disk Resume）SHALL 開啟新的 live Review session，面板預設收合。新 session 的八角色與外框 SHALL 依既有本機偏好載入及 fallback 恢復；收合初始化本身 MUST NOT 重設角色、外框或摘要來源，不呼叫 visibility projection、命中失效、render request、fit、dirty 或偏好寫入。Dialog 原有的初次 projection／Resume 流程 SHALL 繼續運作，MUST NOT 因新增 reset 要求被抑制。

展開狀態 MUST NOT 新增至本機保存偏好、Project 或 paused Review payload；也 MUST NOT 從 paused Review 還原。

#### Scenario: 新 Review 預設只有一行控制

- **WHEN** 新 Review 首次開啟 Preview
- **THEN** 系統 SHALL 顯示單行的顯示項目入口、摘要與原始外框開關
- **AND** 八個角色與批次按鈕 SHALL 收合，但既有顯示偏好 SHALL 已套用於圖面

#### Scenario: 展開後完整分組

- **WHEN** 使用者啟動「顯示項目」入口
- **THEN** 系統 SHALL 在同視窗展開六種工程構件、兩種背景參考、批次按鈕與外框用途說明
- **AND** 即使某角色沒有來源或構件，該角色 SHALL 仍可獨立操作

#### Scenario: 收合不等同於隱藏圖面

- **WHEN** 使用者已切換部分角色，再收合面板
- **THEN** 角色與原始外框值 SHALL 維持原值
- **AND** 圖面內容、選取、active tool 及 Review 真相 SHALL 維持既有契約
- **AND** 系統 MUST NOT 清空 viewport bounds 或主動 fit

#### Scenario: Preview 隱藏後重開保留展開狀態

- **WHEN** 使用者讓面板處於展開或收合，再 iconify 並 deiconify 同一 live Review 的 Preview
- **THEN** 面板 SHALL 維持原展開或收合值，並保留角色、外框與摘要狀態
- **AND** 系統 MUST NOT 因隱藏或展開新增偏好寫檔時機或保存欄位

#### Scenario: 同一 Review 重畫與同步不重設面板

- **WHEN** 同一 live Review 的 Preview 已展開，系統重建 canvas、同步 selection 或刷新 workflow snapshot
- **THEN** 面板 SHALL 保持展開，角色與外框值及其摘要 SHALL 維持與操作前一致
- **AND** 這些同步 MUST NOT 重新安裝顯示偏好或重設 expanded 狀態

#### Scenario: 下一個 Review 再次收合

- **WHEN** 前一 live Review 曾展開面板且已結束，使用者開啟另一個 live Review，且本機偏好為六角色開啟、外框關閉
- **THEN** 新面板 SHALL 預設收合
- **AND** 六角色與外框關閉 SHALL 依既有本機偏好恢復，摘要 SHALL 為「已顯示 6/8」
- **AND** 收合初始化 MUST NOT 將角色強制全開或清除摘要來源

#### Scenario: Pause 後相同 fingerprint Resume 屬新 live session

- **WHEN** 展開的 live Review 已 Pause，於既有保存時機成功保存六個角色開啟及外框關閉，使用者 Resume 相同 fingerprint 並沿用 result cache
- **THEN** Resume SHALL 建立新的 live Review session，面板 SHALL 收合
- **AND** 六角色、外框關閉與「已顯示 6/8」SHALL 從本機偏好恢復，MUST NOT 恢復舊 expanded 值

#### Scenario: Disk Resume 同樣預設收合

- **WHEN** 使用者從磁碟保存的 paused Review Resume，沒有可用的記憶體 result cache
- **THEN** 系統 SHALL 建立新的 live Review session，面板 SHALL 收合
- **AND** 八角色、外框與摘要 SHALL 依既有本機偏好及 fallback 建立，MUST NOT 從 paused Review 讀取顯示或 expanded 值

#### Scenario: 初始化收合沒有新增投影或保存副作用

- **WHEN** 新 Dialog 的收合初始值被安裝，尚未執行既有初次圖面 projection
- **THEN** 單獨的收合初始化 MUST NOT 呼叫 visibility projection、invalidate hit index、request render、fit、dirty 或偏好保存
- **AND** 它 MUST NOT 修改已依偏好建立的角色、外框或摘要來源
- **AND** 後續既有初次圖面 projection SHALL 按原流程運作

### Requirement: 摘要反映八種角色的開關狀態

摘要 SHALL 顯示「已顯示 N/8」，其中 N 為八種角色目前開啟的數量，0 <= N <= 8。摘要 SHALL 只從當前八角色開關的完整 snapshot 推導，MUST NOT 保存第二份角色數量或可見角色集合。摘要的 StringVar／文字 MUST NOT 作為角色 truth 或反向更新角色。

初始化／恢復偏好 SHALL 先 sanitize 完整八角色 map，完成全部角色變數的建立／寫入後，才依最終 snapshot 更新第一個可見摘要；MUST NOT 模擬八次 checkbox 點擊或新增偏好保存時機。初始圖面 SHALL 沿用既有 projection 流程。

單一角色 UI 切換 SHALL 先更新該角色開關，再從完整 snapshot 更新摘要，最後執行一次既有 visibility projection。批次更新與其他正式程式式角色更新 SHALL 先寫完目標角色值，再從最終完整 snapshot 更新摘要；有差異才投影一次。摘要 SHALL 在初次建立、角色單次切換與批次操作後立即與角色狀態一致，並在收合與展開時保持可見。

原始外框、實際構件數、來源數、選取或錯誤聚焦例外、candidate／temporary overlay MUST NOT 納入 N。外框切換 MUST NOT 改變摘要數量。Canvas rebuild MUST NOT 修改角色值，亦不得從圖上可見內容反推摘要。

#### Scenario: 偏好恢復後初次摘要為六角色

- **WHEN** 本機偏好合法指定斜撐與輔助線關閉，其他六角色開啟
- **THEN** 初次可見摘要 SHALL 為「已顯示 6/8」且相應八個開關 SHALL 一致
- **AND** 系統 MUST NOT 顯示暫時的「已顯示 8/8」或逐項恢復的中間摘要

#### Scenario: Legacy auxiliary fallback 後摘要正確

- **WHEN** 舊偏好只有 `show_auxiliary=False`，沒有完整角色 map
- **THEN** 輔助線 SHALL 關閉，其他七個角色 SHALL fallback 為開啟，摘要 SHALL 為「已顯示 7/8」
- **AND** 若合法角色 map 明確指定 `auxiliary=True`，該值 SHALL 優先於 legacy 值，全部其他角色開啟時摘要 SHALL 為「已顯示 8/8」

#### Scenario: 全開與部分隱藏摘要

- **WHEN** 八種角色全部開啟，之後使用者關閉斜撐與輔助線
- **THEN** 摘要 SHALL 從「已顯示 8/8」變為「已顯示 6/8」
- **AND** 收合後 SHALL 仍顯示「已顯示 6/8」

#### Scenario: 空角色仍計入摘要

- **WHEN** 八種角色皆開啟，但 DXF 沒有角撐構件或來源
- **THEN** 摘要 SHALL 顯示「已顯示 8/8」
- **AND** 角撐控制 SHALL 仍可獨立切換

#### Scenario: 外框與聚焦例外不影響摘要

- **WHEN** 八種角色全部關閉，原始外框仍開啟，且圖上有既有契約允許的聚焦或工具提示
- **THEN** 摘要 SHALL 顯示「已顯示 0/8」
- **AND** 使用者切換原始外框後摘要 SHALL 仍為「已顯示 0/8」

#### Scenario: Selection 與工具提示改變不反寫摘要

- **WHEN** 使用者的角色 map 為六個開啟，之後改變 selection、focus、candidate／temporary overlay 或重建 canvas
- **THEN** 八角色 SHALL 維持原值，摘要 SHALL 維持「已顯示 6/8」
- **AND** 實際聚焦或 overlay 顯示 SHALL 沿用原有契約，不影響 N

### Requirement: 角色可批次顯示或隱藏

展開面板 SHALL 提供「全部顯示」與「全部隱藏」，分別將八種角色設為開啟與關閉。批次操作 MUST NOT 改變原始外框值；摘要與圖面 SHALL 依最終角色集合更新，MUST NOT 顯示逐個角色更新的中間狀態。

批次操作 SHALL 沿用既有 render eligibility、角色／外框組合、命中失效、選取／聚焦例外、candidate／temporary overlay 與 viewport 契約，MUST NOT 因「全部隱藏」清除選取、取消工具或解除 blocking truth。重複執行已達成的批次設定 SHALL 保持狀態穩定且不得改變正式資料。

有差異的批次操作 SHALL 先完成八值，再從最終 snapshot 更新摘要並且只執行一次既有 visibility projection。無差異的 batch no-op SHALL 能從目前 snapshot 修正摘要，但 MUST NOT 呼叫 visibility change callback、invalidate hit index、request render，亦不得修改 viewport、外框或角色偏好值。

批次操作 MUST NOT 新增立即保存動作；最終 role map SHALL 仍於既有完成／Pause／取消或關閉 Review 的 UI preference 保存時機寫入，沿用既有保存失敗語意。

「全部顯示」SHALL 表示開啟角色開關，MUST NOT 觸發既有圖面範圍的「顯示全部」fit 操作。

#### Scenario: 全部隱藏保留外框設定與 Review

- **WHEN** 使用者在外框開啟、角色部分開啟的狀態點「全部隱藏」
- **THEN** 八種角色 SHALL 全部關閉且摘要 SHALL 顯示「已顯示 0/8」
- **AND** 外框 SHALL 仍開啟，未聚焦的基礎內容 SHALL 隱藏且不得命中
- **AND** Review、問題、目前選取與 active tool SHALL 保留既有語意

#### Scenario: 全部顯示不開啟外框或復活排除來源

- **WHEN** 外框關閉、角色全部關閉，且目前 result 存在被排除或不具繪製資格的來源，使用者點「全部顯示」
- **THEN** 八種角色 SHALL 全部開啟且摘要 SHALL 顯示「已顯示 8/8」
- **AND** 外框 SHALL 維持關閉；被排除或不具資格的來源 MUST NOT 因批次操作重新顯示
- **AND** Preview MUST NOT 自動 fit 或改變目前 viewport bounds

#### Scenario: 重複批次操作保持穩定

- **WHEN** 八種角色已全關，使用者再次點「全部隱藏」
- **THEN** 角色、摘要、外框、viewport 與正式 Review 資料 SHALL 維持原值
- **AND** visibility change callback、命中失效與 render request MUST NOT 被呼叫

#### Scenario: Batch no-op 修正摘要但不重繪

- **WHEN** 八個角色已全關，但衍生摘要暫時不是「已顯示 0/8」，使用者再次點「全部隱藏」
- **THEN** 系統 SHALL 從目前八角色 snapshot 將摘要修正為「已顯示 0/8」
- **AND** MUST NOT 呼叫 visibility change callback、invalidate hit index、request render 或保存偏好
- **AND** 角色、外框、viewport 與正式資料 SHALL 保持不變

#### Scenario: 批次最終角色值於原保存時機寫入

- **WHEN** 使用者執行全部隱藏，之後正常 Pause，且本機偏好可成功保存
- **THEN** 批次操作當下 MUST NOT 立即保存；Pause SHALL 沿用既有保存動作寫入最終全關的 role map 與 auxiliary mirror
- **AND** 外框保存值 SHALL 維持使用者原設定，MUST NOT 新增 expanded 或摘要欄位

## MODIFIED Requirements

### Requirement: 各構件角色可獨立顯示或隱藏

DXF Review 的圖面預覽 SHALL 提供一個可理解的「顯示項目」控制區，使用者 SHALL 能透過展開入口取得「圍令」、「支撐」、「斜撐」、「中間柱」、「托梁」、「角撐」、「連續壁」與「輔助線」八個獨立開關。每個開關 SHALL 只控制對應角色的預覽內容；切換一個角色 MUST NOT 同時改變其他角色的開關狀態。明確的「全部顯示／全部隱藏」操作 SHALL 依批次操作 Requirement 同時設定八種角色，不屬於單一角色切換。

當沒有可用的已保存偏好時，八個角色 SHALL 全部預設為顯示。「忽略」角色 MUST NOT 出現在顯示項目中，也 MUST NOT 因本 capability 顯示於預覽。

此 Requirement 是 Presentation 行為，不是 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 開啟預覽時提供完整角色控制

- **WHEN** 使用者開啟 DXF Review 圖面預覽
- **THEN** 使用者 SHALL 能從顯示項目入口展開圍令、支撐、斜撐、中間柱、托梁、角撐、連續壁與輔助線
- **AND** 每個角色 SHALL 可獨立切換

#### Scenario: 關閉單一工程構件角色

- **WHEN** 使用者關閉「斜撐」且其他角色維持開啟
- **THEN** 預覽 SHALL 隱藏斜撐的基礎工程構件與斜撐來源外框
- **AND** 圍令、支撐、中間柱、托梁、角撐、連續壁與輔助線的開關及基礎可見性 MUST 維持原值

#### Scenario: 關閉來源型角色

- **WHEN** 使用者關閉「連續壁」或「輔助線」
- **THEN** 預覽 SHALL 隱藏該角色的來源幾何與文字
- **AND** MUST NOT 隱藏其他角色的來源或工程構件

#### Scenario: 沒有保存偏好時全部顯示

- **WHEN** 本機沒有有效的角色顯示偏好
- **THEN** 八個角色 SHALL 全部為顯示狀態
- **AND** 使用者 SHALL 可展開面板後個別關閉任一角色

### Requirement: 顯示控制須維持既有 Preview 視窗工作區契約

新增顯示控制 MUST NOT 提高 Preview 既有 `640×480` 最小尺寸。Preview SHALL 繼續使用既有 `1100×800` 預設 geometry，並在讀取已保存 geometry 時依目前有效工作區調整位置與尺寸；本 capability 不建立 `1024×768` 的額外 Preview 尺寸保證，也不改變 Review 主視窗的最小尺寸。

在 `640×480` 時，收合控制列 SHALL 維持單行且可操作；展開後八種角色、批次按鈕、外框說明及既有基本入口 SHALL 可完整使用，MUST NOT 因文字或按鈕裁切而不可操作。收合後的 canvas 可用高度 SHALL 大於展開時，展開時 canvas SHALL 仍可縮放、平移與選取。

顯示項目入口、原始外框、展開後角色與批次按鈕 SHALL 可透過鍵盤 Tab 導覽及原生控制的標準啟動鍵操作；收合的 body 與 children MUST NOT 留在 Tab 路徑。若收合時鍵盤焦點位於 body 本身或其 descendant，系統 SHALL 在隱藏 body **之前** 把焦點移回顯示項目入口，再收合並更新 expanded 狀態與文字。展開 SHALL 恢復 body 原布局、更新 expanded 狀態與文字，但 MUST NOT 主動把焦點移到第一個角色；使用者之後 Tab 才進入展開 controls。

焦點為 None、focus widget 已銷毀或無法查詢時，系統 SHALL 安全完成仍存活面板的收合，MUST NOT 因焦點查詢／轉移失敗向使用者拋錯。焦點本來在原始外框、Canvas 或其他外部 widget 時，展開／收合 MUST NOT 搶焦點。

新控制區 MUST NOT 綁 Escape，或新增全域 Space／Return binding；toggle SHALL 使用原生 ttk.Button 標準鍵盤行為。Escape SHALL 保留既有 active tool 取消語意，展開／收合本身 MUST NOT 取消工具、改 selection、改工程 focus exception、主動 fit 或清空 viewport bounds。布局變更引發的 Canvas Configure SHALL 只沿用既有 scheduler，不建立第二條 render／resize 流程。

#### Scenario: Preview 最小尺寸仍可操作顯示控制

- **WHEN** Preview 使用既有 `640×480` 最小尺寸
- **THEN** 使用者 SHALL 能操作原始外框並透過展開入口操作八個角色與批次按鈕
- **AND** 新控制區 MUST NOT 遮蔽或取代既有定位、座標、操作提示或 Preview canvas 的基本操作入口
- **AND** 收合時 SHALL 提供比展開時更多的 canvas 高度

#### Scenario: Preview geometry 仍受有效工作區限制

- **WHEN** 系統使用 `1100×800` 預設 geometry 或還原已保存的 Preview geometry
- **THEN** 視窗 SHALL 沿用既有有效工作區調整行為
- **AND** 新控制區 MUST NOT 改變 geometry 的保存格式或另建第二份視窗尺寸狀態

#### Scenario: 鍵盤操作與收合焦點

- **WHEN** 使用者以鍵盤展開、操作角色，再於面板內有焦點時收合
- **THEN** 所有展開控制 SHALL 可經 Tab 與標準啟動鍵操作
- **AND** 焦點 SHALL 先回到顯示項目入口再隱藏 body，expanded 狀態與按鈕文字 SHALL 一致，隱藏內容 MUST NOT 被 Tab 導覽
- **AND** Escape SHALL 保留原本的工具取消行為

#### Scenario: 展開不主動移焦

- **WHEN** 使用者啟動 toggle 展開面板
- **THEN** body SHALL 恢復原布局，expanded 狀態與文字 SHALL 顯示展開
- **AND** 系統 MUST NOT 主動把焦點移到第一個角色；後續 Tab SHALL 可按原生路徑進入角色與批次按鈕

#### Scenario: 外部焦點不被搶走

- **WHEN** 焦點位於原始外框、Canvas 或另一個外部 widget，面板執行展開或收合
- **THEN** 系統 MUST NOT 把焦點移到 toggle 或 body
- **AND** 角色、外框、selection、active tool、工程 focus exception 與 viewport SHALL 維持原值

#### Scenario: 無焦點或失效焦點安全收合

- **WHEN** 面板仍存活，焦點為 None，或 focus widget 已銷毀、無法查詢
- **THEN** 收合 SHALL 安全完成，body SHALL 隱藏，expanded 狀態及文字 SHALL 正確
- **AND** 系統 MUST NOT 因查詢或移焦失敗拋錯或修改正式 Review 資料

#### Scenario: Active tool 與 Escape 保持既有語意

- **WHEN** 使用者在 active tool 中展開／收合面板，之後按 Escape
- **THEN** 單純展開／收合 SHALL 保留 active tool、selection、工程 focus exception 與 viewport
- **AND** Escape SHALL 只沿用既有工具取消處理，MUST NOT 被新控制區解讀為收合或新增取消路徑
- **AND** 新控制區 MUST NOT 新增全域 Space／Return binding
