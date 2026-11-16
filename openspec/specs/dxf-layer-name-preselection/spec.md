# DXF 中文圖層名稱預選規格

## 閱讀導航

- **P0 現在必讀**：「中文名稱由左至右決定通用預選」、「預選必須保留已保存設定與案例對照優先權」、「通用預選不得推測圖層內容或圍令層別」。這三項定義通用預選的核心行為。
- **P1 實作前閱讀**：「預選結果必須可手動修正並沿用既有保存流程」；[流程說明](../../../docs/WORKFLOW.md) §5.2「DXF 圖層用途的初始預選」。
- **P2 需要時再讀**：[圍令分組規格](../dxf-waler-level-groups/spec.md) 的「既有用途與案例預設必須延續為第一層」及來源生命週期條款。
- **可先跳過**：材料、幾何辨識、Preview 顯示與 Solver 規格；本 capability 不修改其行為。

## Purpose

定義 DXF 匯入在沒有適用案例對照表且未有已保存分類時，如何以中文圖層名稱預選用途，降低新案逐層設定的負擔。有適用對照表的範本整份豁免名稱預選。使用者可修改預選，既有分類恢復、Review、工程驗證與保存契約持續適用。

## Requirements

### Requirement: 中文名稱由左至右決定通用預選

系統 SHALL 對沒有較高優先設定的圖層，依下列固定中文關鍵字在原始圖層名稱中的完整 literal substring matching，預選對應用途；關鍵字前後 SHALL 允許任意前綴、後綴、數字或符號，不要求整個圖層名稱完全相同。比對 SHALL 等價於對原始名稱的 literal lookup，MUST NOT 先 strip 再重定義名稱 identity、Unicode normalization、簡繁轉換、全形／半形轉換、刪除空白／標點、英文字母正規化、拼字修正、fuzzy／semantic matching 或 regex-based approximate matching。

| 中文關鍵字 | 預選用途 |
| --- | --- |
| 圍令 | 圍令（第一層） |
| 支撐 | 支撐 |
| 斜撐 | 斜撐 |
| 角撐 | 角撐 |
| 中間柱、中間樁 | 中間柱 |
| 托梁、托樑、壓梁、壓樑 | 托梁 |
| 連續壁 | 連續壁 |
| 軸線、輔助線 | 輔助線 |

所有完整 literal matches SHALL 先比較起始 index，最小者優先；只有起始 index 相同時 SHALL 選較長的完整 keyword。每個圖層只預選一個用途，MUST NOT 將長詞變成全域優先級，亦 MUST NOT 依 keyword table insertion order、dict order、usage priority、source role order 或 first match 選擇。多個同義字在同一名稱中出現時 SHALL 仍依一般位置規則判斷，即使其 target usage 相同也不建立詞表順序捷徑。

若相同起始 index、相同 keyword 長度的最優匹配映射到不同 usages，系統 SHALL 視為 keyword policy conflict，在規則／測試層 fail fast 或以功能等價的明確 configuration validation 拒絕，MUST NOT 靜默任選、被 dict 覆蓋或回退忽略。此類配置錯誤 MUST NOT 新增使用者 Review blocker 或 persistence state。同起點長詞規則只作 future-proof deterministic fallback，SHALL 保持本版既定詞表及其實際預選結果不變。

沒有匹配（包含空名稱）SHALL 預選忽略。第一版 MUST NOT 新增英文、拼字近似或模糊匹配規則；既有適用案例對照中的英文名稱不受此限制。

#### Scenario: 名稱前後有額外文字仍可預選

- **WHEN** 新案圖層名稱為 `ES-圍令H350x350`
- **THEN** 系統 SHALL 預選圍令（第一層）

#### Scenario: 最左側支撐優先

- **WHEN** 沒有較高優先設定，圖層名稱為 `支撐_大斜撐`
- **THEN** 系統 SHALL 預選支撐，即使名稱也包含斜撐

#### Scenario: 最左側斜撐優先

- **WHEN** 沒有較高優先設定，圖層名稱為 `ES-大斜撐_支撐350x350`
- **THEN** 系統 SHALL 預選斜撐，不因支撐在關鍵字表較早列出而改選支撐

#### Scenario: 輔助用途也遵守最左側規則

- **WHEN** 沒有較高優先設定，分別遇到 `軸線_圍令` 與 `圍令_軸線`
- **THEN** 系統 SHALL 分別預選輔助線與圍令（第一層）

#### Scenario: 中文同義字映射相同用途

- **WHEN** 沒有較高優先設定，分別遇到 `ES-中間柱`、`ES-中間樁NO`、`托梁`、`托樑`、`壓梁`、`壓樑`
- **THEN** 前兩者 SHALL 預選中間柱，後四者 SHALL 預選托梁

#### Scenario: 不符合中文規則時維持忽略

