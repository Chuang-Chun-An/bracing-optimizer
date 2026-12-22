# Finite Support Core Delta

## 閱讀導航

- **P0 現在必讀**：R1／R2 分開完整來源與去重、R8 全入口與退役、R10 生命週期一致性。
- **P1 實作前閱讀**：R9 含 CB1／Y05 第一層逐來源驗收；搭配 scope R2／R5、visible R1／R2，未修改的主規格 R3–R7 為共同幾何與工程規則。
- **P2 需要時再讀／可先跳過**：歷史 canonical／legacy oracle 與效能資料；不以它們授權當前 runtime 雙軌。

- **情境追溯**：既有 Scenario 標題保留供驗收對照；涉及 legacy／歷史 Gate 的預期行為已更新為本案統一核心規則，不再授權舊 runtime。

## RENAMED Requirements

- FROM: `### Requirement: R8 新核心不得進入正式recognition或改持久輸出`
- TO: `### Requirement: R8 所有正式角撐入口必須共用有限支持核心`

- FROM: `### Requirement: R9 驗收必須分開核心oracle與正式legacy reference`
- TO: `### Requirement: R9 核心與既有來源遷移必須逐項驗收`

## MODIFIED Requirements

### Requirement: R1 核心只能消費完整同scope proof且資料限當次root

核心 SHALL 消費與當次實際 raw sources／leaf／有限 coverage 完整對應的來源幾何證據。未依 scope R1 證明屬同一既有 assembly 計算範圍的不同 root，以及不同 role／usage、實際 source owner／權限 partition 或 visibility，MUST NOT 直接合併；protected／confirmation／保存紀錄的存在不是另一種幾何，也不是拒絕同一核心計算的充分理由。

同一可靠既有來源組的已解析 mixed-style SHALL 按 scope R2／visible R1–R2 提供完整有限支持，不要求整組同 style 或全部差異被吸收。逐組 exact／合格近似去重後，未去重的有效支持 SHALL 原樣共同進入相同 seeds／windows／pairs／Body 與所需後段分析；MUST NOT 只分析實線、成功去重子集或舊 selected 支持。只有可去重性失敗而非真正來源缺項時，MUST NOT 拒絕整組或切換另一套算法。

幾何可計算、採用權限、高程與正式關係 SHALL 分開驗證。Unknown、pending 或 excluded 不得被洗成 active／auto-only；必要來源或權限未證明時依 scope R4–R6 保留資料及具名未解、阻止不安全採用。Composite SHALL 依 scope R1 區分原 constituent root 與 aggregate 計算身分，完整保存 atom→raw→leaf／constituent→實際 owner／authority 對應；原 root 不改寫、未知 owner 不視為共同 proof。共同計算 scope 內仍逐 partition 驗 exact／visible R2／G1 條件，不創造 joined owner 或略過問題 leaf。直接 caller SHALL 使用真實 standalone inputs，不偽造 Workflow absence proof。

每 root SHALL 建立自己的 supports／coverage，首次使用前獨立完整 audit；同 root 實際 immutable 結構事實可依 T3 重用，每次仍驗 active operation、fingerprint、context／authority／activity／依賴及逐 Body coverage。僅合格 T1–T8 可跨 INSERT 共用純局部幾何，不共用 root bundle／audit／raw WCS 來源。資料 SHALL 為不可變當次派生值，不持有 live 可編輯引用、不 global／跨 operation cache／持久化。此為 DXF recognition contract／Implementation Detail，不新增 Solver 或材料限制。

已證明既有 assembly 的完整 supports／audit SHALL 仍逐 constituent 回查原來源，不能借單一 constituent 的 proof 宣稱整體 proved。Bundle／replay trace 的 root 檢查 SHALL 驗證完整 assembly membership 及原 leaf root 對應；MUST NOT 只刪 equality 檢查而接受任意 foreign root。

