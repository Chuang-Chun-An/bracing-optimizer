# dxf-corner-brace-end-plate-ownership Specification

## 閱讀導航

- **現在必讀（P0）**：「原始有限線段必須支持完整封閉端板外框」、「端板必須有唯一本體歸屬」、「僅排除已證明的端板附屬本體假設」。
- **實作前閱讀（P1）**：「既有端板與工程資格保持相容」、[設計](../../changes/archive/2026-11-05-add-corner-brace-end-plate-ownership/design.md) D1～D5，以及[本體列舉規格](../dxf-corner-brace-occluded-rail-recognition/spec.md)「完整候選必須全部列舉並優先於遮蔽 fallback」。
- **需要時再讀（P2）**：[遮蔽規格](../dxf-corner-brace-occluded-rail-recognition/spec.md)的缺口證據、[中心線延伸規格](../dxf-corner-brace-centerline-extension/spec.md)。Solver、UI、圍令辨識與形狀範本均可先跳過。

- **效能維護／條件式閱讀（P1）**：新增的交點證據重用七項要求（R1–R7）屬 Implementation Detail，涵蓋 exact input、root lifecycle、輸出／來源透明性、fallback、效能驗收及停止條件；只檢查既有工程資格時可先跳過。

- **本體選擇／條件式閱讀（P1）**：本規格引用 G1–G4 時，另讀[來源內分組與完整本體選擇](../dxf-corner-brace-body-group-selection/spec.md)；未證明範圍保留原流程與原阻擋。
- **P1／合格模板條件式閱讀**：[模板 T8](../dxf-corner-brace-block-body-template/spec.md) 的完整集合、跨組獨立性與重型分析未執行例外；資格不足仍維持目前完整辨識。

## Purpose

定義角撐來源內完整端板外框的保守辨認與唯一歸屬，使可證明完全屬於端板的短邊假候選不再形成額外角撐，並保留來源幾何、既有端板線及遮蔽辨識，以及證據不足時的原有未解處理。

## Requirements

### Requirement: 原始有限線段必須支持完整封閉端板外框

本能力此次變更 SHALL 僅加入T8模板安全資格成立時的省略例外；一般分組缺口修補與端板假設／真正第二本體的新分類不在範圍。模板專用證明不足時 SHALL 保持目前完整來源、一般active集合、端板及Ownership處理；不得把額外資格guard傳回一般辨識改變winner／formal或新增blocker。既有可用本體模板不因新省略資格miss被關閉，未經唯一附屬證明的線也不得因外觀而標為端板或刪除。

本Requirement的完整外框／錨定／歸屬／附屬排除 SHALL 適用首次完整分析及實際執行完整路徑者。僅T1–T8／G3已證明完整本體集合、各組可靠且無跨組依賴、當地來源與誤差資格保持的後續實例， SHALL 保留finite sources／Terminal cuts而明示省略重型graph／outlines／Ownership。多組不是自動拒絕理由，但分組標籤、首支成功或沒有對方admission也不是獨立性。首次結構性獨立證據可調查全部可能組，不授權未admitted Body成為當地正式host或formal。無獨立證據／真跨組問題保留完整判斷及blocker，不複製首支proved／unproved／suppression，不改下文resolver、containment或工程gates。

本功能屬 DXF recognition policy／Implementation Detail，MUST NOT 增加角撐成立的 Engineering Hard Constraint。系統 SHALL 僅對同一既有 exact source 內、由原始有限線段支持的非退化、無自交完整封閉輪廓 P，通過特定本體 A 與特定端部 T 的錨定後，建立端板候選 `(A, T, P)`。輪廓可由多條 LINE／polyline segments 組成，不要求單一 closed polyline。

閉合及連通只 SHALL 容許 `<= 0.000001 mm` 的數值誤差；該值為數值精度而非施工或 DXF 缺口容差。系統 MUST NOT 使用既有 25／50 mm 容差、圍令的虛擬 closure、外插線、最近點吸附、形狀範本、殘線相似程度或推定缺邊建立本案外框。板件邊界的每一段都 MUST 有原始有限線段完整支持；等價重疊線可正規化，不能重複增加證據。

此精度 SHALL 僅處理 coordinate normalization、topological equality 與 source-faithful closure，MUST NOT 作工程 tolerance、補真正 DXF gap、延長線、創造原圖不存在的 junction 或把附近板件拉至 rail。節點等價群組的最大兩點距離 MUST `<= 0.000001 mm`，不得以 transitive chaining 跨越此上限。

