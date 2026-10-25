# 圍令分組與同高程判斷增補

## 閱讀導航

- **P0 現在必讀**：「不同組的來源不得被去重合併」。
- **P1 實作前閱讀**：`../../design.md` D2；`../member-elevation-connections/spec.md`「來源與構件」「候選與方向證據」。
- **P2 需要時再讀**：原分組 spec 的命名、來源用途與保存規則維持；可先跳過 UI 分組細節。
- **分類**：來源保護與工程必要條件；分組本身仍不是高程／材料規則。

## MODIFIED Requirements

### Requirement: 不同組的來源不得被去重合併

不同組、不同來源的圍令 SHALL 保留為各自候選／正式構件或待修項目，即使平面軸線／外框在原 duplicate 容差內等價，MUST NOT 因去重合併來源或遺失一組。每支圍令 SHALL 使用共同且唯一的 Waler 識別碼，組別 MUST NOT 由識別碼推定。同組、同有效高程的重複來源 SHALL 繼續依既有規則處理，HATCH 與其合法等價 boundary evidence 語意 SHALL 保持；不同高程 SHALL 另依來源保護規則隔離。

所有會消除、吸收、替代或合併 source identity 的 destructive consolidation SHALL 同時遵守 Waler group 及有效高程邊界，包含 HATCH boundary suppression、connected LINE merge、outline／centerline／rail consolidation、envelope／topology 收斂與一般候選去重。原 source／root／layer scope MUST NOT 放寬；不能只保護最後去重。共同 extraction、geometry normalization 及不遺失來源的純計算 SHALL 可共用；來源自身非法／排除／無 model 的 rejection 與 diagnostics SHALL 維持。

合併各組工程 collection 後，duplicate、重大 overlap、terminal competition、contact-face、Strut／Brace finalization SHALL 先使用同高程必要條件，再執行原幾何／唯一性規則。分組本身 MUST NOT 豁免工程檢核或選定 winner；不同高程對象 MUST NOT 彼此製造工程 duplicate／overlap／competition blocker。缺高程 MUST NOT 猜成同高程或零；高程完整與既有適用 gates 均須通過才能匯入。

說明 SHALL 區分「來源已分別保留」與「是否通過同高程及原幾何規則」，不再宣稱未提供高程隔離，亦 MUST NOT 保證填高程就必然合法。當前仍適用的 diagnostic code、severity、identity 與 blocking SHALL 維持；關係改變的過時問題 SHALL 重新建立，不以隱藏畫面取代重驗。

#### Scenario: 平面等價但分屬兩組
- **WHEN** 兩個獨立來源平面軸線等價，分屬第一／第二層
- **THEN** SHALL 保留兩來源與組別；不同高程不互相阻擋，同高程仍執行原重複／重疊／連接檢查

#### Scenario: 同組去重維持原行為
- **WHEN** 同組同高程有原有等價外框／中心線
- **THEN** SHALL 沿原來源範圍合併與保存 provenance，組別保持，不把同一 boundary evidence 造為新構件

#### Scenario: 平面完全重疊的兩組可保留但既有 blocker 仍有效
- **WHEN** 兩組圍令 XY 完全重疊，但有效高程不同
- **THEN** SHALL 保留兩組來源、identity、組別，讓支撐／斜撐各只在自身高程找合法候選
- **AND** MUST NOT 跨組去重或保留僅由另一平面造成的工程 blockers；其他既有 blockers 仍可阻止完成

#### Scenario: 跨組等價 HATCH 不 suppression 另一組來源
- **WHEN** 第一層 LINE／outline 與第二層 HATCH 平面等價
- **THEN** HATCH SHALL 保持原 RC 自動判定，只在同組同高程且原來源 scope 合格時 suppression；第一層來源保持可追溯
- **AND** 同高程兩組仍 SHALL 接受原 duplicate／competition 驗證，不以組別豁免

#### Scenario: 組內 LINE 與外框整合不得取用另一組證據
- **WHEN** 多組／多高程 LINE endpoints 相接或 rails／outline 等價
- **THEN** destructive merge SHALL 僅使用同組同高程且原 source／root／layer scope 允許的證據，各獨立來源可追溯

#### Scenario: 同組 HATCH boundary evidence 維持原有 suppression
- **WHEN** 同組同高程存在原規則認定的 HATCH 及等價 LINE／POLYLINE boundary，包含原會 claim evidence 的 failed／ambiguous／excluded HATCH
- **THEN** SHALL 沿原 source-local suppression 與 immutable provenance，不造額外正式／unresolved Waler，也不擴至其他組／高程

#### Scenario: 不以組別解除競爭
- **WHEN** terminal 對兩組同高程圍令皆有原規則認定的等價合法候選
- **THEN** SHALL 保留原 ambiguity／blocking，不依第一層優先、材料、清單或 Preview 選 winner
