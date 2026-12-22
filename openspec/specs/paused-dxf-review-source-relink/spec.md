# paused-dxf-review-source-relink Specification

## 閱讀導航

- **P0 現在必讀（4 項）**：「Paused Review 提供專用來源重新連結」、「候選來源必須是可驗證的有效 DXF」、「CAD來源工程線decision必須保存為canonical intent」、「Same-fingerprint與EXACT_MATCH依current exact source重建」。
- **P1 實作前閱讀**：Exact Match 保留／原子採用、compatible recovery 配對／摘要／提交；處理canonical row時讀legacy Waler正規化，處理changed-content與排除／復原時讀對應source decision Requirements；有高程時另讀「高程決策必須區分相同內容與內容變更恢復」及 `../member-elevation-persistence/spec.md`。有切割紀錄時另讀 critical root 配對、最後兩項切割保留／跨內容隔離 Requirements，以及[圍令切割規格](../dxf-waler-splitting/spec.md)。
- **P2 需要時再讀**：角撐修補、人工圍令正式化的來源恢復限制；Project conversion、Solver persistence與Solver搜尋可先跳過。
- **分類**：來源恢復與保存契約；原始來源幾何備援只證明身分，不豁免高程及既有連接規則。

## Purpose

讓使用者在 paused DXF Review 的原始來源被移動、改名或位於另一台電腦時，可以重新連結內容完全相同的 DXF，並在候選內容不同、失敗或取消時完整保留原 Review 與 Project 狀態。

## Requirements

### Requirement: Paused Review 提供專用來源重新連結

當 Project workflow 為 `REVIEW`、存在可恢復的 Review state，且目前來源缺失、不可讀或 fingerprint 不符時，系統 SHALL 提供 Review 專用 Relink。此流程 MUST 保持為 Review 恢復作業，不得改用完成匯入後的 Project Relink 語意。

#### Scenario: 缺少來源時可選擇候選 DXF
- **WHEN** 使用者嘗試繼續一個具有已保存 Review state、但目前來源不存在的 paused Review
- **THEN** 系統提供選擇候選 DXF、重試或取消的途徑，且不要求先建立或修改正式 Project geometry

#### Scenario: 非 REVIEW workflow 不進入專用流程
- **WHEN** 目前 workflow 不是 `REVIEW`
- **THEN** 系統不使用 paused Review Relink 行為，既有完成匯入後 Relink 行為維持不變

### Requirement: 候選來源必須是可驗證的有效 DXF

系統 SHALL 驗證候選檔案可讀、可解析為 DXF，並計算其 SHA-256。候選 SHA-256 與 paused Review state 保存的 `source_fingerprint` 完全相同時，系統 MUST 回報 `EXACT_MATCH`；兩者不同時，系統 MUST 將候選送入 staged compatible recovery，不得直接修改目前 paused Review。staged recovery 完成後，結果 MUST 明確區分 `COMPATIBLE_RECOVERY_AVAILABLE`、`INCOMPATIBLE_SOURCE` 與 `VALIDATION_FAILED`。檔案選擇器取消屬於未開始驗證，不得被回報成驗證失敗。

#### Scenario: 候選內容完全相同
- **WHEN** 候選 DXF 可正常解析，且 SHA-256 與保存的 Review fingerprint 相同
- **THEN** 系統回報 `EXACT_MATCH` 並建立可原子採用的新來源參照

#### Scenario: 候選內容不同
- **WHEN** 候選 DXF 可正常解析，但 SHA-256 與保存的 Review fingerprint 不同
- **THEN** 系統只建立隔離的 staged recovery，且在 compatibility 判定與使用者接受完成前不修改目前 paused Review

#### Scenario: 內容不同但可建立 recovery plan
- **WHEN** 候選 DXF 可正常解析、SHA-256 與保存的 Review fingerprint 不同，且 staged recovery 通過 compatibility gate
- **THEN** 系統回報 `COMPATIBLE_RECOVERY_AVAILABLE`，並提供尚未提交的 recovered Review state 與 recovery summary

#### Scenario: 內容不同且無法安全恢復
- **WHEN** 候選 DXF 可正常解析、SHA-256 與保存的 Review fingerprint 不同，但 staged recovery 無法證明與既有 Review 相容
- **THEN** 系統回報 `INCOMPATIBLE_SOURCE` 與可顯示的原因，且不建立可提交的 recovered Review state

#### Scenario: 候選檔案驗證失敗
- **WHEN** 候選路徑不存在、不是有效檔案、DXF 無法解析、重新辨識失敗或 fingerprint 計算失敗
- **THEN** 系統回報 `VALIDATION_FAILED` 與可顯示的原因，並允許使用者重試或取消

#### Scenario: Saved Review 缺少 fingerprint
- **WHEN** paused Review state 沒有可用的 `source_fingerprint`
- **THEN** 系統回報 `VALIDATION_FAILED`，不得以檔名、路徑、檔案大小、修改時間或其他 hash 猜測候選相同或相容

### Requirement: 選擇檔案即授權採用 Exact Match

使用者在 Review Relink 檔案選擇器中選擇候選檔案 SHALL 視為授權系統在 `EXACT_MATCH` 驗證成功後採用該來源。系統 MUST NOT 為 Exact Match 再顯示第二個採用確認；若使用者在選檔前取消，系統 MUST 視為沒有開始 Relink。

#### Scenario: Exact Match 驗證成功後直接採用
- **WHEN** 使用者已選擇候選檔案，且驗證結果為 `EXACT_MATCH`
- **THEN** 系統直接進入原子提交，不要求額外的 Yes／No recovery confirmation

#### Scenario: 使用者取消檔案選擇
- **WHEN** 使用者在候選檔案選擇器中取消
- **THEN** 系統不呼叫來源驗證或提交流程，並完整保留目前 paused Review

### Requirement: Exact Match 完整保留既有 Review state

成功採用 `EXACT_MATCH` 時，系統 MUST 僅更新已驗證的來源參照，並完整保留現有 paused Review state 的工程資料、圖層分類、座標系、匯入模式、排除來源、人工端點、材料規格、Waler 接觸輸入、雙路支撐決策、確認與既有 pending issues。Relink 不得新增任何 requires-review 項目。

#### Scenario: 相同內容位於不同路徑
- **WHEN** 候選 DXF 路徑不同，但內容 fingerprint 完全相同
- **THEN** 提交後以新路徑作為來源，其他持久化 Review state 維持原值並可繼續 Review

#### Scenario: Exact Match 不重新辨識
- **WHEN** 系統採用 Exact Match 候選
- **THEN** 系統不重新執行 DXF recognition、不重新計算 association、不使確認或人工決策失效，也不產生 recovery summary

#### Scenario: Exact Match 不匯入正式 Project
- **WHEN** 系統採用 Exact Match 候選
- **THEN** 系統不執行 Review completion、不套用 Project geometry，且不改變任何既有 Solver result、Solver memory 或候選 cache

### Requirement: Exact Match 採用必須是原子操作

系統 MUST 在提交前再次確認候選仍為同一內容，並將來源參照與 paused Review state 視為單一提交單位。候選內容或目前 paused Review state 在驗證後發生變化時，系統 MUST 拒絕 stale commit；提交發生錯誤時 MUST 回復提交前狀態。

