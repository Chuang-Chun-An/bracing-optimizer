# support-required-joints 變更規格

## 閱讀導航

- **P0 現在必讀**：下方 Requirement 的整筆套用與草稿邊界。
- **P1 實作前閱讀**：全部對應情境；[design.md](../../design.md) D1～D5；engineering-member-draft-editing 全部 Requirements。
- **P2 需要時再讀**：主規格同名區段。可先跳過 Solver、DXF Review、匯出與另一案的錯誤顏色。
- **規則分類**：Workflow／Implementation Detail；工程數值與求解政策不變。

## MODIFIED Requirements

### Requirement: 主畫面每支支撐可設定三組斷點

主畫面 SHALL 在選取某支 Strut 後直接提供固定三欄「斷點1／2／3」，每欄兩列為「斷點位置 (mm)」及「該分區 Jack 在點以內／以外」；MUST NOT 只能在 Solver dialog 或成果 Editor 設定。未選支撐 SHALL 停用；選取切換 SHALL 載入正確支撐，不把其他支撐 draft 寫入本支。用途 SHALL 不限交維。

每個位置 SHALL 是從 own From 沿 From→To 起算的正整數 mm，正式 L 已知時 SHALL 滿足 0<r<L_nom。空位置 SHALL 表示該槽不啟用並停用其側別；runtime 清空位置 SHALL 原子清回空槽，其他槽位不移位。側別未選 SHALL 等於不限；有位置而不限 SHALL 仍要求精確材料接點。以內 SHALL 定義為 From 側，以外 SHALL 定義為 To 側，不增加另一個內側方向設定。

三組 SHALL 與同一筆 Strut 的全部工程草稿一起成對驗證後一次採用，保留槽位與 side 配對，不排序或壓縮 UI 槽位。每欄 SHALL 只收單一整數，MUST NOT 接受逗號清單；小數、bool、非數字、非正、啟用位置重複、未知 side 或超過三組 SHALL 拒絕整份 draft 並保留正式 row／result／cache／dirty。幾何未完整 MAY 保存 intrinsic 合法設定；有效 L 取得後求解／重算 SHALL 驗範圍，不刪設定或自動鏡射。

Main SHALL 移除獨立「套用斷點」按鈕，改由整筆構件「套用」提交；輸入、失焦、斷點欄位Enter MUST NOT 獨立採用。範圍驗證 SHALL 使用同次草稿的新有效長度，錯誤保留完整構件草稿；取消修改依整筆取消處理。

所有啟用位置與適用側別 SHALL 同時成立。每支 SHALL 自行設定；相鄰同側 MUST NOT 單因此警告或禁止求解，MUST NOT 自動分配奇偶交錯或增加交錯評分；既有相鄰 spacing 仍適用。

#### Scenario: 固定三組且不限仍須接點

- **WHEN** 使用者在主畫面替 S1 的槽1填4500、側別不選，槽2留白，槽3填10000並選以外
- **THEN** SHALL 保留三槽原位、槽1以any保存、槽2側別停用；4500及10000均須精確有接點，槽3另依其分區檢查側別
- **AND** S2 的設定 SHALL 不變，MUST NOT 把槽3移到槽2

#### Scenario: 不排序位置與側別

- **WHEN** 槽1為10000／outside，槽3為4500／inside
- **THEN** SHALL 保留原槽位配對；搜尋 MAY 推導按位置排序的條件，但 MUST NOT 把 side 配到另一個位置或回寫排序結果

#### Scenario: 不合法輸入原子拒絕

- **WHEN** 任一槽輸入4500,6000、小數、bool、零、負數、未知side，或兩個啟用槽位填相同位置
- **THEN** SHALL 指出槽位並拒絕整份 draft，其他已改欄位也 MUST NOT 部分提交

#### Scenario: 清空槽位

- **WHEN** 使用者清空原有4500／outside的槽位並按整筆套用
- **THEN** SHALL 將該槽原子改為空位置／any，其他槽位不移動、不被清除

#### Scenario: 主畫面切換支撐

- **WHEN** 未選支撐，或由 S1 切換到 S2
- **THEN** 未選時 SHALL 停用三組；有未套用草稿 SHALL 先完成整筆離開處理；選取後 SHALL 正確顯示該支保存的槽位，MUST NOT 將S1草稿套到S2

#### Scenario: 相鄰同側可自行指定

- **WHEN** 相鄰支撐都指定各自斷點以內，且各自及全域工程條件均成立
- **THEN** SHALL 允許求解及採用，不新增未交錯的warning／issue；原500 mm等規則仍 SHALL 檢查

#### Scenario: 長度變更後位置越界

- **WHEN** 已保存 r，而更新後有效 L 滿足 r>=L
- **THEN** 求解／人工重算 SHALL 回報支撐、槽位、r與L並拒絕採用；MUST NOT 刪除、round或改成L−r

#### Scenario: 座標與三槽同筆提交
- **WHEN** 使用者修改EndY及三槽，尚未按整筆套用
- **THEN** SHALL 全部保留為草稿，沒有獨立套用斷點入口；成功才一起採用，任一編輯錯誤不採用部分欄位

