# DXF Review 角色／高程切換刷新優化

## 閱讀導航

| 優先級 | 要回答的問題 | 文件／段落 | 閱讀目的 |
| --- | --- | --- | --- |
| P0 現在必讀 1 | 這次改什麼？ | 本文「快速摘要」至「不變事項」 | 30 秒理解範圍 |
| P0 現在必讀 2 | 為何先保留完整重畫？ | [design.md](design.md) D1「分別選擇策略」 | 確認 Role／Elevation 的獨立決策 |
| P0 現在必讀 3 | 等待重畫時是否安全？ | [delta spec](specs/dxf-review-layer-visibility/spec.md) F3／F4 | 確認重複工作與互動邊界 |
| P1 實作前閱讀 | 如何落地與驗收？ | design D2～D6、delta F1～F7、[tasks.md](tasks.md) Phase 1～6 | 對照方案與驗證 |
| P2 需要時再讀 | 證據與完整矩陣？ | [白箱分析](evidence/analysis.md)「Role eligibility matrix」「Elevation eligibility matrix」「目前時序」「量測」 | 追溯 ownership 與數字 |

可先跳過：既有可見性 spec 的控制列尺寸／展開布局與偏好詳細 scenarios、Pan 的歷史實驗、recognition／Solver／schema specs。修改共用來源 helper 時才補讀既有外框與來源排除樣式規格；本輪不優化它們。

## 快速摘要

- 現在切換角色／高程，會先改舊圖元，之後完整重畫又刪除它們。當前 Y1A probe 每次看到約 1,115 次這類前段 `itemconfigure`。
- Role 與 Elevation **各自推薦 Strategy A**：確定走完整重畫時，只保留最新顯示意圖、最小互動失效處理與必要排程，由正常 renderer 一次建立最終畫面。未升 FULL 的既有一般場景局部層刷新保持原路徑。
- FULL 指「完整重建預覽」；prepared scene 指「為平移有限預載的圖元及裁切證據」。它不是完整的角色／高程顯示快取，不能直接視為可 local（只更新現有圖元）。
- 保留選取、最小 focus 提示、工具及草稿；等待 FULL 時不能用舊命中操作。效能目標是消除確定的重複工作，不承諾固定低於 50 ms，也不承諾 FULL 變零。
- 本輪只有 Planning。所有 implementation tasks 保持未勾選，完成 strict validation 與一致性審查後交由使用者 review。

## 現況與目標

| 項目 | Before：已觀察 | After：提案 |
| --- | --- | --- |
| Role | 改來源 visibility → COMPONENT_LAYER → M2 升 FULL → 刪除重建 | 改角色 truth／摘要 → 使舊互動失效 → 合併 FULL → 最終畫面 |
| Elevation | 改選值／選項 → 重複失效與來源 state → COMPONENT_LAYER／TEMP_LINE → FULL | 改選值／選項 → 最小互動失效 → 合併 FULL → 最終畫面 |
| 等待期間 | member hits 尚保留舊集合；不能假設 idle 排程先於下一次輸入 | 完成最新畫面前不消費 stale hits；不增加逐 item 舊場景改寫 |
| 局部資格 | source 預載可能存在，但 member 已在建圖前篩除 | 分開分類 V1／V2／V3；本次 Role／Elevation local gates 均關閉 |

## 主要流程

1. 使用者變更角色或高程，立即更新既有控制的最新值。
2. 讓尚未更新的圖面不接受錯誤命中，沿既有規則中斷舊 Pan。
3. 沿既有排程決定實際更新範圍；已需 FULL 時合併更新，不對即將刪除的舊場景做整批 visibility 投影。未需 FULL 的一般場景沿既有來源／工程層刷新。
4. 正常 renderer 採用最新 filter、selection、focus、tool 與 viewport，完成後恢復合法互動。
5. Preview 不可顯示時沿原生命週期延後；再開只畫最新狀態，不自行開窗或搶焦點。

## 不變事項

既有 Pan M1／M2、每側 10% margin、5000 native budget、4x ratio、8 ms timer、有位移 release final FULL、cursor parent ownership、member detail 去重、Column overlay lifecycle、Selection／Candidate／Pending B2 immediate Pan、R2／R3 z-order refinement 及停用的 DesignZone annotation 全部維持。

不改來源分類、工程高程規則、正式 Review／Project、recognition、Solver、確認／排除、schema／persistence、dirty 或清單行為。角色仍分第一／第二層圍令；高程仍依整數 mm 與當前可追溯投影。

## Why

已確定重建的舊場景仍先執行大量 visibility 寫入，增加切換成本；直接省略又會留下等待期間的互動風險。需要以目前 ownership 及可重現量測，定義最小、安全的刷新責任。

## What Changes

### In Scope

- Role 與 Elevation 分別採用 Strategy A；對已決定 FULL 的操作消除無最終貢獻的舊場景 visibility mutation，不把原本一般場景的局部層刷新一律升 FULL。
- 最新顯示意圖、member／error／candidate／pending 的互動一致性，以及 focus、selection、工具提示保留。
- M2 mask 保護、舊 Pan 中斷、完成切換後 immediate Pan、hidden／unmapped／replacement／destroy 的安全邊界。
- 規定局部刷新必須具備完整 native coverage、membership、filter eligibility 與 hit evidence；本次不新增 visibility local 執行路徑。
- 前後配對量測與正常 FULL reference 等價驗證。

### Out of Scope

Source Outline 開關優化、generic source visibility batching、source exclusion transaction 優化；Selection／Candidate／Pending local 重設計、cursor、z-order refinement、wheel zoom、resize 或 Resume 功能變更；Pan 演算法／參數／timer／release policy；spatial index、image cache、D8～D11、C extension、新 backend、renderer rewrite、dialog.py 大型重構；恢復 DesignZone annotation；Domain、recognition、Solver、工程高程、schema／persistence。既有共用路徑只作回歸保護。

## Capabilities

### New Capabilities

無；沿用既有顯示資格 capability，避免另建重複的 visibility 真相。

### Modified Capabilities

- `dxf-review-layer-visibility`：增補 Role／Elevation 刷新等價、FULL 前去重、等待期間安全、局部資格證明、Pan／生命週期及效能驗收要求；不改既有資格判斷。

## Impact

預期 production 主要修改 `dxf_import/dialog.py` 的顯示切換、命中入口與排程協調；`preview.py` 既有 scheduler 作為沿用邊界，預期不需改；`preview_pan.py`／`preview_visibility.py` 作為只讀契約，預期不改。實作時新增／調整最接近的 Preview visibility、elevation、interaction／prepared、selection／layout 測試，不新增依賴或持久化欄位。

沿用現有 Architecture；不改 Domain／Solver truth。實作完成後才在 `docs/WORKFLOW.md` 更新「DXF Preview 高程顯示／中鍵拖曳」中的刷新時序；本輪不改長期文件或 main specs。

## 決策狀態與重新評估條件

無待決的產品行為問題；目前不構成產品 Blocking。待實作驗證的是互動同步邊界與實際節省時間，不能把本輪舊版本基線當作 Strategy A 已驗證。

Role／Elevation 的 local gate 獨立且均為關閉。若未來能證明某一類 V1／V2 的完整 coverage、membership、focus 與 hits，須先另行更新並 review 本 change 的設計／規格／tasks，再授權該 local 實作；不能由 Role 的證據自動放行 Elevation。A 若消除寫入但總延遲改善有限，應如實列限制，不擴張至 C 或 renderer 重寫。
