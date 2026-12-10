# dxf-corner-brace-visible-finite-support Delta

## 閱讀導航

- **P0 現在必讀**：各修改Requirement開頭的適用分界；共同資格見[模板T1／T2／T7／T8](../dxf-corner-brace-block-body-template/spec.md)及[分組G1／G3](../dxf-corner-brace-body-group-selection/spec.md)。
- **P1 實作前閱讀／條件式閱讀**：[design D1–D7](../../design.md)、[tasks Stages A–G](../../tasks.md)，依實際修改consumer閱讀下方完整規則／scenarios。
- **P2 需要時再讀／可先跳過**：未改的完整列舉、resolver及歷史gates／數量；歷史階段條件不能當成本次當前route或模板資格。

## MODIFIED Requirements

### Requirement: R4 Junction與terminal ownership必須分開證明

T8合格完整集合只可省略重型graph／contour／outline／Ownership， SHALL 保留當地Terminal cuts／carrier／finite junction witnesses及全部原raw trace。首次獨立性只表示各組無相互影響，不等於端板已proved；實際執行的所有junction／cuts／polygon／continuation仍遵守下文規則，不用當地關係成功作歸屬證明。

本次變更 SHALL 僅涵蓋模板專用安全資格及其省略例外，一般分組缺口修補與新的端板假設分類另案處理。新資格miss SHALL 保留目前完整辨識、既有可用本體模板、原一般選擇與diagnostics；不得將未能證明可重用誤報為工程錯誤，也不得把視覺端板解釋作新增刪候選權限。

系統 SHALL由可見有限支持的實際intersection建立junction，不需hidden short endpoint。Terminal cut SHALL由同scope實際transverse finite coverage與兩selected rails的同端finite contacts界定；任意covered fragment endpoints MUST NOT成為物理terminal boundary。Carrier超出cut的真實coverage MUST保留，不能裁掉以製造端板。

Junction或terminal cut MUST NOT單獨授權ownership、body eligibility或正式connection。系統 SHALL保留既有完整非自交finite contour、雙rail同端錨定、真正板外continuation、全部body支持、競爭反證、唯一無循環ownership與engineering gates；不得補邊、用無限延長或hidden票數消歧。零端板不應單獨否定原本合格body。

#### Scenario: T接點表達不變
- **WHEN** 同一branch接長線中段、fragment endpoint，或另增／移除covered short，有限可見聯集相同
- **THEN** junction SHALL一致，graph小edge不應消滅direction seed

#### Scenario: 長carrier與hidden terminal short
- **WHEN** 長transverse carrier與兩rails具有同端finite contacts，而covered short只重畫contacts之間範圍
- **THEN** terminal cut語意 SHALL相同，carrier真正外側延續 SHALL保留，MUST NOT因short另給一份端板證據

#### Scenario: Junction不代表唯一定板
- **WHEN** junction存在但輪廓缺邊、同板多宿主、板外continuation不足或component有競爭分解
- **THEN** 系統 MUST NOT依junction排除body，SHALL保留競爭假設及ambiguity／unresolved

### Requirement: R7 Diagnostics與ambiguity必須反映canonical工程問題

T8 SHALL 如實投影所有已綁定組、本體、當地cuts／來源／admission／relationship、首次獨立性依據與重型分析未執行，不假造未列舉候選。可靠本體的當地失敗依T5維持該組blocking unresolved，不重搜、不刪其他組。完整來源未證明、真跨組問題或誤差資格不足者保留完整路徑，不能按代碼／handles刪真正工程diagnostics。同INSERT可信不同組的來源多模型誤報只依當次唯一單位證據處理，不全面豁免同handle。

在具實際完整proof的canonical branch，同scope同physical body的不同raw proofs SHALL不產生額外duplicate component warning；真正不同的工程構件／source identities仍依既有規則診斷。該branch的Diagnostic SHALL依canonical工程subject與問題定owner、保留全部相關handles及coverage證據、採deterministic問題／physical subject順序。MUST NOT用fragment count、first source或事後依code刪警告維持舊數量。

