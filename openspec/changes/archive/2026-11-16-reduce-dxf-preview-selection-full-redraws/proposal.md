# 減少 DXF Preview 選取造成的全場景重建

## 閱讀導航

- **P0 現在必讀（3 項）**：本文件「快速摘要／現況與目標」、「In Scope／Out of Scope」、「What Changes／待決事項」，即可決定方向；先跳過 design 的程式索引及量測細節。
- **P1 實作前閱讀**：[design.md](design.md) D1～D6；[構件選取 delta](specs/dxf-review-member-selection/spec.md) R1；[局部刷新 delta](specs/dxf-review-preview-local-refresh/spec.md) R2～R6；[tasks.md](tasks.md) 對應階段。
- **P2 需要時再讀**：主規格 `dxf-review-layer-visibility` 的最小聚焦／候選資格、`dxf-review-preview-pan` 的命中／中斷、`dxf-column-association-repair` 的 overlay lifecycle。前一 change `fix-dxf-preview-interaction-refresh` 已封存，其歷史證據、Solver、recognition、schema 與工具工程算法可先跳過。

術語：FULL_SCENE 是刪除並重建整個預覽；overlay 是選取框、候選標記或工具提示；hits 是螢幕命中資料；PreparedPanScene 保存 M2 的基礎預載內容及裁切依據。Base coverage 是基礎圖面仍足以安全平移的證據；overlay inventory 是準備當時的提示圖元清冊，局部更新後不必與它逐筆相同。精確適用條件見 R1／R2，B2 重用及 fallback 見 R4。

## 快速摘要

- 消除 selection／candidate／tool **純顯示更新**中沒有必要的 FULL_SCENE，確認畫面、hits、明細、Pan 快取及工具 lifecycle 等價；不承諾選取小於 50 ms。
- 固定視野且不改來源顯示資格的 member selection 可局部更新；一般清單選取會重新定位，因此仍保留 FULL。
- 選既有 CandidatePoint 與 candidate data 更新分開；pick 模式切換會改候選資格，本輪保留 FULL。
- 採 B2：合法 local 後保留仍有效的 base coverage；提示及命中成功更新、guard 合法採用且資源資格成立時，下次 Pan 直接重用，不僅因提示清冊不同先做 FULL。
- 正式幾何、工程判斷、明細去重、Column current choice／clear lifecycle、Pan 參數及 release final full 不變。本輪只產出規劃，停止等待 review。

## 現況與目標

| 操作 | Before：目前白箱確認 | After：本次目標 |
| --- | --- | --- |
| 固定 viewport 改選正式構件 | M2 將 candidate layer／selection flags 升 FULL | 保留來源／工程圖元及其 hits，只換該構件候選層、選取／關聯／待套用提示與明細 |
| 一般清單選取、問題／來源定位 | 明確要求 refit 或改 focus／來源顯示 | 保持 FULL、背景定位及焦點契約，不取消定位換取效能 |
| idle 中選既有候選點 | CANDIDATE_SELECTION 被升 FULL | 標記／必要暫時線／候選列局部更新；候選位置與資格不變 |
| pick begin／cancel、pick 中選點完成 | mode 改變 candidate eligibility | 保持 FULL；不把這些操作算為局部化成果 |
| idle 的 pending 交換／恢復／放棄 | selection flags 可造成 FULL | 正式模型不變時只更新待套用提示與必要端點互動 |
| 局部更新後立刻 Pan | 小更新透過 FULL 維護 prepared 一致性 | 局部及 press 前均無額外 FULL；coverage／資源資格成立時直接平移，release 保留一次 FULL；失敗案例另外揭露 |

## 主要流程

1. 由既有 controller／dialog 採用最新 UI 意圖，同步必要明細。
2. request 與 flush 均檢查是否只有已證明安全的顯示差異；合併 refit／正式更新時由 FULL 優先。
3. 安全者完成必要 overlay／hits／登記，重驗 base invariants 及必要資源資格，成功後只採用本 change 允許的 guard UI 差異，保留 base coverage；其他操作沿原 FULL／失效路徑。
4. 下一次 Pan 先完成待處理更新，符合 B2 時使用原圖面平移，coverage 不足或證據失敗才 fallback。zoom／正式 mutation 由原 FULL 接手，不額外新增 recovery FULL；release final full 不變。

## 不變事項

保留清單定位／焦點、hidden／not-created 最新意圖、選取明細單次完整刷新、候選與端點命中優先序及歧義處理。Column 修補仍讀 current choice，清除同步 native／scene indexes，保留 hide／reopen／replacement／apply／cancel／destroy 行為。純顯示不改正式 Review／Project、工程 geometry、確認／排除／修補決定、Solver input、dirty 或序列化資料。顯示政策及正式 mutation 仍由既有 owner 負責。

## Why

