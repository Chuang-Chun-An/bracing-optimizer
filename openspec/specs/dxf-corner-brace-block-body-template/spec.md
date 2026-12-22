# dxf-corner-brace-block-body-template Specification

## 閱讀導航

- **P0／現在必讀**：T1／T2／T8 的完整本體集合與獨立性；T5／T7 的失敗分流及誤差界限。
- **P1／實作前閱讀**：T3／T4 的每實例來源、原子重綁與 cuts；人工、Review、Resume 讀 T6。
- **P2／需要時再讀**：[有限支持核心](../dxf-corner-brace-canonical-finite-support-core/spec.md)、[分組選擇](../dxf-corner-brace-body-group-selection/spec.md)；歷史設計與實測見[已封存設計](../../changes/archive/2026-12-05-reuse-corner-brace-block-body-templates/design.md)。

## Purpose

定義同一次辨識中，同一份 CAD 圖塊的第一個合格實例建立角撐本體模板，其他合格實例沿用其局部幾何，同時各自保留原始有限來源、權限與當地工程連接。此能力明確區分允許差異的本體量測、不可共用的來源授權，以及效能與正確性驗收。

## Requirements

### Requirement: T1 模板僅可共用同一次操作內已證明相同的圖塊內容

本能力 SHALL 屬 DXF recognition policy 與 operation-local Implementation Detail，不改 Solver。資格 MUST 依同一次操作的實際 document／definition／完整內容、原 leaf 身分、有效 style／visibility、實例 path／transform、fingerprint 及政策依賴證明，不以名稱、型號、同 handle、近似外觀或兩個未知值判定相同。

本版 SHALL 支援已完整證明的一組或多組本體集合，不假定一個 INSERT 只有一支。仍限完整頂層 LINE 圖塊、有限 XY 平移及標準 Z 旋轉；x/y/z scale 各嚴格等於正 1.0，extrusion 為 (0,0,1)。Nested／clipping／array／reflection／scale／未知來源、散線及 composite SHALL 保持原完整路徑。不得跨 root、role／usage、elevation owner／status、authority 或 activity 合併來源、共用 scope 或完整 audit。

同內容的建立者 SHALL 依原檔固定遍歷順序取第一個通過 T2／T7／T8 完整資格者，保存來源與 generation；不得按 Y05 handles 名單挑選。排序改變可能改變建立者，須依 T7 逐筆驗收。每個套用實例 MUST 重新取得自己的完整來源幾何證據與當次採用保護；普通保存／確認／protected標籤本身不改模板幾何資格。Protected／pending／excluded／unknown與人工target仍不得借用首支權限；實際來源不足、決策不同或排除時分別依當次來源／manual replay／activity處理，不能生成無權formal。

#### Scenario: 同名但內容不同
- **WHEN** 圖塊名稱相同但定義、leaf／幾何／有效樣式、可見性或當次內容已改變
- **THEN** 系統 MUST 不命中舊模板，SHALL 回原完整流程或為新內容重新建立合格模板

#### Scenario: 同圖塊但某支被人工保護
- **WHEN** 其他實例已有模板，而目前實例涉及人工 target、排除、高程待確認或未知 authority
- **THEN** 系統 MUST 保留目前實例的真實來源與採用保護，不借用第一支proof；來源幾何及T2／T7／T8完整資格相同時使用相同最佳化規則，真實人工選擇另行唯一重播，不因protected標籤切回舊辨識

#### Scenario: 圖塊有兩個來源單位或未支援變換
- **WHEN** 完整分組有兩支角撐，或分組／獨立性未證明，或實例有 nested／reflection／scale／clipping
- **THEN** 兩組均有完整本體／獨立性／誤差及來源資格時 SHALL 保存兩組；未證明或不支援變換時 SHALL 保持完整流程，MUST NOT 強留一支

### Requirement: T2 模板必須由第一個完整合格本體建立