Canonical branch真問題維持、等價proof重複合併、representation-only假警告消失、owner重定位只在有工程證明時成立；不得將這些canonical合併／重定owner政策套到legacy fallback。真正多body／terminal／ownership解 SHALL保持ambiguity／unresolved；表示only split或浮點路徑不能新增工程ambiguity。

對具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 單位，Body 唯一性 SHALL 按完整度選擇結果判斷；其成功 winner 所屬的落選及前段停止解釋 SHALL 依 G4 保存為非阻擋 typed 調查紀錄。單位同分、無 winner、不同 active 單位的真實 terminal／ownership 衝突及人工／高程／authority blocker MUST 保持。缺少新分組證明者 SHALL 維持原路徑及原結果，MUST NOT 僅因缺證新增 blocker，亦不得解除原有 blocker。此變更不將落選判成等價表示或已證明端板，亦不改 admission verdict；不得按 code／root／handles 刪訊息。對舊人工target無唯一映射者 SHALL停止自動採用要求review。Y05新增契約expected MUST逐root／body／warning先核對，不得把277→276、454→455或60支相同當成自動核准。歷史 tolerant-equivalence／B2 核准不因此重開；本次模板專用資格及G1–G5狹義例外 SHALL 對照 Stage A 的 prospective physical mapping／diagnostic ordering，Stage F 再比對實際結果，不改一般分組或要求再次核准相同政策。

同一unresolved來源的非等價body interpretations MUST保留各自有限支持與競爭證據，不能僅因midline接近就當成多個已合併正式工程構件，產生DUPLICATED_COMPONENT或丟失body evidence。這不取消真正不同正式構件的既有duplicate診斷；不得事後按code清訊息。

對legacy fallback root，本R7 SHALL僅控制「unresolved candidate consolidation是否產生正式user-facing duplicate warning」。對相同輸入及既有狀態，原legacy geometry、原fragments、RailTracks、body hypotheses／原body evidence、width、handles、boundaries、selection、terminal、ownership及relationship結果 MUST全部保持；MUST NOT用canonical physical identity重新合併legacy bodies、改寫其原候選處理、刪除BODY_UNRESOLVED、競爭hypotheses或ownership evidence，亦不得搬移任何warning的root／owner或以canonical subject重排剩餘工程diagnostics。

只有既有structured stage／body resolution／formal membership evidence足以證明某duplicate emission只是非正式unresolved candidate consolidation時，fallback producer才 SHALL不生成該正式duplicate warning，並可保留非正式structured/debug事件；其餘工程diagnostics全文、owner、handles與相對順序 SHALL保持。沒有足夠structured evidence時 SHALL保留原工程證據及原warning，停止該producer驗收並列出證據缺項；MUST NOT使用code／root／handles名單事後刪除、猜測分類，或藉canonical重建／合併fallback geometry補證明。

#### Scenario: Raw overdraw不是重複構件
- **WHEN** 實際proved的canonical branch在同physical support新增covered或reverse duplicates且沒有額外工程構件
- **THEN** 系統 MUST NOT僅因此新增DUPLICATED_COMPONENT，SHALL保留所有來源trace

#### Scenario: 真正多解不靠hidden票數解除
- **WHEN** 實際proved的canonical branch中，G1／G2 後仍有兩種非等價同分 Body、active Bodies 有真實 ownership 多解，或未取得安全單位證明且原流程本已 unresolved
- **THEN** 任意新增covered endpoint／重複線或改entity order MUST NOT選出唯一答案，SHALL保持unresolved
- **AND** 原流程可成立但未取得新分組證明者 SHALL 保留原結果，不因本 scenario 新增 blocker

