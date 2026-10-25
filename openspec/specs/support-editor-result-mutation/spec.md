# support-editor-result-mutation Specification

## 閱讀導航

- **P0 現在必讀**：本檔 Purpose 與 「Support Editor no-op 不得修改正式 Project result state」、「No-op 判定必須涵蓋 shared-layout group」，確認此功能的主要行為。
- **P1 實作前閱讀**：本檔與修改範圍直接相關的 Requirement 及其 Scenario；成果保存與驗證另見 [成果格式](../project-schema-compatibility/spec.md) 與 [結果驗證](../result-validation/spec.md)。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-10-24-unify-result-history-and-validation/design.md) 與 [驗證紀錄](../../changes/archive/2026-10-24-unify-result-history-and-validation/verification.md)；可先跳過與本次修改無關的情境。

時間與來源適用範圍：人工確認依「Support 人工修改只在確認後提交」及 [成果歷史](../result-history-selection/spec.md) 覆寫原方案，更新實際人工修改的來源與時間；既有「計算時間」同步描述不代表新增求解批次或虛構另一次計算時間，原求解時間仍依成果格式保存。

## Purpose

定義 Support Editor 何時屬於真正的人工成果修改，以及 no-op 時必須保留的正式結果、時間、dirty state 與畫面副作用，避免單純查看方案被誤認為資料變更。

## Requirements

### Requirement: Support Editor no-op 不得修改正式 Project result state

當確認當下的完整 ordered piece layout 可依既有規則成功 staging、通過 stale check，且經既有正規化後與目前 committed Support result 中所有受影響構件的 layout 相同時，系統 SHALL 將確認操作視為 no-op。No-op、取消與視窗關閉 MUST 保留目前 committed Support solution、result metadata、`last_calculated_time`、persisted result projection、Project dirty flag 與 dirty reason，且 MUST NOT 觸發正式 Results Tree／Preview mutation refresh。

#### Scenario: 開啟 Editor 後直接關閉
- **WHEN** 使用者開啟 Support Editor，未修改任何 piece，並以「取消」按鈕或視窗關閉動作離開
- **THEN** committed Support solution、result metadata、calculated time 與 Project dirty state 全部維持開啟前的值

#### Scenario: 開啟 Editor 後保持原值
- **WHEN** Editor 初始化目前 piece layout 及狀態摘要，但 session draft 經正規化後仍與 committed result 相同
- **THEN** 系統可更新 Editor 內的唯讀顯示，但不得採用新的 staged solution、更新正式結果時間或觸發正式結果畫面 refresh

#### Scenario: 修改後取消
- **WHEN** 使用者已在 Editor 內形成一個或多個暫存方案，之後按「取消」或關閉視窗
- **THEN** 系統丟棄 Editor draft，Editor本身不得修改目前 committed Support result、calculated time、persisted result projection、dirty state、Results Tree或 Preview，也不得回滾期間由其他正式流程提交的較新 state

#### Scenario: 欄位確認為相同值
- **WHEN** 使用者確認當下的完整輸入成功 staging，且正規化 layout 與目前 committed result 相同
- **THEN** 系統將該操作視為 no-op，不採用新的 solution、不更新時間或 dirty，也不刷新正式結果畫面

#### Scenario: Project 原本已經 dirty
- **WHEN** Support Editor 被取消或確認結果為 no-op，而 Project 在開啟 Editor 前已是 dirty
- **THEN** 系統保留既有 dirty flag 與 dirty reason，不得清除或改寫成 Support result change

### Requirement: No-op 判定必須涵蓋 shared-layout group

當被編輯的 Support 屬於 shared-layout group 時，該 group 依目前正式 Domain／Application contract SHALL 代表雙路支撐且恰好包含兩支 Support。系統 MUST 以該次確認會同步影響的這兩支 members之目前 committed ordered piece layout判定是否有實際變更。只有兩支 member均已具有相同的正規化 layout時才是 no-op；任一 member不同時 SHALL 視為待確認的實際修改，但確認前 MUST NOT 更新任何 member的正式結果。本 requirement不建立任意多支 Support group的新契約。

#### Scenario: Shared group 全部已是相同 layout
- **WHEN** 使用者確認的正規化 piece layout 與 shared-layout group 內每一支受影響 Support 的 committed layout 相同
- **THEN** 系統回報 no-op，且不採用、不更新時間或 dirty

#### Scenario: Shared group 仍有 member 不同
- **WHEN** 目標 Support 的 layout 相同，但 shared-layout group 內至少一支會被同步的 Support 仍與確認的 layout 不同
- **THEN** 系統在確認時將操作視為實際修改，並沿用既有 shared-layout group 同步範圍一次採用 staged solution

