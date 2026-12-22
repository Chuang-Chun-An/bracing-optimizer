# 托梁與角撐的設定身分及跨區關聯

## 閱讀導航

- **P0 現在必讀（3 項）**：「輔助構件必須保有唯一設定身分」「托梁必須獨立設定並顯示跨區關聯」「既有輔助條件不得被設定清冊偽造或覆蓋」。
- **P1 實作前閱讀**：Project 交接／保存讀「設定身分必須完整交接並與來源重建一致」與 [design.md](../../changes/archive/2026-11-07-unify-design-zones-forms-and-elevations/design.md) D3／D6。
- **P2 需要時再讀**：舊案讀 [相容規格](../project-schema-compatibility/spec.md)；可先跳過托梁幾何辨識演算法、完整幾何建模及新 Solver，這些不在本案。
- **分類**：設定身分／介面為 Product／資料契約；既有幾何與同高程資格保持 Engineering Hard Constraint，不引入新搜尋政策。

## Purpose

讓托梁與角撐在完成 DXF 匯入後仍有可持久化且不依賴顯示編號的設定身分，支援獨立托梁及分區角撐的材料／高程維護，並以既有工程關聯顯示跨區服務範圍。避免重複建立同一實體、錯把來源輔助長度當成構件，以及開啟 completed Review 才能改設定。

## Requirements

### Requirement: 輔助構件必須保有唯一設定身分

新模式 SHALL 為正式辨識並可安全交接的 Beam／CornerBrace 保存唯一且帶角色的 Project 設定身分、可驗證來源對應及既有必要幾何來源。身分 SHALL 與清單顯示代號分開，能在 Main 列出並與當前 Project 關聯對映。角撐 SHALL 直接加入唯一分區，取得角撐型式材料及區高程；托梁 SHALL 不加入一般分區，保留單一記錄並獨立指定托梁型式與高程。同一實體服務多支支撐／多區時 MUST NOT 複製幾何、設定記錄、來源或採購數量。

此清冊 SHALL 僅支援設定與既有衍生關係，不新增托梁／角撐幾何編輯頁、配置成果或 Solver。沒有可靠來源的舊 station／角撐長度 MUST NOT 反推成實體構件。無可持久來源或 identity 碰撞 SHALL 依既有來源保護標待處理，不能藉新 ID 偽造成功交接。

#### Scenario: 一托梁服務兩區
- **WHEN** 同一正式 Beam 與 A、B 區支撐有既有合格關聯
- **THEN** Project SHALL 只保存一支托梁、一份材料／高程設定及原有可追溯來源，不因兩區產生兩筆實體

#### Scenario: 角撐歸區與舊 scalar
- **WHEN** 有正式 CornerBrace 可加入 A 區，另一舊支撐只有非空角撐長度
- **THEN** 前者 SHALL 依 A 區角撐槽解析；後者保留原數值且不生成沒有來源的角撐清冊記錄

### Requirement: 托梁必須獨立設定並顯示跨區關聯

共用設定視窗 SHALL 提供托梁頁，以唯一托梁列編輯對應型式及中心高程，顯示既有實際關聯支撐的 ID、分區及高程，並顯示有證據的 Brace 接觸及其分區。關聯清單 SHALL 是既有關聯的唯讀投影，不提供手動選一組服務分區清單或依分區／相同高程自動連接。無關聯者顯示原因，不猜最近對象。既有無有效關係但可定位的來源 contribution／人工指定 SHALL 可顯示為待處理，與有效接觸區分；不能藏起來造成失配無法定位。

托梁與關聯對象 SHALL 依既有整數 mm 同高程及幾何規則成立，不能用相同分區代替驗證，亦不能用不同分區拒絕原本合法接觸。分區或托梁改高程後 SHALL 定位 Beam、相關支撐／斜撐、分區與兩側高程，不自動改另一區、拉動托梁、挑任一區覆寫或複製托梁。一般共用圍令仍由唯一歸屬區設定，不套托梁的獨立設定例外。

設定視窗中的關聯預覽 SHALL 依目前草稿計算，並只在托梁頁顯示時更新。開啟視窗，或在其他頁籤移動構件、修改分區、型式或高程時，MUST NOT 觸發關聯重算。切到托梁頁時，若草稿設定與上次計算時不同或尚未計算，SHALL 重算一次再顯示，MUST NOT 把舊設定的關聯當成目前結果；設定相同時 SHALL 重用既有結果。更新時機 MUST NOT 改變關聯內容、草稿、送出內容或套用後的正式結果。此時機為 Presentation 行為。

#### Scenario: 同高程跨區且不同方向
- **WHEN** A、B 區支撐方向不同、都為 -3.500，Beam1 同高程且原幾何資格成立
- **THEN** SHALL 顯示兩區的實際支撐關聯，分區各自求解，不因跨區拒絕托梁或跨區協調 Jack

