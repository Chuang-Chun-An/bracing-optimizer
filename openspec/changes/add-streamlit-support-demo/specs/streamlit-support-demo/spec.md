# Streamlit 支撐分區 Demo 規格

## 閱讀導航

- **P0 現在必讀（3 項）**：「展示階段不得取代正式 MVP」「展示資料必須明確標示且不得混入正式成果」「正式求解必須沿用既有 Application 與預設政策」。先確認這個 Demo 最後仍須真的求解 Y05。
- **P1 階段 A 實作前閱讀**：「Web 顯示契約必須獨立且唯讀」「只有明確提交才能啟動求解」「結果必須綁定來源與執行身分」「Session 與運算狀態必須隔離」「Web 入口必須 headless 且保持桌面相容」；[design.md](../../design.md) D1～D3、D5～D6；[tasks.md](../../tasks.md) 第 1～5 組。A 可先跳過正式 loader／Solver mapping 細節。
- **P1 階段 B 實作前閱讀**：本文件其餘 Requirements，尤其「正式案例必須唯讀且先驗證再建立模型」的正式 preparation／canonical 契約；[design.md](../../design.md) D4、D7、V3～V8；[tasks.md](../../tasks.md) 第 6～11 組；[proposal.md](../../proposal.md)「不變事項／In Scope／Out of Scope」。
- **P1 切割／打包前閱讀**：「Streamlit 必須是可選且可替換的介面」「完整移除 Demo 不得影響桌面與核心」「桌面發行包必須排除 Web Demo」；[design.md](../../design.md) D8、V9；[tasks.md](../../tasks.md) 1.4、4.4～4.7、11.5。這些是待驗證的交付邊界，不表示已支援 Web EXE；正式 Solver 數值映射可暫不讀。
- **P2 需要時再讀**：[project-input-row-schema](../../../../specs/project-input-row-schema/spec.md)「結構驗證必須先於 hydration」、[project-schema-compatibility](../../../../specs/project-schema-compatibility/spec.md)「以版本上限與現行結構共同判斷是否可載入」、[main-project-validation](../../../../specs/main-project-validation/spec.md) 的共用報告與操作範圍、[support-common-regions](../../../../specs/support-common-regions/spec.md) 的來源識別與 typed projection。Waler、DXF 匯入、成果採用與匯出可先跳過。

**規則分類**：本 capability 新增的是 Product 行為、資料顯示契約及隔離／相容性要求；工程 Hard Constraints、Solver Preference、Temporary Solver Heuristic 均沿用正式既有規格，不在 Web 重訂。

**2026-10-23 複核基線**：proposal／design 的早期 schema mismatch 與開發中 Change 描述是歷史背景，不是固定拒絕條件。雙 Jack、必要接點、共同投影相關變更已有封存紀錄，且現行比較語意已再演進；正式就緒仍以當次案例、Application 契約及實測證據判斷。當前可載入不等於已完成真實 Solver／Web 驗收，也不授權修改素材或其他 Change。

**2026-10-25 相容性更新**：[schema 3 相容性 Change](../../../archive/2026-10-25-support-schema3-project-loading/proposal.md) 已封存、21／21 完成且主規格已同步。Web 必須沿用正式 preparation 回傳的 canonical 資料；下述「不自行補值／轉換」限制的是 Web 自訂行為，不禁止正式載入邊界已核准的記憶體適配。正式固定案例仍只有 Y05，載入、分區 readiness、真實 Solver 成功與 Web 整合是不同驗證層次。

## Purpose

提供本機瀏覽器操作的唯讀 Y05 單分區支撐最佳化 Demo，以既有 Application 與求解政策呈現可追溯的配置及診斷；同時允許先以明確標示的獨立展示資料開發介面，並維持正式成果真實性、session 隔離、headless 啟動及桌面相容。

## ADDED Requirements

### Requirement: 展示階段不得取代正式 MVP

