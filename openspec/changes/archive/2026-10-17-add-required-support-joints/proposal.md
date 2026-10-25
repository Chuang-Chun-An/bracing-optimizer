# 每支支撐的必要材料接點

## 閱讀導航

- **P0 現在必讀（3 項）**：本文件「快速摘要／現況與目標」、「已確認決策／本輪白箱修正」、「前置 change 與範圍」。材料累積與精確命中已確認；搜尋實作細節可先跳過。
- **P1 實作前閱讀**：`design.md` D1～D4；`specs/support-required-joints/spec.md` 的「設定」、「合格接點」、「候選生成」、「雙路支撐」Requirements。各工作組開始前對照 `tasks.md`。
- **P2 需要時再讀**：人工編輯讀 design D5 與 `specs/support-editor-result-mutation/spec.md`；存檔讀 D6 與 `specs/project-input-row-schema/spec.md`；錯誤順序／分數讀 `specs/support-shim-joint-validation/spec.md`。
- **可先跳過**：Waler Solver、DXF 辨識內部、共同柱列的投影公式、archive history。本功能只使用各支自己的 From 起點，不建立交維平面線或共同 station。

## 快速摘要

- 主畫面選取某支支撐後，可直接設定固定三組斷點；每組兩列為「斷點位置 (mm)」與「該分區 Jack 在點以內／以外」。位置留白不啟用；側別未選表示不限，但已填位置仍必須有接點。
- 斷點適用一般材料銜接需求，不限交維。位置統一從 FromWaler 累積材料長度，精確命中，至少一側為 Steel；以內是 From 側，以外是 To 側。
- 側別只限制斷點所在柱間分區內的全部 Jack；整支 Jack 須位於指定側，可隔鋼材，不必緊接斷點。每支自訂，不強制相鄰交錯或因同側警告。
- 位置、種類與側別在單支候選搜尋截斷前參與生成；4780 mm 等已證明尺寸不可達情況，搜尋前警告並停止。Jack／Shim／Gap／禁區／500 mm 相鄰 spacing、評分與搜尋容量維持；人工工程違規仍可確認保存 invalid。
- **BREAKING（資料結構）**：依既有決策承接尚未發布 schema 4，保存三組成對設定，缺欄舊結構不補值、不轉換，需重新建案；apply 前核對已封存雙 Jack 基線與 schema 4 發布前提。

## 現況與目標

「斷點／必要接點」是指定必須出現的材料內部交界，不是新支撐端點。「local station」是從該支 From 起算的材料累積 mm。「分區」在側別設定中指中間柱切分的 Jack region，不是整排求解 Zoning。「不限」只表示 Jack 側別不限。「共用排列」指既有 SharedLayoutGroup 兩支使用相同 ordered pieces。

| 面向 | Before：現行／前置完成後基線 | After：本 change |
|---|---|---|
| 支撐設定 | 沒有必要接點或點側別欄位 | 主畫面每支固定三組，啟用零至三組，位置／側別成對保存 |
| 候選生成 | 先保留材料組合，再找排列與 Jack／Shim 位置 | 有設定時，搜尋在截斷前追蹤完整構件及必要接點 |
| 接點檢查 | 計算全部構件交界並避開禁區 | 增加精確交界及其分區內 Jack 全構件側別檢查 |
| 人工修改 | 沿既有工程檢核評估 draft | 列出缺少位置／種類／側別不符，依實際 Jack 區域評估並確認保存 verdict |
| 存檔 | 已成立 schema 4 Jack 配置 | 依既有未發布前提，在 schema 4 增加 `RequiredJoints` 三組位置／側別記錄 |

主畫面設定區：

| 設定 | 斷點 1 | 斷點 2 | 斷點 3 |
|---|---|---|---|
| 斷點位置 (mm) | 單一整數或留白 | 單一整數或留白 | 單一整數或留白 |
| 該分區 Jack 側別 | 以內／以外／不限 | 以內／以外／不限 | 以內／以外／不限 |

## 主要流程

1. 在主畫面的支撐設定區編輯三欄兩列，整份 draft 經 Application 驗證後一次採用；位置空白的槽位不啟用，其他槽位不移位。
2. 以各支現行有效柱 stations 推導每個斷點的 Jack region。側別只約束同 region 的 Jack；其他區域自然位於點前或點後，沒有額外側別選擇。
3. 先做型別／範圍、算術及已證明禁區衝突預檢；失敗警告並停止求解。普通單支使用 own 設定；正式 shared group 可聯集必要位置，但保留兩 lane 各自側別及完整驗證 context。
4. Phase 1 生成時追蹤全部必要交界與 Jack 全範圍側別，通過完整 evaluator／自動 targets 才進入既有 retention 與 Phase 2；相鄰同側不另警告，500 mm 等原規則仍須成立。
5. 人工、diagnostics、cache、stale 及保存／載入共用成對設定及正式 facts；失敗不採用部分結果。