使用者提供的 Y1A audit 及既存量測指出選取仍有明顯延遲，且 M2 的防禦性 FULL 是共同成本之一。白箱確認已有局部 renderer 路徑，但不能只移除 escalation，因為 refit、focus、候選資格與 prepared 裁切仍須維持正確。

## What Changes

- **R1**：只對滿足局部條件的正式構件改選，將 FULL count 從 1 降至 0；保留來源／工程圖元 identity 與既有明細規則。
- **R2／R3**：idle 選既有候選點及 idle pending endpoint 草稿局部更新；候選重算、移除、模式資格改變不降級。
- **R4**：合法 local 保留 base coverage；目前提示清冊可不同，仍須正確登記、命中、層序及既有 world-tag move。成功 local 後才採用 guard，原 prepared native budget 5000／adoption ratio 4x 不變；無法證明時 fallback。
- **R5**：命中按受影響集合更新，局部圖元登記、刪除及疊放順序正確；既有 Column lifecycle 為硬邊界。
- **R6**：同條件驗收 total、FULL、native create/delete、overlay 更新及各類 hits rebuild；同時驗 local-only 與 local→immediate Pan，正常後者 FULL 僅來自 release 的 1 次，fallback 次數及成本另列，不排除樣本。

### In Scope

Class A（只有顯示差異）：固定有效視野、穩定正式資料及來源顯示下的 member 改選、idle 既有候選選取、idle pending swap／restore／cancel、對應 selection／association／temporary 提示。判斷以完整操作及最新狀態為準，不以 flag 名稱保證安全。Waler／Column／CornerBrace 的專用 overlay 目前已有直接局部路徑，本輪只驗相容性，不另改其刷新政策。

### Out of Scope

Class B：focus／role visibility／elevation filter／source visibility 改變的局部化，包括 source outline、general source visibility batching，以及 pick mode eligibility 改變。Class C：正式 geometry、workflow revision／result、coordinate system、Canvas size／scale、candidate store 重算及 source geometry 改變的局部化。

另外不處理 wheel zoom、resize、Resume、M1／M2 參數（10%／5000／4x）、8 ms timer、pan algorithm、release final full、cursor、selected detail duplicate、spatial index、image cache、D8～D11、C extension、recognition、Solver、schema、persistence、DesignZone annotation、renderer rewrite。只整合成功 local 的 base reuse／guard 採用與必要資源檢查，不新增 move subsystem、overlay model 或 renderer execution mode；Strategy A 的完整 prepared inventory 同步仍拒絕。

## Capabilities

### New Capabilities

- `dxf-review-preview-local-refresh`：R2～R6，候選／pending 顯示更新、base coverage 安全重用與 fallback、命中與圖層一致及可核對的效能驗收。

### Modified Capabilities

- `dxf-review-member-selection`：新增 R1「固定視野的純構件改選應保留既有基礎場景」；完整保留既有 detail requirement，只將其無條件保留 FULL 的條款改為依 R1 條件決定，不重新實作去重，也不改清單原有定位與 hidden／焦點契約。

## Impact

預期實作觸及 `dxf_import/dialog.py`（分類、flush、成功 local 的 guard 採用、資源資格與 pending Pan 整合）、`preview.py`（需要時補最小清除／登記及診斷）；`preview_pan.py` 的 base facts／mask／delta 優先沿用，不建立 candidate／selection／association／temporary 語意映射。`controllers.py` 的 selection flags 與 `candidate_points.py` 的 canonical store 優先保持；若為測試需要調整通知，僅限本範圍，不能改工程語意。

沿用 Presentation → Workflow／models 的架構，不改依賴方向、Domain／Solver 或正式 Workflow truth，不新增依賴、API、schema／migration。實作完成時僅視需要補充 Architecture／Workflow 中的顯示快取說明，本輪不改長期文件。

## 待決事項與重評條件

使用者已確認採用 B2，沒有待決產品規則；本輪只更新 planning，並未授權 apply。快取 stamp 及必要資源檢查的私有欄位布局是 Implementation Choice，須符合 design D1／D3 的資料邊界。若 Phase 1 無法證明 R1 與正常 FULL 等價，或發現 local overlay 進入 base culled groups，停止或安全 fallback，不繼續擴至 candidates／tools；不以放寬 focus、候選資格或改 Pan 算法解決。

工作期間偵測到外部操作已將前一 change 封存至 `archive/2026-11-15-fix-dxf-preview-interaction-refresh` 並同步 main specs。本提案已重新核對目前主規格：既有 detail requirement 有「selection FULL 保留」條款，故 member delta 以完整 MODIFIED requirement 明確將該條款改為依 R1 適用條件判斷，其去重及全部五個 scenarios 保留；Column lifecycle 主規格不變。本輪只改新 change 的 delta，不修改 main specs 或前一 change／archive。
