# global-waler-result-adoption Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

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
