# 支撐配置一支或兩支獨立千斤頂

## 閱讀導航

- **P0 現在必讀（3 項）**：本文件「快速摘要／現況與目標」；「已確認決策與規則分類」；「In Scope／Out of Scope」。先讀這三項即可確認需求。
- **P1 實作前閱讀**：`design.md` D1～D5；`specs/support-jack-configuration/spec.md` 的數量、區域與候選 Requirements；`specs/support-adjacency/spec.md` 的同區 spacing、shared facts 與 diagnostics Requirements；開始工作前依 `tasks.md` 的 task-group 閱讀指引選讀。
- **P2 需要時再讀**：persistence 工作讀兩份 Project delta specs；人工／輸出工作讀 `design.md` D6～D7、主規格 `support-editor-result-mutation`、`dxf-result-export`、`excel-result-export`；正式素材工作讀主規格 `release-package-assets`。
- **可先跳過**：Waler optimization、DXF recognition／contact-face／repair、初始 Zoning 辨識細節及 archive history。這次沿用它們的既有責任與規則。

## 快速摘要

- 每支實體支撐可設定 **1 或 2 支**獨立 Jack；兩支之間至少隔一段合法鋼材，使用指定區域的 canonical multiset（排序後保留重複個數，不表示永久 Jack 身份）。
- Jack 區域沿用中間柱切分的縱向區間；它不是把多支支撐組成一排的 `Zoning`。
- 自動求解要求每支 Jack 符合指定區域；人工配置可以跨出目標區域，合法性依實際區域判斷。同一區域的相鄰支撐 Jack 中心差必須 `>= 500 mm`，不同區域不比較。
- **BREAKING**：Project 改用 schema 4 和複數 Jack 設定／成果資料；不提供舊專案轉換，使用者已確認將重新建立專案。
- **方向決策已確認**：同一 Zoning 的實體支撐 From→To 必須同向，包含 shared lanes；不一致時拒絕求解，待使用者統一。保留 local station／區域定義，不新增座標轉換；使用者已另行授權 apply，實作與驗證進度以 `tasks.md` 為準。

## 現況與目標

`Jack center` 是從各支撐起點沿軸線量測的千斤頂中心 station；`SharedLayoutGroup` 是兩支並列實體支撐共用構件排列，與單支內兩個 Jack 是不同概念。

| 面向 | Before | After |
|---|---|---|
| 支撐設定 | 固定一支 Jack、一個 `TargetJackRegion` | 明確數量 1／2，canonical 目標區域 multiset，UI 顯示「目標區域 1／2」 |
| 長度配置 | 固定扣掉 600 mm | 扣掉 `JackCount × 600 mm`，兩支間至少一段合法鋼材 |
| 位置資料 | 單一 center／region；helper 只找第一支 | 每個 Jack 的 center、實際 region、piece identity |
| 相鄰合法性 | 每個 unit 只比較單一 Jack，跨區也比較 | 沿既有 geometry adjacency，只比較實際區域相同的 Jack |
| 跨區域 preference | 不同 region 有一致性懲罰 | 不進行跨區域比較或懲罰，該 component 為 0 |
| 人工配置 | 不受目標區域限定 | 維持此語意，完整檢查實際同區 spacing |
| 存檔 | schema 3、單值資料 | schema 4、複數設定／成果；舊結構拒絕，重新建案 |

## 主要流程

1. 使用者設定 Jack 數量與各自的自動配置區域。
2. Application 先驗證同一 Zoning 全部實體支撐的 From→To 同向及既有幾何規則；不一致時停止求解、保留資料與既有成果，提示使用者統一方向。通過後建立含中間柱區間的 Solver input。
3. Phase 1 按數量扣除長度，產生合法鋼材／Jack／Shim 排列，篩選全部 Jack 的目標區域。
4. Phase 2 依各支撐從自身 From 起點量測的 local station 及同向編號的 actual region，建立同區 Jack comparisons，檢查 `>= 500 mm`；不做共同原點投影或實體中間柱重新配對。
5. 採用結果後，人工編輯、診斷、預覽、材料統計與匯出都使用完整的 Jack 資料。
6. 以 schema 4 保存／載入；舊結構顯示重新建立專案的指引。

