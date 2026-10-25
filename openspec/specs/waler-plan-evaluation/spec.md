# Waler Plan Evaluation Specification

## 閱讀導航

### 必讀

- 「禁接點數值不得在流程間遺失精度」：定義有限整數／浮點禁接點的數值傳遞與 300 mm 工程邊界。
- 「禁接點不同的求解請求不得誤用相同快取」：定義小數差異、等值數字表示與舊版快取隔離。
- 「共用核心評估」：本 change 的主要契約，定義自動與人工路徑不得各自維護另一套工程判斷。
- 「既有路徑差異必須先報告並決策」：定義 Group 2 前的比較、A／B 分類與停線 gate。
- 「統一合法性與 allocation 語意」：定義先完整收集 hard issues，且 invalid plan 不進入 allocation／ratio／local score 的共同處理。
- 「圍令以單一尾端 adjustment block 與 Gap 完成需求長度」：定義尺寸、尾端位置、Gap 等號邊界、deterministic 選擇與 failure semantics。
- 「既有分數與排序相容」：保護 score formula、automatic invalid penalty 與搜尋政策，並列出新總長規則造成的必要結果差異。
- 「具名問題識別與完整顯示」：定義 issue code 是機器識別依據，人工畫面完整列出每筆違規。
- 「明確空的可購買料長不得被核心預設值覆蓋」：定義 omitted、空白規格與 resolved explicit empty 的不同語意。

### 條件式閱讀

- 修改 GA、candidate merge 或 Global Waler 時，再讀「搜尋政策與評估分離」。
- 只調整人工編輯 UI layout 時，本 spec 可作為輸出契約參考，不需改動 requirement。

### 可先跳過

- Support plan evaluation、DXF recognition、Project persistence 與 RC eligibility 均不屬於本 capability。

## Purpose

定義 Waler 自動 Solver 與人工方案編輯對同一組 segments／joints 使用一致的合法性、材料 allocation、local score 與結構化問題識別，同時保護既有顯示、排序與搜尋政策相容性。

## Requirements

### Requirement: 明確空的可購買料長不得被核心預設值覆蓋

Waler evaluator SHALL 區分「呼叫端未提供可購買料長」與「resolved material context 明確提供空集合」。未提供或材料規格空白時 SHALL 沿用既有預設料長與每種材料 `99` 支的目前政策；明確空集合 SHALL 表示沒有任何 Steel segment 可購買，核心不得再自行補入預設料長。

#### Scenario: 材料規格未填

- **WHEN** Project 未填材料規格，且 application 依既有政策建立 Waler input
- **THEN** 系統 SHALL 使用既有預設可購買料長
- **AND** 每種預設材料數量 SHALL 以 `99` 支參與既有評分與 allocation

#### Scenario: 使用者將某材料數量改為 5

- **WHEN** resolved material context 對某可購買料長提供數量 `5`
- **THEN** Waler evaluation SHALL 以 `5` 支執行既有評分與 allocation
- **AND** SHALL NOT 因數量與預設 `99` 不同而產生警告或改回 `99`
- **AND** 既有庫存不足時的採購警告語意 SHALL 維持不變

#### Scenario: Resolved context 明確沒有可購買料長

- **WHEN** application 傳入明確空的 purchasable-length set
- **AND** plan 含有一段或以上 Steel segment
- **THEN** 每段 Steel SHALL 依既有 issue contract 判為不可購買
- **AND** plan SHALL 為 invalid
- **AND** evaluator SHALL NOT 補入任何預設料長

#### Scenario: 明確空集合的 allocation

- **WHEN** plan 因明確空的 purchasable-length set 而不合法
- **THEN** evaluator SHALL 遵守既有「hard issue 時不執行 allocation 或評分」契約
- **AND** automatic compatibility projection SHALL 沿用既有 invalid-candidate penalty 作為搜尋 fitness
- **AND** candidate score sort key、signature、去重與 tie-break 規則 SHALL 維持不變

#### Scenario: Single Waler 的全部自動候選皆 invalid

- **WHEN** 明確空的 purchasable-length set 使 Single Waler 的全部自動候選皆為 invalid
- **THEN** 每個 invalid candidate SHALL 依既有 invalid-candidate penalty 參與搜尋 fitness 與 deterministic 排序
- **AND** Single Waler SHALL 回報 `no_legal_solution` diagnostics 與空的合法解集合
- **AND** SHALL NOT 將正常的無合法方案結果拋出為 exception

