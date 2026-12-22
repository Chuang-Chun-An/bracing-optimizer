# 多類構件的設計分區與型式

## 閱讀導航

- **P0 現在必讀（3 項）**：「分區與型式必須有明確關係」「支撐歸屬必須在同頁左右清單編輯」「只有正式且無阻擋錯誤的支撐能加入分區」。
- **P1 實作前閱讀**：交易讀「設定必須以完整草稿一次套用」「主畫面與其他輸入入口必須使用相同材料來源」；交接讀最後兩條；托梁另讀 [輔助構件](../auxiliary-design-members/spec.md)。
- **P2 需要時再讀**：純改號、寬度與 [保存規格](../project-schema-compatibility/spec.md)。不涉及輸出時可先跳過結果輸出實作；Solver 搜尋與評分不變。
- **分類**：分區／型式及編輯權限為 Product contract；交易／引用為資料契約；工程合法性沿既有 Domain，沒有新增 Solver Preference。

## Purpose

定義已實作設計分區與型式設定在成果歷史新流程中的交接邊界，保留清冊、輸入模式及材料來源解析，將換料立即重驗、分區拆容器與 legacy 清除改為保留方案和勾選、提示統一結果驗證，避免設定入口繼續執行舊成果政策。

## Requirements

### Requirement: 設定必須以完整草稿一次套用

分區、型式、構件歸屬及托梁頁 SHALL 共用獨立完整草稿；切頁、切列、箭頭、失焦及 Enter 不提交正式 state。Main 確定 SHALL 重驗 Project／成果 baseline、正式三類 rows 及輔助身分，原子更新清冊、解析投影、必要來源限制與成果 pending；Review SHALL 重驗 revision、fingerprint、來源身分及加入資格，原子更新 Live Review 設定、高程、派生關係及人工確認，不修改 Project。取消、失敗、過期及正規化 no-op SHALL 保留原 dirty、成果、時間、選用、cache 及對應 state。Main 開啟前的整筆工程草稿守衛及 Solver 視窗限制維持；不新增成果清除確認、立即排列重驗或部分提交。

#### Scenario: 三頁修改後取消
- **WHEN** 草稿換材料、移動構件、改區高程及托梁高程後取消
- **THEN** SHALL 丟棄全部草稿，兩個 owner 的正式狀態與歷史均不變

#### Scenario: 中途改回與過期提交
- **WHEN** 所有值改回原值，或提交時 baseline／來源已變
- **THEN** 前者 SHALL no-op，後者拒絕且保留可修正草稿，不部分提交任一頁

#### Scenario: 兩頁修改後取消
- **WHEN** 修改 T01 材料並移動多支支撐後關閉視窗或按取消
- **THEN** SHALL 丟棄草稿，正式設定、歷史、勾選及驗證完全不變

#### Scenario: 先移出再移回而沒有最終差異
- **WHEN** 草稿曾改動但確定時正規化後與原設定相同
- **THEN** SHALL no-op，不改時間／dirty／cache／驗證，不重驗或拆容器

#### Scenario: Main 確定換料及改派
- **WHEN** Main 一次確定新型式材料與支撐分區歸屬
- **THEN** SHALL 原子提交有效設定／row 投影、保留全部方案與勾選並標待驗證，Review 不變，不立即檢核排列或新增容器

### Requirement: 材料變更必須同步既有成果

型式材料、分區對應型式或構件歸屬使有效材料改變時，SHALL 同步目前輸入、相關畫面及現有材料摘要的材料來源；保留全部自動／人工／隱藏／多次方案 actual pieces、身分、來源、批次、選用與原求解時間，標記目前驗證 pending。MUST NOT 在設定 mutation 上驗新料長／雙 Jack Steel 分離、更新合法 verdict、拆容器、換排列或刪方案。材料來源 SHALL 從目前 resolver 投影，舊 snapshot 不偽裝為新計算。料長及其他工程問題由統一結果驗證回報；空白材料 fallback、非空但無料長的操作 gate、legacy 保留＋pending 維持。斜撐／角撐／托梁沒有既有配置成果時 MUST NOT 製造新成果或採購數量。

#### Scenario: 型式換料保留全部方案
- **WHEN** 多區共用的支撐或圍令型式換料
- **THEN** SHALL 同步目前材料來源並保留全部布局／選用，僅 pending，不立即判斷新料長是否合法

#### Scenario: 再換料不能直接恢復通過
- **WHEN** 原方案 3000 mm piece 不符乙材料，之後換回包含 3000 的甲
- **THEN** SHALL 仍待明確結果驗證，不藉換料清除其他 issues 或直接恢復綠燈

#### Scenario: 全部方案同步規格且排列不變
- **WHEN** T01 由甲改乙，A、B 區引用 T01，S1 有可見自動與隱藏人工方案
- **THEN** 所有投影 SHALL 使用目前乙材料來源，全部方案／勾選／排列保留並標 pending，不立即產生材料合法性判定

#### Scenario: 新規格缺少原方案料長
- **WHEN** 原排列為 3000／6000 mm Steel，而乙只允許 4000／6000 mm
- **THEN** 改料 SHALL 只 pending、不標新料長違規；按結果驗證後才回報 3000 piece 不符，不能改 4000 或清方案

#### Scenario: 新規格可用但原本另有問題
- **WHEN** 新材料含全部料長，但舊布局曾有 Jack／必要接點問題
- **THEN** SHALL 不在換料時清除其他 issues 或恢復綠燈；先 pending，明確結果驗證後按目前條件完整回報

#### Scenario: 再換材料修復料長
- **WHEN** 乙不含 3000，之後換到含 3000 的丙
- **THEN** SHALL 保留方案與選用、只 pending，不立即消除材料問題或發布通過；明確驗證後才更新最新判定

### Requirement: 專案模式必須以設定區塊明確分流

有效設定 v2 SHALL 啟用新三頁介面及唯讀一般構件材料／高程，新專案 SHALL 建立空 v2。缺設定或有效 v1 SHALL 在未明確轉換前保留既有資料模式，不因 Open／Save、匯入或顯示補清冊。Main「設計分區與型式」SHALL 對舊模式提供整理草稿入口，不再單純隱藏；取消及失敗不啟用新模式。存在但 null、非法或未知版本設定 SHALL 整筆拒絕，不能刪區塊降為 legacy。Project／Review 設定模式 SHALL 在正式交接前一致，矛盾不自動合併。所有模式成果修改均保留＋pending，不恢復清除政策。

#### Scenario: 空 v2 往返
- **WHEN** 無構件新專案保存再開啟
- **THEN** SHALL 保留空 v2、新入口及待設定語意，不退回 legacy

