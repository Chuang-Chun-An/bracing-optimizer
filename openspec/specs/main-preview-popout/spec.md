# main-preview-popout Specification

## 閱讀導航

- **必讀**：「主畫面必須提供另開預覽入口」、「獨立預覽必須呈現目前正式內容」與「獨立視窗必須採單一非模態生命週期」；定義單一 active preview、placeholder 與切換流程。
- **必讀**：「兩個預覽的選取必須同步、視野必須獨立」；本 change 將「同時同步兩個畫面」改為「跨 surface 切換時保留 selection 與可見範圍」。
- **條件式閱讀**：「關閉與建立失敗不得影響正式狀態」；實作 open／close／failure rollback 時必讀。
- **可先跳過**：DXF Review preview、Project persistence、圖片格式、Domain 與 Solver requirements；本 change 不修改這些行為。

本 capability 全部屬 Presentation behavior，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

## Purpose

讓使用者能從主畫面將工程配置預覽開啟為可調整大小的獨立視窗，以更大的顯示空間查看目前配置，同時維持主畫面既有操作及 Project／Solver 正式狀態不變。

## Requirements

### Requirement: 主畫面必須提供另開預覽入口

主畫面 SHALL 在 embedded preview 可用時提供清楚可辨識的「另開視窗」操作。獨立預覽成功開啟後，主畫面的工程圖面 SHALL 由不含第二份互動預覽的輕量 placeholder 取代；placeholder SHALL 清楚表示預覽已在獨立視窗中，並提供叫回既有獨立預覽及恢復主畫面預覽的操作。placeholder MUST NOT 建立、保留或持續重畫隱藏的第二份 Figure／Canvas，且不得改變其他主畫面頁籤、表格或命令的可用性。

#### Scenario: 從主畫面開啟大圖預覽

- **WHEN** 使用者在主畫面預覽工具列執行「另開視窗」，且獨立預覽完成初次繪製
- **THEN** 系統 SHALL 開啟可調整大小的獨立預覽視窗
- **AND** 主畫面 SHALL 以輕量 placeholder 取代 embedded 工程圖面
- **AND** 主畫面 SHALL 保持可見且可繼續操作
- **AND** 系統 MUST NOT 在穩定狀態同時保留兩個互動預覽 surface

#### Scenario: 小尺寸主視窗仍保留入口

- **WHEN** 主視窗使用專案支援的最小顯示尺寸，且 embedded preview 為 active surface
- **THEN** 主畫面的 preview toolbar SHALL 仍可讓使用者操作「全圖」、「儲存」與「另開視窗」

#### Scenario: placeholder 可叫回或恢復預覽

- **WHEN** 獨立預覽已開啟且主畫面顯示 placeholder
- **THEN** 使用者 SHALL 可從 placeholder 叫回並聚焦既有獨立預覽
- **AND** 使用者 SHALL 可從 placeholder 要求關閉獨立預覽並恢復 embedded preview
- **AND** 兩項操作 MUST NOT 建立第二個 popout

### Requirement: 獨立預覽必須呈現目前正式內容

預覽 SHALL 從目前 `ProjectDataModel`、`ProjectResultModel`、結果可見狀態及 Presentation selection 建立畫面，MUST NOT 保存或推導第二份工程資料、Solver 結果或合法性規則。系統在穩定狀態 MUST 最多只有一個 active interactive preview surface：未開啟 popout 時為 embedded，popout 成功開啟後則為 popout；placeholder 不是 preview surface。

embedded 與 popout 之間的切換 SHALL 以來源 surface 切換前的 current viewport 作為目標 surface 的初始參考。若兩個 canvas aspect ratio 不同，目標 surface MUST 依自己的顯示比例擴展 viewport，使其至少涵蓋來源原本可見的完整工程範圍；兩者 limits 不要求逐值相等。目標 surface 的 home limits MUST 依切換當下最新 rendering content 與自己的 canvas aspect ratio 重新計算，不得沿用來源的舊 home limits。切換後的新 toolbar navigation history SHALL 以轉移後的 current viewport 作為起點，不要求保留已銷毀 surface 的 back／forward history。

