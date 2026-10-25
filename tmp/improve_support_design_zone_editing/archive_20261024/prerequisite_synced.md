# support-design-zone-settings Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「設定必須以完整草稿一次套用」、「材料變更必須同步既有成果」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義已實作設計分區與型式設定在成果歷史新流程中的交接邊界，保留清冊、輸入模式及材料來源解析，將換料立即重驗、分區拆容器與 legacy 清除改為保留方案和勾選、提示統一結果驗證，避免設定入口繼續執行舊成果政策。

## Requirements

### Requirement: 設定必須以完整草稿一次套用

同一設定視窗兩頁及歸屬 SHALL 使用獨立完整草稿；切頁、箭頭、失焦或 Enter 不提交正式 state。Review 確定 SHALL 重驗版本／來源／資格，只更新 Live Review；Main 確定 SHALL 重驗 Project baseline／正式 StrutIDs，經同一設定交易更新清冊、rows 及有效材料來源。Main 成果 effects SHALL 只交統一保留／pending 流程，不立即重驗材料、不拆容器、不寫 retained source。取消、失敗、過期及 no-op SHALL 保留各自原 state；Project 與 Review 不互相同步。Main 開啟前的整筆草稿三選守衛維持，普通設定提交不再增加成果清除／重驗確認，真正刪除工程構件的確認另依刪除契約。

**Reason**: 已實作設定交易會進入專用成果修改；只接一般工程修改不能阻止這條立即重驗／拆分旁路。

**Migration**: 保留原草稿、資料解析與 commit，將成果 effects 改接統一 pending API，不能保留舊鏈後再補 pending。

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

型式材料、分區型式或支撐歸屬使有效材料改變時，SHALL 同步目前輸入與各畫面／材料摘要使用的材料來源，保留全部自動、人工、隱藏及多次方案的 actual pieces、身分、來源、勾選與原求解時間，把各方案與組合當前驗證標 pending。材料顯示從目前 resolver 投影，不必重寫舊計算 snapshot 以冒充新案。設定修改時 MUST NOT 檢查排列的可用料長、更新材料 issues 或直接恢復合法 verdict；材料料長／雙 Jack 可購買 Steel 分離等問題只有統一結果驗證才按新來源回報。空白材料備援與非空但無料長的 resolver／新搜尋準備 gate 保持，不因此允許搜尋或自動換料。Review 尚未交接時不修改 Project 成果；legacy 逐支改料同樣保留＋pending，但不改其編輯模式。

**Reason**: 原實作會立即重建 `invalid_steel_length`／`invalid_jack_separation` 並刷新合法性，與只提示重新驗證衝突。

**Migration**: 移除設定 mutation 上的換料重驗；當前材料仍一致呈現。既有舊檔的 saved issues 只作舊資料適配，不能在修改時當作目前新判定。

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

有效 `support_design_settings` v1 才啟用分區選單、型式／材料唯讀及 Main 設定入口，空 v1 仍屬新模式。缺區塊的 legacy SHALL 保留自由 Zoning、逐支材料編輯、Main 管理入口隱藏及原 Review 停用提示；存在但非法／未知版本區塊仍須拒絕，不移除區塊退回 legacy。新專案初始化空 v1、legacy 不自動建立清冊或透過匯入升級的規則維持。**編輯模式可不同，成果政策不得不同**：兩模式材料／分區實質修改均保留全部方案與勾選，只標 pending，不清方案、重驗材料或拆容器。

legacy 首次匯入／paused Review 沿原來源辨識、rows 與清冊缺省規則，不能因本次結果格式升版交接 v1 設定；Project／Review 模式矛盾仍在採用前拒絕。已存在 v1 的清冊、寬度比較、resolver 及附加／取代正式交接保持原契約。

**Reason**: 上游把 legacy 設定 UI 模式與成果清除政策綁在一起，會重新引入本次已取消的清除分流。

**Migration**: 只保留 UI／設定格式分流，所有正式成果 effects 接相同 pending API；不進行 legacy→v1 設定遷移。

#### Scenario: legacy 保留自由分區及逐支材料
- **WHEN** 缺設定區塊的相容舊專案在 Main 修改 Zoning／material_spec
- **THEN** SHALL 保留原自由輸入及隱藏管理入口，但成果保留＋pending，不再執行舊清除

#### Scenario: 空 v1 不被當成 legacy
- **WHEN** 手動新專案 forms／zones 都空
- **THEN** SHALL 保留新模式與 Main 設定入口，保存重開仍為 v1，不影響統一成果政策