#### Scenario: 候選在驗證後被修改
- **WHEN** 候選通過 Exact Match 驗證後、提交前，其 fingerprint 發生改變
- **THEN** 系統回報 `VALIDATION_FAILED`，不採用候選路徑或任何候選資料

#### Scenario: Paused Review 在驗證後被修改
- **WHEN** Exact Match plan 建立後、提交前，目前 paused Review state 已不同於 plan 的基準
- **THEN** 系統拒絕 stale commit，並保留最新的 paused Review state

#### Scenario: 提交中發生錯誤
- **WHEN** 採用新來源參照或更新 UI runtime state 的過程發生錯誤
- **THEN** 系統回復提交前的完整狀態，不留下新路徑配舊 Review state或舊路徑配新 Review state的混合狀態

### Requirement: 不成功或未接受的 Relink 保持零副作用

`INCOMPATIBLE_SOURCE`、`VALIDATION_FAILED`、檔案選擇取消，以及 compatible recovery 被拒絕或取消，MUST 保留原 paused Review state、原來源參照、workflow 與正式 Project 資料。staged recovery 在使用者接受前 MUST NOT 使 Project 成為 dirty、不得替換同工作階段 Review cache，亦不得改動 Solver result、Solver memory 或候選 cache。

#### Scenario: 內容不同後重試
- **WHEN** 第一個候選回報 `INCOMPATIBLE_SOURCE`，使用者選擇另一個候選重試
- **THEN** 第二次驗證仍以原 paused Review state 與原 fingerprint 為基準，不使用第一個候選留下的任何資料

#### Scenario: 驗證失敗後取消
- **WHEN** 候選驗證失敗後使用者取消
- **THEN** 下次繼續 Review 時仍可從提交前的 paused Review state 再次嘗試重新連結

#### Scenario: 拒絕 compatible recovery
- **WHEN** 系統已建立 compatible recovery plan，但使用者拒絕或取消採用
- **THEN** 系統丟棄 staged recovery，並完整保留原 paused Review、來源參照與 runtime cache

### Requirement: 成功 Relink 後維持 paused Review lifecycle

成功提交 `EXACT_MATCH` 或使用者已接受的 compatible recovery 後，系統 SHALL 保持 workflow 為 `REVIEW`、將 Project 標記為需要保存新的來源關係，並透過既有 resume path 繼續 DXF Review。系統 MUST NOT 自動完成 Import，也 MUST NOT 將 workflow 轉為 `COMPLETED`。Compatible recovery 後需重新確認或已停用的項目 MUST 留在 Review 中供使用者處理。

#### Scenario: 成功後繼續 Review
- **WHEN** Exact Match 來源成功提交
- **THEN** 系統以原有 Review state 恢復 Review，原本待確認或有問題的項目維持原狀

#### Scenario: Compatible recovery 成功後繼續 Review
- **WHEN** 使用者接受 compatible recovery，且系統成功提交 recovered Review state
- **THEN** 系統以候選來源與 recovered Review state 恢復 Review，並顯示需要重新確認或已停用的項目

#### Scenario: 保存後可再次載入
- **WHEN** 成功 Relink 的 paused Review 隨 Project 被保存並重新載入
- **THEN** 系統仍讀取為 `REVIEW`，並可由已保存的新來源關係與 Review state 繼續工作

### Requirement: 現有持久化格式保持相容

系統 SHALL 沿用現有 paused Review persistence 欄位、Review state version 與 Project schema。成功 Relink 不得為了本功能建立新的持久化格式；recovery plan、recovery summary 與未提交的候選辨識結果屬於暫存資料，不得成為新的 Project truth。未持久化的 UI 頁籤或步驟位置不在恢復保證內。

#### Scenario: Exact Match 不升級 schema
- **WHEN** 一個現行合法的 paused Review 成功以 Exact Match 重新連結並保存
- **THEN** 系統使用既有 Project schema 與 Review state version 表示新的來源關係

#### Scenario: Compatible recovery 不升級 schema
- **WHEN** 一個 compatible recovery 成功提交並隨 Project 保存
- **THEN** 系統以既有 Review state 欄位保存已採用的候選來源與恢復後狀態，不保存 recovery plan 或 summary 作為新的 schema 欄位

#### Scenario: UI Step 未持久化
- **WHEN** paused Review state 沒有保存目前頁籤或步驟位置
- **THEN** Relink 只恢復既有持久化的工程與 Review 狀態，不保證返回原 UI Step

### Requirement: 內容不同的候選必須在隔離狀態重新辨識

候選 fingerprint 與保存值不同時，系統 MUST 以候選 DXF、可重用且在候選 context 中仍有效的 layer classification、coordinate system 與 import mode 建立隔離的 staged Review 基底，並重新執行候選辨識、candidate 建立、association 與 validation。系統 MUST NOT 將舊候選點、舊 association、舊 validation 結果或舊辨識物件直接當作候選來源的結果。既有 setting 通過現行 validator 時 MUST 分類為 `preserved`；不再有效時 MUST 使用既有 safe/default behavior，並分類為 `requires_review`，不得強制沿用。

#### Scenario: 候選仍存在已知圖層
- **WHEN** 保存的 layer classification 所指圖層仍存在於候選 DXF，且其分類值仍有效
- **THEN** recovered Review 沿用該分類，並在 recovery summary 將其列為 `preserved`

#### Scenario: 候選新增圖層
- **WHEN** 候選 DXF 包含保存的 layer classification 未涵蓋的新圖層
- **THEN** 系統不得自動信任新圖層為既有工程角色，並在 recovery summary 將該 layer-classification subject 列為 `requires_review`

#### Scenario: 候選缺少原有圖層
- **WHEN** 保存的 layer classification 指向候選 DXF 已不存在的圖層
- **THEN** 系統不得因不存在的圖層直接套用錯誤分類，並在 recovery summary 將該 layer-classification subject 列為 `requires_review` 及說明影響

#### Scenario: Coordinate system 與 import mode 仍有效
- **WHEN** 保存的 coordinate system 或 import mode 通過候選 context 的現行 validator
- **THEN** recovered Review 沿用該 setting，並在 recovery summary 將其列為 `preserved`

#### Scenario: Coordinate system 或 import mode 不再有效
- **WHEN** 保存的 coordinate system 或 import mode 未通過候選 context 的現行 validator
- **THEN** 系統不得強制沿用該 setting，MUST 使用既有 safe/default behavior，並在 recovery summary 將該 setting 列為 `requires_review`

#### Scenario: 舊辨識快取不得跨內容沿用
- **WHEN** 候選 DXF fingerprint 與保存值不同
- **THEN** staged recovery 使用候選重新辨識的結果，且在使用者接受前不替換目前 Review session 的辨識快取

### Requirement: Compatible recovery 必須通過關鍵構件唯一配對

