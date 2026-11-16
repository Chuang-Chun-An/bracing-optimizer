# dxf-review-member-selection Specification

## 閱讀導航

- **P0 現在必讀**：「固定視野的純構件改選應保留既有基礎場景」R1；一般清單 refit／focus 變更仍保留 FULL，先跳過效能量測。
- **P0 現在必讀**：「Member selection 不重複刷新相同 detail」；確認同步選取只做一次必要完整刷新，mutation 與候選內容仍須更新。
- **P0 現在必讀**：「清單背景定位不得奪走既有操作焦點」；先掌握焦點保留條件與禁止補救方式，其餘情境可依操作類型閱讀。
- **P1 實作前閱讀**：[局部刷新規格](../dxf-review-preview-local-refresh/spec.md) R4／R5 的 B2 coverage／命中契約；「Preview 顯示狀態須保留最新選取的定位意圖」與「背景定位須維持既有操作及資料邊界」；搭配 [WORKFLOW.md](../../../docs/WORKFLOW.md) 的「DXF 構件清單背景定位」。
- **P2 需要時再讀**：[封存設計](../../changes/archive/2026-11-03-preserve-dxf-member-list-focus/design.md) D1～D3、[封存驗證紀錄](../../changes/archive/2026-11-03-preserve-dxf-member-list-focus/tasks.md)「實作與驗證紀錄」，以及 [圖面錯誤選取規格](../dxf-review-preview-error-selection/spec.md) 的同步去重情境；辨識、診斷文案、修補算法與 Solver requirements 可先跳過。

## Purpose

定義 DXF Review 主構件清單在選取構件或來源列後的背景定位與視窗焦點契約，讓使用者能持續操作清單，同時保留預覽圖的定位、醒目標示及最新選取同步，並避免影響正式工程資料與其他主動圖面操作。

## Requirements

### Requirement: 清單背景定位不得奪走既有操作焦點

使用者透過滑鼠或鍵盤在 DXF Review 主構件清單選取不同的正式構件、待修來源或已排除來源列時，系統 SHALL 同步最新既有 selection／focus facts、明細及定位意圖。主構件清單的 selection callback、selection synchronization、render scheduling 及此次操作排程的延後 idle／render callbacks MUST NOT 主動將目前 Review／list 操作焦點轉移至 Preview，也 MUST NOT 因背景定位開啟、恢復或提升 Preview。

「保留焦點」SHALL 指背景流程不得奪走原有焦點，而非無條件讓清單取得焦點。如果 selection 前 keyboard focus 位於主構件清單，完成 selection callback、selection synchronization 及所有由此次操作排程的 idle／render callbacks 後，keyboard focus SHALL 仍位於該清單，除非使用者另外執行明確會改變 focus 的操作，或既有其他明確且非本次背景定位產生的 UI 行為合法改變 focus。背景流程 MUST NOT 覆蓋這些後續焦點變更。

系統 MUST NOT 為滿足本 Requirement 呼叫 Preview lift／focus、先提升 Preview 再提升 Review、對 Review／清單使用 `focus_force`、在一般 render callback 重新指定清單 focus，或 deiconify Preview 後再搶回清單焦點。滑鼠選取 SHALL 沿用原生清單互動，MUST NOT 額外加入 `focus_force` 補救。

Preview 可顯示時 SHALL 於原視窗更新定位／醒目標示，否則 SHALL 依下一個 Requirement 保留定位意圖。定位範圍與顯示資格 SHALL 沿用各類項目的既有規則。此 capability 屬於 Presentation 互動行為，不新增或修改 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。

#### Scenario: 清單原有焦點且以滑鼠選取正式構件

- **WHEN** keyboard focus 原在主構件清單，Preview 可顯示且位於 Review 後方或另一螢幕，使用者點選不同正式構件
- **AND** 未發生前述明確且獨立的焦點變更
- **THEN** 明細、selection facts 與圖面 SHALL 更新至該構件
- **AND** selection callback、同步及全部相關 idle／render callbacks 完成後，keyboard focus SHALL 仍在清單，Preview MUST NOT 被 lift 或取得 focus

#### Scenario: 鍵盤可連續切換構件