#### Scenario: Global Waler 的任一必要 Waler 沒有合法候選

- **WHEN** Global Waler 執行時，任一必要的 non-RC Waler 因明確空集合而沒有合法 local candidate
- **THEN** Global Waler SHALL 回傳 invalid solution 與可辨識 failed Waler diagnostics
- **AND** SHALL NOT 進入需要該 Waler 合法候選的 Exact DP
- **AND** SHALL NOT 將正常的無合法方案結果拋出為 exception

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

### Requirement: 既有路徑差異必須先報告並決策
在建立共用 evaluator 前，系統 SHALL 以相同 resolved context 對自動 Solver 與人工編輯執行 characterization comparison。只有訊息文字、順序或欄位名稱不同的結果 SHALL 分為 A 類顯示差異並由各自 compatibility projector 保留；合法性判斷、allocation、score components 或 issue 種類不同的結果 MUST 分為 B 類工程差異。任何 B 類差異 MUST 在完成差異報告後阻止 Group 2 實作，直到使用者明確確認統一規則。

#### Scenario: 只有顯示格式不同
- **WHEN** 相同 resolved context 的兩條既有路徑只有訊息文字、訊息順序或欄位名稱不同
- **THEN** 差異報告 SHALL 將該項分類為 A 類
- **AND** 各自 compatibility projector SHALL 保留原格式
- **AND** Group 2 實作 MUST NOT 只因該 A 類差異而被阻止

#### Scenario: 核心判斷不同
- **WHEN** 相同 resolved context 的兩條既有路徑在合法性、allocation、任一 score component、local score 或 issue 種類上不同
- **THEN** 差異報告 MUST 將每項差異分類為 B 類
- **AND** 每項 MUST 記錄差異名稱、具體 segments／joints／config／庫存輸入、自動結果、人工結果、來源程式位置、建議規則與理由，以及採用後會改變的既有行為
- **AND** Group 2 實作 MUST 停止，直到使用者確認統一規則

#### Scenario: 尚未取得統一規則決策
- **WHEN** B 類差異已被發現但使用者尚未確認統一規則
- **THEN** 實作者 MUST NOT 自行選擇任一邊、折衷規則或較寬鬆規則
- **AND** MUST NOT 為了讓測試通過而修改合法性、allocation、score 或 issue 行為

#### Scenario: 使用者確認統一規則
- **WHEN** 使用者對 B 類差異確認統一規則
- **THEN** 實作前 MUST 在本 spec 新增或修改對應 Requirement 與 Scenario，明確定義統一後規則
- **AND** MUST 在 proposal 的「不變事項」與 Impact 記錄哪一邊的哪些既有行為會改變
- **AND** 若統一規則屬工程規則變更，MUST 標註更新 `docs/DOMAIN.md` 或 `docs/SOLVER.md`

### Requirement: 統一合法性與 allocation 語意
共用評估 SHALL 對 automatic 與 manual plan 套用同一組 segment range、joint clearance、purchasable length、Waler 總長與 exact-length allocation 規則。每段長度必須在既有最小與最大範圍內、每個 joint 與 forbidden point 的距離必須 `>= joint_clearance`，且每段長度必須存在於 purchasable length set。Allocation MUST 保留 exact-length inventory matching；庫存不足但料長可購買時 SHALL 以採購補足而不使 plan invalid。

#### Scenario: Joint 位於 clearance 等號邊界
- **WHEN** joint 與最近 forbidden point 的距離恰好等於 `joint_clearance`
- **THEN** 共用評估 MUST NOT 因 joint clearance 將 plan 判為 invalid

#### Scenario: Joint 落入 clearance 範圍
- **WHEN** joint 與任一 forbidden point 的距離小於 `joint_clearance`
- **THEN** 共用評估 MUST 將 plan 判為 invalid 並產生 joint-clearance issue

#### Scenario: 可購買料長庫存不足
- **WHEN** segment 長度屬於 purchasable length set 但 exact-length inventory quantity 不足
- **THEN** allocation SHALL 先使用現有 exact-length inventory，再以同長度採購補足
- **AND** plan MUST NOT 只因庫存不足而變成 invalid

