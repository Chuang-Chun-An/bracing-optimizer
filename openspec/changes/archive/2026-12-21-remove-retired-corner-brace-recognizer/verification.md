# 驗收紀錄：remove-retired-corner-brace-recognizer

## 閱讀導航

- **現在必讀**：「結論」與「需要使用者知道的事」。
- **實作前／審查時閱讀**：「測試處理摘要」「計畫外調整」。
- **需要時再讀**：「驗證證據」各表與 tmp 證據檔位置。

## 結論

- 刪除 6 個已退役函式（`recognition.py` 4 個、`corner_brace_recognition.py` 2 個）、對應的 import／`__all__` 匯出，以及 `recognition.py` 中因此變成無用的 `classify_corner_brace_end_plates`、`_cross` import。正式程式 −761 行；另移除兩個只由舊程式產生的診斷代碼（見下方第 5 點）。
- 範例圖快照（Y29 第一層、Y05 第一層、Y05 第三層、Y1A）刪除前後**逐位元相同**，正式辨識結果沒有改變。
- 用舊程式當測試資料產生器的測試全部改用 canonical 新流程，原斷言保留；只測舊程式本身的測試依附錄 A 刪除並逐項記錄；退役測試改為「名稱不存在」。
- 跨模型審查（Codex）3 項發現：2 項成立已修、1 項部分成立已更新 design。

## 需要使用者知道的事

1. **多改了一份主規格**：`dxf-corner-brace-normalization-scope-proof` R6 的 Scenario「Fallback沒有core呼叫」原本要求「把舊辨識器設為呼叫即失敗」再跑回歸；舊程式刪除後這個步驟無法執行，已比照 R8 改為「名稱不存在、未匯出，且正式入口回歸通過」。proposal 原本只列 canonical core 一份規格，這份是 Codex 審查時發現後補入。
2. **計畫外多刪 2 個測試**：`test_corner_brace_operation_provenance` 的 `test_legacy_raw_body_uses_the_unchanged_raw_source_table`、`test_legacy_raw_namespace_requires_the_actual_source_table`。它們檢查的是只有測試會用的「舊原始來源表」路徑，與計畫已核准刪除的 `test_legacy_raw_source_table_is_still_validated_per_body` 是同一機制；正式程式沒有任何地方傳入這個參數。Codex 判定理由成立。
3. **原計畫要刪、改為保留的 2 個測試**：`test_coincident_active_walers_remain_distinct_and_order_independent`、`test_single_active_waler_completes_mitered_connection`。計畫引用的等價測試（Y29 迴歸）在本機因 Y29 圖檔不在而全部跳過，證據不成立；這兩個測試實際測的是現行流程，只換資料產生方式後原斷言全數通過。
4. **一個偶發失敗**：focused 3.1 中 `test_dxf_preview_local_refresh…test_member_keeps_base_ids_hits_and_immediate_pan_uses_new_overlays` 失敗一次（畫面重建次數 5≠4），工具單獨重跑通過，再以 verify 連跑 3 次全過；與本案刪除的程式無關（1.6 時也通過）。未列入 `KNOWN_FAILING_TESTS.md`（需使用者決定）。
5. **多移除兩個診斷代碼**：`CORNER_BRACE_RAIL_CANDIDATE_UNRESOLVED`、`CORNER_BRACE_CONNECTION_POINT_FAILED` 只由已刪舊程式產生。第一次 `full --clean` 時，診斷代碼清冊測試（清冊必須等於實際會產生的代碼）因此失敗；已從 `dxf_import/validation.py` 清冊與說明對照移除，總數 108 → 106（commit d6ebd41f）。舊存檔中若有這兩個代碼，只以原始 JSON 存在；重開時會重新辨識，不影響載入。經 Codex review_2 確認。

## 測試處理摘要

完整逐項對照：`tmp/remove-retired-corner-brace-recognizer/deletion_ledger.md`。