系統 SHALL 對實際參與 Ownership 的本體及各端部同等檢查錨定，不得用端板大小或關係分數反選宿主。對具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 單位，參與集合為同原 root 全部 active winners；其他範圍維持原 admitted Body 集合。完整來源圖及原始候選 ledger MUST 保存；落選不是端板附屬證明。錨定 MUST 同時具備：P 在 A 的單一有限端部，不在中段、不包住 A 全體或兩端；兩 selected rails 的同一端各有原始有限支持與 P 的直接 junction；兩 rail 均有真正原始有限 continuation 延伸至 P 外、往 A 另一端延續。不得把 A 中段截取成端部、用無限 supporting line 或接近／吸附代替直接 junction。

板外 continuation MUST 可追溯至正規化前原始有限覆蓋，超過 `0.000001 mm` 的數值等價範圍；不能來自正規化、交點切分、overlap 差分、重複線浮點尾巴或虛擬延伸的人工殘段。系統 MUST NOT 另外增加 1／5／25／50 mm 最小板外長度。

一般來源圖可列舉／快取任意 bounded contours，但未通過錨定者 MUST NOT 進入端板候選或端板歧義計數。內部細線及等價共線分割不應單獨否定已證明外邊界；同一 A／T 若仍有多個通過錨定、非等價且改變歸屬的 P，系統 MUST 保留未證明，不得以最長、最大面積、最少邊或輸入順序選擇。通過錨定仍 MUST 通過下列唯一本體歸屬與附屬證明才可排除假設。

#### Scenario: 多條原始線段組成完整輪廓
- **WHEN** 同來源的有限線段首尾接合，界定非退化、無自交外輪廓，且通過 A／T 的雙 rail 同端錨定與真正板外延伸條件
- **THEN** 系統 SHALL 保留該端部錨定完整外框證據，供歸屬判斷使用

#### Scenario: 數值誤差的等號邊界
- **WHEN** 原本相接的端點因數值表示相差恰好 `0.000001 mm`，且其他外框與端部錨定證據合格
- **THEN** 系統 SHALL 容許該數值誤差
- **AND** 大於此值且沒有其他原始線段支持的實際缺口 MUST NOT 被補合

#### Scenario: 端板外框缺一條邊
- **WHEN** 外觀近似端板但缺少任一外邊，或殘線之間有超出數值精度的未覆蓋區間
- **THEN** 系統 MUST NOT 建立可授權排除的完整端板外框證據
- **AND** SHALL 對該範圍保留既有候選處理

#### Scenario: 輪廓內有重疊線與內部細節
- **WHEN** 端部錨定完整外邊界唯一，來源另有等價重疊線或不改變外邊界的內部細線
- **THEN** 系統 SHALL 將等價邊視為同一支持，不因重複線數增加判定權重
- **AND** SHALL 保留原始來源以供預覽及其他既有辨識使用

#### Scenario: 自交或競爭外輪廓
- **WHEN** 輪廓退化、自交，或同一 A／T 存在多個通過錨定、非等價且改變歸屬的外輪廓
- **THEN** 系統 MUST NOT 依該輪廓排除任何本體假設

#### Scenario: 本體外框與內部小面不自動形成端板歧義
- **WHEN** 來源同時有 A 的閉合本體輪廓、真正端部小板 P、包住 A 加 P 的大輪廓及內部小面，且僅 P 通過 A／T 錨定
- **THEN** 系統 SHALL 僅以 P 作該 A／T 的端板候選
- **AND** MUST NOT 將其他未錨定輪廓算成競爭端板而否定 P

#### Scenario: 浮點尾巴不能當板外本體延伸
- **WHEN** 任一 rail 扣除 P 後只剩切分、差分或重複浮點覆蓋造成的殘段，沒有超過數值等價範圍的真正原始板外支持
- **THEN** 系統 MUST NOT 認定該 rail 具備獨立板外 continuation
- **AND** SHALL 保留相關本體假設及既有未解處理

#### Scenario: 真正短板外延伸不另受工程長度門檻
- **WHEN** 兩 rail 的真正原始板外支持均超過數值等價範圍但小於 1 mm，其他錨定及歸屬條件合格
- **THEN** 系統 MUST NOT 僅因延伸未達 1／5／25／50 mm 否定此幾何證據
- **AND** SHALL 另依既有工程條件評估 A

#### Scenario: 合格單一本體模板的明確例外
- **WHEN** 同一來源的完整集合缺少T8所需的可靠本體／跨組獨立性／誤差或唯一來源重綁證明
- **THEN** MUST 保持原完整來源、完整端板及 component 判斷，不得以其他 INSERT 已成功或工程關係成立代替 Ownership 證明。

### Requirement: 端板必須有唯一本體歸屬

