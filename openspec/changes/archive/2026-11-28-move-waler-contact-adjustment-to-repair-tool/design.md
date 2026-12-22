# Design：DXF 圍令接觸位置修補與寬度提醒

## 閱讀導航

| 優先度 | 實作者要理解的內容 | Decision／文件 | 何時閱讀 |
| --- | --- | --- | --- |
| P0 | 修改工具如何綁定 target，避免切換選取後改錯圍令 | D1 | 實作入口、視窗與 apply 前必讀 |
| P0 | 三種寬度由誰擁有，如何避免互相覆寫 | D2 | 實作顯示與提醒前必讀 |
| P0 | `> 1 mm` 比較如何只保留一套 | D3 | 修改 Domain helper 與兩個 UI surface 前必讀 |
| P0 | 如何沿用既有 preview／apply transaction | D4 | 修改 workflow 呼叫與 overlay lifecycle 前必讀 |
| P1 | 舊 decision、Pause／Resume 與 schema 如何保持相容 | D5 | 修改 restore／replay 附近程式或測試時閱讀 |
| P2 | 測試與長期文件更新邊界 | D6 | 收尾與驗證時閱讀 |

可先跳過 Solver、材料搜尋、成果歷史、DXF 輸出與 recognition pipeline；本 change 不修改這些模組。

## 方案摘要

```text
Waler source_width --------------------+
                                       +--> 共用寬度比較 --> 工程資料／修改工具提醒
resolved design material --> B width --+
                                       |
WalerContactReviewState.adopted width -+

選取正式 Waler
  --> 修改工具按鈕
  --> 固定綁定 target 的單一調整視窗
  --> 草稿四欄
  --> 既有 pure preview + overlay
  --> 既有 workflow 重新規劃並原子 apply
```

本 change 中，「圖面寬度」是 Waler recognition 保存的可靠 `source_width`；「採用寬度」是 `WalerContactReviewState.adopted_waler_width_mm`；「設計型式寬度」是目前 Review 設計設定所解析材料斷面第二尺寸 B。三者只在 Presentation 組合成比較結果，不互相回寫。

## 決策對照

| Decision | 選擇 | 原因 | 影響 spec | 對應 task group |
| --- | --- | --- | --- | --- |
| D1 | 以「修改工具」按鈕開啟固定 target 的專用視窗 | 符合既有 repair tool 心智模型，避免工程資料刷新時改動草稿 | `dxf-waler-contact-adjustment`「圍令接觸位置調整必須由修改工具明確進入」 | 2 |
| D2 | 保留三個 owner，不新增合併欄位 | 圖面事實、人工幾何 decision、設計材料用途不同 | 三份 delta 的資料分離 requirements | 1、3 |
| D3 | 擴充既有 pure width comparison 為中立共用 helper | 保證支撐、圍令與兩個 UI surface 使用同一 `1 mm` 邊界 | `support-design-zone-settings` modified requirement | 1、3 |
| D4 | UI 只呼叫既有 preview／apply use case，apply 仍從最新 state 重算 | 保留原子提交與全部工程 hard constraints | `dxf-waler-contact-adjustment` 入口及既有主規格 | 2、4 |
| D5 | 沿用現有 Review debug／manual replay 欄位，不升 schema | 入口搬移不應改 durable contract | `dxf-waler-contact-adjustment`「既有採用值在新入口恢復」 | 4 |
| D6 | 以 focused GUI／pure helper／workflow tests 驗收，再跑 Review regression | 同時覆蓋顯示、邊界與無副作用 | 三份 delta 全部 scenarios | 1～5 |

## Context

動機與使用者可見範圍見 [proposal.md](proposal.md)。目前 `dxf_import/dialog.py` 在 Phase 3 工程資料附近建立 `waler_contact_frame`，其四個 Entry 直接呼叫 `DXFReviewWorkflow.preview_waler_contact_adjustment()` 與 `apply_waler_contact_adjustment()`。Preview 保存在 Dialog runtime，overlay 畫在主 Canvas；apply 會由最新正式結果重新規劃並一次提交。

`WalerContactReviewState` 已保存 baseline、原始／採用背填與原始／採用寬度；`contact_displacement` 仍以兩組差額相加。Review design state 另負責分區與型式材料；`bracing_optimizer/domain/section_width.py` 已提供 H 斷面 B 尺寸解析及 `1 mm` 非阻擋比較，但目前 API 與顯示只以支撐命名。

架構約束如下：

```text
DXF Presentation (dialog.py)
        |
        +--> pure width comparison (Domain)
        |
        v
DXFReviewWorkflow
        v
existing Waler adjustment planning / models
```

Presentation 可以組合目前選取、resolved design 與 Review state 作顯示，但不得自行實作位移公式或 geometry validation。Domain helper 不依賴 DXF models 或 Tkinter。Workflow 繼續是 live Review mutation boundary。

## Goals / Non-Goals

**Goals:**

