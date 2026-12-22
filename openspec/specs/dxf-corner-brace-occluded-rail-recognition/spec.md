# dxf-corner-brace-occluded-rail-recognition Specification

## 閱讀導航

- **現在必讀（P0）**：「完整候選必須全部列舉並優先於遮蔽 fallback」；端板附屬判定另讀[端板歸屬規格](../dxf-corner-brace-end-plate-ownership/spec.md)。
- **實作前閱讀（P1）**：「本體 rail 寬度是正式材料規則與 automatic recognition hard gate」、「可見本體長度取代逐缺口遮擋資格」及「無唯一合法解必須阻止 DXF Review 完成」，確認材料、准入與失敗邊界。
- **需要時再讀（P2）**：「遮蔽辨識不得建立第二份工程 truth」與[端板歸屬設計](../../changes/archive/2026-11-05-add-corner-brace-end-plate-ownership/design.md) D2～D4；Solver 與圍令辨識規格可先跳過。

- **本體選擇／條件式閱讀（P1）**：本規格引用 G1–G4 時，另讀[來源內分組與完整本體選擇](../dxf-corner-brace-body-group-selection/spec.md)；未證明範圍保留原流程與原阻擋。

## Purpose
定義 CornerBrace 本體 rail 正交間距的正式材料規則，以及 DXF automatic recognition 如何由physical finite supports完整列舉本體，並以唯一有限關係、slenderness、extension及任一側可見本體長度完成前段准入；若無安全唯一解，系統保留來源與結構化停止證據並阻止 DXF Review 完成。

## Requirements

### Requirement: 本體 rail 寬度是正式材料規則與 automatic recognition hard gate

系統 MUST 以 selected RailTracks 的 normalized supporting lines 沿 canonical normal 的法向距離作為 CornerBrace rail separation。正式候選的 separation MUST 嚴格大於 `250.0 mm` 且小於或等於 `600.0 mm`；`250.0 mm` 等號不合格，`600.0 mm` 等號合格。

對每一組有限 Waler／Strut relationship，系統 MUST 以 body midline 與兩構件有限工程線交點間的 expected span 計算 `expected span / rail separation`，且比值 MUST 大於或等於 `3.0`。Observed fragment length、端板長度、finite endpoint overhang 或通用 segment separation MUST NOT 取代上述尺度。

#### Scenario: 正常 300 mm 角撐通過材料尺度
- **WHEN** selected supporting lines 的法向間距為 `300 mm`，且某一 relationship 的 expected slenderness 及其他 hard gates 合格
- **THEN** 系統 SHALL 保留該 body 與 relationship assessment

#### Scenario: 250 mm 等號邊界
- **WHEN** rail separation 恰好為 `250.0 mm`
- **THEN** 系統 MUST 拒絕該 body hypothesis

#### Scenario: 600 mm 等號邊界
- **WHEN** rail separation 恰好為 `600.0 mm`，且其他 body geometry gates 合格
- **THEN** 系統 SHALL 允許該 body hypothesis 繼續評估 relationships

#### Scenario: 寬度超過上限
- **WHEN** rail separation 大於 `600.0 mm`
- **THEN** 系統 MUST 拒絕該 body hypothesis

#### Scenario: 長寬比 3 的等號邊界
- **WHEN** 某一 relationship 的 expected span／rail separation 恰好為 `3.0`
- **THEN** 該 relationship SHALL 通過 slenderness gate

#### Scenario: 遮擋殘段不得縮短 expected length
- **WHEN** selected rails 只留下部分 fragments
- **THEN** 系統 MUST 仍以該 relationship 的有限 Waler–Strut expected span 計算 slenderness 與 coverage
- **AND** MUST NOT 以 observed longest fragment 縮短 denominator

#### Scenario: 端板或斜切端不得改寫寬度
- **WHEN** 端板長度、斜切 rail finite endpoints 或通用 segment distance 與 supporting-line separation 不同
- **THEN** 系統 SHALL 只使用 normalized supporting lines 的法向間距作為 rail separation

#### Scenario: 正常約 300 mm rail pair
- **WHEN** normalized supporting lines 的法向間距約為 `300 mm`
- **THEN** 系統 SHALL 以該間距作為 body separation，不得以 finite segment endpoint 平均替代

