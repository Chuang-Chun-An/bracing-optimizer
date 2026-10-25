# Design

## 閱讀導航

- **現在必讀**：Decision 1、2、3；它們共同決定角色可見性的 single source of truth、來源／工程構件的組合規則，以及 selection／hit testing 不漂移的方式。
- **實作 `dxf_import/dialog.py` 前閱讀**：Decision 1、2、4、5；涵蓋 UI 控制、render request、viewport 與 UI preference 相容。
- **實作 `dxf_import/preview.py` 前閱讀**：Decision 3；只在需要穩定角色 tag／index 時修改 renderer boundary。
- **修改 error source selection 時條件式閱讀**：Decision 3 與 `dxf-review-preview-error-selection` 的「圖面可選取未解析錯誤來源」。
- **可先跳過**：Migration Plan 的 rollback 細節與 Rejected Alternatives；只有發生 preference 相容問題或方案需要重評時再讀。

## 方案摘要

可見性仍完全屬於 DXF Presentation。`DXFImportDialog` 保存一份以 canonical role 為 key 的 UI-only map，所有畫面繪製、Canvas state、hit index 與 fit bounds 都經過同一套 pure visibility predicate；`DXFReviewWorkflow` 與 `DXFImportResult` 維持不變。

```text
本機 UI preference
      ↓ sanitize／fallback
role_visibility + show_source
      ↓ single visibility predicates
source geometry／source text／engineering members
      ↓
Canvas state + member hits + error-source hit index + fit bounds
```

本 change 中：

- **role visibility**：八種 canonical role（`waler`、`strut`、`brace`、`column`、`beam`、`corner_brace`、`continuous_wall`、`auxiliary`）各自的布林 UI preference。
- **engineering role**：會形成正式 member 的前六種角色。
- **source-only role**：只以來源內容呈現的 `continuous_wall` 與 `auxiliary`。
- **base content**：受角色開關控制的一般來源或工程構件；selection／focus overlay 不屬於 base content。
- **existing render eligibility**：現有 Preview 流程依 source exclusion、ignore、formal／provisional、manual repair、diagnostic drawing、確認狀態及各工具規格判定內容是否可繪製的結果；本 change 不重新定義這些規則。
- **focus exception**：既有 `focus_handles` 要求即使 base source 被 Presentation 開關隱藏仍顯示的最小來源集合；前提是該來源先通過 existing render eligibility。
- **active tool overlay**：目前正在執行的既有 candidate selection、起終點修改、manual repair 或 adjustment 工具為完成當次互動所需的 candidate／temporary 提示。

## 決策對照

| Decision | 影響的 spec Requirement | 對應 task |
| --- | --- | --- |
| Decision 1：以 canonical role map 作為唯一 UI truth | 各構件角色可獨立顯示或隱藏；顯示切換不得改變 Review 真相 | 1.1、1.2、2.1 |
| Decision 2：角色可見性只追加於既有 render eligibility | 角色可見性只能作為既有顯示資格的額外篩選；工程構件與來源外框使用一致的角色篩選 | 1.2、2.2、2.3 |
| Decision 3：繪製、命中與 overlay 共用一致投影 | 選取與錯誤定位可保留最小聚焦提示；candidate／temporary overlay 只保留既有工具語意；隱藏內容不得保留圖面命中 | 2.2、2.3、2.4、3.1、3.2 |
| Decision 4：以獨立顯示區重整 Preview 控制 | 各構件角色可獨立顯示或隱藏 | 2.1、4.1 |
| Decision 5：在既有 UI state 中增量保存並保留 legacy fallback | 顯示偏好須向後相容 | 1.1、4.2 |

## Context

動機與使用者可見範圍見 [`proposal.md`](proposal.md)。目前 `DXFImportDialog` 只有 `show_source_var` 與 `show_auxiliary_var`；`_update_source_layer_visibility()` 以 `source_geometry`／`auxiliary_geometry` Canvas tag 切換來源，而 `_draw_engineering_members()` 一律繪製所有正式 members。`_visible_preview_source_geometry()` 與 error-source hit index 已保存「實際可見來源」及 `focus_handles` 例外的 contract。

