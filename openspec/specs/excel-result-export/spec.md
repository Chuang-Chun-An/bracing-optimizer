# excel-result-export Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「每筆匯出配置包含合法性欄位」、「Excel 匯出沿用正式結果合法性」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

## Purpose

定義 Excel 結果匯出的合法性標示，使合法與不合法的 Support／Waler 配置都可匯出，同時讓現場人員能直接辨識風險與原因。

## Requirements

### Requirement: 每筆匯出配置包含合法性欄位

Excel SHALL 按目前每構件唯一勾選輸出材料明細，保留 `是否合法`／`不合法原因` 的可辨識用途，並明確輸出當前單支驗證狀態／原因及分區／勾選組合狀態／原因。待驗證、未通過、無法驗證及未完成 SHALL 可匯出，不新增確認或驗證。多列材料須對應同一方案狀態；組合缺失清單 SHALL 在成果狀態摘要列出，即使缺失構件沒有材料列。狀態不是單一真假值，不能把未驗證寫成合法或已證明不合法。

#### Scenario: 單支合法但組合失敗
- **WHEN** S1 單支通過、與 S2 間距違規
- **THEN** SHALL 分別標單支通過及組合未通過，附配對原因，不把 S1 單支判定改成不合法

#### Scenario: B 未完成
- **WHEN** B 未勾，A／C 可輸出
- **THEN** SHALL 匯出 A／C 材料，摘要列 B 未完成，不虛構 B 材料

#### Scenario: 匯出合法配置
- **WHEN** 使用者匯出一筆合法配置
- **THEN** SHALL 在目前單支驗證有效通過時標合法且無單支原因，另外列目前組合狀態。

#### Scenario: 匯出不合法配置
- **WHEN** 使用者匯出一筆已 committed 的不合法配置
- **THEN** SHALL 允許輸出，標目前單支未通過及全部原因，不新增確認或執行驗證。

#### Scenario: 不合法配置缺少可顯示原因
- **WHEN** 一筆已 committed 的配置為不合法，但其結果 payload 沒有可顯示的工程違規原因
- **THEN** SHALL 明示不合法原因缺失並允許可解析成果匯出，不在 exporter 補算或阻擋。

#### Scenario: 同一批同時包含合法與不合法配置
- **WHEN** 匯出範圍同時包含合法與不合法配置
- **THEN** SHALL 逐案標自身目前單支狀態，另列組合狀態，所有材料只按勾選範圍。

### Requirement: Excel 匯出沿用正式結果合法性

Excel exporter SHALL 只使用正式成果提供的目前選用與統一驗證投影，不自行判斷工程、不從舊 plan.valid／legality.valid／容器 valid 推定當前通過。缺少新驗證或 freshness 已過時 SHALL 輸出待驗證與原因。新驗證的多個 issues SHALL 以穩定順序完整顯示；可解析工程 invalid 及缺原因者可輸出，後者明示原因缺失。狀態不改材料數量／來源。結構壞資料與寫檔失敗仍保留目的檔及 Project，不留下部分 workbook。

#### Scenario: 舊 valid 為 true 但已改勾
- **WHEN** payload 保有舊 valid=true，而目前組合為待驗證
- **THEN** SHALL 輸出待驗證，不採舊 bool，也不啟動驗證

#### Scenario: 等價資料重複匯出
- **WHEN** 未改輸入／方案／勾選而重複匯出
- **THEN** 同一狀態及全部原因 SHALL 保持穩定順序，驗證與 dirty 不變

#### Scenario: Support plan 缺少 valid
- **WHEN** 一筆可見 Support plan 缺少 `valid` 欄位
- **THEN** SHALL 使用正式目前驗證投影；沒有可靠最新證明時標待驗證，不因舊 valid 缺失宣稱現在已判不合法。

#### Scenario: Support valid 與 reason 不一致
- **WHEN** 一筆可見 Support plan 的 `valid` 為 true 但 `reason` 非空
- **THEN** SHALL 以目前驗證為準；沒有可靠最新證明則待驗證，不任選矛盾舊 bool／reason、不重驗。

#### Scenario: Waler plan 缺少兩種 valid
- **WHEN** 一筆可見 Waler plan 同時缺少 `legality.valid` 與 `plan.valid`
- **THEN** SHALL 使用目前驗證或待驗證；可解析排列仍輸出，不因舊 bool 缺少阻擋或自動重驗。

#### Scenario: Waler legality 與 plan valid 矛盾
- **WHEN** 一筆可見 Waler plan 同時具有 `legality.valid` 與 `plan.valid`，且兩者值互相矛盾
- **THEN** SHALL 只使用目前驗證投影；沒有可靠新證明則 pending，不按舊 legality／plan bool 任選一個。

#### Scenario: 結果含有多個工程問題
- **WHEN** 一筆結果的正式 legality contract 含有多個 issues
- **THEN** SHALL 穩定完整列出全部目前 issues，不能只留第一個 reason。

#### Scenario: 寫檔失敗
- **WHEN** Excel 輸出在寫入期間失敗
- **THEN** SHALL 保留原目的檔與 Project，不留下被誤認成功的部分 workbook。

#### Scenario: 同一配置具有多筆材料明細
- **WHEN** 同一 Support 或 Waler 配置輸出多筆材料明細
- **THEN** SHALL 所有材料列有一致的單支／組合狀態及原因，不因狀態改變數量。