- **WHEN** 沒有較高優先設定，圖層名稱為 `WALER`、`STRUT`、`BRACE`、`S-BEAM`、`細線`、`0`、空字串或其他不含表內關鍵字的名稱
- **THEN** 系統 SHALL 預選忽略，不借用其他案例對照或以英文猜用途

#### Scenario: 字間空白及文字變體不得經正規化命中

- **WHEN** 沒有較高優先設定，名稱為 `圍 令`、`圍　令`、`围令`、`圍-令` 或 `圍伶`
- **THEN** 系統 SHALL 預選忽略，不移除空白／標點、不轉換簡繁或全半形，也不修正拼字以命中圍令

#### Scenario: 同名中的多個同義字仍按位置決策

- **WHEN** 沒有較高優先設定，分別遇到 `壓梁_托梁` 與 `托樑_壓樑`
- **THEN** 系統 SHALL 分別由最左側壓梁及托樑匹配預選托梁，不依詞表列次序作同義字捷徑

#### Scenario: 同起點才由較長完整詞決定

- **WHEN** 測試專用 policy fixture 將 `托梁` 及 `托梁支撐` 配置到不同合法用途，並對名稱 `托梁支撐` 做 literal 比對
- **THEN** 系統 SHALL 選擇較長完整詞 `托梁支撐` 的用途，反轉 fixture 順序 SHALL 得到相同結果
- **AND** 此 fixture MUST NOT 將假產品詞加入本版正式詞表

#### Scenario: 右側長詞不得勝過左側短詞

- **WHEN** 測試專用 policy fixture 包含 `支撐` 與較長的 `托梁支撐`，名稱為 `支撐_xxx_托梁支撐`
- **THEN** 系統 SHALL 預選最左側支撐的用途，MUST NOT 依全域最長詞改選

#### Scenario: 同順位不同用途的規則配置明確拒絕

- **WHEN** 測試專用 policy fixture 使相同 literal 在同起點及同長度被重複配置到不同 usages
- **THEN** 系統 SHALL 在規則／測試層明確拒絕該 policy conflict，反轉 fixture 順序 SHALL 仍被拒絕，不得先折疊 dict 而靜默覆蓋
- **AND** 系統 MUST NOT 為該配置錯誤建立使用者 Review blocker、分類保存值或其他 persistence state

### Requirement: 預選必須保留已保存設定與案例對照優先權

系統 SHALL 優先採用可合法恢復且符合既有來源恢復條件的已保存分類。沒有保存設定時，若該檔案有適用的非空案例對照表，SHALL 使用表內用途，未列入的圖層 SHALL 預設忽略，整份範本 MUST NOT 呼叫名稱 inference。只有沒有適用案例對照表的檔案，才 SHALL 依通用中文名稱規則預選，未命中時忽略。是否存在明確設定 SHALL 依該 layer key 的存在性判斷，MUST NOT 依 value truthiness、value 是否非 ignore、label 是否非空或 usage 是否屬 engineering role。saved `ignore`、saved `waler_secondary` 及 case mapping 的明確 `ignore` SHALL 都保留。

Case mapping 是否明確包含某 layer key，SHALL 完全沿用現有案例選表及 layer mapping contract 的 layer-name identity semantics。本 capability MUST NOT 修改其 key normalization、whitespace policy、Unicode comparison、case folding、aliasing 或 layer-name canonicalization。適用 case mapping 中不存在該 key 時 SHALL 忽略，不進入通用 literal Chinese inference。

未知檔案 MUST NOT 套用其他案例的對照表；既有精確檔名與專案代碼選表規則 SHALL 保持原行為，兩種方式選中的範本均豁免通用預選。來源不符或既有恢復開關禁止恢復時，系統 MUST NOT 為本功能繞過該條件採用已保存分類。真正非法保存分類 SHALL 沿既有驗證契約處理，MUST NOT 以通用猜測掩蓋錯誤。

#### Scenario: 保存的忽略及第二層優先

- **WHEN** 可合法恢復的已保存分類分別將 `ES-圍令背填` 設定為 `ignore` 及 `waler_secondary`
- **THEN** 系統 SHALL 分別維持忽略與圍令（第二層），不被案例或通用第一層預選覆蓋，且 MUST NOT 對該已設定圖層繼續呼叫名稱 inference

#### Scenario: 已知案例的特殊用途優先

- **WHEN** 使用 Y29 第一層案例對照，`ES-圍令背填` 沒有已保存設定
- **THEN** 系統 SHALL 沿用該對照的輔助線用途，不使用通用圍令預選，且 MUST NOT 對該已設定圖層繼續呼叫名稱 inference

#### Scenario: 案例表若明確指定忽略仍須保留

- **WHEN** 適用的案例表明確將某個含中文關鍵字的圖層設為忽略，且沒有已保存設定
- **THEN** 系統 SHALL 維持忽略，不將其視為沒有對照，且 MUST NOT 對該已設定圖層繼續呼叫名稱 inference

#### Scenario: 案例圖層 identity 不因通用推測改變

