# dxf-review-initial-design-settings Specification

## 閱讀導航

- **P0 現在必讀**：「新 v2 DXF 來源必須在辨識前取得初始高程」「初始分區與空材料型式必須成為一般設定」。
- **P1 實作前閱讀**：本檔來源保護、原子發布與精確角撐確認條款；分區見 [support-adjacency](../support-adjacency/spec.md)，判側見 [接觸面規格](../dxf-waler-contact-face-recognition/spec.md)。
- **P2 需要時再讀**：圖面資訊與 Append／Replace 情境；技術取捨見 [封存設計](../../changes/archive/2026-11-10-simplify-dxf-initial-design-setup/design.md)。

- **分類**：初始值、分區、型式與無特殊提示是 Product contract；可靠幾何、正式同高程連接及來源隔離仍依原 Engineering Hard Constraints。

## Purpose

定義新設定模式在首次 DXF Review 如何於辨識前準備有效高程，於辨識後建立一般可編輯的分區與空材料型式，並以同一來源交易發布、保存及交接。避免缺設定反向阻止辨識，也避免續作、人工修改或來源失配時被重新初始化。

## Requirements

### Requirement: 新 v2 DXF 來源必須在辨識前取得初始高程

對尚無已保存／已接受決策的全新 v2 DXF Review 來源，系統 SHALL 在需要高程的辨識步驟之前，提供第二層圍令 `100 mm`、第一層圍令／Strut／Brace／CornerBrace／Beam `0 mm` 的初始值。Column SHALL 維持無高程。`100 mm` SHALL 顯示為 `0.100 m`，不是 `100.000 m`。這是明確的初始政策，不是從 DXF Z 或檔名推測實際工程樓層。

發布的四類一般構件 SHALL 由唯一正常分區提供該初始高程，托梁 SHALL 由正常獨立設定提供；不得僅在驗證時把缺值讀成零，或發布未分區卻有隱藏預設高程的資料。型式材料留白 MUST NOT 使這些幾何辨識 unavailable。原幾何資格不足、來源碰撞或排除的來源 MUST NOT 因預設政策變成假正式構件。

#### Scenario: Y1A 新模式直接辨識
- **WHEN** 以內建圖層用途讀取 repository 的 Y1A 原始 DXF，啟用全新 v2 Review，尚未人工設分區／高程
- **THEN** SHALL 保留四支 Waler 與十五支 Strut，為其建立有效 0 mm 的正常設定，不要求先手動補值才能看到 Strut
- **AND** 原始 DXF SHALL 不變，其他必要幾何驗證與人工確認仍適用

#### Scenario: 第二層單獨成區
- **WHEN** 同一新 Review 有第一層與第二層圍令，且有可靠平面判側證據
- **THEN** 第二層 SHALL 可單獨歸屬高程 100 mm 的圍令分區，其餘預設 0 mm；該區不要求有 Strut 或其他種類
- **AND** 異高程 member 只可提供判側證據，不自動產生正式連接

### Requirement: 初始分區與空材料型式必須成為一般設定

系統 SHALL 為實際存在的合格構件種類建立材料規格為空字串的正常型式。全新 v2 Review 的第一層圍令／Strut／Brace／CornerBrace SHALL 共用同一個普通、可編輯的 0 mm 初始分區；第二層圍令 SHALL 使用另一個普通、可編輯的 100 mm 初始分區。初始 membership SHALL 只依明確來源用途及既有可靠構件資格決定，不依 From／To、Waler subjects、正式連接成功、支撐方向或排序分群。

兩組都有合格成員時 SHALL 恰建立這兩個初始區；只有一組有合格成員時 SHALL 只建立該組，不建立空區。Beam SHALL 維持正常獨立 0 mm 設定及對應種類型式，不進這兩區；Column SHALL 維持無高程。相同角色可由不同分區引用同一型式，不同角色 MUST NOT 混用型式。來源或本體不可靠的資料 MUST NOT 因分區而取得可靠構件或正式連接資格。

