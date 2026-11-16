# dxf-corner-brace-end-plate-ownership Specification

## 閱讀導航

- **現在必讀（P0）**：「原始有限線段必須支持完整封閉端板外框」、「端板必須有唯一本體歸屬」、「僅排除已證明的端板附屬本體假設」。
- **實作前閱讀（P1）**：「既有端板與工程資格保持相容」、[設計](../../changes/archive/2026-11-05-add-corner-brace-end-plate-ownership/design.md) D1～D5，以及[本體列舉規格](../dxf-corner-brace-occluded-rail-recognition/spec.md)「完整候選必須全部列舉並優先於遮蔽 fallback」。
- **需要時再讀（P2）**：[遮蔽規格](../dxf-corner-brace-occluded-rail-recognition/spec.md)的缺口證據、[中心線延伸規格](../dxf-corner-brace-centerline-extension/spec.md)。Solver、UI、圍令辨識與形狀範本均可先跳過。

## Purpose

定義角撐來源內完整端板外框的保守辨認與唯一歸屬，使可證明完全屬於端板的短邊假候選不再形成額外角撐，並保留來源幾何、既有端板線及遮蔽辨識，以及證據不足時的原有未解處理。

## Requirements

### Requirement: 原始有限線段必須支持完整封閉端板外框

本功能屬 DXF recognition policy／Implementation Detail，MUST NOT 增加角撐成立的 Engineering Hard Constraint。系統 SHALL 僅對同一既有 exact source 內、由原始有限線段支持的非退化、無自交完整封閉輪廓 P，通過特定本體 A 與特定端部 T 的錨定後，建立端板候選 `(A, T, P)`。輪廓可由多條 LINE／polyline segments 組成，不要求單一 closed polyline。

閉合及連通只 SHALL 容許 `<= 0.000001 mm` 的數值誤差；該值為數值精度而非施工或 DXF 缺口容差。系統 MUST NOT 使用既有 25／50 mm 容差、圍令的虛擬 closure、外插線、最近點吸附、形狀範本、殘線相似程度或推定缺邊建立本案外框。板件邊界的每一段都 MUST 有原始有限線段完整支持；等價重疊線可正規化，不能重複增加證據。

此精度 SHALL 僅處理 coordinate normalization、topological equality 與 source-faithful closure，MUST NOT 作工程 tolerance、補真正 DXF gap、延長線、創造原圖不存在的 junction 或把附近板件拉至 rail。節點等價群組的最大兩點距離 MUST `<= 0.000001 mm`，不得以 transitive chaining 跨越此上限。

系統 SHALL 對全部已列舉本體及各端部同等檢查錨定，不得先選宿主。錨定 MUST 同時具備：P 在 A 的單一有限端部，不在中段、不包住 A 全體或兩端；兩 selected rails 的同一端各有原始有限支持與 P 的直接 junction；兩 rail 均有真正原始有限 continuation 延伸至 P 外、往 A 另一端延續。不得把 A 中段截取成端部、用無限 supporting line 或接近／吸附代替直接 junction。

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

### Requirement: 端板必須有唯一本體歸屬

系統 SHALL 在全部本體假設列舉後、最終本體集合選擇前，依序取得原始來源圖、合格端部錨定 tuple、附屬關係、完整歸屬分解，再篩除已證明的附屬 eligibility。合法歸屬 MUST 同時具備前述錨定證據、下述全部本體支持與無獨立反證，且在互相影響的 component 中沒有其他非等價有效宿主或互斥分解。僅接近、僅中心線相交、僅同圖層、僅外觀近似或僅線較短均 MUST NOT 授權歸屬。

歸屬 MUST 為純來源幾何事實，不得依 Waler／Strut 的距離、工程連接成敗、高程、材料名稱、圖塊名稱、顯示 ID 或關聯評分反選宿主。系統 MUST 評估所有相關假設，不能先選最長本體再認定其餘都是端板。互相歸屬的循環、同板多宿主、共享端板造成的不同有效分解均 MUST 保持未證明，不得自動排除。

Component SHALL 依同一 body 參與關係、同 terminal 的競爭合格 P、同 P 多宿主、共用有限支持的互斥解釋，以及附屬／宿主依賴的傳遞閉包界定；不得跨 exact source，亦不得僅因同來源或空間靠近就合併。系統 MUST 在每個 component 上同時處理同端多板、同板多宿主、循環、重疊分解、競爭獨立本體及真多本體；僅幾何、角色、支持分配均等價的表示可合併。無解、多解或反證未決的 component SHALL 保留全部原假設，其他獨立 component 的已證明歸屬仍可成立。不得先刪除假設再使歸屬唯一，或以保留本體數量／順序選分解。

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

