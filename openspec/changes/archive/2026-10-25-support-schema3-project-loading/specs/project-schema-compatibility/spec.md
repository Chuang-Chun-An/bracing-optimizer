# Project Schema Compatibility Delta

## 閱讀導航

- **P0 現在必讀（2 項）**：「以版本上限與現行結構共同判斷是否可載入」「schema 3 舊成果須完整轉入現行成果歷史」。
- **P1 實作前閱讀**：「成功儲存一律寫入現行版本」「拒絕時提供可行的下一步並保留目前狀態」「schema 3 缺少新 metadata 須維持原相容語意」；對應 [design D1～D6](../../design.md)。
- **P2 需要時再讀**：主規格 schema 4 retained source／provenance 條款沿用；搜尋、評分與 DXF 辨識可先跳過。
- **分類**：Product／Persistence contract；不改 Engineering Hard Constraint 或 Solver Preference。

## MODIFIED Requirements

### Requirement: 以版本上限與現行結構共同判斷是否可載入

系統 SHALL 分開判斷版本標籤及實際資料結構，現行上限維持 5。schema 5 SHALL 符合現行歷史契約；schema 4 SHALL 沿既有可解析 row／成果契約適配。明確整數 schema_version: 3 的檔案 SHALL 支援已知 schema 3 原版結構：輸入依 project-input-row-schema「schema 3 輸入須按明定舊語意轉換」，成果依本 spec「schema 3 舊成果須完整轉入現行成果歷史」，在隔離資料中轉換並通過現行結構驗證才採用，MUST NOT 要求使用者重建專案或重新匯入 DXF。原本可讀的「標籤 3、完整較新結構」SHALL 保持可讀。

schema 3 以外的較舊或缺版本標記 SHALL 沿原「內容已符合支援結構」政策，不新增舊結構 migration。MUST NOT 依欄位特徵猜版本、把 schema 4／5 壞檔降級成 3、修復壞引用、猜補其他 row 或執行搜尋。適配 SHALL 不修改呼叫端原 payload、來源檔、目前 state 或 dirty，不自動工程驗證。以下「不猜補 rows／scalar Jack」及舊結構拒絕情境 SHALL 排除本次明定 schema 3 轉換，但仍適用未被明定支援的結構。

#### Scenario: schema 4 結構完整
- **WHEN** schema 4 含現行可解析 rows 與原格式結果
- **THEN** SHALL 可開啟及保留方案，不要求先重新計算

#### Scenario: 舊標籤但結構損壞
- **WHEN** 版本雖低於上限但原有必要欄位缺失或數值非有限
- **THEN** SHALL 在採用前拒絕並保留目前 Project，不以版本相容跳過結構檢查

#### Scenario: missing — 缺少版本號但符合現行結構
- **WHEN** Project JSON 缺少 `schema_version`，且其餘內容完整通過現行 schema 4 結構與 Domain 驗證
- **THEN** SHALL 按支援舊 contract 適配開啟，保留可解析歷史／選用並標 pending，不寫來源或 dirty。

#### Scenario: older — 較舊版本號但符合現行結構
- **WHEN** Project JSON 的整數 `schema_version` 小於 `4`，且其餘內容完整通過現行 schema 4 結構與 Domain 驗證
- **THEN** SHALL 按支援舊 contract 適配開啟，不因標籤舊補缺欄位；當前驗證 pending。

#### Scenario: current — 現行版本正常驗證
- **WHEN** Project JSON 的 schema_version 等於 5
- **THEN** SHALL 按 schema 5 歷史 contract 驗證型別／引用及排列結構，通過才採用；工程 context 過時可保存為 pending。

#### Scenario: future — 高於支援版本
- **WHEN** Project JSON 的整數 schema_version 大於 5
- **THEN** SHALL 拒絕高於 5 的 Project，提示較新程式並保留目前 Project／path／dirty。

#### Scenario: old-structure — 版本舊或缺少且無法通過現行格式驗證
- **WHEN** Project 缺少或使用受支援的較舊版本標記，但不符合可解析的舊／新結構
- **THEN** SHALL 拒絕不符合支援結構的檔案，列可行修正方向且保持目前 state，不猜補 rows 或 scalar Jack。