## 不變事項

沿用前置完成後的 1／2 Jack 數量、每支 600 mm、雙 Jack 分離、目標區域及 spacing 契約；最多一塊 Shim、既有 placement／RC terminal 唯一例外、Gap 0～150 mm、端部 1600 mm、Column ±830 mm、Beam ±550 mm 與可購買料長維持。必要接點不新增 Gap、不裁切材料、不建立新的端部禁區，也不把整支拆成獨立支撐。

不提高 DP／candidate／beam 容量、不改 seed、搜尋階段、正式評分公式／權重、材料比例、adjacency 或雙路 identity。未設定者保留基線候選；有設定者的候選集合可因約束改變。

## Why

一般分段銜接及交維設計可能要求指定材料接點，並限制該柱間區域的 Jack 位於點前或點後。現有自由排列無法表達這些逐支條件；必須在候選生成時加入，避免只在有限候選產生後過濾。

## What Changes

- 每支固定三組一般斷點，以位置及可留白的 Jack 側別成對設定；所有啟用位置及適用側別同時成立。
- 主畫面 Strut detail 直接呈現三欄兩列，透過 Application 一次採用；未選支撐停用，不新增整排統一設定或只在結果 Editor 設定。
- 正式共用驗證增加側別 facts／issues；生成、shared、cache、diagnostics 與人工 stale 同步承接。
- **BREAKING**：schema 4 canonical Strut row 的新欄位改定為 `RequiredJoints`，恰三筆位置／側別物件；取代本 change 尚未實作的自由位置陣列設計。新 rows 建三個獨立空槽位，舊缺欄結構拒絕、不 migration。

## 已確認決策

| 決策 | 分類／來源 |
|---|---|
| 主畫面每支固定三組、每組位置／側別兩列，啟用零至三組並全部滿足 | 使用者確認；Product／Project 設定 |
| 以內＝From 側、以外＝To 側；未選側別不限，已填位置仍是必要接點 | 使用者確認；可配置 Engineering Hard Constraint |
| 只限制斷點所在 Jack region 的全部 Jack，全構件位於指定側、可隔鋼材 | 使用者確認；Engineering Hard Constraint |
| 每支自行設定，不強制相鄰內外交錯，也不因同側警告 | 使用者確認；不新增跨支撐規則 |
| 必要接點至少一側 Steel，允許與 Jack／Shim 銜接 | 使用者確認；Engineering Hard Constraint |
| 材料累積整數 mm、精確命中、不使用鄰近容差；4780 等已證明無法組成的位置警告並禁止自動求解 | 使用者確認；Engineering Hard Constraint／自動入口 gate |
| 空位置不啟用、固定槽位不排序；位置／側別成對採用，失敗不放寬、人工 invalid 保存 | 討論後修訂；完整行為見 specs |
| 承接 schema 4，不做舊檔轉換 | 使用者明確確認；Product／persistence contract |
| 三筆 typed 記錄、空槽 canonical 表示、搜尋用排序投影、位置聯集不合併側別 | 本提案技術方案；Implementation Detail，見 design |

## 前置 change 與範圍

**基線核對**：2026-10-14 白箱確認，`add-independent-support-jacks` 已封存於 `../archive/2026-10-14-add-independent-support-jacks/`，主規格已同步，現行程式與 README 使用 schema 4。實作前仍核對這份已成立 contract；本輪不重做前置 implementation verification。`revise-support-zoning-common-regions` 是相關後續 change，非本功能硬性依賴；若先完成，沿用其正式 consumers，必要接點仍不可直接當共同世界 station，不修改其 artifacts。

schema 4 的整合限於尚未發布的最終結構；若前置 schema 4 已對外發布，再新增必填欄位會有不同相容性影響，須先重評版本，不可直接沿用本決策。

**In Scope**：三組主畫面設定／typed mapping／新 row ingress、必要接點及同區 Jack 全構件側別純規則、受限制 Phase 1、shared 有效條件、cache／diagnostics、人工重算／stale、schema 4 round-trip、正式 release Project 快照與對應測試；完成驗證後更新 Domain／Solver／Workflow 與 README 的長期描述。

**Out of Scope**：整排統一設定、交維平面分界線、共同 station 換算、位置容差／區間、材料裁切、額外 Jack／Shim、搜尋調參、全局完備性保證、Waler Solver、DXF recognition、既有 Jack 數量／目標／共同區域／spacing 規則變更、強制交錯、交維世界線辨識與施工階段模擬、使用者 runtime `project_cases/`、舊檔轉換及其他 change 的實作／文件修改。

## Capabilities

### New Capabilities

- `support-required-joints`：三組主畫面設定、合格交界、同區 Jack 側別、約束搜尋、共用驗證、shared／cache／failure／空設定回歸。

