# dxf-double-waler-settings 差異規格

## 閱讀導航

- **P0 現在必讀（1 項）**：新增的「未解角撐關係不參與雙圍令配對評估」。
- **P1 實作前閱讀**：三條 MODIFIED Requirement 中提到「依『未解角撐關係不參與雙圍令配對評估』處理」的句子，以及改寫的 scenario。
- **P2 需要時再讀**：其餘文字與主規格相同，可以跳過。

## ADDED Requirements

### Requirement: 未解角撐關係不參與雙圍令配對評估

雙圍令配對的身分、權限、原組工程線、完成與共同計算資格評估 SHALL 只計入角撐的正式連接（使用者 2026-12-16 決策：配對最重要的是兩支條件一致、一支有構件相連一支沒有，構件是否真的接到某一支不是配對的判斷依據）。

尚未完成的角撐關係 MUST NOT 參與上述評估，包括：
- 目標圍令未知；
- 只能定位共同 root；
- 候選包含任一支或兩支；
- 本體未解；
- 正式連接未通過；
- 待確認的人工角撐修補。

這些角撐 MUST NOT 撤銷配對權限、使整組不可完成或不可共同計算，也 MUST NOT 讓兩支圍令顯示直接或伙伴連動 error。該角撐 SHALL 保留自身的錯誤；匯入 SHALL 由角撐自身的錯誤訊息與待確認修補阻擋，與附近有沒有雙圍令無關，MUST NOT 再經由雙圍令配對的完成資格阻擋。

角撐的正式連接 SHALL 照常參與評估，例如「已確定雙側均有正式關係」的判斷。支撐與斜撐的正式、pending 與未解關係 SHALL 維持既有規則。

#### Scenario: 不知道接哪支圍令的角撐

- **WHEN** 人工配對 W1／W2，附近有一支沒有正式連接、沒有修補紀錄、也沒有評估目標的角撐
- **THEN** 配對 SHALL 不被撤銷，也不被標為不可完成；該角撐 SHALL 保留自身的未連接錯誤

#### Scenario: 候選包含無連接側的角撐

- **WHEN** 原同源 W7／W8 中，未解角撐的候選包含 W8
- **THEN** W7／W8 的配對身分、原組工程線與共同計算資格 SHALL 不因該角撐改變

#### Scenario: 角撐修好後成為正式連接

- **WHEN** 上述角撐經修補後正式連接到 W7
- **THEN** 該正式連接 SHALL 依既有規則參與配對評估

## MODIFIED Requirements

### Requirement: 人工新增須選擇既有圍令並保留工程邊界

圍令頁 SHALL 提供「人工新增」，小視窗有第一／第二圍令可搜尋下拉選單、摘要、預設收合詳細資訊、「加入配對」與「取消」。可選目前已辨識、未排除、role=Waler、來源唯一的 root／child／現存 split 葉節點，包含兩個原未自動配對的獨立來源。任意文字、其他角色、同一實體、非法 reference、隱藏 parent、已排除或非唯一來源 SHALL 拒絕新增（A：來源 Blocking）。同 root 的不同 child subject MUST NOT 視為同一實體。搜尋 SHALL 自然排序，只過濾選項，不改已選對象或自動選首筆。

本 capability SHALL 統一採「允許失效設定」，不採僅材料例外的首次嚴格建立。新增另須無其他組占用、不是已確定雙側均有正式支撐／斜撐／角撐關係，且不依賴非法工程線或錯誤伙伴借權；跨來源兩支必須在撤回舊 pair 權限後各有獨立合法工程線，原同源雙 child 重建須符合本 spec 的完整來源權限要求（B：組合 Blocking）。非有限／退化幾何及缺來源支持不得當作一般待驗證放行。

A／B 成立後，長差 >5 mm、高程不同／未定、平行／方向不合、材料問題及不需借權即可獨立成立工程線的 pending 關係 SHALL 可作目前失效／待驗證（C）保存，加入與套用不得僅因 C 拒絕。不得補零、反轉軸、改材料或刪關係來放行。對跨來源 pair、改配第三支或無法完整重驗原 assembly／兩 child subjects 的 pair，pending 若使所需獨立或衍生工程線無法成立，仍屬 B，不能利用 C 繞過安全條件。

