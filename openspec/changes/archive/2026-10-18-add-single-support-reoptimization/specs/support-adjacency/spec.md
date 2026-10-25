# 單支重算的已勾鄰接增補

## 閱讀導航

- **P0 現在必讀（2 項）**：「單支重算須在已勾集合尋找最近鄰支」「單支重算不得任意挑選多個已勾鄰支方案」。
- **P1 實作前閱讀**：雙路與零 Jack、工程 frame 讀「局部鄰支選擇與實體比較範圍必須分開」及原主規格的 geometry／projection requirements。
- **P2 需要時再讀**：候選、套用及保存讀 [single-support-reoptimization](../single-support-reoptimization/spec.md)；原 DXF／Main Zoning 編輯及完整 Phase2 scenarios 可先跳過，本增補不改它們。

## ADDED Requirements

### Requirement: 單支重算須在已勾集合尋找最近鄰支

單支重算 SHALL 使用目標目前同一非空 Zoning 的正式幾何，沿用完整分區共同支撐方向、法向量與 unit 代表位置的 deterministic 排序及驗證。其局部鄰支集合 SHALL 僅包含有已勾 physical 成果的外部 units，加上必定納入的目標完整 unit；先排除沒有已勾成果的外部 units，再於目標前／後各取最近一個。法向量取反 SHALL 只互換前後標示，不改 unordered pair set；UI／ID／row order 不得決定鄰接。單側找不到 SHALL 省略該側；兩側均無 SHALL 無外部 pair，但目標自身工程規則仍適用。不跨 Zoning，不因隱藏而移除 Project geometry 或更改 frame。此規則 SHALL 只適用單支重算，不更改原完整分區 Phase2、人工重算或部分成果缺失政策。

#### Scenario: 跳過未勾中間支撐
- **WHEN** 幾何順序 A、B、C，重算 A，B 無已勾方案而 C 有一個
- **THEN** SHALL 以 C 為該側鄰支、比較 A↔C，不因 B 實際存在而停止尋找

#### Scenario: 選最近已勾鄰支
- **WHEN** 順序 A、B、C、D，重算 A，B 無勾、C 與 D 有勾
- **THEN** SHALL 只選 C，不額外檢查 A↔D

#### Scenario: 位於邊緣或全部外部隱藏
- **WHEN** 目標一側沒有已勾 unit，或兩側都沒有
- **THEN** SHALL 分別顯示該側無鄰支或全部外部比較不適用，不以 distance=0 或錯誤無解表示

#### Scenario: 其他分區更近
- **WHEN** Z2 某支撐比 Z1 鄰支更靠近目標，但目標屬 Z1
- **THEN** SHALL 不將 Z2 支撐納入局部鄰支；原分區幾何角度／同向／tie 驗證仍維持

#### Scenario: 完整分區仍保留原鄰接
- **WHEN** A、B、C 的 B 未勾，執行原整組求解或評估完整分區成果容器
- **THEN** SHALL 仍依 A↔B、B↔C 的完整幾何鄰接評估，不使用本功能的 A↔C

### Requirement: 單支重算不得任意挑選多個已勾鄰支方案

單支重算 SHALL 由正式逐支 visibility 與既有 fallback visibility 語意解析已勾成果來源。被選為鄰支的任一 physical member 同時有超過一個已勾方案時，SHALL 顯示該 ID 與衝突方案，要求先保留一個，再開始重算；MUST NOT 取第一個、最新／最低分，或同時對多個方案施加交集限制。零個已勾方案 SHALL 視為該支撐不在本次鄰支集合，非 Project 刪除。與本次最近前／後鄰支無關的較遠衝突 SHALL 不擴張為全案禁用；若它之後成為最近鄰支，SHALL 在該次 preflight 檢查。

#### Scenario: 最近鄰支多選
- **WHEN** B 為 A 的最近已勾鄰支，但 B 有兩個正式方案被勾選
- **THEN** SHALL 在候選生成及 worker 啟動前停止，提示 B 只保留一個，不自選布局或改勾選

#### Scenario: 遠處支撐多選
- **WHEN** A 最近鄰支 B 唯一，B 外側的 D 同時勾兩個方案
- **THEN** SHALL 不因 D 而拒絕 A 的本次局部搜尋，且不納入 D 的 Jack facts

### Requirement: 局部鄰支選擇與實體比較範圍必須分開

SharedLayoutGroup SHALL 沿原兩 lane midpoint 中心形成單一排序 unit；至少一 lane 有已勾成果時，該 unit SHALL 參與局部最近鄰支選擇，但只有實際已勾 physical lanes 提供固定外部 Jack facts，不以未勾 lane 補數量。已勾兩 lane 若呈現互相矛盾的共同排列 SHALL 拒絕本次輸入，不平均或任取一支。目標為 shared 時 SHALL 不論自身 visibility 都重算兩 lane，逐 lane 對外比較；內部不套 500 mm。

最近已勾鄰支若可解析但有零 actual Jack，SHALL 保留它作為已選鄰支，該側顯示無實際 Jack pair，不再跨越它找更遠的 Jack；其他數量的 actual Jack 均完整比較，不套鄰支自動 target gate、不自行修復其人工 invalid 布局。缺失／非有限或無法建立可靠 facts 的資料 SHALL 拒絕操作，不假裝零 Jack、無勾選或無鄰支。排序代表位置不作 longitudinal spacing 位置，spacing SHALL 沿用各 physical lane 世界中心及 certified predicate。

#### Scenario: 鄰支雙路只勾一支
- **WHEN** 最近 unit 是 B1／B2 雙路，只有 B2 有已勾成果
- **THEN** SHALL 依雙路 unit 代表位置選鄰支，外部只比較 B2 的全部 actual Jack，不因 B1 隱藏而新增其 facts

#### Scenario: 鄰支雙路共同排列矛盾
- **WHEN** B1／B2 都勾選唯一方案但 ordered pieces 不一致
- **THEN** SHALL 提示修正雙路成果，不開始搜尋，不取平均或只取第一 lane

#### Scenario: 最近已勾鄰支零 Jack
- **WHEN** A、B、C 依序，B 與 C 有勾，但 B 的可解析人工布局零 actual Jack
- **THEN** SHALL 選 B 並將 A↔B 標為無實際配對，不另檢查 A↔C，也不把 B 自動判成不存在

#### Scenario: 壞資料不能冒充沒有 Jack
- **WHEN** 最近鄰支的 Jack 資料非有限或與布局無法一致解析
- **THEN** SHALL 停止並保留原成果，不把該側改成不適用
