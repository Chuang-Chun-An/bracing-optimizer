# support-adjacency 行為變更

## 閱讀導航

- **P0 現在必讀**：可靠正式 topology → 既有全組方向與唯一排序 → 不確定者自行成區；5°、1 mm tie 與人工修改保護。
- **P1 實作前閱讀**：本檔全部修改條款及 scenarios；初始化總則見 [初始設定規格](../dxf-review-initial-design-settings/spec.md)，技術方案見 [design.md](../../design.md)。
- **P2 需要時再讀**：main spec 的其他既有 Requirements；本次不涉及的 Solver 評分、搜尋與輸出可先跳過。

## RENAMED Requirements

- FROM: `### Requirement: DXF 新匯入支撐必須保留未分組`
- TO: `### Requirement: v2 DXF 新匯入支撐必須建立可編輯初始分區`

## MODIFIED Requirements

### Requirement: v2 DXF 新匯入支撐必須建立可編輯初始分區

全新 v2 DXF Review SHALL 對來源可靠的 Strut 自動建立一般可編輯的非空分區與對應空材料型式，在 Review 發布時即可供設定與正式匯入使用，不要求等到完成匯入才分區，也不增加初始分區確認狀態。legacy／v1 新匯入及非本 capability 範圍的既有資料 SHALL 維持原行為。

普通支撐自動同區的方向資格 SHALL 使用全組任兩 physical axes 的無方向性夾角 `<= 5°`，含等號；超出者 MUST NOT 自動同區。SHALL 依完整候選集合計算共同方向及橫向投影，檢查原 `<= 1 mm` ordering tie；MUST NOT 依 DXF entity order、顯示 S 編號、端點正反、第一筆列或 tie 時仍存在的陣列順序決定 membership。1 mm SHALL 只用於排序歧義，不是構件重複判定或分群距離。原數值精度政策維持。

初始分組 SHALL 依以下三層處理。第一層只採可靠正式 same-elevation topology：已通過目前 identity／finite geometry 資格的兩端 Waler subjects；若採 chain 等價，必須有可靠 chain mapping。非空 From／To 字串、顯示 Waler ID、provisional nearest Waler、contact-face outcome、未解 competing candidates、planar side-only 或跨高程判側 relation MUST NOT 當作可靠 topology。相同正式 subjects 的 pair 比較不受 From／To 反向影響；不同 subjects 沒有可驗證 chain mapping 時 SHALL 視為 topology 不足，不猜等價。明確不同可靠 pairs SHALL 分區；同 pair 還須通過全組方向與唯一排序。

第二層在 topology 不足時 SHALL 僅用既有方向資格與 unit 投影 facts。完整候選集合全組 <=5°、可唯一形成橫向順序且沒有互斥歸屬時，SHALL 可形成共同初始區；這只是一份可編輯建議，不是工程上已證明同排。唯一 ordering MUST NOT 單獨被當作 membership 證明。候選範圍與歸屬不得以 proximity heuristic 建立，也不得為了取得合格子集任意切段或挑選較近的群。若未知 unit 可同時加入兩個互斥候選區，SHALL 保守自行成區，不選第一個／最近者／多數者。

第三層對 tie、非唯一方向分組或其他 competing assignment，SHALL 讓無法唯一歸屬的 units 自行成區。可以保守地將整個未能證明唯一的候選範圍分為單 units，不要求最少區數或最大合併率；其餘要合併的集合仍須重新通過完整資格。方向相容的傳遞閉包 MUST NOT 取代全組 pairwise 檢核；0°／4°／8° 且無其他可靠區分 facts 時 SHALL 各 unit 自行成區，不從 `{0,4}`／`{4,8}` 任選一組。可靠孤立 Strut SHALL 有自己的正常初始區，真正無法辨識的 Strut 不得以分區假造正式構件。

所有層級 MUST NOT 因普通支撐長度不同、縱向無重疊或單純相隔較遠而拆組；不得恢復歷史 `length difference <= 5 mm`，也不得引入 maximum gap／spacing、nearest-neighbor distance、density、connected-component distance、bbox overlap、pitch、gap factor、重疊比或額外 proximity tolerance。拓樸不足可導致較多 zones，不得為了分得漂亮猜測合併。

只有已正式接受的 SharedLayoutGroup 兩 lane SHALL 作不可拆 initial unit；其代表位置沿現有 physical unit 語意，以 lane 中點平均計算。未正式接受／pending pair 的可靠 Struts SHALL 各作普通 units，保留原問題；MUST NOT 因初始化接受 pair、建立／修復 group、改 partner／origin、反轉 lane、改 ordered layout 或放寬 Jack／Shim／RequiredJoint 及 shared 內部工程資格。

初始化後分區 SHALL 是一般使用者資料。編輯、重辨識、保存／開啟或重新求解 MUST NOT 自動恢復初始分組。Append SHALL 保留既有 rows，只交接本批設定；Replace SHALL 採用本次設定。沒有必要新增自動分組警告；正式幾何、來源與計算錯誤 SHALL 依原規則回報。Solver SHALL 仍以當下 membership 執行同向、排序、Jack、雙路及材料準備檢核，不因自動分區保證有解。

#### Scenario: 初次 Replace 已有分區
- **WHEN** 全新 v2 Review 的兩支支撐方向與橫向次序合格、同一 Waler-chain pair，使用者未開設定視窗便完成必要確認後 Replace
- **THEN** 兩支 SHALL 已在相同非空初始分區，型式存在而材料空白，無額外預設確認

#### Scenario: 長短及縱向錯開仍可同區
- **WHEN** 同排普通支撐長差大於 5 mm、縱向不重疊，但全組方向與橫向次序合格
- **THEN** SHALL 可自動同區，不套用舊等長或共同重疊門檻；計算仍按當前規則驗證

