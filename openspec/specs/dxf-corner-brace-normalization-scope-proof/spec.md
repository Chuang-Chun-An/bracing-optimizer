# CornerBrace Normalization Scope Proof Specification

## 閱讀導航

- **P0 現在必讀**：R1證據邊界、R5整root fallback、R6整合gates、實際分流與持久輸出邊界。
- **P1 實作前閱讀**：Importer producer讀R2/R3；Workflow context讀R4；實作維護時對照六項Requirements。
- **P2 需要時再讀**：封存change `2026-11-19-prepare-corner-brace-normalization-scope-proof` 的design與implementation-verification；canonical union、seed、D2/D3、terminal及identity不屬本能力，可先跳過。
- **P1／圖塊模板適用時必讀**：[同圖塊本體模板 T1–T8](../dxf-corner-brace-block-body-template/spec.md)；下列完整辨識規則的模板例外僅限該能力資格，未命中與 fallback 保持原契約。
- **P1／合格模板條件式閱讀**：[模板 T8](../dxf-corner-brace-block-body-template/spec.md) 的完整集合、跨組獨立性與重型分析未執行例外；資格不足仍維持目前完整辨識。

## Purpose

定義CornerBrace正規化所需的同scope證據、可追溯metadata與保守整root fallback契約。此能力只提供當次私有資格證據；proof本身不授權canonical recognition。既有producer與authority政策不變，正式consumer僅能依R6已完成的整合gates及當次active auto-only完整proof分流；其餘整root legacy，人工權限及Project／Review序列化結構保持。

## Requirements

### Requirement: R1 Scope證據必須可追溯且只屬當次operation

系統 SHALL 以當次真實 DXF root／leaf、有效 layer／usage／role、resolved style／visibility、instance path／transform／world Z、有限 coverage 及 Workflow 的 owner／status／authority／activity／target references 提供不可變、可追溯證據，不得用無來源 safe 旗標。來源幾何可評估性、人工採用保護及正式連接資格 MUST 分開表達；protected 仍是 protected，不得改寫成 auto-only 才准許幾何計算。

原 DXF geometry、catalogue、原數值 bits、順序、source identity、root grouping 及人工 target MUST 保留。既有 composite SHALL 保留 constituents 及各自 owner，不將計算來源集合變成人工 joined owner。不同 root／權限的來源不得因幾何重合或單一局部 proof 被合併。幾何本體單位不是新的 authority partition。

本 change 的 core／visible／body-group 契約涉及同 root 計算 scope 時，SHALL 區分原來源 root 與 aggregate 計算身分。前者保留實際 leaf／handle／path 及 owner／authority；後者只能表示 Importer 依既有組裝規則已證明的完整 constituent 集合，不是新來源 owner。既有 `assembly_owner`／`source_bindings` 或首次來源準備的完整組裝證據 SHALL 可回查；joined key、接觸、同高程或兩個未知 owner MUST NOT 單獨授權共同 scope，不新增跨頂層 INSERT／外部散線 grouping。

Composite SHALL 保存每個 coverage atom 對應的全部 raw fragments，以及每份 raw 唯一的原 leaf／constituent root／實際 owner／authority；不得遺漏未選來源或改寫 leaf 的原 root。支持 union／單位選擇只有在共同計算 scope 已完整證明且其餘實際 partition 條件成立時才可依原 exact／visible R2／G1 規則處理。同處來源清冊不授權跨 owner／權限／高程／activity 合併；foreign root／缺項／非唯一映射仍拒絕，MUST NOT 以直接移除 root equality guard 取代完整對應驗證。

完整來源集合的可評估性 SHALL 與逐支持組的去重證明分開。已解析 style 差異 SHALL 保留為原來源屬性，不單獨等同於實際 role／visibility／owner／人工權限衝突；可靠既有組內不能去重的有效支持 SHALL 原樣保留參與同一核心分析，MUST NOT 因缺少整 root 共同 style／全部吸收證明而拒絕整組或新增工程 blocker。局部去重成功也 MUST NOT 被提升為其他來源／權限事實完整的證明。

