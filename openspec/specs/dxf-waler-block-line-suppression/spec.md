# 圍令圖塊重複 LINE 自動略過規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「散線必須整條位於實際有限範圍內」、「散線還必須與圖塊實際有限邊界等價」、「已有獨立資料的來源必須保留」。包含只是必要條件，不能單獨決定略過。
- **P1 實作前閱讀**：其餘 Requirements，特別是用途與高程不參與、排除／續作及追溯；方案見 [design.md](../../changes/archive/2026-11-03-suppress-lines-contained-in-waler-blocks/design.md) D1～D6。
- **P2 需要時再讀**：[組別規格](../dxf-waler-level-groups/spec.md)、主規格 `member-elevation-connections` 及 `member-elevation-persistence`。Solver、材料配置及其他角色辨識細節可先跳過。

## Purpose

定義圍令圖塊來源幾何被獨立頂層 LINE 重複表達時的自動略過契約：保護既有獨立資料後，僅在相同合法用途、可靠有限區域完整包含及實際有限邊界幾何等價全部成立時略過；保留非重複線、原始追溯及排除／保存續作語意，高程不參與略過資格。

分類：本 capability 是 DXF Recognition Engineering Policy／可觀察來源分流契約，不是 Solver Preference、材料限制或新的高程工程規則。等價只使用數值正規化精度，不新增接近 heuristic。

責任邊界：本 capability 唯一新增行為是 raw top-level LINE 的重複來源表示略過。已獨立 source／member 的來源整合、HATCH claim、candidate dedup、duplicate／overlap／competition、connection 及高程處置 SHALL 沿既有主規格；本 capability MUST NOT 新增、移除或重定義其 elevation eligibility、重排 elevation／geometry validation，或改變 missing／collision／requires_review 的既有處置。具體正式責任僅引用 `member-elevation-connections`「來源整合須保留高程隔離並取消來源拆分入口」、「同高程是必要條件而非連接保證」、「候選與方向證據只能使用同高程構件」，及既有 HATCH／overlap diagnostics 契約；不在本案另設工程高程驗收。下列高程相關情境只驗證本項 eligibility 不讀值／狀態、既有資料保護與未覆寫原契約。

## Requirements

### Requirement: 圖塊必須先以自身來源完成一次辨識

系統 SHALL 沿用既有圖層用途與 WCS 展開，僅以同一圍令 root INSERT 的來源幾何完成一次第一輪候選／envelope 辨識，固定其完整來源身分、來源軸、外緣、寬度、有限端部及可匹配的實際 boundary／envelope segments。只有唯一可靠、非退化、有限且無自交的來源區域 SHALL 可提供本 capability 的幾何證據；圖塊外 LINE MUST NOT 修復、選擇或改變它。

現有一個 root 最多一支 Waler 契約 SHALL 保持。無唯一 envelope、未知寬度單線、零面積、無可靠端部等 SHALL 保留原問題且不提供略過證據；MUST NOT 以 AABB、名稱、材料或外部線補範圍。高程值／狀態、材料、contact face 與 root active／excluded SHALL NOT 作為本項原始幾何資格條件；既有正式工程驗證仍照常生效。

#### Scenario: 圖塊只分析一次且不接收散線

- **WHEN** 圖塊自身來源可建立唯一可靠有限區域及實際邊界，且有符合全部略過條件的 LINE
- **THEN** 系統 SHALL 重用首次來源結果，不重新跑圖塊候選／envelope 辨識
- **AND** MUST NOT 加入散線 handles、改外緣／軸／寬度／端部或提交第二支 Waler

#### Scenario: 來源範圍無解或歧義

- **WHEN** 圖塊原始幾何無法唯一建立有效有限 envelope
- **THEN** 系統 MUST NOT 以該圖塊略過 LINE，且 SHALL 保留原 unresolved／ambiguous 診斷

#### Scenario: 正式工程條件未通過但來源幾何可靠

- **WHEN** 圖塊有可靠來源 envelope，尚缺高程、其高程為 requires_review／collision，或材料／接觸側未確認，而 LINE 沒有受保護資料且符合全部幾何條件
- **THEN** 原始重複 LINE SHALL 仍可 AUTO_SUPPRESS，MUST NOT 以那些正式工程條件阻止幾何略過
- **AND** 圖塊原有高程／材料／contact-face 問題 SHALL 保留，不因略過而通過或升為 formal

### Requirement: 散線必須整條位於實際有限範圍內

