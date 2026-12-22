# dxf-review-engineering-data-presentation Specification

## 閱讀導航

### P0 現在必讀

- 「雙圍令關聯錯誤須投影至兩支成員」：區分直接錯誤、伙伴連動錯誤與仍保留的雙圍令身分；先讀正常 Y05 與 W7 受控錯誤情境。
- 「診斷說明必須保留判讀所需資訊」與「顯示補強不得改變診斷 identity 與 ownership」：定義診斷顯示的資訊下限與安全邊界。
- 「所有診斷入口必須使用一致的中文語意」：定義清單、明細、警告與總覽的共同顯示語意。

### P1 實作前／條件式閱讀

- 修改圍令工程資料時，閱讀「圍令工程資料必須保留唯讀圖面寬度」「圍令幾何修改控制必須與工程資料分離」，維持唯讀與修改工具的責任分離。
- 修改雙圍令權限或關係時，閱讀 `dxf-double-waler-settings`「完整原同源雙圍令不得因連接側問題失去身分與工程線」及「配對衍生權限須綁定完整來源及目前操作」。
- 修改診斷幾何投影時，閱讀「顯示重算必須重用既有 helper 且只產生投影」。
- 修改 Corner Brace 診斷時，閱讀「角撐診斷必須區分可採取不同動作的原因」及「角撐前段停止必須顯示原因與量測」。
- 修改診斷 catalog 時，閱讀「診斷 catalog 必須維持既有 90-code 完整性」。
- 修改右側工程資料時，閱讀「斜撐與角撐寬度顯示」、「圍令工程資料須顯示直接連接構件」及其資料 contract。
- 修改圍令外框錯誤（`WALER_ENVELOPE_AMBIGUOUS`、`WALER_ENVELOPE_UNRESOLVED`）文字時，閱讀「圍令來源可拆成多支完整圍令時說明須指出來源」。
- 修正斷點顯示時，現在必讀「匯入支撐的空白斷點須使用中文摘要」；實作前閱讀 `support-required-joints/spec.md` 的「主畫面每支支撐可設定三組斷點」。其他診斷與構件顯示規則需要時再讀，可先跳過。

### P2 需要時再讀／可先跳過

- 不處理診斷時，可先跳過診斷 formatter、量測單位與 catalog requirements。
- 不修改右側工程資料時，可先跳過寬度及圍令直接連接 requirements。
- 本 capability 不重新定義辨識、候選選擇、修補、Solver 或 Project persistence 規則。

## Purpose

定義 DXF Review 右側工程資料對斜撐與角撐寬度的可見呈現，使使用者可在工程資料區直接檢核可靠尺寸，同時避免把未知寬度顯示成真實工程數值。

## Requirements

### Requirement: 匯入支撐的空白斷點須使用中文摘要

DXF Review 右側工程資料中的「斷點設定」在三槽皆為空白位置且側別不限時 SHALL 顯示「未設定斷點」，MUST NOT 直接顯示內部 JSON。此顯示 MUST NOT 改變 Project row、斷點資料格式或匯入預設值；斷點仍由使用者於匯入後在主畫面設定。

#### Scenario: DXF 匯入的預設斷點

- **WHEN** 使用者選取 DXF 匯入的支撐，其三槽斷點皆為 `position: null`、`jack_side: any`
- **THEN** 右側工程資料 SHALL 顯示「斷點設定：未設定斷點」
- **AND** 顯示前後的支撐及 Project row SHALL 相同

### Requirement: 問題說明須使用可在清單定位的代號

DXF Review 的全體問題清單與選取項目的「問題／處理建議」明細 SHALL 使用同一份問題說明投影。替換候選 MUST 限於該則 `ValidationMessage.source_handles` 或同一訊息明確保存的 structured competing identities；系統 MUST NOT 以整個 result 的 ownership index 對 description 全文搜尋。當候選 DXF source 已由目前 Review result 唯一或明確地擁有於一個以上正式 members 時，畫面 SHALL 以 `正式 ID（來源 handle）` 顯示；使用者 MUST 能以括號外的正式 ID 在目前清單找到對應項目，並可由括號內 handle 追溯來源。

當一個 source handle 同時由多個正式 members 擁有時，系統 SHALL 顯示所有對應 member IDs、去除重複、依左側清單相同的自然排序輸出，並固定以 `／` 分隔；例如 `W2` MUST 排在 `W10` 之前。系統 MUST NOT 依 collection order、目前選取、first match 或任意 winner 只顯示其中一個。當多個候選 source handles 屬於同一正式 member 時，說明 SHALL 只顯示一次 member ID，並在同一組括號內列出相關 handles。

若候選 source 尚未形成任何正式 member 或目前已排除，系統 SHALL 只保留 source handle，使其可對應左側既有的 `待修-<handle>` 或 `已排除-<handle>` 項目；系統 MUST NOT 為此建立虛構正式 member ID。文字中看似 handle 但未列於該訊息 structured fields 的 token SHALL 保留原文。即使 token 同時是結構化候選，若其緊接 `mm`、`°`、`%` 單位，或是小數、座標的一部分，系統 MUST 將該次出現視為工程數值而不得替換。此 Requirement 是 Presentation-facing diagnostic projection，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: Y29 重疊問題顯示正式 ID 與來源 handle

- **WHEN** Y29 的正式 Waler `W6` 與 `W12` 發生 overlap 或 blocking competition
- **AND** 其底層來源分別包含 `232` 與 `4E4`
- **THEN** Review 問題說明 SHALL 以 `W6（232）` 與 `W12（4E4）` 指出兩支競爭圍令
- **AND** 使用者 SHALL 能在左側清單直接找到 `W6` 與 `W12`
- **AND** 問題說明 MUST NOT 只以 `232` 與 `4E4` 代表這兩支已辨識圍令

#### Scenario: 其他診斷引用已辨識構件來源

- **WHEN** overlap 以外的 Review 診斷文字引用目前已屬於正式 Waler、Strut、Brace、Column、Beam 或 CornerBrace 的 source handle
- **AND** 該 handle 已列於此訊息的 structured fields
- **THEN** 問題說明 SHALL 顯示 `正式 ID（來源 handle）`
- **AND** 相同顯示規則 SHALL 同時適用於全體問題清單與選取項目的問題明細

#### Scenario: 未解析來源維持可對應待修項目

- **WHEN** 問題引用 source handle `FB7`
- **AND** 目前 Review result 沒有任何正式 member 擁有 `FB7`
- **AND** 來源 `FB7` 尚未排除
- **THEN** 問題說明 SHALL 保留 `FB7`
- **AND** 左側清單 SHALL 維持可由該 handle 對應的 `待修-FB7` 項目
- **AND** 系統 MUST NOT 為 `FB7` 猜測或建立正式 member ID

#### Scenario: 同一來源由多個正式構件擁有

- **WHEN** 問題引用的同一 source handle 由兩個以上正式 members 擁有
- **AND** 對應 members 為 `W10` 與 `W2`
- **THEN** 問題說明 SHALL 依自然排序顯示 `W2（<handle>）／W10（<handle>）`
- **AND** 輸入 member collection order 改變後 SHALL 產生相同顯示順序
- **AND** 系統 MUST NOT 自動挑選其中一個 member 作為唯一對象

#### Scenario: 同一正式構件具有多個來源圖元

- **WHEN** 問題文字引用的兩個以上 source handles 都屬於同一正式 member
- **THEN** 問題說明 SHALL 只顯示一次正式 member ID，並在同一組括號內列出相關 handles
- **AND** MUST NOT 因來源圖元數量而重複顯示相同 member ID 或建立多個構件標籤

#### Scenario: 結構化 handle 與相同量測值同時出現

- **WHEN** `232` 已列於該則 `ValidationMessage` structured fields
- **AND** 同一問題文字分別以來源 handle 與量測值 `232 mm` 出現 `232`
- **THEN** 系統 SHALL 只把來源 handle 顯示為 `W6（232）`
- **AND** 量測值 SHALL 維持 `232 mm`

#### Scenario: 文字 handle 未列於結構化欄位

- **WHEN** 問題文字包含一個看似 source handle 的 token
- **AND** 該 token 未列於該則 `ValidationMessage.source_handles` 或 structured competing identities
- **THEN** 系統 SHALL 保留該 token 原文
- **AND** MUST NOT 因目前 result 中存在同 handle owner 而替換它

#### Scenario: 已排除來源維持 handle

- **WHEN** 問題引用已排除來源 `FB7`
- **AND** 目前沒有正式 member 擁有 `FB7`
- **THEN** 問題說明 SHALL 維持只顯示 `FB7`
- **AND** 該 handle SHALL 可對應左側既有 `已排除-FB7`

