# DXF Review Layer Visibility Specification

## 閱讀導航

- **P0 現在必讀／必讀（3 項）**：「高程以實際值單選篩選圖面」、「高程顯示不得改變任何清單或工程狀態」、「顯示控制提供單行摘要與分組展開」；先理解高程單選、清單不變及既有顯示入口。
- **P1 實作前閱讀／必讀**：高程顯示涉及「高程篩選須保留參考內容並組合既有顯示資格」、「工程來源須使用可追溯的高程顯示投影」、「跨高程定位只暫時顯示目前對象」、「高程切換與更新須保持互動及生命週期一致」；修改角色控制時另讀「摘要反映顯示項目的開關狀態」、「角色可批次顯示或隱藏」。「各構件角色可獨立顯示或隱藏」、「角色可見性只能作為既有顯示資格的額外篩選」、「工程構件與來源外框使用一致的角色篩選」、「隱藏內容不得保留圖面命中」、「顯示切換不得改變 Review 真相」及「顯示控制須維持既有 Preview 視窗工作區契約」；確認角色、互動、資料與視窗邊界。
- **P1 實作前閱讀／角色高程刷新**：文末 F1～F7 依序定義 Role 等價、Elevation 等價、FULL 前去重、stale-interaction gate、獨立局部資格、Pan／生命週期與效能揭露；修改刷新時必讀。Role／Elevation 均採 Strategy A，兩個 local gate 各自維持 closed（F5）。
- **P2 需要時再讀／條件式閱讀**：「選取與錯誤定位可保留最小聚焦提示」及「Candidate／temporary overlay 只保留既有工具語意」；修改 selection、focus、candidate、temporary overlay、error source hit index 或工具切換時必讀。「顯示偏好須向後相容」；修改 DXF Import 本機 UI state 或 Review 生命週期時必讀。
- **可先跳過**：DXF recognition、材料、Solver、Project apply、成果匯出與 persistence specs；本 capability 只定義 DXF Review Preview 的 Presentation 行為。

術語：來源用途 `waler`／`waler_secondary` 均屬 `waler` 工程角色，分別表示第一層／第二層圍令組別；Preview 使用同名但獨立的 display keys。九項統稱「顯示項目」，其值由 Presentation 的本機偏好管理，不是來源分類或工程角色的新真相。

## Purpose

定義 DXF Review 預覽依工程角色獨立顯示或隱藏的使用者行為，並確保來源外框、互動命中、聚焦提示及本機偏好使用同一套可見性語意，而不改變任何正式工程或 Review 資料。

## Requirements

### Requirement: 各構件角色可獨立顯示或隱藏

DXF Review 的圖面預覽 SHALL 提供一個可理解的「顯示項目」控制區，使用者 SHALL 能透過展開入口取得「圍令（第一層）」、「圍令（第二層）」、「支撐」、「斜撐」、「中間柱」、「托梁」、「角撐」、「連續壁」與「輔助線」九個獨立開關。每個開關 SHALL 只控制對應顯示項目的預覽內容；切換一項 MUST NOT 同時改變其他顯示項目的開關狀態。明確的「全部顯示／全部隱藏」操作 SHALL 依批次操作 Requirement 同時設定九個顯示項目，不屬於單一項目切換。

當沒有可用的已保存偏好時，九個顯示項目 SHALL 全部預設為顯示。「忽略」角色 MUST NOT 出現在顯示項目中，也 MUST NOT 因本 capability 顯示於預覽。

兩組圍令 SHALL 依目前 DXF 來源分類取得顯示項目；工程角色同為 Waler MUST NOT 使兩組共用同一開關或命中集合。清單分組篩選與此 Preview 開關 SHALL 相互獨立。

此 Requirement 是 Presentation 行為，不是 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 開啟預覽時提供完整角色控制

- **WHEN** 使用者開啟 DXF Review 圖面預覽
- **THEN** 使用者 SHALL 能從顯示項目入口展開圍令（第一層）、圍令（第二層）、支撐、斜撐、中間柱、托梁、角撐、連續壁與輔助線
- **AND** 每個角色 SHALL 可獨立切換

#### Scenario: 關閉單一工程構件角色

- **WHEN** 使用者關閉「斜撐」且其他角色維持開啟
- **THEN** 預覽 SHALL 隱藏斜撐的基礎工程構件與斜撐來源外框
- **AND** 圍令（第一層）、圍令（第二層）、支撐、中間柱、托梁、角撐、連續壁與輔助線的開關及基礎可見性 MUST 維持原值

#### Scenario: 關閉來源型角色

- **WHEN** 使用者關閉「連續壁」或「輔助線」
- **THEN** 預覽 SHALL 隱藏該角色的來源幾何與文字
- **AND** MUST NOT 隱藏其他角色的來源或工程構件

#### Scenario: 沒有保存偏好時全部顯示

- **WHEN** 本機沒有有效的角色顯示偏好
- **THEN** 九個顯示項目 SHALL 全部為顯示狀態
- **AND** 使用者 SHALL 可展開面板後個別關閉任一角色

#### Scenario: 只關閉第一層圍令

- **WHEN** 使用者關閉第一層圍令，第二層與其他項目維持開啟
- **THEN** 只有第一層的基礎工程構件與符合外框資格的來源 SHALL 隱藏，第二層 SHALL 維持原顯示與命中資格
- **AND** 清單篩選、canonical problems、確認及完成資格 SHALL 保持不變

### Requirement: 角色可見性只能作為既有顯示資格的額外篩選

新增的 role visibility predicate MUST 只作為 DXF Review Presentation 的額外 filter。source geometry、source text、engineering member 或 diagnostic drawing MUST 先符合其既有 render eligibility，之後才能套用角色可見性、原始外框總開關及本 spec 明定的 overlay exception。

role visibility MUST NOT 取代、放寬或重新解釋既有 source exclusion、ignore、formal／provisional、manual repair、diagnostic drawing、確認狀態或其他顯示資格。角色開關、focus exception 及 active tool overlay 均 MUST NOT 讓既有流程判定為不可繪製的 member、source geometry、source text 或 diagnostic drawing 重新顯示。

#### Scenario: 開啟角色不能復活既有不可繪製內容

- **WHEN** 一個 member、source geometry、source text 或 diagnostic drawing 依既有 Review／repair 流程不具 render eligibility
- **AND** 使用者開啟其對應角色及「疊加工程原始外框」
- **THEN** 該內容 MUST NOT 因 role visibility 而顯示
- **AND** 其既有 source exclusion、ignore、formal／provisional、manual repair、diagnostic 或確認語意 SHALL 維持不變

#### Scenario: 角色關閉只會縮小既有可繪製集合

- **WHEN** 一個內容已通過既有 render eligibility
- **AND** 使用者關閉其角色
- **THEN** 該內容 SHALL 從 base content 隱藏
- **AND** role visibility MUST NOT 改變該內容的正式／暫定、人工修補、排除、確認或診斷狀態

#### Scenario: Focus 不得復活不具資格的來源

- **WHEN** 一個 source handle 即使存在於目前 selection 資訊中，依既有流程仍不具 render eligibility 或不屬於既有 `focus_handles` contract
- **AND** 其角色或原始外框目前關閉
- **THEN** focus exception MUST NOT 強制繪製該來源
- **AND** 該來源 MUST NOT 進入 error-source hit index

### Requirement: 工程構件與來源外框使用一致的角色篩選