對完整原同源 auto assembly 的兩個 child subjects，若目前證據仍能確認 configured pair 與原組完全一致、兩支幾何／方向／長度資格成立、目前有效的關係證據能排除無連接側的正式支撐／斜撐／角撐關係及 pending 支撐／斜撐關係，則可確定只屬於有連接側的 blocking 關係 SHALL NOT 否定 pair 身分或撤回原組已證明的工程線。該 blocker MUST 使整組目前不可完成／不可共同計算，並依 Review presentation contract 對兩支顯示 error；不得將伙伴連動 error 說成無連接側自己的連接或工程線失效。未解角撐關係依「未解角撐關係不參與雙圍令配對評估」處理，不參與本段判斷。若 pending 支撐／斜撐的候選確實包含無連接側、無法以 subject-level 證據排除無連接側，或原 assembly proof 已不完整，仍 MUST fail closed，不得假定為零連接。正式引用未建立、target 尚未保存、空 forbidden points 或本次未執行某辨識階段 MUST NOT 單獨作為零連接證明。

設定存在 MUST NOT 等同可計算。Main 驗證及計算／新候選採用 SHALL 繼續檢查全部原共同資格：既有平行、同向、有效同高程、原始長差 `<=5.0 mm` 含等號、有效材料及關係等；兩支空材料仍依原 fallback，不一律視為失效。既有 Review 完成匯入的分區／高程、工程線、blocking 問題及確認 gate 不變；不能匯入時仍可 Pause 保存意圖，不能以單支求解代替無效共同組。

人工指定 SHALL 不以自動來源寬度 >=700 mm、同 parent、對稱或 <=50 mm 間隙為門檻，不改自動辨識規則、來源證據或 Solver。配對不保證有解。

#### Scenario: 兩個獨立來源與同 root 子構件均可選

- **WHEN** 兩支不同既有圍令來源完整唯一，分別是不同 root 或同 parent 不同 child，且 A／B 通過
- **THEN** SHALL 可加入人工意圖，不要求原自動 pair，不建立新構件或合併兩 child

#### Scenario: 不合法身分拒絕新增

- **WHEN** 任一欄為任意文字、非 Waler、同一實體、隱藏 parent、排除來源、缺失／歧義來源或非法 reference
- **THEN** SHALL 停用加入並定位原因，不改外層其他草稿或 live result

#### Scenario: 同樣工程問題在首次與後續採相同意圖契約

- **WHEN** A／B 通過但首次建立即有長差、高程、平行／方向或材料 C 問題，或提交後才出現相同問題
- **THEN** SHALL 保留／允許建立完整意圖，標示目前待驗證，不自動同步輸入；完整共同計算 gate SHALL 阻擋未通過資格者

#### Scenario: 長差邊界只影響共同資格

- **WHEN** A／B 通過而原始長差為 5.0 mm 或 5.001 mm
- **THEN** 兩者 SHALL 均可保存意圖，前者通過長差單項、後者須報共同資格問題，不先取整

#### Scenario: 雙側正式關係或非法借權不能建立

- **WHEN** 兩支已確定均有正式關係，或跨來源一支只能沿用先前伙伴的 paired_face／paired_axis
- **THEN** SHALL 作 B 拒絕新增，不以舊線可排料為由宣稱獨立工程線，不刪既有連接

#### Scenario: pending 的安全邊界

- **WHEN** 兩支獨立來源各有合法工程線但某關係 pending，或跨來源／改配 pair 必須借用不再適用的舊伙伴權限
- **THEN** 前者 SHALL 可保存 C 意圖且不可共同計算，後者 SHALL 拒絕新增；兩者均不得將 pending 當零連接來授權

#### Scenario: 原同源連接側 pending 不撤銷原組身分

- **WHEN** 原 auto assembly 的 W7／W8 仍由完整兩 child subjects 與合格幾何證明為同組，W7 有 blocking 支撐或斜撐關係，而 W8 沒有任何正式或 subject-level pending 關係
- **THEN** 系統 SHALL 保留 W7／W8 的 pair 身分與原組已證明的 W8 工程線，整組維持不可完成／不可共同計算，且 MUST NOT 報 W8 沒有合法工程線

#### Scenario: 無法排除無連接側時仍須失敗關閉