系統 SHALL 支援先完成獨立介面展示的階段 A，再完成正式案例求解的階段 B。階段 A MUST 能在未載入 Y05、未建立 Project 或未呼叫 Solver 的情況下呈現展示情境。完整 MVP SHALL 仍以唯讀正式 Y05、選擇一個有效支撐分區、使用既有預設完成真實最佳化並顯示結果為驗收條件；展示測試通過 MUST NOT 被記為正式求解完成。

#### Scenario: 正式基線未就緒仍可開發介面

- **WHEN** 正式案例或 Application 整合尚未通過階段 B 閘門
- **THEN** 開發者 SHALL 能在明確的開發展示模式檢視 synthetic 情境
- **AND** 正式求解 SHALL 顯示未串接或阻擋原因，不因展示可用而被宣稱可執行

#### Scenario: 最終驗收須包含真實合法成果

- **WHEN** 評估整個 change 是否完成
- **THEN** SHALL 具有至少一個正式 Y05 有效分區以既有預設產生合法成果的真實執行證據，以及對應摘要、逐支配置與診斷
- **AND** fixture、scripted fake、預存歷史成果或僅 input build 成功 MUST NOT 代替此證據

### Requirement: 展示資料必須明確標示且不得混入正式成果

系統 SHALL 只在明確啟用的開發展示模式提供獨立 synthetic 資料，並在摘要、配置表及診斷區各自標示「介面展示資料，未執行最佳化」。展示選項 SHALL 使用與正式案例區別的識別及名稱，載入動作 SHALL 與「執行最佳化」區別。展示資料 MUST NOT 宣稱工程合法、搜尋穩定、真實搜尋限制判定或真實運算進度，也 MUST NOT 偽造正式案例 hash、Solver baseline 或正式完成身分。正式入口 MUST NOT 在失敗時自動改用展示資料。

#### Scenario: 局部畫面仍能識別展示來源

- **WHEN** 使用者檢視展示摘要、配置表或診斷區的任一區塊
- **THEN** 該區塊 SHALL 保留展示來源標示；虛構數值非空時 SHALL 標示為展示數值
- **AND** 展示結果 SHALL 為 preview 語意，合法性與搜尋 verdict SHALL 為未評估，不顯示正式成功結論

#### Scenario: 展示執行中樣式不是假 Solver

- **WHEN** 開發者載入執行中樣式情境
- **THEN** SHALL 明確標為樣式展示，不啟動正式求解，也不顯示虛構完成百分比

#### Scenario: 正式失敗不得 fallback

- **WHEN** 正式案例驗證、worker 或結果轉換失敗
- **THEN** SHALL 保留正式失敗／阻擋狀態及原因，不以展示資料、舊成果或假成功取代

### Requirement: Web 顯示契約必須獨立且唯讀

Web UI SHALL 只消費穩定、data-only、深度唯讀的顯示契約與 session 操作邊界，不直接解析 Project rows、Jack／Joint／Zoning 內部結構、Solver plans 或候選 cache。契約 SHALL 表達來源、案例修訂、baseline、分區、執行識別、狀態、摘要、逐支有序材料、複數詳細資訊及診斷；無資料與未評估 MUST NOT 被轉成零或通過。正式結果到顯示契約的轉換 SHALL 由 UI 外的 Application Adapter 負責，不在 UI 複製工程判斷。

#### Scenario: 內部模型改變不迫使 renderer 解讀核心

- **WHEN** 已成立的正式 Jack／Joint 或比較來源契約變動，而 Web 顯示語意不變
- **THEN** SHALL 由正式 Runner／Adapter 吸收映射差異，renderer 仍消費同一顯示契約
- **AND** 未知必要資訊 SHALL 明確報錯，不以舊單值欄位或猜測補足

#### Scenario: 顯示不能反向修改成果

- **WHEN** UI 排版、格式化、展開細節或重複顯示同一結果
- **THEN** SHALL 不改變原始結果、其他快照或 Project；nested collections 亦不得保留可變核心物件引用