內容通過既有 render eligibility 後，對圍令（第一層）、圍令（第二層）、支撐、斜撐、中間柱、托梁與角撐等具有正式工程 member 的角色，角色開關 SHALL 控制該角色的基礎工程構件顯示。適用中心高程的 Waler、Strut、Brace、CornerBrace、Beam SHALL 另須通過目前高程條件，才能顯示其基礎幾何、標籤及樣式；中間柱 SHALL 不受高程限制。原始來源幾何 SHALL 同時滿足原繪製資格、角色開啟、「疊加原始外框」開啟及適用的來源高程投影，才作為基礎來源顯示。關閉「疊加原始外框」MUST NOT 隱藏仍符合角色及高程條件的正式工程 member。

連續壁與輔助線沒有對應的正式工程 member，其顯示項目開關 SHALL 直接控制各自的來源幾何與來源文字，且 SHALL 不受「疊加原始外框」總開關或高程條件影響。顯示控制 MUST 使用目前 Review result 已提供的正式工程角色及來源用途分類；MUST NOT 從 layer name 文字、顏色、構件 ID 格式或幾何鄰近關係猜測角色／組別或高程。

同一組圍令的正式構件、provisional／diagnostic drawing、HATCH boundary、等價 LINE evidence 及未解析來源 SHALL 使用一致的組別 predicate，再按其目前構件或合格來源候選的實際高程與明確來源對應套用高程條件，不得以組別推定整組高程。來源對應多個適用對象或沒有目前對應時，SHALL 依「工程來源須使用可追溯的高程顯示投影」處理。高程為「全部」時 SHALL 不增加高程限制，維持既有角色／外框基礎顯示效果。

既有 render eligibility、focus 及 active-tool 例外 SHALL 繼續適用；跨高程例外 SHALL 限於「跨高程定位只暫時顯示目前對象」所授權的內容，MUST NOT 因分組、來源共用或高程切換讓原本不具繪製資格的內容復活。

#### Scenario: 工程角色與原始外框同時開啟

- **WHEN** 「圍令（第二層）」與「疊加原始外框」皆為開啟、第一層關閉，且高程為全部或該第二層圍令符合目前高程條件
- **THEN** 預覽 SHALL 顯示該第二層圍令正式工程 member
- **AND** SHALL 依其來源高程投影顯示符合條件的第二層圍令原始來源外框，第一層仍依關閉與既有 focus 例外處理

#### Scenario: 只關閉原始外框

- **WHEN** 「支撐」維持開啟、支撐符合目前高程條件，且使用者關閉「疊加原始外框」
- **THEN** 預覽 SHALL 繼續顯示該支撐正式工程 member
- **AND** SHALL 隱藏支撐原始來源外框，除非該來源符合本 spec 的最小聚焦提示例外

#### Scenario: 角色關閉優先於原始外框總開關

- **WHEN** 「疊加原始外框」開啟但「角撐」關閉，不論目前高程選值為何
- **THEN** 預覽 SHALL 隱藏角撐的基礎工程 member 與原始來源外框
- **AND** MUST NOT 因總開關開啟或高程匹配而顯示未聚焦的角撐來源

#### Scenario: 來源型角色不受外框總開關影響

- **WHEN** 「疊加原始外框」關閉但「連續壁」與「輔助線」開啟，不論目前高程選值為何
- **THEN** 預覽 SHALL 繼續顯示連續壁與輔助線的來源內容
- **AND** 關閉其中一個角色 SHALL 只隱藏該角色

#### Scenario: 角色與外框開啟仍須符合高程

- **WHEN** 某支撐的角色與外框開關皆開啟，但它及其獨立來源不符合目前高程，且沒有合法聚焦或工具例外
- **THEN** 該支撐的基礎幾何、標籤及來源外框 SHALL 全部隱藏
- **AND** 切回全部 SHALL 恢復原角色／外框顯示效果，不改任何清單、正式高程或角色開關

### Requirement: 選取與錯誤定位可保留最小聚焦提示

角色或原始外框被隱藏時，系統 SHALL 保留既有 selection／focus contract 所要求的最小可見提示：目前選取且依既有流程具顯示資格的正式 member MAY 以 selection overlay 顯示，但其未選取同角色基礎內容 MUST 維持隱藏；目前選取 ReviewItem 的 `focus_handles` 若依既有錯誤來源規格需要強制繪製，SHALL 只顯示既有 focus contract 授權且先通過 render eligibility 的對應來源，不得重新顯示同角色的其他內容，也不得自動改變任何角色開關。

解除選取或 focus 後，例外顯示 SHALL 立即消失並回到目前角色與原始外框設定。聚焦例外所實際繪製的 error／critical source SHALL 依 `dxf-review-preview-error-selection` 的既有規則維持可命中。

#### Scenario: 從清單選取已隱藏角色的正式構件

- **WHEN** 一個正式支撐角色目前關閉
- **AND** 使用者從既有構件清單選取其中一支支撐
- **THEN** 系統 MAY 顯示該支撐的 selection overlay 供定位
- **AND** 其他支撐基礎內容 MUST 維持隱藏
- **AND** 「支撐」開關 MUST 維持關閉

#### Scenario: 隱藏角色中的錯誤來源被聚焦

- **WHEN** 一個角色目前關閉
- **AND** 使用者從既有問題或構件清單選取該角色的 unresolved error／critical ReviewItem
- **THEN** Preview SHALL 只強制繪製該 ReviewItem 的既有 `focus_handles`
- **AND** 這些實際繪製的來源 SHALL 維持可命中
- **AND** 同角色其他未聚焦來源 MUST 維持隱藏

#### Scenario: 解除聚焦後恢復隱藏

- **WHEN** 某來源只因目前 selection／focus 例外而顯示
- **AND** 使用者解除或切換該 selection／focus
- **THEN** 該來源 SHALL 依目前角色與原始外框設定重新隱藏
- **AND** 系統 MUST NOT 自動開啟其角色開關

### Requirement: Candidate／temporary overlay 只保留既有工具語意

candidate／temporary overlay 屬於目前互動或修補工具的暫時提示，可不受 base role filter 影響，但只有目前正在執行的既有工具流程 SHALL 顯示該流程必要的 overlay。既有工具流程包括已選取可編輯 member 後的 candidate selection、起終點修改，以及既有 manual repair／adjustment preview；role visibility MUST NOT 建立新的工具入口、候選資格或 overlay 類型。

這些 overlay MUST NOT 使同角色其他 base member、source geometry 或 source text 重新顯示。candidate point SHALL 保留既有 candidate hit target、合法性篩選及相對 error-source selection 的優先序，但 MUST NOT 因本 change 成為正式 member 或 error-source hit target。temporary overlay MUST NOT 成為正式 member 或 error-source hit target；若既有工具規格已明確定義其他互動命中行為，系統 SHALL 保留該既有 contract，不得由 role visibility 擴張。

工具取消、完成或切換至其他工具／修補 context 後，對應 temporary overlay、candidate overlay 與暫時命中集合 MUST 立即消失。顯示任何暫時 overlay MUST NOT 自動修改角色開關，也 MUST NOT 改變 formal／provisional truth、manual repair eligibility、confirmation、Review result 或 dirty state。

#### Scenario: 隱藏角色仍可顯示目前工具必要的候選提示