- **WHEN** 清單原有鍵盤焦點，使用者以方向鍵依序切換不同正式構件，且沒有獨立的合法焦點變更
- **THEN** 每次選取 SHALL 同步明細、selection facts 及定位意圖
- **AND** 全部相關同步與 idle／render callbacks 完成後，清單 SHALL 仍有鍵盤焦點並可繼續接收方向鍵

#### Scenario: 待修來源的清單選取不奪焦點

- **WHEN** 使用者從主構件清單選取待修來源
- **THEN** 系統 SHALL 更新該來源的既有明細、selection／source focus facts 及定位意圖
- **AND** MUST NOT 開啟、恢復、提升或 focus Preview，也不得把來源轉成虛構正式構件
- **AND** 清單原有 keyboard focus 且無合法獨立變更時，全部相關 callbacks 完成後 SHALL 仍有原焦點

#### Scenario: 已排除來源的清單選取不奪焦點

- **WHEN** 使用者從主構件清單選取已排除來源
- **THEN** 系統 SHALL 更新該來源的既有明細、selection／source focus facts 及定位意圖
- **AND** MUST NOT 開啟、恢復、提升或 focus Preview，也不得建立虛構正式構件
- **AND** 清單原有 keyboard focus 且無合法獨立變更時，全部相關 callbacks 完成後 SHALL 仍有原焦點

#### Scenario: 焦點不在清單時不強制取得焦點

- **WHEN** selection synchronization 或延後重繪執行時，keyboard focus 位於其他控制項
- **THEN** 背景定位 MUST NOT 為了滿足焦點保留而強制把焦點移至清單或 Preview
- **AND** MUST NOT 以 Review lift、`focus_force` 或一般 render callback 重設 focus 補救

#### Scenario: 合法後續操作改變焦點不被背景重繪覆蓋

- **WHEN** 清單選取後、idle 重繪完成前，使用者明確改變焦點，或其他明確且非本次背景定位產生的合法 UI 行為改變焦點
- **THEN** 延後 callback MUST NOT 把焦點搶回清單或轉移至 Preview
- **AND** 既有主動 Preview 操作 SHALL 仍可依其原規則顯示及操作圖面

### Requirement: Preview 顯示狀態須保留最新選取的定位意圖

主構件清單背景選取 SHALL 區分以下三種 Preview 狀態，MUST NOT 只因 Preview 物件或視窗存在就恢復或提升它：

- **A not-created**：Preview Toplevel／canvas 尚未建立。系統 SHALL 更新既有 selection、明細及定位意圖，MUST NOT 因選取建立 Toplevel／canvas 或呼叫主動開啟 Preview 的流程。
- **B exists-but-not-displayable**：Preview 已存在但隱藏／最小化，或畫布尚無有效顯示尺寸。系統 SHALL 更新既有 selection、明細及最新定位意圖並保持原 window state；MUST NOT deiconify／restore／lift／focus Preview，亦不得要求在不可用尺寸下完成最終 viewport fit。現有關閉入口對應 `iconic`；`withdrawn` 若由既有 Tk 狀態出現也適用本政策，但本 change 不新增隱藏入口。
- **C visible/displayable**：Preview 已建立、可顯示且畫布尺寸具有效顯示意義。系統 SHALL 使用既有 render／viewport 機制原地更新最新選取的定位，MUST NOT lift／focus Preview。

A、B 或畫布尺寸無效時，authoritative deferred intent SHALL 是目前最新的既有 selection／focus state，而非 hidden viewport。系統 SHALL 將舊 bounds／fit 視為可丟棄或 stale 的顯示投影，並在可顯示時依最新 selection 重建；系統 MUST NOT 新增第二份 persistent pending preview member、selection queue、逐選取 cached viewport 或另一套定位真相。

使用者稍後透過既有主動入口開啟／恢復 Preview 時，系統 SHALL 沿用該入口允許的 restore／deiconify／lift，在顯示且畫布尺寸有效後，依當時最新 selection／focus state 完成定位與醒目標示，MUST NOT 重播已被取代的舊 target，亦不得要求使用者重選清單列。沒有改變的正式幾何／filter values SHALL 維持原狀。

#### Scenario: 不可顯示時四種清單選取都不恢復 Preview

