# Support Shim Joint Validation Specification

## 閱讀導航

- **P0 現在必讀（2 項）**：「Shim placement SHALL follow normalized endpoint Waler types」及「Validation issues SHALL follow a deterministic priority」。
- **P1 實作前閱讀**：Jack／Shim 合法尺寸、最多一塊 Shim、RC terminal 例外、共用 validation 及「Evaluation facts、完整 issues 與 primary reason 必須分開」。
- **P2 需要時再讀**：保存成果、人工 invalid 保存及 optimization boundary Requirements；完整 Jack 配置讀 `../support-jack-configuration/spec.md`，方向 gate 讀 `../support-adjacency/spec.md`。Waler Solver 可先跳過。
- **規則分類**：尺寸、Shim placement 與 joint 禁區是 Engineering Hard Constraints；score／penalty 與合法性分層，reason priority／完整 issues／保存 verdict 是呈現與資料契約。

## Purpose

定義 Support ordered pieces 的 Shim 數量與位置、Waler 類型正規化、RC terminal joint 唯一例外、錯誤優先順序，以及自動 Solver 與人工 Support 編輯的共用 observable behavior。

## Requirements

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

### Requirement: Support layout SHALL contain at most one nonzero Shim

每個 Support ordered layout SHALL 包含零塊或一塊非零 Shim。`shim = 0` SHALL 表示沒有 Shim piece；零長或負長 piece SHALL NOT 進入 normalized ordered pieces。含有超過一塊非零 Shim 的可解析排列 SHALL 被判定為 engineering invalid，而非 parse failure。

#### Scenario: No Shim

- **WHEN** Support 的 Shim 設定為 `0`
- **THEN** normalized ordered pieces SHALL 不包含 Shim piece
- **AND** validator SHALL NOT 產生 Shim count 或 placement issue

#### Scenario: One nonzero Shim

- **WHEN** ordered pieces 恰有一塊長度大於 `0` 的 Shim
- **THEN** validator SHALL 依 Waler 類型與所在位置檢查該 Shim
- **AND** SHALL NOT 單因 Shim 數量將 layout 判為 invalid

#### Scenario: More than one nonzero Shim

- **WHEN** ordered pieces 含有兩塊或以上非零 Shim
- **THEN** validator SHALL 將 layout 判為 invalid
- **AND** reason SHALL 可辨識為 Shim 數量問題
- **AND** reason SHALL NOT 再回報 Shim placement issue
- **AND** 此 reason gate SHALL NOT 略過任何修改前既有的 score／penalty 計算

#### Scenario: Zero-length manual piece

- **WHEN** 人工輸入含有長度為 `0` 或負數的 Shim piece
- **THEN** normalization SHALL 依既有 basic input validation 拒絕該 piece
- **AND** 該輸入 SHALL NOT 被當成可保存的 engineering-invalid ordered layout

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

### Requirement: Missing or unrecognized Waler type SHALL normalize to Steel

Waler 類型為缺失、空白或無法辨識的值時，Shim placement 驗證與 RC terminal 例外判定 SHALL 一律視為 Steel。只有可辨識的 RC 類型 SHALL 啟用 RC terminal 規則。

#### Scenario: Missing endpoint type follows Steel placement

- **WHEN** 某端 Waler 類型缺失或為空白
- **THEN** 該端 SHALL 以 Steel 參與 Shim placement 判斷
- **AND** 該端 SHALL NOT 取得 RC terminal 例外

#### Scenario: Unrecognized endpoint type follows Steel placement

- **WHEN** 某端 Waler 類型不是可辨識的 RC 或 Steel 表示
- **THEN** 該端 SHALL 以 Steel 參與 Shim placement 判斷
- **AND** 該端 SHALL NOT 取得 RC terminal 例外

#### Scenario: Explicit RC endpoint keeps RC behavior

