# Restoration 測試觀察點遷移依據

## 閱讀導航

- 現在必讀：結論及保留斷言。
- 實作前閱讀：design E4、scope R4／R6、模板 T6；不更改產品契約。
- 需要時再讀：下列原始輸出與逐次 route 紀錄。

## 結論及保留斷言

109 筆整理前 focused tests 的唯一失敗，發生在 `test_restoration_uses_new_tokens_and_remains_protected_with_zero_core_calls` 最後期待 `legacy-admission` 的 assertion。前面的新 token、protected authority、禁止 canonical builder 均已執行且通過。

以相同 fixture 的真實排除／恢復流程另行觀察，恢復時有三個可見階段：排除 route、恢復 deferred route、恢復完成 route。全部為 legacy、protected、canonical_calls=0；最後一筆有實際 computation／admissions／停止候選。恢復後完整高程 payload exact 一致，兩次 operation token 不同。原始紀錄：`tmp/simplify_corner_brace_activation_lifecycle/restore-observation-before.json`；原測試與失敗輸出亦完整保存。

現行 Architecture／scope R6 要求 protected 走 legacy，沒有要求 `legacy-admission` 字串。該字串 producer 僅在無 caller 的 `_roles` 舊分支；現行晚期 activation 對原 route 發布真實 admission，沒有升權。

因此最小測試遷移只改最後的過期觀測，改驗恢復 operation 的已完成 legacy route：

1. 原有新 token、protected、零 core 斷言全部保留，補核 canonical_calls。
2. 同 root／當次 token、原 deferred bundle 與實際 computation 必須存在。
3. 每個原 provisional Body 都有當次 admission；admitted 與 computation bodies 對應，false admission 與停止候選對應。
4. 完整高程 payload 前後一致。

這不是刪除 admission 要求，也不改 restore、owner、工程結果或 Domain rule。其他 missing／ambiguous／foreign token／wrong root／excluded activity／atomic coverage 既有負例仍全部執行。若實際遷移後不滿足這些條件，停止驗收。