首次完整分析 SHALL 保存所有合法 geometry bodies、未 admitted 假設、來源及未歸屬部分，先證明圖塊內全部本體組，再決定可重用集合。不得以「只有一個當地 admitted／retained winner」證明只有一支本體；也不得把第一處零關係的另一套獨立有限支持收為成功組的落選解釋。

上述清冊／分組完整性 SHALL 為模板專用的額外資格，MUST NOT回寫一般principal分組、G2排名、admission或disposition。一般分組已知缺口與「端板線拼出假設／真正第二支角撐」的新區分規則不在本次範圍；本次只保證無完整證明者不得發布新的省略集合，不宣稱已修復一般缺口。

發布集合 SHALL 同時具備：完整單位清冊、每組一個可靠本體、完整 leaf／有限區間對應、T8 的跨組獨立性與 T7 的誤差資格。首次本體／來源完整分析與適用的 Terminal／Ownership MUST 執行；不新增端板輪廓必須 proved 的工程 gate。完整辨識中 G2 的 admission 後雙分數排名保持，但其 unique winner 本身不是跨位置本體證明。

某組當地沒有關係時，只有純本體證據已足以唯一確定該組、且不依賴外部關係排除其他本體，才 SHALL 保存它作為同集合的可靠本體。僅有候選、多解、未知來源或靠當地失敗排除替代本體者 MUST NOT 猜選或發布。不能得到完整可靠集合時，整 root 不發布部分模板，保留原完整處理及未解證據；後續實例仍可完整分析。

集合 SHALL 保存每組局部 midline／direction／width／有限範圍、selected leaf／區間、單位及未歸屬來源索引、完整清冊覆蓋與獨立性／誤差依據。原 raw WCS bits 不改寫；模板不保存首支的 live owner／scope proof、Waler／Strut／接點／高程結論。

幾何證明有效的建立者或某組晚期純當地連接失敗 SHALL 保留其 blocker，不撤銷仍有效集合。Definition／來源／分組／獨立性／本體或誤差證明失效則 MUST 撤回相依未提交輸出；corrupt evidence／依賴漂移依 T3／T5 abort。

#### Scenario: 第一個實例連接失敗
- **WHEN** 固定遍歷中的第一個實例尚無完整可靠本體集合，且不能以純本體證據唯一確定失敗組
- **THEN** 系統 SHALL 保存該實例的原 unresolved 結果，不將失敗本體發布為模板；下一個實例仍可完整辨識

#### Scenario: 成功建立模板
- **WHEN** 第一個合格實例完整通過原選擇與工程資格
- **THEN** 系統 SHALL 保存其局部本體及來源索引供本 operation 使用，並保持該實例自身的完整計算證據

#### Scenario: 建立者晚期連接失敗不污染有效本體
- **WHEN** 已發布集合的來源、全部單位／獨立性及本體證明仍有效，但建立者目前連接重驗失敗
- **THEN** SHALL 保留建立者錯誤；其他合格實例仍各自檢查當地關係，MUST NOT 借用其成功或失敗，也不得因這個失敗回頭完整辨識其他實例。

#### Scenario: 第一處只有A能連接仍保存可靠B
- **WHEN** 完整清冊已證明A與B兩組、本體與獨立性可靠，只有A通過當地連接，B有純本體唯一證據
- **THEN** SHALL保存A與B於同一完整集合及B的當地阻擋；下一處可分別得到A失敗／B成功，不將B標為A的落選者。

#### Scenario: 當地唯一winner不足以排除另一支
- **WHEN** 兩套不重疊本體由細節線相接，第一處只有A admitted，而完整清冊還有可能合法的B
- **THEN** MUST NOT發布只含A的完整模板；可證明全部組則保存完整集合，否則拒絕新重用、保持目前完整路徑及其全部實際證據，不用原principal結果補模板證明。
- **AND** 本次 SHALL 不因該資格拒絕改寫一般分組／落選／阻擋處置，也不把此控制列為一般缺口已修復。