- 讓一般工程資料保持唯讀，將會改正式幾何的尺寸操作收進明確的修改工具。
- 保留目前四欄、preview overlay、影響摘要與 apply semantics。
- 讓支撐與圍令共用相同寬差比較資料結構及 `> 1 mm` 邊界。
- 讓工具固定綁定開啟時的 Waler，避免主畫面選取變更造成 target drift。
- 保證舊尺寸 decision 不因 UI 搬移而改值或重複套用。

**Non-Goals:**

- 不把提醒升級為 validation message 或 blocking problem。
- 不修改 Waler recognition、材料 resolver、位移公式或 downstream geometry 算法。
- 不新增跨 Project 保存的 UI 草稿、第二份尺寸 state 或新的 schema 欄位。
- 不讓採用寬度與材料型式自動同步。

## Decisions

### D1：專用修改視窗固定綁定開啟時的 Waler

在「修改工具」的幾何操作列新增「圍令接觸位置調整」按鈕。按鈕資格由目前選取正式 Waler、對應 `WalerContactReviewState` 及既有 pending／workflow guard 決定；不合格時 disabled，原因沿修改工具既有 tooltip／status 呈現方式顯示。

按下後建立單一專用 Toplevel／tool window。Window 保存 operation-local `target_waler_id` 與四個 Entry 草稿；主 Review 之後切換選取不會改寫 target 或草稿。標題持續顯示 target ID。再次對同一 target 開啟時 focus 既有 window；對另一 target 開啟前先關閉或明確替換前一個 window，避免同一 Dialog 同時擁有兩份 overlay／apply draft。

Preview、apply 與 close 都使用 `target_waler_id`，不再於執行當下呼叫 `_selected_member()` 決定 target。每次 preview／apply 仍從目前 `world_result` 解析同一 Waler 與 review state；target 不存在或已不合格時拒絕、清除 preview overlay、保留 live state。Apply 成功後刷新 Review、重讀 target 最新值並關閉或重建工具，不能讓舊 draft 假裝仍適用。

被拒絕的替代方案：

- 將四欄直接嵌入「修改工具」長駐區：會持續占用右側空間，且既有 selection refresh 容易讓草稿靜默換 target。
- 繼續留在工程資料區、只加標題：仍混合唯讀資料與幾何 mutation，沒有解決使用者心智模型問題。

### D2：三種寬度維持各自 single source of truth

| 語意 | Single source of truth | 可否由提醒修改 |
| --- | --- | --- |
| 圖面寬度 | 目前正式 Waler 的可靠 `source_width`／`source_width_state` | 否 |
| 採用寬度 | 對應 `WalerContactReviewState.adopted_waler_width_mm` | 只能由修改工具草稿明確 apply |
| 設計型式寬度 | Review design resolver 得到的 form material，再解析 B 尺寸 | 只能由設計分區與型式交易修改 |

工程資料直接讀 Waler source fact 與 resolved design；修改工具直接讀 target review state，另以 source fact／resolved design 建立只讀比較。不得把 `original_waler_width_mm`、`adopted_waler_width_mm` 或 `material_spec` 回寫到 `source_width`。也不得因來源值 unknown 而用其他兩值填補。

這可避免目前已證明的 drift 被隱藏：幾何可以按採用 `400 mm` 修補，同時材料仍為 H350×350；系統要顯示差異，而不是代替使用者決定哪個值正確。

被拒絕的替代方案：

- 以材料寬度自動覆蓋採用寬度：會在換型式時造成未預期幾何 mutation，破壞設定交易與 adjustment transaction 邊界。
- 以採用寬度改寫材料：材料規格還決定料長與統計，單一寬度不足以安全選料。

### D3：共用中立的 pure width comparison

`section_width.py` 保留既有 `SUPPORT_DESIGN_WIDTH_WARNING_TOLERANCE_MM = 1.0` 數值語意，但提供角色中立的比較入口，例如 `compare_member_width(source_width, comparison_width)` 或等價 API，回傳正規化後的兩值、絕對差與 `match／mismatch／not_comparable`。既有 `compare_support_width(source_width, material_spec)` 可保留為相容 wrapper，或在所有內部 caller 一次轉換後以 alias 維持舊 import；不得複製第二個 `1.0` magic number 到 Dialog。

設計材料比較先用既有 `section_plan_width_mm(material_spec)` 解析 B，再送入共同 numeric comparator；採用寬度比較直接把 target source width 與 adopted width 送入同一 comparator。Presentation 只負責依 status 格式化文字與黃色 style。

兩個提醒分別計算：

```text
abs(source_width - adopted_width)
abs(source_width - design_width)
```

不計算 `abs(adopted_width - design_width)` 作為替代。無法比較時保留各自狀態；一項 unknown 不阻止另一項顯示有效結果。

### D4：沿用既有 adjustment planning 與原子提交

