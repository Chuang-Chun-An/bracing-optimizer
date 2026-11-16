# 設計分區預覽標註

## 閱讀導航

- **P0 現在必讀（3 項）**：R1「兩入口從自己的正式分區顯示名稱」、R2「分散區塊分別標註」、R3「範圍線與名稱自動安排在外側」。可先跳過匯出、來源失效及視窗生命週期。
- **P1 實作前閱讀／條件式閱讀**：兩入口皆讀 R4～R6；Main 圖片及獨立視窗另讀 R7。精確分塊及排版選擇見 [design.md](../../changes/archive/2026-11-07-add-design-zone-preview-annotations/design.md) D2～D3。
- **P2 需要時再讀／可先跳過**：既有 `support-design-zone-settings` 的完整設定交易、`dxf-review-layer-visibility` 的問題定位例外、`main-preview-popout` 的完整 surface 契約；只有接入對應路徑時才需細讀。Solver 搜尋及工程鄰接規格可先跳過。

## Purpose

讓使用者完成統一設計分區設定後，在 DXF 匯入與主畫面預覽直接辨認分區名稱及依幾何估算的涵蓋範圍；以自動安排的外側範圍線、置中名稱及分散區塊各別標註，協助核對分區歸屬，同時維持既有工程資料、互動與保存契約。

## Requirements

### Requirement: R1 兩入口從自己的正式分區顯示名稱

統一分區設定模式 SHALL 在 Live DXF 匯入／Review 與 Main 預覽自動顯示分區標註，無須新增顯示操作。文字 SHALL 為目前已提交清冊的分區名稱，不改用型式識別碼、材料、來源 TYPE 文字，也不自動附加前綴或高程。Main SHALL 使用 Project 正式歸屬，Review SHALL 使用該 Live Review 已採用且目前可唯一對應的來源歸屬；不得以相同顯示 ID、材料、附近構件或舊 Review 設定猜測。

本 capability SHALL 以 `unify-design-zones-forms-and-elevations` 已成立的統一分區模式為前置相依。未轉換 legacy／v1 SHALL 保留既有預覽，不為顯示建立或遷移設定。未分區、空分區、失效或無唯一幾何對應的指派 SHALL 不產生有效標註；型式／材料／高程未完成本身 SHALL 不成為額外顯示門檻，只要正式歸屬可解析且構件符合目前基礎繪製條件即可。

本規格全部為產品顯示契約與 Presentation 實作選擇，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 兩入口標目前區名
- **WHEN** 各入口自己的統一設定將可繪製構件加入「北側 A 區」並成功提交
- **THEN** 該入口預覽 SHALL 自動出現「北側 A 區」；不自行改成 TYPE 或型式名稱

#### Scenario: Review 與 Project 後續設定不同
- **WHEN** Project 已從 Review 匯入 A 區，之後 Main 把區名改成 B 區
- **THEN** Main SHALL 顯示 B 區；Review 歷史及暫停設定不因本顯示功能被改寫或當成 Main 名稱來源

#### Scenario: 待設定與空區
- **WHEN** A 區有正式可見構件但型式未選，B 區無構件，另有未分區構件
- **THEN** SHALL 顯示 A 區；不為 B 區或未分區構件產生標註，也不為顯示補設任何工程值

#### Scenario: 舊模式開預覽
- **WHEN** 未明確轉換的 legacy／v1 開啟預覽
- **THEN** SHALL 維持原預覽及保存格式，不啟用本標註或自動轉入統一設定

### Requirement: R2 分散區塊分別標註

系統 SHALL 先依正式 DesignZone 及無向幾何方向形成顯示方向群。無向軸線的最小夾角 SHALL 在 `[0°, 90°]`：`angle_diff <= 45°` 屬同一顯示方向群，`angle_diff > 45°` 分成不同方向群；45° 邊界本身 SHALL 不拆。每群內任兩方向 SHALL 符合此界限，不藉中間方向鏈式合併超過 45° 的方向。