#### Scenario: 主體可辨識但附屬候選尚未完整解釋
- **WHEN** 目前完整辨識可選出主體，但其他支持組合仍無可靠的同本體、附屬或永久不合格證明
- **THEN** SHALL 不發布新的省略集合，保留目前完整辨識的本體／來源／Ownership／diagnostics；不能因視覺上像端板直接排除，也不要求一般辨識先通過模板guard。

### Requirement: T3 每個實例必須建立並完整檢核自己的有限來源一次

每個 INSERT SHALL 由當次 Importer rows 建立自己的 raw／physical supports／atomic coverage／style 投影，第一次使用前獨立完整 audit 一次。驗證 MUST 覆蓋全部 raw membership、exact union／任何正 gap、直接近似代表與選擇、atomic coverage、原 bits／方向／ordering／lineage、resolved style、root／scope 及 owner，不只驗 selected Body 或 producer 自報摘要。

同 root、相同實際 immutable 引用及依賴的後續 consumer SHALL 重用這份完整檢核，不再次完整建立投影。每次仍 MUST 驗 active operation／fingerprint／context／elevation／authority／activity／依賴，以及逐組 selected IDs／實際有限區間／carrier／cut witness。T8 保留當地 Terminal cuts；只有重型 graph／contour／outline／Ownership 可明示未執行，不能為舊 consumer 形狀捏造 proved 或搬用首支 witness。

跨 root MUST NOT 共用 supports／coverage／完整 audit／scope／權限。來源、變換捨入、有限 gap 及覆蓋以該實例原 WCS binary64 為準；數值或拓樸邊界使集合／獨立性不能唯一重綁時依 T5 作資格 miss。Corrupt bits、foreign owner、未知證據型別、依賴漂移或非預期 exception SHALL 停止 staged 採用，close／abort MUST 釋放當次引用。

#### Scenario: 同一實例被多個 consumer 使用
- **WHEN** 輸入 bundle／context 的實際 immutable 引用及所有 live 依賴保持相同
- **THEN** 系統 SHALL 只重用當次已完整檢核的 root 事實；後續不得完整重建該投影，逐 Body 與當下授權仍檢查

#### Scenario: 平移令第一支的極小 gap 捨入成零
- **WHEN** 同一局部圖塊的端點為 50 與 `nextafter(50,+inf)`，第一支在大平移後端點同值，而第二支仍有正 gap
- **THEN** 第二支 SHALL 依自己的原 WCS 支持保留該 gap，不得搬用第一支的連續支持或計入 gap 長度

#### Scenario: 檢核失敗或 foreign owner
- **WHEN** 原始 bits、coverage、representative、context、operation、fingerprint 或依賴不符
- **THEN** 系統 MUST 拒絕該共享檢核；corrupt evidence／非預期錯誤 SHALL 沿 staged failure 保護既有 live state，不回傳成功或默認有效

#### Scenario: 端部未執行仍有完整本體來源
- **WHEN** 合格 T8 實例保留當地 Terminal cuts 與原 raw facts，但未執行重型 graph／Ownership
- **THEN** SHALL 依本體來源與 live scope 驗證採用資格；未執行端部狀態不得當成零端板、端板已證明或來源缺失。

### Requirement: T4 後續實例只重用本體幾何並重新綁定來源

後續 INSERT SHALL 只重用合格集合各組的局部本體量測及來源索引，省略完整 seeds／windows／pairs／Bodies 搜尋與排名；建立者仍完整列舉，未取得新集合資格者維持目前辨識路徑，25.0 mm validity／maximality 算法不改。新T8資格miss本身不關閉既有可用本體模板；目前路徑需要完整列舉時仍完整執行，不為回退額外強制重建已有合法本體。

每個組與未歸屬來源 SHALL 依實際 leaf／instance path／原有限區間完整唯一重綁，建立自己的 sources、tracks、Body identities 及本體／單位對應。不能只綁第一個成功組、用首支 handle／source ID 或 nearest／ordinal 猜配。Sources 數量可以因實際 WCS 投影不同而改變，但所有 selected witnesses、原 gap、coverage、source role 與獨立性證據 MUST 保持可查；不得把模板 midline／extent 當 raw 支持。

