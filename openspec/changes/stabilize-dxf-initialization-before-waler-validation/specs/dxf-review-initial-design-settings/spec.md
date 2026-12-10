# Spec Delta

## 閱讀導航

- **P0 現在必讀**：修改「初始分區與空材料型式必須成為一般設定」，新增「新來源高程必須連續交接至普通設定」。
- **P1 實作前閱讀**：本次 Beam 前置修正讀「Beam 還原須保留逐步合併的來源設定證據」、[design A0c](../../design.md) 及 [tasks A0c／A0d](../../tasks.md)；其他初始化工作再讀同次補齊、既有資料與失敗情境及 design D1／D2／D5。
- **P2 需要時再讀／可先跳過**：主規格未變更的材料判讀、角撐確認與正式交接細節；不得藉此修改它們。
- **分類**：兩組初始 membership 為 Product contract；唯一來源、正式連接及原子發布的工程／資料邊界保持。

## MODIFIED Requirements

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

## ADDED Requirements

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