`PreviewScene` 目前依 rendering concern 建立 index：來源、輔助線、工程構件、candidate、selection、temporary 與 coordinate axis。這個分層順序仍有價值，不應為八個角色複製八套 renderer layer。`docs/ARCHITECTURE.md` 已明定 viewport／hover／selection 是 Presentation state，live Review truth 則屬於 `DXFReviewWorkflow`。

既有 candidate point 有獨立的 candidate hit collection，且在 error-source selection 之前處理；它不是正式 member 或 error-source hit target。既有 repair／adjustment preview 亦以 temporary overlay 呈現，取消或關閉時不提交正式資料。角色可見性必須保留這些工具 contract，而不能將 overlay 誤納入 base content。

本機 UI state 在 Dialog 建立時載入，並於 Review 完成、暫停或取消時由既有 `_save_ui_state()` 保存；只隱藏 Preview 子視窗目前僅保留 runtime geometry，不會立即寫檔。Preview 的實際最小尺寸為 `640×480`，預設 geometry 為 `1100×800`，還原時會依有效工作區調整；Review 主視窗的 `920×680` 最小尺寸不是 Preview 的 layout contract。

## Goals / Non-Goals

**Goals:**

- 在現有 Preview rendering boundary 內加入八角色可見性，不改變 Review workflow contract。
- 讓 source rendering、member rendering、hit testing 與 fit bounds 對同一角色設定產生一致結果。
- 保證角色可見性只縮小既有可繪製集合，不能讓任何既有流程判定為不可繪製的內容重新出現。
- 保留現有 focus source 與 selection overlay 的最小定位能力。
- 保留 active tool 所需的 candidate／temporary overlay、既有 candidate hit priority 與工具結束時的清除行為。
- 使用局部更新完成一般切換；無法安全局部更新時可走既有 full-scene fallback，但不得改變 viewport。
- 以可忽略未知欄位、缺值 fallback 的方式擴充本機 UI state。

**Non-Goals:**

- 不把可見性移入 `DXFReviewWorkflow`、models、Project state 或 paused Review state。
- 不重寫 Preview renderer、selection controller 或 render scheduler。
- 不新增以原始 layer name、單一 member ID 或任意群組為基礎的 filter model。
- 不改變色彩、line style、diagnostic severity、formal／provisional 判斷或 source exclusion。

## Decisions

### Decision 1：以 canonical role map 作為單一 UI truth

`DXFImportDialog` 將持有固定 role order 與 label mapping，以及 `role_visibility_vars: dict[str, BooleanVar]`。所有讀取都先經過一個 UI-neutral sanitizer／snapshot helper，產生完整的 `dict[str, bool]`；缺值一律補 `True`，未知 key 忽略。render 或 hit-test helper 不直接從多個 widget 猜狀態，而接收這份完整 snapshot。

角色 identity 必須來自既有 `SourceGeometry.role`／`SourceText.role` 與正式 member type 對應。member type 對 role 的 mapping 應集中於一個 helper，並與既有 `_member_role()` 語意一致；不得另以 ID prefix 或顯示標籤反推。

這份 map 是顯示狀態的唯一 runtime truth。Canvas item state、scene index 與 hit-line collection 都只是 projection，切換或 full rebuild 後必須由 map 重建，不能回讀 Canvas 形成第二份 truth。

**理由**：目前來源與工程構件分別走不同函式；集中 role snapshot 可防止其中一條路徑忘記套用篩選。

**Rejected alternative**：為每個角色建立獨立 model 或寫入 `DXFImportResult`。這會把 Presentation preference 變成 Review truth，違反 state ownership。

### Decision 2：角色可見性只追加於既有 render eligibility

任何 source geometry、source text 或 engineering member 都必須先通過現有流程的 render eligibility，之後才套用本 change 的角色可見性。角色開關是 Presentation 的額外 filter，只能縮小可繪製集合；不得取代、放寬或重新解釋 source exclusion、ignore、formal／provisional、manual repair、diagnostic drawing、確認狀態或其他既有顯示資格。