本Requirement的完整外框／錨定／歸屬／附屬排除 SHALL 適用首次完整分析及實際執行完整路徑者。僅T1–T8／G3已證明完整本體集合、各組可靠且無跨組依賴、當地來源與誤差資格保持的後續實例， SHALL 保留finite sources／Terminal cuts而明示省略重型graph／outlines／Ownership。多組不是自動拒絕理由，但分組標籤、首支成功或沒有對方admission也不是獨立性。首次結構性獨立證據可調查全部可能組，不授權未admitted Body成為當地正式host或formal。無獨立證據／真跨組問題保留完整判斷及blocker，不複製首支proved／unproved／suppression，不改下文resolver、containment或工程gates。

本 Requirement 定義端板附屬證明，不授權完整度選擇；兩者 MUST 分開記錄。具 `dxf-corner-brace-body-group-selection` G1／G2 證明的 canonical 範圍 SHALL 先選 active winners，再於同原 root 全來源共同檢查；不能藉分組隱藏跨組多宿主。以下幾何與 component 規則 MUST 用於該 active 集合；未證明範圍維持原 admitted 集合及原處理。

系統 SHALL 在全部本體假設列舉及前段准入後，依序取得原始來源圖、合格端部錨定 tuple、附屬關係、完整歸屬分解，再篩除已證明的附屬 eligibility。合法歸屬 MUST 同時具備前述錨定證據、下述全部本體支持與無獨立反證，且在互相影響的 component 中沒有其他非等價有效宿主或互斥分解。僅接近、僅中心線相交、僅同圖層、僅外觀近似或僅線較短均 MUST NOT 授權歸屬。

歸屬 MUST 為純來源幾何事實，不得依 Waler／Strut 的距離、工程連接成敗、高程、材料名稱、圖塊名稱、顯示 ID 或關聯評分反選宿主。系統 MUST 評估參與集合內所有相關假設及完整來源反證；不能因完整度落選就認定其餘都是端板。互相歸屬的循環、同板多宿主、共享端板造成的不同有效分解均 MUST 保持未證明，不得自動排除。

Component SHALL 依同一 body 參與關係、同 terminal 的競爭合格 P、同 P 多宿主、共用有限支持的互斥解釋，以及附屬／宿主依賴的傳遞閉包界定；不得跨 exact source，亦不得僅因同來源或空間靠近就合併。系統 MUST 在每個 component 上同時處理同端多板、同板多宿主、循環、重疊分解、競爭獨立本體及真多本體；僅幾何、角色、支持分配均等價的表示可合併。無解、多解或反證未決的 component SHALL 保留全部原假設，其他獨立 component 的已證明歸屬仍可成立。不得刪除 active 本體或來源線使歸屬唯一，或以保留本體數量／順序選分解。依 G2 退出競爭的替代解釋 SHALL 保留原 geometry、admission 及選擇理由，不得被標為已證明附屬。

#### Scenario: 本體端部具有唯一完整端板
- **WHEN** A 的同一端兩條邊線與完整板件直接接合，兩條邊線各有板外延伸，且沒有其他有效宿主
- **THEN** 系統 SHALL 建立該端板屬於 A 的唯一幾何證據

#### Scenario: 板件位於本體中段或只靠近本體
- **WHEN** 閉合輪廓位於 A 中段、未接到兩條邊線同一端，或僅在距離容差內接近
- **THEN** 系統 MUST NOT 將它判為 A 的端板而排除候選

#### Scenario: 不同來源具有相同或相鄰輪廓
- **WHEN** 其他 exact source 的板件幾何與 A 重合或相鄰
- **THEN** 系統 MUST NOT 跨來源建立本案附屬排除權限

#### Scenario: 同一圖塊包含兩個真實本體
- **WHEN** 同來源包含可獨立成立的 A、D，各有本體邊線與各自端部細節
- **THEN** 系統 SHALL 分別判斷兩者的端板，保留兩個本體的既有資格
- **AND** MUST NOT 因同來源而限制為一支角撐

#### Scenario: 同板多宿主或互相歸屬
- **WHEN** 板件可歸給兩個非等價宿主，或候選需要互相排除才使另一個宿主唯一
- **THEN** 系統 MUST 保留競爭候選及既有未解處理

#### Scenario: 圍令尚未完成接觸面
- **WHEN** 同一組來源幾何的端板歸屬證據不變，但外部 Waler 工程線或其正式化狀態改變
- **THEN** 系統 SHALL 得到相同的端板歸屬結果
- **AND** 工程連接資格 SHALL 另按目前 Waler／Strut 事實計算

#### Scenario: 同端多板與重疊分解
- **WHEN** 同一 A／T 有多個非等價合格端板，或共享支持造成多種不同有效角色／附屬分解
- **THEN** 系統 MUST 在該 component 保留原候選與未解結果
- **AND** MUST NOT 選第一個宿主或依序排除候選來消歧

