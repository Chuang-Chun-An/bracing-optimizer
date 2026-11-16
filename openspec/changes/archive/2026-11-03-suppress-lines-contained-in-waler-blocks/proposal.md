# 圖塊重複幾何：只略過完整包含且與來源邊界等價的散線

## 閱讀導航

| 優先序 | 文件與段落 | 要回答的問題 |
| --- | --- | --- |
| P0 現在必讀 1 | 本文「快速摘要」至「不變事項」 | 必須通過哪些條件才會略過？ |
| P0 現在必讀 2 | 本文「已確認決策與保守邊界」 | 保護優先序、高程不參與與排除後行為為何？ |
| P0 現在必讀 3 | [新規格](specs/dxf-waler-block-line-suppression/spec.md)「散線還必須與圖塊實際有限邊界等價」與「已有獨立資料的來源必須保留」 | 如何證明重複幾何，如何保護舊資料？ |
| P1 實作前閱讀 | 本文與 [設計](design.md)「來源分類與既有工程流程的責任邊界」、D1～D6、[任務](tasks.md) | 唯一新增例外與既有工程責任如何分開？ |
| P2 需要時再讀 | [組別 delta](specs/dxf-waler-level-groups/spec.md)、主規格 `member-elevation-connections`、`member-elevation-persistence` | 查既有工程高程及保存契約；Solver、Brace／Joist 辨識可先跳過。 |

## 快速摘要

- 問題：Y05 第三層 DAF 邊界另有三條重複 LINE；目前它們與外側兩條線一起分組，產生另一個有問題的散線候選。
- 採 A 方案：僅略過同用途、沒有既有獨立資料、100% 在圖塊可靠有限區域內，且與圖塊第一輪實際有限邊界線段幾何等價的頂層 LINE。完整包含只是必要條件，不能單獨決定略過。
- 優先序固定為「既有獨立／人工／保存來源資料 > 自動重複幾何略過 > 一般散線辨識」。內部不重合的線保留；有問題的既有設定也受保護。
- 高程、材料及 contact face 完全不參與本項略過資格。LINE 自己已有高程紀錄時，只因它具有獨立來源資料而受保護，不讀取其值／狀態來判定等價。
- 圖塊自身只分析一次；不併入散線、不改來源身分／外緣／端部／軸線。人工排除圖塊仍保留其原始幾何事實，已符合全部條件的重複線不復活。

術語：**散線**是不屬於頂層圖塊的獨立 `LINE`；**有限區域**是圖塊第一輪自身外緣與端部界線圍成的實際區域；**幾何等價**是與一條實際已確認有限 boundary／envelope segment 的端點及雙向覆蓋相符，允許方向反轉與數值尾差；**自動略過（AUTO_SUPPRESS）**是不建立該 LINE 的獨立候選，不是刪除 DXF 或人工排除。

## 現況與目標

| 現況／被修正的規劃 | 目標 |
| --- | --- |
| 原規劃將整條位於圖塊內的未受保護 LINE 一律略過 | containment 必要但不充分；仍須證明與實際有限邊界等價，內部其他線保留 |
| 原規劃要求圖塊有效高程，並為排除圖塊設高程資格特例 | 完全移除 suppression 高程資格；不建立或啟用高程，不解除原工程驗證 |
| Delta 大段重述已成立的高程工程契約，容易被當成新實作範圍 | 只引用正式主規格；本案僅新增 raw-source 重複 LINE 例外，不新增工程高程政策 |
| DAF 旁五條散線形成約 28 mm 候選 | `D8D／DA3／DA8` 因邊界等價且完整包含而略過；`D8E／DA9` 保留 |
| 欲吸收重複線可能改變圖塊來源集合 | 不吸收、不重跑；DAF 來源保持 `DAF`，約 358 mm 寬度及來源軸不變 |

## 主要流程

