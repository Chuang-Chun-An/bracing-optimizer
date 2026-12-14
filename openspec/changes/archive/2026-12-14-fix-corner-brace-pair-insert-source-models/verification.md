# 驗證報告：角撐成對圖塊的來源檢查

## 閱讀導航

- **P0 現在必讀**：「結論」與「四份範例圖比對」。
- **P1 需要時再讀**：「Scenario 對照」「全套測試」。
- **可先跳過**：「實作中的設計調整」，除非要審查判定條件。

## 結論

- 13/13 tasks 完成。
- y29第一層 35 個 `JIB40-2` 不再報重大錯誤；其他三份範例圖結果完全不變。
- 全套測試在乾淨取出目錄沒有新的失敗。
- 修正提交：`fb660427`。

## 四份範例圖比對（task 4.1）

比對欄位：`corner_braces`、`corner_brace_body_evidence`、`corner_brace_relationship_assessments`、`corner_brace_connections`、`walers`、`struts`、`braces`、`columns`、`beams`、`messages`。

| 範例圖 | 結果 |
|---|---|
| y29第一層 | 只少了 35 個 `MULTIPLE_MODELS_FROM_ONE_SOURCE`；其餘訊息與順序、全部構件逐欄相同（訊息 214 → 179） |
| Y1A | 完全相同 |
| Y05 第一層 | 完全相同 |
| Y05 第三層 | 完全相同 |

證據：`tmp/corner_brace_pair_insert_20261214/compare_report.txt`、`baseline/`、`after/`。

## Scenario 對照

| Scenario | 測試 |
|---|---|
| 中間有非角撐線的成對圖塊 | `test_corner_brace_pair_insert_source_models.SyntheticPairInsertTests.test_middle_lines_that_fail_admission_are_not_a_third_brace`；`Y29PairInsertTests.test_jib40_2_pairs_are_not_critical_and_keep_their_axes` |
| 兩支角撐互相碰到 | `SyntheticPairInsertTests.test_touching_complete_braces_are_two_models`、`test_touching_braces_with_middle_lines_are_two_models`；`test_dxf_input.test_corner_brace_pair_uses_original_axis_member_intersections` |
| 共同處理仍有未解衝突 | `JointFallbackGuardTests` 三個反例測試（重複、偽造、外來來源、非唯一、缺候選、多一個 admitted 本體、共用來源線、其他理由），以及 Y1A 單位未證明時 admitted 跨單位組合仍阻擋 |

合成測試會先關掉新判定再跑一次，確認舊行為確實報錯，證明測試真的走到新路徑。

## 實作中的設計調整

- **判定條件收窄**：新路徑只在失敗理由屬於「單位證明不足」類時才使用（`single_body_unit_not_proved`、`source_units_unproved`、`unassigned_body_hypothesis`）。
  - 原因：既有測試 `test_current_scope_owner_units_and_ownership_cannot_be_bypassed` 用任意理由讓單位不可用，必須仍然失敗。
  - 已同步寫進 `design.md` 與 delta spec。比規格原文更保守，不放寬既有行為。
- **admitted 跨單位組合**：Y1A fixture 有 4 個 admitted 的跨單位組合。單位未證明時，它們沒有對應的候選，依規則照舊阻擋，並已加測試固定此行為。

## 全套測試（task 4.2、4.3）

- **角撐相關 68 模組**：1120 個測試。失敗的只有已知清單 §1.1 的 3 個，已移交下一案。
- **乾淨取出目錄全套**：314 模組、4626 個測試，7 workers，2630 秒。
  - 失敗都在 `docs/KNOWN_FAILING_TESTS.md` 上。
  - 另有 2 個 GUI 測試平行執行時失敗，單獨重跑都通過，已列入 §1.3 偶發失敗：
    - `test_dxf_review_layout.test_displayable_preview_matrix`
    - `test_support_jack_settings_gui.test_changed_replaced_or_missing_row_rejects_stale_draft`
  - 跳過 54 個：43 個屬 `Y29_test.dxf` 移除（§2），11 個為既有跳過，已補記於 §3。

## 已知限制

- 舊的辨識方式標籤白名單（`importer.py`）仍保留，未整理。新核心的標籤不在其中，所以不影響本案判定。
- y29第一層仍有大量其他錯誤（例如 152 個 `CORNER_BRACE_ADMISSION_STOPPED`），不在本案範圍。