#### Scenario: 舊格式即使改版本標籤仍拒絕
- **WHEN** 不支援的 scalar Jack／缺必要結構檔案僅被改標為 schema 5
- **THEN** SHALL 只改標籤不能豁免結構，缺必要 contract 須整筆拒絕，不猜補資料。

#### Scenario: 現行成果結構須完整
- **WHEN** schema 4 input 合法但 Support results 仍只有舊的單值 Jack center／region 或缺少完整 facts
- **THEN** SHALL 缺原版必要 facts／仍用不支援 scalar Jack 的舊檔拒絕，不藉新歷史適配放寬壞結構。

#### Scenario: 真正的 schema 3 舊檔
- **WHEN** 整數版本 3 的檔案符合原版輸入與成果結構，但沒有高程或設計設定
- **THEN** SHALL 完整轉換並開啟輸入及全部保存成果，不要求重算或重建

#### Scenario: schema 3 標籤的完整較新內容
- **WHEN** 版本為 3，但已完整符合原本可讀的較新 row／成果結構
- **THEN** SHALL 沿原相容政策開啟，不反向轉成舊欄位或覆蓋既有合法設定

#### Scenario: 明定轉換不擴及其他版本
- **WHEN** schema 4／5 缺必要新欄位，或 schema 2／缺版本仍為舊單值結構
- **THEN** SHALL 沿原結構拒絕政策，不以 schema 3 相容入口補值或重標版本


### Requirement: 成功儲存一律寫入現行版本

成功 Save／Save As SHALL 寫入本次現行 Project schema 5 及明確版本的成果歷史格式；input row contract、Review version 與高程資料語意不變。新版本可開啟結構仍符合原支援格式的 schema 3 明定舊結構、schema 4／相容較舊標記專案，於記憶體適配，不因開啟而覆寫來源或標 dirty。未來 Project 版本與非整數／bool 版本仍在採用前拒絕；舊版程式因版本上限應拒絕新歷史檔，不靜默忽略方案。

#### Scenario: 開舊檔另存
- **WHEN** 新程式開啟相容 schema 4，使用者另存
- **THEN** SHALL 寫 schema 5、保留可可靠適配的方案及選用；開啟至另存前不修改原檔

#### Scenario: 相容舊標籤檔案再次儲存
- **WHEN** 使用者開啟缺少版本號或版本號小於 `4`、但結構符合現行 schema 的 Project，之後成功儲存
- **THEN** SHALL 只有明確成功 Save／Save As 寫 schema 5／result format 1，保留所有可解析歷史與選用，不重驗、不猜過去計算次數。

#### Scenario: 僅開啟或關閉而未儲存
- **WHEN** 系統成功載入缺少版本號或版本號小於 `4` 的相容 Project，且使用者只開啟或關閉而未實際執行成功儲存
- **THEN** SHALL 不寫回來源、不改版本／dirty，也不執行結果驗證。

#### Scenario: schema 3 保存為現行格式並重開
- **WHEN** 使用者開啟 schema 3 後明確 Save／Save As，再開啟輸出檔
- **THEN** SHALL 寫 schema 5／result format 1，保留全部方案、唯一選用或舊勾選衝突、已知來源及整案原計算時間，不搜尋或結果驗證；重開不再新增既有批次

#### Scenario: 開啟並非同意覆寫
- **WHEN** schema 3 開啟後只檢視、匯出或關閉，未成功明確保存
- **THEN** SHALL 不改來源 JSON 位元內容，不建立 Project 備份或升版檔、不因適配 dirty；既有獨立 DXF source repair 仍依原 workflow

#### Scenario: 另存及保存失敗
- **WHEN** schema 3 開啟後另存成功，或明確 Save 在既有寫檔交易中失敗
- **THEN** 另存 SHALL 保留原 JSON；Save 失敗 SHALL 沿既有備份／rollback 保護原 JSON、managed DXF 及目前 path／dirty，不提交部分轉換


### Requirement: 拒絕時提供可行的下一步並保留目前狀態

系統 SHALL 讓拒絕原因可辨識：未來版本指向較新程式；明定 schema 3 轉換失敗須指出版本、table／row 或 result／member 位置及不能解析的欄位／引用，不將所有合法 schema 3 一律指向重新建案。其他 missing／older／current 的 row／table mismatch SHALL 維持既有「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」及底層錯誤。

