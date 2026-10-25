# 工程資訊錯誤定位與顏色

## 閱讀導航

- **P0 現在必讀（3 項）**：「問題必須標示到可辨識的欄位或區塊」「顏色必須保留問題分級與文字」「提示必須符合目前草稿或正式資料」。
- **P1 實作前閱讀**：「關聯問題必須標示所有已知位置」「修正與切換後不得保留過期標記」「錯誤呈現不得改變工程狀態」；[design.md](../../design.md) D1～D4。
- **P2 需要時再讀**：[構件草稿主規格](../../../../../specs/engineering-member-draft-editing/spec.md)「套用必須驗證最終完整草稿」「既有資料問題不得冒充未套用修改」；[全案驗證主規格](../../../../../specs/main-project-validation/spec.md)的共用報告／操作範圍；[Jack 主規格](../../../../../specs/support-jack-configuration/spec.md)的詳情摘要／設定表單；[斷點主規格](../../../../../specs/support-required-joints/spec.md)的側別方向規則。四案均已歸檔，不在本案重做；可跳過 Solver 搜尋／DXF／匯出。
- **規則分類**：全為 Presentation／Implementation Detail，沿用既有驗證結論，不新增工程限制或求解政策。

## Purpose

讓主畫面工程資訊的已偵測問題能定位到正確構件、欄位及必要設定槽位，使用顏色與文字共同提示並在修正後更新；同時明確區分未套用草稿與正式專案的檢查結果，維持原驗證分級、可保存性及工程狀態不變。

本次視覺驗收依使用者於 2026-10-22 的明確決定，接受 Windows 原生主題下 100%／150% Tk 字體比例的實際畫面與限制紀錄；主機原生 DPI 為125%，原生100%／150%與跨螢幕DPI未另行驗收。此決定只限定本次驗收證據，不更動下列功能要求；詳見 design「本次視覺驗收決定」。

## ADDED Requirements

### Requirement: 問題必須標示到可辨識的欄位或區塊

Main SHALL 將既有編輯驗證、基本資料驗證與求解準備檢查偵測到的問題，呈現在 Waler／Strut／Brace 對應詳情欄位。定位 SHALL 涵蓋一般輸入、中心高程、Jack 數量／目標與三槽必要斷點的位置／side。表格 SHALL 保留構件列提示，選取問題列後 SHALL 顯示相同資料版本的詳情標記。MUST NOT 要求使用者只靠長錯誤清單猜欄位，也 MUST NOT 以解析中文訊息推測欄位。

已有確切欄位／槽位資訊 SHALL 精確標記；只有區塊資訊 SHALL 標記該區塊並保留文字；無法定位 SHALL 顯示整筆或全案訊息，不隨意標紅無關欄位。無對應 Main 工程欄位的庫存／材料問題 SHALL 沿原介面回報，不擴張本案畫面。

本構件既有數字格式、零長及柱位／托梁位置範圍錯誤 SHALL 納入定位；MUST NOT 為標色新增必填或改變數值邊界。Zoning 的「分區」與 TargetJackRegions 的千斤頂局部目標 SHALL 對應不同欄位，不因名稱相近混用。Jack SHALL 沿用現有唯讀摘要、設定入口及條件式目標輸入，MUST NOT 重做設定或使子視窗完成設定直接採用 Project。

#### Scenario: 數字格式與特定斷點錯誤
- **WHEN** 套用時偵測 StartX 非數字與斷點槽2位置非法
- **THEN** SHALL 分別標示 StartX 及槽2位置並顯示原因，MUST NOT 將三槽全部當同一位置或任意標示其他欄位

#### Scenario: 全案其他構件有錯
- **WHEN** 全案驗證發現 S6 有欄位問題，目前正在顯示 S5
- **THEN** SHALL 標示 S6 列，MUST NOT 將 S6 問題畫在 S5；選取 S6 並完成草稿守衛後 SHALL 顯示正確位置

#### Scenario: 零長與位置越界的既有檢查
- **WHEN** 套用時四座標有效且起終點相同，或有效支撐長度 L=10000 而柱位／托梁位置填為 -1 或 12000
- **THEN** SHALL 沿原規則拒絕整筆並保留草稿；零長標示相關四座標及其關係，位置問題標示對應清單與原因，MUST NOT 稱合法數字的關係錯誤為數字格式錯誤

#### Scenario: 分區與千斤頂目標分別定位
- **WHEN** 正式報告分別指出 S4 未指定 Zoning，以及 S5 的千斤頂目標第 4 區不存在
- **THEN** SHALL 分別提示 S4 的分區欄與 S5 的千斤頂摘要／對應目標欄，MUST NOT 將局部區域編號定位到 Zoning

### Requirement: 顏色必須保留問題分級與文字