完整包含 SHALL 是略過的必要條件，MUST NOT 是充分條件。系統 SHALL 用第一輪已確認兩側外緣及有限端部界線形成的實際區域，檢查整條 LINE，包含邊界。任一線段部分在外且偏差超過數值精度時，SHALL 保留整條，不切段、不只略過重合部分。

系統 MUST NOT 以世界座標 AABB 或僅兩端在內取代整條線覆蓋判定。旋轉／非矩形 SHALL 依實際區域；無法可靠建立區域時不略過，不補矩形。唯一允許的邊界數值等價 SHALL 為既有 `NUMERICAL_GEOMETRY_PRECISION_MM = 1e-6 mm`，等號包含；5／25／50 mm 等辨識／分組容差 MUST NOT 外擴區域。

#### Scenario: 邊界重合亦為完整包含

- **WHEN** 未受保護的同用途頂層 LINE 整條位於可靠有限區域的邊界上，且與實際已確認的有限 boundary segment 幾何等價
- **THEN** containment 與 geometry equivalence SHALL 皆成立，符合其餘條件才 SHALL AUTO_SUPPRESS
- **AND** 方向反轉或不超過數值精度的端點尾差 MUST NOT 改變結果

#### Scenario: 範圍內但不與圖塊自身邊界等價

- **WHEN** 未受保護頂層 LINE 100% 位於有效 block region 內，但不與任何 root 第一輪實際已確認的有限 boundary／envelope segment 幾何等價
- **THEN** 系統 MUST 保留 LINE 並送原 loose-line recognition
- **AND** MUST NOT 僅因 containment、相同 Waler usage 或圖塊存在而略過，也不得用最近 boundary、材料寬度或辨識接近容差補成等價

#### Scenario: 部分重合但超出端部

- **WHEN** LINE 一段重合，另一段超出圖塊有限端部且超出量大於數值精度
- **THEN** 系統 SHALL 保留整條，不切段、不截短；部分 overlap MUST NOT 被宣稱為有限幾何等價

#### Scenario: 位於旋轉包圍框空白區

- **WHEN** LINE 在圖塊 AABB 內但不完全位於實際旋轉區域
- **THEN** containment SHALL 不成立，LINE MUST 保留

#### Scenario: 端點都在內但中段越界

- **WHEN** 有效非矩形區域中 LINE 兩端在內、但中段在外且超過數值精度
- **THEN** 系統 MUST 判定不完整包含並保留整條

#### Scenario: 不向外收取相差 28 mm 的線

- **WHEN** LINE 位於圖塊外側 28 mm，即使平行且端部對應
- **THEN** 系統 MUST 保留，不用既有接近容差、材料尺寸或邊界搜尋補成包含／等價

### Requirement: 散線還必須與圖塊實際有限邊界等價

geometry equivalence SHALL 是另一項必要條件。LINE SHALL 對應至少一條同 root 第一輪已確認、實際有來源支持的有限 boundary／envelope segment；兩者的有限端點及雙向線段覆蓋 SHALL 在 `1e-6 mm`（含等號）內相符，方向反轉 SHALL 等價。只有整條 LINE 貼在邊界的一小段、或包含邊界但向外延伸，MUST NOT 視為有限範圍等價。

匹配 MUST 是 source-faithful：虛擬端部閉合線、拓撲補線、中心線加材料寬度、人工正式工程線或臨時拼接的數條邊 MUST NOT 冒充實際已確認 segment。既有第一輪正規化 segment 只有在本身具完整實際來源支持時才 SHALL 可匹配，不為本案新增合併／補線。MUST NOT 用 50 mm grouping／dedup、25 mm collinearity、5 mm recovery、材料、最近距離、layer name 或 W* ID 推論等價。

#### Scenario: 完全重合與方向反轉

- **WHEN** LINE 與某實際有限邊界的兩端及雙向覆蓋相符，方向相同或相反，數值偏差均 <= 1e-6 mm
- **THEN** geometry equivalence SHALL 成立；仍須另行通過 protection、用途及完整包含才可略過

#### Scenario: 超過數值精度的平行偏移

- **WHEN** LINE 平行且在區域內，但與所有實際邊界偏移 > 1e-6 mm
- **THEN** geometry equivalence SHALL 不成立，LINE MUST 保留，即使偏移小於 5／25／50 mm

#### Scenario: 內部斜線與內部另一位置的平行線

- **WHEN** LINE 完整位於區域內，卻是斜穿內部或平行於長邊但位置不同
- **THEN** 系統 MUST 保留，不把 containment 轉為 block ownership