### Requirement: 顯示代號不得取代診斷 identity

清單代號轉換 MUST 只改變使用者可見的問題說明。系統 SHALL 保留原始 validation severity、code、source handles、member IDs、role、blocking truth 與目前 Review result；MUST NOT 以顯示文字反向建立或修改 recognition、terminal、contact-face、overlap、selection、source exclusion、rebuild 或 persistence identity。

顯示投影 MUST 由目前 Review result 的正式 member IDs 與 source ownership 唯讀建立。若找不到可靠 owner，系統 SHALL 保留原始文字中的 source handle，而不是猜測鄰近構件、沿用舊 result 的 ID 或讓問題消失。

#### Scenario: 顯示轉換不修改診斷資料

- **WHEN** 問題說明把正式來源 `232`、`4E4` 顯示為 `W6（232）`、`W12（4E4）`
- **THEN** 對應 validation message 與 problem record 的 severity、code、role、source handles、member IDs 及 blocking 結果 SHALL 維持原值
- **AND** source selection、排除、還原與 rebuild SHALL 繼續使用既有 structured identity

#### Scenario: 找不到正式 owner 時安全保留來源

- **WHEN** 問題文字包含 source handle，但目前 Review result 無法將其對應到任何正式 member
- **THEN** 系統 SHALL 保留該 source handle
- **AND** MUST NOT 使用 proximity、名稱格式、collection index、舊 Review state 或字串相似度猜測正式 member ID

### Requirement: 斜撐與角撐寬度顯示

當使用者在 DXF Review 選取正式斜撐或正式角撐時，系統 SHALL 在右側「工程資料」區顯示「構件寬度（mm）」欄位。若該構件具有有限且大於 `0` 的可靠來源寬度，系統 MUST 使用該既有寬度並固定顯示至小數第 3 位；若寬度缺失、非有限或 `<= 0`，系統 SHALL 顯示「—」，且 MUST NOT 猜測、繼承或顯示為 `0.000`。

此 Requirement 是 Presentation 行為，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 顯示斜撐可靠寬度

- **WHEN** 使用者選取來源寬度為 `350.0` mm 的正式斜撐
- **THEN** 右側工程資料 SHALL 顯示「構件寬度（mm）：350.000」

#### Scenario: 顯示角撐可靠寬度

- **WHEN** 使用者選取來源寬度為 `300.0` mm 的正式角撐
- **THEN** 右側工程資料 SHALL 顯示「構件寬度（mm）：300.000」

#### Scenario: 未知寬度不產生工程數值

- **WHEN** 使用者選取來源寬度缺失、非有限或 `<= 0` 的正式斜撐或角撐
- **THEN** 右側工程資料 SHALL 在「構件寬度（mm）」顯示「—」
- **AND** 系統 MUST NOT 顯示 `0.000`、從其他構件繼承寬度或推定替代值

#### Scenario: 其他構件維持既有工程資料

- **WHEN** 使用者選取非斜撐且非角撐的構件
- **THEN** 本 change SHALL NOT 因該選取而新增「構件寬度（mm）」工程資料列
- **AND** 其既有工程資料顯示 SHALL 維持不變

### Requirement: 顯示不得改變工程資料 contract

寬度顯示 MUST 只讀取 DXF member 已保存的可靠來源寬度。系統 MUST NOT 為此顯示新增或修改 Project row、Project schema、序列化資料、匯出欄位、Solver input、材料規格、辨識結果、構件幾何或角撐修補結果；左側構件清單、DXF 預覽與角撐修補預覽 SHALL 維持既有行為。

#### Scenario: 顯示寬度不回寫資料

- **WHEN** 系統建立或刷新斜撐或角撐的右側工程資料
- **THEN** 顯示前後的 member 寬度、Project row、正式幾何與關聯 SHALL 相同
- **AND** 不得產生新的 persistence 或 Solver 欄位

#### Scenario: 人工修補角撐沒有可靠寬度

- **WHEN** 人工修補角撐的既有來源寬度為未知值
- **THEN** 右側工程資料 SHALL 顯示「—」
- **AND** 系統 MUST NOT 因顯示需求而從 reference template 或鄰近構件取得寬度

### Requirement: 圍令工程資料須顯示直接連接構件

當使用者在 DXF Review 選取正式 Waler 時，系統 SHALL 在右側「工程資料」區分別顯示「直接連接支撐」、「直接連接斜撐」與「直接連接角撐」。系統 MUST 使用 formal connection contract 所保存的 Waler member identity，與目前選取正式 Waler 的同類 member identity 比對。直接連接支撐與斜撐 MUST 分別由正式 member 的起點或終點 Waler identity 等於所選正式 Waler member identity 判定。直接連接角撐 MUST 同時具有目前 staged `DXFImportResult` 中的正式 CornerBrace member，以及指向所選正式 Waler member identity 的正式 adopted CornerBrace connection。

若上述 identities 使用相同 identity domain，系統 MUST 使用 exact identity equality；若既有 contract 使用不同 identity domain，系統 MUST 僅使用既有正式 mapping 對應，且 MUST NOT 新增 proximity、source handle 或字串猜測。Treeview item ID、畫面顯示文字、collection index、source handle、entity order與 format 後的 field value 均不得代替正式 Waler member identity。

系統 MUST 對每一類構件 ID 去重，並以不受 member collection order、DXF entity order 或同一構件重複 terminal reference 影響的 deterministic 順序顯示。若某一類沒有正式直接連接，該欄位 SHALL 保留並顯示 `—`。三類欄位 MUST 只在正式 Waler 的工程資料中新增，其他構件 SHALL 維持其既有工程資料內容。

此 Requirement 是 Presentation 行為，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 顯示圍令連接的支撐與斜撐

- **WHEN** 使用者選取正式 Waler `W1`
- **AND** 正式 Strut `S1`、`S2` 的任一 terminal Waler identity 為 `W1`
- **AND** 正式 Brace `B1` 的任一 terminal Waler identity 為 `W1`
- **THEN** 右側工程資料 SHALL 在「直接連接支撐」顯示 `S1` 與 `S2`
- **AND** SHALL 在「直接連接斜撐」顯示 `B1`

#### Scenario: 顯示正式連接的角撐

- **WHEN** 使用者選取正式 Waler `W1`
- **AND** 目前 staged Review result 中存在正式 CornerBrace member `CB1`
- **AND** 同一 result 已有 `CB1` 指向 `W1` 的正式 adopted connection
- **THEN** 右側工程資料 SHALL 在「直接連接角撐」顯示 `CB1`

#### Scenario: 顯示 identity 不得取代正式 Waler identity

- **WHEN** 使用者選取正式 Waler
- **THEN** 系統 SHALL 使用 formal connection contract 的 Waler member identity 反查直接連接構件
- **AND** MUST NOT 使用 Treeview item ID、顯示順序、source handle 或 label 文字推導關聯

#### Scenario: 不同 identity domain 只可使用既有正式 mapping

- **WHEN** formal connection contract 的 Waler identity 與目前選取正式 Waler 的 identity 不屬於相同 domain
- **THEN** 系統 MUST 僅使用既有正式 mapping 建立對應後再判定直接連接
- **AND** MUST NOT 使用 proximity、source handle、collection index、entity order、format 後欄位值或字串猜測建立 mapping

#### Scenario: 未採用的候選關係不顯示

- **WHEN** 一個 Strut、Brace 或 CornerBrace 只是幾何鄰近、相交、候選、ambiguous 或 unresolved，且沒有對所選 Waler 成立正式 connection
- **THEN** 系統 MUST NOT 將該構件列入所選 Waler 的任何直接連接欄位
- **AND** MUST NOT 在 Presentation 以距離、交點、Waler chain、diagnostic message 或候選順序推測關聯

#### Scenario: 沒有正式 CornerBrace member 的 connection 不顯示

- **WHEN** connection record 沒有對應目前 staged result 中的正式 CornerBrace member
- **THEN** 系統 MUST NOT 將該 ID 顯示為直接連接角撐
- **AND** Presentation MUST NOT 自行建立、修復或重新指派 connection

#### Scenario: 非正式 CornerBrace 狀態不顯示

- **WHEN** CornerBrace 只存在 body hypothesis、BodyRelationshipAssessment、unresolved body／relationship、repair candidate、Preview temporary selection 或已排除 member 狀態
- **THEN** 系統 MUST NOT 將該 CornerBrace 顯示為直接連接角撐
- **AND** SHALL 僅在目前 staged result 同時存在正式 CornerBrace member 與正式 adopted connection 後顯示

#### Scenario: 同一構件的重複參照只顯示一次

