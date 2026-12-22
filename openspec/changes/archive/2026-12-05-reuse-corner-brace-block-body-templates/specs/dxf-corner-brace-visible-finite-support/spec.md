# dxf-corner-brace-visible-finite-support 變更規格

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的模板例外；完整行為先讀[模板規格 T1–T7](../dxf-corner-brace-block-body-template/spec.md)。
- **P1 實作前閱讀／條件式閱讀**：原 Requirement 全文與 Scenarios，配合[設計 D1–D6](../../design.md)。
- **P2 需要時再讀／可先跳過**：本檔未修改的原規格 Requirements；原完整演算法保持。

## MODIFIED Requirements

### Requirement: R1 同scope的可見有限支持必須具有表示不變性

本 Requirement 的 root／scope 正規化與表示不變性保持；另允許 dxf-corner-brace-block-body-template T1–T7 的純局部本體幾何於同 operation 的合格 INSERT 間重用。此例外不搬移 scope／authority、不跨 root union；成功模板實例按 T7 容許與逐 root 重選的幾何差異，原 raw／人工資料仍完整保存，未命中與 fallback 保持原契約。

本契約屬DXF recognition product policy，MUST NOT改變Solver或既有材料hard constraints。系統 SHALL 僅在相同既有CornerBrace root、role/用途、elevation scope、已解析visible style/visibility及人工authority boundary內正規化；僅對本能力R2完整直接代表證明吸收的resolved style重畫差異允許狹義例外，其他root／role／usage／elevation owner/status／authority／activity／operation及visibility／lineage證據仍須完整一致。無法證明相同scope時 MUST 保留原fragments並使用原處理，不得以兩個缺值或幾何重合推定同scope。

同scope相同visible finite support的exact duplicate、reverse duplicate、covered、部分相交及exact adjacent表達 SHALL 得到相同physical body幾何、width、terminal語意、工程關係、ambiguity／unresolved及diagnostic工程問題／owner／順序；trace payload SHALL 如實反映原來源變動。系統 MUST NOT跨不同root或loose-source roots創造新group。

#### Scenario: 同可見支持不同overdraw
- **WHEN** 同scope只新增或反轉完全重疊fragment，visible finite support不變
- **THEN** 工程判定及physical target SHALL 不變，新增來源只進provenance

#### Scenario: Scope不足或不同
- **WHEN** 重合fragments屬不同root、role、高程、visible style或人工authority，且不符合R2狹義例外，或無足夠scope資料
- **THEN** 系統 MUST NOT合併，SHALL保留原流程及來源，不能把缺少資料當作相同scope

#### Scenario: 有一對近線不代表全root安全
- **WHEN** 某root有合格近似pair，但剩餘來源仍有其他scope差異或proof缺項
- **THEN** SHALL保存逐來源證據並整root legacy，MUST NOT以單pair替代整root proof

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: R3 方向與width必須基於唯一continuous finite support

本 Requirement 的完整 seed／frame／offset 積分 SHALL 適用完整辨識與模板建立者。只有 dxf-corner-brace-block-body-template T1–T7 合格套用者 SHALL 用模板的 selected 本體局部幾何取得 width／midline，不在每個 INSERT 重新找方向、列舉候選或排名；當地 selected source finite coverage 與 visible length 仍須獨立取得，不把模板量測當成 raw 支持合併或 gap 覆蓋。

同scope maximal continuous physical support（exact union或R2已證明之既有近似重畫代表）長度`>=100.0 mm` SHALL可提供direction seed；小於100mm不能獨立提供。Graph分割後小edges MUST NOT重新套用seed門檻。正gap兩側線長 MUST NOT相加成單一seed；短supports仍可按既有規則加入其他已成立方向。