#### Scenario: 獨立歧義不阻擋已證明群組
- **WHEN** 同 exact source 中兩個 component 沒有支持、候選或歸屬依賴，其中一個歸屬唯一而另一個有宿主歧義
- **THEN** 系統 SHALL 採用唯一 component 的已證明附屬分類
- **AND** SHALL 保留歧義 component 的全部原假設與既有錯誤處理

#### Scenario: 合格單一本體模板的明確例外
- **WHEN** 同一來源的完整集合缺少T8所需的可靠本體／跨組獨立性／誤差或唯一來源重綁證明
- **THEN** MUST 保持原完整來源、完整端板及 component 判斷，不得以其他 INSERT 已成功或工程關係成立代替 Ownership 證明。

### Requirement: 僅排除已證明的端板附屬本體假設

本Requirement的完整外框／錨定／歸屬／附屬排除 SHALL 適用首次完整分析及實際執行完整路徑者。僅T1–T8／G3已證明完整本體集合、各組可靠且無跨組依賴、當地來源與誤差資格保持的後續實例， SHALL 保留finite sources／Terminal cuts而明示省略重型graph／outlines／Ownership。多組不是自動拒絕理由，但分組標籤、首支成功或沒有對方admission也不是獨立性。首次結構性獨立證據可調查全部可能組，不授權未admitted Body成為當地正式host或formal。無獨立證據／真跨組問題保留完整判斷及blocker，不複製首支proved／unproved／suppression，不改下文resolver、containment或工程gates。

本 Requirement 的「排除」專指已證明端板附屬的資格排除。依 `dxf-corner-brace-body-group-selection` G1／G2 另行退出 active 競爭的落選解釋 MUST 不被稱為已證明附屬；其來源與證據保留，正式診斷依 G4 處理。以下對候選的保留及原錯誤處理，SHALL 在未取得 G1／G2 安全選擇證明時完整適用；已取得證明時仍 MUST 保留全部原 geometry／admission／來源及 active 本體的真實 blocker，不要求每個落選者都有 polygon 附屬證明。

某本體 B 的全部本體支持證據 MUST 被端板 P 解釋，且沒有未排除的獨立本體反證，才 SHALL 被標為附屬假候選。本體支持 MUST 包含 B selected tracks 的全部原始有限支持、同 rail 解釋的等價支持，以及原始幾何中沿該 rail 直接連續相接／重疊至真正中斷處的 continuation，不能只檢查選定 pair。直接連續與等價僅允許前述數值精度，不得跨 25／50 mm 缺口收納線段。

系統 MUST 另外保留完整列舉中與 B 共用非零有限 rail 支持、主張該支持屬於獨立本體的 body／track 解釋及其 active／落選處置，記錄共用區間、延續來源及成員理由，並於同一分解檢查 active 競爭及全部 raw source 是否真構成 B 獨立反證；已證明同單位的落選解釋本身不再作獨立 competitor，但其真實來源支持 MUST 不遺失。其他 body 的全部線不因共邊就自動變成 B 的支持；可以一致解釋為宿主／端板或其他真本體的線不單獨否定附屬分類。B 的板內 pair 原本可列舉也不單獨算反證；若仍有不能被端板解釋的本體支持／競爭延續使 B 的非等價獨立解釋可行、相關支持延伸板外，或影響結果的成員／反證關聯無法證明，MUST 保留 B。無此直接關聯的外部細節、文字、另一真本體或僅支持其他解釋的線，MUST NOT 單因同來源被當成 B 反證。

包含 SHALL 以 P 的實際閉合多邊形區域及其邊界為準，逐一檢查原始支持 fragment 全長；系統 MUST NOT 以 AABB／OBB、convex hull、端點或中點、投影區間、25／50 mm 外擴或拓樸補洞代替。Bounding box 僅可提前否定。凹形區域的兩端在內不足以證明全段在內；任何一部分落在板外 MUST 保留 B，不得裁切片段後排除整體。只允許前述數值精度，不能新增 containment margin。系統 MUST 在完整未裁減集合的相關 component 確認唯一無循環分解後，才一次採用分類。

排除 SHALL 僅影響該假候選的獨立 body-hypothesis eligibility。具 G1／G2 證明的 canonical 範圍 MUST 先完成前段 admission、再選 proposed active winners，之後才在完整來源執行本 Requirement 的附屬排除；該排除 MUST 早於最終關係重驗、正式本體發布及衍生診斷，不得被解讀為早於 G2 排序或前段 finite relationship probe。未具 G1／G2 證明的範圍 SHALL 保留原流程中先附屬排除、再原 body-set 選擇及下游 relationship assessment 的順序；原路徑自身的前段 admission 邊界不變。系統 MUST NOT 刪除原始 LINE／fragment、source handle／root、端板或遮蔽證據、宿主證據、既有工程關聯、保存 subject 或人工排除決策，也不得持久化 suppression 清單或改 DXF。宿主 signature／rails／width／midline MUST 不變。同 source 的宿主 A、真本體 D 及其他保留／競爭假設仍依原流程產生其錯誤；不得事後按 code／handle／source 清理診斷。

