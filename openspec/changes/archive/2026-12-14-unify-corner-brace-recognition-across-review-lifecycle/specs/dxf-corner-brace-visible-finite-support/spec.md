# Visible Finite Support Delta

## 閱讀導航

- **P0 現在必讀**：R1／R2 完整來源與逐組去重、R6 身分與人工保護、R7 全入口診斷；搭配 core R10 的完整生命週期驗收。
- **P1 實作前閱讀**：R9 原始事實與完整重算；本 delta 的 R9 指「原始事實與人工資料保全且automatic證據完整重算」，不修改主規格另一個同號 visible-length Requirement。
- **P2 需要時再讀／可先跳過**：未修改的 R3–R5 幾何算法與 R8 歷史效能門檻；R2 保留原數值與直接代表邊界，歷史 mixed-route 限制不再是 runtime 新舊分流依據。

- **情境追溯**：既有 Scenario 標題保留供驗收對照；涉及 legacy／歷史 Gate 的預期行為已更新為本案統一核心規則，不再授權舊 runtime。

## MODIFIED Requirements

### Requirement: R1 同scope的可見有限支持必須具有表示不變性

本 Requirement 的 root／scope 正規化與表示不變性保持；另允許 dxf-corner-brace-block-body-template T1–T7 的純局部本體幾何於同 operation 的合格 INSERT 間重用。此例外不搬移 scope／authority、不跨 root union；成功模板實例按 T7 容許與逐 root 重選的幾何差異，原 raw／人工資料仍完整保存，未命中與 fallback 保持原契約。

本契約屬DXF recognition product policy，MUST NOT改變Solver或既有材料hard constraints。系統 SHALL 僅在相同既有CornerBrace root、role/用途、elevation scope、visibility及人工authority boundary內正規化；root／role／usage／elevation owner/status／authority／activity／operation及visibility／lineage證據仍須完整。已解析 style 差異 SHALL 保留原屬性與來源，但不要求整 root 具有共同 style 或所有差異都被重畫吸收。Exact union 與嚴格近似去重 SHALL 分別按 R2 逐支持組驗證；不能去重的有效支持 SHALL 原樣保留，與去重結果共同分析完整候選，MUST NOT 因 mixed-style／局部未吸收而拒絕可靠整組。真正無法證明來源或權限邊界時 MUST 保留原fragments並使用統一核心的具名結果處理，不得以兩個缺值或幾何重合推定同scope或回舊算法。

同scope相同visible finite support的exact duplicate、reverse duplicate、covered、部分相交及exact adjacent表達 SHALL 得到相同physical body幾何、width、terminal語意、工程關係、ambiguity／unresolved及diagnostic工程問題／owner／順序；trace payload SHALL 如實反映原來源變動。相同有效輸入的初辨、重建及恢復另 MUST 通過 core R10 的完整工程一致性；保存狀態或採用保護標籤不是新的 physical support，也不授權跨真實來源／權限邊界合併。系統 MUST NOT跨不同root或loose-source roots創造新group。

本 R1／R2 的同 root 計算範圍 SHALL 按 scope R1 區分原來源 root 與已證明的既有 assembly；轉接該既有 grouping 不屬新增 group。Aggregate 計算身分不能取代 leaf 的原 root／owner，只有完整 constituent membership、raw／coverage／權限映射及其餘同 scope 條件均成立時才可使用原 exact／R2 規則；不同真實來源／權限／role／visibility 等邊界、缺項或只有 joined key 者 MUST NOT union，已解析 style 的差異另依本 R1／R2 處理。此定義不放寬 R2 任一幾何、直接代表或 provenance 條件。

#### Scenario: 同可見支持不同overdraw
- **WHEN** 同scope只新增或反轉完全重疊fragment，visible finite support不變
- **THEN** 工程判定及physical target SHALL 不變，新增來源只進provenance

#### Scenario: Scope不足或不同
- **WHEN** 重合fragments屬不同且未證明共同既有 assembly 的root、不同role、高程、visibility或人工authority，或 style／來源資料真正未知或矛盾，而非僅已解析線型不同
- **THEN** 系統 MUST NOT合併，SHALL保留原來源並依統一核心的來源資格／未解結果處理，不能把缺少資料當作相同scope