系統 MUST 將 saved Review 中每一支既有 Waler、Strut 與 Brace 配對至候選重新辨識結果中的唯一構件。系統 MUST 先以相同構件角色與既有幾何容差建立可接受候選，再依既有 evidence priority 選擇唯一配對：shared source handle、same source layer、changed source layer；同一 evidence priority 內依幾何誤差排序並沿用既有 ambiguity 規則。任一既有關鍵構件缺少配對或存在歧義時，系統 MUST 回報 `INCOMPATIBLE_SOURCE`；候選來源新增的構件 SHALL 不阻止 recovery，但 MUST 列為 `requires_review`。不同構件角色之間不得互相配對。

對具有有效切割血緣的 Waler，前述 saved critical subject SHALL 為該組保存的原來源辨識證據，每個 root 僅建立一個配對單位；人工產生的子段不各自占用 raw candidate。此例外只改變切割來源的匹配單位，不放寬原有證據、容差、唯一性及候選不重用，也不授權重播跨內容切割。沒有合法血緣者 MUST NOT 只憑共享 handles 合併 matching subjects。

#### Scenario: Handle 改變但幾何唯一對應

- **WHEN** 既有構件在候選中的 source handle 已改變，但同角色幾何可依既有配對規則唯一對應
- **THEN** 系統允許該構件通過 compatibility gate，並將 recovered Review 的來源 identity 綁定至候選構件

#### Scenario: 候選增加關鍵構件

- **WHEN** 所有既有 Waler、Strut 與 Brace 都能唯一配對，但候選另有新增構件
- **THEN** 系統允許建立 recovery plan，且將新增構件列為 `requires_review`

#### Scenario: 既有關鍵構件缺少配對

- **WHEN** 任一既有 Waler、Strut 或 Brace 在候選結果中沒有可接受的同角色配對
- **THEN** 系統拒絕建立可提交的 recovery plan，並指出缺少配對的既有構件

#### Scenario: 既有關鍵構件配對歧義

- **WHEN** 任一既有 Waler、Strut 或 Brace 有多個候選符合既有配對規則，且無法得到唯一結果
- **THEN** 系統拒絕建立可提交的 recovery plan，不得任意選擇其中一個候選

#### Scenario: 合法切割血緣使用一個 root 配對

- **WHEN** 一個 saved Waler 原來源有三個人工現存子段，候選只有同一來源的一個辨識構件
- **THEN** SHALL 以保存的原來源證據建立一個 critical match，不讓三段競爭重用同一候選
- **AND** 跨內容切割意圖 SHALL 另依下列人工決策恢復規則分類，不能因 root 配對通過而自動套用

### Requirement: Recovery summary categories 必須互斥且由 entries 推導

每一個 recovery summary entry MUST 恰好屬於 `preserved`、`requires_review` 或 `disabled` 其中一類，不得同時屬於多類。`preserved` SHALL 表示舊人工 state 已安全 replay 到 candidate-based recovered Review，且在 recovered state 中保持有效。`requires_review` SHALL 表示候選中仍存在可處理的工程 subject，但舊 decision、setting 或 confirmation 已不能視為有效；系統保留 candidate-based Review state，並要求使用者重新檢查、設定或確認。`disabled` SHALL 表示舊人工 decision 不得套用到 recovered Review；該 decision 只保留為 recovery summary 的失效紀錄，MUST NOT 對 recovered engineering state 產生效果。各 category count MUST 由其 entries 推導，不得維護可與 entries 分離的第二份計數。

#### Scenario: Entry 只能屬於一個 category
- **WHEN** 系統建立任一 recovery summary entry
- **THEN** 該 entry 恰好具有一個正式 category，且不會同時被計入其他 category

#### Scenario: Counts 由 entries 推導
- **WHEN** 系統顯示 preserved、requires-review 與 disabled counts
- **THEN** 每一 count 等於對應 category entries 的實際數量

#### Scenario: Disabled decision 不影響 recovered state
- **WHEN** 一個舊人工 decision 被分類為 `disabled`
- **THEN** recovered engineering state 不包含該 decision 的效果，summary 只保留其失效紀錄與原因

### Requirement: Recovered Review 必須以候選結果為基底選擇性恢復人工狀態

系統 MUST 以候選重新辨識結果作為 recovered Review 的工程基底，並依本 Requirement 的逐項規則恢復人工 state。材料規格、人工端點與 Waler 接觸輸入 replay 成功時 MUST 分類為 `preserved`，replay 失敗時 MUST 分類為 `requires_review`。Source exclusion 只有在 exact excluded source identity 仍存在且對相同 role 有效時才可分類為 `preserved`；critical-member 的 geometry-only rebind MUST NOT 轉移 exclusion，exact identity 不再存在時 exclusion MUST 分類為 `disabled`。雙路支撐 decision 只有在兩支 Strut 均唯一 rebind 且候選 pair 唯一存在時才可分類為 `preserved`，否則 MUST 分類為 `requires_review`。Confirmation 只有在 candidate current-state signature 仍有效時才可分類為 `preserved`，否則 MUST 從 recovered state 移除並分類為 `requires_review`。任何項目均不得靜默套用至其他物件。

#### Scenario: Material replay 成功
- **WHEN** 舊材料規格已對唯一重新綁定的候選構件成功 replay 並保持有效
- **THEN** recovered Review 保留該材料規格，並將 summary entry 分類為 `preserved`

#### Scenario: Material replay 失敗
- **WHEN** 舊材料規格無法對候選構件安全 replay 或 replay 後不再有效
- **THEN** recovered Review 使用 candidate-based state，並將該材料 subject 分類為 `requires_review`

#### Scenario: Manual endpoint replay 成功
- **WHEN** 舊人工端點已對唯一重新綁定的候選構件成功 replay 並保持有效
- **THEN** recovered Review 保留該人工端點，並將 summary entry 分類為 `preserved`

#### Scenario: Manual endpoint replay 失敗
- **WHEN** 舊人工端點無法對候選構件安全 replay 或 replay 後不再有效
- **THEN** recovered Review 使用 candidate-based geometry，並將該 endpoint subject 分類為 `requires_review`

#### Scenario: Waler contact replay 成功
- **WHEN** 舊 Waler contact input 已對唯一重新綁定的候選 Waler 成功 replay 並保持有效
- **THEN** recovered Review 保留該 contact input，並將 summary entry 分類為 `preserved`

#### Scenario: Waler contact replay 失敗
- **WHEN** 舊 Waler contact input 無法對候選 Waler 安全 replay 或 replay 後不再有效
- **THEN** recovered Review 使用 candidate-based contact state，並將該 contact subject 分類為 `requires_review`

#### Scenario: Source exclusion exact identity 仍有效
- **WHEN** 舊 source exclusion 的 exact source identity 在候選中仍存在，且對相同 role 仍有效
- **THEN** recovered Review 保留該 exclusion，並將 summary entry 分類為 `preserved`

#### Scenario: Source exclusion 只有 geometry match
- **WHEN** 被排除來源的 exact source identity 已不存在，但某個 critical member 可用 geometry-only 規則重新配對
- **THEN** 系統不得把 exclusion 轉移至該 geometry-matched member，MUST 不套用舊 exclusion 並將其分類為 `disabled`

#### Scenario: Source exclusion exact identity 不再存在
- **WHEN** 舊 source exclusion 的 exact source identity 在候選中不再存在或不再對相同 role 有效
- **THEN** 系統不得套用該 exclusion，並將 summary entry 分類為 `disabled`

