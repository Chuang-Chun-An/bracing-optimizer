# 高程工程用途增補

## 閱讀導航

- **P0 現在必讀（2 項）**：「完成匯入須填妥高程但暫停保存不受阻擋」「高程工程用途須重驗關係與相關成果」。
- **P1 實作前閱讀**：../../design.md D1～D4、D6；../member-elevation-connections/spec.md 的全案驗證及修改。
- **P2 需要時再讀**：原 capability 的四組視窗、個別輸入及來源恢復細節；未修改的 UI 細節可先跳過。
- **分類**：工程用途及 Workflow／資料契約。

## MODIFIED Requirements

### Requirement: 完成匯入須填妥高程但暫停保存不受阻擋

高程入口 SHALL 納入 Review 初期的設定流程，不新增首次專用向導、首次自動選取或辨識前的額外阻擋。完成 DXF 匯入的高程 gate SHALL 只檢查目前全部未排除適用構件有有效實際高程，MUST NOT 要求組套用歷史存在、曾執行批次或個別值與組歷史相等。目前構件缺值或仍為 requires_review 的歷史值 SHALL 阻止完成並定位需設定的構件。完全沒有目前構件可對應的舊記錄 SHALL 停用並保留原因，MUST NOT 單獨阻止完成；有替代或新構件時，其高程仍 SHALL 明確設定。

缺值 MUST NOT 阻止暫停或隨 Project 保存，無 key 與碰撞值的保存限制依 persistence spec。既有 blocking diagnostics、確認、座標等完成 gate SHALL 仍生效；高程完整不能取代它們。高程有效值及相關工程關係變更 SHALL 依高程工程簽章重驗確認；組歷史及草稿不屬確認事實。無 key 構件當次明確設定後可通過高程 gate；identity 碰撞須先修正來源，不能只重填數值。舊 completed 或手動 Project 的未設定值 MUST NOT 單獨阻止 Open／Save，但 SHALL 阻止全案驗證、所有 Solver 及人工結果重算；新建適用構件預設零，不將舊缺值補零。

#### Scenario: 高程未填齊先暫停

- **WHEN** Review 仍有構件未設定高程，使用者暫停並保存
- **THEN** 系統 SHALL 保留缺值並允許保存，續作後仍能定位缺值

#### Scenario: 完成前缺值檢查

- **WHEN** 使用者嘗試完成匯入，而仍有未排除適用構件缺值，或還原構件的 dormant 值仍須 review
- **THEN** 系統 SHALL 留在 Review，保留已設值及 Project，並提示缺值位置

#### Scenario: 全部個別設定從未批次仍可完成

- **WHEN** 使用者從未執行任何批次套用，但已個別設定所有未排除適用構件，且其他既有完成 gate 均通過
- **THEN** 系統 SHALL 允許完成匯入，四組歷史值皆未設定 MUST NOT 成為阻擋理由

#### Scenario: 消失構件的停用歷史不阻擋完成

- **WHEN** 目前所有未排除適用構件已有有效實際高程，其他完成 gate 均通過，但仍保留完全無目前構件可對應的 disabled 舊記錄
- **THEN** 系統 SHALL 允許完成並保留舊記錄及停用原因，不要求使用者設定不存在的構件或另行確認／清除

#### Scenario: 高程齊全仍有幾何阻擋

- **WHEN** 全部高程已設定但仍有同高程下仍成立的 overlap 或 connection blocker
- **THEN** 系統 SHALL 繼續阻止完成，仍適用的 diagnostics 不得被消除；僅由不同高程造成的問題 SHALL 依目前高程重建

## REMOVED Requirements

### Requirement: 既有工程判定不因本功能自行改變

**Reason**: 本 change 啟用高程工程用途，原不改候選、確認與 results 的限定不再適用。
**Migration**: 以「高程工程用途須重驗關係與相關成果」及 `member-elevation-connections` 取代；其他輸入契約維持。

## ADDED Requirements

### Requirement: 高程工程用途須重驗關係與相關成果

系統 SHALL 將有效整數 mm 高程納入工程必要條件、候選、關聯、重複／重疊與工程確認簽章；同高程不保證可連接，不新增材料／組別配對限制或三維軸線。批次與個別修改 SHALL 重驗實際受影響關係、限制與確認，paired Beam assembly 亦同。組歷史、勾選與未提交草稿 MUST NOT 單獨使確認失效。

Main 高程 edit SHALL 接入有效相依分析及修改前成果 effects 確認，不一律保留結果或清全案。取消／無效／stale／no-op SHALL 保留全部正式狀態。純高程修改 SHALL 保留 DXF source 與 XY binding；cache／Solver effects SHALL 只在接受且有 committed 成果 effects 時沿前置政策發生。輸出 SHALL 使用共同結果狀態投影呈現歷史高程未驗證狀態，不改材料或搜尋政策。

跨組說明 SHALL 反映已提供高程必要條件；不同高程不再彼此造成工程 duplicate／overlap／competition，相同高程仍依原規則檢查。MUST NOT 繼續宣稱未提供高程隔離，或宣稱填高程必然合法。仍適用問題的 identity／severity／blocking SHALL 維持，過時問題 SHALL 依當前事實重建，不以 UI 隱藏取代重驗。

#### Scenario: 修改高程重驗關係
- **WHEN** 批次或個別高程修改使既有工程關係失效
- **THEN** SHALL 重驗確認、撤銷失效效果；Main 保留指定 IDs，成果 effects 在採用前依實際範圍確認

#### Scenario: 跨組說明跟隨當前事實
- **WHEN** 兩組圍令已設定不同高程但平面重疊
- **THEN** SHALL 保留來源、不顯示僅由跨高程造成的工程競爭；同高程競爭仍依原規則，不依組別選 winner