證據 SHALL 限當次 operation，不持有可編輯 Workflow／DXF 引用，不持久化、不跨 operation cache。僅 T1–T8 合格局部模板可跨 INSERT 重用純幾何；root supports／完整 audit／來源權限不得共用。同 root 實際 immutable 結構事實可依 T3 重用，逐 consumer 仍驗 live owner、fingerprint、context／依賴及逐 Body coverage。此為 DXF recognition contract／Implementation Detail，不新增 Solver 規則。

#### Scenario: 每項proof都有來源
- **WHEN** 某來源範圍被判定可供統一核心使用
- **THEN** SHALL 逐項追回實際 root／leaf／有限 coverage 及必要 owner／權限證據，不能以解析值相同補足缺項

#### Scenario: 缺少operation context
- **WHEN** 直接 Importer 沒有 Workflow context
- **THEN** SHALL 由其實際 document／caller inputs 建立明確 standalone 操作證據，或回報具名缺項；不得推定不存在人工權限，也不得轉用舊辨識器

#### Scenario: Operation結束
- **WHEN** 正常完成、例外離開或 consumer 使用另一 operation token
- **THEN** SHALL 清空並失效私有證據，拒絕跨 operation 使用，不寫入 Project／Review／debug serializer

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 T1–T8，或其模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別使用合格局部幾何最佳化或同一完整核心；原來源／權限／有限覆蓋與真正阻擋 MUST 保持，不切換舊辨識器。

### Requirement: R2 有效layer與style／visibility必須依實際繼承解析

系統 SHALL 記錄 nested Block 每個 leaf 的 effective layer／usage／role、顯式與 BYLAYER／BYBLOCK／parent 繼承、resolved style 及 visibility 與 producer。未知、placeholder、unsupported 或矛盾屬性 MUST NOT 被當成相同；不同 role／usage／visibility 不得合併。

同一可靠既有來源組的不同已解析 color／linetype／pattern／lineweight／scale SHALL 可完整提供同一核心的候選分析，MUST NOT 要求整組共同 style 或所有 style 差異均被重畫吸收。Exact duplicate／reverse／covered／partial overlap／exact adjacency SHALL 按 visible R2 的原精確閉區間規則去重；近似去重 SHALL 逐 member 對最終既有代表通過同 R2 全部硬條件，MUST NOT 因僅同組或 style 已解析而自動通過。其餘真實來源／owner／權限邊界、lineage／transform、visibility 與 coverage 仍 MUST 完整；每份原 style／partitions／raw mapping SHALL 保留，不改寫成共同 style。

未通過幾何去重的有效支持 SHALL 原樣保留，與去重結果共同進入完整分析；此結果本身 MUST NOT 被當成整組來源無效。原 DXF LINE 的 resolved pattern SHALL 視為顯示屬性，不重新產生不存在的 dash fragments／gap；真正分離原線的正 gap MUST 保留，不以虛線型態補齊。MUST NOT 按 linetype 名稱指定本體、端板、hidden 或輔助角色。

Metadata SHALL 不改 layer 分類、增刪實體、重繪或改 geometry；不得依 linetype 名稱特判、把未知 style 清成已知，或由一對近線宣稱整體安全。既有來源格式 SHALL 補齊實際繼承／展開轉接；真正缺項依 R5 保留原來源與具名未解，不再觸發舊算法。

隱藏狀態 SHALL 分開記錄圖層關閉（off）、圖層凍結（frozen）與圖元或上層圖塊設為隱藏（invisible），不得只留下「看不見」。同一來源 root 的全部 leaf 都只因圖層關閉而隱藏，且其有效圖層已被指定為角撐時，SHALL 使用與圖層開啟時相同的來源資格與辨識流程；圖層關閉本身 MUST NOT 成為拒絕理由。此放行 MUST NOT 把 leaf 記錄成可見。含凍結、設為隱藏、無法解析，或同時有開啟與關閉 leaf 的來源 MUST 維持未解並依 R5 回報。此為 DXF recognition policy，不是 Engineering Hard Constraint。