同一次尚未發布的初始化若確有晚揭露的可靠新 subject，SHALL 補入該次相應起始區或 Beam 獨立設定，MUST NOT 為同組另外建立分區或重複型式。此規則只適用本次新來源集合；既有設定與之後確定新增的來源仍依「初始化不得覆蓋已接受來源與人工設定」隔離處理，不依同高程或區名合併既有使用者區。

不同初始高程 MUST NOT 放在同一分區。型式識別碼及分區名稱 SHALL 符合原唯一性規則，可正常改名、選料及搬移；不得建立不可修改的系統分區、額外預設確認狀態或另一套材料／高程 authority。沒有合格構件的種類不要求建立型式。

#### Scenario: 四類一般構件共用零高程初始區
- **WHEN** 全新 v2 Review 有可靠的第一層圍令、Strut、Brace 及 CornerBrace，並有第二層圍令
- **THEN** 前四類 SHALL 在同一個 0 mm 區，第二層圍令 SHALL 在唯一另一個 100 mm 區，各角色引用自己的空材料型式
- **AND** Strut 的方向、排序或兩端 Waler pair 不同 SHALL 不增加初始區，也不因此新增預設警告

#### Scenario: 型式存在而材料空白
- **WHEN** 新 Review 含支撐、圍令與托梁
- **THEN** 各自 SHALL 有相符種類的型式引用，所有初始型式材料均為空字串；托梁仍不加入一般分區
- **AND** 後續選料 SHALL 走原型式解析與交易規則，空白材料沿原備援與計算準備規則

#### Scenario: 只有其中一組或只有托梁
- **WHEN** 新 Review 只有合格的 0 mm 一般構件、只有第二層圍令，或只有 Beam
- **THEN** SHALL 分別只建立 0 mm 一區、100 mm 一區，或不建立一般分區；Beam 使用自己的獨立設定

#### Scenario: 自動名稱避開既有資料
- **WHEN** 初始化時已有可取得的 Project 或 Review 型式／分區保留名稱
- **THEN** 自動配置 SHALL 選擇未占用的合法識別碼及名稱，保留既有與本批所有引用
- **AND** 使用者之後手動造成的碰撞 SHALL 仍依原交接規則整筆拒絕，不自動改其自訂碼

#### Scenario: 同次晚揭露構件補入原起始區
- **WHEN** 同一次私有初始化先建立 0 mm 區，之後才揭露另一個屬本次確定新來源的可靠 CornerBrace 或 Beam
- **THEN** CornerBrace SHALL 補入該次既有 0 mm 起始區並使用相符型式；Beam SHALL 只補獨立設定
- **AND** 已有 membership SHALL 不改派，不因補齊另開同高程區或重複型式

### Requirement: 圖面判讀與實際設計材料必須分離

系統 SHALL 保留原始來源幾何、程式辨識寬度及可取得的來源材料判讀供工程資訊檢視；這些資料 MUST NOT 自動寫入初始型式材料，亦不得因設計材料空白而刪除可靠來源資訊。HATCH 的 RC 辨識與來源 claims SHALL 維持，但不等於 v2 設計型式已選 RC。未有可靠來源材料判讀時 SHALL 保留原 unavailable 語意，不猜測新值。

#### Scenario: 圖面為 350 mm 但設計未選料
- **WHEN** 支撐來源可靠寬度為 350 mm，初始支撐型式材料空白
- **THEN** 工程資訊 SHALL 仍顯示圖面 350 mm，設計材料保持空白，設計寬度沿原規則顯示無法比較
- **AND** MUST NOT 僅因是自動初始化新增提醒或自動選 H350x350

### Requirement: 預設資料不得增加匯入例外或特殊提醒

預設分區、0／100 mm 與空材料型式 SHALL 作為普通資料通過相同的確認、設定、座標、幾何與連接檢核；MUST NOT 為其新增強制確認、預設值警告或「尚未設定但特別允許匯入」判斷。使用者保留初始資料且其他原有條件成立時 SHALL 可完成匯入。真實幾何 ambiguity、來源失配、非法引用、使用者刻意清空／移出造成的缺值及原計算 gate SHALL 維持，不因本條降低 severity 或隱藏。