#### Scenario: 完整proof對應原輸入
- **WHEN** 同一可靠來源由 auto-only 變成 protected，但真實幾何與有效決策未改
- **THEN** SHALL 由同一核心計算相同工程幾何，另驗人工採用保護；不得拒絕核心再改走舊算法

#### Scenario: Proof失配或人工保護
- **WHEN** actual raw／leaf／coverage 失配或來源邊界無法唯一證明
- **THEN** SHALL 保留原來源及未解，不跳過問題 fragments、借另一 root proof、偽造共同 owner 或用舊辨識救援

#### Scenario: 既有assembly與foreign constituent
- **WHEN** 完整既有 assembly 的多個 constituent 共同提供本體／cut，或額外混入不屬其組裝證據的 foreign leaf
- **THEN** 前者 SHALL 在共同計算範圍消費全部來源並保留原 root／owner 映射；後者 MUST 拒絕不完整或失配 proof，不能因 aggregate key 相同或移除 root guard 而通過

#### Scenario: 操作結束或失敗
- **WHEN** 完成或丟棄本次 operation
- **THEN** SHALL 釋放 bundle／view／tokens，拒絕 stale／foreign 使用，不流入 serializer 或跨 operation cache

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 T1–T8，或其模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別使用合格局部幾何最佳化或同一完整核心；原來源／權限／有限覆蓋與真正阻擋 MUST 保持，不切換舊辨識器。

### Requirement: R2 計算支持僅允許exact聯集及已證明的近似完整覆蓋

核心 SHALL將原binary64座標當作精確幾何值，僅對exact同一直線上的duplicate、reverse duplicate、covered、部分重疊及端點完全相等的閉區間聯集，形成maximal continuous supports。任何正gap與真正獨立的supporting line MUST保留。唯一近似例外 SHALL完整遵守visible-finite-support R2的同scope、finite distance／方向漂移<=ε、完整覆蓋（端部偏差<=ε）、exact零gap、每member直接對最終既有代表及deterministic geometry規則；ε沿用已核准精確十進位1e-10 mm。MUST NOT以rounding、quantization、一般approximate collinearity、SOURCE_PRECISION_MM、bbox、50mm seam或像素授權union。無法安全表示的nonfinite／退化／unsupported輸入 SHALL保留原來源、具名缺項及未解結果，阻止受影響不安全採用；不得近似成功或轉用舊辨識器，既有合法來源支援仍須通過 R8 的完整遷移驗收。

上述 exact 規則 SHALL 同樣處理同組不同已解析線型的重疊支持，不將 style 差異本身當成額外幾何或整組入場限制。近似配對不合格 SHALL 只保留原獨立支持，不自行變成來源無效；ε SHALL 沿用已核准精確十進位 `1e-10 mm`，不因本次來源資格修訂增減。原 LINE 的顯示 pattern MUST NOT 被轉成額外幾何 gap；真正原線間的任何正 gap 仍 MUST 保留。

原signed zero的binary64 bits SHALL保留於provenance；計算幾何可將+0/-0視為同一位置。可見branch仍 SHALL保留為實際有限幾何，hidden covered endpoints僅作coverage界點，不自行新增物理graph junction。

#### Scenario: Duplicate covered overlap與相接
- **WHEN** 同scope輸入[0,600]、反向[600,0]、[100,300]、[500,800]及[800,900]的exact共線支持
- **THEN** computation geometry SHALL為[0,900]，全部原閉區間仍可逐段追溯

#### Scenario: 任意正gap
- **WHEN** 兩個同線閉區間端點相差任意正值，包含小於SOURCE_PRECISION_MM或50mm的gap
- **THEN** 核心 MUST保留為兩個continuous supports，不把gap長度計入visible coverage或seed

#### Scenario: 近似共線不授權union
- **WHEN** 兩線僅在既有數值容差內接近，未通過visible-finite-support R2完整直接代表證明
- **THEN** 核心 MUST保留不同supports；下游既有容差判斷不能反向授權exact union