- **WHEN** 同一正式構件對所選 Waler 出現多個等價 terminal 或 connection reference
- **THEN** 對應直接連接欄位 SHALL 只顯示該構件 ID 一次

#### Scenario: 關聯顯示不受輸入順序影響

- **WHEN** 相同的正式連接集合以不同 member collection order、DXF entity order 或 connection record order 提供
- **THEN** 三類直接連接欄位 SHALL 產生相同文字與 ID 順序

#### Scenario: Rebuild 後 UI identity 改變不影響正式摘要

- **WHEN** Review rebuild 改變 Treeview item ID、顯示 ID 或 member collection order，但正式 Waler members 與 formal connection identities 的關係保持等價
- **THEN** 三類直接連接欄位 SHALL 維持相同正式摘要
- **AND** SHALL NOT 沿用 rebuild 前的 UI identity 或 collection position

#### Scenario: 沒有正式連接時保留空集合欄位

- **WHEN** 所選正式 Waler 沒有任何正式直接連接支撐、斜撐或角撐
- **THEN** 「直接連接支撐」、「直接連接斜撐」與「直接連接角撐」SHALL 全部顯示 `—`
- **AND** 系統 SHALL NOT 省略這三個欄位

#### Scenario: 非圍令構件維持既有工程資料

- **WHEN** 使用者選取 Strut、Brace、CornerBrace、Column、Beam 或其他非 Waler 構件
- **THEN** 本 change SHALL NOT 在其工程資料中新增圍令的三類直接連接欄位
- **AND** 其既有工程資料顯示 SHALL 維持不變

### Requirement: 顯示不得建立第二份關聯資料

圍令直接連接構件顯示 MUST 是目前 DXF Review result 正式關聯的唯讀投影。系統 MUST NOT 為此顯示在 Waler、Project row、Project schema、序列化資料、匯出欄位或 Solver input 中新增反向關聯欄位，亦 MUST NOT 修改 member identity、正式 connection、recognition、validation、Review confirmation 或 repair outcome。Presentation 對不存在正式 member 的 orphan／stale connection 只可過濾，不得自行修復或重新指派。

#### Scenario: 建立或刷新顯示不回寫資料

- **WHEN** 系統建立或刷新正式 Waler 的右側工程資料
- **THEN** 顯示前後的 Waler、Strut、Brace、CornerBrace、正式 connections 與 Project rows SHALL 相同
- **AND** 目前 staged `DXFImportResult` 及其 members／connections SHALL 完全不變
- **AND** 不得產生新的 persistence、export 或 Solver 欄位

#### Scenario: Review 關係變更後重新投影目前結果

- **WHEN** 合法 Review 操作使某個正式 connection 新增、移除或改指向另一支 Waler
- **AND** 工程資料面板依既有 refresh lifecycle 更新
- **THEN** 圍令直接連接欄位 SHALL 反映目前 Review result 的正式關聯
- **AND** SHALL NOT 使用先前顯示所保存的反向清單

### Requirement: Preview 必須區分正式接觸面與 provisional axis

DXF Review Preview SHALL 使用不會被合理誤認為正式 Waler engineering line 的視覺語意呈現 unresolved／ambiguous Waler provisional axis。正式完成 contact-face finalization 的 Waler SHALL 維持正式工程線呈現；未完成者 SHALL 以不同線型、色彩、標記或等價的明確方式顯示 provisional 狀態。Presentation MUST 只消費目前 staged recognition／contact-face state，不得自行推導重疊、關係或接觸面。

Preview 的 viewport、selection、highlight 或重繪 MUST NOT 改變 Waler 的 formal／provisional truth。若某 Waler 沒有正式接觸面，Preview MUST NOT 因其具有 `closed_outline_axis`、selected candidate 或可畫線段而將它渲染成已完成正式辨識。

#### Scenario: W17 與 W20 的 provisional axes 不偽裝為正式線
- **WHEN** Y29 W17 與 W20 因重疊競爭而維持 unresolved contact-face state
- **THEN** Preview SHALL 將兩支 provisional axes 與正式 Waler engineering lines 明確區分
- **AND** MUST NOT 顯示成兩支已成功完成內側接觸面判定的正式線

#### Scenario: 排除來源後更新為正式線
- **WHEN** 排除 W17 或 W20 後，剩餘 Waler 完成 contact-face finalization
- **THEN** Preview SHALL 依目前 staged truth 將剩餘 Waler 顯示為正式 engineering line
- **AND** SHALL 移除該 pair 的 stale provisional／competition 呈現

#### Scenario: 重繪與選取不改變工程 truth
- **WHEN** 使用者縮放、平移、選取 Waler 或觸發 Preview 重繪
- **THEN** formal／provisional 狀態與 staged `DXFImportResult` SHALL 保持不變

### Requirement: Review 必須呈現重疊來源與重建資訊

對重大共線重疊 warning 或 blocking competition error，DXF Review SHALL 讓使用者定位所有參與的 Waler sources，並顯示重疊原因、重疊比例及目前是否阻擋完成。Blocking competition error SHALL 顯示 direct identity provenance 所指向的受影響 terminal 或 contact-face finalization context。Review SHALL 中性說明參與辨識的來源變更後會重新辨識，但 MUST NOT 推薦、暗示或預選應刪除、排除、保留的 Waler winner。

Presentation MUST NOT 建立第二份 overlap qualification、direct identity join、connection 或 contact-face 規則，也不得將 source handle、Treeview item ID、顯示 ID 或 collection index 當成正式 identity。顯示內容 SHALL 由目前 staged diagnostics 與 source provenance 唯讀投影；Presentation MUST NOT 因附近另有 unresolved outcome 而自行把 warning 升級為 blocking。

#### Scenario: Blocking overlap 可定位兩方來源
- **WHEN** W17（source `69C`）與 W20（source `721`）形成 blocking competition
- **THEN** Review SHALL 顯示並可定位兩方 sources、重大重疊原因與 blocking 狀態
- **AND** SHALL 顯示 direct provenance 所指向的受影響 terminal 或 finalization context
- **AND** SHALL 中性說明參與辨識的來源變更後會重新辨識
- **AND** MUST NOT 推薦排除、刪除或保留 W17、W20 的任一方

#### Scenario: 純 overlap warning 不偽裝成 blocking error
- **WHEN** 重大共線重疊沒有造成 terminal 或 contact-face 多解
- **THEN** Review SHALL 顯示 warning 而非 blocking error
- **AND** SHALL 不因該 warning 單獨阻止完成

#### Scenario: 其他 unresolved 不改變 overlap pair 的顯示層級
- **WHEN** A／B overlap 只有 warning，而 staged diagnostics 的 unresolved outcome 沒有 A、B 同時競爭同一 terminal／finalization 的 direct provenance
- **THEN** Review SHALL 維持 A／B warning-only 呈現
- **AND** MUST NOT 自行建立 A／B blocking 標示或 winner 建議

#### Scenario: Rebuild 後只呈現目前診斷
- **WHEN** source exclusion／restore、Pause／Resume、recovery 或 rebuild 改變目前 overlap／competition outcomes
- **THEN** Review SHALL 只呈現目前 staged diagnostics 與 identities
- **AND** MUST NOT 顯示已不存在 pair 的 stale 問題或先前 UI identity

### Requirement: DXF Review 診斷須使用白話中文

DXF Review 的「全部問題清單」與選取項目的「問題／處理建議」明細 SHALL 以一致、通順的繁體中文呈現問題類型、說明與處理建議。主要文字 MUST 先表達「發生什麼事」及「應檢查什麼」，並使用畫面與工程流程中可辨識的名稱；MUST NOT 要求使用者理解大寫底線 diagnostic code、snake case、Python exception、內部 reason token，或 `active sources`、`provisional`、`identity`、`baseline`、`staged finalization` 等實作術語。

對分類為保留原始 message 或專用 formatter 的診斷，必要的正式構件 ID、來源 handle、數值、單位及可定位資訊 SHALL 保留。當診斷分類為 fallback，或收到尚未納入已知分類的新 code 時，系統 MUST 顯示依構件角色與等級形成的通用中文類型、通用說明、構件 ID、來源 handle 及安全處理建議；MUST NOT 顯示原始 message、原始 diagnostic code、內部 reason token 或未整理的例外文字。

本 capability SHALL NOT 提供查看原始 diagnostic code 的額外 UI 入口。原始 code 只保留於既有 structured diagnostic、程式判斷與問題追查資料中；若未來需要使用者可見的技術資訊入口，須由後續 change 另行定義。

此 Requirement 是 Presentation 行為，不新增或修改 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 已知診斷顯示可理解的中文類型