#### Scenario: 舊案只開草稿後取消
- **WHEN** 第三版舊案開啟新設定整理草稿後取消
- **THEN** SHALL 保留原 Zoning／材料、成果、模式及 dirty，不建立正式型式

#### Scenario: legacy 保留自由分區及逐支材料
- **WHEN** 缺設定區塊的相容舊案尚未確認轉換，在 Main 修改 Zoning／material_spec
- **THEN** SHALL 保留原自由編輯及成果保留＋pending；管理入口可開整理草稿，但不因開窗啟用 v2

#### Scenario: 空 v1 不被當成 legacy
- **WHEN** 開啟已保存且 forms／zones 均空的有效設定 v1
- **THEN** SHALL 保留 v1 模式，不誤降為缺清冊 legacy；新專案則建立空 v2，兩模式成果政策一致

#### Scenario: 無區塊往返不升級
- **WHEN** legacy 編輯後 Save／Save As 再 Open
- **THEN** SHALL 繼續缺設定區塊、保留編輯模式與全部歷史／pending，不補空 v2

#### Scenario: legacy 完成首次匯入仍沿原模式
- **WHEN** legacy 首次 DXF 匯入或恢復舊 paused Review 後完成附加／取代
- **THEN** SHALL 保留原材料／rows／無新清冊的交接方式；屬本次統一正式成果處理者不得回走 legacy 換料清除旁路

#### Scenario: legacy 與新 Review 設定模式矛盾
- **WHEN** legacy Project 被提供非缺省的新 Review 設定區塊
- **THEN** SHALL 拒絕並保留原狀，不藉結果格式升版升級設定或丟掉提供的清冊

### Requirement: 分區與型式必須有明確關係

新設定 v2 SHALL 支援圍令、支撐、斜撐、角撐、托梁五種類型式。型式 SHALL 有使用者可設定且全清冊唯一的識別碼、固定構件種類及可留白材料規格，不收納構件、不要求另填名稱。每個分區 SHALL 保存唯一名稱、一個可未設定的共同中心高程，以及圍令／支撐／斜撐／角撐各至多一個相符種類型式引用；沒有某類構件時 SHALL 允許該槽留空。非空材料 SHALL 引用相符用途的材料定義；不得把同名不同用途當同一材料。多區可共用型式，不因共用材料或高程合併分區。

每個一般構件 SHALL 至多直接歸屬一區，從該區對應種類型式取得材料及共同高程，不直接指定型式或個別覆寫。托梁 SHALL 不佔分區槽，依輔助構件規格獨立設定。Strut 的分區子集合 SHALL 維持原 Zoning 計算邊界及方向／排序／Jack／雙路規則，其他種類不成為 Support units。分區設定 SHALL 可不完整地編輯／保存；完成匯入與計算限制依高程及主驗證規格，不在草稿套用時自動拆區或要求四類齊全。舊模式轉換前 SHALL 依相容規格保留原資料。

全新 v2 DXF Review SHALL 依初始設定規格自動建立分區、相符種類型式及歸屬；初始型式材料 SHALL 全部為空字串，不自動採用圖面辨識材料。初始資料 SHALL 沿用本條一般設定規則，不新增預設旗標、特殊修改權限或再次確認。第一層／其他一般構件初始高程 0、第二層圍令 100 mm，托梁獨立 0 mm；其他非 DXF 新建／明確清空設定不自動修復。

#### Scenario: 一區各類材料不同但同高程
- **WHEN** A 區有 W1、S1、B1、C1，分別選各類型式並填 -3.500 m
- **THEN** 四構件 SHALL 各取對應型式材料並同為 -3.500 m，不把支撐材料套給其他種類

#### Scenario: 多區共用型式
- **WHEN** A、B 區共用支撐 S-T1，但高程分別 -3.500 與 -6.500 m
- **THEN** 材料 SHALL 共用而高程分開，支撐仍各區計算，不跨區協調 Jack

#### Scenario: 沒有斜撐的區與未完成設定
- **WHEN** A 區只含圍令與支撐，斜撐／角撐槽空白，另一區尚未填高程
- **THEN** SHALL 允許保存，不要求建立不存在類型；缺高程區標待設定，不能藉保存取得計算資格

#### Scenario: 選錯種類與多重歸屬
- **WHEN** 把支撐型式放入圍令槽，或最終草稿將同一 Waler 指派兩區
- **THEN** SHALL 拒絕整筆草稿並保留正式 state，不選第一個引用或複製構件

#### Scenario: 空白材料與空型式不同
- **WHEN** A 區選到材料留白的支撐型式，B 區沒有選支撐型式
- **THEN** A 區 SHALL 保留原支撐空材料備援，B 區回報型式待設定；新三類材料留白只表示尚無明確材料，不生成新 Solver 或採購備援

#### Scenario: 多區使用同一型式仍分別計算
- **WHEN** A、B 區引用 T01，T01 指定規格甲
- **THEN** 兩區支撐 SHALL 取得規格甲，各自維持原分區搜尋與相鄰比較範圍，不因同型式跨區協調

#### Scenario: 不同編號同規格型式仍可區別
- **WHEN** ST-A、ST-B 材料相同，既有相容資料的名稱亦相同
- **THEN** 系統 SHALL 保留兩筆獨立型式，選單以識別碼辨識兩者，引用不得依舊名稱或材料誤合併

#### Scenario: 材料留白不同於尚未選型式
- **WHEN** A 區引用材料留白的 T01，B 區尚未選型式
- **THEN** A 區 SHALL 可沿既有備援及其他條件計算，B 區 SHALL 回報型式準備未完成；均不得猜測材料或型式

#### Scenario: 預設資料可直接編輯
- **WHEN** 使用者開啟已初始化的新 v2 Review 設定
- **THEN** SHALL 看到普通分區與材料留白的普通型式，可依原規則改碼、選料、改高程及搬移，不要求先接受預設或解除系統鎖定

### Requirement: 支撐歸屬必須在同頁左右清單編輯

DXF Review 與 Main SHALL 提供同名「設計分區與型式」共用元件，含「設計分區」「構件型式」「托梁」三頁，預設分區。Main SHALL 在工程配置三類構件上下文均可到達此同一入口，不建立獨立托梁／角撐幾何編輯頁；Review SHALL 移除獨立高程按鈕，不保留停用占位。兩 owner 不共用 mutable state 或互相同步。