#### Scenario: 雙路支撐決策仍可辨識
- **WHEN** 雙路支撐 decision 所涉及的兩支 Strut 均已唯一重新綁定，且候選結果仍存在同一組可判定配對
- **THEN** recovered Review 保留該 decision，以候選來源 identity 表示，並將 summary entry 分類為 `preserved`

#### Scenario: 雙路支撐決策失去有效配對
- **WHEN** 雙路支撐 decision 的任一 Strut 無法安全重新綁定，或候選結果不再存在該組配對
- **THEN** 系統不保留該 decision，並將對應 candidate-based double-support subject 分類為 `requires_review`

#### Scenario: Confirmation 簽章仍有效
- **WHEN** 一個既有 confirmation 在 recovered Review 的候選工程狀態下重新計算後仍具相同有效簽章
- **THEN** recovered Review 保留該 confirmation，並將 summary entry 分類為 `preserved`

#### Scenario: Confirmation 因候選內容失效
- **WHEN** 一個既有 confirmation 的工程簽章在 recovered Review 中已不再有效
- **THEN** 系統移除該 confirmation，保留 candidate-based Review subject，並將 summary entry 分類為 `requires_review`

### Requirement: Compatible recovery 必須先摘要並取得明確接受

系統 SHALL 在提交 compatible recovery 前顯示 recovery summary，至少分別列出 `preserved`、`requires_review` 與 `disabled` 的數量和原因。只有使用者明確接受該 recovery plan 後，系統才可進入提交；檔案選擇本身不構成 compatible recovery 的接受。Exact Match 仍沿用選檔即授權，MUST NOT 顯示 compatible recovery summary 或第二次確認。

#### Scenario: 顯示完整分類後接受
- **WHEN** 系統建立 `COMPATIBLE_RECOVERY_AVAILABLE` plan
- **THEN** 使用者在接受前可看見 preserved、requires-review 與 disabled 摘要及其原因

#### Scenario: 使用者接受 recovery plan
- **WHEN** 使用者在檢視 recovery summary 後明確選擇接受
- **THEN** 系統進入 compatible recovery 的原子提交流程

#### Scenario: 使用者拒絕 recovery plan
- **WHEN** 使用者在檢視 recovery summary 後選擇拒絕或關閉確認
- **THEN** 系統不提交 recovered Review state，並依零副作用規則保留原狀態

#### Scenario: Exact Match 不增加確認
- **WHEN** 候選驗證結果為 `EXACT_MATCH`
- **THEN** 系統不建立 recovery summary，並依既有選檔授權規則直接進入原子提交

### Requirement: Compatible recovery 採用必須是原子操作

系統 MUST 在 compatible recovery 提交前再次確認候選 fingerprint 與 plan 建立時相同，並確認目前 paused Review state 仍等於 plan 的基準。提交成功時，候選來源參照、recovered Review state 與候選重新辨識 cache MUST 作為單一狀態轉換採用；提交失敗時 MUST 回復提交前完整狀態。該操作 MUST NOT 套用正式 Project geometry，亦不得改變 Solver result、Solver memory 或候選 cache。

#### Scenario: 候選在 recovery plan 建立後改變
- **WHEN** 候選通過 compatibility gate 後、提交前，其 fingerprint 發生改變
- **THEN** 系統回報 `VALIDATION_FAILED` 並拒絕提交，不採用候選路徑、recovered Review state 或候選辨識 cache

#### Scenario: Paused Review 在 recovery plan 建立後改變
- **WHEN** recovery plan 建立後、提交前，目前 paused Review state 已不同於 plan 的基準
- **THEN** 系統拒絕 stale commit，保留最新 paused Review state，且不採用 plan 中的任何候選資料

#### Scenario: Compatible recovery 提交成功
- **WHEN** 使用者已接受 recovery plan，且提交前重新驗證全部通過
- **THEN** 系統同時採用候選來源參照、recovered Review state 與候選重新辨識 cache，淘汰與舊 fingerprint 綁定的 Review cache，workflow 維持 `REVIEW`

#### Scenario: Compatible recovery 提交中發生錯誤
- **WHEN** 更新來源參照、Review state 或 runtime cache 的任何步驟發生錯誤
- **THEN** 系統回復提交前的來源參照、paused Review state、workflow、dirty state 與 runtime cache，不留下混合狀態

### Requirement: 角撐修補決策不得跨內容靜默轉移

系統 SHALL 將已採用的角撐修補視為與 exact target source identity、人工採用工程線及明確 Waler／Strut 關係綁定的人工決策。`EXACT_MATCH` Relink MUST 完整保留該修補 state。候選 DXF fingerprint 不同時，compatible recovery MUST 以候選重新辨識結果為基底，且 MUST NOT 依一般 critical-member geometry matching 或相同／相近位置，自動把舊角撐修補效果轉移到候選來源。

若 changed-content 候選仍存在相同角色與 exact source identity 的可處理角撐 subject，舊修補決策 SHALL 不套用並分類為 `requires_review`；若 exact source identity 不再存在、角色改變或無法定位可處理 subject，該舊修補決策 SHALL 分類為 `disabled`。兩種分類都不得讓舊修補幾何影響 recovered engineering state。

任何在 compatible recovery 中分類為 `requires_review` 或 `disabled` 的 repaired CornerBrace decision MUST NOT 成為其他 CornerBrace repair 的 primary 或 secondary reference。只有使用者在 recovered Review 重新完成修補、明確採用並使其符合現行 secondary eligibility 後，它才可作為 secondary reference；compatible recovery 不得自動恢復 reference eligibility。

#### Scenario: Exact Match 保留角撐修補
- **WHEN** paused Review 透過 `EXACT_MATCH` 候選重新連結來源
- **THEN** 系統 SHALL 與其他既有 Review state 一起完整保留已採用的角撐修補
- **AND** SHALL NOT 重新辨識或要求第二次修補確認

#### Scenario: changed-content 候選保留 exact subject
- **WHEN** compatible recovery 的候選內容不同，但相同角色與 exact source identity 的角撐 subject 仍存在
- **THEN** 系統 MUST 以候選辨識幾何保留該 subject
- **AND** MUST NOT 套用舊修補效果
- **AND** SHALL 將該修補 decision 分類為 `requires_review`

#### Scenario: changed-content 候選失去 exact subject
- **WHEN** compatible recovery 的候選內容不同，且角撐修補的 exact source identity 不再存在、角色改變或無法定位可處理 subject
- **THEN** 系統 MUST 不套用舊修補效果
- **AND** SHALL 將該修補 decision 分類為 `disabled`

#### Scenario: geometry-only match 不轉移修補
- **WHEN** 舊修補來源可在候選中找到幾何相近但 source identity 不同的角撐
- **THEN** 系統 MUST NOT 將舊 repaired axis、目標 Waler／Strut 或 reference provenance 轉移至該角撐
- **AND** recovered Review SHALL 維持 candidate-based engineering state

