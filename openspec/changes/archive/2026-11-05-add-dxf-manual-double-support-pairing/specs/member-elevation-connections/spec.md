# 同高程連接與正式人工雙路設定規格差異

## 閱讀導航

- **P0 現在必讀**：本檔唯一 Requirement「輔助構件關聯與修補證據須分清權限」，區分 partner 選擇權限與正式工程限制。
- **P1 實作前閱讀**：[雙路 delta](../dxf-double-support-recognition/spec.md)「人工指定可略過自動找尋門檻但不得略過工程檢查」「候選必須隨 canonical Review state 安全重建」及[design.md](../../design.md) D2／D4。
- **P2 需要時再讀**：主規格的同高程必要條件、既有關係重驗及人工指定不改選 partner 段落。可先跳過 Main 編輯、成果、高程來源整合與其他修補規格。
- 情境追溯：保留主規格既有情境標題；其中舊「接受」僅是案例名稱，內文以 configured 關係及 current outcome 定義，不恢復接受 UI。
- 規則分類：沿用既有 Engineering Hard Constraint；只新增明確人工設定的產品權限邊界，不修改高程數值或 Solver 規則。

## MODIFIED Requirements

### Requirement: 輔助構件關聯與修補證據須分清權限

Beam–Strut crossing、Beam–Brace contact、CornerBrace–Strut–Waler attachment 及雙路 Strut 正式關係 SHALL 對適用參與 members 要求有效且相同的整數 mm 高程；原有有限接觸、寬度、pair spacing／midpoint、exact Waler identity 與各自工程限制 SHALL 維持。Beam–Brace contact MUST NOT 因此新增 Strut station 或 Solver constraint。

唯一新增權限為明確人工雙路設定：可略過自動找尋的間距、自動角度、overlap 與 automatic 長差門檻，亦可在未正式自動 edges 間裁決 partner 選誰；MUST NOT 解除高程不符／缺值、來源不唯一、Waler identity 未唯一、exact canonical Waler pair 不同、正式無向角差 > 5°、長差 > 5 mm、既有設定占用或其他正式工程 blocker。數值界限沿用既有比較政策，不能把所有自動 graph ambiguity 當成正式 occupation，也不能以人工來源覆蓋已有正式 pair。

Canonical Waler 比較 SHALL 使用既有方向正規化；相反 axis 表示同一 exact pair 不視為不同連接，其他正式條件仍獨立。自動與人工有效設定使用同一正式效果 contract；保存人工定義日後失效 SHALL 保留設定／原因、暫停 shared effects、依既有 blocker 阻止完成且不自動換 partner，同來源恢復合法後重驗恢復。

角撐修補 SHALL 允許其他高程的合格模板與缺 rail 遮蔽來源；這些屬圖面證據，MUST NOT 授權跨高程連接、放寬該修補辨識門檻或改寫目標高程。paired Beam 兩 slot SHALL 保留各自設定，不為滿足配對強制同值。上述人工雙路例外不得延伸到 Beam／CornerBrace 等其他關係。

#### Scenario: 跨高程模板修補

- **WHEN** 參考角撐不同高程但符合原模板資格
- **THEN** SHALL 可作模板；目標最終連接仍須符合其適用 members 同高程

#### Scenario: 雙路接受後一支改高程

- **WHEN** 已保存人工 pair 中一支改到不同高程
- **THEN** SHALL 保留失效設定、撤回正式 shared effects 並要求修正，不自動改 partner；同來源合法後重驗恢復

#### Scenario: 人工可解 partner 歧義但不能解高程不符

- **WHEN** S1 在自動圖有 S1/S2 與 S1/S3 未正式 partner ambiguity，使用者人工指定 S1/S2
- **THEN** 若全部正式條件通過 SHALL 可建立設定，不被未正式 S1/S3 edge 阻擋
- **AND** 若 S1/S2 高程差 1 mm、缺值或待確認，MUST NOT 因指定 partner 建立正式效果

#### Scenario: 相反方向同一 exact Waler pair

- **WHEN** S1 W10→W20、S2 W20→W10，僅 axis direction 相反且既有 canonical normalization 等價
- **THEN** SHALL 視為同一 exact pair，不以 from/to order 相反拒絕人工配對
- **AND** W10/W20 與 W10/W21 不能因同 chain、鄰近或 type 視為相同

#### Scenario: 自動間距超限但其他正式條件通過

- **WHEN** 人工選兩支間距 1,280 mm，來源、高程、精確圍令、5°／5 mm 及 occupation 等正式條件皆合法
- **THEN** SHALL 允許人工設定並只提醒超出自動搜尋範圍，不改自動門檻

#### Scenario: 既有托梁及角撐不取得人工雙路例外

- **WHEN** 人工雙路設定後重建 Beam crossing、Joist pair 或 CornerBrace attachment
- **THEN** SHALL 仍遵守各自原有高程、有限幾何、spacing／midpoint 及多解規則，不因人工雙路取得額外工程權限


