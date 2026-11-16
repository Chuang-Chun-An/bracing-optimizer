# dxf-waler-source-topology-recovery Specification

## 閱讀導航

- **P0 現在必讀**：「來源範圍內的完整幾何才能建立復原候選」與「復原 authority 必須位於可靠來源之後與局部 fallback 之前」，確認 topology recovery 與散線入口的責任邊界。
- **P1 實作前閱讀**：本檔「有限缺口只能補足唯一外框拓撲」「多解或證據不足必須保守失敗」；實圖驗證另讀 Y29 與正式 fixtures Requirements，頂層 LINE 另讀 [散線主規格](../dxf-waler-loose-line-recognition/spec.md)。 雙圍令分支另讀[雙圍令主規格](../dxf-double-waler-recognition/spec.md)。
- **P2 需要時再讀**：處理 root INSERT、provenance、Review／Resume 或人工正式化時，再閱讀本檔對應 Requirements；HATCH RC 細節、Solver 與 Project persistence 可先跳過。

## Purpose

本 capability 定義 DXF Import 如何在不放寬共用幾何容差的前提下，對 Waler exact source scope 進行 whole-source 拓撲復原，讓具有有限微小端點缺口、但仍唯一支持完整實體 envelope 的 LINE、LWPOLYLINE 或 root INSERT 來源可被安全辨識。

## Requirements

### Requirement: 來源範圍內的完整幾何才能建立復原候選

系統 MUST 只在單一 Waler exact source scope 內評估 topology-recovery hypothesis。standalone POLYLINE／LWPOLYLINE 的 scope SHALL 是該 source identity；root `INSERT` 的 scope SHALL 是該 root identity 及其合法展開的 WCS geometry；一般 LINE 的 scope SHALL 是既有 grouping 已建立且保留 exact source handles 的單一 recognition subject。系統 MUST NOT 為了完成外框而從另一個 source scope、另一個 Waler identity、其他 role 或未被分組的鄰近 geometry 借用線段。

每個可自動採用的 hypothesis MUST 以 Waler 自身來源證明一個完整 component envelope，包括兩條符合既有方向、長度、投影重疊與寬度資格的 longitudinal outer faces，以及在兩端連接兩條 faces 的 terminal boundary evidence。平行、等長、同 layer、空間鄰近或先被列舉均不足以單獨建立完整 envelope。Strut／Brace terminal、連續壁位置、drawing centroid 與其他構件幾何 MUST NOT 參與 envelope hypothesis 的建立或選擇。

此 Requirement 屬於 DXF Recognition Engineering Policy，不是 Solver Preference 或核心材料工程限制。

本 Requirement 的端板及完整閉合證據 SHALL 僅約束 topology-recovery hypothesis；它 MUST NOT 否定另依 dxf-waler-loose-line-recognition 合格的無封口來源。頂層 LINE 可由該 capability 依合法來源整合建立 recognition subject，但 MUST 保留 exact handles 及原用途／高程／獨立來源邊界。散線規則不准 topology recovery 跨該 subject 借線、補整條缺失端板或改變原 virtual-closure 界線。

#### Scenario: 同一 open LWPOLYLINE 可形成完整外框假設
- **WHEN** 一個 Waler-role open `LWPOLYLINE` 的原始 segments 在同一 source identity 內支持兩條 longitudinal faces 與兩端 terminal boundaries，且只有閉合接點存在有限微小缺口
- **THEN** 系統 SHALL 將全部 source segments 作為一個 whole-source envelope hypothesis 評估
- **AND** SHALL NOT 只保留先被找到的局部平行線對

#### Scenario: 同一 LINE group 可形成完整外框假設
- **WHEN** 一個既有 Waler recognition subject 包含多條 `LINE`，其 exact source handles 共同支持單一完整 envelope
- **THEN** 系統 SHALL 在該 subject 內評估 whole-group topology
- **AND** SHALL 保留每條原始 `LINE` 的 source provenance

#### Scenario: 不得跨來源借線閉合
- **WHEN** 目標 Waler source scope 缺少 terminal boundary，而鄰近另一個 source scope 恰有可跨越該缺口的線段
- **THEN** topology recovery MUST NOT 使用該鄰近線段
- **AND** 目標來源 SHALL 依既有 unresolved／ambiguous semantics 留在 Review