- **WHEN** layer name 與案例表 key 含空白、Unicode 或字母大小寫差異
- **THEN** 是否存在該案例 key SHALL 完全依既有 layer mapping contract 判斷，MUST NOT 為通用 inference 新增 strip、normalization、case folding 或 aliasing
- **AND** 適用案例中不存在該 key 且無保存設定時 SHALL 忽略，即使原始名稱含通用關鍵字

#### Scenario: 已知案例中新增的圖層豁免通用預選

- **WHEN** 適用案例及可恢復的保存分類均沒有 `新增-托樑` 這個圖層
- **THEN** 系統 SHALL 預選忽略，且 MUST NOT 呼叫名稱 inference；使用者仍可手動改選托梁

#### Scenario: 範本未列入的圖層仍可恢復人工設定

- **WHEN** 適用案例未列入 `新增-托樑`，但可合法恢復的保存分類將其設為 `beam`
- **THEN** 系統 SHALL 恢復托梁，不被範本的預設忽略覆蓋

#### Scenario: 未知檔案不借用其他案例的英文對照

- **WHEN** 未知檔案沒有可恢復設定，包含 `S-BEAM` 與 `ES-圍令背填`
- **THEN** 系統 SHALL 分別預選忽略與圍令（第一層），不套用 Y05 或 Y29 的特殊用途

#### Scenario: 不可恢復的舊設定不參與預選

- **WHEN** 原保存分類來自不相符來源且現有流程禁止恢復，當前新案圖層 `圍令` 曾在舊來源被設為輔助線
- **THEN** 系統 SHALL 忽略該舊設定，按當前適用案例或通用規則預選

### Requirement: 通用預選不得推測圖層內容或圍令層別

通用預選 SHALL 只依名稱及固定關鍵字決策，MUST NOT 因背填、標註、文字等附屬名稱而新增排除或改類規則，亦 MUST NOT 分析 entity 類型、幾何、材料、顏色或高程以改選用途。名稱命中圍令時 SHALL 預選第一層，MUST NOT 由 `第二層`、`L2` 或其他數字自動指定第二層。此規則僅定義初始介面用途，MUST NOT 作為 Engineering Hard Constraint、Solver Preference 或 Solver 搜尋 heuristic。

#### Scenario: 通用案的圍令背填依名稱預選

- **WHEN** 沒有已保存分類且沒有適用案例對照表，圖層為 `ES-圍令背填` 或 `圍令標註`
- **THEN** 系統 SHALL 預選圍令（第一層），不自動改為輔助線或忽略

#### Scenario: 名稱中的第二層不自動決定分組

- **WHEN** 沒有較高優先設定，圖層名稱為 `第二層圍令` 或 `圍令L2`
- **THEN** 系統 SHALL 預選圍令（第一層），由使用者自行改選第二層

#### Scenario: 名稱預選不保證幾何辨識成功

- **WHEN** 含圍令關鍵字的圖層實際只有標註，使用者維持該預選並執行辨識
- **THEN** 系統 SHALL 沿用既有辨識及驗證結果，不因名稱命中而建立虛構構件或略過 blocking 條件

### Requirement: 預選結果必須可手動修正並沿用既有保存流程

使用者 SHALL 能透過原用途選單修改任何通用預選，包括改成輔助線、忽略或圍令（第二層）。預選 SHALL 只在初始化尚未指定用途的圖層時使用；重新繪圖、重新辨識或一般刷新 MUST NOT 重新套用名稱猜測以覆蓋當前已選用途。實際辨識 SHALL 使用當前用途，合法分類 SHALL 沿既有 Pause／Resume、保存及來源重驗契約保留。

本功能 MUST NOT 新增專案／Review schema 版本、分類 token、推測來源欄位或規則版本欄位；預選結果 SHALL 使用既有用途值保存，無 DXF state 的手動／CAD 專案 MUST NOT 被補造圖層設定。

#### Scenario: 手動修正後刷新與辨識維持選擇

- **WHEN** 通用案的 `圍令背填` 初始預選為圍令（第一層），使用者改為輔助線後刷新或重新辨識
- **THEN** 系統 SHALL 使用輔助線，不重新依名稱改回圍令

#### Scenario: 暫停續作保留人工選擇

- **WHEN** 使用者將通用預選改為忽略或圍令（第二層），再經合法 Pause／Resume 或保存後重新開啟
- **THEN** 系統 SHALL 沿既有來源驗證恢復人工選擇，不以名稱規則覆蓋，且保存形狀及版本 SHALL 不變

#### Scenario: 舊資料只保存部分圖層時逐層補初值

- **WHEN** 可恢復的舊分類只設定部分圖層，而當前 DXF 還有未設定且未列入案例表的中文圖層
- **THEN** 系統 SHALL 保留已有分類；有適用案例對照表時未列入圖層預設忽略，只有無適用對照表的檔案才對沒有設定的圖層使用通用規則