1. 僅對本 capability 支援的獨立頂層 LINE 作以下判斷。
2. 有任何既有 independent／manual／persisted source facts → **PROTECTED**，保留 LINE，原 validation 繼續；無效／失配／碰撞／待確認資料亦同。
3. 與 root INSERT 非相同合法 Waler source usage／group → 保留。
4. root 自身第一輪無法建立唯一可靠有限 source envelope → 保留。
5. LINE 非 100% 位於該實際區域內或邊界上 → 保留整條，不切段。
6. LINE 不與該 root 第一輪實際已確認的有限 boundary／envelope segment 幾何等價 → 保留。只容許 `NUMERICAL_GEOMETRY_PRECISION_MM = 1e-6 mm`，不用接近搜尋補成等價。
7. 全部通過 → **AUTO_SUPPRESS**；保留 original DXF／source／debug trace，不建獨立 candidate／member／高程 subject，不加入 block handles，不建立人工 exclusion，不回流。未略過線走既有 loose-line recognition；圖塊重用首次結果。

以上資格不讀取高程值／狀態、材料或 contact face，也不以圖塊 active／excluded 決定原始幾何是否存在。

## 不變事項

- 第一輪外緣／envelope 演算法、一個 root 最多一支 Waler、HATCH／MLINE／POLYLINE 及其他構件辨識均照舊。
- 不改 50 mm grouping／dedup、25 mm collinearity、5 mm topology recovery；這些容差亦不得擴大本項略過。
- 不改 contact-face、材料辨識、高程工程契約、人工 exclusion lifecycle 或 Solver。工程流程的 elevation eligibility 不新增、不刪除、不重定義，不重排 elevation／geometry validation，missing／collision／requires_review 依既有處置。
- 不把 LINE 加入 block `source_handles`，不建立 owner／附屬來源，不改 Project rows、Project／Review schema、正式 DXF 或 completed Project Open／Save。
- 自動略過不是全圖成功保證；未略過來源的錯誤照舊存在。

## Why

人眼看見的同一條圖塊邊界，可能由獨立 LINE 再表達一次。只略過能證明是圖塊有限邊界重複表示的原始線，能減少重複候選，又可避免吞掉剛好在範圍內的另一條線。

## What Changes

- 在散線分組前加入 protection → same usage → reliable envelope → containment → geometry equivalence 的固定判斷。
- containment 改為必要條件；移除「內部未重合線也略過」及所有 suppression elevation eligibility。
- 凍結圖塊一次來源結果；active／excluded 圖塊皆由原始幾何提供可重建證據，不恢復被排除圖塊的工程效果。
- 診斷可追溯 LINE、matched root／boundary fact、兩項幾何判定、略過原因及 root 是否 excluded。

## Capabilities

### New Capabilities

- `dxf-waler-block-line-suppression`：保護既有來源後，只自動略過完整包含且與圖塊實際有限邊界等價的頂層 LINE，定義追溯及保存續作。

### Modified Capabilities

- `dxf-waler-level-groups`：在「不同組的來源不得被去重合併」只新增 raw top-level LINE 的有限例外；既有 group／source identity 保護保留，其他 consolidation／HATCH／dedup／工程高程行為僅引用現行正式契約，不列為本案新增實作或新增工程驗收。

## 範圍

**In Scope**：頂層 LINE 與圍令 root INSERT；相同合法用途、完整既有資料保護、唯一可靠有限區域、完整包含、實際有限線段等價、一次辨識與分流、不回流、追溯、排除／恢復及記憶體／磁碟續作，與第三層局部及既有素材的未來回歸驗收。

**Out of Scope**：圖塊內所有線的 ownership；向外搜尋近線；部分重疊、短子段或多條邊臨時拼接成等價；吸收／修復／擴張圖塊；新外緣演算法；其他圖元型別的略過；舊獨立構件清理；UI restore 操作；schema migration；高程／材料／接觸面／Domain／Solver 規則變更。

## 來源分類與既有工程流程的責任邊界

| 問題 | 責任與本案 scope |
| --- | --- |
| A. 原始 LINE 是否重複表達 root INSERT 自身幾何？ | 本案唯一新增的 source-destructive exception；只依 protection、合法用途組、可靠 finite envelope、containment、實際有限邊界等價，完全不讀 elevation value/status |
| B. 獨立 source／member 的整合、duplicate、overlap、competition、connection 或工程高程？ | 全部沿現行主規格；本案不新增／移除 gate、不重新定義 eligibility 或重排 validation，也不改既有缺值／碰撞／待確認處置 |

