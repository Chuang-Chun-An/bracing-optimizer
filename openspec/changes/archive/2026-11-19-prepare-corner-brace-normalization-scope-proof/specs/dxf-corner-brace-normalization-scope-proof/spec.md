## 閱讀導航

- **P0 現在必讀**：R1證據邊界、R5整root fallback、R6 legacy-only與輸出不變。
- **P1 實作前閱讀**：Importer producer讀R2/R3；Workflow context讀R4；design對應Decision及tasks。
- **P2 需要時再讀**：planning-evidence的來源索引；主change D2/D3、B1/B2 raw及所有canonical geometry scenarios本change均不實作，可先跳過。

## Purpose

定義CornerBrace後續正規化所需的同scope證據、可追溯metadata與保守整root fallback契約。此能力僅提供當次私有的資格檢查結果，既有DXF幾何、工程辨識、人工權限及Project／Review序列化全部維持原行為，完整proof亦不授權啟用canonical recognition。

## ADDED Requirements

### Requirement: R1 Scope證據必須可追溯且只屬當次operation

系統 SHALL 在既有CornerBrace root內，以不可變當次metadata描述effective layer／usage／role、resolved style／visibility、leaf instance path／transform／有效Z、elevation owner／status／proof、active/excluded source owner及auto-only/protected/unknown authority與target owner。每項eligibility proof SHALL 指出實際producer、引用的既有source／Workflow事實與解析狀態；不得只用一個無證據的safe旗標。

證據 SHALL 僅描述現有事實，不得改寫source identity、root分組、圖層用途、工程高程或人工target。原始實體、source catalogue、geometry與既有原數值語意 MUST 保留；metadata MUST NOT成為幾何票數或另一份可編輯state。生命週期 MUST 限本operation，不persistent、不cache、不跨root搬移。此契約是DXF內部evidence／非干擾要求，不增Engineering Hard Constraint或Solver規則。

#### Scenario: 每項proof都有來源
- **WHEN** evaluator將某範圍標為同scope proved
- **THEN** SHALL能逐項追回DXF leaf/root與Workflow owner/status／authority證據，不得以解析後相同值取代缺少的來源

#### Scenario: 缺少operation context
- **WHEN** 直接Importer呼叫沒有明確Workflow context，或舊caller未提供metadata
- **THEN** SHALL標明context缺失並整root legacy fallback，空tuple／None不得推定auto-only

#### Scenario: Operation結束
- **WHEN** 成功完成或丟棄本次辨識操作
- **THEN** 新scope records SHALL隨私有operation資料釋放，不寫回DXF、Review／Project、global或跨operation cache

### Requirement: R2 有效layer與style／visibility必須依實際繼承解析

系統 SHALL 記錄nested Block各leaf的effective child layer、既有usage／role與解析來源，保留顯式設定、BYLAYER、BYBLOCK及parent inheritance的區別。Style／visibility proof SHALL基於實際有效屬性及可見性來源；未知、placeholder、unsupported或互相矛盾的解析 MUST NOT視為相同。不同role、usage、visibility或resolved style MUST NOT合併為一個同scope證明。

解析metadata MUST NOT改既有layer分類、忽略／新增實體、重新繪製或變更geometry；無法可靠解析的root依R5 fallback。

#### Scenario: 多層Block與layer0繼承
- **WHEN** leaf經多層INSERT繼承layer／style
- **THEN** SHALL依完整parent鏈保存effective結果及proof；不得只用最外層layer宣稱全部leaf相同

#### Scenario: BYLAYER與BYBLOCK有明確解析
- **WHEN** layer table與parent properties足以解析BYLAYER／BYBLOCK或leaf顯式style
- **THEN** SHALL保存實際effective style與來源，不能將原placeholder字串當resolved值比較

#### Scenario: Visibility不同或無法證明
- **WHEN** leaf具有不同可見性、off/frozen/invisible來源，或clipping／style無法可靠解析
- **THEN** SHALL保留其差異或unknown理由並按R5處理，不得改既有顯示／辨識或因兩個未知值相等而標safe

### Requirement: R3 Leaf lineage與transform／Z必須有完整來源證明

系統 SHALL保存root到leaf的實際Block instance path、可用原leaf reference及完整展開transform／有效Z證據。不同instance即使共用Block定義handle也 MUST可區分；entity traversal ordinal MUST NOT作lineage或eligibility的替代證明。缺少唯一lineage、transform不完整／不可靠或有效Z不明者依R5 fallback。

Transform／Z metadata MUST僅記錄既有展開來源，MUST NOT再套用transform、改XY端點、吸附、投影／rounding或把drawing Z推成工程高程owner。Metadata不足不得使原geometry消失。

#### Scenario: Rotation reflection與nested transform
- **WHEN** 同一leaf經rotation、reflection、scale及多層INSERT展開
- **THEN** SHALL追到該instance的完整transform／有效Z證據，原WCS geometry typed binary64維持不變

#### Scenario: Block定義重用
- **WHEN** 兩個instances引用同一leaf定義handle
- **THEN** SHALL分別保存實際instance path，不得僅憑handle或幾何重合合併scope

#### Scenario: Leaf或Z證據遺失
- **WHEN** 虛擬實體無法唯一追回leaf／instance，或transform／有效Z不足
- **THEN** SHALL整root fallback並保留具名原因，仍保留原始展開geometry；不得以iteration order猜配

### Requirement: R4 高程與人工authority只能由既有Workflow事實提供

系統 SHALL從同一次既有Workflow狀態投影elevation scope owner／status／proof、active/excluded source owner及auto-only/protected/unknown authority與target owner。Manual overrides、pending inputs、excluded intent／records、confirmation、saved target／reference及人工elevation等既有權限 SHALL完整納入保護判斷；state解析不足／來源不唯一仍是unknown或protected，不得降低為auto-only。