#### Scenario: Y05預期差異須先核准
- **WHEN** 歷史 tolerant-equivalence 契約中的 178D／18AF／19D4 body 或 warning owner／數量差異尚未核准，或本次 B2 出現 G1–G5 政策外的新差異
- **THEN** 系統 SHALL 保留逐筆 physical 對應、工程原因與正式 expected 順序供 review；未核准的政策外差異 MUST NOT 進入 production，golden MUST NOT 因本 change 改寫
- **AND** 本次已核准 B2 政策內的預期差異 SHALL 在 Stage A 隔離 counterfactual 落盤並技術核對後才接 production，Stage F 再對照實際結果；不得把未落盤的規劃數字當證明，亦不重新要求使用者核准相同政策

#### Scenario: 多解候選不是已合併的正式構件
- **WHEN** 同source body仍unresolved且沒有正式CornerBrace，通用近軸線dedup只是合併其候選interpretations
- **THEN** 系統 MUST保留多解body evidence與原root unresolved owner，MUST NOT產生「正式工程構件已合併」warning或把該warning移至另一root；完整新D3下的總數未驗證前不得用441／290等條件式數量更新golden

#### Scenario: Fallback只改候選duplicate warning emission
- **WHEN** root為legacy fallback，且既有structured evidence完整證明某duplicate emission只是unresolved candidate consolidation而非正式工程duplicate
- **THEN** producer SHALL只不生成該正式duplicate warning，保留其非正式事件與全部原legacy geometry／fragments／RailTracks／body hypotheses／width／handles／boundaries／selection／terminal／ownership／relationships／競爭證據／BODY_UNRESOLVED；MUST NOT改owner或以canonical physical identity合併legacy bodies

#### Scenario: Fallback分類缺乏structured證明
- **WHEN** fallback root無足夠structured evidence區分正式工程duplicate與非正式candidate consolidation
- **THEN** SHALL保留原工程證據、原warning及原owner，停止該producer驗收並列缺項；MUST NOT按code／root／handles刪warning、猜配分類或重建canonical body以改變fallback結果

#### Scenario: 成功單位保留落選停止事實
- **WHEN** G1／G2／G3 及最終關係均成功，且某停止 Body 可唯一歸入該單位
- **THEN** 系統 SHALL 保留其原 verdict、原因、owner／handles／來源及 winner 對應為調查紀錄，不生成另一支角撐的完成阻擋
- **AND** 同 root 未證明部分與其他角色的真實錯誤 SHALL 保持

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R9 原始事實與人工資料保全且automatic證據完整重算

本次 SHALL 保留全部原來源、每root自己的支持producer／audit及每組當地cuts／工程關係。僅T1–T8已完整適用且獨立的一組／多組後續集合省略完整body搜尋／排名與重型端部分析，明示未執行；首次完整建立仍完整列舉，新資格miss依T5保留目前辨識及既有可用本體模板／完整後段，需要完整列舉的原路徑仍完整執行。整集合原子採用，不局部新集合／局部完整混用。未知／共享／未歸屬獨立本體、人工／高程／權限及指紋保護不享例外。下文近似重線／B2歷史清冊與gates依其原完整路徑快照適用，不將602或67／82當目前基線與授權。

近似重線依R2正規化後，系統 SHALL從新的physical finite supports完整重新列舉direction seeds、所有合法maximal RailTrack windows、全部track pairs／raw bodies／structured evidence，並完整執行terminal full carrier／cut、contours／outlines、ownership、relationships、ambiguity／unresolved及diagnostics。新結果 SHALL不依entity／handle／first-match／輸入順序，反向及重排保持工程語意。25mm windows、width／midline計算、terminal／ownership winner及其他工程gates MUST NOT改變。

舊automatic body candidates及其衍生terminal／ownership／relationship／diagnostics SHALL可消失、合併、重組或由不同候選取代，MUST NOT要求每個舊automatic候選有唯一保留counterpart，不以舊集合限制新完整列舉。MUST NOT為保留舊候選補列較窄window子集合、補回舊body、調ε、改25mm／width／midline或golden。原16筆178D×6／18AF×4／18B1×4／19D1×2及14筆18B0×6／1941×6／19D3×2 SHALL逐root驗原始保全、新集合完整重算、獨立supports分開及人工引用安全；原failure evidence保留歷史，不要求一對一automatic counterpart。

