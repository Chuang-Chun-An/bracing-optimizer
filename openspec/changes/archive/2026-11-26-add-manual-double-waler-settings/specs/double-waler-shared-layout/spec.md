# 圍令管理流程更新

## 閱讀導航

- **P0 現在必讀**：以下兩個 MODIFIED Requirements，取代原圍令頁只有解除且不提供人工新增的限制。
- **P1 實作前閱讀**：[完整設定規格](../dxf-double-waler-settings/spec.md) 的人工新增、占用與交易；主規格「後期驗證」「連接資格」。
- **P2 需要時再讀**：主規格共同排列、成果與材料計數，本次不變；Solver tuning 可先跳過。

## MODIFIED Requirements

### Requirement: DXF 設定須以支撐與圍令雙頁籤管理

原「雙路支撐」按鈕及設定視窗 SHALL 使用「雙路支撐／雙圍令」入口，提供「支撐」「圍令」兩頁籤。支撐頁 SHALL 保留目前四欄清單、人工新增／移除、排除、自動唯一性、占用、失效恢復及草稿契約；不得把圍令條件套到支撐。

圍令頁 SHALL 顯示第一圍令、第二圍令、來源及狀態，提供「人工新增」「移除人工配對／排除自動配對」「詳細資訊」，遵循 `dxf-double-waler-settings` 的新增、來源占用與人工重建契約。人工新增可選兩支原本未自動配對的既有圍令，不建立新構件。幾何／人工設定存在與可求解狀態 SHALL 分開呈現，規格不一致不在該階段強制修正；關係失效仍可查明原因。兩頁籤 SHALL 共用一個 staged settings transaction，切頁不提交，套用前重驗 revision／fingerprint／來源與完整草稿，兩頁一起成功才一次提交。取消／X／Escape 丟棄本視窗草稿、不回滾期間其他正式變更。

圍令人工新增 SHALL 統一採安全意圖可保存的契約：A 來源、B 占用／組合安全不成立時拒絕；僅 C 長差、高程、平行／方向、材料等共同資格問題時 SHALL 允許新增與套用，明示已設定但共同配置待驗證。不得把既有共同計算 Hard Constraints 自動升成首次新增 UI gate；既有支撐較嚴的新增／單端占用契約不變。保留失效意圖不授予工程線或連接，正式匯入及計算入口維持原 gate。

#### Scenario: 切頁保留未套用變更

- **WHEN** 支撐頁已改草稿，再切到圍令頁新增、移除或排除配對
- **THEN** 兩頁變更 SHALL 均留在草稿，live Review 不變；套用時一次提交

#### Scenario: 任一頁失敗

- **WHEN** 套用時任一頁來源 stale 或重建失敗
- **THEN** 兩頁 SHALL 均不提交，原 Review、確認、Project 與 dirty 保留

#### Scenario: 自動與人工有不同移除標籤

- **WHEN** 選取圍令頁自動列或人工列
- **THEN** 操作 SHALL 分別顯示「排除自動配對」或「移除人工配對」，可展開詳細資訊，排除後可透過人工新增同組重建

#### Scenario: 只含共同資格問題仍可保存意圖

- **WHEN** 兩支來源、安全工程線及占用成立，只有長差／高程／方向等 C 問題
- **THEN** SHALL 允許兩頁草稿一次套用並標待驗證，不修改原值或繞過正式匯入／共同計算 gate

### Requirement: 解除只移除共用關係並重驗衍生權限

解除 SHALL 清除兩支對應分組及共同配置強制關係，保留兩個已證明的構件、來源幾何、各自材料及歷史，不立即自動恢復同一來源配對。已有獨立權限的工程線及連接 SHALL 保留；借用配對才成立的 face／配置軸 SHALL 從目前來源與獨立關係重驗，必要時回報待處理，不能保證無連接者解除後仍可獨立正式化。

若 Main 只編輯一支組號，SHALL 依逐筆編輯契約留待全案檢查，不默改另一支。DXF 頁籤的移除人工設定／排除自動設定 SHALL 以兩支為同一次操作，依 `dxf-double-waler-settings` 保存普通自動排除意圖，並允許人工新增同組重建；原同源兩子構件只能按目前可驗證證據恢復既有配對衍生權限，不把跨來源人工設定當成自動幾何證據。解除或失效不得刪除原成果，組合標待驗證，新的獨立計算再依個別資格。

原同源借權 SHALL 精確綁定原 assembly、兩 child subjects、原 face／axis／evidence type、目前 configured pair、source fingerprint、exclusion／manual 狀態及目前 result／revision／operation context。解除或改配 SHALL 撤銷舊 pair grant；不能只因相同 root、曾配過、metadata 或舊 authority 保留權限。unresolved_reference、changed-content requires_review 及 quarantine SHALL 無占用或新借權；完整綁定失效意圖仍占用兩支並依完整 proof 重新評估獨立／衍生工程線。

#### Scenario: 自動關係被解除

- **WHEN** 使用者在圍令頁排除並套用自動配對
- **THEN** 兩支 SHALL 保留，兩支分組清空，相同來源重建不立即配回，借用權限重新驗證

#### Scenario: 解除不等於刪除實體

- **WHEN** 兩支已有配置歷史後解除
- **THEN** 系統 SHALL 保留兩份歷史及來源，不合併成一支或刪除沒有連接者

#### Scenario: 明確人工重建可重新取得原組權限

- **WHEN** 原自動同源組已排除，使用者人工新增同一組且目前 A／B 安全條件與來源權限證明通過
- **AND** 原 assembly、兩 child、目前 configured pair 與完整 operation proof 相符
- **THEN** SHALL 建立人工設定並重驗原組允許的衍生權限，不自動復活自動設定或複製真實連接

#### Scenario: 移除後改配第三支不沿用舊授權

- **WHEN** W1/W2 人工恢復後移除，再新增 W1/W3
- **THEN** SHALL 撤銷 W2 相關配對衍生權限；兩支各有獨立合法工程線才可建立新意圖，不能把 W2 的 face／axis／連接轉給 W3