分區頁 SHALL 提供名稱、中心高程、四類型式槽、對應唯讀材料及構件種類切換；左右清單分別為「未分區」與「已加入本區」，顯示該類構件與目前歸屬。左側 SHALL 只包含尚未歸屬任何分區且具加入資格的構件，不得包含其他分區構件；搜尋 SHALL 只篩選當前可加入集合，不得使其他分區構件重新出現。向右 SHALL 只將搬移當下仍未分區的明確選取者加入目前分區；向左 SHALL 解除目前分區歸屬，使構件在同一完整草稿中成為未分區並讓新模式有效材料／高程待設定，不留下獨立值冒充繼承。構件若已屬其他分區，使用者 SHALL 先在原分區向左退出，再於目標分區向右加入；系統 MUST NOT 由目標分區直接覆寫其原歸屬。雙路 partner 不自動搬移，跨區問題仍由驗證回報。托梁不出現在一般分區搬移清單。

Main／DXF Review 的左右清單、多選批次及搜尋篩選搬移 SHALL 都只修改明確選取者。向右搬移時若選取已過期、偽造，或其草稿歸屬已不再是未分區，系統 SHALL 拒絕該構件的搬移並保留其原歸屬，不得部分覆寫該構件；同批其他仍未分區且具資格的明確選取者 MAY 正常加入。系統 MUST NOT 因 SharedLayoutGroup 阻止單支退出或加入、要求同選兩支、自動搬未選 partner、解除 group、另建 group、改 partner／pair origin、改成普通未配對支撐或另開 pair migration dialog。跨區或任一未分區 SHALL 保留配對身分與歷史成果／選用並沿原 pending 政策，只由共同驗證回報雙路同區資格不成立；修正後依目前 assignment 重驗，不保存額外 pair-zone／失效旗標。

#### Scenario: 圍令改派與支撐保留
- **WHEN** W1 屬 B 區，使用者在 A 區切換圍令種類並查看可加入清單
- **THEN** A 區 SHALL 不列 W1，使用者須先在 B 區將 W1 向左退出，再回 A 區向右加入；整段操作只改 W1，A／B 的支撐歸屬不變，W1 最終由 A 區取得圍令型式及高程

#### Scenario: 單支雙路搬移與未分區
- **WHEN** G1 的 S1／S2 原屬 A 區，使用者只將 S1 向左退出，S2 未選，之後在 B 區將未分區的 S1 向右加入
- **THEN** SHALL 不帶走 S2；中間狀態 S1 待設定且保留幾何／歷史，最終 SHALL 保留 S1→B、S2→A，跨區 pair 不取得計算資格

#### Scenario: 從其他分區批次移入
- **WHEN** S3 屬 B 區、S4 未分區，使用者在 A 區查看左側並搜尋或多選
- **THEN** 左側 SHALL 只列可加入的 S4，不列 S3；向右只可把 S4 加入 A 區，S3 保持 B 區且不得因搜尋、重新整理或多選事件被直接改派

#### Scenario: 先退出再加入另一分區
- **WHEN** 使用者在 B 區將 S3 向左退出，再切到 A 區選取 S3 並按向右
- **THEN** 草稿 SHALL 依序保存 S3→未分區、S3→A 的操作結果；B 區不再含 S3，A 區列出 S3；Review 入口確定前正式 Review 不變，完成匯入前 Current Project 不變；Main 入口確定前 Project 不變，提交後不修改 Review

#### Scenario: 過期或偽造選取不得直接覆寫
- **WHEN** A 區向右搬移事件帶有 S3，但搬移當下草稿顯示 S3 仍屬 B 區
- **THEN** 系統 SHALL 拒絕將 S3 改為 A 區並保留 S3→B；若同批另有仍未分區且具資格的 S4，S4 MAY 正常加入 A 區，且不得以 S3 的失敗回復或覆寫 S4

#### Scenario: 移出及搜尋
- **WHEN** 將 S1 向左移出後搜尋 S2，再清除搜尋
- **THEN** S1 草稿分區 SHALL 留白，搜尋不遺失其他草稿歸屬，不把被篩選列全部加入或移出

#### Scenario: 只移動雙路其中一支
- **WHEN** 使用者只選 G1 的 S1，先由 A 區退出再加入 B 區，S2 留 A 區
- **THEN** 系統 SHALL 保留 S1→B、S2→A，可套用、關閉視窗及保存；不得自動改 S2、阻止單支退出或加入、解除 G1 或改 pair origin，歷史成果／選用沿原 pending 政策保留；共同驗證須定位 G1、S1／S2 及兩區並回報無雙路計算資格

#### Scenario: 匯入後在 Main 更換型式材料
- **WHEN** v2 Project 已完成匯入且有 T01 規格甲的多個保存成果，使用者從 Main 入口把 T01 改乙並確定
- **THEN** SHALL 透過 Project 設定交易更新目前材料投影及統計、保留全部方案與勾選並標待驗證，不立即更新材料合法性問題，沿既有 snapshot／cache 政策，不修改 active／paused／completed Review 設定

#### Scenario: 匯入後在 Main 新增分區並改派
- **WHEN** v2 Project 已完成匯入，使用者在 Main 新增 B 區、選型式，先將 A 區 S1 退出，再將未分區 S1 加入 B 區後確定
- **THEN** SHALL 在同一 Project 交易新增分區及更新最終歸屬，保留全部方案、批次、排列與勾選並標待驗證，不把改派寫回 Review 或要求重開 DXF 匯入

#### Scenario: 無 DXF 手動新專案可建立設定並計算
- **WHEN** 使用者建立無 DXF 的新專案，手動新增正式構件並在 Main 建立分區／型式、明確設定高程
- **THEN** SHALL 使用空 v2 完成設定，未分區正式構件可加入且無來源寬度顯示無法比較；其他工程條件成立即可計算，不要求 DXF 辨識或人工確認

### Requirement: 主畫面與其他輸入入口必須使用相同材料來源

v2 的 Main 詳情、inline、CAD、Review、builders、人工配置、材料摘要及現有匯出 SHALL 使用同一有效設計解析規則。一般構件材料／高程 SHALL 唯讀並顯示來源分區與型式；Main 既有單筆分區下拉可沿用同一設定交易，但不允許自由輸入未建立分區。Jack／必要接點／原工程幾何仍逐支編輯，不把規則複製到 UI。托梁設定依其獨立記錄；completed Review 不作 Project 的當前值來源。

新建一般構件 SHALL 未分區、未設定高程，不猜零、型式或鄰近分區；CAD 幾何更新保留原設定歸屬，傳入的材料／高程不得覆寫分區。新建與修改仍依統一 pending 與原子 CAD ACK 邊界。舊模式未轉換前保留原相容編輯及 metadata，不套 v2 投影破壞舊值。