#### Scenario: 有一對近線不代表全root安全
- **WHEN** 某root有合格近似pair，但剩餘來源仍有其他scope差異或proof缺項
- **THEN** SHALL 只對已完整證明的支持組去重；若剩餘來源僅是不同 resolved style／不能去重而其餘證據可靠，SHALL 原樣共同分析；真正來源／權限缺項依 scope R5 未解，MUST NOT以單pair替代整root proof或切回舊辨識器

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持

### Requirement: R2 有限支持只允許exact聯集或嚴格近似完整覆蓋

系統 SHALL 保留以原 binary64 精確幾何辨識 exact duplicate／reverse／covered／partial overlap／exact adjacent 閉區間 union 的既有行為，不跨任何正 gap。同一可靠既有組內不同已解析 style SHALL 使用相同 exact 規則，保留各自來源屬性，不要求整 root style 差異全部吸收。未去重的有效支持 SHALL 原樣與去重結果共同分析；不能去重本身不構成整組來源錯誤。

近似完整覆蓋仍 SHALL 僅限同 root、role、usage、elevation scope 及 owner/status、authority boundary、activity／excluded 狀態、operation context 均已證明相同的來源；完整 visibility、leaf lineage 與 transform 仍須證明。ε SHALL 沿用已核准的精確十進位 `1e-10 mm`，不增減數值。不同 style／linetype 名稱不能單獨授權或禁止此規則，未知或矛盾 style 不能吸收，不新增輔助線角色。

每條較短有限支持兩端到既有較長代表有限線段的最短距離 SHALL 均 `<=ε`，方向相同或反向且線性方向漂移 SHALL `<=ε`；向量 d/e 的漂移平方定義為 `cross(d,e)²/min(d·d,e·e)`。較短線完整有限區間 SHALL 被代表覆蓋，僅容許 `<=ε` 的端部偏差（等號包含），超過 ε 的未覆蓋尾端 SHALL 拒絕去重。兩線沿代表方向的有限投影閉區間間任何正 gap MUST 拒絕合併，包括小於或等於 ε、1 ULP 及 subnormal 的 gap，不能補線。近似 partial overlap 而有超 ε 尾端、端點只接近卻不共線、真正不同 offset 的獨立工程支持 SHALL 保留。

每個 member SHALL 直接對同一最終既有完整 representative 通過全部條件，不得以 A近B、B近C 的傳遞鏈宣告 A近C。代表 SHALL 由既有 maximal exact continuous supports 按精確長度及無向 geometry total order deterministic 決定，不使用 handle、entity order、first-match 或 linetype 優先順序；不平均、snap、延長或合成新線。相同計算幾何保留全部來源而不選代表 handle winner。計算映射不擴張任何 fragment 原有限 authority，不能將 shared representative ID 視為原線相接或直接等價。去重證明 SHALL 按實際支持組成立，不要求每個獨立支持都帶有同一 style；其餘可靠支持不因未被代表吸收而消失。

原 binary64 endpoints、style、partitions 及各 finite coverage SHALL 保留；MUST NOT 以 rounding、quantization、一般 approximate collinearity、SOURCE_PRECISION_MM、50mm seam 或像素授權合併。這是 DXF recognition product policy，非 Solver tolerance。若誤差內存在無法安全區分的真正獨立工程線，SHALL 停止該 root 不安全採用並回 review，不自行改數值迎合結果。

Visible branch／intersection SHALL 保留，graph SHALL 由 canonical finite supports 的實際 finite intersections 切分；hidden covered endpoint 只能是 provenance coverage 界點，MUST NOT 自行成為額外物理 junction。後續既有數值 closure 政策 MUST NOT 反向用來授權此 union。已解析 LINE 顯示 pattern SHALL 不改原有限起終點／coverage，不另產生 dash fragments／gap；真正分離原線的任何正 gap MUST 保持。

#### Scenario: 覆蓋與相交
- **WHEN** 共線[0,600]、[100,300]及[500,800]屬同scope
- **THEN** 計算支持 SHALL 為[0,800]，所有原有限區間與方向 SHALL 保留追溯

#### Scenario: Exact adjacent與正gap邊界
- **WHEN** interval端點完全相等，或相差任何正值
- **THEN** 前者 SHALL union，後者 MUST 保留兩個continuous supports，包含小於SOURCE_PRECISION_MM的正gap

