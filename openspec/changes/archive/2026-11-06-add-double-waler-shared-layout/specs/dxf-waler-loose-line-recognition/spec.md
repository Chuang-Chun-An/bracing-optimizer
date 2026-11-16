# dxf-waler-loose-line-recognition Delta

## 閱讀導航

- **P0 現在必讀**：各 Requirement 開頭的雙圍令限定條款及新增 Scenario。
- **P1 實作前閱讀**：完整保留的既有 Scenarios，design 對應決策與兩份新 capability。
- **P2 需要時再讀**：主規格其他未修改內容；Support／Jack 搜尋可先跳過。

## MODIFIED Requirements

### Requirement: 散線適用範圍與來源隔離

既有合法來源組在局部單支配對前 SHALL 先依新雙圍令規格評估整組 ≥700 mm；成功兩子構件不再被散線路徑合成單支。新路徑不修改原分組／跨 root 借線，未消費 LINE 及非雙圍令來源仍遵守以下全部政策。原圖塊路徑保持條款不排除本案合格寬組的雙圍令入口。

系統 SHALL 僅對第一／第二層圍令用途中、不屬於 root INSERT 的獨立頂層 LINE 使用本 capability。HATCH、MLINE、獨立 POLYLINE／LWPOLYLINE、圖塊自身及其他 member roles SHALL 維持各自來源路徑。

候選 SHALL 限於同一來源圖層及相同合法圍令用途組；既有高程、獨立來源／人工資料、assembly 與一來源一模型契約 SHALL 仍限制可整合範圍。系統 MUST NOT 因新的幾何配對可成立而跨越既有禁止整合的來源邊界、把缺高程當零，或猜配保存的來源資料。已可證明分離的完整構件 MUST NOT 因鄰近長線而被合成較寬構件。

圖塊重複 LINE 略過 SHALL 先按原 capability 執行；只有其留下的 active LINE 才可進入本 capability。原始 source handles、layer、用途及 WCS 幾何 SHALL 保留；圖塊外 LINE MUST NOT 回流為圖塊證據。

#### Scenario: 沒有封口的兩條散線可一起辨識
- **WHEN** 同來源圖層、同用途且允許整合的兩條頂層 LINE 通過本 capability 的全部候選條件，但兩端沒有端板
- **THEN** 系統 SHALL 評估其來源外緣，而非只因缺封口拒絕
- **AND** MUST NOT 補造任何實體端板

#### Scenario: 不同用途或不相容高程不配對
- **WHEN** 兩線幾何符合但分屬不同圍令用途組、不同來源圖層，或被既有高程／獨立來源規則禁止整合
- **THEN** 系統 MUST NOT 將兩線組成一支圍令
- **AND** 來源及其既有問題 SHALL 保留

#### Scenario: 圖塊與特殊來源保持原路徑
- **WHEN** 同一圖面包含 root INSERT、HATCH、MLINE、POLYLINE 及 Strut LINE
- **THEN** 本 capability MUST NOT 改寫其來源辨識門檻、原始來源身分或材料資格

#### Scenario: 雙圍令限定行為
- **WHEN** 原 source assembly 自身支持唯一雙圍令
- **THEN** 系統 SHALL 在原範圍分流，不重設 grouping／單支寬度政策