### Requirement: 正式案例必須唯讀且先驗證再建立模型

正式來源 SHALL 限於 repository 既有的 Y05 release asset。系統 SHALL 在建立 Application model 前，使用既有正式 preparation 完成版本、已核准的相容適配、完整結構與附帶資料驗證；**僅以其回傳的 canonical payload** 建立模型，再執行既有 Project 與操作範圍檢查。後續 hydration、catalog、input build 及 operation SHALL 使用同一份 canonical context，完整保留其高程、工程約束來源及設計設定 metadata；來源 revision SHALL 仍取原始檔案 bytes，不改以 prepared 資料重序列化的結果代替。

Web MUST NOT 自訂版本轉換、用 runtime defaults 修補 persisted 壞資料、改 schema label、刪欄／非法 metadata、降級版本、修復 DXF 來源、略過驗證或將展示資料轉為正式 input。沿用正式邊界對明定 schema 3 的記憶體適配 SHALL 不改呼叫端原 payload／來源檔；schema 4／5 缺欄與未支援舊結構仍 SHALL 沿正式拒絕政策。案例缺失或不相容 SHALL 阻擋正式求解並保留原因。載入成功 MUST NOT 代替基本、高程、分區 readiness 或既有 use case 最終 gate，也 MUST NOT 把歷史成果當成本輪結果。

#### Scenario: Persisted 缺欄不能使用新 row 預設修補

- **WHEN** 固定案例有 schema 4／5 必要欄位缺失、unsupported field，或內容不屬正式載入邊界支援且可完整驗證的結構
- **THEN** SHALL 在 hydration 前拒絕整份案例並保留底層驗證原因
- **AND** MUST NOT 建立可求解的部分 Project 或使用 runtime default 補值

#### Scenario: 正式 metadata 不被 input-only 載入丟失

- **WHEN** canonical 案例提供合法的構件高程、工程約束來源或設計設定 metadata
- **THEN** SHALL 使用該份正式 metadata 建立驗證及求解 context，不以缺省值、DXF 歷史或另造來源替代
- **AND** 缺少選用 metadata 的合法性 SHALL 由既有契約決定，不另設 Web 規則

#### Scenario: 核准的 schema 3 適配不等於 Web 自行補值

- **WHEN** 正式 preparation 接收到明定可支援的 schema 3 內容，並回傳已驗證的 canonical payload
- **THEN** SHALL 沿用正式適配結果，不在 Web 再次轉換或因曾含舊欄位直接拒絕
- **AND** 原始 payload／來源 bytes SHALL 不變，計算資格 SHALL 仍依目前工程 gate 判定；這不新增自訂案例上傳

#### Scenario: 驗證完成不能繼續使用未準備的 raw rows

- **WHEN** 正式 preparation 回傳的 rows 與 raw rows 不同，或僅使用不回傳 canonical 資料的 validation-only API
- **THEN** hydration／求解 SHALL 只接受正式 preparation 回傳且驗證過的 canonical context，不以 raw rows／runtime defaults 代替
- **AND** 不能取得 canonical context 時 SHALL 停止，不建立可求解的部分模型

#### Scenario: 缺高程可載入但不取得新求解資格

- **WHEN** 已支援案例通過 persisted preparation，但缺少原工程 gate 所需的高程
- **THEN** SHALL 保持未設定並依共用基本／高程檢查阻擋求解，清楚區分載入成功與計算尚未就緒
- **AND** MUST NOT 補零、推測高程或借用保存成果的 verdict 放行

#### Scenario: 不得因省略設計設定而切回 legacy

- **WHEN** canonical payload 有合法的設計設定，其中某分區尚未選定型式
- **THEN** SHALL 保留該設定及既有範圍內 readiness 判定，不因 input-only hydration 漏傳 metadata 而取得求解資格
- **AND** 存在但非法的 metadata SHALL 按正式契約拒絕，不刪除區塊後當成缺省