#### Scenario: 近似共線不能授權union
- **WHEN** 兩線僅在一般數值精度內接近，且沒有通過本R2完整直接代表證明
- **THEN** 此normalization MUST NOT合併，既有下游容差判定另依原規則處理

#### Scenario: 候選誤差的下方等號上方
- **WHEN** 有限距離、方向漂移及尾端偏差分別在ε下方、等號或上方
- **THEN** 只有全部量<=ε且其餘條件成立者可通過；任何一量>ε SHALL拒絕，不得四捨五入通過

#### Scenario: 容許誤差內端部偏差而禁止任何正gap
- **WHEN** 較短線與代表全長近似覆蓋，尾端偏差<=ε且沒有正gap，或另一測例存在極小正gap
- **THEN** 前者 SHALL可投影一份支持並保留原尾端及coverage；後者 MUST拒絕跨gap合併，不增加任何來源authority

#### Scenario: 正反向signed zero與nested WCS
- **WHEN** 線段反向、含signed zero／1 ULP差異或來自nested Block transform後WCS
- **THEN** SHALL依同一有限幾何邊界處理並保存原bits／方向／順序／lineage；1 ULP不自動保證通過

#### Scenario: 近似鏈不能傳遞
- **WHEN** A對B、B對C合格但A對最終C不合格
- **THEN** MUST NOT用連通閉包合併三者，每member SHALL直接重驗最終代表；所有輸入排列的計算分組 SHALL一致

#### Scenario: 既有carrier不抹除子來源間gap
- **WHEN** A、B各自直接被原本已存在完整C覆蓋，但A/B間存在正gap
- **THEN** SHALL可分別映射既有C，不新增C；MUST保留原gap／coverage／junction限制，不宣稱A/B直接等價或延長其authority

#### Scenario: 真獨立工程線在誤差內
- **WHEN** 全檔負例發現ε內會合併真獨立offset或不同工程用途支持且無法安全區分
- **THEN** SHALL停止不安全採用並回review，不自行調大或縮小ε迎合Y05

#### Scenario: 不同線型的exact重疊與相接
- **WHEN** 其餘來源邊界完整的同組支持帶不同已解析線型，形成 exact duplicate、reverse、covered、partial overlap 或 exact adjacency
- **THEN** SHALL 依相同閉區間規則只計一次有限幾何，保存全部原 style／raw／coverage，不要求代表線型優先或原屬性相同

#### Scenario: 部分去重與獨立支持同時存在
- **WHEN** 同組有合格近似重畫，也有非重疊 patterned、獨立 offset、短支持或不合格近似配對，且完整來源可靠
- **THEN** SHALL 只對合格組去重，其餘支持原樣參與完整候選與所需後段分析；不因未全吸收拒絕整組，不把未選來源僅留在 sidecar，不增加票數或刪真正歧義

#### Scenario: 顯示虛線不等於實際斷線
- **WHEN** 一條原 LINE 帶已解析非空 pattern，另一輸入為中間有正 gap 的多條原線
- **THEN** 前者 SHALL 使用原有限 LINE 幾何，後者 MUST 保留實際 gap；不得從顯示間距增刪幾何、補線或改 seed／visible-length 門檻

#### Scenario: 混合線型不掩蓋真正來源錯誤
- **WHEN** 同組另有未知／矛盾 style 或 visibility、缺 leaf／coverage、foreign root／owner／token
- **THEN** SHALL 保留具名缺項或按原契約 abort／阻止不安全採用；不能把 mixed-style 支援解讀為清除全部 scope guard

### Requirement: R6 Physical identity與人工authority必須安全

同scope相同physical finite supports及body角色 SHALL有穩定physical target identity，不依fragment IDs、重新編號、multiplicity或原順序。不同root、真實 source-owner／人工target權限對象或實際物理支持不同者 MUST NOT僅因幾何接近共用target；auto-only／protected標籤、確認存在或保存履歷本身 MUST NOT改 physical identity。來源／採用權限仍須在當次獨立驗證，不能藉移除真正的權限邊界使所有key相同。Raw provenance變動但physical支持不變 SHALL不自行使人工target失效；confirmation仍 MUST依目前完整工程狀態驗證，不能只靠physical key沿用。