#### Scenario: 內部窄線組合
- **WHEN** source 內部線形成 separation `<=250 mm` 的 pair
- **THEN** 系統 MUST 依材料 hard gate 拒絕該 body hypothesis

#### Scenario: 端板平均長度與 rail 間距不同
- **WHEN** terminal plates 平均長度與 selected RailTracks separation 不同
- **THEN** source width SHALL 使用 rail separation

#### Scenario: 斜切 rail 的有限端部不得增加正式寬度
- **WHEN** 斜切或梯形 rails 的有限 endpoints 使通用 segment distance 大於 supporting-line separation
- **THEN** 系統 SHALL 保持 supporting-line separation 為正式寬度

### Requirement: 完整候選必須全部列舉並優先於遮蔽 fallback

系統 MUST 先依 `dxf-corner-brace-visible-finite-support` R1–R5，在可證明相同工程scope內由physical finite supports（含visible-finite-support R2已證明的嚴格近似重畫代表）建立canonical direction、RailTrack hypotheses及全部非等價track-pair Body hypotheses。既有`>=100.0 mm` direction seed、`<=2°`方向差、`<=25.0 mm` normal spread、deterministic normal、physical-support弧長加權、共同body frame及完整列舉規則維持；任何正gap MUST NOT拼成continuous support，fixed `80%` projection overlap、longest-first、端板存在、handle或輸入順序不得提前選Body。

每個provisional Body MUST先以selected physical supports建立relationship-independent `BodyGeometryEvidence`，保存exact source identity、fragments、RailTracks、selected pair、supporting lines、canonical direction／normal、midline、separation及實際finite intervals。Expected span、slenderness、visible-length qualification、finite relationship identities及停止原因 MUST保存在獨立structured admission evidence，不得寫回或改變Body geometry。

Body寬度通過後，系統 MUST在Terminal、Contour、Ownership及Body-set selection之前，對每個Body執行有限關係准入：沿Body midline尋找active finite Waler／Strut工程交點、套用各Body端點向外最多`600.0 mm`的既有連接恢復、要求恰好一組source-identity relationship、要求expected span／separation `>=3.0`，並套用本delta的visible-length gate。零組、多組或visible-length不合格的Body MUST停止，不得作為Body／host／competitor進入Terminal／Contour／Ownership；其全部raw source lines、fragments及provenance MUST留在同root source graph，仍可成為其他合格Body的terminal／contour來源證據。

通過前段准入後，具 `dxf-corner-brace-body-group-selection` G1 證明的 canonical 單位 SHALL 先依 G2 以實際兩側支持總長、共同覆蓋選至多一個 active winner。系統 MUST 保留全部 Body geometry、admission、落選及未歸屬證據，不要求落選解釋先被證明不可能或端板。沒有安全分組／選擇證明的範圍 SHALL 維持原 admitted 集合及原選擇／未解處理。

同原 root 全部 active winners SHALL 依`dxf-corner-brace-end-plate-ownership`在完整原始來源圖共同檢查端部錨定、附屬關係及 component；不得逐組截斷來源後各自消歧。Ownership 只可排除已證明附屬的 eligibility，不得把 G2 落選標為附屬或以關係評分、端板面積、first-fit 反選 host。不同已證明單位可各有一個 Body；單位內仍同分、分組未證明或真實跨組衝突 MUST 保持未解。最終選中 Body 只可沿其前段唯一有限關係建立 formal CornerBrace；後段失敗 MUST NOT 改選次名或另一組 Waler／Strut。

以下原 scenarios 所稱「無法消歧／仍無唯一解／完整外框不足而沿用原處理」，在取得 G1／G2 證明時 SHALL 以新單位選擇後仍無法消歧為準；在其他範圍保留原意。完整列舉、finite geometry 及 admission 的所有邊界 MUST 不變。

#### Scenario: 零端板、單端板與雙端板使用相同Body類型
- **WHEN** 同等selected physical supports分別具有零、一或兩片terminal plates，且前段准入結果相同
- **THEN** 系統 SHALL以同一`BodyGeometryEvidence`契約表示本體
- **AND** MUST NOT只因端板數量決定eligibility

