# Spec Delta

## 閱讀導航

- **P0 現在必讀**：MODIFIED「人工新增須選擇既有圍令並保留工程邊界」中的原同源 pair pending 邊界，以及 ADDED「完整原同源雙圍令不得因連接側問題失去身分與工程線」。
- **P1 實作前／條件式閱讀**：若修改 permission／refresh，閱讀主規格「配對衍生權限須綁定完整來源及目前操作」；角撐證據讀本 delta 的正常 Y05、成功單位落選及模板當地失敗 scenarios，並讀主規格 `dxf-corner-brace-body-group-selection` G4；若修改列表，閱讀主規格「清單與詳細資訊須區別設定存在與共同配置資格」。
- **P2 可先跳過**：保存格式、雙頁草稿、人工跨來源配對與 unknown/corrupt quarantine；本 change 不修改這些契約。

## MODIFIED Requirements

### Requirement: 人工新增須選擇既有圍令並保留工程邊界

圍令頁 SHALL 提供「人工新增」，小視窗有第一／第二圍令可搜尋下拉選單、摘要、預設收合詳細資訊、「加入配對」與「取消」。可選目前已辨識、未排除、role=Waler、來源唯一的 root／child／現存 split 葉節點，包含兩個原未自動配對的獨立來源。任意文字、其他角色、同一實體、非法 reference、隱藏 parent、已排除或非唯一來源 SHALL 拒絕新增（A：來源 Blocking）。同 root 的不同 child subject MUST NOT 視為同一實體。搜尋 SHALL 自然排序，只過濾選項，不改已選對象或自動選首筆。

本 capability SHALL 統一採「允許失效設定」，不採僅材料例外的首次嚴格建立。新增另須無其他組占用、不是已確定雙側均有正式支撐／斜撐／角撐關係，且不依賴非法工程線或錯誤伙伴借權；跨來源兩支必須在撤回舊 pair 權限後各有獨立合法工程線，原同源雙 child 重建須符合本 spec 的完整來源權限要求（B：組合 Blocking）。非有限／退化幾何及缺來源支持不得當作一般待驗證放行。

A／B 成立後，長差 >5 mm、高程不同／未定、平行／方向不合、材料問題及不需借權即可獨立成立工程線的 pending 關係 SHALL 可作目前失效／待驗證（C）保存，加入與套用不得僅因 C 拒絕。不得補零、反轉軸、改材料或刪關係來放行。對跨來源 pair、改配第三支或無法完整重驗原 assembly／兩 child subjects 的 pair，pending 若使所需獨立或衍生工程線無法成立，仍屬 B，不能利用 C 繞過安全條件。

對完整原同源 auto assembly 的兩個 child subjects，若目前證據仍能確認 configured pair 與原組完全一致、兩支幾何／方向／長度資格成立、目前有效的關係證據能排除無連接側的正式或 pending 支撐／斜撐／角撐關係，則可確定只屬於有連接側的 blocking 關係 SHALL NOT 否定 pair 身分或撤回原組已證明的工程線。該 blocker MUST 使整組目前不可完成／不可共同計算，並依 Review presentation contract 對兩支顯示 error；不得將伙伴連動 error 說成無連接側自己的連接或工程線失效。若 pending 的候選確實包含無連接側、無法以 subject-level 證據排除無連接側，或原 assembly proof 已不完整，仍 MUST fail closed，不得假定為零連接。正式引用未建立、target 尚未保存、空 forbidden points 或本次未執行某辨識階段 MUST NOT 單獨作為零連接證明。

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

- **WHEN** 原 auto assembly 的 W7／W8 仍由完整兩 child subjects 與合格幾何證明為同組，W7 有 blocking 角撐關係，而 W8 沒有任何正式或 subject-level pending 關係
- **THEN** 系統 SHALL 保留 W7／W8 的 pair 身分與原組已證明的 W8 工程線，整組維持不可完成／不可共同計算，且 MUST NOT 報 W8 沒有合法工程線

#### Scenario: 無法排除無連接側時仍須失敗關閉

- **WHEN** pending 關係的候選包含 W8、證據只能定位共同 root 而無法排除 W8，或原 assembly／subjects proof 已改變
- **THEN** 系統 MUST NOT 宣稱 W8 為已證明的零連接側，並 SHALL 依既有 B／C 安全規則阻擋

## ADDED Requirements

### Requirement: 完整原同源雙圍令不得因連接側問題失去身分與工程線

此規則分類為 Engineering Hard Constraint 的證據邊界：原同源 pair 的身分與工程線 SHALL 由目前完整 auto assembly、兩個 child subjects、原 own face／axis、configured pair、source fingerprint、辨識政策與 operation context 證明；目前完成／計算資格 SHALL 另由連接及禁止點完整性判斷。

只屬於其中一個 subject 的支撐、斜撐或角撐 blocker MUST NOT 透過共同 parent handle 被視為另一個 subject 的直接關係，也 MUST NOT 單獨撤回完整原組已證明的 paired face／axis。系統不得因此建立 forbidden point、複製關係或把有連接側的關係移到無連接側。

關係證據 SHALL 沿用目前辨識政策的本體選擇與阻擋處置：成功單位的落選／前段停止假設只屬非阻擋調查紀錄，不得重新成為 pair pending、撤權或完成阻擋。仍未解的有效本體、未證明單位與真正跨組衝突 SHALL 保留既有阻擋；不能僅因同 root 另一支已成功就全部忽略。若已啟用的模板政策允許本體有效而未執行 Terminal／Ownership，系統 SHALL 使用目前當地關係及來源檢核，不以未執行狀態自動製造 blocker，也不把它當成有效零連接 proof。模板本體的當地連接真正失敗時，仍 SHALL 依目前可追溯 target／候選範圍處理，不複製模板建立者的關係。

#### Scenario: 連接側有錯誤而無連接側維持空關係

- **WHEN** W7 的直接角撐關係為 blocking error，W8 沒有正式或 subject-level pending 關係，且原組 proof 仍完整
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

- **WHEN** 有效未解角撐只有共同 root 或缺少 child target，現有關係證據無法排除 W8
- **THEN** 系統 SHALL 保留範圍未解及既有阻擋，MUST NOT 因 W8 的正式引用為空而宣稱 W8 是已證明的無連接側

#### Scenario: 模板端部未執行與當地連接失敗分別處理

- **WHEN** 已啟用的辨識政策允許目前實例沿用有效模板本體，且本次未執行端部／Ownership
- **THEN** pair assessment SHALL 依本實例的來源與當地關係判斷，不得僅因端部未執行而新增 error 或證明零連接
- **AND** 若本實例當地連接確實失敗，SHALL 保留真正 blocker 並依 subject-level 範圍判斷，不沿用模板建立者的成功關係