共用 predicate 的順序為：

```text
existing render eligibility
  → role／show_source base visibility
  → 僅對既有 selection／focus／active tool contract 套用最小 overlay exception
```

內容通過 existing render eligibility 後，依下表判斷 base visibility：

| Content | Base visibility |
| --- | --- |
| Engineering member | `role_visibility[role]` |
| Engineering role source geometry | `role_visibility[role] and show_source` |
| Source-only geometry／text | `role_visibility[role]` |
| `ignore` 或未知 role | 不顯示；未知 role 記為保守忽略，不猜測 |
| Focused source | 只有既有 `focus_handles` 指定且具 render eligibility 的來源，可由 Decision 3 覆蓋 role／`show_source` 的 Presentation 隱藏 |
| Selection／candidate／temporary／axis overlay | 不是 base content；由 Decision 3 依各自既有 contract 處理 |

`show_source_var` 保留，但 UI label 改為較精確的「疊加工程原始外框」。`show_auxiliary_var` 的 runtime 值可由 `role_visibility_vars["auxiliary"]` 取代或保留相容 alias；不得同時存在兩個可獨立變動的 auxiliary truth。

focus exception 不得使未通過 existing render eligibility 的來源出現，也不得顯示同角色其他 source geometry／text。role visibility 同樣不得使未通過既有資格的 formal／provisional member、manual repair 結果或 diagnostic drawing 重新顯示。

**理由**：先保留既有資格、再追加 UI filter，可避免顯示功能意外改變 Review 或 repair contract。source-only 角色若仍受原始外框總開關控制，使用者也會遇到「連續壁已勾選但看不到」的雙重開關歧義；工程角色則仍需要在正式線與 raw outline 間獨立切換。

**Rejected alternative**：移除原始外框總開關，只保留角色。這會使工程角色顯示時必須同時顯示 raw outline，破壞現有去除圖面雜訊的操作。

### Decision 3：繪製、命中與 overlay 共用一致投影

來源、source text 與工程 member 都使用 Decision 2 的 helper。Canvas item 可在保留 `PreviewRenderer.LAYERS` z-order 的前提下增加穩定 role tag（例如 `preview_role_waler`）；role tag 只供 projection 更新，不成為 truth。若 scene index 無法證明局部更新安全，使用既有 `RenderDirty.FULL_SCENE` fallback。

一般 role toggle 的更新順序為：

1. 讀取完整 role snapshot 並使 source hit index 失效。
2. 更新來源與 source text 的 Canvas state；對 engineering member 重新投影可見 member layer及其 `canvas_member_hit_lines`，或以等價方式同步 base item 與 hit lines。
3. 重套 selection／focus／active tool overlay，使 hidden role 只保留 spec 與既有工具允許的最小提示。
4. 以相同 snapshot 重建或延遲重建 error-source hit index。
5. 保留 `preview_view_bounds` 與 `preview_fit_all=False`，不因切換自動 fit。

`_visible_preview_source_geometry()` 應擴充為角色 aware 的 pure helper：它先消費現有 eligible source 集合，再讓有效 `focus_handles` 覆蓋 role／`show_source` 的 base visibility。error-source hit index 直接消費最後實際繪製的 eligible source，確保「有畫才可命中」。工程 member hit lines 只從 eligible 且 base-visible members 建立；selection overlay 本身不新增正式 member hit target。

candidate／temporary overlay 不套用 base role filter，但只能由目前 active existing tool flow 建立。這個例外的邊界如下：

- candidate point 保留既有 candidate hit collection、合法性篩選與點擊優先序，但不得加入正式 member hit lines 或 error-source hit index。
- temporary overlay 不得新增正式 member 或 error-source hit target；若某既有工具已明定其他命中行為，維持該工具 contract，不由角色可見性擴張。
- overlay 只呈現當前工具需要的候選點、待修改線或 repair／adjustment 提示，不得讓同角色其他 base member、source geometry 或 source text 重新顯示。
- 取消、完成或切換工具／修補 context 時，該工具的 overlay 與暫時命中集合立即清除。
- 顯示 overlay 不改變 role checkbox、formal／provisional truth、manual repair eligibility、confirmation 或任何正式資料。