direction-group membership SHALL 由正式 DesignZone、normalized undirected geometry directions 及 pairwise `<= 45°` 相容性決定。存在數個相容 partition 時 SHALL 使用明確、純幾何且 deterministic 的角度規則選定，不以 member ID／typed key 或輸入順序決定。typed key SHALL 僅供完全幾何等價時的最後 tie-break、最終輸出排序及 block 成員識別，MUST NOT 決定方向群建立順序、幾何歸屬或代表方向。

同一正式 DesignZone、同一方向群，中間沒有其他正式 DesignZone 構件形成空間中斷時，SHALL 作為同一顯示區塊並只標一次，不要求線段相交、相接或投影重疊。距離、構件長度及空白大小 MUST NOT 作為拆分理由。其他正式 DesignZone 在排列中介入時，前後同區 SHALL 分開標註；A／B／A SHALL 顯示兩個 A 區標註，不以一條 A 區範圍線跨過 B 區。未分區構件 SHALL 不被當作其他正式 DesignZone 中斷。長圍令的存在或不存在 SHALL 不改變「只有空白不拆」或消除既有別區中斷。

有 Strut 時 SHALL 以正式 Strut 幾何建立主要方向群及別區中斷，同區其他角色只補足區塊範圍／障礙，不因遠近另拆；沒有 Strut 時 SHALL 合用正式 Waler／Brace／CornerBrace 幾何，套用相同正式分區、45° 方向與別區中斷規則，不額外依角色優先序或跨角色吸收建立區塊。

顯示分塊 SHALL 與 Solver 鄰接及工程連接分開，SHALL 不新增、拆分或改名正式分區；SharedLayoutGroup SHALL 不決定分塊。45° SHALL 僅為 Presentation 顯示契約，不重用或改動 Solver 的 5° 工程門檻，亦不影響 Zoning、SharedLayoutGroup、工程連接、計算資格或結果驗證。相同正式有效幾何及歸屬在輸入／row／來源順序改變、member ID／typed key 合法改名、端點反轉、重繪、UI zoom／DPI／viewport size 或文字碰撞結果改變後 SHALL 保持等價幾何方向群、block membership、A／B／A 分段及代表軸；改名只可更新成員識別。不同高程的正式歸屬 SHALL 保持區別，不因 XY 重合合併分區。

#### Scenario: A 區分布在 B 區兩側
- **WHEN** 同排構件按位置為 A、A、B、B、A、A
- **THEN** SHALL 產生兩個 A 區標註及一個 B 區標註，A 區範圍線不得跨越中間 B 區

#### Scenario: 正常平行排列
- **WHEN** 同區三支長 20000 mm 的平行支撐，橫向位置為 0、5000、10000 mm，沿支撐方向互相重疊
- **THEN** SHALL 作為一個顯示區塊，不能因三條支撐線互不接觸而標三次

#### Scenario: 同區大空隙不中斷
- **WHEN** A 區同一顯示方向群的構件位於 0、5000、60000、65000 mm，中間沒有其他正式 DesignZone 成員形成中斷
- **THEN** SHALL 視為一個 A 區顯示區塊並只標一次，MUST NOT 因距離、間距、構件長度或空白大小自動拆塊
- **AND** 同區另有長 Waler 橫跨空白時 SHALL 保持同一結果；移除該 Waler 亦不使 A 區分開

#### Scenario: 45°以內仍為同一方向群
- **WHEN** 同一 A 區兩組主要構件的無向軸線方向為 0° 與 45°，沒有其他正式 DesignZone 中斷
- **THEN** SHALL 視為同一顯示方向群且 A 區只標一次；45° 邊界不拆

#### Scenario: 超過45°分開標註
- **WHEN** 同一 A 區兩組主要構件的無向軸線最小夾角為 46°
- **THEN** SHALL 建立兩個顯示方向群，各自顯示一次完整 A 區名稱

