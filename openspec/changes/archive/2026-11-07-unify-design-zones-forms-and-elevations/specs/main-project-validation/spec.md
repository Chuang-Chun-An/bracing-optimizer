# 新設定的計算準備與跨區驗證

## 閱讀導航

- **P0 現在必讀（2 項）**：「計算準備問題只阻擋受影響的操作」「分區與托梁設定須由共同解析值驗證」。
- **P1 實作前閱讀**：[design.md](../../design.md) D4～D5、原 capability「驗證資料與計算前必須共用同一檢查報告」。
- **P2 需要時再讀**：原 [同高程連接](../../../../../specs/member-elevation-connections/spec.md)全案 gate 與結果驗證例外；可先跳過 Solver 搜尋。
- **分類**：基本工程 gate 沿既有 Engineering Hard Constraint；型式與材料準備範圍為操作契約，不改評分。

## MODIFIED Requirements

### Requirement: 計算準備問題只阻擋受影響的操作

全案基本 error SHALL 阻擋四種自動計算；一般 warning 不阻擋。v2 缺分區造成正式 Waler／Strut／Brace 無有效高程時 SHALL 仍依原全案缺高程工程 gate，不把缺值降成局部準備問題。已具有效高程但缺本種類型式、無自動目標、分區幾何／方向不合或材料無料長 SHALL 帶結構化操作／構件／分區範圍，只阻擋真正受影響的操作，不依中文訊息猜測。

單支圍令 SHALL 檢查目標 non-RC Waler 的圍令槽，全部圍令檢查全部參與 non-RC Walers，不略過缺型式／料長者；RC 原排除維持，但未知型式不能當作已確定 RC 而略過。分區支撐 SHALL 檢查該區全部參與支撐；單支支撐檢查目標單元及雙路 partner 的設定、既有分區幾何／鄰支資格。支撐必要端點 Waler 的相符型式須可解析，不把尚未選型式誤當空材料 fallback 推定 RC／Steel；不把未參與本次工程依賴的 Waler 型式缺漏擴大。固定鄰支的自動目標／料長問題不擴大成目標 gate。其他種類缺型式在本案沒有對應 Solver，不新增全案材料或搜尋阻擋，但其實際高程／有效關係／來源限制仍參與原工程 gate。

舊模式有高程且仍無新設定清冊者 SHALL 保留原計算準備語意，不強制因開新程式就選 v2 型式。空白材料原 fallback、Qty=0 可採購、無目標明示及原 shared／Jack／必要接點條件維持。Open／Save／草稿套用不套計算 gate；獨立結果驗證依既有受影響範圍繼續，不以某範圍不可驗證清除全部歷史或升級舊 proof。

#### Scenario: 缺型式不擴大到其他操作
- **WHEN** v2 全案高程／基本工程合法，A 區缺支撐型式但 W1 的圍令設定及料長完整
- **THEN** A 支撐自動計算 SHALL 停止，W1 不因 A 的型式準備問題停止；不要求建立不存在的斜撐／角撐型式

#### Scenario: 未分區造成缺高程仍全案阻擋
- **WHEN** v2 S5 未分區而沒有有效高程，使用者只算 W1
- **THEN** SHALL 依原全案工程 gate 停止，定位 S5 並指向設定入口，不藉 scoped 計算／cache 繞過

#### Scenario: 方向及固定鄰支
- **WHEN** A 區混向、B 區合法且全案基本工程合法，或固定鄰支只缺自動目標
- **THEN** SHALL 只阻擋 A 的相關支撐計算，B／合法 Waler 不擴大阻擋；固定鄰支仍按原實際排列與間距驗證

#### Scenario: RC、零庫存及無目標
- **WHEN** 只剩 RC、沒有工程構件或取消選取，或合法可採購材料 Qty=0
- **THEN** 前三者 SHALL 不建立可執行的相應計算；Qty=0 本身不拒絕，原空白材料備援不改

#### Scenario: 支撐目標不存在仍可算圍令
- **WHEN** 全案基本合法，S5 有效區域只有1～3但目標為[4]，W1 的計算準備皆合法
- **THEN** 驗證 SHALL 列出 S5 準備問題；單支 W1 與條件合法的全部圍令 SHALL 可繼續，S5 自動計算及包含 S5 的分區計算 SHALL 阻擋

#### Scenario: 未分區不阻擋其他合法分區
- **WHEN** 未轉換舊模式的 S5 未分區但已有有效高程且基本工程合法，Z2 準備完整
- **THEN** SHALL 保留只阻擋 S5 支撐計算的原行為；v2 未分區導致缺高程時仍依新條款的原全案工程 gate 阻擋