| 類別 | 內容 |
|---|---|
| 改寫行為測試（D3） | occluded recognition 5 個：selected rails 中心軸改驗 measurement projection；mitered、任意輪廓、disjoint、competing 改用 canonical 候選 |
| 改寫資料產生器（D4） | operation provenance（刪 `legacy=True`）、`plate_fixture`（改為 `plate_lines` ＋ canonical 來源表／本體，ID 改依幾何查找）、`replay_fixture`、`corner_siblings`、`unresolved`／`formal_components`、diagnostic oracle 候選轉接 |
| 刪除（有等價測試） | 250/600 寬度邊界、端點順序、零接板、多重 fallback、唯一／缺漏／競爭關係等，等價測試見 ledger |
| 刪除（舊模型已被規格取代） | 逐缺口遮擋、coverage／gap 關係評估、legacy warning、legacy axis refinement 4 個 |
| 刪除（舊程式當 oracle） | end-plate `CandidatePipelineTests` 5 個、`ExistingDxfOwnershipTests` 4 個 |
| 移除防呆 patch | 附錄 A 的 14 個測試檔＋3 個 helper，另外同類的 `test_corner_brace_stage_E_state`（spy 次數斷言）、`test_corner_brace_bypass_retirement` |
| 修改既有測試（Level 2） | elevation transition 第二個 saved view 同步 `computation`；replay 多重性測試把 fragments 反序呈現；退役測試改寫。皆經 Codex 審查，判定未放寬 |

## 計畫外調整

- 恢復 `_member_candidate`（10 個檔案跨檔使用的一般 helper，非舊辨識器）。
- 恢復 `test_body_evidence_has_no_relationship_dependent_fields`（review_1 第 2 點：只檢查資料欄位、不用舊程式，先前隨整類誤刪）。
- `corner_brace_diagnostic_oracle.py` 非 S-BEAM 分支原本退回舊辨識器，改為明確報錯；其上層 `FullCanonicalDiagnosticOracleTests` 長期跳過，此段只能以原始碼對照確認等價。
- `corner_brace_end_plate_samples.py` 刪除 `write_sample_inventory`（唯一呼叫已刪 `assess_sample_group` 的開發工具函式，無人使用）。
- design D3 說明依實作更新（review_1 第 3 點）。

## 驗證證據

| 項目 | 結果 | 證據 |
|---|---|---|
| 1.1／2.3 範例圖快照 | 4/4 逐位元相同 | `tmp/.../baseline/`、`tmp/.../after/`（`cmp`） |
| 1.6 focused（低負載，74 模組） | 通過：passed 1081、skipped 15、新失敗 0 | `tmp/.../focused_1_6.log` |
| 2.2 靜態分析 | 刪除前沒人呼叫的函式 32 個（含本案 4 個），刪除後 28 個，新增 0 | scratchpad `deadset.py`（HEAD 匯出 vs 工作目錄） |
| 2.5 退役測試偵測力 | 對刪除前的程式執行，6 個名稱全部被抓到 | 見對話紀錄；`tests/test_corner_brace_legacy_retirement.py` |
| 3.1 focused（低負載） | passed 1084、skipped 15、失敗 1（偶發，見上） | `tmp/.../focused_3_1.log` |
| 3.1 boundary | 30/30 通過 | `tmp/.../boundary_3_1.log` |
| 3.2 Codex 審查 | 3 項，逐條判定 | `tmp/.../review_1.md` |
| 3.3 full --clean 第 1 次（HEAD 0b2317ae） | 不通過：新失敗 1（診斷代碼清冊 stale，單獨重跑仍失敗），passed 4686、skipped 54 | `tmp/.../full_clean.log` |
| 修正後 focused（引用 validation 的 33 模組，低負載） | passed 1081、skipped 40、新失敗 0 | 對話紀錄 |
| review_2（修正的跨模型審查） | 無問題，4 點皆成立 | `tmp/.../review_2.md` |
| 3.3 full --clean 第 2 次（HEAD d6ebd41f，低負載） | **通過**（exit 0）：passed 4686、skipped 54、新失敗 0；偶發重跑通過 1（`test_dxf_recognition_progress_gui…test_worker_queue_stage_elapsed_and_action_guards`） | `tmp/.../full_clean_2.log` |
| 3.4 `openspec validate --strict` | change 與全部 86 份主規格通過 | — |

跳過的 15 個測試均為既有跳過：7 個 Y29 迴歸、3 個 Y29 W14 測試（圖檔不在本機）、5 個 `FullCanonicalDiagnosticOracleTests`（已被 76-root Y05 基線取代）。

## 已知限制

- 只有測試會用的 `_raw_sources` 參數與其驗證分支仍在正式程式中（proposal Out of Scope）；本案後已沒有測試走到這個分支。
- 另有 28 個既有沒人呼叫的函式，不在本案處理。

## 證據封存

`tmp/` 中本案三個資料夾（主資料夾、`_fix`、`_flaky`）已壓縮至 `C:\archive\2026-12-21-remove-retired-corner-brace-recognizer_tmp.zip`。上表 `tmp/.../` 路徑對應壓縮檔內 `remove-retired-corner-brace-recognizer/`。`tmp/` 只保留 review 紀錄、刪除對照表與各次驗證 log。