任何既有流程完成正式內容變更並刷新預覽時，系統 SHALL 只 render 當下 committed active surface。`preserve_view=True` 時，active surface MUST capture 並恢復自己的 current viewport，同時依最新 rendering content 更新自己的 home limits；`preserve_view=False` 時，active surface MUST 將 current viewport 設為依最新內容與自己的 canvas aspect ratio 計算的新 home limits。系統 MUST NOT 為 placeholder 或 inactive／disposed surface 執行正式 render。

staged surface 第一次 render 後不得直接假設內容仍為最新。transition 期間若 Project input、committed Result、result visibility、shared selection、canonical target projection 或其他正式 preview input 發生變更，系統 MUST 記錄 pending refresh 或等價的 projection generation 變更。commit 前 MUST 執行 final commit validation；存在尚未處理的 pending refresh 時，系統 MUST 以最新正式 state 對明確指定的 staged target 重新 render，重新驗證 target registration、selection projection、canvas 與 toolbar readiness，直到 staged surface 對應最新 projection generation 且沒有未處理 refresh，才可 commit。系統 MUST NOT 先 commit 過期畫面，再依賴 commit 後 refresh 修正。

staging 期間的一般 `update_preview()` MUST NOT 同時 render 來源與目標 surface；多次 pending refresh SHALL 合併為使 staged／new active surface 達到最新內容所必要的最少 render 次數。commit 完成後才到達的 refresh，才由 active-surface scheduler 合併處理。staged renderer MUST 接收明確 target，不得透過 active resolver 將 staged surface 視為已 committed。

從 recovery placeholder 建立 embedded 或 popout 時，current viewport 的來源優先序 SHALL 為：最後有效 committed surface 的 Presentation-only snapshot；若 snapshot 不存在或無效，則使用最新 rendering content 在目標 canvas 上計算的 home limits；若沒有可繪內容，則使用既有 safe empty-preview viewport／home behavior。snapshot MUST NOT 包含 artist、Axes、Canvas、toolbar history、hit target 或工程 identity，也不得寫入 Project／Result／persistence。無論 current viewport 來源為何，目標 home limits 仍 MUST 依最新內容重新計算，且 transferred viewport MUST 依目標 aspect ratio 只擴展、不裁切。

#### Scenario: 開啟時顯示目前配置

- **WHEN** 主畫面已有工程構件、可見 Solver 結果或已選取構件，且使用者成功開啟獨立預覽
- **THEN** 獨立預覽 SHALL 顯示相同的最新正式工程內容與選取高亮
- **AND** popout 初始 viewport SHALL 在自己的 canvas aspect ratio 下至少涵蓋 embedded 切換前可見的完整工程範圍
- **AND** popout home limits SHALL 依最新 rendering content 重新計算
- **AND** embedded preview SHALL 在切換完成後先設為 inactive，再完整 dispose 並解除其 Tk／Matplotlib UI 資源，而不是繼續隱藏 render

#### Scenario: 正式內容變更後同步刷新

- **WHEN** popout 為 active surface，Project input、committed result 或結果可見狀態成功變更，且既有流程刷新預覽
- **THEN** popout SHALL 顯示變更後的內容
- **AND** 主畫面 placeholder SHALL 保持輕量狀態
- **AND** 系統 MUST NOT 建立或 render embedded Figure／Canvas 來完成這次刷新

#### Scenario: 保留視野的重畫

- **WHEN** 既有流程以保留 viewport 的語意刷新 active preview
- **THEN** active surface SHALL capture 並恢復自己刷新前的 current viewport
- **AND** active surface SHALL 依最新內容更新自己的 home limits
- **AND** placeholder 或已銷毀 surface MUST NOT 接收 viewport 或 render 操作

#### Scenario: 最新內容超出舊範圍時完整重畫

- **WHEN** 正式內容新增一個超出 active surface 舊 home limits 的構件，且既有流程以 `preserve_view=False` 的語意刷新預覽
- **THEN** active surface SHALL 依最新 rendering content 與自己的 canvas aspect ratio 計算並套用新 home limits
- **AND** active surface SHALL 顯示包含新增構件的完整圖面
- **AND** 系統 MUST NOT 沿用刷新前的舊 home limits

#### Scenario: 關閉 popout 後恢復 embedded 可見範圍

