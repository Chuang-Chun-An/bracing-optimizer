# Project Schema Compatibility Specification

## 閱讀導航

- **P0 現在必讀（2 項）**：「以版本上限與現行結構共同判斷是否可載入」及「新格式成果一致性與工程合法性必須分開」。版本 label 相容不表示接受舊資料結構。
- **P1 實作前閱讀**：「schema_version 必須是有效整數」、「成功儲存一律寫入現行版本」及「拒絕時提供可行的下一步並保留目前狀態」。
- **P1 高程資料實作前閱讀**：「選用高程缺少不得被視為舊結構損壞」及 `../member-elevation-persistence/spec.md`「選用高程資料」。
- **P2 需要時再讀**：`../project-input-row-schema/spec.md` 與 `../support-jack-configuration/spec.md` 的 row／成果投影契約；DXF Review 自身的版本與 Solver 搜尋可先跳過。
- **規則分類**：schema 4、無 migration、完整 Open／Save 是 Product／Persistence contract；工程 verdict 與資料結構合法性分開。

## Purpose

本 capability 定義 Project JSON 在版本標籤與資料結構不同步時的相容邊界，使可安全讀取的檔案能開啟，未知未來格式與無法通過現行格式驗證的內容則被明確拒絕。

## Requirements

### Requirement: schema_version 必須是有效整數

Project JSON 的 `schema_version` 欄位不存在時，系統 SHALL 將其分類為 missing。欄位存在時，系統 SHALL 只接受大於等於 `1` 的 JSON 整數，且 MUST 明確排除布林值；字串、浮點數、`null`、`true`、`false`、`0` 與負整數一律是格式錯誤，系統 MUST 在版本分類、結構驗證及採用任何 Project state 前拒絕載入。`schema_version: null` MUST NOT 被視為 missing。

#### Scenario: 非正常 schema_version 一律拒絕

- **WHEN** Project JSON 存在 `schema_version`，且其值為 `"3"`、`3.0`、`true`、`false`、`null`、`0` 或 `-1` 中任一值
- **THEN** 系統 SHALL 以 `schema_version` 格式錯誤拒絕載入
- **AND** 系統 MUST NOT 將該值轉型、視為 missing、進入版本分類或採用任何 Project state

#### Scenario: 只有欄位不存在才是 missing

- **WHEN** Project JSON 完全不存在 `schema_version` 欄位
- **THEN** 系統 SHALL 將其分類為 missing 並繼續執行現行結構驗證

### Requirement: 以版本上限與現行結構共同判斷是否可載入

系統 SHALL 在 `schema_version` 通過型別與範圍驗證後，將版本標籤相容性與 Project 的實際資料結構相容性分開判斷。缺少版本號、版本號低於目前支援版本 `4`、或版本號等於 `4` 的 Project，只有在完整通過現行 schema 4 結構與 Domain 驗證時才能載入；系統 MUST NOT 因版本號缺少或較舊而跳過任何現行驗證，也 MUST NOT 在載入期間偵測舊格式特徵、猜測欄位、補值或轉換資料結構。這是version-label compatibility，MUST NOT 被描述為schema3結構相容或legacy data migration；只改版本label不能讓舊結構合法。高於 `4` 的版本 MUST 在採用任何 Project state 前被拒絕。

#### Scenario: missing — 缺少版本號但符合現行結構

- **WHEN** Project JSON 缺少 `schema_version`，且其餘內容完整通過現行 schema 4 結構與 Domain 驗證
- **THEN** 系統 SHALL 成功載入該 Project
- **AND** 系統 SHALL 將它視為版本標籤缺少的相容檔案，而非需要猜測轉換的舊結構

#### Scenario: older — 較舊版本號但符合現行結構

- **WHEN** Project JSON 的整數 `schema_version` 小於 `4`，且其餘內容完整通過現行 schema 4 結構與 Domain 驗證
- **THEN** 系統 SHALL 成功載入該 Project
- **AND** 系統 SHALL 不因較舊版本號修改或略過其內容驗證

#### Scenario: current — 現行版本正常驗證

