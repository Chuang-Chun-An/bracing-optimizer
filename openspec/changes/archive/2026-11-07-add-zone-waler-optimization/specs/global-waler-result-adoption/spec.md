# 分區及全案圍令結果採用

## 閱讀導航

- **P0 現在必讀（2 項）**：「合法全域結果須立即自動採用」「Dialog 須顯示已採用摘要且關閉不撤銷」。
- **P1 實作前閱讀**：[範圍規格](../zone-waler-optimization/spec.md)「採用前必須確認本次範圍仍相同」及 [design D4～D5](../../design.md)。
- **P2 需要時再讀**：主規格原子性／提交後 UI 失敗及版本 1 provenance 條款均維持；可先跳過未變更的禁接點數值格式細節。

## MODIFIED Requirements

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
