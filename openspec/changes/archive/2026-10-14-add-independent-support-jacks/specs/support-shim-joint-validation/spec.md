# Support Shim／Joint 多 Jack 驗證變更

## 閱讀導航

- **P0 現在必讀**：「Shim placement SHALL follow normalized endpoint Waler types」、「Validation issues SHALL follow a deterministic priority」。
- **P1 實作前閱讀**：合法尺寸、共用 validator 與 optimization scope Requirements；搭配 `../support-jack-configuration/spec.md` 的數量、分離、score。
- **P2 需要時再讀**：saved-result Requirement 與兩份 Project deltas；未修改的 RC terminal 1600 mm 例外仍讀主規格。Waler Solver 可先跳過。

## 規劃狀態

U1已確認採From→To同向求解／人工全域重算gate，整個change為規劃就緒（已授權 apply；實作／驗證進度見 `../../tasks.md`）；方向failure拒絕staging，與此文件的可確認保存local engineering-invalid布局分開。保存／載入不重跑方向gate，精確行為見`../support-adjacency/spec.md`。

## RENAMED Requirements

- FROM: `### Requirement: Saved legacy results SHALL be revalidated only on recalculation`
- TO: `### Requirement: Saved schema 4 results SHALL preserve their verdict until recalculation`

## MODIFIED Requirements

### Requirement: Jack 與非零 Shim 必須使用既有合法尺寸

Support ordered pieces 中每一支 Jack SHALL 恰為 `600 mm`。每一塊非零 Shim SHALL 為 `100 mm`、`150 mm`、`200 mm` 或 `300 mm`；`0` SHALL 依既有規格表示沒有 Shim piece。可解析但尺寸不符的人工或 direct-call layout SHALL 保持可評估，正式 plan verdict SHALL 為 invalid，且 SHALL 提供可辨識的尺寸原因。這類修改前未被尺寸規則判 invalid 的 layout SHALL 套用既有 invalid-candidate penalty 公式；除 invalid penalty 與因此改變的 total score 外，既有 score components SHALL 不變。

#### Scenario: Jack 尺寸正確

- **WHEN** 每支 Jack 的長度恰為 `600 mm`
- **THEN** validator SHALL NOT 單因 Jack 尺寸產生 issue

#### Scenario: Jack 尺寸錯誤

- **WHEN** ordered pieces 含有一支 `700 mm` Jack
- **THEN** Support plan SHALL 為 invalid
- **AND** reason SHALL 可辨識為 Jack 尺寸問題

#### Scenario: Shim 尺寸錯誤

- **WHEN** ordered pieces 含有一塊 `145 mm` Shim
- **THEN** Support plan SHALL 為 invalid
- **AND** reason SHALL 可辨識為 Shim 尺寸問題

#### Scenario: 自動 Solver 只產生既有合法尺寸

- **WHEN** Support 自動 Solver 以相同 Project input、search config、cache state 與 random seed 產生候選
- **THEN** 每個候選中的每支 Jack SHALL 為 `600 mm`
- **AND** 每塊非零 Shim SHALL 屬於 `100 mm`、`150 mm`、`200 mm` 或 `300 mm`
- **AND** 等價單 Jack 設定在本 change 前後的候選集合、每個 score component、total score 與 deterministic 排序 SHALL 完全相同

#### Scenario: 人工與直接呼叫的錯誤尺寸成為 invalid

- **WHEN** 一個修改前只因尺寸未進入正式 verdict 而被視為 valid 的 Jack 或 Shim 錯誤尺寸 layout，經由人工 staged recalculation 或 direct core evaluation 評估
- **THEN** plan SHALL 由 valid 改為 invalid，並產生相同的尺寸 issue
- **AND** invalid penalty SHALL 依既有 invalid-candidate penalty 公式由 `0` 改為對應值
- **AND** short、joint、gap、Jack edge 及其他既有 score components SHALL 與修改前完全相同
- **AND** total score SHALL 只因既有 invalid penalty 的加入而改變
- **AND** 可解析的人工 layout SHALL 仍可依既有 staged invalid 語意保存

#### Scenario: 共用評估與人工流程投影相同錯誤尺寸

- **WHEN** 相同的錯誤 Jack 或 Shim 尺寸分別經由 direct core evaluation 與人工 staged recalculation 評估
- **THEN** 兩條路徑 SHALL 產生相同的 invalid verdict 與尺寸 issue
- **AND** 人工編輯的前置回饋 SHALL 從相同正式 issue 投影，不得建立另一個尺寸 verdict
- **AND** Presentation SHALL NOT 自行改寫 verdict

### Requirement: Shim placement SHALL follow normalized endpoint Waler types

