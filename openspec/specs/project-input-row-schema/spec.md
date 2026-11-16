# Project Input Row Schema Specification

## 閱讀導航

- **P0 現在必讀（2 項）**：「Project input 必須符合現行 table contract」及「schema 3 輸入須按明定舊語意轉換」，確認現行契約與版本專用例外。
- **P1 實作前閱讀**：修改載入讀「結構驗證必須先於 hydration」、「已載入資料不得再做 legacy migration」；修改保存讀「正式儲存輸出必須可原樣重新驗證」；修改 Jack 設定讀「Canonical targets 必須保留區域重複個數且不暗示永久身份」。 雙圍令分支另讀[雙圍令主規格](../double-waler-shared-layout/spec.md)。
- **P2 需要時再讀**：「Row schema mismatch 必須提供通用復原指引」；版本標籤讀 `../project-schema-compatibility/spec.md`，完整成果讀 `../support-jack-configuration/spec.md`。Solver／DXF recognition 可先跳過。
- **規則分類**：row shape、canonical multiset 與 atomic rejection 是資料契約／Implementation Detail；目標區域是自動配置 Preference，不是人工工程限制。

格式適用範圍：Purpose 中的 schema 4 指其確立的 canonical row contract，現行 schema 5 繼續使用；只有明確 schema 3 可在 hydration 前按本檔明定語意轉換。其他 persisted 缺欄／舊欄拒絕與載入後零 migration 契約維持，保存版本依 `project-schema-compatibility`。

## Purpose

定義 persisted Project `input_data` 的 canonical table／row shape，以及 validation、hydration 與 Presentation 之間的責任邊界，使不符合現行格式的資料被一致拒絕，而不是在載入後由 legacy migration 修補。本 spec 的完全比對適用於現行 schema 4 contract；JackCount 與 canonical TargetJackRegions 的必要欄位、建立新 row 的預設值及 persisted 拒絕策略由以下 Requirements 定義，版本標籤政策由 project-schema-compatibility 定義。不補定其他未來欄位的政策。

## Requirements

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

### Requirement: Row schema mismatch 必須提供通用復原指引

任一 Project row 或 table schema mismatch SHALL 回報「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」，並 SHALL 附上底層驗證錯誤。底層錯誤 SHALL 保留足以辨識 table、row，以及 missing／unsupported field 或 unsupported table 的資訊；系統 MUST NOT 以特定 legacy 欄位名稱建立例外訊息或轉換分支。

#### Scenario: Generic row mismatch reports actionable error

- **WHEN** Project 因 missing field、unsupported field 或 unsupported table 無法通過現行 row schema validation
- **THEN** 系統 SHALL 顯示「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」
- **AND** 系統 SHALL 附上該次失敗的底層驗證錯誤

### Requirement: 結構驗證必須先於 hydration

Project row shape validation SHALL 在建立任何 staged Application model之前完成。任一 table／row schema mismatch MUST 拒絕整個 Project，且 MUST NOT 建立可被採用的部分 Project input、result、DXF state 或 path。結構驗證通過後，系統才 MAY 執行既有 Domain validation與 hydration。

#### Scenario: Invalid row cannot be repaired by hydration defaults

- **WHEN** persisted Project row 缺少現行欄位，而 Application runtime model對同名欄位具有建立新 row 時使用的 default
- **THEN** load SHALL 在 hydration 前拒絕該 payload
- **AND** MUST NOT 以 runtime default補足 persisted row

#### Scenario: Row mismatch preserves current Project state

- **WHEN** 使用者在已有 committed Project 時開啟含 row schema mismatch 的 Project
- **THEN** 目前 Project input、results、DXF state、path與dirty state SHALL 保持不變

### Requirement: 已載入資料不得再做 legacy migration

通過 Project validation並完成 hydration 的 rows SHALL 已符合現行欄位契約。Application hydration、Tree refresh、Preview rendering與detail loading MUST NOT 將舊欄位轉為現行欄位，也 MUST NOT 因讀取或顯示而新增、覆寫或刪除 Project row fields。

#### Scenario: Strut consumers only use current position fields

- **WHEN** 已載入 Strut row 進入 Tree、Preview或detail loading
- **THEN** 系統 SHALL 只使用 `BeamPositions` 與 `ColumnPositions` 表達關聯位置，並以 `JackCount`／`TargetJackRegions` 表達 Jack 配置
- **AND** 操作前後的 Project rows SHALL 深度相等

#### Scenario: Repeated display is side-effect free

- **WHEN** 使用者重複刷新 Strut Tree、重畫 Preview或切換 Strut detail
- **THEN** Project row內容與dirty state SHALL 保持不變

### Requirement: 正式儲存輸出必須可原樣重新驗證

每次成功儲存的 Project SHALL 使其 `input_data` tables與rows符合相同的現行 table contract，且不需要 legacy normalization即可通過後續 load structure validation。DXF、CAD或manual runtime ingress MAY 使用 Application defaults建立新 row，但在 persisted payload產生前 MUST 已成為 canonical row。

#### Scenario: Saved Project round-trips without migration

- **WHEN** 使用者成功儲存由 DXF、CAD或manual workflow建立的 Project，之後重新載入該檔案
- **THEN** persisted `input_data` SHALL 原樣通過現行 table／row shape validation
- **AND** load MUST NOT 執行任何 legacy field conversion

### Requirement: Canonical targets 必須保留區域重複個數且不暗示永久身份