- **WHEN** Project JSON 的 `schema_version` 等於 `4`
- **THEN** 系統 SHALL 使用完整的現行 schema 4 結構與 Domain 規則驗證該 Project
- **AND** 只有驗證成功時系統才 SHALL 載入該 Project

#### Scenario: future — 高於支援版本

- **WHEN** Project JSON 的整數 `schema_version` 大於 `4`
- **THEN** 系統 SHALL 拒絕載入該 Project
- **AND** 系統 SHALL 指出檔案版本高於目前支援版本並需要使用較新程式
- **AND** 系統 MUST NOT 嘗試以 schema 4 規則採用該 Project

#### Scenario: old-structure — 版本舊或缺少且無法通過現行格式驗證

- **WHEN** Project JSON 的 `schema_version` 缺少或小於 `4`，且內容無法通過現行 schema 4 結構或 Domain 驗證
- **THEN** 系統 SHALL 拒絕載入該 Project，並回報「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」
- **AND** 系統 SHALL 附上底層結構或 Domain 驗證錯誤
- **AND** 系統 MUST NOT 在載入流程中偵測舊格式特徵、猜測欄位、補建資料或自動執行 schema migration
- **AND** 系統 MUST NOT 提供 legacy Project schema upgrade tool 作為復原路徑

#### Scenario: 舊格式即使改版本標籤仍拒絕

- **WHEN** schema 3 的單值 Strut／Support result 結構僅被改標為 4
- **THEN** SHALL 因現行結構不符拒絕整個 Project
- **AND** 不得從標籤猜測資料已轉換，也不得補建複數設定／Jack facts

#### Scenario: 現行成果結構須完整

- **WHEN** schema 4 input 合法但 Support results 仍只有舊的單值 Jack center／region 或缺少完整 facts
- **THEN** SHALL 在 hydration／採用前拒絕成果結構不符
- **AND** 不得接受部分 Project 或以第一支作 fallback

### Requirement: 成功儲存一律寫入現行版本

系統 SHALL 對每次成功的新存檔、另存新檔與再次儲存輸出 `schema_version: 4`。從缺少或較舊版本號的相容檔案載入後，只有在使用者實際執行且成功完成儲存時，系統才 SHALL 將輸出改寫為 schema 4；僅開啟或關閉 Project MUST NOT 改寫來源檔。成功儲存後的輸出 SHALL 是通過現行 schema 4 驗證的 Project。

#### Scenario: 相容舊標籤檔案再次儲存

- **WHEN** 使用者開啟缺少版本號或版本號小於 `4`、但結構符合現行 schema 的 Project，之後成功儲存
- **THEN** 儲存輸出的 `schema_version` SHALL 等於 `4`
- **AND** 輸出 SHALL 通過完整的現行 schema 4 驗證

#### Scenario: 僅開啟或關閉而未儲存

- **WHEN** 系統成功載入缺少版本號或版本號小於 `4` 的相容 Project，且使用者只開啟或關閉而未實際執行成功儲存
- **THEN** 系統 MUST NOT 覆寫來源檔案或將其 `schema_version` 改寫為 `4`

### Requirement: 拒絕時提供可行的下一步並保留目前狀態

系統 SHALL 讓拒絕原因可由使用者辨識：未來版本指向較新程式；missing／older payload 若無法通過現行結構驗證，或 missing／older／current payload 發生 row／table schema mismatch，均回報「無法以現行格式讀取；請建立新專案，並重新匯入 DXF 或重新輸入資料」並附上底層驗證錯誤。載入流程 MUST NOT 藉由特徵偵測宣稱檔案一定是舊格式，也 MUST NOT 提供 legacy Project schema upgrade tool。任一 schema compatibility failure MUST 遵守既有 Open transaction semantics，不得部分採用目標 Project 的 input、result、DXF state或path，也不得改變目前 Project 的dirty state。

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

### Requirement: 新格式成果一致性與工程合法性必須分開