#### Scenario: Requires-review repair 不得提供 reference evidence
- **WHEN** compatible recovery 將一筆舊 CornerBrace repair 分類為 `requires_review`
- **THEN** recovered Review MUST NOT 將該舊 repair 當作後續 repair 的 primary 或 secondary reference
- **AND** 使用者必須先在 recovered Review 重新建立並確認合法 repair，才能恢復 secondary eligibility

### Requirement: 人工圍令正式化 decision 不得跨內容靜默轉移

系統 SHALL 將已採用的 Waler 人工正式化視為與 Waler role、exact source identity、採用 WCS 起終點、工程線輸入來源及明確正式化意圖綁定的人工 decision。decision 的 subject MAY 是採用時已存在的 exact-source Waler，或由當時尚未形成 member 的 exact Waler source 建立的一支 Waler；member display ID 或幾何相近不得取代 exact source identity 成為 decision identity。

Paused Review 以相同 source fingerprint 恢復，或透過 `EXACT_MATCH` 重新連結來源時，系統 MUST 完整保留該 decision；恢復 live Review 後仍 MUST 依目前 validation，以 exact source 的目前狀態重建或更新一支人工 formal Waler 與 downstream state。若 exact root 目前沒有 visible member，replay只有在source baseline facts完整、exact-root elevation owner可用，且沒有hidden／split／orphan／manual／requires-review／lineage-owned或conflicting catalogue／double-Waler或其他競合engineering subject時，才 SHALL依相同的一來源一構件與staged rebuild contract重建一支；若已有唯一且可安全解析的對應Waler，replay SHALL更新該構件；任何競合subject、cardinality衝突或baseline缺口均 MUST使replay失敗並保留可處理的exact-source decision。系統不得靜默退回自動winner、建立第二支Waler、猜測child／owner或留下partial state。

候選 DXF fingerprint 不同時，compatible recovery MUST 以候選重新辨識結果為基底，且 MUST NOT 依一般 critical-member geometry matching、相同或相近位置、相同顯示 ID，或舊人工端點 replay 成功，就自動轉移人工正式化 authority。若 changed-content 候選仍存在相同 Waler role 與 exact source identity，且該 exact source 目前是可處理的 provisional Waler 或 active unresolved Waler source，舊 decision SHALL 不套用並分類為 `requires_review`；若 exact source identity 不再存在、角色改變、來源已排除或 subject 已無法定位，舊 decision SHALL 分類為 `disabled`。兩種分類均不得讓舊人工 formal line、diagnostic suppression、舊 member existence 或 downstream connections 影響 recovered engineering state。

若 changed-content 候選的同 exact source 已由目前 recognition 自動形成 formal Waler，recovered Review SHALL 使用候選自己的自動結果，舊 decision SHALL 不套用並分類為 `requires_review`。只有使用者在 recovered Review 中重新預覽、明確採用並通過目前 formalization validation 後，該 exact source 才可再次取得人工 formal authority。系統 MUST NOT 從 legacy `selection_source`、一般 manual endpoint、CAD geometry override 或舊 member 是否存在推定正式化意圖。

人工正式化decision的durable內容 SHALL只使用既有manual override欄位；CAD request／session／generation、UI draft、staged baseline snapshot與暫時member ID MUST NOT持久化成第二份authority。本change MUST保持目前project schema 6與`review_state_version == 2`相容，且不得只為source-created Waler新增schema欄位或migration。capture、serialize、parse、hydrate與replay任一步驟失敗時，系統 MUST保留原paused／recovery transaction的零副作用，不得留下partial Waler、relationships、diagnostic suppression或confirmation變更。

#### Scenario: Same-fingerprint Resume 保留人工正式化

- **WHEN** paused Review 以相同 source fingerprint 恢復，且人工正式化 decision 的 exact Waler subject 與採用線仍通過 validation
- **THEN** 系統 SHALL 恢復該人工 formal line、正式化 provenance 與由目前 result 重建的 downstream state
- **AND** MUST NOT 要求使用者只因暫停／繼續而重新採用

#### Scenario: Same-fingerprint Resume 重建來源建立型圍令

- **WHEN** paused Review 以相同 source fingerprint 恢復，且 decision 是由當時未形成 member 的 exact Waler source 採用 CAD 線而建立
- **THEN** 系統 SHALL在目前baseline與subject occupancy仍合格時，對exact source重建或更新且僅更新一支人工formal Waler
- **AND** replay MUST 使用目前 validation、staged rebuild 與 atomic commit contract

#### Scenario: Source-created decision 完整 round-trip

- **WHEN** source-created manual Waler已commit，Review被保存、序列化、解析並由新的Workflow hydrate相同fingerprint來源
- **THEN** replay SHALL恢復相同exact source、WCS line、input source、formalization intent與manual authority
- **AND** relationships、diagnostics、ReviewItems、confirmations、revision與`can_import` SHALL由目前result完整重建，不得沿用序列化的舊衍生state

#### Scenario: Zero visible member 但 hidden parent 存在

- **WHEN** same-fingerprint或`EXACT_MATCH` replay找不到visible Waler，但exact root仍有hidden split parent
- **THEN** replay MUST NOT建立root Waler，並 SHALL將decision保留為需要處理的exact-source subject
- **AND** split lineage、elevation state與candidate result MUST保持current semantics

#### Scenario: Orphan 或 invalid manual subject 阻止 replay create

- **WHEN** exact root仍有missing／orphan split lineage、invalid manual override、requires-review或quarantined subject
- **THEN** replay MUST失敗且不得以saved line建立替代root Waler
- **AND** recovery summary SHALL提供可定位的needs-review／disabled disposition，不得猜測owner

#### Scenario: Exact Match Relink 保留人工正式化

- **WHEN** paused Review 透過 `EXACT_MATCH` 候選重新連結來源
- **THEN** 人工圍令正式化 decision SHALL 與其他既有 Review state 一起完整保留
- **AND** Relink MUST NOT 新增只因該 decision 而產生的 `requires_review` entry

#### Scenario: Changed-content 中 exact provisional subject 仍存在

- **WHEN** compatible recovery 的候選內容不同，但相同 Waler role 與 exact source identity 的可處理 provisional Waler 仍存在
- **THEN** 系統 SHALL 不套用舊人工 formal line，將 decision 分類為 `requires_review`
- **AND** recovered Review SHALL 顯示 candidate-based provisional state，等待使用者重新採用

#### Scenario: Changed-content 中 exact unresolved source 仍存在

- **WHEN** compatible recovery 的候選內容不同，但相同 Waler role 與 exact source identity 仍是 active、未排除且目前可定位的 unresolved source
- **THEN** 系統 SHALL 不重建舊人工 Waler，將 decision 分類為 `requires_review`
- **AND** recovered Review SHALL 顯示 candidate-based unresolved source，等待使用者重新指定並採用 CAD 線

#### Scenario: Changed-content 中 exact subject 不再存在

- **WHEN** compatible recovery 的候選內容不同，且人工正式化 decision 的 exact source identity 不再存在、角色改變、來源已排除或無法定位可處理 subject
- **THEN** 系統 SHALL 不套用舊 decision 並將其分類為 `disabled`
- **AND** geometry-only rebind MUST NOT 把人工 authority 或舊 member existence 轉移至另一支 Waler