Project rows SHALL 只保存canonical target multiset，輸入順序與UI槽位 MUST NOT 代表永久實體Jack identity。local result的ordinal／piece_index屬目前ordered pieces，不在人工移動後反向改寫formal targets；跨unit只在同向gate通過後比較local actual regions，不新增欄位mapping或自動修改方向。

#### Scenario: 重複目標區域

- **WHEN** count2且canonical targets為[2,2]
- **THEN** SHALL 保存兩筆區域2，不能去重成[2]或強行改成不同區域

#### Scenario: Draft與loader正規化責任分開

- **WHEN** 完整UI draft使用[4,2]
- **THEN** SHALL 經Application確認為[2,4]一次採用；persisted非canonical[4,2] SHALL 被loader拒絕而不排序補值

### Requirement: 必要位置的新 row 預設與已存檔拒絕必須分開

manual／DXF／CAD新建Strut rows SHALL 在Application ingress建立三個彼此獨立的canonical空槽RequiredJoints，使正式 save 輸出符合 canonical contract。CAD／其他geometry update及copy對既有Strut SHALL 保留位置／side／槽位身份；copy SHALL 不共享巢狀可變物件，MUST NOT 以新 row default 覆蓋。此預設 MUST NOT 用於 persisted hydration 修補缺欄。保存成功 SHALL 依 project-schema-compatibility 寫現行 schema 5；改版本標籤不能修復缺欄，MUST NOT 提供本次明定 schema 3 載入適配以外的 migration 或暗中修改使用者舊檔。tracked release Project 快照 SHALL 更新為可通過最終 contract 的格式，runtime `project_cases/` MUST NOT 批次改寫。

#### Scenario: 新 ingress 與既有幾何更新

- **WHEN** manual／DXF／CAD 建立新 Strut，或 CAD更新已有position4500／outside與兩空槽的Strut幾何
- **THEN** 新row SHALL 有三個獨立空槽，既有row SHALL 保留完整三槽及outside

#### Scenario: 前置 schema 4 缺欄檔案

- **WHEN** 檔案即使標示 schema 4 但缺 `RequiredJoints`
- **THEN** SHALL 拒絕並提供既有重新建案指引，不補值、不轉換

### Requirement: schema 3 輸入須按明定舊語意轉換

明確整數 schema_version: 3 的舊輸入 SHALL 先按已知 schema 3 table／row contract 檢查必要欄位、型別及引用，再在隔離資料轉成現行 canonical rows。共同欄位含 ID、幾何、FromWaler／ToWaler、材料、SharedLayoutGroup、Zoning、ColumnPositions、BeamPositions、角撐輔助長度及備註 SHALL 保留原值，不刪未知 table／欄位、不修幾何、不補原版已必要的欄位來勉強載入。

舊 Strut 的合法單值 TargetJackRegion SHALL 轉為 JackCount = 1、TargetJackRegions = [原值] 並移除舊欄位；舊案沒有的指定斷點 SHALL 轉為三個各自獨立 canonical 空槽 RequiredJoints，每槽恰為 {"position": null, "jack_side": "any"}，表示未指定斷點。這是明定版本語意，不用現行 UI default 覆蓋原 target，也不把成果實際 Jack 數回寫輸入期望值。舊 target SHALL 依原正式正整數語意驗證，bool／字串／null／非正／浮點值 SHALL 拒絕，不強制轉型。

schema 3 標籤若已有完整現行欄位及合法 RequiredJoints，SHALL 原值驗證與保留，不覆蓋 count、重複區域或指定側別。未明定混合 row，例如同時有 TargetJackRegion 與新 count／regions，或只提供部分新欄位，SHALL 拒絕並指出位置，不任選一套覆蓋。例外 SHALL 僅在版本專用載入轉換；hydration、Tree、Preview、Solver input 與保存 SHALL 只處理現行 canonical rows，不再辨識舊欄位。

#### Scenario: 舊單 Jack 目標保留
- **WHEN** schema 3 TargetJackRegion 為合法正整數 4，其餘原版必要欄位完整
- **THEN** SHALL 轉成 count 1、targets [4] 及三個獨立空槽，共同欄位原值保留，不把 4 改為目前 default 2

#### Scenario: 空槽彼此獨立
- **WHEN** 兩筆 Strut 轉換後只修改其中一筆的一個槽
- **THEN** SHALL 不影響其他槽／Strut，原始輸入 payload 不被修改

#### Scenario: 原版缺欄或 target 非法
- **WHEN** schema 3 缺原版必要欄位、含未知 table／row 欄位，或 target 為 true、"2"、2.0、null、0 或負數
- **THEN** SHALL 整案拒絕並指出 table／row／field，不以現行 defaults 猜補或轉型

#### Scenario: 已有完整現行欄位
- **WHEN** 版本 3 row 有完整 count 2、targets [2,2]、含 outside 的三槽，且無舊單值欄
- **THEN** SHALL 保留原 count、重複個數、槽位順序及側別，不降單 Jack 或清空斷點

#### Scenario: 混合或部分新欄位
- **WHEN** 版本 3 同時有舊單值及新欄位，或新式 row 缺 count／regions／RequiredJoints 之一
- **THEN** SHALL 拒絕混合／不完整結構，不用 first wins／last wins

#### Scenario: 現行壞檔不補槽
- **WHEN** schema 4／5 缺 RequiredJoints 或欄位形狀不符現行契約
- **THEN** SHALL 沿 row mismatch 拒絕，不因支援 schema 3 補槽

#### Scenario: 消費端只見現行結構
- **WHEN** 轉換後經 hydration、Tree／Preview 刷新及 detail loading
- **THEN** SHALL 只消費現行欄位，重複顯示不改 rows、來源 payload 或 dirty