- **WHEN** DXF Review 顯示具有既有 diagnostic code 的問題
- **THEN** 問題清單與選取項目明細 SHALL 顯示同一個可理解的中文類型
- **AND** 主要類型欄位 MUST NOT 直接顯示大寫底線 diagnostic code

#### Scenario: 內部狀態詞改為工程操作語言

- **WHEN** 原始診斷涉及尚未確認的圍令、正式連接、調整基準或接觸位置確認失敗
- **THEN** 說明 SHALL 使用「尚未確認」、「正式連接」、「調整基準」或「接觸位置無法確認」等對應的繁體中文
- **AND** MUST NOT 直接顯示 `provisional`、`identity`、`baseline` 或 `staged finalization`

#### Scenario: 保留定位與量測資訊

- **WHEN** 分類為保留原始 message 或專用 formatter 的診斷具有正式構件 ID、來源 handle、量測值或單位
- **THEN** 白話說明 SHALL 保留判讀及定位所需的資訊
- **AND** 正式 ID 與來源 handle SHALL 繼續遵守本 spec 的既有顯示規則

#### Scenario: 未知代碼使用安全 fallback

- **WHEN** 一則診斷尚未建立專用白話文案
- **THEN** 系統 SHALL 依該診斷的構件角色與等級顯示通用中文類型、通用說明與處理建議
- **AND** SHALL 顯示可取得的構件 ID 與來源 handle 供使用者定位
- **AND** MUST NOT 顯示原始 message、diagnostic code、內部 reason token、exception representation 或 traceback
- **AND** 該診斷 MUST NOT 因缺少專用文案而從問題清單消失

#### Scenario: 處理建議只引用現有操作

- **WHEN** 系統為問題顯示處理建議
- **THEN** 建議 SHALL 指向目前 Review 中確實存在且適用的檢查或修正方式
- **AND** MUST NOT 暗示不存在的自動修復、人工工具或特定來源取捨

### Requirement: 白話顯示不得改變診斷真相

白話文案 MUST 是既有 structured diagnostic 的唯讀顯示投影。系統 SHALL 保留原始 severity、diagnostic code、role、source handles、member IDs、問題排序、數量統計、blocking truth 與目前 Review result；MUST NOT 由中文類型、說明或處理建議反向推導、覆寫或合併診斷。

全部問題清單與選取項目明細 MUST 消費同一份顯示投影。文案差異、fallback 或重新整理 MUST NOT 造成同一診斷在兩處顯示不同語意，也不得改變點選定位、匯入按鈕狀態或完成前確認行為。

#### Scenario: 文案改變但阻擋行為不變

- **WHEN** 一則 error 或 critical 診斷改以白話中文顯示
- **THEN** 它的 severity、diagnostic code 與 blocking truth SHALL 維持原值
- **AND** 匯入按鈕狀態、錯誤數量及完成條件 SHALL 與文案調整前相同

#### Scenario: 警告仍維持非阻擋語意

- **WHEN** 一則 warning 改以白話中文顯示
- **THEN** 它 SHALL 維持原本的 warning 等級與非阻擋語意
- **AND** 系統 MUST NOT 因文案看似嚴重而將其升級為 error 或 critical

#### Scenario: 兩個問題區域使用同一份投影

- **WHEN** 同一則診斷同時出現在全部問題清單與選取項目的問題明細
- **THEN** 兩處 SHALL 顯示相同的中文類型與白話說明
- **AND** 兩處 SHALL 保留相同的構件／來源定位資料

#### Scenario: 顯示 fallback 不遺失診斷 identity

- **WHEN** 一則未知 code 使用通用中文 fallback
- **THEN** 原始 diagnostic code、severity、role、source handles 與 member IDs SHALL 繼續保留供程式判斷與問題追查
- **AND** fallback 文字 MUST NOT 成為新的 diagnostic identity

### Requirement: 診斷說明必須保留判讀所需資訊

系統 SHALL 讓每一則 DXF Review 診斷說明清楚交代「發生什麼、影響哪個構件或端點、目前結果為何、使用者應檢查什麼」。當 canonical candidate outcome、terminal topology、association result、producer message 或既有 helper 的 structured display projection 包含正式構件 ID、來源定位、端別、候選或競爭構件及暫採結果時，顯示投影 MUST 保留這些可定位資訊，不得以通用文案取代。若 warning 已有暫採結果，說明 MUST 明示該結果仍需確認；若 blocking 診斷沒有建立正式結果，說明 MUST 明示尚未建立連接或關聯。顯示文案不得反向決定正式 identity、問題 ownership、候選 winner 或 blocking truth。

#### Scenario: 端點歧義 warning 顯示候選與暫採結果

- **GIVEN** 一個支撐或斜撐端點同時符合多支圍令，且 canonical 結果已暫採其中一支圍令
- **WHEN** 系統在全部問題清單或選取構件明細顯示該 warning
- **THEN** 說明 SHALL 顯示構件正式 ID、起點或終點、候選圍令的正式 ID 或來源 handle，以及目前暫採的圍令
- **AND** 說明 SHALL 提醒使用者確認候選與暫採結果
- **AND** 該訊息仍 SHALL 保持既有 warning severity 與非阻擋狀態

#### Scenario: 端點歧義 blocking 診斷不得暗示已有結果

- **GIVEN** 一個端點因歧義而未建立正式圍令連接
- **WHEN** 系統顯示該 blocking 診斷
- **THEN** 說明 SHALL 顯示端別與可取得的候選圍令定位資訊
- **AND** 說明 SHALL 明示尚未建立正式連接
- **AND** 說明 MUST NOT 使用「目前採用」或其他暗示已有正式結果的文字

#### Scenario: 中間柱多解顯示候選支撐與暫採關聯

- **GIVEN** 一支中間柱同時符合多支支撐，且 canonical 結果已暫採一支支撐
- **WHEN** 系統顯示該 warning
- **THEN** 說明 SHALL 列出可取得的候選支撐正式 ID 或來源 handle
- **AND** 說明 SHALL 以中文指出目前暫採的單支關聯及需要確認的事項
- **AND** 說明 MUST NOT 使用未定義的內部名稱代表暫採結果

#### Scenario: 競爭證據被忽略時仍可定位

- **GIVEN** 診斷表示系統採用一組證據而忽略另一組競爭證據
- **WHEN** 顯示資料已包含被採用與被忽略來源的正式 ID 或 handle
- **THEN** 說明 SHALL 分別標示被採用與被忽略的來源
- **AND** 說明 SHALL 指出使用者需要檢查的幾何或構件關係

#### Scenario: legacy Strut 歷史細節不可重建時保守顯示

- **GIVEN** legacy Strut 診斷可取得候選或已採用圍令，但無法可靠取得 exact terminal 或 producer-time 歷史距離排序
- **WHEN** 系統建立使用者可見說明
- **THEN** 系統 SHALL 顯示可證實的候選或採用資訊與保守中文提示
- **AND** 系統 MUST NOT 以 current geometry 的近似結果冒充 producer-time 歷史排序
- **AND** 系統 MUST NOT 為此建立通用 `DiagnosticDisplayContext`

### Requirement: 顯示重算必須重用既有 helper 且只產生投影

當所需顯示資訊未直接保存在診斷中，但可由 authoritative geometry、既有 immutable context、相同 effective `GeometryTolerances` 及既有 recognition／application helper deterministic 重建時，系統 SHALL 透過該 helper 建立 immutable display projection。Formatter MUST 只格式化 structured result，不得自行複製幾何推導。重算 MUST NOT 重新選 winner、採用新正式結果、修改 formal／provisional state、改變或重新解釋人工決定，亦不得新增診斷。

#### Scenario: authoritative Strut 距離與投影由既有 helper 重算

- **GIVEN** authoritative Strut 已保留 terminal topology 與 competing Waler identities，且有效 geometry／tolerances 可取得
- **WHEN** 顯示需要候選距離或 projection
- **THEN** 系統 SHALL 使用原 recognition helper 與相同 tolerances 建立 display projection
- **AND** formatter MUST NOT 自行計算距離、projection、side 或 ambiguity
- **AND** 重算 MUST NOT 為 blocking ambiguity 選出或提交 winner

#### Scenario: 中間柱候選由既有 association helper 重建

- **GIVEN** 一支中間柱需要顯示多個 Support options
- **WHEN** 系統建立診斷 display projection
- **THEN** 系統 SHALL 重用 `column_association_options()`、`ambiguous_column_repair_options()` 或 `plan_column_association_repair()` 的既有計算
- **AND** projection SHALL 使用原流程相同的 geometry 與 tolerances
- **AND** projection MUST NOT 寫回正式 association 或改變人工選擇