- **WHEN** 使用者已在既有 candidate selection 或修補工具中選取一個合法目標
- **AND** 使用者關閉該目標的角色
- **THEN** Preview MAY 繼續顯示目前工具完成互動所需的 candidate／temporary overlay
- **AND** 同角色其他 base member、source geometry 與 source text MUST 維持隱藏
- **AND** 該角色開關 MUST 維持關閉

#### Scenario: Candidate point 保留既有命中但不改變命中身分

- **WHEN** active tool 顯示一個依既有規格合法的 candidate point
- **THEN** 該點 SHALL 維持既有 candidate hit target 與點擊優先序
- **AND** MUST NOT 被加入正式 member hit lines 或 error-source hit index
- **AND** 選取該點 MUST NOT 使 provisional／temporary geometry 成為 formal member

#### Scenario: Temporary overlay 不建立新的正式命中

- **WHEN** active repair／adjustment tool 顯示待修改線、候選幾何或其他 temporary overlay
- **THEN** 該 overlay MUST NOT 成為正式 member 或 error-source hit target
- **AND** 除非既有工具規格另有明定，該 overlay MUST NOT 新增其他命中行為

#### Scenario: 工具結束後立即清除暫時提示

- **WHEN** 使用者取消、完成目前工具，或切換至其他工具／修補 context
- **THEN** 前一工具的 candidate／temporary overlay 與暫時命中集合 MUST 立即消失
- **AND** base content SHALL 依目前 render eligibility、角色與原始外框設定重新投影

### Requirement: 隱藏內容不得保留圖面命中

角色可見性改變後，正式 member 與 error／critical source 的圖面命中範圍 MUST 與目前實際繪製內容一致。被角色開關隱藏且不符合聚焦例外的內容 MUST NOT 由點擊或 hover 命中。任何依賴 source visibility 的 index SHALL 在角色、原始外框或 focus 狀態改變時立即失效，且不得使用切換前的 stale screen coordinates。

切換顯示項目 SHALL 保留目前 viewport、zoom 與 pan；系統 MUST NOT 因單次顯示切換自動重新 fit。若使用者之後明確執行「顯示全部」或等價操作，系統 SHALL 以當時實際可見的基礎內容與必要聚焦內容計算範圍。即使九個顯示項目全部關閉，預覽 SHALL 保持可操作且不得視為匯入或 Review 錯誤。

#### Scenario: 隱藏正式構件後不能從圖面命中

- **WHEN** 使用者關閉「圍令（第一層）」
- **AND** 某支第一層圍令未因目前 selection overlay 顯示
- **THEN** 該圍令 MUST NOT 成為圖面點擊或 hover 的正式 member 命中目標

#### Scenario: 隱藏來源後錯誤命中索引失效

- **WHEN** error／critical source 原本可見且已建立圖面命中索引
- **AND** 使用者關閉該來源的角色或原始外框，使其不再實際繪製
- **THEN** 舊命中索引 MUST 立即失效
- **AND** 該來源在舊螢幕位置 MUST NOT 被命中

#### Scenario: 切換角色保留 viewport

- **WHEN** 使用者已平移或縮放 Preview
- **AND** 使用者開啟或關閉任一角色
- **THEN** 目前 viewport、zoom 與 pan SHALL 維持不變
- **AND** Preview SHALL 只更新受影響的可見內容與互動投影

#### Scenario: 全部角色關閉仍可繼續 Review

- **WHEN** 使用者關閉九個顯示項目
- **THEN** Preview SHALL 接受沒有基礎圖面內容的顯示狀態
- **AND** Review 清單、問題明細、完成條件與其他操作 MUST NOT 因此失敗或被清除

### Requirement: 顯示切換不得改變 Review 真相

角色與原始外框的顯示切換 MUST 只改變 Presentation 擁有的可見性、render、viewport interaction 與本機 UI preference。系統 MUST NOT 修改 DXF layer classification、recognition result、validation messages、ReviewItems、formal members、source geometry、connections、confirmation、source exclusion、manual repair、coordinate state、import mode、Project rows、Solver inputs、paused Review state、Project persistence 或 dirty state。

顯示切換 MUST NOT 改變問題數量、blocking truth、完成按鈕合法性、來源排除 eligibility 或修補 eligibility；隱藏內容不等同於排除、刪除或確認內容。

#### Scenario: 關閉角色只有顯示副作用

- **WHEN** 使用者關閉任一構件角色
- **THEN** 對應內容 SHALL 從 Preview 基礎顯示與命中範圍移除
- **AND** DXF Review result、ReviewItems、messages、members、connections 與 source geometry SHALL 維持不變
- **AND** Project、Solver、persistence 與 dirty state SHALL 維持不變

#### Scenario: 隱藏錯誤來源不解除阻擋

- **WHEN** 使用者隱藏具有 blocking error 或 critical 診斷的角色
- **THEN** 該診斷的 severity、數量與 blocking truth SHALL 維持不變
- **AND** 完成 Review 的合法性 MUST NOT 因圖面隱藏而改變

#### Scenario: 隱藏來源不等同於排除

- **WHEN** 使用者關閉任一角色或「疊加原始外框」
- **THEN** 系統 MUST NOT 新增、移除或提交任何 source exclusion decision
- **AND** 再次顯示後 SHALL 使用相同的目前 Review result 繪製內容

### Requirement: 顯示控制須維持既有 Preview 視窗工作區契約

新增顯示控制 MUST NOT 提高 Preview 既有 `640×480` 最小尺寸。Preview SHALL 繼續使用既有 `1100×800` 預設 geometry，並在讀取已保存 geometry 時依目前有效工作區調整位置與尺寸；本 capability 不建立 `1024×768` 的額外 Preview 尺寸保證，也不改變 Review 主視窗的最小尺寸。

在 `640×480` 時，收合控制列 SHALL 維持單行且可操作；展開後九個顯示項目、批次按鈕、外框說明及既有基本入口 SHALL 可完整使用，MUST NOT 因文字或按鈕裁切而不可操作。收合後的 canvas 可用高度 SHALL 大於展開時，展開時 canvas SHALL 仍可縮放、平移與選取。

顯示項目入口、原始外框、展開後角色與批次按鈕 SHALL 可透過鍵盤 Tab 導覽及原生控制的標準啟動鍵操作；收合的 body 與 children MUST NOT 留在 Tab 路徑。若收合時鍵盤焦點位於 body 本身或其 descendant，系統 SHALL 在隱藏 body **之前** 把焦點移回顯示項目入口，再收合並更新 expanded 狀態與文字。展開 SHALL 恢復 body 原布局、更新 expanded 狀態與文字，但 MUST NOT 主動把焦點移到第一個角色；使用者之後 Tab 才進入展開 controls。

焦點為 None、focus widget 已銷毀或無法查詢時，系統 SHALL 安全完成仍存活面板的收合，MUST NOT 因焦點查詢／轉移失敗向使用者拋錯。焦點本來在原始外框、Canvas 或其他外部 widget 時，展開／收合 MUST NOT 搶焦點。

新控制區 MUST NOT 綁 Escape，或新增全域 Space／Return binding；toggle SHALL 使用原生 ttk.Button 標準鍵盤行為。Escape SHALL 保留既有 active tool 取消語意，展開／收合本身 MUST NOT 取消工具、改 selection、改工程 focus exception、主動 fit 或清空 viewport bounds。布局變更引發的 Canvas Configure SHALL 只沿用既有 scheduler，不建立第二條 render／resize 流程。

