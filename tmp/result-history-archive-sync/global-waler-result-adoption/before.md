# Global Waler Result Adoption Specification

## 閱讀導航

- **現在必讀（P0）**：「合法全域結果須立即自動採用」與「全域來源不得因合法禁接點數值表示拒絕採用」；它們定義 valid result、operation eligibility、既有 mutation guard 與禁接點來源數值的共同採用條件。
- **條件式閱讀（P1）**：處理 commit／refresh error 時讀「全域結果提交必須具備原子性」與「Commit 後 UI refresh 失敗不得撤銷成果」。
- **可先跳過**：沒有人工修改成果時可先跳過「人工修改成果須於求解前確認覆蓋」。

- **P1 工程修改後閱讀**：「部分輸入變更不清除無關單支方案」「原全域選擇的結論不得冒充目前結論」；處理晚到 completion 或保存時再讀「工程修改後晚到的全域結果不得採用」「新全域選擇來源須使用明確版本與可轉移引用」。技術設計見 [封存設計 D4／D6](../../changes/archive/2026-10-18-scope-engineering-result-invalidation/design.md)。

## Purpose

定義 Global Waler 最佳化從求解前覆蓋確認、合法結果自動採用，到失敗保留與結果摘要的可靠 workflow，確保全場結果只會完整提交或完全不變。

## Requirements

### Requirement: 人工修改成果須於求解前確認覆蓋
當本次 Global Waler 求解涵蓋的任一 Waler 存在人工修改成果時，系統 MUST 在啟動求解前告知將被取代的 Waler，並取得使用者確認。

#### Scenario: 使用者同意覆蓋人工修改成果
- **WHEN** 本次涵蓋人工修改成果，且使用者同意覆蓋
- **THEN** 系統開始 Global Waler 求解
- **AND** 在合法結果成功提交前保留目前成果

#### Scenario: 使用者拒絕覆蓋人工修改成果
- **WHEN** 本次涵蓋人工修改成果，且使用者拒絕覆蓋
- **THEN** 系統不得開始 Global Waler 求解
- **AND** `ProjectResult` MUST 保持不變

#### Scenario: 沒有人工修改成果
- **WHEN** 本次涵蓋的 Waler 均沒有人工修改成果
- **THEN** 系統不顯示覆蓋確認並可直接開始求解

### Requirement: 合法全域結果須立即自動採用
Global Waler 求解完成、solution 為 valid、registry判定該operation仍可採用，且既有Project mutation guard允許正式state mutation時，系統 SHALL 立即採用該全域結果，不得要求使用者再執行 Apply 或「套用全域結果」操作。若 operation 已因 CAD mutation 失效或取消，或既有ACK unresolved guard拒絕adoption，即使 solution 為 valid，系統 MUST NOT 啟動結果採用流程。

#### Scenario: 合法 solution 完成
- **WHEN** Global Waler Solver 回傳 valid solution、registry判定該operation仍可採用，且既有Project mutation guard允許正式state mutation
- **THEN** 系統立即啟動既有全域結果採用流程
- **AND** 使用者不需要再按 Apply

#### Scenario: 自動採用成功
- **WHEN** 仍可採用的 valid solution 之 staging 與 commit 均成功
- **THEN** `ProjectResult` 包含本次選定的全部 Waler 結果
- **AND** 本次涵蓋的舊 Waler 結果被完整取代
- **AND** 不屬於本次涵蓋範圍的結果保持不變
- **AND** 成果樹、材料統計與預覽被要求更新

#### Scenario: valid solution 在 CAD mutation 後晚到

- **WHEN** Global Waler Solver 回傳 valid solution，但該 operation 已因 CAD mutation 失去 adoption 資格
- **THEN** 系統 MUST NOT 啟動 staging 或 commit
- **AND** `ProjectResult`、calculated time 與 dirty state SHALL NOT 因該 callback 改變

### Requirement: 全域結果提交必須具備原子性
系統 MUST 先完整 staging 所有選定 Waler 結果，只有 staging 全部成功後才能 commit；commit 期間發生失敗時 MUST rollback 到提交前的完整成果狀態。

#### Scenario: Staging 失敗
- **WHEN** 任一選定 Waler 缺少必要資料或 staging 發生 exception
- **THEN** 系統回報套用失敗
- **AND** `ProjectResult` 與提交前完全相同
- **AND** 不得留下部分 Waler 更新