#### Scenario: 保留預設即可完成
- **WHEN** 原有必要構件確認、座標及工程條件已通過，使用者未修改有效初始設定
- **THEN** SHALL 可完成匯入，不要求開啟設定視窗或另按預設值確認

#### Scenario: 真正沒有接觸側證據
- **WHEN** 一般 Waler 即使不分高程仍沒有可靠側向證據，或 authoritative 證據兩側衝突
- **THEN** SHALL 維持原 blocking／人工正式化處理，不以來源軸或預設分區假造正式接觸面

### Requirement: 初始化不得覆蓋已接受來源與人工設定

初始化 SHALL 只作用於明確的新來源；既有可驗證來源的分區、型式、高程、材料、人工正式化及刻意保留的缺值 SHALL 優先。重新辨識、暫停續作、開啟／保存既有 Project、排除還原及 changed-content recovery MUST NOT 將原資料重新補零、補 100 或重新分組。來源無法唯一映射時 SHALL 依原 recovery 待處理語意保留，不因「沒有 assignment」就認定為新來源。

同一 live Review 的確定新增來源 SHALL 只初始化新增集合；使用者已編輯者不得因鄰近新構件而被併組或改值。明確開始另一個全新匯入屬新初始化；Main／CAD 人工新建與 legacy／v1 模式不由本 capability 自動歸區或轉換。

唯一例外是「後來才辨識出的構件須加入同類唯一所在的分區」：在同一 live Review 從未成為正式構件、目前沒有分區的構件，SHALL 依同類構件目前所在的唯一分區加入。這個例外 MUST NOT 改變任何已出現過的構件的分區、型式、高程或缺值，也 MUST NOT 依高程或區名合併分區。

#### Scenario: 人工改值與清空後重辨識
- **WHEN** 使用者將來源移到高程 -3500 mm 的分區，或刻意移出分區／清空區高程，然後重新辨識及 Pause／Resume
- **THEN** SHALL 保留其最後設定與缺值，不恢復預設，也不重新自動分區

#### Scenario: 舊 paused Review 的缺值
- **WHEN** 載入本 change 前已保存且缺高程的 v2 paused Review，或 changed-content recovery 找不到唯一對應
- **THEN** SHALL 保留原缺值／待確認，不能用新初始化政策掩蓋來源問題

#### Scenario: 例外只加入新出現的構件
- **WHEN** 排除來源後，同時有後來才辨識出的角撐，以及先前就存在但被使用者移出分區的角撐
- **THEN** 只有後來才辨識出的角撐 SHALL 加入同類所在的分區；被移出分區的角撐 SHALL 維持未分區

#### Scenario: 暫停重開不套用例外
- **WHEN** 暫停後重開時需要重新辨識，結果中有沒有分區的構件
- **THEN** 系統 SHALL 不因本例外自動加入分區，維持現行處理

### Requirement: 初始化與正式交接必須原子且可重現

來源辨識、初始設定、身分綁定、解析投影、人工重播及衍生驗證 SHALL 在同一私有候選中完成後一次發布。任一階段失敗、revision／fingerprint 過期或身分碰撞 SHALL 保留舊 Review、Current Project 與成果，不發布半套構件或半套設定。等價輸入重試 SHALL 不重複建立分區／型式，不以列舉順序或顯示 W／S 編號決定工程 membership。

完成匯入 SHALL 使用原同次正式 ID mapping 交接完整清冊。Append SHALL 保留既有 Project membership／高程／材料，Replace SHALL 使用本批設定；原碰撞拒絕與結果生命周期契約保持。設定沿現有資料結構保存，MUST NOT 因此增加 Project schema／Review 外層版本或自動 migration。

#### Scenario: 中途失敗與重試
- **WHEN** 已算出初始分區但投影或驗證失敗，隨後用相同輸入重試
- **THEN** 第一次 SHALL 不發布任何部分設定；重試結果 SHALL 與一次成功等價，不多出型式／分區或變更原成果

