# DXF 圍令配對設定

## 閱讀導航

- **P0 現在必讀**：「人工新增須選擇既有圍令並保留工程邊界」「完整原同源雙圍令不得因連接側問題失去身分與工程線」「配對衍生權限須綁定完整來源及目前操作」。
- **P1 實作前閱讀**：操作讀「每支圍令只能占用一組設定」「排除與移除」「清單與詳細資訊」「雙頁草稿」；角撐證據另讀 `dxf-corner-brace-body-group-selection` G4；紅字影響讀 `dxf-review-engineering-data-presentation`「雙圍令關聯錯誤須投影至兩支成員」；保存／續作讀「保存與恢復」及 design D5。
- **P2 需要時再讀**：planning-review 的現行程式證據；既有對稱辨識、Solver 搜尋與輸出細節可先跳過。

## Purpose

定義 DXF Review 如何由使用者選擇兩支既有圍令保存人工共用配置意圖，區分安全建立、來源占用與目前共同計算資格，並在排除、改配、來源恢復與保存時避免虛構工程權限、部分提交或遺失原始設定資料。

分類：人工意圖及新增 UI gate 為 Product contract；正式計算工程限制沿用既有 Engineering Hard Constraints；來源、保存、原子性為 Data contract，不新增 Solver Preference 或 Heuristic。

## Requirements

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

### Requirement: 每支圍令只能占用一組設定

系統 SHALL 從目前來源與完整設定衍生單一 occupancy projection，供列表、assessment、Workflow 最終草稿共用；UI 或 serializer MUST NOT 各自以 ID／handles 猜占用。serializer 只保留意圖／raw，parse 後重新 bind SHALL 使用同一 projection，不持久化 current occupancy 或 validity。

| projection 狀態 | 占用語意 |
| --- | --- |
| active | 兩支來源完整唯一且目前資格成立，占用兩支 |
| invalid_but_bound | 兩支來源仍完整唯一，但材料、高程、方向、長差、工程線或其他目前資格失效，仍占用兩支 |
| unresolved_reference | 任一端不能唯一解析，整組不占用任何目前實體，即使另一端仍唯一 |
| changed_content_requires_review | 保存舊意圖待重新建立，不占用 |
| excluded_auto | 只有普通自動排除意圖，不占用且不壓過 manual |
| draft_added | 僅在最終草稿占用兩支，不改 live |
| draft_removed | 僅在最終草稿釋放，不改 live |
| quarantined_conflict | 衝突、未知或損壞區塊不占用，不產生半組／自動 fallback 效果 |

各支最多一組。invalid_but_bound 的 A/B SHALL 阻止新增 A/C；先在草稿移除 A/B 後可依最終集合評估 A/C。A/B 與 B/A SHALL 相同，不重複或改來源類別。unresolved 記錄 SHALL 可按保存 pair key 顯示原來源及移除，不虛構 member；來源恢復後若衝突須 quarantine，不任選 winner。這是圍令契約，MUST NOT 改動既有支撐單端占用政策。

#### Scenario: 失效但完整綁定仍占用

- **WHEN** 已提交 A/B 兩來源仍唯一，但共同資格失效，使用者新增 A/C
- **THEN** SHALL 顯示 A 已與 B 設定且目前失效，拒絕新增；明確移除前不能靜默改配

#### Scenario: 草稿先移除失效組再改配

- **WHEN** 草稿移除 invalid_but_bound A/B，再新增 A/C 且新組 A／B 層成立
- **THEN** SHALL 在草稿允許，套用前重新 bind／重驗完整集合；live 至成功前不變

#### Scenario: 僅一端可解析也不猜占

- **WHEN** 保存 A/B 只有 A 可唯一識別，或兩端皆不能解析
- **THEN** SHALL 保留 unresolved_reference 紀錄但不占用任何目前 Waler，可依保存 key 移除

#### Scenario: unresolved 來源恢復產生衝突

- **WHEN** unresolved A/B 不占用期間已建立 A/C，之後 B 恢復而兩組都完整綁定
- **THEN** SHALL 保留兩份意圖並報衝突，不按來源、順序或曾經有效來選一組取得效果

#### Scenario: 序列化與顯示不另算占用

- **WHEN** 相同意圖 encode／parse 後以相同 source snapshot 重建
- **THEN** SHALL 產生相同 occupancy／partner，列表、Workflow 與新增 assessment 一致，serializer 不新增衍生占用欄位

