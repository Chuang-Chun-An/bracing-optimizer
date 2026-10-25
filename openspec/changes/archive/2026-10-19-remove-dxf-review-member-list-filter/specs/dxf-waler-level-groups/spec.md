# DXF 構件清單篩選移除規格

## 閱讀導航

- **P0 現在必讀**：本 delta 唯一修改的 Requirement「Review 清單必須提供組別檢視」及「直接呈現完整構件清單」「第二層待修來源仍可找到」「跨組診斷在兩組均可定位」；此處的組別檢視改指列與明細的組別資訊，不再提供切換檢視的選單。
- **P1 實作前閱讀**：同 Requirement 的排除來源、選取、Preview 與續作 scenarios；所有情境共同構成驗收條件。
- **P2 需要時再讀／可先跳過**：主規格的辨識、材料、編號與分組保存 Requirements 不變；僅回歸驗證時選讀 `dxf-review-layer-visibility` 的「高程顯示不得改變任何清單或工程狀態」，本 change 不修改該能力。

本 delta 屬使用者可觀察的 Presentation 行為變更，不新增或修改 Engineering Hard Constraint、Solver Preference 或搜尋 Heuristic。

既有 Requirement 與 Scenario 標題保留供 OpenSpec 同步對照；其中「跨組診斷在兩組均可定位」與「清單篩選不控制預覽或完成資格」的內容已改為移除篩選後的完整清單行為。

## MODIFIED Requirements

### Requirement: Review 清單必須提供組別檢視

Review 構件／來源清單 SHALL 直接呈現等同原「全部構件」檢視的完整內容。系統 MUST NOT 提供「全部構件／全部圍令／圍令（第一層）／圍令（第二層）」清單篩選下拉選單、替代的構件清單篩選入口或保留其占位列，亦 MUST NOT 依圍令組別或角色縮小清單。原有角色分類、分類及項目順序、數量摘要、狀態圖示、確認標記與選取操作 SHALL 維持原「全部構件」行為；既有分類節點的展開／收合操作 SHALL 保留。

系統 SHALL 在相應清單列與選取明細中持續呈現圍令組別。正式與尚未形成正式圍令的待修來源 SHALL 都保留依已指定來源圖層判定的組別，並可直接從完整清單選取及定位。若一筆來源診斷涉及兩組，系統 SHALL 保留原可定位入口並明示涉及多組，MUST NOT 任選一組、複製 canonical problem 或為每個組別增造清單項目。

已排除來源 SHALL 繼續依既有「已排除來源」分類列出，不受圍令組別或角色的清單篩選限制，且 MUST NOT 因完整清單顯示而被恢復為正式構件。移除篩選 SHALL 保留合法的正式選取 identity 與既有選取後的明細、預覽定位及操作行為；對仍存在的選取項目，正常刷新 SHALL 維持原選取，不自動改選其他組別。

完整清單與 Preview 顯示控制 SHALL 相互獨立。Preview 的角色、圍令第一／第二層、原始外框與高程控制，以及問題總表等級篩選 SHALL 保持既有行為；切換 Preview 控制 MUST NOT 因本 change 縮小或重建構件清單。系統 MUST NOT 因移除清單篩選改寫 canonical ReviewItems、問題數量、最高等級、確認、完成資格、來源排除或正式 selection identity。問題總表 SHALL 繼續提供所有問題的入口。

新開啟與暫停後續作的 Review SHALL 均直接提供完整構件清單，不要求使用者選擇「全部構件」。既有圍令來源分類、人工決策與確認 SHALL 沿原生命週期保存及重驗；移除 UI 篩選 MUST NOT 新增保存欄位、版本變更或資料轉換。

#### Scenario: 直接呈現完整構件清單
- **WHEN** 使用者進入同時包含第一層與第二層圍令及其他角色的 Review
- **THEN** 構件檢核 SHALL 直接列出原「全部構件」下的角色分類及項目，不提供清單篩選控制或占位列
- **AND** 原有分類順序、項目順序、數量摘要、狀態圖示及確認標記 SHALL 保持，兩組圍令 SHALL 同時可供選取

#### Scenario: 第二層待修來源仍可找到
- **WHEN** 第二層圖層的來源辨識失敗而沒有正式 Waler member
- **THEN** 完整清單 SHALL 仍包含其待修來源並可定位既有錯誤，清單列與明細 SHALL 保持第二層組別資訊
- **AND** MUST NOT 因缺少正式構件而將該來源放入第一層或從清單移除

#### Scenario: 跨組診斷在兩組均可定位
- **WHEN** 一筆既有問題同時引用第一層及第二層圍令來源
- **THEN** 使用者 SHALL 能透過既有構件／待修來源或問題入口定位該診斷，並看到涉及多組的說明
- **AND** canonical problem 數量、既有清單項目 identity 與 blocking truth SHALL 維持，不按組別複製問題或項目

#### Scenario: 已排除來源保持排除狀態且可查詢
- **WHEN** Review 包含不同組別或非圍令角色的已排除來源
- **THEN** 完整清單 SHALL 依既有「已排除來源」分類呈現這些來源，並沿用原選取與復原入口
- **AND** MUST NOT 將已排除來源混入一般角色的有效構件項目或自動復原

#### Scenario: 清單刷新保留現有選取
- **WHEN** 使用者選取任一仍存在的正式構件或待修來源，之後執行正常清單刷新
- **THEN** 其正式選取 identity SHALL 保持，並沿用原明細與 Preview 定位行為
- **AND** MUST NOT 因移除分組篩選而自動改選另一支構件或另一組來源

#### Scenario: 清單篩選不控制預覽或完成資格
- **WHEN** 使用者隱藏第二層 Preview、切換高程或切換問題總表的等級篩選
- **THEN** 各控制 SHALL 繼續執行原有顯示／問題查詢行為，構件清單 SHALL 仍提供原「全部構件」的完整內容
- **AND** 第二層若有 blocking problem，Review SHALL 仍受阻擋，不因顯示控制改變確認或完成資格

#### Scenario: 續作直接提供完整清單
- **WHEN** 使用者暫停後從記憶體 cache 或保存的 Review state 續作
- **THEN** 構件清單 SHALL 直接提供完整內容，不出現清單篩選選單
- **AND** 原來源分類、人工決策及確認 SHALL 沿原契約保存與重驗，不新增欄位、版本或轉換程序
