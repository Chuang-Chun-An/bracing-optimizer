# DXF Review Preview Pan Specification

## 閱讀導航

- **P0 現在必讀**：「持續拖動須更新最新視野」「放開後完成單次收尾」「拖入新區域不得缺圖」；先理解 coverage 充足時重用、不足時可受控重畫，且不能漏圖。
- **P1 實作前閱讀**：其餘 Requirements，特別是圖面與命中一致性、場景變更、中斷及正式資料隔離；實作背景見[歸檔 design](../../changes/archive/2026-11-14-optimize-dxf-preview-pan/design.md) D1～D5。
- **P2 需要時再讀**：[既有可見性規格](../dxf-review-layer-visibility/spec.md) 的角色／高程、聚焦例外及工具 overlay Requirements；[錯誤來源選取](../dxf-review-preview-error-selection/spec.md)「圖面可選取未解析錯誤來源」及「重疊歧義與既有操作優先序」；[清單定位](../dxf-review-member-selection/spec.md)「背景定位須維持既有操作及資料邊界」。效能及驗證證據見[歸檔 performance report](../../changes/archive/2026-11-14-optimize-dxf-preview-pan/performance-report.md) 與[verification report](../../changes/archive/2026-11-14-optimize-dxf-preview-pan/verification-report.md)。
- 可先跳過 Solver、辨識、Main 預覽及成果匯出規格；本 spec 不改其行為。

## Purpose

定義 DXF 匯入／Review 預覽中鍵拖動時的連續視野更新、coverage 不足時的受控重畫、圖面與命中一致性，以及放開或中斷後的收尾行為。此能力允許放開後短暫完整重畫，同時保護既有可見性、工具、正式工程資料與視窗生命週期契約。

## Requirements

### Requirement: 持續拖動須更新最新視野

DXF Review Preview SHALL 沿用中鍵平移。在幾何、顯示條件、縮放及畫布尺寸未變，且現有已準備內容足以正確顯示及命中新視野（coverage 充足）時，系統 SHALL 重用圖面資料更新視野，MUST NOT 完整重建全場景。coverage 不足時 SHALL 依「拖入新區域不得缺圖」進行受控更新，MUST NOT 無條件每 motion 重建。高頻輸入 SHALL 合併至最新已接收滑鼠位置，MUST NOT 在使用者放開後依序重播過期移動。平移 SHALL 保持縮放、圖形相對位置、樣式及圖層順序，不得只移動選取框或固定角落資訊。

此 spec 定義 Presentation 的操作與效能行為；coverage 查詢方式、是否預載、緩衝大小及排程間隔是 Implementation Detail，不是 Engineering Hard Constraint、Solver Preference 或 Temporary Solver Heuristic。效能驗收 SHALL 分開報告首步、coverage 充足時的持續更新、recenter／一般跨界、密集跨界、大跳與放開後耗時；recenter SHALL 同時列次數與頻率，且包含事件堆積。MUST NOT 僅以排入工作、混合樣本的單一 p95 或最快更新宣稱流暢，也不得把跨界零停頓視為本 spec 已要求的固定數值保證。

本 change 的收尾 SHALL 以目前採用產品的 correctness、生命週期、回歸、正式資料隔離與人工拖曳接受結果為完成條件。Planning 的初始 33 ms median／50 ms p95／原始配對改善 75% 未達時 SHALL 如實列為已知限制，MUST NOT 宣稱達標；該數值本身不強制引入 image cache、C extension、spatial renderer 或新 backend。D8～D10 已否決、D11 deferred 與未觸發的 M3 均不構成本次必要產品功能；這不放寬下列任何畫面、命中或生命週期要求。

#### Scenario: 目前產品的人工拖曳收尾驗收

- **WHEN** 驗收本次已採用的正式產品版本
- **THEN** SHALL 分開保存該版本 benchmark 與人工操作回饋，不沿用其他排程版本的回覆充當目前驗收
- **AND** SHALL 涵蓋全圖／放大、連續／跨界／反向／大跳、release／立即新手勢、篩選／選取及至少一種工具；畫面、hits 與操作不得被破壞，持續拖動及收尾停頓須可接受

#### Scenario: 一般連續拖動

