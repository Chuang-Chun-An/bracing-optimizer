# 圖塊重複幾何略過的有限組別例外

## 閱讀導航

- **P0 現在必讀**：「不同組的來源不得被去重合併」中的 raw-source 唯一例外，以及跨組／既有獨立來源保護情境。
- **P1 實作前閱讀**：[新 capability](../dxf-waler-block-line-suppression/spec.md)「只有相同圍令用途的原始頂層 LINE 才適用」、「已有獨立資料的來源必須保留」及 [設計](../../design.md)「來源分類與既有工程流程的責任邊界」。
- **P2 需要時再讀**：主規格 `member-elevation-connections` 的來源整合／候選／連接契約、`dxf-rc-waler-hatch-recognition` 與 `dxf-waler-overlap-diagnostics`。這些是沿用的正式行為，不是本案新增驗收；編號、UI 與 Solver 細節可先跳過。

## MODIFIED Requirements

### Requirement: 不同組的來源不得被去重合併

不同組、不同來源的圍令 SHALL 保留各自候選／正式構件或待修項目，即使平面軸線／外框在原 duplicate 容差內等價，MUST NOT 因跨組去重遺失來源或組別。每支圍令 SHALL 使用共同且唯一的 Waler 識別碼，組別 MUST NOT 由識別碼推定；group 本身 MUST NOT 豁免其他既有工程驗證或選定 winner。

除下述 raw top-level LINE 例外，既有 source preservation、source consolidation、HATCH claim、connected LINE merge、outline／centerline／rail consolidation、envelope／topology、candidate dedup、duplicate／overlap／terminal competition、connection 及 Strut／Brace finalization SHALL 繼續依原來源 scope 與各自正式契約。共同 extraction／geometry normalization 及不遺失來源的純計算 SHALL 可共用；來源自身 rejection、排除及 diagnostics SHALL 沿原語意，不以隱藏畫面替代原驗證。原 source／root／layer scope MUST NOT 因本例外擴及其他來源整合。

既有工程高程行為 SHALL 僅沿用以下主規格，不由本 change 重述為新的 elevation-aware consolidation：

- `member-elevation-connections`：「來源整合須保留高程隔離並取消來源拆分入口」、「同高程是必要條件而非連接保證」、「候選與方向證據只能使用同高程構件」。
- `dxf-rc-waler-hatch-recognition`：「HATCH 與等價外框 LINE 不得產生重複辨識」。
- `dxf-waler-overlap-diagnostics`：「重大共線重疊必須產生來源診斷」、「競爭關係必須升級為 blocking error」。

本 change MUST NOT 新增、刪除或重定義上述工程流程的 elevation eligibility、validation ordering，亦 MUST NOT 改變既有 missing／collision／requires_review 處置、blocker、diagnostic code／severity／identity 或適用範圍。這些正式規則的引用不是本 change 的新增實作或新增工程驗收責任。

本 change 唯一新增的 source-destructive exception SHALL 是 `dxf-waler-block-line-suppression` 所定義的 raw top-level LINE AUTO_SUPPRESS。只有 LINE 無任何 protected independent／manual／persisted facts、與 root 同合法 Waler source usage／group、root 自身第一輪 finite source envelope 唯一可靠、LINE 100% contained，且與 root 實際已確認的有限 source boundary／envelope segment geometry-equivalent 時，才 SHALL 在 loose-line recognition 前略過。只可使用 `NUMERICAL_GEOMETRY_PRECISION_MM = 1e-6 mm`，不得用 5／25／50 mm 擴大。

此 AUTO_SUPPRESS eligibility SHALL NOT read or compare elevation value/status；LINE 的既有 elevation record 僅因紀錄存在而構成 protection，invalid／mismatched／colliding／requires_review 資料亦優先保護。Material、contact face 及 root active／excluded SHALL NOT 參與該資格。例外可在同用途不同 CAD layer 判斷，但 MUST NOT 跨 `waler`／`waler_secondary`；MUST NOT 形成 owner、合併 block source handles、建立 member／elevation subject／人工 exclusion 或恢復 excluded root 的正式工程效果。

以下七個既有 Scenario 因 MODIFIED 完整取代規則保留原名稱；工程內容改以具名主規格引用，不代表新增實作或新增高程驗收。

#### Scenario: 平面等價但分屬兩組

- **WHEN** 兩個獨立圍令來源平面等價但 source usage／group 不同
- **THEN** 系統 SHALL 保留各來源與組別；其他整合及工程檢查沿用 `member-elevation-connections`「來源整合須保留高程隔離並取消來源拆分入口」，本 change 不新增或重定義高程 eligibility

