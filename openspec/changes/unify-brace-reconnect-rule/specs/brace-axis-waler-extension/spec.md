## 閱讀導航

- **必讀**：ADDED「正式重新連接必須使用與辨識相同的圍令外框端點規則」全部 scenario。
- **條件式閱讀**：主規格「Brace 直接端點連接必須優先於軸向延伸」（250 mm 直接相接、競爭判定）、「Review 與人工端點操作必須沿用同一連接語意」（人工端點不在本條）、「Y29 重疊 Waler 端點必須維持未解析」（重疊圍令競爭必須維持；該 fixture 圖已不在範例集）。
- **可先跳過**：Y05 軸延伸案例、pending、Waler 多解等其他 Requirement，本案不改。
- **分類**：DXF Recognition Hard Constraint 的一致性；不改容差數值，不是 Solver Preference。

## ADDED Requirements

### Requirement: 正式重新連接必須使用與辨識相同的圍令外框端點規則

正式重新連接（改高程後、選取候選點後的重新連接）判斷自動來源 Brace（`selection_source` 為 `auto`，或連接失敗的 `unresolved`）端點接哪支 Waler 時，SHALL 使用與初次辨識相同的端點規則：直接相接的距離量測對象是 Waler 外框的兩個面（由 Waler 正式資料的中心線與唯一寬度重建；雙圍令沿用其實體面），而不是只量到 Waler 正式接觸線；找不到直接相接時，SHALL 沿用相同的向外軸線延伸、競爭判定與雙圍令優先規則。兩端各自唯一且不同時，正式端點 SHALL 取在該 Waler 正式接觸線與 Brace 軸線的交點。

篩選順序、容差數值、整支原子連接與訊息代碼 MUST NOT 改變。Waler 沒有可用中心線、寬度不唯一或正式線為人工修補時，SHALL 以其正式線作為唯一量測對象。人工指定端點（`cad_manual`、`manual_candidate_points`）的 Brace 不在本條範圍，維持現行規則。

在相同 active sources 與相同高程下，同一支自動來源 Brace 的初次辨識與正式重新連接 SHALL 得到相同的兩端 Waler identity、相同的整支結果與相同的訊息代碼。

#### Scenario: 端點落在圍令本體內但離接觸線超過直接相接容差
- **WHEN** Brace 終點落在同高程 Waler 本體內，離其遠側面 80 mm、離其正式接觸線 320 mm（y29 B21 與 W6，高程皆 0 m）
- **THEN** 正式重新連接 SHALL 判定終點直接接到該 Waler，與初次辨識相同
- **AND** 起點若只碰到不同高程 Waler，整支 Brace SHALL 依原子規則維持未連接，代碼為 `BRACE_ONE_END_NOT_CONNECTED`

#### Scenario: 改到另一層高程後接到該層圍令
- **WHEN** 使用者把上述 Brace 改到與第二層 W13、W9 相同高程（100 mm）並重新連接
- **THEN** Brace SHALL 兩端分別接 W9、W13，終點取在 W13 正式接觸線上
- **AND** 第一層 W6 因高程不同 MUST NOT 參與判斷

#### Scenario: 一般端點結果不變
- **WHEN** Brace 端點位於 Waler 正式接觸線附近（Y05 第一層、Y1A 範例圖的斜撐）
- **THEN** 正式重新連接的兩端 Waler 與現行結果 SHALL 相同

#### Scenario: 重疊圍令競爭仍維持未解析
- **WHEN** Brace 端點對兩支以上同高程 Waler 形成無法區分的直接相接關係（例如平面重疊的兩支圍令）
- **THEN** 該端 SHALL 維持 ambiguous，整支 Brace 維持未連接，產生原有的競爭訊息
- **AND** MUST NOT 因改量外框而選出任一支

#### Scenario: 人工端點斜撐不受影響
- **WHEN** Brace 的端點由使用者人工指定
- **THEN** 正式重新連接 SHALL 維持現行規則，結果與本 change 前相同