#### Scenario: 反向軸線不算不同方向
- **WHEN** 同一 A 區兩組主要構件的方向表示為 10° 與 170°，沒有其他正式 DesignZone 中斷
- **THEN** SHALL 按無向軸線取最小夾角 20°，作同一方向群且只標一次；line start／end 反轉不得改變分群

#### Scenario: 沒有支撐的分區
- **WHEN** 一區沒有 Strut，但有可唯一對應且 base-visible 的 Waler、Brace 或 CornerBrace 幾何
- **THEN** SHALL 合用這些幾何，依同一 DesignZone、45° 方向群及其他正式分區中斷產生標註，不要求新增支撐／型式，也不按距離或角色另拆

#### Scenario: 同區其他角色不因距離另拆
- **WHEN** A 區已有同一方向群的 Strut，另有同區 Waler／Brace／CornerBrace，且沒有其他正式 DesignZone 中斷
- **THEN** 其他角色 SHALL 只補足該區範圍／障礙，不因距離另建 A 區顯示區塊

#### Scenario: 輸入順序及畫面參數不改分塊
- **WHEN** 正式有效 assignments 與 geometry 不變，僅打亂輸入順序、反轉 line start／end、改 UI zoom／DPI／viewport size 或重新避讓文字
- **THEN** SHALL 保持相同 world-space block membership；Main 與 Review 等價 facts SHALL 得到相同世界座標區塊

#### Scenario: member ID rename 不改方向分群
- **WHEN** 正式 DesignZone 歸屬、geometry 及所有方向不變，只合法修改 member IDs／typed keys 或排列 row／來源順序
- **THEN** world-space direction groups、block membership、A／B／A segmentation 及 representative axis SHALL 保持幾何等價；typed key 只可改最終成員識別／完全幾何等價的輸出 tie-break

#### Scenario: chain merge 仍禁止
- **WHEN** 同一 DesignZone 的主要構件方向為 0°、40°、80°
- **THEN** MUST NOT 將三者放入同一方向群，每群內任兩無向方向差 SHALL 仍 `<= 45°`；最終分群 SHALL 不因 member ID／typed key 或輸入順序改變

### Requirement: R3 範圍線與名稱自動安排在外側

每個可見顯示區塊 SHALL 使用自動產生的範圍線、兩端短記號及中央分區名稱，文字方向 SHALL 配合標註線並維持可閱讀方向。範圍起訖 SHALL 依該群構件的位置估算；同區同方向群的範圍線 SHALL 可跨中間空白，SHALL 不顯示為人工設定的精確施工邊界，也不產生尺寸數值或新的 zone geometry。單支或退化跨距 SHALL 有有限且可辨識的標註，不產生零長線、非有限座標或例外。

方向群的 representative axis SHALL 在方向群及正式空間分段形成後，以該群有效主要構件的無向方向等權 axial circular mean 計算：對角度加倍後平均其 cos／sin 分量，再由 atan2 除以二並正規化至 `[0°, 180°)`。代表軸 SHALL 用於既定 block 的標註範圍投影、線／文字方向及外側 placement 的幾何基礎，MUST NOT 反過來重決定 direction-group membership、DesignZone、A／B／A segmentation、工程連接或計算資格；亦不得因新投影跨度、空白或不重疊而新增拆分。代表軸 MUST NOT 取決於最小 member ID。若數值退化而無法得到有限代表軸，SHALL 採該群可用正規化幾何方向的 deterministic 退路，不新增使用者錯誤、工程 blocker 或持久化狀態；非法單筆仍沿既有顯示保護處理。

系統 SHALL 優先在圖面外側安排位置，以實際文字範圍避開構件、既有文字、圖例及其他分區名稱；長名稱 SHALL 完整顯示。正常全圖及既有最小工作區下 SHALL 預留標註空間。字級 SHALL 隨螢幕／DPI 顯示單位保持可讀，不跟著世界座標比例縮成不可辨識字。

