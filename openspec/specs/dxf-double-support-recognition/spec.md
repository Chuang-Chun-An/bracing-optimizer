# dxf-double-support-recognition Specification

## 閱讀導航

- **P0 現在必讀**：「Review 必須呈現狀態、原因與操作限制」「每支支撐最多只能有一組已設定雙路關係」「人工指定可略過自動找尋門檻但不得略過工程檢查」，確認四欄正式設定與人工選擇的工程邊界。
- **P1 實作前閱讀**：辨識調整讀「雙路幾何候選與正式工程資格必須分層」「Waler topology 必須產生可區分的候選狀態」及 deterministic 規則；設定操作讀搜尋小視窗、草稿原子套用與可逆移除；重建與保存讀 canonical lifecycle 及來源身分恢復。涉及圍令切割／取消時，另讀最後兩項子圍令身分與有效雙路保護 Requirements，以及[圍令切割規格](../dxf-waler-splitting/spec.md)。 雙圍令分支另讀[雙圍令主規格](../double-waler-shared-layout/spec.md)。
- **P2 需要時再讀**：問題文案讀「雙路支撐警告必須使用可理解的中文定位資訊」；下游效果讀「暫定候選不得提前產生正式效果」與 [高程連接規格](../member-elevation-connections/spec.md)。可先跳過 Solver 搜尋、評分及與本次修改無關的幾何修補。

## Purpose

本 capability 定義 DXF Review 如何先保留符合既有雙路支撐幾何形式的 Strut 配對，再依 Waler topology 區分正式候選與暫定警告，使使用者能看見並處理尚未完成的工程關係，同時阻止未合法的候選進入 Project 與 Solver。

## Requirements

### Requirement: 雙路幾何候選與正式工程資格必須分層

自動辨識 SHALL 先以兩支 Strut recognition outcome 中可靠、source-supported 的 WCS axes 建立完整 geometry-qualified candidate graph，再獨立評估端點 Waler topology 與自動 partner 唯一性。幾何門檻 SHALL 維持：無向角差 `<= parallel_angle_tolerance_deg`；間距與 `double_support_spacing_mm = 1000 mm` 的差 `<= double_support_spacing_tolerance_mm = 150 mm`；projection overlap ratio `>= 0.9`；長差 `<= 250 mm`，邊界等號均通過。

Waler 缺失／歧義 MUST NOT 使可靠軸線 pair 在幾何比較前消失；但暫定軸線只供問題分析，不能作為正式 Project geometry 或共享效果。任一來源軸線不可靠時 MUST NOT 猜建 geometry-qualified pair。Column／Beam 接近或位於兩支中間只能作輔助 evidence，不能創造、排除或合法化 pair。

候選圖 MUST NOT 直接當作正式設定清單。自動只有依目前完整圖與既有規則可唯一成立、必要工程事實有效且未被普通 explicit auto rejection 排除的 pair，才 SHALL 投影為正式自動設定。人工設定另依本規格正式 assessment，不需先通過自動門檻；不得改寫自動門檻或假稱人工 pair 是自動找到的。

#### Scenario: 幾何符合但兩端 Waler 都有歧義

- **WHEN** 兩支可靠來源軸線通過所有自動幾何門檻，但任一必要端點 Waler 尚未唯一
- **THEN** SHALL 保留內部候選及端點原因供問題查詢
- **AND** MUST NOT 因空白連接 ID 在比較前略過，也不得將該候選列入正式設定或產生共享效果

#### Scenario: Strut 來源軸線本身不可靠

- **WHEN** 任一 Strut 沒有可靠 source-supported WCS axis
- **THEN** MUST NOT 由 Waler candidates、Column／Beam proximity 或附近幾何猜測軸線來建立配對

#### Scenario: 幾何未通過不因共享柱而成為候選

- **WHEN** 兩支未通過任一自動門檻，但共享柱 evidence 看似支持雙路
- **THEN** MUST NOT 因該柱將其建立為自動 geometry-qualified pair

#### Scenario: 幾何邊界等號仍合法

- **WHEN** angle、spacing delta、overlap 或 length difference 恰位於自動門檻合法等號
- **THEN** SHALL 視該幾何條件通過，但正式自動設定仍須通過其餘唯一性與有效性判定

#### Scenario: 自動無法唯一決定的 pair 不進正式設定清單

- **WHEN** S1 同時與 S2、S3 通過 automatic geometry candidate rules，自動規則無法唯一決定 partner
- **THEN** S1/S2 與 S1/S3 MUST NOT 出現在正式設定清單
- **AND** ambiguity SHALL 保留於 diagnostics／Review problem，且兩組均無 SharedLayoutGroup 或其他正式效果

#### Scenario: Waler unresolved 時使用可靠來源軸線建立暫定候選

- **WHEN** 兩支可靠 source-supported WCS axes 通過自動門檻，但必要 terminal Waler 未唯一
- **THEN** SHALL 保留 pending_waler 內部候選作 Review 問題提示，不入正式設定清單、不產生正式效果

### Requirement: Waler topology 必須產生可區分的候選狀態

完整 automatic candidate graph SHALL 由同一 canonical result 產生互斥 topology outcome：

- `eligible`：兩支每端皆有唯一 Waler identity，依既有 canonical direction normalization 對應同一 exact Waler pair。
- `pending_waler`：至少一個必要端點缺失或歧義，尚無法證明 exact pair。
- `incompatible_waler`：必要端點皆唯一，但 exact canonical Waler pairs 不同。