#### Scenario: 無區塊往返不升級
- **WHEN** legacy 編輯後 Save／Save As 再 Open
- **THEN** SHALL 繼續缺設定區塊、保留編輯模式與全部歷史／pending，不補空 v1

#### Scenario: legacy 完成首次匯入仍沿原模式
- **WHEN** legacy 首次 DXF 匯入或恢復舊 paused Review 後完成附加／取代
- **THEN** SHALL 保留原材料／rows／無新清冊的交接方式；屬本次統一正式成果處理者不得回走 legacy 換料清除旁路

#### Scenario: legacy 與新 Review 設定模式矛盾
- **WHEN** legacy Project 被提供非缺省的新 Review 設定區塊
- **THEN** SHALL 拒絕並保留原狀，不藉結果格式升版升級設定或丟掉提供的清冊

### Requirement: 分區與型式必須有明確關係

對有效 v1 Project 及本功能 Live Review 設定，系統 SHALL 以原 Zoning 作為設計分區歸屬及整組計算邊界，不新增千斤頂協調分區。每支支撐 SHALL 至多歸屬一區，每區 SHALL 至多引用一型式，每型式 SHALL 保存可留白的支撐材料規格。多區可引用同型式、不同型式可用相同材料。分區名稱 SHALL 在專案內唯一；型式名稱可重複並以穩定識別區別。v1 未完成分區或型式指派 SHALL 可編輯／儲存，但相關自動計算在準備階段停止；型式材料留白沿原備援。legacy SHALL 不要求建立清冊或選型式，沿本規格模式分流條款處理。

#### Scenario: 多區使用同一型式仍分別計算
- **WHEN** A、B 區引用 T01，T01 指定規格甲
- **THEN** 兩區支撐 SHALL 取得規格甲，各自維持原分區搜尋與相鄰比較範圍，不因同型式跨區協調

#### Scenario: 同名同規格型式仍可區別
- **WHEN** T01、T02 皆命名型式一且材料相同
- **THEN** 系統 SHALL 保留兩筆獨立型式，選單可辨識兩者，引用不得依名稱誤合併

#### Scenario: 材料留白不同於尚未選型式
- **WHEN** A 區引用材料留白的 T01，B 區尚未選型式
- **THEN** A 區 SHALL 可沿既有備援及其他條件計算，B 區 SHALL 回報型式準備未完成；均不得猜測材料或型式

### Requirement: 支撐歸屬必須在同頁左右清單編輯

系統 SHALL 保留 DXF Review「高程」旁的「設計分區與型式」，並在 v1 Main「工程配置 → 支撐」工具列的「單支支撐配置」左側提供同名入口。v1 的兩入口 SHALL 開啟同一個含「設計分區」「支撐型式」兩頁的畫面元件，預設設計分區，使用相同純驗證；Review 只讀寫 Live Review，Main 只讀寫已採用 Project，不共用 mutable 草稿或互相同步。legacy Main 入口隱藏、Review 新入口停用，依模式分流條款保留原匯入。

分區頁 SHALL 提供分區選擇、新增／刪除、名稱、型式及唯讀材料；左「未加入本區」、右「已加入本區」，中間箭頭多選移動，不另開指派視窗、不新增未指派專區或數量。左側含別區及未分區者；Review 依辨識資格過濾，Main SHALL 接受目前 Project 的所有正式 Strut，不套 DXF recognized／人工確認／來源資格。一般工程問題仍由驗證／計算回報，不因缺 DXF 或尚未通過工程 gate 就阻止 Main 修改歸屬。

向右 SHALL 將所選支撐改派至目前分區並從原區移出；向左 SHALL 清空所選支撐的分區。搜尋、切換選取或沒有選取時按箭頭 MUST NOT 自行移動其他列。雙路成員 SHALL 只按使用者明確選取移動，不自動帶走 partner；跨區問題由驗證回報。

#### Scenario: 從其他分區批次移入
- **WHEN** A 區左側選取原屬 B 區的 S3 及未分區的 S4，按向右
- **THEN** 草稿 SHALL 將該入口具資格的兩支都改派 A 區、右側列出兩支，B 區草稿不再含 S3；Review 入口確定前正式 Review 不變，完成匯入前 Current Project 不變；Main 入口確定前 Project 不變，提交後不修改 Review