#### Scenario: 50 mm seam不得增加可見長度
- **WHEN** 同一側兩個實際finite intervals之間有`50.0 mm` gap
- **THEN** 既有RailTrack downstream seam語意 MAY維持
- **AND** visible-length MUST只加總實際interval union，該`50.0 mm`不得計入可見長度或被當成physical support

#### Scenario: 100 mm direction seed邊界
- **WHEN** 合法scope的maximal continuous support長度恰好`100.0 mm`
- **THEN** 該support SHALL可建立direction hypothesis；較短獨立support不得單獨seed，正gap不得拼成seed

#### Scenario: Normal offsets 0、20、40 mm
- **WHEN** 同方向fragments的normal offsets為`0`、`20`、`40 mm`
- **THEN** 系統 SHALL保留`{0,20}`與`{20,40}`等全部合法非等價hypotheses
- **AND** MUST NOT將spread `40 mm`的集合合併為同一track

#### Scenario: Fragment permutation與line反轉不影響結果
- **WHEN** 相同fragments改變entity／iteration order或任一line start／end反轉
- **THEN** RailTracks、Body geometry、admission、Ownership及diagnostics SHALL維持幾何等價與deterministic ordering

#### Scenario: 無法唯一分配fragment
- **WHEN** shared fragment支持多個非等價track／Body hypotheses且完整證據仍無法消歧
- **THEN** 系統 MUST保留competing hypotheses並回報body ambiguity，不得first-fit

#### Scenario: 低投影重疊仍須進入正式准入
- **WHEN** 合法track pair的原始有限單段projection overlap低於舊`80%`
- **THEN** 系統 MUST仍建立provisional Body並依寬度、唯一有限關係、slenderness及visible-length gate判定

#### Scenario: 關係零組在Ownership前停止
- **WHEN** provisional Body無法取得合格finite Waler／Strut relationship
- **THEN** 該Body MUST不進入Terminal／Contour／Ownership
- **AND** 系統 SHALL保留structured zero-relationship原因與raw source geometry

#### Scenario: 關係多組在Ownership前停止
- **WHEN** provisional Body對不同active source identities有兩組以上合格finite relationships
- **THEN** 該Body MUST不進入Terminal／Contour／Ownership或automatic winner selection
- **AND** competing identities SHALL保留供Review定位，但不得預選

#### Scenario: 完整端板只排除已准入且唯一歸屬的附屬假Body
- **WHEN** admitted A及端板細線形成的admitted B／C完成列舉，且B／C各自有完整唯一附屬證明
- **THEN** Ownership SHALL只排除B／C的獨立Body eligibility，保留全部raw sources及A geometry
- **AND** 未通過前段准入的Body不得作為ownership competitor，但其raw lines仍可支持A的outline

#### Scenario: Ownership後多個Body仍保持未解
- **WHEN** 單位仍有兩個以上同分 Bodies、未證明範圍在原處理後仍有多解，或既有 Ownership 有真實跨組衝突
- **THEN** 系統 MUST回報body ambiguity
- **AND** MUST NOT以 relationship 排名、terminal 或任意順序強選；G2 完整度只可在已證明單位且非同分時採用