Legacy target只有在保留原payload且同root／authority、physical支持、body role與原relationship target都唯一一對一證明時，才 SHALL允許映射。資料不足／多對一／一對多／不確定時 MUST保留原人工record及高程，阻止受影響subject自動採用並要求review；MUST NOT最近、ordinal、first-match猜配或以新automatic結果覆蓋人工決定。正式切換／退役前（Stop Gate B）MUST完成現有replay、清除／明確重新指定、source exclusion／restore、relationship targeting、elevation、confirmation及Resume相容性證明；Planning前置檢查僅要求既有來源／payload的可表達性與相容路徑盤點，不要求尚未實作的完整驗收先完成。MUST NOT新增不存在的CornerBrace專屬withdraw作為解除條件，亦不得以Column withdraw或Preview cancel代替。缺真實consumer樣本時 SHALL允許以既有serializer／public API的最小相容性fixture補驗，不因缺實例要求新schema；只有實際payload不足且無法由既有資料安全唯一重建而需要migration時，MUST先指出具體缺少欄位並停止等待migration review。

#### Scenario: 相容性驗收在正式切換前完成
- **WHEN** 來源／payload 相容路徑已盤點，開始依 tasks 實作統一核心、人工重播、模板及 cache guard
- **THEN** SHALL 在對應實作步驟建立 focused 證據，並於 D 4.1–4.3／E 5.1–5.3 完成後執行 E 5.4／5.5；全部相容性通過 Stop Gate B 前 MUST NOT 正式切換／退役，不把這些實作成果誤列為開始 Apply 的前置要求

Replay trace evidence SHALL與幾何可計算性及正式採用權限分離。Importer SHALL僅從當次真實 primitive／leaf／raw-source table 投影 private immutable finite coverage trace，保存原 authority 與 scope rejection reasons；protected／pending／excluded／unknown 可被觀察及在來源幾何證據完整時由同一核心計算，但 MUST NOT 因此取得 auto-only、active、正式連接或覆蓋人工決策的權限。實際缺少來源證據者仍拒絕不安全採用，不以舊辨識器替代證明。不完整 trace MUST拒絕 mapping。Handoff SHALL由單次 operation owner 透過 private call-local sink/return 完成，正常或失敗離開後清空並失效，不進 result、serializer、cache 或長期 state。Saved trace MUST能由既有 saved evidence 與本次 raw table 完整核對，不能由名稱／近似 geometry 發明 mapping；無法證明仍保留原人工 record 要求 review。

#### Scenario: Protected來源可追溯但不能canonical辨識
- **WHEN** 當次 Importer 具有 protected／pending／excluded source 的完整 raw／leaf／finite coverage
- **THEN** SHALL提供如實 authority 的來源證據，來源完整時使用同一核心；人工採用、pending與excluded保護另驗，不因可計算就洗成auto-only或產生無權formal

#### Scenario: Replay trace operation結束或失敗
- **WHEN** convert 或 staged 操作正常結束、拋出 exception，或 consumer 提供另一 operation token
- **THEN** Collector SHALL清空且原 token 不可再用於 mapping，trace MUST NOT留在 result、serializer、cache 或 Workflow 長期 state

Pending membership、成功移除及requires-review歸屬 SHALL依原subject/input record判斷，MUST NOT以display ID、report label或message text作身分。必要disposition SHALL只在當次呼叫內存在、immutable且不持久化；既有user-facing label格式 SHALL保持。不同subjects即使label相同 SHALL獨立處理；pending與excluded共存者restore後 MUST NOT因可追溯而自動轉active，SHALL保留原record要求review；reference-template僅在新operation完成其專屬唯一manual replay後，才可解除該input的pending。

`reference_template` replay SHALL以原manual payload中的subject/source fingerprint、選定template/reference、明確Waler/Strut targets、adopted world line及offset/station形成saved-side contract，MUST NOT要求不存在的saved body signature或僅因saved result不存在而拒絕。Current side SHALL另以同一operation的raw/leaf/atomic trace、活動來源、protected authority及既有template reconstruction的有限relationship完整驗證；MUST NOT從payload發明raw provenance。Body-selection SHALL仍要求完整saved/current physical body及唯一provenance mapping，MUST NOT借template路徑繞過。

