# Project Schema Compatibility Specification

## 閱讀導航

- **P0 現在必讀（2 項）**：「以版本上限與現行結構共同判斷是否可載入」及「新格式成果一致性與工程合法性必須分開」。版本 label 相容不表示接受舊資料結構。
- **P1 實作前閱讀**：「schema_version 必須是有效整數」、「成功儲存一律寫入現行版本」及「拒絕時提供可行的下一步並保留目前狀態」。
- **P1 高程關聯及成果證據實作前閱讀**：「選用高程關聯來源須驗證且不得猜測」「成果高程規則證據缺省代表未驗證」。
- **P1 高程資料實作前閱讀**：「選用高程缺少不得被視為舊結構損壞」及 `../member-elevation-persistence/spec.md`「選用高程資料」。
- **P2 需要時再讀**：`../project-input-row-schema/spec.md` 與 `../support-jack-configuration/spec.md` 的 row／成果投影契約；DXF Review 自身的版本與 Solver 搜尋可先跳過。
- **規則分類**：schema 4、無 migration、完整 Open／Save 是 Product／Persistence contract；工程 verdict 與資料結構合法性分開。

- **P1 部分成果實作前閱讀**：「選用成果狀態可保存且不重驗載入」「部分成果仍須通過來源與完整 shared 結構驗證」「選用逐支支撐來源須往返且不補造歷史」「全域來源 version 1 須完整往返與驗證」「全域來源禁接點有限數值須完整往返」；格式設計見 [封存設計 D4／D7](../../changes/archive/2026-10-18-scope-engineering-result-invalidation/design.md)。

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

### Requirement: 選用成果狀態可保存且不重驗載入

schema 4 SHALL 允許新版本寫入選用且有明確格式版本的成果生命週期 metadata，用以保存部分涵蓋、原評估範圍、整體檢核及搜尋結論失效原因與全域選擇來源。存在時 SHALL 完整檢查型別、支援版本、引用及狀態一致性；格式錯誤或不支援的 metadata 版本 SHALL 在採用前整筆拒絕。缺少 metadata 的既有相容 Project SHALL 原樣載入並沿原 saved verdict／比較來源呈現，不推定已按目前輸入重驗，不補造新狀態。MUST NOT 改變 input row contract、提升 Project schema、加入舊資料 migration 或在 Save／Open 執行 Solver／工程評估。

#### Scenario: 部分成果往返
- **WHEN** 工程修改後只剩有效單支布局，使用者 Save／Save As 並 Open
- **THEN** SHALL 恢復相同布局、人工識別、visibility、缺失／失效狀態與原計算時間；被清除成果不再出現

#### Scenario: 舊相容檔沒有 lifecycle metadata
- **WHEN** Project 符合既有現行結構但缺少新選用 metadata
- **THEN** SHALL 保留原 saved 工程 verdict、分數與 diagnostics，沿既有歷史來源說明顯示，不重新判定或自動升級 marker

#### Scenario: 新狀態矛盾
- **WHEN** metadata 聲稱完整目前分區涵蓋，但缺少所列必要 member 或包含未知成果引用
- **THEN** SHALL 整筆拒絕 Open，保留目前 Project、成果、cache、path 與 dirty，不丟棄單筆後繼續載入

### Requirement: 部分成果仍須通過來源與完整 shared 結構驗證

允許普通支撐部分成果 SHALL 不放寬既有逐支 pieces、Jack placements、完整 issues、有效 piles、source identity 及 shared 完整性驗證。任何已保留 shared 單位 SHALL 與目前 input 的完整群組 members 一致，不可保存半組。整體狀態 metadata SHALL 不成為接受 stale 單支 snapshot、未知 source、錯誤 placement 或任意工程 verdict 重算的豁免。原數值 aggregate 可作明確標識的歷史資料保存，但 MUST NOT 被新狀態投影為目前完整分區結論。

#### Scenario: 部分普通分區含完整 shared 單位
- **WHEN** Z1 缺普通 S3，但 G1 的兩支成果均存在且結構、有效 piles 及 source 相符
- **THEN** SHALL 可保存及載入部分 Z1，保留兩 lane 材料分別計量

#### Scenario: 半組或 stale piles
- **WHEN** 檔案只存 shared 的一個 lane，或 retained plan 的 piles 與目前來源不一致
- **THEN** SHALL 整筆拒絕載入，不因標記 partial 就接受

### Requirement: 選用逐支支撐來源須往返且不補造歷史

schema 4 的選用成果 lifecycle metadata SHALL 支援逐支 Support 來源；存在時 SHALL 保存每個 retained physical plan 的自動／人工／未知狀態，來源引用集合 SHALL 恰與該成果實際保留的 plans 一致，型別及合法值 SHALL 完整驗證。來源紀錄缺漏、額外引用、非法值或錯誤型別 SHALL 使整筆 Open 在採用前失敗，保留目前 state。整個來源欄位或 lifecycle 缺少時 SHALL 沿既有相容政策載入，唯讀呈現未知，不要求 loader 補欄位，也不推測過去人工紀錄。Save／Save As SHALL 保留已存在紀錄與原缺省狀態，不補造歷史、不重跑 Solver 或 evaluator。