編輯層拒絕與既有基本資料錯誤 SHALL 使用紅色問題狀態；warning／求解準備提示 SHALL 使用與錯誤可區分的琥珀色提示及明確文字標籤。相同位置多種分級 SHALL 以錯誤顏色優先，且全部原因可讀。每個標記 SHALL 有可讀文字原因（欄旁或目前構件共用問題區），不能僅靠顏色、hover或圖示辨識；長文字 SHALL 可換行或捲動閱讀。

Windows 支援主題與100%／150%縮放下，Entry、readonly Combobox、Jack 摘要／設定入口及斷點控件 SHALL 具有可見且一致的問題辨識；主題忽略底色時 SHALL 使用可見邊框或相鄰色標作等價呈現。提示 MUST NOT 遮蔽輸入值、套用／取消按鈕，或將正常 disabled 狀態誤當錯誤。細部色碼為實作選擇，不是工程政策。

正式問題 SHALL 沿既有 `ProjectCheckReport` 的基本 errors／warnings 與 scoped preparation 呈現。準備提示 SHALL 保留受影響操作及構件／分區範圍，MUST NOT 在顯示時丟掉 scope 或另算 gate。基本 error 仍阻擋全部自動計算，warning 不阻擋，準備問題只阻擋原適用操作；任何顏色 MUST NOT 擴大或縮小既有阻擋範圍。

#### Scenario: 求解準備問題不冒充套用錯誤
- **WHEN** 既有檢查將不存在的目標區域分類為求解準備提示
- **THEN** SHALL 以提示色及原原因呈現，MUST NOT 因顏色新增套用／保存拒絕條件

#### Scenario: 下拉選單主題與多個原因
- **WHEN** readonly 圍令選單有error及warning，Windows主題不採用設定底色
- **THEN** SHALL 仍可看見紅色邊框或相鄰紅色提示，且兩項原因均可閱讀，不能只改不可見樣式

#### Scenario: 支撐準備問題不阻擋圍令或其他分區
- **WHEN** 基本資料合法，S5 的千斤頂目標區域不存在，W1 與另一分區 Z2 的計算準備皆合法
- **THEN** SHALL 以提示色標示 S5 的目標問題及其影響範圍；W1 與 Z2 SHALL 維持可繼續，包含 S5 的自動計算仍依原規則阻擋，MUST NOT 因有提示色而阻擋全案或放行 S5

### Requirement: 提示必須符合目前草稿或正式資料

「套用」失敗 SHALL 標示本次完整草稿的本構件編輯問題並保留所有輸入；全案驗證／求解前檢查 SHALL 在既有整筆三選守衛處理成功後，使用共用全案報告標示目前正式資料問題。介面 SHALL 區分「草稿問題」與「已套用資料問題」，MUST NOT 將舊正式資料報告覆蓋為新草稿的驗證結果。單純輸入或切換選單 MUST NOT 為了標色而偷偷提交。

首次完整套用／明確驗證前不強制每鍵完整全案檢查；偵測時 SHALL 一次呈現所有目前可安全取得的問題，不能只標第一項。不需亦 MUST NOT 為標色執行 Solver 搜尋、可達性窮舉或背景求解。無法解析上游時只呈現可確定的問題，不捏造依賴該值的後續錯誤。

草稿問題 SHALL 重用現行本構件 parser。跨構件引用／平面／高程、雙路共同契約、有效目標區域存在性及斷點方向 MUST NOT 為標色移入草稿套用 gate；既有 ID 唯一性、stale 與交易保護維持。單筆套用與全案完整性／計算準備各沿原責任，MUST NOT 將草稿代入全案檢查來擴大編輯層拒絕。

#### Scenario: 草稿與正式座標不同
- **WHEN** 正式StartX合法，但未套用草稿填入abc並按套用
- **THEN** SHALL 標示草稿StartX格式問題，正式表格／預覽與全案正式報告基準不變，MUST NOT 用正式值合法來清除草稿錯誤

#### Scenario: 雙路設定仍可逐筆套用
- **WHEN** 雙路 S2a／S2b 原為相同 Jack 設定，使用者先修改 S2a 的數量／完整目標且本構件編輯檢查通過
- **THEN** SHALL 允許沿原交易套用 S2a，不替 S2b 改值；正式全案報告可將 partner 不一致標到相關列與 Jack 設定並依基本 error 阻擋全部計算，MUST NOT 反過來把標記當作單筆套用拒絕條件

### Requirement: 關聯問題必須標示所有已知位置

兩端圍令相同 SHALL 標示FromWaler及ToWaler。端點未落在指定圍令上 SHALL 標示該端圍令及該端座標；中心高程或雙路設定等已知跨構件衝突 SHALL 標示相關構件列及對應欄位，僅呈現問題，不提供群組修改。必要斷點／Jack目標方向衝突 SHALL 標示問題槽位的位置／side及Jack目標摘要；開啟子設定後 SHALL 能看見對應問題。跨欄標記 SHALL 表達關聯矛盾，不宣稱其中每個數值各自格式非法。

