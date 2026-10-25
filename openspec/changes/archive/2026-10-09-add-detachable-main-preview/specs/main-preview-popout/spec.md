# main-preview-popout Specification Delta

## 閱讀導航

- **必讀**：「主畫面必須提供另開預覽入口」、「獨立預覽必須呈現目前正式內容」與「獨立視窗必須採單一非模態生命週期」；定義本功能的主要驗收行為。
- **必讀**：「兩個預覽的選取必須同步、視野必須獨立」；選取是共用 UI projection，viewport 則是各視窗自己的 Presentation state。
- **條件式閱讀**：「關閉與建立失敗不得影響正式狀態」；處理視窗銷毀、主視窗結束或建立失敗時必讀。
- **可先跳過**：DXF Review preview、Project persistence、圖片匯出格式、Domain 與 Solver requirements；本 capability 不修改這些行為。

## Purpose

讓使用者能從主畫面將工程配置預覽開啟為可調整大小的獨立視窗，以更大的顯示空間查看目前配置，同時維持主畫面既有操作及 Project／Solver 正式狀態不變。

## ADDED Requirements

### Requirement: 主畫面必須提供另開預覽入口

主畫面 Preview navigation toolbar SHALL 提供清楚可辨識的「另開視窗」操作。該入口 MUST 在主畫面預覽可用時可操作，且不得取代、隱藏或改變既有「全圖」與「儲存」操作。

#### Scenario: 從主畫面開啟大圖預覽

- **WHEN** 使用者在主畫面預覽工具列執行「另開視窗」
- **THEN** 系統 SHALL 開啟可調整大小的獨立預覽視窗
- **AND** 主畫面及其內嵌預覽 SHALL 保持可見且可繼續操作

#### Scenario: 小尺寸主視窗仍保留入口

- **WHEN** 主視窗使用專案支援的最小顯示尺寸
- **THEN** Preview navigation toolbar SHALL 仍可讓使用者操作「全圖」、「儲存」與「另開視窗」

### Requirement: 獨立預覽必須呈現目前正式內容

獨立預覽 SHALL 從與主畫面相同的目前 `ProjectDataModel`、`ProjectResultModel`、結果可見狀態及 Presentation selection 建立畫面，MUST NOT 保存或推導第二份工程資料、Solver 結果或合法性規則。第一次開啟時，獨立預覽 SHALL 顯示當下主畫面的可見配置與選取，並以主畫面當下 viewport 作為初始參考。若 embedded 與 popout 的 canvas aspect ratio 不同，popout MUST 依自己的顯示比例擴展初始 viewport，使其至少涵蓋 embedded 開啟當下原本可見的完整工程範圍；兩者的 xlim／ylim 不要求逐值相等，且開啟 popout MUST NOT改變 embedded viewport、home limits、倍率或 navigation history。

獨立視窗開啟期間，任何原本會重畫主畫面預覽的已完成 UI projection SHALL 也刷新獨立預覽。每次正式內容 render 都 MUST 依該次最新 rendering content 及各 surface 自己的 canvas aspect ratio 重新計算該 surface 的新 home limits。`preserve_view=True` 時，每個 active surface MUST 分別 capture 並恢復自己的 current viewport，但其 home limits 仍更新為此次最新內容的計算結果；不得由另一個 surface 提供或覆寫 limits。`preserve_view=False` 時，每個 active surface MUST 把 current viewport 設為該組新 home limits，MUST NOT把刷新前保存的舊 home limits 當成新內容的完整圖面。不同 aspect ratio 的 surfaces MAY 具有不同 xlim／ylim，只要各自完整涵蓋最新 rendering content。

#### Scenario: 開啟時顯示目前配置

- **WHEN** 主畫面已有工程構件、可見 Solver 結果或已選取構件，且使用者開啟獨立預覽
- **THEN** 獨立預覽 SHALL 顯示相同的可見工程內容與選取高亮
- **AND** 獨立預覽的初始 viewport SHALL 在自己的 canvas aspect ratio 下至少涵蓋主畫面開啟當下可見的完整工程範圍
- **AND** 兩個 viewport 的 xlim／ylim 不要求逐值相等
- **AND** 主畫面 viewport、home limits、倍率及 navigation history MUST維持不變

#### Scenario: 正式內容變更後同步刷新

- **WHEN** 獨立預覽開啟期間，Project input、committed result 或結果可見狀態成功變更，且既有流程完成預覽重畫
- **THEN** 主畫面與獨立預覽 SHALL 都顯示變更後的內容
- **AND** 系統 MUST NOT要求使用者關閉並重開獨立視窗才能看到更新