#### Scenario: 邊界短子段與向外延伸線

- **WHEN** LINE 只覆蓋某實際邊界的真子段，或比該邊界更長，且端點／覆蓋差異 > 1e-6 mm
- **THEN** 系統 MUST 判定有限範圍不等價，不以單向覆蓋、部分重疊或截短來略過

#### Scenario: 匹配另一條實際邊界

- **WHEN** LINE 與同 root 的另一條實際已確認有限邊界等價，而非目前顯示接觸面
- **THEN** 等價 SHALL 仍可成立，不以 formal／provisional contact face 選定單一可匹配邊

#### Scenario: 虛擬端部不能作匹配證據

- **WHEN** 區域建構或既有 topology 有一條虛擬閉合線，但該位置沒有實際已確認來源 segment
- **THEN** LINE MUST NOT 僅因與虛擬線重合而通過 geometry equivalence

#### Scenario: 旋轉與大 WCS 座標

- **WHEN** 等價線段及 block 同步旋轉、平移至大 WCS 座標，有限幾何保持相同
- **THEN** 判定 SHALL 保持一致，只使用 mm 的數值精度，MUST NOT 因世界座標大小改用較寬辨識容差

### Requirement: 只有相同圍令用途的原始頂層 LINE 才適用

系統 SHALL 依序檢查支援的獨立頂層 LINE、既有資料 protection、相同合法 source usage／group、可靠 root finite envelope、完整 containment、有限 segment geometry equivalence；任一失敗 SHALL 保留，全部成功才 SHALL AUTO_SUPPRESS。protected LINE 沿其原決策及 validation，不強制恢復人工已排除來源；其餘保留 LINE 走原 loose-line recognition。

本 capability MUST NOT 處理圖塊子圖元、其他 root INSERT、POLYLINE、LWPOLYLINE、MLINE、HATCH、文字或其他角色。同組不同 CAD layer SHALL 可比較；`waler`／`waler_secondary` MUST 分開，不放寬其他來源整合的 layer／root scope。

**Elevation SHALL NOT participate in automatic block-line geometry suppression eligibility.** 系統 MUST NOT 比較或讀取 block／LINE 高程值／狀態決定略過、補零、建立高程 subject、啟用既有非 active 紀錄或更改 compatibility。Material 與 contact face SHALL 亦不參與。本項只以 LINE 既有高程紀錄的存在作 protection evidence；不比較紀錄數值或以有效狀態篩選保護。所有原工程高程／材料／contact-face validation SHALL 保持。

#### Scenario: 跨圍令用途組別不能略過

- **WHEN** LINE 與圖塊邊界幾何等價但 source usage 不同
- **THEN** 系統 MUST 保留 LINE，不跨第一／第二層吞掉來源

#### Scenario: 同組不同 CAD 圖層

- **WHEN** LINE 與圖塊在不同 CAD layer，但 source usage 相同，且所有保護／幾何條件通過
- **THEN** 系統 SHALL 可略過 LINE，不用 layer name 猜測等價或新增工程組別

#### Scenario: 不吞其他來源型別或工程角色

- **WHEN** 區域內有托梁、支撐、輔助線、另一圖塊或獨立 POLYLINE
- **THEN** 本 capability MUST NOT 略過或改寫它們

#### Scenario: 圖塊高程變更不改幾何資格

- **WHEN** 原始幾何、用途及 LINE 保護事實不變，圖塊高程由有值變缺值、requires_review 或碰撞
- **THEN** 本能力的幾何略過結果 SHALL 不變，既有高程問題 SHALL 仍有效
- **AND** MUST NOT 為略過恢復高程紀錄或把缺值當零

### Requirement: 已有獨立資料的來源必須保留

權限 SHALL 固定為 **existing independent／manual／persisted source facts > automatic block geometry suppression > ordinary loose-line recognition**。LINE 只要有任何既有獨立／人工／保存資料，MUST PROTECT，不得 AUTO_SUPPRESS，即使完整包含且幾何等價。

保護 SHALL 至少涵蓋 independent member identity、source binding、elevation record（不論值／狀態）、manual engineering line、manual material override、confirmation、exclusion decision、saved independent source record、composite source membership 及其他現有正式人工／來源 identity facts。複合來源任何 handle 命中 SHALL 保護完整來源集合，不可拆走三條後猜配剩餘兩條。

