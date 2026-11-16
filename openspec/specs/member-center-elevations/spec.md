# 分區與托梁中心高程操作

## 閱讀導航

- **P0 現在必讀（3 項）**：「中心高程數值必須有明確單位與未設定語意」「個別修改只影響選定構件且入口符合階段」「完成匯入須填妥高程但暫停保存不受阻擋」。
- **P1 實作前閱讀**：完整交易／關係重驗；來源唯一性讀 [保存](../member-elevation-persistence/spec.md)。
- **P2 需要時再讀**：[格式相容](../project-schema-compatibility/spec.md) 舊模式；可先跳過 Solver 演算法及結果輸出細節。
- **分類**：分區繼承及入口為 Product contract；數值與原子性為資料契約；同高程連接維持原 Engineering Hard Constraint。
- **歷史說明**：Purpose 的四組及個別例外描述保留歷史背景；現行入口與編輯權限以本檔各模式條款為準。

## Purpose

定義構件中心高程的輸入語意、四組勾選覆蓋及個別修改，使使用者能從 DXF Review 初期設定工程高程、處理個別例外，並在既有主畫面以限定入口繼續編輯，避免將批次輸入誤解為永久繼承或工程連接規則。

## Requirements

### Requirement: 中心高程數值必須有明確單位與未設定語意

高程 SHALL 是相對共同基準的構件中心高程，m 輸入、三位小數顯示、0.001 m 解析度，保存整數 mm。正值、零、負值皆合法；未設定 MUST 與真實 0.000 m 區分。超出精度的非零尾數、非有限值、布林及非數字 SHALL 拒絕，不靜默取整；-3.5000 與 -3.500 等價。Column 不設定高程；不得從 DXF Z、材料、XY、檔名或鄰區猜測真實高程；全新 v2 DXF 來源只按本 change 明定的使用者用途分類初始化 0／100 mm，這不是樓層推測。XY 投影不改高程。

v2 一般構件 SHALL 從唯一分區取得高程，托梁從獨立設定取得；全新 v2 DXF 來源 SHALL 依初始設定規格，在辨識前取得第二層圍令 100 mm、其餘適用來源 0 mm，並於發布時建立正常分區／托梁設定。保留有效初始值 SHALL 視為已設定高程，不須另行確認。非本次 DXF 初始化的 Main／CAD 新建未分區者及已有缺值 SHALL 維持未設定，不以通用 reading fallback 補零。分區／托梁高程欄留白 SHALL 明確表示未設定，確定後解除其有效高程並標待設定，可隨不完整草稿保存；不是舊個別欄位空白 no-op。所有 v2 來源必須顯示以便辨識。舊模式尚未轉換的既有個別欄位空白 SHALL 保持原 no-op、不清舊值及 dirty，不拿來覆寫 v2。

#### Scenario: 正負零與精度
- **WHEN** 分區分別輸入 3.5、0、-3.5、-3.5001 或 -3.5000
- **THEN** SHALL 正確接受前三者及最後者、拒絕超精度者；未設定不顯示零，失敗不改正式狀態

#### Scenario: 清空分區高程與新建
- **WHEN** 在草稿清空 A 區高程後確定，或透過非 DXF 初始化入口新增未分區 S1
- **THEN** A 區成員及 S1 SHALL 高程待設定，不從舊個別值／預設零補回；計算依 gate 停止

#### Scenario: 個別欄位空白提交不變更
- **WHEN** 尚未轉換的舊模式使用者在 Review 或 Main 個別高程欄留白後提交
- **THEN** SHALL 保留原值、dirty、確認與 results，回報無變更；v2 分區／托梁欄留白依新未設定語意，不套個別空白 no-op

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

#### Scenario: 初次 0 與第二層 100 是有效資料
- **WHEN** 全新 v2 DXF Review 依使用者用途分類辨識第一層與第二層圍令及支撐
- **THEN** SHALL 建立正常設定，第一層／支撐為 0.000 m、第二層為 0.100 m，保留預設不產生高程缺值或預設值提醒

#### Scenario: 已有缺值不初始化
- **WHEN** 既有 Project／paused Review 缺值、來源 requires_review，或使用者明確清空後重辨識
- **THEN** SHALL 保留原狀，不以全新 DXF 的初始政策補零或補 100

### Requirement: 個別修改只影響選定構件且入口符合階段

v2 的 Waler／Strut／Brace／CornerBrace 高程 SHALL 在 Review／Main 顯示為唯讀分區投影，提示來源分區，不接受個別高程命令或來源候選切換；需要不同高程時由使用者建立／改派分區。既有 Main 一般構件詳情不再個別套高程。托梁 SHALL 在共用視窗「托梁」頁按唯一選定身分獨立編輯型式及高程，只改該托梁，不改相關分區或其他托梁。Main SHALL 可維護已保存輔助身分設定，但不新增托梁／角撐幾何建模頁或回開 completed Review。

