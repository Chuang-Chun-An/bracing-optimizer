# Block Body Template Delta

## 閱讀導航

- **P0 現在必讀**：T1 幾何資格與採用保護分開、T7 同輸入保存恢復一致。
- **P1 實作前閱讀**：T5 正常miss仍使用統一核心；主規格T2–T4／T6／T8的來源、獨立性與未執行語意不變。
- **P2 需要時再讀／可先跳過**：歷史效能及模板對完整oracle的數值案例；不把其誤差預算當生命週期漂移許可。

## MODIFIED Requirements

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