#### Scenario: Preview 最小尺寸仍可操作顯示控制

- **WHEN** Preview 使用既有 `640×480` 最小尺寸
- **THEN** 使用者 SHALL 能操作原始外框並透過展開入口操作九個顯示項目與批次按鈕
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

### Requirement: 顯示偏好須向後相容

系統 SHALL 將角色可見性保存於既有 DXF Import 的本機 UI preference，並在下一次開啟 DXF Review 時恢復。保存 SHALL 沿用既有 Review lifecycle，在完成、暫停或取消／關閉 Review 時執行；單純隱藏 Preview 子視窗 MUST NOT 被視為新的立即寫檔時機，但本次執行中的 control state 與 geometry SHALL 保留。此偏好 MUST NOT 寫入 Project 或 paused Review payload。

讀取舊版 preference 時，既有「輔助線」設定 SHALL 繼續套用於輔助線角色；不存在的其他角色鍵 SHALL 個別 fallback 為顯示。未知角色鍵 SHALL 被忽略。若 preference 缺失、格式錯誤或無法讀取，系統 SHALL 使用安全預設值繼續開啟 Review，不得拒絕匯入或改變正式資料。保存失敗 SHALL 保留本次執行中的顯示狀態並靜默保護正式資料，但不保證跨執行恢復。

對舊 `role_visibility.waler`，系統 SHALL 保留其值作為第一層偏好。第二層沒有保存值時 SHALL 預設顯示，MUST NOT 複製第一層的隱藏值；若已保存有效第二層值則 SHALL 使用該值。未知鍵及無效值 SHALL 延續個別安全 fallback。

#### Scenario: 舊圍令隱藏偏好只影響第一層

- **WHEN** 舊偏好包含合法的 `waler=False`，沒有第二層顯示值
- **THEN** 第一層 SHALL 關閉、第二層 SHALL 預設開啟，其餘項目 SHALL 依各自偏好或 fallback 處理
- **AND** MUST NOT 修改 DXF 圖層分類或隱藏第二層來源作為相容處理

#### Scenario: 兩組偏好各自恢復

- **WHEN** 使用者保存第一層開啟及第二層關閉，之後重新開啟 Review
- **THEN** 兩組 SHALL 各自恢復保存值，摘要 SHALL 以完整九項最終 snapshot 推導

#### Scenario: 重新開啟時恢復角色偏好

- **WHEN** 使用者關閉斜撐與輔助線並正常完成、暫停或關閉 DXF Review
- **AND** 下一次開啟 DXF Review 時本機 preference 可正常讀取
- **THEN** 斜撐與輔助線 SHALL 恢復為關閉
- **AND** 其他角色 SHALL 恢復各自保存的狀態

#### Scenario: 只隱藏 Preview 不新增保存時機

- **WHEN** 使用者切換角色後只關閉或隱藏 Preview 子視窗，但尚未完成、暫停或取消／關閉 Review
- **THEN** 本次執行中的角色 control state SHALL 保留並於重新開啟 Preview 時繼續套用
- **AND** 系統 MUST NOT 因本 capability 要求立即寫入本機 UI preference

#### Scenario: 舊版偏好缺少新角色

- **WHEN** 系統讀取只包含既有原始外框與輔助線設定的舊版 preference
- **THEN** 既有輔助線設定 SHALL 套用於「輔助線」角色
- **AND** 圍令（第一層）、圍令（第二層）、支撐、斜撐、中間柱、托梁、角撐與連續壁 SHALL fallback 為顯示

#### Scenario: 無效偏好安全回復預設

- **WHEN** 本機 preference 缺失、格式錯誤或無法讀取
- **THEN** 系統 SHALL 以九個顯示項目全部顯示的安全預設開啟 Preview
- **AND** MUST NOT 因 preference 問題拒絕 Review、修改 Project 或標記 dirty

#### Scenario: 顯示偏好不進入專案資料

- **WHEN** 使用者切換角色顯示後暫停或保存 Project
- **THEN** Project 與 paused Review payload MUST NOT 新增角色顯示欄位
- **AND** 角色可見性 SHALL 只由本機 UI preference 恢復

### Requirement: 顯示控制提供單行摘要與分組展開

DXF Review Preview SHALL 提供一行顯示控制，包含具文字名稱及展開／收合提示的「顯示項目」按鈕、角色摘要與獨立的「原始外框」開關。新 Review 首次開啟 Preview 時面板 SHALL 預設收合；收合狀態 SHALL 隱藏九個顯示項目控制與批次按鈕，且 MUST NOT 改變角色值、外框值或圖面顯示內容。

使用者展開後 SHALL 在同一 Preview 視窗內看到「工程構件」的圍令（第一層）、圍令（第二層）、支撐、斜撐、中間柱、托梁、角撐，以及「背景參考」的連續壁與輔助線。角色 SHALL 保留文字名稱；系統 MUST NOT 依目前構件數量省略任一角色。面板 SHALL 提供「原始外框：疊加工程構件的 DXF 來源外框。」用途說明。「原始外框」SHALL 保留既有「疊加工程原始外框」的完整語意。

展開／收合 MUST NOT 改變正式 Review 資料、selection、active tool 或問題狀態，也 MUST NOT 清空既有 viewport bounds 或主動 fit 圖面。Canvas 因布局變更需要重繪時 SHALL 沿用既有 resize 行為，不另行重設縮放或平移。

本 Requirement 的「新的 Review」SHALL 指新建立 Dialog／Workflow 的 live Review session，不以 DXF 檔案名稱、fingerprint、snapshot revision 或記憶體 result cache 判定。同一 live session 的 Preview iconify／deiconify、重新繪圖、selection 同步與 snapshot 更新 SHALL 保留當次展開或收合狀態，MUST NOT 被當作新 session 而 reset。

Pause SHALL 沿用既有關閉 live session 的行為；Resume（包括 same-fingerprint cache Resume 及 disk Resume）SHALL 開啟新的 live Review session，面板預設收合。新 session 的九個顯示項目與外框 SHALL 依既有本機偏好載入及 fallback 恢復；收合初始化本身 MUST NOT 重設角色、外框或摘要來源，不呼叫 visibility projection、命中失效、render request、fit、dirty 或偏好寫入。Dialog 原有的初次 projection／Resume 流程 SHALL 繼續運作，MUST NOT 因新增 reset 要求被抑制。

展開狀態 MUST NOT 新增至本機保存偏好、Project 或 paused Review payload；也 MUST NOT 從 paused Review 還原。

#### Scenario: 新 Review 預設只有一行控制

- **WHEN** 新 Review 首次開啟 Preview
- **THEN** 系統 SHALL 顯示單行的顯示項目入口、摘要與原始外框開關
- **AND** 九個顯示項目與批次按鈕 SHALL 收合，但既有顯示偏好 SHALL 已套用於圖面

#### Scenario: 展開後完整分組

- **WHEN** 使用者啟動「顯示項目」入口
- **THEN** 系統 SHALL 在同視窗展開七個工程構件顯示分類、兩種背景參考、批次按鈕與外框用途說明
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

- **WHEN** 前一 live Review 曾展開面板且已結束，使用者開啟另一個 live Review，且本機偏好為六個顯示項目開啟、外框關閉
- **THEN** 新面板 SHALL 預設收合
- **AND** 六個顯示項目開啟及外框關閉 SHALL 依既有本機偏好恢復，摘要 SHALL 為「已顯示 6/9」
- **AND** 收合初始化 MUST NOT 將角色強制全開或清除摘要來源

