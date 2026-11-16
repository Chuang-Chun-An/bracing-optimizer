# dxf-waler-source-topology-recovery Delta

## 閱讀導航

- **P0 現在必讀**：「來源範圍內的完整幾何才能建立復原候選」、「復原 authority 必須位於可靠來源之後與局部 fallback 之前」新增的散線邊界。
- **P1 實作前閱讀**：「正式 fixtures 的既有 Waler source outcomes 不得意外改變」末段及新情境；設計 D1／D6。
- **P2 需要時再讀**：主規格有限角點復原與 Y29 詳細座標；原復原演算法、5 mm closure 與其他來源路徑可先跳過。

## MODIFIED Requirements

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

### Requirement: 復原 authority 必須位於可靠來源之後與局部 fallback 之前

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

### Requirement: 正式 fixtures 的既有 Waler source outcomes 不得意外改變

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
