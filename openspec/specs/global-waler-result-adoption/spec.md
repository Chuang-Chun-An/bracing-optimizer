# Global Waler Result Adoption Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「合法全域結果須立即自動採用」、「全域結果提交必須具備原子性」，確認此功能的主要行為。
- **P1 實作前閱讀**：新設定模式另讀[分區求解規格](../zone-waler-optimization/spec.md)；本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。 雙圍令分支另讀[雙圍令主規格](../double-waler-shared-layout/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

來源保存範圍：下列既有 version 1 provenance 的 UUID、數值、可轉移引用與缺省規則繼續適用。逐 Waler lifecycle 位置及 retained copies 一致性描述用於 schema 4 舊來源的讀取／適配；新格式依 [成果歷史](../result-history-selection/spec.md) 與 [成果格式](../project-schema-compatibility/spec.md) 保存唯一方案／批次，同一批次的來源不再複製成每支可獨立寫入的真相。

## Purpose

定義 Global Waler 最佳化從求解前覆蓋確認、合法結果自動採用，到失敗保留與結果摘要的可靠 workflow，確保全場結果只會完整提交或完全不變。

## Requirements

### Requirement: 合法全域結果須立即自動採用

Global Waler 有效 solution 通過 registry、mutation guard 及本次求解範圍 guard 後 SHALL 立即原子新增一個批次及本次完整 eligible non-RC 集合的逐支方案，直接勾選新案並取消同構件舊勾選；所有舊方案（含人工與目前 RC 構件的鋼配置歷史）保留，Support／批外選用不變。不得再要求 Apply。新增後 SHALL 執行統一結果驗證，不以原全域判定取代目前驗證。失效／取消／ACK guard 拒絕時不得採用。

本次完整集合在新分區模式 SHALL 為使用者所選唯一分區的 eligible 圍令，在已知舊模式仍為原全部 eligible 圍令。分區採用 MUST NOT 替其他區新增方案、切換選用、改排列或重算；RC 原歷史與選用保持。統一結果驗證仍依原範圍更新全案當前判定，不能為了區外判定不變而取消既有自動驗證。輸出少一支、多一支或含範圍外構件 SHALL 整次拒絕；相同 adoption event 重送 SHALL 不增加批次或再次排程自動驗證。

#### Scenario: 自動採用第二次全域結果
- **WHEN** 第二輪有效全域結果提交成功
- **THEN** SHALL 新增批次與逐支方案、勾選新案，保留第一輪與其他單支歷史，啟動一次結果驗證

#### Scenario: stale 或 ACK 未完成
- **WHEN** operation 已 stale 或 mutation guard 拒絕
- **THEN** SHALL 不新增任何方案、批次、選用或 cache，原成果不變

#### Scenario: 合法 solution 完成
- **WHEN** Global Waler Solver 回傳 valid solution、registry判定該operation仍可採用，且既有Project mutation guard及本次範圍允許正式state mutation
- **THEN** SHALL 在 guard 允許時立即新增批次及直接勾選新案，不要求 Apply，隨後自動結果驗證一次。

#### Scenario: 自動採用成功
- **WHEN** 仍可採用的 valid solution 之 staging 與 commit 均成功
- **THEN** SHALL 保留本次涵蓋的所有舊案與批外 state，新 non-RC 方案直接勾選，RC 亦不清歷史。

#### Scenario: valid solution 在 CAD mutation 後晚到
- **WHEN** Global Waler Solver 回傳 valid solution，但該 operation 已因 CAD mutation 失去 adoption 資格
- **THEN** SHALL 拒絕 stale output，不新增方案、batch、時間、dirty、cache 或當前驗證。

#### Scenario: A 區成功不切換 B 區
- **WHEN** A 的完整有效分區結果成功採用，B 有人工／單支／舊全域方案及既有選用
- **THEN** SHALL 只新增並選用 A 本次 eligible 成員的新案，A 舊案、B 全部歷史／排列／選用及 Support 保留，統一驗證一次

#### Scenario: 缺成員拒絕整區採用
- **WHEN** 本區必要集合為 W1、W2，而有效標記的輸出只有 W1 或另含區外 W3
- **THEN** SHALL 拒絕採用，保留全部正式成果、時間、dirty 及 cache，不留部分批次

#### Scenario: 相同事件重送
- **WHEN** 已成功採用的分區 completion 以相同 adoption event 再次回傳
- **THEN** SHALL 不新增批次、方案、計算次數或重複自動驗證，已採用的結果保持

### Requirement: 全域結果提交必須具備原子性

雙圍令 SHALL 為選擇／提交不可拆單位，staging 含兩支同一共同排列及各自 Gap 與對應 metadata。缺一支、排列不同或 pair context stale SHALL 拒絕整次全域採用，不另挑單支／解除組別補救；原全域原子性保持。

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

#### Scenario: 雙圍令限定行為
- **WHEN** 全域結果只有某組一支而缺共同伙伴
- **THEN** 全次採用 SHALL 拒絕，舊成果／批次／選用／cache 不變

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

自動採用成功後，Global Waler Dialog SHALL 保留本次結果摘要與逐支選定方案。新分區模式 SHALL 顯示所選分區名、實際參與數及「分區結果已採用」，明確將材料比例與組合結論限定本區；已知舊模式保留全場摘要及「全域結果已採用」。關閉 Dialog 只關閉視窗，不得改變已提交成果。

#### Scenario: 顯示已採用摘要
- **WHEN** valid solution 已成功 commit
- **THEN** Dialog SHALL 依本次模式顯示「分區結果已採用」或「全域結果已採用」
- **AND** 摘要仍可呈現本次範圍的 S／M／L／O、比例、Out distance、local regret 與調整的 Waler
- **AND** Dialog 不提供仍待執行的 Apply 操作

#### Scenario: 採用後關閉 Dialog
- **WHEN** 使用者在自動採用成功後關閉 Global Waler Dialog
- **THEN** 已提交的全域或分區結果保持不變

#### Scenario: 分區文案不得暗示全案已求解
- **WHEN** 使用者計算及採用 A 區，而 B 區未參與
- **THEN** 視窗、進度與成功摘要 SHALL 標示 A 及其參與數，比例與最優範圍不宣稱涵蓋 B 或整個 Project

### Requirement: 部分輸入變更不清除無關單支方案

任何工程輸入修改 SHALL 保留全部構件的單支／全域／人工歷史與勾選，統一標驗證待更新；不再清除受影響 Waler 的全部方案。純改名轉移引用並保留驗證適用性。RC 資格變動不自動刪除歷史，也不自動改勾選；下一次驗證回報當前鋼配置不適用。

#### Scenario: W1 禁接點改變
- **WHEN** W1 的有效禁接點改變而 W2 未變
- **THEN** 兩者所有歷史 SHALL 留下、驗證待更新，不重新選 local rank 1

#### Scenario: W1 輸入改變而 W2 布局不變
- **WHEN** 原全域選擇包含 W1 與 W2，而工程修改只改變 W1 的有效禁接點
- **THEN** SHALL 保留 W1／W2 所有 single／global／manual 歷史及選用，驗證待更新，不自動切到 local rank 1。

#### Scenario: Steel 與 RC 互換
- **WHEN** 某支圍令的 RC／Steel 變動改變全域參與集合
- **THEN** SHALL 保留歷史與選用且標待驗證；新搜尋只含 non-RC，下一次驗證對 RC 鋼配置回報目前不適用。

### Requirement: 原全域選擇的結論不得冒充目前結論

全域批次來源與候選 rank SHALL 只表示產生來源，不代表目前勾選組合已依目前條件通過或仍是全域最優。全部目前合法性與原因 SHALL 由統一驗證提供；修改輸入或選用後標待驗證，不提供歷次合法性回顧或因批次完整而自動恢復舊 verdict。純改名同步來源引用，不改排列或重新搜尋。

#### Scenario: 單支替換其中一支
- **WHEN** 全域批次的一支被後續單支方案取代勾選
- **THEN** SHALL 顯示混合來源及目前組合待驗證，不以剩餘 global_selected 標記顯示全域通過

#### Scenario: 單支選擇仍可顯示
- **WHEN** W2 布局輸入未變，但同一原全域選擇的 W1 已被清除
- **THEN** SHALL 保留所勾排列供圖面／材料輸出；輸入改後顯示待驗證而非舊全域合法／最優，也不提供歷次 verdict 展示。

#### Scenario: 後續重新執行全域求解
- **WHEN** 使用者另行執行並成功採用目前輸入的完整 Global Waler 結果
- **THEN** SHALL 新增新的批次與方案、直接勾選且自動驗證，舊歷史保留，不復活舊最佳化宣稱。

### Requirement: 工程修改後晚到的全域結果不得採用

有效工程修改使保存驗證過時並沿 lifecycle 使 operation stale 時，晚到全域 output SHALL 不新增方案／批次、不更新時間、dirty、cache 或判定，即使排列仍可保留為既有歷史也不代表舊 worker 有採用資格。無 effects 的修改仍沿既有模態序列化與 baseline 規則；不引入 selective cancellation 或 live ID mapping。

#### Scenario: 保留歷史但拒絕舊 completion
- **WHEN** 修改後原全域 worker 才回傳 valid solution
- **THEN** SHALL 保留現有歷史並拒絕該舊輸出，不把它當可自動追加的新批次

#### Scenario: 任一有成果 effects 的工程修改後 Global 晚到
- **WHEN** 使用者接受有成果 effects 的工程修改使全部 snapshots stale，原 Global worker 隨後成功完成
- **THEN** SHALL 丟棄 stale 全域 completion、diagnostics、cache、時間及 dirty 副作用，不新增歷史。

#### Scenario: W1 純改名保留全域選擇
- **WHEN** W1 改為 W1A 並依 A1 同步連接引用，沒有其他工程欄位或成果 effects
- **THEN** SHALL 同次轉移全部已確認引用與等價驗證身分，保持方案、批次、選用及驗證，不重驗或搜尋。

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