invalid／mismatched／colliding／requires_review protected data SHALL 仍構成保護；系統 MUST 保留 LINE 與原 validation／待確認問題，MUST NOT 因資料無效當作沒有資料。不能安全解析來源引用時 SHALL 沿原驗證拒絕／待確認，不得把「無法建立保護集合」當成「沒有保護」繼續略過。

資料恢復及保護 SHALL 在自動略過之前，以完整來源事實處理，MUST NOT 用 W*、幾何接近或清單位置搬移設定。人工排除 LINE SHALL 保持人工排除語意，不改成自動略過。

#### Scenario: 舊 Review 的複合散線來源

- **WHEN** 舊 Review 已將五條 LINE 保存為獨立來源，其中三條與圖塊邊界等價
- **THEN** 原複合集合 SHALL 完整受保護，不拆走三條、不改設定對應

#### Scenario: 獨立高程紀錄只提供保護證據

- **WHEN** LINE 有獨立高程紀錄，其值與 root 相同、不同或缺失，狀態為 active、待確認或碰撞
- **THEN** LINE SHALL 一律 PROTECT，不比較高程值，不因狀態無效解除保護

#### Scenario: 舊獨立來源缺高程

- **WHEN** 舊 LINE 來源有 member identity，但沒有高程紀錄
- **THEN** 系統 SHALL 仍保護其來源，缺高程問題照舊，不補零

#### Scenario: 人工資料無效仍不能略過

- **WHEN** LINE 有 binding、人工線／材料／確認／排除或保存 identity facts，其中資料失配、碰撞或 requires_review
- **THEN** 系統 MUST 保留來源及原問題，不將資料丟棄後 AUTO_SUPPRESS

#### Scenario: 完全沒有既有資料才可進入自動判斷

- **WHEN** 支援的頂層 LINE 沒有任何既有獨立／人工／保存來源資料
- **THEN** 系統 SHALL 才進入用途、可靠 envelope、containment 及 geometry-equivalence 判斷，不能直接略過

### Requirement: 略過只改散線分流且不可回流

只有全部資格成立的 LINE SHALL 在一般 LINE 分組、候選、member catalogue 及獨立 ReviewItem 建立前略過。MUST NOT 產生自己的 W*、候選點、工程連接、高程 subject 或 owner，不加入 block source handles。後續圖塊高程／材料／接觸側等失敗 MUST NOT 使已證明重複的 LINE 在同輪回流。

圖塊首次來源幾何、身分、軸、寬度及端部 SHALL 保持。未略過來源的辨識、一般去重、HATCH 規則及合法失敗 SHALL 保留；MUST NOT 只在 UI 隱藏 LINE 而保留其工程效果。

#### Scenario: 圖塊後續失敗也不回流

- **WHEN** LINE 已符合全部條件而略過，圖塊後續有正式工程 blocker
- **THEN** LINE SHALL 保持略過，blocker SHALL 留給原流程，不由 LINE 建立替代 Waler

#### Scenario: 多圖塊皆有等價邊界

- **WHEN** 多個同用途 root 各自可靠區域完整包含 LINE，且均有實際有限等價邊界，LINE 未受保護
- **THEN** LINE SHALL 只略過一次，診斷 SHALL 列出全部符合的 root／boundary matches
- **AND** MUST NOT 合併 roots、選 owner，僅包含卻不等價的 root MUST NOT 列為成功匹配

### Requirement: 分流須可穩定重建且不改保存格式

同一原始來源、用途及保護事實下，fresh recognition、重辨識、同 fingerprint 記憶體／磁碟續作 SHALL 得到相同分流。原始 root 存在、source usage 合法、自身 finite envelope 可靠，且 LINE 通過 protection、containment、equivalence 時，root 無論 active 或 excluded 都 SHALL 可證明重複表示。此判斷 MUST NOT 讀取高程作資格，不存在額外的排除圖塊高程路徑。

排除圖塊 SHALL 只停用既有正式 member／material、connection、contact-face 工程效果；MUST NOT 令相同重複 LINE 復活、將 root 啟用、改 `excluded_sources` 或建立 owner。排除不使原 CAD source fact 消失；幾何不可靠的 excluded root MUST NOT 略過 LINE。

人工正式工程線／材料／contact-face 改變 SHALL 不重定義來源範圍及匹配線段。來源內容、用途或保護事實變更 SHALL 按新輸入重建，不永久保存略過決策。系統 MUST NOT 新增 Project／Review 版本、保存 owner 或人工 exclusion；completed Project Open／Save MUST NOT 因本能力重辨識或改寫 rows。

#### Scenario: 排除與恢復圖塊