#### Scenario: current overlap 重算不得重播歷史競爭

- **GIVEN** Waler 診斷需要顯示 current active overlap facts
- **WHEN** 系統使用既有 overlap／terminal evidence helper 建立 projection
- **THEN** projection SHALL 只描述目前 active geometry 與 authority
- **AND** 系統 MUST NOT 以重算結果覆蓋人工正式結果或重新宣稱歷史 winner／ignored evidence

#### Scenario: 相同有效 context 不可取得時不得近似重算

- **GIVEN** 系統無法取得原辨識相同的 authoritative geometry、immutable context 或 effective tolerances
- **WHEN** 建立診斷說明
- **THEN** 系統 SHALL 使用不虛構細節的保守中文說明
- **AND** 系統 MUST NOT 以新參數重算並呈現為原診斷事實

### Requirement: 顯示補強不得改變診斷 identity 與 ownership

系統 MUST 保持每一筆既有診斷的 `source_handles` 與 `member_ids` 完全不變。候選、競爭、暫採、被忽略或僅供說明的構件 MUST NOT 被新增至這兩個欄位；顯示層 MUST NOT 以這兩個欄位承載新的 display payload。若必要顯示資訊既不能直接取得、也不能依前述安全條件重算，系統 MUST 使用不虛構候選的保守說明。本 change MUST NOT 新增通用 display sidecar。

#### Scenario: 全部診斷在文案修改前後維持相同 identity

- **GIVEN** 同一組 DXF 輸入、設定與使用者決策在本 change 前後產生診斷
- **WHEN** 比較每一筆診斷的順序、severity、code、role、`source_handles` 與 `member_ids`
- **THEN** `source_handles` 與 `member_ids` SHALL 逐筆完全相同
- **AND** 文案補強 MUST NOT 新增、刪除、重排或正規化這兩個欄位中的值

#### Scenario: 候選資訊不改變問題歸屬

- **GIVEN** 一筆診斷需要顯示候選、競爭、暫採或被忽略構件
- **WHEN** 系統建立全部問題清單與構件問題明細
- **THEN** 顯示資訊 SHALL 從 identity／ownership 欄位以外的既有結構化事實取得
- **AND** 候選構件 MUST NOT 因被顯示而新增為該問題的 owner 或來源排除對象

#### Scenario: 結構化顯示事實不足時安全降級

- **GIVEN** 完成後的診斷資料無法可靠取得端別、完整候選集合、暫採結果或原因 variant
- **WHEN** 系統建立使用者可見說明
- **THEN** 系統 SHALL 顯示不虛構細節的保守中文說明
- **AND** 系統 MUST NOT 解析任意 message 字串重建 identity
- **AND** 系統 MUST NOT 把候選加入 `source_handles` 或 `member_ids` 以補足資料

### Requirement: 角撐診斷必須區分可採取不同動作的原因

系統 SHALL 依 canonical 診斷事實，分別呈現角撐「找不到合格配對」、「存在多組合格配對」、「相關構件為零長度」、「支撐孔位超出可用範圍」及「實測長度無效」等不同原因。當相關構件可被定位時，說明 MUST 顯示其正式 ID 或來源 handle。不同原因不得被壓縮成同一句無法判斷下一步的通用訊息。

角撐初始連接原因 SHALL 由既有 `build_corner_brace_connections(result, tolerances)` evaluation 抽出的 typed structured result 提供，並與原流程共用相同演算法與 tolerances。只有現行流程已存在的 `CORNER_BRACE_CONNECTION_INVALID` 診斷可套用此顯示補強；display evaluation MUST NOT 產生、加入、刪除或重排任何診斷。同 code 的其他 producer 情境若不符合 initial evaluation，MUST 保留可證實的 producer 內容或使用安全 fallback。

#### Scenario: 沒有合格角撐配對

- **GIVEN** 角撐沒有任何符合既有工程條件的支撐與圍令配對
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示「找不到合格配對」
- **AND** 說明 MUST NOT 描述為「有多組候選」或僅寫「無法唯一確認」

#### Scenario: 存在多組合格角撐配對

- **GIVEN** 角撐存在兩組以上符合既有工程條件的支撐與圍令配對
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示「存在多組合格配對」
- **AND** 說明 SHALL 在資料可取得時列出候選支撐與圍令的定位資訊

#### Scenario: 零長度相關構件可被定位

- **GIVEN** 角撐計算因某支相關構件為零長度而無法完成
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 指出零長度構件的類型及正式 ID 或來源 handle
- **AND** 說明 MUST NOT 只顯示「幾何無效」

#### Scenario: 孔位超界與實測長度無效分開呈現

- **GIVEN** 一筆角撐診斷的 canonical 原因為支撐孔位超出可用範圍
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示孔位超出範圍
- **AND** 說明 MUST NOT 同時把原因寫成「孔位或實測長度無效」

- **GIVEN** 另一筆角撐診斷的 canonical 原因為實測長度無效
- **WHEN** 系統顯示該診斷
- **THEN** 說明 SHALL 明示實測長度無效
- **AND** 說明 MUST NOT 暗示孔位一定超出範圍

#### Scenario: 角撐顯示重算不新增診斷

- **GIVEN** Corner Brace initial evaluation 可重建五種 failure reason，但現行訊息序列只包含既有 producer 已建立的診斷
- **WHEN** 系統建立角撐 display projection
- **THEN** 系統 SHALL 只補強既有 `CORNER_BRACE_CONNECTION_INVALID` 的說明
- **AND** 訊息數量、順序、severity、code、role、`source_handles` 與 `member_ids` SHALL 完全不變
- **AND** 同 code 的非 initial-connection producer 診斷 MUST NOT 被誤分類為五種原因

### Requirement: 診斷中的工程數值必須顯示單位

系統 SHALL 為 DXF Review 診斷中呈現的工程量測值顯示明確單位；同一訊息中的數值精度 SHALL 維持既有顯示精度，不得因補上單位而改變判定值。

#### Scenario: 候選端點距離顯示毫米

- **GIVEN** 候選端點診斷包含端點至圍令的距離
- **WHEN** 系統顯示該距離
- **THEN** 數值後 SHALL 顯示 `mm`
- **AND** 顯示值 SHALL 與 canonical 診斷使用的距離值一致

### Requirement: 所有診斷入口必須使用一致的中文語意

系統 SHALL 在全部問題清單、選取構件問題明細、右側辨識警告、驗證總覽及處理建議中使用一致的繁體中文使用者語意。使用者入口 MUST NOT 直接顯示 diagnostic code、大寫底線 token 或其他內部識別字；已知 token SHALL 映射為明確中文，未知 token SHALL 使用不洩漏原值的安全中文 fallback。問題明細中代表人類可讀分類的欄位 SHALL 標示為「類型」。驗證總覽的嚴重度呈現 SHALL 取自同一筆 canonical 診斷，不得自行升降級。

#### Scenario: 重複構件辨識警告不顯示內部 token

- **GIVEN** 選取構件的辨識警告包含已知內部 token `DUPLICATED_COMPONENT`
- **WHEN** 系統顯示右側辨識資料
- **THEN** 畫面 SHALL 顯示可理解的繁體中文重複構件說明
- **AND** 畫面 MUST NOT 顯示 `DUPLICATED_COMPONENT`

#### Scenario: 未知辨識 token 使用安全 fallback

- **GIVEN** 選取構件包含目前顯示 catalog 未知的內部辨識 token
- **WHEN** 系統顯示右側辨識資料
- **THEN** 畫面 SHALL 顯示一般性的中文辨識註記
- **AND** 畫面 MUST NOT 顯示原始 token 值

#### Scenario: 問題明細欄位表示中文類型

- **GIVEN** 選取問題的顯示分類為人類可讀中文文字
- **WHEN** 系統顯示問題明細
- **THEN** 該欄位標籤 SHALL 為「類型」
- **AND** 畫面 MUST NOT 以「代碼」暗示內容是 diagnostic code

#### Scenario: 托梁未關聯在清單與總覽皆為 warning

- **GIVEN** canonical 診斷將托梁未關聯分類為 warning
- **WHEN** 使用者同時查看全部問題清單與驗證總覽
- **THEN** 兩處 SHALL 都以 warning 語意呈現
- **AND** 驗證總覽 MUST NOT 將同一診斷顯示為 error
- **AND** 匯入可否繼續 SHALL 維持 canonical blocking truth

#### Scenario: 同一診斷在全域與明細保持相同核心說明