#### Scenario: CAD 更新與手動新建
- **WHEN** CAD 更新 A 區 S1 並帶來不同材料，或手動新增 S2
- **THEN** S1 SHALL 保留 A 區設定，S2 未分區且高程待設定；不得從 S1 或 DXF Z 猜值

#### Scenario: 所有旁路讀到相同值
- **WHEN** Main 修改 A 區高程及圍令型式並提交
- **THEN** 詳情、builder、結果驗證與現有材料來源投影 SHALL 同時使用新值，不讀 completed Review 舊值

#### Scenario: 主畫面改派分區
- **WHEN** S1 在主畫面整筆草稿選擇引用 T02 的 B 區並套用
- **THEN** 其型式及材料 SHALL 與集中設定視窗一致更新，Jack 與必要接點原值保留

#### Scenario: CAD 更新幾何帶有不同材料
- **WHEN** 已屬 A 區的 S1 接受既有合法 CAD 幾何更新
- **THEN** S1 SHALL 保持 A 區及其型式材料，實質幾何修改仍保留全部方案與勾選並標 pending，不藉材料來源投影沿用過期判定

### Requirement: 設定引用與刪除必須保持一致

系統 SHALL 拒絕空白分區名稱、空白或清冊內重複的型式識別碼、專案內重複分區名稱及未知型式引用；不要求使用者提供型式名稱，既有相容名稱可重複。引用中的型式及仍有支撐的分區 SHALL 不能刪除，提示先解除引用／歸屬。未被分區使用的型式也 SHALL 算材料規格引用；材料定義改名 SHALL 同步型式引用，引用中的支撐材料定義 SHALL 不能刪除或改用途。純分區改名 SHALL 以同一分區身分更新正式引用；型式識別碼變更 SHALL 依「型式識別碼必須可由使用者設定並同步引用」一併改引用，不自動重分組或改材料排列。

#### Scenario: 未使用型式仍引用材料
- **WHEN** ST-A 引用規格甲但沒有分區使用，使用者刪除支撐規格甲
- **THEN** SHALL 拒絕並列 ST-A 引用；規格甲改名時 SHALL 同步 ST-A，不遺失引用

#### Scenario: 被使用設定不能直接刪除
- **WHEN** A 區含 S1，A 區引用 ST-A，使用者刪除 A 區或 ST-A
- **THEN** SHALL 分別指出支撐歸屬或分區引用並保留草稿，不隱含移走支撐或刪除成果

### Requirement: 只有正式且無阻擋錯誤的支撐能加入分區

此 requirement SHALL 擴充適用四類一般構件。Review 新加入者須有唯一、可追溯的當前正式構件身分，非候選／排除／身分碰撞；不要求人工確認。既有幾何／來源阻擋仍不得繞過。僅因缺分區／缺型式／缺高程或現有高程連接失配而產生的診斷 SHALL 不阻止開設定、分配或重設分區高程；提交後仍重建完整診斷與確認，不將問題隱藏或降低 severity。資格 SHALL 根據結構化問題來源判斷，不比對中文訊息；無法證明屬可修正設定問題者維持原限制。Main 全部正式三類 rows 及已保存的角撐設定身分可編輯，不要求 DXF 或全案工程 gate 先成功。

失去資格的已指派來源 SHALL 保留待處理資訊並允許移出，不交給同顯示 ID 的其他來源；Review 完成前須修正目前無效指派，不能默默丟棄。warning／寬差不剝奪資格。僅一般構件本身問題影響加入，無關構件錯誤不擴大。

#### Scenario: 缺高程可以回到設定修正
- **WHEN** 新 S1 正式幾何與來源唯一，但因尚未分區缺高程而有 error
- **THEN** SHALL 可加入已填高程的區；重建後重新檢查連接，不要求先用已移除的個別高程入口

#### Scenario: 幾何歧義與來源碰撞不能繞過
- **WHEN** W1 尚未正式化、只有候選或來源身分多解
- **THEN** SHALL 拒絕加入，不藉填高程建立假的正式構件

#### Scenario: 重新辨識換顯示碼
- **WHEN** 已指派來源 A 失效，新來源 B 恰好顯示原 S1
- **THEN** SHALL 保留 A 待處理，不將 A 的分區交給 B

#### Scenario: 未人工確認仍能加入
- **WHEN** S1 已正式辨識且本身無阻擋問題，尚未人工確認，圖上別處仍有錯誤
- **THEN** SHALL 允許 S1 加入，不等待人工確認或全圖完成；完成 Review 原有確認 gate 仍保留

#### Scenario: 候選與阻擋構件不能加入
- **WHEN** 來源僅為候選、已排除、身分碰撞，或正式 S2 有不屬設定修正範圍的幾何／來源阻擋
- **THEN** SHALL 拒絕加入及過期／偽造選取，不建立假構件；僅缺分區／高程或現高程失配者依新資格條款可進設定，重建後 blockers 仍有效

#### Scenario: 重新辨識後不誤套同編號
- **WHEN** 原 S1 已指派，但重新辨識使其來源失去資格，新的另一來源恰好顯示 S1
- **THEN** SHALL 保留原來源待處理資訊，不將指派交給新的 S1，允許查看／移出原指派

### Requirement: 辨識寬度與設計寬度必須分開呈現

支撐與圍令 SHALL 分別顯示程式辨識的圖面寬度，以及從其分區型式材料解析的唯讀設計寬度，例如 H400×200 取 `200 mm`、H400×408 取 `408 mm`。兩值均為有限正數且來源可靠時，系統 SHALL 使用未四捨五入的 mm 絕對差比較；差異 `> 1 mm` 顯示黃色警告，差異 `<= 1 mm` 不警告。缺失、非有限、非正、空材料或材料無法解析時 SHALL 顯示無法比較，不補零或猜值。

DXF Review 選取正式支撐或圍令時，工程資料 SHALL 顯示對應的圖面寬度、設計寬度與比較結果。正式圍令的接觸位置修改工具開啟時，SHALL 使用同一設計寬度比較結果；MUST NOT 在工程資料與修改工具各自建立不同門檻或解析規則。若修改工具另有圖面寬度對採用寬度的提醒，兩項提醒 SHALL 各自以圖面寬度為基準分別顯示，MUST NOT 以採用寬度與設計寬度的差異替代任一項。

warning 不阻擋加入分區、人工確認、接觸位置預覽／套用、完成匯入或計算，不改工程 verdict、Solver、來源幾何、採用寬度或材料規格。Main 只使用明確有效 Project→DXF binding；手動／CAD／無可靠來源不得借用同名 Review 值。斜撐、角撐與托梁維持既有寬度呈現，本 change 不為其新增設計寬度比較；舊模式顯示不自動轉換設定。