沒有可持久身分的 Review 輔助構件 SHALL 明示 session 限制；目前適用的無 replay key 高程僅當次有效及碰撞拒絕保護維持，不能用分區消除來源歧義。v2 一般構件無法安全綁定分區來源時須先修正，不用暫時顯示碼建立永久歸屬。舊模式保留原 Review 五類／Main 三類個別入口及空白 no-op，直到明確轉換；獨立四組按鈕不恢復。

#### Scenario: 一般構件拒絕個別覆寫
- **WHEN** A 區 S1 的唯讀高程為 -3.500，旁路提交 S1=-3.700
- **THEN** SHALL 拒絕，提示修改分區或改派，不寫第二份高程或改其他構件

#### Scenario: 托梁跨區只改自身
- **WHEN** Beam1 關聯 A／B 區支撐，使用者把 Beam1 改為 -3.700
- **THEN** SHALL 只改 Beam1，A／B 高程不動，保留並定位不同高程的既有關聯問題

#### Scenario: Review 個別角撐與托梁
- **WHEN** v2 Review 修改一支托梁的獨立設定，或嘗試個別改角撐高程
- **THEN** 托梁 SHALL 只改自身，角撐個別覆寫拒絕並提示修改來源分區；舊模式尚未轉換的原個別操作仍只改選定構件

#### Scenario: 完成後只編輯正式三類
- **WHEN** v2 Project 完成匯入或開啟
- **THEN** 三類正式 row 高程 SHALL 唯讀並顯示分區來源，已保存角撐／托梁可在共用設定維護；不新增輔助幾何編輯頁。舊模式的三類個別入口保留至明確轉換

#### Scenario: 無 replay key 構件顯示當次有效限制
- **WHEN** 舊模式適用的無 replay key 個別值，或 v2 托梁的 session 設定缺持久來源
- **THEN** SHALL 明示只限當次 session、續作未設定／requires_review；不得豁免來源碰撞及其他完成條件。v2 一般構件的永久分區指派仍須安全來源，不能依顯示碼建立

#### Scenario: 個別欄位固定修改整合後構件
- **WHEN** 使用者選取外框／中心線已整合的 B5，在 v2 嘗試個別高程或在舊模式使用原個別入口
- **THEN** v2 SHALL 拒絕覆寫並指向 B5 來源分區；舊模式只更新整合後 B5 及已綁定來源並重驗，不提供來源切換、不新增外框／中心線構件

#### Scenario: 來源識別碼不能繞過構件編輯邊界
- **WHEN** 個別高程命令收到僅存在來源清冊的來源目標，輸入可能為新值、原值或空白
- **THEN** 系統 SHALL 拒絕並提示重新選取目前構件，保留正式狀態，不執行來源分離或辨識重建

#### Scenario: 重新選取與無效草稿不串改目標
- **WHEN** 分區／托梁或相容個別編輯草稿目標因重辨識、選取或 revision 失效後提交
- **THEN** SHALL 拒絕且不串改另一構件／同位置來源；舊模式個別空白及同值維持 no-op，v2 依整窗最終差異判斷

### Requirement: 完成匯入須填妥高程但暫停保存不受阻擋

Pause／Save／Open SHALL 接受結構正確但設定未完成的 Project／Review，不新增首次向導或辨識前阻擋。v2 Review 完成匯入 SHALL 檢查目前未排除四類一般構件有唯一分區及有效分區高程，托梁有有效獨立高程；目前缺值／requires_review／待處理指派 SHALL 阻止完成並定位，不能補零或讀歷史組值。沒有目前構件的停用歷史不單獨阻擋完成。型式槽未選 SHALL 可交接並提示待設定，不因此豁免計算準備條件；不存在的種類不要求型式。既有幾何 blocking／人工確認／座標 gate 維持，高程齊全不保證合法。

舊 completed Project 與舊模式缺值 SHALL 不阻止開啟、保存或檢視／匯出可解析舊成果；新搜尋／人工重算／候選採用依原全案工程 gate 及新模式設定準備條件。舊模式的完成高程規則維持，不藉舊檔載入成功取得新計算資格。

#### Scenario: 有高程但未選型式可以匯入
- **WHEN** v2 全部適用構件有可靠有效高程且其他完成 gate 通過，S1 所屬區尚未選支撐型式
- **THEN** SHALL 可完成並交接待設定提示；相關支撐計算前須選型式，不要求先算出成果才能匯入

#### Scenario: 未分區或托梁缺值
- **WHEN** S1 未分區或 Beam1 高程未設定而嘗試完成
- **THEN** SHALL 留在 Review 並定位，不部分交接；Pause／Save 仍可用

#### Scenario: 高程未填齊先暫停
- **WHEN** Review 仍有構件未設定高程，使用者暫停並保存
- **THEN** 系統 SHALL 保留缺值並允許保存，續作後仍能定位缺值

