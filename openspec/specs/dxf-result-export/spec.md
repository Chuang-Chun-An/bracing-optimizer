# dxf-result-export Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「匯出模式判定」、「輸出前模式提示」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義支撐配置成果 DXF 的模式、座標語意、可輸出內容與失敗安全，使有來源圖面的 Project 與純手動 Project 都能得到範圍清楚且可驗證的成果檔。

## Requirements

### Requirement: 匯出模式判定

系統 SHALL 只依 `dxf_import_state` 欄位是否存在且其值是否為 `None` 判定模式，不得依 `dxf_workflow_status` 判定。欄位不存在或值為 `None` 的手動 Project SHALL 判定為 `result-only export`；任何已存在且非 `None` 的值均 SHALL 進入 `source-backed export` 座標解析，其中空 Mapping `{}` 或其他不完整、不合法的 state MUST 回報座標錯誤。系統 MUST NOT 將存在但不完整或不合法的 `dxf_import_state` 靜默降級為 result-only。

#### Scenario: 手動 Project 使用 result-only 模式
- **WHEN** 使用者從完全沒有 `dxf_import_state` 的 Project 匯出目前可見的 Solver 結果
- **THEN** 系統選擇 `result-only export`

#### Scenario: 合法來源狀態使用 source-backed 模式
- **WHEN** Project 具有可用 `dxf_import_state` 與合法 Project → WCS 座標資訊
- **THEN** 系統選擇 `source-backed export`

#### Scenario: 不完整來源狀態不使用 identity fallback
- **WHEN** Project 具有 `dxf_import_state` 但缺少或包含不合法的 Project → WCS 座標資訊
- **THEN** 系統拒絕匯出並顯示座標資訊錯誤
- **THEN** 系統不改以 result-only 模式輸出

#### Scenario: 空 Mapping 視為存在但不完整
- **WHEN** Project 的 `dxf_import_state` 明確為空 Mapping `{}`
- **THEN** 系統將該 state 視為存在並嘗試 source-backed 座標解析
- **THEN** 系統回報缺少 Project → WCS 座標資訊且不走 result-only

#### Scenario: REVIEW 不改變模式判定
- **WHEN** Project 的 `dxf_workflow_status` 為 `REVIEW` 且 `dxf_import_state` 存在
- **THEN** 座標資訊完整時系統選擇 source-backed export
- **THEN** 座標資訊不完整時系統回報座標錯誤且不走 result-only

### Requirement: 輸出前模式提示

系統 SHALL 在正式寫入成果檔之前，向使用者清楚標示本次匯出是 `result-only export` 或 `source-backed export`。Result-only 提示 MUST 說明成果檔不包含來源背景與 Project geometry；source-backed 提示 MUST 表示沿用來源支援的既有輸出內容。

#### Scenario: Result-only 模式在寫檔前可辨識
- **WHEN** 手動 Project 已進入成果 DXF 匯出流程且尚未正式寫入目的檔
- **THEN** 使用者可從匯出介面辨識本次為 result-only 模式
- **THEN** 介面說明成果檔不含來源背景與 Project geometry

#### Scenario: Source-backed 模式在寫檔前可辨識
- **WHEN** 有來源 DXF 的 Project 已進入成果 DXF 匯出流程且尚未正式寫入目的檔
- **THEN** 使用者可從匯出介面辨識本次為 source-backed 模式

### Requirement: Result-only 使用 Project 圖面座標

在 result-only 模式中，系統 SHALL 將目前 Project 的 X／Y 座標直接視為 WCS／圖面座標，並以 identity transform 放置所有成果實體。系統 MUST NOT 因缺少來源圖面而平移、旋轉、縮放或猜測座標原點。

#### Scenario: 水平構件維持原座標
- **WHEN** 手動 Project 的可見結果對應到起點 `(1000, 2000)`、終點 `(4000, 2000)` 的構件
- **THEN** 匯出的成果實體以相同 WCS 端點作為配置基準

#### Scenario: 斜向構件不套用推測轉換
- **WHEN** 手動 Project 的可見結果對應到任意合法斜向構件
- **THEN** 匯出結果保留 Project 座標的方向與長度
- **THEN** 系統不加入任何來源座標 offset、rotation 或 scale

