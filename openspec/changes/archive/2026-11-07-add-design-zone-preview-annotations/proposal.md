# 在預覽圖自動標註設計分區名稱與範圍

## 閱讀導航

| 優先級 | 文件／段落 | 閱讀目的 |
| --- | --- | --- |
| P0 現在必讀 | 本頁「快速摘要」「現況與目標」 | 確認圖面會出現什麼 |
| P0 現在必讀 | 本頁「主要流程」「不變事項」 | 確認自動更新及工程邊界 |
| P0 現在必讀 | 本頁「In Scope／Out of Scope」「相依與決策狀態」 | 確認與既有分區 change 的關係 |
| P1 實作前閱讀 | [design.md](design.md) D1～D5；[標註規格](specs/design-zone-preview-annotations/spec.md) R1～R7 | 理解資料來源、區塊拆分、兩個 renderer 與驗收 |
| P2 需要時再讀 | design D6；[tasks.md](tasks.md) 第 4 組 | 檢查回歸、圖片與長期文件 |

可先跳過 Solver 搜尋、材料比例、雙圍令共享配置、DXF 辨識及切割演算法。
「顯示區塊」先依正式 DesignZone 分類，再按無向軸線方向分群；方向差 `<= 45°` 同群、`> 45°` 分開。同區同方向群中間只有空白時不拆，只有其他正式 DesignZone 的空間中斷才把前後同區分開，各自重複標區名。
它是畫面分組，不是新的工程分區。「範圍線」是依構件位置估算的外側標註線，並非使用者畫定的施工邊界。

## 快速摘要

- 設定分區後，DXF 匯入／Review 與主畫面預覽自動顯示「範圍線＋置中的分區名稱」，形式參考使用者提供的工程圖。
- 位置由系統安排，名稱沿線方向顯示；同區方向差 `> 45°` 或中間有其他正式分區介入時分開標註，只有空白時仍標一次。
- 套用改名、改派或幾何更新後，由目前正式資料重建；取消草稿不更新正式預覽。
- 延伸 `unify-design-zones-forms-and-elevations` 的統一分區設定；本案不重做其清冊、歸屬、高程及保存功能。
- 標註只供顯示，保留工程規則、Solver、Review／Project 各自 ownership 及互動方式。

## 現況與目標

| 項目 | Before：已觀察程式／既有規劃 | After：本提案 |
| --- | --- | --- |
| 分區與預覽 | 已有分區設定；統一分區 change 尚待實作；預覽主要標構件 ID | 統一設定套用後，同時看見分區名稱與範圍線 |
| 顯示分塊 | 尚無分區圖面標註 | 同區同方向群可跨空白標一次；方向差 `> 45°` 或其他正式分區中斷時分開標 |
| 位置 | 尚無自動排版 | 依幾何估算範圍，外側放置並錯開標註 |
| 兩個預覽 | Review 使用 Tk Canvas，Main 使用 Matplotlib | 共用區塊及排版規則，各自繪製 |

## 主要流程

1. 使用者在 DXF Review 或 Main 編輯並確定分區設定。
2. 該入口從自己已提交的正式歸屬與幾何建立方向群及其他正式分區的中斷；空白距離不拆塊，base visibility 只決定目前標註內容。
3. 每個可見區塊產生範圍線、兩端短記號及中央區名，自動放在外側。
4. 不同方向群或被別區中斷的區塊各自標註；預覽重開、全圖及視窗尺寸改變時只重新安排位置，不回頭改變世界座標分塊。
5. 後續改名、改派、幾何或可見性改變時移除舊標註，再顯示最新投影。

## 不變事項

顯示區塊不改動設定歸屬、支撐計算群或 Jack 鄰接。45° 僅為 Presentation 顯示契約，不重用或改動 Solver 的 5° 工程門檻，也不影響 SharedLayoutGroup、工程連接、計算資格或成果驗證。標註輸入不需要 SharedLayoutGroup。不由圖面文字／TYPE／材料猜區名，不自動加上 TYPE 前綴。Main 與 Review 不雙向同步。沒有已提交歸屬的構件不被自動分區，也不作其他正式分區的中斷證據；空分區不標註。標註不提供拖曳或點擊選取，不改變原有構件／錯誤／候選命中。

