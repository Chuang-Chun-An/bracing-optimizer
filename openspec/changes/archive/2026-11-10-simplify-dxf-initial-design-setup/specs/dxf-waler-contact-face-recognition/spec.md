# dxf-waler-contact-face-recognition 行為變更

## 閱讀導航

- **P0 現在必讀**：平面判側與正式拓撲分開，保留原 unique-first 及單一最外實體接觸面。
- **P1 實作前閱讀**：本檔全部修改條款及 scenarios；初始化總則見 [初始設定規格](../dxf-review-initial-design-settings/spec.md)，技術方案見 [design.md](../../design.md)。
- **P2 需要時再讀**：main spec 的其他既有 Requirements；本次不涉及的 Solver 評分、搜尋與輸出可先跳過。

## MODIFIED Requirements

### Requirement: 接觸面選擇必須先建立 member-to-Waler 關係

已分離雙圍令內，尚無 authoritative identity 的 terminal SHALL 先在原資格合格的實體 faces 上沿 terminal 朝 body 方向判斷唯一先接觸者，再使用 canonical relation。此限定例外不替換原已定 identity、不放寬其他 Waler competition。無連接伙伴可繼承方向，MUST NOT 繼承 connection；雙側無連接配置軸不宣稱 contact。

系統 MUST 先使用已完成的 immutable recognition facts 與 provisional Waler geometry，建立 Strut／Brace terminal 與每一支通過原平面幾何資格的 Waler source identity 的 candidate relation，再使用該 relation 所提供的方向證據判定各 Waler 的接觸側。判側查詢 SHALL 不分高程；正式 terminal topology SHALL 獨立沿原有效同高程 gate 建立，兩者不得共用一份未區分權限的候選集合。Candidate relation 只證明該 terminal 依既有幾何資格可能接近或連到該 Waler，並提供從該 Waler 朝 member 本體的方向；它 MUST NOT 單獨建立正式 terminal identity、endpoint 或 connection。

在正式同高程候選查詢內，當同一 terminal 只有一個合法候選時，系統 SHALL 另建立既有的唯一 terminal identity evidence。當正式同高程候選有兩個以上無法唯一區分者，系統 MUST 保留所有 competing identities、產生既有 blocking ambiguity，且 MUST NOT 選擇 winner；但每個合法候選 relation 仍可各自提供只供該 Waler contact-face finalization 使用的 side-only evidence。

不同 Waler source identity 即使平行、鄰近或 source geometry 部分重疊，也不得因接觸面選擇而被自動合併、替換或刪除。已由可靠 upstream context 唯一決定的 Waler source identity MUST 被保留；下游 contact-face finalization 只能解析該 identity 的正式表面，不得因另一支 Waler 較接近某個已投影 endpoint 而改派來源。

#### Scenario: BIM Strut 保留已選 Waler identity
- **WHEN** BIM Strut recognition 已以有限 provisional Waler context 唯一選定兩端 Waler source identities
- **THEN** 接觸面 finalization MUST 在相同 identities 上解析正式表面
- **AND** MUST NOT 因鄰近 Waler 到既有 endpoint 的距離更小而替換 identity

#### Scenario: 鄰近 Waler 不因接觸面決策被合併
- **WHEN** W7 與 W12 是不同 source identities 且彼此鄰近
- **THEN** 系統 MUST 分別保留兩支 Waler
- **AND** 接觸面決策 MUST NOT 自動合併、刪除或重新命名任一 Waler

#### Scenario: Terminal-to-Waler 關係不唯一
- **WHEN** 一個尚未具有可靠 Waler identity 的 member terminal 在正式同高程查詢內，對 provisional geometry 存在兩個無法唯一區分的合法關係
- **THEN** 系統 MUST 回報 blocking ambiguity
- **AND** MUST NOT 以 Waler ID、DXF handle、entity order 或 collection order 任選
- **AND** 每個合法 candidate relation SHALL 可保留只供其候選 Waler 使用的 side-only evidence

#### Scenario: Side-only evidence 不建立正式連接

- **WHEN** 一個 ambiguous terminal 的 candidate relation 已協助某支 Waler 選出正式接觸面
- **THEN** 該 terminal MUST 仍維持 identity unresolved
- **AND** 該 evidence MUST NOT 建立或修改該 member 的正式 endpoint、`FromWaler`、`ToWaler`、Candidate Point adoption、forbidden point、Project row 或 Solver input

#### Scenario: 雙圍令限定行為
- **WHEN** 同配對兩個合法 faces 有唯一先接觸順序
- **THEN** 系統 SHALL 使用前方子構件，無法排序／資格不符則不強選

#### Scenario: 異高程判側候選不增加正式競爭
- **WHEN** 0 mm member 正式唯一連接 W1，而 100 mm W2 也通過原平面 terminal 幾何資格
- **THEN** W2 SHALL 可取得只供判側的 relation，W1 的正式 identity 保持不變，MUST NOT 因 W2 增加正式 terminal ambiguity
- **AND** 相同 member 的既定正式 identity 不得被覆寫；判側查詢只描述另一目標 Waler 的幾何方向


### Requirement: 支撐側必須由 member 軸線朝構件本體的方向判定

對已建立 candidate relation 或唯一 identity relation 的 terminal，系統 MUST 以 provisional Waler 交會位置及 member 來源支持軸線，取得由該候選 Waler 朝 member 本體／另一端的方向，並以此方向判定該 Waler 的支撐側。member start/end 表示反轉不得改變結果。