#### Scenario: 附加保存後重開
- **WHEN** 將新 Review 附加至已有人工分區的 v2 Project，成功保存再重開
- **THEN** SHALL 保留舊與新清冊的正確對映，不重分舊支撐、不重設高程、不重新求解

### Requirement: 同來源正式角撐確認不得互相覆蓋

系統 SHALL 使用既有可靠 body geometry／repair subject 區別同一 DXF 根來源的正式角撐確認。此為確認身分修正，SHALL NOT 改變工程資格、來源或幾何；SHALL NOT 使用顯示編號、entity order 或任選 tie-break。精確 subject 真正碰撞時 SHALL NOT 任選構件確認。

#### Scenario: 同來源兩個角撐分別確認
- **GIVEN** 同一根來源產生兩個不同且可靠 body subjects 的正式角撐
- **WHEN** 使用者先後確認兩支
- **THEN** 兩支各有自己的有效確認，後者不覆寫前者，亦不因確認一支自動確認另一支

#### Scenario: 舊確認不可擴散
- **GIVEN** 舊資料只有根來源確認
- **WHEN** 該根來源對應多個目前角撐 subjects
- **THEN** 系統不將舊確認套給任一子構件，必須各自確認
- **AND** 只有目前恰一個根來源角撐且原簽章完全匹配時，舊確認才可安全續用

#### Scenario: 精確確認延續與失效
- **WHEN** 同來源內容不變而重新編號、重排或 Pause／Resume
- **THEN** 精確 subject 與有效確認保留
- **AND** 工程資料改變或 changed-content recovery 無精確子構件對應時，原確認不可假定仍有效
- **AND** 既有非角撐與 paired joist 確認語意、Review／Project 格式版本不變

### Requirement: 可靠未採用的 Waler catalogue 候選須取得初次一般設定

全新 v2 Review 初次辨識時，Importer 合格 `source_member_catalogue` 中尚未正式採用的自動 Waler 候選，若來源屬本次確定新來源、軸線有限且非退化、具辨識方法、身分在正式構件與 catalogue 合併後唯一，且未被排除，系統 SHALL 依既有新來源 eligibility 為其建立一般 0 mm（第一層）或 100 mm（第二層）分區指派及對應中心高程，沿用普通 assignments 與 `center_elevations` 保存。

此設定 MUST NOT 授予正式採用：不得因此新增正式 Waler、連接、forbidden point、Project row 或 Solver input，也不得解除原來源競爭、權限或 blocking 錯誤。正式構件與其 catalogue 副本 SHALL 只計一次。catalogue 本身多解、manual／非 auto 來源、excluded、requires_review、缺可靠軸線，或非本次新來源者 MUST NOT 藉初始化取得設定。高程投影 SHALL 只讀候選自身的普通設定，MUST NOT 從相交或重疊的正式構件借值，或覆寫另一既有 owner。其他角色的初次設定對象不擴大。

舊檔沒有候選 assignment 或高程值時 SHALL 依既有缺值處理，不補 0／100 mm、不自動建立分區。不新增 schema；runtime 初始設定 policy 版本 SHALL 更新，使舊衍生 cache 失效重建。

#### Scenario: 候選設定在 fresh、記憶體與磁碟 Resume 間一致
- **WHEN** 新 Review 有可靠、唯一、未採用的第一層 Waler catalogue 候選，完成初次辨識後進行記憶體 Resume 與磁碟 Resume
- **THEN** 該候選 SHALL 在三個階段都有相同的 0 mm 一般分區指派與高程
- **AND** 原來源錯誤與 blocking SHALL 保持，不因取得設定而變成正式構件

#### Scenario: 第二層候選使用 100 mm
- **WHEN** 可靠未採用候選屬第二層圍令來源
- **THEN** SHALL 取得 100 mm 一般分區設定，不使用第一層的 0 mm