## Why

使用者完成分區後，需要直接從預覽辨認各區位置與涵蓋範圍，對照工程圖及檢查歸屬。目前只有構件標籤，既有統一分區提案也未定義這種外側標註。

## What Changes

### In Scope

- 統一設定模式的 Main 與 Live DXF Review 分區範圍及名稱標註，涵蓋預覽獨立視窗。
- 按正式 DesignZone、無向方向群及其他正式分區中斷辨別區塊，自動推算範圍及安排線／文字；大空白不拆，無支撐區以現有圍令／斜撐／角撐幾何套用同一原則。
- 沿目前角色／高程等顯示條件更新標註，保留原 viewport 及生命週期。
- 共用 renderer 所產生的既有 Main PNG／JPEG 圖片自然包含標註，維持既有完整配置圖匯出流程。
- 增加純幾何、兩入口更新、互動與視覺驗收，完成後按實際改變更新 Preview 相關長期文件。

### Out of Scope

- 實作或修改上游統一分區 change 的設定、schema、遷移及工程規則。
- 為未轉換的 legacy／v1 新增分區顯示 adapter；不因開預覽啟用新設定。
- 手畫分區邊界、拖曳標註、顯示開關／偏好、新增型式或高程文字、原 DXF TYPE 文字辨識。
- DXF／Excel 匯出新增標註或欄位、新格式、圖片匯出選項，以及未經確認的精確施工邊界推定。
- Solver、辨識、切割、材料政策及無關 UI 重構。

## Capabilities

### New Capabilities

- `design-zone-preview-annotations`：定義兩種預覽的分區顯示資料來源、自動分塊、外側標註、刷新與互動保護。

### Modified Capabilities

無。沿用 `support-design-zone-settings` 的歸屬、`dxf-review-layer-visibility` 的可見性及 `main-preview-popout` 的 surface 契約；新標註行為由上述新 capability 補充，不重複修改其既有 requirement。

## Impact

- Presentation：新增小型共用幾何／排版模組及 Canvas／Matplotlib 繪製 adapter；接入 `main.py` 的 `_render_preview_surface()`、`MainPreviewSurface`，與 `dxf_import/dialog.py` 的 scene／engineering layer 更新及 `dxf_import/preview.py` 圖層管理。
- Application／DXF adapter：只讀上游成立的分區 resolver、typed member／來源 mapping 及現行幾何；不建立第二份歸屬真相。
- Tests：新增標註測試，回歸既有 Preview visibility／elevation／popout／CAD interaction 與 boundary tests。
- 沿用現有分層，不修改 Domain／Solver truth、不新增 dependency 或 persistence schema；完成後補充 Architecture／Workflow 的 Preview 行為說明。

## 相依與決策狀態

- **實作前置相依**：`unify-design-zones-forms-and-elevations` 必須先完成並通過相關驗證，提供正式 v2 typed assignments、共同 resolver 及輔助構件幾何對應。這是本案採用的範圍選擇；目前程式仍為 v1，不能把上游規劃誤稱已可使用。
- 已確認：兩入口、照片樣式、自動安排、套用後更新；無向方向差 `<= 45°` 同群、`> 45°` 分開，同區同方向群的大空白不拆，A／B／A 中的其他正式分區會中斷，B 被角色／高程隱藏也保留中斷。zoom／DPI／文字碰撞不改世界座標分塊。
- 幾何與正式歸屬不變時，member ID／typed key 改名、輸入／row／來源順序或端點反轉不得改方向群、區塊分段與代表軸。方向群由正規化無向幾何及 45° pairwise 相容性決定，群內不得 chain merge；標註代表軸在成群後使用 axial circular mean 計算，不取最小 ID 構件方向，也不回頭改 membership 或 A／B／A 分段。
- 本提案預設：只標區名、依幾何估算範圍、空區略過、螢幕字級與自動避讓。45° 與空白不拆是已鎖定顯示契約，不是可自行調整的排版常數；方向群的確定性排序及 screen-space 避讓細節見 design D2～D3。
- 若實案要求精確施工邊界、共用構件決定多區範圍或手動調位置，需先修訂本案 scope；不能在實作時新增工程歸屬或持久化欄位。