在Jack數量及Shim數量前提成立時，Shim placement SHALL 依 normalized From／To Waler 類型判斷：Steel／Steel 的唯一非零 Shim SHALL 緊鄰任一 Jack；只有一端為 RC 時，Shim SHALL 位於該 RC terminal；兩端皆為 RC 時，Shim SHALL 位於任一 terminal。沒有Shim時placement SHALL 為not-applicable且不產生issue；Jack或Shim數量前提不成立而無法評估placement時 SHALL 記not-evaluable，不能宣告pass或猜測fail。雙 Jack 不增加每個 layout 最多一塊非零 Shim 的上限，也不改變 RC terminal Shim／first-Steel 的唯一 end-zone 例外。

#### Scenario: Steel to Steel Shim adjacent to Jack

- **WHEN** normalized From／To Waler 類型皆為 Steel
- **AND** 唯一 Shim 緊鄰任一 Jack
- **THEN** Shim placement SHALL 為 valid

#### Scenario: Steel to Steel Shim away from Jack

- **WHEN** normalized From／To Waler 類型皆為 Steel
- **AND** 唯一 Shim 未緊鄰任何 Jack
- **THEN** layout SHALL 為 invalid
- **AND** reason SHALL 可辨識為 Shim placement 問題

#### Scenario: From RC terminal Shim

- **WHEN** normalized From 類型為 RC 且 To 類型為 Steel
- **AND** 唯一 Shim 是 ordered pieces 的第一個 piece
- **THEN** Shim placement SHALL 為 valid

#### Scenario: To RC terminal Shim

- **WHEN** normalized From 類型為 Steel 且 To 類型為 RC
- **AND** 唯一 Shim 是 ordered pieces 的最後一個 piece
- **THEN** Shim placement SHALL 為 valid

#### Scenario: Both endpoints are RC

- **WHEN** normalized From／To 類型皆為 RC
- **AND** 唯一 Shim 位於 ordered pieces 的任一 terminal
- **THEN** Shim placement SHALL 為 valid
- **AND** 非 terminal Shim SHALL 為 invalid

#### Scenario: 雙 Jack 的 Shim 可鄰接第二支

- **WHEN** Steel／Steel layout 有兩支合法分離的 Jack，唯一 Shim 緊鄰第二支
- **THEN** Shim placement SHALL 為 valid
- **AND** 兩支 Jack 間仍 MUST 至少含一段合法鋼材

#### Scenario: 雙 Jack 不增加 Shim 數量

- **WHEN** 雙 Jack layout 含兩塊非零 Shim
- **THEN** layout SHALL 為 invalid，reason SHALL 依既有 gate 回報 Shim count 問題

### Requirement: Validation issues SHALL follow a deterministic priority

Support validation reason SHALL 使用固定優先順序：Jack count、Jack size、Shim count、Shim size、Shim placement、Jack separation、gap、forbidden joint、Steel length。完整issues SHALL 以相同固定順序保存所有安全可判定且實際成立的問題；對前提不成立的check SHALL 記not-evaluable，不虛構pass／fail。高優先 gate 未通過時 SHALL 只限制primary reason／reason_issues要顯示哪些issues；gate SHALL NOT 中止完整 candidate evaluation、scoring 或 penalty 計算。既有扣分輸入與計算（包含 `count_forbidden_piece_joints` 等既有項目）SHALL 仍完整執行。其餘可同時回報的 issues SHALL 依固定順序組成 reason，且不受 piece iteration、collection 或執行順序影響。

#### Scenario: Invalid Jack count suppresses later issues

- **WHEN** ordered pieces 的 Jack 數量不符合該支撐設定的 1／2 數量
- **THEN** reason SHALL 只包含 Jack 數量問題
- **AND** reason builder SHALL NOT 回報 Jack size、Shim count、Shim size、Shim placement、Jack separation、gap、forbidden joint 或 Steel length issue
- **AND** candidate evaluation SHALL 仍計算修改前會計算的所有score／penalty，完整structured issues保留所有安全可判定的後續問題，not-evaluable項目不生成猜測issue

#### Scenario: Invalid Jack size suppresses later issues

- **WHEN** Jack 數量正確但任一 Jack 尺寸不符合既有合法尺寸
- **THEN** reason SHALL 只包含 Jack 尺寸問題
- **AND** candidate evaluation SHALL 仍完整計算score inputs／components／invalid penalty，且保留其他安全可判定的structured issues；reason gate不刪issues

#### Scenario: Multiple Shims suppress placement and later issues

- **WHEN** Jack 數量與尺寸正確
- **AND** ordered pieces 含有超過一塊非零 Shim
- **THEN** reason SHALL 只包含 Shim 數量問題
- **AND** reason builder SHALL NOT 回報 Shim size、Shim placement、Jack separation、gap、forbidden joint 或 Steel length issue
- **AND** candidate evaluation SHALL 仍計算修改前會計算的所有 score／penalty 項目