集合只有全部組均完成 T1–T3／T7／T8 當地適用性檢查後才 SHALL 原子採用。一組不能重綁、出現未知本體／未歸屬獨立來源或獨立性不能保守重驗時，整集合不得採用，依 T5 完整處理 root 一次；本版不混用部分模板與部分完整識別。

每組 MUST 保留原 finite adapter、Terminal cuts／carrier witnesses、boundary ordering、工程線選項與候選點身分及 source catalogue。重型調查省略不授權刪掉這些資料，不另加 0.5／12 mm 誤差。

#### Scenario: 相同圖塊但 supports 數量不同
- **WHEN** 第一支有 29 supports、後續實例有 32 supports，且其 selected leaf／有限區間仍可唯一證明
- **THEN** 系統 SHALL 保留後續實例的 32 supports 與來源圖，只重用本體幾何；MUST NOT 複製第一支的 29-support bundle

#### Scenario: 原始來源未唯一對應
- **WHEN** 模板 selected 支持無法由目前實例的完整 leaf 路徑與有限來源唯一證明
- **THEN** 系統 SHALL 撤銷該實例模板結果並完整辨識，不借用第一支 witness 或猜配人工 target

#### Scenario: 兩組必須原子重綁
- **WHEN** 同內容集合含A與B，但目前實例只有A能唯一綁回來源
- **THEN** 整個集合 SHALL 不採用，完整辨識該root一次；不得只保留A或混用部分模板與完整結果。

### Requirement: T5 每支必須重新通過當地工程檢查並有單次完整 fallback

每個已適用組 SHALL 使用自己的實際 finite intervals，在模板 body frame 下重新列舉當地 Waler／Strut identities、交點、D、actual visible union、slenderness、每端 extension、高程及正式 connection。必須恰一組有限關係、250 mm < width <=600 mm、slenderness >=3、各端 extension <=600 mm、任一側 visible union >0.5×(D−600 mm)；等號與所有既有 hard gates 保持，誤差預算不得放寬工程 gate。

單次完整 fallback SHALL 僅用於集合尚未適用的正常 miss：無合格集合、分組／獨立性／誤差資格不足、未支援變換、leaf／有限區間不能唯一對回或 selected window 完整 endpoint spread >25.0 mm。清除未採用暫存後，沿同一統一核心完整辨識一次，保留原root／constituents與仍有效的支持／audit。模板miss不能切到舊算法；scope缺項依scope R5處理，不偽造共同owner。

此處「完整」SHALL 指統一核心的目前完整辨識與完整後段，包含其既有合格本體模板能力；不強制切到禁用既有模板的完整builder oracle，也不混用部分新集合與部分完整結果。新省略資格不足 SHALL 只記正常miss，不改一般分組、winner、Ownership輸入或新增工程blocker。真正來源損壞仍依下文abort，不能以正常miss掩蓋。

全部來源／本體／集合資格成立後，某組零／多關係、visible-length、slenderness、extension、高程或晚期連接失敗 SHALL 保留該本體、真實 stop facts、owner／handles 與 blocking unresolved；MUST NOT 完整重搜、換模板、改試次名或撤掉其他獨立組。當地失敗不是新模板資格 miss。明確使用者修補／重新辨識入口保持。

Corrupt provenance、偽造／foreign owner、raw bits／實際引用不符、政策依賴漂移或非預期錯誤 MUST abort staged 採用並保護 live state，不包成正常 miss、當地 unresolved 或成功 fallback。

#### Scenario: 同圖塊放在不同圍令旁
- **WHEN** 模板適用且目前實例位於其他 Waler／Strut 位置
- **THEN** SHALL 重新取得當地唯一關係與交點，不沿用第一支的接點、D、formal ID 或高程。

#### Scenario: 套用本體被當地 gate 阻擋
- **WHEN** 本體與來源已適用，但當地 admission 或正式連接不能成立
- **THEN** SHALL 保留本體與具體 blocking 原因，不執行完整 root builder，不改選另一個本體；原修補及明確重新辨識入口保持可用。

