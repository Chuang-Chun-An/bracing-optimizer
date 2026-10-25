# 部分分區中的人工支撐修改

## 閱讀導航

- **P0 現在必讀**：「部分分區可編輯保留的單支布局」。
- **P1 實作前閱讀**：「工程 context 改變須拒絕過時草稿」「只有正式變更採用才更新逐支人工來源」；搭配 ../../design.md D4／D5 與既有 main spec 的確認／取消／no-op。
- **P2 需要時再讀**：shared 必要接點與完整 Jack facts 沿原規格，可先跳過自動搜尋及高程連接。

## ADDED Requirements

### Requirement: 部分分區可編輯保留的單支布局

工程修改後的部分 Support 成果 SHALL 允許使用者開啟仍存在的普通支撐或完整 shared 單位並依既有 draft／確認規則編輯。changed confirmation SHALL 以目前正式單支工程 context 評估該布局，保留其他較新布局，並維持正確的缺失清單。缺少其他支撐成果時 MUST NOT 以縮短的 plans 清單假造完整 adjacency、完整合法性、全區總分或搜尋證據，也 MUST NOT 為了 Editor 自動補布局。工程 invalid 的可解析人工方案仍可明確確認保存；取消、關閉及 no-op 不重新評估歷史 verdict。完整且可評估的分區仍沿既有完整人工重算流程，不改 Jack spacing 或材料計分規則。

#### Scenario: 編輯部分成果中的 S1
- **WHEN** S2 成果已清除，使用者修改仍存在的 S1 布局並確認
- **THEN** SHALL 保存本次 S1 單支重算，保留 S3 布局，繼續標示缺少 S2，不將 S1／S3 視為越過 S2 的新相鄰 pair

#### Scenario: 查看後取消或確認相同排列
- **WHEN** 使用者查看部分分區中的布局後取消，或在 context 未 stale 時確認相同布局
- **THEN** SHALL 保留目前全部正式 state，不升級完整評估、不新增計算時間或 dirty reason

### Requirement: 工程 context 改變須拒絕過時草稿

人工 Support Editor SHALL 除既有 target／shared baseline 外，納入該 target 布局重算所需的目前工程輸入、歸屬及共同布局契約。相依 context 變更或 target 被清除時 SHALL 拒絕舊 draft、提示重新開啟。無關 member 的變更或整體評估失效，若沒有改變 target／shared 的 editable configuration 與必要工程 context，MUST NOT 單獨使該 Editor stale；成功確認 SHALL 從目前正式成果重新 staging，不帶回已清除 members 或舊整體狀態。

#### Scenario: 舊草稿不可復活清除方案
- **WHEN** Editor 開啟後工程修改已清除 target 或其 shared 單位
- **THEN** SHALL 拒絕舊 draft，保留目前 state，不從 session draft 還原成果

#### Scenario: 無關布局失效而 target 未變
- **WHEN** S2 失效但 S1 的完整工程 context 與布局未變，S1 Editor 仍開啟
- **THEN** SHALL 允許依目前部分成果 staging S1，不因全區狀態改變一律拒絕，也不恢復 S2

### Requirement: 只有正式變更採用才更新逐支人工來源

完整分區或部分分區的 Support Editor SHALL 只在當下完整輸入成功重新 staging、未 stale、布局有實際變更且正式確認採用時，將本次實際更新的各支來源標為人工修改。target／shared members 的來源更新 SHALL 與布局、計算時間、persisted projection 及 dirty 同次採用。其他支撐來源 SHALL 保持原值，包括來源未知者；MUST NOT 因全區重算摘要而把全區都標為人工。開啟、draft staging、取消、關閉、no-op、輸入錯誤、stale 拒絕或採用前失敗 MUST NOT 改來源或把舊未知來源補成自動／人工。此為 Workflow metadata，不改工程評估與可保存 invalid 布局政策。

#### Scenario: 單支 changed confirmation
- **WHEN** S1 布局有實際變更且成功正式採用，S2 沒有參與本次布局更新
- **THEN** SHALL 將 S1 標為人工修改，保留 S2 原來源，即使本次重新計算了完整分區摘要

#### Scenario: Shared changed confirmation
- **WHEN** 共同布局修改成功確認，實際更新兩 lane 的正式布局
- **THEN** SHALL 將兩個實際更新 members 都標為人工修改，不改其他單位來源

#### Scenario: 未提交的草稿與 no-op
- **WHEN** 使用者只試排後取消、確認相同布局，或 staging／stale 檢查失敗
- **THEN** SHALL 保留目前各支來源，包括未知狀態；不產生來源 metadata 的正式更新