#### Scenario: Changed-content 候選已自動 formal

- **WHEN** compatible recovery 的候選內容不同，且同 exact source 的候選 Waler 已可由目前 recognition 自動形成 formal contact line
- **THEN** recovered Review SHALL 使用候選自己的自動 formal result
- **AND** 舊人工正式化 decision SHALL 不套用並分類為 `requires_review`，直到使用者決定是否仍需人工覆寫

#### Scenario: Legacy 一般人工幾何沒有正式化意圖

- **WHEN** paused state 只有一般 `manual_candidate_points` 或 `cad_manual` geometry selection，沒有人工圍令正式化 decision
- **THEN** Resume 或 Relink MUST 保持既有 geometry replay contract
- **AND** MUST NOT 因 geometry replay 成功而清除 envelope／contact-face blocker、升級 provisional Waler 或從 unresolved source 建立 Waler

#### Scenario: Replay 發現同來源多支圍令

- **WHEN** same-fingerprint Resume 或 `EXACT_MATCH` replay 發現 decision 的 exact source 對應多支 Waler
- **THEN** replay MUST 失敗並保持恢復交易的零副作用
- **AND** 系統 MUST NOT 猜測 member、合併構件或把 decision 套用至其中一支

#### Scenario: Replay baseline 或 elevation facts 不完整

- **WHEN** same-fingerprint或`EXACT_MATCH` replay的exact source缺少必要baseline facts，或elevation owner／group缺失、不唯一或不可用
- **THEN** replay MUST保持source unresolved並將decision標示為需要重新檢查
- **AND** MUST NOT使用人工line、implicit 0、歷史group值或constructor預設補足facts

#### Scenario: Replay failure 不留下 partial state

- **WHEN** source-created decision replay在member allocation、formalization、affected rebuild、diagnostic projection或commit任一步驟失敗
- **THEN** recovered live Review MUST保留失敗前完整candidate-based state
- **AND** MUST NOT留下partial Waler、已消耗ID、舊diagnostic suppression、部分connections或confirmation invalidation

#### Scenario: CAD request state 不持久化

- **WHEN** Review在有active或已完成CAD repair request後保存並重新開啟
- **THEN** request identity、session nonce、generation與未採用draft MUST NOT恢復
- **AND** 只有commit後captured的manual formalization decision可依本Requirement replay

#### Scenario: 現有 schema 版本保持相容

- **WHEN** source-created manual formalization decision被保存與重新載入
- **THEN** project SHALL維持目前schema version 6且Review state SHALL維持version 2
- **AND** decision MUST使用既有欄位完成round-trip，不得要求migration

### Requirement: 高程決策必須區分相同內容與內容變更恢復

Paused Review 的 Exact Match Relink SHALL 原樣保留可持久化高程組歷史、實際 assignments 與未設定狀態，不重跑辨識或要求第二次確認；恢復 live Review 後仍 SHALL 驗證相同角色、唯一實體來源及 Waler 組別。無 replay key 的 session 高程與 identity 碰撞值 MUST NOT 因 relink／cache／snapshot 帶回；無 key 重設及碰撞保護 SHALL 維持。確認 SHALL 依高程工程事實簽章重驗，保留原有其他 facts 與第二層 discriminator，不升級舊確認。

Changed-content compatible recovery MUST NOT 將舊實際高程直接套到候選，即使關鍵構件的配對成功。可定位 subject 及組輸入歷史 SHALL 列為 requires_review，已失去 subject 的 assignments SHALL 列為 disabled；歷史值可供重新輸入／明確勾選套用，但在此之前 MUST NOT 成為候選構件有效高程或恢復正式連接。每筆 summary entry SHALL 恰屬一個 category。

關鍵構件配對 SHALL 維持既有 WCS 工程線路徑、幾何／ambiguity 容差、角色分離、候選不重用與使用者接受。正式線因高程待確認而無法匹配時，SHALL 允許完整原始來源幾何備援：相同完整 normalized handles 集合、來源圖層及有效用途組別，全部同角色 source geometry 一對一通過既有幾何容差，無缺段、額外段或非法幾何；多解仍 SHALL 拒絕。此證明只恢復來源配對，MUST NOT 補零、啟用舊高程／綁定、升級確認或使人工指定關係繞過重驗。

系統 SHALL 沿用 review_state_version 2、schema 4 及既有選用高程 extension，不新增原始來源幾何的持久化格式，不持久化 recovery plan／summary 作為新工程 truth。取消、stale 或 failure SHALL 保留原高程、Project、Review、dirty、cache 與其餘完整狀態。

#### Scenario: Exact Match 搬移來源
- **WHEN** 候選內容相同僅路徑不同
- **THEN** SHALL 只更新來源參照，完整保留可持久化高程且不新增高程 requires_review

#### Scenario: Changed-content 有唯一關鍵構件配對
- **WHEN** 候選內容不同且正式線或完整原始來源幾何配對全部成功
- **THEN** SHALL 保留來源對應，但舊高程須明確重設，關係效果不得因配對成功而恢復

#### Scenario: Subject 已不存在
- **WHEN** 舊 assignment 在候選中無可定位 subject
- **THEN** SHALL 列為 disabled 並保留原因，不依鄰近位置／顯示 ID 搬值；停用歷史本身不阻擋完成，目前構件缺值與其他 gates 仍適用

#### Scenario: Exact Match 不恢復不應保存的高程
- **WHEN** 相同內容 Review member 沒有 replay key 或有 identity 碰撞
- **THEN** SHALL 維持原重設／碰撞 gate，不從 cache 或歷史補值

#### Scenario: 使用者拒絕或 stale recovery
- **WHEN** 使用者拒絕或接受前來源／paused state 已改變
- **THEN** SHALL 保留原完整狀態，候選值不得部分提交

### Requirement: 切割紀錄必須隨相同內容來源完整保留

Exact Match Relink SHALL 僅更新來源參照，完整保留切割順序、父子身分、父段輸入及子段自有設定，不執行切割、recognition 或使確認失效。隨後恢復 live Review 時，same-fingerprint cache 與 disk rebuild SHALL 依相同安全規則重播來源人工基準及切割，產生等價子段、設定、關係及取消順序。失敗 MUST 可診斷且保留可處理紀錄，不因續作靜默回到未切割狀態。

#### Scenario: 改路徑但內容相同

- **WHEN** 有三段切割的 paused Review 以 Exact Match 連到另一個路徑
- **THEN** Relink SHALL 原樣保留切割資料且不增加採用確認；live Resume 後仍可逐次取消

#### Scenario: 無 cache 恢復

- **WHEN** 相同內容來源沒有可用記憶 cache，必須重新辨識及 replay
- **THEN** SHALL 還原同一父子身分與所有有效自有設定，不依重新分配的 display IDs 猜測

### Requirement: 切割來源恢復必須配對原來源並隔離跨內容意圖

有切割紀錄的 changed-content compatibility matching SHALL 以其保存的原來源辨識證據作為 Waler critical subject，不得要求多個人工子段各自占用同一個候選原來源，亦不得把人工切點視為原 DXF 缺件。原來源對候選的唯一性、geometry／source evidence priority 與候選不重用規則維持；其他真實 Waler／Strut／Brace 仍逐支通過原 critical gate。

