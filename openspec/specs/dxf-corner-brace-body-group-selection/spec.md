# dxf-corner-brace-body-group-selection Specification

## 閱讀導航

- **P0 現在必讀**：G1 分組邊界、G2 完整度、G3 全來源 Ownership。
- **P1 實作前閱讀／條件式閱讀**：診斷與保存相容性讀 G4／G5；端板檢查讀[端板歸屬規格](../dxf-corner-brace-end-plate-ownership/spec.md)。
- **P2 需要時再讀／可先跳過**：[完整候選與准入](../dxf-corner-brace-occluded-rail-recognition/spec.md)、[有限支持核心](../dxf-corner-brace-canonical-finite-support-core/spec.md)及[可見支持與診斷](../dxf-corner-brace-visible-finite-support/spec.md)；未變更的 25 mm 與 tolerant 演算法可先跳過。
- **P1／圖塊模板適用時必讀**：[同圖塊本體模板 T1–T8](../dxf-corner-brace-block-body-template/spec.md)；下列完整辨識規則的模板例外僅限該能力資格，未命中與 fallback 保持原契約。
- **P1／合格模板條件式閱讀**：[模板 T8](../dxf-corner-brace-block-body-template/spec.md) 的完整集合、跨組獨立性與重型分析未執行例外；資格不足仍維持目前完整辨識。

## Purpose

定義角撐來源內可證明的一支角撐辨識單位，依實際可見支持完整度選擇其本體，同時保存全部來源與候選事實。這項能力使替代線段組合不再作為獨立本體競爭，並維持跨組端板歸屬、人工權限、高程及真正未解問題的安全邊界。

## Requirements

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

### Requirement: G2 每單位依實際可見支持完整度選擇至多一本體

下列完整列舉、當地admission後的兩層完整度排名 SHALL 保持適用首次完整辨識及非模板路徑；不新增最長單線、body數或raw票數規則。T2有獨立純本體唯一證據的組可保存為模板本體，即使該處連接失敗；這不是把false admission改true，也不在完整路徑替未合格Body捏造分數或formal。

額外模板清冊guard SHALL 只限制模板發布／採用，不得成為一般principal分組或本Requirement排名的新前置條件。正常模板資格miss SHALL 保持原一般winner／disposition及完整後段；本次不補一般principal完整性缺口，也不新增端板假設分類器。

合格T8後續實例 SHALL 使用已證明各組本體，不重排；只有完整集合資格通過後，當地失敗才依T5保留本體／unresolved，不改試次名。沒有可靠本體或同分未知的組不發布模板，仍完整處理；不得從多關係中排名挑一組關係。

本規則為已核准的 DXF recognition 選擇政策，不是 Engineering Hard Constraint 或 Solver scoring。全部合法 supports、RailTrack windows、pairs 及非等價 Body hypotheses MUST 仍完整列舉並保存；分組與排序 MUST NOT 取代 25 mm 完整列舉或改變 Body 寬度／中心線量測。只有通過既有 width、唯一 finite Waler／Strut relationship、slenderness、extension 及 visible-length admission 的 Bodies SHALL 參與單位排序。不得從零組或多組 relationship 中排名選一組。

對每個參與 Body，系統 SHALL 在其當次唯一 Waler–Strut 有限 span D 內，以 selected physical supports 在 Body 的共同縱向 frame 計算左右實際 visible interval unions。第一分數 SHALL 為兩側 union 長度之和；第二分數 SHALL 為左右 unions 的共同縱向覆蓋長度。重疊只計一次、任何 gap 不計長度、terminal portions 照實計入，不另剪中央區間。Fragment 數量、來源票數、Body 數量、最長單線、端板面積及 relationship 分數 MUST NOT 代替這兩項排序。

系統 MUST 先取距全單位第一分數最大值差 <=1e-6 mm 的集合，再於該集合取距第二分數最大值差 <=1e-6 mm 的集合；唯一剩餘 Body 才 SHALL 成為 active winner。兩分數仍有非等價同分 Body 時 MUST 保留 unresolved，不使用 ID、handle、順序或逐對傳遞近似打破同分。此數值精度 MUST 只用於分數比較，不得成為幾何合併、補 gap 或 target mapping tolerance。等價表示仍沿既有 physical identity 處理，不新增幾何合併規則。