- **WHEN** pending 支撐／斜撐關係的候選包含 W8、證據只能定位共同 root 而無法排除 W8，或原 assembly／subjects proof 已改變
- **THEN** 系統 MUST NOT 宣稱 W8 為已證明的零連接側，並 SHALL 依既有 B／C 安全規則阻擋

### Requirement: 完整原同源雙圍令不得因連接側問題失去身分與工程線

此規則分類為 Engineering Hard Constraint 的證據邊界：原同源 pair 的身分與工程線 SHALL 由目前完整 auto assembly、兩個 child subjects、原 own face／axis、configured pair、source fingerprint、辨識政策與 operation context 證明；目前完成／計算資格 SHALL 另由連接及禁止點完整性判斷。

只屬於其中一個 subject 的支撐或斜撐 blocker MUST NOT 透過共同 parent handle 被視為另一個 subject 的直接關係，也 MUST NOT 單獨撤回完整原組已證明的 paired face／axis。系統不得因此建立 forbidden point、複製關係或把有連接側的關係移到無連接側。

未解角撐關係依「未解角撐關係不參與雙圍令配對評估」處理，不成為本規則的 blocker。關係證據 SHALL 沿用目前辨識政策的本體選擇與阻擋處置：成功單位的落選／前段停止假設只屬非阻擋調查紀錄，不得重新成為 pair pending、撤權或完成阻擋。支撐／斜撐仍未解的有效本體、未證明單位與真正跨組衝突 SHALL 保留既有阻擋；未解角撐只保留角撐自身的錯誤與匯入阻擋，不成為雙圍令阻擋；不能僅因同 root 另一支已成功就全部忽略。若已啟用的模板政策允許本體有效而未執行 Terminal／Ownership，系統 SHALL 使用目前當地關係及來源檢核，不以未執行狀態自動製造 blocker，也不把它當成有效零連接 proof。模板本體的當地連接真正失敗時，仍 SHALL 依目前可追溯 target／候選範圍處理，不複製模板建立者的關係。

#### Scenario: 連接側有錯誤而無連接側維持空關係

- **WHEN** W7 的直接支撐或斜撐關係為 blocking error，W8 沒有正式或 subject-level pending 關係，且原組 proof 仍完整
- **THEN** W8 的真實關係 SHALL 保持空、原組工程線 SHALL 保留，W7／W8 pair 身分 SHALL 成立
- **AND** 兩支目前完成／共同計算資格 SHALL 因 W7 blocker 而失敗

#### Scenario: 修正連接側後整組恢復

- **WHEN** W7 的 blocking 關係經正式辨識或修補完成，且其餘共同資格均成立
- **THEN** 系統 SHALL 由目前事實重算並解除兩支的直接／伙伴連動 error，不要求重建原 pair 或更換 W8 工程線

#### Scenario: 解除或改配不得沿用原組例外

- **WHEN** 原 W7／W8 pair 被解除，或 W8 改與第三支 W9 配對
- **THEN** 原 assembly 提供的窄化規則與工程線 proof MUST NOT 自動移轉至新 pair，新 pair SHALL 依既有獨立／衍生權限規則重新證明

#### Scenario: 正常 Y05 不重現歷史角撐錯誤

- **WHEN** 目前正常 Y05 第三層已形成 76 支正式角撐及 76 筆正式連接，沒有相關角撐 blocker，且 W7／W8 原組證據及工程線均有效
- **THEN** 本 change MUST NOT 為 W7／W8 新增角撐 pending、伙伴 blocker 或工程線失效，SHALL 保留正式連接與工程線
- **AND** 其他來源的全案錯誤或尚未人工確認狀態仍依既有 gate 處理，不得因本 scenario 宣稱全案可匯入

#### Scenario: 成功單位的落選紀錄不造成 pair 失效

- **WHEN** 同來源單位的有效本體已成功，其他本體假設依目前結構化處置屬非阻擋落選，且沒有其他相關 blocker
- **THEN** 系統 SHALL 保留原調查紀錄，MUST NOT 把其停止原因重新投影為 W7／W8 的直接或伙伴阻擋，也不得因此撤回原組工程線

#### Scenario: 沒有正式 target 不代表無連接