每track offset SHALL以唯一physical有限線形的弧長積分平均計算：每canonical interval以真實有限長度加權其兩端normal offset平均值，同線overlap只算一次、gap不貢獻長度。MUST NOT按原fragments、duplicates、covered來源或canonical interval數投票。不同offset的真正可見支持各自參與；計算一個Body的separation及midline時，兩selected tracks SHALL投影至同一Body canonical normal／共同frame後比較，不得直接相減不同normal相對原點的offset。固定canonical計算順序 SHALL消除entity order依賴。既有`2°`、`25 mm` spread、`250 mm < width <=600 mm`、每端connection extension `<=600 mm`及expected slenderness `>=3`門檻 MUST保持；舊逐軌coverage與逐gap occluder資格 SHALL由`dxf-corner-brace-occluded-rail-recognition`的新visible-length admission取代。

Direction hypothesis成立 SHALL仍由同root／scope合法maximal continuous supports提供seed，沿用完整列舉與既有方向規則。特定Body的共同frame／canonical normal SHALL只由該Body實際selected physical rail supports決定，按最長continuous interval、等長exact geometry key及由幾何決定正負號的deterministic rule建立；MUST NOT使用未選root支持、fragment IDs、handles、entity order或multiplicity。兩selected tracks的offsets、separation、midline及width SHALL全部在該共同frame計算。Selected supports MUST NOT重新要求各自`>=100 mm`；root合法seed已成立時，短supports SHALL仍可形成provisional Body，之後只依正式Body admission規則判定。

#### Scenario: Root seed與Body frame分離
- **WHEN** root合法continuous seed已建立方向，Body實際selected supports皆短於`100 mm`，或root另有較長但未選支持
- **THEN** 短selected supports SHALL不因seed門檻再次被淘汰；Body frame SHALL只由selected physical geometry決定
- **AND** relationship量測 SHALL使用Body共同frame，不能混用root與Body station

#### Scenario: 600 mm與8乘75 mm
- **WHEN** `600 mm` continuous support分別由單段、8×75 mm exact adjacent、正反向混合或nested Block展開構成
- **THEN** 各表達 SHALL提供相同direction seed及相同physical-support length

#### Scenario: 100 mm等號及graph分割
- **WHEN** continuous support恰`100 mm`而graph把它切成兩條`50 mm` edges
- **THEN** 原support SHALL仍可seed；真正小於`100 mm`的獨立support不得靠多段總長seed

#### Scenario: 兩側fragmentation不同
- **WHEN** 正常角撐一側或兩側rails拆成exact-adjacent fragments，其他工程證據不變
- **THEN** Body／width／visible union／Terminal／Ownership工程結果 SHALL與continuous rail相同

#### Scenario: Covered票數不得改width或visible length
- **WHEN** 同一track新增任意同線covered fragments
- **THEN** offset、separation及visible union SHALL不變，overlap不得重複增加證據

#### Scenario: 不連續interval按實際長度貢獻
- **WHEN** 同一selected support含多個不連續finite intervals
- **THEN** offset weighting與visible union SHALL只加總各實際interval長度，gap不貢獻長度
- **AND** interval切段或covered provenance MUST NOT改值
#### Scenario: Root seed與body frame分離
- **WHEN** root合法continuous seed已建立方向，body實際selected supports皆短於100mm，或root另有較長但未選的支持
- **THEN** 短selected supports SHALL不因缺seed再次被淘汰；body共同frame SHALL只由其selected physical geometry決定，未選支持、來源重排或overdraw MUST NOT改body frame／length-weighted width
- **AND** body測量投影 MUST NOT回寫root RailTrack hypothesis／coverage projection或改變既有body-selection評分規則；relationship測量 SHALL使用body共同frame，不能混用root與body的station
#### Scenario: 600mm與8乘75mm
- **WHEN** 600mm continuous support分別由單段、8×75mm exact adjacent、正反向混合或nested Block展開構成
- **THEN** 各表達 SHALL提供相同方向seed；其他條件相同的body／terminal判斷 SHALL相同
#### Scenario: 100mm等號及graph分割
- **WHEN** continuous physical support（同上R2）恰100mm而branch把它切成兩條50mm graph edges
- **THEN** 原support SHALL仍可seed；真正小於100mm的獨立support MUST NOT僅靠多段總長seed
#### Scenario: Covered票數不得改width
- **WHEN** 同track在offset0及20mm有等長visible supports，另一track在300mm，新增任意同線covered fragments
- **THEN** 第一track offset SHALL固定10mm，separation SHALL固定290mm，MUST NOT變293.333或295mm
#### Scenario: 不連續interval不是各一票
- **WHEN** 同hypothesis一條offset0支持長300mm，另一條offset20支持長900mm，且各interval的切法不同
- **THEN** offset SHALL為15mm，切段或增加covered provenance MUST NOT改此值，gap MUST NOT計入權重

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持