每次排除 MUST 保留 exact source 原始支持 → A signature／terminal → 完整 P 逐邊支持 → 雙直接 junction → 真正板外 continuation → B 全部支持成員及包含 → 無獨立反證 → component 唯一分解 → 被排除 body signature 的可檢查證據鏈；另可核對宿主幾何不變及下游 blocker 保留。外框／歸屬不足不應額外製造新 blocker，但 MUST 沿用原候選及原錯誤處理，不能宣告整個來源成功。

#### Scenario: A 加上端板細線形成的 B 與 C
- **WHEN** A 的端部錨定外框及 component 歸屬唯一，B、C 的全部本體支持各完整位於對應實際多邊形，且無獨立本體反證
- **THEN** 系統 SHALL 排除 B、C 的獨立本體資格並繼續處理 A
- **AND** MUST NOT 再因 B、C 無法各自連接 Waler／Strut 產生額外未解錯誤

#### Scenario: 本體邊線只有部分落在端板內
- **WHEN** D 的任一 selected rail fragment 延伸至端板外，或另有不能排除的獨立本體證據
- **THEN** 系統 MUST 保留 D，不得僅依較短、相近或工程連接失敗將它略過

#### Scenario: 在 bounding box 內但在實際端板外
- **WHEN** B 的 fragment 全在 P 的 AABB／OBB 內，但有一段位於實際 polygon 外
- **THEN** 系統 MUST 保留 B，不得以包圍盒包含授權排除

#### Scenario: 凹形端板包含兩端但不包含中段
- **WHEN** B 的 fragment 兩端都在凹形 P 內或邊界上，但中段穿出 P
- **THEN** 系統 MUST 保留 B，不得裁去中段或以端點／convex hull 測試排除

#### Scenario: 選定 pair 在板內但相關本體支持在板外
- **WHEN** B 的 selected pair 完全在 P 內，但有真正同 rail continuation 或直接競爭解釋支持 B 在板外作為獨立本體，且無法在同一分解排除
- **THEN** 系統 MUST 保留 B 及相關競爭證據，不能只憑 selected pair 包含排除

#### Scenario: 無關外部線不保護附屬假候選
- **WHEN** B 的完整支持被 P 解釋且歸屬唯一，同來源另有與 B 無直接支持／競爭關聯的外部細節或真本體 D
- **THEN** 系統 SHALL 仍可排除 B 的獨立資格
- **AND** SHALL 保留外部線、D 的既有資格及其正常診斷

#### Scenario: 宿主本體本身連接失敗
- **WHEN** B、C 已有合法端板歸屬，但 A 沒有唯一合法的 Waler／Strut relationship
- **THEN** 系統 SHALL 保留 A 的目前關聯錯誤與完成阻擋效果
- **AND** MUST NOT 因端板歸屬成功而將 A 判為成功

#### Scenario: 同來源仍有其他未解假設
- **WHEN** B 已證明附屬，但同 source 的 A、D 或其他保留假設仍有本體／工程關聯問題
- **THEN** 系統 SHALL 在後續原流程保留各問題與完成阻擋效果
- **AND** MUST NOT 因共用 handle／root 或錯誤代碼而清除

#### Scenario: 外框有缺口或歸屬未決
- **WHEN** 無完整端板證據或不能決定唯一宿主
- **THEN** 系統 SHALL 保留原本體候選及原本可能的未解結果
- **AND** MUST NOT 補邊、套用範本或按錯誤代碼批次清除診斷

#### Scenario: 可追溯與順序無關
- **WHEN** 相同來源線段改變輸入順序、任意線段反向，或包含等價重疊邊
- **THEN** 系統 SHALL 得到相同幾何歸屬、候選保留／排除及理由
- **AND** 每個被排除假候選 SHALL 可追溯到原始外框支持與唯一宿主

#### Scenario: Y05 驗收須提供完整證據鏈
- **WHEN** 以 Y05 第三層 `1635`／`16C5` 主張排除 B／C
- **THEN** 系統 SHALL 提供上述每一層幾何證據、唯一分解、A 幾何前後不變及其下游 blocker 保留的核對結果
- **AND** 任一層失敗 SHALL 保留 B／C 與原因，不得僅以 B／C 診斷消失宣告通過或放寬規則