### Requirement: 配對衍生權限須綁定完整來源及目前操作

原同源雙 child 的 paired_face／paired_axis SHALL 僅在目前 configured pair 與原證據的兩 subjects 完全一致、證據仍適用時授予。證明至少綁定原 auto assembly、真實 parent／usage、A／B subjects、evidence type、原 own face／axis、目前 terminal／side 或零關係證明、configured pair、manual／auto exclusion 狀態簽章、source fingerprint、current result／revision／operation context，以及相關辨識政策與容差。MUST NOT 只依同 root／handle、曾配過、metadata、W ID、鄰近或舊 authority 授權。

assessment SHALL 在 operation-local private projection 先撤回舊 pair 權限，再從目前來源與工程事實重驗；不修改 live result 或來源證據。設定意圖、G 號及 C 可保存 MUST NOT 自動產生權限。材料 C 若不破壞原證據可保留安全 own line，但仍不能共同計算。原權限不適用時 SHALL 撤銷借用，保留獨立真實權限／連接並明示問題，不把暫定來源軸當獨立正式線。

prepared-copy 提交 SHALL 在 publish 前重新核對 context，替換完整 result，不將舊 grant cache 帶到新伙伴。任何 failure／rollback SHALL 保持原 live 幾何、權限、引用、確認、revision 及 cache 不變。若資料不足需要新 Domain 權限、假 contact、工程容差或 joined owner 才能完成，SHALL 停止回報，不繞過。

#### Scenario: 同組排除與人工恢復

- **WHEN** 原 W1/W2 auto 被排除，之後人工重建同組且目前完整來源 proof 成立
- **THEN** 排除時 SHALL 撤回原 pair grant；重建時只恢復原證據允許的各自 own face／axis，不復活 auto、不複製真實連接

#### Scenario: 改配第三支不得殘留舊權限

- **WHEN** W1/W2 人工重建後再移除，接著新增 W1/W3
- **THEN** SHALL 先撤回 W2 相關 grant；W1／W3 只能依各自獨立工程線通過 B，若仍需 W2 權限則拒絕，不用 W2 的 face／axis／關係

#### Scenario: 再回原組也不能重用舊 token

- **WHEN** 其他占用已移除，再次人工選 W1/W2，但 source fingerprint、result、revision 或原 evidence 任一改變
- **THEN** SHALL 完整重驗；舊 token 或相同 handles 不足以重新授權

#### Scenario: assessment 與晚期失敗保持 live

- **WHEN** 只查看 assessment，或 private refresh 後／publish 前發生錯誤
- **THEN** SHALL 不修改原 live result、mutable owner 或 importer cache，不留下新 grant 或部分連接

### Requirement: 排除與移除須能以人工新增復原

自動列 SHALL 提供「排除自動配對」，人工列 SHALL 提供「移除人工配對」。解除僅移除共用意圖及其適用衍生權限，不刪兩支實體、材料、真實來源、獨立連接或成果。自動排除 SHALL 保存普通 source-pair 拒絕意圖，recognize／Pause／Resume／來源排除還原不自動配回。

移除 committed manual SHALL 留相同 pair 的普通 auto exclusion；尚未提交新增再移除 SHALL 只撤銷新增，保留 baseline 原拒絕，不新增 tombstone。復原 SHALL 透過人工新增同組；auto exclusion 不算占用、不擋 manual，不提供隱藏 accepted 或恢復自動來源捷徑。適用權限依本 spec 完整重驗。來源缺失人工記錄仍可按保存 key 移除。

#### Scenario: 排除後以人工新增同組

- **WHEN** 原 auto 已排除，人工選回相同 source pair 且 A／B 通過
- **THEN** SHALL 可建立 manual，C 問題明示待驗證，auto exclusion 保留且不覆蓋 manual

#### Scenario: committed manual 移除不自動復活

- **WHEN** 移除 committed manual 並套用，相同 auto pair 仍能被辨識
- **THEN** SHALL 保留普通 auto exclusion，UI 顯示「自動配對目前已排除，可人工新增同組重建」

#### Scenario: 草稿新增移除回到 baseline

- **WHEN** 草稿新增 pair 再移除，最終意圖與 baseline 完全相同
- **THEN** SHALL no-op，不增 revision、不新增排除、不改任何正式設定

### Requirement: 清單與詳細資訊須區別設定存在與共同配置資格