#### Scenario: 表示重排與signed zero
- **WHEN** 只反轉／重排原fragments、加入exact duplicate或改變座標零的符號
- **THEN** canonical finite geometry及順序 SHALL不變，原方向、順序與binary64 bits SHALL仍可追回

#### Scenario: 嚴格近似代表只計一次
- **WHEN** 每member直接對同scope既有最終代表通過visible R2且來源完整
- **THEN** 核心 SHALL只計一份physical support，raw geometry／provenance不改，不增加seed／track／pair／width／body／terminal／ownership票數

#### Scenario: 近似鏈及正gap不造支持
- **WHEN** A/B、B/C合格但A/C不合格，或有正gap、超ε尾端或真獨立offset
- **THEN** MUST NOT以傳遞性、代表ID或seam補成連續支持；原有限來源及反證保持

#### Scenario: Mixed-style去重與獨立支持共同分析
- **WHEN** 同一可靠組內有不同已解析線型的 exact 重複／部分重疊／相接，以及不能去重的獨立有限支持
- **THEN** SHALL 對前者只計一次、後者保持獨立，完整集合使用同一核心；不要求全組 style 吸收，不增減原幾何票數、短線門檻或反證

#### Scenario: Patterned LINE不改有限幾何
- **WHEN** 有限起終點相同的原 LINE 使用不同已解析顯示 pattern，且其餘真實來源邊界相同
- **THEN** SHALL 使用相同有限幾何及 exact／近似規則並保留各自 style；真正由多條不相接原線構成的 gap MUST NOT 被此情境消除

### Requirement: R8 所有正式角撐入口必須共用有限支持核心

所有正式 CornerBrace 入口 SHALL 使用本有限支持核心及相同本體、admission、選擇、Terminal／Ownership、關係重驗規則，包含 Workflow、direct Importer、來源重建、cached／disk Resume、排除／還原與 repair 來源查核。不同來源格式只可轉接真實有限來源及必要證據，MUST NOT 另行執行舊本體、近端板或 legacy axis refinement 產生平行工程答案。保存格式 reader／唯一 mapping 相容性可以保留，不等於保留舊 recognizer。

既有一般 LINE／polyline、INSERT／nested／有效變換、style、完整既有 composite 及原 legacy 支援來源 SHALL 完成支援遷移；不符合模板不等於不符合完整核心。未達來源覆蓋與相容性 gate 前 MUST NOT 宣告舊路徑退役或以部分遷移結案，也不得把原可合法辨識者一律改成 unsupported。真正無效來源依 scope R5 保留具名未解，非預期錯誤 abort，不回舊算法。

正式採用仍 MUST 通過真實 active source、人工決策保護、有效同高程、完整有限關係與所有原工程 gate；幾何成功不得建立跨高程關係、無權 attachment／adoption／forbidden point 或 Project／Solver 效果。Excluded 不產生 active formal。T1–T8 保留合格集合原子重綁、來源獨立性、當地 cuts 與未執行重型調查的如實記錄；正常 miss 沿同一完整核心，適用後當地失敗不換模板／winner，不以省略冒充 proved。

Source geometry／catalogue、binary64 provenance、其他角色及正式 payload 結構／schema SHALL 保持。不得新增 public 新舊版開關、persistent policy／alias／cache 或通用 framework。Private bundle／view／proof／guard 不流入 serializer；derived cache 缺少或不符當前 policy／context 時隔離重建，保留 saved intent。Core correctness、selected IDs／coverage、Terminal／Ownership、foreign evidence 或非預期 exception SHALL 丟棄整個 staged 結果、保護 live state，不 broad-exception retry 舊算法。

#### Scenario: 通過整合才允許正式caller
- **WHEN** 相同來源與有效 inputs 分別從 Workflow、direct Importer 或 Resume 辨識
- **THEN** SHALL 使用同一核心與相同工程規則，不以 caller／保存歷史選擇舊本體或端部算法