#### Scenario: Pause 後相同 fingerprint Resume 屬新 live session

- **WHEN** 展開的 live Review 已 Pause，於既有保存時機成功保存六個顯示項目開啟及外框關閉，使用者 Resume 相同 fingerprint 並沿用 result cache
- **THEN** Resume SHALL 建立新的 live Review session，面板 SHALL 收合
- **AND** 六個顯示項目開啟、外框關閉與「已顯示 6/9」SHALL 從本機偏好恢復，MUST NOT 恢復舊 expanded 值

#### Scenario: Disk Resume 同樣預設收合

- **WHEN** 使用者從磁碟保存的 paused Review Resume，沒有可用的記憶體 result cache
- **THEN** 系統 SHALL 建立新的 live Review session，面板 SHALL 收合
- **AND** 九個顯示項目、外框與摘要 SHALL 依既有本機偏好及 fallback 建立，MUST NOT 從 paused Review 讀取顯示或 expanded 值

#### Scenario: 初始化收合沒有新增投影或保存副作用

- **WHEN** 新 Dialog 的收合初始值被安裝，尚未執行既有初次圖面 projection
- **THEN** 單獨的收合初始化 MUST NOT 呼叫 visibility projection、invalidate hit index、request render、fit、dirty 或偏好保存
- **AND** 它 MUST NOT 修改已依偏好建立的角色、外框或摘要來源
- **AND** 後續既有初次圖面 projection SHALL 按原流程運作

### Requirement: 摘要反映顯示項目的開關狀態

摘要 SHALL 顯示「已顯示 N/9」，其中 N 為九個顯示項目目前開啟的數量，0 <= N <= 9。摘要 SHALL 只從當前九個顯示項目開關的完整 snapshot 推導，MUST NOT 保存第二份角色數量或可見角色集合。摘要的 StringVar／文字 MUST NOT 作為角色 truth 或反向更新角色。

初始化／恢復偏好 SHALL 先 sanitize 完整九個顯示項目的 map，完成全部角色變數的建立／寫入後，才依最終 snapshot 更新第一個可見摘要；MUST NOT 模擬九次 checkbox 點擊或新增偏好保存時機。初始圖面 SHALL 沿用既有 projection 流程。

單一角色 UI 切換 SHALL 先更新該角色開關，再從完整 snapshot 更新摘要，最後執行一次既有 visibility projection。批次更新與其他正式程式式角色更新 SHALL 先寫完目標角色值，再從最終完整 snapshot 更新摘要；有差異才投影一次。摘要 SHALL 在初次建立、角色單次切換與批次操作後立即與角色狀態一致，並在收合與展開時保持可見。

原始外框、實際構件數、來源數、選取或錯誤聚焦例外、candidate／temporary overlay MUST NOT 納入 N。外框切換 MUST NOT 改變摘要數量。Canvas rebuild MUST NOT 修改角色值，亦不得從圖上可見內容反推摘要。

#### Scenario: 偏好恢復後初次摘要為六角色

- **WHEN** 本機偏好合法指定斜撐、輔助線及第二層圍令關閉，其他六項開啟
- **THEN** 初次可見摘要 SHALL 為「已顯示 6/9」且相應九個開關 SHALL 一致
- **AND** 系統 MUST NOT 顯示暫時的「已顯示 9/9」或逐項恢復的中間摘要

#### Scenario: 關閉兩項後初次摘要為七項

- **WHEN** 本機偏好合法指定斜撐與輔助線關閉，其他七項開啟
- **THEN** 初次可見摘要 SHALL 為「已顯示 7/9」且相應九個開關 SHALL 一致
- **AND** 系統 MUST NOT 顯示暫時的「已顯示 9/9」或逐項恢復的中間摘要

#### Scenario: Legacy auxiliary fallback 後摘要正確

- **WHEN** 舊偏好只有 `show_auxiliary=False`，沒有完整角色 map
- **THEN** 輔助線 SHALL 關閉，其他八項 SHALL fallback 為開啟，摘要 SHALL 為「已顯示 8/9」
- **AND** 若合法角色 map 明確指定 `auxiliary=True`，該值 SHALL 優先於 legacy 值，全部其他角色開啟時摘要 SHALL 為「已顯示 9/9」

#### Scenario: 全開與部分隱藏摘要

- **WHEN** 九個顯示項目全部開啟，之後使用者關閉斜撐與輔助線
- **THEN** 摘要 SHALL 從「已顯示 9/9」變為「已顯示 7/9」
- **AND** 收合後 SHALL 仍顯示「已顯示 7/9」

#### Scenario: 空角色仍計入摘要

- **WHEN** 九個顯示項目皆開啟，但 DXF 沒有角撐構件或來源
- **THEN** 摘要 SHALL 顯示「已顯示 9/9」
- **AND** 角撐控制 SHALL 仍可獨立切換

#### Scenario: 外框與聚焦例外不影響摘要

- **WHEN** 九個顯示項目全部關閉，原始外框仍開啟，且圖上有既有契約允許的聚焦或工具提示
- **THEN** 摘要 SHALL 顯示「已顯示 0/9」
- **AND** 使用者切換原始外框後摘要 SHALL 仍為「已顯示 0/9」

#### Scenario: Selection 與工具提示改變不反寫摘要

- **WHEN** 使用者的顯示項目 map 為六項開啟，之後改變 selection、focus、candidate／temporary overlay 或重建 canvas
- **THEN** 九個顯示項目 SHALL 維持原值，摘要 SHALL 維持「已顯示 6/9」
- **AND** 實際聚焦或 overlay 顯示 SHALL 沿用原有契約，不影響 N

### Requirement: 角色可批次顯示或隱藏

展開面板 SHALL 提供「全部顯示」與「全部隱藏」，分別將九個顯示項目設為開啟與關閉。批次操作 MUST NOT 改變原始外框值；摘要與圖面 SHALL 依最終角色集合更新，MUST NOT 顯示逐個角色更新的中間狀態。

批次操作 SHALL 沿用既有 render eligibility、角色／外框組合、命中失效、選取／聚焦例外、candidate／temporary overlay 與 viewport 契約，MUST NOT 因「全部隱藏」清除選取、取消工具或解除 blocking truth。重複執行已達成的批次設定 SHALL 保持狀態穩定且不得改變正式資料。

有差異的批次操作 SHALL 先完成九值，再從最終 snapshot 更新摘要並且只執行一次既有 visibility projection。無差異的 batch no-op SHALL 能從目前 snapshot 修正摘要，但 MUST NOT 呼叫 visibility change callback、invalidate hit index、request render，亦不得修改 viewport、外框或角色偏好值。

批次操作 MUST NOT 新增立即保存動作；最終 role map SHALL 仍於既有完成／Pause／取消或關閉 Review 的 UI preference 保存時機寫入，沿用既有保存失敗語意。

「全部顯示」SHALL 表示開啟角色開關，MUST NOT 觸發既有圖面範圍的「顯示全部」fit 操作。

#### Scenario: 全部隱藏保留外框設定與 Review

