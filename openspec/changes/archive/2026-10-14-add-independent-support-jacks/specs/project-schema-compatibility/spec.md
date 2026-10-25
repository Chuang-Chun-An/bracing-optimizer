# Project schema 4 相容邊界

## 閱讀導航

- **P0 現在必讀**：以版本上限與現行結構共同判斷是否可載入；舊結構無 migration。
- **P1 實作前閱讀**：成功儲存一律寫入現行版本、拒絕時保留目前狀態；主規格 schema_version 真整數驗證維持。
- **P2 需要時再讀**：`../project-input-row-schema/spec.md`、`../support-jack-configuration/spec.md` 的結果一致性。DXF Review 本身的序列化版本可先跳過，該版本不提升。

## 規劃狀態

U1已依使用者決策關閉，規劃就緒（已授權 apply；實作／驗證進度見 `../../tasks.md`）。From→To同向是求解／人工重算gate，不是Open gate；載入不改方向或saved verdict。本規格的version-label compatibility不表示支援schema3資料結構，也不包含legacy structure migration。

## MODIFIED Requirements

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

## ADDED Requirements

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