## 不變事項

- 每支 Jack 為 `600 mm`；每個 layout 最多一塊非零 Shim。Steel／Steel 時該 Shim 緊鄰任一 Jack；RC terminal placement 及唯一 Shim／Steel end-zone 例外維持。
- Gap `0～150 mm`、端部 `1600 mm`、Column `±830 mm`、Beam `±550 mm`、可購買鋼材料長及材料比例政策維持。
- `Zoning` membership、既有 angle `<= 5°`／length `<= 5 mm`／projection-tie 規則及 consecutive adjacency pair set 維持；僅新增 From→To 同向求解前置條件。500 mm 仍是各自身起點的 local station 差，不改成二維距離或共同原點投影。
- DP／候選上限、Beam Width、Random Seed、search stages 及既有數值權重維持。雙 Jack 的位置多樣性鍵需擴成位置組合，這不是提高搜尋上限。
- SharedLayoutGroup 維持兩條 lane 同排列、逐 lane 計材料；人工 draft／確認／取消／stale／no-op 和 atomic save／load 流程維持。

## Why

實務上同一支支撐會有兩個分開配置的千斤頂。目前正式驗證、長度組合、candidate retention 與全域協調都建立在唯一 Jack 假設上，無法把此情況表達為可求解、可檢查的正式設定。

## What Changes

- 新增每支 Strut 的數量及複數區域設定、完整 Jack facts、雙 Jack 分離檢核與候選生成。
- 同區域 spacing 統一供自動求解、人工重算、shared units、最小距離與診斷使用，且適用單 Jack 與雙 Jack 的混合分區。
- 明確擴充接頭計數與端部 preference 至全部實體 Jack；實際恰一支的單 Jack Phase 1 scores／候選保持既有行為。使用者選擇 A：數量不符的人工布局也按實際 Jack 計算端部分數，actual 0 時為 0，不沿用舊缺值 -1 造成的 5000 分；仍為 invalid，其他權重／公式不變。Phase 2 跨區語意依本次需求改變。
- **BREAKING**：schema 4 的 Strut row 和 Support result 取代單值 contract；不提供 migration、第一支 Jack fallback 或自動補值。
- 更新輸入 UI、result UI、序列化與 release Project 快照；DXF／Excel 逐 piece adapter 以新增回歸測試驗證完整數量。

## 已確認決策與規則分類

| 決策 | 來源／分類 |
|---|---|
| 分離至少一段正長、可購買 Steel | 使用者確認；Engineering Hard Constraint；只建立 separation fact，其他接頭／禁區等仍獨立決定整體合法性 |
| 指定 Jack 數量及自動求解區域 | 使用者確認；User／Solver Preference，以候選 filter 實現；canonical multiset 是本提案選定的資料語意，不宣稱使用者要求永久 Jack 身份 |
| 人工跨目標區域可合法 | 使用者確認；實際區域決定 spacing，不將目標變成人工 hard constraint |
| 同區域相鄰 Jack station 差 `>= 500 mm`，不同區域不比較 | 使用者確認；Engineering Hard Constraint；同區相等邊界接受 |
| 同一 Zoning 的 From→To 不同向時先拒絕求解，待使用者統一 | 使用者確認；Engineering 求解前置條件；全組同向即可，不限定正向或反向；不同 Waler ID 不等於方向不一致 |
| 不保留舊結構載入／不提供轉換 | 使用者確認；Product／persistence contract |
| 1／2 explicit count、區域陣列、schema 4、facts collection、候選組合 bucket | 本提案的技術方案；Implementation Detail／Search Heuristic，細節見 design |
| Shim 仍最多一塊，端部 penalty 按實體 Jack 累計 | 延伸既有構件語意的方案；不是新增數值工程門檻或權重 |
| Count-invalid 人工布局也按實際 Jack 計端部分數，actual 0 為 0 | 2026-10-14 使用者確認 A；明確替代舊缺值連帶扣分，不變更工程 verdict 或權重；已存成果只在明確重算時改分 |

## In Scope