- **WHEN** 使用者關閉 popout 或從 placeholder 執行「恢復主畫面預覽」
- **THEN** embedded preview SHALL 以最新正式內容重新建立
- **AND** embedded current viewport SHALL 在自己的 canvas aspect ratio 下至少涵蓋 popout 關閉前可見的完整工程範圍
- **AND** embedded home limits SHALL 依最新 rendering content 重新計算
- **AND** embedded toolbar navigation history SHALL 從恢復後的 current viewport 開始

#### Scenario: first render 後正式內容改變

- **WHEN** staged target 完成 first render 後、commit 前，Project input、committed Result 或 result visibility 再次改變並要求 refresh
- **THEN** 系統 SHALL 將 staged projection 標記為過期，並在 commit 前以最新正式 state 重新 render 該 staged target
- **AND** 第一次對使用者可見且可互動的 committed 畫面 SHALL 已包含最新內容
- **AND** 系統 MUST NOT 先顯示舊畫面再以 commit 後 refresh 修正

#### Scenario: first render 後 shared selection 改變

- **WHEN** staged target 完成 first render 後、commit 前，shared selection 發生變更
- **THEN** final commit validation SHALL 使用最新 shared selection 與 staged target 的最新 target set 建立 selection projection
- **AND** staged target 的舊 target set MUST NOT 清除、覆寫或驗證 shared selection
- **AND** commit 後的第一個可互動畫面 SHALL 顯示最新有效 selection

#### Scenario: commit 前 canonical targets 改變

- **WHEN** first render 後的正式內容變更使 staged target set 在 commit 前改變
- **THEN** 系統 SHALL 以最新內容重建 target registration 並完成 final validation
- **AND** selection 是否仍有效 SHALL 只由即將 commit 的最新 target set 判定
- **AND** source surface 或過期 staged target set MUST NOT 成為 canonical validation source

#### Scenario: 多次 pending refresh 合併

- **WHEN** 同一次 transition 在 first render 後收到多次正式 refresh
- **THEN** 系統 SHALL 將它們合併，直到 staged／new active surface 對應最新 projection generation後才 commit
- **AND** 系統 MUST NOT 為每次 refresh 同時 render source 與 staged target
- **AND** commit 完成後才到達的 refresh SHALL 只交由 committed active surface 處理

#### Scenario: recovery 重新建立 embedded

- **WHEN** recovery placeholder 沒有 active source surface，且使用者成功重試 embedded preview
- **THEN** embedded SHALL 優先以最後有效 committed snapshot 的 current viewport 作為初始參考
- **AND** snapshot 無效時 SHALL fallback 至 embedded 依最新內容計算的 home limits或既有 empty-preview behavior
- **AND** embedded home limits SHALL 始終依最新 rendering content 與自己的 canvas aspect ratio 計算

#### Scenario: recovery 重新建立 popout

- **WHEN** recovery placeholder 沒有 active source surface，且使用者成功重新開啟 popout
- **THEN** popout SHALL 使用相同 viewport fallback 優先序
- **AND** transferred current viewport SHALL 在 popout canvas aspect ratio 下完整涵蓋 snapshot 原可見範圍
- **AND** 系統 MUST NOT 從 disposed surface、stale alias 或舊 callback 讀取 viewport

### Requirement: 獨立視窗必須採單一非模態生命週期

獨立預覽 SHALL 為非模態視窗，同一個主畫面 instance 同時間 MUST 最多只有一個有效的獨立預覽視窗。當 popout 已存在但被遮蔽、最小化或失去焦點時，從 placeholder 再次執行叫回操作 SHALL 顯示、提升並聚焦既有視窗，MUST NOT 建立第二個實例。使用者關閉 popout 後，系統 SHALL 恢復 embedded preview；之後仍可再次建立新的 popout。

surface 切換 MAY 在建立目標 surface 的短暫 staging 階段同時持有來源與目標資源，但 staged target MUST 保持不可互動、不可由一般 active routing 取得，也不得接受一般正式 update。rollback 時系統 SHALL 完整 dispose staged target，來源則繼續 active；成功 commit 後，來源 MUST 立即先設為 inactive、停止一般互動與正式 render，再完整 dispose 並解除其 Tk／Matplotlib UI 資源。

