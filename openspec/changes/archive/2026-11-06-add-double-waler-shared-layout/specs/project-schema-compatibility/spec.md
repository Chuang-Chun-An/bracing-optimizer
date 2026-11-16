# project-schema-compatibility Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

### Requirement: 以版本上限與現行結構共同判斷是否可載入

本案上限為 6。明確 schema 3／4／5 原本可讀 payload SHALL 在原適配後、現行 row 驗證／hydration 前為缺新欄的 Waler 補 SharedLayoutGroup=""，已有合法字串保留。此例外不修其他欄／scalar Jack／引用；schema 6 不享缺欄適配。missing／版本 1／2 仍只接受已符合現行結構。歷史、選用、設計、高程、來源及 DXF state MUST 保留，不重辨識／求解；以下禁一般 migration 條款 SHALL 排除本次限定空分組。

系統 SHALL 分開判斷版本標籤及實際資料結構，現行上限為 6。schema 6 SHALL 符合現行 row／歷史契約；schema 5 SHALL 按限定空分組適配；schema 4 SHALL 沿既有可解析 row／成果契約適配。明確整數 schema_version: 3 的檔案 SHALL 支援已知 schema 3 原版結構：輸入依 project-input-row-schema「schema 3 輸入須按明定舊語意轉換」，成果依本 spec「schema 3 舊成果須完整轉入現行成果歷史」，在隔離資料中轉換並通過現行結構驗證才採用，MUST NOT 要求使用者重建專案或重新匯入 DXF。原本可讀的「標籤 3、完整較新結構」SHALL 保持可讀。

除本次 schema 4／5 空分組適配外，schema 3 以外的較舊或缺版本標記 SHALL 沿原「內容已符合支援結構」政策，不新增舊結構 migration。MUST NOT 依欄位特徵猜版本、把 schema 4／5 壞檔降級成 3、修復壞引用、猜補其他 row 或執行搜尋。適配 SHALL 不修改呼叫端原 payload、來源檔、目前 state 或 dirty，不自動工程驗證。以下「不猜補 rows／scalar Jack」及舊結構拒絕情境 SHALL 排除明定 schema 3 轉換及本次限定空分組適配，但仍適用未被明定支援的結構。

#### Scenario: schema 4 結構完整
- **WHEN** schema 4 含現行可解析 rows 與原格式結果
- **THEN** SHALL 可開啟及保留方案，不要求先重新計算

#### Scenario: 舊標籤但結構損壞
- **WHEN** 版本雖低於上限但原有必要欄位缺失或數值非有限
- **THEN** SHALL 在採用前拒絕並保留目前 Project，不以版本相容跳過結構檢查

#### Scenario: missing — 缺少版本號但符合現行結構
- **WHEN** Project JSON 缺少 `schema_version`，且其餘內容完整通過現行 schema 6 row 結構與既有 Domain 驗證
- **THEN** SHALL 按支援舊 contract 適配開啟，保留可解析歷史／選用並標 pending，不寫來源或 dirty。

#### Scenario: older — 較舊版本號但符合現行結構
- **WHEN** Project JSON 的整數 `schema_version` 小於 `4`，且其餘內容完整通過現行 schema 6 row 結構與既有 Domain 驗證
- **THEN** SHALL 按支援舊 contract 適配開啟，不因標籤舊補缺欄位；當前驗證 pending。

#### Scenario: current — 現行版本正常驗證
- **WHEN** Project JSON 的 schema_version 等於 6
- **THEN** SHALL 按 schema 6 row 及既有歷史 contract 驗證型別／引用及排列結構，通過才採用；工程 context 過時可保存為 pending。

#### Scenario: future — 高於支援版本
- **WHEN** Project JSON 的整數 schema_version 大於 6
- **THEN** SHALL 拒絕高於 6 的 Project，提示較新程式並保留目前 Project／path／dirty。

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
- **WHEN** schema 4／5 缺本次空分組以外的必要新欄位，或 schema 2／缺版本仍為舊單值結構
- **THEN** SHALL 沿原結構拒絕政策，不以 schema 3 相容入口補值或重標版本

#### Scenario: 雙圍令限定行為
- **WHEN** 原本可讀 schema 3／4／5 開啟，或現行 schema 6 缺新欄
- **THEN** 舊檔 SHALL 只補空分組、不 dirty、不配對；schema 6 壞檔拒絕且不降級

### Requirement: 成功儲存一律寫入現行版本

成功寫入 SHALL 為 schema 6，Waler 含 SharedLayoutGroup；Review 頂層版及 result format 1 不因本案升版，必要巢狀配對 metadata 自帶版本。無 DXF 手動專案同樣保存分組。Open／Save／Save As／備份及失敗原子性契約保持。

成功 Save／Save As SHALL 寫入本次現行 Project schema 6 及明確版本的成果歷史格式；除新增 Waler 分組外的 input row contract、Review version 與高程資料語意不變。新版本可開啟結構仍符合原支援格式的 schema 3 明定舊結構、schema 4／5 及相容較舊標記專案，於記憶體適配，不因開啟而覆寫來源或標 dirty。未來 Project 版本與非整數／bool 版本仍在採用前拒絕；舊版程式因版本上限應拒絕新歷史檔，不靜默忽略方案。

#### Scenario: 開舊檔另存
- **WHEN** 新程式開啟相容 schema 4，使用者另存
- **THEN** SHALL 寫 schema 6、保留可可靠適配的方案及選用；開啟至另存前不修改原檔

#### Scenario: 相容舊標籤檔案再次儲存
- **WHEN** 使用者開啟缺少版本號或版本號小於 `4`、但結構符合現行 schema 的 Project，之後成功儲存
- **THEN** SHALL 只有明確成功 Save／Save As 寫 schema 6／result format 1，保留所有可解析歷史與選用，不重驗、不猜過去計算次數。

#### Scenario: 僅開啟或關閉而未儲存
- **WHEN** 系統成功載入缺少版本號或版本號小於 `4` 的相容 Project，且使用者只開啟或關閉而未實際執行成功儲存
- **THEN** SHALL 不寫回來源、不改版本／dirty，也不執行結果驗證。

#### Scenario: schema 3 保存為現行格式並重開
- **WHEN** 使用者開啟 schema 3 後明確 Save／Save As，再開啟輸出檔
- **THEN** SHALL 寫 schema 6／result format 1，保留全部方案、唯一選用或舊勾選衝突、已知來源及整案原計算時間，不搜尋或結果驗證；重開不再新增既有批次

#### Scenario: 開啟並非同意覆寫
- **WHEN** schema 3 開啟後只檢視、匯出或關閉，未成功明確保存
- **THEN** SHALL 不改來源 JSON 位元內容，不建立 Project 備份或升版檔、不因適配 dirty；既有獨立 DXF source repair 仍依原 workflow

#### Scenario: 另存及保存失敗
- **WHEN** schema 3 開啟後另存成功，或明確 Save 在既有寫檔交易中失敗
- **THEN** 另存 SHALL 保留原 JSON；Save 失敗 SHALL 沿既有備份／rollback 保護原 JSON、managed DXF 及目前 path／dirty，不提交部分轉換

#### Scenario: 雙圍令限定行為
- **WHEN** schema 6 含雙圍令分組及兩份成果
- **THEN** Save／Open SHALL 完整恢復，舊版應以未來版本拒絕，不忽略新分組