清單 SHALL 快速投影第一／第二圍令、origin、occupancy、status 與 partner，保留四欄使用者清單（來源欄區分自動／人工），不因列表 render 做全案重建。草稿標待套用，失效／unresolved／changed-content／quarantine 保留可定位摘要，不將 excluded auto 算成已設定。

狀態文字 SHALL 至少區分「已設定」「已設定但共同配置待驗證」「目前失效」「來源待確認」「未配對」「自動已排除」；不得用單一失效混淆無設定與不可算。移除 manual 後剩 auto exclusion SHALL 明示可人工重建。無選取時停用移除並提示。

詳細資訊 SHALL 預設收合，按需呈現 source subjects、長度／長差、高程、有效材料與設計解析、工程線 authority／原證據伙伴、三類真實連接及 pending、占用與各層原因。未知值明示未知，不當零／無連接。assessment 若快取 SHALL 綁 draft revision、source baseline、result revision／snapshot 及意圖簽章；套用 MUST 重算，不信任 UI 快取。

搜尋、選列、展開與收合 SHALL 唯讀，不改 live result、確認、選取、revision 或 dirty，不觸發 Solver。100／125／150% scaling 下按鈕、捲軸及 footer SHALL 可到達。

#### Scenario: 新增安全但目前不可算

- **WHEN** A／B 通過、僅有 C 的新設定在草稿或已套用
- **THEN** SHALL 顯示設定存在及共同配置待驗證、明確原因，不標可共同求解

#### Scenario: 部分來源或 changed-content

- **WHEN** 任一端 unresolved 或紀錄屬 changed-content requires_review
- **THEN** SHALL 顯示來源待確認、保存 pair key 與無占用狀態，不虛構伙伴 ID

#### Scenario: stale 詳細資訊不能授權套用

- **WHEN** 詳細資訊已快取後 result／source／revision 改變
- **THEN** SHALL 使 assessment cache 失效，套用重驗後才接受或拒絕，不採舊 UI 判定

### Requirement: 雙頁草稿須一次套用且失敗不改任一頁

支撐與圍令 SHALL 共用 revision、fingerprint、source／settings baseline 的完整 draft。小視窗加入只改外層，取消／X／Escape 不改外層其他草稿；外層取消丟棄兩頁，切頁不提交。套用 SHALL 從目前來源重算最終占用、A／B 及 D2 權限；C 可提交，保留既有失效設定不作新工程授權。

source stale、baseline／revision 改變、A／B 不成立或任一重建失敗 SHALL 兩頁皆不提交，保留 live、確認、Project、成果、dirty 與草稿；成功只 publish 一次。所有 mutable staged 資料須隔離，不能把 shallow copy 當完整隔離證明。最終 no-op 不增 revision。

#### Scenario: 兩頁變更但任一頁失敗

- **WHEN** 支撐有變更而圍令 source stale，或新權限重建後發生 late failure
- **THEN** SHALL 兩頁都不改 live，錯誤可見、草稿保留，不留下新權限或引用

#### Scenario: 只有 C 的圍令設定可提交

- **WHEN** 兩頁最終來源與安全條件成立，圍令仍有長差／高程／方向 C 問題
- **THEN** SHALL 原子提交意圖並顯示待驗證，不強制修正或禁止保存，不放寬原 import／計算 gates

### Requirement: 保存與恢復須綁定兩支來源且不保存有效判定

意圖 SHALL 保存兩支完整 source references，不保存 G、W ID、current occupancy／validity 或衍生 grant。Review v2 SHALL 以具名 owner 明確 parse／serialize 新 `double_waler_settings` 區塊（format_version 1、manual_pairs、excluded_auto_pairs），覆蓋有 result／無 result、其他 Review 修改、Pause／Complete outcome 及 recovery 路徑。缺區塊 SHALL 為空新設定，舊 suppression 繼續生效。Project schema 6、成果格式 1 維持；不得以 optional 推定泛用 unknown passthrough。

unknown version、corrupt entry 或完整綁定 A/B、A/C conflict SHALL 保留整個原 block 的 JSON 結構和值及明確診斷，不承諾 bytes／空白／鍵順序。不選 winner、不產生半組、不以 auto fallback 代替未知人工意圖；相關 block 的 pair grant／G 暫停。該 block 的所有圍令修改 SHALL 拒絕，其他 Review／僅支撐變更可在原 raw／baseline 完全保留時提交及 Save；MUST NOT 部分重寫 raw 或 Complete 時靜默丟失。序列化不得以格式清洗刪 raw entries；明確修復後才解除鎖寫。