完整 disposal MUST 取消該 surface 所屬的 Tk after／idle callbacks、disconnect Matplotlib connection ids、解除 Tk bindings、resize、delayed redraw、toolbar 與 interaction references，清除 Figure／Axes／Canvas、artists、hit targets、selection overlay 與 toolbar history，銷毀或解除其 Tk widgets，並從 active reference、surface collection 與 compatibility aliases 移除。只設定 `active=False`、只呼叫 `pack_forget()` 或保留 hidden Figure／Canvas／inactive `MainPreviewSurface` 均不符合 disposal。系統在任何穩定狀態 MUST 最多只有一個 live active interactive preview surface。

每次 embedded → popout、popout → embedded、failure fallback 或 recovery retry transition MUST 使先前 transition 的 lifecycle callbacks失效。只有屬於目前 transition 且符合目前 host mode 的操作，才可 commit、rollback、修改 active reference／aliases、顯示錯誤、dispose source／target 或改變 placeholder；舊 transition 或 mode 不符的 callback MUST 安全 no-op。同一 transition／failure lifecycle 的使用者可見錯誤 MUST 最多顯示一次。

#### Scenario: 獨立預覽不阻擋主畫面

- **WHEN** popout 已開啟且主畫面顯示 placeholder
- **THEN** 使用者 SHALL 仍能操作主畫面的頁籤、表格與既有命令

#### Scenario: 重複開啟叫回既有視窗

- **WHEN** popout 已存在，使用者從 placeholder 執行叫回操作
- **THEN** 系統 SHALL 顯示、提升並聚焦既有 popout
- **AND** MUST NOT 建立第二個獨立預覽視窗

#### Scenario: 關閉後重新開啟

- **WHEN** 使用者關閉 popout、embedded preview 已恢復，之後再次執行「另開視窗」
- **THEN** 系統 SHALL 建立新的 popout
- **AND** 新視窗 SHALL 依再次開啟時的最新正式內容與 embedded current viewport 初始化

#### Scenario: surface 切換完成後只保留單一 active surface

- **WHEN** embedded → popout 或 popout → embedded 切換成功 commit
- **THEN** 新 surface SHALL 成為唯一 active interactive preview surface
- **AND** 舊 surface SHALL 立即設為 inactive、停止 callback／互動／正式 render，並完整 dispose 其 Tk／Matplotlib UI 資源
- **AND** compatibility aliases MUST NOT 指向舊 surface
- **AND** 系統 MUST NOT 只隱藏舊 canvas 或保留第二份 live Figure／Canvas

#### Scenario: rollback 只清理 staged target

- **WHEN** staged target 建立、render 或 final commit validation 失敗，且來源 surface 仍可使用
- **THEN** 系統 SHALL 完整 dispose staged target
- **AND** 原 committed source SHALL 保持 active、可互動且不得被誤 dispose
- **AND** stable aliases SHALL 繼續指向原 source

#### Scenario: 重複開啟不建立第二個 staged popout

- **WHEN** embedded → popout transition 尚未完成，使用者再次執行開啟或連續點擊開啟
- **THEN** 系統 SHALL 安全 no-op 或叫回目前 staged window
- **AND** MUST NOT 建立第二個 staged popout或第二個 transition

#### Scenario: 重複恢復不建立第二個 staged embedded

- **WHEN** popout → embedded transition 尚未完成，使用者再次關閉 popout或連續執行恢復
- **THEN** 系統 SHALL 讓既有 transition 完成或 rollback
- **AND** MUST NOT 建立第二個 staged embedded、立即銷毀 active popout或啟動反向 popout transition

#### Scenario: recovery 重試一次只建立一個 target

- **WHEN** recovery placeholder 中的 embedded retry 或 popout retry 尚未完成，使用者再次或交錯執行兩種 recovery action
- **THEN** 系統 SHALL 只保留目前 generation 的單一 staged target
- **AND** 成功 commit 前 SHALL 保持 recovery 狀態
- **AND** 建立失敗後 SHALL 回到可重試 recovery placeholder

### Requirement: 兩個預覽的選取必須同步、視野必須獨立

