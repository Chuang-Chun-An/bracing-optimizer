# 切割圍令的雙路支撐保護

## 閱讀導航

- **P0 現在必讀（2 項）**：下列兩項 Requirements；只新增子圍令身分及切割交易保護。
- **P1 實作前閱讀**：[design.md](../../design.md) D1、D3～D5；主 spec「人工指定可略過自動找尋門檻但不得略過工程檢查」。
- **P2 需要時再讀**：主 spec 的來源保存及占用規則。可先跳過自動幾何門檻、搜尋與 UI 四欄設計。

## ADDED Requirements

### Requirement: 雙路圍令資格必須區分同源的不同子圍令

雙路的 exact canonical Waler pair SHALL 使用實際現存圍令構件的完整穩定身分；同一原 DXF 來源的不同切割子段 SHALL 視為不同 Waler。MUST NOT 因兩段共享 handles、父段、層別、同 chain 或材料而視為相同連接對象。相反端點表示仍 SHALL 沿既有 canonical direction normalization 比較；所有高程、軸線、唯一性、占用與數值門檻維持。

#### Scenario: 兩支支撐連到不同子段

- **WHEN** S1 的一端連到 A1，S2 同側連到同源另一子段 A2，另一端均為 B
- **THEN** SHALL 判定 exact pairs 不同，不因 A1／A2 的原 handles 相同而授予雙路正式資格

#### Scenario: 兩支都連到同一子段

- **WHEN** S1／S2 均連到 A1 與 B，且全部既有資格符合
- **THEN** SHALL 使用同一子段身分通過圍令 pair 比較，仍分別檢查其他資格

### Requirement: 圍令切割與取消不得使有效雙路支撐失效

新切割的 Gate 0 SHALL 先確認目標相關的當前有效雙路事實完整合法、可明確識別；其 immutable committed pre-split baseline SHALL 在 children 建立前取得，取消則使用 mutation 前 committed children 的有效雙路 baseline。此為局部必要資格，與完整 before／after 保護比較分開；既有無關／本來失效人工設定不構成全 Review gate。

Gate 2 及 restored-parent stage SHALL 比較操作前完整有效正式雙路集合與 staged 完整重建後集合，涵蓋自動及人工來源。保護證據包含完整 source pair、partner、manual／automatic origin、effective exact Waler subjects／child topology、SharedLayoutGroup／正式共享語意。轉換的 Parent→child 或 children→restored Parent references SHALL 有逐端唯一證明，不只比 candidate ID、display ID 或 raw handles；runtime 編號變化本身不視為共享效果改變。任一原有效 pair 消失、不再有效、改 partner／source pair／origin、topology 指錯 child／Parent 或失去原正式共享效果時，MUST 整筆拒絕並顯示受影響 Strut IDs 及原因。

Staged pair 消失或重找其他 pair MUST NOT 刪改 before baseline；新 child relationship 不能反向補足 Parent eligibility 或切前 300 mm。MUST NOT 自動解除配對、改為人工、降低資格或把它留成失效設定後提交。

兩支均可安全重對應到同一子段、其他資格仍成立時 SHALL 保留原 pair 定義與來源，不因 Waler display ID 改變而拒絕。既有 pending／incompatible 候選或本來失效人工設定不因存在本身禁止不相關切割；它們必須通過重建後完整的既有正式資格，才能取得正式效果，不能由切割意圖本身授權。

#### Scenario: 切點在有效雙路兩接點之間

- **WHEN** 切點距各禁止點皆足夠，但使原有效 S1／S2 分別連到不同子段
- **THEN** MUST 拒絕，圍令、切割紀錄、配對定義、共享限制與確認完整不變

#### Scenario: 自動與人工同樣受到保護

- **WHEN** 等價幾何分別由有效 auto 或有效 manual S1／S2 設定建立，切割會使其失效
- **THEN** 兩種來源均 MUST 拒絕，不以 auto 可重找或 manual 可保留失效為例外

#### Scenario: 兩支留在同側可保留配對

- **WHEN** 有效 S1／S2 均重連至同一子段，所有其他正式條件不變
- **THEN** SHALL 允許切割並保留原來源及 pair，不把它當作重新配對

#### Scenario: 無關既有失效紀錄

- **WHEN** 另一來源的人工 pair 在切割前已失效，而本次操作不改其工程事實
- **THEN** SHALL 保留原問題與占用契約，不只因該紀錄存在拒絕本次合法切割

#### Scenario: Pair 同名不能掩蓋錯 child topology

- **WHEN** staged S1／S2 的 source pair 看似不變，但一端錯指不同 child，或原共享效果已消失
- **THEN** MUST 依 frozen before topology／origin／共享基準拒絕，不能以 candidate ID 或 source-pair 字串相同放行

#### Scenario: 取消不能以 child pair 消失免除保護

- **WHEN** committed children 上有有效 auto／manual pair，restored-parent stage 讓該 pair 或其必要 child dependency 消失
- **THEN** MUST 依 pre-cancel baseline 拒絕，完整保留 children、設定、history 及 revision，不以 stage 沒有 pair 當作不需檢查
