# 支撐人工覆寫原方案

## 閱讀導航

- **P0 現在必讀**：「Support 人工修改只在確認後提交」。
- **P1 實作前閱讀**：主規格 no-op／shared baseline 與 design D5；tasks 第 5 組。
- **P2 需要時再讀**：材料排列工程規則保持；可先跳過自動搜尋。

## MODIFIED Requirements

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