#### Scenario: 合格單一本體模板的明確例外
- **WHEN** 同一來源的完整集合缺少T8所需的可靠本體／跨組獨立性／誤差或唯一來源重綁證明
- **THEN** MUST 保持原完整來源、完整端板及 component 判斷，不得以其他 INSERT 已成功或工程關係成立代替 Ownership 證明。

### Requirement: 既有端板與工程資格保持相容

本Requirement的完整外框／錨定／歸屬／附屬排除 SHALL 適用首次完整分析及實際執行完整路徑者。僅T1–T8／G3已證明完整本體集合、各組可靠且無跨組依賴、當地來源與誤差資格保持的後續實例， SHALL 保留finite sources／Terminal cuts而明示省略重型graph／outlines／Ownership。多組不是自動拒絕理由，但分組標籤、首支成功或沒有對方admission也不是獨立性。首次結構性獨立證據可調查全部可能組，不授權未admitted Body成為當地正式host或formal。無獨立證據／真跨組問題保留完整判斷及blocker，不複製首支proved／unproved／suppression，不改下文resolver、containment或工程gates。

完整外框只 SHALL授權已通過CornerBrace前段admission之Body的附屬假候選排除，不得成為所有角撐成立的必要條件。系統 MUST保持既有端板線擷取、完整finite polygon、雙rail同端直接junction、真正板外continuation、全部Body支持、競爭反證及唯一無循環component分解；不得將完整端板輪廓覆寫為舊端板線證據，或把輪廓內其他線一律升格為端板線。

Ownership輸入的Body集合 MUST只包含已通過`250 mm < separation <=600 mm`、唯一finite Waler／Strut relationship、expected slenderness`>=3`、各端connection extension`<=600 mm`及visible-length admission的Bodies。若具 `dxf-corner-brace-body-group-selection` G1／G2 證明，該集合 SHALL 進一步限為同原 root 各單位的 active winners，在首次與非T8完整路徑一起接受完整來源檢查；落選 admitted Body 及前段停止Body MUST不作為host、subsidiary Body或competitor；然而同root全部原始finite source lines仍 MUST保留於source graph，並可依既有規則支持admitted Body的contour、terminal或counter-evidence。Ownership MUST NOT自行重算或放寬admission，也不得用端板、outline、component結果使失敗Body重新合格。

端板歸屬 SHALL不改原始DXF、Project rows、保存schema、人工reference-template authority或來源排除／還原邊界；新operation的完整路徑 SHALL由current active source geometry重建admission與ownership，合格後續模板只依T8明示省略重型分析，不能重播過期的Body eligibility或歸屬證據。

#### Scenario: 沒有端板但其他條件合格
- **WHEN** admitted Body沒有任何可辨端板外框或端板線，但其他工程條件合格
- **THEN** 系統 SHALL依既有流程允許成立，不因缺少外框而拒絕

#### Scenario: 失敗Body不參與Ownership但raw line保留
- **WHEN** provisional Body B前段失敗，而B的raw line可作admitted Body A的合法outline evidence
- **THEN** Ownership SHALL保留該raw line評估A
- **AND** MUST NOT將B納入host、subsidiary或competitor集合

#### Scenario: 端板不得救回visible-length不足Body
- **WHEN** Body左右visible union皆未嚴格超過threshold，但具有完整端板或outline
- **THEN** Ownership MUST不接收該Body，也不得以端板補償visible-length不足

#### Scenario: 既有端板線不再解釋gap eligibility
- **WHEN** admitted Body具有既有端板線或中間gap附近的finite line
- **THEN** 該線 MAY依既有Terminal／Contour用途保留
- **AND** MUST NOT恢復逐gap occluder gate、complete／occluded分類或把gap長度算入visible union

#### Scenario: 原始來源及暫停續作
- **WHEN** Review暫停／續作或排除／還原相關來源後重新辨識
- **THEN** 系統 SHALL保留既有人工／高程／來源契約，從current geometry先重建admission再重建Ownership
- **AND** MUST NOT依失效的outline、host或舊admission略過目前候選

#### Scenario: 誤繪或未知用途來源
- **WHEN** 來源名稱或使用者描述暗示誤繪，但沒有正式前段或Ownership證據授權排除
- **THEN** 系統 MUST NOT依名稱自動忽略它，SHALL沿既有來源處理與unresolved語意
#### Scenario: 既有端板線仍可解釋缺口
- **WHEN** 既有端板線擷取及遮蔽條件成立，但整個端板輪廓不完整
- **THEN** 系統 SHALL 保留原端板線證據與既有缺口判定結果
- **AND** 僅不授權本案附屬排除

#### Scenario: 已證明單位的落選不等於端板
- **WHEN** admitted B 在 G2 完整度比較落選，卻沒有唯一 polygon 附屬證明
- **THEN** 系統 SHALL 保存 B 的原 geometry／admission／來源及落選理由，退出 active 競爭但 MUST NOT 宣告其為已證明端板