schema4 Project沒有Support result／result為null時 SHALL 沿用現行no-result載入語意；result存在時才 SHALL 檢查完整placements／issues metadata及input reference／effective-piles snapshot一致性，依support-jack-configuration的projection契約驗證actual count、index、finite center／absolute1e-9 mm、local order及region。projection source不是stored center／stored region；runtime min distance None SHALL 以JSON null保存並原樣恢復。

實際Jack count不符合input JackCount、700 mm Jack、不可購買Steel／Shim等工程問題 MUST NOT 單獨被當成結構毀損；已確認的parseable engineering-invalid result SHALL 保存／載入且保留valid／reason／score／breakdown／complete issues。loader MUST NOT 重跑evaluation改verdict或補構件。

missing／duplicate／non-Jack index、placements與actual Jack pieces不一致、center／region／order矛盾、未知input引用或effective-piles snapshot不一致 SHALL 是結構／projection failure，MUST 使整筆Open失敗、保留目前Project、results、DXF state、path及dirty state，不能丟單筆result後partial採用。不接受legacy scalar fallback。

#### Scenario: 無Support成果的Project

- **WHEN** canonical schema4 Project的Support result為null／不存在
- **THEN** SHALL 載入而不要求虛構Jack placements或工程evaluation

#### Scenario: Count-invalid 成果不是結構毀損

- **WHEN** input數量2，但已確認保存的invalid result只有一支／零支Jack，actual placements完整一致
- **THEN** SHALL 載入並保留原invalid／reason／issues／score，不因input期望數量不同拒絕

#### Scenario: 結構矛盾整筆拒絕

- **WHEN** 任一placements的index／center／region／order／actual count或effective-piles snapshot不一致
- **THEN** MUST 整筆Open失敗並保留目前所有正式state，不只移除該result繼續開啟

#### Scenario: 保存的工程verdict維持

- **WHEN** parseable engineering-invalid成果的projection及metadata結構正確
- **THEN** SHALL 原樣 hydrate，valid／reason／score／breakdown不變，工程evaluation只在明確重算時執行

#### Scenario: Minimum null 恢復

- **WHEN** 新格式成果min_jack_distance保存為null
- **THEN** SHALL 恢復None，不改0／Infinity、不重算Phase2、不虛構距離

### Requirement: 選用高程缺少不得被視為舊結構損壞

Project SHALL 允許缺少選用的 `member_elevations` 頂層區塊；若其餘內容通過現行 schema／Domain 驗證，載入 SHALL 成功，缺少的 member 高程 SHALL 為未設定。系統 MUST NOT 為此新增 input row 必要欄位、補 0、轉換舊 row，或放寬其他版本、row shape 及成果驗證。`schema_version` SHALL 維持 4。

區塊存在時 MUST 完整驗證 `format_version: 1` 及 walers／struts／braces 三組 references 與整數 mm 值；未知格式版本、null 區塊、非法型別、未知欄位或不存在的 ID SHALL 拒絕整筆載入並保留原 state。缺少個別 map entry SHALL 表示未設定，不是錯誤。僅開啟或顯示 MUST NOT 改寫來源；實際成功儲存才可輸出目前選用資料。

#### Scenario: 現行合法檔案未含高程

- **WHEN** schema 4 或相容 missing／older label Project 未含高程區塊，其餘現行結構合法
- **THEN** 系統 SHALL 開啟，顯示未設定且不 dirty，不修改 rows 或來源檔

#### Scenario: 舊 rows 本身不合法

- **WHEN** Project 缺少高程且其 input rows 也不符合原有現行契約
- **THEN** 系統 SHALL 依既有 schema error 拒絕，不以高程相容性略過原驗證

#### Scenario: 有區塊但內容非法

- **WHEN** 區塊含 `format_version: 2`、null、浮點高程、bool 高程或未知 member 引用
- **THEN** 系統 SHALL 在 hydration 前拒絕，不刪掉區塊後部分採用

#### Scenario: 保存未設定與已設定

- **WHEN** 使用者只設定一支支撐高程並成功保存後重開
- **THEN** 該支撐 SHALL 恢復原值，其他未設定 member 仍為未設定，版本保持 4
