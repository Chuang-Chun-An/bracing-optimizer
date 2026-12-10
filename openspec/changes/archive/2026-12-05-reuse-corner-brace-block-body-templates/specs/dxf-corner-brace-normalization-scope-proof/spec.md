# dxf-corner-brace-normalization-scope-proof 變更規格

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的模板例外；完整行為先讀[模板規格 T1–T7](../dxf-corner-brace-block-body-template/spec.md)。
- **P1 實作前閱讀／條件式閱讀**：原 Requirement 全文與 Scenarios，配合[設計 D1–D6](../../design.md)。
- **P2 需要時再讀／可先跳過**：本檔未修改的原規格 Requirements；原完整演算法保持。

## MODIFIED Requirements

### Requirement: R1 Scope證據必須可追溯且只屬當次operation

當次 scope／authority 證據仍 MUST 限於本 root，不跨 root 搬移。僅 dxf-corner-brace-block-body-template T1–T7 允許同 operation 不同 INSERT 共用純局部本體幾何及定義內來源索引；這不合併 root／owner，也不使第一支 proof 授權第二支。相同 immutable root 證據通過一次獨立完整結構檢核後 SHALL 可按 T3 重用該事實，每次仍驗 active owner、fingerprint、current context／elevation／authority／activity、實際引用與依賴，不 persistent。下文「不cache」限制 scope 授權的搬用，不禁止此狹義 root 結構檢核重用。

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

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: R5 Eligibility必須保守且提供穩定的整root fallback理由

模板路徑 SHALL 額外符合 dxf-corner-brace-block-body-template T1–T5；本 Requirement 的 R1/R2/R3/R4 歷史分類、全部新候選完整重算等規則 SHALL 適用完整辨識。成功模板套用者只省略本體候選搜尋與排名，各自的 raw／physical supports、style 吸收、scope、Terminal／Ownership／relationship 仍須證明；不以同圖塊清除 style／lineage／authority 理由。散線、composites、多來源單位及未支援變換仍回原路徑。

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

對resolved style狹義例外，proof SHALL明列被吸收的原partitions／groups、每raw的direct representative及原coverage、剩餘scope一致性、完整authority／elevation／activity owners/status及有效operation context。76個Block roots SHALL逐root分類：R1為全部style差異吸收且剩餘scope、新支持全部候選／terminal／ownership／relationship／diagnostics完整重算，原始與人工高程／confirmation／Resume及當次proof完整通過；不要求舊automatic counterpart；R2為部分近似成立但仍有其他scope差異；R3為真正獨立原始有限支持誤合併或新流程漏列合法候選；R4為來源／authority／operation或人工資料不足。僅R1可新增canonical，R2–R4整root legacy，不預填143／6或把舊T2直接視為R1。

6個composite roots SHALL整組legacy且不屬第一階段啟用範圍；只讀盤點可記錄既有共同owner事實並提未來建議，MUST NOT創造joined owner、改grouping、拆leaf或partial canonical／legacy，也不能因body=0跳過unresolved／source evidence。

#### Scenario: 整root直接代表及剩餘scope完整
- **WHEN** 所有resolved style差異由合格groups吸收，全部raw coverage／剩餘scope／人工高程及operation gates通過
- **THEN** SHALL可分類R1並提供逐項proof，正式caller仍須遵守R6整合gates

#### Scenario: 部分合格或缺資料
- **WHEN** 仍有scope差異、獨立原始支持誤合併／新候選漏列或consumer／人工資料不足
- **THEN** SHALL分別分類R2／R3／R4、列具體原因並整root legacy，不做部分啟用

#### Scenario: Composites保持共同evidence
- **WHEN** 65／59／8／20／2／2 constituents六組缺完整aggregate proof，即使whole core零body或geometry連通
- **THEN** SHALL保持整組legacy及跨來源body／terminal／ownership／unresolved／source evidence，不創造owner或拆leaf啟用

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: R6 完整proof亦不得改變正式辨識或持久輸出

新增模板正式路徑 SHALL 依 dxf-corner-brace-block-body-template T1–T7 的獨立資格與驗收啟用。下文對原幾何／完整列舉／全欄位不變的規則 SHALL 繼續適用非模板與完整 fallback；成功套用者的幾何差異及實際候選紀錄僅依 T6/T7 例外，不授權其他政策改動。預期模板不適用或當地 gate 未通過 SHALL 清除暫存套用結果並完整辨識該 root 一次；這不是替換原 winner／輪試落選 Body。Corrupt provenance、來源檢核錯誤或非預期 exception 仍 MUST 停止 staged 採用，不偽裝成功 fallback。舊 derived cache SHALL 由私有 runtime policy guard 隔離重建，不改 schema／人工狀態。

Scope metadata 本身 SHALL只描述原有來源與 Workflow 狀態，不得改變既有 geometry、group、人工 record 或工程結果。完整 proof 本身 MUST NOT授權啟用 canonical recognition；未完成 `integrate-corner-brace-visible-support-review-compatibility` 的人工／高程／Resume、diagnostic producer 與核心完整驗收 gates 前，所有正式入口 MUST維持 legacy、canonical calls 為0。