#### Scenario: Member 位置不得補造 envelope
- **WHEN** Strut 或 Brace endpoint 位於未閉合 Waler 外框附近
- **THEN** 該 member geometry MUST NOT 被視為 Waler terminal boundary 或缺口閉合 evidence
- **AND** member evidence只能在可靠 envelope 已成立後進入既有 support-side／contact-face finalization

#### Scenario: 新散線成功不偽裝成拓撲復原
- **WHEN** 無端板 LINE 配對通過散線 capability，但不能形成合法 topology-recovery hypothesis
- **THEN** 系統 SHALL 以散線來源 provenance 建立 qualified envelope
- **AND** MUST NOT 宣稱已復原端板或產生虛構 closure

### Requirement: 有限缺口只能補足唯一外框拓撲

系統 SHALL 使用具名的 `waler_topology_recovery_gap_mm = 5.0` 作為 Waler topology-recovery boundary。只有連接同一 envelope hypothesis 中既有 boundary terminals 所需的每一段虛擬閉合距離 `<= 5.0 mm` 時，該 hypothesis 才可繼續；任一必要距離 `> 5.0 mm` 時 MUST 拒絕該 recovery hypothesis。距離恰好 `= 5.0 mm` SHALL 合格。

虛擬閉合 SHALL 只補足下列junction：

1. longitudinal face endpoint與其對應terminal-boundary endpoint共同完成同一外框角點；
2. 同一open POLYLINE的首尾點，且兩點各自相鄰的實體segment分別是合格longitudinal face與其對應terminal boundary，閉合後只完成同一外框角點；
3. 同一exact source scope之LINE group中與前兩項幾何等價的corner junction。

方向反轉 MUST NOT 改變上述資格。系統 MUST NOT 把endpoint閉合到longitudinal face或terminal boundary的中段投影點，也 MUST NOT 閉合rail-to-rail、terminal-to-terminal、connector-to-connector內部裂縫，或僅因open POLYLINE首尾接近就視為合法。系統亦 MUST NOT 以此 boundary補出整條缺失端板、跨接兩條相鄰Waler、合併不同component、延長longitudinal face以增加coverage，或改變既有`NUMERICAL_GEOMETRY_PRECISION_MM`、`endpoint_tolerance_mm`與其他角色的matching semantics。

虛擬閉合只證明 topology continuity；原始 DXF endpoint、來源 segment、longitudinal extent、outer supporting line 與 source identity MUST 保持不變。

#### Scenario: 小於界線的 corner gap 可閉合
- **WHEN** 唯一完整 envelope hypothesis 的某個 boundary junction gap 為 `1.5 mm`
- **THEN** 該 gap SHALL 可作為 topology-only virtual closure
- **AND** 系統 SHALL 以原始來源線建立 outer faces 與 longitudinal extent

#### Scenario: 等於界線的 gap 合格
- **WHEN** 唯一完整 envelope hypothesis 的每個必要 junction gap 均 `<= 5.0 mm`，且至少一個 gap 恰好 `= 5.0 mm`
- **THEN** 該 hypothesis SHALL 通過 gap boundary

#### Scenario: 超過界線的 gap 不得閉合
- **WHEN** 任一必要 junction gap 為 `5.000001 mm`
- **THEN** 系統 MUST 拒絕該 recovery hypothesis
- **AND** MUST NOT 改用 `endpoint_tolerance_mm` 或四捨五入使其合格

#### Scenario: Open polyline 首尾只在外框角點閉合
- **WHEN** open POLYLINE的首點相鄰segment是terminal boundary、尾點相鄰segment是longitudinal face，或方向反轉後角色對調，且首尾點共同完成同一外框角點
- **THEN** 首尾gap MAY作為topology-only virtual closure
- **AND** 兩個相鄰來源segments SHALL仍分別提供terminal與longitudinal實體evidence

#### Scenario: 長邊中段不得用有限缺口吸附
- **WHEN** 某endpoint只能藉由投影到longitudinal face或terminal boundary的中段才能形成閉合外框
- **THEN** 該junction MUST NOT使用`waler_topology_recovery_gap_mm`閉合
- **AND** 來源 SHALL維持其既有ambiguous／unresolved outcome