#### Scenario: 改一區後定位失配
- **WHEN** A 改為 -3.700、B／Beam1 留 -3.500
- **THEN** SHALL 顯示 A 相關關聯失配及具體 IDs／高程，保留 B 與 Beam1 值及單一身分，不把 A 關聯仍顯示有效

#### Scenario: Brace-only 托梁
- **WHEN** 托梁只有既有合法 Brace contact，沒有 Strut crossing
- **THEN** SHALL 如實顯示斜撐關聯，不製造支撐 station、AssociatedBeamIDs 或 Solver 限制

#### Scenario: 在分區頁移動構件
- **WHEN** 使用者在分區頁連續左右移動構件，且未切到托梁頁
- **THEN** SHALL 立即更新左右清單，MUST NOT 重算托梁關聯

#### Scenario: 開啟設定視窗
- **WHEN** 使用者開啟設計分區與型式視窗並停在分區頁
- **THEN** MUST NOT 因關聯預覽重算構件連接

#### Scenario: 切到托梁頁
- **WHEN** 使用者改變多項分區設定後切到托梁頁
- **THEN** SHALL 只依最新草稿重算一次，並顯示與逐次重算相同的關聯

#### Scenario: 沒有變更時重複切換
- **WHEN** 托梁頁已算出關聯，使用者切到其他頁且未修改設定，再切回托梁頁
- **THEN** SHALL 顯示原關聯，MUST NOT 重算

#### Scenario: 在托梁頁修改高程
- **WHEN** 使用者在托梁頁修改托梁的中心高程
- **THEN** SHALL 依新高程更新關聯

#### Scenario: 關聯預覽無法計算
- **WHEN** 切到托梁頁時關聯計算回報錯誤
- **THEN** SHALL 顯示錯誤並保留草稿，MUST NOT 顯示成功或舊的關聯；再次切換時 SHALL 重試

### Requirement: 既有輔助條件不得被設定清冊偽造或覆蓋

可追溯托梁／角撐來源 SHALL 使用當前已採用設定高程重建原有 contribution，不從 completed Review 或固定舊高程繼續發布過時限制。幾何、station、paired Beam qualification、host／target 及選擇規則 SHALL 沿既有純工程邏輯；設定型式材料不改圖面來源幾何或擅自新增材料尺寸影響。既有無來源人工 BeamPositions／角撐長度 SHALL 沿原 scalar 語意保留，人工取代來源的規則維持，不能因缺輔助清冊新加 unknown source blocker。

托梁 Brace contact SHALL 只參與原連接 truth，不成為 Strut crossing；無法建立有效 contribution 時 SHALL 保留可追溯原因及來源，不能捏造限制以通過驗證。同一來源被多 host 引用時 SHALL 仍以同一設定身分解析。

#### Scenario: Main 改托梁高程
- **WHEN** Beam1 高程改變使一筆原自動 station 不再同高程
- **THEN** SHALL 用新值重建相關來源效果、保留待處理原因並標結果 pending，不改其他人工 station 或繼續使用原有效判定

#### Scenario: 舊人工 scalar 原樣保存
- **WHEN** 第三版 Project 有 BeamPositions 但沒有可靠來源記錄
- **THEN** SHALL 不新增托梁實體／高程 gate，保留原值及原驗證語意；仍須滿足正式三類構件的工程 gate

### Requirement: 設定身分必須完整交接並與來源重建一致

Review Pause／Save／Resume SHALL 以既有來源證據保存角色、身分與設定，完成匯入 SHALL 使用同次正式 mapping 建立 Project 輔助清冊及其全部引用。Project Save／Open SHALL 恢復設定及可追溯來源，不以幾何鄰近、顯示 ID、row 順序或同材料猜配。不存在／重複 ID、角色不符、非法來源引用或多解 SHALL 原子拒絕；已知來源失配維持待處理，不把舊設定給新同名構件。

Project 後續設定 SHALL 由 Project 擁有，completed DXF 歷史不可蓋回。附加／取代、來源排除／還原及正式 ID 改名／刪除 SHALL 同步必要 typed 引用並保留單一身分，沿既有來源資格及取消／失敗交易。若切割功能已成立，圍令引用使用其正式子構件身分，不用原 handle 合併子段；本案不實作切割或新雙圍令規則。

#### Scenario: 匯入與保存重開
- **WHEN** Review Beam1 的正式 Project ID 重新配置，保存後重開並在 Main 改其高程
- **THEN** SHALL 維持正確單一來源對應、相關支撐引用及新高程，不被舊 Review 同碼值覆蓋

#### Scenario: 壞引用或來源改變
- **WHEN** 載入的輔助清冊引用不存在來源，或 changed-content 不能唯一證明原身分
- **THEN** 前者 SHALL 整筆拒絕，後者按原恢復流程保留待處理，不依顯示 ID 自動移轉設定