這些是內部 recognition／問題狀態，不是 UI 接受操作。`eligible` MUST NOT 單獨授予正式設定；還須自動唯一性與既有正式條件。`pending_waler`／`incompatible_waler` SHALL 只留問題投影，不進正式設定。原因 SHALL 包含受影響 Strut、起點／終點與可取得的 Waler identities。MUST NOT 依 ID 排序、來源順序、距離微差或 Column／Beam evidence 猜成唯一。

#### Scenario: 唯一且相同的 Waler pair 可以正式評估

- **WHEN** geometry-qualified pair 兩支必要端點均唯一且 canonical exact Waler pair 相同
- **THEN** SHALL 分類為 eligible 並繼續自動唯一性判定，不因 eligible 一字直接入正式清單

#### Scenario: 任一 terminal 尚未唯一

- **WHEN** 任一必要端點 Waler 缺失或歧義
- **THEN** SHALL 保留 pending_waler 的中文問題與候選 Waler，正式清單沒有該自動列

#### Scenario: 唯一 Waler pairs 明確不同

- **WHEN** 端點均唯一但 W10/W20 與 W10/W21 明確不同
- **THEN** SHALL 分類為 incompatible_waler，不能因同 chain、鄰近或同 type 建立正式設定

### Requirement: Review 必須呈現狀態、原因與操作限制

入口 SHALL 為「雙路支撐／雙圍令」，同視窗分「支撐」「圍令」。以下支撐四欄、人工新增／移除、占用與失效契約 SHALL 在支撐頁保持；兩頁共用一次草稿套用／取消，切頁不提交，圍令條件不混入支撐 graph。

「雙路支撐設定」SHALL 表示已確定／已設定關係：當前唯一成立的自動 pair、已建立人工 pair，以及本規格允許保留的暫時失效人工定義。正式清單 SHALL 固定為「第一支撐」「第二支撐」「來源」「狀態」四欄；來源為自動／人工，已生效列狀態「有效」，新人工草稿為「待套用」，已保存失效人工為「失效：原因」。不得提供採用 checkbox、Space 切換接受、未採用人工模式或 candidate acceptance workflow。

自動 unresolved／pending／incompatible／ambiguous 關係 MUST NOT 以正式設定 row 呈現；diagnostics／ProblemRecords／ReviewItems／詳細問題資訊 SHALL 保留可追查原因。選取已設定列的詳細資訊 SHALL 可顯示 spacing、angle、overlap、長差、canonical Waler pair、高程、來源及 reminders；失效原因 SHALL 直接可見，不只藏在收合內容；不可量測值不得填零。

視窗 SHALL 提供人工新增、人工列的「移除人工配對」、套用與取消。沿既有明確 auto rejection 能力，選取自動列 SHALL 提供「排除自動配對」明確命令，可使用來源對應的同一操作位置；不得以此重新引入候選接受清單。已被拒絕的合法 pair 日後 SHALL 由人工新增重建、來源人工，不提供隱藏接受／恢復自動命令。配對專用預覽、定位與圖面選取不在此視窗新增。

Presentation SHALL 只顯示 Workflow 提供的 assessment／狀態，MUST NOT 自行計算工程資格。單純選列、搜尋或展開詳細資訊不得修改設定或正式 Review state。

#### Scenario: 清單內沒有 pending candidate

- **WHEN** automatic recognition 只有 pending_waler／incompatible／ambiguous relationship
- **THEN** 該 relationship MUST NOT 成為正式設定 row
- **AND** 問題仍 SHALL 可由 diagnostics／Review problem 查詢

#### Scenario: 四欄正式設定管理

- **WHEN** 設定包含有效 auto、有效 manual 及失效 manual
- **THEN** SHALL 以四欄顯示已設定關係、來源及狀態，沒有採用欄或未採用列
- **AND** 自動排除／人工移除 SHALL 以明確來源命令處理，不透過接受切換

#### Scenario: Presentation 不建立第二套資格判斷

- **WHEN** 選取列、展開／收合詳細資訊或顯示更新原因
- **THEN** SHALL 使用 canonical projection，不從文字／畫布距離／顯示順序推導資格或變更 Review revision

#### Scenario: S19 與 S36 類型的暫定候選可見

- **WHEN** S19／S36 類型 pair 通過幾何門檻，但上下端重疊 Waler identities 尚未唯一
- **THEN** SHALL 在 diagnostics／Review problems 提供可見中文警告與端點詳細原因
- **AND** MUST NOT 在正式設定清單建立該候選列或提供接受操作

#### Scenario: 正式候選維持既有操作

- **WHEN** 依當前規則已唯一成立的正式自動設定需要使用者拒絕
- **THEN** SHALL 保留原拒絕能力，但改以「排除自動配對」明確命令納入外層草稿並套用
- **AND** 不保留候選接受／拒絕切換；移除後要恢復同組 SHALL 使用已確認的人工新增流程

#### Scenario: 雙圍令限定行為
- **WHEN** 支撐頁已有新增草稿後切圍令頁
- **THEN** 支撐草稿 SHALL 保留且不提交，取消整窗丟棄兩頁草稿

### Requirement: 暫定候選不得提前產生正式效果