Template manual trace consumer SHALL與automatic採用資格分離；只影響automatic高程／採用或normalization資格的缺項，MUST NOT單獨否定已有完整來源／authority及有限關係證明的原人工template續接。實際authority/source/leaf/coverage或relationship缺失、矛盾及非唯一 SHALL拒絕manual mapping；protected／unknown MUST NOT因此變auto-only或取得automatic採用權限；幾何使用共同核心不等於人工重播成功。

#### Scenario: 首次template replay沒有saved body
- **WHEN** reference-template原payload完整，saved result不存在且body signature空，但當次source/authority/finite trace與原template relationship可唯一驗證
- **THEN** SHALL沿專屬manual template consumer重播原reference、line及數值；MUST NOT製造body signature或進automatic adoption

#### Scenario: Body selection沒有saved body
- **WHEN** body-selection record缺saved/current physical body mapping，即使附帶template reference或相近geometry
- **THEN** SHALL保留原record於pending/requires-review；MUST NOT以template重建取代body mapping

#### Scenario: 同label不同subject分別成功與失敗
- **WHEN** 不同root的人工inputs使用相同display label，一筆唯一重播成功、另一筆unmapped或ambiguous
- **THEN** SHALL只保留失敗input的pending；成功input不得被同名report文字污染，失敗input不得被成功input清除

#### Scenario: Pending與excluded同時存在後restore
- **WHEN** 原pending人工input隨source exclusion保存，之後restore取得當次trace
- **THEN** SHALL保留原pending/manual record及數值，MUST NOT把source restore本身當成人工input已解決；reference-template僅可在新operation完整唯一manual replay成功後解除自身pending，失敗仍要求review

#### Scenario: 表示改變但人工target唯一
- **WHEN** raw fragmentation改變而同authority physical target與relationship可唯一證明相同
- **THEN** 人工選擇 SHALL保留，elevation SHALL僅按原規則唯一繼承；confirmation SHALL另驗當前完整工程簽章

#### Scenario: 無法唯一映射舊決策
- **WHEN** Resume或source exclusion／restore的automatic replay找不到唯一legacy→physical target映射
- **THEN** 系統 SHALL保留原決策與數值並要求review，MUST NOT靜默丟棄、覆寫或改用新automatic結果

#### Scenario: 實際工程狀態改變
- **WHEN** physical支持不變但高程、relationship或其他confirmation工程事實改變
- **THEN** target identity不應假裝幾何改變，但confirmation SHALL依既有狀態簽章失效／重新驗證，不自動沿用

#### Scenario: 歷史高程只有saved physical evidence而無當次trace
- **WHEN** 舊CornerBrace assignment可在saved body/member、exact selected supports與明確relationship中唯一解析，但沒有對應DXF與當次operation的raw／leaf／authority proof
- **THEN** SHALL保留原record、value、status、legacy owner及trace，阻止automatic owner轉換並要求review；MUST NOT由saved geometry或歷史proof文字重建raw identity，亦不得將saved-state compatibility宣稱為runtime transition

#### Scenario: 持久payload不足
- **WHEN** 舊資料無法重建唯一physical mapping且需要新增或遷移schema
- **THEN** 本change MUST停止Apply，先review版本、舊檔、雙向相容及回復方案，不能假設不需migration

#### Scenario: DXF改檔不能繞過來源authority
- **WHEN** 真正修改DXF fragmentation使source fingerprint改變，即使可見physical support相同
- **THEN** 系統 MUST保留既有Resume fingerprint／changed-content recovery gate，不得用physical key直接重綁人工target；存續repair source仍 SHALL要求review，原決策不能被automatic覆蓋

### Requirement: R7 Diagnostics與ambiguity必須反映canonical工程問題

所有正式入口 SHALL 從同一份統一核心的 structured geometry／admission／單位／選擇／Terminal／Ownership／relationship 事實投影診斷，不再有 legacy branch 專屬幾何或 warning 例外。相同有效輸入 SHALL 依工程 subject 與問題定 owner、保留相關 handles／coverage、以 deterministic 問題／physical subject 順序呈現。其他角色原規則不變。