即使原來源唯一對應，來源 fingerprint 不同時，舊切割 SHALL 不自動作用於候選。相同角色與 exact 原來源 subject 仍可處理者，切割意圖 SHALL 分類為 `requires_review`；exact subject 不存在、role 改變或只能 geometry rebind 者 SHALL 為 `disabled`。候選正式集合使用候選自己的未套用舊切割結果；舊子段人工正式線、設定、高程、確認、連接及雙路效果不得轉移至候選 root 或其他新子段。

保留的舊紀錄 SHALL 可檢視原因並依切割取消順序移除，不授予目前工程權限；要在新內容切割 SHALL 由使用者重新輸入距離並通過目前全部檢查。Recovery summary 各 entry 仍互斥且 counts 由 entries 推導，取消／拒絕 recovery 保留原 paused Review。

#### Scenario: 人工三段不是三個原始 critical sources

- **WHEN** 舊 Waler 來源曾切成三段，而候選仍只有該來源的一支辨識圍令
- **THEN** SHALL 對原來源執行一次唯一配對，不因三段競爭同一 candidate 而錯判來源缺失
- **AND** 舊切割是否可生效 SHALL 另依 fingerprint 規則判斷

#### Scenario: 相同 exact subject 但內容不同

- **WHEN** 候選保留相同 Waler 原來源 identity，但 fingerprint 不同
- **THEN** SHALL 保留候選自己的工程結果，舊切割列 requires_review 而不套用；舊子段設定／高程／確認不得灌入候選 root

#### Scenario: 原來源只能幾何重配

- **WHEN** 原來源 critical gate 可唯一 geometry match，但 source identity 已改變
- **THEN** SHALL 不轉移舊切割，將其列 disabled，不由相似座標或 ID 還原子段

#### Scenario: 原來源本身配對歧義

- **WHEN** 原來源在候選中仍有多個同 evidence priority 合格對象，不能唯一配對
- **THEN** MUST 沿既有 critical gate 回報 INCOMPATIBLE_SOURCE，不能藉切割血緣放寬唯一性

### Requirement: CAD來源工程線decision必須保存為canonical intent

系統 SHALL 將Waler、Strut與Brace成功採用的source engineering-line decision保存為一個canonical manual intent。每筆decision SHALL 包含role、canonical exact source handles、明確的adopted intent、geometry selection source及合法WCS endpoints。

Canonical intent只代表使用者已採用該來源工程線，MUST NOT 由live `selection_source`、formal connection、diagnostics、member display ID或其他derived state反推。Brace即使因current terminal ambiguity維持unresolved，decision仍 SHALL 保存。

Member display ID MAY 作為說明文字，但 MUST NOT 作為hydrate、replay、relink或recovery authority。Derived Waler pair、associations、diagnostics、Candidate Points與`can_import` MUST NOT 持久化為decision的一部分。

#### Scenario: Source-created Strut保存exact source與WCS線
- **WHEN** 使用者成功採用一個Strut source的CAD工程線並暫停Review
- **THEN** saved Review state SHALL 保存Strut role、完整exact source、canonical adopted intent及WCS endpoints
- **AND** MUST NOT 保存old connections或member ID作replay authority

#### Scenario: Unresolved Brace仍保存adoption
- **WHEN** 使用者採用Brace CAD軸線，但current rebuild因一端ambiguous而使Brace unresolved
- **THEN** saved Review state SHALL 保留canonical adoption intent與WCS軸線
- **AND** MUST NOT 因formal pair不存在而遺失decision

### Requirement: Canonical row必須嚴格驗證並正規化legacy Waler

Canonical adopted欄位 SHALL 只接受明確boolean。`true`只有在role為Waler、Strut或Brace、exact source非空、geometry selection source合法且兩個WCS endpoints完整有效時才可產生authority。錯誤型別、缺source、缺endpoint或unknown role MUST NOT 以truthiness或fallback產生decision。

Legacy Waler row只有在canonical欄位缺少、role為Waler、`waler_engineering_line_formalized == true`且WCS geometry合法時，才 SHALL 正規化為同一canonical intent。Canonical與legacy同時存在且語意一致時只可產生一筆decision；語意衝突時row MUST 視為無效，不得選winner。Legacy flag出現在非Waler MUST NOT 產生authority。

沒有canonical intent的既有generic manual geometry SHALL 維持existing-member replay，MUST NOT 自動升級為missing-member source-create decision。

#### Scenario: Legacy Waler true轉成canonical decision
- **WHEN** 舊saved row具有Waler role、exact source、合法WCS endpoints及`waler_engineering_line_formalized == true`
- **THEN** 新版本 SHALL hydrate為一筆canonical Waler adoption intent
- **AND** replay MUST NOT 建立第二支Waler

#### Scenario: Canonical與legacy衝突
- **WHEN** 同一row的canonical adopted值與legacy Waler formalized值衝突
- **THEN** 系統 MUST 將該row視為無效或requires-review
- **AND** MUST NOT 選擇其中一個欄位自動套用

#### Scenario: 非Waler legacy flag不產生authority
- **WHEN** Strut或Brace row帶有`waler_engineering_line_formalized == true`但沒有合法canonical intent
- **THEN** 系統 MUST NOT 將它解讀成source-create decision

### Requirement: Same-fingerprint與EXACT_MATCH依current exact source重建

Same-fingerprint Resume與`EXACT_MATCH` Relink SHALL 以saved role＋exact source尋找current subject，重新解析occupancy，建立或更新一支member，再使用saved WCS line走與interactive repair相同的full rebuild。

Replay MUST NOT 要求automatic recognition先建立member，也 MUST NOT 恢復old member ID、old Waler IDs、old terminal verdict、old associations或old diagnostics。Current validation產生的blocking errors SHALL 留在Recovered Review，並決定目前`can_import`。

#### Scenario: Same-fingerprint恢復source-created Strut
- **WHEN** paused Review以相同source fingerprint恢復，且saved Strut exact source仍存在且無衝突occupancy
- **THEN** 系統 SHALL 從canonical decision建立一支Strut並replay WCS軸線
- **AND** SHALL 以current members重算connections與diagnostics

#### Scenario: EXACT_MATCH恢復unresolved Brace
- **WHEN** paused Review進行`EXACT_MATCH` Relink且Brace exact source仍存在
- **THEN** 系統 SHALL 恢復manual axis與Brace Review member
- **AND** current ambiguity或missing connection blockers SHALL 重新顯示
- **AND** 系統 MUST NOT 猜測formal Waler pair

#### Scenario: Replay後display ID可以改變
- **WHEN** current member配置順序與saved Review不同
- **THEN** replay MAY 為相同exact source配置不同display ID
- **AND** canonical decision與derived relations SHALL 依current member重建，不得因ID改變失敗

### Requirement: Changed-content不得自動轉移authority

Changed-content compatible recovery MUST NOT 自動套用saved CAD線。只有相同role與完整exact source仍存在且沒有occupancy conflict時，decision SHALL 分類為`requires_review`；source缺失、role改變、partial overlap、多owner或其他不可處理情況 SHALL 分類為`disabled`。