- **GIVEN** 同一筆診斷同時出現在全部問題清單與選取構件明細
- **WHEN** 兩個入口建立顯示投影
- **THEN** 兩處 SHALL 顯示相同的類型、severity 及核心說明
- **AND** 任何為版面縮短的顯示 MUST NOT 移除候選、暫採結果或定位資訊

### Requirement: 診斷 catalog 必須維持既有 90-code 完整性

系統 SHALL 維持既有 90 個 DXF Review diagnostic codes 的完整且互斥分類。清晰化 change MUST NOT 新增或刪除 code；每個 producer code MUST 恰好屬於 preserve、formatter 或 fallback 其中一類，且需要 formatter 的 code MUST 有對應 formatter 與中文顯示類型。

#### Scenario: 清晰化後仍完整覆蓋 90 個 codes

- **GIVEN** 本 change 完成所有允許的文案與 formatter 調整
- **WHEN** 系統比較 producer inventory 與診斷 catalog
- **THEN** 兩者 SHALL 包含完全相同的 90 個 diagnostic codes
- **AND** 三個 description-source 分類 SHALL 互斥且聯集等於完整 inventory
- **AND** 只有 `CORNER_BRACE_CONNECTION_INVALID` 可在共用既有 helper 的 typed initial evaluation 完成後由 preserve 移至 formatter，其餘 89 個 code 的 description-source 分類 MUST 保持不變

#### Scenario: 角撐 typed evaluation 尚未可用時不得假裝完成分類移動

- **GIVEN** 系統尚未從既有 initial connection helper 提供 deterministic 且不影響 identity 的 typed reason evaluation
- **WHEN** 執行 diagnostic catalog completeness 檢查
- **THEN** `CORNER_BRACE_CONNECTION_INVALID` SHALL 維持既有 preserve 分類
- **AND** 系統 MUST NOT 只靠解析 message 來建立五類 formatter

### Requirement: 圍令工程資料須顯示當前設定的群組與配對狀態

DXF Review 工程資料的「雙圍令群組」SHALL 使用目前已提交 Review 設定及本次 Project 轉換共用的唯讀群組投影，不直接把單支預設空白當成結果。已設定自動或人工組的兩個可唯一解析成員 SHALL 顯示相同非空組號；同一 Review snapshot 的組號 SHALL 與實際匯入 rows 一致。既有 ID mapping／保留名稱情境 SHALL 使用相同轉換 context，不另由 UI 編組或解析 assembly 字串。

工程資料 SHALL 另顯示配對來源（自動／人工）、伙伴及目前狀態，區分「已設定」「待 Main 驗證／目前失效」與「未配對／自動已排除」。規格不一致造成待驗證時 SHALL 仍顯示已設定組號，不以驗證失敗清除設定。來源無法唯一解析或衝突而不可安全投影者 SHALL 明示待處理且不猜組號；自動排除、人工移除且沒有其他設定的構件 SHALL 顯示無群組，不沿用舊值。

狀態文字 SHALL 至少區分「已設定」「已設定但共同配置待驗證」「目前失效」「來源待確認」「未配對」「自動已排除」。active 與完整兩端綁定的 invalid_but_bound SHALL 均有群組；首次已含高程／長差／方向等 C 問題不隱藏意圖。unresolved_reference（含只剩一端）、changed-content requires_review 或 quarantine SHALL 不占用、不猜 G；配對設定／occupancy／origin 皆由同一 projection 取得，不從 authority 字串推論。

G 號 SHALL 僅為當前 snapshot 分配，排序變更可重排，不作永久 identity。移除人工設定後仍有 auto exclusion，SHALL 明示「自動配對目前已排除，可人工新增同組重建」。顯示設定群組 MUST NOT 暗示已具正式共同計算資格，亦不得為顯示而授予 own face／axis。

外層設定未套用時，主 Review 面板 SHALL 維持已提交值；套用成功後重新選取／刷新 SHALL 使用新投影。顯示、切換選取及詳細資訊 SHALL 不修改工程線、連接、材料、確認、revision、dirty 或 Project；MUST NOT 因繪製畫面執行 Solver、重新辨識或私自清除失效設定。

#### Scenario: 辨識已配對而規格尚未填寫

- **WHEN** 目前自動組包含 W9/W10，兩支來源可唯一解析且仍保留配對
- **THEN** 選任一支 SHALL 顯示相同非空雙圍令組號、來源自動與伙伴，不因單支 row 預設空字串顯示「—」

#### Scenario: 人工配對轉交 Project

- **WHEN** 人工設定兩支既有圍令並成功套用，再由同一 snapshot 正式匯入
- **THEN** 面板 SHALL 顯示來源人工，兩支組號與匯入 `SharedLayoutGroup` 一致，其他 rows 不被改組

#### Scenario: 草稿與提交顯示分離

- **WHEN** 草稿排除原配對但尚未套用，之後取消或成功套用
- **THEN** 套用前與取消後面板 SHALL 維持原組；成功套用後 SHALL 顯示無群組及自動已排除狀態，不殘留舊組號

#### Scenario: 材料不同不隱藏已設定組

- **WHEN** 已設定組因材料不同而目前不具共同求解資格
- **THEN** 面板 SHALL 保留組號、來源及伙伴，明示待驗證原因，不暗示已可求解

#### Scenario: 座標切換與重新編號不誤綁

- **WHEN** 來源身分不變但切換座標或重建後顯示 ID 改變
- **THEN** SHALL 從目前來源 mapping 重新投影伙伴與群組，不以顯示 ID 或 Treeview 順序搬移關係

#### Scenario: 新增較早排序組只重排 G

- **WHEN** 已有人工 A/B，再新增排序較前的 C/D，令原 G1 重排為 G2
- **THEN** 原人工意圖、占用、伙伴及排除決策 SHALL 仍綁 A/B 的 source pair，面板與同 snapshot 匯入 rows 顯示同一新組號，不把設定搬給 C/D

#### Scenario: 高程或方向不合但來源完整

- **WHEN** 人工設定來源與安全條件成立，但首次或後續有高程／方向／長差 C 問題
- **THEN** SHALL 顯示相同非空組號、設定存在及共同配置待驗證原因；其他原匯入及計算 gate 不變

#### Scenario: 來源不完整不顯示假伙伴

- **WHEN** 保存紀錄只有一端可解析、兩端均缺失、changed-content 尚待確認或 block quarantine
- **THEN** SHALL 顯示來源待確認／資料問題與保存來源定位，不猜組號、伙伴或目前占用

### Requirement: 圍令工程資料必須保留唯讀圖面寬度

當使用者在 DXF Review 選取正式 Waler 時，右側「工程資料」區 SHALL 顯示唯讀「圖面寬度（mm）」。若目前 Waler 具有有限且大於 `0` 的可靠來源寬度，系統 MUST 顯示該既有值；若寬度缺失、非有限、`<= 0` 或來源狀態不是可靠唯一值，系統 SHALL 顯示「—」，MUST NOT 顯示 `0`、猜測材料寬度或從鄰近 Waler 繼承。

若目前設計分區與型式可解析出圍令設計寬度，工程資料 SHALL 依 `support-design-zone-settings` 的共同比較規則另列設計寬度及比較結果。圖面寬度與設計寬度 MUST 保持分開呈現，顯示不得回寫來源 member、設計設定或 Project row。

#### Scenario: 顯示可靠圍令圖面寬度
- **WHEN** 使用者選取來源寬度為 `350.0 mm` 且來源狀態可靠唯一的正式 Waler
- **THEN** 工程資料 SHALL 顯示唯讀「圖面寬度（mm）：350.000」

#### Scenario: 未知圍令圖面寬度不補造
- **WHEN** 正式 Waler 的來源寬度缺失、非有限、`<= 0` 或具有多解
- **THEN** 工程資料 SHALL 顯示「圖面寬度（mm）：—」
- **AND** MUST NOT 從採用寬度、設計材料、鄰近圍令或預設值補造圖面寬度

#### Scenario: 選取其他構件維持既有資料
- **WHEN** 使用者選取非 Waler 構件
- **THEN** 本 Requirement SHALL NOT 新增圍令圖面寬度列或改變該構件既有工程資料

### Requirement: 圍令幾何修改控制必須與工程資料分離

DXF Review 的一般「工程資料」區 SHALL 只呈現圍令資料與比較結果，MUST NOT 放置背填厚度／圍令寬度的採用值輸入、預覽影響或套用控制。這些會改變正式幾何的控制 MUST 只由「修改工具」中的圍令接觸位置調整提供。

工程資料刷新、切換選取與顯示寬度比較 MUST NOT 修改 Waler contact decision、正式幾何、confirmation、revision、dirty state 或 Project。修改工具的 draft、preview 與 apply lifecycle SHALL 依 `dxf-waler-contact-adjustment` capability；工程資料不得保存第二份草稿或尺寸 truth。