#### Scenario: 不合格候選不取得預設
- **WHEN** 候選在 catalogue 中多解、為 manual 來源、已排除、requires_review、缺可靠軸線，或不是本次新來源
- **THEN** SHALL 不建立分區指派或高程

#### Scenario: 正式構件的 catalogue 副本只算一次
- **WHEN** 同一身分同時是正式 Waler 並出現在 catalogue
- **THEN** SHALL 只建立一筆指派，其他角色的 catalogue 項目不因本條取得設定

#### Scenario: 舊檔缺值不補
- **WHEN** 舊保存 Review 的未採用候選沒有 assignment 或高程，之後 Resume
- **THEN** SHALL 維持缺值，不補 0／100 mm、不自動建立分區

#### Scenario: 不覆寫其他 owner 且初始化失敗不發布
- **WHEN** 候選與另一既有 owner 的設定相關，或初始化中途失敗
- **THEN** SHALL 不覆寫該 owner；失敗時 SHALL 不發布任何候選設定，live Review 保持原狀

### Requirement: Beam 還原須保留逐步合併的來源設定證據

Beam 還原 SHALL 保留既有逐筆來源去重及全部幾何／來源衝突條件。當目前原始來源證據唯一對應同一保存 Beam owner，來源目前性與有效高程均成立，且完整來源組可依原幾何規則重建時，系統 SHALL 在逐步合併中承接該來源證據，不因中間候選 key 未單獨保存而丟失原設定。保存的普通設定 SHALL 仍是唯一高程 authority，不回填初始值或改派既有資料。

中間候選 MUST NOT 成為可獨立繼承設定的正式 member。單憑 handle 包含、相同高程、歷史分組或顯示編號 SHALL 不足以授權續接；缺少完整來源、來源變更未重新證明、綁定缺失／衝突、不同 owner、不可用／排除、幾何不符、無效高程、人工清空或 requires_review 時，SHALL 不藉此前置修正授權繼承，並保留原資料及既有 recovery／Review 保護。MUST NOT 將完整設定複製至部分來源、保存臨時證據、修改 schema 或取消雙圍令檢核以取得相同輸出。

#### Scenario: 三個或四個來源的中間合併不丟失設定
- **WHEN** 三個或四個目前有效且幾何重複的 Beam 來源，均有唯一可信證據指向同一保存完整 owner，且原高程有效
- **THEN** SHALL 在每次逐步合併保留原始來源證據，最終形成原完整 Beam 並讀回原設定，不因兩來源中間 key 缺少直接綁定而拆組
- **AND** 原設定為 0 或有效非零值時 SHALL 同樣成立，不新增設定或永久 alias

#### Scenario: 部分或失效來源不得繼承完整設定
- **WHEN** 原來源有缺少、改變未重新證明、綁定缺失／衝突、不同 owner、不可用／排除，或不再通過既有 axis／path 幾何條件
- **THEN** SHALL 不以歷史完整組或 handles 子集授權部分候選繼承設定，不強制合併；原保存資料及 recovery／Review 保護保持

#### Scenario: 真實缺值與高程不相容不被補救
- **WHEN** 原高程被清空、requires_review、無效，或候選具有不同有效高程
- **THEN** SHALL 保持原高程／合併護欄，不填 0、不搬移或複製設定、不藉來源續接變成有效工程關係

#### Scenario: Y05 還原依目前輸入重算而非複製歷史權限
- **WHEN** 同一 Y05 第三層來源與設定完成 fresh、記憶體 Resume 及磁碟 Resume
- **THEN** SHALL 保留上述可靠完整 Beam 身分及設定，並完整比較 World／Review、確認、completion、contact reviews 及 W8／W9 工程線／權限
- **AND** 差異 SHALL 逐項分類，不只檢查 Beam 或角撐數量；不得跳過 pair gate、複製歷史 grant 或以功能結果代替效能驗收

#### Scenario: 續接準備失敗不得發布部分結果
- **WHEN** Beam 續接準備取消、失敗，或發布前來源／設定／revision 已過期
- **THEN** SHALL 沿用原交易拒絕部分發布，保留 live Review、設定、確認及 Current Project；重試重新建立當次證據

