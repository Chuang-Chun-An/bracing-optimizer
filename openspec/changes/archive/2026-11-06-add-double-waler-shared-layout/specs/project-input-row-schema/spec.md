# project-input-row-schema Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

### Requirement: Project input 必須符合現行 table contract

現行 Project SHALL 為 schema 6，每筆 Waler row SHALL 完整包含字串 SharedLayoutGroup，新 row 預設空字串。明確 schema 3／4／5 原本可讀 payload 在隔離適配時只為舊 Waler 補缺少的新分組空字串；schema 3 先執行原轉換。此例外不修其他缺欄／未知欄／型別；schema 6 缺欄或非字串分組 MUST 拒絕。以下舊 4／5 禁補條款 SHALL 排除本次限定空分組，禁止 hydration 後猜補。

Project `input_data` SHALL 以系統目前正式的 table contract 驗證。既有必要 tables MUST 存在且為陣列；允許但非必要的現行 tables MAY 缺少；`input_data` MUST NOT 包含 contract 未定義的 table。每個已提供 row SHALL 完整包含該 table 正式欄位，且 MUST NOT 含未定義欄位；SHALL 使用同一正式 table／column contract，MUST NOT 為未知 legacy field 建立接受／轉換例外。已明定例外包含本次 schema 3／4／5 Waler 空分組適配，以及明確 schema 3 在 Application model 建立前依「schema 3 輸入須按明定舊語意轉換」驗證原版結構並轉換；輸出仍須完整通過現行 canonical contract。schema 4／5 只能使用本次限定 Waler 空分組例外，不得使用 schema 3 舊語意轉換。下列缺欄、舊單值及補槽拒絕情境適用現行格式及未通過明定 schema 3 入口的資料，不禁止已明定版本轉換。

schema 4 Strut SHALL 以必要 `JackCount`／`TargetJackRegions` 取代 `TargetJackRegion`。Count MUST 是排除 bool 的整數 1／2；regions MUST 是相同個數、非遞減排序、保留重複個數的正整數 JSON 陣列，不具永久 Jack identity。重複區域合法，shared targets 仍依 canonical multiset 完全相等；UI 槽位不代表永久身份。型別／個數／次序錯誤 SHALL 拒絕 payload，不補值、不截斷、不排序修復。新 rows 才使用 count 1／targets `[2]`，沿用前置 contract。

每筆Strut row SHALL 完整包含 `RequiredJoints`，為恰三筆物件的JSON陣列；每筆 SHALL 恰有 `position` 及 `jack_side`，不接受未知或缺少子欄位。position SHALL 是null或排除bool的正整數，jack_side SHALL 是字串any／inside／outside。空槽 SHALL 恰為 `{"position":null,"jack_side":"any"}`；null位置搭inside／outside、缺side、未知side、字串位置、bool／float、非正、陣列長度不等於3或啟用位置重複 SHALL 在hydration前拒絕整個payload，指出table／row／slot／field並保留目前Project、results、DXF state、path及dirty。

三筆 SHALL 依UI槽位身份保存，不按位置排序、不壓縮中間空槽；啟用位置可亂序但不得重複。loader MUST NOT 排序、加空槽、補any、把舊整數清單轉物件或丟棄側別。有效正式L已知時 SHALL 驗證0<r<L_nom；幾何不完整 MAY 沿既有保存語意保留intrinsic合法設定，求解前再檢查。

例如一個點啟用、另外兩個留白的完整值為：

```json
[
  {"position":4500,"jack_side":"outside"},
  {"position":null,"jack_side":"any"},
  {"position":null,"jack_side":"any"}
]
```

這是輸入結構，不保存推導cut_region。UI未選側別 SHALL 在runtime採用時明確寫any，不以省略子欄位表達；清空位置連side清回空槽的動作只屬runtime draft，不用於load修復。

L SHALL 明確是既有 Solver 整數 L_nom，MUST NOT 與 raw 幾何 L_geom 混用。persisted position SHALL 不round、不近似去重，4500.0不是真整數；4500與4501的槽位各自保留成對side。每 lane SHALL 只保存 own 位置，不能把 shared union、partner Gap、world station 或 common-region projection 寫回此欄。範圍內真整數的算術不可達 SHALL NOT 當作 row schema 型別錯誤；例如啟用position4780／any的三槽設定 MAY 原樣round-trip，但自動求解 SHALL 依 required-joints 預檢警告並停止，不在 load 重驗／改寫材料 verdict。