#### Scenario: Proved與fallback均仍legacy
- **WHEN** 對正式舊 recognizer、近端板、legacy refinement 做呼叫即失敗的故障注入並執行全入口矩陣
- **THEN** SHALL 不發生任何舊算法呼叫；原合法來源、人工重播與錯誤保護仍須通過，不得只改名複製舊算法

#### Scenario: Core異常與legacy隔離
- **WHEN** 遇到來源具名缺項或非預期核心錯誤
- **THEN** SHALL 分別保留具體未解或 abort staged；不得以另一套算法回傳成功或部分發布

#### Scenario: Runtime證據不能變成持久state
- **WHEN** 保存資料可讀但 runtime guard 不符
- **THEN** SHALL 以同一核心隔離重建，保留原人工與高程；不新增 schema，不在 Completed Project Open／Save 自動重辨識

#### Scenario: 未接線core存在但保存或Resume
- **WHEN** 處理既有保存資料或舊版本 derived cache，或使用歷史未接線 core reference 作對照
- **THEN** SHALL 保留原人工 record／數值及 fingerprint gate；當前重新辨識一律使用共同核心，reference／舊 reader 不得變成正式舊幾何分支。

### Requirement: R9 核心與既有來源遷移必須逐項驗收

驗收 SHALL 固定當前實際程式／DXF／環境，保存逐 root／constituent／實際有限來源、完整 World／Review／state／completion／確認及所有正式入口 baseline。歷史 legacy／canonical references SHALL 保留作只讀對照，不作產品 fallback、固定 root 數或強制工程結果的證明；禁止為湊歷史數字偽造 scope。

原 canonical 已支援來源 SHALL 逐 selected supports、width／midline、admission、finite Terminal／Ownership、工程選項／candidate points／catalogue、formal／relationships、diagnostics 及人工設定核對。原 legacy 來源 SHALL 全部有統一核心的逐項遷移結果與原來源證明，包含目前可取得的六組 composite 索引；不能只比正式支數、刪私有／debug 整段、排序全部輸出或放寬 assertion／golden。

Mixed-style 驗收 SHALL 包含 exact 重複／反向／部分重疊／相接、嚴格近似正反例、獨立 offset／短支持／正 gap、重排及未知／矛盾 style／visibility／foreign evidence。當前 Y05 第一層 SHALL 對 A 組 65 支逐身分核對原來源、Body／selected supports、工程線、admission、Terminal／Ownership、正式關係、選項／catalogue、完整 World／Review／診斷與設定；其他非正式來源也 SHALL 列完整遷移結果，不能只保留已知成功組。CB1／F9E 的 20 實線型＋4 patterned SHALL 全部保留並回查原 leaf／bits／coverage，不只餵原 6 條 selected 線，也不按 handle／線型白名單給資格。純幾何控制或支數恢復不構成正式遷移 gate 通過；工程差異仍依下文逐項驗收。

Body／Terminal 等舊派生解釋可在同一已成立的有限支持規則下改正，但 MUST 先提供逐項來源、原因與預期差異；合法構件、人工決策、真正競爭／歧義、跨組反證及 blocker 不得無理由消失。新的工程政策、無法安全支援既有來源、超出已核准模板總界限或需要 schema migration SHALL 停止相應 gate 回 review，不能自動擴門檻、停用模板、保留 runtime 暗門或改寫 corpus 補通過。

歷史 seeds／windows／pairs、selected-only frame、exact／direct representative、1 ULP／正 gap、finite cuts／continuation／完整 Ownership oracle SHALL 保持；低階幾何成功不授予 live source／manual 權限。模板仍依 T7 核對完整／省略差異，不能偽造未列舉 evidence。Y05 wall-time SHALL 另列正常完整成本與觀察計時；本案不以局部較快宣稱解決雙圍令效能問題。

#### Scenario: 既有來源不能靠unsupported退役
- **WHEN** 舊入口合法來源在統一核心中缺轉接或必要證據
- **THEN** SHALL 停止來源覆蓋 gate 並補齊該既有能力，不能全改 unsupported 或保留舊 runtime 分支結案