#### Scenario: Segment 不可購買
- **WHEN** 任一 segment 長度不在 purchasable length set
- **THEN** 共用評估 MUST 將 plan 判為 invalid
- **AND** MUST NOT 以較長庫存裁切或其他長度採購作為 fallback
- **AND** allocation、buy count、stock groups、length variation 與 local score MUST 標示為 unavailable，不得把不可購買 segment 虛構為採購

#### Scenario: 工程不合法時不執行 allocation 或評分
- **WHEN** plan 因總長、joint clearance 或 segment range issue 而 invalid
- **THEN** core MUST 在完成全部 hard-constraint issue 收集後停止
- **AND** assignments、allocation metrics、ratio analysis、score components 與 local score MUST 標示為 unavailable
- **AND** core MUST NOT 因 segment 看似可購買而先執行或補做 exact-length allocation
- **AND** automatic compatibility projector MUST 仍使用既有 invalid-candidate penalty 作為搜尋 score

#### Scenario: 多個 hard issues 仍完整回報
- **WHEN** 同一 plan 同時違反總長、joint clearance、segment range 或 purchasable-length 中的多項限制
- **THEN** core MUST 先依固定順序收集全部 issues，再停止 allocation 與評分
- **AND** 停止 allocation MUST NOT 造成任何 hard issue 遺失

#### Scenario: Allocation defensive failure
- **WHEN** plan 沒有 non-purchasable issue 但 exact-length allocation defensive path 回報 unavailable
- **THEN** plan MUST 為 invalid
- **AND** allocation metrics 與 local score MUST 標示為 unavailable
- **AND** automatic compatibility projector SHALL 保留既有 allocation-failure penalty

### Requirement: 圍令以單一尾端 adjustment block 與 Gap 完成需求長度

Waler 的 Engineering Hard Constraint SHALL 允許每個 plan 使用零或一塊尾端 adjustment block；非零合法尺寸 MUST 恰為 `100 mm`、`150 mm`、`200 mm` 或 `300 mm`，`0` SHALL 表示沒有 adjustment block。正式完成長度 MUST 滿足：

```text
steel_length + tail_adjustment + gap = required_length
0 <= gap <= 150 mm
```

上下界均包含等號。Adjustment block MUST 位於全部 Steel pieces 之後、Gap 之前，不得位於兩段 Steel 之間，不得形成 Waler joint，且每個 plan MUST NOT 產生兩塊以上 adjustment blocks。正式 result MUST 將解析出的尺寸寫入 `tail_adjustment`；非零時 `pieces` MUST 在所有 `("steel", length)` 後附加恰好一筆既有相容格式 `("shim", tail_adjustment)`，為零時 MUST NOT 附加該 piece。

令 `shortfall = required_length - steel_length`。若 `0 <= shortfall <= 150 mm`，系統 SHALL 不使用 adjustment block，並令 `gap = shortfall`。只有 `shortfall > 150 mm` 時，系統才 SHALL 從合法非零尺寸中選擇「能使 `0 <= gap <= 150 mm` 成立的最小 adjustment block」，再以完成長度等式推導 Gap。Automatic Solver 與人工重算 MUST 使用同一選擇結果。若 `shortfall > 450 mm` 或不存在合法尾端組合，plan MUST 為 invalid，且共用 evaluator MUST 產生可辨識的具名 issue；不得放寬 Gap、產生任意尺寸 adjustment、加入第二塊 adjustment 或修改 Steel segments 來掩蓋該問題。

Adjustment block 不是 Steel segment，也不是 Support Shim placement。它 MUST NOT 參與 Waler Steel 的 purchasable-length validation、joint positions、exact-length inventory allocation、Short／Mid／Long／Out 分類或 Steel material ratio。

#### Scenario: 16450 mm 圍令以尾端調整塊完成

- **WHEN** `required_length = 16450 mm` 且合法 Steel segments 的總長為 `16000 mm`
- **THEN** plan SHALL 使用一塊 `300 mm` adjustment block
- **AND** Gap SHALL 為 `150 mm`
- **AND** plan MUST NOT 因總長限制而 invalid

#### Scenario: Adjustment block 固定在最後