### Requirement: R7 Diagnostics與ambiguity必須反映canonical工程問題

成功模板套用者 SHALL 依 dxf-corner-brace-block-body-template T6 如實投影本次已計算的 Body、當地 admission／Ownership／relationship 與來源，不假造未列舉候選及其排除／落選證明。下文完整新候選 diagnostics 規則 SHALL 適用完整辨識與 fallback；模板不合格 SHALL 完整 fallback 一次，實際真正反證、未解與原 owner／handles／ordering 不得按代碼或 root 名單刪除。

在具實際完整proof的canonical branch，同scope同physical body的不同raw proofs SHALL不產生額外duplicate component warning；真正不同的工程構件／source identities仍依既有規則診斷。該branch的Diagnostic SHALL依canonical工程subject與問題定owner、保留全部相關handles及coverage證據、採deterministic問題／physical subject順序。MUST NOT用fragment count、first source或事後依code刪警告維持舊數量。

Canonical branch真問題維持、等價proof重複合併、representation-only假警告消失、owner重定位只在有工程證明時成立；不得將這些canonical合併／重定owner政策套到legacy fallback。真正多body／terminal／ownership解 SHALL保持ambiguity／unresolved；表示only split或浮點路徑不能新增工程ambiguity。

對具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 單位，Body 唯一性 SHALL 按完整度選擇結果判斷；其成功 winner 所屬的落選及前段停止解釋 SHALL 依 G4 保存為非阻擋 typed 調查紀錄。單位同分、無 winner、不同 active 單位的真實 terminal／ownership 衝突及人工／高程／authority blocker MUST 保持。缺少新分組證明者 SHALL 維持原路徑及原結果，MUST NOT 僅因缺證新增 blocker，亦不得解除原有 blocker。此變更不將落選判成等價表示或已證明端板，亦不改 admission verdict；不得按 code／root／handles 刪訊息。對舊人工target無唯一映射者 SHALL停止自動採用要求review。Y05新增契約expected MUST逐root／body／warning先核對，不得把277→276、454→455或60支相同當成自動核准。歷史 tolerant-equivalence 核准不因此重開；本 change 的已核准 G1–G5 政策 SHALL 以 Stage A 落盤的 prospective physical mapping／diagnostic ordering 作 production 接線前技術核對，Stage F 再比對實際結果，不另增相同政策的使用者核准步驟。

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

本 Requirement 下文的所有合法 hypotheses 完整重算 SHALL 適用模板建立者、未命中與完整 fallback。僅 dxf-corner-brace-block-body-template T1–T7 合格後續實例可省略其本體 seeds／windows／pairs／Bodies 搜尋與排名，改由已選模板取得本體量測。每個 INSERT 的 actual raw／physical supports、style／scope、有限覆蓋及當地 Terminal／Ownership／relationship／diagnostics 仍 SHALL 建立與驗證；原始 facts、manual／elevation／confirmation／Resume／fingerprint 安全不享此例外。候選 ledger 與幾何差異 SHALL 依 T6/T7 記錄，不要求 602 筆舊 automatic 候選皆有當次 counterpart，也不造未計算證據；0.5／12 mm 不得用於 union／gap／target mapping。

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