### Requirement: Support 人工修改只在確認後提交

Editor SHALL 保持隔離 session draft，只有確認目前完整 pieces、重新 staging 成功、通過目標／必要 shared baseline 且實際 changed，才原子覆寫所編輯方案及必要兩 lane，保留原 plan／batch identity、不新增歷史或計算批次，更新實際修改者的人工來源、時間／dirty／保存投影。既有勾選保持；未勾歷史被編輯不得自動選用。Editor 可重算目前 draft 的單支問題；正式完整組合 SHALL 標待驗證而不自動執行，使用者按結果驗證後才更新組合。工程 invalid 但可解析 draft 仍可確認保存。確認失敗不得退回提交先前 successful draft；取消／關閉／no-op 不更新正式 state，也不回滾期間較新資料。

#### Scenario: 確認改變的人工排列
- **WHEN** 使用者確認有實際差異且未 stale 的 S1 draft
- **THEN** SHALL 覆寫原案並標人工修改，方案數及 batch 不變、勾選保持，組合待驗證，不呼叫完整組合 evaluator

#### Scenario: 無變更或當下無效輸入
- **WHEN** 確認相同排列，或目前完整輸入無法 staging
- **THEN** 前者 SHALL no-op；後者 SHALL 拒絕且保留 Editor，均不新增版本或提交先前草稿

#### Scenario: 修改時只更新 Editor draft
- **WHEN** 使用者在 Support Editor 新增、刪除、移動 piece，或修改 piece 類型／長度
- **THEN** SHALL 只更新隔離草稿及本案單支顯示，不改正式排列、主畫面、選用、dirty 或歷史數。

#### Scenario: 確認有效或工程 invalid 的目前輸入
- **WHEN** 使用者按下「確認」，且當下完整輸入可依既有規則重新 staging、未 stale並相對目前 committed result有實際差異
- **THEN** SHALL 當下 staging 成功且 changed 未 stale 就覆寫原案／必要 shared，保留 plan／batch／選用；invalid 可保存且組合不自動全驗。

#### Scenario: 暫存修改後改回開啟時的 layout
- **WHEN** 使用者在同一 Editor session先修改 layout、之後改回目前 committed layout，當下輸入成功 staging且未 stale，再按下「確認」
- **THEN** SHALL 完整 target／shared 語意相同即 no-op，不更新任何正式來源、時間、dirty、驗證或歷史。

#### Scenario: 某次輸入無法 staging
- **WHEN** 某次 piece 輸入無法正規化或 staging 發生驗證錯誤
- **THEN** SHALL 拒絕該次 draft，不改正式成果；先前 successful draft 只能查看，不可作確認無效輸入時的提交 fallback。

#### Scenario: 目前完整輸入無效時按確認
- **WHEN** Editor 保有一份先前 successful draft，但使用者按下「確認」時的目前完整輸入無法解析、無法通過既有輸入限制或 staging失敗
- **THEN** SHALL 拒絕確認、保留 Editor，不提交先前 successful draft。

#### Scenario: Editor 開啟後正式結果已改變
- **WHEN** 使用者按下「確認」時，target Support，或 target所屬雙路 shared-layout group中任一會被同步的 member，其 identity、group membership或正規化 ordered piece layout已不同於 Editor開啟時的 baseline
- **THEN** SHALL target／必要 shared 配置或 context baseline 不同則拒絕舊確認，保持較新正式成果。

#### Scenario: 無關 Support 在 Editor 開啟後改變
- **WHEN** 同一 Zoning中不屬於此次 target或雙路 shared-layout group的其他 Support在 Editor開啟後改變，但此次會被同步的 members仍與 baseline一致
- **THEN** SHALL 必要 target baseline 未變即可以目前 state 合併覆寫本案，保留無關較新成果。

### Requirement: 必要接點設定必須納入 target-scoped stale 檢查

Support Editor SHALL 將開啟時 target 及本次會同步的 shared member 之 canonical三槽位置／side及槽位身份納入baseline。確認時任一受影響 member 的設定改變 SHALL 判 stale 並拒絕提交，即使 pieces 相同；無關支撐設定改變 MUST NOT 單獨觸發 target stale，確認 SHALL 以目前正式 solution 重新 staging 並保留其他較新結果。必要位置或適用同區Jack側別不符的可解析draft SHALL 透過同一 evaluator 產生 invalid／完整 issues；僅使用者確認、未 stale 且 layout 有實際差異時 SHALL 沿既有流程保存。取消、關閉及 canonical no-op SHALL 保留成果、metadata、時間、dirty 與正式畫面；不得以開啟或 no-op 偷偷重驗 saved verdict。MUST NOT 從editor改寫主畫面正式三槽設定。

