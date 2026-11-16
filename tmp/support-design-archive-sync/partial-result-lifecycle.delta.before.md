# 設計設定下的保留成果

## 閱讀導航

- **P0 現在必讀（2 項）**：「所有畫面及輸出使用同一成果狀態」「設計分區變更必須保留每個方案的身分與布局」。
- **P1 實作前閱讀**：「材料同步不得偽造重新計算結論」及 ../../design.md D4～D6；主規格的 snapshot、cache、時間政策維持。
- **P2 需要時再讀**：同 change 的保存 delta；可先跳過新輸出設計、首次單支入口及搜尋政策。

## MODIFIED Requirements

### Requirement: 所有畫面及輸出使用同一成果狀態

成果樹、逐支詳細資訊、diagnostics、材料摘要、主／獨立預覽及 Excel／DXF／圖片輸出 SHALL 從正式成果與同一生命週期狀態投影。清除方案 MUST NOT 殘留於可見性、人工 Editor、材料或預覽。保留方案的單支 verdict SHALL 沿用原值；唯有效 v1 Project 已接受的型式／分區材料同步 SHALL 依新規格更新材料問題及相應 verdict，保留其他問題，不沿用錯誤舊合法判定。legacy 材料編輯仍依原清除 policy，不因本條新增保留資格。整體失效與逐支不合法 SHALL 分開，既有唯一可見方案及 invalid 匯出規則維持；整體失效不新增阻擋或把每支標紅。

#### Scenario: 保留的人工布局可輸出
- **WHEN** 分區只剩未受影響的可見人工布局
- **THEN** SHALL 按現有可見性產生材料及輸出，個別合法性不被整體失效覆寫；使用者在成果範圍資訊可辨認部分狀態

#### Scenario: 舊 diagnostics 與距離
- **WHEN** 原完整分區評估不再適用
- **THEN** SHALL 不把原最小距離、總分、完整 comparison evidence 或搜尋穩定訊息當成目前結果；如查看舊資料，SHALL 標成修改前歷史評估

#### Scenario: 新材料不符同步所有現有投影
- **WHEN** 甲改乙後保留的 S1 使用乙規格沒有的料長
- **THEN** 成果樹、詳細資訊與既有合法性輸出 SHALL 呈現同一材料問題，材料摘要使用乙；不得有一處顯示甲或合法、一處顯示乙或不合法

## ADDED Requirements

### Requirement: 設計分區變更必須保留每個方案的身分與布局

有效 v1 Project 的純分區改名 SHALL 在同一交易轉移全部已確認正式分區引用，保留 layout、score、來源、可見性、時間及 applicability；歷史診斷不全文替換。v1 分區改派／移出 SHALL 保留每個受影響方案，歸屬目前分區或未分區保留成果，撤銷原、新分區相依判定，不補方案或重接部分相鄰關係。多個容器不得任取第一個、覆寫同支方案或混合雙路來源。legacy 自由 Zoning 修改仍沿既有主規格處理，不要求新清冊或把純文字改名當成已確認的穩定型式／分區身分。

暫時雙路跨區 SHALL 保留原共同排列及各 lane 來源，以可追溯同一次保存方案的關聯呈現目前分區歸屬；整體判定不得聲稱有效，驗證 SHALL 回報跨區並阻擋計算。使用者明確修回同區後 SHALL 保留各原方案身分，不自動選一組或重算。不能建立無歧義歸屬或出現結構衝突時 SHALL 整筆拒絕 staging 並列原因，不部分採用、不以刪布局消除衝突。

#### Scenario: 純改名保留多個成果
- **WHEN** A 區改名 A1，成員與有效材料未變，該區有多個自動及人工成果
- **THEN** SHALL 一次更新所有正式引用及顯示，保留原判定與各方案，不把改名當移區或重新採用

#### Scenario: 移入已有同支成果的容器
- **WHEN** 改派影響多個來源，目標分區已有 S1 的另一保存方案
- **THEN** SHALL 保留各來源的獨立容器／身分及可見性，不覆寫、不任選一筆、不合併成混合方案

#### Scenario: 已有成果的雙路暫時跨區
- **WHEN** G1 的 S1、S2 原有共同排列，使用者只將 S1 從 A 區移 B 區
- **THEN** SHALL 保留兩 lane 的排列與同來源關聯，正確顯示目前分區及跨區問題，不自動移 S2、不刪任一 lane、不宣稱可計算

### Requirement: 材料同步不得偽造重新計算結論

本條材料同步僅適用有效 v1 Project，SHALL 只更新規格、材料相容性與成果狀態，不搜尋、不更新時間或來源。原 score／breakdown／diagnostics 可作歷史值，但有效材料變動後撤銷相依最佳化結論並明示未重算；材料問題更新個別 verdict 及相依整區狀態，修復後不清除其他問題或復活舊搜尋宣稱。legacy 仍按原材料變更清除政策。

兩入口的 DXF 寬度比較本身 SHALL 只提供黃色提醒，不更新成果 verdict、分數、來源、時間、cache 或 snapshot；Main 無可靠來源時顯示無法比較。Review 子視窗確定不碰 Project 成果；Main 確定只以 Project 設定交易依實際 effects 更新成果，不同步 Review。僅完成匯入有一次性明確交接，不把共享畫面誤當共享 state。

有 committed 成果狀態 effects 且修改已接受時 SHALL 沿主規格使全部 Solver snapshots stale、合作取消並清兩類 cache，防止舊候選回寫；沒有成果 effects 的修改 SHALL 維持既有模態序列化，不以本功能新增選擇性取消或 cache broker。空白材料備援及新計算的 cache key／clone 政策 SHALL 沿既有實際料長與設定語意。

#### Scenario: 修復料長後不假裝重新最佳化
- **WHEN** 原布局 3000 mm 因乙規格不可用而不合法，之後換到含 3000 mm 的丙規格
- **THEN** SHALL 更新材料及移除該材料問題，保留其他問題、布局、來源及時間，仍不宣稱已對丙完成搜尋

#### Scenario: 舊 worker 晚到
- **WHEN** 材料變更已使成果狀態及 Solver snapshot 失效，舊 worker 回傳甲規格候選
- **THEN** SHALL 拒絕其成果、時間、來源及 cache 回寫，不將已改乙的正式設定改回甲