- **WHEN** 有可操作場景，使用者按住中鍵連續移動，其他場景條件未變，且 coverage 仍充足
- **THEN** 圖形 SHALL 跟隨最新滑鼠位置平移，比例、樣式與重疊順序保持一致
- **AND** 系統 MUST NOT 在這些更新中完整重建場景
- **AND** 固定角落資訊 SHALL 留在原畫面位置並顯示目前視野資訊

#### Scenario: 高頻移動與最後位置

- **WHEN** 多個移動事件在畫面更新前到達，最後一次位置與前一次不同
- **THEN** 下次更新 SHALL 使用最新位置，不逐一重播中間位置
- **AND** 放開及待處理 callbacks 排空後的視野 SHALL 對應最後有效位置

#### Scenario: 第一幀與跨界成本須納入驗收

- **WHEN** 比較優化前後的 Y1A 拖曳表現
- **THEN** 紀錄 SHALL 個別包含按下至第一個已處理畫面、coverage 內持續移動分布、recenter／密集跨界／大跳的耗時與次數、放開至最終重畫完成及峰值圖元數
- **AND** MUST NOT 將 handler 排程時間或 Tk flush 時間宣稱為螢幕實際 FPS
- **AND** MUST NOT 把成本移至 press 或初次預覽準備後，只報持續段來隱藏首步停頓

### Requirement: 放開後完成單次收尾

有實際位移的拖曳結束後，系統 SHALL 採用放開位置並完成一次最終完整場景重畫，允許此階段短暫停頓。收尾 SHALL 保留最終 viewport 與 zoom，MUST NOT 自動 fit 或回到拖曳起點。相同手勢的重複放開或晚到移動 callback MUST NOT 造成額外重畫或回跳；若同輪另有真正場景變更，其必要更新 SHALL 合併而不得遺失。沒有任何有效位移的按下／放開 MUST NOT 單因平移收尾增加完整重畫。

#### Scenario: 放開位置尚未被最後一次移動處理

- **WHEN** 最新移動仍待處理，使用者在另一位置放開中鍵
- **THEN** 收尾 SHALL 採用放開位置，取消或使舊移動失效，完成一次最終完整重畫
- **AND** 其後晚到 callback MUST NOT 改回舊位置

#### Scenario: 重複結束或無位移

- **WHEN** 已結束手勢再次收到放開，或使用者按下後在同一位置直接放開且沒有有效位移
- **THEN** 系統 MUST NOT 為這次事件再增加完整重畫
- **AND** 拖曳狀態及游標 SHALL 正確結束

#### Scenario: 收尾與真實場景更新同時發生

- **WHEN** 有位移的手勢結束同時已有角色、高程或正式幾何更新待執行
- **THEN** 最終重畫 SHALL 使用最新場景及該更新依原規則要求的視野
- **AND** 系統 MUST NOT 丟棄真實更新或重播舊拖曳場景

### Requirement: 拖入新區域不得缺圖

拖動 SHALL 正確顯示從原畫面外進入視野且符合既有顯示資格的來源幾何、文字、工程構件、選取及工具提示。coverage 不足或無法證明充足時，系統 SHALL 在採用新畫面前完成必要的受控更新；該更新 SHALL 允許完整重畫並在目標視野重新準備場景（recenter），不要求增量 patch。無論是否剛好等於 prepared coverage 邊界或單次跨越多個畫面，完成的更新 MUST NOT 缺圖、顯示被排除／隱藏內容，或將 incomplete viewport 宣稱為已完成。

重建期間 SHALL 保持上一個完整畫面至完整的新畫面可採用，MUST NOT 先顯示缺圖的新 viewport 再等 release 補回。受控更新 SHALL 使用最新已接收目標；後續輸入 SHALL 沿最新位置合併規則處理，不依序重建中間位置。系統 MUST NOT 以未驗證的 coverage 判定，或每 motion 無條件 recenter，取代持續更新；若實際 coverage 不足導致頻繁停頓， SHALL 記錄其頻率及延遲並作為未滿足流暢目標的證據，不能只以區域內數字宣告完成。

用於加速的畫布圖元及快取 SHALL 有明確釋放邊界，MUST NOT 隨拖動距離、方向反轉或手勢次數無限制累積；不得為通過有限案例而取消所有裁切、將任意大型 DXF 全部建立為原生圖元。

#### Scenario: 邊界仍有完整 coverage

