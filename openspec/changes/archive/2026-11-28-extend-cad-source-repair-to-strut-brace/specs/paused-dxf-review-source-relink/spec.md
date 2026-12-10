# paused-dxf-review-source-relink Spec Delta

## 閱讀導航

- **現在必讀**：「CAD來源工程線decision必須保存為canonical intent」、「Same-fingerprint與EXACT_MATCH依current source重建」、「版本維持不變」。
- **條件式閱讀**：處理changed-content時讀「Changed-content不得自動轉移authority」；處理source exclusion時讀「排除與復原保存decision而非derived result」。
- **可以先跳過**：legacy Waler normalization scenarios可在parser／migration實作時閱讀；Project conversion、Solver persistence與completed Project relink不在本delta。

## ADDED Requirements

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
