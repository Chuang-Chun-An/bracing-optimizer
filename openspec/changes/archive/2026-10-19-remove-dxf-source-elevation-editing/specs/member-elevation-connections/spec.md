# 來源高程入口移除與辨識保護修訂

## 閱讀導航

- **P0 現在必讀（1 項）**：「來源整合須保留高程隔離並取消來源拆分入口」，特別是取消來源拆分操作與保留既有資料的段落。
- **P1 實作前閱讀**：[proposal.md](../../proposal.md)「Out of Scope」；[design.md](../../design.md) D2～D4；操作 delta「個別修改只影響選定構件且入口符合階段」。
- **P2 需要時再讀**：圍令主規格的分類與跨組不合併、保存主規格的來源恢復；同高程工程檢核及 Solver 政策未修改，可先跳過。
- **分類**：移除來源操作屬 Product／Workflow 契約；有效高程的隔離與完全相等仍是既有 Engineering Hard Constraint；不新增 Solver Preference 或 Heuristic。

## REMOVED Requirements

### Requirement: 不同高程的來源與構件必須在合併前隔離

**Reason**: 此 requirement 同時包含有效高程隔離規則與「初次零值後仍可分開來源」操作承諾。本次撤銷後者，整段由下方新 requirement 明確取代；原工程隔離及來源保護條文完整保留。

**Migration**: 批次高程及目前構件個別欄位繼續使用；需要分開的圍令使用既有第一／第二層分類。既有保存來源高程與綁定繼續恢復，不需資料格式轉換。

## ADDED Requirements

### Requirement: 來源整合須保留高程隔離並取消來源拆分入口

任何會吸收、刪除、替代或合併獨立工程來源的辨識步驟 SHALL 在作用前使用有效高程隔離，包含 connected LINE merge、HATCH 等價 boundary suppression、outline／rail／centerline consolidation、候選去重與最終工程重複檢查。不同高程的獨立構件 SHALL 分別保留可追溯 identity，即使 XY 完全重合；MUST NOT 先合併再依代表構件高程篩選。未知高程的不同 identity MUST NOT 被猜成相同高程而合併。

既有 Waler 跨組不合併保護及 source／root／layer scope SHALL 繼續生效；高程相同不能授權跨組合併。合法新辨識中同高程、同原來源範圍的等價外框／中心線仍 SHALL 沿用既有去重，不把同一構件的 boundary evidence 製造成額外構件。尚未構成工程構件的任意圖元 MUST NOT 被造假為 member。

系統 MUST NOT 提供透過整合前來源個別高程命令，將初次整合結果拆成不同高程構件的操作。現行使用者可設定的辨識用途分組 SHALL 維持圍令第一層／第二層；其他構件類型 MUST NOT 因本次移除而新增層別或分組入口。不同 CAD 圖層名稱 MUST NOT 自動成為新的用途組別或數值高程，亦 MUST NOT 承諾僅靠圖層名稱不同就不會整合。

既有保存且可依原規則唯一恢復的獨立來源高程、來源綁定及已分離構件 SHALL 繼續恢復及參與隔離；入口移除 MUST NOT 清除、補零、合併或要求重新輸入原有效值。正常構件修改、批次明確覆蓋及既有失效／歧義處理 SHALL 維持原契約。系統 SHALL 保留來源追溯資料；只因開啟、保存或續作而遇到已取消的編輯入口 MUST NOT 變更工程資料或新增 dirty。

#### Scenario: 同組來源在不同高程完全重疊

- **WHEN** 同一角色／組別的兩個獨立可辨識來源已有可恢復的不同有效高程，重跑辨識
- **THEN** SHALL 保留兩支來源及各自高程，不因最後去重、早期 LINE 合併或 HATCH suppression 遺失其一

#### Scenario: 初次整合只對整合後構件設定高程

- **WHEN** 新辨識的同一斜撐外框與中心線具有相同有效高程，並符合原有等價整合規則
- **THEN** SHALL 保留單一構件及兩者來源追溯，使用者只能對整合後構件設定個別高程，MUST NOT 提供來源高程拆分入口

#### Scenario: 圍令跨組在相同高程仍分開

- **WHEN** 兩個獨立圍令來源分別分類為第一層與第二層，XY 重合且高程相同
- **THEN** SHALL 沿原規格分別保留，不跨組合併；仍適用的同高程重複／競爭問題 SHALL 照常回報，組別不豁免工程檢查

#### Scenario: 其他構件不新增圖層隔離保證

- **WHEN** 使用者將兩個不同 CAD 圖層都分類為斜撐
- **THEN** SHALL 沿現有斜撐辨識及去重規則處理，不新增斜撐第一／第二層選項，也不以本次 UI 移除改變原整合範圍

#### Scenario: 舊來源高程及已分離構件可續作

- **WHEN** 舊 paused Review 保存可唯一恢復且不同高程的獨立來源，或保存同一構件的外框／中心線 owner 綁定，使用者開啟、保存及續作
- **THEN** SHALL 按原規則恢復其值、綁定及構件身分，不要求已取消的來源設定操作，不因入口移除產生新構件或重新合併已分離構件
- **AND** 原有失配、碰撞及 requires_review SHALL 依既有契約處理，不以此相容性要求繞過
