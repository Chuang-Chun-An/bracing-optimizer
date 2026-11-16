# 圍令依設計分區一次求解一區

## 閱讀導航

- **P0 現在必讀（3 項）**：本頁「快速摘要」「現況與目標」「In Scope／Out of Scope」。先確認一次一區，以及舊模式仍可全部求解。
- **P1 實作前閱讀**：[design.md](design.md) D1～D4；[分區求解規格](specs/zone-waler-optimization/spec.md)「求解範圍必須由圍令自身歸屬決定」「分區求解只改變組合範圍」；[tasks.md](tasks.md) 對應任務組。
- **P2 需要時再讀**：成果／保存讀 D5 及[採用 delta](specs/global-waler-result-adoption/spec.md)；驗證讀[準備檢查 delta](specs/main-project-validation/spec.md)。分區來源見依賴案 [proposal](../../unify-design-zones-forms-and-elevations/proposal.md)「現況與目標」及其 design D1、D4。可先跳過該案的托梁介面、舊格式轉換細節、DXF 辨識及 Solver 調參。

## 快速摘要

- 新分區模式將「全部圍令配置」改成「分區圍令配置」：一次選一區，只為該區非 RC 圍令產生候選並組合；單支入口保留。
- 沿用正在提案的統一設計分區歸屬，不新增另一套圍令分區、人工勾選成員或自動分區。跨區連接不等於跨區求解。
- 短／中／長比例以本次所選區的參與圍令計算；沿用現有候選池及 Exact DP，不修改評分、搜尋或庫存政策。
- 成功後新增一個批次，只切換本區參與圍令的新方案；保留所有歷史及其他區選用。取消、無解及提交前失敗保留正式成果。
- 使用者已確認：尚未轉入新設定的舊模式保留「全部圍令配置」，不強制轉換；本案只提案，不實作。

## 現況與目標

「分區」指 `unify-design-zones-forms-and-elevations` 的 DesignZone；「歸屬」是其中 `role=waler` 的唯一正式指派，不是支撐端點、DXF 第一／第二層或雙圍令共用組。「Global」是現有多支候選組合引擎，改用分區輸入後不表示計算了全案。

| 情況 | Before：目前程式 | After：本提案 |
|---|---|---|
| 新模式批次配置 | 全部 non-RC 圍令一起計算 | 選一個正式設計分區，只算其中 non-RC 圍令 |
| 比例及摘要 | 全場參與圍令 | 本次分區參與圍令，顯示區名與數量 |
| W1 屬 A 區、連接 B 區支撐 | 全部求解時參與 | 只在選 A 時參與，但禁接點仍取全部有效工程關係 |
| B 區缺圍令料長 | 全部求解被阻擋 | 基本工程合法時不阻擋求解 A；B 自身仍不可求解 |
| 未轉換的舊模式 | 全部求解 | 保留原入口及全案語意 |

## 主要流程

1. 完成或放棄既有工程編輯草稿。新模式按「分區圍令配置」，從正式清冊單選一區；取消不啟動計算。
2. Application 解析該區全部圍令歸屬、材料及 RC 資格；不略過設定未完成者。無圍令／全 RC 明示沒有可計算對象，不啟動 worker。
3. 執行既有全案基本工程 gate，再檢查本區操作準備。從完整 Project 建立本區輸入，保留區外有效連接造成的禁接點。
4. 視窗標示本區名稱、參與數量及本區材料比例目標；沿用既有逐支候選與組合流程。開始後固定本次範圍，不在同一計算中切區。
5. 通過來源／範圍及 stale guard 後原子新增本區批次並選用；統一結果驗證仍依既有全案政策執行一次。關閉不撤銷已採用成果。

## 不變事項

單支圍令、支撐 Zoning／Jack 協調、高程及工程 gate、RC 排除、300 mm 禁接點精度、候選保留、Exact DP objective／tie-break、搜尋階段／seed 及材料政策維持。比例是既有搜尋偏好，不升級為工程硬限制；本案不共用扣除區內或跨區庫存。結果驗證可更新區外判定，但不因此更改區外排列或選用。

## Why

統一分區提案將提供圍令歸屬，現有全案入口卻仍要求一次計算所有圍令。讓使用者按施工所需區域逐次計算，可保留其他區目前採用方案，並使材料比例對應本次配置範圍。

## What Changes

### In Scope

- **BREAKING（僅新分區模式的批次入口）**：以一次一區取代全案求解；舊模式及單支入口保留。
- 正式分區單選、空區／全 RC／未完成設定提示、Application 範圍解析與操作準備、完整工程 context 的 scoped builder。
- 分區摘要、完整參與集合及 stale 比對、範圍限定的原子採用、歷史來源識別及既有格式往返。
- 對應 UI、Application、保存與回歸測試；實作完成後局部更新 Solver／Workflow 的範圍說明。

### Out of Scope

- 建立／修改分區管理、型式、高程或舊案轉換機制；這些由依賴案提供。
- 多選區、全區自動輪跑、任意逐支勾選求解集合、從跨區連接推算歸屬、為舊案猜分區。
- 求解調參、共享庫存扣除、每區保存獨立比例設定、新成果格式版本／新 Project schema，以及無關重構。
- 實作 DXF 切割或雙圍令共用配置，也不修改這兩個並行 change 的 artifacts。

## Capabilities

### New Capabilities

- `zone-waler-optimization`：模式分流、一次一區、唯一歸屬、完整工程 context、分區比例、範圍保護及來源保存。

### Modified Capabilities

- `main-project-validation`：新模式的圍令批次準備只涵蓋所選區；全案基本 gate 與舊模式全案準備維持。
- `global-waler-result-adoption`：明確限定本次完整參與集合的採用，以及按全案／分區模式顯示摘要。

## Impact

依賴 `unify-design-zones-forms-and-elevations` 先提供已驗證設定 v2、typed assignments 及共同 resolver。本案另建 change，保留該案 artifacts；其「全部圍令」準備描述在本案合入後按新模式改以單區範圍適用，詳見 design D6，不並行維護兩份分區真相。

主要影響 `main.py`、`project_checks.py`／`project_solver_readiness.py`、`solver_input_builder.py`、`optimize_waler_global.py`、`project_results.py`／`result_history.py`、`waler_global_solver_dialog.py` 與成果來源顯示。沿用 Architecture；Domain 工程規則不變。Solver 長期說明僅改組合輸入範圍，Workflow 改入口／採用來源；未實作前不更新長期文件為已成立行為。

## 已確認決策與重新評估條件

一次一區、舊模式保留全部求解、單支保留及其他區選用不變已確認；無未決產品問題。分區選擇不設全選、無 eligible 成員不啟動及沿用既有比例預設，是本提案的具體設計選擇。若依賴案改歸屬格式，或雙圍令要求不可拆單元卻橫跨所選區，須按 D6 對齊；不得默默加入區外圍令、放寬共用契約或將新模式退回全案。