正式共享效果 SHALL 僅來自有效正式設定集合：唯一確定的正式自動 pair，或已提交且目前通過全部人工正式 assessment 的 configured manual pair。僅存在候選 edge、未套用草稿、被普通 auto explicit rejection 排除的自動 pair、失效／orphan 人工定義均 MUST NOT 產生正式效果。

兩種來源 SHALL 經同一有效關係契約使用既有 association、SharedLayoutGroup、initial Zoning ordering unit 與 Project／Solver 交接。不得因人工來源免除現有有限接觸、各 lane station、Main／Solver 或材料規則。輔助 Column／Beam evidence 不授予配對資格，人工指定亦不解除真正 Waler／高程／來源 blocker。

#### Scenario: 暫定候選旁有共享柱

- **WHEN** pending pair 旁存在可投影至兩支的 Column
- **THEN** SHALL 可保留其 evidence，但不得因此正式共享 Column 或建立 SharedLayoutGroup

#### Scenario: 完成 Project row conversion 前仍未解決

- **WHEN** 關係僅為未確定自動候選，或人工定義目前失效
- **THEN** Project 轉換與 initial grouping SHALL 忽略其雙路效果，不偽造 Project 構件或 Solver input

#### Scenario: 合法人工設定使用同一下游契約

- **WHEN** 人工 pair 超出自動間距門檻但通過正式條件，且外層已套用
- **THEN** SHALL 經既有 contract 產生共享約束、單一 SharedLayoutGroup 與初始分區輸入
- **AND** 兩支仍為實體 Strut，各自 station／Beam crossings 依原規則處理，材料計算兩份

#### Scenario: 加入小視窗仍只是草稿

- **WHEN** 小視窗按加入配對而外層尚未套用
- **THEN** live Review 的 association、共享效果、分區輸入、確認及 revision SHALL 保持原狀

#### Scenario: 合法且已接受的候選保持既有下游效果

- **WHEN** 舊 internal auto 決策為 true，且該 pair 目前確實唯一成立、未占用衝突並符合必要正式條件
- **THEN** SHALL 維持同一 association／SharedLayoutGroup／initial grouping 下游 contract
- **AND** 舊 true 本身不能授予非唯一候選正式資格，也不成為新 UI 接受操作

### Requirement: 候選必須隨 canonical Review state 安全重建

端點、Waler contact、高程、來源排除／復原或重新辨識改變 canonical state 時，系統 SHALL 用目前 finalized axes／terminal facts 重建完整自動候選圖與唯一自動正式投影，重算量測而非只改舊狀態。自動 pair 不再唯一／有效即撤回正式設定與舊效果，問題回 diagnostics，不在正式清單保留自動待接受列。

人工定義 SHALL 依完整 unordered normalized source identities 重解及重驗，不依候選／顯示 ID，不要求存在自動候選。仍合法時維持同一來源人工設定；失效時在清單保留人工定義及白話原因、撤回 SharedLayoutGroup／association／初始分區效果，`can_import` 依既有 unresolved blocker contract 為 false，允許暫停及保存。人工定義未移除且可識別的來源 SHALL 保持設定占用保留，禁止自動改 partner。

原來源 pair 恢復正式合法後 SHALL 重驗並恢復原效果，不要求重新選兩支、不沿用舊量測。來源缺失時 SHALL 保留可移除 orphan record，不能虛構 current member；只有已唯一解析的目前真實 Strut 可形成來源保留，完全缺失／未能唯一對應的來源不得猜成其他現存 Strut 占用。

舊 auto explicit decisions SHALL 仍可讀取及保存，但不得使當前不唯一的自動候選繞過本次正式投影規則。舊明確指定未解決的問題仍走既有問題／解除 contract，不能偽裝為新人工 pair 或隱藏的正式清單列。

#### Scenario: Waler 解決後必須重新計算幾何

- **WHEN** 自動 pending pair 的 Waler ambiguity 經合法操作解決
- **THEN** SHALL 用當前 canonical 軸線重算所有門檻及完整圖
- **AND** 只有目前唯一成立且未被 auto explicit rejection 排除時才形成正式自動設定

#### Scenario: 自動設定日後不再唯一

- **WHEN** S1/S2 原是自動正式設定，canonical rebuild 後 S1 又與 S3 競爭且無法唯一決定
- **THEN** SHALL 撤回 S1/S2 正式列及效果，保留完整競爭問題，不自動挑一組

#### Scenario: Manual pair 日後失效不自動換 partner

- **WHEN** S1/S2 是 committed manual，S2 高程改變使其失效，且 S1 另有 S1/S3 auto candidate
- **THEN** S1/S2 SHALL 保留於設定清單顯示「失效：高程不同」，正式效果暫停且完成 gate 不通過
- **AND** 可識別人工設定占用保留，S1/S3 MUST NOT 自動成為正式 pair

#### Scenario: Manual pair 恢復合法

- **WHEN** 原 S1/S2 來源未變且工程 facts 恢復符合全部正式條件
- **THEN** SHALL 重驗後恢復同一 pair 效果，不要求重新選擇、不改選 partner

#### Scenario: 顯示 ID 重新編號不誤套決策

- **WHEN** canonical rebuild 改變顯示 ID 但完整來源 pair 仍唯一相同
- **THEN** SHALL 依來源恢復人工設定並顯示新 ID，不把資料套給重用舊 ID 的其他實體

#### Scenario: 解決 Waler ambiguity 後依既有預設生效