#### Scenario: 缺少案例或無效 metadata

- **WHEN** asset 不存在、無法讀取，或 persisted metadata 未通過既有驗證
- **THEN** SHALL 顯示可辨識的阻擋原因，不進入 Solver，不提供路徑輸入或自動修復替代

### Requirement: 有效分區必須由既有操作範圍檢查決定

正式 catalog SHALL 由案例既有非空分區及 Application 共用唯讀檢查產生，不硬編分區名稱、數量或重新分組。系統 SHALL 區分全案基本錯誤、一般警告及依操作／分區適用的 readiness 問題；全案基本錯誤 SHALL 阻擋正式求解，一般 warning MUST NOT 被升級為 blocker，readiness SHALL 只阻擋受影響的支撐分區。可選分區 SHALL 通過既有 input builder；通過檢查 MUST NOT 被描述為已保證有合法解。執行前 SHALL 再核對同一正式 context 與操作閘門，不能只信任 UI 選擇。

#### Scenario: 其他分區準備未完成不阻擋本區

- **WHEN** 本區基本資料、適用 readiness 與 input build 均通過，另一分區存在僅適用該區的準備問題
- **THEN** 本區 SHALL 可選；有問題的分區 SHALL 不可執行且可查看原因，不修正其資料

#### Scenario: 全案 basic error 阻擋所有正式求解

- **WHEN** 共用檢查回報任一全案基本錯誤，即使錯誤不在所選分區
- **THEN** SHALL 阻擋本次求解並列出原因；不得建立本次 Solver operation、候選 cache 或啟動 worker

#### Scenario: Warning 與不相關 Waler readiness

- **WHEN** 只有一般 warning 或僅阻擋 Waler 操作的 readiness 問題，而本支撐分區其餘 gate 均通過
- **THEN** SHALL 保留提示但不額外阻擋該支撐分區

#### Scenario: 沒有有效分區或偽造提交

- **WHEN** 沒有任何可執行分區，或提交了不存在／不可選的分區
- **THEN** SHALL 阻擋求解並提供原因，不默選其他區、拆區、反轉方向或放寬檢查

### Requirement: 正式求解必須沿用既有 Application 與預設政策

使用者 SHALL 能明確選擇一個有效 Y05 支撐分區並提交一次求解。正式流程 SHALL 重用既有 Project model、validator、Support input builder 及分區最佳化 use case，以既有 Support search policy、材料比例及 weight 的單一正式定義建立 request。Web MUST NOT 重寫 Solver、提供調參介面、複製預設常數或因耗時調低搜尋政策；工程規則、評分、候選數、Beam Width、seed 及搜尋階段均不因本 capability 改變。

#### Scenario: 同一正式 input 與預設來源

- **WHEN** 使用者對有效分區提交正式最佳化
- **THEN** SHALL 以該案例修訂與分區建立既有 use case 的 input／request，使用既有預設來源，並只執行該區
- **AND** 求解不依賴 Tkinter、桌面啟動入口或桌面成果採用流程

#### Scenario: 慢速或參數注入不能改演算法

- **WHEN** 求解耗時較長，或 UI 外部請求夾帶搜尋／工程規則參數
- **THEN** SHALL 不以該參數改寫正式預設，也不自動縮減搜尋或放寬合法性；非法請求 SHALL 被拒絕

### Requirement: 只有明確提交才能啟動求解

一般 rerun、poll、畫面展開及選取分區 SHALL 不啟動最佳化；只有明確提交才能建立新執行識別。每個 session 同時執行中的 operation 數 SHALL 小於等於 1。Running 狀態 SHALL 先於提交可被重複處理前建立；重複點擊或 rerun MUST NOT 重複 start。執行中 SHALL 禁止切換執行目標；失敗後 SHALL 不自動 retry，但允許使用者再次明確提交。