#### Scenario: 保留視野的重畫

- **WHEN** 既有流程以保留 viewport 的語意刷新預覽
- **THEN** 主畫面與獨立預覽 SHALL 分別 capture 並恢復各自刷新前的 current viewport
- **AND** 一個預覽的 viewport MUST NOT覆寫另一個預覽的 viewport

#### Scenario: 最新內容超出舊範圍時完整重畫

- **WHEN** 正式內容新增一個超出舊 home limits 的構件，且既有流程以 `preserve_view=False` 的語意刷新預覽
- **THEN** 主畫面與獨立預覽 SHALL 分別依最新 rendering content 與自己的 canvas aspect ratio 計算新的 home limits
- **AND** 兩個 surface SHALL 各自套用自己的新 home limits 並顯示包含新增構件的完整圖面
- **AND** 系統 MUST NOT沿用刷新前的舊 home limits
- **AND** 兩個 surface 的 xlim／ylim MAY因 canvas aspect ratio 不同而不完全相等

### Requirement: 獨立視窗必須採單一非模態生命週期

獨立預覽 SHALL 為非模態視窗，同一個主畫面 instance 同時間 MUST 最多只有一個有效的獨立預覽視窗。當視窗已存在但被遮蔽、最小化或失去焦點時，再次執行「另開視窗」 SHALL 顯示、提升並聚焦既有視窗，MUST NOT建立第二個實例。使用者關閉獨立視窗後 SHALL 可再次建立新的獨立預覽。

#### Scenario: 獨立預覽不阻擋主畫面

- **WHEN** 獨立預覽已開啟
- **THEN** 使用者 SHALL 仍能操作主畫面的頁籤、表格與既有命令

#### Scenario: 重複開啟叫回既有視窗

- **WHEN** 獨立預覽已存在，使用者再次執行「另開視窗」
- **THEN** 系統 SHALL 顯示、提升並聚焦既有獨立預覽
- **AND** MUST NOT建立第二個獨立預覽視窗

#### Scenario: 關閉後重新開啟

- **WHEN** 使用者關閉獨立預覽後再次執行「另開視窗」
- **THEN** 系統 SHALL 建立新的獨立預覽視窗
- **AND** 新視窗 SHALL 依再次開啟時的目前正式內容與主畫面 viewport 初始化

### Requirement: 兩個預覽的選取必須同步、視野必須獨立

目前構件 selection SHALL 是 `SupportInputApp` 共用的 Presentation projection，不是任一 Matplotlib artist、surface-local index 或新的工程 identity。在 embedded preview、popout preview、table 或其他既有入口選取或清除構件時，所有 active surfaces 及既有表格／明細同步 SHALL 反映相同 selection highlight。

單純 selection 同步 MUST NOT觸發 reset-view 語意，MUST NOT改變任何 surface 的 current viewport、home limits、zoom 倍率或 toolbar navigation history，且 MUST NOT透過 `update_preview(preserve_view=False)` 處理。若實作因 artist lifecycle 必須重畫 surface，該次重畫 MUST 完整保留該 surface 原有的 current viewport、home limits、倍率及 navigation state。兩個預覽的平移、滾輪縮放、全圖 navigation stack、互動中的暫時 artist visibility 與延遲重畫計時器 MUST 各自保存，不得以一個視窗的互動狀態覆寫或結束另一個視窗的互動。

獨立預覽 SHALL 提供主畫面既有的左鍵選取、中鍵平移、滾輪縮放、全圖與圖片儲存能力；獨立視窗中的圖片儲存 SHALL 沿用既有完整配置圖匯出語意。

#### Scenario: 從 embedded preview 改變 selection 不改變視野

- **WHEN** 使用者在 embedded preview 選取或清除可選工程構件
- **THEN** embedded 與 popout preview SHALL 顯示相同 selection highlight，且既有表格／明細 SHALL 同步相同 selection
- **AND** 兩個 preview 各自的 current viewport、home limits、倍率與 toolbar navigation history MUST維持不變

#### Scenario: 從獨立預覽選取構件不改變視野

- **WHEN** 使用者在獨立預覽以左鍵選取可選工程構件
- **THEN** 獨立預覽與主畫面預覽 SHALL 高亮相同構件
- **AND** 既有表格或明細 selection 同步 SHALL 如同從主畫面預覽選取時運作
- **AND** 兩個 preview 各自的 current viewport、home limits、倍率與 toolbar navigation history MUST維持不變