上述整合 gates 通過且正式接線獲准後，只有當次完整同 scope、active、auto-only 且可完整建立 canonical 輸入的 root SHALL可由既有 consumer 使用 canonical core。Protected、pending、excluded、unknown、缺 metadata、矛盾、非唯一 partition 或正常 unsupported input MUST整 root legacy fallback，不做部分啟用；不得以歷史 oracle、67 proved／82 fallback snapshot、同 layer、None 或幾何重合代替實際 proof。除R2／R5明列近似重畫style吸收例外外，Eligibility、metadata producer與R1–R5 authority政策 MUST保持。新增tolerant路徑 SHALL先通過誤差、原始事實保全／新完整重算／consumer及人工高程gates，只允許當次完整R1；不能用152pairs、67／82或預計143／6當資格。

Fallback SHALL保持原 fragments、geometry、RailTracks、body hypotheses／原body evidence、width、handles、boundaries、selection、terminal、ownership、relationships與人工 state。Visible-finite-support R7對fallback僅決定有完整structured證明的unresolved candidate consolidation是否生成正式duplicate warning，不授權canonical physical identity合併、geometry／body變更、刪競爭／ownership／BODY_UNRESOLVED證據或搬root／owner。無足夠structured證明時 SHALL保留原工程證據及原warning並停止producer驗收，不事後按code／root／handles名單刪除。Scope reason 本身 MUST NOT新增 user warning／blocker。Core correctness failure、無法追溯 finite coverage 或非預期程式錯誤 MUST停止 staged 採用，不能轉成成功 fallback。

原 DXF、source geometry／catalogue、Project／Review payload 結構及 schema SHALL保持；scope records／reasons、canonical bundle／view MUST NOT流入持久或 debug serializer，不新增 schema 版本／欄位、persistent cache、UI／public 開關或通用 framework。正式工程派生內容僅能出現已核准的 branch-specific 變化；人工／高程數值、record 及 fingerprint／交易權限 MUST保持。全部 canonical oracle 與真實 mixed-route expected MUST分開驗收，不能宣稱正式結果無條件為513／290或與 legacy 全欄位一致。

#### Scenario: 完整safe proof仍走legacy
- **WHEN** evaluator 已證明完整 same-scope auto-only root，但整合 gates 或正式接線授權尚未完成
- **THEN** 正式辨識 SHALL仍呼叫原 legacy 流程，canonical recognizer 呼叫次數必須為0，geometry 及工程輸出不變

#### Scenario: Fallback不變成新工程問題
- **WHEN** Metadata 缺失或 protected 而產生 fallback reason
- **THEN** 只有私有 scope record 記錄 reason，SHALL保持 legacy geometry 與人工權限，MUST NOT因 proof 失敗新增診斷；候選 consolidation 的非工程 warning 則依 R7 producer 契約處理

#### Scenario: 序列化完全不變
- **WHEN** 執行既有 Project／Review／debug serializer 或 Pause／Resume
- **THEN** Payload schema／欄位結構及原 manual／elevation record 與數值 SHALL保持，不得因 dataclass 遞迴序列化多出 scope records／fallback reasons；合法新派生結果與既有 signature 欄位內容依已核准 branch-specific 契約驗收

#### Scenario: 政策或schema必須改動時停止
- **WHEN** 實作需 schema／通用 framework、取不到既有 Workflow authority、metadata 改寫來源語意、unknown/protected 可能成 safe，或需修改 D1/D2/D3/B1/B2 政策
- **THEN** SHALL停止並提出具體矛盾供 review，不自行擴 scope、遷移、降低人工權限或放寬 proof

#### Scenario: 整合完成後按實際proof分流
- **WHEN** 整合 gates 與正式接線均已獲准，當次 root 具有完整相符 proof、active auto-only authority 及可建立的有限輸入
- **THEN** SHALL僅對該 root 啟用 canonical recognition；其他 root 保持整體 fallback，不能借用此 root 的 proof

#### Scenario: Canonical正確性失敗不偽裝fallback
- **WHEN** 已進 canonical 的 root 出現 union／frame／coverage／selected-ID／terminal／ownership correctness failure 或非預期 exception
- **THEN** MUST停止該 staged 採用並保留原 live Review／Project 及 failure evidence，不得以 legacy 成功掩蓋

#### Scenario: Fallback沒有core呼叫
- **WHEN** root為R2／R3／R4、composite、protected／pending／excluded／unknown或缺當次完整proof
- **THEN** SHALL整root legacy且canonical core calls為0，原geometry／候選／terminal／ownership／relationship／diagnostics保持原branch契約

#### Scenario: 新政策不繞runtime及持久boundary
- **WHEN** Resume或caller遇到不符tolerant政策／context的derived cache
- **THEN** SHALL沿原guard拒絕並隔離rebuild/replay、保留人工高程，不加schema／persistent alias／cache；core correctness failure仍停止staged adoption，不轉成功fallback

#### Scenario: Gate 1只產生候選proof
- **WHEN** tolerant private proof producer取得完整resolved style吸收事實及原始authority而Gate 2未授權
- **THEN** SHALL只記operation-local候選proof／R分類，原scope decision及正式67／82不改，tolerant正式core calls為0；不得偽造live owner或以R1名義activation

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