#### Scenario: 重複互動只啟動一次

- **WHEN** 一次提交後收到重複 click、多次 rerun 或多次 poll
- **THEN** SHALL 只啟動一次同一 operation，持續呈現其狀態而不重送 Solver

#### Scenario: 執行中不能變更目標

- **WHEN** 求解仍為 running 且 UI 或其他呼叫嘗試切區或再次提交
- **THEN** SHALL 拒絕新動作並保留原 operation identity，不覆寫執行目標

#### Scenario: 失敗後再次執行是新操作

- **WHEN** 前次已失敗且使用者再次明確按下執行
- **THEN** SHALL 建立新的 run identity；一般 rerun SHALL 不自行 retry

### Requirement: 結果必須綁定來源與執行身分

正式 catalog SHALL 識別來源、案例內容修訂、正式 baseline 與可選分區；提交後的 request、progress 及 completion SHALL 另綁定同一所選分區與 run identity。正式 completion 必要識別 MUST 完整且相符才可顯示。完成後切區 SHALL 清除舊結果及錯誤；來源或案例／baseline 改變 SHALL 使舊 catalog 與執行 context 失效。過期、重複、跨 session 或不符識別的 completion MUST NOT 更新目前顯示，清理 MUST 限於其所屬 operation。

#### Scenario: 遲到成果不能套到新分區

- **WHEN** 目前選擇或 context 已改變，收到舊 run、舊 revision 或不同 baseline 的 completion
- **THEN** SHALL 丟棄該 completion，不更新目前結果，也不終止另一個新 operation

#### Scenario: 完成後切區清除舊畫面

- **WHEN** 使用者在完成或失敗後選擇另一分區
- **THEN** SHALL 回到該分區的待執行狀態，清除舊摘要、配置及錯誤，不把舊資料重新標名

#### Scenario: 來源切換與重複 completion

- **WHEN** 開發配置由展示切正式，或同一 completion 被投遞多次
- **THEN** 來源切換 SHALL 建立新 context 並丟棄舊快照；同一正式 completion SHALL 最多採納一次

### Requirement: Session 與運算狀態必須隔離

不同 session SHALL 不共享可變 Project、Solver cache、Runner／controller 執行狀態、worker 或訊息通道。正式 operation SHALL 與其他 operation 隔離其 Solver logger、random state 及候選 cache；初版 SHALL 不跨 operation 重用候選 cache，也不共用結果 cache。Immutable transport MUST 不洩漏另一 session 的核心物件。分開的 session 字典或 thread 本身 MUST NOT 被視為核心全域狀態已隔離的證據。

#### Scenario: 兩個 session 同時求解

- **WHEN** 兩個 session 同時對有效目標啟動正式求解
- **THEN** 各自 SHALL 具有獨立的可變計算 context、進度及結果；一方的 seed、logger、cache、失敗或釋放 SHALL 不干擾另一方

#### Scenario: 新操作不沿用其他操作 cache

- **WHEN** 同一 session 再次明確求解，或新 session 開啟 Demo
- **THEN** SHALL 建立新 operation 的候選 cache，不採用先前或其他 session 的 cache updates

### Requirement: 長時間執行必須可觀測且能釋放資源

正式執行中 SHALL 可持續顯示狀態、實際階段訊息與可取得的 elapsed time，且一般互動不重跑 Solver。不具可證明完成比例時 MUST NOT 顯示虛構百分比；進度傳輸與 polling SHALL 有界且不得 busy loop。正常結束、啟動失敗、worker 異常及 owner 失聯後 SHALL 能停止或回收該 operation 資源，不留下無期限 orphan，不採用不完整成果。正式啟用前 SHALL 記錄實測 runtime、memory、並行與失聯清理策略，不承諾未量測的 SLA，也不因資源不足偷偷改用共享 Solver 狀態。

#### Scenario: 無量化百分比的長時間求解

