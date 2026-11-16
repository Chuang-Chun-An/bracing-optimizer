# 分區圍令的準備檢查範圍

## 閱讀導航

- **P0 現在必讀（1 項）**：「新模式圍令批次準備必須限定所選分區」。
- **P1 實作前閱讀**：[design D2](../../design.md)、主規格「計算準備問題只阻擋受影響的操作」及依賴案同名 Requirement。
- **P2 需要時再讀**：依賴案[準備檢查](../../../../unify-design-zones-forms-and-elevations/specs/main-project-validation/spec.md)的跨區關係；可先跳過支撐候選及托梁介面。
- **分類**：操作準備範圍；原全案基本工程 hard constraints 不變。

## ADDED Requirements

### Requirement: 新模式圍令批次準備必須限定所選分區

有效統一分區設定 v2 的圍令批次操作 SHALL 以所選區的全部圍令判定型式、有效材料與 RC 資格，再對全部 eligible non-RC 審查可採購料長等準備條件，不以全案 non-RC 代替選區。此條 SHALL 將「計算準備問題只阻擋受影響的操作」中的全部圍令範圍，在 v2 批次操作明確限定為所選區；已知舊模式仍審查全案 non-RC，單支仍只審查目標。

檢查 SHALL 使用與獨立驗證相同的結構化報告及共同有效設定解析值，不依錯誤文字篩選、不把區外準備問題誤列為本區阻擋。全案基本 error 仍先阻擋；缺高程、非法引用等不得因 scope 縮小而降級。已確定 RC 排除、空材料型式的原 fallback、Qty=0 可採購及其他必要契約維持；未知型式不得當 RC 排除。

此範圍 SHALL 同樣用於開始計算、cache 入口與採用前重驗，不讓先以全案 builder 失敗或使用過期清單改變相同報告的結論。檢查不修改資料／成果／dirty，不作 Save／Open／修正設定的新 gate。

#### Scenario: B 缺型式或料長不阻擋 A
- **WHEN** 全案基本工程合法，A 的圍令準備完整，B 缺圍令型式或可採購料長
- **THEN** 驗證報告 SHALL 列出 B 問題，A 區求解可繼續，B 區求解停止；舊模式全部求解仍審查全案

#### Scenario: 本區任一必要成員不準備不得部分求解
- **WHEN** A 的 W1 合法，但 W2 缺型式或可採購料長
- **THEN** SHALL 定位 W2 及 A 區並拒絕 A 操作，不略過 W2 或只採用 W1

#### Scenario: 區外缺高程仍是全案基本錯誤
- **WHEN** B 的正式構件缺有效高程，即使 A 本身準備完整
- **THEN** SHALL 沿原基本 gate 拒絕 A，定位缺高程而非宣稱 A 無料長

#### Scenario: RC 與零庫存仍沿原規則
- **WHEN** A 同時有確定 RC 及 non-RC，non-RC 可採購料長合法而 Qty=0
- **THEN** SHALL 排除 RC 搜尋但保留歷史，non-RC 不因 Qty=0 被拒絕，不新增庫存下限