#### Scenario: 當地 supporting window 無效
- **WHEN** 來源重綁時 selected window 的完整 endpoint spread 大於 25.0 mm
- **THEN** SHALL 視為模板來源適用性不成立並完整辨識一次；不得以模板幾何或誤差預算放寬 25 mm。

#### Scenario: 多關係與後段關係變動
- **WHEN** 適用本體目前有零／多關係，或後段 current relationship 已不同於 admission 的唯一關係
- **THEN** SHALL 保留實際當地錯誤與未解本體；完整重算次數不得因此增加，也不得採用舊接點。

#### Scenario: 來源正確性錯誤
- **WHEN** 檢核發現來源損壞、foreign operation 或非預期程式錯誤
- **THEN** SHALL 停止 staged 採用並保留 live state，不以完整路徑成功掩蓋。

#### Scenario: 新省略資格不足仍保留既有辨識
- **WHEN** 同圖塊已有目前可用本體模板，但新完整清冊／獨立性證明不足
- **THEN** SHALL 拒絕新省略、保留既有可用本體重用並執行目前完整後段；一般選擇、來源、正式結果及diagnostics須與停用新省略時相同，不因資格失敗撤銷原formal。

### Requirement: T6 候選紀錄與人工資料必須如實保留當次語意

模板 SHALL 如實記錄完整組清冊、每組可靠本體及建立來源／generation、各組 definition leaf／有限區間索引、首次獨立性／誤差依據、當地重綁／cuts／admission／relationship 及每組停止原因。後續重型 graph／contour／outline／Ownership SHALL 明示未執行；不能標為重新 proved、假 contour=0、當地已計算無衝突，亦不能複製首支 Ownership 狀態或 suppression。

完整建立者及完整 fallback SHALL 保存全部 geometry／admission／分組／排名／Ownership／disposition ledger。成功套用者只記實際綁定與實際計算證據，不捏造未列舉 RailTracks／pairs／Bodies、舊假設落選或不存在；本體組保留不等於已形成 formal。每個失敗組仍 MUST 有來源與阻擋，不得藉成功組隱藏。

各 root／組的工程 identity、diagnostic owner／handles／相對 ordering、cuts／boundary 選項及 source catalogue MUST 正確。兩個同 INSERT 的合法獨立組不得僅因共用 handle 誤報多模型衝突，但只能以當次完整單位證明及唯一候選對應排除此誤報，不全面放行某 recognition_method 或任意同 handle 多模型。

Manual／protected／pending／excluded、reference-template、body selection、adopted geometry、高程 value／status、confirmation、fingerprint 及 Resume／Recovery 契約 MUST 保持。無唯一原來源／角色／工程關係映射時保留原資料 requires-review，不猜配。私有模板／集合／live proof／tokens 不進 serializer、不新增 schema／persistent alias／cross-operation cache；既有 debug detail 只輸出可查摘要。

#### Scenario: 模板實例沒有重算舊候選
- **WHEN** 某實例成功使用一個模板 Body，舊完整流程曾列出多個 hypotheses
- **THEN** 系統 SHALL 如實記錄本次模板 Body 與計算範圍，不捏造舊候選、停止原因或「皆已排除」的證明

#### Scenario: 舊人工 target 不可唯一續接
- **WHEN** 舊 Body／track identity 無法依當次原來源與工程關係唯一對回
- **THEN** 系統 SHALL 保留原人工資料及 requires-review，MUST NOT 以模板來源、最近點或 CB 顯示編號猜配

#### Scenario: 未執行不等於端板已證明
- **WHEN** T8 實例沿用本體，並成功或失敗完成當地連接檢查
- **THEN** SHALL 明示端部辨識未執行，保留自己的 owner／handles／來源與關係；不得產生假的 Ownership proved 或假計算數量。

