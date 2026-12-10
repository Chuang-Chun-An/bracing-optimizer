# Spec Delta

## 閱讀導航

- **必讀**：本文件修改 R3「方向 seed 須基於 continuous support 且完整列舉」；核心行為是先證明 RailTrack window 合法，再判斷 maximality。
- **條件式閱讀**：實作數值邊界時讀「25 mm 等號與 1 ULP 邊界」；驗證旋轉圖塊時讀「Nested Block 世界座標」；檢查 determinism 時讀「順序及方向不影響視窗集合」。
- **可先跳過**：主規格 R4–R9 及 visible-length、Terminal／Ownership、relationship、repair與 persistence規格；本 delta 不修改其規則。

## MODIFIED Requirements

### Requirement: R3 方向seed須基於continuous support且完整列舉

核心 SHALL在graph intersection splitting之前，以長度`>=100.0 mm`的maximal continuous physical support（exact union或visible-finite-support R2已證明之既有代表）提供方向seed；小於100mm者不得獨立seed，但 SHALL沿既有規則加入已成立方向。Direction、normal及代表支持 SHALL依physical geometry deterministic決定，不依原ID／handle、multiplicity或entity order；既有方向差`<=2°`、normal spread`<=25.0 mm`、完整track-window與track-pair列舉 SHALL保留。

每個RailTrack window MUST在同一候選方向frame中，以所有member的全部有限端點證明normal spread `<=25.0 mm`後才成為valid window。Set maximality MUST只在valid windows之間判定；尚未驗證或已因完整有限端點、方向或其他既有window條件失敗的超集合，MUST NOT刪除、遮蔽或取代其中仍合法的singleton／子視窗。對同一合法方向hypothesis，系統 SHALL保留全部inclusion-maximal valid windows及其既有deterministic track identities；嚴格包含於另一個valid window的同方向子集合 MAY依既有maximality規則移除。

`25.0 mm`邊界 MUST使用既有binary64有限幾何直接比較：完整spread等於`25.0 mm` SHALL合法，`math.nextafter(25.0, +∞)`及任何更大的正超界 SHALL不合法。系統 MUST NOT以epsilon、rounding、quantization、座標大小、Block transform、名義寬度、root／handle或第一端點特例放寬此邊界。Window validity、maximality及輸出ordering SHALL不受source輸入順序、有限線起終點方向或等價nested Block traversal順序影響。

核心 MUST NOT以first-fit、first seed、longest-only、固定80% projection overlap、端板必要條件或graph小edge重新套seed而漏掉合法hypothesis。最長support只是已成立hypothesis的代表方向規則，不得成為刪除其他非等價方向的規則。恢復的RailTrack只 SHALL進入既有pair／Body／downstream gates；它本身不得授權Body selection、formal CornerBrace、Terminal、Ownership或relationship winner。

#### Scenario: 600與8乘75
- **WHEN** 同一600mm可見支持分別為一段、8×75mm exact adjacent或正反向混合fragments
- **THEN** 核心 SHALL得到相同合法方向與幾何hypotheses；其他工程證據相同時不因75mm fragments失去body

#### Scenario: 100mm等號與graph切分
- **WHEN** maximal support恰100mm，branch使下游graph分成兩條50mm edges
- **THEN** support SHALL仍可提供seed；真正小於100mm的獨立supports不得靠跨gap相加取得seed

#### Scenario: Normal windows存在多個合法解
- **WHEN** physical supports的offsets為0、20、40mm
- **THEN** SHALL保留所有合法非等價windows，包括{0,20}與{20,40}，不得合併spread40mm或選第一個window

#### Scenario: 無效超集合不得刪除合法子視窗
- **WHEN** 一個由第一端點形成的較大window在完整有限端點frame中spread大於25mm，但其中singleton或較小member集合的完整spread仍`<=25.0 mm`
- **THEN** 較大window MUST被拒絕，且每個未被其他valid window嚴格包含的合法子視窗 SHALL仍形成RailTrack hypothesis
- **AND** 系統 MUST NOT因較大window曾被視為maximal而遺失其合法members

#### Scenario: 斜線末端使大視窗超界
- **WHEN** 一條方向差`<=2°`的有限斜線與其他supports在第一端點落入25mm，但其另一端使整組完整spread大於25mm
- **THEN** 包含該斜線的超界window MUST被拒絕
- **AND** 不含該斜線且完整spread合法的子視窗 SHALL依valid-window maximality保留

#### Scenario: 25 mm等號與1 ULP邊界
- **WHEN** 兩個或多個members的全部有限端點normal spread分別為`math.nextafter(25.0, 0.0)`、`25.0`及`math.nextafter(25.0, +∞)`
- **THEN** 前兩者 SHALL可形成valid window，後者 MUST被拒絕
- **AND** 後者不得因座標轉換誤差、epsilon或rounding被提升為合法

#### Scenario: Exact同線短support與長support
- **WHEN** 小於100mm的短support與已合法seed的長support在同一方向hypothesis中形成完整spread`<=25.0 mm`的valid window
- **THEN** 短support SHALL可加入該window且不必重新取得seed資格
- **AND** 若包含它的另一個超集合無效，該無效超集合不得刪除此valid window

#### Scenario: 順序及方向不影響視窗集合
- **WHEN** 相同finite supports改變輸入順序、反轉任意線段起終點或改變等價source traversal順序
- **THEN** valid windows、maximal member sets、RailTrack identities及deterministic ordering SHALL保持等價

#### Scenario: Nested Block世界座標
- **WHEN** 相同local fragments經nested Block transform投影為world finite endpoints，且world frame中一組spread`<=25.0 mm`、另一組spread`>25.0 mm`
- **THEN** 系統 SHALL只依world finite geometry保留前者並拒絕後者
- **AND** MUST NOT因transform深度、local座標或root identity改變25mm邊界

#### Scenario: 恢復Track不跳過後段規則
- **WHEN** valid-subwindow規則恢復先前遺失的RailTrack及其pair／Body hypothesis
- **THEN** 該hypothesis SHALL仍完整通過既有width、coverage、visible-length、relationship、Terminal、Ownership及Body selection規則後才可成為formal CornerBrace
- **AND** 系統 MUST NOT僅因其來自恢復的valid window而優先選擇或正式化