- **WHEN** 合法 Steel segments 為 `[8000, 8000]`，解析結果需要 `300 mm` adjustment block 與 `150 mm` Gap
- **THEN** 正式 pieces SHALL 依序為兩段 Steel、單一 `300 mm` adjustment block
- **AND** Gap SHALL 位於所有 pieces 之後
- **AND** adjustment block MUST NOT 出現在兩段 Steel 之間或產生新的 joint

#### Scenario: 多個合法尾端組合採能不用就不用與最小調整塊

- **WHEN** 系統解析下列 `required_length`／`steel_length` 組合
- **THEN** 尾端結果 MUST 如下：

| required_length | steel_length | tail_adjustment | Gap |
| --- | --- | --- | --- |
| `12100 mm` | `12000 mm` | `0 mm` | `100 mm` |
| `12180 mm` | `12000 mm` | `100 mm` | `80 mm` |
| `12250 mm` | `12000 mm` | `100 mm` | `150 mm` |
| `16450 mm` | `16000 mm` | `300 mm` | `150 mm` |

- **AND** `12100／12000` MUST NOT 為了縮小 Gap 而使用 adjustment block
- **AND** 其他三個短差大於 `150 mm` 的組合 MUST 使用能使 Gap 合法的最小 adjustment block

#### Scenario: 鋼材總長位於下界

- **WHEN** `required_length = 11950 mm` 且 `steel_length = 11500 mm`
- **THEN** 系統 SHALL 解析為 `300 mm` adjustment block 與 `150 mm` Gap
- **AND** plan MUST NOT 因短差等於最大可完成值 `450 mm` 或 Gap 等於上限 `150 mm` 而 invalid

#### Scenario: 鋼材總長位於上界

- **WHEN** `required_length = 12000 mm` 且 `steel_length = 12000 mm`
- **THEN** plan MUST NOT 因尾端完成限制而 invalid
- **AND** `tail_adjustment` 與 Gap SHALL 均為 `0`
- **AND** 正式 pieces MUST NOT 產生 adjustment block

#### Scenario: 鋼材總長低於下界

- **WHEN** `required_length - steel_length > 450 mm`
- **THEN** 即使使用最大 `300 mm` adjustment block 與最大 `150 mm` Gap，plan 仍 MUST 為 invalid
- **AND** core MUST 產生「鋼材總長不足」具名 issue，其 facts 至少包含 required length、最大可完成短差、合法 adjustment set、max Gap 與 actual Steel length
- **AND** manual legality 顯示 MUST 使用「鋼材總長不足」

#### Scenario: 鋼材總長高於上界

- **WHEN** `required_length = 12000 mm` 且 `steel_length > 12000 mm`
- **THEN** plan MUST 為 invalid
- **AND** core MUST 產生「鋼材總長太長」具名 issue，其 facts 至少包含 required length 與 actual Steel length
- **AND** manual legality 顯示 MUST 使用「鋼材總長太長」

#### Scenario: 沒有合法尾端組合

- **WHEN** `required_length = 16451 mm` 且 `steel_length = 16000 mm`
- **THEN** 系統 MUST NOT 產生 `301 mm` adjustment block 或 `151 mm` Gap
- **AND** plan MUST 為 invalid
- **AND** evaluator MUST 回傳可由 code 與 facts 辨識的尾端完成 issue

#### Scenario: 鋼材總長超過需求長度

- **WHEN** `steel_length > required_length`
- **THEN** plan MUST 為 invalid
- **AND** 系統 MUST NOT 以負 adjustment 或負 Gap 使 plan 合法

#### Scenario: Automatic 與 manual 使用相同尾端解析

- **WHEN** Automatic Solver 與人工重算提供相同的 `required_length`、Steel segments 及相同 resolved evaluation context
- **THEN** 兩條路徑 MUST 得到相同的 `tail_adjustment`、Gap、pieces 順序、合法性與具名 issues
- **AND** 人工流程 MUST NOT 要求使用者把 adjustment block 當成可編輯 Steel segment 插入中間

#### Scenario: 正式結果只產生一塊合法調整塊

- **WHEN** 任一 Automatic 或 manual plan 重算完成
- **THEN** 非零 `tail_adjustment` MUST 為 `100`、`150`、`200` 或 `300 mm`
- **AND** 正式 pieces MUST 恰有一塊同尺寸 adjustment block 且位於最後一段 Steel 之後
- **AND** `tail_adjustment = 0` 時正式 pieces MUST NOT 含 adjustment block