#### Scenario: 邊界與無來源
- **WHEN** 支撐兩值差 `1 mm`、另一支差 `1.1 mm`、手動支撐無來源
- **THEN** SHALL 分別不警告、黃警告、無法比較，三者不因寬差喪失資格或回寫幾何

#### Scenario: 差值邊界
- **WHEN** 辨識寬度為 `349 mm`、設計寬度為 `350 mm`，之後辨識值為 `348.9 mm`
- **THEN** 前者差 `1 mm` SHALL 不警告，後者差 `1.1 mm` SHALL 黃色警告；不能因顯示取整而漏掉後者

#### Scenario: 寬差不影響合法辨識資格
- **WHEN** 已正式辨識的 S1 寬度 `350 mm`，分區指定 H400×400，其餘完成 Review 條件成立
- **THEN** SHALL 顯示設計寬度 `400 mm` 及黃色差異 `50 mm`，保留圖面 `350 mm`；仍可加入、確認及完成匯入

#### Scenario: 材料空白或非可解析規格
- **WHEN** 辨識寬度存在，但型式材料空白或沒有可解析的平面斷面寬度
- **THEN** 工程寬度 SHALL 顯示無法比較，不猜值或新增材料必填限制，原空材料計算備援維持

#### Scenario: Main 有來源與無來源寬度分開處理
- **WHEN** v2 Main 有具可靠 DXF 寬度的 S1 與無 DXF 來源的手動 S2
- **THEN** SHALL 對 S1 依 `1 mm` 規則比較，S2 顯示無法比較；兩支皆可加入分區，不把 S1 或同名 Review 值套給 S2

#### Scenario: 圍令設計寬度不符
- **WHEN** DXF Review 的正式 W1 圖面寬度為 `350 mm`，其分區圍令型式材料為 H400×408
- **THEN** 工程資料 SHALL 顯示圖面寬度 `350 mm`、設計寬度 `408 mm` 及黃色差異 `58 mm`
- **AND** W1 仍可確認、完成匯入並在其他工程條件成立時計算

#### Scenario: 圍令設計寬度在邊界內
- **WHEN** 正式 Waler 的圖面寬度與設計型式寬度差異分別為 `1.0 mm` 與 `1.1 mm`
- **THEN** 前者 MUST NOT 顯示不一致提醒，後者 SHALL 顯示黃色提醒

#### Scenario: 圍令兩項提醒可同時顯示
- **WHEN** 圖面寬度為 `350 mm`、修改工具採用寬度為 `400 mm`、設計型式寬度為 `408 mm`
- **THEN** 修改工具 SHALL 分別顯示「圖面 vs. 採用」差異 `50 mm` 與「圖面 vs. 設計型式」差異 `58 mm`
- **AND** MUST NOT 只顯示採用寬度與設計型式寬度的 `8 mm` 差異

#### Scenario: 圍令提醒不建立自動同步
- **WHEN** 使用者看到圍令圖面寬度與採用／設計型式寬度提醒，但未修改設定或套用修補
- **THEN** 圖面寬度、採用寬度、型式材料、正式幾何與 Solver state SHALL 保持不變

### Requirement: Review 設定必須隨正式匯入交接

Live Review SHALL 獨立保存清冊、來源綁定分區、分區高程及托梁設定；暫停／保存／恢復不依顯示編號重猜。完成匯入 SHALL 使用同次正式轉換 mapping 一次交接四類歸屬、輔助身分、托梁記錄、清冊及解析投影。Main 後續修改不回寫 Review；子視窗確定後取消整次匯入不改 Project。來源失配／stale mapping／身分碰撞／失敗 SHALL 整筆拒絕並保留原 Project，不能部分採用或偽造來源。

v2 Review 完成時一般構件 SHALL 有分區有效高程、托梁有獨立有效高程；型式未完成 SHALL 可交接待設定，不豁免原人工確認、blocking diagnostics、座標及連接 gate。此為高程來源集中後對原「未分區仍可完成」條款的明確取代；Pause／Save 不要求完成設定。舊模式尚未轉換的既有匯入資格維持原契約，不能混入 v2 清冊。

全新 v2 DXF Review 的自動分區／型式／高程 SHALL 一併使用上述正常交接；保留有效初始值者 SHALL 不因「沒有人工設定歷史」而阻擋或提醒。對使用者刻意移出分區／清空高程、舊 paused Review 缺值及來源失配者，原缺值與 blocking 契約 SHALL 保持，不套用初始化豁免。

#### Scenario: 正式重新編號及輔助對映
- **WHEN** Review W1、S1 及 Beam／CornerBrace 在交接時配置不同正式身分
- **THEN** SHALL 按同次 mapping 帶入正確歸屬及高程，不按字串號碼或順序猜配

#### Scenario: 未分區先暫停
- **WHEN** v2 Review 存在未分區 S1 而使用者暫停，之後嘗試完成
- **THEN** 暫停／保存 SHALL 可用；完成須定位 S1 高程來源待設定並留在 Review，不部分交接

#### Scenario: 暫停後恢復分區
- **WHEN** 未人工確認的正式支撐已加入 A 區，暫停、保存再恢復相同來源 Review
- **THEN** SHALL 恢復其明確來源歸屬及型式，重建寬度比較，不要求重新分區或假造人工確認

#### Scenario: 正式 ID 重新編號仍正確帶入
- **WHEN** Review 的 S1 在完成轉換後正式編號不同
- **THEN** SHALL 透過同次 mapping 把設計分區帶給正確正式支撐，Project 的材料與分區型式一致，不指派給同名另一構件

#### Scenario: 子視窗確定後取消整次匯入
- **WHEN** Review 設定已確定，但使用者取消整次匯入且未採用到 Project
- **THEN** 原 Current Project 清冊、支撐及成果 SHALL 保持不變；保留／放棄 Review 的外層語意仍沿既有流程

#### Scenario: 保留空材料初始型式完成交接
- **WHEN** 全新 v2 Review 已有合法初始分區、型式及有效高程，且其他必要確認與工程 gate 通過
- **THEN** SHALL 可完整匯入，即使使用者從未開過設定；材料空白不被誤判成型式未選，不新增確認對話

### Requirement: 首次匯入必須依附加或取代交接清冊

附加 SHALL 保留 Project 既有清冊／歸屬／托梁設定／材料及高程，採用本次完整 Review 清冊與正式構件。型式識別碼 trim 後精確碰撞 SHALL 列出全部並整筆停止，即使同材料或不同種類亦不自動改號／合併。分區名稱 trim／casefold 重複亦整筆停止。內部分區 ID 及輔助構件 ID 碰撞 SHALL 先保留既有與本批未撞號 ID，再配置新 ID，用同次完整 mapping 更新所有引用，不回寫 Review。

