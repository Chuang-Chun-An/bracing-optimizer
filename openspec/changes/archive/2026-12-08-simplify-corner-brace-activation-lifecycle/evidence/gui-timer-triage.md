# GUI計時測試的既存失敗

## 閱讀導航

- 現在必讀：結論與前後控制。
- 實作前閱讀：[design E4／D5](../design.md)；不授權修改GUI或測試門檻。
- 需要時再讀：下列原始測試紀錄。

## 結論與前後控制

真實Tk的完整GUI模組執行5筆：4 passed、1 failure、0 errors、0 skipped。正式Y1A背景與同步辨識的World／Review／revision／保存資料對帳通過；錯誤交易、銷毀後完成訊息、thread-start失敗處理亦進入實際測試並通過。

唯一失敗為 `RecognitionDialogTests.test_worker_queue_stage_elapsed_and_action_guards`，在 `tests/test_dxf_recognition_progress_gui.py:100` 等待狀態字串包含恰好 `00:02`，10秒內未命中；不是Tcl/Tk初始化錯誤。

保留三次結果：

| 執行 | 結果 | 第一失敗點 |
|---|---|---|
| 現行程式完整GUI模組 | 4／5 passed | line100 → pump_until line53，`Tk condition did not become true` |
| 現行程式單一case重跑 | failure | 同一test frame、同一exception |
| 精確整理前activation隔離控制 | failure | 同一test frame、同一exception |

整理前控制在獨立process、載入測試前，以保存的原始 `corner_brace_activation.py` 執行於實際module namespace；未修改產品檔、測試或GUI。原始GUI、progress、測試檔的source hashes自before清冊保持。

此case的recognize wrapper只有在`release`等待成功後才回到真正recognition；line100的計時期待發生在後續`release.set()`之前。因此失敗點尚未執行被本案整理的CornerBrace辨識。它是可重現的既存非本案GUI計時測試失敗，不能稱passed，也不因本案而修GUI、改成接受`00:03`、延長timeout或skip。

完整原始證據位於：

- `tmp/simplify_corner_brace_activation_lifecycle/regression-resume/test_dxf_recognition_progress_gui/`
- `tmp/simplify_corner_brace_activation_lifecycle/gui-timer-rerun/`
- `tmp/simplify_corner_brace_activation_lifecycle/gui-timer-original/`（含控制來源hash與方法）

此分類不宣稱GUI全部全綠，也不推論其他未執行的repository測試已通過。正式Tk初始化與正常／錯誤交易結果依實測個別列報。