#### Scenario: 查看工程資料不建立修補草稿
- **WHEN** 使用者選取正式 Waler、查看工程資料並切換到其他構件，未開啟修改工具
- **THEN** 系統 SHALL 只更新唯讀顯示
- **AND** MUST NOT 建立、重設或提交背填／寬度 decision

#### Scenario: 可編輯尺寸只在修改工具出現
- **WHEN** 使用者需要修改圍令背填厚度或採用寬度
- **THEN** 系統 SHALL 從修改工具開啟專用調整介面
- **AND** 工程資料區 SHALL 繼續保持唯讀且不重複顯示可編輯控制

### Requirement: 角撐前段停止必須顯示原因與量測

DXF Review全部問題清單、選取subject問題明細及CornerBrace修補入口 SHALL以一致繁體中文區分：找不到合格finite Waler／Strut relationship、存在多組relationships、expected slenderness不足、任一端connection extension超過`600 mm`及visible-length不足。Visible-length不足時，顯示 MUST包含`D`、threshold、左側visible union與右側visible union，長度使用`mm`並維持既有顯示精度。多關係時 SHALL在structured identities可取得時列出候選Waler／Strut正式ID或source handle，但不得推薦或預選winner。

顯示 MUST只格式化recognition保存的structured admission／stop evidence。Presentation不得重新列舉rails、計算interval union、建立finite intersections、改判verdict、解析message取得工程數值，或因顯示候選而改變diagnostic owner、`source_handles`、`member_ids`、severity、ordering及blocking truth。Structured值缺失時 SHALL顯示保守中文說明，不得補零或猜測。

#### Scenario: 可見長度不足顯示完整量測
- **GIVEN** `D=4600 mm`、threshold=`2000 mm`、左側=`1850 mm`、右側=`1720 mm`
- **WHEN** 系統顯示該blocking diagnostic
- **THEN** 說明 SHALL明示「可見長度不足」及四項帶`mm`量測
- **AND** SHALL提示使用者檢查角撐線或使用修補工具

#### Scenario: 多組關係顯示候選但不推薦
- **WHEN** stop evidence包含兩組不同active Waler／Strut identities
- **THEN** 說明 SHALL明示「存在多組關係」並列出可定位候選
- **AND** MUST NOT使用「建議採用」「目前採用」或預選標記

#### Scenario: 零組關係與可見長度不足不得混淆
- **WHEN** Body沒有合格finite relationship，因而無法計算可靠`D`與threshold
- **THEN** 說明 SHALL顯示「找不到合格關係」
- **AND** MUST NOT顯示為visible-length不足或虛構四項量測

#### Scenario: 顯示不改變診斷identity
- **WHEN** 前段停止說明加入reason、candidate identities及量測
- **THEN** 原diagnostic code、severity、role、owner、`source_handles`、`member_ids`、順序及Review completion blocker SHALL維持不變

#### Scenario: Structured量測缺失時保守顯示
- **WHEN** 舊result或legacy fallback只有可證實stop category而缺少某項量測
- **THEN** 系統 SHALL顯示可證實原因並將缺少量測標為不可取得
- **AND** MUST NOT從畫面geometry、鄰近構件或message文字近似重算

#### Scenario: 清單與明細使用同一投影
- **WHEN** 同一stop diagnostic同時出現在全部問題清單、subject明細與修補入口
- **THEN** 三處 SHALL使用相同reason、候選identity與量測來源
- **AND** 版面縮短不得改變工程語意或隱藏多關係事實

### Requirement: 雙圍令關聯錯誤須投影至兩支成員

當已辨識雙圍令中一支具有直接支撐或斜撐 blocking error，且該 error 使整組目前不可完成或不可共同計算時，DXF Review SHALL 將直接受影響的 Waler 顯示為 error，並將其伙伴顯示為 partner-propagated error。兩支在清單、問題詳細資訊與工程預覽中均 SHALL 使用既有 error 紅色與優先序。

未解角撐關係不參與雙圍令配對評估，MUST NOT 讓兩支圍令顯示直接或伙伴連動 error；該角撐 SHALL 只在自身顯示錯誤。直接 blocking error MUST 可追溯至目前仍有效的構件及其正式或未解關係；成功單位的落選調查、舊快照錯誤或依當前政策未執行的端部分析，MUST NOT 單獨觸發紅字連動。若來源證據無法唯一歸屬 child subject，系統 SHALL 如實顯示範圍待釐清及既有阻擋，MUST NOT 猜成 W7-only direct error 或宣稱 W8 無連接。

直接 error SHALL 說明該 Waler 的哪一類關係尚未完成；伙伴連動 error SHALL 明示問題源自哪一支伙伴，並明示本支是否仍無直接連接。Presentation MUST NOT 解析中文訊息、共同 source handle、顏色或顯示 ID 自行猜測關係；兩種 error 必須來自同一份結構化、可追溯且以目前 pair／subjects 為範圍的影響投影。

紅色表示目前工程資料尚未完成，不等於雙圍令身分失敗。若 pair 身分與原組工程線 proof 仍成立，Review MUST 保留「已辨識為雙圍令」事實，且伙伴連動 error MUST NOT 被描述為伙伴自己的支撐、斜撐或工程線失效。

若目前沒有相關 blocker，兩支 SHALL 保留既有 info／success 與其他實際問題的正常優先序，不得因歷史 Y05 症狀、本體候選數或其他來源的全案錯誤而固定顯示紅字。正常 pair 的說明 SHALL 表達「已辨識為雙圍令」，不得把成功的辨識 info 格式化為檢核失敗。紅字 impacts 只呈現同一工程 blocker 的受影響構件；實際完成／計算 gate MUST 仍可證明被該 blocker 阻擋，不得用顏色取代 gate，亦不得將兩支的顯示影響重複計為兩個來源錯誤。

#### Scenario: 正常 Y05 保留正常狀態

- **WHEN** 正常 Y05 第三層角撐已完整正式化、沒有與 W7／W8 相關的 blocker，兩支工程線有效
- **THEN** W7／W8 SHALL 保留正常雙圍令 info／success 顯示及成功語意，不新增本 change 的直接或伙伴 error
- **AND** 系統 SHALL 保留其他構件原有問題，不把全案仍不可匯入當成 W7／W8 必須紅字的理由

#### Scenario: W7 直接錯誤與 W8 伙伴連動錯誤

- **WHEN** 受控錯誤案例有目前有效且可追溯至 W7 child subject 的支撐或斜撐 relationship error，目前完整證據排除 W8 的直接或 pending 關係，且兩支仍為已證明的原同源 pair
- **THEN** W7 SHALL 以直接原因顯示紅字，W8 SHALL 以「伙伴 W7 尚有支撐辨識問題」（斜撐時為「斜撐辨識問題」）顯示紅字
- **AND** W8 的詳細資訊 SHALL 明示本支未發現直接連接，不得顯示 W8 自己有支撐、斜撐問題或沒有合法工程線

#### Scenario: 未解角撐只在自身顯示錯誤

- **WHEN** 雙圍令 W7／W8 附近有未解角撐，不論目標未知、只有共同 root，或候選包含任一支
- **THEN** 該角撐 SHALL 顯示自身錯誤；W7／W8 MUST NOT 因該角撐顯示直接或伙伴連動紅字，雙圍令狀態 SHALL 維持原樣

#### Scenario: 錯誤修正後兩支一起恢復

- **WHEN** 直接關係 blocker 已由目前來源正式解決，且 pair 沒有其他 error／critical
- **THEN** Review SHALL 從目前事實重建兩支狀態，移除直接及伙伴連動 error，恢復既有雙圍令 info／success 顯示

#### Scenario: 真正影響兩支時不得只標伙伴連動

- **WHEN** 兩支各自都有正式或 subject-level pending 關係，或 pending 候選確實同時包含兩支
- **THEN** 系統 SHALL 依每支自己的直接證據顯示 error，不得把其中一支降成只有伙伴連動，也不得宣稱任一支為已證明的無連接側

#### Scenario: 非配對 Waler 不受傳播

- **WHEN** W7 的直接關係 error 存在，但 W9 不是 W7 目前完整綁定的雙圍令伙伴
- **THEN** W9 MUST NOT 因鄰近、同 handle 字串、舊伙伴或曾經配對而收到 W7 的 propagated error

#### Scenario: 落選調查不讓正常 pair 變紅

- **WHEN** 角撐單位已成功，只有其落選假設保留停止原因供調查，且目前沒有其他相關 blocker
- **THEN** Review MUST NOT 由該落選原因新增 W7 direct error 或 W8 partner error，SHALL 保留既有非阻擋調查紀錄