- **WHEN** 同一可靠 root 先 active、後 excluded、再恢復，原始幾何／用途／LINE 保護事實不變
- **THEN** 同一重複 LINE SHALL 全程略過，正式工程效果只隨原 exclusion lifecycle 改變
- **AND** root 高程是否存在／何種狀態 MUST NOT 改變這項幾何結論

#### Scenario: 被排除圖塊幾何不可靠

- **WHEN** excluded root 的原始來源無法建立唯一可靠 finite envelope
- **THEN** 系統 MUST NOT 以其排除決策、舊範圍或高程代替幾何證據略過 LINE

#### Scenario: 保存後無快取續作

- **WHEN** 新流程 Review 保存後從相同來源重新辨識，沒有記憶體 cache
- **THEN** 分流 SHALL 等價；不因略過 LINE 沒有獨立高程紀錄而重新造 member，也不將 debug 當獨立來源設定
- **AND** 既有獨立／無效來源資料 SHALL 先受保護，不能在恢復前被略過

#### Scenario: 來源改變才重新判斷

- **WHEN** 新 DXF 中原重複 LINE 移入內部另一位置或移出區域，且通過既有 changed-fingerprint 安全流程
- **THEN** 若新來源已不完整包含或不再等價，SHALL 保留 LINE，不沿用舊略過結果

### Requirement: 略過須可追溯但不新增人工排除操作

每條 AUTO_SUPPRESS LINE SHALL 以既有 debug／source evidence 提供：LINE handle、layer／source usage、matched root handle、matched boundary／source fact identity、suppression reason、root 目前是否 excluded，以及 containment／geometry-equivalence outcome。原因 SHALL 清楚表示「圖塊實際有限來源邊界的重複幾何」，可使用功能等價於 `AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY` 的 code，不以僅在範圍內作理由。

原始 SourceGeometry、DXF bytes 及原圖元數量 SHALL 保留，candidate／member counts 才反映分流。不新增 blocking ProblemRecord，不建立人工 excluded source 或 restore 操作，不改 `excluded_sources`。

#### Scenario: 查看 active root 的略過來源

- **WHEN** 查詢被自動略過的 LINE
- **THEN** 診斷 SHALL 提供全部必需追溯資訊，包含匹配有限 segment 的來源 identity 及兩項幾何判定為成立
- **AND** 原始幾何／bytes SHALL 保留，不新增 blocking problem 或人工排除

#### Scenario: 查看 excluded root 的略過來源

- **WHEN** LINE 仍因 excluded root 的原始等價邊界而略過
- **THEN** 診斷 SHALL 明示 matched_root、matched boundary identity、root_excluded = true、containment／equivalence outcome 及重複幾何原因
- **AND** MUST NOT 提供獨立人工 restore 或恢復該 root 的正式工程效果

### Requirement: Y05 第三層須驗證正確分流而非保證全圖成功

對正式 `Y05第三層支撐平面圖.dxf` fresh import，系統 SHALL 以來源幾何證明 `D8D／DA3／DA8` 各自完整包含，且與 DAF 第一輪同一實際有限 boundary／envelope segment 的端點及雙向覆蓋等價，才略過三線；MUST NOT 以 containment 單獨驗收。驗收 SHALL 使用 source handles，不依 W* 顯示 ID。

`D8E／DA9` 位於外側約 28 mm、不符合全部條件，SHALL 保留原流程。DAF 的來源身分、來源軸、有限端部及約 358 mm 寬度 SHALL 保持，不擴為約 386 mm，不用材料名補尺寸。保留兩線若仍失敗，SHALL 保留原失敗，不降低 assertion 或承諾全圖成功。規則 SHALL 普遍適用，不硬編 DAF 或固定全圖略過數量。

#### Scenario: DAF 局部三條重複幾何略過兩條保留

- **WHEN** 首次以第三層既有預設辨識，LINE 尚無獨立資料
- **THEN** 三條 LINE SHALL 各具 containment = true、geometry equivalence = true 及匹配的 DAF 有限邊界 identity；另兩線 SHALL 保留
- **AND** DAF 自身身分／來源軸／端部／約 358 mm 寬度 SHALL 不變，兩線原失敗不被隱藏

#### Scenario: 完整在內但不等價的防擴張案例

- **WHEN** DAF 或 synthetic block 區域內有完全包含、未受保護的斜線或內部平行 LINE，與任何實際有限邊界皆不等價
- **THEN** 系統 MUST 保留並送 loose-line recognition，診斷／計數 MUST NOT 宣稱已自動略過
