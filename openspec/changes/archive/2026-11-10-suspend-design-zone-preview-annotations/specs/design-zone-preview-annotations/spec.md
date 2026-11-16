# 設計分區標註暫停顯示

## 閱讀導航

- **P0 現在必讀（3 項）**：S1「所有預覽與圖片暫停分區標註」、S2「視野不為分區標註額外留白」、S4「停用顯示保留正式資料與既有操作」。
- **P1 實作前閱讀**：S3「刷新與生命週期不得恢復標註」及 REMOVED Requirements；方案見 [design.md](../../design.md) D1～D4。
- **P2 需要時再讀／可先跳過**：原 R2～R4 的分群、代表方向與避讓細節可先跳過；本案移除其啟用顯示要求，保留核心程式，沒有修正算法。Main 視窗切換僅需另讀既有 `main-preview-popout` 對應生命週期條款。

以下全部為產品顯示契約與 Implementation Detail；不新增或修改 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。「分區標註」只指程式產生的分區名稱、範圍線與端點短記號，不包含來源圖面文字、構件編號、尺寸或成果標籤。

## ADDED Requirements

### Requirement: S1 所有預覽與圖片暫停分區標註

Live DXF 匯入／Review、Main embedded／popout 及既有 PNG／JPEG 完整配置圖匯出 SHALL 均不產生或顯示分區標註，不論分區含 Waler、Strut、Brace 或 CornerBrace。系統 SHALL 保留既有構件、編號、來源文字、尺寸、圖例、選取高亮與成果的顯示條件，不依文字內容刪除圖元。

停用 SHALL 為一致的產品行為，不新增 UI 開關、使用者設定、環境變數入口或持久化偏好，也不依專案內容或時間自動恢復。這項變更 SHALL 不要求 legacy／v1 轉換設定模式。

#### Scenario: 混合分區在所有入口均不標註
- **WHEN** v2 專案或 Review 同時有一般構件分區與支撐分區，使用者開啟 Review、Main 內嵌及獨立預覽
- **THEN** 每個入口 SHALL 均不顯示自動分區名稱、範圍線或端點短記號，正式構件仍依原條件顯示

#### Scenario: 匯出兩種圖片格式
- **WHEN** 使用者從任一既有圖片儲存入口，包括 recovery placeholder，匯出 PNG 或 JPEG
- **THEN** 完整配置圖片 SHALL 不含自動分區標註，保留其他原有內容，且維持原匯出資源清理與失敗處理

#### Scenario: 相同字串的來源文字仍保留
- **WHEN** DXF 來源文字或既有構件標籤碰巧與分區名稱相同
- **THEN** 該文字 SHALL 仍按原顯示條件繪製，不因停用分區標註而被刪除

#### Scenario: 舊專案與新專案使用相同停用政策
- **WHEN** 使用者建立新專案，或開啟 legacy／v1／v2 專案
- **THEN** 系統 SHALL 不提供分區標註開關、不自動顯示標註，亦不為停用顯示新增設定或遷移

### Requirement: S2 視野不為分區標註額外留白

初次預覽、全圖、Main home 範圍重建及圖片匯出 SHALL 沿既有實際內容與幾何的 fit 流程計算，不為分區名稱長度、顯示區塊、範圍線或文字避讓增加額外 padding 或再次 fit。一般內容 padding、等比例顯示、來源內容與必要的空畫面 fallback SHALL 保留。

僅分區名稱或不改變實際繪製內容的歸屬差異 SHALL 不影響全圖範圍。保留目前視野的刷新 SHALL 延續既有 preserve-view 契約，不因停用或清除標註強制全圖或重設使用者縮放／平移。

#### Scenario: 長區名不再增加全圖留白
- **WHEN** 實際繪製內容、畫布大小、DPI 及篩選相同，只有分區名稱由短名稱改成很長的中文名稱，再分別執行全圖
- **THEN** 每個入口的全圖範圍 SHALL 各自保持等價，不增加分區標註專用空間

#### Scenario: 幾何 fit 保留原有邊界與比例
- **WHEN** 使用者初次開啟預覽或反覆執行全圖
- **THEN** 視野 SHALL 依既有內容 padding 與畫布比例顯示完整內容，不再進行標註專用的額外 fit，且不累積留白

#### Scenario: 保留視野刷新
- **WHEN** 預覽已有使用者設定的平移／縮放範圍，既有操作以 preserve-view 語意刷新
- **THEN** 系統 SHALL 保留該操作原有視野契約，不以清除標註為由重設 current viewport

### Requirement: S3 刷新與生命週期不得恢復標註

