# 切割圍令的來源恢復

## 閱讀導航

- **P0 現在必讀（2 項）**：「切割紀錄必須隨相同內容來源完整保留」「切割來源恢復必須配對原來源並隔離跨內容意圖」。
- **P1 實作前閱讀**：[design.md](../../design.md) D6；主 spec「Compatible recovery 必須通過關鍵構件唯一配對」與「人工圍令正式化 decision 不得跨內容靜默轉移」。
- **P2 需要時再讀**：主 spec 的 recovery summary、原子採用與高程恢復。可先跳過與切割無關的檔案選擇器及角撐 reference 細節。

## MODIFIED Requirements

### Requirement: Compatible recovery 必須通過關鍵構件唯一配對

系統 MUST 將 saved Review 中每一支既有 Waler、Strut 與 Brace 配對至候選重新辨識結果中的唯一構件。系統 MUST 先以相同構件角色與既有幾何容差建立可接受候選，再依既有 evidence priority 選擇唯一配對：shared source handle、same source layer、changed source layer；同一 evidence priority 內依幾何誤差排序並沿用既有 ambiguity 規則。任一既有關鍵構件缺少配對或存在歧義時，系統 MUST 回報 `INCOMPATIBLE_SOURCE`；候選來源新增的構件 SHALL 不阻止 recovery，但 MUST 列為 `requires_review`。不同構件角色之間不得互相配對。

對具有有效切割血緣的 Waler，前述 saved critical subject SHALL 為該組保存的原來源辨識證據，每個 root 僅建立一個配對單位；人工產生的子段不各自占用 raw candidate。此例外只改變切割來源的匹配單位，不放寬原有證據、容差、唯一性及候選不重用，也不授權重播跨內容切割。沒有合法血緣者 MUST NOT 只憑共享 handles 合併 matching subjects。

#### Scenario: Handle 改變但幾何唯一對應

- **WHEN** 既有構件在候選中的 source handle 已改變，但同角色幾何可依既有配對規則唯一對應
- **THEN** 系統允許該構件通過 compatibility gate，並將 recovered Review 的來源 identity 綁定至候選構件

#### Scenario: 候選增加關鍵構件

- **WHEN** 所有既有 Waler、Strut 與 Brace 都能唯一配對，但候選另有新增構件
- **THEN** 系統允許建立 recovery plan，且將新增構件列為 `requires_review`

#### Scenario: 既有關鍵構件缺少配對

- **WHEN** 任一既有 Waler、Strut 或 Brace 在候選結果中沒有可接受的同角色配對
- **THEN** 系統拒絕建立可提交的 recovery plan，並指出缺少配對的既有構件

#### Scenario: 既有關鍵構件配對歧義

- **WHEN** 任一既有 Waler、Strut 或 Brace 有多個候選符合既有配對規則，且無法得到唯一結果
- **THEN** 系統拒絕建立可提交的 recovery plan，不得任意選擇其中一個候選

#### Scenario: 合法切割血緣使用一個 root 配對

- **WHEN** 一個 saved Waler 原來源有三個人工現存子段，候選只有同一來源的一個辨識構件
- **THEN** SHALL 以保存的原來源證據建立一個 critical match，不讓三段競爭重用同一候選
- **AND** 跨內容切割意圖 SHALL 另依下列人工決策恢復規則分類，不能因 root 配對通過而自動套用

## ADDED Requirements

### Requirement: 切割紀錄必須隨相同內容來源完整保留

Exact Match Relink SHALL 僅更新來源參照，完整保留切割順序、父子身分、父段輸入及子段自有設定，不執行切割、recognition 或使確認失效。隨後恢復 live Review 時，same-fingerprint cache 與 disk rebuild SHALL 依相同安全規則重播來源人工基準及切割，產生等價子段、設定、關係及取消順序。失敗 MUST 可診斷且保留可處理紀錄，不因續作靜默回到未切割狀態。

#### Scenario: 改路徑但內容相同

- **WHEN** 有三段切割的 paused Review 以 Exact Match 連到另一個路徑
- **THEN** Relink SHALL 原樣保留切割資料且不增加採用確認；live Resume 後仍可逐次取消

#### Scenario: 無 cache 恢復

- **WHEN** 相同內容來源沒有可用記憶 cache，必須重新辨識及 replay
- **THEN** SHALL 還原同一父子身分與所有有效自有設定，不依重新分配的 display IDs 猜測

### Requirement: 切割來源恢復必須配對原來源並隔離跨內容意圖

有切割紀錄的 changed-content compatibility matching SHALL 以其保存的原來源辨識證據作為 Waler critical subject，不得要求多個人工子段各自占用同一個候選原來源，亦不得把人工切點視為原 DXF 缺件。原來源對候選的唯一性、geometry／source evidence priority 與候選不重用規則維持；其他真實 Waler／Strut／Brace 仍逐支通過原 critical gate。

即使原來源唯一對應，來源 fingerprint 不同時，舊切割 SHALL 不自動作用於候選。相同角色與 exact 原來源 subject 仍可處理者，切割意圖 SHALL 分類為 `requires_review`；exact subject 不存在、role 改變或只能 geometry rebind 者 SHALL 為 `disabled`。候選正式集合使用候選自己的未套用舊切割結果；舊子段人工正式線、設定、高程、確認、連接及雙路效果不得轉移至候選 root 或其他新子段。

保留的舊紀錄 SHALL 可檢視原因並依切割取消順序移除，不授予目前工程權限；要在新內容切割 SHALL 由使用者重新輸入距離並通過目前全部檢查。Recovery summary 各 entry 仍互斥且 counts 由 entries 推導，取消／拒絕 recovery 保留原 paused Review。

#### Scenario: 人工三段不是三個原始 critical sources

- **WHEN** 舊 Waler 來源曾切成三段，而候選仍只有該來源的一支辨識圍令
- **THEN** SHALL 對原來源執行一次唯一配對，不因三段競爭同一 candidate 而錯判來源缺失
- **AND** 舊切割是否可生效 SHALL 另依 fingerprint 規則判斷

#### Scenario: 相同 exact subject 但內容不同

- **WHEN** 候選保留相同 Waler 原來源 identity，但 fingerprint 不同
- **THEN** SHALL 保留候選自己的工程結果，舊切割列 requires_review 而不套用；舊子段設定／高程／確認不得灌入候選 root

#### Scenario: 原來源只能幾何重配

- **WHEN** 原來源 critical gate 可唯一 geometry match，但 source identity 已改變
- **THEN** SHALL 不轉移舊切割，將其列 disabled，不由相似座標或 ID 還原子段

#### Scenario: 原來源本身配對歧義

- **WHEN** 原來源在候選中仍有多個同 evidence priority 合格對象，不能唯一配對
- **THEN** MUST 沿既有 critical gate 回報 INCOMPATIBLE_SOURCE，不能藉切割血緣放寬唯一性