#### Scenario: 缺少整條 terminal boundary
- **WHEN** 兩條 longitudinal faces 的一端完全沒有來源支持的 terminal boundary，所需補線不是既有 junction 的微小缺口
- **THEN** 系統 MUST NOT 以虛擬閉合製造完整外框
- **AND** SHALL 保留既有 unresolved behavior

### Requirement: 復原 authority 必須位於可靠來源之後與局部 fallback 之前

雙圍令是限定來源分解，不是 local fallback。既有唯一完整單構件 HATCH／MLINE／精確外框 SHALL 保持 authority；其餘原組 ≥700 mm 可先證明唯一兩支分解。成功保留兩子構件，失敗不得任選低層 pair；以下一般單支 authority 相對順序不變。

Waler source recognition SHALL 依下列 authority order 評估 envelope：

1. 已由既有 HATCH exterior boundary、qualified MLINE exterior faces 或精確閉合外框唯一建立的可靠 envelope；
2. 符合本 capability 的唯一 whole-source topology-recovered envelope；
3. 只有前兩層均不適用且沒有較高層 ambiguity 時，才可使用既有一般 local parallel-pair／component-envelope fallback。

較高 authority 層一旦建立唯一可靠 outcome，較低層 MUST NOT 覆寫 axis、outer faces、width 或 source identity。若目前最高適用層存在兩個以上不等價且均合法的完整 envelope hypotheses，系統 MUST 回報 blocking ambiguity，且 MUST NOT 退到較低層任選。若某層完全沒有合格 hypothesis而非 ambiguous，系統 MAY 繼續下一層既有 fallback。

Waler-role root `INSERT` SHALL 使用本 capability 的 role-correct Waler evidence 與 authority order；它 MUST NOT 進入 Strut、Brace 或 Joist BIM path，也 MUST NOT 取得 Strut centerline、Waler-bounded corridor 或其他角色特有語意。

對頂層圍令 LINE，dxf-waler-loose-line-recognition SHALL 先約束其新建候選的來源範圍與數值資格，合理外寬固定為 250～467 mm，不因 Material Specs 變動；不合格者 MUST NOT 透過本 Requirement 的舊單線或局部 pair fallback 規避。已證明完整且可分離的構件範圍及合法閉合／recovered evidence仍 SHALL 保持其 authority；缺封口且沒有較高層 ambiguity 的散線 SHALL 以該 capability 的完整縱向支持、maximum-cardinality matching／normalized outcome、對稱優先／唯一最寬及競爭解析建立 envelope，取代原僅依局部 pair 的自動判斷。symmetry pairing ambiguity 或未解析主要候選競爭 MUST NOT 由 topology／local pair fallback 或先吸收 internal detail 解除。本散線例外 MUST NOT 改變 root INSERT、HATCH、MLINE 或獨立 POLYLINE 的 authority order，也 MUST NOT 解除既有高層 envelope ambiguity。

#### Scenario: 精確閉合外框優先
- **WHEN** 同一 Waler source 已有唯一精確閉合且合格的外框，同時也可產生等價或較低層 topology-recovery／parallel-pair hypothesis
- **THEN** 系統 SHALL 使用精確閉合外框的既有 outcome
- **AND** MUST NOT 將來源標示為需要 topology recovery

#### Scenario: 唯一復原外框優先於局部 pair
- **WHEN** 沒有較高層可靠 envelope，但 whole-source evidence 經合法微小閉合後唯一支持完整外框，且另有局部 parallel-pair candidate
- **THEN** 系統 SHALL 採用 topology-recovered envelope
- **AND** local pair MUST NOT 縮小或偏移完整 envelope

#### Scenario: 較高層多解不得降級
- **WHEN** topology-recovery tier 具有兩個幾何不等價、各自完整且合法的 envelope hypotheses
- **THEN** 系統 MUST 回報 blocking envelope ambiguity
- **AND** MUST NOT 以 local pair、entity order、handle、較小 gap 或較寬 extent 選擇 winner

#### Scenario: Waler INSERT 保持角色正確
- **WHEN** root `INSERT` 位於 Waler role layer 且其 source geometry符合本 capability
- **THEN** 系統 SHALL 以 Waler topology-recovery semantics 評估該 root
- **AND** SHALL NOT 將該來源當成 Strut、Brace 或 Joist

