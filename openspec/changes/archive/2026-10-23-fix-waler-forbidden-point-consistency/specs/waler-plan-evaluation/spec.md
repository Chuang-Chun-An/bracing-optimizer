# Waler 禁接點數值與評估一致性 Delta

## 閱讀導航

- **P0 現在必讀（2 項）**：「禁接點數值不得在流程間遺失精度」「自動與人工流程使用共用核心評估」。後者包含 B1 的明確目標；使用者接受前不得開始相應實作，見 [proposal 差異決策](../../proposal.md#差異決策與證據界線)。
- **P1 實作前閱讀**：「禁接點不同的求解請求不得誤用相同快取」；方案見 [design D1～D4](../../design.md)。
- **P2 需要時再讀**：主 spec「既有路徑差異必須先報告並決策」「既有分數與排序相容」。本次可先跳過尾端 adjustment／候選保留細節。

## ADDED Requirements

### Requirement: 禁接點數值不得在流程間遺失精度

圍令計算輸入、人工重算、來源紀錄與相關識別流程 SHALL 保留既有正式 builder 產生的禁接點數值；有效值 SHALL 為有限的整數或浮點數，MUST NOT 接受 bool、字串、null、NaN 或正負無限值。流程間 MUST NOT 因轉整數、四捨五入、顯示格式化或新增容差改變其計算值。既有投影取整、角撐距離加減與 builder 去重仍維持；此 requirement MUST NOT 新增範圍裁切、移除線段外的有限禁接點或放寬其他整數欄位。

此為數值傳遞契約；既有 Engineering Hard Constraint 仍為 `abs(joint - forbidden_point) >= joint_clearance`，標準 clearance 為 300 mm。

#### Scenario: 整數輸入經角撐加減產生浮點表示
- **WHEN** 連接 station 為 4000 mm，兩側角撐距離為 500 mm，正式 builder 產生 `[3500.0, 4000, 4500.0]`
- **THEN** 後續流程 SHALL 接受這些有限數值，不因整數與浮點表示不同而拒絕
- **AND** SHALL 保留既有計算值與來源順序

#### Scenario: 角撐距離本來含小數
- **WHEN** station 4000 mm，加上角撐距離 1700.4 mm，產生禁接點 5700.4 mm
- **THEN** 所有計算與語意識別路徑 SHALL 使用 5700.4，不得改成 5700

#### Scenario: 拒絕非法數值且保留原狀態
- **WHEN** 待使用的禁接點包含 true、false、`"5700.4"`、null、NaN 或正負無限值
- **THEN** 該次計算、採用或編輯 SHALL 在正式 effects 前拒絕，保留原成果、cache、計算時間與 dirty state，不將非法值補零或略過

#### Scenario: 有限衍生位置在線段範圍外
- **WHEN** 既有角撐加減產生有限的負禁接點或超過圍令總長的禁接點
- **THEN** 系統 SHALL 保留既有距離判斷輸入，不因本次數值修復新增 clamp、刪除或範圍拒絕

### Requirement: 禁接點不同的求解請求不得誤用相同快取

在其他既有快取辨識條件相同時，只要禁接點存在實際數值差異，Waler 求解請求 SHALL 不得被視為相同條件並重用另一份結果；5700 與 5700.0 的等值表示 SHALL 可視為同值。識別 MUST NOT 截斷小數或使用近似容差合併。既有清快取、operation eligibility 與 stale completion 保護 SHALL 維持，新的識別 MUST NOT 命中舊版有損鍵。此 requirement 不擴充其他材料／庫存快取 context。

#### Scenario: 合法性不同的請求不能相互命中
- **WHEN** 兩份同一圍令請求只有禁接點 5700／5700.4 不同，候選接頭為 6000 mm，且快取中已有前一請求的結果
- **THEN** 後一請求 SHALL 不得以「相同條件」取得前一結果
- **AND** 前者 clearance 合法與後者不合法 SHALL 仍由原值交給共用 evaluator 判斷

#### Scenario: 等值表示不新增不同工程條件
- **WHEN** 兩份其他條件相同的請求只把禁接點 5700 改成 5700.0
- **THEN** 系統 SHALL 視為相同數值條件，仍須通過原有快取採用保護

#### Scenario: 舊鍵與失效快取仍不得採用
- **WHEN** 存在舊版截斷小數的 cache entry，或 operation 已依既有規則失效
- **THEN** 新請求 SHALL 不得採用舊鍵的結果，也不得因修正識別方式恢復失效 operation 的採用資格

## MODIFIED Requirements

### Requirement: 自動與人工流程使用共用核心評估

系統 SHALL 以同一個核心評估契約處理自動 Waler 候選與人工編輯 Waler plan 的 segment legality、joint clearance、purchasable length、allocation 及 local score；任何一條流程 MUST NOT 另行維護可產生不同工程結論或分數的平行公式。兩條路徑 SHALL 保留相同禁接點原值，人工流程 MUST NOT 先取整而建立不同 context；不改既有 clearance 門檻、score formula 或搜尋政策。

#### Scenario: 相同合法 plan 經兩條路徑評估
- **WHEN** 自動 Solver 與人工編輯提供相同的 segments、joints、Waler 長度、forbidden points、材料規格、可購買料長、庫存 Qty、空白規格 fallback 及比例目標
- **THEN** 兩條路徑 MUST 得到相同的核心合法性、allocation、local score components 與 local score

#### Scenario: 相同不合法 plan 經兩條路徑評估
- **WHEN** 自動 Solver 與人工編輯提供相同但違反工程限制的 segments／joints 與相同評估 context
- **THEN** 兩條路徑 MUST 得到相同的核心 issue codes 與對應結構化 issue facts
- **AND** 兩條路徑的 allocation、ratio analysis、score components 與 local score MUST 同樣標示為 unavailable

#### Scenario: 小數禁接點距離不足三百公釐
- **WHEN** 12000 mm 圍令使用 `[6000, 6000]` segments、`[6000]` joints，blank spec 預設料長／Qty 99、20／50／30 比例，禁接點為 `[3500.0, 4000, 5700.4]`
- **THEN** 自動評估、人工 validate 與人工 recalculate SHALL 都因 299.6 mm 距離判為 invalid
- **AND** SHALL 回報相同的 joint-clearance issue code 與原始 forbidden-point facts，不執行合法方案的 allocation／local scoring

#### Scenario: 等號與邊界兩側維持原規則
- **WHEN** 接頭為 6000 mm，最近禁接點分別為 5699.6、5700、5700.0、5700.4、6299.6、6300、6300.4 mm，其他條件皆合法
- **THEN** 兩條路徑 SHALL 分別得到 valid、valid、valid、invalid、invalid、valid、valid
- **AND** MUST NOT 使用額外 epsilon 或整數轉換改變邊界

#### Scenario: 舊人工成果只在明確重算時適用修復
- **WHEN** 舊人工成果曾因禁接點取整而保存為 valid，之後使用者明確執行該方案重算
- **THEN** 新重算 SHALL 使用保存 context 的原禁接點值，並依原有人工 invalid 結果處理及確認政策呈現
- **AND** 單純載入、保存、取消或 no-op SHALL 不重算、不靜默改判歷史成果