#### Scenario: 同INSERT的兩個已證明組不誤報多模型
- **WHEN** 兩個候選各唯一對應同operation已證明的不同單位，且目前來源與權限皆有效
- **THEN** 來源檢查 SHALL 接受這兩個獨立工程模型；相同handle但沒有上述證明者仍依原衝突檢查，不按recognition_method全面豁免。

### Requirement: T7 幾何差異與完整效能必須分開驗收

誤差界限 SHALL 保持：width 絕對差、midline 無限支持軸橫向偏移、同角色接點 Euclidean 位移及 Waler–Strut 長度絕對差各 <=0.5 mm，本體有限 midline 長度差 <=12.0 mm，等號包含，上方一個可表示值拒絕。不得混淆縱向範圍長度與橫向偏移，不作 union／gap／target mapping 或 Solver tolerance。

建立模板時 MUST 在完整幾何清冊上提供可檢查的保守誤差資格，涵蓋同組可能合法的替代解釋與 selected 來源，不能只比當地 winner／width spread 或忽略未 admitted 假設。接點及 D 的界限若依賴當地 Waler／Strut，須於採用前由已保存摘要及實際待採用的對應有限關係作保守界限重驗；無法證明即正常資格 miss，不發布／採用。已取得本體／來源資格但零／多當地關係本身依T5停止，不得用接點無解偽裝資格miss以重找本體。不得逐次完整列舉、重排或重做 Ownership 才判斷自己可省略。語料偶然通過或已有模板不構成未知案例的誤差證明。

已知兩端 12／24 mm 附屬短線的實際資格反例，其 width 差約0.555562 mm、同角色有限關係 span 差約0.555562 mm、橫向偏移約0.277781 mm、範圍長度差12 mm；即使來源重綁及兩路工程 gates 均通過，MUST 不以0.5 mm資格發布／採用該集合。不得加 epsilon、四捨五入、改排名或擴大預算使其合格。

Stage A SHALL 固定當前程式／資產／環境及全 World／Review baseline，保存完整 oracle 與模板隔離預期。逐 root／組依來源及 Waler／Strut 工程身分核對；Y05 正常語料 MUST 保持76支 formal與關係，其他語料以新固定 baseline 為準，不把歷史數量硬編碼為資格。對既有成功模板未改選者，幾何／cuts／選項／關係保持；資格縮減導致完整路徑差異須另列來源與理由，對當前 baseline 及同次完整 oracle 均不得超既定界限，不能將兩份0.5／12 mm預算相加。原 raw／人工／高程／真正 blocker 保護不享誤差例外。

只有明示未執行的重型調查欄位／直接摘要、私有 guard 及 T5 明訂停止政策可列入差異白名單；未變本體的工程線選項／candidate points／catalogue、diagnostics 全文／owner／handles／相對 ordering MUST 保持。不以排序全部輸出、刪 private／debug 或只比 formal 數取得通過。新增獨立本體／真 blocker 遺失、Ownership winner 改變或誤差超界 SHALL 阻止驗收；T5 連接失敗不重找的核准負例另外逐筆核對。

正常新資格miss SHALL 與停用新省略的目前完整路徑核對一般分組／排名、Body及admission、完整Ownership、formal／relationships、diagnostics與World／Review；除私有資格紀錄外保持相同。本體模板未被本次改動者不藉miss切換為不同oracle答案。18B0類來源可作此控制案例，但MUST NOT以handle或候選數作產品資格。舊67個後續實例分屬多個圖塊模板，57個隔離guard通過不是新版正式命中數；MUST另報當次建立者／模板類型／實例／miss及實際成本，不預填加速。

效能 SHALL 固定相同程式／DXF／assets／Python／OS／真實Tk環境，兩模式各1 warm-up及至少5組交錯 fresh-process 正常 DXF read→World／Review，profiling另跑。保存 wall、stage inclusive／self／calls、逐 root／組、source producer／audit、模板建立／命中／miss／停止、cuts及被省略函式數、完整輸出與hash。各階段包含關係不可重加，共用成本另列。歷史約25–26秒為受影響成本而非加速，不能與B1／B2或舊模板收益相加；無穩定正常完整wall證據保持 inconclusive。GUI／完整workflow失敗或並行程式變動不得算通過。