密集情境無法完全避開所有內容時，系統 SHALL 以固定順序選擇遮擋較少的位置，保留各區塊完整區名及其範圍線，不藉隱藏標註、合併不同區塊或改動歸屬消除碰撞；本 capability 不保證任意密度下零重疊。

#### Scenario: 橫向及直向配置
- **WHEN** 顯示區塊的範圍沿水平方向或垂直方向延伸
- **THEN** SHALL 各自顯示對應方向的外側範圍線、端點記號與中央名稱，文字不倒置

#### Scenario: 長中文名稱與密集相鄰區
- **WHEN** 多個相鄰區使用長中文名稱，第一個外側位置會與既有文字碰撞
- **THEN** SHALL 依固定避讓順序嘗試其他外側位置，完整保留名稱；相同畫面尺寸及內容 SHALL 得到相同結果

#### Scenario: 單支及異常幾何
- **WHEN** 一區僅有一支有效構件，另一筆對應幾何含非有限座標
- **THEN** 有效構件 SHALL 有可辨識標註；非法幾何不參與估算且不使其他區塊失敗，不為略過它而修改正式資料

#### Scenario: 三個方向使用群代表方向
- **WHEN** 同一方向群的主要構件方向為 0°、20°、40°
- **THEN** 三者 SHALL 同群，annotation representative axis SHALL 反映該群 axial mean、約為 20°，不得因最小 member ID 而取 0° 或 40°

#### Scenario: 跨180°的無向平均
- **WHEN** 同一方向群的主要構件方向為 170° 與 10°
- **THEN** 兩者 SHALL 視為無向差 20°，representative axis SHALL 接近同一 0°／180° 無向軸，MUST NOT 普通算術平均成 90°

### Requirement: R4 標註遵守基礎可見性而不擴張聚焦

正式有效 assignments＋geometry SHALL 先決定顯示方向群、空間順序及其他正式 DesignZone 的中斷證據，不因 role visibility 或 elevation filter 移除這些正式中斷。base-visible members SHALL 只決定既定區塊目前是否有實際標註內容，MUST NOT 重新定義正式空間順序或 block membership。

Review 標註 SHALL 只代表通過目前基礎 render eligibility、角色及高程條件的已分區構件。沒有基礎可見成員的區塊 SHALL 不顯示標註；只由 selection／focus／temporary tool 例外顯示的構件 SHALL 不使整區標註或其他同區構件復活。原始外框開關 SHALL 不額外控制仍有正式基礎構件的區名。

可見性變更後 SHALL 重建所需標註，同時保持既有清單、問題、工具、selection、viewport、zoom 及 pan。平移／縮放造成的視窗裁切 SHALL 不改變分區歸屬或分塊語意；標註可隨 viewport 裁切，不強制把畫外全部名稱吸附到螢幕邊緣。被隱藏的中間別區構件不得因此使兩側 A 區的範圍線橋接。

#### Scenario: 隱藏唯一可見角色
- **WHEN** 某區塊只有支撐作基礎顯示，使用者關閉支撐角色
- **THEN** 該區塊標註 SHALL 消失；從清單選取其中一支的最小高亮不恢復整區標註

#### Scenario: 高程篩選與關閉外框
- **WHEN** Review 選定某高程並關閉原始外框
- **THEN** SHALL 只對該高程仍基礎可見的分區畫標註；正式構件仍可見者不因關閉外框失去區名，其他高程不因定位例外擴大顯示

#### Scenario: 中間 B 區被隱藏
- **WHEN** A、B、A 三段構件中，B 因角色或高程而隱藏
- **THEN** 可見 A 區 SHALL 仍分開標註，不畫一段跨越原 B 所在位置的長線，也不自動重新 fit

### Requirement: R5 正式資料更新後移除舊標註