- **WHEN** 使用者拖至已準備 coverage 的邊界，包含剛好相交的等號邊界，且目標視野所需內容及命中仍已完整準備
- **THEN** 系統 SHALL 重用場景，MUST NOT 僅因到達邊界就完整重建
- **AND** 圖面及命中 SHALL 與目前資格及視野一致

#### Scenario: Coverage 不足時受控完整重畫

- **WHEN** 新 viewport 需要尚未建立的內容，或無法證明既有內容足以正確顯示及命中
- **THEN** 系統 SHALL 在最新已接收目標完成必要更新，允許一次受控完整重畫，完成後繼續重用可用 scene
- **AND** MUST NOT 先呈現缺圖的新畫面、放寬顯示資格，或等到 release 才補圖

#### Scenario: Recenter 前後收到更多輸入

- **WHEN** 受控重畫待執行或完成後，系統接收了更新的 motion 或 release 位置
- **THEN** 待處理目標 SHALL 合併至最新 motion，release SHALL 優先採用其最後位置
- **AND** 舊工作 MUST NOT 回寫過期 viewport，或要求依序重建沿途位置

#### Scenario: 大幅移動與長時間反覆拖動

- **WHEN** 單次事件跨過多個畫面，或多次往返經過不同區域
- **THEN** 完成更新後 SHALL 顯示最新視野所需內容，不要求依序繪製沿途區域
- **AND** 不再使用的 scene／快取 SHALL 依明確的重建、收尾或生命週期邊界釋放，常駐集合不得因走過的區域累積

### Requirement: 圖面與命中須使用相同位置及顯示資格

每次已套用的平移及最終重畫後，正式 member、候選點、既有工具目標與 unresolved error／critical 來源的點擊及 hover 範圍 SHALL 對應目前圖面位置。viewport 改變即 SHALL 使舊螢幕命中資料失效；再次命中前 SHALL 依目前 transform 與畫面內容建立有效資料，不能只把舊資料標為有效。場景內容集合不變且 scale／資格一致時， SHALL 允許以 transform delta 產生正確的新命中 geometry；不要求完整來源掃描或 spatial renderer。內容集合變更時 SHALL 同步更新對應命中集合。

既有角色／高程／外框篩選、render eligibility、最小聚焦例外、候選資格、像素容差、歧義處理及點選優先序 SHALL 維持不變。平移本身 MUST NOT 改 selection 或提交／取消既有編輯；temporary overlay 不得新增正式 member 或錯誤來源命中身分。

此處保留的 selection SHALL 包含已選構件／ReviewItem、已選候選點與 pending 端點／編輯意圖；pan 可清除過期 hover 高亮及 tooltip，以免其位置或固定資訊被錯誤搬動。該清理 MUST NOT 清除上述正式選取、工具或草稿，且結束後的 hover SHALL 使用最新圖面重新判斷。

#### Scenario: 新位置可命中而舊位置不殘留

- **WHEN** 可選取內容經平移，使用者在新位置或原位置進行命中操作
- **THEN** 新位置 SHALL 依既有容差及優先序命中，原位置 MUST NOT 因舊索引而命中
- **AND** 放開完整重畫前後的結果 SHALL 一致

#### Scenario: 場景集合不變時使用位移更新命中

- **WHEN** coverage 及 scene guard 證明內容、資格與 scale 未變，只有世界圖形整體平移
- **THEN** 系統 SHALL 使用與畫面相同的 transform 更新現有 hit geometry 及其有效版本
- **AND** 不得僅更新版本而沿用舊座標，也不得因未做完整來源掃描而使合法現有目標失去命中

#### Scenario: 被篩選內容與聚焦例外

- **WHEN** 角色、高程或外框隱藏部分內容，並存在合法聚焦來源
- **THEN** 拖動及跨區更新 SHALL 保持相同顯示資格，僅實際顯示的合法目標可命中
- **AND** 系統 MUST NOT 改篩選選值或擴張聚焦範圍

#### Scenario: 在既有工具模式中平移

- **WHEN** 候選點、起終點編輯或修補工具已有選取與暫時提示，使用者中鍵拖動
- **THEN** 工具及草稿 SHALL 保留，必要提示 SHALL 跟隨正確圖面位置
- **AND** 後續左鍵與 Escape SHALL 沿用原本選取、提交或取消契約，不因平移新增操作