#### Scenario: Invalid Shim size suppresses later issues

- **WHEN** Jack 與 Shim 數量 gate 均通過，但唯一非零 Shim 尺寸不合法
- **THEN** reason SHALL 只包含 Shim 尺寸問題
- **AND** candidate evaluation SHALL 仍計算修改前會計算的所有 score components，並套用既有 invalid-candidate penalty 公式

#### Scenario: Remaining issues have stable order

- **WHEN** Jack count、Jack size、Shim count 與 Shim size gate 均通過
- **AND** layout 同時觸發兩個或以上其餘 issues
- **THEN** reason SHALL 依 Shim placement、Jack separation、gap、forbidden joint、Steel length 的順序組成
- **AND** 等價 pieces 或 checks 以不同 iteration／execution order 執行時 SHALL 產生相同 reason

#### Scenario: 分離問題與其他問題完整計算

- **WHEN** count／size gates 通過但兩支 Jack 間沒有合法鋼材，且同時有 gap／joint 問題
- **THEN** reason SHALL 依 Shim placement、Jack separation、gap、forbidden joint、Steel length 順序回報適用 issues
- **AND** gate MUST NOT 省略既有 scoring 或 penalty 計算

### Requirement: Automatic and manual Support validation SHALL share the same contract

自動 Solver evaluation 與人工 Support editor staged recalculation SHALL 使用相同的 Jack count／size、Jack separation、Waler type normalization、Shim count、Shim placement、RC terminal exception 與 issue priority。Presentation SHALL NOT 複製這些工程規則。

#### Scenario: Automatic candidate violates Shim rule

- **WHEN** 自動求解評估的 ordered pieces 違反本 capability
- **THEN** Support evaluation SHALL 將候選判為 invalid
- **AND** 候選 SHALL NOT 以合法方案進入後續選擇

#### Scenario: Manual edit violates Shim rule

- **WHEN** 人工編輯產生可解析但違反本 capability 的 ordered pieces
- **THEN** staged Support plan SHALL 使用與自動 evaluation 相同的 invalid verdict 與 issue priority

### Requirement: Saved schema 4 results SHALL preserve their verdict until recalculation

只有通過現行 schema 4 Project 結構與成果一致性驗證的已保存 Support result，系統 SHALL 保留其 valid／reason／score 與 metadata，MUST NOT 僅因載入自動重新進行工程合法性評估或改寫結果。下一次完整求解或人工 staged recalculation SHALL 套用現行規則。schema 3 舊結構 MUST 依 Project compatibility 拒絕，MUST NOT 藉本 requirement 補建複數 Jack facts 或繞過結構驗證。

#### Scenario: Load a legacy saved result

此Scenario名稱沿用base識別名以保留既有回歸；適用資料限schema4現行結構，不表示schema3成果可載入。

- **WHEN** Project 載入一筆符合現行 schema 4 的已保存 Support result
- **THEN** 系統 SHALL 保留該結果及其 metadata
- **AND** SHALL NOT 僅因載入而改寫 valid／invalid 狀態

#### Scenario: Recalculate after loading

- **WHEN** 使用者對已載入 Project 執行 Support 重算或 staged recalculation
- **THEN** 新結果 SHALL 套用本 capability 的全部規則

#### Scenario: 舊結構不進入成果 hydration

- **WHEN** 開啟 schema 3 單值 Jack 結構的 Project
- **THEN** 系統 MUST 在採用前拒絕並提示重新建立專案
- **AND** 本 requirement MUST NOT 啟用舊結果轉換

### Requirement: Optimization behavior outside legality SHALL remain unchanged

除 support-jack-configuration 的明確 1／2 數量、完整位置候選及逐 Jack 端部計算，以及 support-adjacency 的From→To同向gate、同區 spacing／跨區 penalty 變更外，系統 SHALL 維持既有 score 數值權重、材料比例、候選上限、Beam Width、Random Seed、搜尋階段、SharedLayoutGroup identity 與 DXF 雙路辨識。reason gates MUST NOT 改寫 scoring 路徑。對數量 1 的等價且已通過方向gate之Phase 1 input，候選 pieces、單支 score／breakdown、排序 SHALL 與修改前相同；兩支 layout 按新增明確規則評估，不要求沿用舊版把兩支 Jack 當成 count-invalid 的結果。Phase 1 cache SHALL 維持 runtime-only，但必須更新 identity 防止重用舊單值語意。

#### Scenario: Legal layout keeps existing score

- **WHEN** 數量 1 的 ordered pieces 在修改前後皆符合 hard constraints
- **THEN** Support score 與 score breakdown SHALL 保持既有計算方式

#### Scenario: Invalid candidate keeps existing score and ordering