ID 修改後的中心高程 SHALL 沿既有選用高程資料格式保存與驗證，不複製到成果來源欄位；成功 A＋A1 重新命名後 Save／Open SHALL 維持新 ID 對應原成果、input 連接、visibility、support_plan_origins、selection provenance、lifecycle current／retained／evaluated IDs 與高程，已確認正式引用不殘留舊 ID；布局、來源值及 engineering／optimization applicability不變。取消、stale 或失敗 SHALL 保持全部舊 ID 及引用。歷史診斷／原始來源文字 SHALL 原樣往返，容許舊 ID，不作目前正式引用；已確認不含 member 引用的擴充亦原值保留。未知 JSON／binding 若不能排除承載正式引用 SHALL 依 impact 規格在改名 staging 拒絕整次修改，不產生部分轉移 payload；signature SHALL 使用 design D4 version 1 明確格式，不以猜測替換補完。此為改名的 staging 規則，MUST NOT 僅因歷史文字／未知擴充存在而新增一般 Open 的拒絕條件。MUST NOT 為上述 metadata 新增 Project schema migration、改 row contract 或啟用同高程連接。

#### Scenario: 逐支來源混合往返
- **WHEN** 同一部分分區保留自動、人工及未知來源的布局，保存並重開
- **THEN** SHALL 逐支恢復相同來源、布局、visibility 與 verdict，不把全區統一成一種來源

#### Scenario: 舊來源缺省不回填
- **WHEN** 舊相容成果沒有逐支來源欄位，使用者 Open 後未實際修改而 Save／Save As
- **THEN** SHALL 保留缺省，來源仍唯讀顯示未知，不寫入猜測的自動／人工標記或新計算時間

#### Scenario: 來源引用或值錯誤
- **WHEN** 已存在的來源 map 缺少某 retained plan、包含不存在的 plan，或含不支援值／錯誤型別
- **THEN** SHALL 整筆拒絕 Open，保留目前 Project、成果、cache、path 及 dirty，不丟來源後繼續載入

#### Scenario: A＋A1 重新命名後成果及引用保存重開
- **WHEN** S1→S1A 或 W1→W1A 等明確改名成功並 Save／Open
- **THEN** SHALL 以新 ID 恢復原成果、visibility、人工／自動／未知來源值、selection provenance、lifecycle current／retained／evaluated IDs 及高程；Waler 改名後的 Strut／Brace FromWaler／ToWaler SHALL 引用新 ID，所有已確認正式 member 引用不殘留舊 ID，原布局及整體 applicability不變，未設定高程仍未設定

#### Scenario: 目標成果引用衝突不覆寫
- **WHEN** 改名會占用已存在的成果 key、高程或同 namespace 目標引用
- **THEN** SHALL 在提交及保存前拒絕整次修改，保留原資料及引用，不產生部分改名 payload

#### Scenario: 改名後歷史文字原樣往返
- **WHEN** 改名成功的 Project 保存並重開，歷史診斷或 DXF 原始來源文字仍含舊 ID
- **THEN** SHALL 恢復新 ID 的正式成果與引用，原樣保留歷史文字；不因文字中的舊 ID 拒絕 Open、不改寫來源，也不將其解析為目前正式引用

### Requirement: 全域來源 version 1 須完整往返與驗證

選用 `lifecycle.global_selection_provenance` 存在時 SHALL 按 design D4 version 1 保存與驗證：selection_id 為 UUID 字串，participant_ids 為唯一 WalerID 有序清單，input_signature 為 version 1 object，其 waler_facts key 集合恰等於 participant_ids；global_ratio_targets、search_policy 與逐支 facts 型別完整、數值有限。相同 selection_id 的 retained copies SHALL 一致。未知版本、型別／集合矛盾或副本不一致 SHALL 在採用前整筆拒絕 Open，原 state 保留。已失效 selection 的歷史參與 ID 不必仍存在目前 input，但 MUST NOT 冒充目前涵蓋。缺省 provenance SHALL 維持缺省；Save／Open MUST NOT 呼叫 Solver／evaluator 或建立新 selection_id。

#### Scenario: 改名後全域來源往返
- **WHEN** W1→W1A 並保存重開，原 selection 存在 version 1 provenance
- **THEN** SHALL 恢復相同 selection_id／參與順序／有效 facts／applicability，全體副本的正式 participant_ids 及 waler_facts key 都對應 W1A，沒有舊正式引用

#### Scenario: 全域來源格式或副本錯誤
- **WHEN** provenance 的 participant_ids 與 waler_facts 不符、版本不支援或同 selection_id 的副本不一致
- **THEN** SHALL 拒絕整筆 Open，原 Project、成果、cache、path 與 dirty 保持不變

### Requirement: 選用高程關聯來源須驗證且不得猜測