- **WHEN** 正式 Solver 只回報階段訊息而無總完成比例
- **THEN** SHALL 顯示真實階段及不確定進度，不捏造比例，也不以持續互動觸發重算

#### Scenario: Worker 退出或 owner 失聯

- **WHEN** worker 異常退出，或 owner 超出已設定並驗證的失聯期限
- **THEN** SHALL 依策略回收該 operation 的 process／transport，存活 owner 可查看失敗原因；不發布 partial result、不影響其他 session

#### Scenario: 本機資源不符合啟用條件

- **WHEN** 真實負載量測無法滿足所選 execution adapter 的隔離與清理要求
- **THEN** SHALL 阻擋正式 backend 並回報限制，不改預設搜尋、不改成共用可變 Solver；展示僅保留於開發模式

### Requirement: 正式配置與診斷必須忠實呈現

正式成果 SHALL 顯示同一次運算的分區與支撐數、合法性、總分、搜尋狀態、可用的穩定性／搜尋限制與耗時資訊，以及每支實體支撐的材料規格、有序 Steel／Jack／Shim 與長度、Gap、分數、合法性及必要複數位置／接點／比較資訊。Shared lanes SHALL 各自保留，材料順序及精度不得為顯示方便改寫。Adapter SHALL 沿用正式 facts、verdict 與 diagnostics，不重跑 evaluator、重算 scoring／比例或猜比較語意；UI SHALL 只做顯示投影。

#### Scenario: 多 Jack 與 shared lanes 不被摘要丟失

- **WHEN** 正式方案含複數 Jack、必要接點或 shared layout 的兩個實體 lane
- **THEN** SHALL 保留全部實體支撐、ordered pieces 與所需複數 details，不只取第一 Jack 或第一 lane
- **AND** 位置與比較資訊 SHALL 標明正式語意，不把 local station 誤稱共同位置或由 schema label 推定來源

#### Scenario: 不可評估與未知契約不能變通過

- **WHEN** 正式資料指出 not-evaluable、缺少可選診斷，或必要結果欄位／來源語意無法可靠轉換
- **THEN** 未評估／無資料 SHALL 保留原意；必要契約無法轉換 SHALL 明確失敗，不補零、不宣稱通過，也不發布局部正式成果

### Requirement: 求解失敗與未找到合法方案必須區別

系統 SHALL 區分載入／驗證阻擋、搜尋未找到合法方案、實際 invalid fallback、數值不可評估、Adapter failure 及執行例外。僅存在 solution MUST NOT 被視為合法成功；缺少 solution MUST NOT 被推論為已證明工程無解。Invalid fallback 若可安全轉換 SHALL 明確標為不合法診斷方案而非正式成功；例外或轉換失敗 MUST NOT 發布部分結果、保留過期成功畫面或冒稱正常完成。

#### Scenario: 搜尋限制或 invalid fallback

- **WHEN** 正式搜尋未找到合法方案，或回傳合法性為 false 的實際配置
- **THEN** SHALL 顯示未找到合法方案與原有搜尋診斷；可展示的 invalid 配置 SHALL 醒目標記，不計入合法成功驗收
- **AND** MUST NOT 顯示「已證明無解」或「最佳化成功」

#### Scenario: 無 solution 但原因是驗證或數值失敗

- **WHEN** 正式回傳沒有 solution，且診斷指出 validation failed 或不可評估
- **THEN** SHALL 顯示其實際原因，不僅顯示一般搜尋無解，也不自行重判合法性

#### Scenario: 例外不得留下假成功

- **WHEN** 讀檔、啟動、執行或轉換發生例外
- **THEN** SHALL 顯示失敗／阻擋及必要診斷，清除與此次操作不相符的舊成功結果，不自動重試或 fallback

### Requirement: Web 入口必須 headless 且保持桌面相容