full-scene rebuild 的 bounds 分兩種：一般 rebuild 保留既有 viewport；使用者明確執行 zoom extents 時，bounds 使用目前 base-visible content 加必要 focus content。全部關閉且沒有 focus content 時，不把它當錯誤，可保留 viewport 並顯示既有空畫面／座標提示。

**理由**：只做 Canvas hide 而不更新 Python hit collections，會產生不可見內容仍可點選的 stale interaction；只有 pure predicate 可讓 render、hit 與 bounds 同步。

**Rejected alternative**：每次切換都無條件重建整個 Preview。方案簡單但會放大大型 DXF 的重繪成本；保留 safe fallback 即可。無論使用局部更新或 full-scene fallback，都必須由 active tool state 重建合法 overlay，不得保留 stale candidate／temporary item。

### Decision 4：以獨立「顯示項目」區重整 Preview 控制

Preview toolbar 保留「定位至構件」、游標座標與操作提示；可見性 controls 移到緊接 toolbar 的 `LabelFrame`。為維持 Preview 既有 `640×480` 最小尺寸，使用固定三欄 grid：一個「疊加工程原始外框」與八個角色共九個 checkbuttons，形成三列。角色順序與既有 layer classification 一致：圍令、支撐、斜撐、中間柱、托梁、角撐、連續壁、輔助線；`ignore` 不建立 widget。

切換 callback 只更新 UI projection，不呼叫 Workflow command。它使用既有 render scheduler coalesce 更新，避免連續點擊產生 nested drawing。

視窗建立仍使用既有 `1100×800` 預設 geometry，已保存 geometry 仍依有效工作區還原／限制；本 change 不提高 Preview minimum size，也不把主視窗的工作區 smoke test 誤宣告為 Preview contract。

**理由**：八個角色若全部放在單列 toolbar，在 Preview 最小寬度下容易擠壓座標與操作提示。獨立區可保留可掃讀名稱，不需要引入自訂選單元件。

**Rejected alternative**：使用單一下拉多選選單。Tkinter 沒有一致的原生 multi-select menu，會增加鍵盤操作、關閉行為與測試複雜度。

### Decision 5：在既有本機 UI state 增量保存並保留 legacy fallback

沿用 `dxf_import_ui_state.json`，新增 `role_visibility` object，key 使用 canonical role。`show_source` 繼續保存既有總開關。讀取順序為：

1. 若 `role_visibility` 是 mapping，逐一接受八個已知 role 的布林值；無效或缺少值 fallback `True`。
2. 若 `auxiliary` 缺值，使用 legacy `show_auxiliary`；若 legacy 值也不存在或無效則 `True`。
3. 忽略未知 role，不因未來／舊版欄位拒絕載入。

保存時寫出完整 `role_visibility`，並同步寫 `show_auxiliary` mirror，讓回滾至舊版程式仍可讀取輔助線偏好。保存沿用既有 Review lifecycle：完成、暫停或取消／關閉 Review 時寫入；單純隱藏 Preview 子視窗只保留本次執行中的狀態與 geometry，不新增立即寫檔時機。檔案讀寫仍沿用既有 failure-isolated behavior：讀取失敗回 `{}`，寫入失敗不影響 live Review。

這不是 Project schema migration；也不增加 Review serialized state version。

**理由**：使用 additive local preference 可保留舊安裝行為並支援軟體回滾，不需要一次性 migration。

**Rejected alternative**：將 role visibility 保存於 Project。可見性是工作站／使用者操作偏好，寫入 Project 會使相同工程檔在不同使用者間互相覆蓋顯示習慣並引入 schema 變更。

## Architecture Alignment

本 change **沿用既有 Architecture，不修改 Architecture 本身**。

