# Spec Delta

## 閱讀導航

- **必讀**：「各構件角色可獨立顯示或隱藏」；定義八個顯示項目與預設行為。
- **必讀**：「角色可見性只能作為既有顯示資格的額外篩選」；定義 role filter 不得復活既有流程判定為不可繪製的內容。
- **必讀**：「工程構件與來源外框使用一致的角色篩選」；定義角色開關、原始外框總開關與 preview-only 角色的組合規則。
- **必讀**：「隱藏內容不得保留圖面命中」與「顯示切換不得改變 Review 真相」；定義互動與無資料副作用邊界。
- **條件式閱讀**：「選取與錯誤定位可保留最小聚焦提示」及「Candidate／temporary overlay 只保留既有工具語意」；修改 selection、focus、candidate、temporary overlay、error source hit index 或工具切換時必讀。
- **條件式閱讀**：「顯示偏好須向後相容」；修改 DXF Import 本機 UI state 時必讀。
- **可先跳過**：DXF recognition、材料、Solver、Project apply、成果匯出與 persistence specs；本 capability 只定義 DXF Review Preview 的 Presentation 行為。

## Purpose

定義 DXF Review 預覽依工程角色獨立顯示或隱藏的使用者行為，並確保來源外框、互動命中、聚焦提示及本機偏好使用同一套可見性語意，而不改變任何正式工程或 Review 資料。

## ADDED Requirements

### Requirement: 各構件角色可獨立顯示或隱藏

DXF Review 的圖面預覽 SHALL 提供一個可理解的「顯示項目」控制區，並分別提供「圍令」、「支撐」、「斜撐」、「中間柱」、「托梁」、「角撐」、「連續壁」與「輔助線」八個獨立開關。每個開關 SHALL 只控制對應角色的預覽內容；切換一個角色 MUST NOT 同時改變其他角色的開關狀態。

當沒有可用的已保存偏好時，八個角色 SHALL 全部預設為顯示。「忽略」角色 MUST NOT 出現在顯示項目中，也 MUST NOT 因本 capability 顯示於預覽。

此 Requirement 是 Presentation 行為，不是 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 開啟預覽時提供完整角色控制

- **WHEN** 使用者開啟 DXF Review 圖面預覽
- **THEN** 顯示項目 SHALL 包含圍令、支撐、斜撐、中間柱、托梁、角撐、連續壁與輔助線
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
- **AND** 使用者 SHALL 可再個別關閉任一角色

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

內容通過既有 render eligibility 後，對圍令、支撐、斜撐、中間柱、托梁與角撐等具有正式工程 member 的角色，角色開關 SHALL 控制該角色的基礎工程構件顯示；其原始來源幾何則只有在該角色開啟且「疊加原始外框」開啟時 SHALL 顯示。關閉「疊加原始外框」MUST NOT 隱藏仍開啟角色的正式工程 member。

連續壁與輔助線沒有對應的正式工程 member，其角色開關 SHALL 直接控制各自的來源幾何與來源文字，且 SHALL 不受「疊加原始外框」總開關影響。顯示控制 MUST 使用目前 Review result 已提供的正式角色，不得以 layer name、顏色、構件 ID 格式、來源 handle 或幾何鄰近關係猜測角色。

#### Scenario: 工程角色與原始外框同時開啟

- **WHEN** 「圍令」與「疊加原始外框」皆為開啟
- **THEN** 預覽 SHALL 顯示圍令正式工程 member
- **AND** SHALL 顯示圍令原始來源外框

#### Scenario: 只關閉原始外框

- **WHEN** 「支撐」維持開啟且使用者關閉「疊加原始外框」
- **THEN** 預覽 SHALL 繼續顯示支撐正式工程 member
- **AND** SHALL 隱藏支撐原始來源外框，除非該來源符合本 spec 的最小聚焦提示例外

#### Scenario: 角色關閉優先於原始外框總開關

- **WHEN** 「疊加原始外框」開啟但「角撐」關閉
- **THEN** 預覽 SHALL 隱藏角撐的基礎工程 member 與原始來源外框
- **AND** MUST NOT 因總開關開啟而顯示未聚焦的角撐來源

#### Scenario: 來源型角色不受外框總開關影響

- **WHEN** 「疊加原始外框」關閉但「連續壁」與「輔助線」開啟
- **THEN** 預覽 SHALL 繼續顯示連續壁與輔助線的來源內容
- **AND** 關閉其中一個角色 SHALL 只隱藏該角色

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

切換顯示項目 SHALL 保留目前 viewport、zoom 與 pan；系統 MUST NOT 因單次顯示切換自動重新 fit。若使用者之後明確執行「顯示全部」或等價操作，系統 SHALL 以當時實際可見的基礎內容與必要聚焦內容計算範圍。即使八個角色全部關閉，預覽 SHALL 保持可操作且不得視為匯入或 Review 錯誤。

#### Scenario: 隱藏正式構件後不能從圖面命中

- **WHEN** 使用者關閉「圍令」
- **AND** 某支圍令未因目前 selection overlay 顯示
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

- **WHEN** 使用者關閉八個角色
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

#### Scenario: Preview 最小尺寸仍可操作顯示控制

- **WHEN** Preview 使用既有 `640×480` 最小尺寸
- **THEN** 使用者 SHALL 能操作九個顯示 controls
- **AND** 新控制區 MUST NOT 遮蔽或取代既有定位、座標、操作提示或 Preview canvas 的基本操作入口

#### Scenario: Preview geometry 仍受有效工作區限制

- **WHEN** 系統使用 `1100×800` 預設 geometry 或還原已保存的 Preview geometry
- **THEN** 視窗 SHALL 沿用既有有效工作區調整行為
- **AND** 新控制區 MUST NOT 改變 geometry 的保存格式或另建第二份視窗尺寸狀態

### Requirement: 顯示偏好須向後相容

系統 SHALL 將角色可見性保存於既有 DXF Import 的本機 UI preference，並在下一次開啟 DXF Review 時恢復。保存 SHALL 沿用既有 Review lifecycle，在完成、暫停或取消／關閉 Review 時執行；單純隱藏 Preview 子視窗 MUST NOT 被視為新的立即寫檔時機，但本次執行中的 control state 與 geometry SHALL 保留。此偏好 MUST NOT 寫入 Project 或 paused Review payload。

讀取舊版 preference 時，既有「輔助線」設定 SHALL 繼續套用於輔助線角色；不存在的其他角色鍵 SHALL 個別 fallback 為顯示。未知角色鍵 SHALL 被忽略。若 preference 缺失、格式錯誤或無法讀取，系統 SHALL 使用安全預設值繼續開啟 Review，不得拒絕匯入或改變正式資料。保存失敗 SHALL 保留本次執行中的顯示狀態並靜默保護正式資料，但不保證跨執行恢復。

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
- **AND** 圍令、支撐、斜撐、中間柱、托梁、角撐與連續壁 SHALL fallback 為顯示

#### Scenario: 無效偏好安全回復預設

- **WHEN** 本機 preference 缺失、格式錯誤或無法讀取
- **THEN** 系統 SHALL 以八個角色全部顯示的安全預設開啟 Preview
- **AND** MUST NOT 因 preference 問題拒絕 Review、修改 Project 或標記 dirty

#### Scenario: 顯示偏好不進入專案資料

- **WHEN** 使用者切換角色顯示後暫停或保存 Project
- **THEN** Project 與 paused Review payload MUST NOT 新增角色顯示欄位
- **AND** 角色可見性 SHALL 只由本機 UI preference 恢復