#### Scenario: 從 table 改變 selection 不改變視野

- **WHEN** 使用者在 table 或其他既有非 preview 入口改變目前構件 selection
- **THEN** embedded 與已開啟的 popout preview SHALL 顯示同一構件的 selection highlight
- **AND** 兩個 preview 各自的 current viewport、home limits、倍率與 toolbar navigation history MUST維持不變

#### Scenario: 只操作一個預覽的視野

- **WHEN** 使用者在其中一個預覽執行平移、滾輪縮放或全圖
- **THEN** 該預覽 SHALL 更新自己的 viewport 與倍率顯示
- **AND** 另一個預覽的 viewport 與倍率 MUST 維持不變

#### Scenario: 從獨立預覽儲存圖片

- **WHEN** 使用者在獨立預覽執行「儲存」並完成既有匯出選擇
- **THEN** 系統 SHALL 依既有完整配置圖匯出語意輸出圖片
- **AND** 匯出 MUST NOT永久改變任一預覽的 viewport 或正式 Project 狀態

### Requirement: 關閉與建立失敗不得影響正式狀態

關閉獨立預覽、關閉主畫面或獨立視窗建立／初次繪製失敗時，系統 MUST 安全清除該獨立視窗的 event connection、延遲 callback、navigation state 與 widget reference。這些生命週期事件 MUST NOT修改 Project input、committed results、result visibility、dirty state、儲存路徑或主畫面 viewport。

若獨立視窗建立或初次繪製失敗，系統 SHALL 回報可理解的錯誤並保持主畫面可操作；之後再次執行「另開視窗」 SHALL 可重新嘗試。

若主畫面預覽已成功刷新，但已開啟的獨立預覽在後續同步刷新時失敗，系統 SHALL 回報錯誤並關閉、清理該獨立預覽；主畫面成功完成的 projection 與正式狀態 MUST 保留，且 MUST NOT僅因輔助視窗失敗而把主畫面標記為 stale。

同一次 popout 建立或刷新 failure lifecycle SHALL 最多顯示一次錯誤。surface 進入 cleanup 後，任何 late Tk callback、Matplotlib callback、resize event 或 delayed redraw MUST NOT再次進入 renderer、重複清理或重複顯示錯誤；cleanup 完成後，使用者 SHALL 仍可建立新的 popout。

#### Scenario: 使用者關閉獨立預覽

- **WHEN** 使用者以視窗關閉命令關閉獨立預覽
- **THEN** 系統 SHALL 釋放該視窗的 Presentation-only 資源
- **AND** 正式 Project／Result state、dirty state 與主畫面 viewport MUST維持不變

#### Scenario: 獨立預覽建立失敗

- **WHEN** 系統無法建立或完成獨立預覽的初次繪製
- **THEN** 系統 SHALL 顯示錯誤並清除不完整的獨立視窗狀態
- **AND** 主畫面 SHALL 保持可操作
- **AND** 使用者後續 SHALL 可再次嘗試開啟

#### Scenario: 關閉主畫面時清理子視窗

- **WHEN** 主畫面結束且獨立預覽仍開啟
- **THEN** 系統 SHALL 停止獨立預覽尚未執行的 callback 並關閉其 UI 資源
- **AND** MUST NOT因已銷毀 widget 的延遲 callback 顯示額外錯誤

#### Scenario: 後續同步刷新獨立預覽失敗

- **WHEN** 正式內容變更後主畫面預覽已成功刷新，但獨立預覽同步刷新失敗
- **THEN** 系統 SHALL 回報錯誤並關閉、清理失敗的獨立預覽
- **AND** 主畫面成功完成的 projection、正式 Project／Result state 與 dirty state SHALL 保留
- **AND** 主畫面 MUST NOT僅因獨立預覽失敗而進入 stale 狀態

#### Scenario: Failure cleanup 後 late callback 不得重複報錯

- **WHEN** popout 建立或刷新失敗已開始 cleanup，之後同一 failure lifecycle 的 Tk callback、Matplotlib callback、resize event 或 delayed redraw 才到達
- **THEN** 系統 MUST NOT再次進入 preview renderer、重複顯示錯誤或修改主畫面 projection
- **AND** 該 failure lifecycle 的使用者可見錯誤 SHALL 最多出現一次
- **AND** cleanup 完成後再次執行「另開視窗」 SHALL 可建立新的 popout
