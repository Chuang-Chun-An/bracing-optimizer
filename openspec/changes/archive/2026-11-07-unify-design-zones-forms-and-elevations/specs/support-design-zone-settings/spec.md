# 多類構件的設計分區與型式

## 閱讀導航

- **P0 現在必讀（3 項）**：「分區與型式必須有明確關係」「支撐歸屬必須在同頁左右清單編輯」「只有正式且無阻擋錯誤的支撐能加入分區」。
- **P1 實作前閱讀**：交易讀「設定必須以完整草稿一次套用」「主畫面與其他輸入入口必須使用相同材料來源」；交接讀最後兩條；托梁另讀 [輔助構件](../auxiliary-design-members/spec.md)。
- **P2 需要時再讀**：純改號、寬度與 [保存規格](../project-schema-compatibility/spec.md)。不涉及輸出時可先跳過結果輸出實作；Solver 搜尋與評分不變。
- **分類**：分區／型式及編輯權限為 Product contract；交易／引用為資料契約；工程合法性沿既有 Domain，沒有新增 Solver Preference。

## MODIFIED Requirements

### Requirement: 分區與型式必須有明確關係

新設定 v2 SHALL 支援圍令、支撐、斜撐、角撐、托梁五種類型式。型式 SHALL 有使用者可設定且全清冊唯一的識別碼、固定構件種類及可留白材料規格，不收納構件、不要求另填名稱。每個分區 SHALL 保存唯一名稱、一個可未設定的共同中心高程，以及圍令／支撐／斜撐／角撐各至多一個相符種類型式引用；沒有某類構件時 SHALL 允許該槽留空。非空材料 SHALL 引用相符用途的材料定義；不得把同名不同用途當同一材料。多區可共用型式，不因共用材料或高程合併分區。

每個一般構件 SHALL 至多直接歸屬一區，從該區對應種類型式取得材料及共同高程，不直接指定型式或個別覆寫。托梁 SHALL 不佔分區槽，依輔助構件規格獨立設定。Strut 的分區子集合 SHALL 維持原 Zoning 計算邊界及方向／排序／Jack／雙路規則，其他種類不成為 Support units。分區設定 SHALL 可不完整地編輯／保存；完成匯入與計算限制依高程及主驗證規格，不在草稿套用時自動拆區或要求四類齊全。舊模式轉換前 SHALL 依相容規格保留原資料。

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

### Requirement: 支撐歸屬必須在同頁左右清單編輯

DXF Review 與 Main SHALL 提供同名「設計分區與型式」共用元件，含「設計分區」「構件型式」「托梁」三頁，預設分區。Main SHALL 在工程配置三類構件上下文均可到達此同一入口，不建立獨立托梁／角撐幾何編輯頁；Review SHALL 移除獨立高程按鈕，不保留停用占位。兩 owner 不共用 mutable state 或互相同步。

分區頁 SHALL 提供名稱、中心高程、四類型式槽、對應唯讀材料及構件種類切換；左右清單分別為「未加入本區」「已加入本區」，顯示該類構件與目前歸屬。左含別區及未分區者，以搜尋及多選箭頭改派；不另開指派視窗。向右只移明確選取者並解除原歸屬，向左解除分區並使新模式有效材料／高程待設定；不留下獨立值冒充繼承。雙路 partner 不自動搬移，跨區問題仍由驗證回報。托梁不出現在一般分區搬移清單。

Main／DXF Review 的左右清單、多選批次及搜尋篩選搬移 SHALL 都只修改明確選取者；單支跨區 SHALL 可套用及保存。系統 MUST NOT 因 SharedLayoutGroup 阻止單支搬移、要求同選兩支、自動搬未選 partner、解除 group、另建 group、改 partner／pair origin、改成普通未配對支撐或另開 pair migration dialog。跨區或任一未分區 SHALL 保留配對身分與歷史成果／選用並沿原 pending 政策，只由共同驗證回報雙路同區資格不成立；修正後依目前 assignment 重驗，不保存額外 pair-zone／失效旗標。

#### Scenario: 圍令改派與支撐保留
- **WHEN** 在 A 區切換圍令種類並把 B 區 W1 移入
- **THEN** 只有 W1 SHALL 改派，A／B 的支撐歸屬不變，W1 由 A 區取得圍令型式及高程

#### Scenario: 單支雙路搬移與未分區
- **WHEN** 只搬 G1 的 S1，S2 未選，之後將 S1 移出
- **THEN** SHALL 不帶走 S2；S1 待設定且保留幾何／歷史，跨區 pair 不取得計算資格

#### Scenario: 從其他分區批次移入
- **WHEN** A 區左側選取原屬 B 區的 S3 及未分區的 S4，按向右
- **THEN** 草稿 SHALL 將該入口具資格的兩支都改派 A 區、右側列出兩支，B 區草稿不再含 S3；Review 入口確定前正式 Review 不變，完成匯入前 Current Project 不變；Main 入口確定前 Project 不變，提交後不修改 Review

#### Scenario: 移出及搜尋
- **WHEN** 將 S1 向左移出後搜尋 S2，再清除搜尋
- **THEN** S1 草稿分區 SHALL 留白，搜尋不遺失其他草稿歸屬，不把被篩選列全部加入或移出