只有粗粒度來源而無確切子欄位的問題 SHALL 使用區塊fallback，不靠字串猜槽號、目標項次或其他構件。所有關聯結論 SHALL 重用現行驗證規則與事實。既有方向 conflict 的原槽號／side／目標資訊 SHALL 在產生全案 issue 時保留，不因格式化 message 遺失；不得排序或壓縮三槽而改變定位。

#### Scenario: 兩端相同及斷點側別衝突
- **WHEN** 同一份報告包含FromWaler=ToWaler及槽1側別與既有Jack目標方向矛盾
- **THEN** SHALL 同時標示兩個圍令選單、槽1位置／side及Jack目標摘要，並保留各自原因；MUST NOT 自動交換圍令或更改目標

#### Scenario: 原槽號不因位置排序而改變
- **WHEN** 只有槽 3 的方向 conflict，槽 2 為空，槽 3 的位置小於槽 1
- **THEN** SHALL 由原 conflict 結構化位置標示槽 3 與相關 Jack 目標，MUST NOT 將其改成排序後的槽 1、以中文訊息猜槽號或把三槽全部標紅

### Requirement: 修正與切換後不得保留過期標記

問題已顯示後，使用者修改相關草稿並離開欄位、完成選單或完成Jack子設定時，SHALL 用同一無副作用本構件驗證重檢目前草稿的可判定問題；修正成功 SHALL 清除已解決的草稿標記，其他問題 SHALL 保留。正式關聯報告與草稿事實不同時，SHALL 撤下受影響欄位上不再適用的正式投影並標示尚待套用後正式檢查，不將舊結論改稱草稿錯誤。仍相符的正式問題可繼續標為「已套用資料問題」。MUST NOT 無條件清空全案其他構件的有效問題，也 MUST NOT 以未套用草稿修正為由宣稱正式全案錯誤已解除。

取消草稿、成功套用、切換構件、重新載入專案、改名／刪除／排序或外部資料更新時，SHALL 清除或重新取得受影響資料版本的標記；過時報告 MUST NOT 指向重用同列號的新構件。正常標記清除 SHALL 恢復原widget樣式，不損壞readonly／disabled或selection等狀態。

#### Scenario: 修正一項保留另一項
- **WHEN** 草稿同時有StartX格式及槽2位置問題，使用者只修正StartX並離開欄位
- **THEN** SHALL 清除StartX已解決標記，保留槽2問題，不提交草稿、不宣稱全案通過

#### Scenario: 刪列後索引重用
- **WHEN** 原S5錯誤報告建立後，其列被移除而S6佔用原列號
- **THEN** 舊報告 SHALL 失效或重新驗證，MUST NOT 將S5的錯誤標到S6

#### Scenario: 修改正式關聯問題但尚未套用
- **WHEN** 正式報告有 S5 與指定圍令的高程衝突，使用者只修改 S5 的高程草稿
- **THEN** 詳情 SHALL 不把舊正式衝突畫成新草稿已驗證的錯誤，並標示尚待正式檢查；正式報告基準與其他構件有效問題 SHALL 保留，不以草稿呼叫全案 gate 或宣稱已修正正式資料

### Requirement: 錯誤呈現不得改變工程狀態

產生、更新或清除顏色／文字 SHALL 只影響Presentation暫存狀態；正式input、草稿內容、results、cache、dirty、DXF、snapshot及時間 MUST 保持不變。問題定位欄位的擴充 SHALL 保留既有驗證通道的severity、message、valid、排序及呼叫相容，並保留草稿 errors 文字契約、scoped preparation 的操作／構件／分區範圍及 blockers 判定；MUST NOT 新增工程規則、變更gate、把求解準備提示升級為基本錯誤或改判歷史成果。顏色與問題暫存 MUST NOT 寫入Project schema。

「有問題」與「有修改」SHALL 獨立。未改動的既有非法資料 MUST NOT 因標記、報告或新增 metadata 而產生尚未套用標示／草稿守衛；no-op、取消後切換及保存仍沿原政策，不因沒有修改或標記消失而宣稱工程合法。正式報告 SHALL 重用原唯讀檢查路徑，容許其既有幾何輸入整理；標色 MUST NOT 額外建立可執行 snapshot／worker、使用候選快取或進行 Solver／材料算術可達搜尋。

#### Scenario: 重複顯示與驗證投影唯讀
- **WHEN** 對同一資料版本重複顯示、開關詳情或更新錯誤標記
- **THEN** 正式工程state與草稿內容 SHALL 深度相等，只有顯示狀態可變；既有valid與阻擋行為 SHALL 一致

#### Scenario: 舊錯誤不冒充尚未套用修改
- **WHEN** 舊正式支撐 L=10000、柱位12000，使用者選取但沒有修改，並顯示其正式錯誤或執行 no-op 套用
- **THEN** SHALL 保留正式問題或尚待檢查說明，但不新增未套用列標記、dirty 或草稿守衛，不宣稱工程通過；真的修改後仍依既有本構件規則要求同筆修正，取消後 SHALL 能沿原流程切換／保存正式資料
