# 驗收紀錄：clean-unused-code-and-skipped-tests

## 閱讀導航

- **現在必讀**：「結論」與「需要使用者知道的事」。
- **審查時閱讀**：「過時測試的證據」「刪除項目對照」。
- **需要時再讀**：「驗證證據」。

## 結論

- 長期跳過的 54 個測試：恢復 48 個、刪除 5 個（已被正式基準取代）、1 個因太慢維持跳過。
- 刪除 14 個沒人用的函式／類別與舊 `raw_sources` 分支，正式程式約 −580 行。
- 四份範例圖（y29 第一層、Y1A、Y05 第一層、Y05 第三層）的辨識結果，刪除前後逐位元相同。

## 需要使用者知道的事

1. **一處程式與規格不一致，本案沒有改**：舊專案曾替角撐人工選過圍令，之後排除另一支競爭圍令時，角撐會自動接對，但舊選擇會列為「需要重新檢查」。`dxf-corner-brace-repair-tool` 的 Scenario「舊payload在current facts唯一時安全重播」要求可直接沿用。原因：角撐已自動辨識成正式構件，修補規劃不再產生 `body_relationship_selection` 候選（`source_exclusion.replay_manual_overrides`）。結果只多一次提醒，不會接錯。
2. **一個 Y05 測試仍跳過**：`test_paired_joist_exclusion_matches_full_validation_oracle` 超過 13 分鐘未結束，原因未調查。
3. **角撐圖層關閉時的訊息是英文代碼**（`visibility_unresolved`），使用者不易看懂；本案未處理。
4. **計畫外修改一行測試**：`test_verify_tool` 寫死跳過總數 54，隨清單改為 1（Codex 審查 3 確認未放寬）。

## 過時測試的證據

| 測試 | 改變來源 | 對應規格 | 處理 |
|---|---|---|---|
| Y29 角撐 both_active／apply／replay／tampered（4 個） | `multiple_finite_relationships` 准入檢查始於 `d460ce38`（2026-12-10） | `dxf-corner-brace-repair-tool`「前段准入停止必須保留可修補證據」：多關係不得建立新的 Apply 候選 | 現行結果改驗停止原因與兩支競爭圍令；舊存檔格式的選擇、採用、重播、竄改拒絕照驗，候選數仍精確為 2 |
| W7 拓撲與間距（2 個） | y29 第一層圖於 `d460ce38` 換版，W7 線段 16AA71／72／73、19C33A 已不存在 | `dxf-waler-source-topology-recovery` | 用原圖座標的合成線；缺口 0.008952288717、1.5 mm 與間距差 1.4910475919 mm 不變 |

角撐測試另需在記憶體中打開 Y29 圖的「角撐」圖層；圖檔沒有修改。新增測試確認圖層關閉時為 0 支角撐，並有 82 筆 `CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED` 錯誤（`reason=visibility_unresolved`）。

## 刪除項目對照

| 刪除 | 測試改接到 |
|---|---|
| `_CornerBraceRailHypothesis`、`_corner_brace_rail_separation`、`waler_root_identity`、`raw_sources` 分支 | 沒有測試使用 |
| `rectangle_centerline` | `outline_centerline`，相同容差 |
| `column_midpoint_is_eligible` | `joist_column_midpoint_is_eligible` |
| `elevation_blocked_brace_endpoints` | `brace_endpoint_blockers`（同測試已有四種組合） |
| `eligible_loose_line_pairs`、`matching_outcomes_are_equivalent` | `measure_loose_line_pair`、直接比較結果 |
| `select_engineering_line` | `add_cad_candidate_points` ＋ `apply_candidate_point_selection` |
| `parse_coordinate_origin` | 只測該函式的測試一併刪除 |
| `build_validation_overview`、`ValidationOverviewItem` | 只刪摘要文字檢查；警告等級與 `can_import` 改驗 `build_problem_records` |
| `restore_manual_material_specs_from_debug`、`restore_waler_contact_review_from_debug` | `manual_overrides_from_review_state` ＋ `replay_manual_overrides` |
| `_finalize_contextual_strut_waler_spans` | `_apply_terminal_resolutions` |

另清掉因此變成多餘的 import 與 `_ROLE_USAGE`。診斷代碼清冊沒有變動。

## 驗證證據

| 項目 | 結果 |
|---|---|
| 範例圖快照 | 4/4 逐位元相同（`cmp`） |
| 第 1、2 組 focused | 第 1 次 3 個改寫錯誤，修正後重跑的兩個模組全部通過 |
| 第 3 組 focused（15 模組） | 650/650 通過 |
| boundary | 30/30 通過 |
| Codex 審查 1（第 1、2 組） | 5 項必修，全部成立並已修正 |
| Codex 審查 2（第 3 組） | 程式與測試無問題；審查 1 的 5 項確認已修正 |
| Codex 審查 3（跳過總數） | 無問題 |
| full --clean 第 1 次（`02065508`） | 不通過：passed 4734、skipped 1、新失敗 1（即上方第 4 點），約 62 分鐘 |
| full --clean 第 2 次（`2cd476f6`） | **通過**（結束碼 0）：passed 4735、skipped 1、新失敗 0，約 57 分鐘；`test_worker_queue_stage_elapsed_and_action_guards` 偶發失敗、單獨重跑通過（已在清單） |

暫存證據：完整內容壓縮於 `C:\archive\2026-12-21-clean-unused-code-and-skipped-tests_tmp.zip`；三次審查紀錄 `review_1.md`～`review_3.md` 另留在 `tmp/clean-unused-code-and-skipped-tests/`。