- **WHEN** 原自動 pending pair 的 Waler ambiguity 解決，重新計算後全部自動門檻及唯一性符合，且無普通 auto=false 或設定占用
- **THEN** SHALL 依既有自動預設成為正式自動設定，不要求在清單額外接受
- **AND** MUST NOT 略過重新量測、目前唯一性、普通拒絕或工程條件

#### Scenario: 正式候選降級時立即移除效果

- **WHEN** 已唯一成立的正式自動 pair 因目前 facts 變為 pending_waler、incompatible 或自動不唯一
- **THEN** SHALL 撤回正式列與共享效果，重新建立 diagnostics；人工定義若失效則依獨立保留契約處理

### Requirement: 候選結果必須 deterministic 並保守處理一對多歧義

Automatic recognition ambiguity 與正式設定 occupation SHALL 分開。完整 automatic graph 的 eligible／pending／incompatible／competing edges SHALL 參與「自動能否唯一判定」與問題分析；不唯一就不建立 auto setting。所有未正式 edges MUST NOT 占用 Strut，也不得以存在一條 competing edge 為由阻止合法人工設定。

人工新增 SHALL 能明確裁決未正式自動 edges 的 partner-selection ambiguity。其 authority 僅為「partner 選誰」，MUST NOT 解除 source identity、Waler identity、canonical Waler pair、高程、正式角度／長差、既有設定占用或其他工程 blocker。人工設定完成後，其他 edge SHALL 可留診斷，但已由該設定解決的 partner-selection ambiguity 不得繼續作為該人工正式效果／完成 gate 的未解決 blocker；其他實質工程問題保持原 contract。

相同 geometry、來源、目前設定與舊 compatibility decisions 下，來源順序、起終點方向或 iteration order 改變 SHALL 產生等價自動圖、正式集合與原因。不能以排序挑選衝突正式設定，不能用 manual 來源優先去替換既有 formal auto pair。

#### Scenario: Eligible 與 pending partner 同時存在

- **WHEN** S1 同時有 eligible S1/S2 與 pending 或 incompatible S1/S3，依完整自動圖不能唯一決定
- **THEN** 自動 SHALL 保留各 edge 與歧義，兩組都不進正式設定
- **AND** 這些非正式 edges 不形成正式占用

#### Scenario: 人工指定解決 partner ambiguity

- **WHEN** 自動圖對 S1 有 S1/S2、S1/S3 歧義，使用者人工指定 S1/S2
- **AND** S1/S2 通過全部正式 assessment 且皆無設定占用
- **THEN** SHALL 可加入並於套用後形成來源人工的正式設定
- **AND** S1/S3 可保留診斷，但 MUST NOT 因其候選存在阻擋 S1/S2 的正式效果

#### Scenario: 人工不能裁決工程不合法

- **WHEN** S1/S2 雖是使用者指定 partner，但高程不同、Waler 未唯一、exact pair 不同、超出正式角度／長差或來源不唯一
- **THEN** SHALL 拒絕加入，不因選定 partner 移除工程 blocker

#### Scenario: 輸入順序不改變結果

- **WHEN** 等價支撐、來源、端點及設定只改排列或軸線表示方向
- **THEN** SHALL 具有等價候選 membership、問題與正式設定效果

#### Scenario: 同一 Strut 有多個幾何 partner

- **WHEN** 同一 Strut 有多個通過幾何門檻的自動 partners，無法唯一決定
- **THEN** SHALL 保留完整 graph 與歧義，但不建立任何競爭的正式自動設定，不讓 candidate edges 占用來源

#### Scenario: Eligible 與 incompatible partner 同時存在

- **WHEN** S1 同時有 eligible S1/S2 與 incompatible S1/S3，完整自動圖仍形成競爭
- **THEN** SHALL 保留兩條 edge 的診斷且不假造自動唯一結果
- **AND** 非正式 incompatible edge 不阻擋正式合法、無設定占用的人工 S1/S2

#### Scenario: 衝突 edge 消失後重新判斷唯一性

- **WHEN** canonical rebuild 使原競爭 edge 消失或不再通過幾何門檻
- **THEN** SHALL 用完整當前圖重新判斷，剩餘唯一有效且未被普通拒絕／占用排除的 auto pair 才能入正式設定

#### Scenario: 接受一個合法 pair 不隱藏暫定診斷

- **WHEN** 使用者以人工新增設定合法 S1/S2，而自動圖仍有相關 pending S1/S3
- **THEN** pending evidence SHALL 仍可由問題資訊追查，但不得建立第二組正式 pair 或以僅 partner 選擇歧義阻擋人工效果
- **AND** pending 所反映的真正端點／高程／來源工程 blocker 仍依原 contract 處理

### Requirement: 雙路支撐警告必須使用可理解的中文定位資訊

系統 SHALL 以繁體中文顯示雙路支撐候選的狀態、警告摘要與詳細原因。端別 SHALL 顯示為「起點」或「終點」；相關支撐與圍令 SHALL 使用既有 candidate outcome／qualification issue 中的正式 ID，且在需要定位而正式 ID 不足時使用該 issue 已保存的來源 identity。使用者可見文字 MUST NOT 直接顯示 diagnostic code、`start`、`end` 或其他內部 reason token。此顯示轉換不得改變候選狀態、資格、accepted outcome、使用者確認資料，或任何相關診斷的 `source_handles`／`member_ids`。

#### Scenario: 待確認圍令候選顯示中文端別與定位資訊