- **WHEN** 某端 Waler 類型可辨識為 RC
- **THEN** 該端 SHALL 依 RC terminal placement 與 joint exception 規則判斷

### Requirement: RC terminal Shim to first Steel boundary SHALL be the only 1600 mm exception

一般 Support material joint 在兩端各 `1600 mm` 範圍內 SHALL 為 forbidden。唯一例外 SHALL 是 normalized RC 端的 terminal Shim 與朝 Strut 內部第一段相鄰 Steel 之 boundary，且只忽略該 RC 端對應的 end zone。例外 SHALL NOT 套用至 Shim／Jack、Shim／Shim、非 terminal Shim、其他 joints、Column `±830 mm` 或 Beam `±550 mm` 禁區。`1600 mm` 邊界 SHALL 採 inclusive forbidden semantics。

#### Scenario: From RC terminal Shim to first Steel

- **WHEN** From 端 normalized 類型為 RC
- **AND** ordered pieces 以 terminal Shim 接第一段 Steel 開始
- **AND** 該 boundary 位於 From 端 `1600 mm` end zone 且不在 Column／Beam 禁區
- **THEN** 該 boundary SHALL NOT 因 From end zone 被判 invalid

#### Scenario: To RC first Steel to terminal Shim

- **WHEN** To 端 normalized 類型為 RC
- **AND** ordered pieces 以第一段 Steel 接 terminal Shim 結束
- **AND** 該 boundary 位於 To 端 `1600 mm` end zone 且不在 Column／Beam 禁區
- **THEN** 該 boundary SHALL NOT 因 To end zone 被判 invalid

#### Scenario: Terminal Shim adjacent to Jack

- **WHEN** RC terminal Shim 的相鄰 piece 是 Jack 而非 Steel
- **THEN** boundary SHALL 仍受 `1600 mm` end zone 限制
- **AND** layout SHALL 為 invalid

#### Scenario: Other joint in the same end zone

- **WHEN** RC terminal Shim 與第一段 Steel boundary 以外的 joint 位於相同 `1600 mm` end zone
- **THEN** 該 joint SHALL 仍被判為 forbidden

#### Scenario: Column or Beam overlaps the exception boundary

- **WHEN** 合格的 RC terminal Shim／Steel boundary 同時位於 Column 或 Beam 禁區
- **THEN** 該 boundary SHALL 仍被判為 forbidden

#### Scenario: Missing type cannot use the exception

- **WHEN** terminal Shim 所在端的 Waler 類型缺失、空白或無法辨識
- **AND** Shim／Steel boundary 位於該端 `1600 mm` end zone
- **THEN** 該端 SHALL 視為 Steel
- **AND** 該 boundary SHALL 為 forbidden

#### Scenario: Joint exactly at 1600 mm

- **WHEN** 非豁免 joint 位於距端點恰好 `1600 mm` 的 station
- **THEN** 該 joint SHALL 被判為 forbidden

### Requirement: Validation issues SHALL follow a deterministic priority

Support validation reason SHALL 使用固定順序：Jack count、Jack size、Shim count、Shim size、Shim placement、前置雙 Jack separation、gap、forbidden joint、Steel length、必要接點、適用Jack側別。高優先 gate SHALL 只限制 reason，MUST NOT 中止安全可執行的完整 evaluation、issues、既有 scoring inputs／penalty；count／size／Shim count／size early gates 及 not-evaluable 契約 SHALL 沿用前置基線。必要接點 SHALL 在其餘可同時回報問題之後按指定位置遞增排序；每位置沒有內部交界 SHALL 報 missing issue，有交界但兩側非 Steel SHALL 報 kind issue，同位置不得同時報兩者。完整issues SHALL 保留必要位置、槽位、實際種類及piece index；側別issues SHALL 排於接點issues之後，按position／slot／actual Jack piece_index排序，帶side、cut_region、actual region與start／end。缺接點或count失敗 MUST NOT 略過安全可算的side facts；無適用Jack標not_applicable，不生成side issue，不解析reason。