### Requirement: Result-only DXF 內容

Result-only DXF SHALL 只包含目前可見 Solver 結果所需的結果圖層、結果尺寸、結果標註，以及結果實際需要的 `SUPPORT_JACK` block definition／reference。只有至少一個可見 Waler 結果時才 SHALL 建立 `SD_RESULT_WALER`；只有至少一個可見 Support 結果時才 SHALL 建立 `SD_RESULT_SUPPORT`。Result-only DXF MUST NOT 建立沒有對應結果的 `SD_RESULT_*` 圖層，MUST NOT 包含任何來源背景實體，且 MUST NOT 建立 `SD_PROJECT_WALER`、`SD_PROJECT_STRUT`、`SD_PROJECT_BRACE` 圖層或其 Project geometry 實體。

#### Scenario: Result-only 檔案只有結果內容
- **WHEN** 手動 Project 成功匯出同時包含圍令與支撐的可見方案
- **THEN** 成果檔包含對應的 `SD_RESULT_WALER` 與 `SD_RESULT_SUPPORT` 結果實體
- **THEN** 成果檔不包含背景實體或 `SD_PROJECT_WALER`、`SD_PROJECT_STRUT`、`SD_PROJECT_BRACE` 圖層

#### Scenario: Result-only 只有 Waler 結果
- **WHEN** result-only 匯出只有 Waler 結果而沒有 Support 結果
- **THEN** 成果檔建立 `SD_RESULT_WALER` 且不建立 `SD_RESULT_SUPPORT`

#### Scenario: Result-only 只有 Support 結果
- **WHEN** result-only 匯出只有 Support 結果而沒有 Waler 結果
- **THEN** 成果檔建立 `SD_RESULT_SUPPORT` 且不建立 `SD_RESULT_WALER`

#### Scenario: 沒有千斤頂時不需要結果圖塊
- **WHEN** result-only 匯出的所有可見結果都不含 jack piece
- **THEN** 成果檔不需要建立 `SUPPORT_JACK` block definition 或 reference

#### Scenario: 有千斤頂時包含必要結果圖塊
- **WHEN** result-only 匯出的可見支撐結果含 jack piece
- **THEN** 成果檔包含合法的 `SUPPORT_JACK` block definition 與位於 `SD_RESULT_SUPPORT` 的 reference

#### Scenario: Result-only 完成摘要說明定位責任
- **WHEN** result-only DXF 成功建立
- **THEN** 完成摘要說明檔案使用 Project 座標輸出且未對齊任何來源圖面
- **THEN** 完成摘要提醒合併至其他圖面時需由使用者自行定位
- **THEN** 完成摘要不顯示背景或 Project geometry 計數

### Requirement: 來源支援匯出相容性

Source-backed export SHALL 保持既有行為：使用已保存的 Project → WCS metadata，輸出目前 Project 的 Waler／Strut／Brace geometry，並在可用時重建來源背景。新增 result-only 模式 MUST NOT 改變 source-backed 成果的座標、既有圖層建立行為、背景、Project geometry、結果符號或驗證規則。

#### Scenario: 既有 local 座標來源維持轉換
- **WHEN** 具有合法 local origin 的 source-backed Project 匯出成果 DXF
- **THEN** Project geometry 與 Solver 結果仍依既有 Project → WCS transform 放置

#### Scenario: 來源背景與 Project geometry 維持輸出
- **WHEN** source-backed Project 具有可用背景資料並成功匯出
- **THEN** 成果檔仍包含既有背景內容與 `SD_PROJECT_WALER`、`SD_PROJECT_STRUT`、`SD_PROJECT_BRACE` 中適用的 Project geometry

### Requirement: 共同的結果範圍與失敗安全

兩種 DXF 模式 SHALL 只輸出目前每構件唯一勾選方案，沿用 R2018、毫米、座標、暫存重讀、audit 及原子替換。可解析、可定位但工程條件不符、Gap／總長不符、待驗證或組合不完整者 SHALL 允許輸出原排列並附狀態，不因工程不合法本身拒絕；不得縮放、裁切或補料以迎合當前工程線。材料實際長度與目前線長不符時 SHALL 區分標註並附原因，不畫成符合。非有限值、不可定位、壞引用、重複選用及檔案結構／audit 錯誤仍拒絕；取消／失敗保留目的檔與 Project。

