# member-elevation-connections 行為變更

## 閱讀導航

- **P0 現在必讀**：跨高程只借判側；正式同高程條件及無副作用邊界。
- **P1 實作前閱讀**：本檔全部修改條款及 scenarios；初始化總則見 [初始設定規格](../dxf-review-initial-design-settings/spec.md)，技術方案見 [design.md](../../design.md)。
- **P2 需要時再讀**：main spec 的其他既有 Requirements；本次不涉及的 Solver 評分、搜尋與輸出可先跳過。

## RENAMED Requirements

- FROM: `### Requirement: 候選與方向證據只能使用同高程構件`
- TO: `### Requirement: 正式候選與平面判側證據必須分開`

## MODIFIED Requirements

### Requirement: 同高程是必要條件而非連接保證

Waler、Strut、Brace、CornerBrace、Beam 之間的正式連接與工程關聯 SHALL 先要求參與構件有有效中心高程，且保存的整數 mm 完全相等，再依原有適用幾何規則成立。差 `1 mm` 即不同高程；MUST NOT 使用平面距離容差、浮點 epsilon、四捨五入或材料／來源組別代替相等判斷。缺值或 requires_review 值 MUST NOT 視為零或有效同高程，包括雙方皆空白。系統 MUST NOT 因同高程而繞過既有有限範圍、方向、唯一性、材料資料合法性或整支原子條件，也 MUST NOT 新增材料與構件種類的配對限制。

圍令接觸側的平面判讀 SHALL 依「正式候選與平面判側證據必須分開」使用有界跨高程 side-only evidence；它不是本條定義的正式連接或工程關聯。該例外 MUST NOT 改寫正式 identity、endpoint、From／To、CandidatePoint 採用、forbidden points、Beam／CornerBrace association 或 Solver 限制。

#### Scenario: 完全相等與一毫米差
- **WHEN** 兩支構件分別保存 `-3500/-3500 mm` 或 `-3500/-3501 mm`，且 XY 條件相同
- **THEN** 第一組 SHALL 可繼續幾何檢查，第二組 MUST NOT 建立正式連接或其效果

#### Scenario: 同高程但幾何不成立
- **WHEN** 高程相同，但只有無限延長線交點或存在原有多解
- **THEN** SHALL 維持該關係原有 unresolved／ambiguous 行為，不以高程相同補成連接

#### Scenario: 雙方缺值
- **WHEN** 舊資料兩構件均缺高程
- **THEN** SHALL 保留缺值並提示設定，不認定兩者已滿足工程同高程

#### Scenario: 判側成功仍不是跨高程連接
- **WHEN** 0 mm 支撐的合格平面證據協助 100 mm 圍令選出實體外緣
- **THEN** 該圍令 SHALL 可取得正式接觸面，但支撐 MUST NOT 因此連至該圍令或對其產生禁接點


### Requirement: 正式候選與平面判側證據必須分開

正式連接候選、terminal competition、BIM Strut contextual finite span 與候選點來源 SHALL 在最近、unique／competing、多解及 XY 合併前篩除不同高程對象。Waler 接觸面另以通過原平面 terminal 幾何資格的 member 建立判側證據；此查詢 SHALL 不分高程，只授權選出該 Waler 來源 envelope 的實體外緣。不同高程的平面 overlap MUST NOT 單獨造成工程 duplicate／significant-overlap／terminal-competition blocker。相同高程的原有 blockers、severity 與幾何條件 SHALL 維持。

unique evidence 優先、competing evidence 的有限判側權限及 member verdict 不反向撤銷已消費方向證據的單向流程 SHALL 維持。不同高程的 side-only evidence SHALL 只供接觸面選側，MUST NOT 流入正式 terminal competition 或任何關聯／限制；不同 members 中同 XY 的候選點 SHALL 可各自存在。

#### Scenario: 排除其他平面後唯一
- **WHEN** terminal 平面上有兩個合格 Waler，但只有一個與 host 同高程
- **THEN** SHALL 只在同高程集合依原有規則判斷唯一性，不保留另一高程造成的正式連接競爭；另一高程只有通過獨立平面幾何資格才可提供 side-only 判側證據

#### Scenario: 同平面仍兩解
- **WHEN** terminal 有兩個同高程且同樣合格的 Waler
- **THEN** SHALL 維持原 ambiguity，不以組別、材料、ID 或列表順序選一個

#### Scenario: 側向幾何相同但高程不同
- **WHEN** 只有不同高程 member 通過目標圍令的平面 terminal 資格，且依原 unique-first 政策有唯一可靠側向
- **THEN** SHALL 以該證據選接觸側；其高程、用途及來源仍可追溯，正式關係維持未連接

#### Scenario: 其他高程不能搶走既有正式身分
- **WHEN** terminal 已正式指向同高程 W1，另有不同高程 W2 與其平面重疊
- **THEN** W2 SHALL 可依平面資格獨立取得判側證據，但 MUST NOT 改派 W1 的 terminal、延長／移動該 member 或製造 W2 的連接競爭

