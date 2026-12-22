# Replay disposition 契約測試核對

## 閱讀導航

- **P0 現在必讀**：「分類與原因」及「本次驗證」。
- **P1 實作前閱讀**：新規格 G4／G5、既有 visible main spec R6；`tests/test_corner_brace_replay_trace.py` 的 `ReplaySubjectIsolationTests`。
- **P2 需要時再讀**：完整 suite 原始 traceback、`tmp/pre-replay-oracle-delta/` 原 test 備份及 source-audit focused logs。

## 分類與原因

正式 suite 原快照的 `ReplaySubjectIsolationTests.test_dispositions_are_immutable_call_local_and_absent_from_outputs`，在原第671行禁止 result 的任何 dataclass 欄位名稱包含 `disposition`。本 change G4 明確要求保存 typed Body disposition；新私有 `_corner_brace_body_dispositions` 即使為空也會觸發此舊 assertion。

這是 **D：已核准契約增量造成的舊泛名 oracle 衝突**。原 Replay input-membership disposition 仍只在 replay 呼叫內存在；它與保存 admission／選擇調查事實的 Body disposition 是不同型別。沒有批准把 Replay token、input membership 或 live owner 放入 result／保存格式。

本次只更新此測試的契約表達，不修改 production 以繞過失敗。原 test 完整備份 SHA256：`b3c2df2409c06f3217ee81ac9b5feaf4310a3f0c5640bef6b33c8ea6264381e6`，保存於 `tmp/pre-replay-oracle-delta/test_corner_brace_replay_trace.py`。完整 suite 的原 failure 與原 summary 保留，不能改記為 passed。

## 更精確的 assertions

測試只允許唯一已核准的私有 Body disposition 欄，檢查其 default 為空、`repr=False`、`compare=False` 及 row 型別；report 仍不得有 disposition 欄。原 frozen、原 tuple 不存 assertions 保留，另外遍歷 result／report 的完整 dataclass／container 圖，禁止任何 Replay disposition instance 或原 input-membership tuple。實際 `to_debug_dict()` 與 `serialize_review_state()` 均驗證沒有 Body／Replay disposition 或 source-audit 私有欄位。

非空 Body runtime ledger 的保存格式排除與 metadata inertness 由新增 `RuntimeCornerBraceSourceAuditTests` 另外驗證；不以此 replay fixture 的空 tuple 代替該項覆蓋。

## 本次驗證

[正式 GUI runner 的整個 ReplaySubjectIsolationTests](tests/replay-oracle-final-summary.json) **17／17 passed，0 failure、0 error、0 skipped**。Tcl／Tk 8.6.13、win32，真實 root 建立／更新／銷毀成功。完整命令、環境、逐 testcase 及時間均在 summary；[完整測試 log](tests/replay-oracle-final.txt) 保留。

此為完整 suite 啟動後的測試契約更新，另列窄增量證據；不宣稱原完整 suite 已使用更新後的 test source。