#### Scenario: Canonical支持不得依raw票數改變本體
- **WHEN** 同scope相同physical supports只改duplicate、covered或exact-adjacent fragmentation
- **THEN** seed、width、midline、admission及formal工程結果 SHALL保持表示不變
- **AND** 原fragment IDs、interval coverage及全部來源 SHALL保留provenance
#### Scenario: 零端板、單端板與雙端板使用相同 body 類型
- **WHEN** 同等 selected RailTracks 分別具有零、一或兩片 terminal plates
- **THEN** 系統 SHALL 以同一 `BodyGeometryEvidence` 契約表示本體
- **AND** MUST NOT 只因端板數量決定 complete／occluded 或 hard-valid
#### Scenario: 50 mm seam 合併
- **WHEN** 同一 track 上相鄰 intervals 的 gap 恰好為 `50.0 mm`
- **THEN** 系統 SHALL 合併該 seam
- **AND** SHALL NOT 要求 occluder evidence
#### Scenario: 100 mm direction seed 邊界
- **WHEN** 合法 scope 的 maximal continuous physical support（同上R2）長度恰好為`100.0 mm`
- **THEN** 該 support SHALL 可建立 direction hypothesis，即使原 fragments 或 graph edges 都小於100mm
- **AND** 較短的獨立 support MUST NOT 單獨建立方向，正 gap 不得拼成 seed；scope 未證明者仍保留原 fragment 規則
#### Scenario: Fragment permutation 不影響結果
- **WHEN** 相同 fragments 以任意 entity／iteration order 輸入
- **THEN** 系統 SHALL 產生相同 normalized RailTrack hypotheses、body outcomes 與 diagnostics
#### Scenario: Line start end 反轉不影響結果
- **WHEN** 任一 fragment 的 start／end 被反轉
- **THEN** canonical direction、normal、track identity、body 與 diagnostics SHALL 維持幾何等價
#### Scenario: 無法唯一分配 fragment
- **WHEN** shared fragment 支持多個非等價 track／body hypotheses，且後續 evidence 無法唯一消歧
- **THEN** 系統 MUST 保留 competing hypotheses 並回報 body ambiguity
- **AND** MUST NOT 使用 first-fit 或輸入順序選擇
#### Scenario: S7 類低投影重疊仍須評估
- **WHEN** 合法 track pair 的原始有限單段 projection overlap 低於舊 `80%`，但 body 與某 relationship 的正式 hard gates 全部合格
- **THEN** 系統 MUST NOT 因舊 projection gate 提前淘汰
#### Scenario: 完整列舉後存在可建立集合
- **WHEN** 全部 track-pair hypotheses 完成列舉、等價合併與 conflict evaluation，且存在唯一合法 body set
- **THEN** 系統 SHALL 使用該 set 繼續建立 relationship assessments
#### Scenario: 完整斜切或梯形 CornerBrace body
- **WHEN** 兩條 selected RailTracks 形成合法斜切或梯形 body geometry
- **THEN** 系統 SHALL 保存相同 `BodyGeometryEvidence` 欄位
- **AND** complete／occluded classification SHALL 留待各 relationship assessment 決定
#### Scenario: 任意封閉梯形不足以成立
- **WHEN** 封閉形狀無法唯一提供合格 RailTracks、separation與midline
- **THEN** 系統 MUST NOT 只因封閉拓撲建立 body
#### Scenario: 多個完整候選安全可分割
- **WHEN** 多個 body hypotheses 不共用 fragments／tracks 且具有唯一可分割集合
- **THEN** 系統 MAY 建立多份獨立 body evidence
#### Scenario: 完整候選競爭相同 evidence
- **WHEN** 多個非等價 bodies 競爭相同 fragments或tracks且無法消歧
- **THEN** 系統 MUST 回報 body ambiguity
#### Scenario: 只有窄線完整候選
- **WHEN** 所有候選 separation 都不大於 `250 mm`
- **THEN** 系統 MUST 保持 body零解，不得進入relationship assessment
#### Scenario: 完整端板只排除有唯一歸屬的附屬假候選
- **WHEN** A 與端板細線 B、C 全部完成列舉，特定 A／terminal／P 通過原始有限支持錨定，B、C 的全部本體支持位於 P 實際多邊形且無獨立反證，相關 component 分解唯一無循環
- **THEN** 系統 SHALL 保留原始來源與完整證據鏈，僅排除 B、C 的獨立本體資格；未具 G1／G2 證明者再依原流程執行集合選擇及下游 relationship assessments，已具證明者維持先 admission／G2 proposed winner、後 active Ownership、最終關係重驗／發布的順序
- **AND** SHALL 保持 A signature／rails／width／midline 不變，保留 A 及同來源其他假設的正常 blocker；獨立 component 的歧義不否定本次證明
- **AND** MUST NOT 將這項排除擴及缺外框、歸屬不明或有獨立本體證據的候選
#### Scenario: 完整外框不足時仍保留原列舉結果
- **WHEN** 端板只有殘線、缺邊、未錨定輪廓、無真正原始板外 continuation，或相關 component 不能證明唯一宿主／完整附屬分解
- **THEN** 系統 SHALL 保留該 component 原有假設及既有 ambiguity／unresolved 處理，不補邊、不以 25／50 mm 拼合、不用關聯結果反推
- **AND** 沒有端板的 body SHALL 仍可依既有條件成立