- **WHEN** 有效未解支撐或斜撐只有共同 root 或缺少 child target，現有關係證據無法排除 W8
- **THEN** 系統 SHALL 保留範圍未解及既有阻擋，MUST NOT 因 W8 的正式引用為空而宣稱 W8 是已證明的無連接側

#### Scenario: 未解角撐不影響原組

- **WHEN** 有效未解角撐只有共同 root、缺少 child target，或其候選包含 W8
- **THEN** W7／W8 的 pair 身分、原組工程線與完成／共同計算資格 SHALL 不因該角撐改變；該角撐 SHALL 保留自身的未解錯誤

#### Scenario: 模板端部未執行與當地連接失敗分別處理

- **WHEN** 已啟用的辨識政策允許目前實例沿用有效模板本體，且本次未執行端部／Ownership
- **THEN** pair assessment SHALL 依本實例的來源與當地關係判斷，不得僅因端部未執行而新增 error 或證明零連接
- **AND** 若本實例當地連接確實失敗，SHALL 保留真正 blocker 並依 subject-level 範圍判斷，不沿用模板建立者的成功關係

### Requirement: 可靠判側不得與正式關係或零關係證明混用

系統 SHALL 允許目前可靠來源、原 assembly／兩 child 幾何及有限 Strut／Brace 本體提供接觸方向／child 側別，不要求使用者先完成分區調整或全部 CornerBrace 正式連接。本案 SHALL 沿用既有判側規則，不新增缺高程時的判側放寬；缺高程 MUST NOT 建立 From／To 或其他正式關係。新來源初始化的高程由普通設定在第一次 pair 評估前提供；缺高程判側政策另案檢討。尚未完成的候選處置 MUST NOT 單獨否定已可靠的側別事實；真正來源或幾何矛盾 SHALL 重新評估並保留診斷，不任選側別。

早期判側 MUST NOT 等同「另一支已證明無任何正式或 pending 關係」，亦不得授予正式衍生工程線權限。MUST NOT 僅憑側別建立 From／To、CornerBrace attachment、Candidate Point adoption、forbidden point、Project row 或 Solver input。正式連接及 grant SHALL 沿用主規格完整目前來源、原組、relationship scope、同高程及其他既有硬條件；跨來源／改配不得借用原組側別授權。

正式關係評估 SHALL 使用目前有效的本體處置及完整關係證據；成功 winner 對應的非阻擋 loser 保留為調查紀錄，不復活為 blocker。支撐／斜撐的真正未解 Body、unknown target、root-only 或候選可能涉入伙伴時 SHALL 保留原阻擋及 fail-closed 語意，不得因正式引用尚空或早期側別指向另一支就排除。未解角撐關係依「未解角撐關係不參與雙圍令配對評估」處理。

#### Scenario: 先有接觸側而角撐尚未完成
- **WHEN** 原雙圍令來源及兩 child 幾何可靠，有限 Strut／Brace 證據唯一指向 W7，而角撐正式關係尚未完成
- **THEN** SHALL 保留已證明的 W7 側別，不必等分區或全部角撐定案才辨認
- **AND** MUST NOT 因此宣稱 W8 零關係、建立正式連接或 grant，尚未成立的完成／共同計算資格不得放行

#### Scenario: 伙伴可能涉入仍保留問題
- **WHEN** 支撐或斜撐的有效未解候選包含 W8，或只有共同 root／未知 target 而無法排除 W8
- **THEN** SHALL 保留真正關係阻擋，不以其他 Strut／Brace 指向 W7 為由移除 W8 的必要檢核或授權

#### Scenario: 成功本體的處置不製造撤權往返
- **WHEN** 正常 Y05 的可靠本體已成立，其候選依現行政策最終為成功 winner／非阻擋 loser，且無真正相關 blocker
- **THEN** SHALL 使用該有效處置完成正式關係評估，不把處置尚未完成誤當成最終錯誤，先撤回 W8／W9 原組線再以相同事實恢復
- **AND** SHALL 保留原本體、調查紀錄與正式關係，不以預設成功或略過未解證據達成

#### Scenario: 真正側別矛盾不能沿用
- **WHEN** 當前來源、有限幾何或適用證據改變，使原側別不再可靠或出現矛盾
- **THEN** SHALL 重新判定／報錯，不保存舊側別當 authority；正式關係仍完整重驗