已證明單位內的其他解釋 SHALL 保存為落選 evidence，退出獨立 host／competitor 集合；MUST NOT 要求先將它們逐一證明為幾何不可能或端板。單位無 admitted Body、同分或分組未證明時 SHALL 保留既有未解處理；不同單位 MUST NOT 合併成一個 root-wide 最長 winner。

#### Scenario: 相同總長由共同覆蓋區分
- **WHEN** 同單位兩個 admitted Bodies 的總可見長度均為 2417 mm，共同覆蓋分別為 1208.5 與 1196.5 mm
- **THEN** 系統 SHALL 選共同覆蓋 1208.5 mm 的 Body，不改其既有中心線或 width

#### Scenario: 分數精度邊界
- **WHEN** 第一分數距全單位最大值分別為小於、等於及大於 1e-6 mm
- **THEN** 前兩者 SHALL 進入第二分數比較，後者 MUST 落選
- **AND** 第二分數 SHALL 以相同包含等號的邊界決定同分集合

#### Scenario: 雙重同分
- **WHEN** 兩個非等價 Bodies 在兩層比較後均留下
- **THEN** 系統 MUST 保留 Body unresolved，輸入反向／排序不選出不同 winner

#### Scenario: 一支完整本體勝過多支短組合
- **WHEN** 同一已證明單位內可相容的短 Body 集合數量較多，但另一 Body 的第一或第二分數唯一最佳
- **THEN** 系統 SHALL 選唯一最佳 Body，不以可相容 Body 數量取代完整度

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: G3 Active 本體必須共同接受完整來源的歸屬檢查

本規則屬 DXF recognition policy／Implementation Detail，完整路徑的finite junction／cuts、contour、polygon、板外continuation與唯一無循環分解resolver MUST 保持。模板專用資格 SHALL 檢查完整root來源及全部可能本體組的依賴，不以當地未admitted就當作不存在另一組；純幾何獨立性調查不改一般active集合，也不授權失敗Body成為正式Ownership宿主或formal。

分組與獨立性 SHALL 分開保存。僅本體來源不同不足以免除檢查；可影響本體資格的同rail延續、端部carrier／cuts、contour／outline、共用支持／角色、包含／宿主／循環及未歸屬來源都須納入。若完整證據已排除跨組依賴，後續同圖塊可依T8沿用獨立性，不再共同重算。若有真正跨組依賴或尚未證明，仍在完整來源上共同處理相關active Bodies，不得切來源後各自宣告成功。

完整路徑 SHALL 先G2提出每單位winner，再共同Ownership，再最終關係及正式化。落選解釋本身不作獨立host／subsidiary／competitor，但其raw lines、geometry／admission／理由保留，不冒稱已證明端板。模板專用清冊若不能證明已包含另一可能獨立組，SHALL 拒絕新重用；不得以成功組發布不完整集合，也不得因此改一般完整路徑的active集合或阻擋處置。

T8後續合格完整集合 SHALL 保留各組有限來源及當地cuts，省略重型graph／outlines／Ownership，明示未執行，不將首支proved／unproved狀態搬為當地結論。當地關係失敗依T5保留本體，不觸發共同重找或移除其他組；實際共享端板、支持互斥、循環與未決反證不能進此資格。Singleton的ambiguous_terminal_contours仍沿既有語意，不升格為新全體hard gate。

來源檢查 SHALL 使用當次可信單位／候選／原來源映射，容許同INSERT內不同可靠組的合法模型，不以共用handle自動判MULTIPLE_MODELS_FROM_ONE_SOURCE；亦不得按recognition_method全面豁免、掩蓋同組重複模型或未證明衝突。

來源檢查的合法多模型 SHALL 由下列任一證明成立；兩者都只影響MULTIPLE_MODELS_FROM_ONE_SOURCE判定，不改角撐候選、本體選擇、Ownership、正式化或其他訊息：
- 已證明單位：既有 G1／G2 已證明單位與可用排名（含模板路徑），每個候選對應不同單位。
- 完整來源共同處理：canonical 非模板路徑下，已證明單位或排名僅因單位證明不足（單一本體單位未證明、來源單位未證明或有未歸屬本體）而不可用時，若原 root 完整來源共同處理後，全部通過角撐准入（admitted）的本體與該來源的候選一一對應、各候選本體唯一（unique）且與目前登錄事實逐欄相符、各本體使用的原來源線兩兩不重疊，且沒有Ownership阻擋及過期來源，SHALL 視為不同的合法模型。