#### Scenario: 散線門檻不能由舊 fallback 規避
- **WHEN** 頂層 LINE 的配對不符合固定 250～467 mm 或 5／1 mm 資格，或僅剩單一工程線
- **THEN** 系統 SHALL 留待錯誤來源處理
- **AND** MUST NOT 因舊 topology／local pair／existing-centerline 路徑仍可產生候選而自動成功

#### Scenario: 原圖塊及 polyline authority 不變
- **WHEN** 來源為 root INSERT 或獨立 POLYLINE，且最高適用 authority tier 有多解
- **THEN** 系統 SHALL 維持原 blocking ambiguity
- **AND** MUST NOT 用散線對稱／最寬規則降級挑選 winner

#### Scenario: 雙圍令限定行為
- **WHEN** 無較高單支 authority 的寬組通過唯一分解
- **THEN** 系統 SHALL 保留兩支，不以跨組軸 local pair 覆寫

### Requirement: 多解、衝突或證據不足必須保守失敗

以下一般 competing envelopes blocker SHALL 排除專用唯一雙圍令分解；兩個不重疊子構件不是任選兩個競爭單支外框。分解 SHALL 一次完整提交或失敗，保留全組對稱與來源證據。

系統 MUST 以完整 source scope 驗證 recovery hypothesis。若來源 geometry 同時支持多個不等價完整 envelopes、存在無法歸屬且足以形成 competing component 的主要 boundary evidence、虛擬閉合會形成 branch／self-intersection，或無法唯一決定 longitudinal outer faces 與兩端 terminal boundaries，系統 MUST 保留 `WALER_ENVELOPE_AMBIGUOUS` 或 `WALER_ENVELOPE_UNRESOLVED` 的既有 blocking semantics，不得猜測。

僅有不構成 competing complete envelope 的內部細部線 MAY 保留為 detail evidence；它們 MUST NOT 取代 outer faces、擴大／縮小 envelope 或使局部 pair 取得較高 authority。相同 WCS geometry 只改變 entity iteration order、LINE start/end direction 或 POLYLINE traversal direction時，recovery classification 與等價 envelope MUST 保持 deterministic。

#### Scenario: 兩個完整外框維持 ambiguous
- **WHEN** 同一 source scope 可在 `<= 5.0 mm` boundary 內形成兩個不等價且均完整的 Waler envelopes
- **THEN** 系統 MUST 回報 blocking ambiguity並保留各自可追溯 evidence
- **AND** MUST NOT 選擇 gap 較小、先產生或 handle 較小者

#### Scenario: Branch closure 不合格
- **WHEN** 某組虛擬閉合會使 boundary graph 產生 branch 或 self-intersection而不是單一完整 envelope
- **THEN** 該 recovery hypothesis MUST 被拒絕

#### Scenario: 內部 detail 不改寫 outer envelope
- **WHEN** 唯一完整 recovered envelope 內含不支持第二個完整 component 的短內部細部線
- **THEN** 該 detail MAY 保留為來源 evidence
- **AND** MUST NOT 成為 outer face、改寫 source width 或建立另一支 Waler

#### Scenario: 幾何順序改變結果不變
- **WHEN** exact source handles 與 WCS geometry等價，只改變 source entity order、segment direction或POLYLINE traversal direction
- **THEN** 系統 SHALL 得到相同的 recognized／ambiguous／unresolved分類及幾何等價 envelope

#### Scenario: 雙圍令限定行為
- **WHEN** 414＋414 分解成立，但舊 hypotheses 跨組軸形成重疊 442 mm 外框
- **THEN** 系統 SHALL 使用專用雙圍令結果；分解本身多解仍阻擋

### Requirement: 復原結果必須保留來源與缺口 provenance

成功的 topology-recovery outcome MUST 保留 Waler role、exact source identity、原始 evidence segments、每個 topology-only virtual closure 的兩端 WCS 點與距離，以及可辨識的 recovery provenance。虛擬閉合 MUST NOT 寫回 original DXF、成為新的 source handle、取代原始 segment，或被當成可量測材料寬度的實體 face。

外框的兩條 longitudinal outer faces、provisional axis、longitudinal extent 與 `source_width` MUST 只由來源支持的實體 geometry建立。Preview、Review problem／detail 與 debug output SHALL 能區分「精確閉合」與「經有限缺口復原」，但成功復原本身 MAY 是 non-blocking information；它不得製造與 envelope truth 分離的第二套正式 geometry。