#### Scenario: 移出及搜尋
- **WHEN** 將 S1 向左移出後搜尋 S2，再清除搜尋
- **THEN** S1 草稿分區 SHALL 留白，搜尋不遺失其他草稿歸屬，不把被篩選列全部加入或移出

#### Scenario: 只移動雙路其中一支
- **WHEN** 使用者只選 G1 的 S1 移至 B 區，S2 留 A 區
- **THEN** 系統 SHALL 保留這次明確草稿及可套用設定，不自動改 S2，驗證依主專案驗證規格提示修正

#### Scenario: 匯入後在 Main 更換型式材料
- **WHEN** v1 Project 已完成匯入且有 T01 規格甲的多個保存成果，使用者從 Main 入口把 T01 改乙並確定
- **THEN** SHALL 透過 Project 設定交易更新目前材料投影及統計、保留全部方案與勾選並標待驗證，不立即更新材料合法性問題，沿既有 snapshot／cache 政策，不修改 active／paused／completed Review 設定

#### Scenario: 匯入後在 Main 新增分區並改派
- **WHEN** v1 Project 匯入後，使用者從 Main 共用視窗新增 B 區、選型式並將 S1 從 A 區移入後確定
- **THEN** SHALL 在同一 Project 交易新增分區及更新歸屬，保留全部方案、批次、排列與勾選並標待驗證，不把改派寫回 Review 或要求重開 DXF 匯入

#### Scenario: 無 DXF 手動新專案可建立設定並計算
- **WHEN** 使用者建立無 DXF 的新專案，手動新增正式 Strut，從 Main 建立分區／型式並加入支撐
- **THEN** SHALL 使用新專案的空 v1 完成設定，所有正式 Strut 可加入，來源寬度顯示無法比較，原工程條件成立時可進行分區計算，不要求 DXF 辨識或人工確認

### Requirement: 主畫面與其他輸入入口必須使用相同材料來源

有效 v1 Main SHALL 以已建立設計分區選項及空值選歸屬，型式／材料唯讀並由 Project 設定取得，不能逐支覆寫；Main 管理與單筆分區修改均 SHALL 使用 同一 Project 設定交易，沿既有整筆草稿三選守衛、統一保留／pending 及 snapshot／cache 政策。Review 入口則從自己的設定取得工程採用材料，透過 Workflow 提交，不能寫 Project。兩者共用純驗證，不把已完成 Review 當目前 Project 資料來源。

legacy Main SHALL 保留原 Zoning 自由輸入及 material_spec 逐支編輯，不套 v1 resolver 投影／唯讀模式；正式材料或分區實質變更與 v1 相同，保留全部方案與勾選並標 pending，不立即重驗材料或拆容器，沿既有 cache 政策。新手動專案已有空 v1，不走 legacy。

v1／Review 無分區或區未選型式時，型式／材料顯示空白；Jack／必要接點維持逐支及原雙路規則。v1 手動／CAD 新支撐不猜分區，DXF 已明確指派者透過一次性正式 mapping 帶入，未指派者留白。來源材料推測只作辨識證據；既有幾何更新保留原分區，但實質幾何變更仍沿統一保留／pending 流程，不適用純識別碼改號例外。

#### Scenario: 主畫面改派分區
- **WHEN** S1 在主畫面整筆草稿選擇引用 T02 的 B 區並套用
- **THEN** 其型式及材料 SHALL 與集中設定視窗一致更新，Jack 與必要接點原值保留

#### Scenario: CAD 更新幾何帶有不同材料
- **WHEN** 已屬 A 區的 S1 接受既有合法 CAD 幾何更新
- **THEN** S1 SHALL 保持 A 區及其型式材料，實質幾何修改仍保留全部方案與勾選並標 pending，不藉材料來源投影沿用過期判定

### Requirement: 設定引用與刪除必須保持一致

系統 SHALL 拒絕空白分區／型式名稱、專案內重複分區名稱及未知型式引用；允許重複型式名稱。引用中的型式及仍有支撐的分區 SHALL 不能刪除，提示先解除引用／歸屬。未被分區使用的型式也 SHALL 算材料規格引用；材料定義改名 SHALL 同步型式引用，引用中的支撐材料定義 SHALL 不能刪除或改用途。純分區／型式改名 SHALL 以同一身分更新正式引用，不自動重分組或改材料排列。

#### Scenario: 未使用型式仍引用材料
- **WHEN** T01 引用規格甲但沒有分區使用，使用者刪除支撐規格甲
- **THEN** SHALL 拒絕並列 T01 引用；規格甲改名時 SHALL 同步 T01，不遺失引用