### Requirement: 無唯一合法解必須阻止 DXF Review 完成

系統 MUST按「完整 provisional Body／前段准入 → 安全單位分組及完整度選擇（有 `dxf-corner-brace-body-group-selection` G1／G2 證明時）→ 同 root active Bodies 的完整來源 Terminal／Ownership → 每單位唯一性與真跨組衝突 → formal relationship」順序處理。未取得證明的範圍 SHALL 保留原 admitted Body／Ownership／選擇處理。某Body的有限關係為零組或多組、slenderness不合格、每端連接恢復超限或visible-length不合格時，該Body MUST保留structured rejection evidence但停止下游。無 admitted Body 的單位、未證明範圍經原處理仍未解、G2 雙重同分、真正跨組 Ownership 衝突，或選中 Body 的目前 active relationship 不再唯一時，系統 MUST 保持 unresolved 並阻止 Review 完成。不同已證明單位各有唯一 Body 不構成 root 多解；成功單位內的停止／落選紀錄 MUST 依 G4 保留為非阻擋調查事實，不得按錯誤代碼清訊息。

以下 scenarios 的 Body 零解／多解與 competing hypotheses SHALL 以每個已證明單位的 active 結果判斷；未取得分組證明時仍以原範圍判斷。這項區分 MUST NOT 解除單位無 winner、真跨組 Ownership、人工或 elevation／authority blocker。

幾何重合但source identity不同的active Walers／Struts MUST視為不同relationships，不得建立canonical winner、nearest／first-match或依輸入順序選擇。Review MAY顯示全部competing identities；automatic recognition及新前段停止 MUST NOT預選或自動Apply。Source repair、source exclusion／restore或其他合法修補後 MUST依current active facts從前段完整重算。

#### Scenario: 沒有admitted Body
- **WHEN** root所有provisional Bodies都在前段失敗
- **THEN** 系統 SHALL建立completion-blocking unresolved diagnostic並保存每筆structured stop evidence

#### Scenario: 多個admitted Bodies
- **WHEN** 已證明單位經 G2 仍有多個同分 Bodies，或未證明範圍在 Ownership 後仍有多個非等價 admitted Bodies
- **THEN** 系統 SHALL保持body unresolved，不得由relationship結果反選Body

#### Scenario: Body具有唯一關係且通過所有hard gates
- **WHEN** Ownership後Body唯一，且其前段唯一finite relationship在current active facts下仍唯一有效
- **THEN** 系統 SHALL automatic建立該formal CornerBrace及connection

#### Scenario: 幾何重合Waler identities
- **WHEN** 兩個active Waler sources的有限工程線重合且各自形成relationship
- **THEN** 該Body SHALL因多組source-identity relationships在前段停止
- **AND** 系統 MUST NOT合併identity或自動選擇

#### Scenario: 排除或修補其中一個Waler後重算
- **WHEN** 使用者合法修補或排除competing Waler，使current active facts只剩一組relationship
- **THEN** 系統 SHALL從前段重算Body admission及全部後續證據
- **AND** MUST NOT重播先前顯示順序或暫時選擇

#### Scenario: 可見長度等於門檻
- **WHEN** 左右兩側最大可見長度恰好等於`0.5 × (D - 600 mm)`
- **THEN** 該Body MUST前段失敗並保持structured unresolved evidence

#### Scenario: Unresolved不阻止其他來源處理但阻止完成
- **WHEN** 一個CornerBrace source unresolved
- **THEN** operation MAY繼續處理其他獨立來源
- **AND** DXF Review MUST在該來源未排除或合法修正前禁止完成

