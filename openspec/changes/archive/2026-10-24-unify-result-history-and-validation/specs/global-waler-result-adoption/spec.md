# 全域圍令改採追加批次

## 閱讀導航

- **P0 現在必讀**：「合法全域結果須立即自動採用」及移除的覆蓋確認。
- **P1 實作前閱讀**：輸入修改、整體結論與晚到結果；design D1、D4，tasks 第 3 組。
- **P2 需要時再讀**：原子採用與 projection failure 沿主規格；可先跳過舊 RC cleanup／覆蓋政策。

## REMOVED Requirements

### Requirement: 人工修改成果須於求解前確認覆蓋
**Reason**: 新全域結果新增批次並勾選，不再刪除或覆寫人工歷史，原破壞性覆蓋確認失去用途。
**Migration**: 保留舊人工方案，成功時勾選新案；明確人工 Editor 修改仍直接覆寫該案，沿 editor 確認。

## MODIFIED Requirements

### Requirement: 合法全域結果須立即自動採用

Global Waler 有效 solution 通過 registry 及 mutation guard 後 SHALL 立即原子新增一個批次及涵蓋 non-RC Waler 的逐支方案，直接勾選新案並取消同構件舊勾選；所有舊方案（含人工與目前 RC 構件的鋼配置歷史）保留，Support／批外選用不變。不得再要求 Apply。新增後 SHALL 執行統一結果驗證，不以原全域判定取代目前驗證。失效／取消／ACK guard 拒絕時不得採用。

#### Scenario: 自動採用第二次全域結果
- **WHEN** 第二輪有效全域結果提交成功
- **THEN** SHALL 新增批次與逐支方案、勾選新案，保留第一輪與其他單支歷史，啟動一次結果驗證

#### Scenario: stale 或 ACK 未完成
- **WHEN** operation 已 stale 或 mutation guard 拒絕
- **THEN** SHALL 不新增任何方案、批次、選用或 cache，原成果不變

#### Scenario: 合法 solution 完成
- **WHEN** Global Waler Solver 回傳 valid solution、registry判定該operation仍可採用，且既有Project mutation guard允許正式state mutation
- **THEN** SHALL 在 guard 允許時立即新增批次及直接勾選新案，不要求 Apply，隨後自動結果驗證一次。

#### Scenario: 自動採用成功
- **WHEN** 仍可採用的 valid solution 之 staging 與 commit 均成功
- **THEN** SHALL 保留本次涵蓋的所有舊案與批外 state，新 non-RC 方案直接勾選，RC 亦不清歷史。

#### Scenario: valid solution 在 CAD mutation 後晚到
- **WHEN** Global Waler Solver 回傳 valid solution，但該 operation 已因 CAD mutation 失去 adoption 資格
- **THEN** SHALL 拒絕 stale output，不新增方案、batch、時間、dirty、cache 或當前驗證。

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

