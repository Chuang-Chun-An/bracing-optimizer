# 必要接點與共用評估順序

## 閱讀導航

- **P0 現在必讀**：「Validation issues SHALL follow a deterministic priority」。
- **P1 實作前閱讀**：「Optimization behavior outside legality SHALL remain unchanged」及 `../../design.md` D2／D3；需先承接雙 Jack change 的 separation 順序與 score contract。
- **P2 需要時再讀**：主規格 RC terminal 例外、editor 保存與新必要接點規格。Waler 與 DXF recognition 可先跳過。

## MODIFIED Requirements

使用者已確認材料累積整數 mm 精確命中；Gap 不參與 boundary。以下不變事項沿用現有 Solver 前綴 station 語意，不把 terminal placement、Gap 餘長或繪圖方式宣稱為物理 Gap allocation。Shim 合法尺寸 100／150／200／300 mm、整支最多一塊、依端型的 placement 及 RC 唯一例外均維持；多點或雙 Jack 不增加 Shim 上限。4780 等必要位置的算術不可達由自動入口預檢警告並停止，與可解析人工布局的 invalid verdict／保存分開。本輪僅寫規劃、不修改production，未來只新增必要接點及同區Jack側別，不改既有Shim／Jack／Gap規則，也不執行 implementation verification。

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

### Requirement: Optimization behavior outside legality SHALL remain unchanged

本 capability SHALL 沿用前置完成後的 Support 正式 scoring／penalty 公式、數值權重、breakdown components、材料比例、candidate／DP／Beam 容量、seed、search stages、Jack adjacency、SharedLayoutGroup identity 及 DXF 雙路辨識。三槽均未啟用時 SHALL 保留前置候選集合、順序、scores 與完整結果；有設定時 SHALL 只以必要條件改變搜尋空間及合法候選集合，不新增獎勵／專用扣分。相同且前後皆合法排列的所有 score components SHALL exact equal；僅因新必要接點或適用側別變invalid 的排列 SHALL 只依既有 generic invalid penalty 公式改變 invalid component／total，其他 components MUST 不變。原本已 invalid 的排列 SHALL 保留既有 penalty／components，不按缺少位置個數重複加罰。Reason gate MUST NOT 跳過既有 forbidden-joint scoring。Phase 1 cache SHALL 維持 runtime-only；允許新增成對位置／side、有效region來源及規則版本作identity，不提升 persisted search-policy version。無法保持此邊界時 implementation SHALL 停止回報。

#### Scenario: Legal layout keeps existing score

- **WHEN** 同排列在空設定與已滿足的必要位置下皆合法
- **THEN** score 及 breakdown SHALL 完全相等

#### Scenario: Newly invalid candidate uses existing penalty once

- **WHEN** 原合法排列因一個或多個必要位置未滿足而變 invalid
- **THEN** SHALL 只套用一次既有 invalid 公式，不新增 per-position penalty，其他 components SHALL 不變

#### Scenario: Invalid candidate keeps existing score and ordering

- **WHEN** 原已 invalid 排列另缺必要接點或適用side違規
- **THEN** 原 score／breakdown／penalty SHALL exact equal，只新增 issues；相同候選集合的既有排序 SHALL 保留，reason gate 不略過原 forbidden-joint scoring

#### Scenario: Existing real drawing remains stable

此 Scenario 只談前置基線之回歸，不把 Preview／DXF 渲染距離或 RCterminal 名稱當作物理 Gapallocation 已確認的證據。

- **WHEN** 前置基線的實際 fixture 所有三槽皆未啟用
- **THEN** 候選及結果 SHALL 完全一致，不調參補回歸

#### Scenario: Count-invalid 的端部分數採實際數量

- **WHEN** actual Jack 數量不符合設定並明確 evaluation 或人工重算
- **THEN** SHALL 沿前置 support-jack-configuration 逐支累計全部 actual Jack 端部分數，actual0 為 0
- **AND** count issue 與 invalid verdict 仍成立；本change新增必要接點與同區Jack側別，不將原先 first-Jack／缺值的舊分數當前置基線，其他既有 weights／formulas 維持

#### Scenario: Reversed double-support members keep exact identity behavior

- **WHEN** 雙路辨識／canonical endpoint mapping 處理精確 Waler ID pair
- **THEN** SHALL 保留其 identity 與 mapping，不因必要位置新增 Waler-chain 或 type-only 比對

#### Scenario: 只有新側別違規套既有 penalty 一次

- **WHEN** base原合法且所有必要接點已命中，但一個或多個適用Jack違反指定side
- **THEN** SHALL 判invalid、只套既有generic penalty一次，其他components不變，不按slot／Jack數量加罰；原已invalid的分數仍維持

#### Scenario: 相鄰同側不新增評分或警告

- **WHEN** 相鄰普通支撐的使用者設定均為inside，且所有適用工程規則成立
- **THEN** SHALL 不新增交錯penalty／warning／issue，既有同區500 mm與shared identity仍保持