#### Scenario: 跨組共用端板不可被切開
- **WHEN** 同 root 兩單位的 active 本體共用同一端板
- **THEN** 系統 MUST 在完整來源同時檢查它們，保留既有多宿主未解；不得分別獨立執行後宣告成功

#### Scenario: 合格單一本體模板的明確例外
- **WHEN** 同一來源的完整集合缺少T8所需的可靠本體／跨組獨立性／誤差或唯一來源重綁證明
- **THEN** MUST 保持原完整來源、完整端板及 component 判斷，不得以其他 INSERT 已成功或工程關係成立代替 Ownership 證明。

#### Scenario: 真正獨立的多組不必反覆共同分解
- **WHEN** 首次完整清冊及來源已證明各組無共用支持／端板／宿主／循環依賴，後續T8完整適用
- **THEN** SHALL各自沿用可靠本體與首次獨立性，不重算共同Ownership；仍保留當地cuts及來源權限，不能把未執行標為當地proved。

### Requirement: 交點證據只可對完整相同的輸入重用

R1：系統 SHALL 僅對同一 root operation 內，完整輸入、數值政策及 predicate 相依 context 都可證明 exact-equivalent 的 `finite_junctions` 請求重用成功結果。對合格輸入，同 key 的原 predicate SHALL 只求值一次，後續請求重用其結果；不得重用其他 predicates 的結果。

等價 SHALL 保留所有座標的實際數值表示、first／second argument order、每條 line 的端點 orientation、signed zero 及實際 precision。系統 MUST NOT 以 rounding、quantization、approximate hash、bbox、任意排序或 tolerance equality 代替完整等價。函式未讀取的 segment identity／provenance 不作幾何結果相依，但 caller 自己的來源證據 MUST 保留。

#### Scenario: 同 root 完整相同的交點請求
- **WHEN** 同一 root 以完全相同、已證明安全的輸入與政策重複要求交點
- **THEN** 原 predicate SHALL 只執行一次，後續取得與第一次完全相同內容及順序的結果

#### Scenario: 相近但不完整相同
- **WHEN** 任一座標改變一個 binary64 ULP、signed zero 改變、first／second 交換、line 反向或 precision 改變
- **THEN** 系統 MUST NOT 視為原 key 的 cache hit；SHALL 依目前可證明的完整 context 重新計算或走原路徑

### Requirement: 暫時交點證據不得跨越 root operation

R2：新 evidence table SHALL 僅屬於一個既有 exact-source root 的一次實際 assessment，正常結束及例外離開都 MUST 清空。不得跨 root、DXF、Review、Resume、其他 operation 或 persistence 分享；不得新增 global、module persistent、LRU 或其他隱式共享 cache。Memo MUST NOT 成為回傳 model、ownership assessment、既有結果 cache key 或序列化狀態的一部分。

#### Scenario: 相同幾何出現在下一 root 或重新辨識
- **WHEN** 另一 root、另一 DXF、Resume 後或重新辨識要求相同交點
- **THEN** 本案 memo SHALL 從空狀態開始，不沿用前次 operation 的 entries

#### Scenario: Root 中途例外
- **WHEN** root assessment 因原 predicate 或 caller 例外中止
- **THEN** memo entries MUST 清空，例外沿原契約傳遞，不能留下可於後次操作命中的表

### Requirement: 命中與未命中必須對辨識結果透明

R3：Cache hit、miss、停用或 fallback SHALL 與執行原 predicate 得到 exact-equivalent recognition output，包含 final corner braces、candidate geometry、source handles、contours、rail/body hypotheses／relationships、ownership、ambiguity／unresolved、messages／diagnostics 及 deterministic ordering。正常獨立呼叫與既有 API 的無 provider 路徑 SHALL 保持原行為。

只有深不可變的成功結果可直接分享；不得因共享 mutable object 改變 caller。空交點是有效成功結果，不能誤當 miss 或 error。原 predicate 例外不得 memoize、掩蓋、轉為空 tuple 或改變 type／message。

#### Scenario: 成功且沒有交點
- **WHEN** 合格請求第一次成功回傳空 tuple，之後同 root 重複相同請求
- **THEN** 後續 SHALL 命中該成功空結果，不增加原 predicate executions，不改 caller 的空結果處理

#### Scenario: 原 predicate 失敗
- **WHEN** 原 predicate 對某輸入拋例外
- **THEN** 系統 SHALL 傳遞原 type／message，不保存失敗結果；之後同輸入仍執行原 predicate