#### Scenario: 輸入順序不影響ambiguity
- **WHEN** competing Waler／Strut sources或Body hypotheses改變輸入順序
- **THEN** stop reason、candidate identities、diagnostic owner及ordering SHALL維持等價
#### Scenario: Body 零解或多解
- **WHEN** exact source 無合法 body，或仍有多個非等價 body solutions
- **THEN** 系統 SHALL 建立 completion-blocking unresolved diagnostic
- **AND** MUST NOT 提供 relationship-selection repair
#### Scenario: Body 唯一且一組 hard-valid relationship
- **WHEN** unique body 只有一組 hard-valid assessment
- **THEN** 系統 SHALL automatic 建立該 Waler／Strut connection
#### Scenario: Body 唯一且多組 hard-valid relationships
- **WHEN** unique body 有兩組以上 hard-valid assessments
- **THEN** automatic recognition MUST 保持 unresolved
- **AND** Review SHALL 保存每組 structured relationship candidate 供使用者 Preview
#### Scenario: 幾何重合 Waler identities
- **WHEN** 兩個 active Waler sources 的有限工程線幾何重合，且各自形成 hard-valid assessment
- **THEN** 系統 MUST 視為兩組 relationships
- **AND** MUST NOT 合併 identity 或自動選擇
#### Scenario: 排除其中一個 Waler 後重算
- **WHEN** 使用者排除 competing Waler 中的一個並重新辨識，只剩一組 hard-valid assessment
- **THEN** 系統 SHALL 依 current active facts automatic 建立唯一 connection
- **AND** MUST NOT 重播先前 Preview 暫時選擇
#### Scenario: Unresolved 不阻止其他來源處理但阻止完成
- **WHEN** 一個 CornerBrace source unresolved
- **THEN** 系統 MAY 繼續辨識與檢核其他來源
- **AND** DXF Review MUST 在該來源未排除或合法解決前禁止完成
#### Scenario: 所有候選皆不合法
- **WHEN** source的所有body或relationship hypotheses均未通過hard gates
- **THEN** 系統 SHALL 保留structured rejection reasons並保持unresolved
#### Scenario: 多個非等價遮蔽候選
- **WHEN** 多個非等價occluded body hypotheses競爭相同evidence且無法唯一消歧
- **THEN** 系統 MUST 回報body ambiguity，不得依分數或順序選擇
#### Scenario: Unresolved CornerBrace 不阻止其他構件繼續處理
- **WHEN** CornerBrace unresolved
- **THEN** operation SHALL 繼續處理其他獨立來源
#### Scenario: Unresolved CornerBrace blocks Review completion
- **WHEN** unresolved source尚未被排除或合法修正
- **THEN** DXF Review MUST NOT 完成
#### Scenario: 重複重合圍令使角撐關聯保持 unresolved
- **WHEN** unique body對兩個幾何重合但identity不同的Walers均有hard-valid assessment
- **THEN** automatic connection SHALL 保持unresolved
#### Scenario: 排除重複圍令後重新辨識
- **WHEN** 使用者排除其中一個重複Waler並重新辨識
- **THEN** 系統 SHALL 只依剩餘active facts建立assessment
#### Scenario: 重複圍令輸入順序不影響 ambiguity
- **WHEN** competing Waler sources的輸入順序互換
- **THEN** relationship ambiguity與candidate identities SHALL 維持等價
#### Scenario: 單一圍令關聯可完成 connection
- **WHEN** unique body只剩一組hard-valid finite Waler／Strut assessment
- **THEN** 系統 SHALL automatic建立該connection

### Requirement: 遮蔽辨識不得建立第二份工程 truth

Recognition、diagnostics、repair、candidate points與Presentation MUST共用同一`BodyGeometryEvidence`及其structured admission／stop evidence。Admission evidence MUST包含Body identity、有限relationship source identities與交點、`D`、slenderness、每端extension、左右visible union length、threshold、verdict及rejection reasons。下游 MUST NOT重新列舉rails、改選tracks、使用另一套gap／coverage邏輯、把admission結果寫回Body geometry，或解析格式化message取得工程資料。

#### Scenario: 下游重用同一Body geometry
- **WHEN** Body通過前段且Ownership選出唯一geometry
- **THEN** centerline、width、Terminal、Ownership、formalization、diagnostics與repair SHALL使用同一selected pair、midline及source intervals

#### Scenario: Admission結果不污染Body
- **WHEN** current active relationship或visible-length verdict改變
- **THEN** `BodyGeometryEvidence` SHALL維持不變
- **AND** admission evidence SHALL保存該次operation結果

#### Scenario: 下游不得解析message
- **WHEN** Review或repair需要stop reason或工程量測
- **THEN** 系統 SHALL使用structured evidence，MUST NOT解析`ValidationMessage`文字