Project SHALL 允許保存有版本的選用工程限制來源資料，描述已記錄的人工／DXF 衍生限制、來源 member 身分及本次匯入到正式 Project 的明確對應；新 DXF apply SHALL 記錄可追溯來源。既有 schema_version 4、Review state 2、input row shape 與整數高程區塊 format_version 1 SHALL 維持；MUST NOT 為此改寫舊 rows 或自動填零。來源資料缺省 SHALL 允許舊檔載入，其非空 BeamPositions／四個角撐長度 SHALL 保留並照常參與原驗證／計算，不作高程資格檢查、不建立 unknown blocker、不要求重新指定或唯一來源證明。理由是 Main 的托梁／角撐位置屬輔助條件，舊檔缺來源或其高程不影響計算資格；正式 Waler／Strut／Brace 自身缺高程仍 SHALL 阻擋全案計算。

已提供區塊 SHALL 完整驗證格式版本、型別、namespace、唯一引用與必要來源證據；未知版本、非法型別、失效正式引用或矛盾的同一輸出來源 MUST 在 hydration 或任何 Save 檔案寫入前拒絕，不丟棄 metadata 繼續。有效資料 SHALL 隨 Open／Save／Save As round-trip 保留；純顯示與序列化 MUST NOT 執行工程重驗或修改正式高程、限制與 dirty。

#### Scenario: 舊檔無來源區塊
- **WHEN** 合法舊檔沒有新增來源資料
- **THEN** SHALL 可開啟並保留非空 BeamPositions／四個角撐長度，通過正式構件高程／關係及原有數值檢查後照原值計算；不要求來源證明／重新指定、不作輔助條件高程資格檢查、不設 unknown blocker，也不猜測或補造來源 metadata

#### Scenario: 非法來源區塊
- **WHEN** 區塊存在但版本未知或正式 host 引用無法唯一對應
- **THEN** SHALL 拒絕載入／保存，保留目前正式 state 及既有檔案，不刪 metadata 假裝成功

### Requirement: 成果高程規則證據缺省代表未驗證

成果 SHALL 以有版本的選用證據記錄高程規則版本及實際採用範圍的工程輸入依據。缺省舊成果 SHALL 可讀、保持原布局／verdict／score／可見性／來源／時間，投影為「尚未依高程規則驗證」，MUST NOT 自動標為非法或已驗證。Open／Save／Save As、單純資料驗證成功 MUST NOT 補造證據或重新計算。

提供的證據 SHALL 驗證結構、版本與正式成果範圍；非法 metadata SHALL 拒絕整筆採用，不能以降級未驗證方式掩蓋損壞。證據 SHALL 隨實際布局保留／刪除／明確改名原子同步，改名只轉移身分引用，不視為新計算。新規則計算成功採用才 SHALL 建立本次實際計算範圍的證據；不升級未參與的舊布局。

#### Scenario: 保存不升級舊結果
- **WHEN** 使用者開啟合法舊成果、保存後重開
- **THEN** SHALL 保持未依高程規則驗證，不修改其 verdict／score／時間或為了保存而啟動工程計算

#### Scenario: 只重算部分範圍
- **WHEN** 新計算正式採用 S1，S9 舊布局依政策保留
- **THEN** SHALL 僅為 S1 寫入此次高程規則證據，S9 仍為未驗證，不以全案資料 gate 已通過升級它

### Requirement: 全域來源禁接點有限數值須完整往返

schema 4 Project 的 version 1 `lifecycle.global_selection_provenance.input_signature.waler_facts` 中，`forbidden_points` SHALL 接受有限整數或浮點數，包含非整數值；Save／Open SHALL 保留原數值、順序與同 selection 副本一致性，不因數值型別表示拒絕，不截斷、round、clamp 或丟棄位置。此接受範圍 MUST NOT 放寬 total_length、purchasable_lengths、schema/version、高程或其他明確整數欄位。MUST NOT 新增 schema migration、來源升版、Solver 呼叫或歷史 verdict 重驗；缺省 provenance 仍缺省。

#### Scenario: 浮點禁接點來源可保存重開
- **WHEN** 現行結構合法的成果來源包含 `[3500.0, 4000, 4500.25]`，並經 Save／Open
- **THEN** 相同數值、順序、selection_id、來源副本、布局、保存 verdict 與 applicability SHALL 完整保留
- **AND** 系統 MUST NOT 呼叫 Solver／evaluator 或自行補造新 selection

#### Scenario: 舊整數來源與無來源成果
- **WHEN** 合法舊成果來源僅含整數，或根本沒有 provenance
- **THEN** 系統 SHALL 沿既有保存／載入政策處理，不為了本次修復補寫來源或重判合法性

#### Scenario: 非法禁接點或其他型別矛盾
- **WHEN** 待載入來源含 bool、字串、null、NaN、正負無限值，或把其他整數欄位改成不合契約的浮點數，或來源副本矛盾
- **THEN** 系統 SHALL 拒絕整筆 Open，保留目前 Project、成果、cache、path 與 dirty，不丟棄單筆後繼續載入