| Layer／subsystem | 影響 | 責任 |
| --- | --- | --- |
| DXF Presentation：`dxf_import/dialog.py` | 主要修改 | widget、role UI state、visibility predicate、render／hit projection、preference I/O orchestration |
| DXF Presentation：`dxf_import/preview.py` | 小幅修改（若需要） | 保留 z-order layer，支援穩定 role tag／scene index；不判斷工程角色真相 |
| `DXFReviewWorkflow` | 不修改 | 繼續擁有 live Review truth |
| DXF models／recognition | 不修改 | 提供既有 canonical role 與正式 members |
| Application／Domain／Algorithms／Infrastructure | 不修改 | 不接收可見性狀態 |

Dependency direction 維持：

```text
DXF Presentation → DXFReviewWorkflow snapshot／DXF models
DXF Presentation → Canvas／local UI preference

DXFReviewWorkflow ↛ Dialog／Preview
DXF models／recognition ↛ Presentation
```

正式角色的 single source of truth 是目前 `DXFImportResult` 的 role／member types；使用者顯示偏好的 single source of truth 是 Dialog 的完整 role map。Canvas tags、visible item IDs、hit lines 與 preference file 都是 projection 或 serialization，不得反向定義角色或 Review truth。

## Backward Compatibility 與 Persistence Impact

- 舊 `dxf_import_ui_state.json` 可直接載入；`show_auxiliary` 只在新 map 缺值時當 fallback。
- 新檔案保留 legacy `show_auxiliary` mirror，降低程式回滾後的偏好退化。
- `show_source` 語意縮限為 engineering raw outline；連續壁與輔助線改由各自 role 控制。這是本 change 有意的 user-visible 重整，文件與 label 必須同步說清楚。
- 不修改 Project JSON、paused Review payload、managed DXF、export format 或任何 version number。

## Risks / Trade-offs

- **[Risk] Canvas item 已隱藏，但 member/source hit collection 未同步** → 所有命中集合都從共用 predicate 建立；role／source／focus 變更先 invalidate，再更新 projection，並以隱藏後舊座標 regression test 驗證。
- **[Risk] focus exception 讓使用者誤以為角色仍開啟或復活不可繪製來源** → 只對通過既有 render eligibility 且由目前 selection 的 `focus_handles` 指定者顯示最小 overlay／source，不改 checkbox，解除 focus 立即恢復隱藏。
- **[Risk] candidate／temporary overlay 洩漏其他 base content 或 stale hit target** → 只由 active tool context 重建必要 overlay，保留既有 candidate hit collection但不加入 member／error-source index，工具取消、完成或切換時立即清除。
- **[Risk] full rebuild 或 source style incremental update 遺失 role state** → 每次建立 item 後都由完整 role snapshot 套用，禁止沿用先前 Canvas state。
- **[Risk] zoom extents 在全部隱藏時沒有 bounds** → 視為合法空畫面，保留 viewport／座標提示，不拋例外或清空 Review。
- **[Risk] 新 UI 區占用垂直空間** → 使用三欄三列的緊湊 `LabelFrame`，以 `640×480` Preview 最小尺寸、`1100×800` 預設 geometry 及有效工作區內還原的 layout test／人工 smoke check 驗證。
- **[Trade-off] role tag 增加 Canvas tags 與測試表面** → 保留現有 renderer layers 與 z-order，可避免八套 layer/index 的更大複雜度。

## Migration Plan

1. 先加入 role constants、preference sanitizer 與 pure visibility predicates，保持現有預設畫面等價。
2. 加入 UI controls 與 render/hit projection，完成 focused tests 後再替換舊 auxiliary control。
3. 寫出 additive `role_visibility` 並保留 legacy keys；不做檔案 rewrite 或一次性 migration。
4. 若需要 rollback，舊版忽略 `role_visibility`，仍可讀取 `show_source` 與 mirrored `show_auxiliary`；Project／Review data 無需回滾。

## Open Questions

無。控制元件的實際 padding、字體與細部排列可在不改變 spec、approach 或 task breakdown 的前提下於實作時調整。

