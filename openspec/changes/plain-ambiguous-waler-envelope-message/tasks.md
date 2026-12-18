# Tasks

## 實作前閱讀

- 群組 1：proposal「現況與目標」；design D1；spec 兩個 Scenario。
- 群組 2：spec 全文、proposal Out of Scope。

## 1. 實作與測試

- [ ] 1.1 修改 `dxf_import/recognition.py` 該則訊息文字（design D1）。驗證：focused 測試中用兩個 handle 的假來源，或直接以 y29 斷言原始文字。
- [ ] 1.2 新增測試：y29 第一層辨識後，問題清單中 `WALER_ENVELOPE_AMBIGUOUS` 的說明完全等於 spec 的 W15 文字、構件欄為 W15、code 與 severity 不變；另以沒有正式 owner 的訊息斷言保留 handle（可用 `build_problem_records` 搭配人工訊息）。
- [ ] 1.3 確認 y29 辨識前後除了這則文字之外沒有其他差異（快照比對：can_import、blocking 數、其他訊息）。

## 2. 驗證與收尾

- [ ] 2.1 focused：新測試所在模組、`test_dxf_review_items`、`test_dxf_review_workflow`、`test_dxf_input`、`test_dxf_waler_engineering_line_repair`；boundary。
- [ ] 2.2 commit 後 `full --clean`。
- [ ] 2.3 `openspec validate plain-ambiguous-waler-envelope-message --strict`；寫 `verification.md`。