- **WHEN** Preview 為 `iconic`、`withdrawn`（若目前可取得）或已存在但畫布尚無有效顯示尺寸
- **AND** 使用者分別執行正式構件滑鼠選取、正式構件方向鍵選取、待修來源選取或已排除來源選取
- **THEN** 每一種操作 SHALL 更新 selection／source focus facts、明細及最新定位意圖，window state SHALL 保持不變
- **AND** MUST NOT deiconify／restore／lift／focus Preview，也不要求 hidden canvas 的最終 fit
- **AND** 稍後主動顯示且取得有效畫布尺寸後 SHALL 定位當時最新 selection

#### Scenario: 尚無預覽視窗時選取不建立視窗

- **WHEN** Preview Toplevel／canvas 尚未建立，使用者執行上述任一種清單選取
- **THEN** selection、明細及定位意圖 SHALL 更新，MUST NOT 建立 Toplevel／canvas 或啟動主動開啟流程
- **AND** 使用者之後主動建立 Preview，取得有效畫布尺寸後 SHALL 看到最新 selection 的定位

#### Scenario: 可顯示時四種清單選取都原地定位

- **WHEN** Preview 可顯示且畫布尺寸有效，使用者分別執行正式構件滑鼠選取、正式構件方向鍵選取、待修來源選取或已排除來源選取
- **THEN** 每一種操作 SHALL 更新明細、selection／focus facts 與既有圖面定位
- **AND** Preview MUST NOT 被 lift 或取得 focus，原有鍵盤焦點 SHALL 遵守前一個 Requirement 的條件與例外

#### Scenario: 隱藏畫布的舊 viewport 不作為延後定位依據

- **WHEN** Preview 不可顯示或畫布尺寸無效，使用者已切換至另一個項目
- **THEN** 系統 MUST NOT 將舊 hidden bounds／fit 當成最新選取已完成定位的依據
- **AND** 主動顯示並取得有效畫布尺寸後 SHALL 由當時最新 selection／focus state 重建定位

#### Scenario: 快速切換與晚到 callback 以最後選取為準

- **WHEN** 使用者在同一次重繪完成前依序選取 A、B、C，且 A／B 引發的 callbacks 晚於 C 的 selection 才執行
- **THEN** 全部 selection synchronization、idle／render callbacks 排空後，清單 selection 與明細 SHALL 為 C
- **AND** callbacks MUST NOT 將 selection、source focus handles 或 viewport 恢復成 A／B，也不得 restore／lift Preview 或奪走 Review／list focus
- **AND** 可顯示的 Preview SHALL 定位 C；原本隱藏／最小化的 Preview SHALL 保持原狀，待主動顯示且畫布尺寸有效時只能定位 C

### Requirement: 背景定位須維持既有操作及資料邊界

本 capability SHALL 只改變主構件清單正式 member、unresolved／待修 source 及 excluded source selection 引發的背景行為。使用者主動開啟 Preview、使用「定位至構件」、從問題清單定位、雙擊或按 Enter 定位問題明細、進入需要 Preview 的 candidate／geometry editing 及其他既有明確圖面操作時，SHALL 沿用既有主動顯示與視窗行為，不得將背景政策全域化。

Preview → list synchronization SHALL 維持既有去重與 selection contract，MUST NOT 把 focus 拉回 Review，也不得再次觸發清單 → Preview 背景選取而形成同步或焦點循環。

背景定位 MUST 只更新既有 Presentation selection、明細、定位及繪圖狀態；MUST NOT 修改辨識結果、正式幾何、驗證訊息、確認／排除決定、Project、Solver input、持久化資料或 dirty state。角色與高程顯示篩選及其最小定位例外 SHALL 沿用既有規則。

#### Scenario: 主動定位仍可顯示預覽

- **WHEN** 使用者透過既有入口主動開啟預覽或執行問題定位
- **THEN** 系統 SHALL 沿用該入口的顯示、恢復與定位行為
- **AND** MUST NOT 因清單背景定位政策而抑制主動查看圖面的操作

#### Scenario: 候選點與幾何編輯保留既有主動顯示