#### Scenario: Commit 失敗
- **WHEN** staging 成功但 commit 發生 exception
- **THEN** 系統回報套用失敗
- **AND** `ProjectResult`、計算時間與 dirty state 回復至提交前狀態
- **AND** 不得執行成功後的 UI refresh

### Requirement: 求解失敗不得改變正式成果
Global Waler Solver 發生 exception、沒有 solution 或回傳 invalid solution 時，系統 MUST 保留原 `ProjectResult`，且不得啟動結果採用流程。

#### Scenario: Solver 發生 exception
- **WHEN** Global Waler 求解拋出 exception
- **THEN** 系統顯示求解失敗
- **AND** `ProjectResult` 保持不變

#### Scenario: Solution 不合法或不存在
- **WHEN** 求解完成但 solution 不存在或 `valid` 為 false
- **THEN** 系統顯示無合法全域結果及可用原因
- **AND** `ProjectResult` 保持不變

### Requirement: Commit 後 UI refresh 失敗不得撤銷成果
結果 commit 與後續 UI refresh MUST 維持不同的錯誤邊界；commit 成功後，任何成果樹、材料統計、結果頁或預覽更新失敗均不得 rollback 已提交成果。

#### Scenario: Commit 與 refresh 均成功
- **WHEN** 全域結果 commit 成功且所有必要 UI refresh 成功
- **THEN** 新結果保持為正式成果
- **AND** Dialog 顯示全域結果已採用

#### Scenario: Commit 成功但 refresh 失敗
- **WHEN** 全域結果 commit 成功但任一 UI refresh 發生 exception
- **THEN** 新結果仍保持在 `ProjectResult`
- **AND** 系統提示成果已採用但畫面更新失敗
- **AND** 不得將成果回復成提交前狀態

### Requirement: Dialog 須顯示已採用摘要且關閉不撤銷
自動採用成功後，Global Waler Dialog SHALL 保留全場結果摘要與逐支選定方案，並明確顯示「全域結果已採用」；關閉 Dialog 只關閉視窗，不得改變已提交成果。

#### Scenario: 顯示已採用摘要
- **WHEN** valid solution 已成功 commit
- **THEN** Dialog 顯示「全域結果已採用」
- **AND** 摘要仍可呈現 S／M／L／O、比例、Out distance、local regret 與調整的 Waler
- **AND** Dialog 不提供仍待執行的 Apply 操作

#### Scenario: 採用後關閉 Dialog
- **WHEN** 使用者在自動採用成功後關閉 Global Waler Dialog
- **THEN** 已提交的全域結果保持不變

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

### Requirement: 全域來源不得因合法禁接點數值表示拒絕採用

對已符合既有合法候選、operation eligibility、adoption guard 與原子採用條件的 Global Waler 結果，系統 SHALL 接受有限整數及浮點禁接點形成的 version 1 來源紀錄；MUST NOT 只因 `3500.0` 不是 int 拒絕採用。來源紀錄與單支結果 context SHALL 保留實際禁接點數值，不補造、取整或重跑 Solver；同 selection 的 provenance 副本 SHALL 仍一致。其他來源格式、版本、UUID、參與者與整數欄位檢查 SHALL 維持。

#### Scenario: 正式 builder 的整數距離浮點表示
- **WHEN** 正式 builder 從 station 4000、兩側角撐 500 產生 `[3500.0, 4000, 4500.0]`，且全域結果符合其餘採用條件
- **THEN** staging 與採用 SHALL 成功，結果 context 與 provenance SHALL 保留相同數值

#### Scenario: 真正小數的合法全域結果
- **WHEN** 合法全域結果的某圍令禁接點包含 4500.25，其他採用條件成立
- **THEN** 系統 SHALL 採用並保留 4500.25，不轉成 4500 或從目前 Project 重建歷史來源

#### Scenario: 非法來源仍在正式提交前拒絕
- **WHEN** 任一選定圍令的禁接點含非有限數值、bool、字串或 null，或同 selection 的來源副本不一致
- **THEN** 系統 SHALL 整次拒絕採用，不留部分更新；正式成果、計算時間、dirty 與 cache SHALL 保留原狀
- **AND** 錯誤 SHALL 可辨識圍令與禁接點欄位，不以材料不足誤述