不修改 `plan_waler_contact_adjustment()`、`apply_waler_contact_adjustment()` 的位移、Brace baseline、intersection、diagnostic 或 derived rebuild 演算法。Tool draft 變更時清除舊 preview plan／overlay並 disable apply；按 preview 後呼叫既有 workflow preview，只有 `plan.can_apply` 才 enable apply；按 apply 時呼叫既有 workflow apply，讓它從最新 live state 重算。

Window close 必須清除 temporary overlay、preview plan 與 operation-local variables，但不呼叫 workflow mutation。Preview 詳情視窗可沿用既有 formatter；其 parent 應綁修改工具或主 Review，避免主視窗關閉後留下 orphan window。

寬差提醒與 `can_apply` 完全分離。黃色 reminder 不加入 `ValidationMessage`、不進 `messages`、不影響 `review_item_can_be_confirmed()` 或 `can_import`。

### D5：Persistence 與 backward compatibility 不變

現有 debug／Review state 已保存 Waler contact review values，restore 會用同來源重播 adjustment。新 UI 開啟時從 replay 後的 `world_result.waler_contact_reviews` 讀值，因此不需要 migration、版本提升或 compatibility adapter。

實作不得在畫面建構時重新呼叫 initialization 來覆蓋 replay 值。Same-source Resume 應看到既有採用值及由該值形成的目前幾何；只開窗不增加 displacement。Changed-content recovery、manual endpoint baseline 語意與舊 override 相容規則沿主規格。

Rollback 為 UI 變更回退：因 schema 與 durable state 未變，可恢復舊入口而不轉換使用者資料。若新版已保存 Project，再用舊版開啟，仍依原既有 schema contract 處理。

### D6：驗證分層

1. Domain focused tests 驗證 `= 1.0`、`> 1.0`、非有限、非正與材料解析。
2. DXF Review GUI tests 驗證工程資料唯讀、修改工具 button eligibility、固定 target、四欄 prefill、兩提醒同時顯示及 close no-op。
3. Waler adjustment tests 保留並擴充 preview purity、apply atomicity、saved replay 不重複位移。
4. 執行直接相關 Review／design settings regression；若改到 boundary import，再跑 `test_dxf_module_boundaries.py`。

## Architecture Alignment

本 change 沿用既有 Architecture，不新增 layer 或反向依賴。

- **Presentation**：`dxf_import/dialog.py` 建立 tool window、讀取已解析資料並格式化提醒；不推導位移或材料政策。
- **DXF Application workflow**：`DXFReviewWorkflow` 繼續提供 preview／apply use case 及 live mutation boundary。
- **DXF models／pure operations**：`WalerContactReviewState` 與既有 adjustment planner 繼續擁有尺寸 decision 及幾何規則。
- **Domain**：`section_width.py` 提供不依賴 DXF／Tkinter 的 pure comparison；Presentation 與設計對話共用。
- **Algorithms／Infrastructure**：無變更。

依賴方向保持：

```text
DXF Presentation --> DXFReviewWorkflow --> DXF pure operations / models
       |
       +--> Domain width comparison
```

沒有建立 `Domain -> DXF`、`Algorithms -> UI` 或 `Domain -> Infrastructure` 依賴。因未新增跨 layer contract 或 package dependency，預期不需新的架構 boundary；若實作為共享 helper 新增錯誤 import，現有 boundary test 應直接阻止。

## Risks / Trade-offs

- **[Risk] Tool window 綁定 target，但主 Review 在背景重建 result** → Preview／apply 每次用固定 target ID 對最新 state 重驗；target 失效即拒絕並清除 overlay。
- **[Risk] 工程資料與修改工具顯示不同的設計比較** → 兩者消費同一 pure comparison outcome，不各自寫 tolerance 或解析器。
- **[Risk] `source_width` 與 contact review 的 original width 已有歷史差異** → 明確以 Waler reliable `source_width` 作提醒基準，原始／採用欄位仍只服務既有 displacement contract；兩者都顯示，不偷偷校正。
- **[Risk] Close 後 temporary overlay 殘留** → window close protocol 必須集中呼叫既有 preview cleanup，並加 GUI lifecycle test。
- **[Trade-off] 黃色提醒不阻擋明顯不一致** → 符合使用者已確認與既有支撐政策；工程決策仍由使用者透過型式設定或修補工具明確完成。

## Migration Plan

1. 先加入中立 width comparison 與 focused tests，保留舊 support API 相容。
2. 在工程資料加入 Waler 唯讀圖面／設計寬度呈現。
3. 建立固定 target 的修改工具入口及 window，移除原工程資料區可編輯 frame。
4. 接回既有 preview／apply／overlay cleanup，補齊 replay 與 no-op 測試。
5. 通過 focused regression 後更新 `docs/DOMAIN.md` 的寬度語意與 `docs/WORKFLOW.md` 的入口描述；Architecture 若實作未改責任則不需改寫。

本 change 無資料 migration。Rollback 可還原 Presentation 與 helper caller；既有 Review／Project 資料不需降版或轉換。