### Requirement: 新來源高程必須連續交接至普通設定

對已通過唯一來源及本體／軸線資格的確定新來源，系統 SHALL 將該次明確的 0／100 mm 暫時值交接至正常分區或 Beam 獨立設定，再進行依賴這些設定的雙圍令關係與權限評估。MUST NOT 因普通設定尚未建立而先丟失有效初始值，再把同一批既有構件當成後揭露資料補齊重跑。

暫時值 SHALL 只在同一次私有初始化使用；成功發布後唯一高程來源 SHALL 是普通設定。既有來源、人工清空、恢復待確認與非唯一來源 MUST NOT 藉此取得預設值。失敗、取消、來源／設定或 revision 過期 SHALL 保留原 Review、設定、確認及 Current Project，不發布半套資料。真正有新增可靠 subject 或工程輸入變更時 SHALL 完成必要補齊與重新檢核，不能以降低流程次數跳過檢核。可靠來源／本體及早期接觸側辨認 MUST NOT 反過來要求先有分區或正式連接；普通設定提供後續正式關係的高程，不提供額外幾何或權限證明。

#### Scenario: Y05 不因交接順序失去已知初值
- **WHEN** 新 Y05 結果已具有 10 支 Waler、21 支 Strut、76 支 CornerBrace 及 62 支 Beam，且來源用途的初始高程均為 0 mm
- **THEN** 這 169 個構件 SHALL 在設定相依的雙圍令評估時具有相符的普通高程設定，不因初始化順序整批變成未設定
- **AND** SHALL 不因補回這同一批設定而再次執行完整關係與權限準備；不能據此略過真實 blocker 或宣稱全案可匯入

#### Scenario: 暫時值清除後仍有唯一普通設定
- **WHEN** 新來源初始化成功發布
- **THEN** 暫時來源值 SHALL 不留存為第二份 authority；各合格構件 SHALL 能只靠普通設定解析相同有效高程

#### Scenario: 既有人工缺值不被修補
- **WHEN** 既有來源被刻意移出分區、清空高程、標為恢復待確認，或來源不能唯一對應後重辨識／Pause／Resume
- **THEN** SHALL 保留原缺值或待確認，不回填 0／100 mm、不重新自動分區

#### Scenario: 中途失敗或來源過期
- **WHEN** 已算出新設定但關係重算失敗、取消，或提交前來源／設定／revision 已改變
- **THEN** SHALL 整筆保留舊 Review 與設定；等價輸入重試 SHALL 不多建分區或型式

#### Scenario: 判側不依賴正式分區
- **WHEN** 新來源已具可靠本體及唯一接觸側證據，但普通分區或正式連接仍在準備
- **THEN** SHALL 可保留可靠辨識及判側，並依來源用途建立本次初始設定
- **AND** 不從判側推定正式連接、實際樓層或額外分區，亦不因此放寬原工程 gate

### Requirement: 連接失敗的可靠斜撐仍須加入初始分區

全新 v2 Review 初始化時，來源用途為斜撐、來源身分唯一且屬本次新來源的可靠 Brace，SHALL 依其初始高程加入相應初始分區，不論其正式連接是否成功。系統 MUST NOT 只因 Brace 為 `selection_source == "unresolved"`（未解斜撐）而排除；人工來源（`cad_manual`、`manual_candidate_points` 等非 `auto`／`unresolved` 值）仍 SHALL 依原規則排除。其餘初始化資格（來源唯一、屬新來源、可讀初始高程、不覆蓋既有設定）不變。

#### Scenario: 未解斜撐加入 0 mm 初始區
- **WHEN** 全新 v2 Review 的 y29第一層有 32 支連接失敗的斜撐，初始高程皆為 0 mm
- **THEN** 32 支斜撐 SHALL 加入 0 mm 初始分區，使用斜撐型式，Review 高程為 0
- **AND** MUST NOT 再因斜撐缺高程產生 `ELEVATION_MISSING_ROOT_CAUSE`