- **WHEN** 設定數量1且實際恰一支Jack的不合法 candidate 在修改前已有 score、penalty 與 score breakdown
- **THEN** 修改後的 score、penalty 與 score breakdown SHALL 與修改前完全相同，不使用容差
- **AND** 該 candidate 相對於其他既有 candidates 的排序 SHALL 保持不變
- **AND** reason gate SHALL NOT 略過 `count_forbidden_piece_joints` 或任何修改前會執行的扣分計算

#### Scenario: Count-invalid 的端部分數採實際數量

- **WHEN** actual Jack數量不符合設定並明確evaluation或人工重算
- **THEN** SHALL 依support-jack-configuration逐支累計全部actual Jack端部分數，actual0為0
- **AND** count issue／invalid verdict仍成立，不要求沿用舊缺值／first-Jack造成的端部score；其他既有weights與formulas維持

#### Scenario: Existing real drawing remains stable

- **WHEN** 既有實際圖面 fixture 的單 Jack 設定、Waler identity 與類型一致，layouts 符合本 capability，且所有適用跨 unit Jack comparisons 都在同區域
- **THEN** Phase 1 候選集合與單支分數 SHALL 與修改前一致；Phase 2 SHALL 按新同區比較契約驗證
- **AND** 不得為通過此回歸而調整 scoring 或 search 參數

#### Scenario: Reversed double-support members keep exact identity behavior

- **WHEN** 兩支幾何合格的 Strut 方向相反但對應相同精確 Waler ID pair
- **THEN** 既有 DXF canonical endpoint mapping SHALL 維持原雙路辨識結果
- **AND** 本 capability SHALL NOT 以 Waler chain 或 type-only 比對取代 exact identity contract

## ADDED Requirements

### Requirement: Evaluation facts、完整 issues 與 primary reason 必須分開

一次Support evaluation SHALL 共用既有typed validation source並分開保存全部安全可執行的evaluation facts／score inputs、所有實際成立的structured issues，以及priority投影的primary reason。issue MUST 有穩定code／message／必要facts；separation的新code為`invalid_jack_separation`。same-kind多筆issues SHALL 按必要facts deterministic排序，不依collection執行順序。

count／Jack size／Shim count／Shim size gates SHALL 只控制reason顯示，不停止joints、gap、forbidden、Steel length、Jack-edge或既有扣分。若前提無效不能安全作某項判斷，check SHALL 標`not_evaluable`，不當成pass／fail且不生成工程issue；沒有適用構件的check SHALL 標`not_applicable`。

Solver、manual editor、detailed diagnostics SHALL 讀同一issues集合；formatter MUST NOT 重算verdict或從primary reason文字反推完整issues。schema4 SHALL 保存完整`validation_issues`與`not_evaluable_checks`，load只恢復已保存資訊／驗證結構，不重新工程evaluation或改寫valid／reason／score。

#### Scenario: Count gate 只壓制文字

- **WHEN** count失敗且gap／不可購買Steel問題可安全判定
- **THEN** structured issues SHALL 同時保存count／gap／Steel issues，primary reason只顯示count
- **AND** 完整score inputs及invalid penalty SHALL 仍計算

#### Scenario: Size gates 仍保留其他問題

- **WHEN** count正確，但Jack size或Shim size錯誤，且forbidden／gap問題成立
- **THEN** primary reason SHALL 依既有gate顯示尺寸問題，完整issues SHALL 保留其餘安全可計算問題
- **AND** iteration改變不得改issue order或score inputs

#### Scenario: Separation 與不可購買 Steel 分別保留

- **WHEN** 實際兩支Jack間只有不可購買Steel
- **THEN** SHALL 同時有invalid_jack_separation與invalid_steel_length issue，前者排在gap之前、後者依既有Steel priority
- **AND** 不能把separation失敗當成跳過其他layout checks的理由

#### Scenario: Separation 成立但其他工程問題失敗

- **WHEN** 兩Jack間有正長可購買Steel，但其boundary落入Column／Beam／端部禁區
- **THEN** separation fact SHALL 為成立，overall validity仍為invalid且保留forbidden issue

#### Scenario: Check 前提無效

- **WHEN** 無Jack而需要檢查Shim／Jack adjacency，或實際Jack個數不是2而需要雙Jackseparation
- **THEN** 對應check SHALL 為not-evaluable，不虛構pass／fail；其餘可安全的檢查仍執行

#### Scenario: 手動與Solver使用同一資料

- **WHEN** 相同parseable pieces經core evaluation與manual staging
- **THEN** complete issues／reason projection／facts／score inputs SHALL 相同，UI不得自行加減工程issues

#### Scenario: 工程 count-invalid 成果重新載入

- **WHEN** 已確認保存的數量不符布局具有完整實際placements及issues
- **THEN** schema4 load SHALL 恢復原invalid／reason／score／issues，不要求JackCount等於實際數量，不重新evaluation