相同高程數值、兩個None、同layer、相同XY或drawing Z MUST NOT代替同owner／status proof。Protected root MUST標legacy fallback；無法唯一將authority分配給既有root／partition時，整root MUST fallback。只有完整、明確的既有context才能證明auto-only；沒有context不得用「沒看到人工record」作absence proof。

本change MUST NOT修改人工record、pending/excluded狀態、高程數值、confirmation、Resume／fingerprint gate或replay／commit語意；不執行target mapping或schema migration，不重新開啟已核准B1/B2。

#### Scenario: 相同高程owner且status可證明
- **WHEN** 同範圍各leaf有可追溯的共同elevation owner／status／proof且其他scope條件完整
- **THEN** SHALL保留該同scope證據；proved亦仍受R6 legacy-only限制

#### Scenario: 相同值但owner不同或unknown
- **WHEN** 高程值相同但owner不同、status矛盾，或只有兩個缺值／drawing Z
- **THEN** MUST NOT證明同scope，SHALL保留理由並依R5 fallback

#### Scenario: Active及excluded來源
- **WHEN** Workflow已有明確active／excluded owner或bound-owner事實
- **THEN** SHALL如實投影，excluded不得被標可供normalization的safe root，也不得被復活；原exclusion結果不變

#### Scenario: Pending與protected人工state
- **WHEN** root涉及manual／pending／excluded override、保存target或人工elevation權限
- **THEN** SHALL保留protected事實並整root fallback，不得因record失配／待處理而忽略其保護

#### Scenario: 無法唯一partition
- **WHEN** 已知人工target涵蓋的root／partition無法唯一解析，或state來源不完整
- **THEN** SHALL標nonunique／unknown並整root fallback；不能將可辨識的子集標safe後忽略剩餘authority

### Requirement: R5 Eligibility必須保守且提供穩定的整root fallback理由

系統 SHALL產生可檢查的root／partition scope proof、欄位來源及具名fallback reasons；只有全部必要事實完整、相容且authority明確auto-only的輸入範圍才能標proved。單一partition的證據 MUST NOT被提升為整root same-scope proof；不同root／role／elevation／visibility／authority不得混成同scope。Protected、unknown、缺metadata、相互矛盾或不能唯一partition的root MUST整體標legacy fallback，不做部分啟用。

Reasons SHALL區分至少context缺失、root/usage未證、style/visibility未解、leaf/transform/Z未證、elevation owner/status未證、activity未明、protected/unknown authority、非唯一partition及metadata conflict。多重理由與scope結論 SHALL採deterministic排序，不受entity iteration order影響；trace仍如實保留原來源。Proof失敗 MUST NOT新增工程warning／blocker、清除state或抑制原辨識。

#### Scenario: 部分metadata完整
- **WHEN** root的一部分leaf或partition有proof，另一部分缺失／矛盾／protected
- **THEN** SHALL保留逐項證據但整root標fallback，不能把局部proof當全root安全

#### Scenario: 矛盾證據
- **WHEN** 不同producer對同一owner／usage／style或activity給出矛盾事實
- **THEN** SHALL保留conflict及具名reason並fallback，不first-match覆蓋或挑有利值

#### Scenario: Entity order重排
- **WHEN** 同一實體與Workflow資料只改iteration order，原root／leaf／instance身份不變
- **THEN** Scope proof及fallback reasons的語意與順序 SHALL一致；不得依ordinal重新分配authority

#### Scenario: 不同partition沒有同scope授權
- **WHEN** 已辨識出不同role／visibility／elevation／authority partition
- **THEN** SHALL保留分界及各自proof，MUST NOT宣稱整root同scope或跨partition合併；正式流程仍依R6全legacy

### Requirement: R6 完整proof亦不得改變正式辨識或持久輸出

本change的所有正式入口 SHALL無條件維持現有legacy recognition，包括proof完整、fallback、無context、source exclusion／restore及Resume等流程。Scope evidence MUST NOT啟用canonical branch、替換fragments、排序／改分group或影響RailTrack、body、terminal、ownership、CornerBrace、relationships、diagnostics、ambiguity、人工state及deterministic ordering。

DXF、source geometry／catalogue、工程結果及既有serializer payload SHALL與相同輸入／既有環境下的change-before輸出完全一致。新metadata／reasons MUST NOT加入DXFImportResult、EntityDebugInfo、ValidationMessage、ReviewItems或Project／Review／debug serialization，不新增schema版本／欄位、cache、UI／public開關或通用framework。預期驗收基線是本change開始前的legacy產品，不是主change尚未啟用的canonical B2 expected。

#### Scenario: 完整safe proof仍走legacy
- **WHEN** evaluator已證明完整same-scope auto-only root
- **THEN** 正式辨識 SHALL仍呼叫原legacy流程，canonical recognizer呼叫次數必須為0，geometry及工程輸出不變

#### Scenario: Fallback不變成新工程問題
- **WHEN** Metadata缺失或protected而產生fallback reason
- **THEN** 只有私有scope record記錄reason，正式diagnostics／Review問題／completion與既有legacy結果一致

#### Scenario: 序列化完全不變
- **WHEN** 執行既有Project／Review／debug serializer或Pause／Resume
- **THEN** Payload及原manual/elevation資料 SHALL與change-before相同，不得因dataclass遞迴序列化多出scope records或fallback reasons

#### Scenario: 政策或schema必須改動時停止
- **WHEN** 實作發現需schema／通用framework、取不到既有Workflow authority、metadata影響辨識、unknown/protected可能成safe，或需修改D1/D2/D3/B1/B2政策
- **THEN** SHALL停止本change並提出具體矛盾供review，不自行擴scope、遷移或啟用canonical geometry