#### Scenario: 既有 Waler adjustment result 重新計算

- **WHEN** 既有專案載入含非零 Waler `tail_adjustment` 或 Waler adjustment piece 的舊結果
- **THEN** 載入本身 MUST NOT 觸發 persistence migration 或靜默改寫結果
- **AND** 下一次完整 Solver 或人工重算 MUST 依目前的合法尺寸、尾端位置、Gap 與 deterministic 選擇規則重新推導尾端組合
- **AND** 新結果 MUST NOT 因舊 payload 的 adjustment 值而繞過目前規則

### Requirement: 既有分數與排序相容

對 Steel segments／joints、resolved material context 與既有 score inputs 相同，且依新尾端完成規則仍合法的 plan，共用評估 SHALL 使用現行 local score components、運算順序、數值型別與權重；adjustment block 與 Gap MUST NOT 新增 score component，也 MUST NOT 計入 Steel allocation、Short／Mid／Long／Out counts、material ratio、under-4000 count、stock groups、length variation 或 joint count。驗證 MUST 對未受合法性變更影響的既有 components 使用 exact equality，不得使用浮點容差。

自動搜尋對 invalid candidate 的既有 penalty、候選去重與 tie-break SHALL 維持不變。因新增 adjustment block 而使候選由 invalid 變為 valid，或使正式 `tail_adjustment`／Gap projection 改變時，Top N 與整體排序 MAY 隨合法候選集合改變；GA stage、population／candidate count、seed、repair、merge、retention profile、停止條件與 Global Exact DP objective MUST 不變。

已封存 `global-waler-candidate-pool` capability 所建立的 Global output-retention 契約 SHALL 繼續成立：Single Waler candidate count MUST 維持既有 Top 5；Global Waler MAY 保留超過 5 個候選，但每個候選的尾端解析、合法性、score components、local score 及相同候選集合的 deterministic ordering MUST 仍符合本 Requirement。Single／Global retention 差異 MUST 由 Solver search／Application contract 決定，不得由 evaluator、人工編輯流程或 Presentation 推導。

#### Scenario: 合法 plan 評分

- **WHEN** 一個依新尾端完成規則合法、含或不含 adjustment block 的 plan 被共用評估
- **THEN** score MUST 仍由現行 purchase count、Steel material ratio penalty、under-4000 Steel segment count、distinct Steel stock groups、Steel length variation 與 Steel joint count components 組成
- **AND** 每個既有 component 的權重 MUST 不變
- **AND** adjustment block 與 Gap MUST NOT 產生額外 component、材料分類或庫存 assignment

#### Scenario: 相同 Steel plan 的既有 components 保持一致

- **WHEN** 變更前合法且變更後仍合法的 plan 具有相同 Steel segments、joints、材料 context 與 ratio targets
- **THEN** 每個既有 score component 與 local score MUST 與變更前以 exact equality 完全相等
- **AND** 尾端 adjustment／Gap projection 的改變 MUST NOT 回頭改寫 Steel score components

#### Scenario: 自動候選排序

- **WHEN** 相同候選集合在新尾端規則下的合法性未改變，且以相同 config、庫存與 random seed 進入自動 Solver
- **THEN** 每個候選的尾端組合 MUST 可重現，候選 score 與現有 deterministic ordering MUST 不變
- **AND** 合法候選的 score 與各 component MUST 以 exact equality 驗證
- **AND** adjustment block MUST NOT 作為隱藏的新 scoring weight

#### Scenario: Global output retention 擴大

- **WHEN** Global Waler 使用核准的專用候選保留政策
- **THEN** Global output candidate count MAY 大於 5
- **AND** 此變更 MUST NOT 改變任一候選的尾端解析、合法性、score components、local score 或既有 tie-break
- **AND** Single Waler SHALL 仍只輸出既有 Top 5

#### Scenario: 新總長規則改變候選合法性

- **WHEN** 候選原本因 `required_length - steel_length > 200 mm` 而 invalid，但可由一塊合法 adjustment block 與 `0～150 mm` Gap 完成
- **THEN** 候選 MUST 依新規則成為 valid
- **AND** Solver 結果 MAY 因合法候選集合改變而不同
- **AND** 系統 MUST NOT 調整 GA stage、seed、candidate count、retention profile 或其他搜尋參數補償