既有工程責任由主規格 `member-elevation-connections`「來源整合須保留高程隔離並取消來源拆分入口」、「同高程是必要條件而非連接保證」、「候選與方向證據只能使用同高程構件」，以及 `dxf-rc-waler-hatch-recognition` 的 HATCH claim、`dxf-waler-overlap-diagnostics` 的 overlap／competition 契約持續定義。這些已成立的規則不在本案重寫，也不因移除重複 Delta 文字而撤銷；相關既有測試只作受影響範圍的回歸保護。

## 已確認決策與保守邊界

- 權限：**existing independent／manual／persisted source facts > automatic block geometry suppression > ordinary loose-line recognition**。LINE 的 member identity、binding、高程紀錄（不論數值／狀態）、人工線／材料／確認／排除、保存來源及複合來源成分等均受保護；invalid／mismatched／colliding／requires_review 資料不能被當成不存在。
- 高程完全不參與 suppression eligibility；不比較、補零、建立 subject、啟用既有紀錄或更改 compatibility，既有高程驗證仍有效。LINE 的高程紀錄僅作「存在獨立資料」的保護證據。
- 沒有唯一可靠區域或實際匹配線段時保留。邊界算內部，但只有有限範圍雙向等價才可略過；內部斜線、內部平行線、部分延伸線均保留，不用材料／layer name／W* 或最近距離猜測。
- 圖塊排除只停用正式 member、連接、contact-face 及材料工程效果；原始 root／用途／可靠來源幾何仍可證明重複表示。符合全部條件的 LINE 不因排除而復活，不改 `excluded_sources`，不建 owner。
- 來源內容、用途或保護事實改變時依新輸入重建；略過不是永久刪除。
- 前次規劃收斂只修改本 change 的五份 planning artifacts；使用者後續已明確啟動 apply，本次實作與驗證結果見下方「實作狀態」。apply 不自動執行 sync／archive。
- 目前沒有待決工程問題；若實作必須放寬等價、丟棄既有資料或改保存格式，須先回報並修訂規劃。

## Impact

- 影響 `dxf_import/importer.py` 的來源準備、DXF 純幾何包含／等價操作、Workflow 的既有來源保護投影與 debug；實作及對應測試已完成。
- 沿用 `Presentation → DXFReviewWorkflow → pure operations → models/geometry`，不新增反向依賴或高程資格服務。實作回歸通過後已更新 Architecture 的有限來源例外與 Workflow 流程。
- 這是 DXF Recognition Engineering Policy；未更改 Domain 的高程必要條件、材料工程限制或 Solver 政策，不新增 dependency／schema。

## 規劃狀態（apply 前紀錄）

**READY FOR APPLY**。本輪 scope 收斂已通過 strict planning validation 與五份文件的一致性核對；唯一新增行為限於 raw top-level LINE 重複幾何略過，既有工程高程責任僅引用正式主規格，不新增／刪除 gate 或重排 validation。已鎖定的 suppression Requirements 與 35 個 Scenarios 保持不變；level-groups 的 7 個既有 Scenario 名稱依完整取代規則保留，內文收斂為正式契約引用。目前無 Blocking／待決工程問題。

以上為規劃收斂時的紀錄，完成實作情形以下方狀態為準。

## 實作狀態

**IMPLEMENTATION COMPLETE**。[tasks.md](tasks.md) 21／21 項完成；選定 425 個測試、架構邊界、pylint errors-only 與 OpenSpec strict validation 通過。需求／情境／設計對照及素材差異詳見 [verification.md](verification.md)。

第三層三條重複 LINE 略過、兩條外側 LINE 保留；DAF 約 358 mm 與來源身分不變。剩餘兩線的原辨識失敗照舊，既有獨立來源繼續保護。本次沒有重建 EXE、同步主規格或 archive。