MUST NOT 依欄位特徵猜檔案版本或提供獨立 legacy upgrade tool；只有明確 schema 3 入口可執行本次明定適配。任一版本、轉換、metadata 或結構驗證失敗 SHALL 在採用前整筆拒絕，保留目前 Project input、results、DXF state、cache、path 及 dirty，不可丟單筆或非法區塊後部分開啟。

#### Scenario: 未來版本拒絕不改變目前 Project

- **WHEN** 使用者嘗試開啟高於支援版本的 Project
- **THEN** 系統 SHALL 顯示需使用較新程式的拒絕資訊
- **AND** 目前已開啟的 Project state 與 dirty state SHALL 保持不變

#### Scenario: 無法以現行格式讀取時不改變目前 Project

- **WHEN** 使用者嘗試開啟 missing／older version、但無法通過現行結構驗證的 Project
- **THEN** 系統 SHALL 顯示「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」及底層驗證錯誤
- **AND** 目前已開啟的 Project state 與dirty state SHALL 保持不變

#### Scenario: current version 的 row schema mismatch 使用相同復原指引

- **WHEN** 使用者嘗試開啟 `schema_version: 4`，但任一 Project row 或 table 無法通過現行 schema contract 的 Project
- **THEN** 系統 SHALL 顯示「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」
- **AND** 系統 SHALL 附上指出 table、row及missing／unsupported field或unsupported table的底層驗證錯誤
- **AND** 目前已開啟的 Project state 與dirty state SHALL 保持不變

#### Scenario: schema 3 成果壞引用
- **WHEN** 輸入可轉換，但某成果指向不存在構件、result ID 重複、材料長度非有限或排列不可解析
- **THEN** SHALL 整案拒絕並指出成果位置，保留原 Project／成果／DXF state／cache／path／dirty，不先採用其餘輸入或成果


## ADDED Requirements

### Requirement: schema 3 舊成果須完整轉入現行成果歷史

系統 SHALL 讀取 schema 3 原版支撐及圍令成果，將每個實際保存方案轉入現行成果歷史，保留構件身分、ordered pieces 種類／長度／次序、可解析材料與來源資訊、分數／breakdown、明確人工標記及原有整案計算時間。MUST NOT 依目前工程長度、材料、高程、JackCount、指定斷點或 shared 條件重驗來決定能否載入；結構正常但工程條件過時 SHALL 保留布局並待驗證。型別、有限數值、正式引用與內部結構仍 SHALL 驗證。

舊 scalar Jack 記錄 SHALL 只在 schema 3 adapter 讀取，新模型及輸出 SHALL 使用現行格式。實際 Jack／joint 等內部幾何 SHALL 依原 ordered pieces 與原已保存來源事實推導，不從輸入期望數量製造或刪除 Jack。可解析但工程無效的零 Jack、多 Jack、非標準 Jack／Steel 長度 SHALL 保留原排列；唯一 Jack 的 scalar 與原 pieces／原 pile snapshot 自相矛盾 SHALL 拒絕，不默默修正。零 Jack 時舊 serializer 的 scalar 預設只是占位，不生成虛構 Jack；多 Jack 時 scalar 只按原版明定投影語意驗證，不當作完整多 Jack 證據。

唯一選用 SHALL 沿既有 legacy 規則：每構件只有一個有效舊勾選時選用該案；無勾選保持未選；多個時保留全部方案及明確舊勾選衝突，不任選首／末案、不自動隱藏或刪候選、不重複計量。visibility SHALL 同時尊重容器及逐支旗標。有明確人工來源 SHALL 保留，沒有可靠來源 SHALL 標未知，不推定自動。

所有舊成果的當前單案／組合驗證 SHALL 待更新，不把 saved valid／reason 當目前驗證證明。只有整案時間時 SHALL 保留原值，不複製成各批次假時間；既存容器可作既有成果來源批次，不冒充過去總計算次數或已遺失歷史，不新增舊 verdict 展示歷程。無 result、null、空成果、只含 Waler 或部分構件成果 SHALL 均可開啟，不虛構布局。適配 MUST NOT 呼叫搜尋、工程 evaluator 或生成新的計算時間。

版本標籤為 3 但成果已完整符合現行歷史格式者，SHALL 沿既有歷史格式及 freshness 驗證，不再次建立 legacy 批次、重編 ID 或僅因舊標籤清除仍有效的目前證明；此為既有完整較新內容的相容路徑，不是將原版 scalar 成果標成已驗證。

