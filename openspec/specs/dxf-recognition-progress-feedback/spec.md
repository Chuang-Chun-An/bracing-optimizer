# dxf-recognition-progress-feedback Specification

## 閱讀導航

- **P0 現在必讀**：「辨識期間必須回報固定十個粗階段」、「執行中畫面必須持續回應」及「完成或失敗必須結束執行中狀態」；這三項定義主要使用者體驗與生命週期。
- **P1 條件式閱讀**：「同一時間只能有一個完整辨識工作」；實作背景工作、關閉守衛或重複點擊時必讀。
- **P1 條件式閱讀**：「進度回饋不得改變辨識成果」；在 importer／workflow 加觀測點或調整既有測試時必讀。
- **P2 可先跳過**：各角色的幾何辨識、工程關聯、材料、高程、Solver 與 persistence specs；本 capability 不修改其規則。

## Purpose

本 capability 定義 DXF Review 執行完整圖層辨識時可見且不誤導的粗階段進度，讓使用者知道目前工作與程式仍在運作，同時保持既有辨識結果、交易及保存行為不變。

## Requirements

### Requirement: 辨識期間必須回報固定十個粗階段

每次由 DXF Review 啟動的完整辨識 SHALL 依下列順序回報 10 個粗階段，階段編號 MUST 為 `1` 至 `10`，總數 MUST 固定為 `10`：

1. 準備來源與圖層
2. 辨識圍令
3. 辨識支撐
4. 辨識斜撐
5. 辨識角撐
6. 辨識中間柱
7. 辨識托梁
8. 建立工程關聯
9. 驗證辨識結果
10. 建立檢核畫面

DXF Review 的執行中狀態 SHALL 顯示目前階段為 `辨識中（n/10）｜階段名稱` 或資訊等價的繁體中文文字。處理角色圖層時，若目前有明確圖層，狀態 SHALL 一併顯示該圖層原始名稱；同一角色有多個圖層時 SHALL 隨目前處理圖層更新。沒有適用圖層的角色階段仍 SHALL 保留其階段位置，但 MUST NOT 虛構圖層名稱。

`n/10` SHALL 只表示目前流程位置，MUST NOT 被標示或呈現為已耗用時間比例、預估完成比例或剩餘時間。快速階段 MAY 在下一次畫面刷新前被較新的階段取代，不要求每一階段停留固定時間。

此 Requirement 屬 Implementation Detail 與 Presentation 行為，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 一般完整辨識依序回報階段

- **WHEN** 使用者從 DXF Review 啟動一次完整辨識
- **THEN** 系統 SHALL 以遞增順序回報上述 `1/10` 至 `10/10` 階段，且 MUST NOT 倒退、重排或把角色內部候選數量當成新的頂層階段

#### Scenario: 同角色有多個圖層

- **WHEN** 目前角色包含兩個以上被選用的圖層
- **THEN** 系統 SHALL 維持同一 `n/10` 階段，並以各圖層原始名稱更新目前處理細節，MUST NOT 因圖層數增加總階段數

#### Scenario: 角色沒有適用圖層

- **WHEN** 某角色在本次分類中沒有被選用的圖層
- **THEN** 系統 SHALL 仍保持固定十階段順序並可迅速前進，且 MUST NOT 顯示上一角色的圖層名稱或虛構目前圖層

#### Scenario: 階段位置不宣稱時間百分比

- **WHEN** 辨識長時間停留在 `辨識角撐` 階段
- **THEN** 畫面 SHALL 持續顯示該階段與已耗時，MUST NOT 將 `5/10` 顯示為 `50%`、推算剩餘時間或假設其他五階段與其等時

### Requirement: 執行中畫面必須持續回應

完整辨識執行期間，DXF Review 視窗 SHALL 保持可重新繪製，並 SHALL 顯示持續活動的不定進度提示與自本次辨識開始計算的已耗時。即使目前階段沒有新的進度事件，已耗時 SHALL 以秒為單位持續增加；顯示 MUST NOT 依來源數、圖層數或階段編號推導完成百分比。

進度顯示 SHALL 只讀取本次辨識的執行狀態；刷新畫面、更新 elapsed time 或動畫 MUST NOT 讀取、修改或提前發布尚未完成的辨識結果。

#### Scenario: 慢速角撐辨識仍顯示活動