相同 scope／physical body 的多份 raw proof 不得單獨產生正式 DUPLICATED_COMPONENT；真正不同構件及來源仍依既有規則診斷。同一未解來源的非等價 interpretations MUST 保留有限支持、競爭與 BODY_UNRESOLVED，不因 midline 接近、fragment count、first source 或通用候選合併冒稱正式構件合併。等價合併或 owner 重定位只在完整工程證明下成立，不能在出口按 code／root／handles 清訊息。

G1／G2／G3 成功且候選可唯一歸入最終成功單位時，落選／停止事實 SHALL 依 G4 保留原 verdict、原因、owner、來源及 winner 對應為非阻擋調查紀錄；未證明部分、單位同分／無 winner、真正跨組支持／Terminal／Ownership、多關係、人工／高程／authority 問題仍保持原阻擋。缺優化證明本身不新增工程錯誤，也不藉另一單位成功消除錯誤。

T8 SHALL 如實記錄每組當地 Body／來源／cuts／admission／relationship、獨立性依據及重型分析未執行，不捏造未列舉 hypotheses、假 contour=0 或 Ownership proved。已適用組當地失敗保持具體 blocking，不換模板／winner；來源／獨立性不足時沿同一完整核心處理，不能用 miss 改一般排名／阻擋或私下轉舊路徑。

舊 legacy 與統一核心的 diagnostics 差異 SHALL 按 core R9／R10 逐來源與工程理由驗收；歷史 277／454、60+16 或其他數量不是目前 expected，MUST NOT 靠改 golden、排序全部結果或刪 evidence 通過。

#### Scenario: Raw overdraw不是重複構件
- **WHEN** 同一物理支持新增 covered／reverse duplicates 而沒有額外工程構件
- **THEN** SHALL 保留全部原 trace，不單獨增加正式構件重複警告；初辨及恢復使用相同判準

#### Scenario: 真正多解不靠hidden票數解除
- **WHEN** G1／G2 後仍有非等價同分、active Bodies 有真正 Ownership 多解或來源未解
- **THEN** SHALL 保留競爭與阻擋，不以新增 covered endpoint、重排或另一單位成功選出答案

#### Scenario: Fallback分類缺乏structured證明
- **WHEN** 缺少 structured evidence 區分工程 duplicate 與非正式 candidate consolidation
- **THEN** SHALL 保留原工程證據與具體未解，停止該 producer 驗收並列缺項，不按代碼／handles 清除或回舊算法

#### Scenario: 成功單位保留落選停止事實
- **WHEN** 同次 operation 有成功單位落選紀錄及未證明部分的同類停止事實
- **THEN** SHALL 只對前者投影非阻擋，後者保留其 owner／handles／原因與完成阻擋

#### Scenario: 模板沒有執行重型調查
- **WHEN** T8 合格實例只計算來源、本體、cuts 及當地關係
- **THEN** SHALL 如實記錄未執行，不偽造 Ownership 或把該空缺當成零關係證明

#### Scenario: Y05預期差異須先核准
- **WHEN** 對照原 Y05 與統一核心，有超出本案已選定共同有限支持政策的新工程差異
- **THEN** SHALL 逐來源保存 physical 對應、工程理由與完整 ordering 供 review；不改 golden 或用支數相同跳過，已確認政策內的普通接線修正不反覆重開產品決策。

#### Scenario: 多解候選不是已合併的正式構件
- **WHEN** 同 source 的非等價 interpretations 仍未解，且沒有對應正式 CornerBrace
- **THEN** SHALL 保留各自 Body／競爭／root 未解 evidence，不因通用近軸候選合併產生正式構件已合併警告、搬 owner 或刪反證。

#### Scenario: Fallback只改候選duplicate warning emission
- **WHEN** 遷移舊 fallback 的 candidate-consolidation 診斷契約到統一核心
- **THEN** SHALL 依當次 structured body／formal evidence 區分正式 duplicate 與非正式事件，保留全部工程問題與原來源；此歷史情境不再授權保留舊幾何或 legacy branch。

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 T1–T8，或其模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別使用合格局部幾何最佳化或同一完整核心；原來源／權限／有限覆蓋與真正阻擋 MUST 保持，不切換舊辨識器。

### Requirement: R9 原始事實與人工資料保全且automatic證據完整重算