本 Requirement 保留既有 legacy heading，以精確取代既有 capability requirement；「兩個預覽」不表示 embedded 與 popout 必須同時作為 live interactive surfaces。新語意是 shared selection 在 preview surface lifecycle 間交接，而 current viewport 則以 snapshot 在不同 canvas 比例間 handoff。

目前構件 selection SHALL 是 `SupportInputApp` 共用的 Presentation projection，不是任一 artist、surface-local index 或新的工程 identity。在 embedded 與 popout 跨生命週期切換、table 或其他既有入口選取或清除構件時，當下 committed active surface 及既有表格／明細同步 SHALL 反映相同 selection。切換 preview surface MUST NOT 清除仍存在於最新正式內容中的有效 selection。

單純 selection 同步 MUST NOT 觸發 reset-view 語意，MUST NOT 改變 active surface 的 current viewport、home limits、zoom 倍率或 toolbar navigation history，且不得為 placeholder 或 inactive surface建立 preview，也不得以 `update_preview(preserve_view=False)` 處理。若 artist lifecycle 需要重畫 selection，系統 MUST 保留 committed active surface 的 viewport 與 navigation state。staged target set 不得驗證或清除 shared selection；只有通過 commit barrier 的最新 committed target set 才是 canonical validation source。

active surface SHALL 提供既有左鍵選取、中鍵平移、滾輪縮放、全圖與圖片儲存能力。圖片儲存 SHALL 沿用既有完整配置圖匯出語意，並使用短生命週期、非互動且不會 commit 的 export-only surface；該 surface 不視為第二個 active interactive preview。export SHALL 從正式 Project／Result／result visibility 與 shared selection 建立畫面，不依賴 interactive viewport 或 toolbar state，也不得修改 shared selection、interactive viewport、toolbar、Project／Result／dirty／persistence。

#### Scenario: 從 embedded preview 改變 selection 不改變視野

- **WHEN** 使用者在 embedded preview 選取構件後成功切換至 popout
- **THEN** popout SHALL 高亮相同構件
- **AND** 既有表格／明細 SHALL 保持相同 selection
- **AND** 主畫面 placeholder MUST NOT 建立第二份 selection overlay 或 preview surface

#### Scenario: 從獨立預覽選取構件不改變視野

- **WHEN** 使用者在 popout 以左鍵選取可選工程構件
- **THEN** popout SHALL 高亮該構件
- **AND** 既有表格或明細 selection 同步 SHALL 如同從 embedded preview 選取時運作
- **AND** 主畫面 placeholder SHALL 維持非繪圖狀態

#### Scenario: 從 table 改變 selection 不改變視野

- **WHEN** 使用者在 table 或其他既有非 preview 入口改變目前構件 selection
- **THEN** 當下 active preview SHALL 顯示同一構件的 selection highlight
- **AND** active preview 的 current viewport、home limits、倍率與 toolbar navigation history MUST 維持不變
- **AND** 系統 MUST NOT 為這次同步建立 inactive preview surface

#### Scenario: 只操作一個預覽的視野

- **WHEN** 使用者在當下 active preview 執行平移、滾輪縮放或全圖
- **THEN** active preview SHALL 更新自己的 viewport 與倍率顯示
- **AND** placeholder 或 inactive／disposed surface MUST NOT 接收 viewport、navigation history 或 render 操作

#### Scenario: 返回主畫面後 selection 保留

- **WHEN** 使用者在 popout 選取構件後關閉 popout或恢復主畫面預覽
- **THEN** 新建立的 embedded preview SHALL 高亮相同有效構件
- **AND** 若 target 已從最新正式內容消失，系統 SHALL 依既有 canonical target validation 清除 selection

#### Scenario: 從獨立預覽儲存圖片

- **WHEN** 使用者在當下 active preview 執行「儲存」並完成既有匯出選擇
- **THEN** 系統 SHALL 依既有完整配置圖匯出語意輸出圖片
- **AND** 匯出 MUST NOT 永久改變 active preview 的 viewport、shared selection 或正式 Project 狀態

#### Scenario: recovery placeholder 仍可儲存圖片