- **GIVEN** 一組雙路支撐候選因某一端的圍令連接需要確認而處於待確認狀態
- **WHEN** 系統顯示候選狀態、摘要與詳細原因
- **THEN** 畫面 SHALL 以「起點」或「終點」指出需要確認的端別
- **AND** 畫面 SHALL 顯示相關支撐與候選圍令的正式 ID 或來源 handle
- **AND** 畫面 MUST NOT 顯示 `start`、`end` 或 raw diagnostic code

#### Scenario: 不合格候選顯示白話原因但不改變資格

- **GIVEN** 一組雙路支撐候選依既有規則判定為不合格
- **WHEN** 系統顯示該候選的警告摘要與詳細原因
- **THEN** 畫面 SHALL 以繁體中文說明不合格原因及可取得的構件定位資訊
- **AND** 畫面 MUST NOT 直接顯示內部 reason token 或 diagnostic code
- **AND** 中文投影 MUST NOT 改變該候選的不合格狀態

#### Scenario: 已符合資格但仍有非阻擋提醒

- **GIVEN** 一組雙路支撐候選符合資格且另有非阻擋提醒
- **WHEN** 系統顯示狀態與提醒
- **THEN** 畫面 SHALL 區分「符合資格」與提醒內容
- **AND** 提醒 SHALL 以中文指出需檢查的端別或構件
- **AND** 畫面 MUST NOT 因存在提醒而把候選顯示為不合格

#### Scenario: 未知內部原因使用安全中文 fallback

- **GIVEN** 雙路支撐候選包含目前顯示 catalog 未知的內部原因值
- **WHEN** 系統顯示警告摘要或詳細原因
- **THEN** 畫面 SHALL 顯示一般性的中文檢查提示
- **AND** 畫面 MUST NOT 顯示原始原因值

#### Scenario: 顯示前後 identity 與候選結果完全不變

- **GIVEN** 一組雙路支撐候選具有狀態、qualification issues、候選圍令來源與相關 DXF 診斷
- **WHEN** 系統建立中文狀態、摘要與詳細原因
- **THEN** 候選的 eligibility、qualification status、accepted outcome 及使用者確認資料 SHALL 完全不變
- **AND** qualification issue 已保存的 member／competing source identities SHALL 完全不變
- **AND** 所有相關診斷的 `source_handles` 與 `member_ids` SHALL 逐筆完全不變
- **AND** 顯示層 MUST NOT 把候選圍令或支撐回寫到診斷 identity 欄位

### Requirement: 每支支撐最多只能有一組已設定雙路關係

每支目前 Strut 在同一時間 SHALL 最多屬於一組已設定雙路關係，對來源自動、人工及混合設定一律適用。有效 auto／manual settings 占用其兩支；未移除 committed manual 即使目前失效，對仍可唯一識別的目前來源保留設定占用意圖。這項保留不得產生正式效果或虛構不存在的 current member。

已設定 S1/S2 時新增 S1/S3 SHALL 拒絕，清楚顯示「S1 已與 S2 設定為雙路支撐，請先移除原配對。」失效人工則 SHALL 顯示「S1 已由人工設定與 S2 配對，但目前失效：原因。」MUST NOT 自動移除、靜默改配、以來源優先覆蓋或讓同一 Strut 暫時形成兩組。

設定唯一性 SHALL 同樣作用於外層完整草稿；先移除原組再新增另一組允許，但只有最終 atomic commit 改 live state。異常保存資料造成多組衝突時 SHALL 保留診斷，不把矛盾 raw records 當成合法多組設定，不靠排序選 winner。

#### Scenario: 已在正式清單的 Strut 不能再次配對

- **WHEN** 正式設定已有 S1/S2，來源為自動或人工
- **THEN** S1、S2 MUST NOT 再與第三支形成另一設定
- **AND** 新增選項 SHALL 顯示占用或排除該選項，不能靜默替換

#### Scenario: 失效人工設定保留來源占用

- **WHEN** 已保存 S1/S2 因高程不同失效，兩支來源仍唯一可識別
- **THEN** SHALL 顯示失效原因並保留設定占用；要建立 S1/S3，必須先移除 S1/S2

#### Scenario: Orphan 紀錄不猜占不存在的成員

- **WHEN** 人工定義的來源已完全缺失，或不能唯一解析為目前 Strut
- **THEN** SHALL 保留可移除的來源紀錄與問題，不虛構 member 或把相似 ID 的另一支當占用對象

### Requirement: 人工新增只選擇既有支撐並提供可搜尋小視窗

小視窗 SHALL 有第一／第二支撐兩個可搜尋下拉選單、assessment 摘要、預設收合詳細資訊、取消與加入配對。選項須為目前存在、未排除、已辨識、來源唯一、role=Strut 且可安全解析 current engineering facts 的構件；已占用 Strut SHALL 不列為可用選項，或停用並註明「已與 S2 配對」。不得等使用者選完才無理由失敗。

搜尋 SHALL 自然排序並只過濾選項，不改已選對象、不自動選第一筆；任意字串／其他角色不可成為配對。選滿兩支後 SHALL 唯讀 assessment，正式條件全過才可加入；只有自動 reminder 不阻擋。加入後關閉小視窗、外層增加來源人工且狀態待套用的設定草稿，不需再接受一次。小視窗取消／X 不改外層其他草稿；不修改幾何或原 Review 圖面選取。

