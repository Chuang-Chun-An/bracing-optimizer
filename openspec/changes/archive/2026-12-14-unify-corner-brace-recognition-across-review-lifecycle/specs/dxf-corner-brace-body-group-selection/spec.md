# Body Group Selection Delta

## 閱讀導航

- **P0 現在必讀**：G1 不以保存狀態選單位資格、G5 逐工程身分驗收。
- **P1 實作前閱讀**：G4 typed處置；主規格未修改G2雙分數與G3完整來源Ownership，數值／真正歧義不改。
- **P2 需要時再讀／可先跳過**：模板專用清冊細節與歷史B2數量；不擴修一般principal完整性缺口。

- **情境追溯**：既有 Scenario 標題保留供驗收對照；涉及 legacy／歷史 Gate 的預期行為已更新為本案統一核心規則，不再授權舊 runtime。

## MODIFIED Requirements

### Requirement: G1 分組必須保留來源權限並證明獨立本體邊界

本規則屬 DXF recognition policy／Implementation Detail。分組 SHALL 以統一核心已完整證明的原 root／既有 composite constituents 之實際有限來源為準，不再以 auto-only 或 legacy route 當資格；原 root 仍是來源／authority／activity／elevation 容器，不建立 joined owner。不同頂層INSERT、INSERT與外部散線不因接觸／靠近合併；同一INSERT可有多個本體單位，每單位表示一支本體及其替代解釋。

既有 composite SHALL 依 scope R1 使用已證明的 aggregate 計算身分，並逐 atom／raw 保存原 leaf／constituent root／owner／authority 映射；不是把多個 root 改寫成單一來源 owner。只有完整既有 assembly 及共同計算 scope／其餘真實 partition 條件可證明時，才可在該範圍建立跨 constituent 本體與 Terminal／Ownership evidence。共同清冊、同高程、接觸或 joined key 本身 MUST NOT 授權 union／共同 winner；所有未選來源與跨 constituent 反證 SHALL 保留。

本次新增的完整清冊證明 SHALL 僅用於T1–T8模板資格，與一般分組及G2排名分離。一般principal／admission／disposition行為與原完整路徑 SHALL 保持；其已知完整性缺口留待後續change，MUST NOT宣稱本次已修復，也不得將模板證明不足傳回一般路徑新增blocker或改變原winner。

模板專用證明 MUST 檢查完整 geometry ledger，包括未 admitted Bodies、全部Track／pair、未歸屬及跨區來源。當地沒有關係不證明本體不存在；不得以 admitted／retained 數量、單一中央section或raw contact component單獨授權單一本體模板。另一套可能獨立有限支持未被完整解釋時，MUST NOT發布只含成功組的集合；能證明全部組才可發布，否則拒絕新重用並保留目前完整處理。此處的拒絕 SHALL 只影響模板資格，不重新分類一般路徑的落選或未解證據。

單位 MUST 保存來源有限範圍／raw索引／leaf／path、主支持、全部候選歸屬、跨Track依賴與未歸屬來源。同一組可有不接觸的有限片段；正gap不填補、不計長度，接觸或gap本身不成必拆／必合規則。單側visible合格者沒有新雙側hard gate；不能證明單位時保持其原admission／路徑，不因缺少優化證明新增工程blocker。

兩條完整selected Tracks分屬兩個已證明單位的跨單位組合 SHALL 記cross-unit pair，保存原geometry／admission、兩單位及各側有限支持，不算第三個本體、不強塞任一組。單一Track跨區、未知連續支持或未決獨立本體仍不享此處置。未歸屬線保留原來源、coverage與可供Terminal／Ownership／其他構件的用途，不因未歸屬就稱無用或端板。

T1–T8模板 SHALL 額外要求所有組及未歸屬來源的完整性、每組可靠本體、G3獨立性與誤差資格；此證明不能由首次當地成功組推廣。不得只保存部分組。本版完整證明不足者保留原root完整路徑，來源權限不變，不能轉用舊辨識器。

#### Scenario: 一個 INSERT 有兩支角撐及中間來源
- **WHEN** 同一 INSERT 的兩套本體有限支持可獨立證明，中間另有不屬於兩套本體的來源
- **THEN** 系統 SHALL 建立兩個辨識單位並保存中間來源，不強制歸入任一單位
- **AND** MUST 在原 root 的完整來源上繼續檢查端部與跨組問題

#### Scenario: 原始線不接觸但同屬一支角撐
- **WHEN** 同一合法本體的有限支持有 gap，單獨 raw contact components 無法重建原完整 Body
- **THEN** 系統 MUST 保留該完整本體與原來源分組，不按接觸拆開、不填 gap

#### Scenario: 未歸屬部分有獨立候選
- **WHEN** 未歸屬部分存在另一個 admitted Body，或不能排除獨立本體／跨區支持依賴
- **THEN** 系統 MUST 保留原候選與阻擋，不得僅因其他單位已有 winner 而將它設為非阻擋落選