#### Scenario: Y05 已知最大差異
- **WHEN** 比對包括 `178D -> 18AE` 的核准 Y05 counterfactual
- **THEN** SHALL 記錄約 1299／1311 mm 的本體有限範圍差與約 0.460 mm 的正式長度差，分別依 12.0／0.5 mm 界限驗收，不宣稱全欄位相同

#### Scenario: 驗收界限等號與上界
- **WHEN** 任一工程幾何差恰 0.5 mm 或本體範圍長度差恰 12.0 mm，或其值為上方一個可表示值
- **THEN** 前者 SHALL 符合差異界限，後者 SHALL 停止該項驗收；來源／hard gates 即使差異較小仍須通過

#### Scenario: 隔離試算很快但完整流程未量測
- **WHEN** 使用免費正確圖或未計入來源重綁／live guards 的試算顯示節省時間
- **THEN** 報告 SHALL 明列為上限或局部模型，MUST NOT 宣稱正式全檔已加速或已由 116.9 秒降至 70 秒

#### Scenario: 本輪省略證據的窄範圍對帳
- **WHEN** 新舊控制組正常產生 Y05 76 支 formal，但 T8 實例少了端部完整調查資料
- **THEN** SHALL 依工程身分逐筆保持本體／關係／formal／來源及真正 diagnostics；只允許列明的調查欄位差異，不宣稱完整 World 全欄 exact。

#### Scenario: 短附屬線造成超過既有誤差
- **WHEN** 首次完整清冊呈現兩端12／24mm附屬短線的替代本體，套用與完整重算的width／有限關係長度差約0.555562mm
- **THEN** SHALL 在模板資格拒絕該集合並維持完整流程，即使兩路hard gates均成功、橫向偏移僅約0.277781mm及範圍差恰12mm，也不得提高0.5mm界限。

#### Scenario: 接點誤差不能由width單獨推論
- **WHEN** width差符合界限，但當地交會方向或有限範圍使接點／D的保守界限無法確認
- **THEN** SHALL 在集合採用前作資格miss，不宣稱width合格即保證全部工程誤差；不得為量誤差逐支重跑完整辨識。

同一版本、相同來源及有效設定／人工決策在初辨、重建、cached／disk Resume與排除還原回到同狀態時，SHALL另通過core R10的完整工程一致性。上述0.5／12 mm只限模板與完整oracle的既有總預算，MUST NOT作同輸入跨生命週期漂移的允許差異。不能因protected、保存紀錄或確認數量改變建立者／本體語意，也不能整體停用模板來規避相容性驗收。

#### Scenario: 保存不改模板答案
- **WHEN** 相同圖塊、來源、有效設定與決策經保存恢復，僅增加protected／confirmation／保存紀錄
- **THEN** SHALL保持相同模板適用與工程答案，逐Body／cuts／工程選項／candidate points／catalogue／正式關係／診斷及有效確認核對，不以小於0.5／12 mm宣稱跨生命週期變動可接受

### Requirement: T8 已證明獨立的完整本體集合只檢查當地連接

此為 automatic recognition policy 與 operation-local Implementation Detail。可省略重型分析的資格 MUST 同時包含 T1–T4／T7：完整單位清冊、每組可靠本體、完整當地來源／scope／audit／唯一重綁、跨組獨立性及誤差界限。單組也 MUST 排除未列的獨立本體；多組不是自動拒絕理由，單一 admitted winner 也不是充分證明。

首次獨立性證據 SHALL 覆蓋各組 selected 及同 rail finite continuation、Terminal cuts／carrier、可影響歸屬的 contours／outlines／支持反證、未歸屬來源與跨區 Body／RailTrack。必須證明沒有跨組非零共用支持／角色互斥、共板多宿主、包含／宿主依賴、循環或未決證據。只能用實際完整清冊與來源幾何證明，不以 body 數、無 diagnostics、當地關係成功或缺乏對方 admission 推論不存在依賴；不得切掉來源後各自宣告成功。

