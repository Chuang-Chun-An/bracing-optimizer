# 驗證紀錄：fix-review-resume-preservation

## 閱讀導航

- **P0 現在必讀**：「結論」「驗證結果」。
- **P1 需要時再讀**：「跨模型審查」「測試修改」。
- **P2 證據檔**：`tmp/fix-review-resume-preservation/`。

## 結論

三個明確錯誤都已修正，並依使用者 2026-12-16 的同意調整 y29 回歸測試的檢查：

- **A 暫存成果被丟棄**：存檔時以存檔內容重記角撐暫存成果檢查碼，暫停端與重開端對稱。設計設定改為完整納入，包含 v1 指派。
- **B1 不存在的來源代碼被接受**：重播存檔的人工工程線前，確認每個來源代碼都存在於目前圖面；無法證明時列為待確認。
- **D CAD 人工工程線遺失**：保存使用者指定的端點，不存原線，也不存延伸後的端點。

實作提交：`dccab18c`。

## 驗證結果

| 項目 | 結果 | 證據 |
|---|---|---|
| 修改前目標測試 | 6 個全部失敗（4 failures、4 errors 含 subTest） | `targets_before.txt` |
| 範例圖快照（Y05 第一層、Y05 第三層、Y1A、第四層、y29 第一層） | 修改前後完全相同，含存檔內容 | `baseline/`、`after/`（sha256 相同；2026-12-19 移到 `C:\archive\2026-12-16-fix-review-resume-preservation_snapshots.zip`） |
| focused（17 模組） | 通過：456 passed、3 skipped、0 新失敗 | `focused2.txt` |
| boundary | 通過：27 passed | `boundary.txt` |
| full `--clean`（`dccab18c`） | 不通過：新失敗 2。(1) `test_waler_pair_workflow…isolates_all_owners_and_importer`：本案造成，存檔就地更新檢查碼使設定視窗基準失效，已在 `2a73a198` 修正；(2) `test_verify_tool…test_real_list_is_readable`：已知失敗數寫死為 8，同步為 2。跨模型審查 `review_3.md` | `full_clean.txt` |
| full `--clean`（`2a73a198`） | 4709 項：passed 4648、skipped 54；已知失敗 2、偶發重跑通過 4；新失敗 1：`test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_preview_click_sync_keeps_canvas_focus_and_does_not_loop`（平行執行時 `focus_get()` 為 None，單獨重跑通過；與同類別已列偶發的焦點測試同型，上一輪全套通過）。使用者 2026-12-16 決定列為偶發，已加入 KNOWN_FAILING_TESTS §1.3（`test_verify_tool` 偶發數同步為 11）。依此判定全套通過 | `full_clean2.txt` |

新增測試在修正前都會失敗（以 `git stash` 或審查 1 原文證實）：
- `test_corner_brace_body_selection_activation`：
  - `test_paused_result_is_reused_by_resume_of_the_same_saved_state`；
  - `test_paused_result_is_dropped_when_saved_context_changes`（安全側，修正前後皆通過）；
  - `test_paused_result_is_dropped_when_only_design_assignments_change`；
  - `test_serialization_keeps_the_live_result_object`。
- `test_dxf_source_engineering_line_repair.test_saved_source_replays_only_when_every_handle_exists_in_current_drawing`。
- `test_dxf_brace_waler_extension.FormalBraceConnectionTests.test_saved_cad_manual_brace_keeps_user_endpoints_not_snapped_endpoints`。

## 測試修改（AGENTS §7.2，已經跨模型審查）

| 測試 | 修改 | 理由 |
|---|---|---|
| `test_dxf_waler_loose_line_integration.test_saved_manual_authority_replays_exact_single_source_only` | 改經 `manual_override_from_mapping` 由存檔 row 建立 override，assertion 不變 | 舊欄位只存在於舊存檔，讀檔已依主規格轉成新欄位 |
| `test_dxf_waler_block_line_suppression.test_fourth_asset_without_waler_inserts_keeps_all_existing_results` | 「結果完全相同」改為「角撐以外完全相同；角撐全部以具名的來源權限不完整呈現」 | 使用者 2026-12-16 同意；依據 `dxf-corner-brace-normalization-scope-proof`（2026-12-11 決策）。正規化的四個 Strut 欄位經審查確認為角撐衍生 |
| `test_dxf_source_engineering_line_repair` 三個 persistence 測試 | 重播基底加入來源 A 的 SourceGeometry，assertion 不變 | 存檔來源重播須證明來源存在；真實辨識結果本來就帶這些事實 |

## 跨模型審查

- 審查 1（Codex）：3 個發現全部成立並修正，詳見 `tmp/fix-review-resume-preservation/review_1.md`。
  - 序列化不得換掉 live 物件；
  - 檢查碼漏了設計分區指派；
  - 來源存在檢查不得 fail-open。
- 審查 2（Codex）：可接受，沒有新發現，詳見 `review_2.md`。

## 規格與範圍

- 符合 `specs/paused-dxf-review-source-relink/spec.md` 新增的 Requirement。
- 未改 Solver、DXF、範例圖、存檔格式；檢查碼不寫入存檔。
- 未納入：雙圍令與未知目標角撐（findings C），使用者決定另開新案，仍列於 KNOWN_FAILING_TESTS §1.2。
- 長期文件：DOMAIN／SOLVER／ARCHITECTURE 不需更新；`docs/KNOWN_FAILING_TESTS.md` 已移出 6 項。

## 已知限制

- 檢查碼只在序列化時重記。若有呼叫端不經序列化就把記憶體成果交給重開，成果會被捨棄並重新辨識；這是安全側的結果。

## 暫存檔封存

`tmp/fix-review-resume-preservation/` 只保留報告與本紀錄引用的檔案；其餘 3356 個檔案（乾淨匯出、verify 紀錄、探針、diff）已壓縮到 `C:\archive\2026-12-16-fix-review-resume-preservation_tmp.zip`，並已驗證可完整讀取。調查資料夾 `tmp/review-resume-preservation_20261216/` 只保留 `findings.md`、`plan_draft.md`，其餘探針已壓縮到 `C:\archive\2026-12-16-review-resume-preservation_investigation_tmp.zip`。

2026-12-19 使用者決定：修改前後快照 `baseline/`、`after/`（共 20 個檔案，約 200 MB）移出 `tmp/fix-review-resume-preservation/`，壓縮到 `C:\archive\2026-12-16-fix-review-resume-preservation_snapshots.zip`，已逐檔比對 sha256 確認與原檔相同。