#### Scenario: Invalid Jack count suppresses later issues

- **WHEN** ordered pieces 的 Jack count 不符設定且缺必要接點
- **THEN** reason SHALL 只報 count，完整 issues SHALL 仍含可安全評估的必要接點 issues 及其他問題
- **AND** SHALL 完整執行原 scoring 路徑

#### Scenario: Invalid Jack size suppresses later issues

- **WHEN** Jack count 正確但尺寸錯誤
- **THEN** reason SHALL 沿用 size gate，完整 issues 及原 penalty／components SHALL 仍保留

#### Scenario: Multiple Shims suppress placement and later issues

- **WHEN** Jack gates 通過且非零 Shim 超過一塊
- **THEN** reason SHALL 只報 Shim count，placement SHALL 沿前置標不可評估，其他安全檢查 SHALL 繼續

#### Scenario: Invalid Shim size suppresses later issues

- **WHEN** count gates 通過但非零 Shim 尺寸錯誤
- **THEN** reason SHALL 沿用 Shim size gate，完整必要接點 issues 與原 scoring SHALL 不丟失

#### Scenario: Remaining issues have stable order

- **WHEN** early gates 通過且同時有 placement／separation／gap／禁區／Steel／必要接點問題
- **THEN** reason 及完整 issues SHALL 依指定順序，必要接點依位置排序，不因 checks 的執行順序而變

#### Scenario: 分離問題與其他問題完整計算

- **WHEN** count／size gates 通過，但兩支 Jack 間沒有合法 Steel，且同時有 gap／joint／必要接點問題
- **THEN** SHALL 依 Shim placement、Jack separation、gap、forbidden joint、Steel length、必要接點的順序回報適用 issues
- **AND** gate MUST NOT 省略完整 issues 與既有 scoring／penalty 計算

#### Scenario: 側別 issue 與早期 gate 分開

- **WHEN** 有count／size等早期問題，且可由pieces安全計算某個適用Jack的側別不符
- **THEN** primary reason SHALL 沿原gate；完整issues SHALL 保留side、slot、region及actual endpoints，不只留下第一個reason

#### Scenario: 不適用側別不生成 issue

- **WHEN** 已填斷點但side=any，或沒有實際Jack在該點區域
- **THEN** SHALL 保留接點檢查，側別不產生issue；不增加missing Jack或交錯issue

### Requirement: Automatic and manual Support validation SHALL share the same contract

自動 Solver evaluation 與人工 Support editor staged recalculation SHALL 使用相同的 Jack count／size、Jack separation、Waler type normalization、Shim count、Shim placement、RC terminal exception 與 issue priority。Presentation SHALL NOT 複製這些工程規則。

#### Scenario: Automatic candidate violates Shim rule

- **WHEN** 自動求解評估的 ordered pieces 違反本 capability
- **THEN** Support evaluation SHALL 將候選判為 invalid
- **AND** 候選 SHALL NOT 以合法方案進入後續選擇

#### Scenario: Manual edit violates Shim rule

- **WHEN** 人工編輯產生可解析但違反本 capability 的 ordered pieces
- **THEN** staged Support plan SHALL 使用與自動 evaluation 相同的 invalid verdict 與 issue priority

### Requirement: Parseable manual invalid layouts SHALL remain saveable

可解析且通過 basic piece normalization 的人工 ordered pieces，即使因 Shim count、placement 或 joint rule 失敗，SHALL 沿用既有 staged invalid 保存語意，更新 calculated time、result metadata 與 dirty state。不可解析或含非正長 piece 的輸入 SHALL 繼續依既有流程拒絕，且不得改變已 committed result。

#### Scenario: Save an engineering-invalid edit

- **WHEN** 人工 ordered pieces 可解析但違反本 capability
- **THEN** staged recalculation SHALL 保存 invalid Support result 與可辨識 reason
- **AND** SHALL 沿用既有 result mutation semantics

