# 全域圍令選擇失效與單支保留

## 閱讀導航

- **P0 現在必讀**：「部分輸入變更不清除無關單支方案」及「原全域選擇的結論不得冒充目前結論」。
- **P1 實作前閱讀**：「工程修改後晚到的全域結果不得採用」「新全域選擇來源須使用明確版本與可轉移引用」；搭配 ../../design.md D4、D6。
- **P2 需要時再讀**：既有 main spec 的自動採用、求解前人工覆蓋確認與原子提交維持；可先跳過 local candidate generation、Exact DP 等搜尋細節。

## ADDED Requirements

### Requirement: 部分輸入變更不清除無關單支方案

已採用 Global Waler 結果後，某些圍令的有效布局輸入或 non-RC 參與資格變動時（不含 A＋A1 同構件改名），系統 SHALL 只清除那些受影響圍令的全部既有方案，包括 Single、Global 及人工修改方案。其他圍令的 selected layout、單支工程 verdict／score、人工識別與 visibility SHALL 保留。原全域選中者可保留為該支目前可見布局，不因整體判定失效而自動切到 local rank 1 或其他候選。MUST NOT 自動執行 local search 或 Exact DP。

#### Scenario: W1 輸入改變而 W2 布局不變
- **WHEN** 原全域選擇包含 W1 與 W2，而工程修改只改變 W1 的有效禁接點
- **THEN** SHALL 清除 W1 的受影響方案，保留 W2 原選定布局及人工方案，撤銷原全域選擇的目前適用性

#### Scenario: Steel 與 RC 互換
- **WHEN** 某支圍令的 RC／Steel 變動改變全域參與集合
- **THEN** SHALL 清除該支不適用成果並使涵蓋該參與集合的全域選擇失效；其他單支不因參與集合變動而被清除

### Requirement: 原全域選擇的結論不得冒充目前結論

A＋A1 純改名 SHALL 原子轉移選定成果、visibility、全部已確認 global 診斷及 selection provenance／lifecycle ID 引用，保留原整體 engineering／optimization applicability，不算參與集合的工程變動。其他任一參與圍令的有效全域輸入、候選搜尋條件或參與集合實質改變後，系統 SHALL 將原選擇的全場材料比例評估、Out objective、local regret 組合、changed_waler_count、candidate rank path 及全域最佳化判定標為不再適用。單支 layout 的工程有效性與該失效 SHALL 分開。原 global_selected／result_series 等來源資訊 SHALL 可保留為歷史來源，但 MUST NOT 單靠此標記宣稱目前組合已完成全域最佳化。沒有可靠批次 provenance 的舊成果 SHALL 不被猜測拆成相互獨立且仍有效的全域證明。

#### Scenario: 單支選擇仍可顯示
- **WHEN** W2 布局輸入未變，但同一原全域選擇的 W1 已被清除
- **THEN** SHALL 顯示 W2 原布局並標示「單支方案保留；原全域最佳化判定已失效」，不把 W2 改判不合法

#### Scenario: 後續重新執行全域求解
- **WHEN** 使用者另行執行並成功採用目前輸入的完整 Global Waler 結果
- **THEN** SHALL 依既有覆蓋確認及 atomic adoption 範圍採用新結果，為該次結果建立新的整體適用狀態，不恢復舊證明

### Requirement: 工程修改後晚到的全域結果不得採用

有效工程修改已接受且有 committed 方案清除／整體 applicability 失效 effects 時，系統 SHALL 依本 change 的保守 runtime 政策，使全部 open／running Solver snapshots（包括無關 Global Waler）失效並取消 running executions，同時清空 Support Phase1 cache 與 Waler memory。即使原 worker 回傳 valid solution，系統 MUST NOT 啟動該結果採用，也 MUST NOT 回寫 diagnostics、計算時間、dirty 或 runtime cache。SHALL 沿既有 stale completion guard 處理，不新增 scoped 取消。

沒有成果 effects（包括 Remark、純改名、no-op、取消或無效修改）MUST NOT 因本次工程修改撤銷 Global operation 或清 cache。Main SHALL 依 lifecycle 的模態序列化 requirement 先完成欄位編輯，再建立 Global snapshot；內部晚到的另一筆無成果 effects ID／有效輸入修改 SHALL 在驗證邊界拒絕，保留原 state，不自行設計 live mapping 或允許不相容回寫；其餘採用條件維持既有規格。

#### Scenario: 任一有成果 effects 的工程修改後 Global 晚到
- **WHEN** 使用者接受有成果 effects 的工程修改使全部 snapshots stale，原 Global worker 隨後成功完成
- **THEN** SHALL 丟棄 completion 的正式 effects，不恢復任何被清除成果，也不回填兩類 cache

#### Scenario: W1 純改名保留全域選擇
- **WHEN** W1 改為 W1A 並依 A1 同步連接引用，沒有其他工程欄位或成果 effects
- **THEN** SHALL 原子轉移 Waler 成果與已確認 selection／lifecycle／診斷引用，保留原選擇及 applicability，不取消 Global Solver、不清 cache、不彈清除確認

### Requirement: 新全域選擇來源須使用明確版本與可轉移引用

新成功採用的 Global selection SHALL 在相關 Waler item 的 `lifecycle.global_selection_provenance` 保存 version 1 紀錄，包含 selection_id、唯一且有序的 participant_ids、以及明確 JSON object 的 input_signature；SHALL 符合 design D4 格式，不以無法轉移引用的 opaque digest 取代。相同 selection 的所有 retained copies SHALL 一致。input_signature 的 member 引用 SHALL 僅為 waler_facts 的 WalerID keys，其他資料為有效數值／材料與 policy facts，不藏 member 引用。

A＋A1 SHALL 同次轉移所有副本的 participant_ids 值及 waler_facts keys，保留 selection_id、參與順序、facts、rank path 與 applicability；MUST NOT 為更新來源重新求解或評估。舊成果缺省 SHALL 維持缺省並沿歷史 cohort 處理，不從當前輸入補造歷史 signature。

#### Scenario: 全域來源中的 Waler 改名
- **WHEN** W1→W1A，原 selection 的多個 retained items 保存相同 version 1 provenance
- **THEN** SHALL 在同一交易更新全部副本的 participant_ids 及 waler_facts key，selection_id／原 facts／參與順序及整體適用狀態保持不變，不呼叫 Solver／evaluator

#### Scenario: 來源副本不一致或目標 key 衝突
- **WHEN** 改名 staging 發現同 selection 副本矛盾，或新 WalerID 已占用 waler_facts key
- **THEN** SHALL 整次拒絕，正式資料、成果、provenance、cache、時間及 dirty 不變