Staging SHALL 使用已確認的材料累積整數 mm／Gap 模型及各 lane own context；MUST NOT 從螢幕繪圖座標量測必要接點，或以 partner 的 Gap／score／issues 代替本 lane 評估。原始人工長度輸入 SHALL 先經既有 normalizer，接點與side匹配 SHALL 以該次normalized pieces及effective local piles推導的actual region／Jack endpoints進行，不能為命中位置新增 rounding／容差。自動入口對 4780 等已證明算術不可達位置的警告／停止求解 SHALL NOT 改成禁止可解析人工 engineering-invalid 布局的既有確認保存；人工缺少接點或side不符仍 SHALL 保存完整issue，不宣稱命中或物理施工位置保證。

#### Scenario: Shared 人工布局的 Gap、接點與側別 facts

- **WHEN** 兩 lane 共用相同人工 pieces，但各自有效 L 或 Gap 不同
- **THEN** SHALL 逐 lane 從自身正式 context 建立接點／cut_region／actual Jack側別及完整工程facts，不 clone 代表 lane verdict，不由 Preview 的縮放座標推斷命中

#### Scenario: Target 或 partner 設定改變

- **WHEN** Editor 開啟後 target 或會同步的 shared partner任一槽position／side變更，確認時 pieces 仍相同
- **THEN** SHALL 拒絕舊 draft 並提示重開，保留目前較新正式 state

#### Scenario: 無關支撐設定改變

- **WHEN** 無關支撐必要位置改變，而 target／partner 設定與其他 baseline 仍一致
- **THEN** SHALL 沿既有 target-scoped 及結果有效性規則重新 staging，不能只因無關設定改變判 stale

#### Scenario: 確認缺少接點的人工排列

- **WHEN** 可解析且改變了 layout 的 draft 缺少必要接點，確認未 stale
- **THEN** SHALL 保存 invalid 與每個必要位置 issue，沿既有 dirty／時間／正式 refresh 流程一次採用

#### Scenario: 開啟與取消不改 verdict

- **WHEN** 使用者開啟 Editor 查看後取消，或確認相同 layout 且設定未變
- **THEN** SHALL 保留 committed verdict、metadata、時間、dirty 及正式畫面，不因必要接點檢查改寫成果

#### Scenario: 只有側別變更也使 draft stale

- **WHEN** Editor開啟後target或同步partner的position不變、side由any改inside
- **THEN** SHALL 拒絕舊draft，不以位置相同或layout相同當成baseline未變

#### Scenario: 人工側別違規可以確認保存 invalid

- **WHEN** 可解析且有實際變更的draft命中必要接點，但該點區域的Jack跨過斷點或在指定側之外，確認未stale
- **THEN** SHALL 依同一evaluator保存invalid及side／slot／region／actual endpoints，不改side或位置、不禁止既有invalid確認保存

#### Scenario: 人工改區按 actual region 評估

- **WHEN** 人工Jack離開原target區，actual region不再等於某斷點region
- **THEN** 該槽side SHALL 變成不適用、必要接點仍驗證；MUST NOT 因target mismatch本身判invalid，其他適用槽與工程規則仍成立

### Requirement: 部分分區可編輯保留的單支布局

只要目標方案可解析且目前必要工程／editor gate 通過，SHALL 可編輯普通單支或完整可識別的 shared 單位，不要求全區所有成員都有勾選成果。只評估 target／shared 的 draft 並在確認後覆寫原案，其他歷史不變；完整與部分組合都標待驗證，不在 Editor 採用時自動重算全區。若目前必要 shared 單位缺 lane 或無法可靠對應，SHALL 明確回報不完整，不刪該歷史或從別批次猜補。

#### Scenario: 其他支撐未完成
- **WHEN** S1 可編輯而同區 S3 沒有勾選方案
- **THEN** SHALL 可修改 S1，確認後保留 S3 未完成與其他歷史，不自動驗證或補出 S3

#### Scenario: 編輯部分成果中的 S1
- **WHEN** S2 成果已清除，使用者修改仍存在的 S1 布局並確認
- **THEN** SHALL 可編輯 S1／完整可識別 shared 並覆寫同案，保留其他歷史與未完成狀態，不自動重驗全區。

#### Scenario: 查看後取消或確認相同排列
- **WHEN** 使用者查看部分分區中的布局後取消，或在 context 未 stale 時確認相同布局
- **THEN** SHALL 保留所有正式 state、來源、時間、驗證與歷史數，不因查看偷偷重驗。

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