#### Scenario: 舊方案比新工程線長
- **WHEN** 修改輸入後勾選方案材料超出目前線長，但資料可解析且線可定位
- **THEN** SHALL 以實際材料長度輸出並附待驗證或已知長度違規狀態，不因原總長一致性 gate 拒絕、不縮放排列

#### Scenario: 無法定位
- **WHEN** 工程線退化成零長度，無法決定方向與標註
- **THEN** SHALL 明確失敗且不覆寫目的檔，不把允許 invalid 匯出當作猜測方向的授權

#### Scenario: 同一構件有多個可見方案
- **WHEN** 任一模式下同一構件同時有多個可見方案
- **THEN** SHALL 拒絕非唯一選用，列出構件與衝突，不取第一案或輸出雙份材料。

#### Scenario: Result-only 驗證失敗
- **WHEN** result-only 暫存檔未通過結構、座標、成果數量、圖層、block 或 audit 驗證
- **THEN** SHALL 暫存檔結構／座標／audit 失敗須保留原目的檔與 Project；不是工程不合法就拒絕。

#### Scenario: 使用者取消任一模式匯出
- **WHEN** 使用者在選擇目的檔時取消
- **THEN** SHALL 不寫入正式目的檔，不改 Project、選用、驗證或 dirty。

### Requirement: 不合法配置在專用警告圖層標示

DXF SHALL 附上本次勾選組合的目前狀態、原因及未完成構件清單；每個已輸出構件亦可辨識單支狀態與其適用組合問題。已知單支 invalid 的構件 SHALL 沿 `SD_WARNING_INVALID_RESULT` 建一筆合併全部單支原因的紅色 CJK warning；通過者不得誤標單支 invalid。待驗證／無法驗證／組合違規及缺失 SHALL 以可區分標籤的狀態註記表示，不用單支 invalid 冒充；相同構件的多個原因合併，不重複疊字。全部通過且無警告時不建立空 invalid layer；整體狀態仍可辨識。

#### Scenario: 待驗證不是 invalid
- **WHEN** 改勾選後尚未重驗
- **THEN** SHALL 標目前組合待驗證，不沿舊結果畫通過，也不僅因待驗證把每支標成工程不合法

#### Scenario: 未勾 B
- **WHEN** A／C 有可輸出材料而 B 無勾選
- **THEN** SHALL 在狀態摘要列 B 未完成、不畫 B 材料、不畫 A–C 間距通過

#### Scenario: 匯出一筆不合法 Support
- **WHEN** 匯出範圍含有不合法 Support 結果
- **THEN** SHALL 輸出實際勾選排列並在該 member 旁建立一筆紅色 CJK 單支 invalid warning，合併全部當前原因。

#### Scenario: 匯出一筆不合法 Waler
- **WHEN** 匯出範圍含有不合法 Waler 結果
- **THEN** SHALL 輸出實際勾選排列與一筆單支 invalid warning，不換尾塊、縮放或補料。

#### Scenario: 不合法配置缺少可顯示原因
- **WHEN** 一筆已 committed 的配置為不合法，但其結果 payload 沒有可顯示的工程違規原因
- **THEN** SHALL 明示不合法原因缺失並允許可解析成果匯出，不在 exporter 補算或阻擋。

#### Scenario: 匯出合法結果
- **WHEN** 匯出範圍內的構件全部合法
- **THEN** SHALL 若目前驗證已通過，不建立單支 invalid warning 或空 invalid layer；組合狀態仍另附。

### Requirement: 兩種 DXF 匯出模式使用相同警告契約

Source-backed 與 result-only SHALL 使用正式成果的相同目前驗證投影，不在 exporter 重跑工程檢核，也不 fallback 舊 valid bool 當目前通過。CJK style、穩定位置、有效顏色及警告檔案驗證沿既有契約擴充狀態註記，不改來源 DXF。缺少目前驗證標待驗證；已知 invalid 卻缺原因明示缺失；多個問題穩定完整顯示。Shared 仍按兩個實體分別輸出材料與自身警告，組合摘要不得省略一 lane 的問題。

