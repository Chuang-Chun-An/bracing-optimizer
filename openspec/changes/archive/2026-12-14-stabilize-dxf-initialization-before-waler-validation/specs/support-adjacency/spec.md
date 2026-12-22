# Spec Delta

## 閱讀導航

- **P0 現在必讀**：退役幾何初始分群 Requirement，以「v2 DXF 新匯入支撐須共用零高程初始分區」取代。
- **P1 實作前閱讀**：方向／排序與人工保護情境；[初始設定 delta](../dxf-review-initial-design-settings/spec.md)、[design D1](../../design.md)。
- **P2 需要時再讀／可先跳過**：主規格其餘 Solver 鄰接、Jack 距離與成果規則；本案不修改其計算方式。
- **分類**：只修改 Product contract 的初始建議；Solver 的 Engineering Hard Constraints 保持。

## REMOVED Requirements

### Requirement: v2 DXF 新匯入支撐必須建立可編輯初始分區

**Reason**：使用者已選擇初次設定只採 0／100 mm 兩組政策；原三層 topology／方向／排序初始分群及其拆組情境不再作為初始 membership 規則。這只退役初始幾何分群，不移除本 spec 其餘 Solver 工程限制。

**Migration**：全新 v2 Review 改依下列新增 Requirement 及初始設定 capability 建立普通 0 mm 起始區；保存的人工／舊初始分區、legacy／v1、Append 舊 rows 與已接受 pair 保護維持，不自動遷移或重分既有資料。

## ADDED Requirements

### Requirement: v2 DXF 新匯入支撐須共用零高程初始分區

全新 v2 DXF Review SHALL 對來源唯一且本體／軸線可靠的 Strut 建立一般可編輯的非空分區與對應空材料型式，在 Review 發布時即可供使用者調整及沿原 gate 完成正式匯入，不要求等完成匯入才分區，也不增加初始分區確認狀態。

所有這類新 Strut SHALL 與本次第一層圍令、Brace、CornerBrace 共用同一個 0 mm 起始區。初始 membership MUST NOT 以 Waler pair、正式連接是否完成、方向角、橫向排序、projection tie、長度、距離、重疊或 proximity 分群；可靠但尚未連接的 Strut SHALL 仍保留設定入口。第二層圍令 SHALL 依初始設定 capability 使用另一個 100 mm 區，Beam 維持獨立設定。

同區 SHALL 只是一份普通可編輯起始資料，不表示支撐已形成合法 Solver 群組、同排、正式連接或有解。系統 MUST NOT 為了讓初始區通過 Solver 而反轉端點、改 From／To、改高程、調整材料或篡改幾何；正式計算 SHALL 仍以目前 membership 檢查既有全組無向角度 `<=5°`、有向一致性、橫向排序 `<=1 mm` tie 拒絕、Jack 間距 `>=500 mm`、雙路及材料等全部既有規則。

已接受 SharedLayoutGroup 的兩 lane SHALL 保留實體、partner、origin 與既有正式資格；初始化不建立／接受／修復 pending pair、不改排列或工程資格。可靠孤立支撐 SHALL 同樣取得該起始區，來源／軸線不可靠者 MUST NOT 因分區變成可靠構件。

初始化後分區 SHALL 是一般使用者資料。編輯、重辨識、保存／開啟、排除還原或重新求解 MUST NOT 自動恢復兩組起始 membership。Append SHALL 保留既有 rows 與其分區，只交接本批普通設定；Replace SHALL 採用本次設定，完成動作本身不再初始分區。legacy／v1 新匯入與人工移出分區者 SHALL 保留原未分區行為，不將空字串當作群組。

#### Scenario: 初次 Replace 已有普通起始分區
- **WHEN** 全新 v2 Review 有可靠支撐及第一層圍令，使用者未開設定視窗便完成原必要確認後 Replace
- **THEN** SHALL 使用同一個非空 0 mm 起始區與空材料型式，不增加預設確認

#### Scenario: 不同方向或端點圍令仍先同區
- **WHEN** 本次可靠 Struts 有不同可靠 Waler pairs、方向為 0°／4°／8°，或不同 units 橫向投影差 `<=1 mm`
- **THEN** SHALL 仍建立同一個 0 mm 起始區，不執行原三層幾何分群或以顯示 ID 任選分組
- **AND** 使用者未修正就求解時，原方向／排序 gate SHALL 仍拒絕不合法群組並保留正式結果

#### Scenario: 長短、縱向錯開與未連接不拆初始區
- **WHEN** 可靠 Struts 長差大於 5 mm、縱向不重疊、相隔很遠，或尚無完整正式 From／To
- **THEN** SHALL 仍取得相同 0 mm 起始區；不得因此假造連接或取消原完成／計算阻擋

#### Scenario: 雙路與孤立支撐保留真實身分
- **WHEN** 初次結果有正式接受的雙路 pair、一支可靠孤立 Strut，以及未接受的 pending pair
- **THEN** 所有可靠 Struts SHALL 在相同起始區，已接受雙路的 lane／partner／origin 保持，pending pair 不因同區自動被接受

#### Scenario: Y1A 保留十五支支撐且不額外分組
- **WHEN** Y1A 新 v2 Review 形成四支圍令與 S1～S15
- **THEN** 四支第一層圍令及十五支 Strut SHALL 共用唯一 0 mm 初始區，正式幾何與 W3→W2 連接 SHALL 沿既有辨識保留

#### Scenario: 重排與端點反向不改 membership
- **WHEN** 等價來源只改集合順序、顯示編號或 axis Start／End 表示
- **THEN** 初始 membership SHALL 等價，不偷偷反轉正式 member 端點來配合求解條件

#### Scenario: Append、人工修改與完成匯入保留目前分區
- **WHEN** 原 Project 有 Z1／Z2 而 Append 新 Review，或本批分區已被人工改派／刻意清空後重辨識與保存重開
- **THEN** SHALL 保留原及已接受 membership，不因同名／同高程合併、不恢復初始兩組；完成匯入不重分

#### Scenario: 非新模式與未分組求解維持原行為
- **WHEN** legacy／v1 匯入，或 Project 同時有未分組 rows 與合法 Z1
- **THEN** legacy／v1 SHALL 依原規則留白；只選 Z1 求解時 SHALL 只包含 Z1，全部未分組時 SHALL 提示先指定分區，不建立空字串群組