- **WHEN** `辨識角撐` 超過一秒沒有進入下一個階段
- **THEN** 視窗 SHALL 仍可重繪，不定進度提示 SHALL 維持活動，且已耗時 SHALL 繼續增加

#### Scenario: 進度刷新不發布部分成果

- **WHEN** UI 在背景辨識尚未完成時刷新階段或已耗時
- **THEN** 系統 MUST NOT 將 worker 的部分候選、部分關聯或暫存 result 顯示成目前正式 Review result

### Requirement: 同一時間只能有一個完整辨識工作

同一個 DXF Review session 同一時間 MUST 最多只有一個完整辨識工作。辨識執行期間，系統 SHALL 停用會再次啟動辨識、變更辨識輸入、套用結果、暫停或關閉該 Review 的操作；本 capability MUST NOT 將關閉或暫停轉譯為取消 worker。使用者嘗試由視窗關閉入口離開時，系統 SHALL 保持視窗與目前工作，並提供需等待辨識完成的可見提示。

#### Scenario: 執行中重複啟動

- **WHEN** 同一 session 的辨識尚未完成而再次觸發辨識入口
- **THEN** 系統 SHALL 拒絕建立第二個 worker，保留原工作及其進度，不重設開始時間

#### Scenario: 執行中嘗試關閉

- **WHEN** 使用者在辨識執行中嘗試暫停、取消或關閉 DXF Review
- **THEN** 系統 SHALL 不關閉視窗、不取消辨識、不提交部分成果，並提示等待目前辨識完成

### Requirement: 完成或失敗必須結束執行中狀態

辨識成功時，系統 SHALL 在 UI 主執行環境建立並刷新完整檢核畫面，停止不定進度提示與 elapsed timer，再沿用既有成功狀態、按鈕守衛及確認失效提示。辨識失敗時，系統 SHALL 停止所有執行中提示，沿用既有 error classification、錯誤訊息與 workflow 失敗語意，且 MUST NOT 安裝 worker 的部分結果。

成功、失敗或視窗生命週期已失效後到達的舊進度事件 MUST NOT 覆寫較新的穩定狀態、另一輪辨識狀態或錯誤訊息。UI 已不存在時，事件 SHALL 被安全忽略，不得因此產生新的使用者錯誤或修改 workflow state。

#### Scenario: 辨識成功

- **WHEN** 背景辨識成功回傳完整結果
- **THEN** 系統 SHALL 進入 `10/10` 建立檢核畫面、完成既有完整刷新，停止進度動畫與計時，並依目前完整結果恢復合法操作狀態

#### Scenario: 辨識失敗

- **WHEN** 背景辨識拋出既有 `DXFImportError` 或未預期錯誤
- **THEN** 系統 SHALL 停止進度動畫與計時、沿用既有錯誤呈現及 workflow 失敗結果，且 MUST NOT 顯示 `10/10` 為成功完成

#### Scenario: 舊事件晚到

- **WHEN** 已完成或失敗的 run 仍有較早排入的進度事件晚於 terminal event 被讀取
- **THEN** 系統 SHALL 依本次 run identity 與 terminal state 忽略該事件，不覆寫目前穩定狀態

### Requirement: 進度回饋不得改變辨識成果

加入或不加入進度觀測時，對相同 DXF、圖層分類、工程設定、人工決策與其他有效輸入，系統 SHALL 產生與既有同步 workflow 等價的辨識結果、診斷、Review items、confirmation invalidation、revision 變更及失敗語意。進度回報 MUST NOT 改變角色順序、候選生成、候選數量、合法性、工程關聯、驗證、randomness、資料保存或完成匯入結果。

進度事件與已耗時 SHALL 為 session-only transient state，MUST NOT 寫入 Project、Review state、DXF result、匯出資料或 Solver input。

#### Scenario: 有無進度觀測的成功結果等價

- **WHEN** 相同有效輸入分別透過無進度觀測的 workflow 與有進度回饋的完整辨識執行
- **THEN** 兩者的正式辨識結果、診斷、Review state 與 revision 語意 SHALL 等價，差異只限 transient 進度事件與畫面文字

#### Scenario: 進度不進入保存資料

- **WHEN** 辨識完成後暫停、保存或輸出既有資料
- **THEN** payload MUST NOT 新增階段、已耗時、run identity、worker 狀態或進度顯示欄位