#### Scenario: 不同權限與高程
- **WHEN** 支持屬未證明共同既有 assembly 計算範圍的不同 root，或屬不同實際 role／usage、elevation、source owner／人工 target 權限或 activity boundary
- **THEN** 系統 MUST 不跨界建立單位、合併或選出共同 winner

#### Scenario: 已證明assembly保留跨constituent本體與cut
- **WHEN** 既有 assembly S 的左右 rail／端線分別來自 C1／C2／C3，當次完整組裝及同計算 scope 證據成立，且全部原有限支持／權限條件合格
- **THEN** SHALL 在 S 範圍辨識完整本體與實際 cut，每個支持／cut 可追回全部原 constituent／leaf／owner；MUST NOT 因原 root 名稱不同拆掉本體，也不得捏造 S 的 joined owner

#### Scenario: 相同高程不合併獨立owner
- **WHEN** 兩套來源已屬獨立 owner／人工 target 邊界，即使同高程、互相接觸或出現在同一 aggregate 清冊
- **THEN** MUST NOT 跨界 union、建立共同單位或 winner；SHALL 保留全部來源與反證，不假造共同 assembly，構件間正式連接另依 scope R4 的有效高程及原幾何規則判斷

#### Scenario: 單側可見本體
- **WHEN** 一側通過既有可見長度門檻、另一側不足，且沒有本 change 所需的分組證明
- **THEN** 系統 SHALL 保留其既有 admission 與原路徑，不得新增「兩側都達標」的 hard gate

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

#### Scenario: 連接失敗不縮減模板本體清冊
- **WHEN** 同一圖塊的A／B完整本體幾何不變，但當地關係分別只有A、只有B、兩者或皆無
- **THEN** 模板專用單位證明 SHALL 不以admitted數量縮成成功的一組；不能證明完整可靠集合時拒絕模板，不猜選或改一般G2結果。

#### Scenario: 細節接線不能授權不完整模板
- **WHEN** A／B兩套有限本體由細節線連接，只有A當地成功
- **THEN** 模板資格 SHALL檢查完整清冊的B；若不能證明全部組／依賴，MUST拒絕新模板並保持原完整路徑，不發布A-only集合。
- **AND** 此負例 SHALL 驗證新重用未擴大一般分組缺口，不得作為一般principal缺口已修復的證據。

#### Scenario: 複雜端板候選使加速證明不足
- **WHEN** 一般完整辨識能選出本體，但完整清冊中其他線段組合尚無可驗證的同本體／附屬或永久不合格證明
- **THEN** 系統 SHALL 拒絕新的模板省略資格並保持目前完整辨識，不新增端板角色、來源白名單、工程blocker或一般分組規則；不得僅憑端板外觀排除候選。

#### Scenario: 同一來源保存後仍有可信單位
- **WHEN** 當次有限來源及有效 inputs 不變，只增加普通保存紀錄或 protected 標籤
- **THEN** SHALL 以相同來源證明取得同樣單位與候選對應，不因 auto-only guard 失去多模型合法性證據；人工採用保護仍另驗

### Requirement: G4 落選事實保留但成功單位不再衍生假阻擋

本規則屬 typed diagnostics／Review Implementation Detail。完整辨識 SHALL 保存每個Body的geometry、admission真值／stop、分組／獨立性、分數、winner／落選理由及raw來源。只有候選唯一歸屬已證明且最終成功單位，其替代解釋的落選／停止事實才可投影成非阻擋調查紀錄，不能事後按code／root／handles刪訊息。

T8集合 SHALL 按組保存當次本體、來源重綁、cuts、當地admission／relationship及明確重型分析未執行狀態，不捏造舊未列舉候選或Ownership。可靠本體但零／多關係或其他當地gate失敗者保留blocking unresolved，不稱落選、不因另一組成功清除。未證明獨立本體、未知未歸屬來源、真跨組terminal／Ownership、人工／高程／authority問題維持阻擋；證明不足本身不新增原流程不存在的工程錯誤。

其他角色的diagnostics全文／severity／owner／handles／相對ordering保持；角撐所有正式入口依同一structured事實及visible R7投影，不保留legacy專屬幾何／處置，舊差異依core R9逐項驗收，不能建立第二個winner。

模板證明不足的正常miss SHALL 保持目前完整路徑的geometry／admission／排名／Ownership／disposition與diagnostics；私有資格miss記錄不構成新增user-facing warning，也不作一般分組缺口的修補入口。

#### Scenario: 成功單位的停止假設
- **WHEN** 某 Body 在前段停止，但可唯一歸屬同一已證明單位，且另一 admitted winner 最終通過所有 gate
- **THEN** 系統 SHALL 保留停止原因及 provenance，僅不將該落選解釋當成另一支獨立未解構件