#### Scenario: 角度及投影邊界
- **WHEN** 全組最大無方向夾角分別為 5.000°、5.001°，或兩個獨立 unit 的橫向投影差分別為 1.000、1.001 mm
- **THEN** 5.000° SHALL 通過角度 gate，5.001° 不通過；1.000 mm SHALL 不任選順序，1.001 mm 可進一步依其餘條件分組
- **AND** 原幾何數值精度政策維持，不以顯示取整判定

#### Scenario: 不同排與不確定歸屬
- **WHEN** 平行支撐有可靠正式不同 Waler-chain pairs，或一支缺 topology 的 unit 同時符合兩個互斥候選區
- **THEN** 前者 SHALL 分區，後者自行成區；不依最近、橫向間距、處理順序或多數票選一區，亦不增加僅說明自動預設的提醒

#### Scenario: 沒有 topology 但完整幾何集合唯一
- **WHEN** 四支可靠 Struts 無可靠 topology，完整集合全組方向相容、unit 橫向排序唯一，且沒有 competing assignment
- **THEN** SHALL 可作同一初始區，不要求新增距離、長度、縱向重疊或密度條件
- **AND** 此 membership 只是一般可編輯初始設定，不代表正式工程同排 authority

#### Scenario: 兩群很遠仍不以距離拆分
- **WHEN** 無 topology 的 S1／S2 與 S3／S4 全組方向相容、投影排序唯一且無 competing assignment，只是兩群相隔很遠
- **THEN** SHALL 可同一初始區；單純增減群間距而不改上述資格時，不得用隱含 gap／nearest cluster 將其拆成兩區

#### Scenario: Projection tie 不以縱向位置解開
- **WHEN** 兩個獨立 units 的橫向 projection 差 <=1 mm，即使其縱向相隔很遠
- **THEN** SHALL 保守各自成區，不用縱向位置、ID 或輸入順序硬排；不得把此 tie 說成兩支構件重複

#### Scenario: 方向鏈無唯一分組時各自成區
- **WHEN** 三個 units 方向為 0°／4°／8°，相鄰方向相容但全組超過 5°，且無其他可靠 facts 區分兩種互斥合併
- **THEN** SHALL 形成三個單 unit 初始區，不 chain merge，也不任選 `{0,4}` 或 `{4,8}`

#### Scenario: 判側證據不得成為分區 topology
- **WHEN** 100 mm 圍令由 0 mm 支撐的 planar side-only relation 成功選面，但兩者沒有正式同高程連接
- **THEN** 該 relation MUST NOT 生成支撐的 Waler-chain pair，D4 SHALL 將其視為 topology 不足，只能依其餘既有方向／排序資格或單 unit fallback

#### Scenario: Y1A 由可靠正式 pair 直接分區
- **WHEN** 正式辨識的 Y1A S1～S15 全部指向 W3→W2、全組方向 `(0,1)`、橫向排序 S15…S1 唯一且無 tie
- **THEN** SHALL 形成同一初始支撐區，不需要 topology-missing spatial heuristic，也不使用 5000 mm fixture 間距作通用門檻

#### Scenario: 雙路與孤立支撐
- **WHEN** 初次結果有正式接受雙路 pair 及一支可靠孤立 Strut
- **THEN** 雙路兩 lane SHALL 保持同一非空區及完整 pair 身分，孤立支撐取得自己的正常區；不隱含接受 pending pair

#### Scenario: 重排與端點反向
- **WHEN** 同一新來源幾何的 entity／集合順序或任一 axis start/end 反向，但幾何與正式關係等價
- **THEN** 初始分區的工程 membership SHALL 等價；MUST NOT 為符合 Solver 同向條件而偷偷改 member 端點

#### Scenario: Append 與人工修改
- **WHEN** 原 Project 已有使用者分區，新 v2 Review Append；或使用者修改本批分區後重辨識／保存重開
- **THEN** 舊 membership 及已接受的新 membership SHALL 保留，不與預設同名區自動合併、不回復自動分區

#### Scenario: 非新模式保持未分區
- **WHEN** legacy／v1 DXF 匯入，或使用者明確將現有支撐移出分區
- **THEN** SHALL 保留原未分區行為與原計算 gate，不把空字串當自動初始群組



#### Scenario: 完成匯入仍不自動分區
- **WHEN** legacy／v1 使用者完成 Review，或 v2 使用者完成已在初次辨識發布時建立且可能已編輯的分區
- **THEN** legacy／v1 新 rows SHALL 仍留白；v2 SHALL 使用目前 accepted membership，完成動作本身不再執行另一次初始分區或繼承舊幾何分組

#### Scenario: Append 保留舊分組
- **WHEN** 原 Project 已有 Z1、Z2，另以 Append 匯入新支撐
- **THEN** 原 rows 的名稱及 membership SHALL 不變；v2 新 rows 使用本批初始化／使用者修改後分區，legacy／v1 新 rows 依原規則留白，不與既有同名區偷偷合併

#### Scenario: 雙路關係保留但分區不猜測
- **WHEN** 完成匯入包含已接受的 SharedLayoutGroup
- **THEN** SHALL 保留兩 lane IDs、shared relationship、canonical mapping 及 constraint association；新 v2 初始兩 lane 同區，已有人工改派不被初始化覆蓋，legacy／v1 依原規則留白；不以分區推測或改造 pair

#### Scenario: 未分組不阻擋已分組求解
- **WHEN** 有未分組 rows 及合法的 Z1，使用者選擇 Z1 求解，其他既有全案資格已成立
- **THEN** 只有 Z1 rows SHALL 參與該次求解；若全部 rows 皆未分組，Main SHALL 顯示先指定分區的指引，不建立空字串群組