#### Scenario: Invalid candidate 相容投影

- **WHEN** 共用核心評估回報 invalid 自動候選
- **THEN** 自動搜尋輸出 MUST 保留既有 invalid-candidate penalty 語意
- **AND** 該相容 penalty MUST NOT 被當成另一套工程合法性或合法 plan 的 local score 公式

### Requirement: 具名問題識別與完整顯示
每個核心評估問題 MUST 帶有穩定、非空且不依賴顯示語言的具名 code。問題分類、篩選與去重 SHALL 使用 code 及必要的結構化 facts，MUST NOT 解析或比較中文顯示訊息。除人工畫面改為顯示全部 joint-clearance／non-purchasable issues，以及總長 issue 改為「鋼材總長不足／太長」外，既有使用者可見錯誤、警告、summary 與 details SHALL 維持相容。

#### Scenario: 同一問題有相同中文訊息
- **WHEN** 兩個 issues 的中文顯示訊息相同但 code 或結構化 facts 不同
- **THEN** 系統 MUST NOT 僅因訊息相同而將兩者視為同一問題

#### Scenario: 同一問題經不同流程產生
- **WHEN** 自動與人工路徑發現相同種類且相同 facts 的工程問題
- **THEN** 兩者 MUST 使用相同 issue code
- **AND** 下游流程 SHALL 能依 code 與 facts 穩定去重

#### Scenario: 顯示既有錯誤內容
- **WHEN** 評估結果投影到現有自動 diagnostics 或人工 legality 顯示
- **THEN** 未被已確認差異決策修改的錯誤、警告、summary 與 details MUST 維持既有語意與順序

#### Scenario: 人工畫面顯示全部接頭違規
- **WHEN** 同一 manual plan 有多個 joint-clearance issues
- **THEN** legality details MUST 依 joints 的既有輸入順序列出每一筆接頭位置與禁止區 facts
- **AND** summary MUST 顯示違規總數，不得只保留第一筆

#### Scenario: 人工畫面顯示全部不可購買料長
- **WHEN** 防禦性 manual evaluation 收到多個 non-purchasable segments
- **THEN** legality details MUST 依 segments 的既有輸入順序列出每一筆料長 issue
- **AND** 相同長度出現在不同 segment index 時 MUST 保留各自 facts，不得僅依中文訊息或 length 去重
- **AND** summary MUST 顯示違規總數，不得只保留第一筆

### Requirement: 搜尋政策與評估分離
共用 plan 評估 SHALL 只評估已給定的 segments／joints，不得改變或承擔 GA 候選生成、repair、stage escalation、random seed、population、候選輸出 retention、merge、停止條件或 tie-break 政策。Single／Global retention 差異 MUST 由 Solver search／Application contract 明確決定，不得由 evaluator、人工編輯流程或 Presentation 推導。

#### Scenario: Solver 執行既有搜尋流程
- **WHEN** 自動 Waler Solver 使用共用評估執行搜尋
- **THEN** GA stages、random seeds、population、repair 與停止條件 MUST 與變更前相同
- **AND** 只有 `global-waler-candidate-pool` 明確定義的 Global output retention MAY 改變對外 candidate count
- **AND** 共用評估 MUST NOT 產生額外候選、截斷候選或修改輸入候選

#### Scenario: Repair 只查詢 hard-rule 可行性
- **WHEN** GA repair 只需要判斷暫存 candidate 是否存在任一 hard issue
- **THEN** repair MAY 在第一個 hard issue 後停止該次內部可行性探測，且 MUST NOT materialize 未被使用的完整 issue list 或顯示訊息
- **AND** 該布林結果 MUST 與使用相同 hard-rule traversal 完整收集 issues 後的「issue list 是否為空」完全相同
- **AND** 正式 `evaluate_waler_plan()` 仍 MUST 收集並回傳全部 hard issues，不得套用 repair 的 short-circuit projection
- **AND** repair steps、輸出 chromosome、stage、seed、score 與排序 MUST 維持不變

#### Scenario: 人工 plan 未經自動搜尋修補
- **WHEN** 使用者提交人工 segments
- **THEN** 系統 MUST 直接評估該 plan
- **AND** MUST NOT 套用 GA repair、Global retention profile 或搜尋 heuristic 使人工 plan 自動變形