#### Scenario: 被使用設定不能直接刪除
- **WHEN** A 區含 S1，A 區引用 T01，使用者刪除 A 區或 T01
- **THEN** SHALL 分別指出支撐歸屬或分區引用並保留草稿，不隱含移走支撐或刪除成果

### Requirement: 只有正式且無阻擋錯誤的支撐能加入分區

本條辨識資格 SHALL 僅限 DXF Review 入口；Main 不套此過濾，所有正式 Strut 均可加入。Review 必須有唯一對應正式 Strut、系統狀態 recognized，且本構件無辨識／連接 error／critical。待辨識、歧義、已排除、非支撐及無唯一對應者不可加入。不要求先人工確認或全圖無問題，不因一般 warning／寬差／缺寬度而取消資格；分區／型式未完成與雙路跨區問題另行回報，不形成改派資格循環。

加入命令 SHALL 在提交前重驗資格，不只依賴清單是否顯示。重辨識後失去資格的已指派來源 SHALL 保留可追溯指派並標為待處理，不可作有效加入者、不可靜默套用到另一構件；右側仍 SHALL 能查看原因及移出。只有唯一來源身分可安全重綁且資格恢復時才能恢復有效指派，不能依同名 ID、順序或鄰近位置猜測。

#### Scenario: 未人工確認仍能加入
- **WHEN** S1 已正式辨識且本身無阻擋問題，尚未人工確認，圖上別處仍有錯誤
- **THEN** SHALL 允許 S1 加入，不等待人工確認或全圖完成；完成 Review 原有確認 gate 仍保留

#### Scenario: 候選與阻擋構件不能加入
- **WHEN** 某來源僅為歧義候選、已排除，或正式 S2 具有阻擋連接錯誤
- **THEN** SHALL 不提供加入資格，偽造或過期選取提出加入也必須拒絕，不建立分區成員

#### Scenario: 重新辨識後不誤套同編號
- **WHEN** 原 S1 已指派，但重新辨識使其來源失去資格，新的另一來源恰好顯示 S1
- **THEN** SHALL 保留原來源待處理資訊，不將指派交給新的 S1，允許查看／移出原指派

### Requirement: 辨識寬度與設計寬度必須分開呈現

選取支撐時，DXF 資訊區 SHALL 以「程式辨識寬度（mm）」顯示可靠的既有圖面量測，工程資料區 SHALL 顯示設計分區、支撐型式、材料規格及唯讀「設計寬度（mm）」。設計寬度 SHALL 從分區型式的材料規格取平面斷面寬度，例如 H400×200 為 200 mm；不得另建可獨立覆寫的逐支工程寬度。圖面量測 SHALL 保留原值，不因設計分區、材料選擇或顯示警告而改寫來源幾何、中心線、端點、連接或辨識結果。

兩者皆為有限正數且可可靠取得時，系統 SHALL 用未為顯示而四捨五入的 mm 值比較絕對差；差值 `> 1 mm` SHALL 顯示黃色警告及兩值／差值，差值 `<= 1 mm` SHALL 不顯示差異警告。此 warning SHALL 不阻擋加入分區、人工確認或完成匯入，不改既有成果工程 verdict 或 Solver 設定。任一值缺失、非有限、非正、材料留白或規格無法解析時 SHALL 顯示「—／無法比較」，不得補 0 或猜測缺值。

Main 共用視窗 SHALL 僅在目前正式支撐具有可確定對應的 DXF 來源寬度時提供比較；無 DXF／手動／CAD 來源或無可靠對應時顯示無法比較，不影響 Main 加入、設定或計算資格，不借用 Review 同名 ID 的量測。Main 的新設計材料只與唯讀來源量測比較，不回寫 Review。legacy 不因本條顯示需求改變原材料欄位或啟用管理入口。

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
- **WHEN** v1 Main 有具可靠 DXF 寬度的 S1 與無 DXF 來源的手動 S2
- **THEN** SHALL 對 S1 依 1 mm 規則比較，S2 顯示無法比較；兩支皆可加入分區，不把 S1 或同名 Review 值套給 S2

### Requirement: Review 設定必須隨正式匯入交接