### Requirement: 場景變更及中斷須使舊拖曳安全失效

平移中若 result／revision、來源、座標系、顯示資格、focus／selection、工具內容、zoom 或畫布尺寸改變，系統 SHALL 停止重用舊場景，依該原操作規則採用最新狀態。失焦、放開發生於畫布外、Preview 隱藏／最小化、Review 暫停／結束或 widget 銷毀時，系統 SHALL 安全結束手勢及清除過期工作，MUST NOT 殘留拖曳游標、失效 grab 或對已銷毀 widget 呼叫而向使用者拋錯。

視窗仍可顯示時 SHALL 在最新有效視野完成必要收尾；不可顯示時 SHALL 延至既有恢復流程依最新狀態重畫，MUST NOT 因收尾自行恢復、提升或搶取視窗焦點。純滑鼠離開畫布但中鍵仍按住且有效事件仍可接收時，SHALL 保持手勢，不能當成工具取消。生命週期收尾 MUST NOT 提交／取消原工具草稿，既有獨立關閉／取消命令的效果照原規則執行。

#### Scenario: 拖動中篩選或幾何改變

- **WHEN** 舊移動尚待處理時，角色／高程、正式幾何、來源或工具內容更新
- **THEN** 舊 callbacks SHALL 失效，場景及命中 SHALL 使用最新資料
- **AND** 原操作應保留的 viewport／selection／工具狀態 SHALL 保留，不被舊手勢覆寫

#### Scenario: 縮放或 resize 中斷平移

- **WHEN** 平移中發生滾輪縮放、雙擊中鍵顯示全部或畫布尺寸變更
- **THEN** 系統 SHALL 結束舊平移並套用該操作原本的視野規則
- **AND** 後續舊移動及放開 MUST NOT 覆蓋新的 scale、bounds 或尺寸

#### Scenario: 畫布外放開與失焦

- **WHEN** 拖曳離開畫布後放開中鍵，或手勢中 Preview 失去操作焦點
- **THEN** 手勢 SHALL 安全結束，可顯示時 SHALL 完成必要收尾，且後續普通滑鼠移動 MUST NOT 繼續平移
- **AND** 不得搶回焦點或破壞既有對話框 grab

#### Scenario: 隱藏後再開與銷毀

- **WHEN** 手勢中 Preview 最小化、Review 暫停或關閉，且已有待執行更新
- **THEN** 舊工作 SHALL 安全失效，不自行恢復視窗或向使用者拋錯
- **AND** 若稍後按既有入口再開， SHALL 依當時最新選取及場景恢復，不重播舊拖曳

### Requirement: 平移只改變可丟棄的顯示狀態

平移、跨區更新、收尾及其中斷 MUST 只改變 Presentation viewport、游標、render 與命中投影。系統 MUST NOT 因平移變更辨識結果、工程幾何、高程／角色分類、ReviewItems、messages、確認、排除、修補決定、座標系設定、清單內容／選取、編輯草稿、Project、Solver input、dirty 或持久化 payload；不得執行辨識或 Solver。新快取 MUST NOT 跨 live Review session 復用或保存至本機偏好／Project／paused Review。

目前停用的設計分區標註 SHALL 保持停用；本 capability MUST NOT 修改 Main 預覽或匯出行為。

所有 Tk 圖元 mutation SHALL 在主執行緒完成，MUST NOT 為平移／重建建立巢狀事件迴圈或呼叫 `root.update()`。Release 的正常完整重畫 SHALL 正規化最終畫面，但 MUST NOT 以之為理由容許拖動中顯示錯誤內容或使用 stale hits。

#### Scenario: 正常拖動與中斷無正式資料副作用

- **WHEN** 完成正常平移、跨區移動、放開或僅因生命週期中斷手勢，且沒有獨立工程命令
- **THEN** 操作前後的正式 Review／Project 序列化、selection、工具草稿及 dirty SHALL 相同
- **AND** 不產生辨識、Solver 或額外清單／面板刷新，不恢復停用標註

#### Scenario: 新 session 不復用舊快取

- **WHEN** Review 暫停或結束後建立新 live session，即使 DXF fingerprint 相同
- **THEN** 舊平移狀態、原生 item identity、排程及命中快取 MUST NOT 被新 session 使用
- **AND** 保存格式及既有顯示偏好 SHALL 保持不變
