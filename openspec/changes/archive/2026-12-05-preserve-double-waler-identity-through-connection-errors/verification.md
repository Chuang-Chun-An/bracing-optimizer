# Implementation verification

## 閱讀導航

- **P0 現在必讀**：本文件「結果」「已知限制」；需求決策仍以 proposal／兩份 delta spec 為準。
- **P1 實作前閱讀**：「規格與實作對照」「驗證紀錄」，依相關 task group 查證。
- **P2 需要時再讀**：`tmp/double_waler_connection_baseline/` 的完整 JSON、hash manifest 與量測腳本；不需要讀歷史 corpus 或其他 change。

## 結果

| 面向 | 狀態 |
| --- | --- |
| Completeness | 24/24 tasks；0 critical issues |
| Correctness | 3 個 delta requirements 均有實作、正例與安全反例 |
| Coherence | 保留現有 owner、transaction、工程限制及 persistence 格式；不修改 Solver 搜尋或角撐辨識 |

這次不是把正常 Y05 固定標紅。正常 Y05 保留 W7 `automatic/formal`、W8 `paired_face/formal`，設定頁 private assessment 不再因未採用的替代 contribution 撤回 W8 工程線。受控的真實 W7-only blocker 才產生 W7 direct／W8 partner error，且兩個實際 gate 仍阻擋。

## 規格與實作對照

| Requirement／Decision | 實作與證據 |
| --- | --- |
| 人工新增保留工程邊界；D1／D2 | `waler_pair_projection.py` 的 source-only → assessment → scoped grants → qualification；`waler_pair_permission_context.py` 的完整 operation/context 與 own-subject proof。既有跨來源、排除／重建、第三支、unknown issue 及 rollback 測試保留。 |
| 完整原組不因連接側問題失去身分／工程線 | `waler_pair_relationships.py` 的 immutable trace／assessment；既有 `corner_brace_blocking_admissions()` 決定停止事實是否仍有效，不另立 winner。root-only、缺 target、W8 候選、雙側、stale 政策及失效來源均 fail closed。 |
| 直接／伙伴 Review errors；D3／D5 | `validation.py` 由相同 assessment 產生 transient ProblemRecord，不加入 canonical messages；`waler_pair_view.py` 顯示不同原因；Dialog 原有 list／detail／preview styles 消費 ReviewItems，未新增 UI 工程判斷。 |
| 實際完成／計算 gate | `DXFImportResult.can_import` 讀同一 current assessment；`to_project_rows` 與 Workflow completion 沿原入口阻擋。`waler_group_contract` 可合併 assessment 轉換的既有 connection facts，不寫新 rows／flags，不把 impacts 算成兩個 canonical errors。 |
| D4 目前性與 persistence | prepared signature 包含 relationships／impacts；operation 原有 source/result/settings/review inputs 檢查保留。Review／completion 每次從 current facts 重算，不保存 derived assessment；normal／error、修正、解除、重建、改配、source exclusion／restore 與既有 Pause／Resume／Completed Open-Save 測試覆蓋。 |
| D6 正常／受控雙軌 | 正常實圖以完整 v2 Workflow＋實際 settings review inputs＋四欄 context 執行 private assessment；獨立小型 active admission/disposition／finite relationship facts fixture 驗證直接／伙伴錯誤，不 patch 最後 assessment 或顏色。 |

### 來源證據與工程安全

`derive_source_double_waler_contacts()` 不授予 paired permissions；Waler 使用自身原 envelope／axis，支撐／斜撐有唯一 selected source candidate 時用吸附前來源線。後段 grant 不回頭放寬前段排除證明。`zero_pending` 仍代表整組，另以 `own_subject_zero_pending`／`partner_completion_blocked` 表達本支與伙伴差異。

Application connection-facts 現在不把同一角撐已採用 attachment 以外的 inactive 替代欄位當作額外 pending。真正失配、停用來源或有明確 target 卻無 active attachment 的既有 pending fallback 保留；原 contributions／調查紀錄未被刪除。

## 驗證紀錄