取代 SHALL 採用完整 Review 清冊、一般／輔助構件設定與有效投影，淘汰被取代的舊設定，不因被取代型式同碼而拒絕；保留材料定義／庫存，成果沿現行整批匯入政策，不當成純改號。Project 舊模式未明確轉換時不能透過附加／取代偷偷啟用 v2；單次匯入及 completed 不回開維持。

#### Scenario: 型式撞碼及內部 ID 撞碼不同處理
- **WHEN** Review 型式 ST1 撞 Project ST1，另有內部分區／托梁 ID 撞號
- **THEN** SHALL 先因型式衝突整筆停止；修正型式碼後，內部 ID 才可按明確 mapping 配置，不部分交接

#### Scenario: 取代清理被淘汰設定
- **WHEN** 使用者完成首次取代匯入
- **THEN** SHALL 只保留新清冊及其一般／輔助構件引用，材料定義／庫存保留，Review 歷史保持原身分且不雙向同步

#### Scenario: 附加遇到相同型式識別碼停止
- **WHEN** Project 已有 T01 規格甲與 A 區的人工 S1，Review 有 T01 規格乙與不同名 B 區，嘗試首次附加
- **THEN** SHALL 列出 T01 衝突並提示回 Review 改識別碼，原 Project 清冊／rows／成果／dirty 不變，不配置替代型式 ID，Review 可繼續修正

#### Scenario: 同編號同材料仍不可合併
- **WHEN** Project 與 Review 的型式均為 ST-A 且材料及歷史名稱相同，嘗試附加
- **THEN** SHALL 仍拒絕型式識別碼碰撞，不因內容相同合併、覆寫或自動改號

#### Scenario: 改號重試後保留自訂編號
- **WHEN** 使用者在 Review 將碰撞 T01 改為唯一的 ST-B，相關 B 區引用同步後重新完成附加並 Save／Open
- **THEN** SHALL 保留 Project 原 T01／A 區及既有人工／CAD 支撐，新 ST-B／B 區及本次支撐取得正確材料，保存重開仍為 ST-B，不再改號；Review 保留自己的已接受 ST-B 設定

#### Scenario: 分區 ID 撞號仍正確交接
- **WHEN** Project 與 Review 的分區皆為 Z01 但名稱不同，型式識別碼不同而材料及歷史名稱相同，選擇附加
- **THEN** SHALL 保留 Project Z01，給 Review 分區未占用的新 Project ID 並完整轉換引用；型式識別碼保持原樣，兩筆型式不合併，分區配置不占用本批其他分區 ID

#### Scenario: 分區名稱重複時退回 Review 修改
- **WHEN** Project 已有「A區」，Review 新分區名稱為「 a區 」，使用者選擇附加
- **THEN** SHALL 沿 trim／casefold 規則回報衝突並停止交接，Project 清冊／rows／成果不變；使用者在 Review 改為唯一名稱後可重新完成附加

#### Scenario: 取代清冊不保留舊工程引用
- **WHEN** Project 已有人工支撐、使用中及未使用的舊分區／型式，Review 使用相同型式識別碼，使用者完成首次取代
- **THEN** SHALL 採用完整 Review 清冊與構件，不因舊型式撞號拒絕、不殘留舊清冊或舊構件引用；材料定義／庫存保留，成果沿原取代政策，Review 原 state 不被改寫

#### Scenario: 交接失敗或基準過時不部分採用
- **WHEN** 準備附加／取代期間 mapping 失效、Project baseline 改變，或任一 staging 驗證失敗
- **THEN** SHALL 拒絕採用並保留原 Project／正式 ID，Review 可繼續修正；再次完成須以目前狀態重建映射，不沿用過期對照

### Requirement: 型式識別碼必須可由使用者設定並同步引用

型式識別碼 SHALL trim 後非空且全清冊精確區分大小寫唯一；不同種類亦不得同碼，以保留既有碰撞政策。改號 SHALL 同次更新所有分區槽／托梁引用，不按材料或相容舊名稱合併。型式頁及選單 SHALL 顯示識別碼、種類與材料，不另填名稱。已被引用的型式種類 MUST NOT 直接改為另一種類；須另建並明確改派。空白／重複碼與引用錯誤 SHALL 保留輸入並阻止切換動作略過錯誤，不部分採用。

只有完整工程語意等價的純改號 SHALL 保留目前有效驗證 proof、全部歷史／選用／時間及 cache，沿既有等價轉接，不呼叫 evaluator；原 pending／過期 proof 不升級。改回無差異 SHALL no-op；同次實質換料／高程／歸屬變更 SHALL 走 pending。仍被引用的型式／分區刪除 SHALL 拒絕並指出引用，除非同次草稿已解除／改派全部引用。

#### Scenario: 多種類引用改號
- **WHEN** 圍令 W-T1 被多區使用，或托梁型式被多支托梁使用後改號
- **THEN** 全部對應引用 SHALL 一次同步，純改號不重算；重複碼／跨種類改號碰撞拒絕整筆

#### Scenario: 型式刪除及材料定義改名
- **WHEN** 刪除仍被引用的型式，或修改被五類型式引用的材料定義名稱／用途
- **THEN** 刪除 SHALL 先要求解除引用；材料改名沿既有明確引用同步更新全部型式，用途改變造成種類不符拒絕，不默默改料

#### Scenario: 新增自訂編號不必填名稱
- **WHEN** 使用者新增型式，將建議編號改為「 ST-A 」，材料留白，指定 A 區引用它後確定
- **THEN** SHALL 保存識別碼 `ST-A` 及 A 區的對應引用，不要求型式名稱；畫面以 `ST-A` 識別型式，空材料沿既有備援

#### Scenario: 修改被多區引用的編號
- **WHEN** A、B 區引用 T01，使用者把 T01 改為 ST-A，材料與成員不變
- **THEN** SHALL 在同一草稿及成功提交後將兩區引用都改為 ST-A，其他型式不變；全部方案、批次、勾選、目前有效驗證及時間與 cache 保留，不執行求解或材料重驗

#### Scenario: 有效驗證在改號及重開後仍有效
- **WHEN** 各方案及組合已有對目前工程條件有效的通過、失敗或未完成驗證，使用者僅修改型式識別碼及相應引用，再刷新、檢查 freshness 並以 schema 6 Save／Open
- **THEN** SHALL 保留原判定、全部原因與驗證／計算時間，驗證證據仍適用改號後的設定，不變 pending、不新增驗證或計算批次，也不改勾選

