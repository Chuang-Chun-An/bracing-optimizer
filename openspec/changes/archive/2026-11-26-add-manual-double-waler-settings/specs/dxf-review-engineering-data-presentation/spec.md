# Review 圍令群組顯示

## 閱讀導航

- **P0 現在必讀**：以下新增 Requirement，定義已配對卻顯示空白的修正。
- **P1 實作前閱讀**：[設定規格](../dxf-double-waler-settings/spec.md)「雙頁草稿」「清單與詳細資訊」；主規格的圍令直接連接摘要契約。
- **P2 需要時再讀**：診斷 catalog、角撐寬度與支撐斷點顯示，本次可先跳過。

## ADDED Requirements

### Requirement: 圍令工程資料須顯示當前設定的群組與配對狀態

DXF Review 工程資料的「雙圍令群組」SHALL 使用目前已提交 Review 設定及本次 Project 轉換共用的唯讀群組投影，不直接把單支預設空白當成結果。已設定自動或人工組的兩個可唯一解析成員 SHALL 顯示相同非空組號；同一 Review snapshot 的組號 SHALL 與實際匯入 rows 一致。既有 ID mapping／保留名稱情境 SHALL 使用相同轉換 context，不另由 UI 編組或解析 assembly 字串。

工程資料 SHALL 另顯示配對來源（自動／人工）、伙伴及目前狀態，區分「已設定」「待 Main 驗證／目前失效」與「未配對／自動已排除」。規格不一致造成待驗證時 SHALL 仍顯示已設定組號，不以驗證失敗清除設定。來源無法唯一解析或衝突而不可安全投影者 SHALL 明示待處理且不猜組號；自動排除、人工移除且沒有其他設定的構件 SHALL 顯示無群組，不沿用舊值。

狀態文字 SHALL 至少區分「已設定」「已設定但共同配置待驗證」「目前失效」「來源待確認」「未配對」「自動已排除」。active 與完整兩端綁定的 invalid_but_bound SHALL 均有群組；首次已含高程／長差／方向等 C 問題不隱藏意圖。unresolved_reference（含只剩一端）、changed-content requires_review 或 quarantine SHALL 不占用、不猜 G；配對設定／occupancy／origin 皆由同一 projection 取得，不從 authority 字串推論。

G 號 SHALL 僅為當前 snapshot 分配，排序變更可重排，不作永久 identity。移除人工設定後仍有 auto exclusion，SHALL 明示「自動配對目前已排除，可人工新增同組重建」。顯示設定群組 MUST NOT 暗示已具正式共同計算資格，亦不得為顯示而授予 own face／axis。

外層設定未套用時，主 Review 面板 SHALL 維持已提交值；套用成功後重新選取／刷新 SHALL 使用新投影。顯示、切換選取及詳細資訊 SHALL 不修改工程線、連接、材料、確認、revision、dirty 或 Project；MUST NOT 因繪製畫面執行 Solver、重新辨識或私自清除失效設定。

#### Scenario: 辨識已配對而規格尚未填寫

- **WHEN** 目前自動組包含 W9/W10，兩支來源可唯一解析且仍保留配對
- **THEN** 選任一支 SHALL 顯示相同非空雙圍令組號、來源自動與伙伴，不因單支 row 預設空字串顯示「—」

#### Scenario: 人工配對轉交 Project

- **WHEN** 人工設定兩支既有圍令並成功套用，再由同一 snapshot 正式匯入
- **THEN** 面板 SHALL 顯示來源人工，兩支組號與匯入 `SharedLayoutGroup` 一致，其他 rows 不被改組

#### Scenario: 草稿與提交顯示分離

- **WHEN** 草稿排除原配對但尚未套用，之後取消或成功套用
- **THEN** 套用前與取消後面板 SHALL 維持原組；成功套用後 SHALL 顯示無群組及自動已排除狀態，不殘留舊組號

#### Scenario: 材料不同不隱藏已設定組

- **WHEN** 已設定組因材料不同而目前不具共同求解資格
- **THEN** 面板 SHALL 保留組號、來源及伙伴，明示待驗證原因，不暗示已可求解

#### Scenario: 座標切換與重新編號不誤綁

- **WHEN** 來源身分不變但切換座標或重建後顯示 ID 改變
- **THEN** SHALL 從目前來源 mapping 重新投影伙伴與群組，不以顯示 ID 或 Treeview 順序搬移關係

#### Scenario: 新增較早排序組只重排 G

- **WHEN** 已有人工 A/B，再新增排序較前的 C/D，令原 G1 重排為 G2
- **THEN** 原人工意圖、占用、伙伴及排除決策 SHALL 仍綁 A/B 的 source pair，面板與同 snapshot 匯入 rows 顯示同一新組號，不把設定搬給 C/D

#### Scenario: 高程或方向不合但來源完整

- **WHEN** 人工設定來源與安全條件成立，但首次或後續有高程／方向／長差 C 問題
- **THEN** SHALL 顯示相同非空組號、設定存在及共同配置待驗證原因；其他原匯入及計算 gate 不變

#### Scenario: 來源不完整不顯示假伙伴

- **WHEN** 保存紀錄只有一端可解析、兩端均缺失、changed-content 尚待確認或 block quarantine
- **THEN** SHALL 顯示來源待確認／資料問題與保存來源定位，不猜組號、伙伴或目前占用