#### Scenario: 支撐與圍令布局保留
- **WHEN** schema 3 有單 Jack 支撐與明確人工圍令，含尾端調整塊、分數及整案時間
- **THEN** SHALL 保留全部方案的 owner、材料次序／長度、已知人工來源、分數及原時間；當前驗證待更新，不修尾端或重搜

#### Scenario: 隱藏候選保留
- **WHEN** 同一圍令存五個候選，其中一個 visible，其餘隱藏
- **THEN** SHALL 保存五案，唯一選用原勾選案，其他候選仍可從歷史選用

#### Scenario: 支撐 visibility 與多重勾選
- **WHEN** 舊容器有逐支 visibility，或同構件同時有兩個有效 visible 方案
- **THEN** SHALL 尊重兩層旗標；多選時保留兩案及衝突、暫無唯一選用，不刪案或重複計量

#### Scenario: 舊工程無效仍保留
- **WHEN** 舊成果有零／多 Jack、700 mm Jack 或現在不可購買料長，但內部資料一致可解析
- **THEN** SHALL 保留實際排列並待驗證，不補 Jack、剪料或以現行工程規則拒絕

#### Scenario: 舊 scalar 內部矛盾
- **WHEN** 原排列有唯一 Jack，但 saved center／region 與原 pieces／原 pile snapshot 的純幾何投影不一致
- **THEN** SHALL 指出結構矛盾並整案拒絕，不覆寫舊值；單純與目前工程輸入不同仍屬待驗證

#### Scenario: 不補造檢核或來源
- **WHEN** 舊檔沒有新式完整 issues、高程證明、逐支來源或批次時間
- **THEN** SHALL 可適配且待驗證，不把缺 issues 當已檢查無問題，不推定自動、不以開檔時間補原計算時間

#### Scenario: 無成果及部分成果
- **WHEN** schema 3 無 result、result null、空 best_solution、只含圍令或部分支撐
- **THEN** SHALL 開啟全部輸入與實際保存方案，不要求其他虛構成果或評估資訊

#### Scenario: 已是現行歷史格式不重建
- **WHEN** 版本標籤為 3，但 rows 及成果歷史均已完整符合原本可讀的現行結構
- **THEN** SHALL 保留 plan／batch ID 與選用，沿原 freshness 規則決定狀態，不重建 legacy 批次或僅因標籤舊而降級有效證明

### Requirement: schema 3 缺少新 metadata 須維持原相容語意

schema 3 缺 member_elevations、support_design_settings 或工程輔助限制來源 SHALL 不阻擋開啟、檢視、保存及依現行輸出規則匯出已選可解析成果。高程 SHALL 維持未設定，不由 DXF Z／圖層／XY／群組推定或填零；缺設計設定 SHALL 保持缺省及 legacy 自由 Zoning／逐支材料模式，不建立型式、不重分區或改既有 Zoning／材料。缺來源的非空 BeamPositions／角撐輔助長度 SHALL 沿原數值語意保留，不新增 unknown source blocker。

已存在的選用 metadata SHALL 按明確版本／型別／引用驗證並原值保留，不能丟非法區塊後假裝缺省。Project 資訊、DXF workflow、來源關聯及 Review state SHALL 沿既有載入／復原契約保留，不為轉換重辨識或改名。新搜尋、候選採用及人工重算仍 SHALL 遵守原工程／高程 gate，載入成功不代表取得新計算資格。

#### Scenario: 新 metadata 缺省
- **WHEN** 合法 schema 3 有原 Zoning／材料／輔助位置，沒有新 metadata
- **THEN** SHALL 開啟並保留原值，顯示高程未設定及 legacy 模式，不 dirty、不建型式或補零

#### Scenario: 開啟與新計算分開
- **WHEN** 舊案已開啟但正式構件缺高程，使用者檢視、保存或提出重新計算
- **THEN** 檢視／保存 SHALL 可用；新計算 SHALL 依原工程 gate 阻擋並指出缺值，舊布局保留

#### Scenario: 非法 metadata 不降級
- **WHEN** schema 3 提供 null／未知版本／壞引用的高程或設計設定
- **THEN** SHALL 整案拒絕並保留目前 state，不刪區塊再開啟