未通過角撐准入的可能本體 SHALL NOT 在來源檢查中被當作第三支角撐的可能；其原來源、geometry、admission 理由與 trace 保留不變。存在未對應候選的 admitted 本體、兩候選對應同一本體、本體共用原來源線、Ownership 阻擋或來源已變更時，MUST 照舊報 MULTIPLE_MODELS_FROM_ONE_SOURCE。本規則屬 DXF recognition policy／Implementation Detail，不是 Engineering Hard Constraint。

#### Scenario: 同 root 的兩個角撐共用端板
- **WHEN** 兩個本體單位各有winner，但沒有完整跨組獨立性證明，且完整來源Ownership發現同一有限端板有多個有效宿主
- **THEN** 系統 MUST 保留 same_plate_multiple_hosts 的未解效果，不因分組成功而解除

#### Scenario: 落選線仍形成勝出本體端部
- **WHEN** 落選 Body B 的 raw line 是 active Body A 的合法 contour 邊
- **THEN** 系統 SHALL 保留該線評估 A，且 MUST 不把 B 本身恢復為 competitor

#### Scenario: 端板不唯一不代表單一主體無法成立
- **WHEN** 唯一 active Body 的 Ownership 為 unproved／ambiguous_terminal_contours，但沒有既有 multi-body 或其他完成阻擋
- **THEN** 系統 SHALL 保留該狀態並依既有資格處理本體，MUST NOT 偽造 proved

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例符合 dxf-corner-brace-block-body-template T8，或其模板資格／來源對應不符，或已適用本體遇到當地連接失敗
- **THEN** 系統 SHALL 分別省略端部重辨識、於資格不適用時完整辨識一次，或保留本體與當地 unresolved；原來源／權限／有限覆蓋與真正 blocker MUST 保持

#### Scenario: 合格單一本體模板的明確例外
- **WHEN** 後續完整集合的一組有可靠本體及完整獨立性／來源適用證明，但未逐支重算重型Ownership
- **THEN** SHALL 依 T8／T5 處理；不得因缺少未要求執行的 Ownership 新增 blocker，多組root須每組及整集合均符合T8，不能僅憑組名或支數適用。

#### Scenario: 已證明獨立組可保存證據
- **WHEN** 首次完整來源證明A／B各有完整支持、端部及無跨組依賴，後續來源／變換／scope及T7資格保持
- **THEN** SHALL保存並使用各組獨立性，不再共同重算Ownership；各自當地cuts與工程關係仍重驗。

#### Scenario: 不相關未歸屬線不強制合組
- **WHEN** 未歸屬來源已在完整清冊中證明不影響兩組支持、端部或歸屬
- **THEN** SHALL保留它及來源trace，不僅因同root而要求獨立組共同重算；未能證明不相關者仍完整處理。

#### Scenario: 中間有非角撐線的成對圖塊
- **WHEN** 同一 INSERT 有兩支已辨識且唯一的角撐，另有幾條線可配成可能本體但都未通過角撐准入（如 y29第一層 `JIB40-2` 中央 4 條 600 mm 水平線）
- **THEN** 系統 SHALL NOT 對該來源報 MULTIPLE_MODELS_FROM_ONE_SOURCE
- **AND** 兩支角撐的位置、長度、連接與那幾條線的來源／admission 理由 MUST 與修正前相同

#### Scenario: 兩支角撐互相碰到
- **WHEN** 同一 INSERT 的兩支完整角撐邊線在支撐附近交叉，原始線連成單一接觸區塊，已證明單位無法成立，但完整來源共同處理得到恰好兩個 admitted 且唯一的本體、兩者不共用原來源線
- **THEN** 系統 SHALL 視為兩個合法模型，不報 MULTIPLE_MODELS_FROM_ONE_SOURCE

#### Scenario: 共同處理仍有未解衝突
- **WHEN** 完整來源共同處理後另有未對應候選的 admitted 本體，或兩候選對應同一本體、共用原來源線，或有 Ownership 阻擋
- **THEN** 系統 MUST 照舊報 MULTIPLE_MODELS_FROM_ONE_SOURCE，不得以 recognition_method 或候選數量放行