#### Scenario: 同組去重維持原行為

- **WHEN** 同組來源進入既有外框／中心線整合或 candidate dedup
- **THEN** 系統 SHALL 沿用原 source scope、provenance 與 `member-elevation-connections`「來源整合須保留高程隔離並取消來源拆分入口」；MUST NOT 藉本例外新增／移除其高程 filter

#### Scenario: 平面完全重疊的兩組可保留但既有 blocker 仍有效

- **WHEN** 不同組的既有獨立圍令來源 XY 完全重疊
- **THEN** 來源保護、blocker 及連接 SHALL 沿用 `member-elevation-connections`「來源整合須保留高程隔離並取消來源拆分入口」、「同高程是必要條件而非連接保證」、「候選與方向證據只能使用同高程構件」與既有 overlap diagnostics，不由本案重寫
- **AND** 系統 MUST NOT 以組別或 raw-source 例外繞過原工程驗證

#### Scenario: 跨組等價 HATCH 不 suppression 另一組來源

- **WHEN** 一組的 LINE／outline 與另一組 HATCH 平面等價
- **THEN** 原 HATCH claim 與 source scope SHALL 沿用 `dxf-rc-waler-hatch-recognition`「HATCH 與等價外框 LINE 不得產生重複辨識」及既有來源契約；本 change MUST NOT 用 block-line 例外跨組消除來源或增減其 elevation filter

#### Scenario: 組內 LINE 與外框整合不得取用另一組證據

- **WHEN** 多組 LINE endpoints 相接或 rails／outline 等價，進入一般來源整合
- **THEN** 系統 SHALL 沿原 group／source／root／layer scope 及 `member-elevation-connections`「來源整合須保留高程隔離並取消來源拆分入口」，MUST NOT 將本案 raw-source 例外擴成一般 consolidation 授權或新高程政策

#### Scenario: 同組 HATCH boundary evidence 維持原有 suppression

- **WHEN** 既有 HATCH 規則認定某同組 LINE／POLYLINE 為 boundary evidence
- **THEN** 系統 SHALL 沿用 `dxf-rc-waler-hatch-recognition`「HATCH 與等價外框 LINE 不得產生重複辨識」及原生命週期，包括原會 claim evidence 的 failed／ambiguous／excluded 情況；本案不重定義其高程或幾何 eligibility

#### Scenario: 不以組別解除競爭

- **WHEN** 既有 terminal competition 涉及不同組圍令
- **THEN** 系統 SHALL 沿用 `dxf-waler-overlap-diagnostics`「競爭關係必須升級為 blocking error」與 `member-elevation-connections`「候選與方向證據只能使用同高程構件」，不由本 change 新增 same-elevation-first 流程或改寫 blocker
- **AND** group MUST NOT 選定 winner 或解除原有工程驗證

#### Scenario: 圖塊範圍略過不跨組

- **WHEN** LINE 與 root 的有限邊界幾何等價且完整包含，但兩者 source usage／group 不同
- **THEN** 本 capability MUST 保留 LINE 走原流程，不跨第一／第二層 AUTO_SUPPRESS

#### Scenario: 同組原始 LINE 可在不同 CAD 圖層略過

- **WHEN** 不同 CAD layer 同屬合法 source usage，原始 LINE 無任何既有獨立資料，且可靠 finite envelope、containment 與實際有限邊界等價皆成立
- **THEN** 系統 SHALL 依新 capability 略過 LINE，block identity 與其他來源整合 scope SHALL 保持

#### Scenario: 舊獨立來源不套用圖塊優先例外

- **WHEN** LINE 有獨立 identity、binding、高程紀錄或人工／保存資料，即使失配／碰撞／待確認且與圖塊邊界等價
- **THEN** 系統 MUST 保留來源及既有資料，原 validation 照常，不使用 raw-source 例外消除它們

#### Scenario: 同組內部非等價線仍保留

- **WHEN** 同用途 LINE 完整在可靠區域內，但不與 root 實際有限 boundary／envelope segment 等價
- **THEN** 系統 MUST 保留原散線流程，不以本例外建立 block ownership

#### Scenario: 圖塊高程不是重複幾何資格

- **WHEN** 原始幾何／用途及 LINE 保護事實不變，而 root 高程缺失、待確認或碰撞
- **THEN** 本項 raw-source AUTO_SUPPRESS 結果 SHALL 不受影響，既有工程高程行為 SHALL 依原主規格處理