#### Scenario: 單位最終失敗
- **WHEN** 單位 winner 後續 Ownership 或目前關係重驗失敗
- **THEN** 系統 MUST 保留該未解及完整調查證據，不因暫時排名第一而清除完成阻擋

#### Scenario: 同代碼但不同工程問題
- **WHEN** 同一次 operation 有成功單位的落選停止紀錄，另有未證明單位的同類停止錯誤
- **THEN** 系統 SHALL 僅對成功單位使用非阻擋處置，保留後者的原 owner、handles 及阻擋

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例符合 dxf-corner-brace-block-body-template T8，或其模板資格／來源對應不符，或已適用本體遇到當地連接失敗
- **THEN** 系統 SHALL 分別省略端部重辨識、於資格不適用時完整辨識一次，或保留本體與當地 unresolved；原來源／權限／有限覆蓋與真正 blocker MUST 保持

### Requirement: G5 正式結果與人工來源必須以工程身分逐筆驗收

本規則屬相容性與驗收Implementation Detail。本次 SHALL 依模板T7固定目前程式／資產與逐root／組baseline，核對完整World／Review、formal／relationships、來源、cuts／工程選項／candidate points／catalogue及diagnostics，不使用B2歷史602 Bodies／60+16支或舊509投影冒充目前模板版基線。歷史數量與scenarios僅在其原B2完整路徑快照前提下核對。

目前正常Y05 SHALL 保持76支formal與逐支Waler／Strut identities；舊觀察264 Bodies、8／67／1僅作對帳，不作新資格名單。其他核准樣本依Stage A固定的實際baseline逐筆驗。新模板／正常miss完整路徑差異依T6／T7記錄：不為保留舊automatic集合捏造未計算hypotheses，完整路徑仍保留完整清冊。既有0.5／12mm是總界限，不因多組或省略Ownership增加預算；當地失敗負例依T5而非舊fallback換本體驗收。

原raw bits、manual／protected／pending／excluded、reference-template／selection／adopted geometry、elevation／confirmation及fingerprint／交易契約 MUST 保持。人工target僅依唯一原來源／角色／有限支持及當前明確工程關係續接；不能按顯示編號、最近點或排序猜配，無唯一映射保留原資料requires-review。只對可信獨立組修正同來源多模型誤報，不取消真正衝突。

原reference／DXF／golden／saved corpus不修改。接線前Stage A SHALL 保存prospective physical mapping、預期正式／停止與ordering差異，實作後對照，不事後改expected或要求使用者再核准相同政策。正常完整workflow／GUI及strict／implementation verification未完成不得稱已驗證；效能無穩定matched wall證據保持inconclusive。

模板資格未通過者 SHALL 與停用新省略路徑的目前基線逐欄核對，一般選擇與完整後段保持；既有可用本體模板不因新資格不足被關閉。一般分組缺口與複雜端板候選分類 SHALL 列為未修復的後續事項，不作本案必須命中或必須修復的完成條件。

#### Scenario: 舊正式結果與新增正式結果
- **WHEN** 核對B2歷史完整路徑的核准Y05第三層60+16支與602 Bodies快照
- **THEN** 系統 SHALL 保留原 60 支全部工程幾何／關係／contact，重現規劃 ledger 的 16 支新增正式結果，並保留全部 602 Body 及 admission 事實
- **AND** 顯示 ID 與 admission ordering 差異 SHALL 分開列出，不混作工程幾何變更

#### Scenario: 無唯一人工 mapping
- **WHEN** 新選擇或顯示排序使保存 target 無法依原來源及有限支持唯一對應
- **THEN** 系統 MUST 保留原人工資料並 requires-review，不得把 protected／pending／excluded 改為 auto-only

#### Scenario: 其他範例與 legacy
- **WHEN** 核對B2歷史完整路徑的Y29、Y1A與Y05第一層固定資產快照
- **THEN** 系統 SHALL 以原 74、52、65 支 formal 及 227、156、74 筆 Body evidence 作歷史reference；當前輸入須另固定baseline並逐筆驗收統一核心、來源／人工／正式關係，不能把這些數量或legacy route當runtime資格，未解差異依core R9停止review

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例符合 dxf-corner-brace-block-body-template T8，或其模板資格／來源對應不符，或已適用本體遇到當地連接失敗
- **THEN** 系統 SHALL 分別省略端部重辨識、於資格不適用時完整辨識一次，或保留本體與當地 unresolved；原來源／權限／有限覆蓋與真正 blocker MUST 保持

#### Scenario: 生命周期對帳不是沿用舊route
- **WHEN** 當前相同來源與有效設定經初辨、保存恢復或排除還原
- **THEN** SHALL 依core R10逐身分核對完整工程答案與確認，不因可信單位共享handle誤報多模型，也不以模板或舊route名稱全面豁免