- Focused 最終組：222 tests，通過，13 skipped。包含 pair projection／permissions／view／connection facts／groups／workflow／persistence、body disposition、現行模板 activation／body policy、Review layout 與新增 controlled relationships tests。
- Boundary／Review／高程組：198 tests，通過，8 skipped。包含 Application／DXF／Presentation boundaries、source-scope boundary、ReviewItems／confirmation／Workflow 及高程關係重算。
- Double-Waler／CornerBrace 擴大組：150 tests，149 通過、1 個無關既有失敗（下節）；未刪測試或降低 assertion。
- Controlled module 的 11 tests 已包含於最終 focused 組；涵蓋 source exclusion／restore／改配、同一本體 impacts 去重，以及有 pending 但沒有可證明接觸 owner 時不得製造雙零連接 paired axes。
- 正常 Y05：`probe.py --after` 的完整 Workflow 重跑及 assertions 通過；76 corners、76 connections、CornerBrace errors 0；逐筆 corners／connections／struts／braces／walers／messages 與 apply 前 World 完全相等；兩組 private assessment 無 issues。其他來源 errors 與全案不可匯入狀態保留。
- 固定 DXF SHA256：`92ddf8ab5bc1e800edfbb8b34bb00c8e9acf511375bb7ed7ef0917237ff76aec`，未修改 DXF／saved corpus／golden。
- 現行模板完整實圖 control／production 回歸 `tests.test_corner_brace_block_template_y05`：3 tests 通過（792.653 秒）。保留完整路徑的歷史候選 oracle 與目前 production 模板路徑，沒有改寫參考資料。
- 已加入 repository 的目前 Y05 regression module `tests.test_waler_pair_current_y05`：2 tests 通過（387.537 秒）；使用完整 v2 Workflow、實際 settings review inputs 與四欄 context，不讀 tmp 快取代替辨識。
- `openspec validate preserve-double-waler-identity-through-connection-errors --strict`：通過。

### 基線紀錄的追溯

首次量測已在任何 production 修改前保存 `source-world.pickle`，但輸出 report 時欄位名稱誤用，沒有輸出完整最初 code-hash dict。修正不影響該 World。

`recover_hashes.py` 已由既有 task-6 原碼＋其唯一已記錄的 binder addition，以及本次 patch 的精確反向內容，恢復 pair projection／connection-facts／permission-context 的原碼 hashes；三者全部與既有 raw manifest 完全一致。`baseline-code-hashes.json` 記錄重建方法及結果，不將後測 hashes 冒充首次整樹 hashes。`record.py` 另以原 pending-denial 流程重播同一 World，確認原 private assessment 的 W8 為 `automatic/provisional`；修正後為 `paired_face/formal`。完整量測差異見 `comparison.json`，最新重跑見 `after/before.json`。

## 已知限制

### WARNING：一項無關的既有 parser／測試契約不一致

`tests.test_double_waler_sources.DoubleWalerSourceTests.test_both_child_manual_inputs_capture_and_replay_without_root_collision` 在擴大組及單獨執行均失敗。

該測試直接將 `asdict(SourceManualOverride)` 交給 `manual_override_from_mapping()`。目前其他 change 已加入 optional `source_engineering_line_adopted=None`，而 `source_exclusion.py` 的 canonical contract 對 Waler／Strut／Brace 明確要求「若欄位存在必須是 boolean」，因此拒絕這份直接 asdict representation。正式 `manual_override_to_mapping()` 會省略 None。失敗不經本次 pair assessment／Review projection；本次沒有修改這個 parser、欄位或該測試，未將其順便納入本 change。

建議由 source-engineering-line intent 的 change 決定該歷史測試應走哪個 serialization contract；不要為本 change 放寬嚴格布林值規則。

### 驗證範圍

未執行全 repository discover：包含多次昂貴實圖辨識與平台 GUI 測試，已按本 change 影響面執行 focused、boundary、lifecycle、persistence 與實圖組。Skipped 的 GUI 測試不代表已進行互動畫面驗收。未執行 archive、Git commit 或資料格式 migration。

## 最終判定

三個 delta requirements 與 D1～D6 均有實作與驗證證據，24/24 tasks 完成；無 critical issue。既有無關 parser 失敗及未進行互動 GUI 驗收保留為已知限制，不宣稱整個 repository 全綠。可進行後續 archive；本次未自動封存。