系統 MUST NOT 以已完成 provisional projection 的 endpoint 到候選表面的最短距離、最接近數個全域 endpoints 的距離總和、所有 framing endpoints 的 centroid、浮點微差或 source entity order 決定支撐側。只有依既有 terminal candidate 資格與該 Waler 建立 relation 的 member evidence 才可參與；無關、僅在附近或未符合既有 candidate 資格的構件不得作為全域投票點。Candidate relation 的建立 MUST NOT 放寬既有 direct／axis-extension 幾何邊界或 tolerance。

平面資格 SHALL 使用原來源支持的有限軸線／合法 extension 與目標 envelope，不使用全圖「只要有一支附近支撐」的投票或無限延伸。不同高程 SHALL 不使幾何合格 relation 失去判側資格；原 unique-first／competing precedence 及退化方向門檻 SHALL 完整保留。異高程證據的數量 MUST NOT 以多數票取代原唯一性／衝突政策。

#### Scenario: Endpoint 已投影到 Waler reference axis
- **WHEN** member endpoint 已位於 provisional Waler reference axis，使兩側最外表面到 endpoint 的距離相同
- **THEN** 系統 MUST 仍由 member 軸線朝構件本體的方向選出支撐側
- **AND** MUST NOT 由相等距離的浮點表示差決定結果

#### Scenario: Member start/end 反轉
- **WHEN** 同一 member 的 start/end 表示反轉，但 WCS 軸線、terminal-to-Waler 關係與構件本體位置等價
- **THEN** 系統 MUST 得到相同的 Waler 支撐側與等價正式接觸面

#### Scenario: 無關構件不影響 Waler
- **WHEN** DXF 中新增、移除或重排一支與目標 Waler 沒有 terminal 關係的 Strut／Brace
- **THEN** 目標 Waler 的接觸側 MUST 保持不變

#### Scenario: 同一 terminal 對兩支候選 Waler 提供同側方向

- **WHEN** 一個 terminal 對 Waler A 與 Waler B 形成無法唯一區分的合法 candidate relations，且從 A、B 各自的 provisional axis 朝 member 本體均可得到可靠方向
- **THEN** A 與 B SHALL 各自取得可追溯至該 terminal 的 side-only evidence
- **AND** 兩份 evidence MUST NOT 被解讀為該 terminal 同時正式連接 A 與 B

#### Scenario: 退化方向不得作為 side evidence

- **WHEN** 某 candidate relation 的 Waler-to-member body vector 對該 Waler 法向分量絕對值 `<= endpoint_tolerance_mm`
- **THEN** 該 relation MUST NOT 參與該 Waler 的接觸側選擇
- **AND** 系統 SHALL 保留既有無可靠側向證據的 failure semantics

#### Scenario: 第二層以第一層支撐選實體外緣
- **WHEN** 100 mm 圍令只有 0 mm member 的合格平面 relation，可靠方向唯一指向同一側
- **THEN** SHALL 選目標圍令自身該側的最外實體外緣，MUST NOT 複製另一支圍令的座標或把來源中軸宣稱為接觸面

#### Scenario: 不分高程仍有衝突或沒有證據
- **WHEN** 平面 authoritative 證據在兩側衝突、全部退化或不存在
- **THEN** SHALL 維持原 unresolved／ambiguous 及人工正式化流程，不以高程、ID、第一個結果或浮點微差強選


### Requirement: 下游正式幾何與診斷必須使用同一接觸面 truth

接觸面決策完成後，正式 Waler geometry、已選定 Waler identity 的 contextual Strut endpoints、Brace-to-Waler connection、CandidatePoint、association、validation 與 diagnostics MUST 使用同一份 finalization outcome。系統不得在不同 downstream path 重新推導第二套支撐側規則，亦不得同時保留 provisional centerline 與 selected face 作為兩套正式連接 truth。

接觸面 finalization 失敗時，來源辨識 facts MUST 保留以供 Preview／Review，但不得將未完成的正式 Waler connection 提交至 Project。既有 committed ProjectDataModel 與 Solver result MUST 保持不變，直到 staged DXF Review 被合法完成。

接觸面成功 SHALL 只發布一份 Waler 正式幾何；正式 endpoints、CandidatePoint adoption、associations 與工程限制仍只消費同高程 terminal topology。跨高程 side-only evidence SHALL 可追溯來源，但不是正式連接證明，也不得寫入 member 正式拓撲欄位。重新辨識及重建 cache SHALL 同時尊重目前幾何、用途、高程、排除、人工決策與判側政策，不能沿用舊政策的 verdict。

#### Scenario: Contextual Strut endpoint 使用最終表面
- **WHEN** BIM contextual Strut 已選定一支具有可靠 envelope 的 Waler identity，且接觸面成功 finalization
- **THEN** 該 Strut formal endpoint MUST 位於該 Waler 的最終接觸面
- **AND** CandidatePoint 與 connection diagnostics MUST 指向相同 Waler identity 與同一正式位置

#### Scenario: 接觸面失敗不提交 Project
- **WHEN** Waler 接觸面產生 blocking ambiguity 或 validation failure
- **THEN** 該 unresolved DXF Review MUST NOT 完成正式 Project import
- **AND** 既有 committed Project input 與 Solver result MUST 保持不變

#### Scenario: 高程變更重驗關係而不創造副作用
- **WHEN** 跨高程證據已協助 W2 選側，之後使用者將 member 改為與 W2 同高程
- **THEN** SHALL 以目前正式候選重新檢核唯一性及有限交點，不直接把 side-only relation 升級為連接；成功後所有 downstream 使用同一 finalization outcome

