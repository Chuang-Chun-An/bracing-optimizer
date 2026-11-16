# dxf-waler-source-topology-recovery Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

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