#### Scenario: 兩模式輸出相同問題
- **WHEN** 同一勾選組合分別以兩種模式輸出
- **THEN** 狀態、原因、成員及 warning identity SHALL 等價，只沿各自座標與背景契約放置

#### Scenario: Support plan 缺少 valid
- **WHEN** 任一模式匯出一筆缺少 `valid` 欄位的可見 Support plan
- **THEN** SHALL 使用正式目前驗證投影；沒有可靠最新證明時標待驗證，不因舊 valid 缺失宣稱現在已判不合法。

#### Scenario: Support valid 與 reason 不一致
- **WHEN** 任一模式匯出一筆 `valid` 為 true 但 `reason` 非空的可見 Support plan
- **THEN** SHALL 以目前驗證為準；沒有可靠最新證明則待驗證，不任選矛盾舊 bool／reason、不重驗。

#### Scenario: Waler plan 缺少兩種 valid
- **WHEN** 任一模式匯出一筆同時缺少 `legality.valid` 與 `plan.valid` 的可見 Waler plan
- **THEN** SHALL 使用目前驗證或待驗證；可解析排列仍輸出，不因舊 bool 缺少阻擋或自動重驗。

#### Scenario: Waler legality 與 plan valid 矛盾
- **WHEN** 任一模式匯出一筆同時具有 `legality.valid` 與 `plan.valid` 且兩者值互相矛盾的 Waler plan
- **THEN** SHALL 只使用目前驗證投影；沒有可靠新證明則 pending，不按舊 legality／plan bool 任選一個。

#### Scenario: Source-backed 模式含不合法結果
- **WHEN** source-backed export 含有不合法結果
- **THEN** SHALL 只在輸出副本加入目前狀態與 warning，來源 DXF 不變。

#### Scenario: Result-only 模式含不合法結果
- **WHEN** result-only export 含有不合法結果
- **THEN** SHALL 建立結果幾何及與 source-backed 等價狀態／warning，不補背景或 Project geometry。

### Requirement: Warning 文字使用可驗證的中文字型與穩定位置

每筆 warning SHALL 使用可顯示繁體中文的 `SD_WARNING_CJK` text style；該 style SHALL 引用新細明體（`PMingLiU`／`mingliu.ttc`）。Warning SHALL 以對應 member 工程線中點為基準、依相同的 deterministic 偏移規則放置。多筆 warning 發生位置衝突時 SHALL 以穩定順序逐筆移開，不得合併或遺漏。字型檔不嵌入 DXF，開檔環境需提供新細明體。

#### Scenario: Warning 包含繁體中文

- **WHEN** warning 內容含有繁體中文構件資訊或不合法原因
- **THEN** warning entity SHALL 使用 `SD_WARNING_CJK` text style
- **AND** 該 style SHALL 引用 `mingliu.ttc`

#### Scenario: 雙路支撐中的兩支 Strut 都不合法

- **WHEN** 同一雙路群組中的兩支實體 Strut 都具有可見的 invalid plan
- **THEN** DXF SHALL 依兩支 Strut 各自的 member identity 與工程線各建立一筆 warning
- **AND** warnings SHALL NOT 因 shared-layout group 而合併
- **AND** 任一支 Strut 的 warning SHALL NOT 遺漏

#### Scenario: 多筆 warning 的候選位置衝突

- **WHEN** 兩筆或以上 warning 的初始候選位置落入既定的碰撞距離
- **THEN** 系統 SHALL 依穩定的 member 排序與固定偏移方向逐筆移開 warning
- **AND** 等價資料重複匯出 SHALL 產生相同位置

#### Scenario: Warning 維持在對應構件附近

- **WHEN** 暫存 DXF 重讀 warning entity
- **THEN** warning insertion point SHALL 在具名 anchor tolerance 內符合該 member 的預期偏移位置
- **AND** 驗證 SHALL NOT 使用散落的匿名數值作為 offset 或 tolerance

#### Scenario: 警告驗證失敗

- **WHEN** 暫存 DXF 重讀後的 warning 圖層、有效顏色、構件 identity、文字內容、數量、位置、entity text style 或 style font reference 未符合預期
- **THEN** 匯出 SHALL 失敗並保留既有目的檔
- **AND** Project input、Solver results、visibility 與 dirty state SHALL 維持不變