#### Scenario: 工程差異先對帳
- **WHEN** 原 legacy Terminal 或 Body evidence 與統一有限支持結果不同
- **THEN** SHALL 逐實際支持、有限接觸及後段工程結果說明差異，確認人工保護及合法構件未退化；未證明差異不得直接採用

#### Scenario: CB1與Y05第一層不能靠丟線恢復支數
- **WHEN** 遷移當前 CB1 的 mixed-style 來源與 Y05 第一層完整來源集合
- **THEN** SHALL 以全部原來源經統一核心逐筆對帳原 65 支及完整工程結果，保留未選與未正式來源；不得刪 patterned、只取舊 selected、偽造共同 style／authority 或由舊算法補回

#### Scenario: 反例與不安全修改
- **WHEN** 1 ULP、正 gap、來源／settings／高程／authority 改變、foreign token 或 abort 發生
- **THEN** SHALL 保持原硬邊界、freshness 與原子性，保留完整 failure evidence，不用舊流程掩蓋

#### Scenario: Pair ledger逐筆驗證
- **WHEN** 使用歷史 10,071-pair／514 raw-body 索引或當前固定 ledger 驗核心
- **THEN** SHALL 逐 physical supports、共同 frame、width、接受／拒絕理由及完整來源核對，不用總數、歷史 safe 分類或強制 root 名單取代當次 proof。

#### Scenario: Oracle不升級未知scope
- **WHEN** 歷史 oracle 涵蓋的來源目前缺 raw／leaf／owner／authority 證據
- **THEN** SHALL 分開幾何控制與 live 採用資格，保留原資料及具名缺項；不得偽造 scope，也不得靠舊 runtime 算法結案。

#### Scenario: 需超出既定政策
- **WHEN** 實作超出本案來源轉接／分流退役／採用分工而要改數值、一般分組政策、Ownership resolver、人工權限或 schema
- **THEN** SHALL 列具體矛盾停止 review，不放寬 ε、刪候選或用 cache 補驗收。

#### Scenario: 三路counterfactual不變更scope
- **WHEN** 以 legacy、exact／tolerant 的歷史控制或隔離試算對照統一核心
- **THEN** SHALL 保存完整 supports／tracks／pairs／Body／Terminal／Ownership／formal／relationships／diagnostics／catalogue／provenance；控制不得授予 live authority 或保留產品舊入口。

#### Scenario: 近似正規化後完整新集合
- **WHEN** 合法近似去重改變合法 windows、Body 或 automatic Terminal／Ownership evidence
- **THEN** SHALL 按新支持完整重算，保留所有合法 hypotheses 及反證，不補舊子集合、不改 gates；人工資料仍依唯一當次 mapping 保護。

#### Scenario: 省略重型分析仍保留全部工程線選項
- **WHEN** 同一當地本體依 T8 省略重型 Ownership
- **THEN** SHALL 保持 finite pieces／cuts／carrier witness、boundary、工程選項／candidate points／catalogue，僅列明未執行調查與 guard 差異；不得刪 cuts 或將此差異擴成跨生命周期幾何預算。

## ADDED Requirements

### Requirement: R10 相同有效輸入的生命週期不得改變工程答案

同一 DXF fingerprint、來源幾何、政策、有效高程／分區／型式、人工決策、active 成員與目標關係相同時，初辨後重建、cached／disk Resume、無實質變更的設定提交與排除後回到相同狀態 SHALL 產生相同工程答案。相同來源及實際 source-owner boundary 的 physical identity MUST 不因 auto-only／protected 標籤、確認存在、普通保存紀錄或 operation token 改變；不能藉移除真實 source／authority 隔離來取得相同 key。

逐 member／Body SHALL 核對 finite supports／axis／width、admission、Terminal／Ownership 語意、formal relationships、工程線選項／candidate points／catalogue、診斷 owner／handles／severity／ordering、有效設定、確認及 completion。只允許精確列明的 operation token、私有 freshness／計算履歷與既有 display-only 差異，不一概忽略 provenance／debug。Display ID 重排只能用當次唯一工程身分配對，不能 sort 全部輸出或最近配對。