#### Scenario: 多層Block與layer0繼承
- **WHEN** leaf 經多層 INSERT 或 layer0 繼承
- **THEN** SHALL 保存完整 parent 鏈與有效解析結果，不只讀最外層 layer

#### Scenario: 已解析patterned重畫的狹義證明
- **WHEN** 某組 resolved patterned 重畫通過 exact 或 visible R2 的直接代表證明，其餘真實來源邊界完整
- **THEN** SHALL 只對該組去重並保留原 style／raw coverage；其他有效支持仍參與完整分析，不要求整 root style 差異全部吸收，不依名稱給特殊權限

#### Scenario: 同組實線與獨立虛線共同辨識
- **WHEN** 可靠同組包含已解析實線型與 patterned 線，部分線彼此不重疊、不能去重
- **THEN** SHALL 保留全部有限支持與原屬性，交同一核心完整分析候選；MUST NOT 因 mixed-style 拒絕整組、丟棄 patterned 或先只取舊 selected 本體線

#### Scenario: 顯示pattern與實際gap分開
- **WHEN** 一條原 LINE 使用非空顯示 pattern，另有實際由兩條原線構成且相隔正 gap 的輸入
- **THEN** 前者 SHALL 使用原 LINE 的有限起終點幾何，後者 MUST 保留 gap；不得把前者拆成顯示 dash 來增減支持，也不得把後者補成整線

#### Scenario: 未知style不能靠近線解除
- **WHEN** style／visibility 仍缺失或矛盾，即使幾何接近
- **THEN** MUST NOT 進行未證明的來源合併；SHALL 回報實際缺項並保留原資料，不以舊辨識成功掩蓋

#### Scenario: BYLAYER與BYBLOCK有明確解析
- **WHEN** layer table 與 parent properties 足以解析繼承或顯式 style
- **THEN** SHALL 保存實際 effective style 與來源，不把 placeholder 當 resolved；所有生命週期使用同一來源轉接規則。

#### Scenario: Visibility不同或無法證明
- **WHEN** leaf 具有不同 visibility、frozen／invisible 或 clipping／style 缺項
- **THEN** SHALL 保留差異與具名缺項並依 R5 處理，不改原 geometry、不以未知值相等授予合併或改走舊辨識。

#### Scenario: 整個來源在關閉的圖層
- **WHEN** 被指定為角撐的圖層為關閉，來源的全部 leaf 都只因此隱藏，其餘來源條件與圖層開啟時相同
- **THEN** 辨識出的角撐、連接與診斷 SHALL 與圖層開啟時相同；唯一允許的差異是內部來源證據與識別碼記錄的「不可見」
- **AND** MUST NOT 因圖層關閉產生 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED`
- **AND** leaf 證據 SHALL 仍記錄為不可見，且原因為圖層關閉

#### Scenario: 同一來源部分關閉
- **WHEN** 同一來源同時有開啟圖層與關閉圖層上的 leaf
- **THEN** SHALL 保留整個來源並回報未解，MUST NOT 只採用看得見的部分，也不得合併兩者

#### Scenario: 圖層凍結
- **WHEN** 來源的有效圖層或任一上層圖塊的圖層為凍結，不論是否同時關閉
- **THEN** SHALL 維持 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED` 錯誤，不建立正式角撐