same-fingerprint SHALL 重解兩端唯一來源，不依 W ID／近鄰猜配；unresolved 整組不占用，可按保存 key 移除。changed-content manual SHALL 只進 requires_review、無占用或工程效果；人工重建必須選目前兩支重過 A／B，同次明確處理舊待確認意圖。原 auto assembly recovery 仍沿既有兩 child 一對一證明，不改辨識政策。

Completed Project Open／Save SHALL 保留正式 rows、metadata 與歷史，不 recognition、pair refresh 或重建 G；外層 atomic save 失敗 SHALL 保留原檔。相容承諾 SHALL 明示「新 reader 可讀舊檔且新區塊可結構往返」，不保證舊程式進 Review 再存時保留新區塊。v2 安全性 SHALL 由 Task 5／Stop Gate B 的新 owner 測試證明；若無法證明，停止提出安全替代，不以 strict validation 當實作驗收。

#### Scenario: 有 result 及其他 Review 修改後仍保存新區塊

- **WHEN** 新 reader 載入合法新設定，辨識建立 result，再修改無關 Review 欄位並保存／續作
- **THEN** SHALL 完整保留意圖，新 owner 明確寫回，不因 debug-result 重建丟失

#### Scenario: unknown 或 corrupt 原樣保存且禁止部分覆寫

- **WHEN** 新設定為未知 format_version，或格式 1 的 entries 含損壞資料
- **THEN** SHALL 保留完整 JSON block、無 occupancy／pair effects，拒絕圍令修改及靜默完成；其他 Review 操作與原樣 Save 不得丟 raw

#### Scenario: 衝突資料沒有 winner

- **WHEN** A/B 與 A/C 都完整綁定而衝突
- **THEN** SHALL 保留全部原意圖與衝突原因，quarantine 整個 block，不產生任何半組或靠順序接受一組

#### Scenario: 舊資料與同來源 child

- **WHEN** 舊檔無新區塊，或新意圖含同 handles 不同 child 並重新編號後 same-fingerprint 續作
- **THEN** 前者 SHALL 不憑空建立 manual 且保留舊 suppression，後者 SHALL 仍綁原 subjects，不合併或依 W ID 搬移

#### Scenario: changed-content 不生效且不丟失

- **WHEN** compatible recovery 改 fingerprint 而帶有 manual 意圖
- **THEN** SHALL 保留 requires_review 紀錄，不取得 occupancy／G／grant；明確重新建立前不能宣稱仍有效

#### Scenario: Completed 保存與 atomic failure

- **WHEN** 只開啟／保存 Completed Project，或外層存檔在替換前後發生可回滾失敗
- **THEN** SHALL 不重辨識、不刷新 pair／G、不修改正式 rows 或歷史，metadata 結構保留；失敗依原交易保留舊正式檔

### Requirement: 首次初始化須以齊備設定評估雙圍令權限

全新 v2 Review 已具可靠構件及明確初始高程時，系統 SHALL 先完成本次普通分區與獨立高程設定，再以目前設定檢核雙圍令的關係與衍生工程線權限。MUST NOT 因初始化自身尚未完成普通設定而製造缺高程、撤回原組工程線，再以補回相同已知資料為由反覆完整檢核。

本條 MUST NOT 取消完整來源、兩 child subjects、原 own face／axis、同高程、configured pair、排除狀態、政策／容差、直接／伙伴 blocker、目前來源／設定／revision／operation 及 prepared-result freshness 的既有檢核。真正資料變更 SHALL 重新評估；沒有人工 settings MUST NOT 單獨成為省略 blocked auto pair 安全流程的理由，也不得只依舊 digest、顯示 ID 或空引用判定安全。

普通設定及該次權限投影 SHALL 在私有候選成功後一次發布。任何來源／設定過期、準備失敗或取消 SHALL 保留原 live settings、幾何、關係、權限、確認與 Current Project；不得留下半套 grant 或跨 operation proof。

#### Scenario: 正常 Y05 不經過人為撤權再恢復
- **WHEN** 新 Y05 的可靠初始資料及 0 mm 普通設定足以使 W7／W8 原組 proof 與當前關係成立
- **THEN** SHALL 從齊備設定評估並保留 W7 的自有工程線、W8 的原組衍生工程線，以及 76 支角撐與正式連接
- **AND** 不因尚未建立普通設定，或把成功本體尚待完成的處置誤作最終 blocker，而先撤權再補值／恢復；其他全案錯誤與確認 gate 保持