### Modified Capabilities

- `project-input-row-schema`：承接 schema 4，新增三組 canonical 成對設定，嚴格型別／缺欄拒絕及新 row defaults。
- `support-shim-joint-validation`：在前置 issue 順序後加入必要接點與 Jack 側別 issues，明訂新約束的合法性／分數變化與空設定相容邊界。
- `support-editor-result-mutation`：受影響 target／shared members 的三組位置／側別納入 stale baseline，沿用 draft、invalid、confirm、cancel、no-op。

## Impact

Domain／Application：`project_domain.py`、`project_data.py`、`project_mapper.py`、`project_validation.py`、`solver_input_builder.py`、`optimize_support_zone.py`、`plan_editing.py` 與小型 pure required-joint helper。Algorithms：`support.py` 的受限制 Phase 1、共用驗證、cache／diagnostics；沿用前置 plural facts。Presentation／Infrastructure：`main.py`、field labels、Support editor issue 顯示、Project persistence、新 row DXF／CAD projection、tracked `assets/project_cases/`。

沿用既有 Architecture，不新增逆向 dependency；Domain 與 Solver 真相因可配置硬限制改變，Workflow／schema 摘要改變。有限搜尋仍可能截斷可行路徑，diagnostics 必須區分已證明的禁區衝突與「本輪未找到」。若需要容差、增加容量、改端部例外或 schema 4 已發布，須重新決策。

## 本輪白箱修正與決策入口

四項意見有道理，但 shared 聯集不是一概錯誤。相同完整材料排列使兩 lane 的 nominal 累積 boundary 相同，所以可合併**逐 lane 的材料位置要求**；不代表世界原點相同、Gap 相同或現場接點共線，也不能只驗證代表 lane。

- **數值模型**：使用者已確認材料累積整數 mm 精確命中；必要位置不 round，不套 1 mm station dedup 或 1e-9 Jack metadata tolerance。既有 raw 幾何／人工材料長度正規化維持，匹配採正規化後材料布局。
- **shared**：補上 boundary 函數一致的前提、逐 lane Gap／禁區／target verdict、完整 cache context 及與 world 座標不同的說明；不新增共原點／同 Gap gate。
- **Gap**：core 計算 `g=L−sum(pieces)`，不加入內部接點。To-terminal Shim 的最後序位不證明它在物理 To 接觸面；預覽／DXF 投影亦不同。不能從繪圖方式推導新的工程 Gap allocation。
- **prefix identity**：使用完整 orderedprefix 與 context／續接模式；same sum／資源／last kind 只適合容量分桶，不構成等價／支配證明。

**U1 已確認**：沿用整數材料累積 station，完整 pieces 的內部 boundary 必須精確等於指定位置；Gap 只保留既有餘長運算、不平移接點。4780 mm 在現有尺寸來源下算術不可達，必須在搜尋前警告並停止求解。50 mm 倍數只是現有尺寸的必要條件，不能因此宣稱其他位置必定有解；實際預檢依有效料長、Jack 數量與最多一塊 Shim 建立保守的可達性判斷。

**調整塊規則維持**：合法非零尺寸為 100／150／200／300 mm；整支最多一塊，雙 Jack 或多個必要位置不增加數量。Steel／Steel 端型須鄰接任一 Jack；有 RC 端則放 RC terminal，兩端 RC 可擇一端。尺寸、數量、placement、禁區與 RC 唯一例外本輪不變；使用者檢視現行規則後，如另有調整，再修訂 planning。Gap 不作調整塊使用。

**狀態**：四項 contract 的白箱修正已寫入 planning，U1 材料累積／精確命中已獲使用者確認。現行 Shim 規則維持，schema 4 發布前提仍依既有 gate 核對；CLI 文件完成／strict validation 不代表功能已實作或工程驗證完成。本輪只修七份 planning，無 production、tests、assets 或其他 change 修改，不執行 apply、implementation verification、sync、archive。

## 三組斷點與側別的討論收斂（2026-10-17）

本輪明確取代自由長度清單與無固定個數上限設計；沒有側別選擇的點仍要求精確接點。主畫面固定三欄、兩列，不以交維名稱綁定用途。多點側別為 AND，例如同區兩點分別要求「第一點以外、第二點以內」，該區 Jack 必須完整位於兩點之間；單支兩個 Jack 同區則兩個都檢查。沒有 Jack 的區域側別不適用，接點仍必須存在；人工依實際區域判斷，沿用目標區域只是自動 filter 的契約。

每支三組是輸入上限；shared 兩 lane 的位置聯集最多六個，不能截回三個，側別仍逐 lane 評估。UI 槽位身份不代表 Jack 身份；位置與側別不能分開排序。設定及所有相關變更只寫本 change 七份 planning；尚未 apply、執行測試或 implementation verification，也不 sync／archive。