#### Scenario: 完成前缺值檢查
- **WHEN** 使用者嘗試完成匯入，而仍有未排除適用構件缺值，或還原構件的 dormant 值仍須 review
- **THEN** 系統 SHALL 留在 Review，保留已設值及 Project，並提示缺值位置

#### Scenario: 全部個別設定從未批次仍可完成
- **WHEN** v2 一般構件已取得有效分區高程、托梁已獨立設定且其他完成 gate 通過，沒有任何批次歷史
- **THEN** SHALL 允許完成，不要求已移除的四組命令；舊模式原已全部個別填妥者仍按原資格完成

#### Scenario: 消失構件的停用歷史不阻擋完成
- **WHEN** 目前所有未排除適用構件已有有效實際高程，其他完成 gate 均通過，但仍保留完全無目前構件可對應的 disabled 舊記錄
- **THEN** 系統 SHALL 允許完成並保留舊記錄及停用原因，不要求使用者設定不存在的構件或另行確認／清除

#### Scenario: 高程齊全仍有幾何阻擋
- **WHEN** 全部高程已設定但仍有同高程下仍成立的 overlap 或 connection blocker
- **THEN** 系統 SHALL 繼續阻止完成，仍適用的 diagnostics 不得被消除；僅由不同高程造成的問題 SHALL 依目前高程重建

### Requirement: 無變更與失敗不得破壞目前正式狀態

分區及托梁修改 SHALL 採完整驗證／stage／commit／projection；所有頁、設定、有效投影、來源關係及 Review 確認同次提交。取消、格式非法、來源／baseline 過期 SHALL 保留原 state。最終草稿、有效值及 review 狀態完全等價 SHALL no-op，不改 dirty、時間、成果或 cache；有效明確設定可解除相同值的 requires_review，不把它當純 no-op。成功變更 SHALL 提供實際 changed subjects 並標 dirty；已提交後 projection 失敗維持新 state 及既有 stale guard，不回滾部分頁。未提交文字及已淘汰批次歷史不單獨觸發工程 effects。

#### Scenario: 多區中一個非法輸入
- **WHEN** 同次改 A／B 區高程及 Beam1，B 區輸入非法
- **THEN** SHALL 保留全部正式值與成果，留下可修正草稿，不先提交 A 或 Beam1

#### Scenario: 相同數值仍需確認
- **WHEN** 來源 requires_review，使用者在有效目標明確設定同數值
- **THEN** SHALL 重驗身分並可解除 review；單純開窗／顯示不得解除

#### Scenario: 真正無變更的批次套用
- **WHEN** 新設定視窗同次套用多區／托梁，全部最終設定／有效值等價且沒有需解除的 requires_review
- **THEN** SHALL 回報無變更，不新增 dirty 或使確認失效，不要求已移除四組勾選

#### Scenario: 舊選取已失效
- **WHEN** 個別編輯草稿建立後，subject／revision 已改變
- **THEN** 系統 SHALL 拒絕提交，不將草稿套用至同位置或同顯示代號的新構件

### Requirement: 高程工程用途須重驗關係與相關成果

有效整數 mm SHALL 繼續參與工程關聯、候選、重複／重疊及確認簽章；同高程仍只是必要條件。v2 分區變更 SHALL 在同一草稿更新全部本區成員與必要衍生限制，托梁變更只更新自身；跨區關係須重驗但不連動改其他區或改指定對象。Review 自動關係可沿原規則重配，人工決策失效保留並待確認；Main 指定 IDs 保留、失配定位。

Main 實質修改 SHALL 保留全部成果與選用、標 pending，沿既有 worker barrier／兩類 cache／projection guard，不清布局或立即重驗排列。純高程不使 XY／DXF binding stale。不同高程造成的舊 duplicate／competition SHALL 按現在事實重建，不用 UI 隱藏；同高程仍適用的問題保留 severity／identity。輸出使用共同結果狀態，不冒充新驗證。

#### Scenario: 改一區造成共用圍令或托梁失配
- **WHEN** A 改高程，原與 B 區構件／獨立托梁存在工程關聯
- **THEN** SHALL 只更新 A 的成員，重驗並定位失配，B 及托梁原值不動，歷史保留＋pending

#### Scenario: 平面重疊不等於合併
- **WHEN** 兩區高程不同且 Waler XY 重合，或改成同高程後重複
- **THEN** 前者 SHALL 保留各自來源並取消僅跨高程造成的競爭；後者保留 IDs 並報 duplicate，不自動合併

#### Scenario: 修改高程重驗關係
- **WHEN** 分區／托梁高程變更，或舊模式原個別修改使工程關係失效
- **THEN** SHALL 重驗確認、撤銷失效效果，Main 保留指定 IDs／全部成果與選用並 pending；不再增加成果清除確認或立即排列驗證

#### Scenario: 跨組說明跟隨當前事實
- **WHEN** 兩組圍令已設定不同高程但平面重疊
- **THEN** SHALL 保留來源、不顯示僅由跨高程造成的工程競爭；同高程競爭仍依原規則，不依組別選 winner