#### Scenario: 虛擬閉合不改變寬度
- **WHEN** recovered envelope 的 corner junction含有 `1.5 mm` virtual closure
- **THEN** `source_width` MUST 由兩條來源 longitudinal outer supporting lines 的既有正交量測取得
- **AND** MUST NOT 把 closure 長度加入或扣除寬度

#### Scenario: Review 可追溯復原來源
- **WHEN** Waler 由 topology recovery 成功建立 envelope
- **THEN** Review／diagnostic facts SHALL 保留 exact source handles及每個 closure的WCS端點與距離
- **AND** 使用者 SHALL 可辨識該 envelope 是來源幾何經有限缺口復原所得

#### Scenario: 原始 DXF 保持不變
- **WHEN** topology recovery成功、來源被排除後還原，或Review被取消
- **THEN** original DXF及其entity endpoints MUST 保持不變

### Requirement: Y29 第一層 W3、W4、W6 與 W7 必須以獨立圖面驗證

`y29第一層.dxf` SHALL 作為獨立於 `Y29_test.dxf` 的 production regression fixture。測試與 recognition outcome MUST 以檔案 fingerprint／path及 exact source identity區分兩者，不得以同站名推定為同一圖面、覆寫其中一份或共用不相符的預期結果。

在使用已成立的 Y29 第一層 layer-role mapping 時，W3 source `19C7DB` 的 open `LWPOLYLINE` 首點為`(1391891.246779215, 320129.980719513)`，其下一段是左側terminal boundary；尾點為`(1391891.000000000, 320130.000000000)`，其前一段是上方longitudinal face。兩點距離約`0.247531246839 mm`，落在左上外框角點而非長邊中段；只要whole-source evidence唯一支持完整Waler envelope，系統 SHALL依本capability復原該envelope。W4 sources `16A3E5`、`19C45E`、`19C493`、`19C619` 的等價geometry具有兩個約`0.021249936 mm` corner gaps；W6 sources `16A3E7`、`16AA74`、`19C33B`、`19C33C`具有一個約`0.019508121 mm` corner gap；W7 sources `16AA71`、`16AA72`、`16AA73`、`19C33A`具有約 `0.008952 mm` 與 `1.5 mm` 的上側 corner gaps。只要各自whole-group evidence唯一支持完整Waler envelope，系統 SHALL 復原該 envelope。

W3／W4／W6／W7成功復原只解除其自身因微小 junction gap造成的 envelope blocker；其他 source identity、overlap、terminal connection或contact-side問題 MUST 依目前全案 facts獨立保留。

#### Scenario: Y29 第一層 W3 復原 open polyline
- **WHEN** 系統辨識 `y29第一層.dxf` 中與 source `19C7DB` 等價、首尾 gap約 `0.2475 mm` 且只有一個完整 envelope interpretation的Waler geometry
- **THEN** 系統 SHALL 建立 topology-recovered Waler envelope
- **AND** source `19C7DB` SHALL 不再只因該首尾微小缺口產生 `WALER_ENVELOPE_UNRESOLVED`

#### Scenario: Y29 第一層 W4 復原 LINE 群組
- **WHEN** 系統辨識 `y29第一層.dxf` 中與 sources `16A3E5`、`19C45E`、`19C493`、`19C619` 等價、兩個corner gaps各約`0.021249936 mm`且只有一個完整 envelope interpretation的Waler geometry
- **THEN** 系統 SHALL 建立 topology-recovered Waler envelope
- **AND** 該 exact source scope SHALL 不再只因這兩個微小 junction gaps產生 `WALER_ENVELOPE_UNRESOLVED`

#### Scenario: Y29 第一層 W6 復原 LINE 群組
- **WHEN** 系統辨識 `y29第一層.dxf` 中與 sources `16A3E7`、`16AA74`、`19C33B`、`19C33C` 等價、corner gap約`0.019508121 mm`且只有一個完整 envelope interpretation的Waler geometry
- **THEN** 系統 SHALL 建立 topology-recovered Waler envelope
- **AND** 該 exact source scope SHALL 不再只因該微小 junction gap產生 `WALER_ENVELOPE_UNRESOLVED`