### Requirement: G4 落選事實保留但成功單位不再衍生假阻擋

本規則屬 typed diagnostics／Review Implementation Detail。完整辨識 SHALL 保存每個Body的geometry、admission真值／stop、分組／獨立性、分數、winner／落選理由及raw來源。只有候選唯一歸屬已證明且最終成功單位，其替代解釋的落選／停止事實才可投影成非阻擋調查紀錄，不能事後按code／root／handles刪訊息。

T8集合 SHALL 按組保存當次本體、來源重綁、cuts、當地admission／relationship及明確重型分析未執行狀態，不捏造舊未列舉候選或Ownership。可靠本體但零／多關係或其他當地gate失敗者保留blocking unresolved，不稱落選、不因另一組成功清除。未證明獨立本體、未知未歸屬來源、真跨組terminal／Ownership、人工／高程／authority問題維持阻擋；證明不足本身不新增原流程不存在的工程錯誤。

上述「未知未歸屬來源維持阻擋」有一個狹義例外（使用者 2026-12-17 決定）：同一頂層 INSERT root 內，未通過准入的可能本體在下列條件**全部**成立時，SHALL 處置為「已辨識角撐圖塊內的非角撐線」，不阻擋完成，也 MUST NOT 產生 `CORNER_BRACE_ADMISSION_STOPPED`：
- 該可能本體的 rejection reasons 正好只有 `zero_finite_relationships`；
- 同一 root 至少有一支正式角撐，且該 root 每個 admitted 本體都已成為正式角撐、具 hard-valid relationship 並有唯一正式連接；
- 該 root 沒有其他仍阻擋的 disposition、Ownership 阻擋或未解角撐訊息；
- 該可能本體使用的 raw 來源線，與該 root 所有 admitted 本體使用的 raw 來源線完全不重疊。

符合例外的 root SHALL 產生一則 warning（不阻擋）提醒，說明圖塊內有幾條不重複 raw 來源線未辨識為角撐並已略過；每個 root 至多一則。可能本體的 geometry、admission、stop 理由、raw 來源與 trace MUST 照舊保存。不符合任一條件時 SHALL 維持原阻擋與原訊息。此例外 MUST 在訊息產生前由 typed disposition 決定，MUST NOT 事後按 code／root／handles／文字刪訊息。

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

#### Scenario: 已辨識角撐圖塊內的連接材線
- **WHEN** y29第一層 `JIB40-2` 圖塊的兩支角撐都成為正式角撐並唯一連接，中央 4 條 600 mm 水平線配出的 4 個可能本體都只因 `zero_finite_relationships` 停止，且不與兩支角撐共用 raw 來源線
- **THEN** 系統 MUST NOT 對這 4 個可能本體產生 `CORNER_BRACE_ADMISSION_STOPPED`，也 MUST NOT 因它們阻擋完成
- **AND** 系統 SHALL 為該圖塊產生一則 warning 提醒，說明 4 條線未辨識為角撐並已略過
- **AND** 兩支角撐的位置、長度、連接，以及 4 個可能本體的 admission 理由與 trace MUST 與修正前相同

#### Scenario: 圖塊內角撐失敗時照舊阻擋
- **WHEN** 同一圖塊的某個 admitted 本體未成為正式角撐、relationship 非 hard-valid、沒有唯一正式連接，或該 root 另有阻擋中的 disposition
- **THEN** 該 root 所有停止的可能本體 SHALL 維持原阻擋與原 `CORNER_BRACE_ADMISSION_STOPPED`，不產生略過提醒

#### Scenario: 停止原因不只是找不到關係
- **WHEN** 圖塊內的可能本體停止原因為 `multiple_finite_relationships`、長細比、延伸或可見長度不足
- **THEN** 系統 SHALL 維持原阻擋與原訊息

#### Scenario: 與角撐共用來源線
- **WHEN** 停止的可能本體使用的任一 raw 來源線也被同 root 的 admitted 本體使用
- **THEN** 系統 SHALL 維持原阻擋與原訊息

#### Scenario: 非圖塊散線照舊阻擋
- **WHEN** 角撐圖層上的散線（不屬頂層 INSERT）配出的可能本體因 `zero_finite_relationships` 停止
- **THEN** 系統 SHALL 維持原阻擋與原訊息，即使附近有其他正式角撐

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