- **WHEN** 使用者在外框開啟、角色部分開啟的狀態點「全部隱藏」
- **THEN** 九個顯示項目 SHALL 全部關閉且摘要 SHALL 顯示「已顯示 0/9」
- **AND** 外框 SHALL 仍開啟，未聚焦的基礎內容 SHALL 隱藏且不得命中
- **AND** Review、問題、目前選取與 active tool SHALL 保留既有語意

#### Scenario: 全部顯示不開啟外框或復活排除來源

- **WHEN** 外框關閉、角色全部關閉，且目前 result 存在被排除或不具繪製資格的來源，使用者點「全部顯示」
- **THEN** 九個顯示項目 SHALL 全部開啟且摘要 SHALL 顯示「已顯示 9/9」
- **AND** 外框 SHALL 維持關閉；被排除或不具資格的來源 MUST NOT 因批次操作重新顯示
- **AND** Preview MUST NOT 自動 fit 或改變目前 viewport bounds

#### Scenario: 重複批次操作保持穩定

- **WHEN** 九個顯示項目已全關，使用者再次點「全部隱藏」
- **THEN** 角色、摘要、外框、viewport 與正式 Review 資料 SHALL 維持原值
- **AND** visibility change callback、命中失效與 render request MUST NOT 被呼叫

#### Scenario: Batch no-op 修正摘要但不重繪

- **WHEN** 九個顯示項目已全關，但衍生摘要暫時不是「已顯示 0/9」，使用者再次點「全部隱藏」
- **THEN** 系統 SHALL 從目前九個顯示項目的 snapshot 將摘要修正為「已顯示 0/9」
- **AND** MUST NOT 呼叫 visibility change callback、invalidate hit index、request render 或保存偏好
- **AND** 角色、外框、viewport 與正式資料 SHALL 保持不變

#### Scenario: 批次最終角色值於原保存時機寫入

- **WHEN** 使用者執行全部隱藏，之後正常 Pause，且本機偏好可成功保存
- **THEN** 批次操作當下 MUST NOT 立即保存；Pause SHALL 沿用既有保存動作寫入最終全關的 role map 與 auxiliary mirror
- **AND** 外框保存值 SHALL 維持使用者原設定，MUST NOT 新增 expanded 或摘要欄位

### Requirement: 高程以實際值單選篩選圖面

DXF 匯入／Review Preview SHALL 在既有顯示控制附近提供具有「高程」標示的唯讀單選控制，選項 SHALL 包含「全部」、「未設定」及目前未排除的 Waler、Strut、Brace、CornerBrace、Beam 與其合格來源候選實際有效中心高程。合格來源候選 SHALL 限於目前工程來源清冊中已有正式高程查詢的對象，不將任意原始線當成可設定構件。主畫面預覽 MUST NOT 因本功能增加控制或篩選。

數值選項 SHALL 依整數 mm 去重並由數值小到大排序，以 m 固定顯示三位小數及單位；零、正值、負值 SHALL 皆可選。比對 SHALL 使用保存的整數 mm 完全相等，不採容差、四捨五入或區間。「全部」 SHALL 不施加高程限制；「未設定」 SHALL 包含目前適用但尚無有效高程的構件，包括仍待重新確認的歷史值，MUST NOT 把真實 `0.000 m` 視為未設定。

選項與匹配 SHALL 依目前構件及合格來源候選的實際值；已明確合併的來源 SHALL 使用正式高程查詢所解析的唯一 owner 值，顯示層 MUST NOT 建立或分離 assignment。系統 MUST NOT 從歷史批次組值、第一／第二層組別、清單可見性、角色開關、名稱、材料、XY 或 DXF Z 推導。沒有目前構件或合格來源候選可對應的 dormant／disabled 歷史記錄 MUST NOT 產生選項。

新建合格構件依既有工程初始化取得的 `0.000 m` SHALL 作為真實數值參與篩選。舊檔、續作缺值、來源失配或 requires_review SHALL 依其正式查詢歸未設定；顯示功能 MUST NOT 自行初始化、補零、採用舊值或改變高程工程資格。

#### Scenario: 實際值去重且零值獨立

- **WHEN** 目前構件高程包含 `-3500`、`-3500`、`0`、`1200` mm 及缺值
- **THEN** 控制 SHALL 提供「全部」、「未設定」、「-3.500 m」、「0.000 m」、「1.200 m」，數值各只出現一次
- **AND** 選「0.000 m」 SHALL 只匹配真實零值；缺值 SHALL 只在全部或未設定下通過高程篩選

#### Scenario: 個別例外依實際值而非批次歷史

- **WHEN** 第一組歷史值為 `-3.500 m`，其中一支 Strut 已個別設為 `-3.700 m`，使用者選 `-3.500 m`
- **THEN** 該 Strut 的基礎圖面 SHALL 隱藏，其他實際值等於 `-3.500 m` 的適用構件 SHALL 通過高程篩選
- **AND** 角色關閉或既有清單分組 MUST NOT 刪除另一個仍存在的實際高程選項

#### Scenario: 待確認歷史值不冒充有效高程

- **WHEN** 某目前構件保留 `-3500` mm 歷史值，但該值仍須重新確認
- **THEN** 該構件 SHALL 歸「未設定」，不得因該歷史值通過 `-3.500 m` 篩選或產生有效數值選項

#### Scenario: 新建零值與舊檔缺值依原工程資料區分

- **WHEN** 全新匯入的合格對象已由既有流程取得零值，另一個舊檔／續作對象仍缺值或待確認
- **THEN** 前者 SHALL 匹配 `0.000 m`，後者 SHALL 匹配未設定；顯示篩選 SHALL 只讀取結果，不為任一對象建立或更新高程資料

### Requirement: 高程篩選須保留參考內容並組合既有顯示資格

Waler、Strut、Brace、CornerBrace、Beam 的基礎幾何、標籤及其診斷樣式 SHALL 同時滿足既有繪製資格、角色顯示與高程條件。中間柱、連續壁、輔助線 SHALL 不受高程條件限制，包括選「未設定」時；它們 SHALL 仍受原有角色開關及適用的原始外框規則控制，MUST NOT 被強制開啟。

高程篩選 MUST NOT 放寬排除、忽略、正式／暫定、人工修補或其他既有繪製資格。原始外框總開關及選取／工具例外 SHALL 沿用原契約。高程切換 MUST NOT 改變角色值、原始外框值、顯示面板展開狀態或「已顯示 N/9」摘要；角色批次全部顯示／隱藏 MUST NOT 重設高程選項。

#### Scenario: 同高程與角色開關取交集

- **WHEN** 使用者選 `-3.500 m` 並關閉斜撐
- **THEN** 該高程斜撐 SHALL 隱藏，其他開啟角色中符合高程且具繪製資格的構件 SHALL 顯示
- **AND** 中間柱、連續壁、輔助線 SHALL 繼續依各自原開關顯示

#### Scenario: 參考內容不會被強制開啟

- **WHEN** 輔助線已關閉，使用者切換至任一高程或未設定
- **THEN** 輔助線 SHALL 維持隱藏；其他參考內容 SHALL 保持原開關效果
- **AND** 所有角色值、原始外框值與角色摘要 SHALL 不變

#### Scenario: 角色批次操作維持高程選值

- **WHEN** 高程為 `-3.500 m`，使用者操作角色的全部隱藏再全部顯示
- **THEN** 高程 SHALL 始終維持 `-3.500 m`，未聚焦的其他高程構件 MUST NOT 因角色全開而出現
- **AND** 已排除或原本不具繪製資格的來源 MUST NOT 復活