#### Scenario: Reject an unparseable edit

- **WHEN** 人工輸入無法解析或未通過 basic piece normalization
- **THEN** edit SHALL 被拒絕
- **AND** committed Support result SHALL 保持不變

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

本 capability SHALL 沿用前置完成後的 Support 正式 scoring／penalty 公式、數值權重、breakdown components、材料比例、candidate／DP／Beam 容量、seed、search stages、Jack adjacency、SharedLayoutGroup identity 及 DXF 雙路辨識。三槽均未啟用時 SHALL 保留前置候選集合、順序、scores 與完整結果；有設定時 SHALL 只以必要條件改變搜尋空間及合法候選集合，不新增獎勵／專用扣分。相同且前後皆合法排列的所有 score components SHALL exact equal；僅因新必要接點或適用側別變invalid 的排列 SHALL 只依既有 generic invalid penalty 公式改變 invalid component／total，其他 components MUST 不變。原本已 invalid 的排列 SHALL 保留既有 penalty／components，不按缺少位置個數重複加罰。Reason gate MUST NOT 跳過既有 forbidden-joint scoring。Phase 1 cache SHALL 維持 runtime-only；允許新增成對位置／side、有效region來源及規則版本作identity，不提升 persisted search-policy version。無法保持此邊界時 implementation SHALL 停止回報。

#### Scenario: Legal layout keeps existing score

- **WHEN** 同排列在空設定與已滿足的必要位置下皆合法
- **THEN** score 及 breakdown SHALL 完全相等

#### Scenario: Invalid candidate keeps existing score and ordering

- **WHEN** 原已 invalid 排列另缺必要接點或適用side違規
- **THEN** 原 score／breakdown／penalty SHALL exact equal，只新增 issues；相同候選集合的既有排序 SHALL 保留，reason gate 不略過原 forbidden-joint scoring

#### Scenario: Count-invalid 的端部分數採實際數量

- **WHEN** actual Jack 數量不符合設定並明確 evaluation 或人工重算
- **THEN** SHALL 沿前置 support-jack-configuration 逐支累計全部 actual Jack 端部分數，actual0 為 0
- **AND** count issue 與 invalid verdict 仍成立；本change新增必要接點與同區Jack側別，不將原先 first-Jack／缺值的舊分數當前置基線，其他既有 weights／formulas 維持

#### Scenario: Existing real drawing remains stable

此 Scenario 只談前置基線之回歸，不把 Preview／DXF 渲染距離或 RCterminal 名稱當作物理 Gapallocation 已確認的證據。

- **WHEN** 前置基線的實際 fixture 所有三槽皆未啟用
- **THEN** 候選及結果 SHALL 完全一致，不調參補回歸

#### Scenario: Reversed double-support members keep exact identity behavior

- **WHEN** 雙路辨識／canonical endpoint mapping 處理精確 Waler ID pair
- **THEN** SHALL 保留其 identity 與 mapping，不因必要位置新增 Waler-chain 或 type-only 比對

#### Scenario: Newly invalid candidate uses existing penalty once

- **WHEN** 原合法排列因一個或多個必要位置未滿足而變 invalid
- **THEN** SHALL 只套用一次既有 invalid 公式，不新增 per-position penalty，其他 components SHALL 不變

#### Scenario: 只有新側別違規套既有 penalty 一次

- **WHEN** base原合法且所有必要接點已命中，但一個或多個適用Jack違反指定side
- **THEN** SHALL 判invalid、只套既有generic penalty一次，其他components不變，不按slot／Jack數量加罰；原已invalid的分數仍維持

#### Scenario: 相鄰同側不新增評分或警告

- **WHEN** 相鄰普通支撐的使用者設定均為inside，且所有適用工程規則成立
- **THEN** SHALL 不新增交錯penalty／warning／issue，既有同區500 mm與shared identity仍保持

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