完整分離的 source regions、全部有限來源與 raw 索引唯一歸屬、區域分離／無跨 Track 依賴及完整候選對應可作保守充分證據；raw contact component、hull 分離或組名單獨都不充分。Hull只可在此作分區／依賴排除證據，不代替端板 polygon containment。第一版無法證明 connected／shared／未知部分時保留完整路徑，不把接觸或 gap 本身升格為必拆／必合工程規則。

合格後續實例 SHALL 整份綁定所有組，保留當地 cuts／有限 witness，省略完整 source graph、contour enumeration、outline anchoring與Ownership分解，再逐組通過T5。MUST 明示重型分析未執行，不複製任何首支 Ownership winner／宿主／suppression。當地內容、scope、style、變換、數值邊界及來源分區／獨立性仍須重驗；不能唯一確認時整root正常 miss，corrupt evidence則abort。

首次完整建立者、真正跨組依賴、未決分組／本體／誤差、無合格集合或T1不支援來源仍完整處理及保留原 blocker。不混用部分模板與部分完整辨識；不刪未歸屬線、不跨root共用source evidence或因body=0跳過未解來源。

完整性證明不足的來源 SHALL 可保守拒絕本例外，維持T5所定目前完整路徑；不要求本案先修一般分組缺口或新增端板假設分類規則。此不足不等於已發現真正第二支角撐，不得新增工程warning／blocker，也不得降低T1–T8資格來提高命中率。

#### Scenario: 合格單一圖塊直接連接
- **WHEN** 相同內容的後續 INSERT 完整符合 T1–T4 且當地連接 gates 成立
- **THEN** SHALL 直接沿用本體形成自己的 formal 與 relationship；該 root 的完整本體搜尋、graph／contour／outline／Ownership 重辨識呼叫次數 SHALL 為0；當地 Terminal cuts及其witness MUST仍執行及保留。

#### Scenario: 單一本體端板輪廓原本不唯一
- **WHEN** 第一個完整合格本體的端板輪廓為 unproved／ambiguous_terminal_contours，依原規則仍可成立
- **THEN** SHALL 不新增「端板必須 proved」資格；後續合格實例以模板適用與當地連接決定自己的結果，MUST NOT 複製該端板狀態當作當地計算。

#### Scenario: 多本體與跨組問題
- **WHEN** 同一 INSERT 有未證明獨立的多組、未決分組或真正跨組支持／端板問題
- **THEN** SHALL 不使用本例外，仍在完整來源上處理全部 active 本體及原 blocker，不能強制只留一支。

#### Scenario: 內容相同但當地正 gap 不同
- **WHEN** 相同圖塊經不同世界座標變換使實際 binary64 支持與 gap 狀態不同
- **THEN** SHALL 以自己的來源建立 coverage 及可見長度；MUST NOT 複製第一支 supports／連續性或用 0.5／12 mm 預算補 gap，適用性不成立依 T5 分類。

#### Scenario: 修補與新 operation
- **WHEN** 使用者修補圍令／支撐、來源排除／還原，或開始新的辨識 operation
- **THEN** SHALL 重新取得當次來源與工程關係，釋放舊模板／live references，不保留跨 operation 成功權限。

#### Scenario: 完整獨立組不需反覆共同Ownership
- **WHEN** 首次完整來源與所有可靠組已證明無跨組依賴，後續同內容／樣式／受支援變換及當地來源重綁均保持證據
- **THEN** SHALL 重用各組本體與獨立性依據，不重做共同Ownership；各組當地關係、cuts及live權限仍檢查。

#### Scenario: 共享端板反例沒有獨立分組證明
- **WHEN** 某來源能重現same_plate_multiple_hosts，但尚未通過完整獨立分組證明
- **THEN** SHALL維持完整處理及原blocker；MUST NOT將它當作合格模板，也不得據此宣稱所有已證明獨立組必須反覆共同重算。