#### Scenario: Y29 第一層 W7 復原四條 LINE
- **WHEN** 系統辨識 `y29第一層.dxf` 中與 sources `16AA71`、`16AA72`、`16AA73`、`19C33A` 等價、corner gaps約 `0.008952 mm`與`1.5 mm`且只有一個完整 envelope interpretation的Waler geometry
- **THEN** 系統 SHALL 建立 topology-recovered Waler envelope
- **AND** 該 exact source scope SHALL 不再只因這兩個微小 junction gaps產生 `WALER_ENVELOPE_UNRESOLVED`

#### Scenario: Y29 test fixture 不被替換
- **WHEN** regression suite同時載入 `Y29_test.dxf` 與 `y29第一層.dxf`
- **THEN** 兩份圖面 SHALL 保持獨立fixture identity與各自預期結果
- **AND** 任一圖面的W3／W4／W6／W7識別或source handles MUST NOT 被套用到另一份圖面

### Requirement: 正式 fixtures 的既有 Waler source outcomes 不得意外改變

本案 SHALL 另允許 exact-source 報告證明合格的新雙圍令及必要編號／下游關係差異。原散線接受集合及其餘 fixture 保護保持，不擴及一般拓撲門檻、來源分組或角撐本體。

production integration前的characterization SHALL涵蓋Y05、Y1A、`Y29_test.dxf`與`y29第一層.dxf`的所有Waler exact source identities。驗證資料 MUST逐一保存修改前後的`recognized／ambiguous／unresolved`分類；所有`unresolved → topology-recovered`項目 MUST列出fixture、exact source handles，以及每個virtual closure的兩端WCS點與距離。

初始預期集合為W3 source `19C7DB`與W7 source set `16AA71／16AA72／16AA73／19C33A`；characterization另發現W4 source set `16A3E5／19C45E／19C493／19C619`與W6 source set `16A3E7／16AA74／19C33B／19C33C`，並經使用者明確接受。對 topology-recovery 演算法本身，允許的最終變更集合 SHALL只有W3／W4／W6／W7；本 Requirement 後述的新散線入口例外另按其規格驗收。除後述已由新散線入口規格逐項證明的預期差異外，若任何集合外source的classification、envelope identity、outer faces或source grouping改變，characterization gate MUST失敗，實作 MUST停止production integration並回報完整差異；不得由實作者自行接受、忽略或更新baseline掩蓋差異。

上述 W3／W4／W6／W7 限定集合 SHALL 繼續約束 topology-recovery 演算法本身的變更。revise-waler-loose-line-recognition 明定的新頂層 LINE 政策是另一個可識別的變更來源：before／after 報告 SHALL 另列受其影響的 exact LINE handles、原／新 subject mapping、固定 250～467 mm、5／1／1 mm 與 supporting-line 完整縱向實測值、maximum matching cardinality／support_count、normalized ownership／remaining／competition facts、對稱／配對歧義／最寬／單線錯誤理由及 downstream 影響。只有逐項能由該 capability 驗收案例證明的預期差異才 SHALL 可納入本次新基準；不得把該例外擴及圖塊、POLYLINE、HATCH、MLINE 或沒有規格理由的變化。非本案來源類型、舊拓撲算法的額外變化、資料遺失或無法解釋的 face／identity 變化 SHALL 仍使 characterization 失敗，並停止整合回報。不得刪除／降低原保護測試或以整份 baseline 重錄掩蓋差異。

#### Scenario: 全圖面結果只有接受集合改變
- **WHEN** 四份fixtures的所有Waler sources完成before／after比較
- **THEN** 每個來源 SHALL有exact handles與修改前後classification紀錄
- **AND** 只有W3 `19C7DB`、W4 `16A3E5／19C45E／19C493／19C619`、W6 `16A3E7／16AA74／19C33B／19C33C`與W7 `16AA71／16AA72／16AA73／19C33A` MAY從`unresolved`變成`topology-recovered`
- **AND** 其報告 SHALL列出每個closure的距離與WCS端點

#### Scenario: 其他來源發生任何變化
- **WHEN** W3／W4／W6／W7以外任一來源的classification或envelope facts與baseline不同，且不屬於本 Requirement 明定的新散線入口例外
- **THEN** characterization gate MUST失敗
- **AND** 後續production integration MUST停止，直到使用者明確決定是否接受

#### Scenario: 新單線錯誤可與舊 topology gate 分開驗收
- **WHEN** 頂層單一 Waler LINE 因新散線規格由 automatic formal 改為錯誤來源
- **THEN** 報告 SHALL 記錄 exact handle 及取消自動單線的規格理由
- **AND** 該差異 SHALL 按散線 capability 驗收，而非誤報為 topology recovery 新增成功來源

