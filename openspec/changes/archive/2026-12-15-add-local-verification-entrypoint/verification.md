# Verification：新增本地驗證入口

## 閱讀導航

- **P0 現在必讀**：
  - 「結論」；
  - 「使用者決定與重新判定」。
- **P1 需要時讀**：「Requirement 對照」「全套驗收紀錄」。
- **P2 可先跳過**：原始結果（逐模組結果、log、git 快照）於封存時壓縮到 `C:\archive\2026-12-15-add-local-verification-entrypoint_tmp.zip`，不在 repository 內。`tmp/add-local-verification-entrypoint_20261214/` 只留報告類檔案。重跑 `reclassify_run2.py` 前，要先把壓縮檔解到 repository 根目錄。

## 結論

- 工具本身符合 spec：
  - 工具測試 `tests/test_verify_tool.py` 31 項通過；
  - focused、boundary、low-load、clean、status 都已實際執行；
  - 注入驗收與中斷驗收結果都符合預期。
- 已知失敗清單只調整格式，項目沒有增減：
  - 失敗測試 12 個（其中偶發 4 個）；
  - 跳過總數 54 個；
  - 調整前後的比對結果記在 `tmp/add-local-verification-entrypoint_20261214/list_format_check.txt`。
- **全套驗收（task 4.3）通過**：使用者決定把 5 個平行限定的 GUI 失敗列為偶發後，用新清單重新判定第 2 次全套的結果：新失敗 0、新跳過 0、模組錯誤 0、已知失敗 8、偶發重跑通過 5。工具在使用者決定之前沒有放行這些失敗，符合 spec。

## 全套驗收紀錄

| 次 | 乾淨模式 | 耗時 | 結果 |
|---|---|---:|---|
| 探測（2026-12-14） | git archive | 中斷於 64/315 | 使用者要求暫停時終止，結果只用來找出「其他（多資產 fixture）」的歸屬 |
| 1（2026-12-15） | git archive | 3587 s | 已知 8、新失敗 1：`test_dxf_assets...test_runtime_project_directory_is_ignored_and_has_no_tracked_fixtures`。這是工具缺陷，不是程式退化：匯出目錄沒有 `.git`，測試的 git 指令讀到外層 repository。已改用 clone（design D7） |
| 2（2026-12-15） | git clone | 2855 s | 已知 8、偶發重跑通過 2、新跳過 0、模組錯誤 0、新失敗 3（全部「單獨重跑通過，疑似新偶發」） |

- **共同條件**：HEAD `6caf73a9`、315 個模組、4634 個測試、7 個 worker。
- **耗時說明**：比 2026-12-14 基線（2316 s）慢。執行期間另一個 session 同時在本機工作（另有 worktree 與 benchmark），所以這不是工具本身的成本結論。
- **第 2 次的新失敗**：
  - `test_member_design_preview_gui.MemberDesignPreviewTests.test_y1a_first_recognition_displays_candidates_and_picks_endpoints`
  - `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_formal_direction_key_and_idle_preserve_original_keyboard_focus`
  - `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_not_created_preview_matrix`
- **探測時另外觀察到的平行失敗**（第 2 次沒有出現，探測沒有做重跑分類）：
  - `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_iconified_preview_matrix`
  - `test_dxf_review_layout.DxfMemberSelectionFocusGuiTests.test_withdrawn_preview_matrix`
- `test_dxf_review_layout` 單獨整個模組執行時 80 項全部通過（2026-12-14）。

## 使用者決定與重新判定

- **決定**：2026-12-15 使用者決定把 5 個平行限定的 GUI 失敗列為「偶發」，就是上表第 2 次的 3 個，加上探測時觀察到的 2 個。依據寫在 `docs/KNOWN_FAILING_TESTS.md` §1.3 各列的原因欄。清單由 12 項變為 17 項，其中偶發由 4 項變為 9 項。
- **重新判定**：沒有重新執行測試。用工具的同一套分類邏輯（`verify.classify`），以新清單判定第 2 次全套保存的逐測試結果與單獨重跑結果。
  - 腳本：`tmp/add-local-verification-entrypoint_20261214/reclassify_run2.py`
  - 輸出：`reclassify_run2.txt`
  - 結果：通過。4634 個測試中，passed 4567、failure 10、error 3、skipped 54。
- **未來的平行執行**：這 5 個測試失敗時會自動單獨重跑；單獨重跑仍失敗時，工具會列為新失敗。

## Requirement 對照

| Requirement | 證據 |
|---|---|
| 驗證範圍與負載 | `CliTests`（focused 未指定模組會報錯且不執行、boundary 只跑三個模組）；`SchedulingTests`（崩潰隔離、逾時、worker 數不影響結果）；實測 low-load 用 2 個 worker |
| 判定是否有新失敗 | `ClassificationTests` 逐條對應 Scenario；全套第 2 次的分類結果見上表 |
| 偶發失敗單獨重跑 | `ClassificationTests`（已知偶發放行、清單外失敗重跑通過仍列為新失敗）；注入驗收：假冒清單偶發測試被放行，注入的失敗結束碼 1；全套實際有 2 個已知偶發被放行 |
| 進度與中斷可由狀態檔得知 | `StatusFileTests`；實際中斷驗收：64/315 時終止，`--status` 回報 interrupted |
| 結束碼 | `CliTests.test_exit_codes`；實測 0／1／2 都出現過 |
| 乾淨取出目錄模式 | 執行前後比對 HEAD、分支、worktree 清單、stash、git 設定與 `git status`，兩者相同；暫存目錄已刪除；clone 模式下 `test_dxf_assets` 只剩清單上的已知失敗 |
| 已知失敗清單必須能被程式讀取 | `KnownListTests`（讀真實清單、已解決項目不讀、格式錯誤不猜）；格式調整前後比對結果相同 |

## 範圍核對

- 沒有修改產品程式、既有測試或 Solver。
- 修改的檔案：
  - 新增 `tools/verify.py`、`tools/verify_known.py`、`tools/verify_worker.py`、`tests/test_verify_tool.py`；
  - `docs/KNOWN_FAILING_TESTS.md`（只改格式）；
  - README §11.1a。
- Architecture、Domain、Solver、Workflow 的長期文件不需要更新。

## 已知限制

- 平行執行會讓部分 GUI 焦點與計時測試偶發失敗。工具不會把清單外的這類失敗放行。
- 乾淨模式每次 clone 約需 1 分鐘。
- 跳過數依環境而不同。工具只把「多於清單」的跳過當成問題。