Display ID相同、geometry相近或critical-member matching MUST NOT 單獨授權轉移source engineering-line authority。Requires-review與disabled decision都不得在使用者重新採用前修改current member geometry。

#### Scenario: Changed-content仍有同role exact source
- **WHEN** source fingerprint改變，但saved Strut的同role exact source仍完整存在且無衝突
- **THEN** decision SHALL 列為`requires_review`
- **AND** MUST NOT 自動套用舊WCS軸線

#### Scenario: Changed-content只有相同display ID
- **WHEN** current Brace具有與saved member相同display ID但exact source不同
- **THEN** decision SHALL 列為`disabled`
- **AND** MUST NOT 轉移manual axis authority

### Requirement: 排除與復原保存decision而非derived result

排除已採用CAD線的source時，系統 SHALL 保存canonical decision於exclusion record或等價durable Review state，並從active Review移除該source的decision、member與downstream effects。Runtime request、CAD event、draft、generation、staged plan與member ID MUST NOT 保存。

使用者復原source後，系統 SHALL 以保存decision重新解析current role、exact source與occupancy，再走同一source-create／update及full-rebuild流程。Restore MUST NOT 直接恢復old connection、association、diagnostic或confirmation。

#### Scenario: Exclude與restore source-created Brace
- **WHEN** 使用者排除一個source-created Brace後再復原
- **THEN** exclusion期間active member與其downstream effects SHALL 消失
- **AND** restore SHALL replay同一WCS軸線並以current Walers重算

#### Scenario: Excluded source不可直接指定
- **WHEN** source仍處於excluded狀態
- **THEN** 系統 MUST 禁止啟動新的source repair request
- **AND** 使用者 SHALL 先復原source

### Requirement: Review與Project版本維持既有值

Canonical intent SHALL 作為既有`manual_overrides` optional row的新增欄位承載。Project schema SHALL 維持6，Review state version SHALL 維持2；本change MUST NOT 修改正式Project rows、Project conversion或Solver persistence。

新版本 MUST 能讀取沒有canonical欄位的舊Review state及合法legacy Waler資料。舊版本對新欄位的forward preservation不在相容保證範圍；系統不需要為此提升Project或Review版本。

Capture、serialize、hydrate、replay或recovery任一步驟失敗時，系統 MUST 保持原paused／recovery transaction零副作用，不得留下partial member、relationships、diagnostic suppression或confirmation變更。

#### Scenario: 新版本讀取舊Review state
- **WHEN** saved Review state version為2且manual override沒有canonical adopted欄位
- **THEN** 新版本 SHALL 依既有generic或legacy Waler規則讀取
- **AND** MUST NOT 要求Project schema migration

#### Scenario: 新decision保存版本不變
- **WHEN** Review保存Waler、Strut或Brace canonical source decision
- **THEN** Project schema SHALL 保持6且Review state version SHALL 保持2
- **AND** canonical intent SHALL 完整serialize／hydrate／replay

### Requirement: 相同來源重開必須保留暫存成果與人工工程線

暫停時保留在記憶體中的辨識成果，SHALL 帶有一個成果適用條件的摘要。摘要 SHALL 只由存檔後重開會讀回的內容計算，暫停端與重開端 SHALL 使用相同的正規化內容。成果適用條件包括：
- 高程；
- 人工修改；
- 排除來源；
- 設計設定；
- 確認紀錄；
- 不依賴高程的來源清單。

來源、用途分類與上述條件都沒有改變時，重開 SHALL 沿用暫存成果，不重新辨識。任何一項條件實際改變時，系統 SHALL 捨棄暫存成果並重新辨識。摘要 MUST NOT 寫入存檔。

暫存成果不論來自第一次辨識，或來自排除、還原來源、修改高程等會整張重新辨識的套用，只要與重新辨識所得的結果相同，SHALL 帶有相同的成果版本標記，重開時依上述條件沿用。成果版本標記只能在成果確實等同重新辨識結果時設定；無法確認時 SHALL 不設定，重開時重新辨識。

人工工程線重播 SHALL 只在存檔來源的每一個圖元代碼都存在於目前圖面時建立或更新構件。存檔來源含目前圖面沒有的代碼時，該人工修改 SHALL 列為待確認，MUST NOT 建立構件，也 MUST NOT 把不存在的代碼寫入構件來源。

使用者套用 CAD 人工工程線後，保存的人工修改 SHALL 記錄使用者指定的兩個端點。斜撐因連接圍令而延伸的端點屬於重算結果，MUST NOT 取代使用者指定的端點被保存。

#### Scenario: 辨識後立即暫停再重開

- **WHEN** 含角撐的圖辨識完成後暫停，重開時來源、用途分類、高程與人工修改都沒有改變
- **THEN** 系統 SHALL 沿用暫存成果，畫面 SHALL 顯示與暫停前相同的構件

#### Scenario: 暫停後條件改變

- **WHEN** 暫停後存檔中的高程、人工修改、排除來源或設計設定與暫存成果計算時不同
- **THEN** 系統 SHALL 捨棄暫存成果並重新辨識

#### Scenario: 人工圍令工程線的來源含不存在的代碼

- **WHEN** 存檔的人工圍令工程線來源為一個存在的 LINE 加上一個目前圖面沒有的代碼
- **THEN** 重播 SHALL 不建立圍令，並將該人工修改列為待確認

#### Scenario: 舊存檔的人工圍令正式化

- **WHEN** 舊存檔的人工圍令只記錄舊欄位「已正式化」，且來源與兩個端點有效
- **THEN** 讀檔 SHALL 依「Canonical row必須嚴格驗證並正規化legacy Waler」轉為相同的採用決策，重播 SHALL 建立人工正式圍令

#### Scenario: CAD 人工工程線存檔後重開

- **WHEN** 使用者對支撐或圍令套用 CAD 人工工程線，存檔後重開或重新辨識
- **THEN** 構件 SHALL 位於使用者指定的端點，MUST NOT 退回原本自動辨識的線

#### Scenario: 斜撐延伸後存檔

- **WHEN** 使用者對斜撐套用 CAD 線，斜撐連接圍令後端點被延伸
- **THEN** 保存的人工修改 SHALL 是使用者指定的端點，而不是延伸後的端點

#### Scenario: 排除來源後暫停再重開

- **WHEN** 設計模式下排除來源並提交成功後暫停，重開時來源、用途分類、高程、人工修改、排除來源與設計設定都沒有改變
- **THEN** 系統 SHALL 沿用暫存成果，不重新辨識
- **AND** 畫面上的構件、材料來源標記、問題清單與確認狀態 SHALL 與暫停前相同

#### Scenario: 修改高程後暫停再重開

- **WHEN** 修改高程並提交成功後暫停，重開時上述條件都沒有改變
- **THEN** 系統 SHALL 沿用暫存成果，且結果 SHALL 與重新辨識相同

#### Scenario: 暫存成果版本不符

- **WHEN** 暫存成果沒有目前版本的成果版本標記，例如由舊版程式產生
- **THEN** 系統 SHALL 捨棄暫存成果並重新辨識