套用分區改名、改派、有效幾何或來源 mapping 更新、構件刪除及成功 Project 切換後，預覽 SHALL 從最新正式狀態重建名稱、區塊及範圍，移除原標註。子視窗未確定草稿、取消、提交失敗及過期結果 SHALL 不改正式預覽。重開預覽或恢復 Review SHALL 從最新可用正式資料重建，不使用保存的螢幕座標或借用其他 session 的同名構件。

標註更新 SHALL 沿既有提交後 projection 與 generation 防護，SHALL 不額外重設視野、清除選取、觸發辨識或 Solver。繪製失敗 SHALL 沿既有預覽失敗／重試契約處理，不回滾已成功提交的正式設定。

#### Scenario: 改名及改派成功
- **WHEN** A 區改名為北區並把其中一支改派 B 區後成功提交
- **THEN** SHALL 移除舊 A 區名稱，依新正式成員更新北區與 B 區範圍，保留原有視野與有效選取

#### Scenario: 取消草稿及舊 callback
- **WHEN** 使用者改名後取消，或舊 session／surface 的延遲 callback 在新資料採用後到達
- **THEN** 前者 SHALL 保留原正式標註；後者 SHALL 不覆蓋新名稱、重建舊圖層或觸碰已釋放 UI

#### Scenario: 分區來源失去對應
- **WHEN** Review 已指派來源失效或不再可唯一對應，目前仍保留待處理設定
- **THEN** SHALL 移除該來源的有效標註貢獻，保留既有待處理設定及診斷，不把區名轉交同 ID 的新來源

### Requirement: R6 標註不新增命中或正式狀態

範圍線、短記號及區名 SHALL 為非互動顯示圖元，不加入構件／來源錯誤／候選的點擊、hover、選取或拖曳集合。繪製、避讓、縮放、重新安排及略過非法幾何 SHALL 不改設定、工程連接、Review 問題與確認、Solver 輸入／cache、成果／驗證、dirty、持久化或來源檔案。

顯示區塊及排版位置 SHALL 僅為 runtime 派生資料，不新增 Project／Review schema、人工邊界或第二份分區歸屬；既有真實工程命令的狀態變更仍沿原交易發生。

#### Scenario: 點擊區名與範圍線
- **WHEN** 使用者點擊、hover 或拖曳分區文字／範圍線
- **THEN** SHALL 不把標註識別成構件、錯誤來源或候選點，也不搬移標註；選取沿既有底層構件或空白區域的命中行為，平移縮放手勢維持

#### Scenario: 重繪與保存資料一致
- **WHEN** 對相同正式內容重繪、resize、縮放及執行全圖
- **THEN** 只有顯示投影 SHALL 改變，正式資料、cache、成果及 dirty SHALL 不變；Save／Pause payload 不含區塊或標註位置

### Requirement: R7 獨立視窗與既有圖片使用相同標註語意

Main embedded／popout 及 Review 預覽重開 SHALL 使用同一分塊、區名及範圍語意；因畫面尺寸或字型度量不同，位置可重新安排。Main SHALL 保持單一 active interactive surface 與既有 staging／commit／dispose 契約。Main 既有 PNG／JPEG 完整配置圖匯出 SHALL 透過原共用繪製路徑包含標註，在匯出尺寸重新安排；SHALL 不依賴 active viewport 或改變正式資料與互動狀態。

本條 SHALL 不新增 DXF／Excel 輸出內容、圖片匯出選項或新的圖面視窗。

#### Scenario: 切換 Main 預覽視窗
- **WHEN** embedded 切為 popout，再返回 embedded
- **THEN** SHALL 顯示目前相同區名及區塊；舊 surface 的標註與 callback 一起清除，不建立第二個 active preview

#### Scenario: 儲存完整配置圖片
- **WHEN** 使用者從既有 Main 圖片儲存入口匯出 PNG 或 JPEG
- **THEN** 圖片 SHALL 包含最新分區標註並依匯出尺寸排版；active viewport、shared selection、dirty 與正式成果 SHALL 保持不變
