# dxf-double-support-recognition Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

### Requirement: Review 必須呈現狀態、原因與操作限制

入口 SHALL 為「雙路支撐／雙圍令」，同視窗分「支撐」「圍令」。以下支撐四欄、人工新增／移除、占用與失效契約 SHALL 在支撐頁保持；兩頁共用一次草稿套用／取消，切頁不提交，圍令條件不混入支撐 graph。

「雙路支撐設定」SHALL 表示已確定／已設定關係：當前唯一成立的自動 pair、已建立人工 pair，以及本規格允許保留的暫時失效人工定義。正式清單 SHALL 固定為「第一支撐」「第二支撐」「來源」「狀態」四欄；來源為自動／人工，已生效列狀態「有效」，新人工草稿為「待套用」，已保存失效人工為「失效：原因」。不得提供採用 checkbox、Space 切換接受、未採用人工模式或 candidate acceptance workflow。

自動 unresolved／pending／incompatible／ambiguous 關係 MUST NOT 以正式設定 row 呈現；diagnostics／ProblemRecords／ReviewItems／詳細問題資訊 SHALL 保留可追查原因。選取已設定列的詳細資訊 SHALL 可顯示 spacing、angle、overlap、長差、canonical Waler pair、高程、來源及 reminders；失效原因 SHALL 直接可見，不只藏在收合內容；不可量測值不得填零。

視窗 SHALL 提供人工新增、人工列的「移除人工配對」、套用與取消。沿既有明確 auto rejection 能力，選取自動列 SHALL 提供「排除自動配對」明確命令，可使用來源對應的同一操作位置；不得以此重新引入候選接受清單。已被拒絕的合法 pair 日後 SHALL 由人工新增重建、來源人工，不提供隱藏接受／恢復自動命令。配對專用預覽、定位與圖面選取不在此視窗新增。

Presentation SHALL 只顯示 Workflow 提供的 assessment／狀態，MUST NOT 自行計算工程資格。單純選列、搜尋或展開詳細資訊不得修改設定或正式 Review state。

#### Scenario: 清單內沒有 pending candidate

- **WHEN** automatic recognition 只有 pending_waler／incompatible／ambiguous relationship
- **THEN** 該 relationship MUST NOT 成為正式設定 row
- **AND** 問題仍 SHALL 可由 diagnostics／Review problem 查詢

#### Scenario: 四欄正式設定管理

- **WHEN** 設定包含有效 auto、有效 manual 及失效 manual
- **THEN** SHALL 以四欄顯示已設定關係、來源及狀態，沒有採用欄或未採用列
- **AND** 自動排除／人工移除 SHALL 以明確來源命令處理，不透過接受切換

#### Scenario: Presentation 不建立第二套資格判斷

- **WHEN** 選取列、展開／收合詳細資訊或顯示更新原因
- **THEN** SHALL 使用 canonical projection，不從文字／畫布距離／顯示順序推導資格或變更 Review revision

#### Scenario: S19 與 S36 類型的暫定候選可見

- **WHEN** S19／S36 類型 pair 通過幾何門檻，但上下端重疊 Waler identities 尚未唯一
- **THEN** SHALL 在 diagnostics／Review problems 提供可見中文警告與端點詳細原因
- **AND** MUST NOT 在正式設定清單建立該候選列或提供接受操作

#### Scenario: 正式候選維持既有操作

- **WHEN** 依當前規則已唯一成立的正式自動設定需要使用者拒絕
- **THEN** SHALL 保留原拒絕能力，但改以「排除自動配對」明確命令納入外層草稿並套用
- **AND** 不保留候選接受／拒絕切換；移除後要恢復同組 SHALL 使用已確認的人工新增流程

#### Scenario: 雙圍令限定行為
- **WHEN** 支撐頁已有新增草稿後切圍令頁
- **THEN** 支撐草稿 SHALL 保留且不提交，取消整窗丟棄兩頁草稿