本次 SHALL 保留全部原來源、每root自己的支持producer／audit及每組當地cuts／工程關係。僅T1–T8已完整適用且獨立的一組／多組後續集合省略完整body搜尋／排名與重型端部分析，明示未執行；首次完整建立仍完整列舉，新資格miss依T5保留目前辨識及既有可用本體模板／完整後段，需要完整列舉的原路徑仍完整執行。整集合原子採用，不局部新集合／局部完整混用。未知／共享／未歸屬獨立本體、人工／高程／權限及指紋保護不享例外。下文近似重線／B2歷史清冊與gates依其原完整路徑快照適用，不將602或67／82當目前基線與授權。

近似重線依R2正規化後，系統 SHALL從新的physical finite supports完整重新列舉direction seeds、所有合法maximal RailTrack windows、全部track pairs／raw bodies／structured evidence，並完整執行terminal full carrier／cut、contours／outlines、ownership、relationships、ambiguity／unresolved及diagnostics。新結果 SHALL不依entity／handle／first-match／輸入順序，反向及重排保持工程語意。25mm windows、width／midline計算、terminal／ownership winner及其他工程gates MUST NOT改變。

舊automatic body candidates及其衍生terminal／ownership／relationship／diagnostics SHALL可消失、合併、重組或由不同候選取代，MUST NOT要求每個舊automatic候選有唯一保留counterpart，不以舊集合限制新完整列舉。MUST NOT為保留舊候選補列較窄window子集合、補回舊body、調ε、改25mm／width／midline或golden。原16筆178D×6／18AF×4／18B1×4／19D1×2及14筆18B0×6／1941×6／19D3×2 SHALL逐root驗原始保全、新集合完整重算、獨立supports分開及人工引用安全；原failure evidence保留歷史，不要求一對一automatic counterpart。

全部原DXF fragments的handles／segment IDs／binary64 endpoints／layer／linetype／Block lineage／transform／direction／原有限coverage SHALL完整保存。Root／role／usage／elevation owner/status／authority／activity／excluded／protected／pending／operation context SHALL保持原事實。Direct tolerant groups SHALL逐member對既有代表合格，真正獨立supports保持分開，任何正gap不橋接、原authority不擴張；去重不合格不得採用該合併，可靠未去重支持仍依 R1／R2 共同分析；真正無完整來源／權限證據不得不安全採用。所有新consumer SHALL可回查同一原raw finite coverage，不能只保存sidecar或只驗formal數量。

新automatic工程線／點、source alternatives及diagnostics SHALL依新完整subjects正確產生，來源／角色／valid_for／entity type可追溯；未引用的舊automatic選項不要求保留。新真正多解依新supports保持，unresolved僅在新完整證據可解決時消失，MUST NOT在出口按code／root／handles刪診斷。

Manual records、reference templates、body selections、adopted geometry、elevation values/status、confirmations、pending／excluded及Resume／recovery資料 SHALL完整保存。若舊候選被人工引用，僅在當次真實raw／leaf／authority trace、body角色及明確relationship可唯一對應新正式target且fingerprint有效時續接。無唯一mapping SHALL保留原record／reference／adopted geometry／value／status／owner，標示requires-review並阻止automatic覆蓋及完成；MUST NOT nearest／first-match／ordinal／geometry猜配或繞過fingerprint／changed-content recovery。Automatic豁免不適用人工資料。

Runtime witnesses SHALL僅屬同operation，不加schema／persistent alias／cache，不縮減正式原來源資料。Repair／selection／template／elevation／confirmation／cached及disk Resume／recovery／atomicity／serializer SHALL驗證。歷史Gate 1／Gate 2與67／82僅作當時驗收索引；當前正式route SHALL依core R8統一，不再以歷史分流限制protected來源的幾何計算。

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
- **WHEN** caller只有歷史proof、分類或67／82分流結果，沒有當次來源與採用證據
- **THEN** SHALL依當次來源／權限及core R8重驗，不借用歷史snapshot、不復活舊runtime算法

#### Scenario: 本體模板路徑的狹義例外
- **WHEN** 目前實例完整符合 dxf-corner-brace-block-body-template T1–T7，或模板資格／當地檢查不符
- **THEN** 系統 SHALL 分別依上述模板例外處理，或使用原完整路徑；原來源／權限／有限覆蓋與真正阻擋 MUST 保持