Web 入口及 worker SHALL 不依賴或啟動桌面 main、Tkinter、Tk dialogs 或 Matplotlib Tk backend。階段 A SHALL 額外不載入 Project／Solver 核心。若為支援 headless 而調整 presentation package imports，系統 SHALL 保持既有桌面 public exports、匯入方式與 object identity，且桌面預設啟動 MUST NOT 新增對 Streamlit 的強制依賴。Application、Domain 及 Algorithms MUST NOT 反向依賴 Web framework 或 GUI。

#### Scenario: Fresh interpreter 可阻擋桌面依賴

- **WHEN** 在新 interpreter 阻擋 main、Tkinter 及 Tk backend import 後載入 Web／worker 入口
- **THEN** SHALL 仍可載入相應入口；展示入口在另外阻擋 Project／Solver 核心時 SHALL 亦可載入

#### Scenario: 桌面舊 API 不變

- **WHEN** 桌面程式使用既有 presentation exports，且環境未安裝 Web optional dependency
- **THEN** SHALL 維持原 public API 與同一 owner object，不以 wrapper 取代，不因 Web dependency 缺少而使桌面匯入失敗

### Requirement: Demo 不得寫入工程狀態或擴張操作範圍

載入、求解、rerun、失敗及 session 釋放 SHALL 不修改固定案例、managed DXF、runtime project_cases、桌面 Project results、dirty state 或保存 metadata，亦不產生案例副本／來源旁檔。歷史保存成果 MUST NOT 冒充本次 Solver 結果。Demo SHALL 不提供 DXF 上傳／匯入、工程編輯、Waler 求解、Project 儲存／結果採用、Excel／DXF 匯出或公開雲端部署能力。

#### Scenario: 完整操作前後來源不變

- **WHEN** 依序完成正式載入、求解、切區、rerun、失敗及釋放 session
- **THEN** 原 JSON 與 managed DXF bytes SHALL 不變，來源目錄 SHALL 無新增副本或旁檔，桌面 committed state SHALL 不變

#### Scenario: 不以歷史成果取代本輪運算

- **WHEN** Y05 payload 中已有保存成果，或使用者尚未提交本輪求解
- **THEN** SHALL 不將該歷史成果標為本輪正式 completion，不提供採用、另存或匯出操作

### Requirement: Streamlit 必須是可選且可替換的介面

Streamlit 與僅供 Web 使用的依賴 SHALL 明確選裝，不成為桌面預設安裝、啟動、測試或打包的必要條件。桌面與 Web SHALL 具有分開的啟動入口及安裝／啟動說明，不由桌面入口啟動 Web。Demo 的顯示契約、狀態協調、正式 Runner、結果 Adapter 與 worker SHALL 不依賴 Streamlit 或其 Presentation；既有桌面與共用核心 MUST NOT 反向依賴任何 Demo 專用模組。僅替換 Streamlit Presentation SHALL 不要求修改 Domain、Solver、既有 use case 或 Project schema；此要求不包含實作另一個 UI framework 或獨立 Web EXE。

#### Scenario: 未安裝 Web 依賴仍可使用桌面

- **WHEN** Demo source 存在，但使用者未選裝 Web 依賴
- **THEN** 桌面 SHALL 維持既有啟動及公開 API，相關既有測試與 build SHALL 不因 Web 套件缺少而失敗
- **AND** 桌面啟動 SHALL 不探測或匯入 Demo 專用模組

#### Scenario: Web 缺少依賴不改變桌面或自行安裝

- **WHEN** 使用者嘗試在未選裝所需套件的環境啟動 Web
- **THEN** SHALL 提供明確的 Web 安裝指引，不自動安裝、不改套件環境、不啟動 Tkinter 或求解

#### Scenario: 撤下 Streamlit UI 仍保留中立邊界

- **WHEN** 在測試 context 移除或阻擋 Streamlit 與其 Presentation，而保留已建立的 framework-independent Demo Application／Infrastructure
- **THEN** 顯示契約與對應 Runner／Adapter 測試 SHALL 仍可執行，不要求修改 Solver 或既有工程規則
- **AND** 尚未實作的階段 B 行為 MUST NOT 因此被宣稱完成

