# engineering-input-change-impact 變更規格

## 閱讀導航

- **P0 現在必讀**：下方 Requirement 的整筆套用與草稿邊界。
- **P1 實作前閱讀**：全部對應情境；[design.md](../../design.md) D1～D5；engineering-member-draft-editing 全部 Requirements。
- **P2 需要時再讀**：主規格同名區段。可先跳過 Solver、DXF Review、匯出與另一案的錯誤顏色。
- **規則分類**：Workflow／Implementation Detail；工程數值與求解政策不變。

## MODIFIED Requirements

### Requirement: 先驗證完整修改並識別無變更

系統 SHALL 在修改正式資料前，先解析並驗證本次完整工程資訊 draft，並以既有欄位正規化語意判斷 no-op。Main 一般工程欄位、中心高程、Jack 數量／完整目標及三槽必要斷點 SHALL 合成同一筆完整構件草稿，只有整筆「套用」才一次驗證及採用，不發布中間 row。最終跨欄驗證 SHALL 使用同份草稿，不依輸入順序與舊欄位比較後提交；斷點範圍 SHALL 以同次新幾何的既有 L_nom 判斷。失焦、Enter、選單、Jack 子設定完成及斷點輸入 MUST NOT 獨立提交。輸入失敗或 no-op MUST NOT 清除成果、修改 cache、dirty flag／reason、計算時間、DXF binding、Solver operation 資格或正式成果畫面，也 MUST NOT 顯示成果清除確認。編輯驗證 MUST NOT 另加求解前的方向、幾何、局部目標可達性 gate；既有可編輯／保存的暫時無效資料 SHALL 仍可修改。

雙路群組完整性與partner共同契約 MUST NOT 作為單筆編輯gate；允許逐筆解除群組及逐筆修改Jack設定等輸入，違反既有共同契約者由全案驗證／計算回報並阻擋。解除或修改一支時 SHALL 以修改前後既有shared closure處理原雙路成果effects，MUST NOT 自動修改另一支工程欄位。明確ID改名的已確認引用同步 SHALL 沿主規格「構件重新命名須原子轉移成果與全部已確認引用」保留，不受禁止隱含修改限制。

#### Scenario: 等價數值與未變設定
- **WHEN** 正規化後的座標值與舊值相同，且整筆含高程、Jack／必要斷點的設定均未改變
- **THEN** SHALL 視為 no-op，保留全部正式狀態且不顯示成果清除確認

#### Scenario: 完整設定中任一值不合法
- **WHEN** 必要斷點任一槽或 Jack 完整設定無法通過既有編輯驗證
- **THEN** SHALL 拒絕整次修改，不採用其餘有效欄位，不顯示成果清除確認

#### Scenario: 暫時無效分區
- **WHEN** 修改可通過既有欄位驗證，但造成求解時的方向／幾何 gate 不成立
- **THEN** SHALL 允許依本規格確認修改，不自動分區或改布局；相依整體檢核 SHALL 不再宣稱有效

#### Scenario: 完整最終設定一次套用
- **WHEN** 同時修改兩端圍令、座標、高程及斷點，最終草稿通過編輯驗證後按套用
- **THEN** SHALL 以整份差異推導成果影響並原子採用，取消則全部保留原正式值，不分欄清除成果