#### Scenario: 改號不恢復過期判定
- **WHEN** 改號前已 pending，或驗證證據缺失／過期／規則版本不相符，使用者只改型式識別碼
- **THEN** SHALL 保持 pending，不以改號轉接證據為由把舊通過、失敗或未完成當成目前有效判定，也不自動驗證

#### Scenario: 同次改號及真實換料仍待驗證
- **WHEN** 使用者將 T01 改為 ST-A，同時更換材料或把支撐移至另一分區
- **THEN** SHALL 保留全部方案／批次／勾選並按真實影響標 pending，沿既有 cache／snapshot 政策，不立即重驗料長或拆分成果，也不藉改號例外保留舊綠燈

#### Scenario: 舊驗證工作不可覆蓋已提交改號
- **WHEN** 驗證工作依改號前快照產生結果，完成前正式設定已接受改號
- **THEN** SHALL 沿既有快照採用 guard 拒絕過期結果；已轉接的有效目前判定仍保留，不以舊 worker 覆蓋新正式 state

#### Scenario: 重複或空白輸入不部分更新
- **WHEN** T01、T02 均存在，使用者把 T01 改為「 T02 」或全空白並嘗試切頁或確定
- **THEN** SHALL 顯示重複或空白原因、保留待修正輸入，T01／T02 與全部引用仍為原有效草稿，正式 state 不變，不以切頁或確定忽略該錯誤

#### Scenario: 精確識別與同材料不合併
- **WHEN** 使用者建立 `ST-A`、`st-a` 兩型式且材料相同
- **THEN** SHALL 沿既有區分大小寫的識別契約保留兩筆，僅頭尾空白不同的同碼輸入則拒絕；同名歷史資料或同材料不得造成合併

#### Scenario: 取消及改回原碼
- **WHEN** 使用者改號後取消／關閉，或改回原碼且沒有其他變更後確定
- **THEN** 前者 SHALL 丟棄全部草稿，後者 SHALL 沿 no-op 路徑；均不改正式設定、dirty、時間或 cache

#### Scenario: 舊名稱保存相容且不再顯示
- **WHEN** 既有 v1 型式帶相容舊名稱，在其相容模式保存／恢復或明確整理轉入 v2
- **THEN** SHALL 保留有效識別碼與引用，舊名稱不作引用／合併鍵、不在型式欄位顯示；v2 不要求額外名稱欄

### Requirement: 左右清單搬移後必須接續來源清單操作

成功搬移後 SHALL 保留搜尋／種類／排序，依來源當前可見順序從第一個搬出位置往後選尚存列，沒有則選前列；來源單選、列及鍵盤焦點、捲動與詳細資訊同步，目的側不自動選搬入列。來源搬空 SHALL 清選取／詳細資訊並將鍵盤焦點留來源。無選取、拒絕、搜尋、切區或切種類本身不搬構件、不自動選被篩掉者，不改未選雙路 partner。

#### Scenario: 搜尋下多選接續
- **WHEN** 來源可見 W1、W3、W5，選 W1／W5 移入後仍有 W3
- **THEN** SHALL 接續 W3、保留搜尋／種類，目的側不自動選取，不以字串編號推測下一列

#### Scenario: 搬空與無選取
- **WHEN** 搬走來源最後一批列後再按箭頭
- **THEN** SHALL 清空詳細資訊且後次無變更，不自動搬其他種類或清搜尋

#### Scenario: S1 向右搬後接續 S2
- **WHEN** 左清單可見 S1、S2、S3，使用者只選 S1 並按向右
- **THEN** SHALL 只把 S1 搬入目前區，左側單選 S2、列焦點及鍵盤焦點在左側 S2、S2 可見且詳細資訊對應 S2；右側不自動選取 S1

#### Scenario: 反向移出也接續來源
- **WHEN** 右清單可見 S1、S2、S3，使用者選 S1 按向左
- **THEN** SHALL 清空 S1 分區，右側自動單選並聚焦 S2，詳細資訊對應 S2，左側無舊選取或自動選取搬入列

#### Scenario: 多選按可見順序接續
- **WHEN** 來源可見 S1、S2、S3、S4，使用者選 S1 與 S3 並成功搬移
- **THEN** SHALL 只搬 S1／S3，來源單選 S2，不依點選順序或文字編號推斷接續列

#### Scenario: 搬到尾端及搬空
- **WHEN** 來源可見 S1、S2、S3，使用者搬走 S3，之後選取並搬走剩餘全部列
- **THEN** 第一次 SHALL 接續 S2；搬空後 SHALL 無選取／列焦點、鍵盤焦點回來源、支撐詳細資訊清空，不顯示舊寬度

#### Scenario: 搜尋下只在可見列接續
- **WHEN** 搜尋後來源只顯示 S2、S4，使用者搬走 S2
- **THEN** SHALL 保留搜尋內容，接續 S4，不選被篩掉的 S3；清除搜尋時仍保留正確草稿歸屬，不額外搬移

#### Scenario: 無選取或拒絕不自行移動
- **WHEN** 沒有選取按箭頭，或未選分區便嘗試向右
- **THEN** SHALL 保留原歸屬及選取狀態；需要時沿原流程顯示原因，不自行選第一列或搬動支撐

### Requirement: 設計分區待選資格必須與正式連接及 pending 分離

DXF Review SHALL 讓來源身分唯一可追溯、本體或軸線可靠，且沒有使 member 本身失效之來源／幾何錯誤的 member 出現在設計分區待選清單。

正式連接未完成、`selection_source == "unresolved"` 或未分類為 pending，MUST NOT 單獨構成排除理由。Warning MUST NOT 自動取消待選資格。

來源重複造成 member identity 不唯一、軸線失敗、不可靠本體或其他使 member 本身失效的 error／critical，SHALL 維持不可選。

#### Scenario: 可進待選但目前仍是 error

- **WHEN** member 的來源及本體／軸線可靠
- **AND** 正式連接失敗原因不符合 pending
- **THEN** member SHALL 出現在待選清單
- **AND** 顯示 SHALL 維持 error

#### Scenario: 可進待選且為 pending

- **WHEN** member 是可靠 Review member
- **AND** structured assessment 證明只有目前高程不符
- **THEN** member SHALL 出現在待選清單
- **AND** Review projection MAY 顯示 pending

#### Scenario: Member 本身不可靠

- **WHEN** 來源身分不唯一，或本體／軸線存在 completion-blocking 幾何錯誤
- **THEN** member MUST NOT 成為設計分區待選項目
- **AND** 系統 SHALL 保留原有 blocker