重複的判定 SHALL 針對已設定／草稿 pair；自動候選圖中存在同 pair 不算已設定，不能阻止人工裁決 partner 歧義。已設定的 unordered pair 反向選擇只提示既有設定，不重複建立。

#### Scenario: 搜尋並加入正式設定草稿

- **WHEN** 選 S19、S36，兩者未占用且正式 assessment 通過
- **THEN** SHALL 可按加入配對，回到外層看到人工／待套用列，live Review 不變

#### Scenario: 空值自我配對及不存在 ID

- **WHEN** 任一欄空白、不是有效選項或兩欄指向同一 Strut
- **THEN** SHALL 停用加入並說明原因，不建候選或虛構構件

#### Scenario: 搜尋包含已占用構件

- **WHEN** 使用者搜尋已與 S2 設定的 S1
- **THEN** SHALL 不提供 S1 為可用對象，或停用並說明已與 S2 配對，不允許無理由的選後失敗

#### Scenario: 反向選擇既有設定與未正式候選不同

- **WHEN** S1/S2 已在設定草稿，而使用者選 S2/S1
- **THEN** SHALL 指出原設定，不重複建立或改來源
- **AND** 若 S1/S2 只在未確定自動候選圖中，SHALL 仍允許按人工 assessment 進行新增

### Requirement: 人工指定可略過自動找尋門檻但不得略過工程檢查

人工 pair SHALL 不以 1,000 ± 150 mm、自動 angle setting（目前預設 2°）、90% overlap、250 mm automatic length difference 為資格 gate；這些僅是 reminder，須依當前設定與量測顯示。

人工正式 assessment SHALL 要求兩支不同 existing formal Strut、完整且唯一 source identities、reliable non-degenerate source-supported axes、有效且相同整數 mm 中心高程、相同 exact canonical Waler pair、無向角差 ≤ 5°、長差 ≤ 5 mm、皆無其他設定占用，以及其他既有正式雙路工程限制。邊界沿既有具名比較政策；不得補零、拉伸、改端點或自行放寬工程條件。Main 同分區、材料與 Jack／目標及 Solver gates 不在此代填或改規則，不能宣稱配對成功保證有解。

Exact Waler pair SHALL 使用既有 canonical direction normalization；只是兩支 axis 方向相反造成 from/to 相反時視為等價，不得以單純欄位順序拒絕。不同 exact identity 不因同 chain、鄰近或 type 等價。

#### Scenario: 自動間距超限但正式條件通過

- **WHEN** 間距 1,280 mm、角差 0°、重疊 100%、長差 0 mm，其餘正式條件皆符合
- **THEN** SHALL 顯示自動間距提醒且允許人工新增，不改自動門檻

#### Scenario: 自動與正式角度長差門檻不同

- **WHEN** 自動角度設定 2° 而人工 pair 角差 3°、其餘正式條件皆符合
- **THEN** SHALL 提醒但允許新增；5° 與 5 mm 合法等號依原數值政策通過
- **AND** 角差或長差明確超出正式 5°／5 mm 時 MUST NOT 加入，250 mm 自動容差不提供豁免

#### Scenario: 高程差一毫米或缺值

- **WHEN** 兩支中心高程差 1 mm、任一缺值或 requires_review，即使 XY 完全符合
- **THEN** SHALL 阻擋並說明，不補零、取整或同步另一支

#### Scenario: 相反 axis direction 的 exact Waler pair

- **WHEN** S1 from W10 to W20，S2 from W20 to W10，只因兩支以相反 axis direction 表達同一組 exact Waler identities
- **THEN** canonical Waler pair SHALL 等價，不因 from/to order 相反阻止人工配對
- **AND** 其餘正式條件仍 SHALL 獨立檢查，後續 Project 轉換沿原方向正規化處理

#### Scenario: Exact Waler pair 不同不能以 chain 取代

- **WHEN** 一支為 W10/W20、另一支為 W10/W21，或任一端 Waler 未唯一
- **THEN** SHALL 阻擋新增，即使 W20／W21 同 chain、同 type 或非常接近

### Requirement: 雙路設定草稿必須整批原子套用

人工新增、人工移除及自動排除 SHALL 修改同一份帶開窗 Review revision 的正式設定草稿；加入不是建立待接受 candidate。外層取消／X SHALL 丟棄全部草稿；搜尋、assessment、選列及詳細資訊均不改 live result／確認／revision。

套用 SHALL 從當前來源身分重解完整設定集合，重驗全部保留 pair 的 current outcome、所有新增與移除後一對一占用；保留既有失效人工定義供修復／移除不等於允許新增不合格設定。SHALL 在副本重建 associations／SharedLayoutGroup、initial grouping 的正式關係輸入、diagnostics 及確認後一次 atomic commit。實際 initial Zoning 計算時機仍依既有完成交接 contract，不提前在設定小視窗分區。

Revision stale、待提交來源排除、非法新增、重複／占用衝突或 staging 失敗 SHALL 拒絕整批、保留正式 state 與可檢視草稿；stale 要求重開，不能重套到新資料。No-op 不增 revision 或失效確認。MUST NOT 信任 UI 傳入 current validity 或顯示 ID。

#### Scenario: 先移除再建立新 pair

- **WHEN** baseline 有 S1/S2，使用者在同一草稿先移除人工原組或排除自動原組，再新增合法 S1/S3
- **THEN** SHALL 允許草稿並於套用一次原子提交
- **AND** 任何中間狀態 MUST NOT 進 live Review