- **WHEN** 使用者啟動需要 Preview 的既有候選點或幾何編輯操作
- **THEN** 系統 SHALL 保留該入口原本的主動視窗與工具行為
- **AND** MUST NOT 為清單背景政策全域停用 Preview 的恢復、提升或相應操作焦點

#### Scenario: 圖面點選不被同步清單搶走焦點

- **WHEN** 使用者從預覽點選正式構件或唯一未解析錯誤來源，系統同步主構件清單
- **THEN** 系統 SHALL 維持既有單次選取與去重效果
- **AND** 清單同步 MUST NOT 額外把焦點移回 Review
- **AND** MUST NOT 再次執行清單 → Preview 背景選取而形成循環

#### Scenario: 跨顯示篩選定位不改工程狀態

- **WHEN** 使用者從清單選取被目前角色或高程篩選隱藏的項目
- **THEN** 圖面 SHALL 沿用既有最小定位例外，並保留目前篩選選值
- **AND** 背景流程 MUST NOT 奪走既有操作焦點；正式工程資料、確認／排除決定、Project、Solver data 及 dirty state SHALL 保持不變

### Requirement: Member selection 不重複刷新相同 detail

一次 member selection 在 engineering state 未再改變時，selected-member detail SHALL 對該結果完成一次必要完整刷新；同輪 Preview render completion MUST NOT 無條件再次執行相同完整刷新。真實 result／member mutation、不同 selection 或其他確實改變 detail 內容的事件 SHALL 仍更新，candidate rows／detail SHALL 保持正確。此為 Presentation Implementation Detail，不改工程規則；render 範圍 SHALL 依「固定視野的純構件改選應保留既有基礎場景」的適用條件決定，不得因明細去重而省略必要圖面更新。

#### Scenario: 滑鼠清單與程式選取

- **WHEN** 由 mouse canvas、list 或 programmatic 路徑改選 member 並排空同輪 render
- **THEN** 明細 SHALL 立即對應該 member 且只做一次必要完整刷新，候選列及最終 detail SHALL 正確
- **AND** 符合固定視野純構件改選條件時 SHALL 局部刷新；其餘需要 refit、focus／資格改變或正式更新的情況 SHALL 保留必要 FULL_SCENE

#### Scenario: 重選與快速改選

- **WHEN** 重選同一 member 且內容未變，或在 flush 前依序選取 A、B、C
- **THEN** 同一 member 重選 SHALL 維持既有 no-op；快速改選的最終明細 SHALL 為 C，同輪 flush MUST NOT 再完整刷新 C 的相同內容

#### Scenario: Preview hidden 或尚未建立

- **WHEN** list／programmatic selection 發生時 Preview 隱藏或尚未建立
- **THEN** 明細 SHALL 仍同步更新，既有焦點及不自動開啟 Preview 的契約 SHALL 保留，同輪 render MUST NOT 重複完整刷新

#### Scenario: 真實 mutation 仍更新

- **WHEN** selection 後正式 result／member 或來源排除草稿改變，或其他既有路徑要求尚未同步完成的 member detail
- **THEN** 新的內容 SHALL 仍刷新，MUST NOT 因前次 selection 已更新而保留舊 detail

#### Scenario: 合併候選與工具事件

- **WHEN** selection 同輪又有 candidate selection、hover 或 tool 變更
- **THEN** 候選列、pending endpoint 與候選 detail SHALL 對應最新狀態；只可略過已同步且內容未變的完整 member detail

### Requirement: 固定視野的純構件改選應保留既有基礎場景

R1：已有完整且可顯示的預覽、有效且不需 fit 的 viewport，操作前後皆 idle，正式結果／revision、候選資料、來源幾何、座標系、畫布尺寸／scale、角色／高程／來源顯示、focus 來源／構件與基礎構件資格皆未改變，且沒有 active／待收尾 Pan 或其他待處理的完整更新時，從一個正式構件改選另一個正式構件 SHALL 保留既有來源及工程構件圖元，MUST NOT 完整重建場景。此條件須在實際完成更新時仍成立，不得僅依最初事件名稱判定；改選後讀取另一構件既有候選集合不屬於候選資料重算。