#### Scenario: Canonical Project rows pass structure validation

- **WHEN** 必要 tables 存在且全部 rows 完全符合現行 contract
- **THEN** SHALL 進入其餘 Domain／Project validation

#### Scenario: Missing current field rejects the row generically

- **WHEN** 任一 row 缺少正式欄位，包括 `RequiredJoints`
- **THEN** SHALL 以 generic row schema mismatch 拒絕整個 payload 並指出 missing fields

#### Scenario: Unsupported field rejects the row generically

- **WHEN** row 有未定義欄位，包括舊 `TargetJackRegion`
- **THEN** SHALL 拒絕並指出 unsupported fields，不推測歷史或轉換

#### Scenario: Unsupported input table is rejected

- **WHEN** input_data 含未定義 table
- **THEN** SHALL 拒絕整個 payload，不刪 table 後繼續載入

#### Scenario: 新格式單 Jack 與雙 Jack rows

- **WHEN** 單 Jack 與雙 Jack rows 都具有合法 count／canonical targets、三槽位置／side及其餘正式欄位
- **THEN** SHALL 進入其餘 Domain／Project validation，維持前置 1／2 設定與區域 multiplicity

#### Scenario: 舊單值結構不轉換

- **WHEN** schema 4／5 persisted Strut 只有舊 TargetJackRegion，或同時含新欄位與舊欄位
- **THEN** SHALL 以 generic missing／unsupported fields 拒絕，不將舊值包成陣列或補必要位置

#### Scenario: Jack 配置型別與個數錯誤

- **WHEN** count 為 bool／float／字串，或 regions 不是合法 canonical multiset
- **THEN** SHALL 保留前置拒絕契約，不因新增位置欄而放寬 Jack validation

#### Scenario: nominal 範圍與 raw 幾何不同

- **WHEN** L_geom10780.4 對應 L_nom10780，persisted 必要位置等於 10780
- **THEN** 正式材料 station 模型 SHALL 依 L_nom 拒絕端點值，不因 raw 幾何尚多 0.4 mm 而接受

#### Scenario: 位置不使用其他 station tolerance

- **WHEN** 兩個啟用槽的position為4500及4501、各保留side，兩者皆在正式範圍內
- **THEN** SHALL 原樣驗證／round-trip，不套 Column station 合併容差；任何position=4500.0 SHALL 因型別拒絕；實際自動求解仍須通過各位置的算術可達性預檢

#### Scenario: 單雙 Jack 與必要位置 round-trip

- **WHEN** 合法rows具有JackCount1／2及相應canonical targets，RequiredJoints分別為三空槽或包含position4500／outside、空槽、position10000／inside的三槽
- **THEN** SHALL 通過結構驗證並原樣保存／恢復這些設定

#### Scenario: persisted 位置不能用 runtime default 修復

- **WHEN** persisted row缺RequiredJoints，或欄值null／字串／整數清單、長度0／2／4、錯誤子欄位、bool／float／重複位置／非正position或空位置搭非any
- **THEN** SHALL 拒絕整筆 Open，MUST NOT 補槽、補side、round、排序、去重或丟side

#### Scenario: 槽位配對與不排序 round-trip

- **WHEN** 三槽為position10000／outside、空槽、position4500／inside，且其餘資料合法
- **THEN** SHALL 原樣保存／恢復次序與side，不能排序位置後沿用舊side次序，也不能壓縮空槽

#### Scenario: 空位置非 any 不能被修復

- **WHEN** persisted空槽為position=null、jack_side=inside
- **THEN** SHALL 拒絕整筆Open，不因UI清空位置會重設side就於load自動修補

#### Scenario: 缺新欄或仍用舊提案自由位置欄

- **WHEN** row仍只有舊提案RequiredJointPositions或自由整數清單，缺新RequiredJoints三槽
- **THEN** SHALL 依generic missing／unsupported／型別契約拒絕，不做本change草案格式migration

#### Scenario: 雙圍令限定行為
- **WHEN** schema 6 缺 SharedLayoutGroup 或其值為 null／bool／number
- **THEN** 載入 SHALL 拒絕；原本合法 schema 3／4／5 只少此新欄時才可補空字串，成果來源不變