#### Scenario: 只有共同 root 的未解問題不得猜配

- **WHEN** 有效支撐或斜撐關係問題仍阻擋，但只能定位 W7／W8 共用 root，無法確認它只屬於 W7
- **THEN** Review SHALL 表達關係範圍待釐清並保留既有阻擋，MUST NOT 顯示「W8 未發現直接連接」作為零連接證明，也不得產生虛構的 W7-only 直接原因

### Requirement: Pending 必須由 typed assessment 投影，不得擴充底層 severity

DXF Review SHALL 根據 typed assessment 在 Review projection 中顯示灰紫色 `elevation_connection_pending` category。系統 MUST NOT 以新增 `ValidationMessage.severity`、中文訊息比對或顏色反推工程狀態的方式實作 pending。

Canonical completion blocker SHALL 保持有效，因此 pending member 仍不得完成匯入。

#### Scenario: 只有高程待調整

- **WHEN** typed assessment 的 cross-elevation probe 為唯一完整合法關係
- **AND** member 沒有其他 error 或 critical
- **THEN** Review SHALL 顯示灰紫色 pending
- **AND** completion gate SHALL 維持 blocking

#### Scenario: Pending assessment 不改問題計數

- **WHEN** canonical validation 仍含目前正式連接的 blocking error
- **AND** Review projection 將其呈現為 pending
- **THEN** 既有問題計數、confirmation、排序與 completion contract SHALL 保持不變

### Requirement: Error 與 critical 必須優先於 pending

Review presentation 的顯示優先序 SHALL 為 `critical > error > pending > warning > info > success`。任何非高程原因的 error 或 critical MUST 覆蓋 pending。

#### Scenario: Member 同時具有高程候選與 Waler 歧義

- **WHEN** member 的 probe 看似有另一高程候選
- **AND** 同時存在 Waler ambiguity error
- **THEN** Review SHALL 顯示 error
- **AND** MUST NOT 顯示 pending

#### Scenario: Member 只有缺端 error

- **WHEN** member 在所有既有高程都沒有完整兩端關係
- **THEN** Review SHALL 顯示 error
- **AND** MUST NOT 顯示 pending

### Requirement: 既有 info、warning、error 與 critical 顯示不得改變

本變更 SHALL 保留既有 `info` 藍色、warning 黃色、error 紅色與 critical 顯示行為，並維持既有 focus overlay 與 disabled／excluded 樣式優先規則。

#### Scenario: 雙圍令 info

- **WHEN** Waler 具有 `DOUBLE_WALER_RECOGNIZED` info
- **AND** 沒有較高優先級的狀態
- **THEN** Review SHALL 繼續顯示既有藍色 info
- **AND** MUST NOT 改成 pending

#### Scenario: Brace axis extension info

- **WHEN** Brace 具有 `BRACE_AXIS_EXTENDED_TO_WALER` info 且正式連接成立
- **THEN** Review SHALL 維持既有 info 顯示
- **AND** MUST NOT 因本變更改變其 severity

### Requirement: 圍令來源可拆成多支完整圍令時說明須指出來源

由圍令外框分析產生的 `WALER_ENVELOPE_AMBIGUOUS` 與 `WALER_ENVELOPE_UNRESOLVED` 錯誤，說明 SHALL 寫出產生錯誤的來源，以白話說明原因，並以「請檢查來源圖元」結尾。原始文字 SHALL 為 `圍令來源 <handles> <原因>`，其中 `<handles>` 是該訊息 `source_handles` 依原順序以 `、` 連接，`<原因>` 依情況為：

| 情況 | `<原因>` |
|---|---|
| 同一來源可分離出多個完整圍令外框 | `可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。` |
| 補外框小缺口有多種完整外框 | `補上外框小缺口後有多種完整外框，無法確定要採用哪一種；請檢查來源圖元。` |
| 可組出多個互相重疊的完整外框 | `可組出多個互相重疊的完整外框，無法確定要採用哪一個；請檢查來源圖元。` |
| 組不出唯一完整外框 | `無法組出唯一完整的圍令外框；請檢查來源圖元。` |

DXF Review 顯示時 SHALL 依既有「問題說明須使用可在清單定位的代號」規則，把有正式 owner 的 handle 顯示為 `正式 ID（handle）`；沒有正式 owner 時 SHALL 保留 handle。

此變更 MUST NOT 改變這些錯誤的 code、severity、role、source handles、member IDs、是否阻擋匯入，或任何辨識結果。HATCH 填充圍令的錯誤不在此 Requirement。

此 Requirement 是 Presentation-facing 文字，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: Y29 第一層 W15

- **WHEN** 以 y29 第一層的預設圖層對照辨識，來源 `16A349` 產生「可分離出多個完整圍令外框」錯誤，且它是正式圍令 W15 的唯一來源
- **THEN** 問題清單中該錯誤的說明 SHALL 為 `圍令來源 W15（16A349） 可拆出多支完整圍令，目前無法確定要採用哪一支；請檢查來源圖元。`
- **AND** 「構件」欄 SHALL 仍為 `W15`，code 與 severity SHALL 不變

#### Scenario: 互相重疊的完整外框

- **WHEN** 一個圍令來源可組出多個互相重疊的完整外框
- **THEN** 錯誤 SHALL 為 `WALER_ENVELOPE_AMBIGUOUS`，說明為 `圍令來源 <handles> 可組出多個互相重疊的完整外框，無法確定要採用哪一個；請檢查來源圖元。`

#### Scenario: 組不出完整外框

- **WHEN** 一個圍令來源組不出唯一完整的外框
- **THEN** 錯誤 SHALL 為 `WALER_ENVELOPE_UNRESOLVED`，說明為 `圍令來源 <handles> 無法組出唯一完整的圍令外框；請檢查來源圖元。`

#### Scenario: 來源沒有正式圍令

- **WHEN** 產生上述錯誤的來源目前沒有正式圍令擁有它
- **THEN** 說明 SHALL 保留來源 handle，不得虛構正式 ID

### Requirement: 角撐來源因圖面隱藏而無法辨識時須說明原因

`CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED` 錯誤的原因是來源在圖面中被隱藏時，DXF Review 的說明 SHALL 以白話寫出隱藏原因與處理方式，並保留既有的來源定位。各原因的說明 SHALL 為：

| 順序 | 情況 | 說明 |
|---|---|---|
| 1 | 圖層凍結 | `角撐來源所在的圖層已凍結，因此未辨識；請在 CAD 解凍圖層後重新匯入。` |
| 2 | 圖元或上層圖塊設為隱藏 | `角撐來源含有設為隱藏的圖元，因此未辨識；請在 CAD 取消隱藏後重新匯入。` |
| 3 | 同一來源部分在關閉的圖層 | `角撐來源有一部分位於關閉的圖層，因此未辨識；請在 CAD 將相關圖層全部打開後重新匯入。` |

同一來源同時符合多種情況時，SHALL 依上表順序全部列出，MUST NOT 只顯示其中一種。隱藏原因無法判定，或錯誤另有非隱藏的阻擋原因時，SHALL 維持既有通用說明。線型不同，或因部分隱藏而產生的來源分區不同，不算另有阻擋原因。來源另有高程未設定或人工資料保護時也不算，因為它們不會造成此錯誤，並由各自的診斷呈現。

此說明 MUST NOT 顯示英文原因代碼，也 MUST NOT 改變錯誤的 code、severity、role、source handles、member IDs 或是否阻擋匯入。此 Requirement 是 Presentation 行為，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 圖層凍結

- **WHEN** 來源 `4C` 因所在圖層凍結而無法辨識
- **THEN** 問題清單與選取項目明細 SHALL 都顯示 `角撐來源所在的圖層已凍結，因此未辨識；請在 CAD 解凍圖層後重新匯入（來源 4C）。`
- **AND** 錯誤 SHALL 仍為 error 並阻擋匯入

#### Scenario: 同時凍結與設為隱藏

- **WHEN** 同一來源含有凍結圖層上的線與設為隱藏的線
- **THEN** 說明 SHALL 先寫凍結、再寫設為隱藏

#### Scenario: 圖塊內用途不一致

- **WHEN** 錯誤原因是圖塊內含有非角撐用途的圖元，而不是隱藏
- **THEN** 說明 SHALL 維持既有通用說明，MUST NOT 提到圖層凍結、關閉或隱藏

#### Scenario: 隱藏之外還有其他原因

- **WHEN** 來源同時有隱藏原因與圖塊內用途不一致
- **THEN** 說明 SHALL 維持既有通用說明，避免使用者以為打開圖層就能解決