### Requirement: 工程來源須使用可追溯的高程顯示投影

工程角色來源的外框、文字與可繪製診斷來源 SHALL 在通過既有角色、外框及繪製資格後，依其與目前構件或合格來源候選的明確來源對應套用相同高程條件。幾何已有合格來源候選時，SHALL 使用該候選的正式高程查詢（含已解析的合併 owner 或無效狀態）；不得因候選值待確認而改向較大合併構件借值。沒有這類候選對應時，才 SHALL 使用目前構件的明確來源對應。系統 MUST NOT 依圖層全體、最近構件、名稱或任意第一筆記錄猜測來源高程。

一份不可分割的來源明確對應多個適用對象時，SHALL 以該對應集合的匹配聯集決定是否顯示，任一對象匹配即可顯示該來源一次；這 MUST NOT 使其他不匹配工程構件的軸線或標籤出現。既無目前構件也無合格來源候選可提供有效對應高程的工程來源 SHALL 歸未設定，在「全部」或「未設定」下依原資格顯示，具體高程下只容許必要聚焦例外。僅因尚未形成正式構件，MUST NOT 將已有有效查詢的當前來源候選歸未設定。中間柱、連續壁、輔助線的來源 SHALL 沿用參考內容規則。

#### Scenario: 構件與來源外框共同篩選

- **WHEN** 外框開啟，兩支支撐各有獨立來源且高程分別為 `-3.500`、`-6.000 m`，使用者選 `-3.500 m`
- **THEN** 只有前者的基礎軸線、標籤及外框 SHALL 顯示
- **AND** 關閉外框 SHALL 只移除其外框，不移除仍符合條件的工程軸線

#### Scenario: 共用來源只依匹配聯集顯示一次

- **WHEN** 一個來源明確對應兩個不同高程 Beam，使用者選其中一個高程
- **THEN** 匹配 Beam 的工程圖面與該共用來源 SHALL 可依原資格顯示，來源只繪製一次
- **AND** 另一 Beam 的工程軸線與標籤 MUST NOT 因共享來源出現

#### Scenario: 未辨識錯誤來源不猜配高程

- **WHEN** 具繪製資格的未解析工程錯誤來源既無目前構件、也無合格來源候選可提供有效高程，且未被聚焦
- **THEN** 該來源 SHALL 在全部或未設定下依原開關顯示，具體高程下 SHALL 隱藏
- **AND** 問題 SHALL 保留於原清單並維持原 severity／blocking，不得推定該來源屬於圖層內某個已設定高程

#### Scenario: 只有來源候選仍可按其實際高程檢視

- **WHEN** 某目前合格來源候選已有有效 `-4.000 m`，尚無正式工程構件，但其原始幾何具繪製資格
- **THEN** 高程控制 SHALL 包含 `-4.000 m`，該來源在選此值時 SHALL 依原角色／外框開關顯示，在未設定下 SHALL 不匹配
- **AND** 系統 MUST NOT 為顯示它而建立正式構件、修改清單、工程關係或 blocking

#### Scenario: 合併來源查詢與明確分離後顯示一致

- **WHEN** 兩個合格來源原本明確綁定同一正式構件高程，之後使用者沿原工程入口將其中一個來源明確改到另一高程並完成重建
- **THEN** 修改前的來源顯示 SHALL 使用共用正式 owner 的有效值；修改後 SHALL 使用最新來源／構件對應各自篩選，不沿用舊綁定或顯示編號
- **AND** 篩選本身 MUST NOT 分離、複製或改寫高程 assignment；待確認的來源亦不得借用另一個有效 owner 值

### Requirement: 跨高程定位只暫時顯示目前對象

使用者沿用原清單操作選取已被高程篩選隱藏、但仍具繪製資格的構件時，Preview SHALL 顯示該構件的最小選取高亮。必要問題來源 SHALL 只沿用目前選取問題的既有聚焦範圍；MUST NOT 顯示同高程全部構件、擴大來源範圍、自動切換高程或更改角色／外框開關。

解除或切換選取／聚焦後，前一對象的例外 SHALL 消失並回復目前篩選。高程切換 SHALL 保留既有選取及正在執行工具；候選與修補暫時提示 SHALL 僅保留既有工具所需內容，不新增候選資格或清單操作。

非選定的關聯構件高亮 MUST NOT 繼承選定構件的跨高程例外；關聯對象 SHALL 各自通過高程條件，且仍沿原有角色、繪製及工具資格顯示。中間柱 SHALL 維持無高程參考內容的例外。「全部」下的原關聯顯示行為 SHALL 保持。既有 hover 狀態 MUST NOT 成為跨高程例外；切換後若先前 hover 對象已不符合基礎顯示條件，Preview SHALL 立即移除其 hover 高亮與 tooltip，不等待下一次滑鼠移動，且 MUST NOT 為此變更任何清單狀態。

#### Scenario: 清單選取其他高程構件

- **WHEN** 篩選為 `-3.500 m`，使用者從原清單選取 `-6.000 m` 的支撐
- **THEN** Preview SHALL 暫時顯示該支撐的選取高亮，高程仍為 `-3.500 m`
- **AND** 其他未選取的 `-6.000 m` 構件 SHALL 維持隱藏，清單的既有選取操作 SHALL 維持原樣

#### Scenario: 選取跨高程問題再解除

- **WHEN** 目前選取的問題引用不同高程來源，之後使用者解除或切換該聚焦
- **THEN** 選取期間 SHALL 只按既有問題聚焦契約顯示必要來源，解除後 SHALL 依目前高程及角色／外框設定恢復
- **AND** 高程、角色及外框選值 MUST NOT 因此改變

#### Scenario: 工具中的高程切換不新增候選或取消操作

- **WHEN** 既有候選或修補工具已啟動，使用者切換高程
- **THEN** 工具、既有選取及必要暫時提示 SHALL 保留，候選合法性、命中優先序與取消行為 SHALL 維持原契約
- **AND** 其他被隱藏的基礎內容 MUST NOT 被工具例外一併開啟

#### Scenario: 關聯構件不繼承跨高程定位例外

- **WHEN** 篩選為 `-3.500 m`，選定支撐關聯的 Beam 為 `-6.000 m`，且該 Beam 並非選定對象或目前必要問題聚焦來源
- **THEN** 該 Beam 的基礎內容與關聯高亮 SHALL 都隱藏，不因支撐選取而出現
- **AND** 關聯中間柱 SHALL 繼續沿原參考內容及關聯顯示規則處理，不新增清單或工程關係變更

#### Scenario: 滑鼠未移動時也須移除失效 hover

- **WHEN** Preview 已對 `-6.000 m` 構件顯示 hover 高亮或 tooltip，使用者切換到 `-3.500 m`，期間滑鼠沒有產生新的圖面移動事件
- **THEN** 舊對象的 hover 高亮與 tooltip SHALL 在本次圖面更新消失；若該構件仍為選定對象，只保留合法的選取高亮
- **AND** 所有清單的既有 hover 標記、選取、內容與操作行為 SHALL 保持不變

### Requirement: 高程切換與更新須保持互動及生命週期一致

高程切換後，工程構件及錯誤來源的點擊／hover 目標 SHALL 與實際繪製內容一致；被隱藏且無合法聚焦例外的內容 MUST NOT 命中。高程選值、實際高程、目前構件或來源對應改變時，舊命中範圍 SHALL 失效，不得沿用舊畫面座標或來源可見性。聚焦來源及 candidate／temporary overlay 的命中身分與優先序 SHALL 沿既有規格。