#### Scenario: 不在散線範圍的額外變化仍失敗
- **WHEN** root INSERT、POLYLINE 或其他非本案入口的來源外緣／狀態發生無規格理由的變化
- **THEN** characterization gate MUST 失敗，實作 SHALL 回報並停止整合

#### Scenario: 雙圍令限定行為
- **WHEN** 第三層 1272 的 828 mm 唯一拆成兩支 414 mm
- **THEN** 此來源 SHALL 可列為新差異，非相關來源變化仍停止查明

### Requirement: 既有 Review 與來源生命週期必須保持相容

Topology recovery SHALL 只改變特定 Waler source geometry如何產生 envelope recognition facts。outcome MUST 進入既有 Validation／ProblemRecord／ReviewItem、source exclusion／restore、manual override replay、confirmation invalidation、Pause／Resume、fingerprint safety與completed import lifecycle；特殊路徑不得直接寫入 Project或新增persistence schema。

來源被排除時，其recovered outcome與virtual-closure provenance MUST 不影響active engineering state；restore或same-fingerprint replay時 MUST 從目前source geometry重新驗證，不得沿用stale closure或stale envelope。幾何已改變而不再符合boundary或unique requirement時，先前成功outcome MUST 失效並回到目前應有的ambiguous／unresolved狀態。

#### Scenario: 排除與還原重新辨識
- **WHEN** 使用者排除後還原一個曾由 topology recovery成功辨識的Waler source
- **THEN** restore SHALL 從目前active source geometry重新執行recovery與downstream finalization
- **AND** MUST NOT直接重用排除前的virtual closure或formal contact face

#### Scenario: Pause Resume 發現幾何不再合格
- **WHEN** paused Review恢復後的來源不再具有相同fingerprint，或必要gap已變成 `> 5.0 mm`
- **THEN** 先前recovery outcome MUST NOT自動重播為正式結果
- **AND** 系統 SHALL 依既有fingerprint與Review safety contract要求重新辨識或檢查

### Requirement: Same-fingerprint Resume 必須保留有效人工正式化

若已保存Review包含Waler `manual_repair`正式化決定，且Resume的source fingerprint相同、exact source identity唯一、來源未被排除、人工工程線仍通過目前幾何validation，系統 SHALL保留該人工正式化結果。即使fresh recognition已藉由topology recovery產生`formal/automatic`結果，自動結果亦 MUST NOT覆寫有效的人工工程線。

若fresh recognition證明同一來源現已可自動辨識，Review SHALL顯示非阻擋提示，清楚表示「此圍令現已可自動辨識；目前仍保留先前人工正式化結果」。提示 MUST由本次fresh automatic fact投影，不得從stale message或保存的virtual closure推定。fingerprint不符、source identity不唯一、來源被排除或人工幾何重新驗證失敗時，系統 MUST沿用既有拒絕Resume、disabled或needs-review安全契約，不得為了保留人工結果放寬驗證。

#### Scenario: Fresh automatic result 不覆寫有效 manual repair
- **GIVEN** same-fingerprint saved Review對某Waler保存了有效`manual_repair`
- **WHEN** Resume先重新辨識，且同一exact source identity得到`formal/automatic` topology-recovered結果
- **THEN** manual override SHALL成功重播為正式結果
- **AND** 最終engineering-line authority SHALL保持`manual_repair`
- **AND** Review SHALL顯示該來源現已可自動辨識的非阻擋提示

#### Scenario: 記憶體直接還原不虛構自動提示
- **GIVEN** same-fingerprint Resume直接還原matching `initial_world_result`而未重新執行recognition
- **WHEN** 沒有本次fresh automatic fact
- **THEN** 系統 SHALL保留既有人工正式化結果
- **AND** MUST NOT只因舊state存在就顯示「現已可自動辨識」提示

#### Scenario: 無效人工決定仍遵守安全契約
- **WHEN** saved `manual_repair`的fingerprint、exact source identity、exclusion state或人工工程線validation任一不符合既有要求
- **THEN** 系統 MUST NOT強制套用該人工正式化結果
- **AND** SHALL依既有契約拒絕Resume、標記disabled或needs review