- **WHEN** 系統位於 recovery placeholder、沒有 committed active interactive surface，且使用者從主畫面執行圖片儲存
- **THEN** 系統 SHALL 以主視窗作為 dialog／message parent，並以既有 renderer 建立短生命週期 export-only surface
- **AND** 匯出 SHALL 使用最新正式 Project／Result／result visibility 與 shared selection
- **AND** 系統 MUST NOT 為匯出建立或 commit hidden embedded／popout surface
- **AND** 匯出完成、取消或失敗後 SHALL 完整 dispose export-only surface，且正式 state 與 preview snapshot MUST 維持不變

### Requirement: 關閉與建立失敗不得影響正式狀態

關閉 popout、關閉主畫面或 preview surface 建立／繪製失敗時，系統 MUST 依本 spec 的完整 disposal contract 清除失敗或被替換 surface。這些生命週期事件 MUST NOT 修改 Project input、committed results、result visibility、dirty state、儲存路徑或 shared selection。

embedded → popout 切換 MUST 為原子切換：只有 popout 完成初次 render 並可接管互動後，系統才可移除 embedded。若 popout 建立或初次 render 失敗，系統 SHALL 回報可理解的錯誤、清理 partial popout 並保持原 embedded 可操作。

正常關閉 popout或使用者要求恢復主畫面預覽時，系統 SHALL 先完成 embedded 的 staging render，再 commit 切換並銷毀 popout；若 embedded staging 失敗，系統 SHALL 回報錯誤並保持 popout 為 active surface，不得讓使用者落入沒有可用預覽的狀態。

若 active popout 在後續正式刷新中失敗，系統 SHALL 依下列順序處理：

1. 立即使失敗 popout 失去 active 資格，停止一般互動、正式 render 與新 callback。
2. 使先前 transition／failure callbacks 失效。
3. 在 popout 資源仍可安全讀取時取得 current viewport snapshot；若不可取得，使用最後有效 committed snapshot。
4. 在 popout 已非 active 的狀態下 stage embedded fallback，並套用 commit barrier。
5. embedded fallback 成功後先 commit embedded，再完整 dispose popout。
6. embedded fallback 失敗時完整 dispose 失敗 popout與 staged embedded，進入 `RECOVERY_PLACEHOLDER`。

失敗 popout 在 fallback 結果確定前 MAY 暫留取得 snapshot 所需的實體資源，但 MUST 保持 inactive，且不得接收互動、正式 refresh、resize 或 delayed redraw；系統不得在取得必要 snapshot 前無條件 destroy 它。若 fallback embedded 也無法建立，主畫面 SHALL 保持可操作並顯示可重試 recovery placeholder；正式狀態 MUST 保留，且 MUST NOT 僅因 preview failure 將主畫面 projection 標記為 stale。同一次 failure lifecycle SHALL 最多顯示一次錯誤，late callback MUST NOT 再次進入 renderer、重複 cleanup 或重複顯示錯誤。

主畫面進入 closing 後，open、restore、retry、refresh、selection redraw、failure fallback 與 late callback MUST 全部安全 no-op；shutdown MUST 使尚未完成的 transition 無法 commit，並直接完整 dispose active／staged resources，不得重建 embedded 或 popout，也不得顯示因已銷毀 widget 產生的額外 preview error。

#### Scenario: 使用者關閉獨立預覽

- **WHEN** 使用者以視窗關閉命令關閉 popout
- **THEN** 系統 SHALL 先以最新正式內容恢復並 commit embedded preview，再將 popout 設為 inactive並完整 dispose其Tk／Matplotlib UI資源
- **AND** 正式 Project／Result state、dirty state、shared selection 與儲存路徑 MUST 維持不變

#### Scenario: 獨立預覽建立失敗

- **WHEN** 系統無法建立或完成 popout 的初次繪製
- **THEN** 系統 SHALL 顯示一次錯誤並清除不完整的 popout 狀態
- **AND** 原 embedded preview SHALL 保持 active 且可操作
- **AND** 使用者後續 SHALL 可再次嘗試開啟

#### Scenario: 恢復 embedded 失敗時保留 popout

- **WHEN** 使用者關閉 popout或要求恢復主畫面預覽，但 embedded staging render 失敗
- **THEN** 系統 SHALL 顯示錯誤並保持 popout 為 active surface
- **AND** 主畫面 SHALL 保持 placeholder 狀態並允許再次嘗試
- **AND** 正式 Project／Result state、dirty state 與 shared selection MUST 維持不變