### Requirement: 完整移除 Demo 不得影響桌面與核心

系統 SHALL 提供精確、可維護的 Demo ownership／移除清單，涵蓋專用入口、Presentation、Application／Infrastructure 模組、測試及 helpers、展示資料、Web 安裝／啟動說明、選裝依賴與 lock metadata。依清單完整移除 Demo 後，桌面、既有共用核心及其 public API SHALL 不需額外修補或還原即可維持使用、相關既有測試與打包。共用核心、相容 lazy import、正式案例、managed DXF、桌面核准資產及既有桌面 assertions MUST NOT 被列入刪除目標；多個功能共用的依賴 MUST NOT 隨 Web 一併移除。

移除驗證 SHALL 在隔離副本執行，對操作路徑有明確限制並保持使用者 working tree 不變，不使用廣泛 prefix／glob 作為刪除目標。移除後的測試 MUST NOT 以降低既有 assertions 或略過桌面行為掩蓋耦合；Demo 專用測試隨 Demo 移除不等於停用桌面測試。階段 B 新增檔案及依賴後 SHALL 更新清單並重驗。

#### Scenario: 完整移除後仍可執行桌面及打包

- **WHEN** 在隔離副本依精確清單移除 Demo 專用 source／附屬物／選裝宣告，且環境不含 Web 專用依賴
- **THEN** 不修改桌面或核心 source 的情況下，相關既有桌面測試、build 及成品啟動 SHALL 成功
- **AND** 正式案例及桌面資產 SHALL 保留原 bytes／allowlist，原始 working tree SHALL 不變

#### Scenario: 新增 Demo 模組後清單不得過期

- **WHEN** 後續實作加入 Demo 專用 worker、Runner、helper、資源或依賴
- **THEN** SHALL 同步更新實際路徑／依賴清單與移除測試；未通過更新後的驗證 MUST NOT 宣稱完整可移除

### Requirement: 桌面發行包必須排除 Web Demo

桌面 build SHALL 維持桌面專用入口，產生的成品 MUST NOT 包含 Streamlit、Demo 專用模組、Web 啟動器、展示 fixtures 或 Web 專用資源，即使 build 環境已選裝 Web 依賴亦然。桌面必要共用依賴、正式案例及核准 runtime assets SHALL 維持既有 release contract。Web 的選裝與本機啟動交付 SHALL 與桌面成品分開；本 Requirement 不要求新增 Web EXE、雲端部署或最小化 Web 套件。

驗證 SHALL 包含有／無 Web 依賴的 build、成品 module／resource 內容檢查及不依賴 repository source 的成品啟動，不僅以 source import 或套件清單推定成功。真實 build／成品 smoke 尚未完成時 SHALL 明列未驗證，不宣稱已通過打包隔離。

#### Scenario: 安裝了 Web extra 也不混入桌面成品

- **WHEN** 從 Demo source 存在且已選裝 Web 依賴的隔離 build workspace 建立桌面成品
- **THEN** 成品 SHALL 不包含 Streamlit 與 Demo 專用模組／資源，且可依既有桌面入口啟動
- **AND** 既有桌面正式資產 SHALL 完整，不能以刪除必要 dependency／案例達成排除

#### Scenario: 未安裝 Web extra 也可建立桌面成品

- **WHEN** 從不含 Web 專用依賴的隔離環境執行桌面 build
- **THEN** build 及成品啟動 SHALL 成功，成品內容亦 SHALL 符合相同排除與保留邊界

#### Scenario: Import 測試不能代替成品檢查

- **WHEN** headless／optional dependency import tests 已通過，但尚未完成真實桌面 build 或成品內容／啟動驗證
- **THEN** SHALL 將打包隔離標為尚未驗證，不以文件、選裝宣告或其他測試取代此驗收