#### Scenario: 外層與小視窗取消

- **WHEN** 小視窗取消，或加入／移除後取消外層／X
- **THEN** 前者只丟棄小視窗輸入、後者丟棄整份設定草稿，正式資料與確認均不變

#### Scenario: Stale 與 staging 失敗完整拒絕

- **WHEN** 開窗後 revision 改變，或使用者偽造通過結果，或關聯 staging 發生錯誤
- **THEN** SHALL 拒絕整批、不改任何正式定義／result／確認／revision；過期草稿提示重開

#### Scenario: 新增後移除回到 baseline

- **WHEN** 使用者加入再移除尚未提交的新 pair，完整最終草稿與 baseline 相同
- **THEN** SHALL 是 no-op，不留人工紀錄或 auto rejection、不改 revision

### Requirement: 移除設定與重新建立必須可逆

移除 committed manual pair SHALL 刪除人工定義並透過既有 `double_support_decisions` 寫相同 source pair 的普通 explicit auto rejection=false，避免自動結果立即把同組放回正式清單；不得新增另一種 tombstone model。移除尚未提交的新人工 pair 僅撤銷新增，沒有 baseline 決策時不留拒絕。Orphan／失效人工紀錄仍 SHALL 可按來源 key 移除，不要求來源目前存在。

既有明確 auto rejection 能力 SHALL 以正式自動列的「排除自動配對」命令呈現，同樣使用普通 auto=false；不是把所有候選帶回正式清單。兩種移除／排除皆進同一草稿，套用前不變 live state。

使用者已決定的恢復流程 SHALL 為「人工新增同一組，來源記為人工」。普通 auto=false 只限制自動正式化，不是正式設定占用或人工 assessment blocker；同一來源 pair 沒有已設定關係且通過全部正式條件時 SHALL 可人工重新建立。其普通 auto 拒絕可保留，因它與 manual definition 分別表達自動排除及人工設定，不能讓它覆蓋人工定義。不得提供隱藏 accepted 操作，也不新增恢復自動來源入口。

#### Scenario: 移除人工後自動候選仍存在

- **WHEN** 移除已保存 manual S1/S2 並套用，自動圖仍可唯一找到 S1/S2
- **THEN** SHALL 撤回人工效果並留普通 auto=false，正式清單不再立即出現該 pair

#### Scenario: 移除後以人工新增重建同組

- **WHEN** S1/S2 因上述 auto=false 不在正式清單，使用者再次用人工新增選同組，來源可識別且全部正式條件符合
- **THEN** SHALL 允許建立來源人工的設定，不因 auto=false 拒絕或迫使用者進隱藏接受流程

#### Scenario: 排除自動設定保留既有拒絕能力

- **WHEN** S1/S2 是正式自動列，使用者執行排除自動配對並套用
- **THEN** SHALL 寫普通 auto=false、撤回該自動列及效果；日後若要重建 SHALL 使用人工新增

#### Scenario: 移除遺失來源人工紀錄

- **WHEN** 一支來源不存在但人工定義仍保留，使用者移除並套用
- **THEN** SHALL 可解除該定義、其占用保留及專屬 unresolved 問題，不建立虛構 Strut、不解除其他工程問題

### Requirement: 人工配對必須依來源身分保存與安全恢復

人工保存 v1 SHALL 只保存完整 unordered normalized first／second source identities 與 pair definition；人工區塊／明確 origin 語意表示來源 manual，定義存在本身即 configured。MUST NOT 保存 manual accepted flag、刻意未接受的正常模式、derived current validity、候選 ID 或量測作為權威。這是尚未實作格式的定案，不把前版 planning 範例當成已部署舊檔。

Project schema 5、Review 頂層 version 2、正式 row contract SHALL 維持；人工區塊為可選獨立 format v1。舊檔缺區塊即沒有新人工定義，既有 auto accepted／rejected 資料 SHALL 原樣讀取及依既有相容 contract 保存，不轉成人工來源；但不能使不唯一 auto relationship 進正式清單。Completed Project 的 Open／Save 不重新辨識或重算既有 rows／成果。

相同 fingerprint 續作 SHALL 用當前來源／軸線／高程／canonical terminal facts 重驗人工定義，當前 valid／invalid 只作派生 outcome。失效／orphan 定義保留且可移除，適用問題／占用依前述 lifecycle。Changed fingerprint compatible recovery SHALL 只保留供檢視的 requires_review 人工紀錄，不自動移轉到當前人工設定集合、效果或占用；原 auto recovery contract 維持。使用者需在新內容中明確重建。

來源不完整、自我 pair、矛盾重複、人工設定互相占用或未知版本 SHALL 保留可理解的不可安全恢復診斷、不任選 winner；相關 raw records 不得被投影成衝突的正式設定。未處理資料不能透過完成／覆存靜默遺失。

#### Scenario: v1 定義存在即為設定

- **WHEN** 保存有效或暫時失效的人工 pair
- **THEN** SHALL 保存相同 pair 定義而不保存接受值或 current validity；續作以現在 facts 重建 outcome

#### Scenario: 舊檔沒有新人工區塊

- **WHEN** 舊檔只有 auto 接受／拒絕決策
- **THEN** SHALL 保留其相容資料、不猜造 manual，拒絕 pair 不進正式清單，非唯一 pair 留問題資訊