上述設定至求解、人工重算、診斷、持久化、預覽與輸出的完整路徑；受影響的測試、兩個正式 release Project 快照的 schema 4 資料整理；實作驗證完成後同步長期 Domain／Solver／Workflow 文件及 README 版本摘要。

## Out of Scope

三支以上 Jack、Solver 自動選數量、多塊 Shim、庫存／採購最佳化、跨 Strut 重新配對中間柱 identity、區域公式／邊界改寫、搜尋調參、Waler Solver、DXF 辨識演算法、使用者 runtime `project_cases/` 修改、自動統一 From→To、共同 longitudinal origin／座標轉換或改區域身份、放寬長短支撐長度限制、新增方向修正 UI、舊檔轉換／刪除、與其他 active change 混合實作或大規模重構。

## Capabilities

### New Capabilities

- `support-jack-configuration`：1／2 Jack 設定、完整位置 facts、分離、目標 filter、候選／cache／score、顯示與成果 round-trip。

### Modified Capabilities

- `support-adjacency`：新增 From→To 同向求解 gate；按實際同區比對所有 Jack、shared plural facts、無跨區 penalty、最小適用距離與診斷。
- `support-shim-joint-validation`：count 依設定、Shim 可鄰接任一 Jack、分離 issue priority、與本次明確 Solver 變更一致的範圍邊界。
- `project-input-row-schema`：schema 4 的必要數量／區域欄位與嚴格結構。
- `project-schema-compatibility`：支援版本與儲存版本提升為 4，舊結構不轉換。

## Impact

- **Domain／Application**：`project_domain.py`、`project_data.py`、`project_mapper.py`、`project_validation.py`、`solver_input_builder.py`、`optimize_support_zone.py`、`plan_editing.py`、`project_results.py`、`project_service.py`。
- **Algorithms**：`support.py` 的 DP／prescore、layouts、validator、facts、retention、cache、Phase 2、fallback／summary；`solver_search.py` 的完整方案 signature。
- **Presentation／adapters**：`main.py`、field labels／Support dialog、DXF／CAD 新 row projection、`cad_builder.lsp` 的 add payload、project persistence、Excel／DXF adapter 驗證、`assets/project_cases/` 的兩個正式快照。
- **長期真相**：Domain 的數量／spacing 與 Solver contract 改變，Workflow 的 schema 摘要改變；沿用既有 Architecture，僅在實作後確有 ownership 變動才更新 Architecture 文件。無新 dependency。
- **風險與重評條件**：雙位置搜尋組合增加，保留有限候選不保證全局完備；需量測 raw／retained counts 與 elapsed time。若要增加候選／束寬、改材料規則、改變區域 identity 或支援多塊 Shim，須另作決策，不列為本次隱含調整。
- **已關閉 U1**：使用者選擇方向不一致時拒絕求解，待其統一；不建立 mapping。比較起點仍為各自 From，區域仍沿同向的 local 柱序編號，允許的小角度／長度差不觸發 station 投影或縮放。不同區域不比較；全組方向檢查不因缺少同區 Jack 而豁免。見 design D4「同向前置條件」及「決策紀錄與就緒狀態」。

## 白箱修正後的狀態

前一規劃輪次只修正此 change 的八份既有規劃文件；之後使用者已授權 apply 並確認 A 評分選項。完整／主要 issues 延用既有 `SupportLayoutValidation.issues`／`reason_issues`；數量不符但可解析的人工成果仍可保存、重開。persisted placements 必須與實際 pieces 一致，但不得把工程 count issue 當成資料毀損。驗證 tolerance 與 None／null 細節見 design D2／D7 和相關 specs。angle／length／projection-tie diagnostics 是 preserved base contract，不新增 severity 或文案。前一規劃輪次未修改 production／tests／assets。現在按核准的 tasks 實作及驗證；不自動 sync、archive 或 commit，亦不修改其他 active changes。

**目前狀態：ARCHIVED（2026-10-14；五份 delta 已同步至主規格）。** U1 與 A 已依使用者決策關閉；實作、全套回歸與最終核對已完成，詳細證據及skip／限制見 `tasks.md`「完成驗證摘要」，同步／封存核對見「封存紀錄」。CLI 的 4/4 done 只代表文件存在，strict validation 只驗證規劃結構。