#### Scenario: 人工斜撐不由初始化指派
- **WHEN** 斜撐的 `selection_source` 是人工來源
- **THEN** 初始化 SHALL 照原規則不指派它

#### Scenario: 既有設定不被覆蓋
- **WHEN** 續作或已有分區設定的來源中，斜撐已有歸屬或已被使用者移出分區
- **THEN** 初始化 MUST NOT 改變該斜撐的歸屬

### Requirement: 後來才辨識出的構件須加入同類唯一所在的分區

新設定模式的 live DXF Review 中，會整張重新辨識的操作（來源排除、因分區或高程設定改變而重建結果、在已有結果時重新辨識）成功提交時，系統 SHALL 找出「後來才辨識出的構件」：第一層圍令、第二層圍令、Strut、Brace 或 CornerBrace 的正式構件，在本次操作前於同一 live Review 從未以相同身分成為正式構件，且目前沒有分區。

對每一支這樣的構件，系統 SHALL 以同類目前已有分區的正式構件作為參考。同類指相同角色；圍令再依第一層與第二層分開。參考構件全部屬於同一個分區，且該分區已為這個角色指定型式時，該構件 SHALL 加入那個分區。沒有參考構件、參考構件分屬多個分區，或該分區沒有為這個角色指定型式時，該構件 SHALL 維持未分區，並沿用現有「尚未指定設計分區」的說明。系統 MUST NOT 依位置、高程、分區名稱或其他角色的分區推測分區。

下列構件 MUST NOT 自動加入分區：人工新建或人工正式化的構件；本次操作還原的來源；Beam；身分不唯一、幾何不可靠、來源被排除或無法歸組的構件；以及在本次操作前已在同一 live Review 成為正式構件的構件，包括使用者移出分區的構件。

預覽與提交 SHALL 產生相同的分區結果；加入的分區 SHALL 以一般設定保存，可正常修改。提交後的正式結果 SHALL 等於以提交後的設定重新辨識的結果。任一步驟失敗時 SHALL 不發布部分的分區設定。「從未成為正式構件」只在 live Review 中判斷，MUST NOT 寫入存檔；暫停後重開的重新辨識不套用本規則。此規則是 Product contract，不新增 Engineering Hard Constraint 或 Solver 規則。

#### Scenario: Y29 排除重疊圍令後的角撐

- **WHEN** Y29 第一次辨識後 52 支角撐都在「一般構件分區1」，使用者排除重疊圍令等來源，另外 30 支角撐因此辨識出來
- **THEN** 這 30 支角撐 SHALL 加入「一般構件分區1」，取得該分區的高程與角撐型式
- **AND** 排除預覽與套用後的分區設定 SHALL 相同，畫面不再顯示這 30 支「尚未指定設計分區」

#### Scenario: 同類分屬多個分區

- **WHEN** 已分區的角撐分屬 DZ1 與 DZ2，之後有角撐後來才辨識出來
- **THEN** 新出現的角撐 SHALL 維持未分區並顯示「尚未指定設計分區」

#### Scenario: 同類沒有任何分區

- **WHEN** 圖面上沒有任何已分區的角撐，之後有角撐後來才辨識出來
- **THEN** 新出現的角撐 SHALL 維持未分區，MUST NOT 改用 Strut 或其他角色的分區

#### Scenario: 第一層與第二層圍令分開判斷

- **WHEN** 第一層圍令都在 0 mm 分區、第二層圍令都在 100 mm 分區，之後有一支第二層圍令後來才辨識出來
- **THEN** 它 SHALL 加入 100 mm 分區，不受第一層圍令影響

#### Scenario: 使用者移出分區的構件

- **WHEN** 使用者把一支已辨識的角撐移出分區，之後排除其他來源而重新辨識
- **THEN** 該角撐 SHALL 維持未分區

#### Scenario: 還原來源與人工構件

- **WHEN** 使用者還原先前排除的來源，或圖面上有人工新建的構件
- **THEN** 這些構件的分區 SHALL 與現行規則相同，不由本規則自動加入