#### Scenario: 關閉主畫面時清理子視窗

- **WHEN** 主畫面結束且 popout 或 embedded preview 仍 active
- **THEN** 系統 SHALL 使尚未完成的 transition 無法 commit，並將 active／staged surfaces 設為 inactive後完整 dispose
- **AND** MUST NOT 因已銷毀 widget 的 late callback 顯示額外錯誤或重建 embedded

#### Scenario: 後續同步刷新獨立預覽失敗

- **WHEN** popout 是 active surface，且正式內容變更後的同步刷新失敗
- **THEN** 系統 SHALL 立即使失敗 popout inactive，保留或取得最後有效 viewport snapshot，並以最新正式內容 stage embedded fallback
- **AND** popout 在 fallback staging 中 MUST NOT 接受互動、正式 refresh 或新 callback
- **AND** embedded 成功 commit 後系統 SHALL 完整 dispose popout
- **AND** 正式 Project／Result state、dirty state 與 shared selection SHALL 保留
- **AND** 主畫面 MUST NOT 僅因 preview failure 進入 stale 狀態

#### Scenario: fallback embedded 也建立失敗

- **WHEN** active popout failure 後，系統無法完成 embedded fallback render
- **THEN** 主畫面 SHALL 顯示不含工程圖面的可重試 placeholder 並保持其他功能可操作
- **AND** 失敗 popout 與 staged embedded SHALL 完整 dispose，compatibility aliases SHALL 清為明確 sentinel 或 `None`
- **AND** 系統 SHALL 保留正式 Project／Result state、dirty state 與 shared selection
- **AND** 使用者 SHALL 可再次要求恢復 embedded 或重新開啟 popout

#### Scenario: Failure cleanup 後 late callback 不得重複報錯

- **WHEN** surface 建立、切換或刷新 failure 已開始 cleanup，之後同一 failure lifecycle 的 Tk callback、Matplotlib callback、resize event 或 delayed redraw 才到達
- **THEN** 系統 MUST NOT 再次進入 preview renderer、重複顯示錯誤或修改正式 projection
- **AND** 該 failure lifecycle 的使用者可見錯誤 SHALL 最多出現一次
- **AND** cleanup 完成後仍 SHALL 保留一條可建立 active preview 的恢復路徑

#### Scenario: staging 中關閉主畫面

- **WHEN** embedded → popout、popout → embedded、failure fallback 或 recovery retry 尚在 staging，使用者關閉主畫面
- **THEN** 系統 SHALL 使目前 transition 失效並進入 closing
- **AND** staged target MUST NOT 在 shutdown 中 commit
- **AND** active 與 staged resources SHALL 直接完整 dispose，MUST NOT 執行 embedded fallback或建立新 surface

#### Scenario: staged popout 關閉不破壞 active embedded

- **WHEN** popout 尚在 staging，其視窗關閉 callback 在 commit 前到達
- **THEN** 系統 SHALL 取消目前 staging 或安全 no-op
- **AND** 原 active embedded MUST 保持可操作且不得被 dispose

#### Scenario: restore staging 中關閉 popout

- **WHEN** embedded staging 尚未完成，popout 的視窗關閉 callback 再次到達
- **THEN** callback SHALL 等待既有 restore transition 結果或安全 no-op
- **AND** MUST NOT 立即 destroy 仍作為來源的 popout或建立第二個 embedded

#### Scenario: rollback 後 stale callback 不得 commit

- **WHEN** transition 已 rollback 或新的 transition 已開始，先前 staged target 的 callback、commit或failure handler才到達
- **THEN** 該 callback MUST 安全 no-op
- **AND** MUST NOT 更改目前 active surface、aliases、placeholder mode或dispose新 committed surface

#### Scenario: 前一 transition 的 late callback 不得回退狀態

- **WHEN** 新 surface 已成功 commit，前一 transition 的 Tk after、Matplotlib callback、resize、delayed redraw或WM_DELETE_WINDOW才到達
- **THEN** 舊 callback MUST NOT 重新進入 renderer、重新綁定 aliases、回退 host mode或重複 cleanup
- **AND** 同一 lifecycle MUST NOT 顯示第二次錯誤