v1 的 Live Review 設定 SHALL 與已完成匯入的 Project 設定分開擁有；子視窗確定只更新 Review。暫停／保存／恢復 SHALL 保留分區、型式、材料、來源綁定與待處理指派；衍生寬度比較 SHALL 由當前來源及設定重建。完成匯入 SHALL 使用同一次正式構件轉換 mapping，依下條附加／取代政策與明確清冊 ID mapping 一次採用清冊、分區歸屬及材料投影，不依暫時顯示編號猜對應。取消、過時 mapping 或交接失敗 SHALL 保留原 Project，不部分採用。未指派的合法支撐 SHALL 仍沿原完成規則匯入並在 Main 提示計算準備未完成，不新增全圖分區必填的匯入 gate。

既有指派仍待處理時 SHALL 明示並要求移出或完成安全修正，不能把無效來源當有效分區成員交接，也不能默默捨棄其指派。此要求只處理既有不一致指派，不改變未曾指派構件的既有完成資格；人工確認仍依原 Review 規則。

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

v1 Project 首次 DXF 匯入選擇附加時，系統 SHALL 保留 Project 既有分區／型式的身分、名稱、引用及既有支撐歸屬／材料，加入完整 Review 清冊及本次正式構件。兩份清冊的 ID SHALL 視為各自 owner 的身分；撞號者分配未占用的新 Project ID，未撞號者可保留。SHALL 先保留既有及本批其他身分的 ID，再配置撞號 ID，透過完整對照同步轉換 form_id、source assignment 的 zone_id 及正式歸屬／材料；不得把同 ID、同名或同材料當成合併依據，不回寫 Review 清冊或指派。

附加時分區名稱 SHALL 沿既有去頭尾空白／casefold 唯一性規則檢查。與 Project 既有分區重名 SHALL 整筆停止交接，列出衝突並請使用者回 Review 改名後重試，不自動合併、改名、改派或清除既有資料。型式名稱相同 SHALL 可獨立並存，不因同名同材料合併。

選擇取代時 SHALL 以完整 Review 清冊、構件與明確指派取代 Project 原工程構件及整份設計清冊，包含未使用舊分區／型式，不與舊清冊合併。合法 Review ID 可沿用，但不得把舊 Project 同字串 ID 視為同一身分的延續。兩模式 SHALL 保留材料規格定義／庫存，成果沿既有整批匯入政策，不使用設定換料的成果保留例外。

交接 SHALL 在目前 Project baseline、Review revision／來源、構件與清冊 mapping、最終引用／名稱／row 投影全部通過後一次採用。取消、衝突、過期或失敗 SHALL 不部分更新 Project、不耗用正式 ID，保留 Review 供修正或暫停；重試前重驗並重新準備對照。成功後 Project 與 Review 各自保存自己的 ID／引用，不於 Save／Open 重新合併或同步。此條不新增第二次匯入，也不適用 legacy 導入。

#### Scenario: 附加保留人工設定並映射同 ID 不同材料
- **WHEN** Project 已有 T01 規格甲與 A 區的人工 S1，Review 有 T01 規格乙與不同名 B 區，完成首次附加
- **THEN** SHALL 保留原 T01／A 區／S1 設定，將 Review T01 配置新 Project ID，B 區指向新型式、本次新支撐使用乙，Review T01 及其指派維持原樣

#### Scenario: 分區 ID 撞號仍正確交接且型式可同名
- **WHEN** Project 與 Review 的分區皆為 Z01 但名稱不同，兩邊型式也同名同規格，選擇附加
- **THEN** SHALL 保留 Project Z01，給 Review 分區未占用的新 Project ID 並完整轉換引用；兩筆型式仍獨立，不因同名同規格合併或占用本批其他 ID

#### Scenario: 分區名稱重複時退回 Review 修改
- **WHEN** Project 已有「A區」，Review 新分區名稱為「 a區 」，使用者選擇附加
- **THEN** SHALL 沿 trim／casefold 規則回報衝突並停止交接，Project 清冊／rows／成果不變；使用者在 Review 改為唯一名稱後可重新完成附加

#### Scenario: 取代清冊不保留舊工程引用
- **WHEN** Project 已有人工支撐、使用中及未使用的舊分區／型式，使用者完成首次取代
- **THEN** SHALL 採用完整 Review 清冊與構件，不殘留舊清冊或舊構件引用；材料定義／庫存保留，成果沿原取代政策，Review 原 state 不被改寫

#### Scenario: 交接失敗或基準過時不部分採用
- **WHEN** 準備附加／取代期間 mapping 失效、Project baseline 改變，或任一 staging 驗證失敗
- **THEN** SHALL 拒絕採用並保留原 Project／正式 ID，Review 可繼續修正；再次完成須以目前狀態重建映射，不沿用過期對照