#### Scenario: 分區混向只阻擋相關支撐計算
- **WHEN** 基本資料合法但 Z1 混向，Z2 與 W1 的計算條件合法
- **THEN** Z1 支撐計算 SHALL 阻擋，Z2 與 W1 SHALL 不因 Z1 此準備問題而拒絕

#### Scenario: 材料準備依本次參與範圍
- **WHEN** 基本合法的 W2 指定規格沒有可採購料長，但 W1 與支撐計算條件合法
- **THEN** 單支 W1 與支撐 SHALL 可繼續，單支 W2 及包含 W2 的全部圍令 SHALL 阻擋，不自動略過 W2

#### Scenario: 固定鄰支不套自動目標gate
- **WHEN** 單支支撐重算的目標單元及必要幾何合法，固定已保存鄰支只有其自動目標不存在的準備問題
- **THEN** SHALL 保留既有固定鄰支資格與實際間距檢查，不因鄰支不參與本次搜尋的自動目標而阻擋目標單元

#### Scenario: 基本錯誤仍阻擋無關計算
- **WHEN** 全案存在非法引用、缺高程、雙路成員不足、Jack partner 不一致或可判定的斷點方向 error
- **THEN** 即使使用者只計算其他分區或 W1，SHALL 在執行前全案阻擋，不把基本錯誤降為局部準備提示

#### Scenario: 無目標與零庫存邊界
- **WHEN** 空專案、只剩 RC 圍令或使用者取消目標選取
- **THEN** SHALL 不宣稱可啟動相應自動計算且不建立可執行操作；有合法可採購料長但 Qty=0 的參與構件 MUST NOT 因零庫存被拒絕

## ADDED Requirements

### Requirement: 分區與托梁設定須由共同解析值驗證

驗證資料、自動／cache 計算、候選採用、人工重算與統一結果驗證 SHALL 讀取已採用設定的同一解析值，不從草稿、completed Review、歷史組值或舊個別投影取不同答案。分區同高程、typed 歸屬、角色相符及托梁獨立值 SHALL 可定位到具體設定；跨區工程關係以原同高程完全相等及幾何資格判斷，不要求同區。

同一共同驗證契約 SHALL 對每個非空 SharedLayoutGroup 解析兩個正式 Strut members，再解析其目前 zone assignment；任一未分區或不是同一有效 DesignZone SHALL 回報該 group 的雙路計算資格 error，包含 group ID、成員 ID 及分區／未分區資訊。即使兩區高程完全相同仍須拒絕；同區後繼續全部既有雙路資格，不增加 generic connection 同區條件。所有需要該 group 為有效雙路支撐的計算／cache／採用入口 SHALL 拒絕並定位；阻擋範圍沿本規格「計算準備問題只阻擋受影響的操作」的原基本工程 gate／operation readiness 分層，不新增另一套 validator，也不另擴大無相依合法操作的阻擋。

跨區設定 SHALL 可提交、關閉視窗及保存，驗證不得解除 SharedLayoutGroup、刪 pair、改 partner／pair origin 或自動搬移；歷史成果與選用沿既有保留＋pending。此結果只從目前 assignment、DesignZone 與 SharedLayoutGroup 推導，不保存 pair-zone／group owner 或失效旗標。使用者修正同區後 SHALL 重驗 current facts，其他資格全成立即恢復雙路計算資格，不須額外配對／建立 group／匯入／restore command，也不自動升級歷史 pending 成果判定。

托梁跨區失配 SHALL 明示托梁、實際關聯支撐／斜撐、分區與兩側高程；共用圍令失配明示唯一設定歸屬及跨區指定關係。驗證 SHALL 唯讀，不改分區、材料、高程、幾何、歷史、時間、dirty、cache 或自動選對象。無來源舊輔助 scalar 保留原語意，不新增未知來源 blocker。來源限制重建用同一目前設定，不沿固定舊高程製造有效限制。

#### Scenario: 多入口同一結果且不連動改值
- **WHEN** A 區改高程使 Beam1 或 A 區 W1 與 B 區 S1 的關係失配
- **THEN** 各入口 SHALL 回報一致的具體問題，不改 B／Beam1 值、同名來源或歷史選用；獨立結果驗證不對失配範圍發布通過

#### Scenario: 缺來源 scalar 仍可使用
- **WHEN** 舊案有人工 BeamPositions／角撐長度且沒有可證實實體來源
- **THEN** SHALL 沿原數值及範圍驗證，不為建立托梁清冊而新增 unknown source error