全部原DXF fragments的handles／segment IDs／binary64 endpoints／layer／linetype／Block lineage／transform／direction／原有限coverage SHALL完整保存。Root／role／usage／elevation owner/status／authority／activity／excluded／protected／pending／operation context SHALL保持原事實。Direct tolerant groups SHALL逐member對既有代表合格，真正獨立supports保持分開，任何正gap不橋接、原authority不擴張；不合格或無完整scope不得採用。所有新consumer SHALL可回查同一原raw finite coverage，不能只保存sidecar或只驗formal數量。

新automatic工程線／點、source alternatives及diagnostics SHALL依新完整subjects正確產生，來源／角色／valid_for／entity type可追溯；未引用的舊automatic選項不要求保留。新真正多解依新supports保持，unresolved僅在新完整證據可解決時消失，MUST NOT在出口按code／root／handles刪診斷。

Manual records、reference templates、body selections、adopted geometry、elevation values/status、confirmations、pending／excluded及Resume／recovery資料 SHALL完整保存。若舊候選被人工引用，僅在當次真實raw／leaf／authority trace、body角色及明確relationship可唯一對應新正式target且fingerprint有效時續接。無唯一mapping SHALL保留原record／reference／adopted geometry／value／status／owner，標示requires-review並阻止automatic覆蓋及完成；MUST NOT nearest／first-match／ordinal／geometry猜配或繞過fingerprint／changed-content recovery。Automatic豁免不適用人工資料。

Runtime witnesses SHALL僅屬同operation，不加schema／persistent alias／cache，不縮減正式原來源資料。Repair／selection／template／elevation／confirmation／cached及disk Resume／recovery／atomicity／serializer SHALL驗證。Gate 1 SHALL僅產生proof及R1候選分類，正式route維持67／82、tolerant正式calls=0，完成後停止待Gate 2 review。

#### Scenario: 舊automatic無counterpart仍完整重算
- **WHEN** 合格近似正規化使舊automatic body或其terminal／ownership／diagnostics消失或重組且沒有一對一counterpart
- **THEN** SHALL驗原raw／authority保全及新支持集合完整重算，不將此差異單獨列Stop Gate，不補舊window子集合

#### Scenario: 真正獨立支持與新列舉完整性
- **WHEN** 178D等案例中support35與36相隔約25mm且遠超ε，或新supports有多個合法maximal windows
- **THEN** SHALL保留獨立supports分開及所有合法新windows／pairs／bodies，完整執行terminal／ownership；誤合併或漏列 SHALL停止review

#### Scenario: helper保存raw仍不足
- **WHEN** normalizer有raw但新terminal carrier／catalogue／ownership／人工consumer無法追回原coverage或角色
- **THEN** SHALL不可R1，不因formal=0或舊automatic不需保留而跳過新完整證據

#### Scenario: 人工引用消失候選且mapping不唯一
- **WHEN** 舊automatic候選被manual／template／selection／elevation引用但沒有當次唯一raw／leaf／authority及relationship mapping
- **THEN** SHALL保留原record／reference／adopted geometry／value／status、requires-review並阻止automatic覆蓋及完成，不按geometry／nearest／ordinal猜配

#### Scenario: Fingerprint或Resume不相容
- **WHEN** DXF內容改變或derived cache不符當次policy／context
- **THEN** SHALL沿既有changed-content recovery及isolated rebuild保留人工／高程／confirmation，不用新physical key繞過fingerprint或持久化alias

#### Scenario: 新automatic多解及診斷
- **WHEN** 新支持完整重算仍有真正多解、未解ownership或relationship錯誤
- **THEN** SHALL依既有winner政策保留新ambiguity／unresolved及正確subject／owner／handles／ordering診斷，不以舊候選豁免刪除新反證

#### Scenario: Gate 1不授權activation
- **WHEN** private proof及R1候選分類完成而Gate 2尚未核准
- **THEN** SHALL保持正式67／82及tolerant正式calls=0，不跑Stage F、不更新正式docs／sync／archive，停止待review

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持