### Requirement: 僅排除已證明的端板附屬本體假設

某本體 B 的全部本體支持證據 MUST 被端板 P 解釋，且沒有未排除的獨立本體反證，才 SHALL 被標為附屬假候選。本體支持 MUST 包含 B selected tracks 的全部原始有限支持、同 rail 解釋的等價支持，以及原始幾何中沿該 rail 直接連續相接／重疊至真正中斷處的 continuation，不能只檢查選定 pair。直接連續與等價僅允許前述數值精度，不得跨 25／50 mm 缺口收納線段。

系統 MUST 另外保留完整列舉中與 B 共用非零有限 rail 支持、主張該支持屬於獨立本體的競爭 body／track 解釋，記錄共用區間、延續來源及成員理由，並於同一分解檢查是否真構成 B 獨立反證。其他 body 的全部線不因共邊就自動變成 B 的支持；可以一致解釋為宿主／端板或其他真本體的線不單獨否定附屬分類。B 的板內 pair 原本可列舉也不單獨算反證；若仍有不能被端板解釋的本體支持／競爭延續使 B 的非等價獨立解釋可行、相關支持延伸板外，或影響結果的成員／反證關聯無法證明，MUST 保留 B。無此直接關聯的外部細節、文字、另一真本體或僅支持其他解釋的線，MUST NOT 單因同來源被當成 B 反證。

包含 SHALL 以 P 的實際閉合多邊形區域及其邊界為準，逐一檢查原始支持 fragment 全長；系統 MUST NOT 以 AABB／OBB、convex hull、端點或中點、投影區間、25／50 mm 外擴或拓樸補洞代替。Bounding box 僅可提前否定。凹形區域的兩端在內不足以證明全段在內；任何一部分落在板外 MUST 保留 B，不得裁切片段後排除整體。只允許前述數值精度，不能新增 containment margin。系統 MUST 在完整未裁減集合的相關 component 確認唯一無循環分解後，才一次採用分類。

排除 SHALL 僅影響該假候選的獨立 body-hypothesis eligibility，且 MUST 發生在本體選擇、relationship assessment 及衍生診斷生成之前。系統 MUST NOT 刪除原始 LINE／fragment、source handle／root、端板或遮蔽證據、宿主證據、既有工程關聯、保存 subject 或人工排除決策，也不得持久化 suppression 清單或改 DXF。宿主 signature／rails／width／midline MUST 不變。同 source 的宿主 A、真本體 D 及其他保留／競爭假設仍依原流程產生其錯誤；不得事後按 code／handle／source 清理診斷。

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

### Requirement: 既有端板與工程資格保持相容

新增完整外框只 SHALL 授權本案的附屬假候選排除，不得成為所有角撐的必要條件。系統 MUST 保持既有端板線擷取條件及其端部缺口用途，不得將完整端板輪廓覆寫為舊端板線證據，或把輪廓內其他線一律升格為舊端板線。沒有端板或只有殘缺端板的本體 SHALL 依既有完整／遮蔽／關聯規則繼續處理。

系統 MUST 保持 `250 mm < separation <= 600 mm`、expected slenderness `>= 3`、逐軌 coverage `>= 50%`、各端 extension `<= 600 mm`、逐缺口有限證據、有限工程交點及高程限制。端板歸屬 SHALL 不改原始 DXF、Project rows、保存 schema、人工 reference-template authority 或來源排除／還原邊界；重新辨識 SHALL 由目前 active source geometry 重建歸屬，不能重播已過期的排除證據。

#### Scenario: 沒有端板但其他條件合格
- **WHEN** 角撐沒有任何可辨端板外框或端板線，但其他本體及工程條件合格
- **THEN** 系統 SHALL 依既有流程允許成立，不因缺少本案外框而拒絕

#### Scenario: 既有端板線仍可解釋缺口
- **WHEN** 既有端板線擷取及遮蔽條件成立，但整個端板輪廓不完整
- **THEN** 系統 SHALL 保留原端板線證據與既有缺口判定結果
- **AND** 僅不授權本案附屬排除

#### Scenario: 原始來源及暫停續作
- **WHEN** Review 暫停／續作或排除／還原相關來源後重新辨識
- **THEN** 系統 SHALL 保留既有人工／高程／來源契約，從目前幾何重建歸屬
- **AND** MUST NOT 依失效的外框或宿主身分略過目前候選

#### Scenario: 誤繪或未知用途來源
- **WHEN** 來源名為角鋼拉桿或由使用者指出為誤繪，但沒有符合本案的完整端板歸屬證據
- **THEN** 系統 MUST NOT 依名稱或本案規則自動忽略它，SHALL 沿既有來源處理
