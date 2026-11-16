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

系統 SHALL 為實際存在的構件種類建立材料規格為空字串的正常型式，並將支撐幾何分區、第一層圍令／斜撐／角撐的一般 0 mm 分區、第二層圍令的 100 mm 分區及托梁獨立設定指向對應種類型式。支撐分區 SHALL 依本 change 的初始分組規則建立；非支撐一般構件不必猜測應歸屬哪一排支撐，可共享相同初始高程的一般分區。沒有構件的種類不要求建立型式／空分區。

不同初始高程 MUST NOT 放在同一分區。型式識別碼及分區名稱 SHALL 符合原唯一性規則，可正常改名、選料及搬移；不得建立不可修改的系統分區、額外預設確認狀態或另一套材料／高程 authority。同種類型式 SHALL 可被多個初始分區共用。相同材料或高程 MUST NOT 成為合併使用者分區的理由。

#### Scenario: 型式存在而材料空白
- **WHEN** 新 Review 含支撐、圍令與托梁
- **THEN** 各自 SHALL 有相符種類的型式引用，所有初始型式材料均為空字串；托梁仍不加入一般分區
- **AND** 後續選料 SHALL 走原型式解析與交易規則，空白材料沿原備援與計算準備規則

#### Scenario: 自動名稱避開既有資料
- **WHEN** 初始化時已有可取得的 Project 或 Review 型式／分區保留名稱
- **THEN** 自動配置 SHALL 選擇未占用的合法識別碼及名稱，保留既有與本批所有引用
- **AND** 使用者之後手動造成的碰撞 SHALL 仍依原交接規則整筆拒絕，不自動改其自訂碼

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

#### Scenario: 人工改值與清空後重辨識
- **WHEN** 使用者將來源移到高程 -3500 mm 的分區，或刻意移出分區／清空區高程，然後重新辨識及 Pause／Resume
- **THEN** SHALL 保留其最後設定與缺值，不恢復預設，也不重新自動分區

#### Scenario: 舊 paused Review 的缺值
- **WHEN** 載入本 change 前已保存且缺高程的 v2 paused Review，或 changed-content recovery 找不到唯一對應
- **THEN** SHALL 保留原缺值／待確認，不能用新初始化政策掩蓋來源問題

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
