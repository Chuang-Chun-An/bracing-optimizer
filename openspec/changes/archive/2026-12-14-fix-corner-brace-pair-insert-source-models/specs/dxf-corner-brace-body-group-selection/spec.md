## 閱讀導航

- **P0 現在必讀**：G3 中「來源檢查的合法多模型」與「未通過角撐准入的可能本體」兩段，以及最後三個 Scenario（中間有非角撐線、互相碰到、仍有未解衝突）。
- **P1 實作前閱讀**：G3 原有段落與 Scenario 未改，只為 MODIFIED 格式完整列出；確認新判定沒有放寬「共用端板」「落選線」等既有 Scenario。
- **可先跳過**：G1、G2、G4、G5 本案未改，不需要讀。

## MODIFIED Requirements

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