#### Scenario: 只移動雙路其中一支
- **WHEN** 使用者只選 G1 的 S1 移至 B 區，S2 留 A 區
- **THEN** 系統 SHALL 保留 S1→B、S2→A，可套用、關閉視窗及保存；不得自動改 S2、阻止搬移、解除 G1 或改 pair origin，歷史成果／選用沿原 pending 政策保留；共同驗證須定位 G1、S1／S2 及兩區並回報無雙路計算資格

#### Scenario: 匯入後在 Main 更換型式材料
- **WHEN** v2 Project 已完成匯入且有 T01 規格甲的多個保存成果，使用者從 Main 入口把 T01 改乙並確定
- **THEN** SHALL 透過 Project 設定交易更新目前材料投影及統計、保留全部方案與勾選並標待驗證，不立即更新材料合法性問題，沿既有 snapshot／cache 政策，不修改 active／paused／completed Review 設定

#### Scenario: 匯入後在 Main 新增分區並改派
- **WHEN** v2 Project 匯入後，使用者從 Main 共用視窗新增 B 區、選型式並將 S1 從 A 區移入後確定
- **THEN** SHALL 在同一 Project 交易新增分區及更新歸屬，保留全部方案、批次、排列與勾選並標待驗證，不把改派寫回 Review 或要求重開 DXF 匯入

#### Scenario: 無 DXF 手動新專案可建立設定並計算
- **WHEN** 使用者建立無 DXF 的新專案，手動新增正式構件並在 Main 建立分區／型式、明確設定高程
- **THEN** SHALL 使用空 v2 完成設定，正式構件可加入且無來源寬度顯示無法比較；其他工程條件成立即可計算，不要求 DXF 辨識或人工確認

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

支撐 SHALL 繼續分別顯示程式辨識寬度及從分區支撐型式材料解析的唯讀設計寬度，例如 H400×200 取 200 mm。有限正數且可靠時用未四捨五入的 mm 絕對差比較，`> 1 mm` 黃色警告、`<= 1 mm` 不警告；缺失／非有限／非正／空材料／無法解析顯示無法比較，不補零或猜值。warning 不阻擋加入、人工確認、匯入或計算，不改工程 verdict／Solver／來源幾何。Main 只使用明確有效 Project→DXF binding，手動／CAD／無可靠來源不借同名 Review 值。其他種類維持既有辨識寬度顯示，本案不擴大新的寬差工程政策；舊模式顯示不自動轉換設定。

#### Scenario: 邊界與無來源
- **WHEN** 支撐兩值差 1 mm、另一支差 1.1 mm、手動支撐無來源
- **THEN** SHALL 分別不警告、黃警告、無法比較，三者不因寬差喪失資格或回寫幾何

#### Scenario: 差值邊界
- **WHEN** 辨識寬度為 349 mm、設計寬度為 350 mm，之後辨識值為 348.9 mm
- **THEN** 前者差 1 mm SHALL 不警告，後者差 1.1 mm SHALL 黃色警告；不能因顯示取整而漏掉後者

#### Scenario: 寬差不影響合法辨識資格
- **WHEN** 已正式辨識的 S1 寬度 350 mm，分區指定 H400×400，其餘完成 Review 條件成立
- **THEN** SHALL 顯示設計寬度 400 mm 及黃色差異 50 mm，保留圖面 350 mm；仍可加入、確認及完成匯入

#### Scenario: 材料空白或非可解析規格
- **WHEN** 辨識寬度存在，但型式材料空白或沒有可解析的平面斷面寬度
- **THEN** 工程寬度 SHALL 顯示無法比較，不猜值或新增材料必填限制，原空材料計算備援維持

#### Scenario: Main 有來源與無來源寬度分開處理
- **WHEN** v2 Main 有具可靠 DXF 寬度的 S1 與無 DXF 來源的手動 S2
- **THEN** SHALL 對 S1 依 1 mm 規則比較，S2 顯示無法比較；兩支皆可加入分區，不把 S1 或同名 Review 值套給 S2

### Requirement: Review 設定必須隨正式匯入交接

Live Review SHALL 獨立保存清冊、來源綁定分區、分區高程及托梁設定；暫停／保存／恢復不依顯示編號重猜。完成匯入 SHALL 使用同次正式轉換 mapping 一次交接四類歸屬、輔助身分、托梁記錄、清冊及解析投影。Main 後續修改不回寫 Review；子視窗確定後取消整次匯入不改 Project。來源失配／stale mapping／身分碰撞／失敗 SHALL 整筆拒絕並保留原 Project，不能部分採用或偽造來源。

v2 Review 完成時一般構件 SHALL 有分區有效高程、托梁有獨立有效高程；型式未完成 SHALL 可交接待設定，不豁免原人工確認、blocking diagnostics、座標及連接 gate。此為高程來源集中後對原「未分區仍可完成」條款的明確取代；Pause／Save 不要求完成設定。舊模式尚未轉換的既有匯入資格維持原契約，不能混入 v2 清冊。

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