同一版本新產生的保存狀態 SHALL 保留仍有效的完整工程確認。舊版保存 target 只依 visible R6 的完整唯一證明續接；舊版完整工程內容真的不同時確認仍失效，不直接搬簽章、不刪 Terminal／Ownership 欄位、不繼承過期 authority。實際高程、幾何、人工 target 或關係改變時 SHALL 從當次 facts 重算並按完整工程狀態使確認失效。

#### Scenario: Y1A完整保存恢復
- **WHEN** 現版 Y1A 初辨、確認、serialize 後，以 cached 及 disk Resume 在相同有效 inputs 重建
- **THEN** SHALL 逐支保留 52 支角撐／52 連接的可靠來源、原分區／型式／0 mm、完整工程證據、仍有效確認及完成 gate，不僅比總數

#### Scenario: 必要圍令散線來源續接不改工程規則
- **WHEN** 相同當前來源、有效設定與人工決策經保存恢復，原可靠散線 Waler 待選來源須由既有來源／owner 證據重新計算
- **THEN** SHALL 保留其清單資格與真實工程／來源診斷，不只因保存失去候選或增加未配對錯誤；必要上下文接線 SHALL 重用既有 helpers，不改圍令幾何、數值或雙圍令政策，不使原未採用候選取得正式採用權限
- **AND** 缺項、多 owner、真實來源競爭、移組、排除、changed-content 與 stale 證據 MUST 保持原阻擋及原子性；不得猜 owner、用缺值當零、清除錯誤、擴張來源合併權限或新增保存 schema

#### Scenario: 新來源的可靠未採用圍令候選也保存初始分區
- **WHEN** 本次全新來源的 Waler catalogue 候選具備可靠來源／軸線、唯一身分及有效初始 0／100 mm 輸入，但因來源競爭尚未正式採用
- **THEN** SHALL 沿普通初始分區與 assignments／center_elevations 設定並保存該候選自身的值，cached／disk Resume 保留同一候選及原 blocking，不使其進入正式 Waler／連接／Project／Solver
- **AND** 正式與 catalogue 同身分 SHALL 只算一次；catalogue 多解、manual／excluded／requires-review、非本次新來源及缺值 MUST NOT 藉初始化取得新預設；不同 owner 的正式紀錄 MUST NOT 被候選設定覆寫，不擴其他角色初次設定對象、不新增 schema

#### Scenario: 舊檔缺少候選設定不能追補預設
- **WHEN** 既有保存資料缺少未採用候選的分區或高程，或使用者已清除其設定
- **THEN** SHALL 保留既有缺值／需調整處理，不從相近正式構件借值、不自動補 0／100 或新分區，不能將新版本初次設定當成舊檔資料遷移

#### Scenario: 鄰近端線不是finite cut
- **WHEN** CD52C 代表來源的一端 rail 到 transverse carrier 有約 40.457 mm 真實 gap，另一 rail 有 finite contact
- **THEN** 所有入口 SHALL 依既有 finite-junction helper 得到相同結果，不因在 50 mm 鄰近範圍內就冒充兩 rail 實際 cut，不補 gap

#### Scenario: 實際變更仍須重驗
- **WHEN** 高程、來源、人工 target、active host 或其他工程事實改變
- **THEN** SHALL 重算當前關係並按完整簽章撤銷失效確認，不要求歷史連接重現，不複製舊 attachment／forbidden point／grant

#### Scenario: 模板與生命週期
- **WHEN** 相同有效來源與設定經保存恢復或 auto-only／protected 標籤變化
- **THEN** SHALL 保持相同模板適用語意與工程答案；T7 的 0.5／12 mm 是模板對完整 oracle 的總驗收預算，不是同輸入跨生命週期可以漂移的許可