#### Scenario: 顯示不建立第二份計算
- **WHEN** Presentation顯示`D`、threshold及左右visible length
- **THEN** 它 SHALL只格式化structured evidence，不得自行重算或選winner
#### Scenario: 下游重用同一 body geometry
- **WHEN** recognition 已選出唯一 body geometry
- **THEN** centerline、width、diagnostics 與 repair SHALL 使用同一 selected pair、midline 與 source intervals
#### Scenario: Relationship 結果不污染 body
- **WHEN** 同一 body 的不同 assessments 具有不同 coverage、gaps、classification 或 hard-valid outcome
- **THEN** `BodyGeometryEvidence` SHALL 維持不變
- **AND** 各 assessment SHALL 保存自己的結果
#### Scenario: 下游不得解析 message
- **WHEN** Review 或 repair 需要 body／relationship evidence
- **THEN** 系統 SHALL 使用 structured data
- **AND** MUST NOT 解析 diagnostic message 文字
#### Scenario: 下游重用同一 selected pair
- **WHEN** centerline、diagnostics、repair或candidate points需要本體軸線
- **THEN** 下游 SHALL 重用 `BodyGeometryEvidence` 的selected pair與midline
- **AND** MUST NOT 重新選擇finite LINE pair

### Requirement: 可見本體長度取代逐缺口遮擋資格

對恰好一組finite Waler／Strut relationship，系統 MUST以Body midline與兩個有限工程交點沿canonical direction的距離作為`D`。兩selected physical supports各自 SHALL只在兩交點所界定的有限span內，合併實際interval overlaps並計算union length；同一區間不得重複計數，任何正gap長度為零但不得阻止gap兩側實際interval分別貢獻，terminal portions照實計入。系統 MUST NOT為此辨識gap原因、要求occluder、以`<=50 mm` seam填入長度，或只量中央區間。

Admission threshold MUST為`0.5 × (D - 600.0 mm)`，其中`600.0 mm`代表兩端各`300.0 mm`的固定扣除。左右任一側visible union length MUST嚴格大於threshold；等於或低於均不合格。公式扣除與每端最多`600.0 mm`的連接恢復是兩個獨立規則，不得互相抵銷。兩側皆不合格時該Body停止；任一側通過即可繼續，另一側不足不得單獨否定。

舊逐軌coverage `>=50%`、`>50 mm` gap分類、finite occluder corridor及`complete／occluded` classification MUST NOT再作automatic eligibility、formalization、repair eligibility或diagnostic winner的必要條件。原始gap、terminal及occluding lines仍可留作source provenance或其他既有幾何用途，但不得回復舊gate。

#### Scenario: 左側通過而右側不足
- **WHEN** `D=4600 mm`，threshold為`2000 mm`，左側visible union為`2100 mm`而右側為`1200 mm`
- **THEN** Body SHALL通過visible-length gate

#### Scenario: 任一側恰等於門檻
- **WHEN** 最大visible union恰為threshold
- **THEN** Body MUST不通過，因規則使用嚴格`>`

#### Scenario: 缺口兩側分別計入且缺口本身不計
- **WHEN** 同一側在span內有長`900 mm`與`700 mm`的兩段interval，中間有任意正gap且無occluder evidence
- **THEN** visible union SHALL為`1600 mm`
- **AND** 系統 MUST NOT把gap長度加進union或因缺少occluder拒絕

#### Scenario: Terminal portions照實計入
- **WHEN** selected support的實際visible interval延伸至端板／terminal區域且位於Waler–Strut span內
- **THEN** 該實際interval SHALL計入visible union，不另從numerator扣除300 mm端部

#### Scenario: Overlap只算一次
- **WHEN** 同一physical support的raw fragments在span內重疊`250 mm`
- **THEN** union length MUST只計一次重疊區，raw fragments仍完整保留provenance

#### Scenario: 單端連接恢復超過600 mm
- **WHEN** Body axis到其中一個有限工程交點需要由有限Body端點向外超過`600.0 mm`
- **THEN** relationship MUST先因extension超限失敗，不得以visible length或公式扣除補償

#### Scenario: Complete／occluded分類不再決定formal結果
- **WHEN** Body通過唯一有限關係、width、slenderness、extension、visible-length、Ownership及其他未變hard gates
- **THEN** 系統 SHALL可建立formal CornerBrace，不得要求`complete`或`occluded`classification