#### Scenario: W7 真實 blocker 不被初始值掩蓋
- **WHEN** 設定齊備，但 W7 有目前有效的直接角撐 blocker，W8 已由完整 subject-level proof 排除自身正式及 pending 關係
- **THEN** SHALL 保留原 pair 身分與 W8 原組工程線，W7 顯示直接問題、W8 顯示伙伴阻擋，整組不可完成／共同計算
- **AND** 候選包含 W8 或無法排除其關係時 SHALL 保留未解並依原規則失敗關閉，不因初始同區放行

#### Scenario: 設定或幾何真的改變必須重新檢核
- **WHEN** 首次準備後來源、幾何、完整證據的任一必要欄位、設定、高程、scope、authority、blocker 或 operation context 改變，包括可表示的 1 ULP 幾何變化
- **THEN** SHALL 撤銷過期 proof 並依目前資料重新檢核或拒絕發布，不能為減少次數沿用舊結果

#### Scenario: 取消與晚期失敗保持原狀
- **WHEN** 新設定已在候選中建立，但關係／權限準備或最後目前性檢核失敗、取消
- **THEN** SHALL 保留原 live Review 及 Project，不留下新分區或部分授權，重試不復用上次 operation token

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

### Requirement: 證據重用須保留完整依賴及交易目前性

本案 MUST NOT 減少或替換既有內部 signature／require_current 檢查；同一私有 operation 內的證據重用移至後續 change。後續若實作重用，系統 SHALL 僅對已證明隔離、固定且完整涵蓋實際依賴的證據重用檢查結果。完整 live baseline 與 prepared-result integrity／freshness SHALL 保持；重用 MUST NOT 降低對目前來源、設定、高程、scope、authority、blocker、政策／容差及待採用結果變更的偵測能力。

原組證據 SHALL 完整綁定真實 assembly、parent／usage、兩 child subjects、原 own axes／faces 及目前相關 terminal／side／relationship 證據。正式關係 scope SHALL 包含全部必要有效候選及未知／root-only／可能伙伴證據，不得只以既有引用、顯示 ID 或距離縮小。來源、本體、provenance 等資料是否必要 SHALL 依實際工程依賴判定，不因體積大而刪除。

必要輸入變動或不能證明固定時 SHALL 重新驗證／重建證據或拒絕採用。MUST NOT 以 top-level frozen、shallow copy、相同 token／ID／revision／物件 identity 或舊 digest 代替內容目前性；MUST NOT 跨 operation、Pause／Resume、abort／retry 或保存檔重用 proof。來源過期、取消或任何晚期失敗 SHALL 保持完整 live 狀態與 Current Project 不變。

#### Scenario: 本案保留既有完整檢查
- **WHEN** 同一 private operation 內多個內部步驟需要相同證據
- **THEN** 本案 SHALL 保留既有各步驟的完整檢查，不以共用內容、token、ID 或舊 digest 取代
- **AND** SHALL 仍驗證所屬 operation、適用依賴及發布前完整目前性，不建立可保存的 grant cache

#### Scenario: 無 revision 變動的內容修改仍被攔截
- **WHEN** 來源或 nested mutable evidence／settings 在準備後改變，即使 revision／token／ID 相同，或幾何僅改變可表示的 1 ULP
- **THEN** SHALL 使相關證據失效並重新檢核或拒絕發布，不得採用過期線、連接或權限

#### Scenario: 設定及範圍改變不能命中舊證據
- **WHEN** configured pair、排除意圖、人工修補、高程、政策／容差、authority、直接／伙伴 blocker 或 unknown-target scope 改變
- **THEN** SHALL 依目前完整依賴重新評估，不能只因兩個 Waler ID 未變沿用舊結果

#### Scenario: prepared result 與晚期失敗仍受保護
- **WHEN** prepared result 任一必要內容在檢核後改變，或提交前 live baseline 過期、取消或發生錯誤
- **THEN** SHALL 拒絕過期採用並保持 live 幾何、設定、關係、權限、確認、revision、owner/cache 及 Current Project，不留下半套結果
- **AND** 重試 SHALL 使用新 operation，不能復用舊 proof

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