#### Scenario: 完整 reference 比較
- **WHEN** 比較原 reference 與啟用 reuse 的相同來源輸出
- **THEN** 前述完整欄位與序列順序 SHALL exact 相等，不能只比較數量、geometry tolerance 或診斷是否減少

### Requirement: 所有來源與歧義證據必須保留

R4：重用範圍 SHALL 只限純交點座標結果。每次 caller 的 source／segment identity、support、terminal、ownership 解釋與診斷 SHALL 照原流程生成；不得重用含另一 caller provenance 的高階 evidence，或藉同座標清除原 ambiguity／unresolved。人工決策與正式 Workflow state ownership MUST 不受影響。

#### Scenario: 同座標來自不同 segment identity
- **WHEN** 同 root 內兩個 caller 以不同來源 IDs 提供相同完整幾何輸入
- **THEN** 可重用純交點，但每次建立的證據 SHALL 分別保留當前 source IDs／edge support，不得把先前 caller 的身份帶入

#### Scenario: 多宿主或原未證明狀態
- **WHEN** 原流程因競爭宿主、證據不足或其他原因保留未解
- **THEN** 啟用 reuse SHALL 保留全部原候選、理由、順序與 completion blockers，不得為取得收益刪除其中任一項

### Requirement: 無法證明完整等價時執行原交點判斷

R5：輸入型別、完整 key、政策／binding context 或 return safety 無法證明時，系統 SHALL 執行當時原 caller 會使用的 predicate，不儲存或使用未證明的 cache entry。Fallback MUST NOT 新增工程錯誤、改座標、改 tolerance 或改來源。發現真正 hidden mutable/context dependency 時 SHALL 停止本案 reuse 推進並回報，不透過猜測 key 繼續。

#### Scenario: 非標準數值或 mutable 輸入
- **WHEN** 輸入為 int、自訂 numeric、float subclass、nonfinite 或 mutable container，尚未證明可安全納入 key／共享回傳
- **THEN** 系統 SHALL 原樣傳入原 predicate，不先轉型；其原結果或例外均保留

#### Scenario: Operation 中相依 context 不再穩定
- **WHEN** 發現 precision 或已檢查 binding 改變，無法保證既有 entries 仍適用
- **THEN** SHALL 清空並停用該 root memo，執行原路徑；不得使用舊 entry 或新增不同的工程判斷

### Requirement: 效能驗收必須揭露實際執行與完整時間

R6：效能報告 SHALL 同時提供 total calls、eligible unique keys、hits、misses、bypasses、actual predicate executions、失敗／空結果、key／guard／lookup／insert overhead、predicate execution time、root total wall time、cache 狀態及計時方法。SHALL 先通過 `1941`／`178D`／`19D4` 的完整 reference 等價與 focused 淨收益，才測完整 Y05 第三層 S-BEAM；後者通過才測完整 workflow。

報告 MUST 保留原始樣本、run order、離散程度及無逐請求計時的完整 wall time。不得把 hit rate、cProfile cumulative time、observer 成本或 roots 加總當成已量得的完整 workflow 加速。

#### Scenario: 高 hit rate 但完整 root 沒有改善
- **WHEN** hits 很高而 key／lookup／guard 成本抵銷原 predicate 工作，或 wall-time 差異無法與重複波動區分
- **THEN** SHALL 不宣告性能驗收通過，保留全部數據並依停止 gate 處理

#### Scenario: 計數與 benchmark 範圍可核對
- **WHEN** 使用相同 source/code、既有 ownership cache 狀態及相同輸入做 paired runs
- **THEN** 報告 SHALL 可核對 `calls = hits + misses + bypasses` 與 `actual executions = misses + bypasses`，並分別揭露 root、S-BEAM、完整 workflow 的 wall time

### Requirement: 不得透過改規則或擴張 predicate 達成效能目標

R7：本 change SHALL 僅重用第一個選定 predicate `finite_junctions`。不得為效能改 corner-brace／ownership 工程語意、來源、tolerance、排序、cycle／contour／candidate 集合或採用近似刪減。安全性、等價或淨收益 gate 不通過時 SHALL 停止，不自動加入 `point_in_polygon`、`polygon_line_parts` cache、cross-root cache 或其他 scope；任何擴張 MUST 先依第一階段實測重新 review。

#### Scenario: 第一個 predicate 的收益不足
- **WHEN** focused 或完整案例反覆顯示新 memo 沒有可重現淨收益
- **THEN** SHALL 停止並回報，不改判斷規則、不刪 assertion，也不以其他 predicates 補 KPI

#### Scenario: 需要超出 scope 才能成立
- **WHEN** 實作發現必須跨 root、調整精度、刪輪廓或改既有 Workflow／持久化才有收益
- **THEN** SHALL 保留原流程，回到 review 決定是否另行規劃，本 change 不自行包含該擴張