### Requirement: Y29 第一層 B12 至 B19 必須保留調整入口但維持 error

Y29 第一層 B12～B19 SHALL 全部出現在設計分區待選清單。它們目前 MUST NOT 分類為 pending，因現有幾何證據沒有在另一既有高程形成完整且唯一的兩端關係。

#### Scenario: B12、B18、B19

- **WHEN** 系統評估 Y29 第一層 B12、B18 或 B19
- **THEN** W6 一端成立、另一端缺失的結果 SHALL 維持 error
- **AND** 該 Brace SHALL 保留於待選清單

#### Scenario: B13 至 B17

- **WHEN** 系統評估 Y29 第一層 B13、B14、B15、B16 或 B17
- **THEN** W2 一端成立、另一端缺失的結果 SHALL 維持 error
- **AND** 該 Brace SHALL 保留於待選清單

#### Scenario: 使用者只改派部分 Brace

- **WHEN** 使用者只選取 B12、B15 與 B19 進行分區改派
- **THEN** 改派 SHALL 只變更這三支 member 的設定
- **AND** 其他 B13、B14、B16、B17、B18 的設定 MUST 保持不變
- **AND** 正式關係 SHALL 在提交後完整重算

### Requirement: 歷史 B15 歧義不得因待選資格而降級

`Y29_test.dxf` 的 B15 與 Y29 第一層 B15 SHALL 視為不同 fixture 案例。歷史 B15 的 W18／W19 歧義 SHALL 維持 error；若其來源及軸線可靠，仍 MAY 保留於設計分區待選清單。

#### Scenario: 歷史 B15 有 W18／W19 多解

- **WHEN** `Y29_test.dxf` B15 同一端存在 W18 與 W19 合法候選
- **THEN** 顯示 SHALL 維持 blocking ambiguity error
- **AND** MUST NOT 分類為 pending
- **AND** 可靠 member 的待選資格 SHALL 獨立判斷

### Requirement: 人工修補後的角撐必須保留並可調整設計分區

第二版設計分區模式下，使用者採用角撐修補、修補目標是**已辨識且已有構件身分**的角撐時，系統 SHALL 由該修補指令產生一筆身分對應：修補前身分 → 修補後身分（修補 subject key）。分區設定 MUST NOT 因此被改寫；Review 設計清單、高程投影與材料投影 SHALL 經由此對應，以修補前身分的既有歸屬解析修補後的角撐。

對應只在下列條件全部成立時產生；任一不成立 SHALL 不產生對應，修補後的角撐依現行行為顯示需處理，MUST NOT 以顯示編號、幾何相近或第一筆猜配：
- 修補前與修補後身分都存在且不相同；
- 修補前身分目前沒有指向其他身分的對應；
- 沒有其他對應已指向修補後身分；
- 修補前與修補後身分的來源角色、正規化來源 identity 相同。

修補前身分本身已是其他對應的擁有者（例如同一支角撐再次修補）時，這些對應 SHALL 一併改為指向修補後身分，再加入本筆對應；結果 MUST NOT 形成「A→B→C」的鏈結。

修補目標是辨識失敗來源（目前沒有正式角撐）時，系統 MUST NOT 產生對應；新建立的角撐 SHALL 與其他新構件相同，起始沒有分區。

設計分區設定 SHALL 接受角撐修補身分作為角撐構件歸屬的 key，使修補後的角撐可加入、移出或改指派分區；其他角色 MUST NOT 接受此格式，非角撐修補身分的格式驗證維持不變。

存檔後重新開啟並重播修補時，系統 SHALL 以相同條件再次產生同一筆對應，使分區、高程、材料與連接結果與存檔前相同。對應沿用既有的高程來源綁定保存（與匯入時合併身分的別名相同機制，存檔格式不變），供載入時驗證高程與分區設定一致；重播產生的對應 MUST 與存檔中的相同。

舊高程模式（非第二版）的高程搬移結果 MUST 與本 Requirement 實作前相同。

#### Scenario: 修補已辨識角撐後留在原分區

- **WHEN** 第二版模式下，角撐 CB1 屬分區 DZ1（高程 0），使用者採用 CB1 的修補候選
- **THEN** 修補後的 CB1 SHALL 屬 DZ1，Review 高程為 0，材料照 DZ1 型式
- **AND** 設計清單 MUST NOT 出現原身分的「來源失效或無法唯一對應，待處理」項目
- **AND** 分區設定中的歸屬 key SHALL 維持修補前身分

#### Scenario: 存檔重開後結果不變

- **WHEN** 上一情境修補完成後存檔、關閉並重新開啟審查（重新辨識並重播修補）
- **THEN** CB1 SHALL 仍屬 DZ1、高程 0、已連接
- **AND** MUST NOT 新增 `CORNER_BRACE_CONNECTION_INVALID`、`ELEVATION_RELATION_REQUIRES_REVIEW`，修補 MUST NOT 變成待處理的人工修改

#### Scenario: 修補後改指派到其他分區

- **WHEN** 修補後的角撐在設計分區設定中被改指派到分區 DZ2
- **THEN** 系統 SHALL 接受，該角撐高程與材料照 DZ2
- **AND** 存檔重開後 SHALL 仍屬 DZ2

#### Scenario: 由辨識失敗來源建立的新角撐

- **WHEN** 使用者對辨識失敗的角撐來源採用修補，建立新角撐
- **THEN** 系統 MUST NOT 產生身分對應，新角撐起始沒有分區
- **AND** 使用者 SHALL 可將它加入任一分區，key 為其修補身分，存檔重開後維持

#### Scenario: 同一支角撐再次修補

- **WHEN** 已修補過的角撐再次採用修補候選
- **THEN** 該角撐 SHALL 仍屬原分區、高程不變
- **AND** 所有身分對應 MUST NOT 形成鏈結，存檔後可重新開啟且結果相同

#### Scenario: 對應衝突時不猜

- **WHEN** 修補前身分已有指向其他身分的對應，或另一筆對應已指向修補後身分
- **THEN** 系統 MUST NOT 產生新對應，也 MUST NOT 改寫既有對應
- **AND** 修補後的角撐 SHALL 依現行行為顯示需處理

#### Scenario: 其他角色不接受修補身分格式

- **WHEN** 分區設定中，非角撐角色的歸屬 key 使用角撐修補身分格式
- **THEN** 系統 SHALL 照舊以「Review 設定的來源身分與構件種類不符」拒絕

#### Scenario: 舊高程模式結果不變

- **WHEN** 非第二版模式下修補已有高程的角撐，並存檔重開
- **THEN** 高程記錄的搬移、恢復與需重設判斷 MUST 與本 Requirement 實作前相同