分區改名／改派、正式幾何或來源更新、Project 切換、角色／高程篩選、focus／selection、pan／zoom／resize、預覽重開、Main embedded／popout 切換及 Review Pause／Resume 後，分區標註 SHALL 持續停用。既有或延遲刷新路徑 SHALL 不重新建立分區圖元或標註專用留白。

預覽重建或清理若遇到既有分區圖元／顯示快取，SHALL 安全移除該顯示殘留及引用，不影響其他圖層、命中、合法選取、正式歸屬或既有錯誤／重試及 surface 生命週期。

#### Scenario: 刷新與篩選不恢復標註
- **WHEN** 使用者提交分區改名／改派、修改幾何、切換角色或高程篩選，或進行縮放與視窗 resize
- **THEN** 更新後畫面 SHALL 持續沒有分區標註，其餘內容依原操作結果更新

#### Scenario: 重開與延遲事件不恢復標註
- **WHEN** 使用者重開 Review、Pause／Resume、切換 Project、開啟 popout 再返回 embedded，或舊刷新事件到達
- **THEN** 有效預覽 SHALL 持續不顯示分區標註，已失效 surface 的事件仍按原 guard 處理

#### Scenario: 清除殘留只作用於分區顯示
- **WHEN** 預覽在繪製或清理時仍持有先前分區圖元與顯示快取
- **THEN** 系統 SHALL 清除該殘留及引用，保留非分區圖層、構件命中、有效選取與 current viewport 的既有行為

### Requirement: S4 停用顯示保留正式資料與既有操作

設計分區清冊、構件指派、型式、材料、高程、計算範圍、工程連接、Solver 與結果驗證 SHALL 保留原契約。設計分區管理 SHALL 仍可編輯、提交、保存、重開及完成 Review 交接；不得以清空／改派分區或移除工程資料達成畫面停用。

純預覽、圖片匯出及停用標註的顯示清理 SHALL 不修改正式資料、成果、驗證狀態、Solver cache、dirty、Review 問題／確認、來源檔案或保存格式；真實工程操作造成的正常狀態變更仍依原交易規則。Main SHALL 保持單一 active interactive surface 與原 selection／viewport／dispose 契約。DXF／Excel 輸出 SHALL 維持原行為。

#### Scenario: 分區設定保存往返
- **WHEN** 使用者編輯並提交分區設定，再保存／重開 Project 或 Pause／Resume Review
- **THEN** 正式分區及工程設定 SHALL 依既有契約往返，預覽持續無分區標註，不新增顯示設定欄位或 schema migration

#### Scenario: 顯示與匯出不改工程狀態
- **WHEN** 使用者僅重繪、切換預覽視窗、執行全圖或匯出 PNG／JPEG
- **THEN** 正式資料、成果、驗證、cache、dirty 及 Review 問題／確認 SHALL 保持原值，匯出不永久改變 active viewport 或 shared selection

## REMOVED Requirements

### Requirement: R1 兩入口從自己的正式分區顯示名稱
**Reason**: 使用者確認所有預覽與圖片暫停標註，取代自動顯示區名要求。
**Migration**: 改依 S1／S4；正式設定與保存格式保留，不需資料遷移。

### Requirement: R2 分散區塊分別標註
**Reason**: 停用期間不再要求正常預覽建立分塊及逐塊標註。
**Migration**: 改依 S1／S3；既有幾何分塊核心與核心測試保留，本案不修正其算法。

### Requirement: R3 範圍線與名稱自動安排在外側
**Reason**: 範圍線、名稱與專用留白一併停用。
**Migration**: 改依 S1／S2；正常預覽略過標註排版與額外 fit，保留原內容 fit。

### Requirement: R4 標註遵守基礎可見性而不擴張聚焦
**Reason**: 全部角色／高程條件下均停用分區標註，無須依可見性決定是否顯示區名。
**Migration**: 改依 S1／S3；構件、來源與 focus 的既有可見性契約維持。

### Requirement: R5 正式資料更新後移除舊標註
**Reason**: 正式更新後不再建立新標註，只保留殘留清理與防復活要求。
**Migration**: 改依 S3／S4；沿用既有提交、過期事件及預覽錯誤處理。

### Requirement: R6 標註不新增命中或正式狀態
**Reason**: 不再產生分區圖元，將正式狀態保護及原互動契約移入停用規格。
**Migration**: 改依 S3／S4；不清除構件命中或正式工程設定。

### Requirement: R7 獨立視窗與既有圖片使用相同標註語意
**Reason**: 獨立視窗與 PNG／JPEG 全部改為無分區標註。
**Migration**: 改依 S1～S4；保留共用繪圖與單一 active surface，沒有匯出格式或資料遷移。