系統 SHALL 更新最新選取高亮、必要關聯提示、所選構件的候選圖層及其命中、正式／待套用端點、暫時線、明細與清單同步；固定角落的縮放資訊亦 SHALL 與相同 viewport 的正常完整重建一致。基礎構件／來源／標籤及其資格不變時，MUST NOT 重建工程構件或全場命中。明細 SHALL 保留既有一次必要完整刷新及真實內容變動仍更新的契約，不新增重複刷新。

此為 Presentation 的效能及互動要求；快取布局是 Implementation Detail，不新增 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。系統 MUST NOT 為達成本要求取消清單定位、跨篩選最小聚焦例外，或修改正式工程資料。無法證明適用條件時 SHALL 使用既有完整重建／安全延後流程，不猜測可局部化。

#### Scenario: 固定視野改選 A 到 B

- **WHEN** 使用者從圖面，或程式以不 refit 的方式由 A 改選 B，且 R1 的全部條件成立
- **THEN** 該操作的完整重建次數 SHALL 為 0，來源與工程圖元 ID 及其命中 SHALL 保持
- **AND** B 的高亮、候選點、關聯、明細與端點提示 SHALL 與同一 viewport 的正常完整重建結果一致

#### Scenario: Same-member 與快速改選

- **WHEN** 未改內容而重選同一 member，或同輪依序改選 A、B、C
- **THEN** same-member SHALL 保持既有 no-op；快速改選完成後圖面、候選列與明細 SHALL 對應 C
- **AND** 全程符合 R1 條件時 MUST NOT 重建全場，也不得由晚到 callback 恢復 A／B

#### Scenario: 一般清單選取仍需重新定位

- **WHEN** 滑鼠或鍵盤從主構件清單改選，既有入口要求 refit，或程式明確要求重新定位
- **THEN** 系統 SHALL 保留原定位／完整重建與焦點契約，MUST NOT 為降低 FULL count 忽略 refit
- **AND** 明細 SHALL 維持正確且不重複完整刷新；此情況不適用 R1 的零 FULL 要求

#### Scenario: Focus 或來源顯示發生變更

- **WHEN** 構件改選同時清除原問題 focus、改 focus handles／focus members，或須重新投影最小來源聚焦例外
- **THEN** 系統 SHALL 保留必要完整更新，不把它當成純顯示 selection
- **AND** 已失去資格的來源／命中 SHALL 消失，角色／高程選值與正式資料 SHALL 不變

#### Scenario: Hidden 與尚未建立的 Preview

- **WHEN** list／programmatic selection 發生時 Preview hidden、尚未建立或尺寸無效
- **THEN** 明細及最新定位意圖 SHALL 同步保存，MUST NOT 自動建立／恢復／提升或搶焦點
- **AND** 之後主動開啟並可顯示時 SHALL 正常重建最新狀態，不把 hidden 舊 scene 當成已完成局部更新

#### Scenario: 選取後合併完整更新或更換畫布

- **WHEN** 局部選取待處理時又發生正式 mutation、zoom／resize、明確 full 或 Canvas replacement
- **THEN** 最新必要完整更新 SHALL 優先且包含最新選取，不執行舊 Canvas 的局部工作
- **AND** 完成後 MUST NOT 留下舊圖元 ID、舊候選命中或錯誤明細

#### Scenario: 選取後立即拖曳

- **WHEN** 符合 R1 的局部選取後，尚未經其他完整更新即開始 Pan
- **THEN** 系統 SHALL 遵守 R4 的 base coverage 安全重用契約，保留選取、端點草稿及最新視野；base／guard／資源資格成立且目標 coverage 充分時，press 前不得額外 FULL
- **AND** 有位移 release 仍完成原有一次 final FULL；不能證明安全時沿 R4 fallback，不重播舊 selection、圖元或命中

#### Scenario: 不同候選範圍影響角落縮放資訊

- **WHEN** R1 條件成立，但新選構件的既有候選點或最小選取提示使正常完整重建所計算的內容範圍不同
- **THEN** 系統 SHALL 保持目前 viewport／scale、來源與工程圖元，同時更新必要角落縮放資訊
- **AND** 最終讀值 SHALL 與相同 viewport 的正常完整重建一致，不以保留舊讀值換取零 FULL