#### Scenario: 圖元單獨設為隱藏
- **WHEN** leaf 或任一上層圖塊設為隱藏，不論圖層是否開啟
- **THEN** SHALL 維持 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED` 錯誤，不建立正式角撐

### Requirement: R3 Leaf lineage與transform／Z必須有完整來源證明

系統 SHALL 保存 root 到 leaf 的實際 instance path、原 leaf reference、完整展開 transform 與 WCS Z／平面證據。Nested、reflection／scale 或其他既有可展開輸入 SHALL 使用同一來源轉接契約，不因不符合模板資格而失去完整核心支援。多個實例共用定義 handle 時仍 MUST 可區分，不以 traversal ordinal 猜 lineage。

來源轉接 SHALL 只描述既有展開，不再套 transform、不改 XY bits、不 snap／round／投影補幾何，不由 drawing Z 推定工程高程。缺少唯一 lineage、nonfinite／退化、transform 或平面證據不足時依 R5 保留原始 geometry 及具名結果，不呼叫舊辨識器。

#### Scenario: Rotation reflection與nested transform
- **WHEN** 既有展開器可正確展開 nested／rotation／reflection／scale
- **THEN** SHALL 以實際 WCS endpoints 與完整 path／transform 送同一核心，不因模板不適用切換舊規則

#### Scenario: Block定義重用
- **WHEN** 不同 instances 共用 leaf handle，或某 virtual entity 無法唯一追回 leaf
- **THEN** 前者 SHALL 保留不同 instance 身分，後者 SHALL 保留具名缺項；不得依序號、幾何接近或兩個未知值猜配

#### Scenario: Leaf或Z證據遺失
- **WHEN** virtual entity 無法唯一追回 leaf／instance，或 transform／有效 Z 證據不足
- **THEN** SHALL 保留原始展開 geometry 及具名原因，不按 traversal order 猜配；補既有可證明的 producer 缺口，真缺項依 R5 未解，不呼叫舊算法。

### Requirement: R4 高程與人工authority只能由既有Workflow事實提供

Workflow SHALL 仍為正式高程、active／excluded、人工 overrides／pending、repair references、saved targets 與確認的 truth。普通分區／高程、確認、saved converted member、preserved subject 或 source binding 的存在 MUST NOT 單獨改變辨識算法或 physical geometry。Protected／unknown 的實際事實 MUST 保留，不因統一核心可計算而變成 auto-only 或取得採用權限。

高程數值相同、兩個 None、drawing Z、同 layer 或 XY 重合 MUST NOT 代替來源正規化所需的共同 owner／status 證明。這不新增正式關係的共同 owner／同分區條件：構件及宿主 SHALL 各自由既有 resolver 取得有效整數 mm，高程依既有 `same_member_elevation` 完全相等後仍須通過全部原有限幾何及採用硬條件。尚未有有效高程可保留可靠本體，但缺值／requires-review 不授權正式連接。排除來源只供必要來源／重播查核，不得形成 active formal、attachment 或 contribution。

人工本體／reference-template／adopted geometry 只能依 visible R6 的當次唯一重播保留；無唯一對應保留原 record、值、status／reference，requires-review 並阻止受影響 automatic 覆蓋／完成。相同規則適用 Resume、排除／還原及一般重建，不走舊算法代替證明，不變更既有 schema／fingerprint／commit boundary。

Authority 未證明的影響範圍 SHALL 依引用實際觸及的目前 CornerBrace root 決定（使用者 2026-12-11 決策）：引用的來源都仍存在於目前 DXF、但全部已不屬 CornerBrace layer 時，不保護也不影響任何目前 root；引用只觸及部分目前 root（其餘來源已不屬 CornerBrace）時，只有被觸及的 root 標為 authority 不完整；引用無法解碼、指向目前 DXF 不存在的來源、保存 payload 格式損壞或保存狀態不對應目前來源時，整份 Review 的 CornerBrace authority 仍為不完整。被觸及 root 的處理與原規則相同，不得因收窄而變成 auto-only 或取得採用權限。

#### Scenario: 相同高程owner且status可證明
- **WHEN** 有效高程從初始 0 mm 變成普通保存的 0 mm，幾何及有效設定不變
- **THEN** SHALL 使用相同核心、相同本體及端部規則，不因 elevation record 存在切換路徑

#### Scenario: Pending與protected人工state
- **WHEN** protected 來源具有可靠有限來源，且有明確人工本體／修補／target
- **THEN** SHALL 用同一核心評估目前幾何，另外驗證原決策；不得 automatic 改選或借核心成功清除 pending

#### Scenario: Active及excluded來源
- **WHEN** 排除來源被明確還原
- **THEN** SHALL 驗其自身目前來源並以當時構件重算關係，不復活舊 host／attachment，也不要求歷史連接完全相同

#### Scenario: 無法唯一partition
- **WHEN** 人工 target／owner 無法唯一分配或資料不足
- **THEN** SHALL 保留全部引用與具名未解，阻止不安全採用；不能只採用有利子集、改 auto-only 或切回舊算法

#### Scenario: 引用只影響實際觸及的root
- **WHEN** 已確認的 CornerBrace layer 改為其他用途後重新辨識，舊確認／人工引用只指向目前仍存在但已非 CornerBrace 的來源，或只觸及部分目前 root
- **THEN** 未被觸及的 root SHALL 維持原 authority 與完整證明並照常辨識；被觸及的 root SHALL 標為 authority 不完整並阻止採用；引用無法解碼或指向不存在的來源時 SHALL 維持整份 Review 不完整

#### Scenario: 相同值但owner不同或unknown
- **WHEN** 高程數值相同但 owner 不同／status 矛盾，或只有缺值／drawing Z
- **THEN** MUST NOT 僅以數值相同證明共同 normalization scope；SHALL 保留來源及理由，正式關係另驗各自有效高程與原幾何規則，不因 owner 不同直接拒絕，也不將 unknown／矛盾 status 當成有效高程。

#### Scenario: 不同分區仍可形成同高程連接
- **WHEN** 角撐與 Waler／Strut 各自屬不同 owner／分區，但 resolver 分別取得有效且完全相等的整數 mm，全部原有限關係及採用條件也成立
- **THEN** SHALL 允許該正式關係，不新增共同 owner 條件；此關係 MUST NOT 反向授權來源正規化合併、重分區或搬動 owner

#### Scenario: 缺值或待檢查不等於有效同高程
- **WHEN** 任一關係端點高程缺值／requires-review／無法唯一解析，即使保存文字數值相同或 drawing Z 相同
- **THEN** SHALL 保留原資料及具名 blocker，MUST NOT 建立正式同高程關係或補零；不同有效高程也仍拒絕連接

### Requirement: R5 資格不足必須回報具名結果而非切換舊算法

本 Requirement 的 fallback SHALL 僅指統一核心內的明確結果或合格模板 miss 後執行同一完整核心，MUST NOT 再指 runtime 舊辨識器。來源／幾何證據、人工採用保護、正式關係狀態 SHALL 分別提供可檢查理由；protected 本身不是幾何錯誤或改算法的理由。

系統 SHALL 完整檢查 root／constituents、role／usage、style／visibility、leaf／transform／Z、來源 owner、權限／activity 及有限 mapping，不將一個 partition 的 proof 提升為整 root。已存在 composite 的來源集合 SHALL 依 R1 的原來源／計算身分區分保留全部 constituent 與跨來源反證，補齊可證明的 aggregate input，不創造 joined owner、不拆掉問題 leaf，也不因 body=0 跳過來源 evidence。

只有 resolved style 不同或某個去重配對不成立、而完整來源及其餘邊界可靠時，SHALL 依 R2 保留獨立支持並繼續同一核心，MUST NOT 回報為整 root 幾何錯誤。Producer、完整來源 audit／trace 及下游 consumer SHALL 使用相同分離契約；不得只清 rejection reason、只保存未被 consumer 使用的 sidecar 或把一對去重成功冒稱全來源安全。

既有合法來源支援 MUST 經來源遷移驗收；不能把先前正常來源統一改成 unsupported 作退役。真正 nonfinite、退化、缺資料、矛盾、非唯一權限或未支援輸入 SHALL 保留原來源及穩定、具名未解結果，阻止受影響不安全採用；非預期 correctness failure SHALL abort staged。理由排序 MUST deterministic，不受 entity order 影響，不依 code／handle 清除工程問題。

模板專用完整性／獨立性 guard SHALL 與一般分組及工程 gate 分開；正常 miss 不新增工程 blocker，不改一般 winner，沿同一完整核心處理一次。T1–T8 對實際來源、全部組及未歸屬部分的保護不省略，scope／權限不共用。

#### Scenario: Composites保持共同evidence
- **WHEN** 舊路徑可處理多個 constituent 的完整來源集合，包含歷史六組索引
- **THEN** SHALL 以當次真實來源證明遷移至同一核心，保留跨來源 body／terminal／Ownership／未解 evidence；無法安全遷移時停止退役 gate，不保留舊 runtime 暗門

#### Scenario: 部分metadata完整
- **WHEN** 某部分具證據而其餘有真正來源缺失、矛盾或非唯一權限分配，而非僅不同已解析 style／不能去重
- **THEN** SHALL 如實保留逐項證據及未解，不能略過剩餘資料、first-match 或宣稱完整採用

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 本體集合／變換／獨立性不符合模板資格而來源本身可靠
- **THEN** SHALL 只拒絕該最佳化，使用同一完整核心，不切舊算法、不新增工程錯誤

#### Scenario: Entity order重排
- **WHEN** 相同來源與有效設定只重排 traversal
- **THEN** SHALL 保持相同資格／未解語意及 deterministic 理由，不用 ordinal 分配來源權限

#### Scenario: 矛盾證據
- **WHEN** 不同 producer 對 owner／usage／style／activity 提供矛盾事實
- **THEN** SHALL 保留 conflict 及具名理由，阻止不安全採用，不 first-match 或用舊算法選有利答案。

#### Scenario: 不同partition沒有同scope授權
- **WHEN** 已辨識出不同 role／visibility／elevation／authority partition
- **THEN** SHALL 保留分界與各自證據，MUST NOT 宣稱整體同 scope、跨 partition 合併或創 joined owner；來源集合仍按同一核心的證據契約處理。

#### Scenario: 整root直接代表及剩餘scope完整
- **WHEN** 所有 resolved style 差異被合法 direct groups 吸收，raw coverage 與其餘來源／權限／operation 證據完整
- **THEN** SHALL 保留全部映射並使用統一核心，但全部吸收不是進入核心的必要條件；同組另有獨立可靠支持仍依 R2 參與分析，正式採用另驗權限與關係。

#### Scenario: 去重局部失敗不拒絕完整可靠來源
- **WHEN** 同組部分 exact／近似去重成立，另一對支持因獨立 offset、超界或正 gap 而不能去重，但來源本身可靠
- **THEN** SHALL 保留未去重支持及全部 provenance 共同分析，不補 gap、不改 ε，也不新增整組 style／去重資格 blocker；真正多解仍按原工程 gate 阻擋

#### Scenario: 部分合格或缺資料
- **WHEN** 仍有 scope 差異、真實獨立支持誤合併、新候選漏列或 consumer／人工資料缺項
- **THEN** SHALL 列出具體來源與缺項並停止不安全採用／相應遷移 gate；不以局部成功、body=0 或舊 runtime fallback 結案。

### Requirement: R6 正式角撐入口必須統一並保留持久邊界

所有正式 CornerBrace 辨識入口 SHALL 使用同一有限支持核心；首次辨識、Review 重建、cached／disk Resume、排除／還原、direct Importer 與 repair 的來源查核 MUST NOT 再按 auto-only／protected／pending／unknown 或保存歷史選擇舊算法。幾何計算成功不授權正式採用；權限、高程、關係與完成 gate 仍分別驗證。Excluded 不產生 active formal。

所有原來源類別完成轉接、工程對照與生命週期 gates 前，MUST NOT 宣告 B 完成；正式切換後舊幾何 recognizer 與救援分支 MUST 不可由產品入口到達。舊保存格式的解碼／唯一 target 相容性 reader 可保留，但不得重新執行舊本體、近端板或舊 axis refinement 來生成另一份工程 truth。

Core correctness、coverage／selected ID、finite Terminal／Ownership、foreign operation 或其他非預期錯誤 SHALL 停止整次 staged 採用，保護 live World、Project、revision、人工／設定／確認，不以另一條算法成功掩蓋。模板正常 miss 與適用後當地失敗維持 T5 語意，不重搜換 winner。

原 DXF、raw source catalogue、人工／高程數值及 record、schema／payload 結構 MUST 保持。Private bundle／proof／view／operation token／guard MUST NOT 被持久化，不加 persistent alias／cache／UI 開關。Derived cache 缺少或不符目前 policy／context 時 SHALL 隔離重建並保留 saved intent；Completed Project Open／Save 不自動重辨識。

歷史全 legacy、67／82 或其他 mixed-route gate SHALL 僅作原階段證據，不再授權當前雙軌。工程派生差異須依 core R9／R10 逐項驗收，不能用數量、舊 oracle 或 scope 旗標替代證明。

#### Scenario: 整合完成後按實際proof分流
- **WHEN** 同一來源、有效設定及人工決策經初辨、恢復或還原
- **THEN** SHALL 使用同一工程判定規則，不因保護紀錄多寡改本體／Terminal／Ownership 答案

#### Scenario: Fallback沒有core呼叫
- **WHEN** 檢查正式程式碼並執行所有正式入口回歸
- **THEN** 舊 recognizer／近端板／legacy refinement SHALL 已不存在於正式程式碼、也不被任何模組匯出；正常、protected、composite 及 direct Importer 回歸 SHALL 仍通過；不得靠重新命名或私下複製算法規避

#### Scenario: Canonical正確性失敗不偽裝fallback
- **WHEN** 統一核心或必要證據發生非預期錯誤
- **THEN** SHALL 丟棄 staged 結果並保留完整 live state，不以舊路徑、部分 root 發布或清空人工資料成功返回

#### Scenario: 新政策不繞runtime及持久boundary
- **WHEN** Pause／Resume 遇到無 guard 或舊 policy 的 derived cache
- **THEN** SHALL 拒絕該 cache、依同一核心重建，保留原人工／高程／設定，無新增 schema 或跨 operation 成功權限

#### Scenario: 完整safe proof仍走legacy
- **WHEN** 檢查歷史以完整 proof 仍走 legacy 的階段限制，並執行本案統一正式切換
- **THEN** 歷史標題 SHALL 僅保留為追溯；當前可靠輸入 MUST 依共同核心，不再因該歷史 gate 保留正式舊算法。

#### Scenario: Fallback不變成新工程問題
- **WHEN** 只有普通保存／protected 標籤或模板最佳化缺證，但沒有新增工程錯誤
- **THEN** SHALL 保留真實保護及具體證據，不將該標籤／模板 miss 冒稱幾何失敗；實際來源缺項依 R5 未解，不用舊算法救援。

#### Scenario: 序列化完全不變
- **WHEN** Project／Review／debug serializer 或 Pause／Resume 執行
- **THEN** SHALL 保持 payload schema／欄位結構與原人工／高程 record／數值，不序列化私有 proof／tokens；合法派生內容依 core R9／R10 逐項驗收。

#### Scenario: 政策或schema必須改動時停止
- **WHEN** 統一既有來源需要新增工程政策、改 schema／通用框架、偽造 owner 或降低人工權限
- **THEN** SHALL 停止受影響 gate，提供具體矛盾供 review，不以本案 B 範圍為由任意擴張工程政策。

#### Scenario: Gate 1只產生候選proof
- **WHEN** 只有歷史 Gate 1 分類、舊 snapshot 或尚未通過本案來源／人工／生命周期 gates
- **THEN** SHALL 不將歷史分類當成目前採用授權；正式切換按本案驗收進行，不能藉舊 67／82 保留 runtime 雙軌。

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 T1–T8，或其模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別使用合格局部幾何最佳化或同一完整核心；原來源／權限／有限覆蓋與真正阻擋 MUST 保持，不切換舊辨識器。