#### Scenario: 矛盾來源與設定不任選 winner

- **WHEN** 保存資料含 A/B、A/C 兩個互相衝突人工定義
- **THEN** SHALL 保留問題而不建立兩組正式設定或以順序挑一組；可識別來源不能被自動猜配替代

#### Scenario: 不同內容只保留待確認紀錄

- **WHEN** compatible recovery 使用不同 fingerprint，即使 IDs／handles 看似相同
- **THEN** 舊 manual SHALL 僅供 requires_review 檢視，不取得當前設定占用或共享效果，須明確重新建立

#### Scenario: Completed Project 開啟保存不重算

- **WHEN** completed Project 含人工定義與歷史成果，只開啟或保存而未進 Review 重建
- **THEN** SHALL 保留可解析資料與成果，不重算 rows、station、分區或成果判定

### Requirement: 雙路圍令資格必須區分同源的不同子圍令

雙路的 exact canonical Waler pair SHALL 使用實際現存圍令構件的完整穩定身分；同一原 DXF 來源的不同切割子段 SHALL 視為不同 Waler。MUST NOT 因兩段共享 handles、父段、層別、同 chain 或材料而視為相同連接對象。相反端點表示仍 SHALL 沿既有 canonical direction normalization 比較；所有高程、軸線、唯一性、占用與數值門檻維持。

#### Scenario: 兩支支撐連到不同子段

- **WHEN** S1 的一端連到 A1，S2 同側連到同源另一子段 A2，另一端均為 B
- **THEN** SHALL 判定 exact pairs 不同，不因 A1／A2 的原 handles 相同而授予雙路正式資格

#### Scenario: 兩支都連到同一子段

- **WHEN** S1／S2 均連到 A1 與 B，且全部既有資格符合
- **THEN** SHALL 使用同一子段身分通過圍令 pair 比較，仍分別檢查其他資格

### Requirement: 圍令切割與取消不得使有效雙路支撐失效

新切割的 Gate 0 SHALL 先確認目標相關的當前有效雙路事實完整合法、可明確識別；其 immutable committed pre-split baseline SHALL 在 children 建立前取得，取消則使用 mutation 前 committed children 的有效雙路 baseline。此為局部必要資格，與完整 before／after 保護比較分開；既有無關／本來失效人工設定不構成全 Review gate。

Gate 2 及 restored-parent stage SHALL 比較操作前完整有效正式雙路集合與 staged 完整重建後集合，涵蓋自動及人工來源。保護證據包含完整 source pair、partner、manual／automatic origin、effective exact Waler subjects／child topology、SharedLayoutGroup／正式共享語意。轉換的 Parent→child 或 children→restored Parent references SHALL 有逐端唯一證明，不只比 candidate ID、display ID 或 raw handles；runtime 編號變化本身不視為共享效果改變。任一原有效 pair 消失、不再有效、改 partner／source pair／origin、topology 指錯 child／Parent 或失去原正式共享效果時，MUST 整筆拒絕並顯示受影響 Strut IDs 及原因。

Staged pair 消失或重找其他 pair MUST NOT 刪改 before baseline；新 child relationship 不能反向補足 Parent eligibility 或切前 300 mm。MUST NOT 自動解除配對、改為人工、降低資格或把它留成失效設定後提交。

兩支均可安全重對應到同一子段、其他資格仍成立時 SHALL 保留原 pair 定義與來源，不因 Waler display ID 改變而拒絕。既有 pending／incompatible 候選或本來失效人工設定不因存在本身禁止不相關切割；它們必須通過重建後完整的既有正式資格，才能取得正式效果，不能由切割意圖本身授權。

#### Scenario: 切點在有效雙路兩接點之間

- **WHEN** 切點距各禁止點皆足夠，但使原有效 S1／S2 分別連到不同子段
- **THEN** MUST 拒絕，圍令、切割紀錄、配對定義、共享限制與確認完整不變

#### Scenario: 自動與人工同樣受到保護

- **WHEN** 等價幾何分別由有效 auto 或有效 manual S1／S2 設定建立，切割會使其失效
- **THEN** 兩種來源均 MUST 拒絕，不以 auto 可重找或 manual 可保留失效為例外

#### Scenario: 兩支留在同側可保留配對

- **WHEN** 有效 S1／S2 均重連至同一子段，所有其他正式條件不變
- **THEN** SHALL 允許切割並保留原來源及 pair，不把它當作重新配對

#### Scenario: 無關既有失效紀錄

- **WHEN** 另一來源的人工 pair 在切割前已失效，而本次操作不改其工程事實
- **THEN** SHALL 保留原問題與占用契約，不只因該紀錄存在拒絕本次合法切割

#### Scenario: Pair 同名不能掩蓋錯 child topology

- **WHEN** staged S1／S2 的 source pair 看似不變，但一端錯指不同 child，或原共享效果已消失
- **THEN** MUST 依 frozen before topology／origin／共享基準拒絕，不能以 candidate ID 或 source-pair 字串相同放行

#### Scenario: 取消不能以 child pair 消失免除保護

- **WHEN** committed children 上有有效 auto／manual pair，restored-parent stage 讓該 pair 或其必要 child dependency 消失
- **THEN** MUST 依 pre-cancel baseline 拒絕，完整保留 children、設定、history 及 revision，不以 stage 沒有 pair 當作不需檢查