切換高程 SHALL 保留 viewport、zoom、pan，MUST NOT 自動 fit、清空既有選取、重置工具或觸發辨識。使用者明確要求 fit 時 SHALL 以當時可見內容及必要聚焦提示計算範圍；沒有可見內容時 SHALL 保留可操作的空畫面。

每個新 live Review session（含 Pause 後 Resume）SHALL 預設全部；同 session 隱藏再開 Preview、重繪或同步 snapshot SHALL 保留選值。高程篩選選值 MUST NOT 保存到本機偏好、Project 或 paused Review payload；既有角色／外框偏好保存 SHALL 不變。

有效高程、目前構件、來源候選或其明確對應改變時，選項及圖面 SHALL 依最新正式資料更新。原高程修改可能重建來源整合、工程幾何、關係、診斷與確認；更新 SHALL 移除舊圖元、標籤、來源顯示及命中，不得只換數值選項而保留舊圖。數值選值因最後一個適用對象移出而消失時，SHALL 保留當前數值作為當次可見選項，直到使用者自行改選，不得自動擴大為全部；適用基礎構件可為零，參考及聚焦提示照常。

#### Scenario: 隱藏之後不可命中且不重設視野

- **WHEN** 已建立命中索引且畫面已縮放，使用者從全部切換至 `-3.500 m`
- **THEN** 其他高程且未聚焦的構件與來源 SHALL 立即退出點擊／hover 命中
- **AND** viewport、zoom、pan、選取與 active tool SHALL 維持原狀

#### Scenario: 修改最後一支符合高程的構件

- **WHEN** 選值為 `-3.500 m`，唯一匹配構件經既有操作成功改為 `-3.700 m`
- **THEN** 控制 SHALL 更新實際選項並保留目前 `-3.500 m` 選值；該構件 SHALL 僅按目前選取／聚焦例外顯示
- **AND** 解除選取後其基礎內容 SHALL 隱藏，不得自動改選全部或 `-3.700 m`

#### Scenario: 未設定構件獲得有效值

- **WHEN** 選值為未設定，構件經原操作取得有效高程
- **THEN** 選項 SHALL 納入該實際高程，構件 SHALL 離開未設定的基礎顯示集合，選值仍為未設定

#### Scenario: 真實高程修改重建後不殘留舊來源圖面

- **WHEN** 原工程命令成功修改來源或構件高程，導致來源分離／重新整合、幾何端點或目前構件 ID 對應改變
- **THEN** Preview SHALL 在既有更新流程採用最新資料，重新投影需要更新的來源、工程幾何、標籤、聚焦及命中；舊圖元與舊對應不得殘留
- **AND** 當次高程選值 SHALL 保留；系統 MUST NOT 為恢復舊畫面而猜配 ID、補零、重做工程提交或新增清單刷新

#### Scenario: Preview 重開與 Resume 有不同初始化邊界

- **WHEN** 同一 live Review 的 Preview 隱藏再開，之後該 Review Pause 並 Resume
- **THEN** 前者 SHALL 保留當次高程選值，後者 SHALL 作為新 live session 預設全部
- **AND** 高程選值 MUST NOT 寫入任何保存 payload，角色與外框偏好 SHALL 照原流程處理

#### Scenario: 最小工作區仍可操作

- **WHEN** Preview 為既有 `640×480` 最小尺寸，且顯示項目分別處於收合與展開
- **THEN** 高程選擇及原有顯示／圖面操作 SHALL 都可使用，不裁切必要控制、不提高最小尺寸
- **AND** 下拉控制 SHALL 可經 Tab 與原生鍵盤操作，既有全域 Escape／Return／Space 行為 MUST NOT 被重綁

### Requirement: 高程顯示不得改變任何清單或工程狀態

高程篩選 SHALL 只改變 Preview 的 Presentation 顯示投影。系統 MUST NOT 因本功能修改任何構件、問題、候選或其他清單的內容、欄位、數量、排序、既有篩選、版面、捲動、選取及鍵盤／操作行為；MUST NOT 新增清單入口、同步高程篩選、重新建構清單或清除清單選取。原先會因真實工程操作而發生的清單更新 SHALL 沿原行為執行，不因本功能新增、刪減或延後。

純高程顯示切換 SHALL 使用不會連帶刷新清單、工程資訊面板或清單 hover 標記的圖面更新路徑；不得因重用選取／hover 更新而間接改寫候選列、觸發清單選取事件或提交既有編輯草稿。若同一輪更新另有真實選取或工程操作，該原操作的更新 SHALL 照常執行，高程篩選 MUST NOT 吞掉、重複或額外擴大它的清單更新。

原輸入欄位因使用者編輯後離焦而發生的既有提交 SHALL 視為原工程操作，維持原提交／取消／刷新契約；本功能 MUST NOT 阻止它，也不得額外新增編輯提交動作。單純高程顯示選擇本身 SHALL 不呼叫任何工程提交。

真實高程修改 SHALL 繼續由既有 Workflow 決定來源整合、關係重驗、確認失效、診斷、完成資格與後續成果 effects。上述變化不是顯示切換的副作用，顯示功能 MUST NOT 為保持畫面而撤回或遮蔽其工程狀態，亦不得把單選值當成連接或候選判定條件。

切換高程 MUST NOT 修改正式高程、分類、辨識、驗證、ReviewItems、構件／來源、連接、確認、排除、修補、座標、Project、Solver、成果、paused Review、持久化或 dirty。隱藏問題來源 MUST NOT 改變問題數量、severity、blocking、完成匯入資格或修補 eligibility。此增補 MUST NOT 作為修改其他 change 或任何清單的授權。

#### Scenario: 篩選前後清單完全一致

- **WHEN** 使用者在已有內容、既有篩選、排序、捲動及選取的清單旁切換全部、未設定與數值高程
- **THEN** 所有清單上述狀態與操作行為 SHALL 保持一致，不新增清單刷新或高程欄位／控制
- **AND** 正式資料、dirty、確認、問題與完成資格 SHALL 保持不變

#### Scenario: 隱藏 blocker 不改變完成資格

- **WHEN** 某高程有 blocking 問題，使用者改看其他高程使問題來源隱藏
- **THEN** 原問題 SHALL 繼續出現在既有問題清單並維持相同 severity、blocking 及完成資格
- **AND** MUST NOT 新增排除或確認決策

#### Scenario: 真實工程修改沿原有清單流程

- **WHEN** 使用者在高程篩選啟用期間執行既有高程設定或修補命令
- **THEN** 清單 SHALL 只按該原操作的既有行為更新，圖面 SHALL 另依最新 snapshot 更新高程顯示
- **AND** 本功能 MUST NOT 改變原清單更新規則或工程命令的提交／取消語意

#### Scenario: 圖面重繪不連帶刷新清單

- **WHEN** 只有高程顯示選值改變，已有構件／候選選取及清單 hover 標記，沒有其他待處理的真實選取或工程操作
- **THEN** 更新 SHALL 只重投影必要圖面，不觸發清單重建、候選列更新、清單 hover 同步、工程資訊面板刷新或編輯提交
- **AND** 若隨後同一更新批次包含真實清單選取，該選取 SHALL 仍按原流程處理一次，不被高程更新丟棄或重複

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
